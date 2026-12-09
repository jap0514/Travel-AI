# 配置管理

## 原则

仓库只保存 `.env.example`。每个开发者在本机创建 `.env`，生产环境通过密钥管理服务
或部署平台注入变量。当前配置在以下三个位置使用：

- `Travel/AI_travel/.env`：Java 服务与 Docker Compose。
- `Travel_python/travel_ai_python/.env`：Python AI 服务。
- `travel-mp/travel/.env`：Vite/uni-app 构建参数。

## Java 与基础设施

在 `Travel/AI_travel/` 下复制示例文件：

```powershell
Copy-Item .env.example .env
```

常用变量：

| 变量 | 说明 |
|---|---|
| `SPRING_PROFILES_ACTIVE` | Spring Profile，默认 `dev` |
| `SERVER_PORT` | Java 服务端口 |
| `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_DB` | MySQL 地址和数据库 |
| `MYSQL_USER` / `MYSQL_PASSWORD` | Java 数据源账号 |
| `MYSQL_ROOT_PASSWORD` | Docker Compose 中 MySQL root 密码 |
| `REDIS_HOST` / `REDIS_PORT` | Redis 地址 |
| `ROCKETMQ_NAMESRV` / `ROCKETMQ_PORT` | RocketMQ NameServer |
| `ELASTICSEARCH_URIS` | Elasticsearch URL，多个地址用逗号分隔 |
| `JWT_SECRET` | JWT Base64 密钥，原始字节不少于 32 字节 |
| `WECHAT_APPID` / `WECHAT_SECRET` | 微信小程序凭据 |
| `SIGN_SECRET` | Java 与 Python 的消息签名密钥 |
| `SIGN_KEY_JAVA` / `SIGN_KEY_PYTHON` | Java 与 Python 双向调用签名密钥 |
| `GRAFANA_ADMIN_PASSWORD` | 本地 Grafana 管理密码 |

生成 JWT 密钥示例：

```powershell
$bytes = New-Object byte[] 32
[Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
[Convert]::ToBase64String($bytes)
```

## Python AI 服务

在 `Travel_python/travel_ai_python/` 下复制示例文件：

```powershell
Copy-Item .env.example .env
```

常用变量：

| 变量 | 说明 |
|---|---|
| `AI_MODEL_API_URL` / `AI_MODEL_API_KEY` | OpenAI 兼容模型接口 |
| `AI_MODEL_NAME` | 默认对话模型 |
| `AI_MAX_OUTPUT_TOKENS` | 单次模型调用最大输出 Token，默认 4096 |
| `PLANNING_MAX_ITERATIONS` | 规划评审最大轮次，默认 2 |
| `PLANNER_RESEARCH_MAX_CHARS` | Planner 使用的最大研究上下文字符数 |
| `CRITIC_ACCEPT_SCORE` | 跳过 Refiner 的评分阈值，默认 78 |
| `LOCAL_AI_MODEL_API_URL` / `LOCAL_AI_MODEL_API_KEY` | 本地模型或 Ollama 兼容接口 |
| `REDIS_URL` | Python Redis 连接 URL |
| `ROCKETMQ_NAMESRV` | RocketMQ NameServer |
| `QDRANT_HOST` / `QDRANT_PORT` | Qdrant 地址 |
| `QDRANT_CLIENT_TARGET_VERSION` | 与线上服务对齐的 `qdrant-client` 版本，默认 1.13.2 |
| `RAG_EMBEDDING_MODEL` | RAG Embedding 模型 |
| `RAG_RERANK_MODEL` | 重排模型；默认使用多语 CrossEncoder |
| `RAG_RERANK_ENABLED` | 是否启用重排，默认关闭，需经 RAG 评测确认收益 |
| `MQ_SIGN_SECRET` | 必须与 Java 的 `SIGN_SECRET` 一致 |
| `GAODE_MAP_API_KEY` | 高德地图 API Key |
| `XINZHI_WEATHER_API_KEY` | 心知天气 API Key |
| `LANGFUSE_*` | 可选追踪服务配置 |

## 前端

在 `travel-mp/travel/` 下复制示例文件：

```powershell
Copy-Item .env.example .env
```

| 变量 | 说明 |
|---|---|
| `VITE_API_BASE_URL` | Java API 根地址 |
| `VITE_WS_BASE_URL` | Java WebSocket 根地址 |

H5 本地开发通常使用 `http://127.0.0.1:9999` 和 `ws://127.0.0.1:9999`。真机调试时
改为开发机局域网地址，并确保微信开发者工具或目标平台允许访问该域名。

## 配置文件分层

- `application.yml`：共享默认值和环境变量映射。
- `application-prod.yml`：容器化生产环境覆盖项。
- `.env.example`：可提交的变量清单，不包含真实值。
- `.env`：本地真实值，必须被 Git 忽略。

## 密钥轮换

如果密钥曾出现在提交、日志、截图或公开仓库中，应视为已泄露。先轮换原系统密钥，
再清理当前代码和部署配置。仅删除 Git 最新文件不会清除历史记录。
