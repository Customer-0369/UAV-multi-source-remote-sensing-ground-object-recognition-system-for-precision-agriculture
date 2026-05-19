"""
目标检测API路由
"""

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_db
from app.models.models import Mission
from app.schemas.schemas import DetectionRequest, ResponseModel
from app.services.detection_service import detection_service
from app.services.file_service import file_service
from typing import List, Optional
import uuid
from datetime import datetime

router = APIRouter()


@router.post("/detect", response_model=ResponseModel)
async def execute_detection(
    request: DetectionRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    执行目标检测

    Args:
        request: 检测请求参数
        db: 数据库会话

    Returns:
        检测任务信息
    """
    try:
        # 生成任务ID
        task_id = f"task_{uuid.uuid4().hex[:8]}"

        # 获取任务的图像文件
        image_files = file_service.get_mission_files(request.mission_id, "rgb")

        if not image_files:
            return ResponseModel(
                code=404,
                message="未找到任务图像文件",
                data=None
            )

        # 执行检测（使用第一张图像作为示例）
        result = await detection_service.detect_image(
            image_files[0],
            conf_threshold=request.conf_threshold,
            enable_uncertainty=request.enable_uncertainty
        )

        # 添加任务信息
        result["mission_id"] = request.mission_id
        result["task_id"] = task_id
        result["status"] = "completed"
        result["created_at"] = datetime.now()
        result["completed_at"] = datetime.now()

        return ResponseModel(
            code=200,
            message="检测完成",
            data=result
        )

    except Exception as e:
        return ResponseModel(
            code=500,
            message=f"检测失败: {str(e)}",
            data=None
        )


@router.post("/upload", response_model=ResponseModel)
async def upload_images(
    mission_id: str = Form(...),
    files: List[UploadFile] = File(...),
    file_type: str = Form("rgb"),
    db: AsyncSession = Depends(get_db)
):
    """
    上传任务文件

    Args:
        mission_id: 任务ID
        files: 文件列表
        file_type: 文件类型 (rgb/nir/csv)
        db: 数据库会话

    Returns:
        上传结果
    """
    try:
        result = await db.execute(
            select(Mission).where(Mission.mission_id == mission_id)
        )
        mission = result.scalar_one_or_none()

        if not mission:
            raise HTTPException(status_code=404, detail="任务不存在")

        allowed_file_types = {"rgb", "nir", "csv"}
        if file_type not in allowed_file_types:
            return ResponseModel(
                code=400,
                message=f"不支持的文件类型: {file_type}",
                data=None
            )

        saved_paths = await file_service.save_multiple_files(
            files,
            mission_id,
            file_type
        )

        metadata = dict(mission.mission_metadata or {"location_source": "none"})
        if file_type == "csv" and saved_paths:
            metadata["csv_filename"] = files[-1].filename
            metadata["has_geo_files"] = True
            mission.mission_metadata = metadata

        rgb_files = file_service.get_mission_files(mission_id, "rgb")
        nir_files = file_service.get_mission_files(mission_id, "nir")
        if rgb_files or nir_files:
            mission.status = "processing"
            if rgb_files and nir_files:
                metadata.pop("analysis_error", None)
                mission.mission_metadata = metadata

        mission.updated_at = datetime.now()
        await db.commit()

        return ResponseModel(
            code=200,
            message=f"成功上传 {len(saved_paths)} 个文件",
            data={
                "mission_id": mission_id,
                "file_count": len(saved_paths),
                "file_paths": saved_paths,
                "file_type": file_type,
                "csv_filename": metadata.get("csv_filename") if file_type == "csv" else None
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        return ResponseModel(
            code=500,
            message=f"上传失败: {str(e)}",
            data=None
        )


@router.get("/results/{mission_id}", response_model=ResponseModel)
async def get_detection_results(
    mission_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    获取检测结果

    Args:
        mission_id: 任务ID
        db: 数据库会话

    Returns:
        检测结果
    """
    try:
        # 获取任务的图像文件
        image_files = file_service.get_mission_files(mission_id, "rgb")

        # 如果没有图像文件，使用模拟数据
        if not image_files:
            result = await detection_service._mock_detection(
                image_path=f"mock_{mission_id}",
                conf_threshold=0.25,
                enable_uncertainty=True
            )
        else:
            # 执行检测
            result = await detection_service.detect_image(image_files[0])

        # 添加任务信息
        result["mission_id"] = mission_id
        result["task_id"] = f"task_{mission_id}"
        result["status"] = "completed"

        return ResponseModel(
            code=200,
            message="success",
            data=result
        )

    except Exception as e:
        return ResponseModel(
            code=500,
            message=f"获取结果失败: {str(e)}",
            data=None
        )


@router.post("/batch", response_model=ResponseModel)
async def batch_detection(
    mission_id: str = Form(...),
    conf_threshold: float = Form(0.25),
    enable_uncertainty: bool = Form(False),
    db: AsyncSession = Depends(get_db)
):
    """
    批量检测任务的所有图像

    Args:
        mission_id: 任务ID
        conf_threshold: 置信度阈值
        enable_uncertainty: 是否启用不确定性量化
        db: 数据库会话

    Returns:
        批量检测结果
    """
    try:
        # 获取所有图像文件
        image_files = file_service.get_mission_files(mission_id, "rgb")

        if not image_files:
            return ResponseModel(
                code=404,
                message="未找到任务图像文件",
                data=None
            )

        # 批量检测
        results = await detection_service.batch_detect(
            image_files,
            conf_threshold=conf_threshold,
            enable_uncertainty=enable_uncertainty
        )

        # 统计总体结果
        total_detections = sum(r["total_detections"] for r in results)
        all_class_distribution = {}
        for result in results:
            for class_name, count in result["class_distribution"].items():
                all_class_distribution[class_name] = all_class_distribution.get(class_name, 0) + count

        return ResponseModel(
            code=200,
            message="批量检测完成",
            data={
                "mission_id": mission_id,
                "total_images": len(results),
                "total_detections": total_detections,
                "class_distribution": all_class_distribution,
                "detailed_results": results
            }
        )

    except Exception as e:
        return ResponseModel(
            code=500,
            message=f"批量检测失败: {str(e)}",
            data=None
        )
