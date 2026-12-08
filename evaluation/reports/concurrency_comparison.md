# 基线前后对比

- Before：`evaluation\results\concurrency_probe_v1.csv`
- After：`evaluation\results\concurrency_probe_v2.csv`

## 汇总

| 指标 | Before | After | Delta |
|---|---:|---:|---:|
| 成功率 | 60.00% | 100.00% | 40.00 pp |
| P50(ms) | 37287.24 | 46025.02 | 8737.78 |
| P95(ms) | 50625.14 | 55368.94 | 4743.8 |
| 平均 Token | 10875.33 | 14280.4 | 3405.07 |

## 失败分布

### Before

- `2` × 处理您的请求时出错: name 'hotels' is not defined

### After

- 无失败请求。

## 节点 P50

| 节点 | Before(ms) | After(ms) |
|---|---:|---:|
| Intent_Recognition | 768.01 | 1243.2 |
| researcher | 34212.24 | 40019.17 |
| supervisor | 14.81 | 53.8 |
| task_analyzer | 1780.53 | 1090.4 |
