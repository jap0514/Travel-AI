# Travel Client

基于 uni-app、Vue 3 和 Vite 的微信小程序与 H5 客户端。

## 功能

- 微信登录和本地登录态。
- AI 对话、SSE 流式消息与 WebSocket 通知。
- 行程列表和行程详情。
- 酒店搜索、房型、订单、支付状态和个人中心。
- 热门目的地和用户统计展示。

## 环境配置

```powershell
Copy-Item .env.example .env
npm ci
```

`.env` 示例：

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:9999
VITE_WS_BASE_URL=ws://127.0.0.1:9999
```

H5 本地开发可使用 `127.0.0.1`。真机调试需要改为开发机局域网地址，并在微信公众平台
配置合法请求域名。不要提交 `.env` 或 `project.private.config.json`。

## 开发命令

```powershell
npm run dev:h5
npm run dev:mp-weixin
npm run build:h5
npm run build:mp-weixin
```

微信小程序构建完成后，使用微信开发者工具导入当前目录。

## 目录

```text
src/
├── api/          # HTTP 请求与接口封装
├── pages/        # 页面
├── static/       # 图片与图标
├── utils/        # 请求、WebSocket 等通用能力
├── App.vue
├── main.js
├── manifest.json
└── pages.json
```

## 后端约定

- Java API 默认监听 `9999`。
- 业务响应按 `code`、`message`、`data` 结构处理。
- 鉴权 Token 通过 `Authorization: Bearer <token>` 发送。
- 配置变更必须同步更新 `.env.example` 和根目录配置文档。
