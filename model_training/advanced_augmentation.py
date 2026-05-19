"""
高级数据增强策略：Mixup和CutMix
用于缓解过拟合，提升模型泛化能力
"""
import numpy as np
import torch
import torch.nn.functional as F
from typing import Tuple


class MixupCutmix:
    """Mixup和CutMix混合增强策略"""

    def __init__(
        self,
        mixup_alpha: float = 0.2,
        cutmix_alpha: float = 1.0,
        prob: float = 0.5,
        switch_prob: float = 0.5
    ):
        """
        Args:
            mixup_alpha: Mixup的beta分布参数
            cutmix_alpha: CutMix的beta分布参数
            prob: 应用增强的概率
            switch_prob: 在Mixup和CutMix之间切换的概率
        """
        self.mixup_alpha = mixup_alpha
        self.cutmix_alpha = cutmix_alpha
        self.prob = prob
        self.switch_prob = switch_prob

    def __call__(
        self,
        images: torch.Tensor,
        labels: torch.Tensor
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        应用Mixup或CutMix增强

        Args:
            images: [B, C, H, W]
            labels: [B, H, W]

        Returns:
            mixed_images: [B, C, H, W]
            mixed_labels: [B, H, W]
        """
        # 随机决定是否应用增强
        if np.random.rand() > self.prob:
            return images, labels

        # 随机选择Mixup或CutMix
        if np.random.rand() < self.switch_prob:
            return self.mixup(images, labels)
        else:
            return self.cutmix(images, labels)

    def mixup(
        self,
        images: torch.Tensor,
        labels: torch.Tensor
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Mixup增强：线性混合两张图像

        mixed_image = lambda * image1 + (1 - lambda) * image2
        """
        batch_size = images.size(0)

        # 生成混合系数
        lam = np.random.beta(self.mixup_alpha, self.mixup_alpha)

        # 随机打乱索引
        indices = torch.randperm(batch_size).to(images.device)

        # 混合图像
        mixed_images = lam * images + (1 - lam) * images[indices]

        # 混合标签（语义分割使用硬标签，不做软混合）
        # 随机选择使用哪个标签
        if np.random.rand() < lam:
            mixed_labels = labels
        else:
            mixed_labels = labels[indices]

        return mixed_images, mixed_labels

    def cutmix(
        self,
        images: torch.Tensor,
        labels: torch.Tensor
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        CutMix增强：裁剪并粘贴图像区域

        从image2中裁剪一个矩形区域，粘贴到image1上
        """
        batch_size, _, height, width = images.shape

        # 生成混合系数
        lam = np.random.beta(self.cutmix_alpha, self.cutmix_alpha)

        # 随机打乱索引
        indices = torch.randperm(batch_size).to(images.device)

        # 计算裁剪区域
        cut_ratio = np.sqrt(1.0 - lam)
        cut_h = int(height * cut_ratio)
        cut_w = int(width * cut_ratio)

        # 随机选择裁剪中心点
        cx = np.random.randint(width)
        cy = np.random.randint(height)

        # 计算裁剪边界
        x1 = np.clip(cx - cut_w // 2, 0, width)
        y1 = np.clip(cy - cut_h // 2, 0, height)
        x2 = np.clip(cx + cut_w // 2, 0, width)
        y2 = np.clip(cy + cut_h // 2, 0, height)

        # 复制图像和标签
        mixed_images = images.clone()
        mixed_labels = labels.clone()

        # 粘贴裁剪区域
        mixed_images[:, :, y1:y2, x1:x2] = images[indices, :, y1:y2, x1:x2]
        mixed_labels[:, y1:y2, x1:x2] = labels[indices, y1:y2, x1:x2]

        return mixed_images, mixed_labels


class GridMask:
    """GridMask增强：网格遮挡"""

    def __init__(
        self,
        ratio: float = 0.6,
        prob: float = 0.3
    ):
        """
        Args:
            ratio: 网格遮挡比例
            prob: 应用增强的概率
        """
        self.ratio = ratio
        self.prob = prob

    def __call__(
        self,
        images: torch.Tensor,
        labels: torch.Tensor
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        应用GridMask增强

        Args:
            images: [B, C, H, W]
            labels: [B, H, W]

        Returns:
            masked_images: [B, C, H, W]
            labels: [B, H, W] (标签不变)
        """
        if np.random.rand() > self.prob:
            return images, labels

        batch_size, channels, height, width = images.shape

        # 生成网格大小
        grid_size = np.random.randint(height // 8, height // 4)

        # 创建网格mask
        mask = torch.ones((height, width), device=images.device)

        for i in range(0, height, grid_size * 2):
            for j in range(0, width, grid_size * 2):
                h_end = min(i + grid_size, height)
                w_end = min(j + grid_size, width)
                mask[i:h_end, j:w_end] = 0

        # 应用mask
        mask = mask.unsqueeze(0).unsqueeze(0)  # [1, 1, H, W]
        masked_images = images * mask

        return masked_images, labels


def collate_fn_with_augmentation(batch, augmentation=None):
    """
    自定义collate函数，支持batch级别的增强

    Args:
        batch: list of (image, label) tuples
        augmentation: MixupCutmix或GridMask实例

    Returns:
        images: [B, C, H, W]
        labels: [B, H, W]
    """
    images, labels = zip(*batch)

    images = torch.stack(images, dim=0)
    labels = torch.stack(labels, dim=0)

    # 应用batch级别的增强
    if augmentation is not None:
        images, labels = augmentation(images, labels)

    return images, labels


if __name__ == "__main__":
    # 测试Mixup/CutMix
    print("测试Mixup/CutMix增强...")

    # 创建模拟数据
    batch_size = 4
    channels = 4  # RGB + NIR/NDVI
    height, width = 512, 512

    images = torch.randn(batch_size, channels, height, width)
    labels = torch.randint(0, 9, (batch_size, height, width))

    print(f"原始图像形状: {images.shape}")
    print(f"原始标签形状: {labels.shape}")

    # 测试Mixup
    augmentation = MixupCutmix(
        mixup_alpha=0.2,
        cutmix_alpha=1.0,
        prob=1.0,  # 100%应用
        switch_prob=0.5
    )

    mixed_images, mixed_labels = augmentation(images, labels)

    print(f"\n增强后图像形状: {mixed_images.shape}")
    print(f"增强后标签形状: {mixed_labels.shape}")
    print(f"图像值域: [{mixed_images.min():.2f}, {mixed_images.max():.2f}]")
    print(f"标签唯一值: {torch.unique(mixed_labels)}")

    # 测试GridMask
    print("\n测试GridMask增强...")
    grid_mask = GridMask(ratio=0.6, prob=1.0)

    masked_images, masked_labels = grid_mask(images, labels)

    print(f"GridMask后图像形状: {masked_images.shape}")
    print(f"GridMask后标签形状: {masked_labels.shape}")

    print("\n✅ 所有增强测试通过")
