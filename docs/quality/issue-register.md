# 问题台账

最后更新：2026-12-07，Asia/Shanghai

| ID | 严重级别 | 状态 | 问题 | 解决方案 |
|---|---|---|---|---|
| ISS-001 | P0 | resolved | 酒店工具重名且参数被包装为 `kwargs`，导致 8/30 基线失败 | 移除模拟 `search_hotels`；真实 Skill 绑定 `HotelSearchInput`；合并工具时 Skill 覆盖同名 MCP 工具；增加回归测试 |
| ISS-002 | P0 | resolved | `PythonServiceCallerImpl` 异常路径未释放 Sentinel Entry | 将 `entry.exit()` 移入 `finally`，补充构建与异常路径验证 |
| ISS-003 | P0 | resolved | Researcher 使用同步 `requests.get`，阻塞事件循环 | 改为 `httpx.AsyncClient`，保留超时、HTTP 状态和网络异常分类 |
| ISS-004 | P0 | resolved | 全局 `Semaphore(1)` 串行化所有会话 | 改为按 `session_id` 创建并发上限为 4 的会话级信号量 |
| ISS-005 | P0 | resolved | `chat_message.content` 为 `TEXT`，长 AI 回复有落库失败风险 | 迁移为 `LONGTEXT`；应用层增加 `CHAT_CONTENT_MAX_LENGTH=1000000` 截断和告警日志 |
| ISS-006 | P1 | in_progress | 完整规划快路径 P95 68.0 秒，仍高于 60 秒目标 | 继续优化 Researcher/Planner 长尾，并评估更快模型分级 |
| ISS-007 | P1 | open | Qdrant 多数字段来源、更新时间和部分业务字段缺失 | 第 3 周统一 schema、补齐元数据并重跑质量报告 |
| ISS-008 | P1 | accepted | 登录、下单、历史记录无法自动验收 | 需要有效微信 code、JWT 和房型测试数据；保留为人工验收项 |
| ISS-009 | P2 | in_progress | Python 服务模块导入到端口就绪耗时较长 | 已增加 `/health` 和 `/health/ready`；后续补启动阶段计时并拆分 MCP/Langfuse 初始化 |
| ISS-010 | P0 | resolved | `hotel_search` 成功拿到响应后日志引用未定义变量 `hotel` | 统一变量为 `hotels`；抽取纯响应解析函数并增加成功/错误响应测试 |
| ISS-011 | P2 | resolved | runner 接收相对输出路径时 manifest 路径计算失败 | 在计算 `relative_to` 前统一调用 `resolve()`，并完成已有结果 manifest 补写 |
| ISS-012 | P0 | resolved | v1 基线把酒店选择中断误判为规划成功 | 增加评测专用 `skip_hotel_interaction`；plan 组必须返回 `response_type=plan` 才计为成功 |
| ISS-013 | P0 | resolved | Planner 仍无参数调用 `get_mcp_semaphore()` | 改为传入 `state.session_id`，并增加全项目调用点静态检查/真实规划回归 |
| ISS-014 | P1 | in_progress | 完整规划总体 P95 123.2 秒，修正路径拉高长尾 | 快路径已完成，继续优化 Refiner/ParsePlan 或采用更快修正模型 |
| ISS-015 | P0 | resolved | 结构化 Planner 首次调用缺少 "json" 字样，被供应商拒绝 | 在提示词中显式要求 JSON；runner 优先保留真实 API 错误 |
| ISS-016 | P0 | resolved | 结构化 Planner 因 `theme` 缺失和 `notes` 数组类型导致校验失败 | 放宽常见模型输出差异；保留 Markdown 回退；限制输出长度 |
| ISS-017 | P1 | resolved | 30 条基线运行中上游模型连接中断，26 条被标记 blocked | 保留中断数据；runner 增加重试与指数退避，重跑后 30/30 成功 |
| ISS-018 | P1 | open | attractions 地址字段完整率仍为 27.27% | 第 5 周从可靠来源补齐或标注人工核验，不用占位文本伪造 |
| ISS-019 | P1 | accepted | CrossEncoder 重排未优于纯稠密，P95 延迟约为 R1 的 2.6 倍 | 保留实验开关，但当前不作为默认检索路径；后续调整候选和训练语料再评估 |
| ISS-020 | P1 | open | 当前 100 条标签由线上 payload 确定性生成，缺少独立人工复核 | 第 5 周人工抽检并记录标签一致性 |
| ISS-021 | P2 | open | Qdrant 客户端 1.18 与线上服务 1.13.2 版本跨度较大 | 正式实验前统一客户端与服务端版本并重跑关键审计 |

完整优化过程和配置见
[`evaluation/reports/planning_performance_optimization.md`](../../evaluation/reports/planning_performance_optimization.md)。
完整 30 条结果见
[`evaluation/reports/baseline_v2_report.md`](../../evaluation/reports/baseline_v2_report.md)。

## ISS-017 上游模型批量中断

**证据**

- `evaluation/results/baseline_v2_interrupted.csv`
- 30 条中 4 条成功、26 条 blocked。
- 错误为 `Connection error`，发生在 DeepSeek API 调用层。

**解决方案**

- 中断数据单独归档，不覆盖正式 `baseline_v2.csv`。
- Runner 增加 `--retries`，默认重试 2 次并指数退避。
- 重试耗尽后仍明确记录为 blocked，不伪造成功。

**验收标准**

- 重试日志包含 query id、retry 次数和等待时间。
- 上游恢复后完整 30 条基线缺失率低于 1%。

**验证结果**

- 正式重跑 30/30 成功，缺失率为 0。
- 运行中捕获 1 次连接异常并通过第一次重试恢复。

## ISS-018 景点地址缺失

**证据**

- `evaluation/reports/rag_quality.md`
- `attractions.address` 完整率为 27.27%。

**解决方案**

- 保持 `address_status=missing`，不写入虚假地址。
- 后续从可靠结构化来源补齐地址并记录来源和更新时间。

## ISS-019 重排收益为负

**证据**

- `evaluation/results/rag_r1_r4.csv`
- R1 纯稠密：nDCG@10 0.927，P95 104.7 ms。
- R4 重排：nDCG@10 0.859，P95 274.5 ms。

**决策**

- 当前生产默认继续优先使用稠密或 RRF。
- 保留 CrossEncoder 实验模式，不删除实现。
- 后续先复核标签和候选集，再判断是否需要领域重排模型。

## ISS-020 标签独立性

**证据**

- `evaluation/datasets/rag_queries.jsonl`
- `evaluation/datasets/rag_labels.jsonl`

**风险**

- 查询和标签均从同一线上 payload 生成，可能高估与文档措辞相近的方法。

**解决方案**

- 第 5 周人工抽检每类至少 10 条。
- 记录修改前标签、修改理由和一致性结果。

## ISS-021 Qdrant 版本不匹配

**证据**

- metadata 写入和 R1-R4 运行时出现客户端兼容性警告。
- 客户端版本 `1.18.0`，服务端版本 `1.13.2`。

**影响**

- 当前查询与写入成功，但跨版本行为差异可能影响长期实验可复现性。

**解决方案**

- 将 Python `qdrant-client` 固定到与服务端兼容的 1.13 系列。
- 升级服务端后，重新运行 metadata 校验和 R1-R4 基线。

## ISS-001 酒店工具契约错误

**证据**

- `evaluation/results/baseline_v1.csv`
- 8 条失败，错误均为
  `search_hotels() got an unexpected keyword argument 'kwargs'`
- 模拟工具 `app/tools/mcp_tools.py` 与真实 Skill 同时提供酒店搜索能力。

**根因**

1. 模拟 MCP 工具名为 `search_hotels`，真实 Skill 注册名为 `hotel_search`。
2. `StructuredTool.from_function` 未显式提供参数模型时，可能依据占位 `func` 将参数
   推断成单个 `kwargs` 字段。
3. 模型选择模拟工具后，把嵌套 `kwargs` 传入原函数，触发 Python 参数错误。

**解决方案**

- 删除模拟酒店工具，酒店查询只保留真实异步 Skill。
- Skill 注册支持显式 `args_schema`，酒店工具使用 `HotelSearchInput`。
- Skill 工具优先覆盖同名 MCP 工具，避免重复函数名。
- `SkillRegistry.call` 兼容并展平旧式嵌套 `kwargs`。
- 增加显式 schema、嵌套 kwargs、同名覆盖三组测试。

**验收标准**

- 20 个 Python 单元测试全部通过。
- 新基线中不再出现 `unexpected keyword argument 'kwargs'`。
- 至少一条酒店相关规划请求成功调用 `hotel_search`。

**验证结果**

- `issue_iss001_probe.csv` 中 `plan-005` 成功，耗时 31.70 秒。
- `concurrency_probe_v2.csv` 已成功调用 `hotel_search`。

## ISS-002 Sentinel Entry 泄漏

**证据**

- 代码审查：`entry.exit()` 只在正常返回时执行。

**影响**

- 业务异常或下游异常会留下未释放 Entry，长期运行可能污染 Sentinel 统计和并发槽位。

**解决方案**

- 将 Entry 声明在 `try` 外。
- 无论成功、业务异常或未知异常，都在 `finally` 中释放。

**验收标准**

- Java 全模块编译通过。
- 代码审查确认只有一个 `entry.exit()`，位于 `finally`。
- 后续补充异常路径单元测试。

**验证结果**

- `mvn -pl travel-all-in-one -am test` 通过。

## ISS-003 Researcher 同步 HTTP

**证据**

- `_query_empty_rooms()` 使用 `requests.get(timeout=10)`。
- Researcher P95 为 47.84 秒，是基线的第一瓶颈。

**解决方案**

- 改为 `async def` 和 `httpx.AsyncClient`。
- 分别处理 `TimeoutException`、`HTTPStatusError` 和其他 `HTTPError`。
- 在节点内使用 `await _query_empty_rooms(...)`。

**验收标准**

- Python 语法和单元测试通过。
- 真实规划请求仍能查询酒店。
- 基线 v2 记录 Researcher P50/P95 变化。

**验证结果**

- `test_query_empty_rooms_uses_async_client` 通过。
- `issue_iss013_probe.csv` 的完整规划流程成功。

## ISS-004 全局单并发

**证据**

- `app/agents/base.py` 使用全局 `asyncio.Semaphore(1)`。

**解决方案**

- 按 `session_id` 维护信号量字典。
- 并发上限由 `MCP_SESSION_CONCURRENCY` 配置，默认 4。
- 同一会话仍有限流，不同会话不再互相排队。

**验收标准**

- 单元测试验证同会话复用、不同会话隔离。
- 并发请求实验记录排队时间和错误率。

## ISS-005 长回复落库

**证据**

- 线上字段原为 `text`。
- 基线平均 Token 为 11,047，长计划可能超过 65,535 字节。

**解决方案**

- 新增迁移 `V20261206__chat_message_content_longtext.sql`。
- 已在当前 MySQL 执行并验证字段为 `longtext`。
- Java 保存前按 `CHAT_CONTENT_MAX_LENGTH` 截断并记录原始长度、上限和会话 ID。
- MyBatis 映射类型改为 `LONGVARCHAR`。

**验收标准**

- 数据库字段验证为 `longtext`。
- Java 构建通过。
- 新增一个超过上限的测试样例，确认截断且日志包含长度信息。

## ISS-006 完整规划链路延迟

**当前状态**

已处理 Researcher 同步 HTTP 和全局串行两个结构性原因。酒店交互阶段 Researcher
仍是最慢节点；进入完整规划后，Refiner、FinalOptimizer 和 Planner 的耗时更高。

**证据**

- 交互阶段：`baseline_v1.csv` 中 Researcher P50 约 31.8 秒。
- 完整规划：`issue_iss013_probe.csv` 中 Refiner 65.9 秒、FinalOptimizer 47.0 秒、
  Planner 46.4 秒、Researcher 26.5 秒。

**后续方案**

- 把 Researcher LLM、MCP 工具和 Java 酒店查询分别计时。
- 并行预取天气、景点和酒店数据。
- 缩小工具返回内容，避免把大对象重新送入 LLM。
- 冻结长上下文快照，避免下游节点重复携带全部中间对话。
- 限制 Critic/Refiner 轮次，并采用结构化增量输出。

## ISS-007 RAG 元数据缺失

**证据**

- `evaluation/reports/rag_audit.md`
- `attractions.source` 和 `updated_at` 为 0%。
- `classic_routes.theme`、`source`、`updated_at` 为 0%。

**解决方案**

- 第 3 周定义统一 schema 和稳定文档 ID。
- 用 `scripts/enrich_metadata.py` 补齐字段并输出缺失统计。

## ISS-008 人工验收缺口

**原因**

- 微信登录需要一次性有效 code。
- 下单和历史记录需要登录 token、用户和房型数据。

**解决方案**

- 保留为人工验收项。
- 后续增加测试账号、测试 token 生成规范和隔离测试数据。

## ISS-010 酒店响应映射命名错误

**证据**

- `evaluation/results/concurrency_probe_v1.csv`
- 5 路并发中 2 次失败，错误为 `name 'hotel' is not defined`。
- 堆栈定位到 `hotel_search.py` 的日志语句。

**根因**

- 列表变量已命名为 `hotels`，日志仍使用旧的 `hotel`。
- 成功路径缺少纯函数级回归测试，静态检查也没有覆盖该分支。

**解决方案**

- 将响应映射抽为 `parse_hotel_search_response()`。
- 统一使用 `hotels` 变量。
- 增加成功响应和错误响应单元测试。

**验收标准**

- Python 测试全部通过。
- 重跑并发探针不再出现该错误。

## ISS-011 评测 manifest 相对路径错误

**证据**

- `concurrency_probe_v2.csv` 已完成 5/5 成功，但 runner 在写 manifest 时退出。
- `ValueError: 'evaluation\\results\\...csv' is not in the subpath of ...`

**解决方案**

- 在 `run_logger.py` 中先把项目根目录、数据集和输出文件统一转换为绝对路径。
- 再计算相对于项目根目录的路径。
- 对已有结果单独补写 manifest，避免为了元数据重复调用模型。

**验收标准**

- 相对路径和绝对路径输出都能生成 manifest。
- 新 runner 运行退出码为 0。

## ISS-012 基线成功判定语义错误

**证据**

- `baseline_v1.csv` 和 `concurrency_probe_v2.csv` 的成功行全部为 `response_type=qa`。
- 请求实际停在 `waiting_user_hotel`，没有执行 Planner、Critic 和 ParsePlan。

**根因**

- Runner 只检查 HTTP 和 `success` 字段，没有校验查询组与响应类型。
- 规划请求触发酒店选择中断，API 将中断消息包装成普通成功响应。

**解决方案**

- `ChatRequest` 增加 `skip_hotel_interaction`，仅用于评测和自动化场景。
- Researcher 在该模式下保留酒店结果但跳过交互中断，继续后续规划节点。
- `plan` 组只有返回 `response_type=plan` 才计为成功。
- 旧 `baseline_v1.csv` 保留为“酒店交互基线”，并重新生成真实规划基线。

**验收标准**

- 至少一条规划请求返回 `response_type=plan`。
- 新基线中 `plan` 组不再出现全部 `qa` 响应。

**验证结果**

- `issue_iss013_probe.csv` 返回 `response_type=plan`。
- 耗时 223.63 秒、129,153 Token，证明已进入完整规划链路。

## ISS-013 Planner 会话信号量调用不兼容

**证据**

- `issue_iss012_probe.csv` 在 45.82 秒后失败。
- 堆栈定位到 `planner.py`：
  `TypeError: get_mcp_semaphore() missing 1 required positional argument: 'session_id'`。

**根因**

- 全局信号量改为会话信号量后，只更新了 Researcher 调用点，遗漏 Planner。
- 之前基线停在酒店交互，Planner 从未执行，因此该问题没有暴露。

**解决方案**

- Planner 调用改为 `get_mcp_semaphore(state.get("session_id", 0))`。
- 用项目级 `rg` 检查确认所有调用均传入会话 ID。
- 通过真实 `response_type=plan` 回归验证 Planner 路径。

**验收标准**

- `rg "get_mcp_semaphore\\(\\)"` 无结果。
- `plan-001` 返回 `response_type=plan`。

**验证结果**

- 零参数调用静态检查通过。
- `plan-001` 完整规划成功。

## ISS-014 完整规划延迟与 Token 成本过高

**证据**

- `issue_iss013_probe.csv`
- 单次真实规划：223,632 ms、129,153 Token。
- 节点耗时：Refiner 65.9 秒、FinalOptimizer 47.0 秒、Planner 46.4 秒、
  Researcher 26.5 秒、ParsePlan 20.7 秒。

**影响**

- 当前 P95 远超 60 秒规划门槛，Token 成本也不适合 30 次重复实验。
- 旧基线因酒店中断只执行了前半流程，掩盖了完整规划成本。

**解决方案**

- 已增加 `token_usage_by_node`，将 Token 归因到具体 Agent。
- 后续归档多轮原始上下文，避免 Refiner 和 FinalOptimizer 重复发送超长内容。
- Planner 改为结构化单次生成，Critic/Refiner 设最大轮次和增量上下文。
- 在优化完成前，不直接跑 30 次重复全量规划，避免无效成本。

**验证进展**

- `token_attribution_probe.csv` 已验证节点级 Token：
  `Intent_Recognition=204`、`general_QA=2472`，总计 2676。
- 完整规划 smoke 已确认 `response_type=plan`，但尚未降到可接受成本。

**最终结果**

- 最新三例完整规划：3/3 成功。
- P50：47,428.57 ms。
- P95：56,050.73 ms。
- 平均 Token：15,930。
- 相比原始单例：P95 下降 74.9%，Token 下降 87.7%。
- 证据：`optimized_plan_smoke_final.csv`。

## ISS-015 JSON mode 提示词兼容错误

**证据**

- `optimized_plan_smoke_v5.csv`
- API 400：`Prompt must contain the word 'json' ...`

**解决方案**

- Planner 提示词显式加入“只输出 JSON 对象”。
- Runner 在 `success=false` 时保留上游真实错误，不再用响应类型错误覆盖。
- 增加 API 错误透传测试。

**验收标准**

- Python 测试通过。
- 结构化 Planner 不再触发该 400。

**验证结果**

- 后续结构化 Planner 均正常调用。

## ISS-016 结构化 Planner 截断

**证据**

- `optimized_plan_smoke_v7.csv`
- 上海 2 日行程首次返回 `Failed to parse PlannerOutput`，日志显示 3 个校验错误。
- 模型输出把 `notes` 生成为数组，并省略了每天的可选 `theme`。

**解决方案**

- `theme` 提供“自由安排”默认值。
- `notes` 同时接受字符串和字符串数组，并规范化为字符串。
- 继续限制每天活动数、描述长度和整体 JSON 大小。
- 捕获结构化解析失败，回退为紧凑 Markdown。
- 回退结果不携带 `parsed_plan`，由现有 ParsePlan 节点结构化。

**验收标准**

- 上海 2 日查询可成功返回。
- fallback 发生时 `response_type=plan`。
- 日志包含结构化失败原因和回退记录。

**验证结果**

- schema 兼容后上海查询直接结构化成功。
- Markdown fallback 仍作为异常兜底保留。
