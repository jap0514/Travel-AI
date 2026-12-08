# 第 2 周修复清单

最后更新：2026-12-06，Asia/Shanghai

## 环境状态

1. 虚拟机 MySQL、Redis、Qdrant、RocketMQ 已可用。
2. 本地 Elasticsearch、Java 和 Python 服务已启动并通过健康检查。
3. Java 酒店查询成功；统计接口未登录时返回 401，符合鉴权预期。
4. 微信登录和下单仍需要有效 code、token 与测试房型数据。

## P0 环境与可观测性

- [x] 启动并记录 MySQL、Redis、Qdrant、RocketMQ、Elasticsearch、Java 和 Python。
- [x] 重跑 `audit_system.py` 和线上 `audit_rag.py`。
- [x] 增加 `/health` 和 `/health/ready`，检查 Redis 与 Qdrant。
- [x] 重跑 10 条规划查询乘 3 次，生成 `baseline_v2.csv`。
- [x] 30/30 正式规划成功；P50 47.9 秒，P95 123.2 秒。
- [ ] 继续降低修正路径长尾，使总体 P95 达到 60 秒。

## P0 代码问题

- [x] 修复酒店工具重名、`kwargs` 包装和 `hotel_search` 变量命名错误。
- [x] 为工具 schema、嵌套 kwargs、响应映射补单元测试。
- [x] `researcher.py` 的同步 `requests.get` 改为 `httpx.AsyncClient`。
- [x] `base.py` 的全局 `Semaphore(1)` 改为会话级限流。
- [x] `chat_message.content` 扩为 `LONGTEXT`，增加保存前截断和日志。
- [x] 修复 Sentinel Entry 的 `finally` 释放。
- [x] 修复 Planner 对会话信号量的旧调用。
- [x] 增加评测跳过酒店交互开关，plan 组必须返回 `response_type=plan`。

## P1 评测框架

- [x] 扩展 runner 的 `--concurrency`，同时保留顺序重复基线。
- [x] 固定模型、查询集和运行参数并自动写入 run manifest。
- [x] Token 和节点耗时已记录；节点级 Token 归因已验证。
- [ ] 首进度时间仍待 SSE 专项实验。

## P1 数据质量

- [x] 统计三个线上集合的真实文档数、重复率和字段完整率。
- [ ] 补齐 `source`、`updated_at`、`address`、`theme`、`preferences` 等低完整率字段。
- [ ] 统一文档 ID，并为 20 条 RAG 样例补充可引用的相关文档 ID。

## 下一入口

- 优化 4 条 Refiner 修正路径，目标是把总体 P95 从 123.2 秒降到 60 秒内。
- 评估本地小模型承担 Critic/Refiner 的质量与延迟。
- 继续补 SSE 首进度时间实验。
