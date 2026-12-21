# B · 主进程 / 桥 / 核 registration & mapping 静态勘察

- 组：R17-TREE-FIX · 叶 B
- 窗口：r17_rerun3 `r3v2d-001-c2`（本地 2026-11-20 14:34:44 → 14:36:26，≈102.7s；DB 时间为 UTC `Z`，本地 = UTC+8）
- 角色边界：只读勘察 + 只读 DB 查询；未改产品 / 桥 / 核代码；未起停实例 / 未连 CDP / 未触碰 offset-59 与共享核桥。
- 本文件为组级输入，**不宣称节点闭合**；闭合由中层整合裁决。

---

## 0. 召回记录

| 项 | 记录 |
|---|---|
| lelouch / G0-zero-mask-meta-discipline-ritual | 已加载。我是 R17-TREE-FIX 组的叶 B；当前节点 = 静态勘察（主进程 registration & mapping）；执行「叶卡 + 波普尔观测层」；产物 = 本文件；证据落点 = 本文件 §2–§3 的 file:line / db 查询 / case JSON / app log。 |
| 波普尔 popper-sword（骨架） | 已加载。先布探针后判定；本节点为**探测/证伪模式**，只登记「异常候选 + 可证伪假设」，不把候选写成结论；红归因锚三件套格式在 §2 内保留位。 |
| 波普尔 popper-sword-coding（coding 域） | 已加载。对端 = 确定性机制（主进程/session 表/核 `/session`）；判据按三选一不变量（自愈 / 失败关闭 / 对账收口），静默错误 = FAIL。 |
| 石心十人 TSL = cross-branch-coordination | 已加载。**跨线=不适用**：本节点单线只读勘察，无他支线共享面 / 无停手请求 / 无跨线结论依赖。 |
| 翁法罗斯之环 M4-ringofamphoreus | **不适用**：非跨线协同主持节点（无父中层主持、无多方协商、无独立修复拓扑）。 |

---

## 1. 观测面与基线（三源）

**基线取自**：同一实例 `dev-77` 结案后的只读持久态 + 运行期 case JSON + 主进程 app 日志（同一次运行窗口）。

| 源 | 落点 | 说明 |
|---|---|---|
| ① cherry agents.db | `test_reports/instances/dev-77/userData/Data/agents.db`（junction → `test_reports/r17/arms/clean/userData-77/Data/agents.db`） | 结案后 63 行（root + TREE-* 子树） |
| ② kernel truth | `test_reports/r17/arms/clean/kernel-data-77/truth_eureka.db` | 60 条 `session.created`（表 `event`，无 `session` 表） |
| ③ DOM / 主进程 | `test_reports/r17_rerun3/measure/cases/r3v2d-001-c2/timing_decomp.json`；`test_reports/instances/dev-77/userData/logs/app.2026-11-20.log` | gate poll / root_mapping / P0-3-S1 / persist 日志 |

**对照基线（wrong-DB 对照，用于排除探针伪信号）**：

- `test_reports/r17/arms/clean/userData/Data/agents.db` = **4 行**（2026-11-20 04:55–05:55Z），不含本轮 root 子树 → 这是 R17 探针实际读取的库（见 §2 H-M3）。

**已证实背景（不重开）**：`root_k=null`、`agents_db_tree=0`、DOM `max_node=9`/`max_label=0`/`root_busy=false`；结案后 DB 有 63 行。

---

## 2. 可证伪假设 H-M1 … H-M5

### H-M1（主因候选）root_k=null：root UI 行的 `agent_session_id` 在回合进行中从未落库；映射只在流 `complete` 时写 → 长回合全程无映射

**观察点**：`agents.db` root 行 `agent_session_id`；app log `Eureka kernel session created` / `Persisted agent session id mapping`；代码 persist 触发点。

**证据**：

- app log `2026-11-20 14:35:04`：`Eureka kernel session created {cherrySessionId: session_1795156489605_mqmwl2k38, kernelSessionId: ses_ihyktifen3gplhctgiwt7pvd}` —— 核会话创建成功、id 已解析（**桥/核 create 链路正常**）。
- app log 同窗口 **无** 该对（`...489605` / `ses_ihykt...`）的 `Persisted agent session id mapping`；唯一一条 mapping 日志在 14:36:21，属另一对 `session_1795156301912_wqul00wa8` / `ses_wpjnep6zgq4fo6khgyffs75q`。
- DB（userData-77）root 行：`id=session_1795156489605_mqmwl2k38, source=user, agent_session_id=""（空）, parent_session_id=null, created_at=2026-11-20T06:34:49.605Z`。
- 代码：映射写回只在流收口分支执行 —— `SessionMessageService.ts:284-314`（`case 'complete'` 内 `persistAgentSessionId(session.id, agentStream.sdkSessionId||agentSessionId)`）。核会话创建后仅 `EurekaAgentService.ts:1289-1297` 发 `init` raw chunk，注释称「renderer adapter onSessionUpdate → persistAgentSessionId」，但本窗口**未见该 persist 日志**（init 的 renderer 持久化路径在本次未生效 / 未到达）。
- 结论：root 回合在 102s 内未收口 → `case 'complete'` 未触达 → root 行 `agent_session_id` 全程为空 → 探针 `L.kernel_ids_for([root_cherry])`（`f02deep_common_r17.py:990-1005`）取不到 → `root_k=null`。

**当前不可判定项**：`init` chunk 的 renderer 侧 `onSessionUpdate→persist` 是否在本后端/本 UI 形态下被调用（主进程日志无、renderer store 回读 `perId` 为空，见 `timing_decomp.json store_readback`）。需 A/渲染侧或 live 插桩确认。

**状态：支持（主因）。**

### H-M2 kernel `/session` 或桥 `POST /api/session` 解析失败，导致 root_k 解不出

**证据**：

- `EurekaAgentService.ts:9677-9703`（`mapKernelSessionRecord`：`r.id ?? r.session_id`）、`9705-9726`（`parseKernelSessionListPayload`：兼容 `{sessions,next_cursor}` 与 `{data,cursor.next}`/数组）、`9746-9766`（legacy 降级共用形状解析）——R-PANEL 兼容已落地。
- 实测 `createKernelSession` 成功（app log 14:35:04 返回 `ses_ihykt...`）；`EurekaAgentService.ts:1555-1612` 只读 `data.id`，桥返回可解析。
- 探针 `root_k` 不走 HTTP 列表，走 `agents.db` 映射（`f02deep_common_r17.py:990-1005`）；HTTP 列表不是本故障点。

**状态：反驳（本运行）。**“列表解析漂移”是历史/潜在风险，但非本次 root_k=null 的直接路径。

### H-M3 `agents_db_tree=0`（`db_nodes=0`）是产品登记缺失

**证据**：

- 探针 `build_tree_r17.py:48` `CHERRY_DB = <ARM_ROOT>/userData/Data/agents.db`；`build_tree_r17.py:165-188` `agents_db_tree()` 只用该模块级 `CHERRY_DB`（不读 `L.CHERRY_DB` / 不读 `R155F_AGENTS_DB`）。
- `stop_pilot_r17.py:396` gate poll 调 `B.agents_db_tree(root_cherry,...)`。
- 该基库实际 **4 行**，不含 root `session_1795156489605_mqmwl2k38`；真实实例库 `userData-77` **63 行**且含 root + 2 个 TREE 子行。
- 故 `node_count=0` 是**探针读错库**的伪信号，**不是**产品登记缺失。

**状态：反驳（作为产品缺陷）；成立为探针/证据侧缺陷。** 归因二次验证：DB 行数差（4 vs 63）+ 路径常量（build_tree:48）互相印证，排除「编译期/缓存」解释。

### H-M4 root 会话行从未写入 `sessions` 表（出生-登记分叉）

**证据**：

- app log 14:34:49 `Session created {sessionId: session_1795156489605_mqmwl2k38}`；DB 该行 `created_at=06:34:49.605Z`（与创建同刻）。
- 结论：root 行**已写入**，缺的是 `agent_session_id` 映射（H-M1），不是行缺失。

**状态：反驳。**

### H-M5 reconcile / heal / backfill 本应补齐 root，但未触发 / 未生效

**证据**：

- `EurekaAgentService.ts:8617-8619` `DEFAULT_KERNEL_MIRROR_RECONCILE_DELAY_MS=20_000`；`8575-8580` 核就绪触发一次；`9109-9175` 退避重试（20/40/80… 封顶 180s，共 10 次）。
- 实例启动 14:26:56；root 核会话 14:35:04 才创建 → **冷启动 reconcile 早已跑完，且 onReady 已消费**；root 不在其视野。回溯 re-bind 只针对「核 ready 再臂」，本窗口无新 ready。
- heal 心跳默认 **600s**（`8586-8590`、`9158-9167`），102s 窗口内未到点；未触发。
- birth tap（`8703-8820`）在 14:35:31 才把 root 核会话登记为**镜像行** `session_1795156531370_akbm849v5`（`configuration={"kind":"kernel-mirror","mirror":true}`, `agent_session_id=ses_ihykt...`，来源 user），比核创建晚 ~27s；但 `registerKernelMirrorSession` 仅按 `agent_session_id` 查重（`SessionService.ts:1337-1346`），root UI 行 asid 为空 ⇒ 不命中 ⇒ **新插孤儿镜像行**（`1507-1522`），未绑定到 UI root。
- 结论：reconcile/heal **不是被 root busy 或解析失败挡住**，而是**结构上不覆盖「本轮新建且未收口的 root」**；birth tap 只能补一条孤儿镜像，不能补 UI root 映射。

**状态：支持（作为「缺口未被自愈覆盖」的机制解释）。** 这是与 H-M1 叠加的第二机制。

### H-M6（拆分候选）DOM `max_node=9` / `label=0` 与 `db_nodes=0` 是否同源

**证据/判读**（见 §5 拆分判据）：`db_nodes=0` 已归因探针读错库（H-M3）；DOM 节点/标签是渲染面。B 侧只读无法把「label=0」钉到主进程登记；`busy_n 4–9` 是 prokaryon `/session/status` **全局** map 计数（`f02deep_common_r17.py:410-445`），非本子树。`max_node=9` 疑似上一轮 scene 残留 + 当轮未解析。

**状态：当前不可判定（需 A/渲染臂隔离）。** 候选：root 无 kernel 映射 ⇒ root 频道无事件（`emitKernelMirrorBirthRegistered` 仅广播登记代际，不补 root 频道），叠加 D5 列表刷新 → 面板不出子树/标签。

---

## 3. 三源对账表（dev-77，只读，窗口 06:26:45Z–06:36:41Z）

| 对象 | agents.db（userData-77） | kernel truth（truth_eureka.db） | DOM / 主进程 |
|---|---|---|---|
| root | `session_1795156489605_mqmwl2k38` · source=user · **asid=""** · psid=null · created 06:34:49.605Z | `ses_ihyktifen3gplhctgiwt7pvd` · `parentID=null` · `title=null` · created_at_ms 1795156504682（06:35:04.682Z） | `root_mapping={kernel:null, cherry:session_...489605, mapped:true}`；`root.kernel_pending=true` |
| root 映射 | **缺**（root asid 空） | — | 探针 `bind_active_root` 返回 kernel=None；惰性 `kernel_ids_for` 仍空 |
| root 镜像行 | `session_1795156531370_akbm849v5` · source=user · asid=`ses_ihykt...` · cfg `{"kind":"kernel-mirror","mirror":true}` · created 06:35:31.370Z | — | app log 14:35:31 `Kernel mirror session registered` |
| 子 C1 | `session_1795156511754_y3m75qqwg` psid=root asid=`ses_l3rjco6nkrtdbggdofa3hxfm` 06:35:11.754Z | `ses_l3rj...` `parentID=ses_ihykt...` title=TREE-C1… | app log 14:35:11 `Governance child session registered` |
| 子 C2 | `session_1795156562845_rf5ivnm7q` psid=root asid=`ses_gnlsachmrpeuah6fe6ozgzqs` 06:36:02.845Z | `ses_gnls...` `parentID=ses_ihykt...` title=TREE-C2… | app log 14:36:02 同上 |
| 计数 | **63** 行（delegation 56 / user 7；asid 空 3） | **60** 条 `session.created` | max_node **9** / max_label **0** / busy_n 4–9 / dbn **0** |
| 时间窗 | created 06:26:45.536Z – 06:36:41.609Z | created_at_ms 1795156174108 – 1795156600133 | case ts 14:34:44；gate 至 14:36:26 |

**父子链拼法（Q3）**：

- agents.db：`id`（cherry）、`parent_session_id`（**cherry 父 id**）、`agent_session_id`（kernel id）；label = `name` 列（镜像行 name = kernel title/agent）。
- kernel truth：`session.created.data.info.parentID` **存在**（子会话有值；root=null），另带 `metadata.parent_session_id`（`truth_eureka.db` 实查）。注意 `_pk_session_rows()` 主动把 `parentID` 置 null（`f02deep_common_r17.py:368-402`，`parent_source='absent_in_truth_db'`）——这是**探针合成行**的取舍，不是核真值缺失。
- 主进程 kernel 腿：`mapKernelSessionRecord` 取 `parentID/parent_id/parent/metadata.parent_session_id`（`EurekaAgentService.ts:9682-9689`）。

**核对结论**：子树结构在 agents.db 与 kernel truth **都存在且父子可对**；唯一断点是 **root cherry 行 ↔ root kernel id 的映射**（agents.db root.asid 空 + root kernel 被登记成孤儿镜像行）。

---

## 4. 最小修复提案（只提案，不改）

> B 只读勘察；下列均**不实施**。产品改动属 cherry 主进程写面（§4.2.1 逐文件授权 + s0401 闸门），非本叶权限。

### P-1（主修，产品侧 · 需闸门包）

- 位置：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1280-1282`（`kernelSessionId = await this.createKernelSession(...)` / `aiStream.sdkSessionId = kernelSessionId` 之后）。
- 行为差异：在核会话创建成功后**立即**把 `agent_session_id` 落到 UI 会话行（复用 `persistAgentSessionId` 同款仲裁语义，或经 sessionService 写回），而不是只依赖流 `complete`（`SessionMessageService.ts:312-314`）。
- 效果：root 回合在飞期间 root 行即可被 `kernel_ids_for` 解析 → `root_k` 立即可解；并让后续 mirror 查重（按 asid）命中 UI 行而不插孤儿。
- 回滚点：删除该即时写回调用，恢复「仅 complete 时 persist」现状；无 schema 变更。

### P-2（防御性 · 需单独授权，非最小集）

- 位置：`SessionService.ts:1337-1346`（`registerKernelMirrorSession` 仅按 `agent_session_id` 查重）。
- 差异：插入 root 型镜像（`parentKernelSessionId=null` 且 title 空 且 无既有映射）前，先检查同 agent 下「asid 为空的最近 user 行」并绑定，避免孤儿镜像行。
- 风险：易误绑历史空行；须与 P-1 一起评估，不单独上。

### P-3（探针/证据侧 · 非产品）

- 位置：`test_reports/r17/_harness/build_tree_r17.py:48`（`CHERRY_DB` 固定 `ARM_ROOT/userData`）与 `stop_pilot_r17.py:71`（同款）。
- 差异：改用 `L.CHERRY_DB`（`R155F_AGENTS_DB` / `instances/<tag>/userData`，即 userData-77），使 `db_nodes` 反映真实实例库。
- 效果：消除 `dbn=0` 伪红；不影响产品判定。

### P-4（探针次因 · 待定）

- `wait_nonce_sessions`（prokaryon 走 `truth_db_session_has_text`）是否应能命中 root：root 的 `message.user` 文本含 nonce（truth 实查有 `R17STOP-…` 子串）。本窗口仍未见 root_k 经 nonce 回填 → 可能 nonce token 与 root 文本不完全一致或时序；标 **当前不可判定**，列入 live 判别。

---

## 5. 拆分判据：`db_nodes=0` 与 `max_node=9` 是否两个独立缺陷

| 信号 | 归因（B 只读可判） | 独立性判据 |
|---|---|---|
| `db_nodes=0` | **探针读错库**（`build_tree_r17.py:48` = 4 行基库 vs userData-77 = 63 行） | 直接用同一 `root_cherry` 对两个库跑 `agents_db_tree`：基库 0、实例库 ≥3 ⇒ 伪红。**独立于产品/渲染。** |
| `root_k=null` | **产品映射时序缺陷**（H-M1）+ mirror 孤儿（H-M5） | 若即时落映射（P-1）后 root_k 在 T+数秒可解 ⇒ 主因确认。 |
| `max_node=9`/`label=0` | 渲染/登记消费面，**至少部分下游**于 root 映射；是否另有独立 D5 缺陷 **当前不可判定** | 拆分判据：修好 root 映射后重跑——labels 出现 ⇒ 下游；仍 0 ⇒ 独立渲染缺陷（交 A/渲染臂）。`busy_n` 为全局 map，不得当子树证据。 |

**结论（B 侧）**：`db_nodes=0` ≠ 产品缺陷（探针伪信号）；`root_k=null` = 产品映射时序缺陷；`max_node/label` 的独立性待 live A/B 拆分。

---

## 6. 为 live A/B 设计的判别动作（供中层执行）

> 仍受双通道闸门 / 单轮 ≤5min / offset 领用 / 资源门约束；本叶不执行。

1. **A-control（不改产品，验证 root 映射时序）**：fresh root 注入「短回合（数秒内 complete）」prompt；T+complete 后查 agents.db root.asid。预期：短回合收口即写入 → 说明「只在 complete 写」。再对长回合在 T+20s/T+60s 查 root.asid，预期空。两次差分 = 直接红归因（H-M1）。
2. **B-fix（P-1 生效臂）**：修补后同 r3v2d 配方重跑；判据：`Eureka kernel session created` 后 N 秒内 root.asid 非空；root kernel id 不再产生 `mirror:true` 孤儿行；`kernel_ids_for(root_cherry)` 命中。
3. **H-path（P-3 生效臂）**：把探针 `CHERRY_DB` 指向 userData-77（或设 `R155F_AGENTS_DB` 并让其生效），在 root 尚未映射时 T+30s 查 `db_nodes`。预期 ≥3（root+2 子）→ 证明 `dbn=0` 是伪信号，且与 root 映射解耦。
4. **渲染拆分臂**：在 root 映射已修复的同一案上观察 DOM `label_count`；labels 出现=下游，仍 0=独立渲染缺陷（升级 A/渲染臂）。
5. **nonce 次因臂**：用本次 `nonce` 对 truth DB 调 `find_nonce_sessions`（`f02deep_common_r17.py:857-877`）；命中则 `wait_nonce_sessions` 本可回填 root_k，未回填属探针时序/ token 问题（P-4）。

---

## 7. 明确声明

- 未改任何产品 / 桥 / 核代码；仅新建本证据文档。
- 未起停实例、未连接 CDP、未触碰 offset-59 或共享核桥。
- 跨线协同：**不适用**（单线只读勘察）。
- 本节点**不宣称闭合**；结论/修复授权由中层整合与人类裁决。
