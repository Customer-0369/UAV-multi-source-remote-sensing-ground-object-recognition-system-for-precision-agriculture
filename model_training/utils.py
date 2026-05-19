"""
训练工具函数
包括指标计算、日志记录、可视化等
"""

import torch
import numpy as np
from typing import Dict, List, Tuple
from sklearn.metrics import confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path


class MetricsCalculator:
    """评估指标计算器"""

    def __init__(self, num_classes: int, ignore_index: int = -100):
        self.num_classes = num_classes
        self.ignore_index = ignore_index
        self.reset()

    def reset(self):
        """重置统计"""
        self.confusion_matrix = np.zeros((self.num_classes, self.num_classes))

    def update(self, pred: torch.Tensor, target: torch.Tensor):
        """更新统计

        Args:
            pred: 预测结果 [B, C, H, W] 或 [B, H, W]
            target: 真实标签 [B, H, W]
        """
        # 如果pred是logits，转换为类别
        if pred.dim() == 4:
            pred = pred.argmax(dim=1)

        # 转换为numpy
        pred = pred.cpu().numpy().flatten()
        target = target.cpu().numpy().flatten()

        # 过滤ignore_index
        mask = target != self.ignore_index
        pred = pred[mask]
        target = target[mask]

        # 更新混淆矩阵
        cm = confusion_matrix(target, pred, labels=range(self.num_classes))
        self.confusion_matrix += cm

    def compute_iou(self) -> Tuple[float, np.ndarray]:
        """计算IoU (Intersection over Union)"""
        # 每个类别的IoU
        intersection = np.diag(self.confusion_matrix)
        union = (
            self.confusion_matrix.sum(axis=1) +
            self.confusion_matrix.sum(axis=0) -
            intersection
        )

        # 避免除零
        iou = np.divide(
            intersection,
            union,
            out=np.zeros_like(intersection, dtype=float),
            where=union != 0
        )

        # 平均IoU（忽略背景类）
        mean_iou = np.mean(iou[1:])  # 不包括背景

        return mean_iou, iou

    def compute_dice(self) -> Tuple[float, np.ndarray]:
        """计算Dice系数"""
        intersection = np.diag(self.confusion_matrix)
        dice = np.divide(
            2 * intersection,
            self.confusion_matrix.sum(axis=1) + self.confusion_matrix.sum(axis=0),
            out=np.zeros_like(intersection, dtype=float),
            where=(self.confusion_matrix.sum(axis=1) + self.confusion_matrix.sum(axis=0)) != 0
        )

        mean_dice = np.mean(dice[1:])
        return mean_dice, dice

    def compute_pixel_accuracy(self) -> float:
        """计算像素准确率"""
        correct = np.diag(self.confusion_matrix).sum()
        total = self.confusion_matrix.sum()
        return correct / total if total > 0 else 0.0

    def compute_metrics(self) -> Dict[str, float]:
        """计算所有指标"""
        mean_iou, class_iou = self.compute_iou()
        mean_dice, class_dice = self.compute_dice()
        pixel_acc = self.compute_pixel_accuracy()

        metrics = {
            "pixel_accuracy": pixel_acc,
            "mean_iou": mean_iou,
            "mean_dice": mean_dice,
            "iou_per_class": class_iou.tolist()
        }

        # 添加每个类别的IoU
        for i, iou in enumerate(class_iou):
            metrics[f"iou_class_{i}"] = iou

        return metrics


class AverageMeter:
    """平均值计算器"""

    def __init__(self):
        self.reset()

    def reset(self):
        self.val = 0
        self.avg = 0
        self.sum = 0
        self.count = 0

    def update(self, val, n=1):
        self.val = val
        self.sum += val * n
        self.count += n
        self.avg = self.sum / self.count


class EarlyStopping:
    """早停机制"""

    def __init__(self, patience: int = 10, min_delta: float = 0.0, mode: str = "min"):
        """
        Args:
            patience: 容忍的epoch数
            min_delta: 最小改善量
            mode: 'min' 或 'max'
        """
        self.patience = patience
        self.min_delta = min_delta
        self.mode = mode
        self.counter = 0
        self.best_score = None
        self.early_stop = False

    def __call__(self, score: float) -> bool:
        """检查是否应该早停"""
        if self.best_score is None:
            self.best_score = score
            return False

        # 检查是否有改善
        if self.mode == "min":
            improved = score < (self.best_score - self.min_delta)
        else:
            improved = score > (self.best_score + self.min_delta)

        if improved:
            self.best_score = score
            self.counter = 0
        else:
            self.counter += 1
            if self.counter >= self.patience:
                self.early_stop = True

        return self.early_stop


def save_checkpoint(
    model: torch.nn.Module,
    optimizer: torch.optim.Optimizer,
    epoch: int,
    metrics: Dict[str, float],
    save_path: str
):
    """保存检查点"""
    checkpoint = {
        "epoch": epoch,
        "model_state_dict": model.state_dict(),
        "optimizer_state_dict": optimizer.state_dict(),
        "metrics": metrics
    }
    torch.save(checkpoint, save_path)
    print(f"检查点已保存: {save_path}")


def load_checkpoint(
    model: torch.nn.Module,
    optimizer: torch.optim.Optimizer,
    checkpoint_path: str,
    device: str = "cuda"
) -> int:
    """加载检查点"""
    checkpoint = torch.load(checkpoint_path, map_location=device)
    model.load_state_dict(checkpoint["model_state_dict"])
    optimizer.load_state_dict(checkpoint["optimizer_state_dict"])
    epoch = checkpoint["epoch"]
    print(f"检查点已加载: {checkpoint_path}, Epoch: {epoch}")
    return epoch


def visualize_predictions(
    images: torch.Tensor,
    targets: torch.Tensor,
    predictions: torch.Tensor,
    class_names: List[str],
    save_path: str,
    num_samples: int = 4
):
    """可视化预测结果"""
    # 转换为numpy
    images = images.cpu().numpy()
    targets = targets.cpu().numpy()
    predictions = predictions.argmax(dim=1).cpu().numpy()

    # 只显示前num_samples个样本
    num_samples = min(num_samples, images.shape[0])

    fig, axes = plt.subplots(num_samples, 3, figsize=(15, 5 * num_samples))
    if num_samples == 1:
        axes = axes.reshape(1, -1)

    for i in range(num_samples):
        # RGB图像（前3个通道）
        rgb = images[i, :3].transpose(1, 2, 0)
        rgb = (rgb - rgb.min()) / (rgb.max() - rgb.min())  # 归一化到[0,1]

        # 显示RGB图像
        axes[i, 0].imshow(rgb)
        axes[i, 0].set_title("RGB Image")
        axes[i, 0].axis("off")

        # 显示真实标签
        axes[i, 1].imshow(targets[i], cmap="tab10", vmin=0, vmax=len(class_names)-1)
        axes[i, 1].set_title("Ground Truth")
        axes[i, 1].axis("off")

        # 显示预测结果
        axes[i, 2].imshow(predictions[i], cmap="tab10", vmin=0, vmax=len(class_names)-1)
        axes[i, 2].set_title("Prediction")
        axes[i, 2].axis("off")

    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.close()


def plot_confusion_matrix(
    cm: np.ndarray,
    class_names: List[str],
    save_path: str
):
    """绘制混淆矩阵"""
    plt.figure(figsize=(12, 10))
    sns.heatmap(
        cm,
        annot=True,
        fmt=".0f",
        cmap="Blues",
        xticklabels=class_names,
        yticklabels=class_names
    )
    plt.title("Confusion Matrix")
    plt.ylabel("True Label")
    plt.xlabel("Predicted Label")
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.close()


def plot_training_curves(
    train_losses: List[float],
    val_losses: List[float],
    train_metrics: List[float],
    val_metrics: List[float],
    metric_name: str,
    save_path: str
):
    """绘制训练曲线"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5))

    # 损失曲线
    epochs = range(1, len(train_losses) + 1)
    ax1.plot(epochs, train_losses, "b-", label="Train Loss")
    ax1.plot(epochs, val_losses, "r-", label="Val Loss")
    ax1.set_xlabel("Epoch")
    ax1.set_ylabel("Loss")
    ax1.set_title("Training and Validation Loss")
    ax1.legend()
    ax1.grid(True)

    # 指标曲线
    ax2.plot(epochs, train_metrics, "b-", label=f"Train {metric_name}")
    ax2.plot(epochs, val_metrics, "r-", label=f"Val {metric_name}")
    ax2.set_xlabel("Epoch")
    ax2.set_ylabel(metric_name)
    ax2.set_title(f"Training and Validation {metric_name}")
    ax2.legend()
    ax2.grid(True)

    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.close()


if __name__ == "__main__":
    # 测试指标计算
    print("测试指标计算...")
    metrics_calc = MetricsCalculator(num_classes=9)

    # 模拟预测和标签
    pred = torch.randint(0, 9, (2, 512, 512))
    target = torch.randint(0, 9, (2, 512, 512))

    metrics_calc.update(pred, target)
    metrics = metrics_calc.compute_metrics()

    print("\n评估指标:")
    for key, value in metrics.items():
        if not key.startswith("iou_class"):
            print(f"  {key}: {value:.4f}")

    # 测试早停
    print("\n测试早停机制...")
    early_stopping = EarlyStopping(patience=3, mode="min")

    losses = [1.0, 0.9, 0.85, 0.84, 0.84, 0.84, 0.84]
    for epoch, loss in enumerate(losses):
        should_stop = early_stopping(loss)
        print(f"Epoch {epoch}: Loss={loss:.2f}, Counter={early_stopping.counter}, Stop={should_stop}")
        if should_stop:
            break
