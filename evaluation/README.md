# Evaluation

本目录用于保存可复现的系统审计、实验数据、运行日志和报告。第一周只建立最小可复用
基线，不提前实现后续 RAG 或重规划实验框架。

## 目录

```text
evaluation/
├── audit_rag.py                 # Qdrant 与本地知识源审计
├── audit_system.py              # 服务健康检查和审计报告
├── datasets/
│   ├── queries_v1.jsonl         # 30 条 v0 基线查询
│   ├── rag_sample_queries_v1.jsonl
│   └── rag_label_review.csv     # 独立人工复核包
├── metrics.py                   # P50/P95、分组汇总
├── prepare_rag_label_review.py  # 标签机器审计与人工复核包
├── analyze_rag_results.py       # mean/std、分类型和失败案例
├── reports/
└── results/
```

## 查询集

`queries_v1.jsonl` 固定包含：

- `plan` 10 条：单城市、2 到 3 天、不同预算和节奏。
- `qa` 10 条：旅游事实、交通、季节、路线和预算问题。
- `edge` 10 条：歧义、不可行预算、天气、老人儿童、饮食限制等边界。

每条记录包含：

- `id`、`group`、`query`
- `start_date`、`days`
- `expected`：期望目的地、天数、约束或回答要点。
- `scoring`：后续人工或 judge 使用的评分说明。

## 命令

```powershell
cd D:\毕业设计\Travel_python\travel_ai_python

# 校验数据集
python ..\..\evaluation\runner.py --dataset ..\..\evaluation\datasets\queries_v1.jsonl --validate-only

# 服务健康审计
python ..\..\evaluation\audit_system.py

# RAG 数据审计
python ..\..\evaluation\audit_rag.py

# RAG 元数据增强
python .\scripts\enrich_metadata.py
python .\scripts\enrich_metadata.py --apply

# 生成并校验 100 条 RAG 查询与标签
python ..\..\evaluation\build_rag_dataset.py
python ..\..\evaluation\validate_rag_dataset.py
python ..\..\evaluation\prepare_rag_label_review.py

# 回填历史文档缺失的 BM25 稀疏向量
python .\scripts\rebuild_sparse_vectors.py
python .\scripts\rebuild_sparse_vectors.py --apply

# 地址回填默认只做 dry-run，不调用模型猜测
python .\scripts\backfill_attraction_addresses.py
python .\scripts\backfill_attraction_addresses.py --apply

# 运行 R1-R4，各重复 3 次
python ..\..\evaluation\run_rag_eval.py --repeats 3

# 生成分类型和失败案例分析
python ..\..\evaluation\analyze_rag_results.py

# 第一周规划基线与 3 次重复
python ..\..\evaluation\runner.py --group plan --repeat 3

# 默认对连接类 blocked 结果重试 2 次，并使用指数退避
python ..\..\evaluation\runner.py --group plan --repeat 3 --retries 2

# 并发探针：5 条规划查询并发执行
python ..\..\evaluation\runner.py --group plan --limit 5 --concurrency 5

# 汇总基线
python ..\..\evaluation\metrics.py ..\..\evaluation\results\baseline_v1.csv

# 比较修复前后
python ..\..\evaluation\compare_baselines.py `
  --before ..\..\evaluation\results\baseline_v1.csv `
  --after ..\..\evaluation\results\baseline_v2.csv
```

所有运行结果应记录日期、服务版本、模型和依赖状态。环境阻塞不能被当作模型失败，
但必须进入审计报告。

`run_rag_eval.py` 默认要求 `qdrant-client==1.13.2`，且参与集合中的文档都必须具有
`text` 稀疏向量。存在缺失时先运行回填脚本；只有显式传入诊断开关才允许带缺陷继续。
