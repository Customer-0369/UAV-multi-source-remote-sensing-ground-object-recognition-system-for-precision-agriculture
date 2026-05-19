"""
不确定性量化模块
Uncertainty Quantification Module

实现Monte Carlo Dropout用于模型预测的不确定性估计
"""

from .mc_dropout import MCDropoutWrapper, UncertaintyEstimator, DropoutInjector
from .uncertainty_metrics import UncertaintyMetrics

__all__ = [
    'MCDropoutWrapper',
    'UncertaintyEstimator',
    'DropoutInjector',
    'UncertaintyMetrics',
]
