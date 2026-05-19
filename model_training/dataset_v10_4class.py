"""
V10数据集加载器 - 4类简化版
支持RGB+NIR四通道图像和4类语义分割标签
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


class AgricultureDatasetV10(Dataset):
    """农业视觉数据集 - V10 4类简化版"""

    # 9类到4类的映射
    CLASS_MAPPING = {
        0: 0,  # background -> background
        1: 0,  # double_plant -> background (合并)
        2: 2,  # drydown -> drydown (保留)
        3: 0,  # endrow -> background (合并)
        4: 1,  # nutrient_deficiency -> nutrient_deficiency (保留)
        5: 0,  # planter_skip -> background (合并)
        6: 0,  # storm_damage -> background (合并)
        7: 0,  # waterway -> background (合并)
        8: 3,  # weed_cluster -> weed_cluster (保留)
    }

    CLASS_NAMES_4 = [
        "background",
        "nutrient_deficiency",
        "drydown",
        "weed_cluster"
    ]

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

        print(f"加载 {split} 数据集 (4类): {len(self.image_files)} 张图像")

    def __len__(self) -> int:
        return len(self.image_files)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        """获取一个样本"""
        # 读取RGB图像
        img_path = self.image_files[idx]
        rgb_image = np.array(Image.open(img_path).convert("RGB"))

        # 读取NIR图像
        if self.use_nir:
            nir_path = self.nir_dir / img_path.name
            nir_image = np.array(Image.open(nir_path).convert("L"))

            # 合并为4通道：RGB + NIR
            image = np.dstack([rgb_image, nir_image])
        else:
            image = rgb_image

        # 读取标签（9类）并映射到4类
        label_9class = self._load_label_9class(img_path.stem)
        label_4class = self._map_to_4class(label_9class)

        # 数据增强
        if self.transform:
            augmented = self.transform(image=image, mask=label_4class)
            image = augmented["image"]
            label_4class = augmented["mask"]

        # 确保标签为long类型
        if isinstance(label_4class, torch.Tensor):
            label_4class = label_4class.long()
        else:
            label_4class = torch.from_numpy(label_4class).long()

        return image, label_4class

    def _load_label_9class(self, image_id: str) -> np.ndarray:
        """加载9类标签"""
        label = np.zeros((512, 512), dtype=np.uint8)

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

        for class_idx, class_name in enumerate(classes, start=1):
            mask_path = self.labels_dir / class_name / f"{image_id}.png"
            if mask_path.exists():
                mask = np.array(Image.open(mask_path).convert("L"))
                label[mask > 0] = class_idx

        return label

    def _map_to_4class(self, label_9class: np.ndarray) -> np.ndarray:
        """将9类标签映射到4类"""
        label_4class = np.zeros_like(label_9class, dtype=np.uint8)
        for old_class, new_class in self.CLASS_MAPPING.items():
            label_4class[label_9class == old_class] = new_class
        return label_4class


def get_train_transform_v10(img_size: Tuple[int, int] = (512, 512)) -> A.Compose:
    """V10训练数据增强 - RGB+NIR 4通道"""
    return A.Compose([
        # 几何变换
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
        A.ElasticTransform(alpha=1, sigma=50, p=0.3),
        A.GridDistortion(p=0.3),

        # 颜色变换（仅影响RGB前3通道）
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

        # 归一化：RGB (ImageNet) + NIR
        A.Normalize(
            mean=[0.485, 0.456, 0.406, 0.5],
            std=[0.229, 0.224, 0.225, 0.25]
        ),
        ToTensorV2()
    ])


def get_val_transform_v10(img_size: Tuple[int, int] = (512, 512)) -> A.Compose:
    """V10验证数据增强 - RGB+NIR 4通道"""
    return A.Compose([
        A.Normalize(
            mean=[0.485, 0.456, 0.406, 0.5],
            std=[0.229, 0.224, 0.225, 0.25]
        ),
        ToTensorV2()
    ])


def create_dataloaders_v10(
    data_root: str,
    batch_size: int = 16,
    num_workers: int = 4,
    use_nir: bool = True,
    val_data_root: str = None
) -> Tuple[DataLoader, DataLoader]:
    """创建V10训练和验证数据加载器

    Args:
        data_root: 训练集根目录（10%快速数据集）
        val_data_root: 验证集根目录（完整数据集），如果为None则使用data_root
    """

    train_dataset = AgricultureDatasetV10(
        data_root=data_root,
        split="train",
        transform=get_train_transform_v10(),
        use_nir=use_nir
    )

    # 验证集使用独立路径（完整数据集）
    if val_data_root is None:
        val_data_root = data_root

    val_dataset = AgricultureDatasetV10(
        data_root=val_data_root,
        split="val",
        transform=get_val_transform_v10(),
        use_nir=use_nir
    )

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
    data_root = r"/home/fhn/Agriculture-Vision-2021/quick_train"

    print("创建V10数据集...")
    dataset = AgricultureDatasetV10(
        data_root=data_root,
        split="train",
        transform=get_train_transform_v10(),
        use_nir=True
    )

    print(f"\n数据集大小: {len(dataset)}")

    # 测试加载一个样本
    print("\n加载第一个样本...")
    image, label = dataset[0]

    print(f"图像形状: {image.shape}")  # [4, 512, 512]
    print(f"标签形状: {label.shape}")  # [512, 512]
    print(f"标签唯一值: {torch.unique(label)}")  # 应该只有 0,1,2,3

    # 统计4类分布
    print("\n4类标签分布:")
    for i, name in enumerate(AgricultureDatasetV10.CLASS_NAMES_4):
        count = torch.sum(label == i).item()
        print(f"  [{i}] {name}: {count} 像素")
