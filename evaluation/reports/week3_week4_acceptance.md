# 第 3、4 周验收

- 验收日期：2026-12-08，Asia/Shanghai
- 范围：RAG 数据质量补强、100 条标注集、R1-R4 检索基线

## 第 3 周交付

- [x] 统一文档 schema：`evaluation/schemas/document_schema.json`
- [x] 可重复元数据脚本：`Travel_python/travel_ai_python/scripts/enrich_metadata.py`
- [x] 71 条线上文档通过 schema 校验
- [x] 三个 Qdrant 集合完成 payload 增强
- [x] 质量报告：`evaluation/reports/rag_quality.md`

字段结果：

- 文档 ID、类型、城市、来源、更新时间：100%
- 景点类别、开放时间、票价：100%
- 路线天数、主题、来源：100%
- 用户计划天数、偏好、来源：100%
- 景点地址：27.27%，未达标且未伪造

## 第 4 周交付

- [x] 100 条查询：`evaluation/datasets/rag_queries.jsonl`
- [x] 100 条精确 point ID 标签：`evaluation/datasets/rag_labels.jsonl`
- [x] 数据集校验器：`evaluation/validate_rag_dataset.py`
- [x] Recall@1/3/5/10、MRR@10、nDCG@10：`evaluation/rag_metrics.py`
- [x] R1-R4 执行器：`evaluation/run_rag_eval.py`
- [x] 分类型和失败案例分析：`evaluation/reports/rag_r1_r4_report.md`

## 实验结果

| 组 | 模式 | Recall@5 | MRR@10 | nDCG@10 | P95 |
|---|---|---:|---:|---:|---:|
| R1 | dense | 0.985 | 0.913 | 0.927 | 104.7 ms |
| R2 | bm25 | 0.890 | 0.699 | 0.748 | 105.8 ms |
| R3 | rrf | 0.985 | 0.869 | 0.894 | 106.1 ms |
| R4 | rerank | 0.960 | 0.827 | 0.859 | 274.5 ms |

## 结论

- 当前数据上 R1 纯稠密整体最佳。
- BM25 在多跳查询上 Recall@5 只有 0.600，是主要短板。
- RRF 能缩小 BM25 差距，但没有超过纯稠密。
- CrossEncoder 未提升排序质量，且延迟明显增加，因此暂不作为默认路径。

## 未完成与风险

- 景点地址完整率仍低于 80%，需要可靠数据源。
- 当前标签由 payload 确定性生成，尚缺独立人工复核。
- 线上集合仅 71 条，标签和检索结论的外推范围有限。
- 155 条本地 `attractions_chunks` 尚未合并到线上 `attractions` 集合。

## 问题处置复核（2026-12-08）

| 问题 | 状态 | 已采取措施 | 仍需执行 |
|---|---|---|---|
| 地址完整率 27.27% | in_progress | 新增显式地址提取和高德 POI 校验工具，保留来源、时间、置信度 | Qdrant/VPN 恢复后 dry-run、抽样核验、`--apply`、重跑审计 |
| R2 多跳 Recall@5 0.600 | in_progress | 确认广州 8 条零召回均因动态文档缺少 `text` 稀疏向量；修复写入路径并增加回填脚本 | 在线运行 `rebuild_sparse_vectors.py --apply` 后重跑 R2-R4 |
| R4 重排负收益 | in_progress | 生产默认关闭重排；多语模型替代英文 MS MARCO | 安装锁定依赖、下载多语模型、重跑 R1-R4 |
| 标签缺少独立人工复核 | in_progress | 生成每类 10 条查询、共 50 条文档标签的复核包 | 独立复核人填写 `review_status` 和理由 |
| Qdrant 1.18/1.13.2 不匹配 | in_progress | `requirements.txt` 锁定 `qdrant-client==1.13.2` | 在可联网环境重建依赖并重跑审计 |
| 高德 Key 硬编码 | resolved in code | 删除源码 Key，改由 `GAODE_MAP_API_KEY` 注入 | 在控制台轮换历史泄露 Key |
| 缺标准差/失败案例不足 | resolved | 汇总增加 `mean ± std`，每组固定 5 条失败案例 | 无 |

### R2 多跳根因更正

旧报告把 R2 多跳短板归因为语义改写覆盖不足，该结论不完整。第一轮 20 条多跳查询中
共有 8 条零召回，全部是广州 UUID 文档；这些点可在 R1 稠密检索中命中。代码审计确认
MCP `add_knowledge` 动态写入时只保存稠密向量，没有生成 `text` 稀疏向量，导致
BM25 路径跳过这些文档。

因此 `0.600` 包含索引不一致造成的系统性缺失，不能直接解释为 BM25 算法上限。回填后
必须重新计算 R2，再判断分词、候选和融合策略的真实短板。

### 当前验收结论

- 第 3 周 schema 和元数据主体已完成，但地址字段尚未达到 80%，第 3 周不能最终关闭。
- 第 4 周数据集、指标、四组实验和失败案例主体已完成；R2 索引缺陷、R4 模型错配和
  人工标签复核使结论仍标记为 provisional。
- 在 Qdrant 恢复并完成回填、依赖锁定、多语模型重跑之前，不更新论文中的最终 RAG
  指标。
