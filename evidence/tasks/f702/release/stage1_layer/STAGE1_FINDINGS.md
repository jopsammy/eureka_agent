# Stage1 测试体系新层 —— FINDINGS（新层跑出的真断点 / 就地修了什么 / Stage2 派单）

> 元纪律 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch）与 `mdlt-machinery` 已显式逐节点召回。
> 判定值：`PASS / FAIL / BLOCKED / UNDECIDABLE`。结论以证据文件为准，不以自述为准。
> 主案卷：`runs/run-20261128T162131Z/`；Piece1 消融：`runs/run-20261128T162131Z/gate_live_ablation_171/`。

---

## 〇、一句话结论

新层三件**建成并可复跑**，且**能红**：
- **Piece 1 clean-env 默认路径硬门：PASS**（含真机消融 red-first：消融 D1 回注→桥回落全局账本必 RED；默认→per-instance 账本 GREEN）。
- **Piece 2 e2e 黄金路径旅程：PASS**（R1–R7 全绿，真核+真桥+真渲染+真 DB）。
- **Piece 3 会话不变量套件 INV-1..5：PASS**（每条 red-first 均成立）。
- **Piece 2 重启重载：FAIL → 跑出一个真断点**：**prokaryon 核重启/回收后丢失会话发现（真理库事件仍在，但 `/session` 列表丢失会话、`/session/{id}/message` 404）**。

> 即：**整机旅程（不重启）成立；「重启→历史能重载」在核侧断裂**。这不是元素级补绿能发现的接缝，正是本层存在的理由。

---

## 一、逐件四值

| 件 | case | 四值 | 证据 |
|---|---|---|---|
| 1 clean-env 硬门 | `gate_default_path` | **PASS** | `gate_default_path/script/result.json`（bridge_online/kernel_reachable/renderer_ready/db_writable 全 true；四条 red_first pair_ok 全 true） |
| 1 真机消融 red-first | `gate_live_ablation` | **PASS** | `gate_live_ablation_171/script/result.json`（RED: eventsPath=全局 `modules/模块3_控制面闸门/...`；GREEN: per-instance；pair_ok true） |
| 2 e2e 旅程 | `e2e_golden_path` | **PASS** | `e2e_golden_path/script/result.json`（R1–R7 全 PASS；内嵌 INV-1/2/3 red-first pair_ok true；state.json A/B nonce+kernel+cherry） |
| 2 重启重载 | `e2e_restart_reload` | **FAIL** | `e2e_restart_reload/script/result.json`（XR1/2/3/5 FAIL、XR4 PASS；breakpoint=`kernel_restart_session_discovery_loss`） |
| 3 会话不变量 INV | `inv_suite` | **PASS** | `inv_suite/script/result.json`（INV-1..5 pair_ok 全 true；各自 RED 抛 AssertionError、GREEN 通过） |

`default_path_green = gate==PASS ∧ e2e==PASS = true`。

---

## 二、真断点（新层跑出，Stage2 派单）

### BP-1（P0）· prokaryon 核重启/回收丢会话发现；会话元数据仅内存态，真理库读模型从未物化

**现象（可复现）**：
- 在同一 clean-env full 隔离实例内建 A、B 两个真实会话（各含 user+assistant 回合，nonce 落核）。**不重启**时 `/session` 列出 A、B，消息可读、历史可重载。
- **重启核/桥（start_dev --stop + 同 offset 重新起机，同 truth DB）后**：`/session` 仅列出 **B（较新会话）**，**A 消失**；`/session/{A}/message` → **404**。再次重启后 `/session` 一度为 **空**（`[]`），约 10s 后 **B** 回来、A 永不回。
- 复核：`truth_eureka.db` 内 **A、B 的事件流各 6 条齐全且同构**（`session.created / message.user / session.status / message.assistant / part.text / session.terminal`，`durable=1`、`seq 0..5`、`outbox` published、`event_sequence` 一致）。
- **更强观察**：dev-165（未重启）在 e2e 成功后、隔一小段时间，`/session` 变空、A/B 消息 0——说明**核/shard 回收后内存态即丢**，不依赖显式重启。
- truth DB 实际表：`event / event_sequence / event_run_terminal / aep_lease / outbox`；**`rm_session / rm_message / rm_part / rm_terminal / rm_watermark` 全部 MISSING**（读模型从未落地）。

**证据**：
- `runs/run-20261128T162131Z/e2e_restart_reload/script/result.json`：`breakpoint={id: kernel_restart_session_discovery_loss, a_listed:false, b_listed:true, a_msgs:0, b_msgs:2}`，`XR4_mapping_intact=PASS`（cherry→kernel 映射仍在，但该 kernel 会话已不可读）。
- `_dev/probe_157.py` / `_dev/query_truth2.py` / `_dev/query_rm.py`：A/B 事件齐全、`rm_*` MISSING、`/session` 仅 B、`/session/{A}` 404。
- `_dev/repro_restart.py`：每次重启后 `/session` 约 10s 后只回 B（A 恒不回）。

**机制（强推定，file:line）**：
- `/session` 列表与 `/session/{id}` 由 **内存态** `SessionRouter._meta` + `discover_shard_sessions()` 提供：
  - `modules/模块i_EurekaProkaryon/session/router.py:1350` `list_sessions` —— `self._meta.values()` + `self.discover_shard_sessions()`（注释：先发现 shard 直连的会话）。
  - `modules/模块i_EurekaProkaryon/session/router.py:377` `discover_shard_sessions` —— 向各 shard `GET /session` 合并；shard 自身同样来自内存。
  - `modules/模块i_EurekaProkaryon/session/http_api.py:690` `GET /session` → `service.list_sessions`；`:684` `GET /session/{id}/message` → `service.messages`（未知 session 走 404）。
- 持久读模型存在但**未被主列表/消息路径使用，且未在本实例物化**：
  - `modules/模块i_EurekaProkaryon/session/router.py:1123` `_readmodel_db_path`（默认 `EUREKA_READMODEL_DB` → `EUREKA_TRUTH_DB`）。
  - `:1134` `_ensure_readmodel`（构造 `ReadModelProjector(db_path)`，DDL 建 `rm_*`）；`:1171` `_readmodel_catch_up`。
  - 但 readmodel 仅被 `list_sessions_start`（`GET /session?start=`，`:1378`）消费；**plain `/session` 与 `/session/{id}/message` 不走 readmodel**，故 `rm_*` 不物化也无人察觉，直到重启/回收。
- 结论：**durable event 在，durable projection 不在，session 存在性只有内存态**。重启/回收 = session 面丢失。

**影响链（与反思症状的咬合）**：
- 反思 A-1「GUI 历史不加载」中 stale pointer → 404 → `fetch-error` 是**核侧会话不可读**的表征之一；Stage0 把 404 派生为 `session-gone` banner 是**把症状标记得更清楚**，但**根因（核重启丢会话发现/读模型不物化）仍在**。
- INV-4「重启 mapping 不丢/历史能重载」因此 FAIL：mapping 没丢（XR4 PASS），但**核侧会话不可读**（XR3 FAIL）→ 用户看到「核侧历史已不存在」。

**派 Stage2（P0，非本层可小修）**：在核启动/回收时对 truth DB 做 **rm_\* 全量 rebuild（ReadModelProjector.rebuild_all/catch_up 接线到启动路径）**，并让 **plain `GET /session` 与 `GET /session/{id}/message`** 在内存态缺失时回落读模型（或读事件重放）；补一条「N 会话 → 重启 → `/session` 全量可见 + 每会话消息可读」的红先证回归。范围：核产品（模块i_EurekaProkaryon），跨 router/http_api/readmodel 接线，属架构级修复 → **不在本层就地改**。

### BP-2（P1，待确认）· 会话根索引 `\\.eureka/sessions.index.db` 为**全局**路径，跨实例共享

**观察**：
- full 隔离实例 dev-155 的**主进程**（`--user-data-dir=<instdir>/userData`）实际打开 `D:\eureka_agent\.eureka\sessions.index.db`（repo 根，非实例目录）。
- 该库 `root_sessions` = **5457 行**；dev-155 自身 per-instance `agents.db` 仅 1 行；UI 会话列表显示「共 5437」且含他实例/旧 run 的 `session_1795792393...`（dev-68）id。

**判定**：尚未证明 UI 列表直接读该全局索引（计数接近但非精确匹配）；但「full 隔离实例主进程打开 repo 根全局会话索引」是确凿事实，构成**跨实例会话可见性/串扰风险**。

**证据**：`_dev/query_index.py`（`root_sessions` 5457）；主进程 open_files 观测（dev-155 pid 29864 打开 `.eureka/sessions.index.db`）。

**派 Stage2（P1）**：确认 eureka 会话列表/集群树/委派区是否读该全局根索引；若读 → 改为 per-instance（随 offset 隔离）或显式声明「全局索引」语义并加隔离字段；补 INV「一 instance 一会话索引」红先证。

---

## 三、就地修了什么（本层 / 测试装置，非产品）

**未改产品代码**（BP-1/BP-2 均属产品/架构级，按 §4.11 呈 Stage2）。仅修本层测试装置的可复跑性/稳定性（各有红先证或回归支撑）：

| 装置问题 | 修法 | 归类 |
|---|---|---|
| clean-env gate 在刚 module-top 时 `window.store` 未就绪（单拍误判） | 渲染观测改为**有界轮询**（≤30s 至 store+textarea） | 测试装置就绪时序 |
| e2e 冷启偶发 `eureka_mode_unavailable`（madoka 点击后仍 chatbox） | eureka 切换**单次重试**（+3s） | 测试装置就绪时序 |
| INV-2 裁决中心「DOM 存在但队列未展开/空」（store 6 条 pending 戳正确） | 激活会话后**有界轮询等期望条目出现**（必要时再展开，≤18s） | 测试装置 UI 展开时序 |
| 起机后 build 瞬时内存把适配器 avail 压到 6144 以下（误 BLOCKED） | 起机/重启后**静置到 avail≥7700** + case BLOCKED **单次重试** | 资源护栏（§4.16） |
| 适配器 summary 结构（`cases[]`）解析 | `run_adapter` 读 `cases[0]` | 编排解析 |

> 注：这些是**测试装置自身**的健壮性修正，**不是产品修复**；红先证已证明各判据本身能红（见 §一/§二）。

---

## 四、Stage2 派单清单（精确、可验收）

| ID | 优先级 | 归属 | 内容 | 验收判据（红先证） |
|---|---|---|---|---|
| S2-1 | **P0** | 核/readmodel（模块i_EurekaProkaryon） | 启动/回收时对 truth DB 全量 rebuild `rm_*`；plain `/session` 与 `/session/{id}/message` 在内存态缺位时回落读模型/事件重放 | N 会话 → 重启 → `/session` 全量可见 + 每会话消息可读；RED：重启后丢会话必 FAIL |
| S2-2 | P1 | 核/会话发现 | 修 `discover_shard_sessions` 只回部分会话（A 恒不回、B 回）；核对 shard 侧会话集合持久化 | 多会话重启后发现数 == 建会话数 |
| S2-3 | P1 | 主进程/会话索引 | 确认 `.eureka/sessions.index.db`（全局根）是否驱动 eureka 列表；若读→ per-instance 或加隔离字段 | 两个 full 隔离实例的会话列表互不可见 |
| S2-4 | P2 | 测试体系 | 将本层三件注册为 MDLT `recipe`（`references/recipes.yaml` + manifest），从 `off` 升 `hard` 正式证据 | `mdlt_runner --mdlt-gate hard --recipe stage1_*` 出正式证据 |
| S2-5 | P2 | 测试体系 | 重启/多会话规模的扩充（N≥3 并发会话隔离、Cherry 重启、桥独立重启可逆性） | N 会话互不串 + 各重启面逐条红先证 |

---

## 五、诚实边界

- 本层为**通道 A（经唯一入口 adapter；`--mdlt-gate off`）**，area 未注册 recipe，**不冒充 MDLT 正式证据**（S2-4）。
- BP-1 的「机制强推定」尚缺 shard 侧持久化代码的逐行确证（本轮以运行时行为 + truth DB 结构 + file:line 推定）；BP-2 的「UI 是否读全局索引」未定论，已标注待确认。
- 期间两次正式跑因**环境内存**（opencode agent 进程 ~4GB + 起机 build 瞬时）被适配器资源门 BLOCKED，已按 §4.16 静置+重试解决；BLOCKED 不计产品红绿。
- 未新起与他路并行的第二实例；所有实例串行起停、按 `start_dev --stop` 精确收口、未触共享面/他路。
