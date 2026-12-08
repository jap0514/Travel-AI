# 基线前后对比

- Before：`evaluation\results\issue_iss013_probe.csv`
- After：`evaluation\results\optimized_plan_smoke_v3.csv`

## 汇总

| 指标 | Before | After | Delta |
|---|---:|---:|---:|
| 成功率 | 100.00% | 100.00% | 0.00 pp |
| P50(ms) | 223632.17 | 129752.44 | -93879.73 |
| P95(ms) | 223632.17 | 129752.44 | -93879.73 |
| 平均 Token | 129153.0 | 40764.0 | -88389.0 |

## 失败分布

### Before


### After

- 无失败请求。

## 节点 P50

| 节点 | Before(ms) | After(ms) |
|---|---:|---:|
| critic | - | 6171.5 |
| final_optimizer | 47005.88 | - |
| parse_plan | 20666.55 | 14742.57 |
| planner | 46447.99 | 45198.97 |
| refiner | 65886.76 | 33846.05 |
| researcher | 26456.78 | 19825.16 |
