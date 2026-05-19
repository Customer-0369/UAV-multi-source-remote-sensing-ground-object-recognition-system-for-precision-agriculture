"""
MC Dropout 不确定性分析服务
在现有 ONNX 分割主链路之外，补充 PyTorch V10 权重的 T=10 采样、热力图与 ROI 提取能力。
"""

from __future__ import annotations

import sys
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

from app.core.config import settings
from app.services.file_service import file_service
from app.services.segmentation_service import segmentation_service


REPO_ROOT = Path(__file__).resolve().parents[3]
MODEL_TRAINING_ROOT = REPO_ROOT / "model_training"
UNCERTAINTY_ROOT = REPO_ROOT / "uncertainty_quantification"

for candidate in (REPO_ROOT, MODEL_TRAINING_ROOT, UNCERTAINTY_ROOT):
    candidate_str = str(candidate)
    if candidate_str not in sys.path:
        sys.path.append(candidate_str)


try:
    import torch
    from models import create_model
    from uncertainty_quantification.mc_dropout import DropoutInjector, MCDropoutWrapper
except Exception:  # pragma: no cover - 按需降级
    torch = None
    create_model = None
    DropoutInjector = None
    MCDropoutWrapper = None


class MCDropoutService:
    """基于 V10 PyTorch 权重的 MC Dropout 旁路分析服务。"""

    CLASS_NAMES = SegmentationService_CLASS_NAMES = segmentation_service.CLASS_NAMES

    def __init__(self):
        self.device = self._select_device()
        self.checkpoint_path = Path(settings.MC_DROPOUT_CHECKPOINT_PATH)
        self.n_samples = settings.MC_DROPOUT_SAMPLES
        self.dropout_rate = settings.MC_DROPOUT_RATE
        self.threshold = settings.MC_DROPOUT_THRESHOLD
        self.min_area = settings.MC_DROPOUT_MIN_AREA
        self.max_pairs = settings.MC_DROPOUT_MAX_PAIRS
        self._model = None
        self._wrapper = None
        self._load_error: Optional[str] = None

    def _select_device(self) -> str:
        if torch is not None and torch.cuda.is_available():
            return "cuda"
        return "cpu"

    def is_available(self) -> Tuple[bool, Optional[str]]:
        if torch is None or create_model is None or DropoutInjector is None or MCDropoutWrapper is None:
            return False, "PyTorch 或 MC Dropout 依赖未安装，无法启用不确定性分析。"
        if not self.checkpoint_path.exists():
            return False, f"未找到 V10 权重文件: {self.checkpoint_path}"
        try:
            self._ensure_model_loaded()
        except Exception as exc:  # pragma: no cover - 运行期兜底
            self._load_error = str(exc)
            return False, f"MC Dropout 模型加载失败: {exc}"
        return True, None

    def _ensure_model_loaded(self) -> None:
        if self._wrapper is not None:
            return
        if torch is None or create_model is None or DropoutInjector is None or MCDropoutWrapper is None:
            raise RuntimeError("PyTorch 或 MC Dropout 依赖不可用")
        if not self.checkpoint_path.exists():
            raise FileNotFoundError(f"未找到权重文件: {self.checkpoint_path}")

        model = create_model(
            model_name="deeplabv3+",
            encoder_name="efficientnet-b2",
            encoder_weights=None,
            in_channels=4,
            num_classes=4
        )

        checkpoint = torch.load(self.checkpoint_path, map_location=self.device, weights_only=False)
        state_dict = checkpoint.get("model_state_dict") if isinstance(checkpoint, dict) else checkpoint
        if not state_dict:
            raise RuntimeError("权重文件中缺少 model_state_dict")

        model.load_state_dict(state_dict)
        model = DropoutInjector.inject_dropout(model, dropout_rate=self.dropout_rate)
        model.eval()

        self._model = model
        self._wrapper = MCDropoutWrapper(
            model=model,
            n_samples=self.n_samples,
            dropout_rate=self.dropout_rate,
            device=self.device
        )

    async def analyze_mission(
        self,
        mission_id: str,
        image_pairs: List[Tuple[str, str]]
    ) -> Dict[str, Any]:
        available, error = self.is_available()
        if not available:
            raise RuntimeError(error or "MC Dropout 服务不可用")

        limited_pairs = image_pairs[: self.max_pairs]
        per_image_results: List[Dict[str, Any]] = []
        all_rois: List[Dict[str, Any]] = []
        uncertainty_means: List[float] = []
        entropy_means: List[float] = []

        for index, (rgb_path, nir_path) in enumerate(limited_pairs):
            image_result = await self.analyze_image_pair(mission_id, rgb_path, nir_path, index)
            per_image_results.append(image_result)
            all_rois.extend(image_result.get("rois", []))
            stats = image_result.get("uncertainty_stats", {})
            if "mean_std" in stats:
                uncertainty_means.append(float(stats["mean_std"]))
            if "mean_entropy" in stats:
                entropy_means.append(float(stats["mean_entropy"]))

        all_rois.sort(key=lambda item: item.get("priority_score", item.get("mean_uncertainty", 0.0)), reverse=True)
        for rank, roi in enumerate(all_rois, start=1):
            roi["priority"] = rank

        summary = {
            "enabled": True,
            "mode": "mc_dropout",
            "device": self.device,
            "n_samples": self.n_samples,
            "dropout_rate": self.dropout_rate,
            "threshold": self.threshold,
            "min_area": self.min_area,
            "checkpoint_path": str(self.checkpoint_path),
            "image_count": len(per_image_results),
            "per_image": per_image_results,
            "roi_count": len(all_rois),
            "top_rois": all_rois[:20],
            "summary": {
                "mean_std": float(np.mean(uncertainty_means)) if uncertainty_means else 0.0,
                "mean_entropy": float(np.mean(entropy_means)) if entropy_means else 0.0,
                "max_roi_uncertainty": float(max((roi.get("max_uncertainty", 0.0) for roi in all_rois), default=0.0)),
            },
            "warnings": []
        }

        if len(image_pairs) > len(limited_pairs):
            summary["warnings"].append(
                f"MC Dropout 为控制推理开销仅分析前 {len(limited_pairs)} 组图像。"
            )

        return summary

    async def analyze_image_pair(
        self,
        mission_id: str,
        rgb_path: str,
        nir_path: str,
        image_index: int = 0
    ) -> Dict[str, Any]:
        self._ensure_model_loaded()
        if torch is None:
            raise RuntimeError("PyTorch 不可用")

        rgb_image = np.array(Image.open(rgb_path).convert("RGB"))
        nir_image = np.array(Image.open(nir_path).convert("L"))
        original_h, original_w = rgb_image.shape[:2]

        input_tensor_np = segmentation_service._preprocess(rgb_image, nir_image)
        input_tensor = torch.from_numpy(input_tensor_np).to(self.device)

        result = self._wrapper.predict_with_uncertainty(input_tensor)
        mean_probs = result["mean"][0].numpy()
        std_map_small = result["std"][0].mean(dim=0).numpy()
        entropy_map_small = result["entropy"][0].numpy()

        mask_small = np.argmax(mean_probs, axis=0).astype(np.uint8)
        mask = cv2.resize(mask_small, (original_w, original_h), interpolation=cv2.INTER_NEAREST)
        std_map = cv2.resize(std_map_small.astype(np.float32), (original_w, original_h), interpolation=cv2.INTER_LINEAR)
        entropy_map = cv2.resize(entropy_map_small.astype(np.float32), (original_w, original_h), interpolation=cv2.INTER_LINEAR)

        normalized_std = self._normalize_map(std_map)
        normalized_entropy = self._normalize_map(entropy_map)
        roi_list = self._extract_rois(normalized_std, original_w, original_h)

        image_stem = Path(rgb_path).stem
        image_tag = f"{mission_id}_{image_index:02d}_{image_stem}"
        std_heatmap_path, overlay_path, roi_overlay_path = self._save_visualizations(
            mission_id=mission_id,
            image_tag=image_tag,
            rgb_image=rgb_image,
            normalized_std=normalized_std,
            roi_list=roi_list
        )

        class_distribution = self._compute_class_distribution(mask)

        return {
            "image_index": image_index,
            "rgb_path": rgb_path,
            "nir_path": nir_path,
            "image_name": Path(rgb_path).name,
            "image_size": [original_h, original_w],
            "class_distribution": class_distribution,
            "uncertainty_stats": {
                "mean_std": float(normalized_std.mean()),
                "max_std": float(normalized_std.max()),
                "mean_entropy": float(normalized_entropy.mean()),
                "max_entropy": float(normalized_entropy.max())
            },
            "visualizations": {
                "std_heatmap": std_heatmap_path,
                "std_overlay": overlay_path,
                "roi_overlay": roi_overlay_path
            },
            "rois": roi_list,
            "roi_count": len(roi_list)
        }

    def _extract_rois(self, normalized_std: np.ndarray, width: int, height: int) -> List[Dict[str, Any]]:
        binary_mask = (normalized_std > self.threshold).astype(np.uint8)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        binary_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_CLOSE, kernel)

        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(binary_mask, connectivity=8)
        rois: List[Dict[str, Any]] = []

        for label in range(1, num_labels):
            area = int(stats[label, cv2.CC_STAT_AREA])
            if area < self.min_area:
                continue

            x = int(stats[label, cv2.CC_STAT_LEFT])
            y = int(stats[label, cv2.CC_STAT_TOP])
            w = int(stats[label, cv2.CC_STAT_WIDTH])
            h = int(stats[label, cv2.CC_STAT_HEIGHT])
            x2 = min(x + w, width)
            y2 = min(y + h, height)

            region_mask = labels == label
            region_uncertainty = normalized_std[region_mask]
            centroid_x, centroid_y = centroids[label]

            rois.append({
                "roi_id": f"roi_{uuid.uuid4().hex[:8]}",
                "bbox": [x, y, x2, y2],
                "area": area,
                "mean_uncertainty": float(region_uncertainty.mean()),
                "max_uncertainty": float(region_uncertainty.max()),
                "centroid": [float(centroid_x), float(centroid_y)],
                "area_ratio": float(area / float(width * height)),
                "priority_score": float(region_uncertainty.mean())
            })

        rois.sort(key=lambda item: item["priority_score"], reverse=True)
        for rank, roi in enumerate(rois, start=1):
            roi["priority"] = rank

        return rois

    def _save_visualizations(
        self,
        mission_id: str,
        image_tag: str,
        rgb_image: np.ndarray,
        normalized_std: np.ndarray,
        roi_list: List[Dict[str, Any]]
    ) -> Tuple[str, str, str]:
        result_dir = file_service.upload_dir / "results" / "detection"
        result_dir.mkdir(parents=True, exist_ok=True)

        heatmap_uint8 = np.clip(normalized_std * 255.0, 0, 255).astype(np.uint8)
        heatmap_bgr = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
        heatmap_rgb = cv2.cvtColor(heatmap_bgr, cv2.COLOR_BGR2RGB)
        overlay = cv2.addWeighted(rgb_image, 0.6, heatmap_rgb, 0.4, 0)

        roi_overlay = overlay.copy()
        for roi in roi_list:
            x1, y1, x2, y2 = roi["bbox"]
            cv2.rectangle(roi_overlay, (x1, y1), (x2, y2), (255, 255, 0), 2)
            cv2.putText(
                roi_overlay,
                f"ROI-{roi['priority']}",
                (x1, max(18, y1 - 6)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 0),
                2,
                cv2.LINE_AA
            )

        heatmap_path = result_dir / f"{image_tag}_uncertainty_heatmap.png"
        overlay_path = result_dir / f"{image_tag}_uncertainty_overlay.png"
        roi_overlay_path = result_dir / f"{image_tag}_roi_overlay.png"

        Image.fromarray(heatmap_rgb).save(heatmap_path)
        Image.fromarray(overlay).save(overlay_path)
        Image.fromarray(roi_overlay).save(roi_overlay_path)

        # 返回可通过 /uploads/... 访问的URL路径
        def _to_url(p: Path) -> str:
            rel = p.relative_to(file_service.upload_dir)
            return "/uploads/" + str(rel).replace("\\", "/")

        return _to_url(heatmap_path), _to_url(overlay_path), _to_url(roi_overlay_path)

    def _normalize_map(self, values: np.ndarray) -> np.ndarray:
        values = values.astype(np.float32)
        min_value = float(values.min())
        max_value = float(values.max())
        if max_value - min_value < 1e-10:
            return np.zeros_like(values, dtype=np.float32)
        return (values - min_value) / (max_value - min_value + 1e-10)

    def _compute_class_distribution(self, mask: np.ndarray) -> Dict[str, float]:
        total_pixels = mask.size
        counts = np.bincount(mask.ravel(), minlength=len(self.CLASS_NAMES))
        return {
            class_name: float(counts[index] / total_pixels)
            for index, class_name in enumerate(self.CLASS_NAMES)
        }


mc_dropout_service = MCDropoutService()
