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
