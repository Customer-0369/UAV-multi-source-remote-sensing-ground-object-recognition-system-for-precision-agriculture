#!/bin/bash

# V10完整数据集训练启动脚本
# 架构: DeepLabV3+ (EfficientNet-B2) + RGB+NIR 4通道
# 数据集: 完整56,944张训练集
# Epochs: 100

echo "=========================================="
echo "V10完整数据集训练启动"
echo "=========================================="
echo ""
echo "配置信息:"
echo "  模型: DeepLabV3+ (EfficientNet-B2)"
echo "  输入: RGB+NIR 4通道"
echo "  类别: 4类 (background, nutrient_deficiency, drydown, weed_cluster)"
echo "  训练集: 56,944张"
echo "  验证集: 18,335张"
echo "  Batch size: 16"
echo "  Epochs: 100"
echo "  学习率: 5e-5"
echo "  预计训练时间: 2-3天"
echo ""

# 选择GPU
echo "请选择GPU (0或1):"
read -p "GPU ID: " GPU_ID

# 验证输入
if [[ "$GPU_ID" != "0" && "$GPU_ID" != "1" ]]; then
    echo "错误: GPU ID必须是0或1"
    exit 1
fi

echo ""
echo "使用GPU $GPU_ID 启动训练..."
echo ""

# 启动训练
CUDA_VISIBLE_DEVICES=$GPU_ID nohup python -u train_v10_full_4class.py \
    --batch_size 16 \
    --epochs 100 \
    --lr 5e-5 \
    --data_root /home/fhn/Agriculture-Vision-2021 \
    --val_data_root /home/fhn/Agriculture-Vision-2021 \
    --checkpoint_dir ./checkpoints_v10_full \
    > training_v10_full.log 2>&1 &

# 保存PID
echo $! > training_v10_full.pid

echo "训练已启动！"
echo "  PID: $(cat training_v10_full.pid)"
echo "  日志文件: training_v10_full.log"
echo "  检查点目录: checkpoints_v10_full/"
echo ""
echo "监控命令:"
echo "  实时查看日志: tail -f training_v10_full.log"
echo "  查看验证IoU: grep '验证 - Loss' training_v10_full.log | tail -10"
echo "  查看各类别IoU: grep -A 5 '各类别IoU' training_v10_full.log | tail -20"
echo "  监控GPU: watch -n 10 nvidia-smi"
echo ""
