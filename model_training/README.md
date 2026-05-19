# 模型训练模块

面向精准农业的深度学习模型训练系统，支持语义分割和目标检测两种任务。

## 📋 目录结构

```
model_training/
├── config.py                    # 训练配置
├── dataset.py                   # 数据加载器
├── models.py                    # 模型定义
├── utils.py                     # 工具函数
├── train_segmentation.py       # 语义分割训练
├── train_yolo.py               # YOLOv8训练
├── requirements.txt            # 依赖包
├── README.md                   # 本文件
├── outputs/                    # 训练输出
├── checkpoints/                # 模型检查点
└── logs/                       # 训练日志
```

## 🚀 快速开始

### 1. 安装依赖

```bash
cd model_training
pip install -r requirements.txt
```

**注意**: 如果有GPU，建议安装CUDA版本的PyTorch以加速训练。

### 2. 语义分割训练

#### 基础训练
```bash
python train_segmentation.py
```

#### 自定义参数
```bash
python train_segmentation.py \
    --model unet \
    --encoder resnet50 \
    --epochs 100 \
    --batch_size 8 \
    --lr 1e-4
```

#### 支持的模型
- `unet`: U-Net (推荐)
- `deeplabv3+`: DeepLabV3+
- `fpn`: Feature Pyramid Network
- `pspnet`: PSPNet

#### 支持的编码器
- `resnet50`: ResNet-50 (推荐)
- `resnet101`: ResNet-101
- `efficientnet-b4`: EfficientNet-B4
- `mobilenet_v2`: MobileNet V2

### 3. YOLOv8目标检测训练

#### 第一步：转换数据集格式
```bash
python train_yolo.py --convert \
    --data_root "E:\AWS\Agriculture-Vision-2021" \
    --output_dir "./yolo_data"
```

#### 第二步：训练模型
```bash
python train_yolo.py \
    --model yolov8m.pt \
    --data data.yaml \
    --epochs 100 \
    --batch 16 \
    --imgsz 640
```

#### 支持的YOLO模型
- `yolov8n.pt`: Nano (最快)
- `yolov8s.pt`: Small
- `yolov8m.pt`: Medium (推荐)
- `yolov8l.pt`: Large
- `yolov8x.pt`: Extra Large (最准确)

## 📊 数据集说明

### Agriculture-Vision-2021数据集

**数据结构**:
```
Agriculture-Vision-2021/
├── train/
│   ├── images/
│   │   ├── rgb/          # RGB图像
│   │   └── nir/          # NIR图像
│   └── labels/           # 分割标签
│       ├── double_plant/
│       ├── drydown/
│       ├── endrow/
│       ├── nutrient_deficiency/
│       ├── planter_skip/
│       ├── water/
│       ├── waterway/
│       └── weed_cluster/
├── val/                  # 验证集（同上）
└── test/                 # 测试集（同上）
```

**数据特点**:
- 图像尺寸: 512×512像素
- 通道数: RGB (3通道) + NIR (1通道) = 4通道
- 类别数: 9类（包括背景）
- 训练集: ~56,944张图像
- 验证集: ~18,334张图像
- 测试集: ~19,708张图像

## ⚙️ 配置说明

### 训练配置 (config.py)

```python
# 数据配置
data_root = r"E:\AWS\Agriculture-Vision-2021"
batch_size = 8
num_workers = 4

# 模型配置
segmentation_model = "unet"
encoder_name = "resnet50"
in_channels = 4  # RGB + NIR

# 训练配置
epochs = 100
learning_rate = 1e-4
optimizer = "adamw"
scheduler = "cosine"

# 损失函数权重
loss_weights = {
    "ce": 1.0,      # Cross Entropy
    "dice": 1.0,    # Dice Loss
    "focal": 0.5    # Focal Loss
}
```

### 数据增强

**训练时增强**:
- 水平翻转 (p=0.5)
- 垂直翻转 (p=0.5)
- 随机旋转90度 (p=0.5)
- 平移缩放旋转 (p=0.5)
- 亮度对比度调整 (p=0.3)
- 高斯模糊/噪声 (p=0.2)

**验证时**: 仅归一化，无增强

## 📈 训练监控

### TensorBoard

启动TensorBoard查看训练过程:
```bash
tensorboard --logdir=logs
```

访问: http://localhost:6006

**监控指标**:
- 训练/验证损失
- IoU (Intersection over Union)
- Dice系数
- 像素准确率
- 学习率变化

### Weights & Biases (可选)

在`config.py`中启用:
```python
use_wandb = True
wandb_project = "agriculture-vision"
```

## 💾 模型保存

### 检查点保存策略

1. **最佳模型**: `checkpoints/best_model.pth`
   - 根据验证集IoU自动保存
   - 包含模型权重和优化器状态

2. **定期检查点**: `checkpoints/checkpoint_epoch_N.pth`
   - 每N个epoch保存一次（默认5）
   - 用于恢复训练

### 加载检查点

```python
from utils import load_checkpoint

# 加载最佳模型
epoch = load_checkpoint(
    model,
    optimizer,
    "checkpoints/best_model.pth",
    device="cuda"
)
```

## 🎯 评估指标

### 语义分割指标

1. **IoU (Intersection over Union)**
   - 衡量预测和真实标签的重叠程度
   - 范围: 0-1，越大越好
   - 主要指标: mIoU (mean IoU)

2. **Dice系数**
   - 类似IoU，更关注重叠区域
   - 范围: 0-1，越大越好

3. **像素准确率**
   - 正确分类的像素比例
   - 范围: 0-1，越大越好

### 目标检测指标

1. **mAP (mean Average Precision)**
   - mAP50: IoU阈值=0.5时的平均精度
   - mAP50-95: IoU阈值0.5-0.95的平均精度

2. **Precision & Recall**
   - 精确率和召回率

## 🔧 常见问题

### 1. 内存不足 (OOM)

**解决方案**:
- 减小batch_size
- 减小图像尺寸
- 使用更小的模型
- 减少num_workers

```python
# 在config.py中修改
batch_size = 4  # 从8减到4
num_workers = 2  # 从4减到2
```

### 2. 训练速度慢

**优化建议**:
- 使用GPU训练
- 启用混合精度训练 (use_amp=True)
- 增加num_workers
- 使用更小的模型

### 3. 过拟合

**解决方案**:
- 增加数据增强强度
- 增加dropout
- 减小模型复杂度
- 使用早停机制

### 4. 欠拟合

**解决方案**:
- 增加模型复杂度
- 增加训练轮数
- 调整学习率
- 检查数据质量

## 📝 训练技巧

### 1. 学习率调整

```python
# 余弦退火（推荐）
scheduler = "cosine"
learning_rate = 1e-4
min_lr = 1e-6

# 阶梯式衰减
scheduler = "step"
learning_rate = 1e-3

# 自适应调整
scheduler = "plateau"
```

### 2. 损失函数组合

```python
# 平衡各损失函数权重
loss_weights = {
    "ce": 1.0,      # 交叉熵：关注分类准确性
    "dice": 1.0,    # Dice：关注区域重叠
    "focal": 0.5    # Focal：关注难分样本
}
```

### 3. 早停策略

```python
# 在config.py中设置
early_stopping_patience = 15  # 15个epoch无改善则停止
```

### 4. 梯度裁剪

```python
# 防止梯度爆炸
grad_clip = 1.0
```

## 🎓 训练流程

### 完整训练流程

1. **数据准备**
   ```bash
   # 确认数据集路径
   ls E:\AWS\Agriculture-Vision-2021
   ```

2. **配置检查**
   ```bash
   # 测试配置
   python config.py
   ```

3. **数据加载测试**
   ```bash
   # 测试数据加载器
   python dataset.py
   ```

4. **模型测试**
   ```bash
   # 测试模型前向传播
   python models.py
   ```

5. **开始训练**
   ```bash
   # 语义分割
   python train_segmentation.py --epochs 100

   # 或YOLOv8
   python train_yolo.py --convert  # 先转换数据
   python train_yolo.py --epochs 100
   ```

6. **监控训练**
   ```bash
   # 启动TensorBoard
   tensorboard --logdir=logs
   ```

7. **评估模型**
   ```bash
   # 在验证集上评估
   python evaluate.py --checkpoint checkpoints/best_model.pth
   ```

## 📊 预期结果

### 语义分割 (U-Net + ResNet50)

| 指标 | 预期值 |
|------|--------|
| mIoU | 0.65-0.75 |
| Dice | 0.70-0.80 |
| 像素准确率 | 0.85-0.90 |

### 目标检测 (YOLOv8m)

| 指标 | 预期值 |
|------|--------|
| mAP50 | 0.60-0.70 |
| mAP50-95 | 0.40-0.50 |

**注意**: 实际结果取决于数据质量、训练时间和超参数设置。

## 🔗 相关资源

- [PyTorch文档](https://pytorch.org/docs/)
- [Segmentation Models PyTorch](https://github.com/qubvel/segmentation_models.pytorch)
- [Ultralytics YOLOv8](https://docs.ultralytics.com/)
- [Agriculture-Vision数据集](https://www.agriculture-vision.com/)

## 📞 技术支持

如有问题，请查看:
1. 本README文档
2. 代码注释
3. 项目主文档: `../CLAUDE.md`

---

**最后更新**: 2024-02-26
**版本**: v1.0
