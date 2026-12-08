# Java Business Backend

Spring Boot 业务后端，负责认证、会话、酒店、订单、消息可靠性和客户端的业务 API。
项目同时保留微服务模块和 `travel-all-in-one` 聚合启动模块。

## 技术栈

- Java 17、Spring Boot 3.1
- MyBatis-Plus、MySQL
- Redis、Redisson、Caffeine
- RocketMQ
- Elasticsearch 8.13
- Sentinel、Actuator、Prometheus
- JWT、WebSocket、OpenAPI

## 配置

```powershell
Copy-Item .env.example .env
```

至少设置以下变量后再启动：

- `MYSQL_PASSWORD`
- `JWT_SECRET`
- `WECHAT_APPID` / `WECHAT_SECRET`
- `SIGN_SECRET`
- `SIGN_KEY_JAVA` / `SIGN_KEY_PYTHON`

Spring Boot 会从当前目录导入 `.env`。生产环境应由部署平台注入环境变量，不应分发
真实 `.env` 文件。

## 构建与测试

```powershell
mvn -B -ntp test
mvn -B -ntp clean package
```

## 启动

```powershell
java -jar travel-all-in-one/target/travel-all-in-one-1.0-SNAPSHOT.jar
```

健康检查：

```text
GET http://127.0.0.1:9999/actuator/health
GET http://127.0.0.1:9999/v3/api-docs
```

## 模块

| 模块 | 说明 |
|---|---|
| `travel-common` | 公共类型与基础设施 |
| `travel-auth` | 认证相关模块 |
| `travel-task` | 任务处理模块 |
| `travel-plan` | 行程规划模块 |
| `travel-chat` | 会话与消息模块 |
| `travel-admin` | 管理能力模块 |
| `travel-all-in-one` | 当前可运行的聚合应用 |

## 本地基础设施

```powershell
docker compose --env-file .env up -d mysql redis namesrv broker qdrant elasticsearch
```

停止服务前确认没有需要保留的本地数据卷。
