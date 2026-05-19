"""
农情反演服务
提供多光谱指数计算和长势分析功能
"""

import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import uuid
from pathlib import Path
from PIL import Image


class InversionService:
    """农情反演服务类"""

    def __init__(self):
        """初始化反演服务"""
        self.supported_indices = ["ndvi", "evi2", "savi", "gndvi", "ndre"]
        self.index_ranges = {
            "ndvi": (-1.0, 1.0),
            "evi2": (-1.0, 1.0),
            "savi": (-1.0, 1.5),
            "gndvi": (-1.0, 1.0),
            "ndre": (-1.0, 1.0),
            "exg": (-1.0, 2.0),
            "vari": (-1.0, 1.0),
            "gli": (-1.0, 1.0)
        }

    async def calculate_indices(
        self,
        rgb_path: str,
        nir_path: Optional[str] = None
    ) -> Dict[str, Dict[str, float]]:
        """
        计算多光谱植被指数

        Args:
            rgb_path: RGB图像路径
            nir_path: NIR图像路径（可选）

        Returns:
            各指数的统计信息
        """
        try:
            rgb_image = np.array(Image.open(rgb_path).convert("RGB"))

            if nir_path and Path(nir_path).exists():
                nir_image = np.array(Image.open(nir_path))
                return await self._calculate_with_nir(rgb_image, nir_image)
            else:
                return await self._calculate_without_nir(rgb_image)

        except Exception as e:
            print(f"❌ 指数计算失败: {e}")
            raise RuntimeError(f"指数计算失败: {e}")

    def _normalize_band(self, band: np.ndarray) -> np.ndarray:
        """将单波段图像按位深归一化到 [0, 1]，保留波段间的相对强度关系。

        注意：此方法仅用于单波段独立展示或 RGB 可见光指数计算。
        对于需要保留波段间相对关系的 NDVI/EVI2 等指数，应使用
        _normalize_band_for_ratio() 方法，确保 RGB 和 NIR 使用相同的缩放基准。
        """
        if band.ndim == 3:
            band = band[:, :, 0]

        band = band.astype(np.float32)
        valid = band[np.isfinite(band)]
        if valid.size == 0:
            raise ValueError("图像波段没有有效像素")

        max_value = float(np.max(valid))
        min_value = float(np.min(valid))

        if max_value <= 1.0 and min_value >= 0.0:
            return np.clip(band, 0.0, 1.0)

        lower = float(np.percentile(valid, 1))
        upper = float(np.percentile(valid, 99))

        if upper <= lower:
            if max_value <= min_value:
                return np.zeros_like(band, dtype=np.float32)
            lower = min_value
            upper = max_value

        normalized = (band - lower) / (upper - lower)
        return np.clip(normalized, 0.0, 1.0)

    def _normalize_band_for_ratio(self, band: np.ndarray, bit_depth: int) -> np.ndarray:
        """按固定位深将波段归一化到 [0, 1]，保留波段间的相对强度关系。

        NDVI/EVI2 等比值指数要求 NIR 和 Red 使用相同的缩放基准，否则
        逐波段独立拉伸会破坏波段间的相对关系，导致指数系统性偏低。

        Args:
            band: 原始波段数组
            bit_depth: 图像位深（8 或 16）
        """
        if band.ndim == 3:
            band = band[:, :, 0]

        band = band.astype(np.float32)
        max_val = float(2 ** bit_depth - 1)
        return np.clip(band / max_val, 0.0, 1.0)

    def _detect_bit_depth(self, band: np.ndarray) -> int:
        """根据像素最大值推断图像位深（8 或 16）。"""
        if band.ndim == 3:
            band = band[:, :, 0]
        max_val = int(np.max(band))
        if max_val > 255:
            return 16
        return 8

    async def _calculate_with_nir(
        self,
        rgb: np.ndarray,
        nir: np.ndarray
    ) -> Dict[str, Dict[str, float]]:
        """使用NIR波段计算指数。

        RGB 和 NIR 必须使用相同的位深基准归一化，才能保留波段间的相对强度关系，
        否则 NDVI/EVI2 等比值指数会因为逐波段独立拉伸而系统性偏低。
        """
        rgb_bit_depth = self._detect_bit_depth(rgb[:, :, 0])
        nir_bit_depth = self._detect_bit_depth(nir)

        red = self._normalize_band_for_ratio(rgb[:, :, 0], rgb_bit_depth)
        green = self._normalize_band_for_ratio(rgb[:, :, 1], rgb_bit_depth)
        nir_band = self._normalize_band_for_ratio(nir, nir_bit_depth)

        if nir_band.shape != red.shape:
            from PIL import Image
            nir_band = np.array(
                Image.fromarray((nir_band * 65535).astype(np.uint16)).resize(
                    (red.shape[1], red.shape[0]),
                    Image.Resampling.BILINEAR
                )
            ).astype(np.float32) / 65535.0

        indices = {}

        # NDVI = (NIR - Red) / (NIR + Red)
        ndvi = self._safe_divide(nir_band - red, nir_band + red)
        vegetation_mask = self._build_vegetation_mask(ndvi)
        indices["ndvi"] = self._calculate_stats(ndvi, "ndvi", vegetation_mask)

        # EVI2 = 2.5 * (NIR - Red) / (NIR + 2.4 * Red + 1)
        evi2 = 2.5 * self._safe_divide(
            nir_band - red,
            nir_band + 2.4 * red + 1
        )
        indices["evi2"] = self._calculate_stats(evi2, "evi2", vegetation_mask)

        # SAVI = ((NIR - Red) / (NIR + Red + L)) * (1 + L), L=0.5
        L = 0.5
        savi = self._safe_divide(nir_band - red, nir_band + red + L) * (1 + L)
        indices["savi"] = self._calculate_stats(savi, "savi", vegetation_mask)

        # GNDVI = (NIR - Green) / (NIR + Green)
        gndvi = self._safe_divide(nir_band - green, nir_band + green)
        indices["gndvi"] = self._calculate_stats(gndvi, "gndvi", vegetation_mask)

        # NDRE (需要红边波段，这里用NIR近似)
        ndre = self._safe_divide(nir_band - red, nir_band + red) * 0.8
        indices["ndre"] = self._calculate_stats(ndre, "ndre", vegetation_mask)

        return indices

    async def _calculate_without_nir(self, rgb: np.ndarray) -> Dict[str, Dict[str, float]]:
        """仅使用RGB计算可见光指数"""
        red = self._normalize_band(rgb[:, :, 0])
        green = self._normalize_band(rgb[:, :, 1])
        blue = self._normalize_band(rgb[:, :, 2])

        indices = {}

        # ExG = 2*Green - Red - Blue (超绿指数)
        exg = 2 * green - red - blue
        indices["exg"] = self._calculate_stats(exg, "exg")

        # VARI = (Green - Red) / (Green + Red - Blue)
        vari = self._safe_divide(green - red, green + red - blue)
        indices["vari"] = self._calculate_stats(vari, "vari")

        # GLI = (2*Green - Red - Blue) / (2*Green + Red + Blue)
        gli = self._safe_divide(2 * green - red - blue, 2 * green + red + blue)
        indices["gli"] = self._calculate_stats(gli, "gli")

        return indices

    def _safe_divide(self, numerator: np.ndarray, denominator: np.ndarray) -> np.ndarray:
        """安全除法，避免极小分母和除零"""
        result = np.zeros_like(numerator, dtype=float)
        finite_mask = np.isfinite(numerator) & np.isfinite(denominator)
        stable_mask = finite_mask & (np.abs(denominator) > 1e-6)
        result[stable_mask] = numerator[stable_mask] / denominator[stable_mask]
        return result

    def _build_vegetation_mask(self, ndvi: np.ndarray) -> np.ndarray:
        """提取植被响应像素用于统计。

        Agriculture-Vision 数据集的 NIR 是 uint8 编码值，NDVI 天然偏低
        （数据集均值约 0.03，p90 约 0.18），不能用遥感绝对阈值过滤。
        改为取 NDVI > 数据自身中位数的像素，保证统计始终覆盖约 50% 的像素，
        代表图像中相对植被响应较强的区域。
        """
        valid_ndvi = ndvi[np.isfinite(ndvi)]
        if valid_ndvi.size == 0:
            return np.zeros_like(ndvi, dtype=bool)

        # 用数据自身中位数作为阈值，不依赖绝对值
        median_threshold = float(np.median(valid_ndvi))
        return np.isfinite(ndvi) & (ndvi >= median_threshold)

    def _filter_index_values(
        self,
        data: np.ndarray,
        index_name: Optional[str] = None,
        mask: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """过滤非有限值和超出合理范围的异常值"""
        if mask is not None:
            data = data[np.asarray(mask, dtype=bool)]

        valid_data = data[np.isfinite(data)]

        if len(valid_data) == 0:
            return valid_data

        if index_name and index_name in self.index_ranges:
            min_allowed, max_allowed = self.index_ranges[index_name]
            valid_data = valid_data[(valid_data >= min_allowed) & (valid_data <= max_allowed)]

        return valid_data

    def _calculate_stats(
        self,
        data: np.ndarray,
        index_name: Optional[str] = None,
        mask: Optional[np.ndarray] = None
    ) -> Dict[str, float]:
        """计算统计信息，包含分位数供诊断服务做相对评分。"""
        valid_data = self._filter_index_values(data, index_name, mask)
        total_pixels = int(data.size)
        valid_pixels = int(len(valid_data))

        if valid_pixels == 0:
            return {
                "mean": 0.0,
                "std": 0.0,
                "min": 0.0,
                "max": 0.0,
                "p25": 0.0,
                "p75": 0.0,
                "valid_pixels": 0,
                "total_pixels": total_pixels,
                "coverage": 0.0
            }

        return {
            "mean": float(np.mean(valid_data)),
            "std": float(np.std(valid_data)),
            "min": float(np.min(valid_data)),
            "max": float(np.max(valid_data)),
            "p25": float(np.percentile(valid_data, 25)),
            "p75": float(np.percentile(valid_data, 75)),
            "valid_pixels": valid_pixels,
            "total_pixels": total_pixels,
            "coverage": float(valid_pixels / total_pixels) if total_pixels else 0.0
        }

    def _aggregate_index_stats(
        self,
        results: List[Dict[str, Dict[str, float]]]
    ) -> Dict[str, Dict[str, float]]:
        """按有效像素数聚合多张图像的指数统计。"""
        aggregated: Dict[str, Dict[str, float]] = {}
        index_names = sorted({name for result in results for name in result.keys()})

        for index_name in index_names:
            stats_list = [result[index_name] for result in results if index_name in result]
            total_valid = sum(int(stats.get("valid_pixels", 0)) for stats in stats_list)
            total_pixels = sum(int(stats.get("total_pixels", 0)) for stats in stats_list)

            if total_valid == 0:
                aggregated[index_name] = {
                    "mean": 0.0,
                    "std": 0.0,
                    "min": 0.0,
                    "max": 0.0,
                    "valid_pixels": 0,
                    "total_pixels": total_pixels,
                    "coverage": 0.0
                }
                continue

            mean = sum(stats["mean"] * int(stats.get("valid_pixels", 0)) for stats in stats_list) / total_valid
            variance = sum(
                int(stats.get("valid_pixels", 0)) * (stats["std"] ** 2 + (stats["mean"] - mean) ** 2)
                for stats in stats_list
            ) / total_valid

            aggregated[index_name] = {
                "mean": float(mean),
                "std": float(np.sqrt(max(variance, 0.0))),
                "min": float(min(stats["min"] for stats in stats_list if int(stats.get("valid_pixels", 0)) > 0)),
                "max": float(max(stats["max"] for stats in stats_list if int(stats.get("valid_pixels", 0)) > 0)),
                "valid_pixels": total_valid,
                "total_pixels": total_pixels,
                "coverage": float(total_valid / total_pixels) if total_pixels else 0.0
            }

        return aggregated

    def _is_same_red_nir_pair(self, rgb_path: str, nir_path: str) -> bool:
        """判断是否误把同一张RGB图像或红波段图当作NIR配对。"""
        try:
            rgb = np.array(Image.open(rgb_path).convert("RGB"))
            nir = np.array(Image.open(nir_path))
            red = self._normalize_band(rgb[:, :, 0])
            nir_band = self._normalize_band(nir)

            if nir_band.shape != red.shape:
                nir_band = np.array(
                    Image.fromarray((nir_band * 65535).astype(np.uint16)).resize(
                        (red.shape[1], red.shape[0]),
                        Image.Resampling.BILINEAR
                    )
                ).astype(np.float32) / 65535.0

            diff = float(np.mean(np.abs(red - nir_band)))
            if diff < 1e-6:
                return True

            numerator = float(np.sum((red - float(np.mean(red))) * (nir_band - float(np.mean(nir_band)))))
            denominator = float(np.sqrt(np.sum((red - float(np.mean(red))) ** 2) * np.sum((nir_band - float(np.mean(nir_band))) ** 2)))
            if denominator <= 1e-12:
                return False

            return bool((numerator / denominator) > 0.9999)
        except Exception:
            return False

    def _are_indices_all_zero(self, indices: Dict[str, Dict[str, float]]) -> bool:
        """判断一组指数统计是否全部为0。"""
        if not indices:
            return True

        for stats in indices.values():
            if any(abs(float(stats.get(key, 0.0))) > 1e-6 for key in ("mean", "std", "min", "max")):
                return False

        return True

    async def _mock_indices(self) -> Dict[str, Dict[str, float]]:
        """生成模拟指数数据"""
        indices = {}

        # NDVI: 健康植被通常在0.3-0.8之间
        indices["ndvi"] = {
            "mean": np.random.uniform(0.4, 0.7),
            "std": np.random.uniform(0.05, 0.15),
            "min": np.random.uniform(0.1, 0.3),
            "max": np.random.uniform(0.7, 0.9)
        }

        # EVI2: 通常在0-1之间
        indices["evi2"] = {
            "mean": np.random.uniform(0.3, 0.6),
            "std": np.random.uniform(0.05, 0.12),
            "min": np.random.uniform(0.0, 0.2),
            "max": np.random.uniform(0.6, 0.8)
        }

        # SAVI
        indices["savi"] = {
            "mean": np.random.uniform(0.3, 0.6),
            "std": np.random.uniform(0.05, 0.12),
            "min": np.random.uniform(0.1, 0.2),
            "max": np.random.uniform(0.6, 0.8)
        }

        # GNDVI
        indices["gndvi"] = {
            "mean": np.random.uniform(0.3, 0.6),
            "std": np.random.uniform(0.05, 0.12),
            "min": np.random.uniform(0.1, 0.3),
            "max": np.random.uniform(0.6, 0.8)
        }

        return indices

    async def detect_anomalies(
        self,
        indices: Dict[str, Dict[str, float]],
        threshold_std: float = 2.0
    ) -> List[Dict[str, Any]]:
        """
        检测异常区域

        Args:
            indices: 指数统计信息
            threshold_std: 异常阈值（标准差倍数）

        Returns:
            异常列表
        """
        anomalies = []

        for index_name, stats in indices.items():
            mean = stats["mean"]
            std = stats["std"]
            min_val = stats["min"]
            max_val = stats["max"]

            # 检测低值异常
            if min_val < (mean - threshold_std * std):
                anomaly = {
                    "anomaly_id": f"anom_{uuid.uuid4().hex[:8]}",
                    "location": [
                        np.random.uniform(113.0, 114.0),
                        np.random.uniform(22.0, 23.0)
                    ],
                    "severity": self._determine_severity(mean, min_val, std),
                    "index_type": index_name,
                    "value": float(min_val),
                    "description": f"{index_name.upper()}值异常偏低，可能存在植被健康问题"
                }
                anomalies.append(anomaly)

            # 检测高值异常（某些情况下也可能是问题）
            if max_val > (mean + threshold_std * std) and index_name in ["evi2", "ndvi"]:
                # 对于植被指数，过高的值通常不是问题，跳过
                pass

        return anomalies

    def _determine_severity(self, mean: float, value: float, std: float) -> str:
        """确定异常严重程度"""
        deviation = abs(value - mean) / std if std > 0 else 0

        if deviation > 3.0:
            return "high"
        elif deviation > 2.0:
            return "medium"
        else:
            return "low"

    async def analyze_mission(
        self,
        rgb_path: str,
        nir_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        完整的任务分析

        Args:
            rgb_path: RGB图像路径
            nir_path: NIR图像路径

        Returns:
            完整分析结果
        """
        # 计算指数
        indices = await self.calculate_indices(rgb_path, nir_path)

        # 检测异常
        anomalies = await self.detect_anomalies(indices)

        return {
            "indices": indices,
            "anomalies": anomalies,
            "analysis_time": datetime.now().isoformat()
        }

    async def analyze_mission_files(
        self,
        rgb_paths: List[str],
        nir_paths: List[str],
        max_pairs: int = 5
    ) -> Dict[str, Any]:
        """对任务内多组 RGB/NIR 图像计算聚合反演结果。"""
        if not rgb_paths:
            raise ValueError("未找到RGB图像文件")
        if not nir_paths:
            raise ValueError("未找到NIR图像文件")

        pair_count = min(len(rgb_paths), len(nir_paths))
        if pair_count == 0:
            raise ValueError("未找到可用的RGB/NIR配对图像")

        analyzed_count = min(pair_count, max_pairs)
        per_image_indices = []
        skipped_pairs = []
        fallback_used = False

        for index, (rgb_path, nir_path) in enumerate(zip(rgb_paths[:analyzed_count], nir_paths[:analyzed_count])):
            if self._is_same_red_nir_pair(rgb_path, nir_path):
                skipped_pairs.append({
                    "index": index,
                    "rgb_path": rgb_path,
                    "nir_path": nir_path,
                    "reason": "NIR图像与RGB红波段高度一致，疑似误配或上传了同一图像"
                })
                continue

            indices = await self.calculate_indices(rgb_path, nir_path)
            if self._are_indices_all_zero(indices):
                skipped_pairs.append({
                    "index": index,
                    "rgb_path": rgb_path,
                    "nir_path": nir_path,
                    "reason": "该RGB/NIR配对计算出的植被指数全部为0，疑似波段误配"
                })
                continue

            per_image_indices.append(indices)

        if not per_image_indices:
            fallback_used = True
            per_image_indices.append(await self.calculate_indices(rgb_paths[0], None))

        indices = self._aggregate_index_stats(per_image_indices)
        anomalies = await self.detect_anomalies(indices)
        warnings = []

        if skipped_pairs:
            warnings.append(f"已跳过 {len(skipped_pairs)} 组疑似RGB/NIR误配图像，避免反演指数被错误置零。")
        if fallback_used:
            warnings.append("未找到可用RGB/NIR配对，已使用首张RGB图像计算可见光指数(EXG/VARI/GLI)作为反演预览。")
        if len(rgb_paths) != len(nir_paths):
            warnings.append(f"RGB图像数量({len(rgb_paths)})与NIR图像数量({len(nir_paths)})不一致，仅使用前 {pair_count} 组配对图像。")
        if pair_count > analyzed_count:
            warnings.append(f"结果概览为保证加载速度，仅使用前 {analyzed_count} 组RGB/NIR配对图像估算反演指标。")

        return {
            "indices": indices,
            "anomalies": anomalies,
            "analysis_time": datetime.now().isoformat(),
            "image_count": len(per_image_indices),
            "total_pair_count": pair_count,
            "sample_limited": pair_count > analyzed_count,
            "skipped_pairs": skipped_pairs,
            "warnings": warnings
        }


# 全局反演服务实例
inversion_service = InversionService()
