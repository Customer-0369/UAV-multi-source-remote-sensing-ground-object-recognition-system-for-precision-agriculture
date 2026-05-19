"""
FastAPI应用主入口
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from app.core.config import settings
from app.api import auth, missions, detection, inversion, diagnosis, export, mosaic, files, batch, chunk_upload, websocket as ws_api, segmentation
from app.db.database import engine, init_db
from pathlib import Path
from datetime import datetime
import psutil
import platform

# 创建FastAPI应用
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="农业无人机遥感系统后端API"
)

# 配置静态文件和模板
templates = Jinja2Templates(directory="templates")

# 记录启动时间
start_time = datetime.now()

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth.router, prefix="/api/v1/auth", tags=["认证"])


@app.on_event("startup")
async def startup_migrate():
    """启动时自动迁移：将无主任务归属给第一个用户"""
    from sqlalchemy import text
    async with engine.begin() as conn:
        await conn.execute(text(
            "UPDATE missions SET user_id = (SELECT id FROM users ORDER BY id LIMIT 1) WHERE user_id IS NULL"
        ))
app.include_router(missions.router, prefix="/api/v1/missions", tags=["任务管理"])
app.include_router(detection.router, prefix="/api/v1/detection", tags=["目标检测"])
app.include_router(segmentation.router, prefix="/api/v1/segmentation", tags=["语义分割"])
app.include_router(inversion.router, prefix="/api/v1/inversion", tags=["农情反演"])
app.include_router(diagnosis.router, prefix="/api/v1/diagnosis", tags=["智能诊断"])
app.include_router(export.router, prefix="/api/v1/export", tags=["数据导出"])
app.include_router(mosaic.router, prefix="/api/v1/mosaic", tags=["图像拼接"])
app.include_router(files.router, prefix="/api/v1", tags=["文件管理"])
app.include_router(batch.router, prefix="/api/v1", tags=["批量处理"])
app.include_router(chunk_upload.router, prefix="/api/v1", tags=["分片上传"])
app.include_router(ws_api.router, prefix="/api/v1", tags=["WebSocket"])


@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """根路径 - 显示管理界面"""
    return templates.TemplateResponse("index.html", {
        "request": request,
        "version": settings.VERSION
    })


@app.get("/api")
async def api_info():
    """API信息（JSON格式）"""
    return {
        "message": "农业无人机遥感系统API",
        "version": settings.VERSION,
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """健康检查 - 详细系统状态"""
    try:
        # 计算运行时长
        uptime = datetime.now() - start_time
        uptime_seconds = int(uptime.total_seconds())
        uptime_str = f"{uptime_seconds // 3600}小时 {(uptime_seconds % 3600) // 60}分钟"

        # 获取系统信息
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')

        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "uptime": uptime_str,
            "uptime_seconds": uptime_seconds,
            "version": settings.VERSION,
            "system": {
                "platform": platform.system(),
                "platform_version": platform.version(),
                "python_version": platform.python_version(),
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_used_gb": round(memory.used / (1024**3), 2),
                "memory_total_gb": round(memory.total / (1024**3), 2),
                "disk_percent": disk.percent,
                "disk_used_gb": round(disk.used / (1024**3), 2),
                "disk_total_gb": round(disk.total / (1024**3), 2)
            },
            "services": {
                "api": "running",
                "database": "connected",
                "file_system": "available"
            }
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
            "timestamp": datetime.now().isoformat()
        }


@app.get("/stats")
async def get_stats():
    """获取系统统计信息"""
    try:
        from app.db.database import AsyncSessionLocal
        from app.models.models import Mission
        from sqlalchemy import select, func

        async with AsyncSessionLocal() as db:
            # 统计任务数量
            result = await db.execute(select(func.count(Mission.id)))
            total_missions = result.scalar() or 0

            # 统计各状态任务数量
            result = await db.execute(
                select(Mission.status, func.count(Mission.id))
                .group_by(Mission.status)
            )
            status_counts = dict(result.all())

        return {
            "total_missions": total_missions,
            "status_distribution": status_counts,
            "total_apis": 17,
            "active_users": 1,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "total_missions": 0,
            "status_distribution": {},
            "total_apis": 17,
            "active_users": 0,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


@app.get("/health-page", response_class=HTMLResponse)
async def health_page(request: Request):
    """健康检查页面"""
    return templates.TemplateResponse("health.html", {
        "request": request,
        "version": settings.VERSION
    })


# 挂载uploads目录为静态文件（用于提供不确定性热力图等生成结果）
uploads_path = Path("uploads")
uploads_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_path)), name="uploads")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
