# R10.1 · WP5 证据索引（结论 → 上游文件 / 字段 / 代码行）

> 配套：`test_reports/f34/r10_1/wp5/report.md`、`bill_matrix.json`。
> **WP5 不新增测量**：下列每一行的 `[实测]` 都是转引；只读路径 = 上游四份 report/evidence_index + `evidence/*.json` + 三处代码抽查。
> 标记：`[实测]` = 上游 JSON 证据字段（可复算）；`[代码事实]` = 源码/契约可复核；`[推断]` = 上游外推；`[UNMEASURED]` = 未测。

---

## 0. 结论 → 证据总表

| # | WP5 结论（report 节） | 上游证据定位 | 标注 |
|---|---|---|---|
| **E1** | 通用基础设施只有 5 类（I1 观测 / I2 调度内核 / I3 准入 / I4 薄投影 / I5 扇出）；其余为支线内部或不做（§1.2） | 由 U1–U17 归一而来；来源见下表 E10–E26；判定口径 `report §1.1` G1–G3 | `[判断]`（基于上游） |
| **E2** | lane 字段现无权威（TS 投影 `ChildSessionStreamChunk={childSessionId, chunk}`），按 §4.12 应升 `public/schema/`，需 s0601 MINOR | `cherry-studio-v1.9/src/main/services/agents/services/channels/ChildSessionCoordinator.ts`（`export interface ChildSessionStreamChunk`，仅 2 字段）；`public/schema/subagent/` 无 chunk schema（只有 `root_terminal_record` / `subagent_*`） | `[代码事实]` |
| **E3** | 队列指标载体已存在：blackbox schema 1.8.0 已有 `eventTail.droppedCount` / `pendingCount` / `droppedTransitions` / `rendererProbe`，无需新造通道（§1.2 I1 / §1.3） | `public/schema/blackbox/snapshot.schema.json`：`:149 droppedCount`、`:96 required["pendingCount"]`、`:392 droppedTransitions`、`$comment`（1.8.0 / 1.4.0 演进记录）；`public/schema/blackbox/ipc.schema.json`；`probes.registry.json:27`（N4 `GET /api/blackbox/pending`） | `[代码事实]` |
| **E4** | 主进程队列指标钩子已存在，只需暴露：`pendingCount(sessionId)` | `cherry-studio-v1.9/src/main/services/agents/services/channels/sessionStreamDelivery.ts:220` `pendingCount: (sessionId) => pendingBySession.get(sessionId)?.length ?? 0` | `[代码事实]`（本轮 `Select-String` 实读） |
| **E5** | 无 singleton 上游：每客户端一条核订阅；事件全局透传不过滤（I5 的收益基础） | `modules/模块0_核适配层/u0_http_bridge.py:4582` / `:4686`（`connect_event_stream()`，均在 `_sse_flow` 内）；`:4520-4523` docstring「事件一律全局透传，不再按 session 过滤」 | `[代码事实]`（本轮实读；与 wp3 C3/C4 一致） |
| **E6** | 跨会话合拍有直接结构证据：per-session `pendingBySession` + `pendingBySession`/`timerBySession` 两套 Map，无全局 flush | `sessionStreamDelivery.ts:135-136`（两 Map）、`:158`（`if (timerBySession.has(sessionId)) return`）、`:159-163`（per-session setTimeout）；上游 `wp2/evidence_index C6` | `[代码事实]`（本轮实读） |
| **E7** | F02 专用 8 条（X1–X8）及"不应泛化"理由（§1.4） | X1 → `wp2/report §3 C1/§5 #2` + `terminalFrameChannel.ts:56-58`（默认 OFF 原文）；X2 → `wp2/evidence_index C11`（`messageThunk.ts:970/992/1000-1055`）；X3 → `wp2/evidence_index C14`（`MAX_CLUSTER_TURN_HISTORY=20`）；X4 → `wp2/evidence_index C15` + `u0_capacity_params.py:133-136`（轮询风暴前科）；X5 → `wp2/evidence_index C18/C19`（`f02OptimizationSwitches.ts:19-35`）；X6 → `wp1/report §1.2` 器械警示 + `wp2 §5 #7/#8`；X7 → `f39/spec.md §2.0.2/§5.2.3`（terminalFacts 7 类判定点）；X8 → `wp2/evidence_index C16`（`MAX_SUBTREE_NODES=64`）+ plan §14-3 | `[代码事实]` + `[判断]` |
| **E8** | 17 候选归一（U1–U17）与来源映射（§2.1） | 逐行见下表 E10–E26；去重规则见 `report §2.1` 归一化说明 | `[判断]`（基于上游） |
| **E9** | 分类：纯收益 = U4/U9(dev)/U11/U15/U17a；条件收益 = U1/U2/U6/U8/U10/U14/U17(整体)；永久税 = U3/U5/U7/U12/U13/U16（§2.2/§2.3） | 上游原分类对照见 E10–E26"上游分类"列；差异只一处（C2，见 E11） | `[判断]` |

---

## 1. 候选 → 上游收益 / 账单依据（U1–U17）

| ID | 归一后 | 上游出处 | 收益依据（字段/原文） | 上游原分类 | WP5 分类 | 是否改判 |
|---|---|---|---|---|---|---|
| **U1** | 渲染级多车道 | `wp2/report §3 C1`；`wp2/evidence_index §四 C1 行` | `p95−p50=393.7ms`（`tier_metrics.json` 七 tier 计算）；`commit_to_dom 48.4ms`；传输级车道无收益（C8） | 条件收益 | 条件收益 | 否 |
| **U2** | 帧内提交预算 | `wp2/report §3 C2` | `derived_models.projection_300ms.levers` L1(−10~−45)、L3(−20~−60)；N6（685 mutation / 2 DOM 节点） | **纯收益为主** | **条件收益** | **是（仅分类口径，理由见 report §6-2）** |
| **U3** | 终态渲染级快车道 | `wp2/report §3 C4` | 终态当前付 `store→commit 170.4`；快车道落到接近 `commit_to_dom 48.4` | 条件收益（双路径是永久债） | 永久税（独立形态） | 是（把"C4 独立即双路径"显式升级为分类） |
| **U4** | 跨会话合拍 | `wp2/report §3 C3` | multi-session mutation 1091.5 vs 685（+59%）；p95 864.1 vs 757.1（`tier_metrics.json`） | 纯收益 | 纯收益 | 否 |
| **U5** | 背压 ack | `wp2/report §3 C5` | 2000 上限只提前 flush（`sessionStreamDelivery.ts:166-175`）；桥 dropping 已验证（`u0_http_bridge.py:1982-2009`） | 永久税（轻） | 永久税（轻） | 否 |
| **U6** | 准入控制面（3 表述归一） | `wp2/report §3 C6` + `wp3/report §5.1 E` + `wp4/report §7.2` | K=8–16（wp2）；4G 会话预算 2306MB→115 hot@20MB（wp4 §5.2）；H_hot 默认 32/64（wp4 §4）；H1/H2/H11（wp3） | 条件收益 / 条件+永久税 | 条件收益 + 永久税 | 否（仅合并） |
| **U7** | 长任务切片 | `wp2/report §3 C7` | `commit_to_dom 48.4ms`；切片开销可能抵消（置信中低） | 永久税（重，建议不做） | 永久税（重）→ 不做 | 否 |
| **U8** | 桥单上游 + 扇出 | `wp3/report §5.1 A` + `§7` 表 + `§3 H2/H3` | 核订阅 N→1 / 解析 N→1（wp3 §7）；`u0_http_bridge.py:4582/4686`（本轮实读） | 条件收益（单上游纯收益） | 条件收益 | 否 |
| **U9** | 共享 vite | `wp3/report §5.1 B` | 少 N−1 个 vite 进程（历史 ~1.4GB/进程，需复测） | dev/test 纯收益 | dev/test 纯收益 | 否 |
| **U10** | headless 测试档 | `wp3/report §5.1 C` | 去窗口/GPU/合成；离屏仍占 renderer | 条件收益 | 条件收益 | 否 |
| **U11** | 确定性端口 | `wp3/report §5.1 D` + `§3 H7` | `OFFSET_REGISTRY.md:42/88/81`；`STARTUP.md:9-10,14` | 纯收益 + 小额永久税 | 纯收益（+小额） | 否 |
| **U12** | 核分片 | `wp3/report §5.1 F` + `§7` | opencode clustering 未实现；多核+多 DB 内存先爆 | 永久税 ≫ 收益（≤100 不做） | 同 | 否 |
| **U13** | 薄宿主 | `wp3/report §5.1 G` + `§5.2` | 去 N−1 套 main/API/vite | 条件收益 + 永久税（后期） | 同 | 否 |
| **U14** | 薄投影 + LOD | `wp4/report §7.3/§7.4/§7.5` + `wp2 C6 cold` + `wp3 §6` cold | L0–L3 分层、DOM 上限 160、100 hot@20MB=2GB、renderer ≤60 更新/s（`[推断]`） | （WP4 未分类）条件收益 | 条件收益 | 首次分类 |
| **U15** | 队列/提交可观测 | `wp2 S12 / C5 可观测` + `wp3 §7` + `wp4 §6` | `u0_http_bridge.py:5129-5146` counters；`sessionStreamDelivery.ts:220` pendingCount；主/渲染段空白（C17） | （分散） | 纯收益（+小额） | 首次归一 |
| **U16** | Worker 池 | `wp1/report §2.1/§2.2/§2.4` | N=100 上界 10.643ms/2.93%、中档 3.05ms、下界 1.03ms；净收益 >0 需 N≳500–1000 | （WP1 结论：不是 300ms 解法） | 永久税（本轮负收益）→ 不做 | 首次分类 |
| **U17** | 公式修正 + OOM 水位 | `wp4/report §2.1/§6` | 原式基座混用、`per_subagent` 单位错；0.9GB=进程脚印（94.9×）；水位 70/85/92% | （WP4 未分类） | 公式=纯收益；水位=条件收益 | 首次分类 |

---

## 2. 九维矩阵的回链抽查（3 行，验收项）

| 抽查行 | 回链文件 + 具体节 | 逐字证据 | 本轮额外复核 |
|---|---|---|---|
| **U8** | `wp3/report.md` §3 **H2**、§7 表首行；`wp3/evidence_index.md` **C3** | H2：「每实例一条核上游订阅：桥对每条 SSE 客户端调用 `connect_event_stream()`，不是桥内单上游扇出」；§7：「桥单上游去重 → **纯收益**（组件级）」 | `Select-String "connect_event_stream\(\)"` → 命中 `4582` / `4686` 两处，均在 `_sse_flow` 内；无共享 handle |
| **U4** | `wp2/report.md` §3 **C3**、§1.2 **N7**；`wp2/evidence_index.md` **C6** | C3：「把每会话一个 16ms 定时器改为单一全局 flush 节拍」；分类「**纯收益**（运行时更低、定时器更少）」 | `Select-String "BySession"` → `pendingBySession:135` / `timerBySession:136` 两套 Map；`:158` 每会话短路 |
| **U6** | `wp2/report.md` §3 **C6**；`wp4/report.md` §5.2 + §4；`wp3/report.md` §5.1 **E** | C6：「产品语义债最重——必须定义'不 hot 意味着什么'」；wp4 §5.2：「4G 下会话预算 = `4096/1.20 − 1107.3 = 2306MB` → 20MB/会话时可容 **115**」 | 手算：`4096/1.2−1107.3=2306.0`；`2306/20=115.3`；`2306/36.38=63.4` ⇒ 与 wp4 表逐字一致 |

> 这三行同时覆盖"配置层（桥）/主进程层/策略层"三类，避免只抽查同一类结论。

---

## 3. 契约与载体的事实来源

| 结论 | 文件 | 关键事实 |
|---|---|---|
| eureka 独有 schema 权威落 `public/schema/` | 根 `AGENTS.md` §4.12；`.opencode/rules/rules-3.md` §一 | 单一真相源 + 投影须契约测试；变更走 s0601 + §4.11 呈裁 |
| blackbox 是既有可观测载体 | `public/schema/blackbox/{snapshot,ipc,probes,frames}.schema.json` | 1.8.0 已含 `eventTail` / `pendingCount` / `droppedTransitions` / `rendererProbe`；add-only 有先例（1.3.0→1.8.0 均为 MINOR add-only） |
| 集群树投影契约已存在 | `public/schema/subagent/subagent_tree.schema.json`；`subagent_state.schema.json` | 模块12 消费既有契约，U14 无需改契约 |
| 终态记录契约已存在 | `public/schema/subagent/root_terminal_record.schema.json` | U3/f39 对齐点；不改该契约 |
| 模块归属 | `.trae/specs/工程目录拓扑.md` v7 附录 | 模块12 为集群树归属（v7 裁决）；模块13 = f37 Homura's gun；模块10 = blackbox；模块8 = IDE 面板 |
| 容量参数单点 | `modules/模块0_核适配层/u0_capacity_params.py`；根 `AGENTS.md` §4.15 | worker 24 / SSE 48 / HTTP 32 / backlog 128 / SSE client 8；参数只许单点定义 |
| 资源门文本 | 根 `AGENTS.md` §4.15/§4.16 | `avail ≥6144MB`、RSS >1GB、单次 ≤5min；改文本需人类授权（本轮禁写） |

---

## 4. 支付意愿边界的原文出处

| WP5 用法 | plan 原文 |
|---|---|
| ✅ 愿付 = Worker 异步契约 / 队列 / 准入 / 多实例薄化 / 核热池 / 短期昂贵工程 | `R10_1_RESEARCH_PLAN.md` §8「人类的支付意愿（已给定）」三行 |
| ⏸ 暂不 = >500 空间视图（Canvas/WebGL/GPU）/ >1000 常驻 | 同上 |
| ❌ 不接受 = 永久税但无收益 / 破坏治理单写者而无替代 / 伪造绿·假停 | 同上 |
| 约束 C1/C2/C4/C5/C6 | `§3 约束与假设` |
| 跨支线"待确认 / 未触达"纪律 | `§7-10`；`§12.3` 任务安排（受影响支线读-only 咨询） |
| 反模式 9/10（包揽空壳 / 只谈收益） | `§14-9`、`§14-10` |

---

## 5. 诚实边界（本索引的限度）

1. 本索引证明的是**归并与分类可回链**，不证明上游结论正确；上游 `[推断]` 仍需 R11 A/B。
2. 只做了 **3 处代码抽查**（`connect_event_stream` ×2、per-session Map、docstring），未逐行审计 WP2/WP3 引用的全部代码行。
3. 跨支线（f37/f39/f27/blackbox/模块8/模块10/模块12/共享桥）**全部未触达**；§1.5 暴露矩阵是技术面建议。
4. 契约变更（lane / blackbox add-only）**未发起**，仅为建议；本轮禁写 `public/`。
5. 未起实例、未重启核桥、未做 live；所有资源/时间墙约束未触发。
