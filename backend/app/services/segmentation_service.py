"""
语义分割服务
提供V10模型（DeepLabV3+ EfficientNet-B2）ONNX推理功能
支持RGB+NIR 4通道输入，输出4类分割结果
"""

import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import uuid
from pathlib import Path
from PIL import Image
import cv2


class SegmentationService:
    """语义分割服务类"""

    # V10 4类映射
    CLASS_NAMES = [
        "background",
        "nutrient_deficiency",
        "drydown",
        "weed_cluster"
    ]

    # 归一化参数（与训练时一致）
    MEAN = np.array([0.485, 0.456, 0.406, 0.5], dtype=np.float32)
    STD = np.array([0.229, 0.224, 0.225, 0.25], dtype=np.float32)

    def __init__(self, model_path: Optional[str] = None):
        """
        初始化分割服务

        Args:
            model_path: ONNX模型路径
        """
        self.model_path = model_path
        self.session = None

        # 如果提供了模型路径，加载模型
        if model_path and Path(model_path).exists():
            self._load_model()

    def _load_model(self):
        """加载ONNX模型"""
        try:
            import onnxruntime as ort
            self.session = ort.InferenceSession(
                self.model_path,
                providers=['CUDAExecutionProvider', 'CPUExecutionProvider']
            )
            print(f"✅ 成功加载分割模型: {self.model_path}")
            print(f"   - 输入: {self.session.get_inputs()[0].name}, shape: {self.session.get_inputs()[0].shape}")
            print(f"   - 输出: {self.session.get_outputs()[0].name}, shape: {self.session.get_outputs()[0].shape}")
        except ImportError:
            print("⚠️ onnxruntime未安装，使用模拟分割")
            self.session = None
        except Exception as e:
            print(f"⚠️ 模型加载失败: {e}，使用模拟分割")
            self.session = None

    def _preprocess(
        self,
        rgb_image: np.ndarray,
        nir_image: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """
        预处理图像

        Args:
            rgb_image: RGB图像 [H, W, 3]，值域 [0, 255]
            nir_image: NIR图像 [H, W]，值域 [0, 255]

        Returns:
            预处理后的图像 [1, 4, H, W]
        """
        # 调整尺寸到512x512
        rgb_resized = cv2.resize(rgb_image, (512, 512), interpolation=cv2.INTER_LINEAR)

        if nir_image is not None:
            nir_resized = cv2.resize(nir_image, (512, 512), interpolation=cv2.INTER_LINEAR)
        else:
            raise ValueError("NIR图像缺失，模型需要RGB+NIR 4通道输入才能正确推理")

        # 归一化到 [0, 1]
        rgb_norm = rgb_resized.astype(np.float32) / 255.0
        nir_norm = nir_resized.astype(np.float32) / 255.0

        # 合并为4通道 [H, W, 4]
        image_4ch = np.concatenate([rgb_norm, nir_norm[:, :, np.newaxis]], axis=2)

        # 标准化
        image_4ch = (image_4ch - self.MEAN) / self.STD

        # 转换为 [1, 4, H, W]
        image_tensor = np.transpose(image_4ch, (2, 0, 1))[np.newaxis, ...]

        return image_tensor.astype(np.float32)

    def _postprocess(
        self,
        output: np.ndarray,
        original_size: Tuple[int, int]
    ) -> np.ndarray:
        """
        后处理模型输出

        Args:
            output: 模型输出 [1, 4, 512, 512]
            original_size: 原始图像尺寸 (H, W)

        Returns:
            分割掩码 [H, W]，值为类别索引
        """
        # Softmax + Argmax
        logits = output[0]  # [4, 512, 512]
        probs = self._softmax(logits, axis=0)
        mask = np.argmax(probs, axis=0)  # [512, 512]

        # 调整回原始尺寸
        if original_size != (512, 512):
            mask = cv2.resize(
                mask.astype(np.uint8),
                (original_size[1], original_size[0]),
                interpolation=cv2.INTER_NEAREST
            )

        return mask

    def _softmax(self, x: np.ndarray, axis: int = 0) -> np.ndarray:
        """Softmax函数"""
        exp_x = np.exp(x - np.max(x, axis=axis, keepdims=True))
        return exp_x / np.sum(exp_x, axis=axis, keepdims=True)

    async def segment_image(
        self,
        rgb_path: str,
        nir_path: Optional[str] = None,
        return_mask: bool = False
    ) -> Dict[str, Any]:
        """
        对单张图像执行语义分割

        Args:
            rgb_path: RGB图像路径
            nir_path: NIR图像路径（可选）
            return_mask: 是否返回完整掩码

        Returns:
            分割结果字典
        """
        if self.session is not None:
            return await self._real_segmentation(rgb_path, nir_path, return_mask)
        else:
            # 模型未加载，返回mock并标记
            result = await self._mock_segmentation(rgb_path, return_mask)
            result["is_mock"] = True
            return result

    async def _real_segmentation(
        self,
        rgb_path: str,
        nir_path: Optional[str],
        return_mask: bool
    ) -> Dict[str, Any]:
        """真实模型分割"""
        try:
            # 加载图像
            rgb_image = np.array(Image.open(rgb_path).convert('RGB'))
            original_size = rgb_image.shape[:2]

            nir_image = None
            if nir_path and Path(nir_path).exists():
                nir_image = np.array(Image.open(nir_path).convert('L'))

            # 预处理
            input_tensor = self._preprocess(rgb_image, nir_image)

            # 推理
            input_name = self.session.get_inputs()[0].name
            output = self.session.run(None, {input_name: input_tensor})[0]

            # 后处理
            mask = self._postprocess(output, original_size)

            # 统计类别分布
            class_distribution = self._compute_class_distribution(mask)

            # 检测异常区域
            anomalies = self._detect_anomalies(mask, class_distribution)

            result = {
                "segmentation_id": f"seg_{uuid.uuid4().hex[:8]}",
                "class_distribution": class_distribution,
                "anomalies": anomalies,
                "total_pixels": int(mask.size),
                "image_size": original_size,
                "is_mock": False
            }

            if return_mask:
                result["mask"] = mask.tolist()

            return result

        except Exception as e:
            print(f"❌ 分割失败: {e}")
            raise RuntimeError(f"分割推理失败: {e}")

    async def _mock_segmentation(
        self,
        rgb_path: str,
        return_mask: bool
    ) -> Dict[str, Any]:
        """模拟分割（用于演示）"""
        # 生成模拟分割结果
        np.random.seed(hash(rgb_path) % 2**32)

        # 模拟类别分布（像素百分比）
        class_distribution = {
            "background": float(np.random.uniform(0.60, 0.80)),
            "nutrient_deficiency": float(np.random.uniform(0.05, 0.15)),
            "drydown": float(np.random.uniform(0.05, 0.15)),
            "weed_cluster": float(np.random.uniform(0.02, 0.10))
        }

        # 归一化到1.0
        total = sum(class_distribution.values())
        class_distribution = {k: v/total for k, v in class_distribution.items()}

        # 生成模拟异常
        anomalies = []
        for class_name in ["nutrient_deficiency", "drydown", "weed_cluster"]:
            if class_distribution[class_name] > 0.10:
                anomaly = {
                    "anomaly_id": f"anom_{uuid.uuid4().hex[:8]}",
                    "class_name": class_name,
                    "severity": "medium" if class_distribution[class_name] > 0.15 else "low",
                    "area_ratio": float(class_distribution[class_name]),
                    "location": [
                        float(np.random.uniform(113.0, 114.0)),
                        float(np.random.uniform(22.0, 23.0))
                    ]
                }
                anomalies.append(anomaly)

        result = {
            "segmentation_id": f"seg_{uuid.uuid4().hex[:8]}",
            "class_distribution": class_distribution,
            "anomalies": anomalies,
            "total_pixels": 512 * 512,
            "image_size": (512, 512),
            "is_mock": True
        }

        if return_mask:
            # 生成模拟掩码
            mask = np.zeros((512, 512), dtype=np.uint8)
            for i, (class_name, ratio) in enumerate(class_distribution.items()):
                num_pixels = int(512 * 512 * ratio)
                indices = np.random.choice(512 * 512, num_pixels, replace=False)
                mask.flat[indices] = i
            result["mask"] = mask.tolist()

        return result

    def _compute_class_distribution(self, mask: np.ndarray) -> Dict[str, float]:
        """计算类别分布"""
        total_pixels = mask.size
        counts = np.bincount(mask.ravel(), minlength=len(self.CLASS_NAMES))
        return {
            name: float(counts[i] / total_pixels)
            for i, name in enumerate(self.CLASS_NAMES)
        }

    def _detect_anomalies(
        self,
        mask: np.ndarray,
        class_distribution: Dict[str, float]
    ) -> List[Dict[str, Any]]:
        """检测异常区域"""
        anomalies = []

        # 对非背景类别检测异常
        for i, class_name in enumerate(self.CLASS_NAMES[1:], start=1):
            ratio = class_distribution[class_name]

            # 如果某类别占比超过阈值，标记为异常
            threshold = 0.10 if class_name == "weed_cluster" else 0.15

            if ratio > threshold:
                # 查找该类别的连通区域
                binary_mask = (mask == i).astype(np.uint8)
                contours, _ = cv2.findContours(
                    binary_mask,
                    cv2.RETR_EXTERNAL,
                    cv2.CHAIN_APPROX_SIMPLE
                )

                # 只保留较大的区域
                for contour in contours:
                    area = cv2.contourArea(contour)
                    if area > 1000:  # 最小面积阈值
                        # 计算中心点
                        M = cv2.moments(contour)
                        if M["m00"] > 0:
                            cx = int(M["m10"] / M["m00"])
                            cy = int(M["m01"] / M["m00"])

                            # 模拟经纬度
                            location = [
                                113.0 + cx / mask.shape[1],
                                22.0 + cy / mask.shape[0]
                            ]

                            severity = "high" if ratio > 0.20 else "medium" if ratio > threshold * 1.5 else "low"

                            anomaly = {
                                "anomaly_id": f"anom_{uuid.uuid4().hex[:8]}",
                                "class_name": class_name,
                                "severity": severity,
                                "area_ratio": float(ratio),
                                "location": location,
                                "contour_area": float(area)
                            }
                            anomalies.append(anomaly)

        return anomalies

    async def batch_segment(
        self,
        image_paths: List[Tuple[str, Optional[str]]],
        return_masks: bool = False
    ) -> List[Dict[str, Any]]:
        """
        批量分割多张图像

        Args:
            image_paths: 图像路径列表 [(rgb_path, nir_path), ...]
            return_masks: 是否返回掩码

        Returns:
            分割结果列表
        """
        results = []
        for rgb_path, nir_path in image_paths:
            result = await self.segment_image(rgb_path, nir_path, return_masks)
            result["rgb_path"] = rgb_path
            result["nir_path"] = nir_path
            results.append(result)

        return results


# 全局分割服务实例（从配置加载模型路径）
def _create_segmentation_service():
    try:
        from app.core.config import settings
        model_path = settings.SEGMENTATION_MODEL_PATH
        return SegmentationService(model_path=model_path)
    except Exception:
        return SegmentationService()


segmentation_service = _create_segmentation_service()
