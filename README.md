# 面向精准农业的无人机多源遥感地物识别系统

面向精准农业场景的无人机多源遥感智能分析系统，集成语义分割、不确定性量化、植被指数反演、联动诊断与结果可视化，支持从任务管理到报告导出的完整流程。

## 项目亮点

- 无人机 RGB + NIR 多源遥感分析
- 基于 DeepLabV3+ 的 4 类地物语义分割
- MC Dropout 不确定性量化与 ROI 提取
- 多光谱植被指数计算与长势反演
- 识别结果与反演结果联动诊断
- PDF / Excel 报告导出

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

## 核心功能

- 用户登录与注册
- 飞行任务创建、管理与状态跟踪
- RGB / NIR 图像上传与元数据管理
- 语义分割推理与异常结果展示
- MC Dropout 不确定性热力图与高风险区域提取
- NDVI、EVI2、SAVI、GNDVI 等植被指数分析
- 综合健康评分、异常诊断与处置建议生成
- 结果图表展示与报告导出

## 项目结构

```text
E:/Graduation project/
├── frontend/                   # Vue3 前端
├── backend/                    # FastAPI 后端
├── model_training/             # 模型训练代码
├── uncertainty_quantification/ # MC Dropout 模块
├── README.md                   # 项目说明
├── CLAUDE.md                   # 项目工作记录与约束
├── 系统使用指南.md             # 系统使用说明
└── 启动服务.bat               # Windows 启动脚本
```

## 快速启动

### 后端

```bash
cd backend
pip install -r requirements.txt
python init_db.py
python main.py
```

- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

默认账号：`admin / admin123`

### 前端

```bash
cd frontend
npm install
npm run dev
```

- 前端地址：http://localhost:5173

## 模型信息

- 分割架构：DeepLabV3+
- 编码器：EfficientNet-B2
- 输入模态：RGB + NIR 4 通道
- 类别数：4 类
- 最佳验证 mIoU：0.5474
- 不确定性方案：MC Dropout

## 说明

本仓库已排除以下内容，不随 GitHub 上传：
- 论文、软著、答辩等非项目源码材料
- 数据集与本地上传结果
- 数据库文件、环境文件、缓存文件
- 模型权重与大型生成产物

## 相关文档

- `系统使用指南.md`
- `backend/README.md`
- `frontend/README.md`
- `model_training/README.md`
- `uncertainty_quantification/README.md`
