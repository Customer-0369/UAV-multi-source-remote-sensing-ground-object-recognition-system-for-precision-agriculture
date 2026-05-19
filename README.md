# 面向精准农业的无人机多源遥感地物识别系统

面向精准农业场景的无人机多源遥感智能分析系统，集成语义分割、不确定性量化、植被指数反演、识别-反演联动诊断与结果可视化展示，支持从任务管理到报告导出的完整业务流程。

## 项目简介

本项目围绕无人机 RGB + NIR 多源遥感数据，构建了一套前后端一体化的农业地物识别与农情分析系统，主要能力包括：

- 4 类农业地物语义分割
- MC Dropout 不确定性量化与 ROI 提取
- 多光谱植被指数计算与长势反演
- 识别结果与指数结果联动的健康诊断
- 可视化分析与 PDF / Excel 报告导出

## 核心功能

- 用户登录与注册
- 飞行任务创建、管理与状态跟踪
- RGB / NIR 图像上传与元数据管理
- 基于 DeepLabV3+ 的语义分割推理
- MC Dropout 不确定性热力图与高风险区域提取
- NDVI、EVI2、SAVI、GNDVI 等植被指数分析
- 综合健康评分、异常诊断与处置建议生成
- 结果图表展示与报告导出

## 技术栈

### 前端
- Vue 3
- TypeScript
- Vite
- Element Plus
- Pinia
- ECharts
- Leaflet

### 后端
- FastAPI
- SQLAlchemy
- Pydantic
- JWT
- SQLite
- WebSocket

### AI / 遥感分析
- PyTorch
- ONNX Runtime
- DeepLabV3+
- EfficientNet-B2
- Monte Carlo Dropout

## 项目结构

```text
E:/Graduation project/
├── frontend/                      # Vue3 前端
├── backend/                       # FastAPI 后端
├── model_training/                # 模型训练代码
├── uncertainty_quantification/    # MC Dropout 模块
├── CLAUDE.md                      # 项目工作记录与约束
├── 系统使用指南.md                # 系统使用说明
└── 启动服务.bat                  # Windows 启动脚本
```

## 快速启动

### 1. 启动后端

```bash
cd backend
pip install -r requirements.txt
python init_db.py
python main.py
```

启动后访问：
- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

默认账号：
- 用户名：`admin`
- 密码：`admin123`

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
```

启动后访问：
- 前端页面：http://localhost:5173

## 模型信息

- 分割架构：DeepLabV3+
- 编码器：EfficientNet-B2
- 输入模态：RGB + NIR 4 通道
- 类别数：4 类
- 最佳验证 mIoU：0.5474
- 不确定性方案：MC Dropout

4 类识别目标：
- background
- drydown
- nutrient_deficiency
- weed_cluster

## 说明

当前仓库已排除以下内容，不随 GitHub 上传：
- 论文、软著、答辩等非项目源码材料
- 数据集与本地上传结果
- 数据库文件、环境文件、缓存文件
- 模型权重与大型生成产物

如需完整使用推理与训练能力，请在本地补充对应数据、模型文件与运行环境。

## 相关说明文档

- `系统使用指南.md`
- `backend/README.md`
- `frontend/README.md`
- `model_training/README.md`
- `uncertainty_quantification/README.md`
