# 基线前后对比

- Before：`evaluation\results\issue_iss013_probe.csv`
- After：`evaluation\results\optimized_plan_smoke_final.csv`

## 汇总

| 指标 | Before | After | Delta |
|---|---:|---:|---:|
| 成功率 | 100.00% | 100.00% | 0.00 pp |
| P50(ms) | 223632.17 | 47428.57 | -176203.6 |
| P95(ms) | 223632.17 | 56050.73 | -167581.44 |
| 平均 Token | 129153.0 | 15930.0 | -113223.0 |

## 失败分布

### Before


### After

- 无失败请求。

## 节点 P50

| 节点 | Before(ms) | After(ms) |
|---|---:|---:|
| Intent_Recognition | - | 1272.65 |
| critic | - | 7142.12 |
| final_optimizer | 47005.88 | - |
| parse_plan | 20666.55 | - |
| planner | 46447.99 | 15872.26 |
| refiner | 65886.76 | - |
| researcher | 26456.78 | 17973.93 |
| task_analyzer | - | 2923.44 |
