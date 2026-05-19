"""
不确定性可视化工具
Uncertainty Visualization

提供多种不确定性可视化方法
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap
import cv2
from typing import List, Dict, Tuple, Optional
import seaborn as sns


class UncertaintyVisualizer:
    """
    不确定性可视化工具类

    提供多种可视化方法：
    1. 不确定性热图
    2. 叠加可视化（原图 + 不确定性）
    3. 对比可视化（预测 vs 不确定性）
    4. 统计图表
    """

    def __init__(self, figsize: Tuple[int, int] = (15, 10)):
        self.figsize = figsize

        # 自定义颜色映射
        self.uncertainty_cmap = LinearSegmentedColormap.from_list(
            'uncertainty',
            ['green', 'yellow', 'orange', 'red']
        )

    def plot_uncertainty_heatmap(
        self,
        uncertainty_map: np.ndarray,
        title: str = "Uncertainty Heatmap",
        save_path: Optional[str] = None,
        show_colorbar: bool = True
    ) -> plt.Figure:
        """
        绘制不确定性热图

        Args:
            uncertainty_map: 不确定性图 [H, W]
            title: 图表标题
            save_path: 保存路径
            show_colorbar: 是否显示颜色条

        Returns:
            fig: matplotlib图形对象
        """
        fig, ax = plt.subplots(figsize=(10, 8))

        im = ax.imshow(
            uncertainty_map,
            cmap=self.uncertainty_cmap,
            interpolation='bilinear'
        )

        ax.set_title(title, fontsize=16, fontweight='bold')
        ax.axis('off')

        if show_colorbar:
            cbar = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
            cbar.set_label('Uncertainty', fontsize=12)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')

        return fig

    def plot_overlay(
        self,
        image: np.ndarray,
        uncertainty_map: np.ndarray,
        alpha: float = 0.5,
        threshold: Optional[float] = None,
        title: str = "Image with Uncertainty Overlay",
        save_path: Optional[str] = None
    ) -> plt.Figure:
        """
        叠加显示：原图 + 不确定性

        Args:
            image: 原始图像 [H, W, 3] (RGB)
            uncertainty_map: 不确定性图 [H, W]
            alpha: 不确定性层透明度
            threshold: 只显示高于阈值的不确定性
            title: 图表标题
       save_path: 保存路径

        Returns:
            fig: matplotlib图形对象
        """
        fig, ax = plt.subplots(figsize=(12, 10))

        # 显示原图
        if image.max() <= 1.0:
            image = (image * 255).astype(np.uint8)
        ax.imshow(image)

        # 应用阈值
        if threshold is not None:
            uncertainty_map = uncertainty_map.copy()
            uncertainty_map[uncertainty_map < threshold] = 0

        # 叠加不确定性
        im = ax.imshow(
            uncertainty_map,
            cmap=self.uncertainty_cmap,
            alpha=alpha,
            interpolation='bilinear'
        )
        ax.set_title(title, fontsize=16, fontweight='bold')
        ax.axis('off')

        cbar = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        cbar.set_label('Uncertainty', fontsize=12)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')

        return fig

    def plot_comparison(
        self,
        image: np.ndarray,
        prediction: np.ndarray,
        uncertainty_map: np.ndarray,
        class_names: List[str] = None,
        save_path: Optional[str] = None
    ) -> plt.Figure:
        """
        对比显示：原图 | 预测 | 不确定性

        Args:
            image: 原始图像 [H, W, 3]
            prediction: 预测结果 [H, W] (类别索引)
            uncertainty_map: 不确定性图 [H, W]
            class_names: 类别名称列表
            save_path: 保存路径

        Returns:
            fig: matplotlib图形对象
        """
        fig, axes = plt.subplots(1, 3, figsize=(18, 6))

        # 原图
        if image.max() <= 1.0:
            image = (image * 255).astype(np.uint8)
        axes[0].imshow(image)
        axes[0].set_title('Original Image', fontsize=14, fontweight='bold')
        axes[0].axis('off')

        # 预测结果
        pred_colored = self._colorize_segmentation(prediction, class_names)
        axes[1].imshow(pred_colored)
        axes[1].set_title('Prediction', fontsize=14, fontweight='bold')
        axes[1].axis('off')

        # 不确定性
        im = axes[2].imshow(
            uncertainty_map,
            cmap=self.uncertainty_cmap,
            interpolation='bilinear'
        )
        axes[2].set_title('Uncertainty', fontsize=14, fontweight='bold')
        axes[2].axis('off')

        # 颜色条
        cbar = plt.colorbar(im, ax=axes[2], fraction=0.046, pad=0.04)
        cbar.set_label('Uncertainty', fontsize=12)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')

        return fig

    def plot_uncertainty_distribution(
        self,
        uncertainty_map: np.ndarray,
        bins: int = 50,
        title: str = "Uncertainty Distribution",
        save_path: Optional[str] = None
    ) -> plt.Figure:
        """
        绘制不确定性分布直方图

        Args:
            uncertainty_map: 不确定性图 [H, W]
            bins: 直方图分箱数
            title: 图表标题
            save_path: 保存路径

        Returns:
            fig: matplotlib图形对象
        """
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))

        flat = uncertainty_map.flatten()

        # 直方图
        axes[0].hist(flat, bins=bins, color='steelblue', alpha=0.7, edgecolor='black')
        axes[0].axvline(flat.mean(), color='red', linestyle='--',
                       linewidth=2, label=f'Mean: {flat.mean():.4f}')
        axes[0].axvline(flat.median(), color='green', linestyle='--',
                       linewidth=2, label=f'Median: {np.median(flat):.4f}')
        axes[0].set_xlabel('Uncertainty', fontsize=12)
        axes[0].set_ylabel('Frequency', fontsize=12)
        axes[0].set_title('Histogram', fontsize=14, fontweight='bold')
        axes[0].legend()
        axes[0].grid(alpha=0.3)

        # 累积分布
        sorted_vals = np.sort(flat)
        cumulative = np.arange(1, len(sorted_vals) + 1) / len(sorted_vals)
        axes[1].plot(sorted_vals, cumulative, color='steelblue', linewidth=2)
        axes[1].set_xlabel('Uncertainty', fontsize=12)
        axes[1].set_ylabel('Cumulative Probability', fontsize=12)
        axes[1].set_title('Cumulative Distribution', fontsize=14, fontweight='bold')
        axes[1].grid(alpha=0.3)

        plt.suptitle(title, fontsize=16, fontweight='bold', y=1.02)
        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')

        return fig

    def plot_roi_extraction(
        self,
        image: np.ndarray,
        uncertainty_map: np.ndarray,
        roi_boxes: List[Dict],
        title: str = "ROI Extraction based on Uncertainty",
        save_path: Optional[str] = None
    ) -> plt.Figure:
        """
        可视化基于不确定性的ROI提取

        Args:
            image: 原始图像 [H, W, 3]
            uncertainty_map: 不确定性图 [H, W]
            roi_boxes: ROI列表 [{'bbox': [x1,y1,x2,y2], 'mean_uncertainty': float}, ...]
            title: 图表标题
            save_path: 保存路径

        Returns:
            fig: matplotlib图形对象
        """
        fig, axes = plt.subplots(1, 2, figsize=(16, 8))

        # 左图：不确定性热图
        im = axes[0].imshow(
            uncertainty_map,
            cmap=self.uncertainty_cmap,
            interpolation='bilinear'
        )
        axes[0].set_title('Uncertainty Map', fontsize=14, fontweight='bold')
        axes[0].axis('off')
        plt.colorbar(im, ax=axes[0], fraction=0.046, pad=0.04)

        # 右图：原图 + ROI框
        if image.max() <= 1.0:
            image = (image * 255).astype(np.uint8)
        axes[1].imshow(image)

        # 绘制ROI框
        for i, roi in enumerate(roi_boxes):
            x1, y1, x2, y2 = roi['bbox']
            uncertainty = roi['mean_uncertainty']

            # 根据不确定性选择颜色
            color = plt.cm.get_cmap(self.uncertainty_cmap)(uncertainty)

            rect = mpatches.Rectangle              (x1, y1), x2 - x1, y2 - y1,
                linewidth=2, edgecolor=color, facecolor='none'
            )
            axes[1].add_patch(rect)

            # 添加标签
            axes[1].text(
                x1, y1 - 5,
                f'ROI {i+1}\nU={uncertainty:.3f}',
                color=color,
                fontsize=10,
                fontweight='bold',
                bbox=dict(boxstyle='round', facecolor='white', alpha=0.7)
            )

        axes[1].set_title(f'Extracted ROIs (n={len(roi_boxes)})',
                         fontsize=14, fontweight='bold')
        axes[1].axis('off')

        plt.suptitle(title, fontsize=16, fontweight='bold', y=0.98)
        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')

        return fig

    def plot_temporal_uncertainty(
        self,
        uncertainty_maps: List[np.ndarray],
        timestamps: List[str],
        title: str = "Temporal Uncertainty Evolution",
        save_path: Optional[str] = None
    ) -> plt.Figure:
        """
        可视化时序不确定性变化

        Args:
            uncertainty_maps: 不确定性图列表 [T, H, W]
            timestamps: 时间戳列表
            title: 图表标题
            save_path: 保存路径

        Returns:
            fig: matplotlib图形对象
        """
        T = len(uncertainty_maps)

        fig = plt.figure(figsize=(18, 10))

        # 上半部分：时序热图
        for i, (umap, ts) in enumerate(zip(uncertainty_maps, timestamps)):
            ax = plt.subplot(2, T, i + 1)
            im = ax.imshow(umap, cmap=self.uncertainty_cmap, interpolation='bilinear')
            ax.set_title(ts, fontsize=10)
            ax.axis('off')
            if i == T -             plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

        # 下半部分：统计趋势
        ax_trend = plt.subplot(2, 1, 2)

        mean_vals = [u.mean() for u in uncertainty_maps]
        std_vals = [u.std() for u in uncertainty_maps]
        max_vals = [u.max() for u in uncertainty_maps]

        x = np.arange(T)
        ax_trend.plot(x, mean_vals, 'o-', label='Mean', linewidth=2, markersize=8)
        ax_trend.plot(x, std_vals, 's-', label='Std', linewidth=2, markersize=8)
        ax_trend.plot(x, max_vals, '^-', label='Max', linewidth=2, markersize=8)

        ax_trend.set_xlabel('Time', fontsize=12)
        ax_trend.set_ylabel('Uncertainty', fontsize=12)
        ax_trend.set_title('Uncertainty Statistics Over Time', fontsize=14, fontweight='bold')
        ax_trend.set_xticks(x)
        ax_trend.set_xticklabels(timestamps, rotation=45, ha='right')
        ax_trend.legend(fontsize=12)
        ax_trend.grid(alpha=0.3)

        plt.suptitle(title, fontsize=16, fontweight='bold', y=0.98)
        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')

        return fig

    def _colorize_segmentation(
        self,        seg_map: np.ndarray,
        class_names: List[str] = None
    ) -> np.ndarray:
        """
        为分割结果着色

        Args:
            seg_map: 分割图 [H, W]
            class_names: 类别名称

        Returns:
            colored: 彩色分割图 [H, W, 3]
        """
        num_classes = int(seg_map.max()) + 1

        # 使用tab20颜色映射
        cmap = plt.cm.get_cmap('tab20', num_classes)
        colored = cmap(seg_map)[:, :, :3]  # 去掉alpha通道
        colored = (colored * 255).astype(np.uint8)

        return colored

    def create_uncertainty_report(
        self,
        image: np.ndarray,
        prediction: np.ndarray,
        uncertainty_map: np.ndarray,
        roi_boxes: List[Dict],
        stats: Dict,
        save_path: str
    ):
        """
        创建完整的不确定性分析报告

        Args:
            image: 原始图像
            prediction: 预测结果
            uncertainty_map: 不确定性图
            roi_boxes: ROI列表
            stats: 统计信息
            save_path: 保存路径
        """
        fig = plt.figure(figsize=(20, 12))

        # 1. 原图
        ax1 = plt.subplot(2, 3, 1)
        if image.max() <= 1.0:
            image = (image * 255).astype(np.uint8)
        ax1.imshow(image)
        ax1.set_title('Original Image', fontsize=14, fontweight='bold')
        ax1.axis('off')

        # 2. 预测
        ax2 = plt.subplot(2, 3, 2)
        pred_colored = self._colorize_segmentation(prediction)
        ax2.imshow(pred_colored)
        ax2.set_title('Prediction', fontsize=14, fontweight='bold')
        ax2.axis('off')

        # 3. 不确定性热图
        ax3 = plt.subplot(2, 3, 3)
        im = ax3.imshow(uncertainty_map, cmap=self.uncertainty_cmap, interpolation='bilinear')
        ax3.set_title('Uncertai', fontsize=14, fontweight='bold')
        ax3.axis('off')
        plt.colorbar(im, ax=ax3, fraction=0.046, pad=0.04)

        # 4. 叠加显示
        ax4 = plt.subplot(2, 3, 4)
        ax4.imshow(image)
        ax4.imshow(uncertainty_map, cmap=self.uncertainty_cmap, alpha=0.5, interpolation='bilinear')
        ax4.set_title('Overlay', fontsize=14, fontweight='bold')
        ax4.axis('off')

        # 5. ROI提取
        ax5 = plt.subplot(2, 3, 5)
        ax5.imshow(image)
        for i, roi in enumerate(roi_boxes[:10]):  # 最多显示10个
            x1, y1, x2, y2 = roi['bbox']
            rect = mpatches.Rectangle(
             , y1), x2 - x1, y2 - y1,
                linewidth=2, edgecolor='red', facecolor='none'
            )
            ax5.add_patch(rect)
        ax5.set_title(f'ROI Extraction (n={len(roi_boxes)})', fontsize=14, fontweight='bold')
        ax5.axis('off')

        # 6. 统计信息
        ax6 = plt.subplot(2, 3, 6)
        ax6.axis('off')

        stats_text = f"""
        Uncertainty Statistics:

        Mean:     {stats['mean']:.4f}
        Std:      {stats['std']:.4f}
        Min:      {stats['min']:.4f}
        Max:      {stats['max']:.4f}

        Percentiles:
        25th:     {stats['percentiles'].get(25, 0):.4f}
        50th:     {stats['percentiles'].get(50, 0):.4f}
        75th:     {stats['percentiles'].get(75, 0):.4f}
        95th:     {stats['percentiles'].get(95, 0):.4f}

        High Uncertainty Regions:
        Count:    {len(roi_boxes)}
        """

        ax6.text(0.1, 0.5, stats_text, fontsize=12, family='monospace',
                verticalalignment='center')

        plt.suptitle('Uncertainty Analysis Report', fontsize=18, fontweight='bold', y=0.98)
        plt.tight_layout()
        plt.savpath, dpi=300, bbox_inches='tight')
        plt.close()


# 使用示例
if __name__ == '__main__':
    # 模拟数据
    H, W = 512, 512
    image = np.random.rand(H, W, 3)
    prediction = np.random.randint(0, 9, (H, W))
    uncertainty_map = np.random.rand(H, W)

    # 模拟ROI
    roi_boxes = [
        {'bbox': [100, 100, 200, 200], 'mean_uncertainty': 0.8},
        {'bbox': [300, 300, 400, 400], 'mean_uncertainty': 0.6}
    ]

    # 创建可视化器
    visualizer = UncertaintyVisualizer()

    # 1. 不确定性热图
    visualizer.plot_uncertainty_heatmap(
        uncertainty_map,
        title="Uncertainty Heatmap",
        save_path="uncertainty_heatmap.png"
    )

    # 2. 叠加显示
    visualizer.plot_overlay(
        image,
        uncertainty_map,
        alpha=0.5,
        save_path="uncertainty_overlay.png"
    )

    # 3. 对比显示
    visualizer.plot_comparison(
        image,
        prediction,
        uncertainty_map,
        save_path="uncertainty_comparison.png"
    )

    # 4. ROI提取
    visualizer.plot_roi_extraction(
        image,
        uncertainty_map,
        roi_boxes,
        save_path="roi_extraction.png"
    )

    print("Visualizations saved!")
