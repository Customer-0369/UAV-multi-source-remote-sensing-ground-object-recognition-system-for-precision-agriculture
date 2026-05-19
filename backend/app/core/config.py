"""
应用配置
"""

from pydantic_settings import BaseSettings
from typing import List
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """应用配置"""

    # 项目信息
    PROJECT_NAME: str = "农业无人机遥感系统"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    # CORS配置
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:5175",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "http://127.0.0.1:5175",
    ]

    # 数据库配置
    DATABASE_URL: str = f"sqlite+aiosqlite:///{(BACKEND_ROOT / 'agri_vision.db').as_posix()}"

    # JWT配置
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24小时

    # 数据集路径
    DATASET_ROOT: str = r"E:\AWS\Agriculture-Vision-2021"

    # 模型路径（使用绝对路径，避免CWD依赖）
    SEGMENTATION_MODEL_PATH: str = str(
        Path(__file__).resolve().parent.parent.parent / "models" / "v10_segmentation.onnx"
    )
    MC_DROPOUT_CHECKPOINT_PATH: str = str(
        BACKEND_ROOT.parent / "服务器数据" / "best_model_v10_full_epoch49_iou0.5474.pth"
    )
    MC_DROPOUT_SAMPLES: int = 10
    MC_DROPOUT_RATE: float = 0.1
    MC_DROPOUT_THRESHOLD: float = 0.5
    MC_DROPOUT_MIN_AREA: int = 100
    MC_DROPOUT_MAX_PAIRS: int = 3

    class Config:
        case_sensitive = True


settings = Settings()
