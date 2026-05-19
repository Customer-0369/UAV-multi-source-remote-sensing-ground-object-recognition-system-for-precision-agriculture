# 农业无人机遥感系统 - 后端API

基于FastAPI的后端服务

## 🚀 快速开始

### 1. 安装依赖
```bash
cd backend
pip install -r requirements.txt
```

### 2. 初始化数据库
```bash
python init_db.py
```

### 3. 启动服务
```bash
python main.py
```

或使用uvicorn:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 4. 访问API文档
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 📁 项目结构

```
backend/
├── app/
│   ├── api/              # API路由
│   │   ├── auth.py       # 认证接口
│   │   ├── missions.py   # 任务管理
│   │   ├── detection.py  # 目标检测
│   │   ├── inversion.py  # 农情反演
│   │   └── diagnosis.py  # 智能诊断
│   ├── core/             # 核心配置
│   │   ├── config.py     # 应用配置
│   │   └── security.py   # 安全工具
│   ├── db/               # 数据库
│   │   └── database.py   # 数据库配置
│   ├── models/           # 数据模型
│   │   └── models.py     # SQLAlchemy模型
│   └── schemas/          # 数据模式
│       └── schemas.py    # Pydantic模式
├── main.py              # 应用入口
├── init_db.py           # 数据库初始化
└── requirements.txt     # 依赖列表
```

## 🔌 API接口

### 认证接口
- `POST /api/v1/auth/register` - 用户注册
- `POST /api/v1/auth/login` - 用户登录
- `GET /api/v1/auth/me` - 获取当前用户

### 任务管理
- `GET /api/v1/missions` - 获取任务列表
- `GET /api/v1/missions/{mission_id}` - 获取任务详情
- `POST /api/v1/missions` - 创建任务
- `PUT /api/v1/missions/{mission_id}` - 更新任务
- `DELETE /api/v1/missions/{mission_id}` - 删除任务

### 目标检测
- `POST /api/v1/detection/detect` - 执行检测
- `GET /api/v1/detection/results/{mission_id}` - 获取检测结果

### 农情反演
- `GET /api/v1/inversion/results/{mission_id}` - 获取反演结果

### 智能诊断
- `GET /api/v1/diagnosis/results/{mission_id}` - 获取诊断结果

## 🔧 配置

编辑 `app/core/config.py` 修改配置:

```python
# 数据库
DATABASE_URL = "sqlite+aiosqlite:///./agri_vision.db"

# JWT
SECRET_KEY = "your-secret-key"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24小时

# CORS
ALLOWED_ORIGINS = [
    "http://localhost:5173",  # 前端地址
]

# 数据集路径
DATASET_ROOT = r"E:\AWS\Agriculture-Vision-2021"
```

## 📊 数据库

使用SQLite数据库（开发环境）

### 数据表
- `users` - 用户表
- `missions` - 任务表
- `detection_results` - 检测结果表
- `inversion_results` - 反演结果表
- `diagnosis_results` - 诊断结果表

### 测试账号
- 用户名: `admin`
- 密码: `admin123`

## 🧪 测试API

### 使用curl
```bash
# 登录
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# 获取任务列表
curl -X GET http://localhost:8000/api/v1/missions \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 使用Python
```python
import requests

# 登录
response = requests.post(
    "http://localhost:8000/api/v1/auth/login",
    json={"username": "admin", "password": "admin123"}
)
token = response.json()["data"]["access_token"]

# 获取任务列表
response = requests.get(
    "http://localhost:8000/api/v1/missions",
    headers={"Authorization": f"Bearer {token}"}
)
print(response.json())
```

## 🔐 认证

使用JWT (JSON Web Token) 进行认证

### 获取Token
```python
POST /api/v1/auth/login
{
    "username": "admin",
    "password": "admin123"
}
```

### 使用Token
在请求头中添加:
```
Authorization: Bearer YOUR_ACCESS_TOKEN
```

## 📝 响应格式

统一的响应格式:
```json
{
    "code": 200,
    "message": "success",
    "data": { ... }
}
```

## 🚧 待实现功能

- [ ] 文件上传接口
- [ ] WebSocket实时推送
- [ ] 模型推理集成
- [ ] 缓存机制
- [ ] 日志系统
- [ ] 单元测试

## 📚 技术栈

- **FastAPI** - Web框架
- **SQLAlchemy** - ORM
- **Pydantic** - 数据验证
- **JWT** - 认证
- **SQLite** - 数据库（开发）
- **Uvicorn** - ASGI服务器

## 🎯 下一步

1. ✅ 基础框架搭建完成
2. ⏳ 集成模型推理
3. ⏳ 前后端联调
4. ⏳ 部署到服务器

---

**创建时间**: 2024-02-24
**版本**: v1.0
**状态**: ✅ 基础框架完成
