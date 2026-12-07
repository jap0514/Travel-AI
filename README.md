# AI Travel

AI Travel 是一个面向毕业设计的智能旅行规划平台，覆盖行程生成、酒店查询与预订、
用户会话、消息通知和运行监控。Java 服务负责业务与可靠性，Python 服务负责
LangGraph 多智能体编排、RAG 检索和 AI 推理，uni-app 客户端同时支持微信小程序与 H5。

当前研究重点是事件驱动的行程重规划，以及 CP-SAT 硬约束、LLM 候选生成和
神经符号校验相结合的修复方法。

## 核心能力

- 多智能体行程生成：意图识别、研究、规划、评审、优化和结构化解析。
- 旅行领域 RAG：基于 Qdrant 的景点与旅行知识检索。
- 业务后端：登录、会话、酒店、订单、支付状态和统计接口。
- 可靠性能力：限流、熔断、幂等、消息队列、缓存与链路追踪。
- 动态重规划：识别扰动，限定受影响范围，并按硬约束修复行程。
- 多端客户端：微信小程序、H5 和 Web 调试页面。

## 系统架构

```mermaid
flowchart LR
    Client[微信小程序 / H5] --> Java[Java Spring Boot]
    Java -->|HTTP / SSE| Python[Python FastAPI]
    Java --> MySQL[(MySQL)]
    Java --> Redis[(Redis)]
    Java --> RocketMQ[(RocketMQ)]
    Java --> ES[(Elasticsearch)]
    Python --> Redis
    Python --> Qdrant[(Qdrant)]
    Python --> Ollama[Ollama / LLM API]
    Java --> WebSocket[WebSocket]
    WebSocket --> Client
```

更完整的组件边界、数据流和部署拓扑见
[docs/architecture/system-overview.md](docs/architecture/system-overview.md)。

## 仓库结构

```text
.
├── Travel/AI_travel/                 # Java 17 + Spring Boot 业务后端
├── Travel_python/travel_ai_python/   # Python 3.12 + FastAPI AI 服务
├── travel-mp/travel/                 # uni-app + Vue 3 客户端
├── 旅游出行/                          # 需求、设计、论文与研究材料
├── docs/                             # 工程文档
├── AGENTS.md                         # 项目协作与跨会话约定
├── CONTRIBUTING.md                   # 开发与提交规范
└── SECURITY.md                       # 安全与密钥管理规范
```

## 环境要求

| 组件 | 建议版本 |
|---|---|
| JDK | 17 |
| Maven | 3.9+ |
| Python | 3.12 |
| Node.js | 20 LTS |
| npm | 10+ |
| Docker | 24+，用于本地基础设施 |
| MySQL | 8.0+ |
| Redis | 7.x |
| RocketMQ | 5.x |
| Qdrant | 1.13+ |
| Elasticsearch | 8.13+ |

## 本地配置

仓库只提交 `.env.example`，真实 `.env`、账号、密码和密钥不得进入 Git。

```powershell
Copy-Item Travel/AI_travel/.env.example Travel/AI_travel/.env
Copy-Item Travel_python/travel_ai_python/.env.example Travel_python/travel_ai_python/.env
Copy-Item travel-mp/travel/.env.example travel-mp/travel/.env
```

配置说明见 [docs/development/configuration.md](docs/development/configuration.md)。
Java、Python 与 Docker Compose 使用的前端地址和签名密钥必须保持一致。

## 启动基础设施

```powershell
Set-Location Travel/AI_travel
docker compose --env-file .env up -d mysql redis namesrv broker qdrant elasticsearch
```

按需增加 `kibana`、`prometheus`、`grafana` 等服务。首次启动前应设置
`MYSQL_ROOT_PASSWORD` 和 `GRAFANA_ADMIN_PASSWORD`。

## 启动后端

```powershell
Set-Location Travel/AI_travel
mvn clean package
java -jar travel-all-in-one/target/travel-all-in-one-1.0-SNAPSHOT.jar
```

- API：`http://127.0.0.1:9999`
- OpenAPI：`http://127.0.0.1:9999/v3/api-docs`
- 健康检查：`http://127.0.0.1:9999/actuator/health`

## 启动 AI 服务

```powershell
Set-Location Travel_python/travel_ai_python
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python web_app.py
```

- 服务地址：`http://127.0.0.1:8000`
- API 文档：`http://127.0.0.1:8000/docs`

## 启动客户端

```powershell
Set-Location travel-mp/travel
npm ci
npm run dev:h5
```

微信小程序使用 `npm run dev:mp-weixin`，再用微信开发者工具导入该目录。

## 质量门禁

```powershell
powershell -ExecutionPolicy Bypass -File scripts/verify.ps1
```

该脚本执行 Git 差异检查、Java 构建、Python 测试以及 H5/微信小程序构建。可按需使用
`-SkipJava`、`-SkipPython` 或 `-SkipFrontend`。CI 配置位于
[.github/workflows/ci.yml](.github/workflows/ci.yml)。

## 系统评测

第一周基线、系统审计、RAG 审计和可复用查询集位于
[evaluation/README.md](evaluation/README.md)。当前 v0 规划基线报告见
[evaluation/reports/week1_acceptance.md](evaluation/reports/week1_acceptance.md)。

可追踪缺陷、根因和解决方案见
[docs/quality/issue-register.md](docs/quality/issue-register.md)。

## 开发约定

- 从 `main` 创建 `feature/`、`fix/`、`refactor/`、`docs/` 或 `test/` 分支。
- 提交信息采用 Conventional Commits，例如 `feat(planning): add disruption scope`。
- 不在业务代码中硬编码环境地址、账号、密码或 API Key。
- 不提交运行数据库、虚拟环境、依赖目录、构建产物和 IDE 私有配置。
- 涉及接口、配置或数据库结构变更时，同步更新文档和示例配置。

完整要求见 [CONTRIBUTING.md](CONTRIBUTING.md)，安全问题处理见
[SECURITY.md](SECURITY.md)。
