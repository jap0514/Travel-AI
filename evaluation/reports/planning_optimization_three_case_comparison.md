# 基线前后对比

- Before：`evaluation\results\issue_iss013_probe.csv`
- After：`evaluation\results\optimized_plan_smoke_v8.csv`

## 汇总

| 指标 | Before | After | Delta |
|---|---:|---:|---:|
| 成功率 | 100.00% | 100.00% | 0.00 pp |
| P50(ms) | 223632.17 | 47184.5 | -176447.67 |
| P95(ms) | 223632.17 | 111299.54 | -112332.63 |
| 平均 Token | 129153.0 | 30512.67 | -98640.33 |

## 失败分布

### Before


### After

- 无失败请求。

## 节点 P50

| 节点 | Before(ms) | After(ms) |
|---|---:|---:|
| critic | - | 2516.93 |
| final_optimizer | 47005.88 | - |
| parse_plan | 20666.55 | 5272.47 |
| planner | 46447.99 | 14732.86 |
| refiner | 65886.76 | 55492.35 |
| researcher | 26456.78 | 23122.46 |
