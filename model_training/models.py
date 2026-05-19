"""
语义分割模型定义
支持U-Net、DeepLabV3+、FPN等架构
"""

import torch
import torch.nn as nn
import segmentation_models_pytorch as smp
from typing import Optional


class SegmentationModel(nn.Module):
    """语义分割模型包装器"""

    def __init__(
        self,
        model_name: str = "unet",
        encoder_name: str = "resnet50",
        encoder_weights: str = "imagenet",
        in_channels: int = 4,
        num_classes: int = 9,
        activation: Optional[str] = None
    ):
        """
        Args:
            model_name: 模型架构 (unet, deeplabv3+, fpn, pspnet)
            encoder_name: 编码器名称
            encoder_weights: 预训练权重
            in_channels: 输入通道数 (RGB+NIR=4)
            num_classes: 类别数
            activation: 激活函数
        """
        super().__init__()

        self.model_name = model_name
        self.num_classes = num_classes

        # 创建模型
        if model_name.lower() == "unet":
            self.model = smp.Unet(
                encoder_name=encoder_name,
                encoder_weights=encoder_weights,
                in_channels=in_channels,
                classes=num_classes,
                activation=activation
            )
        elif model_name.lower() == "deeplabv3+":
            self.model = smp.DeepLabV3Plus(
                encoder_name=encoder_name,
                encoder_weights=encoder_weights,
                in_channels=in_channels,
                classes=num_classes,
                activation=activation
            )
        elif model_name.lower() == "fpn":
            self.model = smp.FPN(
                encoder_name=encoder_name,
                encoder_weights=encoder_weights,
                in_channels=in_channels,
                classes=num_classes,
                activation=activation
            )
        elif model_name.lower() == "pspnet":
            self.model = smp.PSPNet(
                encoder_name=encoder_name,
                encoder_weights=encoder_weights,
                in_channels=in_channels,
                classes=num_classes,
                activation=activation
            )
        else:
            raise ValueError(f"不支持的模型: {model_name}")

        # 如果使用预训练权重但输入通道不是3，需要修改第一层
        if encoder_weights and in_channels != 3:
            self._modify_first_conv(in_channels)

    def _modify_first_conv(self, in_channels: int):
        """修改第一个卷积层以支持4通道输入"""
        # 获取编码器的第一个卷积层
        encoder = self.model.encoder

        # 不同编码器的第一层位置不同
        if hasattr(encoder, 'conv1'):
            old_conv = encoder.conv1
        elif hasattr(encoder, 'features') and hasattr(encoder.features[0], 'conv'):
            old_conv = encoder.features[0].conv
        else:
            # 如果找不到，跳过修改
            return

        # 创建新的卷积层
        new_conv = nn.Conv2d(
            in_channels,
            old_conv.out_channels,
            kernel_size=old_conv.kernel_size,
            stride=old_conv.stride,
            padding=old_conv.padding,
            bias=old_conv.bias is not None
        )

        # 复制RGB通道的权重
        with torch.no_grad():
            new_conv.weight[:, :3, :, :] = old_conv.weight
            # NIR通道初始化为RGB的平均值
            new_conv.weight[:, 3:, :, :] = old_conv.weight.mean(dim=1, keepdim=True)
            if old_conv.bias is not None:
                new_conv.bias = old_conv.bias

        # 替换第一层
        if hasattr(encoder, 'conv1'):
            encoder.conv1 = new_conv
        elif hasattr(encoder, 'features'):
            encoder.features[0].conv = new_conv

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """前向传播"""
        return self.model(x)


class CombinedLoss(nn.Module):
    """组合损失函数"""

    def __init__(
        self,
        ce_weight: float = 1.0,
        dice_weight: float = 1.0,
        focal_weight: float = 0.5,
        ignore_index: int = -100,
        class_weights: Optional[torch.Tensor] = None,
        label_smoothing: float = 0.1,
        dice_classes: Optional[list] = None
    ):
        """
        Args:
            ce_weight: 交叉熵损失权重
            dice_weight: Dice损失权重
            focal_weight: Focal损失权重
            ignore_index: 忽略的标签索引
            class_weights: 各类别权重 [num_classes]，用于缓解类别不平衡
            label_smoothing: 标签平滑系数，缓解过拟合
            dice_classes: Dice损失只计算指定类别（如[1,2,3]排除background）
        """
        super().__init__()

        self.ce_weight = ce_weight
        self.dice_weight = dice_weight
        self.focal_weight = focal_weight

        # 交叉熵损失（含类别权重 + 标签平滑）
        self.ce_loss = nn.CrossEntropyLoss(
            weight=class_weights,
            ignore_index=ignore_index,
            label_smoothing=label_smoothing
        )

        # Dice损失（可指定类别）
        self.dice_loss = smp.losses.DiceLoss(
            mode='multiclass', ignore_index=ignore_index, classes=dice_classes
        )

        # Focal损失
        self.focal_loss = smp.losses.FocalLoss(mode='multiclass', ignore_index=ignore_index)

    def forward(self, pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        """
        Args:
            pred: 预测结果 [B, C, H, W]
            target: 真实标签 [B, H, W]
        """
        loss = 0.0

        if self.ce_weight > 0:
            loss += self.ce_weight * self.ce_loss(pred, target)

        if self.dice_weight > 0:
            loss += self.dice_weight * self.dice_loss(pred, target)

        if self.focal_weight > 0:
            loss += self.focal_weight * self.focal_loss(pred, target)

        return loss


def create_model(
    model_name: str = "unet",
    encoder_name: str = "resnet50",
    encoder_weights: str = "imagenet",
    in_channels: int = 4,
    num_classes: int = 9
) -> SegmentationModel:
    """创建分割模型"""
    model = SegmentationModel(
        model_name=model_name,
        encoder_name=encoder_name,
        encoder_weights=encoder_weights,
        in_channels=in_channels,
        num_classes=num_classes
    )
    return model


if __name__ == "__main__":
    # 测试模型
    print("创建U-Net模型...")
    model = create_model(
        model_name="unet",
        encoder_name="resnet50",
        in_channels=4,
        num_classes=9
    )

    # 测试前向传播
    print("\n测试前向传播...")
    x = torch.randn(2, 4, 512, 512)  # [B, C, H, W]
    y = model(x)
    print(f"输入形状: {x.shape}")
    print(f"输出形状: {y.shape}")

    # 测试损失函数
    print("\n测试损失函数...")
    criterion = CombinedLoss()
    target = torch.randint(0, 9, (2, 512, 512))  # [B, H, W]
    loss = criterion(y, target)
    print(f"损失值: {loss.item():.4f}")

    # 计算参数量
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"\n总参数量: {total_params:,}")
    print(f"可训练参数: {trainable_params:,}")
