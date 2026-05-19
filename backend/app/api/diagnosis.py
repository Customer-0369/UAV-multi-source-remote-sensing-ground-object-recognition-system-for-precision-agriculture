"""
智能诊断API路由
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
    """执行综合诊断分析"""
    try:
        _, _, diagnosis_results = await analysis_service.get_or_run_analysis(mission_id, db, force=True)
        return ResponseModel(code=200, message="诊断分析完成", data=diagnosis_results)
    except Exception as e:
        return ResponseModel(code=500, message=f"诊断分析失败: {str(e)}", data=None)


@router.get("/results/{mission_id}", response_model=ResponseModel)
async def get_diagnosis_results(
    mission_id: str,
    db: AsyncSession = Depends(get_db)
):
    """获取诊断结果"""
    try:
        _, _, diagnosis_results = await analysis_service.get_or_run_analysis(mission_id, db)
        return ResponseModel(code=200, message="success", data=diagnosis_results)
    except Exception as e:
        return ResponseModel(code=500, message=f"获取结果失败: {str(e)}", data=None)


@router.get("/health/{mission_id}", response_model=ResponseModel)
async def get_health_score(
    mission_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    仅获取健康评分（快速接口）

    Args:
        mission_id: 任务ID
        db: 数据库会话

    Returns:
        健康评分
    """
    try:
        _, inversion_results, diagnosis_results = await analysis_service.get_or_run_analysis(mission_id, db)
        ndvi_mean = inversion_results.get("indices", {}).get("ndvi", {}).get("mean", 0.5)

        return ResponseModel(
            code=200,
            message="success",
            data={
                "mission_id": mission_id,
                "overall_health": diagnosis_results.get("overall_health"),
                "health_score": diagnosis_results.get("health_score"),
                "ndvi_mean": ndvi_mean
            }
        )

    except Exception as e:
        return ResponseModel(
            code=500,
            message=f"获取健康评分失败: {str(e)}",
            data=None
        )
