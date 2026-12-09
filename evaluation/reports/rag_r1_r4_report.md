# RAG R1-R4 实验结果

- 数据集：100 条查询，实体 20、属性 30、语义 30、多跳 20
- 每组运行：3 次
- 指标：Recall@K、MRR@10、nDCG@10、检索延迟

## 总结

指标为三次重复均值的 `mean ± std`，延迟 P95 基于全部 query×repeat 样本。

| 组 | 模式 | Recall@5 | MRR@10 | nDCG@10 | 平均延迟 | P95 延迟 |
|---|---|---:|---:|---:|---:|---:|
| R1 | dense | 0.985 ± 0.000 | 0.913 ± 0.000 | 0.927 ± 0.000 | 76.4 ms | 104.7 ms |
| R2 | bm25 | 0.890 ± 0.000 | 0.699 ± 0.000 | 0.748 ± 0.000 | 76.1 ms | 105.8 ms |
| R3 | rrf | 0.985 ± 0.000 | 0.869 ± 0.013 | 0.894 ± 0.008 | 80.3 ms | 106.1 ms |
| R4 | rerank | 0.960 ± 0.000 | 0.827 ± 0.000 | 0.859 ± 0.000 | 130.8 ms | 274.5 ms |

## 分查询类型

| 组 | 查询类型 | Recall@5 | MRR@10 | nDCG@10 | 平均延迟 |
|---|---|---:|---:|---:|---:|
| R1 | attribute | 1.000 ± 0.000 | 0.928 ± 0.000 | 0.946 ± 0.000 | 76.5 ms |
| R1 | entity | 1.000 ± 0.000 | 0.942 ± 0.000 | 0.957 ± 0.000 | 74.6 ms |
| R1 | multi_hop | 0.925 ± 0.000 | 0.900 ± 0.000 | 0.880 ± 0.000 | 72.9 ms |
| R1 | semantic | 1.000 ± 0.000 | 0.889 ± 0.000 | 0.917 ± 0.000 | 79.8 ms |
| R2 | attribute | 0.967 ± 0.000 | 0.750 ± 0.000 | 0.805 ± 0.000 | 76.8 ms |
| R2 | entity | 1.000 ± 0.000 | 0.758 ± 0.000 | 0.819 ± 0.000 | 78.9 ms |
| R2 | multi_hop | 0.600 ± 0.000 | 0.517 ± 0.000 | 0.542 ± 0.000 | 71.2 ms |
| R2 | semantic | 0.933 ± 0.000 | 0.731 ± 0.000 | 0.783 ± 0.000 | 76.8 ms |
| R3 | attribute | 1.000 ± 0.000 | 0.881 ± 0.019 | 0.911 ± 0.014 | 80.0 ms |
| R3 | entity | 1.000 ± 0.000 | 0.850 ± 0.058 | 0.889 ± 0.043 | 81.8 ms |
| R3 | multi_hop | 0.925 ± 0.000 | 0.883 ± 0.029 | 0.867 ± 0.015 | 75.2 ms |
| R3 | semantic | 1.000 ± 0.000 | 0.862 ± 0.008 | 0.897 ± 0.006 | 83.1 ms |
| R4 | attribute | 1.000 ± 0.000 | 0.881 ± 0.000 | 0.911 ± 0.000 | 112.1 ms |
| R4 | entity | 1.000 ± 0.000 | 0.854 ± 0.000 | 0.891 ± 0.000 | 114.8 ms |
| R4 | multi_hop | 0.800 ± 0.000 | 0.701 ± 0.000 | 0.716 ± 0.000 | 198.9 ms |
| R4 | semantic | 1.000 ± 0.000 | 0.839 ± 0.000 | 0.880 ± 0.000 | 114.9 ms |

## 失败案例

每组筛选第一轮中 nDCG@10、MRR@10、Recall@5 最差的 5 条。

| 组 | 查询 | 类型 | MRR | 命中文档 |
|---|---|---|---:|---|
| R1 | attribute-018 | attribute | 0.333 | `["attractions:1012", "attractions:1014", "attractions:1023", "attractions:1013"]` |
| R1 | entity-001 | entity | 0.333 | `["attractions:10002", "attractions:10003", "attractions:10001"]` |
| R1 | semantic-010 | semantic | 0.333 | `["attractions:1008", "attractions:1009", "attractions:1021", "attractions:1007"]` |
| R1 | semantic-011 | semantic | 0.333 | `["attractions:10004", "attractions:1005", "attractions:1022", "attractions:1006"]` |
| R1 | multi-hop-018 | multi_hop | 0.500 | `["attractions:5fb0ac50-d85c-413e-81df-9f20483c82ca", "classic_routes:9b471615-b02e-4d5d-89cb-9e933894b5f7", "attractions` |
| R2 | attribute-030 | attribute | 0.000 | `[]` |
| R2 | multi-hop-011 | multi_hop | 0.000 | `[]` |
| R2 | multi-hop-012 | multi_hop | 0.000 | `[]` |
| R2 | multi-hop-013 | multi_hop | 0.000 | `[]` |
| R2 | multi-hop-014 | multi_hop | 0.000 | `[]` |
| R3 | attribute-018 | attribute | 0.250 | `["attractions:1012", "attractions:1013", "attractions:1014", "attractions:1023"]` |
| R3 | semantic-011 | semantic | 0.250 | `["attractions:10004", "attractions:1006", "attractions:1005", "attractions:1022"]` |
| R3 | attribute-009 | attribute | 0.333 | `["attractions:1012", "attractions:1013", "attractions:1014", "attractions:1023"]` |
| R3 | entity-001 | entity | 0.333 | `["attractions:10002", "attractions:10003", "attractions:10001"]` |
| R3 | semantic-003 | semantic | 0.333 | `["attractions:1012", "attractions:1013", "attractions:1014", "attractions:1023"]` |
| R4 | multi-hop-017 | multi_hop | 0.111 | `["attractions:a50481fe-369d-4530-8e31-4251f7ea8bf3", "attractions:8b6ea2b2-f360-4e55-9f3a-ff7a02639545", "attractions:b8` |
| R4 | multi-hop-014 | multi_hop | 0.167 | `["attractions:a50481fe-369d-4530-8e31-4251f7ea8bf3", "attractions:5fb0ac50-d85c-413e-81df-9f20483c82ca", "attractions:b8` |
| R4 | multi-hop-011 | multi_hop | 0.250 | `["attractions:a50481fe-369d-4530-8e31-4251f7ea8bf3", "attractions:5fb0ac50-d85c-413e-81df-9f20483c82ca", "attractions:b8` |
| R4 | multi-hop-015 | multi_hop | 0.250 | `["attractions:a50481fe-369d-4530-8e31-4251f7ea8bf3", "attractions:5fb0ac50-d85c-413e-81df-9f20483c82ca", "attractions:b8` |
| R4 | multi-hop-013 | multi_hop | 0.500 | `["attractions:a50481fe-369d-4530-8e31-4251f7ea8bf3", "attractions:5fb0ac50-d85c-413e-81df-9f20483c82ca", "attractions:b8` |

## 结论

- R1 纯稠密在 Recall@1、MRR 和 nDCG 上均优于 BM25、RRF 和重排。
- R2 的 8 个多跳全零案例全部是广州新增 UUID 文档；这些点由动态写入路径创建且缺少 `text` 稀疏向量。该问题是索引一致性缺陷，不等同于 BM25 算法上限。
- R3 RRF 缩小了 BM25 与稠密检索的差距，但未超过纯稠密。
- R4 CrossEncoder 在当前标签集和候选顺序上降低了排序指标，同时 P95 延迟约为 R1 的 2.6 倍。
- 现有 R4 结果来自英文 `ms-marco` 模型，仅作为历史基线；新配置已切换为多语模型并默认关闭，需回填稀疏向量后统一重跑，不能把旧 R4 数字视为新模型结果。
- 该结果不授权删除重排模块；更合理的下一步是扩大标注规模、加入噪声标签复核，并调整重排候选生成。
