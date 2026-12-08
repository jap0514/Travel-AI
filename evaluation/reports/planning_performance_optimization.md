# 完整规划性能优化

- 日期：2026-12-07，Asia/Shanghai
- 对应问题：ISS-006、ISS-014、ISS-015、ISS-016
- 数据集：`plan-001`、`plan-002`、`plan-003`

## 前后结果

| 指标 | 原始完整规划 | 最终快速路径 |
|---|---:|---:|
| 样本数 | 1 | 3 |
| 成功率 | 1/1 | 3/3 |
| P50 | 223,632 ms | 47,429 ms |
| P95 | 223,632 ms | 56,051 ms |
| 平均 Token | 129,153 | 15,930 |
| Refiner | 每次执行 | 低于 78 分才执行 |
| FinalOptimizer | 每次执行 | 默认跳过 |
| ParsePlan | 每次执行 | 首轮结构化计划直接复用 |

最终三例相比原始单例：

- P95 下降约 74.9%。
- 平均 Token 下降约 87.7%。
- 三例均返回 `response_type=plan`。

## 优化措施

1. Planner 从带工具的 Agent 改为单次结构化生成。
2. Planner 直接构造 `TravelPlan` 并本地渲染 Markdown，省去首轮 ParsePlan。
3. Critic 从四次专家 LLM 调用合并为一次结构化评审。
4. Refiner 只读取最新四条评审意见，避免重复携带全部历史。
5. 评测模式跳过酒店空房大列表下载。
6. 默认取消重复 FinalOptimizer，Refiner 输出即可进入解析。
7. 评审阈值配置为 78，避免低收益的重复完整生成。
8. 限制研究上下文、每天活动数、描述长度和模型输出 Token。
9. Planner 结构化失败时回退 Markdown，由 ParsePlan 兜底。

## 配置

```dotenv
AI_MAX_OUTPUT_TOKENS=4096
PLANNING_MAX_ITERATIONS=2
PLANNER_RESEARCH_MAX_CHARS=14000
CRITIC_ACCEPT_SCORE=78
```

## 最终三例节点

| 节点 | P50 | P95 |
|---|---:|---:|
| Researcher | 17,974 ms | 21,106 ms |
| Planner | 15,872 ms | 22,745 ms |
| Critic | 7,142 ms | 7,751 ms |
| TaskAnalyzer | 2,923 ms | 4,073 ms |
| IntentRecognition | 1,273 ms | 2,743 ms |

## 证据

- `evaluation/results/optimized_plan_smoke_final.csv`
- `evaluation/results/optimized_plan_smoke_final_summary.json`
- `evaluation/reports/planning_optimization_final_three_case.json`
- `evaluation/results/baseline_v2.csv`，由后续 10×3 基线生成

## 风险

- 当前结论只基于三条规划，不代表全部 30 条查询的 P95。
- 结构化 Planner 仍可能因模型输出差异触发 Markdown 回退。
- 取消 FinalOptimizer 后，文字润色质量需要人工评分验证。
- 78 分阈值属于性能与质量的折中，必须通过 QA 和人工评分确认。
