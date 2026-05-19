"""
语义分割API路由
"""

from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_db
from app.schemas.schemas import ResponseModel
from app.services.segmentation_service import segmentation_service
from app.services.file_service import file_service
from app.services.analysis_service import analysis_service
from typing import Optional

router = APIRouter()


async def _run_mission_segmentation(mission_id: str, return_mask: bool = False, max_images: int = 5) -> dict:
    rgb_files = file_service.get_mission_files(mission_id, "rgb")
    if not rgb_files:
        raise ValueError("未找到任务图像文件，请先上传图像")

    nir_files = file_service.get_mission_files(mission_id, "nir")
    if not nir_files:
        raise ValueError("未找到NIR图像文件，模型需要RGB+NIR双通道输入，请上传NIR图像")

    pair_count = min(len(rgb_files), len(nir_files), max_images)
    image_pairs = list(zip(rgb_files[:pair_count], nir_files[:pair_count]))
    results = await segmentation_service.batch_segment(image_pairs, return_masks=return_mask)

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

    if return_mask and len(results) == 1 and "mask" in results[0]:
        output["mask"] = results[0]["mask"]

    return output


@router.post("/segment", response_model=ResponseModel)
async def execute_segmentation(
    mission_id: str = Form(...),
    return_mask: bool = Form(False),
    enable_uncertainty: bool = Form(False),
    db: AsyncSession = Depends(get_db)
):
    """
    执行语义分割

    Args:
        mission_id: 任务ID
        return_mask: 是否返回完整掩码
        db: 数据库会话

    Returns:
        分割结果
    """
    try:
        segmentation_results, _, _ = await analysis_service.get_or_run_analysis(
            mission_id,
            db,
            force=True,
            enable_uncertainty=enable_uncertainty
        )
        result = segmentation_results
        return ResponseModel(
            code=200,
            message="分割完成",
            data=result
        )

    except ValueError as e:
        message = str(e)
        return ResponseModel(
            code=404 if "任务图像" in message else 400,
            message=message,
            data=None
        )

    except Exception as e:
        return ResponseModel(
            code=500,
            message=f"分割失败: {str(e)}",
            data=None
        )


@router.get("/results/{mission_id}", response_model=ResponseModel)
async def get_segmentation_results(
    mission_id: str,
    enable_uncertainty: bool = False,
    db: AsyncSession = Depends(get_db)
):
    """
    获取分割结果

    Args:
        mission_id: 任务ID
        db: 数据库会话

    Returns:
        分割结果
    """
    try:
        segmentation_results, _, _ = await analysis_service.get_or_run_analysis(
            mission_id,
            db,
            enable_uncertainty=enable_uncertainty
        )

        return ResponseModel(
            code=200,
            message="success",
            data=segmentation_results
        )

    except ValueError as e:
        message = str(e)
        return ResponseModel(
            code=404 if "任务图像" in message else 400,
            message=message,
            data=None
        )

    except Exception as e:
        return ResponseModel(
            code=500,
            message=f"获取结果失败: {str(e)}",
            data=None
        )


@router.post("/batch", response_model=ResponseModel)
async def batch_segmentation(
    mission_id: str = Form(...),
    return_masks: bool = Form(False),
    db: AsyncSession = Depends(get_db)
):
    """
    批量分割任务的所有图像

    Args:
        mission_id: 任务ID
        return_masks: 是否返回掩码
        db: 数据库会话

    Returns:
        批量分割结果
    """
    try:
        result = await _run_mission_segmentation(mission_id, return_masks)

        return ResponseModel(
            code=200,
            message="批量分割完成",
            data={
                "mission_id": mission_id,
                "total_images": result["image_count"],
                "image_count": result["image_count"],
                "total_pixels": result["total_pixels"],
                "class_distribution": result["class_distribution"],
                "avg_class_distribution": result["class_distribution"],
                "total_anomalies": len(result["anomalies"]),
                "anomalies": result["anomalies"],
                "warnings": result["warnings"]
            }
        )

    except ValueError as e:
        message = str(e)
        return ResponseModel(
            code=404 if "任务图像" in message else 400,
            message=message,
            data=None
        )

    except Exception as e:
        return ResponseModel(
            code=500,
            message=f"批量分割失败: {str(e)}",
            data=None
        )
