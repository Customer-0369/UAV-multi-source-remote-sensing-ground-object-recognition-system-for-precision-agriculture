"""
Pydantic数据模式定义
"""

from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime


# ============ 通用响应模式 ============

class ResponseModel(BaseModel):
    """统一响应模式"""
    code: int = 200
    message: str = "success"
    data: Optional[Any] = None


# ============ 用户相关 ============

class UserBase(BaseModel):
    username: str
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None


class UserCreate(UserBase):
    password: str


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(UserBase):
    id: int
    role: str
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ============ 任务相关 ============

LocationSource = Literal["filename_coords", "csv_metadata", "exif_gps", "none"]


class MissionMetadata(BaseModel):
    location_source: LocationSource = "none"
    csv_filename: Optional[str] = None
    has_geo_files: Optional[bool] = None


class MissionBase(BaseModel):
    mission_name: str
    location: Optional[str] = None
    crop_type: Optional[str] = None
    area_hectares: Optional[float] = None
    flight_date: Optional[datetime] = None
    mission_metadata: Optional[MissionMetadata] = None


class MissionCreate(MissionBase):
    pass


class MissionUpdate(BaseModel):
    mission_name: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None
    crop_type: Optional[str] = None
    area_hectares: Optional[float] = None
    flight_date: Optional[datetime] = None
    mission_metadata: Optional[MissionMetadata] = None


class MissionResponse(MissionBase):
    mission_id: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MissionListResponse(BaseModel):
    items: List[MissionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============ 检测相关 ============

class DetectionRequest(BaseModel):
    mission_id: str
    conf_threshold: float = 0.25
    enable_uncertainty: bool = False


class DetectionBox(BaseModel):
    detection_id: str
    class_name: str
    confidence: float
    bbox: List[float]  # [x1, y1, x2, y2]
    uncertainty: Optional[float] = None


class DetectionResultResponse(BaseModel):
    mission_id: str
    task_id: str
    status: str
    total_detections: int
    detections: List[DetectionBox]
    class_distribution: Dict[str, int]
    created_at: datetime
    completed_at: Optional[datetime] = None


# ============ 反演相关 ============

class IndexData(BaseModel):
    mean: float
    std: float
    min: float
    max: float


class Anomaly(BaseModel):
    anomaly_id: str
    location: List[float]  # [lon, lat]
    severity: str  # high, medium, low
    index_type: str
    value: float
    description: str


class InversionResultResponse(BaseModel):
    mission_id: str
    indices: Dict[str, IndexData]
    anomalies: List[Anomaly]


# ============ 诊断相关 ============

class PossibleCause(BaseModel):
    cause: str
    confidence: float
    evidence: List[str]
    recommendation: str


class DiagnosisAnomaly(BaseModel):
    anomaly_id: str
    location: List[float]
    severity: str
    possible_causes: List[PossibleCause]


class DiagnosisResultResponse(BaseModel):
    mission_id: str
    diagnosis_id: str
    overall_health: str
    health_score: float
    anomalies: List[DiagnosisAnomaly]
    recommendations: List[str]
    created_at: datetime
