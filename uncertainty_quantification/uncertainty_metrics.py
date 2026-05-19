"""
不确定性度量指标
Uncertainty Metrics

提供多种不确定性量化指标
"""

import numpy as np
import torch
from typing import Dict, List, Tuple
from scipy.stats import entropy as scipy_entropy


class UncertaintyMetrics:
    """
    不确定性度量工具类

    提供多种不确定性量化指标：
    1. 预测熵 (Predictive Entropy)
    2. 互信息 (Mutual Information)
    3. 期望校准误差 (Expected Calibration Error)
    4. 不确定性-准确率相关性
    """

    @staticmethod
    def predictive_entropy(probs: np.ndarray) -> np.ndarray:
        """
        预测熵 - 衡量预测的不确定性

        H[y|x] = -Σ p(y|x) log p(y|x)

        Args:
            probs: 预测概率 [B, C, H, W] 或 [B, C]

        Returns:
            entropy: [B, H, W] 或 [B]
        """
        epsilon = 1e-10
        probs = np.clip(probs, epsilon, 1.0)

        if probs.ndim == 4:  # 分割任务
            entropy = -np.sum(probs * np.log(probs), axis=1)
        elif probs.ndim == 2:  # 分类任务
            entropy = -np.sum(probs * np.log(probs), axis=1)
        else:
            raise ValueError(f"Unsupported shape: {probs.shape}")

        return entropy

    @staticmethod
    def mutual_information(samples: np.ndarray) -> np.ndarray:
        """
        互信息 - 衡量模型的认知不确定性

        I[y; θ|x] = H[E_θ[p(y|x,θ)]] - E_θ[H[p(y|x,θ)]]

        Args:
            samples: MC采样结果 [n_samples, B, C, H, W]

        Returns:
            mutual_info: [B, H, W]
        """
        # 计算平均预测的熵
        mean_probs = samples.mean(axis=0)  # [B, C, H, W]
        entropy_of_mean = UncertaintyMetrics.predictive_entropy(mean_probs)

        # 计算每个采样的熵的平均
        entropies = []
        for i in range(samples.shape[0]):
            ent = UncertaintyMetrics.predictive_entropy(samples[i])
            entropies.append(ent)
        mean_of_entropy = np.mean(entropies, axis=0)

        # 互信息 = 平均的熵 - 熵的平均
        mutual_info = entropy_of_mean - mean_of_entropy

        return mutual_info

    @staticmethod
    def expected_calibration_error(
        predictions: np.ndarray,
        targets: np.ndarray,
        n_bins: int = 10
    ) -> float:
        """
        期望校准误差 (ECE)

        衡量模型置信度与实际准确率的匹配程度

        Args:
            predictions: 预测概率 [N, C]
            targets: 真实标签 [N]
            n_bins: 分箱数量

        Returns:
      e: 标量
        """
        # 获取最大概率和预测类别
        confidences = np.max(predictions, axis=1)
        predicted_labels = np.argmax(predictions, axis=1)
        accuracies = (predicted_labels == targets).astype(float)

        # 分箱
        bins = np.linspace(0, 1, n_bins + 1)
        bin_indices = np.digitize(confidences, bins) - 1
        bin_indices = np.clip(bin_indices, 0, n_bins - 1)

        ece = 0.0
        for i in range(n_bins):
            mask = (bin_indices == i)
            if mask.sum() > 0:
                bin_confidence = confidences[mask].mean()
                bin_accuracy = accuracies[mask].mean()
                bin_weight = mask.sum() / len(confidences)
                ece += bin_weight * abs(bin_confidence - bin_accuracy)

        return ece

    @staticmethod
    def uncertainty_accuracy_correlation(
        uncertainty: np.ndarray,
        accuracy: np.ndarray
    ) -> float:
        """
        不确定性与准确率的相关性

        理想情况：高不确定性 → 低准确率

        Args:
            uncertainty: 不确定性值 [N]
            accuracy: 准确率 [N] (0或1)

        Returns:
            correlation: Pearson相关系数
        """
        return np.corrcoef(uncertainty, accuracy)[0, 1]

    @staticmethod
    def compute_all_metrics(
        samples: np.ndarray,
        targets: np.ndarray = None
    ) -> Dict[str, np.ndarray]:
        """
        计算所有不确定性指标

        Args:
            samples: MC采样 [n_samples, B, C, H, W]
            targets: 真实标签 [B, H, W] (可选)

        Returns:
            metrics: {
                'mean': 平均预测,
                'std': 标准差,
                'entropy': 预测熵,
                'mutual_info': 互信息,
                'ece': 期望校准误差 (如果提供targets)
            }
        """
        # 基础统计
        mean = samples.mean(axis=0)
        std = samples.std(axis=0)

        # 预测熵
        entropy = UncertaintyMetrics.predictive_entropy(mean)

        # 互信息
        mutual_info = UncertaintyMetrics.mutual_information(samples)

        metrics = {
            'mean': mean,
            'std': std,
            'entropy': entropy,
            'mutual_info': mutual_info
        }

        # 如果提供了真实标签，计算ECE
        if targets is not None:
            # 展平为分类格式
            B, C, H, W = mean.shape
            mean_flat = mean.transpose(0, 2, 3, 1).reshape(-1, C)
            targets_flat = targets.reshape(-1)

            ece = UncertaintyMetrics.expected_calibration_error(
                mean_flat, targets_flat
            )
            metrics['ece'] = ece

        return metrics


class UncertaintyAnalyzer:
    """
    不确定性分析器

    提供高级分析功能
    """

    @staticmethod
    def analyze_uncertainty_distribution(
        uncertainty_map: np.ndarray,
        percentiles: List[int] = [25, 50, 75, 90, 95, 99]
    ) -> Dict:
        """
        分析不确定性分布

        Args:
            uncertainty_map: 不确定性图 [H, W]
            percentiles: 要计算的百分位数

        Returns:
            statistics: {
                'mean': float,
                'std': float,
                'min': float,
                'max': float,
                'percentiles': {25: val, 50: val, ...}
            }
        """
        flat = uncertainty_map.flatten()

        stats = {
            'mean': float(flat.mean()),
            'std': float(flat.std()),
            'min': float(flat.min()),
            'max': float(flat.max()),
            'percentiles': {}
        }

        for p in percentiles:
            stats['percentiles'][p] = float(np.percentile(flat, p))

        return stats

    @staticmethod
    def identify_high_uncertainty_pixels(
        uncertainty_map: np.ndarray,
        threshold: float = None,
        top_k_percent: float = 10.0
    ) -> Tuple[np.ndarray, Dict]:
        """
        识别高不确定性像素

        Args:
            uncertainty_map: 不确定性图 [H, W]
            threshold: 绝对阈值（如果为None，使用top_k_percent）
            top_k_percent: 保留前k%的高不确定性像素

        Returns:
            mask: 高不确定性掩码 [H, W]
            info: 统计信息
        """
        if threshold is None:
            threshold = np.percentile(
                uncertainty_map.flatten(),
                100 - top_k_percent
            )

        mask = uncertainty_map > threshold

        info = {
            'threshold': float(threshold),
            'num_pixels': int(mask.sum()),
            'percentage': float(mask.sum() / mask.size * 100),
            'mean_uncertainty': float(uncertainty_map[mask].mean()),
            'max_uncertainty': float(uncertainty_map[mask].max())
        }

        return mask, info

    @staticmethod
    def spatial_uncertainty_analysis(
        uncertainty_map: np.ndarray,
        window_size: int = 32
    ) -> Dict[str, np.ndarray]:
        """
        空间不确定性分析

        分析不确定性的空间分布特征

        Args:
            uncertainty_map: 不确定性图 [H, W]
            window_size: 滑动窗口大小

        Returns:
            {
                'local_mean': 局部平均不确定性,
                'local_std': 局部不确定性变化,
                'hotspots': 不确定性热点
            }
        """
        from scipy.ndimage import uniform_filter

        # 局部平均
        local_mean = uniform_filter(
            uncertainty_map,
            size=window_size,
            mode='reflect'
        )

        # 局部标准差
        local_sq_mean = uniform_filter(
            uncertainty_map ** 2,
            size=window_size,
            mode='reflect'
        )
        local_std = np.sqrt(local_sq_mean - local_mean ** 2)

        # 识别热点（高均值 + 高变化）
        hotspots = (local_mean > local_mean.mean()) & \
                   (local_std > local_std.mean())

        return {
            'local_mean': local_mean,
            'local_std': local_std,
            'hotspots': hotspots
        }

    @staticmethod
    def temporal_uncertainty_analysis(
        uncertainty_maps: List[np.ndarray],
        timestamps: List[str] = None
    ) -> Dict:
        """
        时序不确定性分析

        分析不确定性随时间的变化

        Args:
            uncertainty_maps: 不确定性图列表 [T, H, W]
            timestamps: 时间戳列表

        Returns:
            {
                'mean_trend': 平均不确定性趋势,
                'std_trend': 不确定性变化趋势,
                'increasing_regions': 不确定性增加的区域,
                'decreasing_regions': 不确定性减少的区域
            }
        """
        uncertainty_maps = np.array(uncertainty_maps)  # [T, H, W]
        T, H, W = uncertainty_maps.shape

        # 时序趋势
        mean_trend = uncertainty_maps.mean(axis=(1, 2))  # [T]
        std_trend = uncertainty_maps.std(axis=(1, 2))  # [T]

        # 像素级变化
        if T >= 2:  # 计算变化率
            change = uncertainty_maps[-1] - uncertainty_maps[0]
            increasing_regions = change > 0
            decreasing_regions = change < 0
        else:
            increasing_regions = np.zeros((H, W), dtype=bool)
            decreasing_regions = np.zeros((H, W), dtype=bool)

        result = {
            'mean_trend': mean_trend.tolist(),
            'std_trend': std_trend.tolist(),
            'increasing_regions': increasing_regions,
            'decreasing_regions': decreasing_regions
        }

        if timestamps:
            result['timestamps'] = timestamps

        return result


# 使用示例
if __name__ == '__main__':
    # 模拟MC采样结果
    n_samples = 10
    B, C, H, W = 1, 9, 512, 512

    samples = np.random.rand(n_samples, B, C, H, W)
    samples = samples / samples.sum(axis=2, keepdims=True)  # 归一化

    # 计算所有指标
    metrics = UncertaintyMetrics.compute_all_metrics(samples)

    print("Metrics computed:")
    for key, value in metrics.items():
        if isinstance(value, np.ndarray):
            print(f"  {key}: shape={value.shape}, "
                  f"mean={value.mean():.4f}, std={value.std():.4f}")
        else:
            print(f"  {key}: {value:.4f}")

    # 分析不确定性分布
    uncertainty_map = metrics['entropy'][0]  # [H, W]
    stats = UncertaintyAnalyzer.analyze_uncertainty_distribution(uncertainty_map)

    print("\nUncertainty distribution:")
    print(f"  Mean: {stats['mean']:.4f}")
    print(f"  Std: {stats['std']:.4f}")
    print(f"  Percentiles: {stats['percentiles']}")

    # 识别高不确定性区域
    mask, info = UncertaintyAnalyzer.identify_high_uncertainty_pixels(
        uncertainty_map, top_k_percent=10.0
    )

    print(f"\nHigh uncertainty pixels:")
    print(f"  Threshold: {info['threshold']:.4f}")
    print(f"  Count: {info['num_pixels']} ({info['percentage']:.2f}%)")
    print(f"  Mean uncertainty: {info['mean_uncertainty']:.4f}")
