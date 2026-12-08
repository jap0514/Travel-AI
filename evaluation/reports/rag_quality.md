# RAG 数据质量报告

- 日期：2026-12-08，Asia/Shanghai
- Schema：`evaluation/schemas/document_schema.json`
- 增强结果：`evaluation/results/rag_metadata_enrichment.json`
- 在线审计：`evaluation/reports/rag_audit.md`

## 集合规模

| 集合 | 文档数 | 重复率 |
|---|---:|---:|
| attractions | 55 | 0% |
| classic_routes | 9 | 0% |
| user_plans | 7 | 0% |

## 字段完整率

| 集合 | 核心字段结果 |
|---|---|
| attractions | document_id、document_type、city、name、category、opening_hours、ticket_price、source、updated_at 均为 100% |
| classic_routes | document_id、document_type、destination、days、theme、source、updated_at 均为 100% |
| user_plans | document_id、document_type、destination、days、preferences、source、updated_at 均为 100% |

`attractions.address` 仍只有 27.27%。本轮没有用虚假地址填充，因此该字段未达到 80%
完整率。地址缺口需要在第 5 周通过可靠来源补齐或明确标记为人工核验项。

## 数据规范

- 每条文档具有稳定 `document_id`，格式为 `collection:source_id`。
- 所有文档统一 `document_type`、`city`、`destination`、`source` 和 `updated_at`。
- 路线补齐 `theme`，用户计划补齐 `preferences`。
- 元数据版本统一为 `1.0`，语言统一为 `zh-CN`。

## 查询集

- `evaluation/datasets/rag_queries.jsonl`：100 条。
- `evaluation/datasets/rag_labels.jsonl`：100 条，引用精确 point ID。
- 实体 20、属性 30、语义 30、多跳 20。

## 数据风险

- 现有线上集合总量只有 71 条，覆盖城市和类别有限。
- 多跳查询的部分文档对由同城文档自动组合，仍需人工抽检语义合理性。
- 地址字段缺失限制真实地理约束能力。
- 当前标签由现有 payload 确定性生成，不等同于独立人工标注金标准。
