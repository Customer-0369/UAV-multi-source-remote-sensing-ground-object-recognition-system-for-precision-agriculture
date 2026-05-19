"""
农情反演API路由
"""

from fastapi import APIRouter, Depends, Form
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_db
from app.schemas.schemas import ResponseModel
from app.services.analysis_service import analysis_service

router = APIRouter()


@router.post("/analyze", response_model=ResponseModel)
async def analyze_mission(
    mission_id: str = Form(...),
    db: AsyncSession = Depends(get_db)
):
    """
    执行农情反演分析

    Args:
        mission_id: 任务ID
        db: 数据库会话

    Returns:
        反演分析结果
    """
    try:
        _, inversion_results, _ = await analysis_service.get_or_run_analysis(mission_id, db, force=True)

        return ResponseModel(
            code=200,
            message="反演分析完成",
            data=inversion_results
        )

    except Exception as e:
        return ResponseModel(
            code=500,
            message=f"反演分析失败: {str(e)}",
            data=None
        )


@router.get("/results/{mission_id}", response_model=ResponseModel)
async def get_inversion_results(
    mission_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    获取反演结果

    Args:
        mission_id: 任务ID
        db: 数据库会话

    Returns:
        反演结果
    """
    try:
        _, inversion_results, _ = await analysis_service.get_or_run_analysis(mission_id, db)

        return ResponseModel(
            code=200,
            message="success",
            data=inversion_results
        )

    except Exception as e:
        return ResponseModel(
            code=500,
            message=f"获取结果失败: {str(e)}",
            data=None
        )


@router.get("/indices/{mission_id}", response_model=ResponseModel)
async def get_indices_only(
    mission_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    仅获取植被指数（不包含异常检测）

    Args:
        mission_id: 任务ID
        db: 数据库会话

    Returns:
        植被指数统计
    """
    try:
        _, result, _ = await analysis_service.get_or_run_analysis(mission_id, db)

        return ResponseModel(
            code=200,
            message="success",
            data={
                "mission_id": mission_id,
                "indices": result["indices"],
                "image_count": result.get("image_count", 0),
                "warnings": result.get("warnings", [])
            }
        )

    except Exception as e:
        return ResponseModel(
            code=500,
            message=f"计算失败: {str(e)}",
            data=None
        )
