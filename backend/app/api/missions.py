"""
任务管理API路由
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional
from datetime import datetime
import uuid

from app.db.database import get_db
from app.models.models import Mission
from app.schemas.schemas import (
    MissionCreate,
    MissionUpdate,
    MissionResponse,
    MissionListResponse,
    ResponseModel
)
from app.core.security import get_current_user

router = APIRouter()


@router.get("", response_model=ResponseModel)
async def get_missions(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """获取当前用户的任务列表"""
    user_id = current_user["user_id"]

    query = select(Mission).where(Mission.user_id == user_id)
    count_query = select(func.count()).select_from(Mission).where(Mission.user_id == user_id)

    if status:
        query = query.where(Mission.status == status)
        count_query = count_query.where(Mission.status == status)

    total_result = await db.execute(count_query)
    total = total_result.scalar()

    query = query.offset((page - 1) * page_size).limit(page_size)
    query = query.order_by(Mission.created_at.desc())

    result = await db.execute(query)
    missions = result.scalars().all()

    # 转换为响应模型
    mission_list = [
        MissionResponse(
            mission_id=m.mission_id,
            mission_name=m.mission_name,
            location=m.location,
            crop_type=m.crop_type,
            area_hectares=m.area_hectares,
            flight_date=m.flight_date,
            mission_metadata=m.mission_metadata,
            status=m.status,
            created_at=m.created_at,
            updated_at=m.updated_at
        )
        for m in missions
    ]

    return ResponseModel(
        code=200,
        message="success",
        data={
            "items": [m.model_dump() for m in mission_list],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size
        }
    )


@router.get("/{mission_id}", response_model=ResponseModel)
async def get_mission(
    mission_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """获取任务详情"""
    result = await db.execute(
        select(Mission).where(Mission.mission_id == mission_id, Mission.user_id == current_user["user_id"])
    )
    mission = result.scalar_one_or_none()

    if not mission:
        raise HTTPException(status_code=404, detail="任务不存在")

    mission_response = MissionResponse(
        mission_id=mission.mission_id,
        mission_name=mission.mission_name,
        location=mission.location,
        crop_type=mission.crop_type,
        area_hectares=mission.area_hectares,
        flight_date=mission.flight_date,
        mission_metadata=mission.mission_metadata,
        status=mission.status,
        created_at=mission.created_at,
        updated_at=mission.updated_at
    )

    return ResponseModel(
        code=200,
        message="success",
        data=mission_response.model_dump()
    )


@router.post("", response_model=ResponseModel)
async def create_mission(
    mission_data: MissionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """创建任务"""
    mission_id = f"mission_{uuid.uuid4().hex[:8]}"

    new_mission = Mission(
        mission_id=mission_id,
        mission_name=mission_data.mission_name,
        location=mission_data.location,
        crop_type=mission_data.crop_type,
        area_hectares=mission_data.area_hectares,
        flight_date=mission_data.flight_date or datetime.utcnow(),
        status="created",
        user_id=current_user["user_id"],
        mission_metadata=mission_data.mission_metadata.model_dump() if mission_data.mission_metadata else {"location_source": "none"}
    )

    db.add(new_mission)
    await db.commit()
    await db.refresh(new_mission)

    return ResponseModel(
        code=200,
        message="任务创建成功",
        data={"mission_id": mission_id}
    )


@router.put("/{mission_id}", response_model=ResponseModel)
async def update_mission(
    mission_id: str,
    mission_data: MissionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """更新任务"""
    result = await db.execute(
        select(Mission).where(Mission.mission_id == mission_id, Mission.user_id == current_user["user_id"])
    )
    mission = result.scalar_one_or_none()

    if not mission:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 更新字段
    if mission_data.mission_name is not None:
        mission.mission_name = mission_data.mission_name
    if mission_data.location is not None:
        mission.location = mission_data.location
    if mission_data.crop_type is not None:
        mission.crop_type = mission_data.crop_type
    if mission_data.area_hectares is not None:
        mission.area_hectares = mission_data.area_hectares
    if mission_data.flight_date is not None:
        mission.flight_date = mission_data.flight_date
    if mission_data.status is not None:
        mission.status = mission_data.status
    if mission_data.mission_metadata is not None:
        mission.mission_metadata = mission_data.mission_metadata.model_dump()

    mission.updated_at = datetime.utcnow()

    await db.commit()

    return ResponseModel(
        code=200,
        message="任务更新成功",
        data={"mission_id": mission_id}
    )


@router.delete("/{mission_id}", response_model=ResponseModel)
async def delete_mission(
    mission_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """删除任务"""
    result = await db.execute(
        select(Mission).where(Mission.mission_id == mission_id, Mission.user_id == current_user["user_id"])
    )
    mission = result.scalar_one_or_none()

    if not mission:
        raise HTTPException(status_code=404, detail="任务不存在")

    await db.delete(mission)
    await db.commit()

    return ResponseModel(
        code=200,
        message="任务删除成功",
        data={"mission_id": mission_id}
    )
