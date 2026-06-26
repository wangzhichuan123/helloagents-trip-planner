# HelloAgents Trip Planner

[English](./README.md) | [中文](./README_ZH.md)

这是一个基于 Hello-Agents 开源项目的二次开发版本。在保留原始智能体旅行规划主流程的基础上，重点增强了“先发现灵感、再生成计划、最后溯源参考”的产品体验。

如果这个项目对你有帮助，或者给你带来了一些灵感，欢迎点一个 Star 支持一下。

建议的 GitHub 仓库简介：
`An enhanced Hello-Agents travel planner with recommendation discovery, Xiaohongshu inspiration, clickable source tracing, and map-based itinerary generation.`

## 项目说明

本项目基于 Hello-Agents 开源项目进行增强开发，保留原有的智能体旅行规划主流程，并扩展出更完整的旅行产品体验，包括灵感发现、推荐浏览、小红书内容参考，以及结果页中的可点击溯源能力。

## 相比原版的改进

1. 新增推荐地点探索页面，结合推荐搜索和小红书笔记，支持点击链接跳转。
2. 首页右侧新增热门目的地推荐区域，用户可以先从灵感出发再带入主流程。
3. 生成旅行计划时会参考小红书笔记，并在结果页展示可点击跳转的参考来源溯源。

## 当前亮点

- 基于 Hello-Agents 的智能体旅行规划
- 集成高德地图上下文和结果地图展示
- 推荐探索页支持 `local`、`xiaohongshu`、`hybrid`
- 生成主流程支持流式进度条、阶段状态和处理日志展示
- 结果页支持小红书参考笔记溯源跳转
- 首页支持热门目的地快速带入
- Unsplash 图片失败时可回退到小红书封面图
- 前后端分离：FastAPI + Vue 3 + TypeScript

## 界面截图

### 首页

![首页](./docs/screenshots/home.png)

### 推荐地点探索页

![推荐地点探索页](./docs/screenshots/recommendations.png)

### 流式生成进度

生成旅行计划时，页面会展示可见的进度条、阶段步骤和处理日志。

![流式生成进度](./docs/screenshots/progress.png)

### 结果页

![结果页上半部分](./docs/screenshots/result-top.png)

![结果页下半部分](./docs/screenshots/result-bottom.png)

## 部署参考

本项目的部署和接入思路主要参考以下两个项目：

- [datawhalechina/hello-agents](https://github.com/datawhalechina/hello-agents)
  - 参考其智能体工程组织方式和环境变量驱动的运行方式
- [jackwener/xiaohongshu-cli](https://github.com/jackwener/xiaohongshu-cli)
  - 参考其安装方式、登录方式以及小红书搜索接入方式

## 获取 API 密钥

部署前建议先准备以下 API 密钥：

- LLM 的 API Key
  - 例如 OpenAI、DeepSeek 或其他兼容提供商
- 高德地图 Web 服务 Key
  - 访问 [https://console.amap.com/](https://console.amap.com/) 注册并创建应用
- Unsplash Access Key
  - 访问 [https://unsplash.com/developers](https://unsplash.com/developers) 注册并创建应用

可选但推荐准备：

- 高德地图 Web JS Key
  - 前端地图展示需要使用
- 小红书 CLI 登录态
  - 如果要启用小红书搜索和参考来源，需要先完成登录

## 项目结构

```text
helloagents-trip-planner/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   ├── api/
│   │   ├── data/
│   │   ├── models/
│   │   └── services/
│   ├── .env.example
│   ├── requirements.txt
│   └── run.py
├── frontend/
│   ├── src/
│   │   ├── services/
│   │   ├── types/
│   │   └── views/
│   ├── .env.example
│   ├── package.json
│   └── vite.config.ts
└── README.md
```

## 本地部署示例

### 1. 前置条件

- Python 3.10+
- Node.js 16+
- 高德 API Key
- 大模型 API Key
- 如果启用小红书搜索，需要先完成 Xiaohongshu CLI 登录

### 2. 安装小红书 CLI

使用 `uv`：

```bash
uv tool install xiaohongshu-cli
```

或者使用 `pipx`：

```bash
pipx install xiaohongshu-cli
```

登录：

```bash
xhs login --qrcode
```

### 3. 后端配置

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

后端 `.env` 示例：

```env
AMAP_API_KEY=你的高德 Web Service Key
LLM_API_KEY=你的大模型 API Key
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL_ID=gpt-4o-mini
UNSPLASH_ACCESS_KEY=你的 Unsplash Access Key
UNSPLASH_SECRET_KEY=你的 Unsplash Secret Key
XIAOHONGSHU_PROVIDER=xiaohongshu-cli
XIAOHONGSHU_RESULT_LIMIT=6
XIAOHONGSHU_TIMEOUT_SECONDS=25
HOST=0.0.0.0
PORT=8000
DEBUG=false
```

启动后端：

```bash
python run.py
```

### 4. 前端配置

```bash
cd frontend
npm install
cp .env.example .env
```

前端 `.env` 示例：

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_AMAP_WEB_JS_KEY=你的高德 Web JS Key
```

启动前端：

```bash
npm run dev
```

打开：

```text
http://localhost:5173
```

## 主要使用流程

### 推荐探索

- 按城市、偏好、预算、同行方式搜索
- 支持 `local`、`xiaohongshu`、`hybrid` 三种模式切换
- 推荐卡片可直接点击来源链接

### 首页灵感入口

- 浏览首页右侧热门目的地
- 一键把推荐目的地带入主流程表单

### 带溯源的行程生成

- 结合地图上下文和小红书灵感生成旅行计划
- 在生成过程中实时查看进度条、阶段更新和处理日志
- 在结果页查看可点击的参考来源卡片
- 直接跳转到原始小红书笔记

## 说明

- 本地 `.env`、缓存、数据库、构建产物、`node_modules` 已从 Git 中忽略。
- 当 Unsplash 搜图失败时，后端会回退到小红书封面图，保证页面仍有可用图片。

## 致谢

- [datawhalechina/hello-agents](https://github.com/datawhalechina/hello-agents)
- [jackwener/xiaohongshu-cli](https://github.com/jackwener/xiaohongshu-cli)
- [sugarforever/amap-mcp-server](https://github.com/sugarforever/amap-mcp-server)
- [高德开放平台](https://lbs.amap.com/)
