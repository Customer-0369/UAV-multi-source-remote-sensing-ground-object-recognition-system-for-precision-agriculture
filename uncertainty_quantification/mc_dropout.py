"""
Monte Carlo Dropout 实现
用于深度学习模型的不确定性量化
"""

import torch
import torch.nn as nn
import numpy as np
from typing import List, Tuple, Optional, Dict
from tqdm import tqdm


class MCDropoutWrapper:
    """
    Monte Carlo Dropout 包装器

    将任意PyTorch模型转换为支持MC Dropout的不确定性估计模型

    原理：
    1. 在推理时保持Dropout层激活
    2. 多次前向传播（每次Dropout mask不同）
    3. 统计多次预测的均值和方差
    4. 方差反映模型的认知不确定性（epistemic uncertainty）
    """

    def __init__(
        self,
        model: nn.Module,
        n_samples: int = 10,
        dropout_rate: float = 0.1,
        device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
    ):
        """
        Args:
            model: PyTorch模型
            n_samples: MC采样次数（越多越准确但越慢）
            dropout_rate: Dropout比率
            device: 计算设备
        """
        self.model = model.to(device)
        self.n_samples = n_samples
        self.dropout_rate = dropout_rate
        self.device = device

        # 启用MC Dropout
        self._enable_mc_dropout()

    def _enable_mc_dropout(self):
        """在模型中启用MC Dropout"""
        for module in self.model.modules():
            if isinstance(module, nn.Dropout):
                module.p = self.dropout_rate
                module.train()  # 推理时也保持训练模式
            elif isinstance(module, nn.Dropout2d):
                module.p = self.dropout_rate
                module.train()

    @torch.no_grad()
    def predict_with_uncertainty(
        self,
        x: torch.Tensor,
        return_all_samples: bool = False
    ) -> Dict[str, torch.Tensor]:
        """
        预测 + 不确定性估计

        Args:
            x: 输入张量 [B, C, H, W]
            return_all_samples: 是否返回所有采样结果

        Returns:
            {
                'mean': 预测均值 [B, num_classes, H, W],
                'variance': 预测方差 [B, num_classes, H, W],
                'std': 预测标准差 [B, num_classes, H, W],
                'entropy': 预测熵 [B, H, W],
                'samples': 所有采样 [n_samples, B, num_classes, H, W] (可选)
            }
        """
        x = x.to(self.device)
        samples = []

        # MC采样
        for _ in range(self.n_samples):
            output = self.model(x)

            # 如果是分类任务，应用softmax
            if output.dim() == 4:  # [B, C, H, W]
                output = torch.softmax(output, dim=1)

            samples.append(output.cpu())

        # 堆叠所有采样 [n_samples, B, C, H, W]
        samples = torch.stack(samples, dim=0)

        # 计算统计量
        mean = samples.mean(dim=0)  # [B, C, H, W]
        variance = samples.var(dim=0)  # [B, C, H, W]
        std = samples.std(dim=0)  # [B, C, H, W]

        # 计算预测熵（不确定性的另一种度量）
        entropy = self._compute_entropy(mean)  # [B, H, W]

        result = {
            'mean': mean,
            'variance': variance,
            'std': std,
            'entropy': entropy
        }

        if return_all_samples:
            result['samples'] = samples

        return result

    def _compute_entropy(self, probs: torch.Tensor) -> torch.Tensor:
        """
        计算预测熵

        Args:
            probs: 概率分布 [B, C, H, W]

        Returns:
            entropy: [B, H, W]
        """
        # H(p) = -Σ p(c) * log(p(c))
        epsilon = 1e-10
        entropy = -(probs * torch.log(probs + epsilon)).sum(dim=1)
        return entropy

    def get_uncertainty_map(
        self,
        x: torch.Tensor,
        metric: str = 'std'
    ) -> np.ndarray:
        """
        获取不确定性图

        Args:
            x: 输入图像 [B, C, H, W]
            metric: 不确定性度量 ('std', 'variance', 'entropy')

        Returns:
            uncertainty_map: [B, H, W]
        """
        result = self.predict_with_uncertainty(x)

        if metric == 'std':
            # 对所有类别的标准差求平均
            uncertainty = result['std'].mean(dim=1)
        elif metric == 'variance':
            uncertainty = result['variance'].mean(dim=1)
        elif metric == 'entropy':
            uncertainty = result['entropy']
        else:
            raise ValueError(f"Unknown metric: {metric}")

        return uncertainty.cpu().numpy()


class UncertaintyEstimator:
    """
    不确定性估计器

    提供更高级的不确定性分析功能
    """

    def __init__(self, mc_wrapper: MCDropoutWrapper):
        self.mc_wrapper = mc_wrapper

    def estimate_pixel_uncertainty(
        self,
        image: torch.Tensor,
        threshold: float = 0.5
    ) -> Dict[str, np.ndarray]:
        """
        像素级不确定性估计

        Args:
            image: 输入图像 [B, C, H, W]
            threshold: 高不确定性阈值

        Returns:
            {
                'uncertainty_map': 不确定性图 [B, H, W],
                'high_uncertainty_mask': 高不确定性掩码 [B, H, W],
                'confidence_map': 置信度图 [B, H, W]
            }
        """
        result = self.mc_wrapper.predict_with_uncertainty(image)

        # 不确定性图（使用标准差）
        uncertainty_map = result['std'].mean(dim=1).cpu().numpy()

        # 归一化到[0, 1]
        uncertainty_map = (uncertainty_map - uncertainty_map.min()) / \
                         (uncertainty_map.max() - uncertainty_map.min() + 1e-10)

        # 高不确定性掩码
        high_uncertainty_mask = uncertainty_map > threshold

        # 置信度图（1 - 不确定性）
        confidence_map = 1.0 - uncertainty_map

        return {
            'uncertainty_map': uncertainty_map,
            'high_uncertainty_mask': high_uncertainty_mask,
            'confidence_map': confidence_map,
            'mean_prediction': result['mean'].cpu().numpy(),
            'entropy': result['entropy'].cpu().numpy()
        }

    def extract_uncertain_regions(
        self,
        image: torch.Tensor,
        threshold: float = 0.5,
        min_area: int = 100
    ) -> List[Dict]:
        """
        提取高不确定性区域（用于ROI提取）

        Args:
            image: 输入图像 [1, C, H, W]
            threshold: 不确定性阈值
            min_area: 最小区域面积（像素）

        Returns:
            List of regions: [
                {
                    'bbox': [x1, y1, x2, y2],
                    'area': int,
                    'mean_uncertainty': float,
                    'max_uncertainty': float
                },
                ...
            ]
        """
        import cv2

        result = self.estimate_pixel_uncertainty(image, threshold)
        uncertainty_map = result['uncertainty_map'][0]  # [H, W]
        high_uncertainty_mask = result['high_uncertainty_mask'][0].astype(np.uint8)

        # 形态学操作：闭运算连接邻近区域
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        high_uncertainty_mask = cv2.morphologyEx(
            high_uncertainty_mask, cv2.MORPH_CLOSE, kernel
        )

        # 查找连通区域
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
            high_uncertainty_mask, connectivity=8
        )

        regions = []
        for i in range(1, num_labels):  # 跳过背景（label=0）
            area = stats[i, cv2.CC_STAT_AREA]

            if area < min_area:
                continue

            x1 = stats[i, cv2.CC_STAT_LEFT]
            y1 = stats[i, cv2.CC_STAT_TOP]
            w = stats[i, cv2.CC_STAT_WIDTH]
            h = stats[i, cv2.CC_STAT_HEIGHT]
            x2 = x1 + w
            y2 = y1 + h

            # 提取该区域的不确定性统计
            region_mask = (labels == i)
            region_uncertainty = uncertainty_map[region_mask]

            regions.append({
                'bbox': [x1, y1, x2, y2],
                'area': int(area),
                'mean_uncertainty': float(region_uncertainty.mean()),
                'max_uncertainty': float(region_uncertainty.max()),
                'centroid': centroids[i].tolist()
            })

        # 按不确定性排序
        regions.sort(key=lambda x: x['mean_uncertainty'], reverse=True)

        return regions

    def calibrate_confidence(
        self,
        predictions: torch.Tensor,
        uncertainty: torch.Tensor,
        alpha: float = 0.5
    ) -> torch.Tensor:
        """
        基于不确定性校准置信度

        Args:
            predictions: 原始预测 [B, C, H, W]
            uncertainty: 不确定性图 [B, H, W]
            alpha: 校准强度

        Returns:
            calibrated_predictions: 校准后的预测 [B, C, H, W]
        """
        # 归一化不确定性
        uncertainty_norm = (uncertainty - uncertainty.min()) / \
                          (uncertainty.max() - uncertainty.min() + 1e-10)

        # 置信度调整因子
        confidence_factor = 1.0 - alpha * uncertainty_norm
        confidence_factor = confidence_factor.unsqueeze(1)  # [B, 1, H, W]

        # 应用校准
        calibrated = predictions * confidence_factor

        # 重新归一化
        calibrated = calibrated / (calibrated.sum(dim=1, keepdim=True) + 1e-10)

        return calibrated


class DropoutInjector:
    """
    Dropout注入器

    为没有Dropout的模型动态添加Dropout层
    """

    @staticmethod
    def inject_dropout(
        model: nn.Module,
        dropout_rate: float = 0.1,
        layer_types: List[type] = None
    ) -> nn.Module:
        """
        在指定层后注入Dropout

        Args:
            model: 原始模型
            dropout_rate: Dropout比率
            layer_types: 要在哪些层后添加Dropout（默认：Conv2d, Linear）

        Returns:
            modified_model: 添加了Dropout的模型
        """
        if layer_types is None:
            layer_types = [nn.Conv2d, nn.Linear]

        def add_dropout(module):
            for name, child in module.named_children():
                if type(child) in layer_types:
                    # 在该层后添加Dropout
                    setattr(
                        module,
                        name,
                        nn.Sequential(
                            child,
                            nn.Dropout2d(dropout_rate) if isinstance(child, nn.Conv2d)
                            else nn.Dropout(dropout_rate)
                        )
                    )
                else:
                    add_dropout(child)

        add_dropout(model)
        return model


# 使用示例
if __name__ == '__main__':
    # 创建一个简型
    class SimpleSegModel(nn.Module):
        def __init__(self):
            super().__init__()
            self.conv1 = nn.Conv2d(3, 64, 3, padding=1)
            self.dropout1 = nn.Dropout2d(0.1)
            self.conv2 = nn.Conv2d(64, 9, 1)  # 9类分割

        def forward(self, x):
            x = torch.relu(self.conv1(x))
            x = self.dropout1(x)
            x = self.conv2(x)
            return x

    # 创建模型和包装器
    model = SimpleSegModel()
    mc_wrapper = MCDropoutWrapper(model, n_samples=10)

    # 测试输入
    x = torch.randn(1, 3, 512, 512)

    # 预测 + 不确定性
    result = mc_wrapper.predict_with_uncertainty(x)

    print("Mean prediction shape:", result['mean'].shape)
    print("Uncertainty (std) shape:", result['std'].shape)
    print("Entropy shape:", result['entropy'].shape)

    # 提取不确定性区域
    estimator = UncertaintyEstimator(mc_wrapper)
    regions = estimator.extract_uncertain_regions(x, threshold=0.5)

    print(f"\nFound {len(regions)} high-uncertainty regions")
    for i, region in enumerate(regions[:3]):
        print(f"Region {i+1}: bbox={region['bbox']}, "
              f"uncertainty={region['mean_uncertainty']:.3f}")
