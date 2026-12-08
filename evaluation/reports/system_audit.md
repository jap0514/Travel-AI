# v0 系统审计

- 生成时间：`2026-12-06T21:48:57+08:00`
- 服务检查：`10/10` 可用

## 环境与依赖

| 检查项 | 目标 | 状态 | 延迟(ms) | 证据 |
|---|---|---:|---:|---|
| Java health | `http://127.0.0.1:9999/actuator/health` | up | 67.94 | {"status":"UP","components":{"db":{"status":"UP","details":{"database":"MySQL","validationQuery":"isValid()"}},"diskSpac |
| Java OpenAPI | `http://127.0.0.1:9999/v3/api-docs` | up | 19.22 | {"openapi":"3.0.1","info":{"title":"旅游一体化项目接口文档","description":"前后端对接API在线调试","version":"1.0.0"},"servers":[{"url":"http |
| Python API docs | `http://127.0.0.1:8000/docs` | up | 22.65 |      <!DOCTYPE html>     <html>     <head>     <meta name="viewport" content="width=device-width, initial-scale=1.0">    |
| Python readiness | `http://127.0.0.1:8000/health/ready` | up | 667.88 | {"status":"ready","service":"travel-ai-python","checks":{"redis":"up","qdrant":"up"}} |
| Elasticsearch | `http://127.0.0.1:9200` | up | 3.0 | {   "name" : "node-1",   "cluster_name" : "travel-es",   "cluster_uuid" : "GRtrXm_2R9OaJ_G8YcPsmQ",   "version" : {      |
| Qdrant | `configured Qdrant endpoint` | up | 21.53 | {"result":{"collections":[{"name":"attractions"},{"name":"user_plans"},{"name":"classic_routes"}]},"status":"ok","time": |
| Ollama | `http://127.0.0.1:11434/api/tags` | up | 2.56 | {"models":[{"name":"nomic-embed-text:latest","model":"nomic-embed-text:latest","modified_at":"2026-06-19T20:48:37.148261 |
| MySQL | `configured MySQL endpoint` | up | 25.49 |  |
| Redis | `configured Redis endpoint` | up | 1.43 |  |
| RocketMQ NameServer | `configured RocketMQ endpoint` | up | 14.11 |  |

## 功能链路

| 功能 | 状态 | 说明 |
|---|---|---|
| 登录 | manual_required | 自动化需要有效微信登录 code，本次未使用真实微信凭据。 |
| AI 聊天与行程生成 | covered_by_baseline | Python API 在线；完整规划 smoke 见 issue_iss013_probe.csv。 |
| 酒店查询 | passed | HTTP 200, total=252, returned=100 |
| 统计查询 | auth_required | HTTP 200, code=401, 未登录时受保护符合预期 |
| 下单 | auth_required | 需要登录 token 和有效房型数据，未自动提交订单。 |
| 历史记录 | auth_required | 需要登录 token 和已有用户会话。 |

## 阻塞清单

- 当前未发现环境级阻塞。

## 审计结论

- 上述状态是脚本运行时的真实结果，不代表代码逻辑已经通过端到端验收。
- 基础依赖未恢复时，不能把 API 调用失败归因于模型、RAG 或 Agent。
- 依赖恢复后应重新运行本脚本和 `runner.py`，覆盖本报告中的 blocked 项。
