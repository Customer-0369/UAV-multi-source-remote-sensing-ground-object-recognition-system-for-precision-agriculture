"""
数据导出API路由
"""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_db
from app.services.report_service import report_service
from app.services.analysis_service import analysis_service
from app.services.file_service import file_service
from app.models.models import Mission
from sqlalchemy import select
from datetime import datetime
import io

router = APIRouter()


def _build_mission_data(mission: Mission) -> dict:
    return {
        'mission_id': mission.mission_id,
        'mission_name': mission.mission_name,
        'location': mission.location,
        'crop_type': mission.crop_type,
        'area_hectares': mission.area_hectares,
        'flight_date': mission.flight_date.strftime('%Y-%m-%d') if mission.flight_date else 'N/A',
        'created_at': mission.created_at.strftime('%Y-%m-%d %H:%M:%S') if mission.created_at else 'N/A'
    }


async def _get_mission_or_404(mission_id: str, db: AsyncSession) -> Mission:
    result = await db.execute(
        select(Mission).where(Mission.mission_id == mission_id)
    )
    mission = result.scalar_one_or_none()

    if not mission:
        raise HTTPException(status_code=404, detail="任务不存在")

    return mission


async def _get_mission_analysis_data(mission_id: str, db: AsyncSession) -> tuple[list[dict], dict, dict]:
    segmentation_results, inversion_results, diagnosis_results = await analysis_service.get_or_run_analysis(mission_id, db)
    return segmentation_results.get("anomalies", []), inversion_results, diagnosis_results


@router.get("/report/{mission_id}")
async def export_mission_report(
    mission_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    导出任务完整报告（PDF格式）

    Args:
        mission_id: 任务ID
        db: 数据库会话

    Returns:
        PDF文件流
    """
    try:
        mission = await _get_mission_or_404(mission_id, db)
        mission_data = _build_mission_data(mission)
        segmentation_anomalies, inversion_results, diagnosis_results = await _get_mission_analysis_data(mission_id, db)

        pdf_bytes = report_service.generate_mission_report(
            mission_data=mission_data,
            detection_results=segmentation_anomalies,
            inversion_results=inversion_results,
            diagnosis_results=diagnosis_results
        )

        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=report_{mission_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        error_detail = f"生成报告失败: {str(e)}\n{traceback.format_exc()}"
        print(error_detail)
        raise HTTPException(status_code=500, detail=f"生成报告失败: {str(e)}")


@router.get("/detection-report/{mission_id}")
async def export_segmentation_report(
    mission_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    导出分割异常专项报告（PDF格式）

    Args:
        mission_id: 任务ID
        db: 数据库会话

    Returns:
        PDF文件流
    """
    try:
        mission = await _get_mission_or_404(mission_id, db)
        mission_data = _build_mission_data(mission)
        segmentation_anomalies, _, diagnosis_results = await _get_mission_analysis_data(mission_id, db)
        class_distribution = diagnosis_results.get("segmentation", {}).get("class_distribution", {})

        pdf_bytes = report_service.generate_detection_report(
            mission_data=mission_data,
            detection_results=segmentation_anomalies,
            class_distribution=class_distribution
        )

        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=segmentation_report_{mission_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        error_detail = f"生成报告失败: {str(e)}\n{traceback.format_exc()}"
        print(error_detail)
        raise HTTPException(status_code=500, detail=f"生成报告失败: {str(e)}")


@router.get("/excel/{mission_id}")
async def export_excel(mission_id: str, db: AsyncSession = Depends(get_db)):
    """导出任务结果为Excel"""
    try:
        from openpyxl import Workbook
    except ImportError:
        raise HTTPException(status_code=500, detail="openpyxl未安装")

    mission = await _get_mission_or_404(mission_id, db)
    segmentation_anomalies, inversion_results, diagnosis_results = await _get_mission_analysis_data(mission_id, db)

    wb = Workbook()
    ws1 = wb.active
    ws1.title = "任务信息"
    ws1.append(["字段", "值"])
    ws1.append(["任务ID", mission.mission_id])
    ws1.append(["任务名称", mission.mission_name])
    ws1.append(["位置", mission.location])
    ws1.append(["作物类型", mission.crop_type])
    ws1.append(["面积(公顷)", mission.area_hectares])
    ws1.append(["飞行日期", mission.flight_date.strftime('%Y-%m-%d') if mission.flight_date else "N/A"])
    ws1.append(["创建时间", mission.created_at.strftime('%Y-%m-%d %H:%M:%S') if mission.created_at else "N/A"])
    ws1.append(["RGB图像数量", len(file_service.get_mission_files(mission_id, "rgb"))])
    ws1.append(["NIR图像数量", len(file_service.get_mission_files(mission_id, "nir"))])
    ws1.append(["CSV文件数量", len(file_service.get_mission_files(mission_id, "csv"))])
    ws1.append(["反演参与图像组数", inversion_results.get("image_count", 0)])

    warnings = inversion_results.get("warnings", [])
    if warnings:
        ws1.append([])
        ws1.append(["分析提示"])
        for warning in warnings:
            ws1.append([warning])

    ws2 = wb.create_sheet("分割异常")
    ws2.append(["异常ID", "类别", "面积占比", "严重程度", "经度", "纬度", "轮廓面积"])
    if segmentation_anomalies:
        for anomaly in segmentation_anomalies:
            location = anomaly.get('location') or [None, None]
            ws2.append([
                anomaly.get('anomaly_id'),
                anomaly.get('class_name') or anomaly.get('problem_type'),
                anomaly.get('area_ratio'),
                anomaly.get('severity'),
                location[0] if len(location) > 0 else None,
                location[1] if len(location) > 1 else None,
                anomaly.get('contour_area')
            ])
    else:
        ws2.append(["无分割异常", None, 0, "normal", None, None, None])

    ws3 = wb.create_sheet("反演结果")
    ws3.append(["指标", "最小值", "最大值", "平均值", "标准差", "有效像素", "总像素", "覆盖率"])
    indices = inversion_results.get('indices', {})
    if indices:
        for index_name, stats in indices.items():
            ws3.append([
                index_name.upper(),
                stats.get('min'),
                stats.get('max'),
                stats.get('mean'),
                stats.get('std'),
                stats.get('valid_pixels'),
                stats.get('total_pixels'),
                stats.get('coverage')
            ])
    else:
        ws3.append(["无反演结果", None, None, None, None, None, None, None])

    ws4 = wb.create_sheet("诊断摘要")
    ws4.append(["字段", "值"])
    ws4.append(["健康状态", diagnosis_results.get('overall_health')])
    ws4.append(["健康评分", diagnosis_results.get('health_score')])
    ws4.append(["诊断ID", diagnosis_results.get('diagnosis_id')])
    ws4.append(["诊断时间", diagnosis_results.get('created_at')])
    ws4.append([])
    ws4.append(["建议措施"])
    recommendations = diagnosis_results.get('recommendations', [])
    if recommendations:
        for recommendation in recommendations:
            ws4.append([recommendation])
    else:
        ws4.append(["暂无建议"])

    ws5 = wb.create_sheet("诊断异常")
    ws5.append(["异常ID", "问题类型", "严重程度", "置信度", "面积占比", "经度", "纬度", "可能原因", "建议措施"])
    diagnosis_anomalies = diagnosis_results.get('anomalies', [])
    if diagnosis_anomalies:
        for anomaly in diagnosis_anomalies:
            location = anomaly.get('location') or [None, None]
            possible_causes = anomaly.get('possible_causes') or []
            cause_texts = []
            for cause in possible_causes:
                if isinstance(cause, dict):
                    cause_name = cause.get('cause') or cause.get('name') or ''
                    confidence = cause.get('confidence')
                    if confidence is not None:
                        cause_texts.append(f"{cause_name}({float(confidence):.2f})" if cause_name else f"置信度{float(confidence):.2f}")
                    elif cause_name:
                        cause_texts.append(str(cause_name))
                else:
                    cause_texts.append(str(cause))
            anomaly_recommendations = anomaly.get('recommendations') or []
            ws5.append([
                anomaly.get('anomaly_id'),
                anomaly.get('problem_type') or anomaly.get('class_name'),
                anomaly.get('severity'),
                anomaly.get('confidence'),
                anomaly.get('area_ratio'),
                location[0] if len(location) > 0 else None,
                location[1] if len(location) > 1 else None,
                "；".join(cause_texts),
                "；".join(str(item) for item in anomaly_recommendations)
            ])
    else:
        ws5.append(["无诊断异常", None, "normal", None, None, None, None, None, None])

    ws6 = wb.create_sheet("类别分布")
    ws6.append(["类别", "面积占比"])
    class_distribution = diagnosis_results.get("segmentation", {}).get("class_distribution", {})
    if class_distribution:
        for class_name, ratio in class_distribution.items():
            ws6.append([class_name, ratio])
    else:
        ws6.append(["无类别分布", None])

    for worksheet in wb.worksheets:
        worksheet.freeze_panes = "A2"
        for column_cells in worksheet.columns:
            max_length = 0
            column_letter = column_cells[0].column_letter
            for cell in column_cells:
                if cell.value is not None:
                    max_length = max(max_length, len(str(cell.value)))
            worksheet.column_dimensions[column_letter].width = min(max_length + 2, 60)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=mission_{mission_id}.xlsx"}
    )
