"""
语义分割模型训练脚本
"""

import os
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torch.utils.tensorboard import SummaryWriter
from tqdm import tqdm
import numpy as np
from pathlib import Path
import argparse

from config import get_config, Config
from dataset import create_dataloaders, AgricultureDataset
from models import create_model, CombinedLoss
from utils import (
    MetricsCalculator,
    AverageMeter,
    EarlyStopping,
    save_checkpoint,
    load_checkpoint,
    visualize_predictions,
    plot_confusion_matrix,
    plot_training_curves
)


def compute_class_weights(data_root: str, num_classes: int = 9) -> torch.Tensor:
    """
    基于实际像素频率计算类别权重（inverse frequency）
    扫描训练集标签，统计每个类别的像素数，权重 = median_freq / class_freq
    Args:
        data_root: 数据集根路径
        num_classes: 类别数（含背景）
    Returns:
        class_weights: shape [num_classes]，已归一化
    """
    from PIL import Image
    print("\n正在统计数据集像素分布以计算类别权重...")
    labels_dir = Path(data_root) / "train" / "labels"
    classes = [
        "double_plant", "drydown", "endrow", "nutrient_deficiency",
        "planter_skip", "storm_damage", "waterway", "weed_cluster"
    ]
    # 统计每类像素总数
    pixel_counts = np.zeros(num_classes, dtype=np.float64)

    # 取第一个类的文件列表作为样本集
    sample_class_dir = labels_dir / classes[0]
    image_ids = [f.stem for f in sample_class_dir.glob("*.png")]

    for image_id in image_ids:
        label = np.zeros((512, 512), dtype=np.uint8)
        for class_idx, class_name in enumerate(classes, start=1):
            mask_path = labels_dir / class_name / f"{image_id}.png"
            if mask_path.exists():
                mask = np.array(Image.open(mask_path).convert("L"))
                label[mask > 0] = class_idx
        for c in range(num_classes):
            pixel_counts[c] += np.sum(label == c)

    total_pixels = pixel_counts.sum()
    class_freq = pixel_counts / total_pixels  # 各类别频率

    # 使用 median frequency balancing：weight_c = median(freq) / freq_c
    nonzero_freq = class_freq[class_freq > 0]
    median_freq = np.median(nonzero_freq)
    weights = np.where(class_freq > 0, median_freq / class_freq, 0.0)

    # 背景权重压缩：背景占比极大，即使 median 调整后仍需限制
    weights[0] = min(weights[0], 0.5)

    # 打印统计结果
    class_names = ["background"] + classes
    print(f"{'类别':<25} {'像素数':>12} {'频率':>8} {'权重':>8}")
    for i, (name, count, freq, w) in enumerate(zip(class_names, pixel_counts, class_freq, weights)):
        print(f"  [{i}] {name:<23} {int(count):>12,} {freq:>8.4f} {w:>8.4f}")

    weights_tensor = torch.tensor(weights, dtype=torch.float32)
    print(f"\n最终权重: {weights_tensor.tolist()}")
    return weights_tensor


class Trainer:
    """训练器"""

    def __init__(self, config: Config, resume_checkpoint: str = None):
        self.config = config
        self.device = torch.device(
            config.training.device if torch.cuda.is_available() else "cpu"
        )
        print(f"使用设备: {self.device}")

        # 设置随机种子
        self._set_seed(config.training.seed)

        # 创建数据加载器
        print("\n创建数据加载器...")
        self.train_loader, self.val_loader = create_dataloaders(
            data_root=config.data.data_root,
            batch_size=config.data.batch_size,
            num_workers=config.data.num_workers,
            use_nir=True  # v5: RGB+NIR 4通道，农业遥感场景NIR至关重要
        )

        # 创建模型
        print("\n创建模型...")
        self.model = create_model(
            model_name=config.model.segmentation_model,
            encoder_name=config.model.encoder_name,
            encoder_weights=config.model.encoder_weights,
            in_channels=config.model.in_channels,
            num_classes=config.data.num_classes
        ).to(self.device)

        # 损失函数
        # v5: 动态计算类别权重（基于实际像素分布的 inverse frequency）
        class_weights = compute_class_weights(
            data_root=config.data.data_root,
            num_classes=config.data.num_classes
        ).to(self.device)
        self.criterion = CombinedLoss(
            ce_weight=config.training.loss_weights["ce"],
            dice_weight=config.training.loss_weights["dice"],
            focal_weight=config.training.loss_weights["focal"],
            class_weights=class_weights,
            label_smoothing=0.1
        )

        # 优化器
        self.optimizer = self._create_optimizer()

        # 学习率调度器（含Warmup）
        self.scheduler = self._create_scheduler()

        # AMP GradScaler
        self.scaler = torch.cuda.amp.GradScaler(enabled=config.training.use_amp)

        # 早停
        self.early_stopping = EarlyStopping(
            patience=config.training.early_stopping_patience,
            mode="max"  # 监控IoU，越大越好
        )

        # TensorBoard
        if config.log.use_tensorboard:
            self.writer = SummaryWriter(log_dir=config.log.log_dir)
        else:
            self.writer = None

        # 训练历史
        self.train_losses = []
        self.val_losses = []
        self.train_ious = []
        self.val_ious = []
        self.best_iou = 0.0
        self.start_epoch = 1

        # 恢复检查点
        if resume_checkpoint:
            print(f"\n从检查点恢复训练: {resume_checkpoint}")
            self.start_epoch = load_checkpoint(
                self.model,
                self.optimizer,
                resume_checkpoint,
                self.device
            ) + 1  # 从下一个epoch开始
            print(f"将从 Epoch {self.start_epoch} 继续训练")

    def _set_seed(self, seed: int):
        """设置随机种子"""
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        np.random.seed(seed)

    def _create_optimizer(self):
        """创建优化器"""
        config = self.config.training
        if config.optimizer.lower() == "adam":
            return torch.optim.Adam(
                self.model.parameters(),
                lr=config.learning_rate,
                weight_decay=config.weight_decay
            )
        elif config.optimizer.lower() == "adamw":
            return torch.optim.AdamW(
                self.model.parameters(),
                lr=config.learning_rate,
                weight_decay=config.weight_decay
            )
        elif config.optimizer.lower() == "sgd":
            return torch.optim.SGD(
                self.model.parameters(),
                lr=config.learning_rate,
                momentum=0.9,
                weight_decay=config.weight_decay
            )
        else:
            raise ValueError(f"不支持的优化器: {config.optimizer}")

    def _create_scheduler(self):
        """创建学习率调度器（含Warmup）"""
        config = self.config.training
        warmup_epochs = config.warmup_epochs

        if config.scheduler.lower() == "cosine":
            # 主调度器：Cosine Annealing
            main_scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
                self.optimizer,
                T_max=config.epochs - warmup_epochs,
                eta_min=config.min_lr
            )
        elif config.scheduler.lower() == "step":
            main_scheduler = torch.optim.lr_scheduler.StepLR(
                self.optimizer, step_size=30, gamma=0.1
            )
        elif config.scheduler.lower() == "plateau":
            main_scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
                self.optimizer, mode="max", factor=0.5, patience=5
            )
        else:
            return None

        if warmup_epochs > 0:
            warmup_scheduler = torch.optim.lr_scheduler.LinearLR(
                self.optimizer,
                start_factor=0.01,
                end_factor=1.0,
                total_iters=warmup_epochs
            )
            return torch.optim.lr_scheduler.SequentialLR(
                self.optimizer,
                schedulers=[warmup_scheduler, main_scheduler],
                milestones=[warmup_epochs]
            )
        return main_scheduler

    def train_epoch(self, epoch: int):
        """训练一个epoch"""
        # 编码器冻结/解冻策略
        freeze_epochs = self.config.training.freeze_encoder_epochs
        if epoch == 1 and freeze_epochs > 0:
            for param in self.model.model.encoder.parameters():
                param.requires_grad = False
            print(f"编码器已冻结 (前 {freeze_epochs} 个epoch)")
        elif epoch == freeze_epochs + 1:
            for param in self.model.model.encoder.parameters():
                param.requires_grad = True
            print("编码器已解冻，开始全参数微调")

        self.model.train()
        loss_meter = AverageMeter()
        metrics_calc = MetricsCalculator(self.config.data.num_classes)

        pbar = tqdm(self.train_loader, desc=f"Epoch {epoch}/{self.config.training.epochs}")
        for batch_idx, (images, targets) in enumerate(pbar):
            images = images.to(self.device)
            targets = targets.to(self.device)

            # 前向传播（AMP）
            with torch.cuda.amp.autocast(enabled=self.config.training.use_amp):
                outputs = self.model(images)
                loss = self.criterion(outputs, targets)

            # 反向传播（AMP scaler）
            self.optimizer.zero_grad()
            self.scaler.scale(loss).backward()

            # 梯度裁剪
            if self.config.training.grad_clip > 0:
                self.scaler.unscale_(self.optimizer)
                torch.nn.utils.clip_grad_norm_(
                    self.model.parameters(),
                    self.config.training.grad_clip
                )

            self.scaler.step(self.optimizer)
            self.scaler.update()

            # 更新统计
            loss_meter.update(loss.item(), images.size(0))
            metrics_calc.update(outputs.detach(), targets)

            # 更新进度条
            pbar.set_postfix({"loss": f"{loss_meter.avg:.4f}"})

            # 记录到TensorBoard
            if self.writer and batch_idx % self.config.log.log_interval == 0:
                global_step = epoch * len(self.train_loader) + batch_idx
                self.writer.add_scalar("train/batch_loss", loss.item(), global_step)

        # 计算指标
        metrics = metrics_calc.compute_metrics()

        return loss_meter.avg, metrics["mean_iou"]

    @torch.no_grad()
    def validate(self, epoch: int):
        """验证"""
        self.model.eval()
        loss_meter = AverageMeter()
        metrics_calc = MetricsCalculator(self.config.data.num_classes)

        vis_images, vis_targets, vis_preds = None, None, None

        pbar = tqdm(self.val_loader, desc="Validating")
        for batch_idx, (images, targets) in enumerate(pbar):
            images = images.to(self.device)
            targets = targets.to(self.device)

            # 前向传播
            outputs = self.model(images)
            loss = self.criterion(outputs, targets)

            # 更新统计
            loss_meter.update(loss.item(), images.size(0))
            metrics_calc.update(outputs, targets)

            # 保存第一个batch用于可视化
            if batch_idx == 0:
                vis_images = images[:4].cpu()
                vis_targets = targets[:4].cpu()
                vis_preds = outputs[:4].cpu()

            pbar.set_postfix({"loss": f"{loss_meter.avg:.4f}"})

        # 计算指标
        metrics = metrics_calc.compute_metrics()

        # 可视化预测结果
        if vis_images is not None:
            save_path = Path(self.config.log.output_dir) / f"predictions_epoch_{epoch}.png"
            visualize_predictions(
                vis_images,
                vis_targets,
                vis_preds,
                self.config.data.class_names,
                str(save_path)
            )

        return loss_meter.avg, metrics["mean_iou"], metrics

    def train(self):
        """完整训练流程"""
        print("\n开始训练...")
        print(f"训练集大小: {len(self.train_loader.dataset)}")
        print(f"验证集大小: {len(self.val_loader.dataset)}")
        print(f"批次大小: {self.config.data.batch_size}")
        print(f"训练轮数: {self.config.training.epochs}")

        for epoch in range(self.start_epoch, self.config.training.epochs + 1):
            print(f"\n{'='*50}")
            print(f"Epoch {epoch}/{self.config.training.epochs}")
            print(f"{'='*50}")

            # 训练
            train_loss, train_iou = self.train_epoch(epoch)
            self.train_losses.append(train_loss)
            self.train_ious.append(train_iou)

            # 验证
            val_loss, val_iou, val_metrics = self.validate(epoch)
            self.val_losses.append(val_loss)
            self.val_ious.append(val_iou)

            # 学习率调度
            if self.scheduler:
                if isinstance(self.scheduler, torch.optim.lr_scheduler.ReduceLROnPlateau):
                    self.scheduler.step(val_iou)
                else:
                    self.scheduler.step()

            # 当前学习率
            current_lr = self.optimizer.param_groups[0]["lr"]

            # 打印结果
            print(f"\n训练 - Loss: {train_loss:.4f}, IoU: {train_iou:.4f}")
            print(f"验证 - Loss: {val_loss:.4f}, IoU: {val_iou:.4f}")
            # 打印各类别IoU，追踪稀有类进度
            if "iou_per_class" in val_metrics:
                class_names = self.config.data.class_names
                for i, (name, cls_iou) in enumerate(zip(class_names[1:], val_metrics["iou_per_class"][1:])):
                    print(f"  [{i+1}] {name}: {cls_iou:.4f}")
            print(f"学习率: {current_lr:.6f}")

            # TensorBoard记录
            if self.writer:
                self.writer.add_scalar("train/loss", train_loss, epoch)
                self.writer.add_scalar("train/iou", train_iou, epoch)
                self.writer.add_scalar("val/loss", val_loss, epoch)
                self.writer.add_scalar("val/iou", val_iou, epoch)
                self.writer.add_scalar("lr", current_lr, epoch)

                # 记录详细指标
                for key, value in val_metrics.items():
                    if not key.startswith("iou_class") and key != "iou_per_class":
                        self.writer.add_scalar(f"val/{key}", value, epoch)

            # 保存最佳模型
            if val_iou > self.best_iou:
                self.best_iou = val_iou
                save_path = Path(self.config.log.checkpoint_dir) / f"best_model_v4_epoch{epoch}_iou{val_iou:.4f}.pth"
                save_checkpoint(
                    self.model,
                    self.optimizer,
                    epoch,
                    {"val_iou": val_iou, "val_loss": val_loss},
                    str(save_path)
                )
                print(f"✓ 保存最佳模型 (IoU: {val_iou:.4f})")

            # 定期保存检查点
            if epoch % self.config.log.save_interval == 0:
                save_path = Path(self.config.log.checkpoint_dir) / f"checkpoint_epoch_{epoch}.pth"
                save_checkpoint(
                    self.model,
                    self.optimizer,
                    epoch,
                    {"val_iou": val_iou, "val_loss": val_loss},
                    str(save_path)
                )

            # 早停检查
            if self.early_stopping(val_iou):
                print(f"\n早停触发！最佳IoU: {self.best_iou:.4f}")
                break

        # 训练结束
        print("\n训练完成！")
        print(f"最佳验证IoU: {self.best_iou:.4f}")

        # 绘制训练曲线
        save_path = Path(self.config.log.output_dir) / "training_curves.png"
        plot_training_curves(
            self.train_losses,
            self.val_losses,
            self.train_ious,
            self.val_ious,
            "IoU",
            str(save_path)
        )

        if self.writer:
            self.writer.close()


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="训练语义分割模型")
    parser.add_argument("--model", type=str, default="unet", help="模型架构")
    parser.add_argument("--encoder", type=str, default="resnet50", help="编码器")
    parser.add_argument("--epochs", type=int, default=100, help="训练轮数")
    parser.add_argument("--batch_size", type=int, default=8, help="批次大小")
    parser.add_argument("--lr", type=float, default=1e-4, help="学习率")
    parser.add_argument("--resume", type=str, default=None, help="恢复训练的检查点路径")
    args = parser.parse_args()

    # 加载配置
    config = get_config()

    # 更新配置
    if args.model:
        config.model.segmentation_model = args.model
    if args.encoder:
        config.model.encoder_name = args.encoder
    if args.epochs:
        config.training.epochs = args.epochs
    if args.batch_size:
        config.data.batch_size = args.batch_size
    if args.lr:
        config.training.learning_rate = args.lr

    # 创建训练器（支持断点恢复）
    trainer = Trainer(config, resume_checkpoint=args.resume)

    # 开始训练
    trainer.train()


if __name__ == "__main__":
    main()
