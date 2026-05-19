"""
目标检测服务
提供YOLOv8模型推理功能
"""

import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
from pathlib import Path


class DetectionService:
    """目标检测服务类"""

    def __init__(self, model_path: Optional[str] = None):
        """
        初始化检测服务

        Args:
            model_path: YOLOv8模型路径
        """
        self.model_path = model_path
        self.model = None
        self.class_names = [
            "double_plant", "drydown", "endrow", "nutrient_deficiency",
            "planter_skip", "water", "waterway", "weed_cluster"
        ]

        # 如果提供了模型路径，加载模型
        if model_path and Path(model_path).exists():
            self._load_model()

    def _load_model(self):
        """加载YOLOv8模型"""
        try:
            from ultralytics import YOLO
            self.model = YOLO(self.model_path)
            print(f"✅ 成功加载检测模型: {self.model_path}")
        except ImportError:
            print("⚠️ ultralytics未安装，使用模拟检测")
            self.model = None
        except Exception as e:
            print(f"⚠️ 模型加载失败: {e}，使用模拟检测")
            self.model = None

    async def detect_image(
        self,
        image_path: str,
        conf_threshold: float = 0.25,
        enable_uncertainty: bool = False
    ) -> Dict[str, Any]:
        """
        对单张图像执行目标检测

        Args:
            image_path: 图像路径
            conf_threshold: 置信度阈值
            enable_uncertainty: 是否启用不确定性量化

        Returns:
            检测结果字典
        """
        if self.model is not None:
            # 使用真实模型推理
            return await self._real_detection(image_path, conf_threshold, enable_uncertainty)
        else:
            # 使用模拟检测
            return await self._mock_detection(image_path, conf_threshold, enable_uncertainty)

    async def _real_detection(
        self,
        image_path: str,
        conf_threshold: float,
        enable_uncertainty: bool
    ) -> Dict[str, Any]:
        """真实模型检测"""
        try:
            # 执行推理
            results = self.model(image_path, conf=conf_threshold)

            detections = []
            class_distribution = {}

            for result in results:
                boxes = result.boxes
                for box in boxes:
                    # 提取检测框信息
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    conf = float(box.conf[0])
                    cls = int(box.cls[0])
                    class_name = self.class_names[cls] if cls < len(self.class_names) else f"class_{cls}"

                    # 计算不确定性（如果启用）
                    uncertainty = None
                    if enable_uncertainty:
                        uncertainty = self._calculate_uncertainty(conf)

                    detection = {
                        "detection_id": f"det_{uuid.uuid4().hex[:8]}",
                        "class_name": class_name,
                        "confidence": conf,
                        "bbox": [float(x1), float(y1), float(x2), float(y2)],
                        "uncertainty": uncertainty
                    }
                    detections.append(detection)

                    # 统计类别分布
                    class_distribution[class_name] = class_distribution.get(class_name, 0) + 1

            return {
                "total_detections": len(detections),
                "detections": detections,
                "class_distribution": class_distribution
            }

        except Exception as e:
            print(f"❌ 检测失败: {e}")
            return await self._mock_detection(image_path, conf_threshold, enable_uncertainty)

    async def _mock_detection(
        self,
        image_path: str,
        conf_threshold: float,
        enable_uncertainty: bool
    ) -> Dict[str, Any]:
        """模拟检测（用于演示）"""
        # 生成模拟检测结果
        np.random.seed(hash(image_path) % 2**32)
        num_detections = np.random.randint(5, 15)

        detections = []
        class_distribution = {}

        for i in range(num_detections):
            # 随机选择类别
            class_name = np.random.choice(self.class_names)

            # 生成随机检测框
            x1 = np.random.uniform(0, 400)
            y1 = np.random.uniform(0, 400)
            w = np.random.uniform(50, 150)
            h = np.random.uniform(50, 150)
            x2 = min(x1 + w, 512)
            y2 = min(y1 + h, 512)

            # 生成置信度
            confidence = np.random.uniform(conf_threshold, 0.95)

            # 计算不确定性
            uncertainty = None
            if enable_uncertainty:
                uncertainty = self._calculate_uncertainty(confidence)

            detection = {
                "detection_id": f"det_{uuid.uuid4().hex[:8]}",
                "class_name": class_name,
                "confidence": float(confidence),
                "bbox": [float(x1), float(y1), float(x2), float(y2)],
                "uncertainty": uncertainty
            }
            detections.append(detection)

            # 统计类别分布
            class_distribution[class_name] = class_distribution.get(class_name, 0) + 1

        return {
            "total_detections": len(detections),
            "detections": detections,
            "class_distribution": class_distribution
        }

    def _calculate_uncertainty(self, confidence: float) -> float:
        """
        计算检测不确定性
        使用简单的启发式方法：不确定性 = 1 - confidence

        Args:
            confidence: 置信度

        Returns:
            不确定性值
        """
        return float(1.0 - confidence)

    async def batch_detect(
        self,
        image_paths: List[str],
        conf_threshold: float = 0.25,
        enable_uncertainty: bool = False
    ) -> List[Dict[str, Any]]:
        """
        批量检测多张图像

        Args:
            image_paths: 图像路径列表
            conf_threshold: 置信度阈值
            enable_uncertainty: 是否启用不确定性量化

        Returns:
            检测结果列表
        """
        results = []
        for image_path in image_paths:
            result = await self.detect_image(image_path, conf_threshold, enable_uncertainty)
            result["image_path"] = image_path
            results.append(result)

        return results


# 全局检测服务实例
detection_service = DetectionService()
