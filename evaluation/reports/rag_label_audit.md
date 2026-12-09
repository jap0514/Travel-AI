# RAG 标签独立复核

- 总标签数：120
- 本轮复核包查询数：40
- 本轮复核包文档标签数：50
- 机器一致性检查失败：0
- 已完成人工确认：0

## 抽样分布

| 查询类型 | 查询数 | 标签行数 |
|---|---:|---:|
| attribute | 10 | 10 |
| entity | 10 | 10 |
| multi_hop | 10 | 20 |
| semantic | 10 | 10 |

## 判定规则

- `machine_check=pass` 只表示字段结构、集合归属和文档 ID 前缀一致。
- `review_status` 必须由独立复核人填写 `pass`、`reject` 或 `uncertain`。
- 当前脚本不会自动填写复核人结论，也不会把机器检查冒充人工验收。

复核文件：`evaluation/datasets/rag_label_review.csv`
