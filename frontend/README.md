# 农业无人机遥感系统 - 前端项目

面向精准农业的无人机多源遥感地物识别与长势反演一体化系统的前端可视化平台。

## 技术栈

- **框架**: Vue 3 + TypeScript + Vite
- **状态管理**: Pinia
- **UI组件库**: Element Plus
- **地图引擎**: Leaflet
- **图表库**: Apache ECharts
- **HTTP客户端**: Axios

## 功能特性

- ✅ 用户认证与授权
- ✅ 任务管理与监控
- ✅ GIS地图数据可视化
- ✅ 地物检测结果展示
- ✅ 农情反演指数分析
- ✅ 智能诊断报告
- ✅ 实时预警通知

## 项目结构

```
frontend/
├── src/
│   ├── api/                    # API调用
│   ├── assets/                 # 静态资源
│   ├── components/             # 组件
│   │   ├── Common/            # 通用组件
│   │   └── Map/               # 地图组件
│   ├── views/                  # 页面
│   ├── stores/                 # 状态管理
│   ├── router/                 # 路由
│   ├── utils/                  # 工具函数
│   ├── types/                  # TypeScript类型定义
│   ├── App.vue
│   └── main.ts
├── public/
├── index.html
├── package.json
├── vite.config.ts
└── tsconfig.json
```

## 快速开始

### 1. 安装依赖

```bash
npm install
```

### 2. 启动开发服务器

```bash
npm run dev
```

项目将在 http://localhost:5173 启动

### 3. 构建生产版本

```bash
npm run build
```

### 4. 预览生产构建

```bash
npm run preview
```

## 环境配置

在项目根目录创建 `.env.development` 文件配置开发环境:

```env
VITE_API_BASE_URL=/api
```

在 `.env` 文件中配置生产环境:

```env
VITE_API_BASE_URL=http://your-api-server.com/api/v1
```

## 开发说明

### 路由配置

路由配置在 `src/router/index.ts` 中,支持:
- 路由守卫
- 权限验证
- 页面标题设置

### 状态管理

使用 Pinia 进行状态管理:
- `auth`: 用户认证状态
- `mission`: 任务数据状态
- `map`: 地图状态

### API调用

所有API调用都在 `src/api/` 目录下,使用统一的请求封装:
- 自动添加认证token
- 统一错误处理
- 请求/响应拦截

### 组件开发

- 使用 Vue 3 Composition API
- TypeScript 类型支持
- Element Plus UI组件

## 浏览器支持

- Chrome >= 90
- Firefox >= 88
- Safari >= 14
- Edge >= 90

## 许可证

Copyright © 2024
