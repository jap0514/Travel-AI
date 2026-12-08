# 基线前后对比

- Before：`evaluation\results\optimized_plan_smoke_v3.csv`
- After：`evaluation\results\optimized_plan_smoke_v6.csv`

## 汇总

| 指标 | Before | After | Delta |
|---|---:|---:|---:|
| 成功率 | 100.00% | 100.00% | 0.00 pp |
| P50(ms) | 129752.44 | 46726.15 | -83026.29 |
| P95(ms) | 129752.44 | 46726.15 | -83026.29 |
| 平均 Token | 40764.0 | 16816.0 | -23948.0 |

## 失败分布

### Before


### After

- 无失败请求。

## 节点 P50

| 节点 | Before(ms) | After(ms) |
|---|---:|---:|
| Intent_Recognition | - | 1233.6 |
| critic | 6171.5 | 1817.26 |
| parse_plan | 14742.57 | - |
| planner | 45198.97 | 15229.19 |
| refiner | 33846.05 | - |
| researcher | 19825.16 | 27197.71 |
| task_analyzer | - | 879.34 |
