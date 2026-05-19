"""
任务级分析结果持久化服务
"""

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
import asyncio
import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import DetectionResult, DiagnosisResult, InversionResult, Mission
from app.services.diagnosis_service import diagnosis_service
from app.services.file_service import file_service
from app.services.inversion_service import inversion_service
from app.services.mc_dropout_service import mc_dropout_service
from app.services.segmentation_service import segmentation_service


class AnalysisService:
    """统一处理任务分析结果的读取、计算和保存。"""

    def __init__(self):
        self._analysis_locks: Dict[str, asyncio.Lock] = {}

    def _get_analysis_lock(self, mission_id: str) -> asyncio.Lock:
        lock = self._analysis_locks.get(mission_id)
        if lock is None:
            lock = asyncio.Lock()
            self._analysis_locks[mission_id] = lock
        return lock

    async def get_or_run_analysis(
        self,
        mission_id: str,
        db: AsyncSession,
        force: bool = False,
        enable_uncertainty: bool = False
    ) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
        """获取已保存的分析结果；不存在或强制刷新时计算并保存。"""
        mission = await self._get_mission(mission_id, db)
        if not mission:
            raise ValueError("任务不存在")

        if not force:
            cached = await self._get_cached_results(mission_id, db)
            if cached and self._cache_satisfies_uncertainty(cached[0], enable_uncertainty):
                if mission.status != "completed":
                    mission.status = "completed"
                    mission.updated_at = datetime.now()
                    await db.commit()
                return cached

        lock = self._get_analysis_lock(mission_id)
        async with lock:
            mission = await self._get_mission(mission_id, db)
            if not mission:
                raise ValueError("任务不存在")

            if not force:
                cached = await self._get_cached_results(mission_id, db)
                if cached and self._cache_satisfies_uncertainty(cached[0], enable_uncertainty):
                    if mission.status != "completed":
                        mission.status = "completed"
                        mission.updated_at = datetime.now()
                        await db.commit()
                    return cached

            return await self.run_and_save_analysis(mission, db, enable_uncertainty=enable_uncertainty)

    async def get_cached_analysis(
        self,
        mission_id: str,
        db: AsyncSession
    ) -> Optional[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]]:
        """仅读取已保存的完整分析结果。"""
        return await self._get_cached_results(mission_id, db)

    async def run_and_save_analysis(
        self,
        mission: Mission,
        db: AsyncSession,
        enable_uncertainty: bool = False
    ) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
        """计算任务分割、反演、诊断结果并写入数据库。"""
        mission.status = "processing"
        mission.updated_at = datetime.now()
        await db.commit()
        await db.refresh(mission)

        try:
            segmentation_results = await self._run_segmentation(mission.mission_id)
            if enable_uncertainty:
                segmentation_results = await self._attach_uncertainty_results(mission.mission_id, segmentation_results)

            inversion_results = await self._run_inversion(mission.mission_id)
            diagnosis_results = await diagnosis_service.diagnose(segmentation_results, inversion_results)
            diagnosis_results = self._json_safe(diagnosis_results)
            diagnosis_results["segmentation"] = {
                "class_distribution": segmentation_results.get("class_distribution", {}),
                "anomalies": segmentation_results.get("anomalies", []),
                "uncertainty": segmentation_results.get("uncertainty")
            }
            diagnosis_results["mission_id"] = mission.mission_id

            await self._replace_saved_results(
                mission.mission_id,
                segmentation_results,
                inversion_results,
                diagnosis_results,
                db
            )

            mission.status = "completed"
            metadata = dict(mission.mission_metadata or {})
            metadata.pop("analysis_error", None)
            mission.mission_metadata = metadata
            mission.updated_at = datetime.now()
            await db.commit()

            return segmentation_results, inversion_results, diagnosis_results
        except Exception as exc:
            mission.status = "failed"
            metadata = dict(mission.mission_metadata or {})
            metadata["analysis_error"] = str(exc)
            mission.mission_metadata = metadata
            mission.updated_at = datetime.now()
            await db.commit()
            raise

    async def _get_mission(self, mission_id: str, db: AsyncSession) -> Optional[Mission]:
        result = await db.execute(select(Mission).where(Mission.mission_id == mission_id))
        return result.scalar_one_or_none()

    async def _get_cached_results(
        self,
        mission_id: str,
        db: AsyncSession
    ) -> Optional[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]]:
        detection_result = await self._latest_detection_result(mission_id, db)
        inversion_result = await self._latest_inversion_result(mission_id, db)
        diagnosis_result = await self._latest_diagnosis_result(mission_id, db)

        if not detection_result or not inversion_result or not diagnosis_result:
            return None

        segmentation_data = dict(detection_result.result_data or {})
        segmentation_data.setdefault("mission_id", mission_id)
        segmentation_data.setdefault("class_distribution", detection_result.class_distribution or {})

        statistics = dict(inversion_result.statistics or {})
        inversion_data = {
            "mission_id": mission_id,
            "indices": inversion_result.indices or {},
            "anomalies": inversion_result.anomalies or [],
            **statistics
        }

        overall_health, health_score = diagnosis_service._assess_overall_health(
            segmentation_data,
            inversion_data
        )

        if (
            diagnosis_result.overall_health != overall_health
            or diagnosis_result.health_score != health_score
        ):
            diagnosis_result.overall_health = overall_health
            diagnosis_result.health_score = health_score
            await db.commit()

        diagnosis_data = {
            "mission_id": mission_id,
            "diagnosis_id": diagnosis_result.diagnosis_id,
            "overall_health": overall_health,
            "health_score": health_score,
            "anomalies": diagnosis_result.anomalies or [],
            "recommendations": diagnosis_result.recommendations or [],
            "created_at": diagnosis_result.created_at.isoformat() if diagnosis_result.created_at else None,
            "segmentation": segmentation_data
        }

        return segmentation_data, inversion_data, diagnosis_data

    def _cache_satisfies_uncertainty(self, segmentation_data: Dict[str, Any], enable_uncertainty: bool) -> bool:
        if not enable_uncertainty:
            return True
        uncertainty = segmentation_data.get("uncertainty")
        return isinstance(uncertainty, dict) and uncertainty.get("enabled") is True

    async def _latest_detection_result(self, mission_id: str, db: AsyncSession) -> Optional[DetectionResult]:
        result = await db.execute(
            select(DetectionResult)
            .where(DetectionResult.mission_id == mission_id, DetectionResult.status == "completed")
            .order_by(DetectionResult.completed_at.desc(), DetectionResult.created_at.desc())
        )
        return result.scalars().first()

    async def _latest_inversion_result(self, mission_id: str, db: AsyncSession) -> Optional[InversionResult]:
        result = await db.execute(
            select(InversionResult)
            .where(InversionResult.mission_id == mission_id)
            .order_by(InversionResult.created_at.desc())
        )
        return result.scalars().first()

    async def _latest_diagnosis_result(self, mission_id: str, db: AsyncSession) -> Optional[DiagnosisResult]:
        result = await db.execute(
            select(DiagnosisResult)
            .where(DiagnosisResult.mission_id == mission_id)
            .order_by(DiagnosisResult.created_at.desc())
        )
        return result.scalars().first()

    async def _run_segmentation(self, mission_id: str, max_images: int = 5) -> Dict[str, Any]:
        rgb_files = file_service.get_mission_files(mission_id, "rgb")
        if not rgb_files:
            raise ValueError("未找到任务图像文件，请先上传图像")

        nir_files = file_service.get_mission_files(mission_id, "nir")
        if not nir_files:
            raise ValueError("未找到NIR图像文件，模型需要RGB+NIR双通道输入，请上传NIR图像")

        pair_count = min(len(rgb_files), len(nir_files), max_images)
        image_pairs = list(zip(rgb_files[:pair_count], nir_files[:pair_count]))
        results = await segmentation_service.batch_segment(image_pairs, return_masks=False)

        total_pixels = sum(int(result.get("total_pixels", 0)) for result in results)
        class_distribution = {}
        for class_name in segmentation_service.CLASS_NAMES:
            if total_pixels:
                class_distribution[class_name] = sum(
                    float(result.get("class_distribution", {}).get(class_name, 0)) * int(result.get("total_pixels", 0))
                    for result in results
                ) / total_pixels
            else:
                class_distribution[class_name] = 0.0

        anomalies = []
        for result in results:
            anomalies.extend(result.get("anomalies", []))

        output = {
            "segmentation_id": results[0].get("segmentation_id") if results else None,
            "mission_id": mission_id,
            "class_distribution": class_distribution,
            "anomalies": anomalies,
            "total_pixels": total_pixels,
            "image_count": len(results),
            "is_mock": any(result.get("is_mock") for result in results),
            "warnings": []
        }

        if len(rgb_files) != len(nir_files):
            output["warnings"].append(
                f"RGB图像数量({len(rgb_files)})与NIR图像数量({len(nir_files)})不一致，仅使用前 {pair_count} 组配对图像。"
            )
        if min(len(rgb_files), len(nir_files)) > pair_count:
            output["warnings"].append(
                f"结果概览为保证加载速度，仅使用前 {pair_count} 组图像估算分割类别分布。"
            )

        return self._json_safe(output)

    async def _attach_uncertainty_results(
        self,
        mission_id: str,
        segmentation_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        uncertainty_payload = await mc_dropout_service.analyze_mission(
            mission_id,
            self._get_image_pairs(mission_id)
        )
        merged = dict(segmentation_results)
        merged["uncertainty"] = self._json_safe(uncertainty_payload)
        return merged

    def _get_image_pairs(self, mission_id: str) -> List[Tuple[str, str]]:
        rgb_files = file_service.get_mission_files(mission_id, "rgb")
        if not rgb_files:
            raise ValueError("未找到任务图像文件，请先上传图像")

        nir_files = file_service.get_mission_files(mission_id, "nir")
        if not nir_files:
            raise ValueError("未找到NIR图像文件，模型需要RGB+NIR双通道输入，请上传NIR图像")

        return list(zip(rgb_files, nir_files))

    async def _run_inversion(self, mission_id: str) -> Dict[str, Any]:
        rgb_files = file_service.get_mission_files(mission_id, "rgb")
        if not rgb_files:
            raise ValueError("未找到RGB图像文件")

        nir_files = file_service.get_mission_files(mission_id, "nir")
        if not nir_files:
            raise ValueError("未找到NIR图像文件")

        result = await inversion_service.analyze_mission_files(
            rgb_files,
            nir_files,
            max_pairs=len(rgb_files)
        )
        result["mission_id"] = mission_id
        return self._json_safe(result)

    async def _replace_saved_results(
        self,
        mission_id: str,
        segmentation_results: Dict[str, Any],
        inversion_results: Dict[str, Any],
        diagnosis_results: Dict[str, Any],
        db: AsyncSession
    ) -> None:
        await db.execute(delete(DetectionResult).where(DetectionResult.mission_id == mission_id))
        await db.execute(delete(InversionResult).where(InversionResult.mission_id == mission_id))
        await db.execute(delete(DiagnosisResult).where(DiagnosisResult.mission_id == mission_id))

        db.add(DetectionResult(
            mission_id=mission_id,
            task_id=f"seg_{uuid.uuid4().hex[:8]}",
            status="completed",
            total_detections=len(segmentation_results.get("anomalies", [])),
            class_distribution=segmentation_results.get("class_distribution", {}),
            result_data=segmentation_results,
            completed_at=datetime.now()
        ))

        db.add(InversionResult(
            mission_id=mission_id,
            indices=inversion_results.get("indices", {}),
            anomalies=inversion_results.get("anomalies", []),
            statistics={
                key: value
                for key, value in inversion_results.items()
                if key not in {"indices", "anomalies", "mission_id"}
            }
        ))

        db.add(DiagnosisResult(
            mission_id=mission_id,
            diagnosis_id=diagnosis_results.get("diagnosis_id") or f"diag_{uuid.uuid4().hex[:8]}",
            overall_health=diagnosis_results.get("overall_health"),
            health_score=diagnosis_results.get("health_score"),
            anomalies=diagnosis_results.get("anomalies", []),
            recommendations=diagnosis_results.get("recommendations", [])
        ))

        await db.flush()

    def _json_safe(self, value: Any) -> Any:
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, dict):
            return {key: self._json_safe(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self._json_safe(item) for item in value]
        if isinstance(value, tuple):
            return [self._json_safe(item) for item in value]
        return value


analysis_service = AnalysisService()
