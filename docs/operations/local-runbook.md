# 本地运行手册

## 启动顺序

1. MySQL、Redis、RocketMQ、Qdrant 和 Elasticsearch。
2. Python AI 服务。
3. Java 业务后端。
4. H5 或微信小程序。

## 健康检查

| 服务 | 地址 |
|---|---|
| Java | `http://127.0.0.1:9999/actuator/health` |
| Java OpenAPI | `http://127.0.0.1:9999/v3/api-docs` |
| Python | `http://127.0.0.1:8000/docs` |
| Python readiness | `http://127.0.0.1:8000/health/ready` |
| Elasticsearch | `http://127.0.0.1:9200` |
| Qdrant | `http://127.0.0.1:6333/dashboard` |
| Ollama | `http://127.0.0.1:11434` |
| Prometheus | `http://127.0.0.1:9090` |
| Grafana | `http://127.0.0.1:3000` |

## 常见问题

### 配置未生效

- 确认从子项目目录启动服务。
- 确认 `.env` 位于对应子项目根目录。
- 重启服务，环境变量不会在运行中的进程里自动刷新。
- 不要在系统环境和 `.env` 中同时维护互相冲突的值。

### Java 无法连接中间件

- 先检查 Docker 容器状态和端口。
- 检查 `MYSQL_*`、`REDIS_*`、`ROCKETMQ_*` 与 `ELASTICSEARCH_URIS`。
- 使用健康检查端点区分应用启动失败和依赖不可用。

### Python 日志出现编码警告

Windows 控制台仍需使用 UTF-8。可在当前终端执行：

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$env:PYTHONUTF8 = "1"
```

### 前端请求失败

- H5 检查 `VITE_API_BASE_URL` 和 `VITE_WS_BASE_URL`。
- 微信开发者工具检查合法域名和网络请求权限。
- 真机不能使用 `127.0.0.1` 访问电脑上的服务。

## 停止服务

先停止前端、Java 和 Python 进程，再停止基础设施。删除容器前确认没有需要保留的
本地数据库或 Elasticsearch 数据。
