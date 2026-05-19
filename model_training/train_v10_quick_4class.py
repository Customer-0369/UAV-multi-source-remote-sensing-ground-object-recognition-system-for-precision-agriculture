"""
V10训练脚本 - 4类简化版完整数据集训练
架构: DeepLabV3+ (EfficientNet-B2) + RGB+NIR 4通道
策略: V5架构 + 4类简化 + 动态权重 + 完整数据集（56,944张）
"""

import os
import sys
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torch.utils.tensorboard import SummaryWriter
from tqdm import tqdm
import numpy as np
from pathlib import Path
import argparse
from PIL import Image

# 导入V10数据集
from dataset_v10_4class import (
    AgricultureDatasetV10,
    create_dataloaders_v10
)

# 导入模型和工具（复用现有代码）
from models import create_model, CombinedLoss
from utils import (
    AverageMeter,
    EarlyStopping,
    save_checkpoint
)


class MetricsAccumulator:
    """在线累积混淆矩阵，避免存储大量预测结果"""
    def __init__(self, num_classes: int):
        self.num_classes = num_classes
        self.intersection = np.zeros(num_classes, dtype=np.int64)
        self.union = np.zeros(num_classes, dtype=np.int64)
        self.total_correct = 0
        self.total_pixels = 0

    def update(self, preds: torch.Tensor, targets: torch.Tensor):
        """更新混淆矩阵"""
        preds = torch.argmax(preds, dim=1).cpu().numpy()
        targets = targets.cpu().numpy()

        for cls in range(self.num_classes):
            pred_mask = (preds == cls)
            target_mask = (targets == cls)
            self.intersection[cls] += np.sum(pred_mask & target_mask)
            self.union[cls] += np.sum(pred_mask | target_mask)

        self.total_correct += np.sum(preds == targets)
        self.total_pixels += preds.size

    def compute_metrics(self):
        """计算IoU和准确率"""
        iou_per_class = np.where(
            self.union > 0,
            self.intersection / self.union,
            0.0
        )
        mean_iou = np.mean(iou_per_class[self.union > 0])
        accuracy = self.total_correct / self.total_pixels if self.total_pixels > 0 else 0.0

        return {
            "mean_iou": mean_iou,
            "iou_per_class": iou_per_class,
            "accuracy": accuracy
        }


def compute_class_weights_4class(data_root: str, num_classes: int = 4) -> torch.Tensor:
    """
    基于实际像素频率计算4类权重
    扫描10%快速训练集，统计4类像素分布
    """
    print("\n正在统计4类数据集像素分布...")
    labels_dir = Path(data_root) / "train" / "labels"

    # 9类原始类别
    classes_9 = [
        "double_plant", "drydown", "endrow", "nutrient_deficiency",
        "planter_skip", "storm_damage", "waterway", "weed_cluster"
    ]

    # 9类到4类的映射
    class_mapping = AgricultureDatasetV10.CLASS_MAPPING

    # 统计4类像素总数
    pixel_counts = np.zeros(num_classes, dtype=np.float64)

    # 获取样本列表
    sample_class_dir = labels_dir / classes_9[0]
    image_ids = [f.stem for f in sample_class_dir.glob("*.png")]

    print(f"扫描 {len(image_ids)} 张图像...")

    for image_id in tqdm(image_ids, desc="统计像素分布"):
        # 加载9类标签
        label_9class = np.zeros((512, 512), dtype=np.uint8)
        for class_idx, class_name in enumerate(classes_9, start=1):
            mask_path = labels_dir / class_name / f"{image_id}.png"
            if mask_path.exists():
                mask = np.array(Image.open(mask_path).convert("L"))
                label_9class[mask > 0] = class_idx

        # 映射到4类
        label_4class = np.zeros_like(label_9class, dtype=np.uint8)
        for old_class, new_class in class_mapping.items():
            label_4class[label_9class == old_class] = new_class

        # 统计各类像素数
        for c in range(num_classes):
            pixel_counts[c] += np.sum(label_4class == c)

    total_pixels = pixel_counts.sum()
    class_freq = pixel_counts / total_pixels

    # Median frequency balancing
    nonzero_freq = class_freq[class_freq > 0]
    median_freq = np.median(nonzero_freq)
    weights = np.where(class_freq > 0, median_freq / class_freq, 0.0)

    # 背景权重压缩（背景占比极大）
    weights[0] = min(weights[0], 0.5)

    # 打印统计结果
    class_names_4 = AgricultureDatasetV10.CLASS_NAMES_4
    print(f"\n{'类别':<25} {'像素数':>15} {'频率':>8} {'权重':>8}")
    for i, (name, count, freq, w) in enumerate(zip(class_names_4, pixel_counts, class_freq, weights)):
        print(f"  [{i}] {name:<23} {int(count):>15,} {freq:>8.4f} {w:>8.4f}")

    weights_tensor = torch.tensor(weights, dtype=torch.float32)
    print(f"\n最终权重: {weights_tensor.tolist()}")
    return weights_tensor


class TrainerV10:
    """V10训练器 - 4类简化版"""

    def __init__(self, args):
        self.args = args
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"使用设备: {self.device}")

        # 设置随机种子
        torch.manual_seed(42)
        torch.cuda.manual_seed_all(42)
        np.random.seed(42)

        # 创建数据加载器
        print("\n创建V10数据加载器 (4类)...")
        self.train_loader, self.val_loader = create_dataloaders_v10(
            data_root=args.data_root,
            batch_size=args.batch_size,
            num_workers=4,
            use_nir=True,
            val_data_root=args.val_data_root
        )

        # 创建模型
        print("\n创建模型: DeepLabV3+ (EfficientNet-B2)...")
        self.model = create_model(
            model_name="deeplabv3+",
            encoder_name="efficientnet-b2",
            encoder_weights="imagenet",
            in_channels=4,  # RGB+NIR
            num_classes=4   # 4类简化
        ).to(self.device)

        # 计算动态类别权重
        class_weights = compute_class_weights_4class(
            data_root=args.data_root,
            num_classes=4
        ).to(self.device)

        # 损失函数（V5原版：CE + Dice，不用Focal Loss）
        self.criterion = CombinedLoss(
            ce_weight=1.0,
            dice_weight=2.0,
            focal_weight=0.0,  # 不使用Focal Loss
            class_weights=class_weights,
            label_smoothing=0.1
        )

        # 优化器
        self.optimizer = torch.optim.AdamW(
            self.model.parameters(),
            lr=args.lr,
            weight_decay=5e-4
        )

        # 学习率调度器（Warmup + Cosine）
        warmup_epochs = 3
        main_scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
            self.optimizer,
            T_max=args.epochs - warmup_epochs,
            eta_min=1e-7
        )
        warmup_scheduler = torch.optim.lr_scheduler.LinearLR(
            self.optimizer,
            start_factor=0.01,
            end_factor=1.0,
            total_iters=warmup_epochs
        )
        self.scheduler = torch.optim.lr_scheduler.SequentialLR(
            self.optimizer,
            schedulers=[warmup_scheduler, main_scheduler],
            milestones=[warmup_epochs]
        )

        # AMP
        self.scaler = torch.cuda.amp.GradScaler(enabled=True)

        # 早停
        self.early_stopping = EarlyStopping(patience=15, mode="max")

        # TensorBoard
        self.writer = SummaryWriter(log_dir="./logs_v10")

        # 训练历史
        self.best_iou = 0.0

        # 创建检查点目录
        os.makedirs(args.checkpoint_dir, exist_ok=True)

    def train_epoch(self, epoch: int):
        """训练一个epoch"""
        self.model.train()
        loss_meter = AverageMeter()
        metrics_acc = MetricsAccumulator(num_classes=4)

        pbar = tqdm(self.train_loader, desc=f"训练")
        for images, targets in pbar:
            images = images.to(self.device)
            targets = targets.to(self.device)

            # 前向传播（AMP）
            with torch.cuda.amp.autocast(enabled=True):
                outputs = self.model(images)
                loss = self.criterion(outputs, targets)

            # 反向传播
            self.optimizer.zero_grad()
            self.scaler.scale(loss).backward()

            # 梯度裁剪
            self.scaler.unscale_(self.optimizer)
            torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)

            self.scaler.step(self.optimizer)
            self.scaler.update()

            # 更新统计
            loss_meter.update(loss.item(), images.size(0))
            metrics_acc.update(outputs.detach(), targets)

            # 更新进度条
            pbar.set_postfix({"loss": f"{loss.item():.4f}", "iou": f"{metrics_acc.compute_metrics()['mean_iou']:.4f}"})

        metrics = metrics_acc.compute_metrics()
        return loss_meter.avg, metrics["mean_iou"], metrics["iou_per_class"]

    @torch.no_grad()
    def validate(self, epoch: int):
        """验证"""
        self.model.eval()
        loss_meter = AverageMeter()
        metrics_acc = MetricsAccumulator(num_classes=4)

        pbar = tqdm(self.val_loader, desc="验证")
        for images, targets in pbar:
            images = images.to(self.device)
            targets = targets.to(self.device)

            outputs = self.model(images)
            loss = self.criterion(outputs, targets)

            loss_meter.update(loss.item(), images.size(0))
            metrics_acc.update(outputs, targets)

            pbar.set_postfix({"loss": f"{loss.item():.4f}", "iou": f"{metrics_acc.compute_metrics()['mean_iou']:.4f}"})

        metrics = metrics_acc.compute_metrics()
        return loss_meter.avg, metrics["mean_iou"], metrics["iou_per_class"]

    def train(self):
        """完整训练流程"""
        print("\n" + "="*60)
        print("V10训练配置:")
        print(f"  模型: DeepLabV3+ (EfficientNet-B2)")
        print(f"  输入: RGB+NIR 4通道")
        print(f"  类别: 4类 (background, nutrient_deficiency, drydown, weed_cluster)")
        print(f"  训练集: {len(self.train_loader.dataset)} 张")
        print(f"  验证集: {len(self.val_loader.dataset)} 张")
        print(f"  Batch size: {self.args.batch_size}")
        print(f"  Epochs: {self.args.epochs}")
        print(f"  学习率: {self.args.lr}")
        print("="*60 + "\n")

        for epoch in range(1, self.args.epochs + 1):
            print(f"\nEpoch {epoch}/{self.args.epochs}")
            print("-"*60)

            # 训练
            train_loss, train_iou, train_iou_per_class = self.train_epoch(epoch)

            # 验证
            val_loss, val_iou, val_iou_per_class = self.validate(epoch)

            # 学习率调度
            self.scheduler.step()
            current_lr = self.optimizer.param_groups[0]["lr"]

            # 打印结果
            print(f"\n训练 - Loss: {train_loss:.4f}, IoU: {train_iou:.4f}")
            print(f"验证 - Loss: {val_loss:.4f}, IoU: {val_iou:.4f}")
            print(f"学习率: {current_lr:.6f}")

            print("\n各类别IoU:")
            class_names = AgricultureDatasetV10.CLASS_NAMES_4
            for i, (name, iou) in enumerate(zip(class_names, val_iou_per_class)):
                print(f"  [{i}] {name:<25}: {iou:.4f}")

            # TensorBoard
            self.writer.add_scalar("train/loss", train_loss, epoch)
            self.writer.add_scalar("train/iou", train_iou, epoch)
            self.writer.add_scalar("val/loss", val_loss, epoch)
            self.writer.add_scalar("val/iou", val_iou, epoch)
            self.writer.add_scalar("lr", current_lr, epoch)

            # 保存最佳模型
            if val_iou > self.best_iou:
                self.best_iou = val_iou
                save_path = Path(self.args.checkpoint_dir) / f"best_model_v10_epoch{epoch}_iou{val_iou:.4f}.pth"
                save_checkpoint(
                    self.model,
                    self.optimizer,
                    epoch,
                    {"val_iou": val_iou, "val_loss": val_loss},
                    str(save_path)
                )
                print(f"✅ 保存最佳模型: {save_path}")

            # 早停检查
            if self.early_stopping(val_iou):
                print(f"\n早停触发！最佳IoU: {self.best_iou:.4f}")
                break

        # 训练结束
        print("\n" + "="*60)
        print("训练完成！")
        print(f"最佳验证IoU: {self.best_iou:.4f}")
        print("="*60)

        # 判断结果
        if self.best_iou >= 0.35:
            print("\n✅ 验证成功！IoU >= 0.35")
            print("建议：使用完整数据集训练100 epochs")
        elif self.best_iou >= 0.30:
            print("\n⚠️ 勉强通过，IoU 0.30-0.35")
            print("建议：调整类别权重后再试，或使用完整数据集")
        else:
            print("\n❌ 验证失败！IoU < 0.30")
            print("建议：考虑切换到其他数据集（如WeedMap）")

        self.writer.close()


def main():
    parser = argparse.ArgumentParser(description="V10训练 - 4类简化版快速验证")
    parser.add_argument("--data_root", type=str,
                        default="/home/fhn/Agriculture-Vision-2021/quick_train",
                        help="10%快速数据集路径")
    parser.add_argument("--val_data_root", type=str,
                        default="/home/fhn/Agriculture-Vision-2021",
                        help="验证集路径（完整数据集）")
    parser.add_argument("--batch_size", type=int, default=16, help="批次大小")
    parser.add_argument("--epochs", type=int, default=30, help="训练轮数")
    parser.add_argument("--lr", type=float, default=5e-5, help="学习率（V5原版）")
    parser.add_argument("--checkpoint_dir", type=str, default="./checkpoints_v10",
                        help="检查点保存目录")
    args = parser.parse_args()

    # 创建训练器
    trainer = TrainerV10(args)

    # 开始训练
    trainer.train()


if __name__ == "__main__":
    main()
