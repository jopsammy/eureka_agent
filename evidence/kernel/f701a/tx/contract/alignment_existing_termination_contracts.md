# 与既有终止契约的对齐分析（TX-1 草案 · 供 V2/V3 裁决；**非裁决**）

> **动机**：仓库内**已存在**终止相关公共契约（f39「统一终止语义 V1」2026-11-06 人类批准）。TX 若另起一套同名/同义结构，即命中 IA-5「第二终止源」与 L-6「各自定义接口」。本文件只做**事实对齐与冲突登记**，不改任何既有契约、不替 PL/主线程裁决。
> **取证方式**：只读 `public/schema/subagent/*.schema.json` + `public/schema/CHANGELOG.md`（2026-11-06 条）。

## 一、既有事实（只读摘录）

| 对象 | 版本 | 语义层级 | 关键字段 |
|---|---|---|---|
| `subagent_cluster_actions.schema.json` → `TerminalRecord` | **2.0.0**（f39，MAJOR） | **产品侧动作收据 / 投影**（UI 集群终止记录） | `frameId`、`idempotencyKey`、`targetSessionId`、`parentSessionId`、`scope`、`affected`、`actor`、`state`、`cause`、`requestedAt`、`confirmedAt`、`evidence[]`（`kind ∈ action_receipt / idle_confirm / cancel_reason`）、`targetTurnId`、`targetTurnSource`、`affectedRuns[]`、`kernelOnlySessionIds[]`、可选 `targetRunId`/`cascade[]`/`reasonCode` |
| `root_terminal_record.schema.json` → `RootTerminalRecord` | **2.0.0**（f39） | 根会话语义的产品记录 | `actor ∈ guard\|human`、`state ∈ cancelled\|failed`、`cause ∈ arbitrated\|hung\|timeout\|human_terminated` |
| `subagent_state.schema.json` | 1.2.0（MINOR） | 运行状态投影 | 新增 `nodeActivity`（`running\|waiting_children\|completed\|terminal\|idle\|unknown`）、`runIncarnation` |
| `KernelAbortResponse`（同族 definitions） | 2.0.0 | 核 abort 响应形状 | `success`、`accepted`、`affectedSessionIds`（K_target：实际取消集合）、`confirmedAt` |

## 二、层级判定（结论：不构成第二真相，但必须显式对齐）

| 维度 | 既有 `TerminalRecord` | TX `TerminalEvent`（本草案） |
|---|---|---|
| 层级 | **产品/UI 动作收据**（有 `actor`/`frameId`/`evidence`） | **核真相**（真相热面 append-only，`durable=true`） |
| 权威 | 派生（不得作真相） | 唯一终止真相 |
| 粒度 | session 投影 + run 级 affected | per-session 单条 `session.terminal` |
| 消费者 | UI / 集群树 / 收据抽屉 | BP → IS / INT / F34 |
| 判"已终止"依据 | 产品记录 `confirmedAt` + `evidence` | `TerminalView.confirmed`（=status=confirmed ∧ integrity=verified） |

⇒ **正确关系**：`session.terminal`（TX）→ BP 投影 → f39 `TerminalRecord`（产品收据，`confirmedAt` 取自核 `confirmed_at`）。既有记录**继续作为产品面一等对象**，但其"已终止"必须由核确认驱动。

## 三、冲突登记（需 V2/V3 裁决；TX 不私裁）

| # | 冲突点 | 事实 | 风险 | 提议（仅建议） |
|---|---|---|---|---|
| **C-1** | `evidence.kind = idle_confirm` | f39 允许以 `idle_confirm` 作终止证据 | 与 TX `T-A2`「不得由 idle 推断」直接冲突；native 路径若沿用即 **L-2/乐观终止** | BP（V3）在 native 路径**禁用** `idle_confirm` 作为 confirmed 依据；compat-only 路径保留但须 `source=bridge_compat`、`confirmed=false` |
| **C-2** | `confirmedAt` 语义 | f39：产品确认窗口时间；TX：核 commit+verify 时间 | 同名不同义 → 双时间漂移 | 约定：native 路径 f39 `confirmedAt := 核 confirmed_at`（透传，不自算）；compat 路径另标 |
| **C-3** | `scope` 取值 | f39 `ClusterTerminateScope = subtree \| node`（`node` 已产品退役，legacy coerce）；TX = `node \| subtree \| set` | 交集语义不一致；`set` 无对位 | BP 映射表显式声明：`set` 在兼容视图按 `subtree` 或拆多条（V3 裁） |
| **C-4** | `affectedSessionIds`（K）vs `scope_snapshot.resolved_targets`（R） | K＝核 abort **实际取消的运行中集合**；R＝**意图快照集合**；`TerminalRecord.affected[]`＝cherry 投影（`session_*`）。三者不同集合，且未钉 id 空间 | 旧式（`cancelled ∩ ¬resolved ≠ ∅` 判越界 / `resolved\cancelled` 强制归因）会把**迟到后代误判越界**、把**空闲成员常态**判漏停 → 恒假红 | **C-4′（独立复核叶 B 提案，可整段替换）**：先归一到核 `ses_*`。设 `R_run`＝R 中 accepted 时仍在运行的子集，`L`＝`cascade_report.late_targets`，`F/M`＝failed/missing：<br>• 越界 FAIL ⇔ `K \ (R ∪ L) ≠ ∅`<br>• 漏停 FAIL ⇔ `R_run \ (K ∪ F ∪ M) ≠ ∅`<br>• `R \ K`（含空闲/已终态成员）＝常态，不判 FAIL<br>• `R_run` 缺失 ⇒ 漏停维度 **UNDECIDABLE**，不得以 `R\K` 代替<br>落地：`scope_snapshot` 增 `running_at_accept[]`（accepted 同批快照；V2/V3 裁）。详见 `review/B/recheck/c4_formula_proposal.md` |
| **C-5** | 版本族碰撞 | f39 在 `schema/subagent/**` 已用 2.0.0；TX 拟在 `schema/terminal/**` 用 1.0.0 | 同义不同族，易被误读为"同名同物" | 保持**不同族 + 不同名**（`TerminalRecord` vs `TerminalEvent`），在 CHANGELOG 与族 CHANGELOG 互相引用 |
| **C-6** | 谁定义"终止" | f39 标题为"统一终止语义 V1" | 与 F701-a J1（三重语义冻结）表述重叠 | 登记为一句话边界：**f39 = 产品/运行态终止记录语义；TX = 核 durable 终止事实语义**；两者组合而非替代 |

## 四、留给 V2/V3 的接口动作（不在本草案内实施）

1. **V2**（TX 契约冻结）需确认：本族命名（`terminal/*`）与 f39 族的关系声明写入 CHANGELOG 影响面。
2. **V3**（BP 事件契约 / 侧门）需裁：`TerminalRecord.confirmedAt` 的来源、`idle_confirm` 在 native 路径的处置、`scope=set` 的兼容映射、`affectedSessionIds` 对账口径。
3. **E1 登记**：若任何一方试图"改写对方语义"（如让 TX 适配产品收据字段，或让 f39 定义核确认）⇒ 语义主权冲突，交主线程 `[V]`，PL 不得私裁。

## 五、结论

- 本草案**不引入**第二终止源：`TerminalEvent` 是核真相，f39 记录是产品投影。
- 但两份契约**存在 4 处实质张力**（C-1/C-2/C-3/C-4），必须在 V2/V3 显式裁决，否则 BP 会以"兼容"为名把 pending 压成 idle（L-3）。
