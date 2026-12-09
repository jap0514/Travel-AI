# D:\毕业设计 Agent Guide

## Purpose

This directory is the personal graduation-project workspace for an AI travel-planning
system. It also contains research notes, task-book materials, theses drafts, older
course projects, test data, and reference documentation.

The main graduation project is an end-to-end intelligent travel-planning platform:

- Java business backend: `Travel/AI_travel`
- Python AI service: `Travel_python/travel_ai_python`
- WeChat mini program and H5 client: `travel-mp/travel`
- Requirements, design notes, database notes, and thesis materials: `旅游出行`
- Separate older project: `学生管理系统`
- Shared data and documentation: `Data`, `docs`, and the root `README.md`

The current research direction is evolving from a multi-agent and RAG travel prototype
into a stronger graduation-design topic centered on event-driven itinerary replanning,
CP-SAT constraint solving, LLM-assisted repair, and neuro-symbolic validation.

## Mandatory Agent Behavior

Before working in this directory:

1. Read this file completely.
2. Use it as shared context for all new and existing Codex sessions in this project.
3. Inspect the current repository state before editing.
4. Preserve unrelated uncommitted changes made by the user or other sessions.
5. Never place passwords, API keys, tokens, private identifiers, or full `.env`
   contents in this file.
6. Do not delete or rewrite older session summaries. Update them in place when facts
   change, and append new session entries for new conversations.
7. Distinguish verified facts from proposals and future plans.
8. Keep project-specific implementation details in the relevant subproject rather
   than turning this file into a second codebase.
9. After completing and verifying each two-week milestone batch, create a focused
   local commit. Do not push unless the user explicitly requests it.

## Project Context

### Main system

- Java 17, Spring Boot, MyBatis-Plus, MySQL, Redis, RocketMQ, WebSocket, Sentinel,
  Elasticsearch, JWT, and Actuator.
- Python 3.12, FastAPI, LangGraph, LangChain, Qdrant, Mem0, Redis, MCP tools, and
  local Ollama models.
- uni-app and Vue 3 for the WeChat mini program and H5 development build.
- The Java backend acts as the business and reliability layer. The Python service
  provides planning, retrieval, multi-agent orchestration, and AI reasoning.

### Research direction

- Initial itinerary generation uses multi-agent collaboration and travel-domain RAG.
- Planned core contribution: detect travel disruptions, locate the affected itinerary
  scope, and repair only what is necessary.
- Hard constraints such as time windows, opening hours, budget, transport duration,
  and user-required stops are modeled with CP-SAT.
- LLMs generate replacement candidates and explanations; the solver and validator
  enforce feasibility. This is the intended neuro-symbolic repair loop.
- Planned evaluation includes RAG comparison, multi-agent ablation, replanning
  baselines, and perturbation scenarios.

## Verified Runtime State

Last verified: 2026-12-02, Asia/Shanghai.

- H5 development server: `http://127.0.0.1:5173`
- Python AI service: `http://127.0.0.1:8000`
- Python API docs: `http://127.0.0.1:8000/docs`
- Java backend: `http://127.0.0.1:9999`
- Java OpenAPI JSON: `http://127.0.0.1:9999/v3/api-docs`
- Java health: `http://127.0.0.1:9999/actuator/health`
- Elasticsearch: `http://127.0.0.1:9200`
- Ollama: `http://127.0.0.1:11434`

Verified at that time:

- Java, Python, and H5 builds or services could start.
- Java health was `UP`; MySQL, Redis, and Elasticsearch were `UP`.
- Elasticsearch cluster `travel-es` was `GREEN`.
- Python health reported `status: ok`; Redis was connected and Mem0/Qdrant available.
- A real hotel query returned database and Elasticsearch records.

Known non-blocking issues:

- Python console logging may emit GBK/emoji `UnicodeEncodeError` messages.
- Langfuse/PostHog telemetry may fail without network access.
- Knife4j `/doc.html` currently returns 404 while `/v3/api-docs` works.
- Some frontend media assets are placeholders.

Useful local services and tools:

- Elasticsearch: `D:\software\elasticsearch-8.13.4`
- Ollama executable: `D:\software\Ollama\ollama.exe`
- The project-local Python additions currently live under
  `Travel_python/travel_ai_python/.runtime_deps`.
- The isolated Mem0 home used for verification is
  `Travel_python/travel_ai_python/.mem0_home`.

Python startup used for verification:

```powershell
$env:PYTHONPATH = "D:\毕业设计\Travel_python\travel_ai_python\.runtime_deps"
$env:USERPROFILE = "D:\毕业设计\Travel_python\travel_ai_python\.mem0_home"
$env:HOME = $env:USERPROFILE
python web_app.py
```

## Session Archive

This section is the persistent cross-session memory index. Each entry should answer:
what the user wanted, what was investigated, what was decided, what was changed, and
what remains unresolved.

### Session 1: Run and verify the AI Travel project

- Thread ID: `01a2130e-265e-7720-937b-2e05791e0175`
- Working directory: `D:\毕业设计`
- Core request: run the existing project and determine whether the full stack works.
- Initial findings:
  - The Python `venv` was empty; the system Python environment was usable.
  - Global npm wrapper selection was unreliable, but `D:\software\nodejs\npm.cmd`
    worked.
  - Missing Python runtime packages were added only to the project-local
    `.runtime_deps` directory.
  - Java Maven compilation succeeded.
  - Java initially failed because Redis was unavailable.
  - Python initially failed through Mem0/Ollama and Langfuse setup paths.
- Resolution:
  - Ollama was started and all needed local models were already present.
  - Mem0 was isolated to a project-local home directory.
  - Java and Python were restarted outside the sandbox so LAN services were reachable.
  - Elasticsearch was later started from `D:\software\elasticsearch-8.13.4`.
  - Java health became `UP` and a live hotel query succeeded.
- Important decisions:
  - Do not permanently weaken service health checks just to make startup appear green.
  - Start real dependencies rather than mocking Redis or Elasticsearch for final
    verification.
  - Treat the GBK logging errors and telemetry failures as cosmetic unless they cause
    an actual service failure.
- Remaining work:
  - Continue development of the graduation-design research features and experiments.
- Cross-session memory requirement added in the same thread:
  - Create one project-level agent guide that every session must read.
  - Preserve detailed but privacy-safe summaries of all sessions in this directory.
  - Synchronize new or changed project threads every day at 00:00 Asia/Shanghai.
  - The initial archive was created from the project's three existing threads.
  - The update is automated rather than relying on a session already being open.
- Daily synchronization follow-up:
  - The thread completed at 2026-12-02 22:43 Asia/Shanghai, shortly after the
    previous archive timestamp, but only confirmed the already-recorded archive and
    automation. No additional code or runtime decisions were found.

### Session 2: Mini-program login failure and broader graduation-design work

- Thread ID: `01a0c379-363a-7ba0-8e43-5ac64eb12b0d`
- Working directory: `D:\毕业设计`
- The thread began with a WeChat mini-program login failure and later evolved into a
  long-running discussion of project quality, thesis topic selection, experiments,
  references, and advisor communication.

Login and runtime findings:

- The first visible symptom was `request:fail` with an undefined errno.
- A stale LAN address in `src/api/request.js` prevented the mini program from reaching
  the Java backend.
- The frontend was changed toward `127.0.0.1`, with a LAN address retained only for
  real-device testing when appropriate.
- HBuilder X can compile and synchronize the uni-app source into the development
  WeChat build; a separate manual sync command is not always required.
- A later Python failure was caused by an invalid model API key and an invalid or
  unsupported model name. Local Ollama was identified as an offline fallback.
- Hotel data growth to roughly 10,000 records exposed an oversized AI response path.
- `chat_message.content` was too small for long AI output; `LONGTEXT` plus an
  application-level length guard was recommended.
- `PythonServiceCallerImpl` leaked a Sentinel entry because `entry.exit()` was skipped
  on exceptions; the correct fix is to exit in `finally`.
- Large hotel result sets were being inserted into prompts and responses. Reducing the
  hotel-search tool result size was recommended.

Research and thesis evolution:

- The project was re-framed from a generic travel management system to an AI planning
  and replanning research topic.
- Candidate contributions included RAG quality, multi-agent collaboration, latency,
  dynamic replanning, and neuro-symbolic repair.
- The strongest selected direction became event-driven itinerary replanning with
  CP-SAT hard constraints and LLM candidate generation and explanation.
- Recommended scope was bounded initially to a single-city scenario, several
  disruption types, and a controlled evaluation set.
- Recommended experiments included RAG ablations, multi-agent ablations, replanning
  baselines, and robustness tests.
- The thread also produced proposed technology indicators, a schedule, references,
  and advisor-facing summaries.

Outstanding research work:

- Formalize the itinerary constraint model and minimal-change objective.
- Build perturbation scenarios and gold-standard evaluation data.
- Implement and compare full regeneration, LLM-only local repair, CP-SAT-only repair,
  and the hybrid neuro-symbolic method.
- Complete thesis experiments and reporting.

### Session 3: Graduation-design topic and form completion

- Thread ID: `01a1b47f-e67b-7770-8558-e148bf1f9ede`
- Working directory: `D:\毕业设计`
- Core request: determine how to use the travel project for the graduation-design
  application and how to fill the school form.
- Inputs: the college topic-selection requirements and screenshots of the online form.
- Recommended title:
  `基于多智能体与检索增强的旅行规划系统设计与实现`
- Recommended English title:
  `Design and Implementation of a Travel Planning System Based on Multi-Agent Systems and Retrieval-Augmented Generation`
- Recommended topic source: self-proposed unless the work formally belongs to an
  advisor research project or enterprise project.
- Recommended nature/type: application research or engineering design, depending on
  the available dropdown choices.
- Language: Chinese.
- Research directions: `人工智能;旅游信息化`.
- Social-practice completion: select no unless the project was completed through a
  formal internship, laboratory project, or other qualifying practice.
- Advisor fields must reflect reality; do not invent a second or enterprise advisor.
- A roughly 200-character topic description was drafted, emphasizing multi-agent
  planning, RAG, the Spring Boot and FastAPI architecture, the mini program, and
  testing.
- A requirements paragraph was drafted covering architecture, implementation,
  evaluation, thesis writing, source code, and deployment documentation.

### Session 4: Daily Codex session archive synchronization

- Thread ID: `01a23c20-75fb-7772-b2cc-403c50c3f6b0`
- Working directory: `D:\毕业设计`
- Core request: synchronize the project's Codex session archive every day at 00:00
  Asia/Shanghai without changing application source code or exposing secrets.
- First synchronization run, 2026-12-03 21:39 Asia/Shanghai:
  - Fully read `AGENTS.md` and followed the Session Synchronization Rules.
  - Enumerated active and archived Codex threads for the graduation-project
    `projectId`; no archived project threads were found.
  - Compared thread update times with the previous synchronization timestamp.
    Session 1 had a later completion event, but its final message only confirmed
    facts already recorded. Sessions 2 and 3 had no changes.
  - Added this automation session to the archive, updated the synchronization
    timestamp, and created the automation memory file.
- Remaining work:
  - Continue the daily synchronization and append new project-session facts as they
    occur.

### Session 5: Repository normalization and enterprise baseline

- Thread ID: `01a23737-d981-7d41-ad91-7c50535e521c`
- Working directory: `D:\毕业设计`
- Core request: compare local and remote code, then organize the repository to an
  enterprise-project standard.
- Initial verified state:
  - The remote is `https://github.com/jap0514/Travel-AI.git`.
  - Local `main` and `origin/main` both pointed to commit `ce14997`.
  - The checkout was not clean and contained tracked business edits plus untracked
    runtime dependencies, local memory data, documents, and agent settings.
- Repository changes:
  - Added repository hygiene, editor, line-ending, contribution, security, PR, CI,
    architecture, configuration, quality-gate, and local-run documentation.
  - Expanded `.gitignore` for environment files, Python caches and runtime
    dependencies, Mem0/Qdrant data, generated reports, IDE state, Office lock files,
    and private WeChat configuration.
  - Removed tracked local Mem0/Qdrant databases, the generated performance report, and
    `project.private.config.json` from the Git index while preserving their local files.
  - Added a PowerShell verification entry point and GitHub Actions checks covering
    Java, Python, frontend, and repository hygiene.
- Configuration and security changes:
  - Moved Java database, Redis, RocketMQ, Elasticsearch, JWT, WeChat, and signing
    values to environment-variable placeholders.
  - Removed hard-coded credentials and private identifiers from current tracked source
    and Compose configuration.
  - Added `.env.example` files for Java/Compose, Python, and the frontend.
  - Made Python `.env` loading independent of the current working directory.
  - Added frontend environment variables for API and WebSocket base URLs.
  - Removed secret and payload logging from Python callback code.
- Verification:
  - Java Maven reactor tests/build completed successfully.
  - Python syntax compilation succeeded and two signature unit tests passed.
  - The H5 and WeChat mini-program production builds completed successfully.
  - The repository verification script passed with the Java stage skipped because Java
    had already completed separately.
- First-week implementation-plan work, 2026-12-06:
  - Created the `evaluation/` structure, 30-query v1 dataset, system audit, RAG audit,
    baseline runner, metrics, baseline analysis, run manifest, and first-week acceptance
    report.
  - Added per-node Agent timing and token aggregation to the Python callback path and
    exposed the metrics in normal, SSE, and Java callback responses.
  - Started Elasticsearch, Java, and Python locally; connected them to the running
    VMware services for MySQL, Redis, RocketMQ, and Qdrant.
  - Replaced the initial environment-blocked probe with a real 30-run baseline:
    22 successes, 8 failures, 73.33% success rate, P50 34.57 seconds, P95 50.33
    seconds, and 11,047.36 average tokens.
  - Identified `researcher` as the largest measured node delay and
    `search_hotels() got an unexpected keyword argument 'kwargs'` as the cause of all
    8 baseline failures.
  - Audited the online Qdrant collections: `attractions=55`, `classic_routes=9`, and
    `user_plans=7`; duplicate rate was zero in the sampled payloads, while source,
    update-time, address, theme, and preference fields remain incomplete.
  - Verified Java health as `UP`, all nine dependency checks as available, and a real
    Guangzhou hotel query returning a total of 252 records.
  - Login, order creation, authenticated history, and human itinerary-quality scoring
    remain incomplete because they require a valid WeChat code/token and manual review.
- Second-week reliability and issue-management work, 2026-12-06:
  - Created `docs/quality/issue-register.md` with 14 tracked issues, each containing
    evidence, root cause, solution, and verification status.
  - Fixed duplicate hotel tools, nested `kwargs`, missing explicit Skill schema,
    `hotel_search` variable naming, and a hidden Planner semaphore call.
  - Replaced Researcher's synchronous Java HTTP call with `httpx.AsyncClient` and
    changed the global single semaphore to session-scoped concurrency.
  - Fixed the Sentinel Entry leak in Java and removed unsafe full-content callback logs.
  - Migrated `chat_message.content` from `TEXT` to `LONGTEXT`; verified the live column
    and added `ChatContentLimiter` with four passing Java tests.
  - Added `/health/ready`, node-level token attribution, runner concurrency, automatic
    run manifests, response-type contracts, and evaluation-mode hotel interruption
    bypass.
  - Verified 15 Python tests, four Java tests, 5/5 successful five-way concurrency, and
    a real `response_type=plan` smoke.
  - The real complete-planning smoke took 223.6 seconds and 129,153 tokens, revealing a
    new dominant cost/latency issue rather than the old hotel interaction baseline.
  - Deferred the 30-run complete-planning baseline because it was estimated to exceed
    1.8 hours and 3.87 million tokens before context and loop optimization.
- Complete-planning optimization and extended baseline, 2026-12-07:
  - Replaced the tool-using Planner agent with one structured `PlannerOutput` call and
    local Markdown/`TravelPlan` construction.
  - Merged four Critic calls into one structured review, reused the Planner structure
    on the fast path, skipped evaluation-only hotel inventory, removed the default
    FinalOptimizer, and retained a configurable conditional Refiner.
  - Added schema defaults and a Markdown fallback for model output variations, plus
    node-level token attribution and response-type contract checks.
  - The three-case fast-path smoke completed 3/3 with P50 47.4 seconds, P95 56.1
    seconds, and 15,930 average tokens.
  - The formal 10x3 `baseline_v2.csv` completed 30/30 successfully with P50 47.9
    seconds, P95 123.2 seconds, and 21,820 average tokens.
  - The fast path covered 26/30 samples with P50 46.1 seconds and P95 68.0 seconds;
    four low-score samples entered Refiner and pushed the overall P95 to 123.2 seconds.
  - Added runner retries with exponential backoff after a transient upstream outage;
    the formal rerun recovered one connection failure and produced no missing rows.
  - Recorded the optimization evidence in
    `evaluation/reports/planning_performance_optimization.md` and
    `evaluation/reports/baseline_v2_report.md`.
- Complete-planning optimization follow-up, initially in progress and completed later
  on 2026-12-07:
  - The user asked the existing thread to continue, with `ISS-014` focused on reducing
    complete-planning latency, token use, repeated context, and unnecessary loops.
  - Consolidated four parallel Critic LLM calls into one structured review; removed
    unnecessary Planner tool-agent and MCP initialization; limited Refiner input to the
    latest review; capped complete-planning iterations and Researcher input; skipped
    evaluation-mode hotel inventory downloads and repeated FinalOptimizer work.
  - Added a configurable Critic acceptance threshold and a structured Planner output
    path that renders Markdown locally and can bypass ParsePlan when the first review is
    accepted.
  - Repeated Python compilation and test runs passed. A comparable `plan-001` smoke
    improved from 223.6 seconds and 129,153 tokens to 129.8 seconds and 40,764 tokens,
    and the before/after comparison report was generated.
  - The first structured-Planner smoke failed because the model provider's JSON mode
    requires the literal word `json` in the prompt. The prompt and evaluation runner's
    error masking were corrected, tests passed again, and service restart plus the next
    smoke test were in progress at the earlier synchronization.
  - Later three-sample and 30-sample runs superseded that provisional status and
    validated the structured-output path; manual itinerary-quality scoring remains
    outstanding.
- Repository publish follow-up, completed on 2026-12-08:
  - The user requested that the accumulated project work be committed and pushed to the
    remote repository.
  - The thread fetched the remote, audited 128 untracked files, checked for files over
    5 MB, scanned for credentials and private keys, and corrected trailing whitespace
    that initially failed `git diff --check`.
  - The changes were split conceptually into three commits: repository baseline,
    backend/runtime repairs, and evaluation plus graduation-design documents.
  - The first commit completed locally as `ac7d051 chore(repo): establish engineering
    baseline`.
  - The backend/runtime repairs were committed as
    `a0a3956 feat(platform): harden services and optimize planning`; evaluation, issue
    records, and graduation-design materials were committed as
    `e55efd7 docs(evaluation): add auditable baselines and project plans`.
  - Generated Mem0/Qdrant data, the performance report, and the private WeChat project
    config were removed from the Git index while remaining locally.
  - The three commits were pushed as `ce14997..e55efd7`. The Python service was
    restarted and reached `ready`; Java, MySQL, Redis, and Elasticsearch were `UP`.
  - Immediately after the push, the worktree was clean and `main` matched
    `origin/main`.
- Third- and fourth-week RAG execution, 2026-12-08:
  - Added a unified RAG document schema, metadata normalization helpers, and a
    repeatable `scripts/enrich_metadata.py` workflow with dry-run and apply modes.
  - Enriched all 71 online Qdrant documents with stable document IDs, type, source,
    timestamp, language, and metadata version; route theme and user-plan preference
    completeness reached 100%.
  - Attraction address completeness remains 27.27%; placeholder addresses were not
    inserted, and the gap is tracked as ISS-018.
  - Generated and validated a 100-query dataset and exact point-ID labels: 20 entity,
    30 attribute, 30 semantic, and 20 multi-hop queries.
  - Implemented Recall@K, MRR@10, nDCG@10 and an R1-R4 runner for dense, BM25, RRF,
    and CrossEncoder reranking.
  - Ran 100 queries x 4 modes x 3 repeats. Dense R1 led with Recall@5 0.985,
    MRR@10 0.913, nDCG@10 0.927, and P95 104.7 ms.
  - BM25 reached Recall@5 0.890; RRF reached 0.985 but remained below dense on MRR and
    nDCG; CrossEncoder reranking reduced nDCG to 0.859 and increased P95 to 274.5 ms.
  - Kept dense/RRF as the preferred default, retained reranking as an experimental mode,
    and recorded the negative reranking result as ISS-019 instead of hiding it.
  - Added RAG quality, R1-R4, and third/fourth-week acceptance reports plus issue
    entries for address completeness and the need for independent label review.
- Third- and fourth-week issue remediation follow-up, 2026-12-08:
  - Investigated the R2 multi-hop Recall@5 of 0.600. All eight zero-recall cases were
    Guangzhou UUID documents, while the same documents were retrievable by dense search.
    Root cause: MCP `add_knowledge` stored only a dense vector for dynamically added
    knowledge, so Qdrant BM25 searches skipped those points.
  - Added shared `app/rag/sparse.py`; fixed `add_knowledge` and `update_knowledge` to
    write dense plus `text` sparse vectors and added `scripts/rebuild_sparse_vectors.py`
    for dry-run/apply backfill. The R1-R4 runner now refuses to evaluate missing sparse
    coverage or a Qdrant client version other than 1.13.2 unless explicitly overridden.
  - Found and removed a real hard-coded Gaode API key from `gaode_map.py`. The key now
    comes only from `GAODE_MAP_API_KEY`; the exposed key still requires rotation in the
    Gaode console because Git history retains earlier revisions.
  - Added traceable attraction-address tooling. It extracts only explicit labelled
    addresses or city/name-verified Gaode POIs and records provenance, confidence, time,
    and coordinates. Offline extraction found 6 explicit addresses in 155 local chunks;
    no online address was written because the Qdrant port was unavailable.
  - Added a 40-query/50-label independent review packet and machine consistency audit.
    All 50 labels passed structural checks, while zero human-review decisions have been
    recorded, so ISS-020 remains open.
  - Changed reranking to a multilingual model and made it disabled by default until a
    fresh evaluation proves a gain. Pinned `qdrant-client==1.13.2`, regenerated R1-R4
    summaries with standard deviations, and fixed the report to include five failure
    cases per mode.
  - Verification: Python syntax compilation passed; 30 unit tests passed; dataset and
    JSON validation passed; the updated problem register and week 3/4 acceptance report
    distinguish completed code fixes from online actions still pending.
  - Blocking environment fact: `192.168.71.140` responded to ping, but TCP port 6333 was
    closed at the time of verification, and outbound package/model/API access was also
    blocked. Therefore sparse backfill, address application, dependency downgrade, and
    multilingual reranking could not be executed in this session.
- RAG follow-up repository state at 2026-12-09 02:08:
  - The metadata enrichment and R1-R4 evaluation work was committed locally as
    `3f8bda2 feat(rag): add metadata enrichment and R1-R4 evaluation`.
  - `main` is one commit ahead of `origin/main`, so the RAG commit has not yet been
    pushed. The remote still points to `e55efd7`.
  - The issue-remediation follow-up includes sparse-vector support, address extraction
    tooling, label-review artifacts, dependency/report updates, and the Gaode key
    removal.
  - The user established a two-week delivery rule: after each two-week batch is
    completed and verified, create a focused commit; remote pushes still require an
    explicit request.
- Remaining work:
  - Commit each verified two-week milestone in a focused change set and do not push
    without explicit user authorization.
  - Rotate any real credentials that were previously committed; the latest revision no
    longer contains them, but Git history retains earlier values.
  - Populate each local `.env` from its example before starting services with the new
    fail-fast secret configuration.
  - Optimize the four-sample Refiner path to bring overall planning P95 below 60
    seconds without lowering the 78-point quality acceptance threshold.
  - Complete manual itinerary-quality scoring for the formal baseline and compare it
    with the automated Critic threshold.
  - Keep generated proposals and runtime artifacts out of milestone commits.
  - Continue RAG metadata enrichment and preserve the issue register as the single
    source of truth for defects and verification evidence.
  - Restore Qdrant port 6333, run `rebuild_sparse_vectors.py --apply`, and verify the
    missing-sparse count is zero before rerunning R2-R4.
  - Rotate the previously committed Gaode key, rebuild Python dependencies with
    `qdrant-client==1.13.2`, and download the configured multilingual reranker.
  - Run traceable address dry-run and manual review, then apply only approved candidates
    and rerun the RAG quality audit.
  - Have an independent reviewer complete the 50-row label review packet and rerun the
    final RAG experiment before updating thesis results.

### Session 6: Second daily Codex session archive synchronization

- Thread ID: `01a23d1e-1938-76f0-8ac8-b3bfc0dc08cc`
- Working directory: `D:\毕业设计`
- Core request: execute the scheduled midnight synchronization of project Codex
  conversations without changing application source code or exposing secrets.
- Second synchronization run, 2026-12-04 02:15 Asia/Shanghai:
  - Fully read `AGENTS.md` and its Session Synchronization Rules.
  - Enumerated active Codex threads for project
    `8a98822a-f5f7-4c70-965a-45c1e25e61e9` and checked the archived-thread list.
  - No archived project threads were present.
  - Sessions 1-4 had no unarchived activity after the previous synchronization.
  - Session 5 had a later update timestamp, but its final investigation, repository
    normalization changes, verification results, and unresolved credential/working-tree
    risks were already represented in the existing entry.
  - Added this automation thread as a new session and confirmed that the working tree
    still contains unrelated user and project changes that must be preserved.
- Follow-up on 2026-12-04 21:57 Asia/Shanghai:
  - The user requested that all future scheduled archive updates run only in this
    conversation.
  - Verified the existing automation was a standalone `cron` task targeting the whole
    project.
  - Converted the same automation ID to a `heartbeat` bound to thread
    `01a23d1e-1938-76f0-8ac8-b3bfc0dc08cc`, while preserving the active daily
    midnight schedule.
  - Updated the prompt to explicitly prohibit creating a new thread for each run.
  - A daily heartbeat subsequently fired in this existing thread as configured.
- Third synchronization run, 2026-12-05 01:15 Asia/Shanghai:
  - Fully reread `AGENTS.md` and the automation memory, then inspected the current
    working tree before editing.
  - Enumerated project threads and archived threads. No new project thread appeared and
    no archived project thread was present.
  - Sessions 1-5 had no activity after the previous synchronization. The only changed
    conversation was this automation thread, whose heartbeat-binding follow-up was
    already archived.
  - Confirmed that the heartbeat ran in the bound thread rather than creating another
    standalone automation conversation.
  - The working tree still contains the previously recorded user and project changes;
    no application source files were modified.
- Fourth synchronization run, 2026-12-06 12:17 Asia/Shanghai:
  - Fully reread `AGENTS.md` and the automation memory, then inspected the current
    working tree before editing.
  - Enumerated active and archived project threads. No new project thread appeared and
    no archived project thread was present.
  - Sessions 1-5 remained unchanged. The only new activity was the bound heartbeat in
    this automation thread.
  - Confirmed the working tree still matches the previously recorded state; no
    application source files were modified.
- Fifth synchronization run, 2026-12-07 02:40 Asia/Shanghai:
  - Fully reread `AGENTS.md` and the automation memory, then inspected the expanded
    working tree before editing.
  - Enumerated active and archived threads. No new project thread appeared and no
    archived project thread was present.
  - Sessions 1-4 were unchanged. Session 5 had substantial new activity and remains
    active, so its verified workflow changes, performance findings, latest failure,
    tests, and unresolved retest were added to the existing entry.
  - No application source files were modified by this synchronization.
- Sixth synchronization run, 2026-12-08 02:30 Asia/Shanghai:
  - Fully reread `AGENTS.md` and the automation memory, then inspected Git history,
    index state, working tree, and the remote divergence before editing.
  - Enumerated active and archived threads. No new project thread appeared and no
    archived project thread was present.
  - Sessions 1-4 were unchanged. Session 5 remained active with new completed baseline
    evidence and an in-progress repository commit/push workflow.
  - Updated Session 5 in place to mark the structured-Planner work as completed by the
    later baselines and to record the current local-ahead/remote-unchanged state,
    staged runtime database caution, and pending push/service restart.
  - No application source files were modified by this synchronization.
- Seventh synchronization run, 2026-12-09 02:08 Asia/Shanghai:
  - Fully reread `AGENTS.md` and the automation memory, then inspected Git history,
    remote divergence, status, and the latest Session 5 work before editing.
  - Enumerated active and archived threads. No new project thread appeared and no
    archived project thread was present.
  - Sessions 1-4 were unchanged. Session 5 had completed the earlier commit/push
    workflow and produced the third/fourth-week RAG evaluation and remediation work.
  - Updated the repository-publish entry from in-progress to completed, recorded the
    later local RAG commit and unpushed state, and summarized the remaining uncommitted
    remediation.
  - No application source files were modified by this synchronization.
- Remaining work:
  - Continue the daily synchronization in this thread and archive only new or
    materially changed project-session facts.

## Session Synchronization Rules

The daily update must:

1. Enumerate Codex threads whose `projectId` is
   `8a98822a-f5f7-4c70-965a-45c1e25e61e9`.
2. Compare each thread's update time and summary with the entries in this file.
3. Read only the new or changed conversation portions when possible.
4. Update an existing session entry when the same thread gained new work.
5. Add a new entry when a new project thread appears.
6. Preserve major user requirements, diagnoses, accepted decisions, code or
   configuration changes, unresolved risks, and next actions.
7. Keep summaries factual and concise. Do not copy raw reasoning traces, secrets,
   credentials, full source files, or long command output.
8. Update the `Last session synchronization` timestamp after a successful pass.
9. Do not modify application source code during the summary job unless the user
   explicitly asks for code changes.
10. If a thread cannot be read, record the thread ID and the failure reason without
    stopping the rest of the update.

Use Asia/Shanghai time for dates and schedules.

Last session synchronization: 2026-12-09 02:08 Asia/Shanghai

## Daily Automation

Automation name: `daily-midnight-session-sync`

Schedule: every day at 00:00 Asia/Shanghai.

The job should:

- Read this `AGENTS.md`.
- List project threads and read changes since the last synchronization.
- Update the session archive in this file.
- Update the synchronization timestamp.
- Leave the computer and project files in a consistent state.
- Do not expose secrets.

Automation ID: `automation`

Run target: heartbeat in thread
`01a23d1e-1938-76f0-8ac8-b3bfc0dc08cc`.

The scheduled job must run in the existing thread. It must not create a separate task
or conversation for each run.

Last automation run: 2026-12-09 02:08 Asia/Shanghai
