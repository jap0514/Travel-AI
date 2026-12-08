# 第 2 周修复验收

- 验收时间：2026-12-06，Asia/Shanghai
- 对应问题：ISS-001 至 ISS-014
- 结论：P0 代码修复完成；30 条完整规划基线已完成，P50 达标但 P95 仍需优化。

## 已完成修复

| 问题 | 结果 | 证据 |
|---|---|---|
| 酒店工具重名和 `kwargs` | 修复 | `issue_iss001_probe.csv` 成功 |
| `hotel_search` 未定义 `hotel` | 修复 | `concurrency_probe_v2.csv` 5/5 成功 |
| Researcher 同步 HTTP | 修复 | 异步单元测试 + 真实规划成功 |
| 全局 `Semaphore(1)` | 修复 | 5 路并发 5/5 成功 |
| Sentinel Entry 泄漏 | 修复 | Java 4 个测试通过，全模块构建成功 |
| `chat_message.content` 长度 | 修复 | MySQL 验证为 `longtext` |
| Planner 会话信号量调用 | 修复 | `plan-001` 返回 `response_type=plan` |
| 规划成功语义 | 修复 | plan 组仅接受 `response_type=plan` |
| readiness | 完成 | `/health/ready` 返回 Redis/Qdrant 均 up |
| runner manifest | 完成 | 相对路径结果已成功生成 manifest |

## 验证数据

- Python：20 个单元测试通过。
- Java：4 个 `ChatContentLimiterTest` 通过。
- Java Maven reactor：构建成功。
- 酒店搜索探针：成功。
- 5 路并发探针：5/5 成功。
- 完整规划探针：1/1 成功，真实返回 `response_type=plan`。
- 30 条正式基线：30/30 成功。

## 后续性能收敛

经过结构化 Planner、单次 Critic、条件 Refiner、取消默认 FinalOptimizer/ParsePlan
快路径和酒店库存跳过后：

- 3 条完整规划全部成功。
- P50：47,428.57 ms。
- P95：56,050.73 ms。
- 平均 Token：15,930。
- 相比原始完整规划单例，P95 降低 74.9%，Token 降低 87.7%。

结果文件：`evaluation/results/optimized_plan_smoke_final.csv`。

## 完整规划探针

`evaluation/results/issue_iss013_probe.csv`

- 总耗时：223,632.17 ms
- Token：129,153
- Researcher：26.46 秒
- Planner：46.45 秒
- Refiner：65.89 秒
- FinalOptimizer：47.01 秒
- ParsePlan：20.67 秒

这组数据证明旧基线的“73.3% 成功率”只代表酒店交互前段请求成功，不代表完整行程
生成成功。正式规划基线必须在 ISS-014 优化后重跑。

## 完整基线结果

- 文件：`evaluation/results/baseline_v2.csv`
- 成功率：30/30。
- P50：47.9 秒。
- P95：123.2 秒。
- 平均 Token：21,820。
- 26 条快速路径 P50 46.1 秒、P95 68.0 秒。
- 4 条修正路径 P50 109.7 秒，是总体 P95 的主要来源。
- 1 次上游连接异常通过重试恢复。

## 后续优先级

1. Refiner 直接输出结构化计划，避免二次 ParsePlan。
2. 评估本地小模型承担 Critic/Refiner。
3. 优化 Researcher/Planner 的 P95 长尾。
4. 完成人工质量评分，验证 78 分阈值。
