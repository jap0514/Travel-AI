# 基线前后对比

- Before：`evaluation\results\issue_iss013_probe.csv`
- After：`evaluation\results\optimized_plan_smoke_v6.csv`

## 汇总

| 指标 | Before | After | Delta |
|---|---:|---:|---:|
| 成功率 | 100.00% | 100.00% | 0.00 pp |
| P50(ms) | 223632.17 | 46726.15 | -176906.02 |
| P95(ms) | 223632.17 | 46726.15 | -176906.02 |
| 平均 Token | 129153.0 | 16816.0 | -112337.0 |

## 失败分布

### Before


### After

- 无失败请求。

## 节点 P50

| 节点 | Before(ms) | After(ms) |
|---|---:|---:|
| Intent_Recognition | - | 1233.6 |
| critic | - | 1817.26 |
| final_optimizer | 47005.88 | - |
| parse_plan | 20666.55 | - |
| planner | 46447.99 | 15229.19 |
| refiner | 65886.76 | - |
| researcher | 26456.78 | 27197.71 |
| task_analyzer | - | 879.34 |
