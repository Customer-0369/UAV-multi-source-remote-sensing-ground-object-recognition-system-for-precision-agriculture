"""
V10模型导出为ONNX格式
将最佳检查点导出为ONNX，用于后端推理部署
"""

import torch
import onnx
import onnxruntime as ort
import numpy as np
from pathlib import Path
import argparse

from models import create_model
from dataset_v10_4class import AgricultureDatasetV10


def export_to_onnx(
    checkpoint_path: str,
    output_path: str,
    input_size: tuple = (512, 512),
    opset_version: int = 14
):
    """
    导出V10模型为ONNX格式

    Args:
        checkpoint_path: PyTorch检查点路径
        output_path: ONNX输出路径
        input_size: 输入图像尺寸 (H, W)
        opset_version: ONNX opset版本
    """
    print("=" * 60)
    print("V10模型ONNX导出")
    print("=" * 60)

    # 创建模型
    print("\n1. 创建模型架构...")
    model = create_model(
        model_name="deeplabv3+",
        encoder_name="efficientnet-b2",
        encoder_weights=None,  # 不加载预训练权重
        in_channels=4,  # RGB+NIR
        num_classes=4   # 4类简化
    )

    # 加载检查点
    print(f"\n2. 加载检查点: {checkpoint_path}")
    checkpoint = torch.load(checkpoint_path, map_location='cpu')

    if 'model_state_dict' in checkpoint:
        model.load_state_dict(checkpoint['model_state_dict'])
        print(f"   - Epoch: {checkpoint.get('epoch', 'N/A')}")
        val_iou = checkpoint.get('val_iou', checkpoint.get('best_iou', None))
        print(f"   - 验证IoU: {val_iou:.4f}" if val_iou is not None else "   - 验证IoU: N/A")
    else:
        model.load_state_dict(checkpoint)

    model.eval()

    # 创建示例输入
    print(f"\n3. 创建示例输入: [1, 4, {input_size[0]}, {input_size[1]}]")
    dummy_input = torch.randn(1, 4, input_size[0], input_size[1])

    # 测试前向传播
    print("\n4. 测试PyTorch前向传播...")
    with torch.no_grad():
        output = model(dummy_input)
    print(f"   - 输出形状: {output.shape}")
    print(f"   - 输出范围: [{output.min():.4f}, {output.max():.4f}]")

    # 导出ONNX
    print(f"\n5. 导出ONNX模型: {output_path}")
    torch.onnx.export(
        model,
        dummy_input,
        output_path,
        export_params=True,
        opset_version=opset_version,
        do_constant_folding=True,
        input_names=['input'],
        output_names=['output'],
        dynamic_axes={
            'input': {0: 'batch_size'},
            'output': {0: 'batch_size'}
        }
    )
    print("   ✅ ONNX导出成功")

    # 验证ONNX模型
    print("\n6. 验证ONNX模型...")
    onnx_model = onnx.load(output_path)
    onnx.checker.check_model(onnx_model)
    print("   ✅ ONNX模型验证通过")

    # 测试ONNX推理
    print("\n7. 测试ONNX推理...")
    ort_session = ort.InferenceSession(output_path)

    # 准备输入
    ort_inputs = {ort_session.get_inputs()[0].name: dummy_input.numpy()}

    # 执行推理
    ort_outputs = ort_session.run(None, ort_inputs)
    onnx_output = ort_outputs[0]

    print(f"   - ONNX输出形状: {onnx_output.shape}")
    print(f"   - ONNX输出范围: [{onnx_output.min():.4f}, {onnx_output.max():.4f}]")

    # 对比PyTorch和ONNX输出
    print("\n8. 对比PyTorch和ONNX输出...")
    diff = np.abs(output.numpy() - onnx_output).max()
    print(f"   - 最大差异: {diff:.6f}")

    if diff < 1e-4:
        print("   ✅ PyTorch和ONNX输出一致")
    else:
        print(f"   ⚠️ 输出差异较大: {diff:.6f}")

    # 打印模型信息
    print("\n" + "=" * 60)
    print("模型信息")
    print("=" * 60)
    print(f"输入形状: [batch_size, 4, {input_size[0]}, {input_size[1]}]")
    print(f"输出形状: [batch_size, 4, {input_size[0]}, {input_size[1]}]")
    print(f"类别数: 4")
    print(f"类别名称: {AgricultureDatasetV10.CLASS_NAMES_4}")
    print(f"归一化参数:")
    print(f"  - mean: [0.485, 0.456, 0.406, 0.5]")
    print(f"  - std:  [0.229, 0.224, 0.225, 0.25]")

    # 打印文件大小
    file_size = Path(output_path).stat().st_size / (1024 * 1024)
    print(f"\nONNX文件大小: {file_size:.2f} MB")

    print("\n" + "=" * 60)
    print("✅ 导出完成！")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description="导出V10模型为ONNX格式")
    parser.add_argument(
        "--checkpoint",
        type=str,
        default="checkpoints_v10_full/best_model_v10_full_epoch49_iou0.5474.pth",
        help="PyTorch检查点路径"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="v10_segmentation.onnx",
        help="ONNX输出路径"
    )
    parser.add_argument(
        "--input_size",
        type=int,
        nargs=2,
        default=[512, 512],
        help="输入图像尺寸 (H W)"
    )
    parser.add_argument(
        "--opset",
        type=int,
        default=14,
        help="ONNX opset版本"
    )

    args = parser.parse_args()

    # 检查检查点是否存在
    if not Path(args.checkpoint).exists():
        print(f"❌ 检查点不存在: {args.checkpoint}")
        print("\n可用的检查点:")
        checkpoint_dir = Path(args.checkpoint).parent
        if checkpoint_dir.exists():
            for ckpt in sorted(checkpoint_dir.glob("*.pth")):
                print(f"  - {ckpt.name}")
        return

    # 导出ONNX
    export_to_onnx(
        checkpoint_path=args.checkpoint,
        output_path=args.output,
        input_size=tuple(args.input_size),
        opset_version=args.opset
    )


if __name__ == "__main__":
    main()
