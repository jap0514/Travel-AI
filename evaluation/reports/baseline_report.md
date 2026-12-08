# 第一周 v0 基线报告

- 生成时间：`2026-12-06T21:51:39+08:00`
- 样本：`30` 行，10 条规划查询各重复 3 次
- 成功：`22`
- 失败：`8`
- 环境阻塞：`0`
- 成功率：`73.33%`
- 成功请求 P50：`34567.15 ms`
- 成功请求 P95：`50327.4 ms`
- 平均 Token：`11047.36`
- Token 总量：`243042`

> 注意：`success` 只表示 API 返回成功。若成功行的 `response_type` 不是
> `plan`，则该请求没有完成正式行程生成，不能计为规划成功。

## 根因分布

| 次数 | 错误摘要 |
|---:|---|
| 8 | 处理您的请求时出错: search_hotels() got an unexpected keyword argument 'kwargs' |

## 响应类型

| 响应类型 | 次数 |
|---|---:|
| qa | 22 |

## P50/P95 与最慢环节

| 节点 | P50(ms) | P95(ms) | 样本数 |
|---|---:|---:|---:|
| researcher | 31799.9 | 47840.35 | 22 |
| task_analyzer | 1175.83 | 2065.73 | 22 |
| Intent_Recognition | 737.78 | 1091.53 | 22 |
| supervisor | 11.41 | 15.11 | 66 |

- `researcher` 是明确的第一瓶颈，P50 约 31.8 秒、P95 约 47.8 秒。
- 第二个可观测 LLM 节点是 `task_analyzer`，但其耗时远低于 Researcher。
- 当前指标无法进一步拆分 Researcher 的 LLM、MCP 工具与 Java 酒店查询耗时。
- 8 次失败在约 4 到 17 秒后返回，不是超时；错误为工具调用参数契约不匹配。

## 失败分析

8 次失败均为：`search_hotels() got an unexpected keyword argument 'kwargs'`。
这说明模型调用 Skill 工具时传入了 `kwargs`，但工具函数未声明该参数。
失败不是 Redis、Qdrant 或网络中断，而是可直接定位的工具签名问题。

## 证据

- 原始数据：`evaluation/results/baseline_v1.csv`
- 节点计时：`evaluation/results/baseline_timing.csv`
- 环境健康：`evaluation/reports/system_audit.md`
- Python 日志：`Travel_python/travel_ai_python/logs/travel_ai_2026-12-06.log`

## 结论边界

- v1 的成功响应全部停在酒店交互，真实行程生成成功数为 0。
- v1 的 P95 只描述酒店交互前段请求，不代表完整规划延迟。
- 完整规划 smoke 的成功率为 1/1，但单次耗时 223.6 秒、129,153 Token。
- `baseline_v2.csv` 暂缓到完整规划成本和稳定性优化后执行。
- 当前结果仍需人工评分，不能据此评价行程事实正确性。
