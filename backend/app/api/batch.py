"""
批量处理API - 支持并发处理和WebSocket实时推送
"""
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import uuid
import asyncio
from ..core.security import get_current_user
from ..core.websocket import manager
from ..services import detection_service, inversion_service, diagnosis_service

router = APIRouter(prefix="/batch", tags=["batch"])

# 批量任务存储（实际应该用数据库）
batch_tasks = {}

# 结果缓存（优化：避免重复处理）
result_cache = {}


class BatchProcessRequest(BaseModel):
    """批量处理请求"""
    mission_id: str
    image_paths: List[str]
    process_types: List[str]  # ['detection', 'inversion', 'diagnosis']
    conf_threshold: Optional[float] = 0.25
    max_concurrent: Optional[int] = 10  # 最大并发数（优化：从5提升到10）


class BatchTaskStatus(BaseModel):
    """批量任务状态"""
    task_id: str
    status: str  # 'pending', 'processing', 'completed', 'failed'
    total: int
    processed: int
    progress: float
    results: List[dict]
    errors: List[dict]
    created_at: str
    updated_at: str


async def process_single_image(
    image_path: str,
    request: BatchProcessRequest,
    task: dict
):
    """处理单张图像"""
    try:
        # 检查缓存（优化：避免重复处理）
        cache_key = f"{image_path}_{','.join(sorted(request.process_types))}_{request.conf_threshold}"
        if cache_key in result_cache:
            result = result_cache[cache_key]
        else:
            result = {}

            # 执行检测
            if 'detection' in request.process_types:
                det_result = await detection_service.detect_image(
                    image_path,
                    conf_threshold=request.conf_threshold
                )
                result['detection'] = det_result

            # 执行反演
            if 'inversion' in request.process_types:
                inv_result = await inversion_service.calculate_indices(image_path)
                result['inversion'] = inv_result

            # 执行诊断
            if 'diagnosis' in request.process_types:
                diag_result = await diagnosis_service.diagnose(
                    request.mission_id,
                    image_path
                )
                result['diagnosis'] = diag_result

            # 存入缓存
            result_cache[cache_key] = result

        task['results'].append({
            'image_path': image_path,
            'result': result
        })

    except Exception as e:
        task['errors'].append({
            'image_path': image_path,
            'error': str(e)
        })

    # 更新进度
    task['processed'] += 1
    task['progress'] = task['processed'] / task['total'] * 100
    task['updated_at'] = datetime.now().isoformat()


async def process_batch_task(task_id: str, request: BatchProcessRequest, user_id: str):
    """后台处理批量任务 - 支持并发和WebSocket推送"""
    task = batch_tasks[task_id]
    task['status'] = 'processing'
    task['updated_at'] = datetime.now().isoformat()

    # 推送开始消息
    await manager.send_task_progress(task_id, task, user_id)

    # 使用信号量控制并发数
    semaphore = asyncio.Semaphore(request.max_concurrent)

    async def process_with_semaphore(image_path: str):
        async with semaphore:
            await process_single_image(image_path, request, task)
            # 每5张推送一次进度（优化：减少推送频率）
            if task['processed'] % 5 == 0 or task['processed'] == task['total']:
                await manager.send_task_progress(task_id, task, user_id)

    # 并发处理所有图像
    await asyncio.gather(
        *[process_with_semaphore(path) for path in request.image_paths],
        return_exceptions=True
    )

    # 完成
    task['status'] = 'completed'
    task['updated_at'] = datetime.now().isoformat()

    # 推送完成消息
    await manager.send_task_complete(task_id, task, user_id)


@router.post("/process", response_model=dict)
async def create_batch_task(
    request: BatchProcessRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """
    创建批量处理任务（支持并发处理）
    """
    if not request.image_paths:
        raise HTTPException(status_code=400, detail="图像列表不能为空")

    if len(request.image_paths) > 500:
        raise HTTPException(status_code=400, detail="一次最多处理500张图像")

    # 创建任务
    task_id = str(uuid.uuid4())
    task = {
        'task_id': task_id,
        'mission_id': request.mission_id,
        'status': 'pending',
        'total': len(request.image_paths),
        'processed': 0,
        'progress': 0.0,
        'results': [],
        'errors': [],
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat()
    }

    batch_tasks[task_id] = task

    # 添加后台任务（传入user_id用于WebSocket推送）
    background_tasks.add_task(process_batch_task, task_id, request, current_user['user_id'])

    return {
        'task_id': task_id,
        'message': '批量处理任务已创建（并发处理+实时推送）',
        'total': len(request.image_paths),
        'max_concurrent': request.max_concurrent
    }


@router.get("/status/{task_id}", response_model=BatchTaskStatus)
async def get_batch_task_status(
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    获取批量任务状态
    """
    if task_id not in batch_tasks:
        raise HTTPException(status_code=404, detail="任务不存在")

    return batch_tasks[task_id]


@router.get("/tasks", response_model=List[BatchTaskStatus])
async def list_batch_tasks(
    current_user: dict = Depends(get_current_user)
):
    """
    获取所有批量任务
    """
    return list(batch_tasks.values())


@router.delete("/tasks/{task_id}")
async def delete_batch_task(
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    删除批量任务
    """
    if task_id not in batch_tasks:
        raise HTTPException(status_code=404, detail="任务不存在")

    del batch_tasks[task_id]
    return {"message": "任务已删除"}
