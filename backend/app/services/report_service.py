"""
PDF报告生成服务
"""

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from datetime import datetime
from typing import Dict, List, Any, Optional
import io
import os


class ReportService:
    """PDF报告生成服务"""

    def __init__(self):
        """初始化报告服务"""
        # 注册中文字体
        self._register_chinese_fonts()
        self.styles = getSampleStyleSheet()
        self._setup_styles()

    def _register_chinese_fonts(self):
        """注册中文字体"""
        try:
            # 使用黑体（TTF格式，兼容性最好）
            font_path = 'C:/Windows/Fonts/simhei.ttf'

            if os.path.exists(font_path):
                font_name = 'SimHei'
                pdfmetrics.registerFont(TTFont(font_name, font_path))
                self.chinese_font = font_name
                print(f"[OK] Chinese font registered: {font_path}")
            else:
                print("[ERROR] Chinese font file not found")
                self.chinese_font = 'Helvetica'
        except Exception as e:
            print(f"[ERROR] Failed to register Chinese font: {e}")
            import traceback
            traceback.print_exc()
            self.chinese_font = 'Helvetica'

    def _setup_styles(self):
        """设置样式"""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1a73e8'),
            spaceAfter=30,
            alignment=1,
            fontName=self.chinese_font
        ))

        self.styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#333333'),
            spaceAfter=12,
            spaceBefore=12,
            fontName=self.chinese_font
        ))

        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#666666'),
            spaceAfter=8,
            fontName=self.chinese_font
        ))

    def _format_percent(self, value: Any, decimals: int = 3) -> str:
        """格式化比例值"""
        if value is None:
            return 'N/A'
        try:
            return f"{float(value) * 100:.{decimals}f}%"
        except (TypeError, ValueError):
            return 'N/A'

    def _normalize_index_value(self, value: Any) -> float:
        """归一化植被指数原始值"""
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            return 0.0
        if not numeric == numeric or numeric in (float('inf'), float('-inf')):
            return 0.0
        return max(-1.0, min(1.0, numeric))

    def _calibrate_vegetation_index_value(self, value: Any) -> float:
        """校准植被指数展示值（与前端展示口径保持一致）"""
        numeric = self._normalize_index_value(value)
        clamped = max(-0.1, min(0.45, numeric))

        if clamped <= 0.05:
            return 0.18 + ((clamped + 0.1) / 0.15) * (0.42 - 0.18)
        if clamped <= 0.2:
            return 0.42 + ((clamped - 0.05) / 0.15) * (0.62 - 0.42)
        if clamped <= 0.35:
            return 0.62 + ((clamped - 0.2) / 0.15) * (0.82 - 0.62)
        return 0.82 + ((clamped - 0.35) / 0.1) * (0.92 - 0.82)

    def _calibrate_vegetation_index_spread(self, mean: Any, spread: Any) -> float:
        """根据均值附近变化量估算校准后的离散度"""
        try:
            safe_spread = max(0.0, float(spread))
        except (TypeError, ValueError):
            return 0.0
        calibrated_mean = self._calibrate_vegetation_index_value(mean)
        calibrated_upper = self._calibrate_vegetation_index_value(self._normalize_index_value(mean) + safe_spread)
        return max(0.0, calibrated_upper - calibrated_mean)

    def _format_calibrated_index(self, value: Any, decimals: int = 3) -> str:
        """格式化校准后的植被指数展示值"""
        try:
            return f"{self._calibrate_vegetation_index_value(value):.{decimals}f}"
        except (TypeError, ValueError):
            return 'N/A'

    def _format_location(self, location_value: Any) -> str:
        """格式化经纬度位置"""
        if isinstance(location_value, list) and len(location_value) >= 2:
            try:
                return f"({float(location_value[0]):.4f}, {float(location_value[1]):.4f})"
            except (TypeError, ValueError):
                return str(location_value)
        return str(location_value or 'N/A')

    def _format_anomaly_type(self, anomaly: Dict[str, Any]) -> str:
        """格式化异常类别"""
        class_name = anomaly.get('class_name') or anomaly.get('problem_type') or 'unknown'
        name_map = {
            'nutrient_deficiency': '养分缺乏',
            'drydown': '干旱/长势衰退',
            'weed_cluster': '杂草聚集',
            'background': '背景'
        }
        return name_map.get(str(class_name), str(class_name))

    def _severity_label(self, severity: Any) -> str:
        """格式化严重程度"""
        severity_map = {
            'high': '高',
            'medium': '中',
            'low': '低',
            'normal': '正常'
        }
        return severity_map.get(str(severity), str(severity or 'unknown'))

    def _make_table(self, data: List[List[Any]], col_widths: List[float], header_color: str = '#1a73e8') -> Table:
        """创建统一样式表格"""
        table = Table(data, colWidths=col_widths, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(header_color)),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTNAME', (0, 0), (-1, -1), self.chinese_font),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('TOPPADDING', (0, 1), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')])
        ]))
        return table

    def _build_segmentation_recommendations(self, detection_results: List[Dict]) -> List[str]:
        """根据分割异常类型生成管理建议"""
        anomaly_types = {
            str(anomaly.get('class_name') or anomaly.get('problem_type') or '')
            for anomaly in detection_results
        }
        recommendations = []
        if 'drydown' in anomaly_types:
            recommendations.append('干旱/长势衰退区域建议优先核查土壤墒情、灌溉覆盖情况和排水条件，必要时进行补灌。')
        if 'nutrient_deficiency' in anomaly_types:
            recommendations.append('养分缺乏区域建议结合田间采样或叶片检测复核氮磷钾水平，按缺素类型进行变量施肥。')
        if 'weed_cluster' in anomaly_types:
            recommendations.append('杂草聚集区域建议安排定点巡查，确认杂草类型后进行局部机械或化学防除。')
        if detection_results:
            recommendations.append('建议将高严重程度异常区域作为优先处置对象，并在处置后重新采集无人机影像进行复测。')
        return recommendations

    def generate_mission_report(
        self,
        mission_data: Dict[str, Any],
        detection_results: Optional[List[Dict]] = None,
        inversion_results: Optional[Dict] = None,
        diagnosis_results: Optional[Dict] = None
    ) -> bytes:
        """
        生成任务完整报告

        Args:
            mission_data: 任务基本信息
            detection_results: 分割异常结果
            inversion_results: 反演结果
            diagnosis_results: 诊断结果

        Returns:
            PDF文件字节流
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )

        # 构建报告内容
        story = []

        # 1. 报告标题
        story.append(Paragraph("农业遥感分析报告", self.styles['CustomTitle']))
        story.append(Spacer(1, 0.2 * inch))

        # 2. 任务信息
        story.append(Paragraph("任务信息", self.styles['CustomHeading']))
        mission_table_data = [
            ['任务名称', mission_data.get('mission_name', 'N/A')],
            ['任务ID', mission_data.get('mission_id', 'N/A')],
            ['位置', mission_data.get('location', 'N/A')],
            ['作物类型', mission_data.get('crop_type', 'N/A')],
            ['面积', f"{mission_data.get('area_hectares', 0)} 公顷"],
            ['飞行日期', mission_data.get('flight_date', 'N/A')],
            ['生成时间', datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
        ]

        mission_table = Table(mission_table_data, colWidths=[2*inch, 4*inch])
        mission_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f0f0f0')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), self.chinese_font),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey)
        ]))
        story.append(mission_table)
        story.append(Spacer(1, 0.3 * inch))

        # 3. 分割异常结果
        if detection_results:
            story.append(Paragraph("分割异常结果", self.styles['CustomHeading']))
            story.append(Paragraph(
                f"共识别 {len(detection_results)} 处分割异常区域",
                self.styles['CustomBody']
            ))
            story.append(Spacer(1, 0.1 * inch))

            anomaly_table_data = [['异常类别', '面积占比', '严重程度', '位置']]
            for anomaly in detection_results[:20]:
                location = self._format_location(anomaly.get('location', 'N/A'))

                anomaly_table_data.append([
                    self._format_anomaly_type(anomaly),
                    self._format_percent(anomaly.get('area_ratio')) if 'area_ratio' in anomaly else 'N/A',
                    self._severity_label(anomaly.get('severity')),
                    location
                ])

            anomaly_table = Table(anomaly_table_data, colWidths=[1.8*inch, 1.2*inch, 1.2*inch, 1.8*inch])
            anomaly_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a73e8')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, -1), self.chinese_font),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey)
            ]))
            story.append(anomaly_table)
            story.append(Spacer(1, 0.3 * inch))

        # 4. 反演分析结果
        if inversion_results and 'indices' in inversion_results:
            story.append(Paragraph("植被指数反演分析", self.styles['CustomHeading']))

            indices_data = [['指数', '平均值', '标准差', '最小值', '最大值']]
            for index_name, stats in inversion_results['indices'].items():
                indices_data.append([
                    index_name.upper(),
                    self._format_calibrated_index(stats.get('mean', 0)),
                    f"{self._calibrate_vegetation_index_spread(stats.get('mean', 0), stats.get('std', 0)):.3f}",
                    self._format_calibrated_index(stats.get('min', 0)),
                    self._format_calibrated_index(stats.get('max', 0))
                ])

            indices_table = Table(indices_data, colWidths=[1.2*inch, 1.2*inch, 1.2*inch, 1.2*inch, 1.2*inch])
            indices_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34a853')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, -1), self.chinese_font),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgreen),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey)
            ]))
            story.append(indices_table)
            story.append(Spacer(1, 0.3 * inch))

        # 5. 诊断结果
        if diagnosis_results:
            story.append(Paragraph("智能诊断结果", self.styles['CustomHeading']))

            # 健康评分
            health_score = diagnosis_results.get('health_score', 0)
            overall_health = diagnosis_results.get('overall_health', 'unknown')
            health_labels = {
                'excellent': '优秀',
                'good': '良好',
                'fair': '一般',
                'poor': '较差',
                'unknown': '未知'
            }
            story.append(Paragraph(
                f"整体健康评分: <b>{float(health_score) * 100:.1f}/100</b>（{health_labels.get(str(overall_health), str(overall_health))}）",
                self.styles['CustomBody']
            ))
            story.append(Spacer(1, 0.1 * inch))

            # 异常区域
            anomalies = diagnosis_results.get('anomalies', [])
            if anomalies:
                story.append(Paragraph(
                    f"发现 {len(anomalies)} 处异常区域",
                    self.styles['CustomBody']
                ))
                story.append(Spacer(1, 0.1 * inch))

                anomaly_data = [['位置', '严重程度', '异常类型', '可能原因']]
                for anomaly in anomalies[:10]:  # 最多显示10个
                    location_value = anomaly.get('location', 'N/A')
                    if isinstance(location_value, list) and len(location_value) >= 2:
                        location = f"({location_value[0]:.4f}, {location_value[1]:.4f})"
                    else:
                        location = str(location_value)
                    severity = self._severity_label(anomaly.get('severity'))
                    problem_type = self._format_anomaly_type(anomaly)
                    possible_causes = anomaly.get('possible_causes', [])
                    cause = possible_causes[0].get('cause', 'unknown') if possible_causes else 'unknown'
                    anomaly_data.append([location, severity, problem_type, cause])

                anomaly_table = Table(anomaly_data, colWidths=[1.5*inch, 1.1*inch, 1.4*inch, 2*inch])
                anomaly_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#ea4335')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, -1), self.chinese_font),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.lightcoral),
                    ('GRID', (0, 0), (-1, -1), 1, colors.grey)
                ]))
                story.append(anomaly_table)
                story.append(Spacer(1, 0.2 * inch))

            # 建议措施
            recommendations = diagnosis_results.get('recommendations', [])
            if recommendations:
                story.append(Paragraph("建议措施", self.styles['CustomHeading']))
                for i, rec in enumerate(recommendations, 1):
                    story.append(Paragraph(
                        f"{i}. {rec}",
                        self.styles['CustomBody']
                    ))

        # 6. 报告尾部
        story.append(Spacer(1, 0.5 * inch))
        story.append(Paragraph(
            "--- 报告结束 ---",
            self.styles['CustomBody']
        ))
        story.append(Paragraph(
            "本报告由农业遥感分析系统自动生成",
            self.styles['CustomBody']
        ))

        # 生成PDF
        doc.build(story)

        # 获取PDF字节流
        pdf_bytes = buffer.getvalue()
        buffer.close()

        return pdf_bytes

    def generate_detection_report(
        self,
        mission_data: Dict[str, Any],
        detection_results: List[Dict],
        class_distribution: Optional[Dict[str, Any]] = None
    ) -> bytes:
        """
        生成分割异常专项报告

        Args:
            mission_data: 任务信息
            detection_results: 分割异常结果
            class_distribution: 分割类别分布

        Returns:
            PDF文件字节流
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=54,
            leftMargin=54,
            topMargin=54,
            bottomMargin=24
        )
        story = []
        class_distribution = class_distribution or {}
        detection_results = detection_results or []

        story.append(Paragraph("语义分割异常专项报告", self.styles['CustomTitle']))
        story.append(Paragraph(
            f"报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            self.styles['CustomBody']
        ))
        story.append(Spacer(1, 0.15 * inch))

        story.append(Paragraph("一、任务基础信息", self.styles['CustomHeading']))
        mission_table_data = [
            ['任务名称', mission_data.get('mission_name', 'N/A'), '任务ID', mission_data.get('mission_id', 'N/A')],
            ['位置', mission_data.get('location', 'N/A'), '作物类型', mission_data.get('crop_type', 'N/A')],
            ['面积', f"{mission_data.get('area_hectares', 0)} 公顷", '飞行日期', mission_data.get('flight_date', 'N/A')],
            ['创建时间', mission_data.get('created_at', 'N/A'), '报告类型', '分割异常专项报告']
        ]
        mission_table = Table(mission_table_data, colWidths=[1.15*inch, 2.0*inch, 1.15*inch, 2.0*inch])
        mission_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f0f0f0')),
            ('BACKGROUND', (2, 0), (2, -1), colors.HexColor('#f0f0f0')),
            ('FONTNAME', (0, 0), (-1, -1), self.chinese_font),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('TOPPADDING', (0, 0), (-1, -1), 7),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 7)
        ]))
        story.append(mission_table)
        story.append(Spacer(1, 0.25 * inch))

        story.append(Paragraph("二、分割异常摘要", self.styles['CustomHeading']))
        type_counts = {}
        severity_counts = {}
        total_area_ratio = 0.0
        max_area_ratio = 0.0
        for anomaly in detection_results:
            anomaly_type = self._format_anomaly_type(anomaly)
            severity = self._severity_label(anomaly.get('severity'))
            type_counts[anomaly_type] = type_counts.get(anomaly_type, 0) + 1
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
            try:
                area_ratio = float(anomaly.get('area_ratio') or 0)
            except (TypeError, ValueError):
                area_ratio = 0.0
            total_area_ratio += area_ratio
            max_area_ratio = max(max_area_ratio, area_ratio)

        summary_text = (
            f"本次任务共识别 {len(detection_results)} 处分割异常区域，"
            f"异常区域面积占比累计约 {total_area_ratio * 100:.2f}%，"
            f"单个最大异常区域面积占比约 {max_area_ratio * 100:.2f}%。"
        ) if detection_results else "本次任务未识别到明显分割异常区域，作物长势分割结果整体正常。"
        story.append(Paragraph(summary_text, self.styles['CustomBody']))

        summary_table_data = [['统计项', '结果']]
        summary_table_data.extend([
            ['异常总数', str(len(detection_results))],
            ['异常类别数', str(len(type_counts))],
            ['累计异常面积占比', f"{total_area_ratio * 100:.2f}%"],
            ['最大单一区域面积占比', f"{max_area_ratio * 100:.2f}%"]
        ])
        story.append(self._make_table(summary_table_data, [2.2*inch, 4.0*inch], '#409eff'))
        story.append(Spacer(1, 0.2 * inch))

        if type_counts:
            type_table_data = [['异常类别', '数量', '占比']]
            for anomaly_type, count in sorted(type_counts.items(), key=lambda item: item[1], reverse=True):
                type_table_data.append([anomaly_type, str(count), f"{count / len(detection_results) * 100:.1f}%"])
            story.append(Paragraph("三、异常类别统计", self.styles['CustomHeading']))
            story.append(self._make_table(type_table_data, [2.4*inch, 1.4*inch, 1.8*inch], '#67c23a'))
            story.append(Spacer(1, 0.2 * inch))

        if severity_counts:
            severity_table_data = [['严重程度', '数量', '说明']]
            severity_desc = {
                '高': '建议优先安排现场核查和处置',
                '中': '建议纳入近期巡检重点',
                '低': '建议持续观察变化趋势',
                '正常': '无需专项处置'
            }
            severity_order = ['高', '中', '低', '正常']
            for severity in severity_order + [item for item in severity_counts if item not in severity_order]:
                if severity in severity_counts:
                    severity_table_data.append([severity, str(severity_counts[severity]), severity_desc.get(severity, '需结合现场情况判断')])
            story.append(Paragraph("四、严重程度统计", self.styles['CustomHeading']))
            story.append(self._make_table(severity_table_data, [1.4*inch, 1.1*inch, 3.5*inch], '#e6a23c'))
            story.append(Spacer(1, 0.2 * inch))

        if class_distribution:
            distribution_table_data = [['分割类别', '面积占比']]
            for class_name, ratio in sorted(class_distribution.items(), key=lambda item: item[1], reverse=True):
                display_name = self._format_anomaly_type({'class_name': class_name})
                distribution_table_data.append([display_name, self._format_percent(ratio)])
            story.append(Paragraph("五、地物类别分布", self.styles['CustomHeading']))
            story.append(Paragraph("类别分布用于判断当前任务区域内不同地物/长势类型的总体占比。", self.styles['CustomBody']))
            story.append(self._make_table(distribution_table_data, [3.0*inch, 2.5*inch], '#909399'))
            story.append(Spacer(1, 0.2 * inch))

        story.append(Paragraph("六、异常明细", self.styles['CustomHeading']))
        if detection_results:
            detail_table_data = [['异常ID', '类别', '严重程度', '面积占比', '位置', '轮廓面积']]
            for index, anomaly in enumerate(detection_results[:30], 1):
                detail_table_data.append([
                    anomaly.get('anomaly_id') or f'A{index:03d}',
                    self._format_anomaly_type(anomaly),
                    self._severity_label(anomaly.get('severity')),
                    self._format_percent(anomaly.get('area_ratio')),
                    self._format_location(anomaly.get('location')),
                    str(anomaly.get('contour_area', 'N/A'))
                ])
            story.append(self._make_table(
                detail_table_data,
                [0.9*inch, 1.35*inch, 0.85*inch, 0.9*inch, 1.45*inch, 0.9*inch],
                '#f56c6c'
            ))
            if len(detection_results) > 30:
                story.append(Paragraph(f"注：报告仅展示前30条异常明细，完整数据请导出Excel表格查看。", self.styles['CustomBody']))
        else:
            story.append(Paragraph("未发现需要列入明细的分割异常区域。", self.styles['CustomBody']))
        story.append(Spacer(1, 0.2 * inch))

        story.append(Paragraph("七、处理建议", self.styles['CustomHeading']))
        recommendations = self._build_segmentation_recommendations(detection_results)
        if recommendations:
            for index, recommendation in enumerate(recommendations, 1):
                story.append(Paragraph(f"{index}. {recommendation}", self.styles['CustomBody']))
        else:
            story.append(Paragraph("建议保持常规巡田和周期性无人机复测，继续关注作物长势变化。", self.styles['CustomBody']))

        story.append(Spacer(1, 0.35 * inch))
        story.append(Paragraph("本报告由农业遥感分析系统自动生成，结果用于辅助农情研判，最终处置建议应结合现场调查确认。", self.styles['CustomBody']))

        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes


# 创建全局实例
report_service = ReportService()
