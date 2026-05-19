# 农业无人机遥感后端

面向精准农业的 FastAPI 后端服务，提供用户认证、任务管理、语义分割、农情反演、智能诊断与结果导出接口。

## 功能

- 用户登录与注册
- 任务创建、查询、更新与删除
- 目标检测与语义分割接口
- 农情反演结果查询
- 智能诊断结果查询
- PDF / Excel 导出接口

## 技术栈

- FastAPI
- SQLAlchemy
- Pydantic
- JWT
- SQLite
- Uvicorn

## 启动方式

```bash
cd backend
pip install -r requirements.txt
python init_db.py
python main.py
```

或使用：

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API 文档

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- 健康检查: http://localhost:8000/health

## 默认账号

- 用户名: `admin`
- 密码: `admin123`

## 配置

主要配置位于 `app/core/config.py`。

## 目录结构

```text
backend/
├── app/
│   ├── api/
│   ├── core/
│   ├── db/
│   ├── models/
│   ├── schemas/
│   └── services/
├── init_db.py
├── main.py
└── requirements.txt
```
