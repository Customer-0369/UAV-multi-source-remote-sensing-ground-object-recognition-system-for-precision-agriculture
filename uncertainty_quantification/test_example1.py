"""
测试示例1：基础语义分割的不确定性量化
"""

import torch
import torch.nn as nn
import sys
import os

# 添加模块路径
sys.path.insert(0, os.path.dirname(__file__))

from mc_dropout import MCDropoutWrapper
from uncertainty_metrics import UncertaintyMetrics

def test_basic_segmentation():
    """
    测试基础语义分割模型的不确定性量化
    """
    print("=" * 80)
    print("测试示例1: 语义分割模型的不确定性量化")
    print("=" * 80)

    # 1. 创建简单的分割模型
    class SimpleSegModel(nn.Module):
        def __init__(self, num_classes=9):
            super().__init__()
            self.encoder = nn.Sequential(
                nn.Conv2d(3, 64, 3, padding=1),
                nn.ReLU(),
                nn.Dropout2d(0.1),
                nn.Conv2d(64, 128, 3, padding=1),
                nn.ReLU(),
                nn.Dropout2d(0.1)
            )
            self.decoder = nn.Sequential(
                nn.Conv2d(128, 64, 3, padding=1),
                nn.ReLU(),
                nn.Conv2d(64, num_classes, 1)
            )

        def forward(self, x):
            x = self.encoder(x)
            x = self.decoder(x)
            return x

    model = SimpleSegModel(num_classes=9)
    print("[OK] 模型创建完成")

    # 2. 创建MC Dropout包装器
    mc_wrapper = MCDropoutWrapper(
        model=model,
        n_samples=10,  # MC采样次数
        dropout_rate=0.1,
        device='cpu'
    )
    print("[OK] MC Dropout包装器创建完成")

    # 3. 准备输入图像（使用小尺寸以加快测试）
    image = torch.randn(1, 3, 128, 128)  # [B, C, H, W]
    print(f"[OK] 输入图像: {image.shape}")

    # 4. 预测 + 不确定性估计
    print("\n正在进行MC采样...")
    result = mc_wrapper.predict_with_uncertainty(image, return_all_samples=True)

    print(f"\n预测结果:")
    print(f"  - 平均预测: {result['mean'].shape}")
    print(f"  - 标准差: {result['std'].shape}")
    print(f"  - 熵: {result['entropy'].shape}")
    print(f"  - 所有采样: {result['samples'].shape}")

    # 5. 提取不确定性图
    uncertainty_map = mc_wrapper.get_uncertainty_map(image, metric='std')
    print(f"\n不确定性图: {uncertainty_map.shape}")
    print(f"  - 均值: {uncertainty_map.mean():.4f}")
    print(f"  - 标准差: {uncertainty_map.std():.4f}")
    print(f"  - 最大值: {uncertainty_map.max():.4f}")
    print(f"  - 最小值: {uncertainty_map.min():.4f}")

    # 6. 计算不确定性度量指标
    print("\n计算不确定性度量指标...")
    metrics = UncertaintyMetrics()

    # 预测熵（使用平均预测）
    mean_probs = torch.softmax(result['mean'], dim=1).numpy()
    entropy = metrics.predictive_entropy(mean_probs)
    print(f"  - 预测熵均值: {entropy.mean():.4f}")

    # 互信息（使用所有采样）
    samples_np = result['samples'].numpy()
    mutual_info = metrics.mutual_information(samples_np)
    print(f"  - 互信息均值: {mutual_info.mean():.4f}")

    print("\n" + "=" * 80)
    print("[OK] 测试完成！所有功能正常工作")
    print("=" * 80)

    return result, uncertainty_map


if __name__ == "__main__":
    try:
        result, uncertainty_map = test_basic_segmentation()
        print("\n[OK] 示例1测试成功！")
    except Exception as e:
        print(f"\n[ERROR] 测试失败: {e}")
        import traceback
        traceback.print_exc()
