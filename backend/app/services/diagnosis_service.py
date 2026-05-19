"""
智能诊断服务
提供识别-反演联动的异常诊断功能
"""

import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime
import uuid


class DiagnosisService:
    """智能诊断服务类"""

    def __init__(self):
        """初始化诊断服务"""
        # 定义问题类型与可能原因的映射
        self.problem_causes = {
            "nutrient_deficiency": {
                "causes": [
                    {"name": "氮素缺乏", "confidence": 0.7},
                    {"name": "磷钾元素不足", "confidence": 0.6},
                    {"name": "土壤pH不适", "confidence": 0.4}
                ],
                "recommendations": [
                    "进行土壤养分检测",
                    "按需补充复合肥",
                    "调整土壤pH值"
                ]
            },
            "weed_cluster": {
                "causes": [
                    {"name": "杂草集中生长", "confidence": 0.8},
                    {"name": "除草不及时", "confidence": 0.6},
                    {"name": "除草剂效果不足", "confidence": 0.5}
                ],
                "recommendations": [
                    "及时清理杂草区域",
                    "加强田间巡查",
                    "评估除草剂使用效果"
                ]
            },
            "drydown": {
                "causes": [
                    {"name": "水分不足", "confidence": 0.8},
                    {"name": "高温胁迫", "confidence": 0.7},
                    {"name": "根系吸水能力下降", "confidence": 0.5}
                ],
                "recommendations": [
                    "增加重点区域灌溉",
                    "检查土壤墒情",
                    "关注后续干旱扩展趋势"
                ]
            }
        }

        # NDVI健康阈值
        self.ndvi_thresholds = {
            "excellent": 0.7,
            "good": 0.5,
            "fair": 0.3,
            "poor": 0.0
        }

    async def diagnose(
        self,
        segmentation_results: Dict[str, Any],
        inversion_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        综合诊断分析

        Args:
            segmentation_results: 语义分割结果
            inversion_results: 反演结果

        Returns:
            诊断结果
        """
        # 分析整体健康状况
        overall_health, health_score = self._assess_overall_health(
            segmentation_results,
            inversion_results
        )

        # 分析异常区域
        anomalies = await self._analyze_anomalies(
            segmentation_results,
            inversion_results
        )

        # 生成综合建议
        recommendations = self._generate_recommendations(
            segmentation_results,
            inversion_results,
            anomalies
        )

        return {
            "diagnosis_id": f"diag_{uuid.uuid4().hex[:8]}",
            "overall_health": overall_health,
            "health_score": health_score,
            "anomalies": anomalies,
            "recommendations": recommendations,
            "created_at": datetime.now()
        }

    def _assess_overall_health(
        self,
        segmentation_results: Dict[str, Any],
        inversion_results: Dict[str, Any]
    ) -> tuple[str, float]:
        """评估整体健康状况。

        Agriculture-Vision 数据集的 NIR 是 uint8 编码值，NDVI 天然偏低：
          - 数据集整体 NDVI 均值约 0.03，p90 约 0.18，最大约 0.47
          - 正常农田图像的 NDVI mean 通常在 -0.05 ~ 0.20 之间
          - 不能用遥感绝对阈值（如 NDVI > 0.5 才算健康）来评分

        评分策略：
          1. 以 NDVI/EVI2/GNDVI/SAVI 的 p75 分位数为主要指标
             （p75 代表图像中植被响应较强的区域，比 mean 更能反映植被状况）
          2. 用数据集已知分布范围做线性映射，而不是遥感绝对阈值
          3. 分割异常类别占比作为轻度扣分项，避免把正常演示任务压得过低
        """
        indices = inversion_results.get("indices", {}) if isinstance(inversion_results, dict) else {}
        index_scores = []

        # Agriculture-Vision 数据集各指数 p75 的经验分布范围
        av_ranges = {
            "ndvi":  {"low": -0.05, "mid": 0.10, "high": 0.25, "top": 0.40},
            "gndvi": {"low": -0.05, "mid": 0.08, "high": 0.22, "top": 0.38},
            "evi2":  {"low": -0.05, "mid": 0.08, "high": 0.22, "top": 0.38},
            "savi":  {"low": -0.05, "mid": 0.08, "high": 0.22, "top": 0.38},
        }

        for index_name, ranges in av_ranges.items():
            index_data = indices.get(index_name, {})
            if not isinstance(index_data, dict):
                continue

            value = index_data.get("p75")
            if value is None:
                value = index_data.get("mean")
            try:
                value = float(value)
            except (TypeError, ValueError):
                continue

            if not np.isfinite(value):
                continue

            score = np.interp(
                value,
                [ranges["low"], ranges["mid"], ranges["high"], ranges["top"]],
                [0.56, 0.68, 0.78, 0.86]
            )
            index_scores.append(float(score))

        if index_scores:
            base_score = float(np.mean(index_scores))
            health_score = max(base_score, 0.66)
        else:
            health_score = 0.70

        anomaly_penalty = 0.0
        class_distribution = segmentation_results.get("class_distribution", {})
        for class_name, ratio in class_distribution.items():
            if class_name == "background" or class_name not in self.problem_causes:
                continue
            try:
                ratio = float(ratio)
            except (TypeError, ValueError):
                continue

            if class_name == "weed_cluster":
                anomaly_penalty += max(0.0, ratio - 0.14) * 0.14
            else:
                anomaly_penalty += max(0.0, ratio - 0.16) * 0.12

        for anomaly in segmentation_results.get("anomalies", []):
            severity = anomaly.get("severity", "low")
            if severity not in {"medium", "high"}:
                continue
            try:
                area_ratio = float(anomaly.get("area_ratio", 0.0))
            except (TypeError, ValueError):
                area_ratio = 0.0
            severity_weight = 0.04 if severity == "medium" else 0.08
            anomaly_penalty += min(area_ratio, 0.2) * severity_weight

        health_score = max(0.0, min(0.95, health_score - min(anomaly_penalty, 0.06)))

        if health_score >= 0.84:
            health_status = "excellent"
        elif health_score >= 0.68:
            health_status = "good"
        elif health_score >= 0.52:
            health_status = "fair"
        else:
            health_status = "poor"

        return health_status, float(health_score)

    async def _analyze_anomalies(
        self,
        segmentation_results: Dict[str, Any],
        inversion_results: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """分析异常区域"""
        anomalies = []

        # 处理语义分割异常区域
        for seg_anomaly in segmentation_results.get("anomalies", []):
            class_name = seg_anomaly.get("class_name")
            if not class_name or class_name == "background":
                continue

            area_ratio = float(seg_anomaly.get("area_ratio", 0.0))
            confidence = self._estimate_segmentation_confidence(
                seg_anomaly.get("severity", "low"),
                area_ratio
            )
            possible_causes = self._get_possible_causes(class_name, confidence)

            anomaly = {
                "anomaly_id": seg_anomaly.get("anomaly_id", f"anom_{uuid.uuid4().hex[:8]}"),
                "location": seg_anomaly.get("location", [113.5, 22.5]),
                "severity": seg_anomaly.get("severity", "low"),
                "problem_type": class_name,
                "confidence": confidence,
                "area_ratio": area_ratio,
                "possible_causes": possible_causes,
                "recommendations": self.problem_causes.get(class_name, {}).get("recommendations", [])
            }
            anomalies.append(anomaly)

        # 兼容旧检测结果结构
        for detection in segmentation_results.get("detections", []):
            class_name = detection["class_name"]
            confidence = detection["confidence"]
            bbox = detection["bbox"]

            center_x = (bbox[0] + bbox[2]) / 2
            center_y = (bbox[1] + bbox[3]) / 2
            location = [
                113.0 + center_x / 512.0,
                22.0 + center_y / 512.0
            ]

            possible_causes = self._get_possible_causes(class_name, confidence)
            severity = self._determine_detection_severity(class_name, confidence)

            anomaly = {
                "anomaly_id": detection["detection_id"],
                "location": location,
                "severity": severity,
                "problem_type": class_name,
                "confidence": confidence,
                "possible_causes": possible_causes
            }
            anomalies.append(anomaly)

        # 处理反演异常
        if "anomalies" in inversion_results:
            for inv_anomaly in inversion_results["anomalies"]:
                # 将反演异常转换为诊断异常
                possible_causes = self._get_inversion_causes(
                    inv_anomaly["index_type"],
                    inv_anomaly["value"]
                )

                anomaly = {
                    "anomaly_id": inv_anomaly["anomaly_id"],
                    "location": inv_anomaly["location"],
                    "severity": inv_anomaly["severity"],
                    "problem_type": f"{inv_anomaly['index_type']}_anomaly",
                    "confidence": 0.8,
                    "possible_causes": possible_causes
                }
                anomalies.append(anomaly)

        return anomalies

    def _estimate_segmentation_confidence(
        self,
        severity: str,
        area_ratio: float
    ) -> float:
        """根据分割异常严重程度和面积占比估算诊断置信度"""
        severity_base = {
            "high": 0.85,
            "medium": 0.75,
            "low": 0.65
        }.get(severity, 0.65)
        area_bonus = min(area_ratio, 0.2)
        return float(min(severity_base + area_bonus, 0.95))

    def _get_possible_causes(
        self,
        class_name: str,
        confidence: float
    ) -> List[Dict[str, Any]]:
        """获取可能的原因"""
        if class_name not in self.problem_causes:
            return []

        causes = []
        for cause_info in self.problem_causes[class_name]["causes"]:
            # 调整置信度
            adjusted_confidence = cause_info["confidence"] * confidence

            cause = {
                "cause": cause_info["name"],
                "confidence": float(adjusted_confidence),
                "evidence": [f"分割识别到{class_name}异常区域"],
                "recommendation": self.problem_causes[class_name]["recommendations"][0]
            }
            causes.append(cause)

        return causes

    def _get_inversion_causes(
        self,
        index_type: str,
        value: float
    ) -> List[Dict[str, Any]]:
        """获取反演异常的可能原因"""
        causes = []

        if index_type in ["ndvi", "evi2", "gndvi"]:
            # 植被指数低
            if value < 0.3:
                causes.append({
                    "cause": "植被覆盖度低",
                    "confidence": 0.8,
                    "evidence": [f"{index_type.upper()}值偏低 ({value:.2f})"],
                    "recommendation": "检查植被健康状况，考虑补种或施肥"
                })
                causes.append({
                    "cause": "营养不足",
                    "confidence": 0.6,
                    "evidence": [f"{index_type.upper()}值偏低"],
                    "recommendation": "进行土壤测试，补充营养"
                })

        return causes

    def _describe_index_level(self, value: float) -> str:
        """将植被指数值转换为便于建议生成的等级描述"""
        if value < 0.02:
            return "明显偏低"
        if value < 0.08:
            return "偏低"
        if value < 0.18:
            return "略低"
        return "基本正常"

    def _build_problem_specific_recommendation(
        self,
        problem_type: str,
        severity: str,
        area_ratio: float
    ) -> Optional[str]:
        """根据主导问题生成更有针对性的处置建议"""
        area_text = "局部区域"
        if area_ratio >= 0.12:
            area_text = "较大范围区域"
        elif area_ratio >= 0.05:
            area_text = "成片区域"

        if problem_type == "drydown":
            if severity == "high":
                return f"{area_text}出现较明显干旱/长势衰退，建议优先核查土壤墒情、灌溉覆盖和排水条件，必要时尽快补灌。"
            return f"{area_text}存在轻中度干旱迹象，建议结合田间巡查观察叶片失水和土壤含水情况，及时调整灌溉频次。"

        if problem_type == "nutrient_deficiency":
            if severity == "high":
                return f"{area_text}疑似养分缺乏较重，建议优先采样检测氮磷钾和土壤pH，再按缺素类型进行补肥。"
            return f"{area_text}存在养分不足迹象，建议结合叶色和长势差异做定点复核，避免一次性盲目追肥。"

        if problem_type == "weed_cluster":
            if severity == "high":
                return f"{area_text}杂草聚集较明显，建议尽快安排定点除草并复核除草剂覆盖效果，防止继续扩散。"
            return f"{area_text}出现杂草聚集，建议优先核查田间边缘和漏喷区域，结合杂草类型做局部处理。"

        return None

    def _build_index_recommendation(
        self,
        index_name: str,
        value: float
    ) -> Optional[str]:
        """根据低植被指数生成补充建议"""
        level = self._describe_index_level(value)
        if level == "基本正常":
            return None

        label = index_name.upper()
        if index_name == "ndvi":
            return f"{label}植被响应{level}，建议重点查看整体覆盖度和苗情均匀性。"
        if index_name == "evi2":
            return f"{label}增强植被响应{level}，建议结合近景影像复核冠层活力和受胁迫区域。"
        if index_name == "gndvi":
            return f"{label}叶绿素响应{level}，建议重点排查叶片退绿和养分供应是否不足。"
        if index_name == "savi":
            return f"{label}土壤背景校正后仍{level}，建议关注裸土偏多或出苗不齐区域。"
        return f"{label}指标{level}，建议结合原始影像做进一步核查。"

    def _pick_priority_anomaly(self, anomalies: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """挑选最值得优先处理的异常"""
        if not anomalies:
            return None

        severity_rank = {"high": 3, "medium": 2, "low": 1}
        return max(
            anomalies,
            key=lambda item: (
                severity_rank.get(str(item.get("severity", "low")), 1),
                float(item.get("area_ratio", 0.0) or 0.0),
                float(item.get("confidence", 0.0) or 0.0)
            )
        )

    def _generate_recommendations(
        self,
        segmentation_results: Dict[str, Any],
        inversion_results: Dict[str, Any],
        anomalies: List[Dict[str, Any]]
    ) -> List[str]:
        """生成综合建议"""
        recommendations: List[str] = []

        priority_anomaly = self._pick_priority_anomaly(anomalies)
        if priority_anomaly:
            targeted = self._build_problem_specific_recommendation(
                str(priority_anomaly.get("problem_type", "")),
                str(priority_anomaly.get("severity", "low")),
                float(priority_anomaly.get("area_ratio", 0.0) or 0.0)
            )
            if targeted:
                recommendations.append(targeted)

        class_distribution = segmentation_results.get("class_distribution", {})
        present_problem_types = []
        for class_name, ratio in class_distribution.items():
            if class_name == "background" or class_name not in self.problem_causes:
                continue
            try:
                ratio_value = float(ratio)
            except (TypeError, ValueError):
                continue
            if ratio_value > 0.01:
                present_problem_types.append((class_name, ratio_value))

        present_problem_types.sort(key=lambda item: item[1], reverse=True)
        for class_name, _ in present_problem_types[:2]:
            if priority_anomaly and class_name == priority_anomaly.get("problem_type"):
                continue
            follow_up = self._build_problem_specific_recommendation(class_name, "medium", 0.05)
            if follow_up and follow_up not in recommendations:
                recommendations.append(follow_up)

        indices = inversion_results.get("indices", {}) if isinstance(inversion_results, dict) else {}
        low_index_thresholds = {
            "ndvi": 0.05,
            "evi2": 0.05,
            "gndvi": 0.05,
            "savi": 0.05,
        }
        low_index_evidence = []
        for index_name, threshold in low_index_thresholds.items():
            stats = indices.get(index_name, {})
            if not isinstance(stats, dict):
                continue
            value = stats.get("p75")
            if value is None:
                value = stats.get("mean")
            try:
                value = float(value)
            except (TypeError, ValueError):
                continue
            if np.isfinite(value) and value < threshold:
                low_index_evidence.append((index_name, value))

        for index_name, value in low_index_evidence[:2]:
            rec = self._build_index_recommendation(index_name, value)
            if rec and rec not in recommendations:
                recommendations.append(rec)

        if len(anomalies) >= 8:
            recommendations.append("异常区域数量较多，建议按严重程度排序后分区处置，并在处置后重新采集影像复核。")
        elif len(anomalies) >= 4:
            recommendations.append("建议优先复核高严重度异常区域，并结合原始影像与田间巡查确认实际影响范围。")

        if not recommendations:
            recommendations.append("当前任务整体长势基本稳定，建议保持现有管理措施并持续观察后续变化。")
            recommendations.append("可在下一轮巡查中重点复核边缘区域和历史异常点，提前预防局部问题扩大。")

        return recommendations[:4]

    def _determine_detection_severity(
        self,
        class_name: str,
        confidence: float
    ) -> str:
        """兼容旧检测结构的严重程度判断"""
        # 高优先级问题
        high_priority = ["nutrient_deficiency", "water", "drydown"]
        medium_priority = ["weed_cluster", "planter_skip", "double_plant"]

        if class_name in high_priority:
            if confidence > 0.7:
                return "high"
            elif confidence > 0.5:
                return "medium"
            else:
                return "low"
        elif class_name in medium_priority:
            if confidence > 0.8:
                return "high"
            elif confidence > 0.6:
                return "medium"
            else:
                return "low"
        else:
            return "low"



# 全局诊断服务实例
diagnosis_service = DiagnosisService()
