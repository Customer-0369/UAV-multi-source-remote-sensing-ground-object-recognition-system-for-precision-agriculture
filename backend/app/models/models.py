"""
数据库模型定义
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()


class User(Base):
    """用户模型"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    role = Column(String(20), default="user")  # admin, user
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Mission(Base):
    """飞行任务模型"""
    __tablename__ = "missions"

    id = Column(Integer, primary_key=True, index=True)
    mission_id = Column(String(50), unique=True, index=True, nullable=False)
    mission_name = Column(String(200), nullable=False)
    location = Column(String(200))
    crop_type = Column(String(50))
    area_hectares = Column(Float)
    flight_date = Column(DateTime)
    status = Column(String(20), default="created")  # created, processing, completed, failed
    user_id = Column(Integer)
    mission_metadata = Column(JSON)  # 存储额外信息
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DetectionResult(Base):
    """检测结果模型"""
    __tablename__ = "detection_results"

    id = Column(Integer, primary_key=True, index=True)
    mission_id = Column(String(50), index=True, nullable=False)
    task_id = Column(String(50), unique=True, index=True)
    status = Column(String(20), default="pending")  # pending, processing, completed, failed
    total_detections = Column(Integer, default=0)
    class_distribution = Column(JSON)  # 类别分布统计
    result_data = Column(JSON)  # 检测结果详情
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)


class InversionResult(Base):
    """反演结果模型"""
    __tablename__ = "inversion_results"

    id = Column(Integer, primary_key=True, index=True)
    mission_id = Column(String(50), index=True, nullable=False)
    indices = Column(JSON)  # NDVI, EVI, SAVI等指数
    anomalies = Column(JSON)  # 异常区域
    statistics = Column(JSON)  # 统计信息
    created_at = Column(DateTime, default=datetime.utcnow)


class DiagnosisResult(Base):
    """诊断结果模型"""
    __tablename__ = "diagnosis_results"

    id = Column(Integer, primary_key=True, index=True)
    mission_id = Column(String(50), index=True, nullable=False)
    diagnosis_id = Column(String(50), unique=True, index=True)
    overall_health = Column(String(20))  # excellent, good, fair, poor
    health_score = Column(Float)
    anomalies = Column(JSON)  # 异常详情
    recommendations = Column(JSON)  # 建议列表
    created_at = Column(DateTime, default=datetime.utcnow)
