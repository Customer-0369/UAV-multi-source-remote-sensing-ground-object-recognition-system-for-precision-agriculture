"""
不确定性量化完整使用示例
Complete Usage Example for Uncertainty Quantification

演示如何在实际项目中使用不确定性量化模块
"""

import torch
import torch.nn as nn
import numpy as np
from PIL import Image
import sys
sys.path.append('..')

from mc_dropout import MCDropoutWrapper, UncertaintyEstimator
from uncertainty_metrics import UncertaintyMetrics, UncertaintyAnalyzer
from visualization import UncertaintyVisualizer


# ============================================================================
# 示例1: 基础使用 - 语义分割模型的不确定性量化
# ============================================================================

def example_1_basic_segmentation():
    """
    基础示例：为语义分割模型添加不确定性量化
    """
    print("=" * 80)
    print("示例1: 语义分割模型的不确定性量化")
    print("=" * 80)

    # 1. 加载预训练模型（这里用简单模型演示）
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
    print("✓ 模型加载完成")

    # 2. 创建MC Dropout包装器
    mc_wrapper = MCDropoutWrapper(
        model=model,
        n_samples=10,  # MC采样次数
        dropout_rate=0.1,
        device='cpu'
    )
    print("✓ MC Dropout包装器创建完成")

    # 3. 准备输入图像
    image = torch.randn(1, 3, 512, 512)  # [B, C, H, W]
    print(f"✓ 输入图像: {image.shape}")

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

    return result, uncertainty_map


# ============================================================================
# 示例2: ROI提取 - 基于不确定性的感兴趣区域提取
# ============================================================================

def example_2_roi_extraction():
    """
    ROI提取示例：识别高不确定性区域用于后续检测
    """
    print("\n" + "=" * 80)
    print("示例2: 基于不确定性的ROI提取")
    print("=" * 80)

    # 1. 创建模型和包装器
    model = nn.Sequential(
        nn.Conv2d(3, 64, 3, padding=1),
        nn.ReLU(),
        nn.Dropout2d(0.1),
        nn.Conv2d(64, 9, 1)
    )

    mc_wrapper = MCDropoutWrapper(model, n_samples=10)
    estimator = UncertaintyEstimator(mc_wrapper)

    # 2. 输入图像
    image = torch.randn(1, 3, 512, 512)

    # 3. 提取高不确定性区域
    print("\n正在提取ROI...")
    regions = estimator.extract_uncertain_regions(
        image,
        threshold=0.5,  # 不确定性阈值
        min_area=100    # 最小区域面积
    )

    print(f"\n找到 {len(regions)} 个高不确定性区域:")
    for i, region in enumerate(regions[:5]):  # 显示前5个
        print(f"\nROI {i+1}:")
        print(f"  - 边界框: {region['bbox']}")
        print(f"  - 面积: {region['area']} 像素")
        print(f"  - 平均不确定性: {region['mean_uncertainty']:.4f}")
        print(f"  - 最大不确定性: {region['max_uncertainty']:.n        print(f"  - 中心点: ({region['centroid'][0]:.1f}, {region['centroid'][1]:.1f})")

    return regions


# ============================================================================
# 示例3: 识别-反演联动 - 完整的诊断流程
# ============================================================================

def example_3_detection_inversion_fusion():
    """
    完整示例：识别-反演联动诊断
    """
    print("\n" + "=" * 80)
    print("示例3: 识别-反演联动诊断")
    print("=" * 80)

    # 1. 反演模型（计算植被指数）
    class InversionModel(nn.Module):
        def __init__(self):
            super()
            self.conv = nn.Sequential(
                nn.Conv2d(4, 64, 3, padding=1),  # 4通道: RGB + NIR
                nn.ReLU(),
                nn.Dropout2d(0.1),
                nn.Conv2d(64, 9, 1)  # 9类分割
            )

        def forward(self, x):
            return self.conv(x)

    # 2. 检测模型（YOLOv8风格）
    class DetectionModel(nn.Module):
        def __init__(self):
            super().__init__()
            self.backbone = nn.Sequential(
                nn.Conv2d(3, 64, 3, padding=1),
                nn.ReLU(),
                nn.Dropout2d(0.1)
            )

        def forward(self, x):
            return self.backbone(x)

    # 3. 创建包装器
    inversion_model = InversionModel()
    detection_model = DetectionModel()

    inversion_wrapper = MCDropoutWrapper(inversion_model, n_samples=10)
    inversion_estimator = UncertaintyEstimator(inversion_wrapper)

    # 4. 输入数据
    multispectral_image = torch.randn(1, 4, 512, 512)  # RGB + NIR
    rgb_image = multispectral_image[:, :3, :, :]

    print("\n步骤1: 反演 + 不确定性估计")
    inversion_result = inversion_wrapper.predict_with_uncertainty(multispectral_image)
    uncertainty_map = inversion_result['std'].mean(dim=1)[0].cpu().numpy()
    print(f"  ✓ 反演完成，不rtainty_map.mean():.4f}")

    print("\n步骤2: 提取高不确定性ROI")
    roi_regions = inversion_estimator.extract_uncertain_regions(
        multispectral_image,
        threshold=0.5,
        min_area=100
    )
    print(f"  ✓ 提取到 {len(roi_regions)} 个ROI")

    print("\n步骤3: 在ROI内进行目标检测")
    detections = []
    for i, roi in enumerate(roi_regions[:3]):  # 只处理前3个
        x1, y1, x2, y2 = roi['bbox']
        roi_image = rgb_image[:, :, y1:y2, x1:x2]

        # 模拟检测结果
        detection = {
            'roi_id': i,
            'bbox': roi['bbox'],
            'class': 'anomaly',
            'confidence': 0.85,
            'uncertainty': roi['mean_uncertainty']
        }
        detections.append(detection)

        print(f"  ROI {i+1}: 检测到异常，置信度={detection['confidence']:.2f}")

    print("\n步骤4: 双向验证")
    verified_detections = []
    for det in detections:
        # 提取检测区域的反演结果
        x1, y1, x2, y2 = det['bbox']
        roi_inversion = inversion_result['mean'][0, :, y1:y2, x1:x2]

        # 计算反演一致性得分（模拟）
        inversion_score = 0.9

        # 调整置信度
        adjusted_confidence = det['confidence'] * inversion_score
        det['adjusted_confidence'= adjusted_confidence
        det['inversion_score'] = inversion_score

        if adjusted_confidence > 0.7:
            verified_detections.append(det)
            print(f"  ✓ ROI {det['roi_id']+1} 验证通过: "
                  f"原始={det['confidence']:.2f}, "
                  f"调整后={adjusted_confidence:.2f}")

    print(f"\n最终诊断结果: {len(verified_detections)} 个高置信度异常")

    return verified_detections


# ============================================================================
# 示例4: 不确定性分析 - 详细的统计分析
# =======================================================================

def example_4_uncertainty_analysis():
    """
    不确定性分析示例：深入分析不确定性特征
    """
    print("\n" + "=" * 80)
    print("示例4: 不确定性统计分析")
    print("=" * 80)

    # 模拟不确定性图
    uncertainty_map = np.random.rand(512, 512)

    # 1. 分布分析
    print("\n1. 不确定性分布分析:")
    stats = UncertaintyAnalyzer.analyze_uncertainty_distribution(
        uncertainty_map,
        percentiles=[25, 50, 75, 90, 95, 99]
    )

    print(f"  均值: {stats['mean']:.4f}")
    print(f"  标准差: {stats['std']:.4f}")
    print(f"  范围: [{stats['min']:.4f}, {stats['max']:.4f}]")
    print(f"  百分位数:")
    for p, val in stats['percentiles'].items():
        print(f"    {p}%: {val:.4f}")

    # 2. 高不确定性像素识别
    print("\n2. 高不确定性像素识别:")
    mask, info = UncertaintyAnalyzer.identify_high_uncertainty_pixels(
        uncertainty_map,
        top_k_percent=10.0
    )

    print(f"  阈值: {info['threshold']:.4f}")
    print(f"  像素数: {info['num_pixels']} ({info['percentage']:.2f}%)")
    print(f"  平均不确定性: {info['mean_uncertainty']:.4f}")

    # 3. 空间分析
    print("\n3. 空间不确定性分析:")
    spatial_result = UncertaintyAnalyzer.spatial_uncertainty_analysis(
        uncertainty_map,
        window_size=32
    )

    print(f"  局部均值范围: [{spatial_result['lo].min():.4f}, "
          f"{spatial_result['local_mean'].max():.4f}]")
    print(f"  局部变化范围: [{spatial_result['local_std'].min():.4f}, "
          f"{spatial_result['local_std'].max():.4f}]")
    print(f"  热点区域: {spatial_result['hotspots'].sum()} 像素")

    # 4. 时序分析（模拟多个时间点）
    print("\n4. 时序不确定性分析:")
    uncertainty_maps = [np.random.rand(512, 512) for _ in range(5)]
    timestamps = ['T1', 'T2', 'T3', 'T4', 'T5']

    temporal_result = UncertaintyAnalyzer.temporal_uncertainty_analysis(
        uncertainty_maps,
        timestamps
    )

    print(f"  时序趋势:")
    for ts, mean_val in zip(timestamps, temporal_result['mean_trend']):
        print(f"    {ts}: {mean_val:.4f}")

    print(f"  不确定性增加区域: {temporal_result['increasing_regions'].sum()} 像素")
    print(f"  不确定性减少区域: {temporal_result['decreasing_regions'].sum()} 像素")

    return stats, spatial_result, temporal_result


# ============================================================================
# 示例5: 可视化 - 生成完整的分析报告
# ============================================================================

def example_5_visualization():
    """
    可视化示例：生成完整的不确定性分析报告
    """
    print("\n" + "=" * 80)
    print("示例5: 不确定性可视化")
    print("=" * 80)

    # 模拟数据
    H, W = 512, 512
    image = np.random.rand(H, W, 3)
    prediction = np.random.randint(0, 9, (H, W))
    uncertainty_map = np.random.rand(H, W)

    # 模拟ROI
    roi_boxes = [
        {'bbox': [100, 100, 200, 200], 'mean_uncertainty': 0.8, 'area': 10000},
        {'bbox': [300, 300, 400, 400], 'mean_uncertainty': 0.6, 'area': 10000},
        {'bbox': [50, 400, 150, 500], 'mean_uncertainty': 0.75, 'area': 10000}
    ]

    # 创建可视化器
    visualizer = UncertaintyVisualizer()

    print("\n生成可视化图表...")

    # 1. 不确定性热图
    print("  1. 不确定性热图")
    visualizer.plot_uncertainty_heatmap(
        uncertainty_map,
        title="Uncertainty Heatmap",
        save_path="outputs/uncertainty_heatmap.png"
    )

    # 2. 叠加显示
    print("  2. 叠加显示")
    visualizer.plot_overlay(
        image,
        uncertainty_map,
        alpha=0.5,
        threshold=0.5,
        save_path="outputs/uncertainty_overlay.png"
    )

    # 3. 对比显示
    print("  3. 对比显示")
    visualizer.plot_comparison(
        image,
        prediction,
        uncertainty_map,
     h="outputs/uncertainty_comparison.png"
    )

    # 4. 分布图
    print("  4. 分布直方图")
    visualizer.plot_uncertainty_distribution(
        uncertainty_map,
        bins=50,
        save_path="outputs/uncertainty_distribution.png"
    )

    # 5. ROI提取
    print("  5. ROI提取可视化")
    visualizer.plot_roi_extraction(
        image,
        uncertainty_map,
        roi_boxes,
        save_path="outputs/roi_extraction.png"
    )

    # 6. 完整报告
    print("  6. 完整分析报告")
    stats = UncertaintyAnalyzer.analyze_uncertainty_distribution(uncertainty_map)
    visualizer.create_uncertainty_report(
        image,
        prediction,
        uncertainty_map,
        roi_boxes,
        stats,
        save_path="outputs/uncertainty_report.png"
    )

    print("\n✓ 所有可视化已保存到 outputs/ 目录")


# ============================================================================
# 主函数
# ============================================================================

def main():
    """
    运行所有示例
    """
    import os
    os.makedirs('outputs', exist_ok=True)

    print("\n" + "=" * 80)
    print("不确定性量化模块 - 完整使用示例")
    print("=" * 80)

    # 示例1: 基础使用
    result, uncertainty_map = example_1_basic_segmentation()

    # 示例2: ROI提取
    regions = example_2_roi_extraction()

    # 示例3: 识别-反演联动
    detections = example_3_detection_inversion_fusion()

    # 示例4: 不确定性分析
    stats, spatial_result, temporal_result = example_4_uncertainty_analysis()

    # 示例5: 可视化
    example_5_visualization()

    print("\n" + "=" * 80)
    print("所有示例运行完成！")
    print("=" * 80)


if __name__ == '__main__':
    main()
