"""
农业数据集加载器
支持RGB+NIR四通道图像和语义分割标签
"""

import os
import numpy as np
from pathlib import Path
from typing import Tuple, Optional, Callable
from PIL import Image
import torch
from torch.utils.data import Dataset, DataLoader
import albumentations as A
from albumentations.pytorch import ToTensorV2


def compute_ndvi(rgb: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """
    计算归一化植被指数 (NDVI)

    NDVI = (NIR - Red) / (NIR + Red + epsilon)

    Args:
        rgb: RGB图像，shape [H, W, 3]，值域 [0, 255]
        nir: NIR图像，shape [H, W]，值域 [0, 255]

    Returns:
        ndvi: NDVI图像，shape [H, W]，值域 [-1, 1]
    """
    # 归一化到 [0, 1]
    red = rgb[:, :, 0].astype(np.float32) / 255.0
    nir_norm = nir.astype(np.float32) / 255.0

    # 计算NDVI，添加epsilon避免除零
    epsilon = 1e-8
    ndvi = (nir_norm - red) / (nir_norm + red + epsilon)

    # 裁剪到 [-1, 1] 范围
    ndvi = np.clip(ndvi, -1.0, 1.0)

    return ndvi


class AgricultureDataset(Dataset):
    """农业视觉数据集"""

    def __init__(
        self,
        data_root: str,
        split: str = "train",
        transform: Optional[Callable] = None,
        use_nir: bool = True
    ):
        """
        Args:
            data_root: 数据集根目录
            split: 数据集划分 (train/val/test)
            transform: 数据增强
            use_nir: 是否使用NIR通道
        """
        self.data_root = Path(data_root)
        self.split = split
        self.transform = transform
        self.use_nir = use_nir

        # 数据路径
        self.images_dir = self.data_root / split / "images" / "rgb"
        self.nir_dir = self.data_root / split / "images" / "nir"
        self.labels_dir = self.data_root / split / "labels"

        # 获取所有图像文件
        self.image_files = sorted(list(self.images_dir.glob("*.jpg")))

        print(f"加载 {split} 数据集: {len(self.image_files)} 张图像")

    def __len__(self) -> int:
        return len(self.image_files)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        """获取一个样本"""
        # 读取RGB图像
        img_path = self.image_files[idx]
        rgb_image = np.array(Image.open(img_path).convert("RGB"))

        # 读取NIR图像并计算NDVI
        if self.use_nir:
            nir_path = self.nir_dir / img_path.name
            nir_image = np.array(Image.open(nir_path).convert("L"))

            # 计算NDVI（值域 [-1, 1]）
            ndvi = compute_ndvi(rgb_image, nir_image)

            # 将NDVI缩放到 [0, 255] 以便与RGB统一处理
            # NDVI: [-1, 1] -> [0, 255]
            ndvi_scaled = ((ndvi + 1.0) / 2.0 * 255.0).astype(np.uint8)

            # 合并为4通道：RGB + NDVI
            image = np.dstack([rgb_image, ndvi_scaled])
        else:
            image = rgb_image

        # 读取标签（合并所有类别的mask）
        label = self._load_label(img_path.stem)

        # 数据增强
        if self.transform:
            augmented = self.transform(image=image, mask=label)
            image = augmented["image"]
            label = augmented["mask"]

        # 确保标签为long类型（CrossEntropyLoss要求）
        if isinstance(label, torch.Tensor):
            label = label.long()
        else:
            label = torch.from_numpy(label).long()

        return image, label

    def _load_label(self, image_id: str) -> np.ndarray:
        """加载并合并所有类别的标签"""
        # 初始化标签图
        label = np.zeros((512, 512), dtype=np.uint8)

        # 类别列表（不包括background）
        classes = [
            "double_plant",
            "drydown",
            "endrow",
            "nutrient_deficiency",
            "planter_skip",
            "storm_damage",
            "waterway",
            "weed_cluster"
        ]

        # 合并所有类别的mask
        for class_idx, class_name in enumerate(classes, start=1):
            mask_path = self.labels_dir / class_name / f"{image_id}.png"
            if mask_path.exists():
                mask = np.array(Image.open(mask_path).convert("L"))
                # 将该类别的像素标记为对应的类别ID
                label[mask > 0] = class_idx

        return label


def get_train_transform(img_size: Tuple[int, int] = (512, 512)) -> A.Compose:
    """获取增强的训练数据增强 - v6版本（RGB+NDVI）"""
    return A.Compose([
        # 几何变换 - 增强
        A.HorizontalFlip(p=0.5),
        A.VerticalFlip(p=0.5),
        A.RandomRotate90(p=0.5),
        A.ShiftScaleRotate(
            shift_limit=0.15,
            scale_limit=0.15,
            rotate_limit=30,
            p=0.6
        ),

        # 弹性变换
        A.ElasticTransform(
            alpha=1,
            sigma=50,
            p=0.3
        ),

        # 网格扭曲
        A.GridDistortion(p=0.3),

        # 颜色变换（仅影响RGB前3通道，NDVI通道不受影响）
        A.OneOf([
            A.RandomBrightnessContrast(
                brightness_limit=0.3,
                contrast_limit=0.3,
                p=1.0
            ),
            A.RandomGamma(gamma_limit=(80, 120), p=1.0),
        ], p=0.5),

        # 模糊和噪声
        A.OneOf([
            A.GaussianBlur(blur_limit=(3, 7), p=1.0),
            A.GaussNoise(std_range=(0.03, 0.07), p=1.0),
            A.MotionBlur(blur_limit=7, p=1.0),
        ], p=0.4),

        # 随机擦除
        A.CoarseDropout(
            num_holes_range=(1, 8),
            hole_height_range=(8, 32),
            hole_width_range=(8, 32),
            p=0.3
        ),

        # 归一化和转换为Tensor
        # RGB: ImageNet标准归一化
        # NDVI: 缩放到[0,255]后，mean=0.5（对应NDVI=0），std=0.25
        A.Normalize(
            mean=[0.485, 0.456, 0.406, 0.5],  # RGB + NDVI (v6)
            std=[0.229, 0.224, 0.225, 0.25]
        ),
        ToTensorV2()
    ])


def get_val_transform(img_size: Tuple[int, int] = (512, 512)) -> A.Compose:
    """获取验证数据增强（仅归一化）- v6版本（RGB+NDVI）"""
    return A.Compose([
        A.Normalize(
            mean=[0.485, 0.456, 0.406, 0.5],  # RGB + NDVI (v6)
            std=[0.229, 0.224, 0.225, 0.25]
        ),
        ToTensorV2()
    ])


def create_dataloaders(
    data_root: str,
    batch_size: int = 8,
    num_workers: int = 4,
    use_nir: bool = True
) -> Tuple[DataLoader, DataLoader]:
    """创建训练和验证数据加载器"""

    # 创建数据集
    train_dataset = AgricultureDataset(
        data_root=data_root,
        split="train",
        transform=get_train_transform(),
        use_nir=use_nir
    )

    val_dataset = AgricultureDataset(
        data_root=data_root,
        split="val",
        transform=get_val_transform(),
        use_nir=use_nir
    )

    # 创建数据加载器
    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        pin_memory=True,
        drop_last=True
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        pin_memory=True
    )

    return train_loader, val_loader


if __name__ == "__main__":
    # 测试数据加载
    data_root = r"E:\AWS\Agriculture-Vision-2021"

    print("创建数据集...")
    dataset = AgricultureDataset(
        data_root=data_root,
        split="train",
        transform=get_train_transform(),
        use_nir=True
    )

    print(f"\n数据集大小: {len(dataset)}")

    # 测试加载一个样本
    print("\n加载第一个样本...")
    image, label = dataset[0]

    print(f"图像形状: {image.shape}")  # [4, 512, 512]
    print(f"标签形状: {label.shape}")  # [512, 512]
    print(f"标签唯一值: {torch.unique(label)}")

    # 测试数据加载器
    print("\n创建数据加载器...")
    train_loader, val_loader = create_dataloaders(
        data_root=data_root,
        batch_size=4,
        num_workers=0  # Windows上使用0
    )

    print(f"训练批次数: {len(train_loader)}")
    print(f"验证批次数: {len(val_loader)}")

    # 测试一个批次
    print("\n加载一个批次...")
    images, labels = next(iter(train_loader))
    print(f"批次图像形状: {images.shape}")  # [4, 4, 512, 512]
    print(f"批次标签形状: {labels.shape}")  # [4, 512, 512]
