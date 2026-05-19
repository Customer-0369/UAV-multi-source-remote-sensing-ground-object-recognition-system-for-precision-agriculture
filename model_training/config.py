"""
训练配置文件
"""

import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Tuple, Optional


@dataclass
class DataConfig:
    """数据配置"""
    # 数据集路径
    data_root: str = r"/home/fhn/Agriculture-Vision-2021"  # 服务器路径（2026-03-31更新：服务器升级后路径变更）
    train_dir: str = "train"
    val_dir: str = "val"
    test_dir: str = "test"

    # 图像配置
    img_size: Tuple[int, int] = (512, 512)
    num_channels: int = 4  # RGB+NDVI (v6: 植被指数增强)

    # 类别配置
    num_classes: int = 9
    class_names: List[str] = field(default_factory=lambda: [
        "background",
        "double_plant",
        "drydown",
        "endrow",
        "nutrient_deficiency",
        "planter_skip",
        "storm_damage",
        "waterway",
        "weed_cluster"
    ])

    # 数据加载
    batch_size: int = 16  # 改进：从8增加到16，充分利用GPU
    num_workers: int = 4
    pin_memory: bool = True


@dataclass
class ModelConfig:
    """模型配置"""
    # 语义分割模型
    segmentation_model: str = "deeplabv3+"  # 改进：明确指定 deeplabv3+
    encoder_name: str = "efficientnet-b2"  # resnet50, efficientnet-b2, efficientnet-b4
    encoder_weights: str = "imagenet"  # 改进：使用预训练权重

    # YOLOv8 配置
    yolo_model: str = "yolov8m.pt"  # yolov8n, yolov8s, yolov8m, yolov8l

    # 模型参数
    in_channels: int = 4  # RGB+NDVI (v6: 植被指数增强)
    dropout: float = 0.5  # 改进：从 0.3 增加到 0.5，增强正则化
    use_attention: bool = True


@dataclass
class TrainingConfig:
    """训练配置"""
    # 基础配置
    device: str = "cuda"  # cuda, cpu
    seed: int = 42

    # 训练参数
    epochs: int = 150  # 改进：从 100 增加到 150
    learning_rate: float = 5e-5  # 改进：从 1e-4 降低到 5e-5
    weight_decay: float = 5e-4  # 改进 v4：从 1e-4 增加到 5e-4，进一步抑制过拟合

    # 优化器
    optimizer: str = "adamw"  # adam, adamw, sgd
    scheduler: str = "cosine"  # cosine, step, plateau

    # 学习率调度
    warmup_epochs: int = 10  # 改进：从 5 增加到 10
    min_lr: float = 1e-7  # 改进：从 1e-6 降低到 1e-7

    # 损失函数权重
    loss_weights: dict = field(default_factory=lambda: {
        "ce": 1.0,  # Cross Entropy
        "dice": 2.0,  # 改进：从1.0增加到2.0
        "focal": 1.0  # 改进：从0.5增加到1.0
    })

    # 早停
    early_stopping_patience: int = 30  # v5：增加到30，给模型更多收敛时间

    # 编码器冻结
    freeze_encoder_epochs: int = 0  # v5：4通道输入时不冻结，NIR通道需要学习

    # 梯度裁剪
    grad_clip: float = 1.0

    # 混合精度训练
    use_amp: bool = True

    # 数据增强
    use_augmentation: bool = True
    augmentation_prob: float = 0.7  # 改进：从 0.5 增加到 0.7


@dataclass
class LogConfig:
    """日志配置"""
    # 输出目录
    output_dir: str = "./outputs"
    checkpoint_dir: str = "./checkpoints_v6"
    log_dir: str = "./logs"

    # 日志频率
    log_interval: int = 10  # 每N个batch记录一次
    val_interval: int = 1  # 每N个epoch验证一次
    save_interval: int = 5  # 每N个epoch保存一次

    # TensorBoard
    use_tensorboard: bool = True

    # Weights & Biases
    use_wandb: bool = False
    wandb_project: str = "agriculture-vision"
    wandb_entity: Optional[str] = None

    # 保存最佳模型
    save_best_only: bool = True
    metric_for_best: str = "val_iou"  # val_loss, val_iou, val_f1


@dataclass
class Config:
    """总配置"""
    data: DataConfig = field(default_factory=DataConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    training: TrainingConfig = field(default_factory=TrainingConfig)
    log: LogConfig = field(default_factory=LogConfig)

    def __post_init__(self):
        """创建必要的目录"""
        os.makedirs(self.log.output_dir, exist_ok=True)
        os.makedirs(self.log.checkpoint_dir, exist_ok=True)
        os.makedirs(self.log.log_dir, exist_ok=True)

    def to_dict(self):
        """转换为字典"""
        return {
            "data": self.data.__dict__,
            "model": self.model.__dict__,
            "training": self.training.__dict__,
            "log": self.log.__dict__
        }


def get_config() -> Config:
    """获取默认配置"""
    return Config()


if __name__ == "__main__":
    # 测试配置
    config = get_config()
    print("数据配置:")
    print(f"  数据集路径: {config.data.data_root}")
    print(f"  图像尺寸: {config.data.img_size}")
    print(f"  类别数: {config.data.num_classes}")
    print(f"  批次大小: {config.data.batch_size}")

    print("\n模型配置:")
    print(f"  分割模型: {config.model.segmentation_model}")
    print(f"  编码器: {config.model.encoder_name}")
    print(f"  YOLO模型: {config.model.yolo_model}")

    print("\n训练配置:")
    print(f"  设备: {config.training.device}")
    print(f"  训练轮数: {config.training.epochs}")
    print(f"  学习率: {config.training.learning_rate}")
    print(f"  优化器: {config.training.optimizer}")

    print("\n日志配置:")
    print(f"  输出目录: {config.log.output_dir}")
    print(f"  使用TensorBoard: {config.log.use_tensorboard}")
