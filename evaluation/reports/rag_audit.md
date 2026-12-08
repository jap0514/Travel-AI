# v0 RAG 数据审计

- 生成时间：`2026-12-08T22:17:46+08:00`
- 配置的 Qdrant 服务：`available`
- 20 条样例关键词覆盖：`10/20`

## Qdrant 在线集合

Qdrant 在线，在线集合快照已成功读取。

| 集合 | 类型 | 文档数 | 抽样数 | 重复数 | 重复率 |
|---|---|---:|---:|---:|---:|
| attractions | attraction | 55 | 55 | 0 | 0.0% |
| classic_routes | route | 9 | 9 | 0 | 0.0% |
| user_plans | user_plan | 7 | 7 | 0 | 0.0% |

## 线上字段完整率

| 集合 | 字段 | 完整率 |
|---|---|---:|
| attractions | document_id | 100.0% |
| attractions | document_type | 100.0% |
| attractions | city | 100.0% |
| attractions | name | 100.0% |
| attractions | category | 100.0% |
| attractions | opening_hours | 100.0% |
| attractions | ticket_price | 100.0% |
| attractions | address | 27.27% |
| attractions | source | 100.0% |
| attractions | updated_at | 100.0% |
| classic_routes | document_id | 100.0% |
| classic_routes | document_type | 100.0% |
| classic_routes | destination | 100.0% |
| classic_routes | days | 100.0% |
| classic_routes | theme | 100.0% |
| classic_routes | source | 100.0% |
| classic_routes | updated_at | 100.0% |
| user_plans | document_id | 100.0% |
| user_plans | document_type | 100.0% |
| user_plans | destination | 100.0% |
| user_plans | days | 100.0% |
| user_plans | preferences | 100.0% |
| user_plans | source | 100.0% |
| user_plans | updated_at | 100.0% |

## 本地知识源

| 文件 | 记录数 | 类型分布 | 重复数 | 重复率 |
|---|---:|---|---:|---:|
| attractions_chunks.json | 155 | `{"attraction_chunk": 155}` | 1 | 0.65% |
| travel_knowledge.json | 5 | `{"classic_route": 2, "attraction": 2, "user_plan": 1}` | 0 | 0.0% |
| travel_knowledge2.json | 53 | `{"attraction": 40, "route": 8, "user_plan": 5}` | 0 | 0.0% |

## 字段完整率

| 文件 | 记录类型 | 字段 | 完整率 |
|---|---|---|---:|
| attractions_chunks.json | attraction_chunk | city | 100.0% |
| attractions_chunks.json | attraction_chunk | title | 100.0% |
| attractions_chunks.json | attraction_chunk | content | 100.0% |
| attractions_chunks.json | attraction_chunk | source_url | 100.0% |
| attractions_chunks.json | attraction_chunk | opening_hours | 0.0% |
| attractions_chunks.json | attraction_chunk | ticket_price | 0.0% |
| attractions_chunks.json | attraction_chunk | updated_at | 0.0% |
| travel_knowledge.json | classic_route | document_id | 0.0% |
| travel_knowledge.json | classic_route | document_type | 0.0% |
| travel_knowledge.json | classic_route | destination | 100.0% |
| travel_knowledge.json | classic_route | days | 100.0% |
| travel_knowledge.json | classic_route | theme | 0.0% |
| travel_knowledge.json | classic_route | source | 0.0% |
| travel_knowledge.json | classic_route | updated_at | 0.0% |
| travel_knowledge.json | attraction | document_id | 0.0% |
| travel_knowledge.json | attraction | document_type | 0.0% |
| travel_knowledge.json | attraction | city | 100.0% |
| travel_knowledge.json | attraction | name | 100.0% |
| travel_knowledge.json | attraction | category | 0.0% |
| travel_knowledge.json | attraction | opening_hours | 0.0% |
| travel_knowledge.json | attraction | ticket_price | 0.0% |
| travel_knowledge.json | attraction | address | 0.0% |
| travel_knowledge.json | attraction | source | 0.0% |
| travel_knowledge.json | attraction | updated_at | 0.0% |
| travel_knowledge.json | user_plan | document_id | 0.0% |
| travel_knowledge.json | user_plan | document_type | 0.0% |
| travel_knowledge.json | user_plan | destination | 100.0% |
| travel_knowledge.json | user_plan | days | 0.0% |
| travel_knowledge.json | user_plan | preferences | 100.0% |
| travel_knowledge.json | user_plan | source | 100.0% |
| travel_knowledge.json | user_plan | updated_at | 0.0% |
| travel_knowledge2.json | attraction | document_id | 0.0% |
| travel_knowledge2.json | attraction | document_type | 0.0% |
| travel_knowledge2.json | attraction | city | 100.0% |
| travel_knowledge2.json | attraction | name | 100.0% |
| travel_knowledge2.json | attraction | category | 100.0% |
| travel_knowledge2.json | attraction | opening_hours | 100.0% |
| travel_knowledge2.json | attraction | ticket_price | 100.0% |
| travel_knowledge2.json | attraction | address | 0.0% |
| travel_knowledge2.json | attraction | source | 0.0% |
| travel_knowledge2.json | attraction | updated_at | 0.0% |
| travel_knowledge2.json | route | document_id | 0.0% |
| travel_knowledge2.json | route | document_type | 0.0% |
| travel_knowledge2.json | route | destination | 100.0% |
| travel_knowledge2.json | route | days | 100.0% |
| travel_knowledge2.json | route | theme | 0.0% |
| travel_knowledge2.json | route | source | 0.0% |
| travel_knowledge2.json | route | updated_at | 0.0% |
| travel_knowledge2.json | user_plan | document_id | 0.0% |
| travel_knowledge2.json | user_plan | document_type | 0.0% |
| travel_knowledge2.json | user_plan | destination | 100.0% |
| travel_knowledge2.json | user_plan | days | 100.0% |
| travel_knowledge2.json | user_plan | preferences | 0.0% |
| travel_knowledge2.json | user_plan | source | 100.0% |
| travel_knowledge2.json | user_plan | updated_at | 0.0% |

## 20 条样例查询覆盖

该检查只验证 `Qdrant payload` 中的城市和关键词覆盖，不等同于向量检索 Recall。

| 查询 ID | 城市 | 期望集合 | 城市记录 | 关键词命中 | 状态 |
|---|---|---|---:|---:|---|
| rag-sample-001 | 北京 | attractions | 5 | 1 | covered |
| rag-sample-002 | 广州 | attractions | 17 | 3 | covered |
| rag-sample-003 | 上海 | classic_routes | 6 | 3 | covered |
| rag-sample-004 | 成都 | attractions | 6 | 2 | covered |
| rag-sample-005 | 杭州 | classic_routes | 4 | 3 | covered |
| rag-sample-006 | 西安 | attractions | 6 | 3 | covered |
| rag-sample-007 | 厦门 | attractions | 3 | 2 | covered |
| rag-sample-008 | 重庆 | classic_routes | 0 | 0 | missing |
| rag-sample-009 | 南京 | classic_routes | 2 | 0 | city_only |
| rag-sample-010 | 苏州 | classic_routes | 3 | 2 | covered |
| rag-sample-011 | 张家界 | attractions | 1 | 0 | city_only |
| rag-sample-012 | 桂林 | attractions | 1 | 1 | covered |
| rag-sample-013 | 青岛 | user_plans | 0 | 0 | missing |
| rag-sample-014 | 长沙 | user_plans | 2 | 0 | city_only |
| rag-sample-015 | 武汉 | classic_routes | 0 | 0 | missing |
| rag-sample-016 | 三亚 | user_plans | 3 | 0 | city_only |
| rag-sample-017 | 丽江 | attractions | 3 | 2 | covered |
| rag-sample-018 | 哈尔滨 | attractions | 0 | 0 | missing |
| rag-sample-019 | 香港 | classic_routes | 0 | 0 | missing |
| rag-sample-020 | 澳门 | attractions | 0 | 0 | missing |

## 首轮结论

- 低于 80% 完整率的核心字段组合：`34` 个。
- `attractions_chunks.json` 主要保存百科文本和来源 URL，缺少开放时间、票价、地址和更新时间。
- `travel_knowledge*.json` 字段更丰富，但样本规模小，不能代替实际 Qdrant 集合审计。
- 静态关键词覆盖只用于发现明显缺口，正式判断需要标注文档 ID 后运行 Recall@K。

## 第 2 周前置修复

1. 恢复 Qdrant 后统计 `attractions`、`classic_routes`、`user_plans` 的线上真实数据。
2. 为景点补齐 `opening_hours`、`ticket_price`、`address`、`source`、`updated_at`。
3. 为路线和用户计划补齐城市、天数、主题/偏好、来源和更新时间。
4. 统一文档 ID 和去重键，保证评测标签能稳定引用文档。
