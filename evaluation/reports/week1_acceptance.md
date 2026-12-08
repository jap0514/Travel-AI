# 第一周验收

- 验收时间：2026-12-06，Asia/Shanghai
- 基线：`v0`
- 范围：单城市规划、现有 RAG 数据、真实服务依赖与 10 条规划查询

## 交付物

| 交付物 | 状态 | 路径 |
|---|---|---|
| 评测目录 | 完成 | `evaluation/` |
| 30 条 v1 查询集 | 完成 | `evaluation/datasets/queries_v1.jsonl` |
| 系统审计 | 完成 | `evaluation/reports/system_audit.md` |
| RAG 审计 | 完成 | `evaluation/reports/rag_audit.md` |
| 首版基线 | 完成 | `evaluation/results/baseline_v1.csv` |
| 节点计时 | 完成 | `evaluation/results/baseline_timing.csv` |
| 基线分析 | 完成 | `evaluation/reports/baseline_report.md` |
| 第 2 周修复清单 | 完成 | `evaluation/reports/week2_repair_backlog.md` |

## 已验证事实

- MySQL、Redis、RocketMQ、Qdrant、Elasticsearch、Ollama、Java 和 Python
  共 9 项服务检查全部可用。
- Java 健康检查为 `UP`，MySQL、Redis 和 Elasticsearch 健康组件为 `UP`。
- 广州酒店查询成功，返回总数为 252。
- 未登录访问统计接口返回 401，鉴权行为符合预期。
- 10 条规划查询重复 3 次，共 30 条真实 API 样本。
- 22 条成功，8 条失败，成功率 73.33%。
- 成功请求 P50 为 34,567.15 ms，P95 为 50,327.4 ms。
- 平均 Token 为 11,047.36，30 次总计 243,042 Token。
- `researcher` 是第一瓶颈，P50 为 31,799.9 ms，P95 为 47,840.35 ms。
- 8 次失败均来自 `search_hotels()` 不接受 `kwargs` 的工具契约错误。
- Qdrant 线上集合：`attractions` 55 条、`classic_routes` 9 条、
  `user_plans` 7 条；三个集合抽样重复率均为 0%。

## RAG 质量发现

- `attractions.address` 完整率 27.27%，`source` 和 `updated_at` 均为 0%。
- `classic_routes.theme`、`source`、`updated_at` 均为 0%。
- `user_plans.preferences` 和 `updated_at` 为 0%。
- 20 条样例查询中，关键词覆盖 10 条、仅命中城市 4 条、缺失 6 条。
- 该结果是数据覆盖审计，不是正式 Recall、MRR 或 nDCG 结果。

## 尚未完成的人工验收

- 缺少有效微信登录 code，登录接口没有自动调用。
- 登录和下单需要 token 与房型条件，未自动发起交易请求。
- 30 条基线没有人工评分，因此只能评价运行稳定性、延迟和 Token，
  不能评价行程事实正确性和用户满意度。

## 验收结论

第一周 M0 审计目标有条件完成：现在已经能说明系统哪些功能可用、当前最慢环节、
主要 RAG 数据缺口和首版规划成功率。由于登录、下单和质量评分尚未覆盖，不能把
当前结果表述为完整端到端验收全部通过。

> 2026-12-06 后续复核：`baseline_v1.csv` 的 22 条成功响应全部是
> `response_type=qa`，实际停在酒店选择交互，没有执行 Planner、Critic 和
> ParsePlan。因此 73.33% 只能解释为“酒店交互前段 API 请求成功率”，不能作为
> 行程生成成功率。真实完整规划 smoke 与问题修复见
> `week2_repair_acceptance.md` 和 `docs/quality/issue-register.md`。
