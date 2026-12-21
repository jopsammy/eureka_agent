# L1 · 生命周期核心（状态机 + 初始化/冷启动 + 增量扳机点）草案

- 叶：L1 `lifecycle-core`（GL-LIFE 组，P1 并行设计叶）
- 日期：2026-11-13
- 性质：**只做设计**。不写产品代码、不改契约、不触碰 `public/**` / `.eureka/**` / `.anchors/**` / `modules/**` / cherry / `.trae/rules/**` / 根 `AGENTS.md` / `current-note.md`
- 上游（冻结基线，未改口径）：`lifecycle/GL_LIFE_GROUP_CONTRACT.md`、`.trae/specs/f37-anchor-discovery/{spec.md,decision.md,gap-plan.md,experiments.md}`、`gap/GAP_REPORT.md`、`gap/wp7_cold/findings.md`
- 下游：GL-LIFE 整合 `lifecycle-plan.md` → 人类裁决 → 后续执行批（不属本批）
- 状态：**本叶最小可验收单元完成（设计草案）**；不越级宣称整体闭合

> **强制召回块（逐字保留并向下传递）**
> 本节点在执行前必须显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（别名 lelouch / Zero）：先过门（多来源/多文件/多模块、多个独立部分、自建产物结论、需要独立核对），按角色读 `references/`；中层不得亲自包揽全部业务攻坚，必须最大化有效委派；结论必须外置独立核对。**后续每一级委派都必须逐字携带本召回块并继续向下传递；未携带的委派无效；所有节点未召回 = 未执行。**

---

## 0. 口径与字段字典

### 0.1 本叶三条写作纪律（承组级契约 §1.4）

1. **`现状事实`** 必须给 `file:line`；未经本人直读、只经他档登记的，标「经 `GAP_REPORT.md:行` 登记」。
2. **`[设计建议]`** 一律显式标注；未标注的判据不得当作已裁决契约。
3. 不可机测的断言标 `BLOCKED(reason)` / `UNDECIDABLE(reason)`；超时/缺证据**不得**写成「确认空/False」。

### 0.2 机判输入字段（状态机与冷启动共用）

> 全部字段的取值来源必须是**可落盘、可复核**的；不允许用「模型觉得」或「日志看起来」作为状态输入。

| 字段 | 取值 | 来源（建议落点） | 用途 |
|---|---|---|---|
| `index_present` | bool | `manifest_set.json` 存在且 JSON 可解析 | 冷启动判定 |
| `generation` | int | manifest_set / checkpoint `generation` | 代际隔离、幂等键 |
| `shard_status[shard]` | `pending` / `building` / `partial` / `complete` / `failed` | per-shard manifest | 片级可用性 |
| `shard_complete_ratio` | float 0..1 | `count(status=complete)/shard_count` | 覆盖率 |
| `root_hash` / `expected_root_hash` | str | 持久根 vs 重算根 | integrity 判定 |
| `integrity` | `ok` / `corrupt` / `unknown` | `verify()` / `integrity_check` | 隔离判定 |
| `journal_chain` | `ok` / `torn` / `unknown` | 分帧 CRC 链扫描 | 隔离判定 |
| `source_kind` | `persistent` / `rdcw_only` / `git_only` / `poll_only` / `none` | 变更源适配器自报 | 结构性降级判定 |
| `source_armed` | bool | watcher/reader 线程已启动 | UNKNOWN 判定 |
| `watermark` | `{q_event,q_write,q_effect}` | `WatermarkState.to_dict()` | 水位判据 |
| `source_watermark` | int | OS/VCS 当前水位（USN next_usn / git head） | 落后计算 |
| `lag` / `lag_bytes` | int | `source_watermark - q_event` / USN 字节差 | STALE 判定 |
| `overflow_count` | int | RDCW `TRUE+0B` 计数、USN 回绕计数 | STALE 判定 |
| `reconcile_covered` | bool | 最近一次对账覆盖全部 watch root | FRESH 必要条件 |
| `reconcile_last_completed_at` | ts | 对账完成时间 | 陈旧判定 |
| `blind_spot_flags` | set | `header_gt_4kb` / `scope_outside_watch` / `ignored_by_git` / `dir_event_only` | DEGRADED 判定 |
| `reader_status` | `ready` / `not_ready` / `read_only` | 读侧契约返回值 | 注入行为 |
| `lock_state` | `held` / `read_only` / `free` | `WriteLock.status()` | 多写者降级 |
| `op_in_progress` | `cold_init` / `rebaseline` / `drain` / `none` | 运行时操作台账 | 迁移判据 |

`[设计建议]` 上述字段应作为**单一状态快照对象**（`LifecycleSnapshot`）落盘：`{generation, state, state_reason, state_since, evidence_ref, 上表全部字段}`。任何状态变更必须写一条快照，且 `state_reason` 为枚举而非自由文本——否则「为什么现在是这个状态」不可机判。

---

## 1. §A 生命周期状态机（完整）

### 1.1 状态总览（8 态）

| # | 状态 | 一句话定义 | 与四值的关系 |
|---|---|---|---|
| S0 | `INITIALIZING` | 冷启动中：索引不存在或在首次建立，尚无任何完整代际 | 四值之外的新增态（四值描述「已有索引的新鲜度」，不描述「还没有索引」） |
| S1 | `FRESH` | 持久变更源 + 全片完成 + 对账覆盖 + 根哈希一致 | = 四值 `FRESH` |
| S2 | `STALE(rebaseline_required)` | 索引存在但落后超阈值/有溢出/有离线窗口未覆盖，必须重建基线 | = 四值 `STALE(rebaseline_required)` |
| S3 | `DEGRADED` | 能工作但结构性不完整：watcher-only、盲区标志、只读副写者 | = 四值 `DEGRADED` |
| S4 | `UNKNOWN` | 无法确认是否最新：无变更源 / 未 armed / 索引不可打开 | = 四值 `UNKNOWN` |
| S5 | `REBUILDING` | 已存在旧代际的前提下，显式基线重建进行中 | 新增态（`STALE` 的**执行态**） |
| S6 | `QUARANTINED` | 自检不通过（根哈希/CRC 链/片计数矛盾），结果不可信，已隔离 | 新增态（比 `UNKNOWN` 更强：**确定有问题**，不是「不知道」） |
| S7 | `DRAINING` | 安全关闭/交接：停止接收新 Δ，冲刷并释放租约 | 新增态（生命周期末端，非新鲜度） |

`[设计建议]` **不引入 `SERVING_PARTIAL` 独立态**：部分可用是 `INITIALIZING`（首次）或 `REBUILDING`（重建）或 `STALE`（旧代际残缺）的属性，用 `shard_complete_ratio` + `shard_status` 表达，避免状态爆炸。

### 1.2 状态定义表（定义 / 进入 / 退出）

| 状态 | 定义 | 进入条件（机判） | 退出条件（机判） |
|---|---|---|---|
| `INITIALIZING` | 首次建立索引；磁盘上无可用代际 | `op_in_progress=cold_init` **且** (`index_present=false` **或** 所有片状态 ∈ {pending,building,partial}) **且** `source_kind≠none` | → `FRESH`：`shard_complete_ratio=1.0` ∧ `integrity=ok` ∧ `root_hash=expected` ∧ `source_kind=persistent`；→ `DEGRADED`：同上但 `source_kind∈{rdcw_only,git_only}` 或 `blind_spot_flags≠∅`；→ `STALE`：完成但仍 `lag>lag_threshold` ∨ `overflow_count>0`；→ `UNKNOWN`：`source_armed=false`；→ `QUARANTINED`：`integrity=corrupt` ∨ `journal_chain=torn` ∨ 片计数矛盾；→ `DRAINING`：收到关闭/交接 |
| `FRESH` | 索引与磁盘一致，可作为闭合依据 | `index_present=true` ∧ `shard_complete_ratio=1.0` ∧ `integrity=ok` ∧ `root_hash=expected` ∧ `source_kind=persistent` ∧ `source_armed=true` ∧ `overflow_count=0` ∧ `lag≤lag_threshold` ∧ `reconcile_covered=true` ∧ `blind_spot_flags=∅` ∧ `lock_state=held` | → `STALE`：`lag>lag_threshold` ∨ `overflow_count>0` ∨ 离线窗口标记 ∨ `reconcile_covered=false`；→ `DEGRADED`：`source_kind` 降级 ∨ `blind_spot_flags≠∅` ∨ `lock_state=read_only`；→ `UNKNOWN`：`source_armed=false` ∨ 索引不可打开；→ `REBUILDING`：显式 rebaseline（人类/对账不一致）；→ `QUARANTINED`：自检失败；→ `DRAINING`：关闭/交接 |
| `STALE` | 落后已不可自愈，只能重建 | 由 `FRESH`/`INITIALIZING`/`DEGRADED`/`REBUILDING` 迁入，判据见上 | → `REBUILDING`：rebaseline 启动；→ `UNKNOWN`：源丢失；→ `QUARANTINED`：重建发现损坏；→ `DRAINING`。**不得直接回 `FRESH`**（见 §1.4） |
| `DEGRADED` | 能用但已知不完整 | `source_kind∈{rdcw_only,git_only}` ∨ `blind_spot_flags≠∅` ∨ `lock_state=read_only`（且 `integrity=ok`） | → `FRESH`：仅当 `source_kind` 升级为 `persistent` ∧ 一次**全覆盖对账**完成 ∧ `reconcile_covered=true` ∧ `blind_spot_flags=∅`；→ `STALE`：`lag>lag_threshold` ∨ `overflow_count>0`；→ `REBUILDING`：主动重建；→ `UNKNOWN`：源丢失；→ `QUARANTINED`；→ `DRAINING` |
| `UNKNOWN` | 无源/未 armed/不可打开 | `source_armed=false` ∨ `source_kind=none` ∨ 索引不可打开且原因不明 | → `INITIALIZING`：冷启动开始（无索引）；→ `REBUILDING`：重建（有旧索引）；→ `DEGRADED`：watcher 起来但无持久源；→ `QUARANTINED`：打开后发现损坏；→ `DRAINING` |
| `REBUILDING` | 旧代际仍在，新代际重建中 | `op_in_progress=rebaseline` | → `FRESH`：新代际全片完成 ∧ `integrity=ok` ∧ `root_hash=expected` ∧ `source_kind=persistent` ∧ `reconcile_covered=true`；→ `DEGRADED`：完成但源已降级；→ `STALE`：重建中断/超预算；→ `QUARANTINED`：重建校验失败；→ `UNKNOWN`：源丢失；→ `DRAINING`：暂停重建并关闭 |
| `QUARANTINED` | 确定有损坏，隔离 | `integrity=corrupt` ∨ `journal_chain=torn` ∨ (`root_hash≠expected` ∧ 重算仍不等) ∨ 片 `rows` 与 `entries` 矛盾 | → `REBUILDING`：修复/重建获授权；→ `INITIALIZING`：硬重置（弃索引、冷启动，需人类授权）；→ `DRAINING`。**不得回 `FRESH` / `DEGRADED`** |
| `DRAINING` | 安全关闭/交接 | 收到关闭/交接信号，或 `lock_state` 丢失且无法续租 | → `INITIALIZING` / `REBUILDING` / `DEGRADED` / `UNKNOWN`：重新打开后按 §1.6 重新分类。**不得直接回 `FRESH`** |

### 1.3 允许影响闭合 / 注入行为 / 用户可见文案

> 「影响闭合」= 该状态下的锚点发现结果是否可作为 GN-004 / 上交 / 闭合声明的事实依据。

| 状态 | 允许影响闭合？ | 注入行为 | 用户可见文案（中文、面向非专家） |
|---|---|---|---|
| `INITIALIZING` | **否** | `annotate_only`：只注入一条横幅，**零 claim 条目** | 「锚点索引正在首次建立（已完成 X/Y 片，约 P%）。这段时间里看不到的锚点**不代表不存在**，请勿据此判断『没有锚点』。完成后会提示。」 |
| `FRESH` | **是** | `allow`：正常声明头 + 信号卡 | 「锚点索引已与磁盘一致（最后核对：HH:MM，最近一次核对覆盖 N 个目录）。」 |
| `STALE` | **否**（须 rebaseline） | `annotate` + **禁止把 claim 当闭合证据**：可注入条目但前缀「〔可能过期〕」，并在横幅说明落后量 | 「索引落后于磁盘：可能有 N 处变更（含关机/重启期间）没算进来。**需要重新建立基线**后才能作为判断依据。现在显示的内容仅供参考。」 |
| `DEGRADED` | **否**（显式标注盲区） | `annotate`：条目前缀「〔可能不完整〕」+ 横幅列盲区 | 「现在只能监听运行期的文件变化，**关机期间的改动可能漏掉**。已知盲区：{4KB 以上头部 / 监听范围外路径 / git 忽略文件}。内容可用，但请在结论里注明『可能不完整』。」 |
| `UNKNOWN` | **否** | `annotate_only`：横幅 + 零 claim | 「**无法确认**索引是否最新（没有可用的变更监听）。请勿把当前锚点列表当作完整事实；如需可靠结果，请先执行一次完整核对。」 |
| `REBUILDING` | **部分**（仅 `complete` 片） | `annotate` + 只注入已完成片，未完成片显式 `not_ready` | 「索引正在重建（已完成 X/Y 片）。已完成部分可用，未完成部分**这次不参与**。重建完成后会提示。」 |
| `QUARANTINED` | **否**（禁止） | `deny`：不注入任何 claim；仅横幅 + 降级通道说明 | 「索引自检未通过（原因：{根哈希不一致 / 日志校验失败 / 分片数量矛盾}），已**隔离**。本次不得引用锚点索引；需要重新建立基线后再用。」 |
| `DRAINING` | **否** | `annotate`：只读最后一份完整视图 | 「索引正在安全关闭/交接，暂停接收新变更。当前显示的是关闭前的最后状态。」 |

`现状事实`：现行注入链在异常时**吞掉错误、返回空段**——`u0_hsg_signal.py:813-816`（`header_context` 抛异常仅 `_record_error` 后 `header={}`），`u0_hsg_signal.py:817-821`（`parts` 为空则原样返回用户文本）。这意味着**「索引坏了 / 没建好」与「确认没有声明头」在注入面上同形**，正是不变量 I-7 要禁止的形态。
`现状事实`：枚举本身有硬 cap 与固定后缀过滤——`u0_hsg_signal.py:281`（`HEADER_SCAN_MAX_FILES=64`）、`:282`（深度 6）、`:430-431`（达到上限即 `return`）、`:423`（只收 `.md`）；且候选集只来自 registry 前缀——`:398-400` 注释、`:405-406`（未知 scope 返回空列表）。⇒ 现状下「空」既可能是真无锚点，也可能是 cap/前缀/后缀过滤导致，**必须由状态机显式区分**。

### 1.4 状态迁移表（完整）

> `判据` 列即 §0.2 字段；`守卫` 列是迁移必须同时满足的附加条件。空 `守卫` = 无附加条件。

| # | from → to | 触发 | 判据 | 守卫 |
|---|---|---|---|---|
| T01 | `INITIALIZING` → `FRESH` | 冷启动完成 | `shard_complete_ratio=1.0` ∧ `integrity=ok` ∧ `root_hash=expected` ∧ `source_kind=persistent` ∧ `lag≤lag_threshold` ∧ `overflow_count=0` | 每片 `manifest.status=complete` 且 `rows` 与 `entries` 对账相等 |
| T02 | `INITIALIZING` → `DEGRADED` | 冷启动完成但源结构性不足 | 同 T01 的完整性条件 ∧ (`source_kind∈{rdcw_only,git_only}` ∨ `blind_spot_flags≠∅`) | 盲区清单非空且已写快照 |
| T03 | `INITIALIZING` → `STALE` | 完成后仍落后 | 完整性条件成立 ∧ (`lag>lag_threshold` ∨ `overflow_count>0`) | — |
| T04 | `INITIALIZING` → `UNKNOWN` | 源未 armed | `source_armed=false` | 保留已完成片，不写 `complete` |
| T05 | `INITIALIZING` → `QUARANTINED` | 自检失败 | `integrity=corrupt` ∨ `journal_chain=torn` ∨ 片计数矛盾 | 保存现场（不删旧片） |
| T06 | `INITIALIZING` → `DRAINING` | 关闭/交接 | 收到 drain 信号 | 冲刷已完成片 |
| T07 | `FRESH` → `STALE` | 落后/溢出/离线窗口 | `lag>lag_threshold` ∨ `overflow_count>0` ∨ `reconcile_covered=false` | 写 `state_reason` |
| T08 | `FRESH` → `DEGRADED` | 源降级/盲区/只读副写 | `source_kind∈{rdcw_only,git_only}` ∨ `blind_spot_flags≠∅` ∨ `lock_state=read_only` | 名额面存活 |
| T09 | `FRESH` → `UNKNOWN` | 源丢失/索引不可打开 | `source_armed=false` ∨ open 失败 | 记录 open 失败原因码 |
| T10 | `FRESH` → `REBUILDING` | 显式重建 | `op_in_progress=rebaseline` | 人类/对账不一致触发，留 `trigger_ref` |
| T11 | `FRESH` → `QUARANTINED` | 自检失败 | 同 T05 | 同 T05 |
| T12 | `FRESH` → `DRAINING` | 关闭/交接 | 收到 drain 信号 | 停收新 Δ |
| T13 | `STALE` → `REBUILDING` | 开始重建 | `op_in_progress=rebaseline` | — |
| T14 | `STALE` → `UNKNOWN` | 源丢失 | `source_armed=false` | — |
| T15 | `STALE` → `QUARANTINED` | 重建前/中发现问题 | 同 T05 | — |
| T16 | `STALE` → `DRAINING` | 关闭/交接 | 收到 drain 信号 | — |
| T17 | `DEGRADED` → `FRESH` | 源升级 + 全覆盖对账 | `source_kind=persistent` ∧ `reconcile_covered=true` ∧ `blind_spot_flags=∅` ∧ `lag≤lag_threshold` ∧ `integrity=ok` | 对账必须**覆盖全部** watch root；抽样不算 |
| T18 | `DEGRADED` → `STALE` | 落后/溢出 | `lag>lag_threshold` ∨ `overflow_count>0` | — |
| T19 | `DEGRADED` → `REBUILDING` | 主动重建 | `op_in_progress=rebaseline` | — |
| T20 | `DEGRADED` → `UNKNOWN` | 源丢失 | `source_armed=false` | — |
| T21 | `DEGRADED` → `QUARANTINED` | 自检失败 | 同 T05 | — |
| T22 | `DEGRADED` → `DRAINING` | 关闭/交接 | 收到 drain 信号 | — |
| T23 | `UNKNOWN` → `INITIALIZING` | 冷启动开始 | `index_present=false` ∧ `op_in_progress=cold_init` | — |
| T24 | `UNKNOWN` → `REBUILDING` | 重建开始 | `index_present=true` ∧ `op_in_progress=rebaseline` | — |
| T25 | `UNKNOWN` → `DEGRADED` | 仅 watcher 可用 | `source_kind=rdcw_only` ∧ `source_armed=true` | — |
| T26 | `UNKNOWN` → `QUARANTINED` | 打开发现损坏 | `integrity=corrupt` | — |
| T27 | `UNKNOWN` → `DRAINING` | 关闭/交接 | 收到 drain 信号 | — |
| T28 | `REBUILDING` → `FRESH` | 重建完成 | 同 T01 | 新代际 `generation+1`，旧代际保留只读 |
| T29 | `REBUILDING` → `DEGRADED` | 完成但源降级 | 同 T02 | — |
| T30 | `REBUILDING` → `STALE` | 重建中断/超预算 | 重建 worker 退出且 `shard_complete_ratio<1.0` | 保留已完成片 |
| T31 | `REBUILDING` → `QUARANTINED` | 重建校验失败 | `integrity=corrupt` ∨ 对账不等 | — |
| T32 | `REBUILDING` → `UNKNOWN` | 源丢失 | `source_armed=false` | — |
| T33 | `REBUILDING` → `DRAINING` | 暂停并关闭 | 收到 drain 信号 | 落 `rebuild_checkpoint` |
| T34 | `QUARANTINED` → `REBUILDING` | 修复/重建获授权 | `op_in_progress=rebaseline` | `authorized_by` 非空 |
| T35 | `QUARANTINED` → `INITIALIZING` | 硬重置 | 索引已丢弃 ∧ `op_in_progress=cold_init` | **人类显式授权** |
| T36 | `QUARANTINED` → `DRAINING` | 关闭/交接 | 收到 drain 信号 | — |
| T37 | `DRAINING` → `INITIALIZING` | 重开（无索引） | `index_present=false` | 租约已释放 |
| T38 | `DRAINING` → `REBUILDING` | 重开（有旧索引且需重建） | `index_present=true` ∧ `op_in_progress=rebaseline` | 租约已释放 |
| T39 | `DRAINING` → `DEGRADED` | 重开（仅 watcher） | `source_kind=rdcw_only` ∧ `source_armed=true` | — |
| T40 | `DRAINING` → `UNKNOWN` | 重开但无源 | `source_armed=false` | — |

> **完整性自检**：8 态 × 7 个可能目标 = 56 个有序对；本表定义 40 条合法迁移，其余 16 条全部列入 §1.5 非法迁移。

### 1.5 非法迁移与守卫

| 非法迁移 | 为什么禁止 | 守卫（必须走哪条路） |
|---|---|---|
| `INITIALIZING` → `FRESH` **当且仅当**任一片非 `complete` | 「半片当完整」是最典型的假绿 | 必须 T01 的全片条件；否则停 `INITIALIZING` 或转 `STALE` |
| `INITIALIZING` → `DEGRADED` / `STALE` 前未落 `state_reason` | 无理由降级 = 事后无法归因 | 写快照后才允许变更 |
| `STALE` → `FRESH` | 绕过 rebaseline，等于静默重建（违反四值判据精神） | 必须 `STALE → REBUILDING → FRESH` |
| `STALE` → `DEGRADED` | 用「结构性降级」掩盖「必须重建」的硬要求 | 只能先 `REBUILDING` 或停在 `STALE` |
| `DEGRADED` → `FRESH` 未经全覆盖对账 | watcher-only 靠「感觉好了」升 FRESH = 静默丢关机期变更 | T17 的 `reconcile_covered=true` 必须由一次完整对账写入 |
| 任何 `*` → `FRESH` 当 `source_kind∈{rdcw_only,git_only}` | 冻结口径：**watcher-only 永不 FRESH** | 先升级为 `persistent` |
| `QUARANTINED` → `FRESH` / `DEGRADED` | 隔离态不能被「重开一次」洗白 | 必须 `REBUILDING`（校验通过）或 `INITIALIZING`（人类授权硬重置） |
| `QUARANTINED` → `INITIALIZING` 无人类授权 | 丢弃索引是不可逆动作 | T35 的 `authorized_by` 必须非空 |
| `DRAINING` → `FRESH` | 关闭中不允许声明新鲜 | 必须重新打开并重分类（T37–T40） |
| `FRESH` → `INITIALIZING` | 有索引却回到冷启动 = 掩盖损坏 | 只能 `REBUILDING` / `QUARANTINED` |
| 任意迁移时 `generation` 回退 | 代际是幂等与去重的锚 | `generation` 单调不减，回退即 `QUARANTINED` |
| 任意迁移时 `root_hash` 在不同 `generation` 间复用 | 根哈希是新鲜度预言机 | 新代际必须新根；复用即 `QUARANTINED` |
| `REBUILDING` → `FRESH` 时旧代际被删 | 回退点被破坏 | 旧代际保留只读至少一个代数 |
| **其余未列出的有序对**（共 16 组，含 `INITIALIZING→REBUILDING`、`STALE→INITIALIZING`、`DEGRADED→INITIALIZING`、`UNKNOWN→FRESH`、`UNKNOWN→STALE`、`REBUILDING→INITIALIZING`、`QUARANTINED→STALE`、`QUARANTINED→UNKNOWN`、`DRAINING→STALE`、`DRAINING→QUARANTINED` 等） | 8 态共 56 个有序对，§1.4 仅定义 40 条；表外一律非法 | 实现层以 §1.4 **白名单表驱动**；表外即拒并记审计（不变量 I-9） |

### 1.6 迁移图

```mermaid
stateDiagram-v2
    [*] --> UNKNOWN: 启动/无索引无源
    UNKNOWN --> INITIALIZING: 冷启动开始
    UNKNOWN --> REBUILDING: 有旧索引需重建
    UNKNOWN --> DEGRADED: 仅 watcher 可用
    UNKNOWN --> QUARANTINED: 打开发现损坏
    UNKNOWN --> DRAINING: 关闭

    INITIALIZING --> FRESH: 全片完成+持久源+对账覆盖
    INITIALIZING --> DEGRADED: 完成但仅 watcher/有盲区
    INITIALIZING --> STALE: 完成但仍落后/有溢出
    INITIALIZING --> UNKNOWN: 源丢失
    INITIALIZING --> QUARANTINED: 自检失败
    INITIALIZING --> DRAINING: 关闭

    FRESH --> STALE: lag>阈值 / overflow / 离线窗口
    FRESH --> DEGRADED: 源降级 / 盲区 / 只读副写
    FRESH --> UNKNOWN: 源丢失 / 打不开
    FRESH --> REBUILDING: 显式重建
    FRESH --> QUARANTINED: 自检失败
    FRESH --> DRAINING: 关闭

    STALE --> REBUILDING: 开始重建
    STALE --> UNKNOWN: 源丢失
    STALE --> QUARANTINED: 重建中发现问题
    STALE --> DRAINING: 关闭

    DEGRADED --> FRESH: 源升级+全覆盖对账
    DEGRADED --> STALE: 落后/溢出
    DEGRADED --> REBUILDING: 主动重建
    DEGRADED --> UNKNOWN: 源丢失
    DEGRADED --> QUARANTINED: 自检失败
    DEGRADED --> DRAINING: 关闭

    REBUILDING --> FRESH: 新代际完成并校验
    REBUILDING --> DEGRADED: 完成但源降级
    REBUILDING --> STALE: 中断/超预算
    REBUILDING --> QUARANTINED: 校验失败
    REBUILDING --> UNKNOWN: 源丢失
    REBUILDING --> DRAINING: 暂停并关闭

    QUARANTINED --> REBUILDING: 授权修复
    QUARANTINED --> INITIALIZING: 授权硬重置
    QUARANTINED --> DRAINING: 关闭

    DRAINING --> INITIALIZING: 重开(无索引)
    DRAINING --> REBUILDING: 重开(需重建)
    DRAINING --> DEGRADED: 重开(仅 watcher)
    DRAINING --> UNKNOWN: 重开(无源)
    DRAINING --> [*]
```

ASCII（同语义，便于纯文本审阅）：

```text
                 ┌──────────── UNKNOWN ◄───────────────┐
                 │   ▲   ▲        ▲        ▲            │
     冷启动 ┌─────┘   │   │        │        │            │
            ▼         │   │        │        │            │
      INITIALIZING ───┘   │        │        │            │
        │  │  │  │        │        │        │            │
        │  │  │  └──► STALE ──► REBUILDING ─┼──► FRESH ──┘
        │  │  │           ▲         ▲   │    │      │
        │  │  │           │         │   │    │      │
        │  │  └──► DEGRADED ────────┘   │    │      │
        │  │           │  ▲             │    │      │
        │  │           │  └── FRESH ────┘    │      │
        │  │           ▼                     │      │
        │  └──────► QUARANTINED ◄────────────┘      │
        │                 │  ▲                      │
        └────────► DRAINING ◄┴──────────────────────┘
                        │
                        └──► (INITIALIZING | REBUILDING | DEGRADED | UNKNOWN)
```

### 1.7 不变量（每条给出违反检测）

| ID | 不变量 | 违反检测（机判） | 违反后果 |
|---|---|---|---|
| **I-1** | `INITIALIZING` **不得**被当作 `FRESH` | 任一片 `status≠complete` 时状态字面为 `FRESH` → 断言失败 | `QUARANTINED` + 告警 |
| **I-2** | watcher-only **永不** `FRESH` | `source_kind∈{rdcw_only,git_only}` ∧ `state=FRESH` → 断言失败 | 强制降 `DEGRADED` |
| **I-3** | `QUARANTINED` **不得**进入闭合判定 | 闭合提交的 preflight 若读到 `state=QUARANTINED` → 拒绝 | 上交被拒，返回理由 |
| **I-4** | 只有 `FRESH` 可影响闭合 | `state≠FRESH` ∧ 结果被引用为闭合证据 → 审计红 | 结果降级为「参考」 |
| **I-5** | 无静默降级 | 任何状态变更缺 `state_reason`/`state_since`/`evidence_ref` | 迁移被拒 |
| **I-6** | 代际单调 | `generation` 回退或跨代复用 `root_hash` | `QUARANTINED` |
| **I-7** | **超时/未就绪 ≠ 空** | `not_ready` 被格式化为「无锚点」/空列表 | 注入面断言失败（器械自检） |
| **I-8** | 根哈希唯一性 | 同 `generation` 出现两个不同 `root_hash` | `QUARANTINED` |
| **I-9** | 迁移只能沿 §1.4 | 出现 (from,to) 不在表内 | 迁移被拒 + 审计 |
| **I-10** | 隔离不自动解除 | `QUARANTINED` 未经 `authorized_by` 直接迁移 | 迁移被拒 |

### 1.8 状态机机判伪代码（`[设计建议]`，供实现直接照抄）

```python
def classify(s) -> State:
    # 1) 确定性损坏优先：这是「确定有问题」，不是「不知道」
    if (s.integrity == "corrupt" or s.journal_chain == "torn"
            or (s.root_hash != s.expected_root_hash and s.rehash_attempted)):
        return QUARANTINED
    # 2) 生命周期操作态
    if s.op_in_progress == "drain":      return DRAINING
    if s.op_in_progress == "rebaseline": return REBUILDING
    # 3) 无源 ⇒ 不可判
    if not s.source_armed or s.source_kind == "none":
        return UNKNOWN
    # 4) 初次建立
    if not s.index_present:
        return INITIALIZING if s.op_in_progress == "cold_init" else UNKNOWN
    # 5) 覆盖率未满：首次未完成 = INITIALIZING；有旧代际残缺 = STALE
    if s.shard_complete_ratio < 1.0:
        return INITIALIZING if s.op_in_progress == "cold_init" else STALE
    # 6) 落后/溢出/对账未覆盖 ⇒ 必须重建
    if s.overflow_count > 0 or s.lag > s.lag_threshold or not s.reconcile_covered:
        return STALE
    # 7) 结构性不足 ⇒ 显式降级
    if s.source_kind in ("rdcw_only", "git_only") or s.blind_spot_flags:
        return DEGRADED
    if s.lock_state == "read_only":
        return DEGRADED
    # 8) 唯一可影响闭合的状态
    return FRESH
```

**顺序即语义**：任何实现若把第 6 步放在第 7 步之后，会让「落后且 watcher-only」错判为 `DEGRADED` 而掩盖必须重建——这是 §1.5 明确禁止的形态。

---

## 2. §B 初始化 / 冷启动协议

### 2.0 通用契约（六个场景共用，先冻结）

#### 2.0.1 片级状态与读侧 `not_ready` 契约

`[设计建议]` 每片一个 manifest：

```json
{
  "shard_id": 3, "generation": 7, "status": "partial",
  "rows": 500, "max_anchor": "anch_...", "root_hash": "sha256:...",
  "byte_budget": 262144, "input_watermark": 12345,
  "started_at": "...", "updated_at": "...", "retry_count": 0,
  "reason": ""
}
```

片状态取值（**冻结为 5 值**）：`pending` → `building` → `partial` → `complete` | `failed`。

读侧契约（`not_ready` 必须显式，不得返回空列表）：

```python
def read_shard(shard_id) -> ShardRead:
    m = load_manifest(shard_id)                 # 只读 manifest，不猜
    if m is None:                return not_ready(reason="manifest_missing")
    if m.status == "pending":    return not_ready(reason="manifest_status=pending")
    if m.status == "building":   return not_ready(reason="manifest_status=building")
    if m.status == "partial":    return not_ready(reason="manifest_status=partial")
    if m.status == "failed":     return not_ready(reason="manifest_status=failed")
    if not verify_root(m):       return not_ready(reason="root_mismatch")   # 不得读畸形片
    return ok(rows=m.rows, root=m.root_hash)
```

**关键区分（I-7）**：

| 读侧返回 | 注入面必须表达为 | 不得表达为 |
|---|---|---|
| `not_ready(reason=…)` | 「第 N 片尚未就绪（reason），**这部分未参与本次判断**」 | 「没有锚点」/空段 |
| `ok(rows=0)` | 「该片**已就绪**，确认无声明头」 | 「未就绪」 |
| 读超时 | 「**当前不可判定**（超时）」+ `UNDECIDABLE` | 「空」/`False`/`0 条` |

`现状事实`：现行实现无此契约——`exp3/e3_cui/cui_impl.py:291-311`（完成才暴露统计、无逐片可用性），登记为 **GAP-C4**（`GAP_REPORT.md:189`）；wp7 的 `reader.not_ready_probe` 已证明「半片 → `not_ready`」可机判（`gap/wp7_cold/findings.md:72,83`）。

#### 2.0.2 「不阻塞 agent 启动」的具体边界

> 判据不是「快不快」，而是**这条路径上有没有一个「必须等索引」的同步点**。

| 路径 | 是否允许降级返回 | 允许的降级返回 | 硬边界 |
|---|---|---|---|
| agent 启动 / 会话创建 / `POST /api/session` | **是（必须）** | 不读索引；索引状态延后探测 | 不得在会话创建路径上做任何索引 IO |
| 首 token / prompt 发送 | **是（必须）** | `prepare_prompt` 立即返回，索引未就绪则注入 `annotate_only` 横幅 | 注入段构建必须有**硬超时**（建议 ≤50ms），超时=横幅，不是空 |
| 注入段格式化（`prepare_prompt`） | **是** | 只读 `complete` 片；未完成片 `not_ready` 显式计入横幅 | 禁止在注入路径触发建片 / 全扫 / 对账 |
| anchor 查询 / 信号卡 / 诊断 | **是** | 只读已完成片；返回 `state` + 覆盖率 | 禁止同步等待后台 worker |
| 健康检查 / 状态查询 | **是** | 返回最近快照（可能毫秒级旧） | 不得触发 `verify()` 全量 |
| 闭合声明 / GN-004 上交 preflight | **否** | 仅有界等待（建议 ≤2s）：拿得到 `FRESH` 证据则过，否则**显式返回 `STALE/DEGRADED/UNKNOWN` 拒绝理由** | 超时必须是「不可判定」而非「通过」 |
| 显式 rebaseline 提交 / 迁移导入校验 | **否** | 有界等待 + 进度回报 | 必须给出 `deadline`，超时回 `STALE` |
| 完整性校验 `verify()` | **否**（但可后台） | 后台执行，结果发布后状态迁移 | 前台只读最近结论 |

`现状事实`：`u0_hsg_signal.py:812` 的 `header_context(...)` 在 `prepare_prompt` 内同步调用，`:813-816` 捕获异常后降级为空段——**降级方向对了（不阻塞），但降级结果错了（空 = 假绿）**。

#### 2.0.3 后台 worker 优先级

`[设计建议]` 单写者前提下按**固定优先级 + 可抢占**调度：

| 级别 | 任务 | 理由 | 抢占规则 |
|---|---|---|---|
| P0 | 读侧查询（注入/诊断） | 直接面向用户回合 | 永不被后台任务阻塞；分片隔离保证不争同一 DB 写锁 |
| P1 | Δ ingest + 提交（热路径） | 落后会扩大 `lag` → 掉状态 | 可抢占 P2/P3/P4 |
| P2 | 基线分片构建（`INITIALIZING`/`REBUILDING`） | 冷启动成本 | 让位 P0/P1；每片之间检查取消位 |
| P3 | 周期对账 / rebaseline 追平 | 决定 `FRESH` 恢复 | 让位 P1；按预算分片 |
| P4 | GC / compaction / 预热 | 纯优化 | 仅空闲执行 |

实测支撑：wp7 分片方案下「构建 9 片的同时 reader 查已完成的 shard 0」，p95 仅 **1.10×** 空闲（核验值 1.08×），reader 查询 3487 次、最长间隔 10.2ms（`gap/wp7_cold/findings.md:76-83`；`GAP_REPORT.md:132`）。⇒ **P0 与 P2 可共存**，无需互斥锁。

#### 2.0.4 manifest 原子发布

`[设计建议]` 两级发布，均「写完 + fsync + rename + fsync(dir)」：

1. **片级**：`shard_N.db.tmp` → fsync → `rename → shard_N.db`；随后 `manifest_N.json.tmp` → fsync → rename。
2. **集合级**：`manifest_set.json.tmp`（含 `{generation, shard_count, shards:[...], complete_count, root_hash, published_at}`）→ fsync → rename；最后写 32-byte `ROOT`。

不变式：
- 任一片 `status=complete` **必须**先有可打开的 final DB；`.tmp` 存在而 final 不存在 ⇒ `partial`（wp7 已实测：中途中断时「最终 DB 不存在、manifest=partial」`gap/wp7_cold/findings.md:71`）。
- `manifest_set.complete_count` 必须等于 `count(status=complete)`，否则 `QUARANTINED`。
- 旧代际目录不删；新代际发布后旧代际降为只读回退点。

#### 2.0.5 重复启动幂等

`[设计建议]` 幂等键 = `(generation, shard_id, input_watermark)`；行级键 = `(path, content_oid)`。

| 场景 | 行为 |
|---|---|
| 片 `complete` 且 `root_hash` 与重算一致 | **跳过**（不重建、不重写） |
| 片 `partial` | 从 `rows`（行水位）续建；按 `path` 字典序确定性排序，保证续跑可复现 |
| 片 `failed` | `retry_count+1`；超过上限（建议 3）转 `QUARANTINED` 或人工 |
| 两个进程同时启动 | `WriteLock` 先到者 `held=true`，后到者 `read_only=true`（`cui/lock.py:237,350`）；后到者**不得**写片，只读已完成片 |
| 同一 `(path, content_oid)` 重复进入 | 合并为一条，`duplicates` 计入统计；终态 `unique==rows==N` |

实测：wp7 两次结构性中断（片边界 `os._exit(7)`、片内 500 行 `os._exit(7)`）后续跑得 **`final=10000 / unique=10000 / dup=0`**，`resume_started_from=3`（`gap/wp7_cold/findings.md:70-74`；`GAP_REPORT.md:131`）。

#### 2.0.6 分片几何与成本口径

| N | 片数（建议） | 片内行数 | 实测 / 外推 | 依据 |
|---|---|---|---|---|
| 1e4 | 4 | 2.5k 文件/片 | 索引 **0.044s**（真实语料；语料物化 6.49s 另计） | `GAP_REPORT.md:129`、`gap-plan.md:78` |
| 1e5 | 10 | 1e4 | **1.192s**，83.9k rows/s | `GAP_REPORT.md:130` |
| 1e6 | 8（或 10） | ~125k | **11.92s**（外推，核验修正；findings 的 8.76s 为 stale） | `GAP_REPORT.md:133,201` |
| 1e7 | 80 | 125k | 构建 141–219s，索引 ~2GB | `gap-plan.md:63,89` |
| 1e8 | — | — | 本机**不可达**（~20.5GB、≥23.5min 下界） | `GAP_REPORT.md:209-215` |

> 口径提醒：wp7 的 1e6 值有两个来源冲突（8.76s vs 11.92s），**以 `result.json` 的 11.92s 为准**（`GAP_REPORT.md:201`）。1e4 的 0.044s 是**索引段**，不含语料物化——对外表述必须写「索引 0.044s / 冷启动总墙 6.5s+0.04s」，否则构成夸大。

### 2.1 场景 1 · 空索引首次启动

| 字段 | 内容 |
|---|---|
| **状态** | `UNKNOWN` → `INITIALIZING` |
| **触发** | 进程启动，`index_present=false`，`source_armed=true`，无旧代际 |
| **机制** | ① 创建代际目录 `gen_0`；② 写 `manifest_set` 的**空骨架**（`complete_count=0`，全部片 `pending`）；③ 启动 P2 后台 worker；④ 立即把 reader 置 `not_ready` 并允许注入 `annotate_only` 横幅；⑤ 按片构建。`[设计建议]` |
| **用户可见行为** | 「锚点索引正在首次建立（已完成 X/Y 片，约 P%）。这段时间里看不到的锚点**不代表不存在**。」注入段只有横幅、零 claim。 |
| **恢复** | 无需人工；worker 自然完成 → T01/T02/T03。失败按场景 3/4 处理。 |
| **验收** | ① 启动到首 token **不被索引阻塞**（注入路径 P99 ≤50ms）；② 首片完成前注入段**必须**含横幅且 `claims=0`；③ 完成后 `INITIALIZING` 若残留即 I-1 违反。 |
| **回退** | 删 `gen_0`（未发布代际可弃），重新冷启动；旧代际不存在故无数据损失。`feature flag: lifecycle.cold_start=off` → 退回同步首跑（不推荐，会阻塞注入）。 |

### 2.2 场景 2 · 首次基线 Ω(N)

| 字段 | 内容 |
|---|---|
| **状态** | `INITIALIZING`（进行中）→ `FRESH` / `DEGRADED` / `STALE` |
| **触发** | 场景 1 的 worker 开始逐片全量枚举 + D2 抽取 |
| **机制** | ① 枚举按 `watch_root` 分片（按文件数或字节双重上界）；② 每片写 `building` → `partial` → `complete`；③ **按字节预算分段**（建议 256KB，禁止按文件数 2000 的旧口径）；④ reverse 分段 + 段清单原子发布；⑤ 每片提交后推进 `manifest_set`。`[设计建议]` |
| **用户可见行为** | 进度横幅（片粒度，非百分比造假）；完成瞬间给一次性提示「索引已建立，共 N 条声明，覆盖 M 个目录」。 |
| **恢复** | 中断 → 场景 3/4。 |
| **验收** | ① 1e4 索引段 ≤0.5s（实测 0.044s）；1e5 ≤5s（实测 1.192s）；② **零 `CUI-E-204`**，`max_segment<1MB`；③ `entries == 语料 anchors`（wp7 R4：5013==5013）；④ `sum(shard.rows)==entries`（R5）；⑤ 构建期注入 p95 <5× 空闲（实测 1.08–1.10×）。 |
| **回退** | `BASELINE_BYTE_BUDGET=legacy(2000 files)` 会触发 `CUI-E-204`（GAP-C1，`GAP_REPORT.md:152`）——**该回退项本身不合格**，只作故障复现用。 |

`现状事实`：现行 `BASELINE_CHUNK=2000` 按**文件数**分段，2KB 载荷 1e4 时单帧 20.24MB → `CUI-E-204`（`exp3/e3_cui/cui_impl.py:118-121`；`GAP_REPORT.md:152`；`gap/wp7_cold/findings.md:109-114`）。
`现状事实`：基线是**单线程同步循环**，checkpoint 内联在 ingest 循环里（`exp3/e3_cui/cui_impl.py:248-269`；登记 GAP-C2，`GAP_REPORT.md:170`）。
`现状事实`：journal 单帧上限 1MB（`cui/core/journal.py:25` `DEFAULT_MAX_FRAME_BYTES=1_048_576`；`:71-73` 超限抛 `CUI-E-204`）。
`现状事实`：sqlite 适配器 `journal_mode=WAL` + `synchronous=FULL`（`cui/adapters/sqlite/storage.py:106-107`），且每次 `append_journal` 都先查 `_last_seq_and_hash`/`_next_offset` 再 commit（`:169-179`、`:181-222`）→ 1e4 基线 87.43s（`GAP_REPORT.md:69`）。

### 2.3 场景 3 · 部分基线（半片 / 中断）

| 字段 | 内容 |
|---|---|
| **状态** | `INITIALIZING`（`shard_complete_ratio<1`，`op_in_progress=cold_init`）；若已有旧代际则 `STALE` |
| **触发** | 进程崩溃 / 断电 / 用户取消 / 片 `failed` |
| **机制** | ① 片内提交以**字节预算**为单位，落 `manifest.status=partial` + `rows`；② final DB 不存在时**不得**将 manifest 置 `complete`（`.tmp` 存在也不算）；③ reader 对该片一律 `not_ready(reason=manifest_status=partial)`；④ `manifest_set.complete_count` 只统计 `complete`。`[设计建议]` |
| **用户可见行为** | 「索引尚未建完（已完成 X/Y 片）。未完成的片这次不参与判断。」注入只含已完成片 + 显式缺口说明。 |
| **恢复** | 见场景 4。 |
| **验收** | ① **半片不得冒充完整**：`status=partial` 时 `read_shard` 必须 `not_ready`（wp7 R2 红先证：反事实断言「partial 标 complete」必失败）；② `manifest_set.complete_count == count(status=complete)`；③ 部分完成时注入段必须出现「未完成片」字样（器械自检：`not_ready` 计数 >0）。 |
| **回退** | 丢弃未发布代际目录，重跑场景 1；已 `complete` 的片保留可复用。 |

### 2.4 场景 4 · 断点续跑

| 字段 | 内容 |
|---|---|
| **状态** | `INITIALIZING` / `REBUILDING`（续跑不改变状态，只推进片进度） |
| **触发** | 新进程启动时读到 `manifest_set` 内有 `partial`/`failed` 片 |
| **机制** | ① 计算 `resume_from = min{shard | status≠complete}`；② `partial` 片按 `rows` 行水位续写（排序键 `path` 保证确定性）；③ 已 `complete` 片**跳过并校验** `root_hash`；④ 行级去重键 `(path, content_oid)`，提交批量 500/事务；⑤ 全程可取消，取消即停并保持 `partial`。`[设计建议]` |
| **用户可见行为** | 「正在从第 K 片继续建立（上次中断于第 K 片第 R 行）。」不重复计入已完成的片。 |
| **恢复** | 反复中断可反复续跑；`retry_count>3` → `failed` → 转人工/`QUARANTINED` 评估。 |
| **验收** | ① `final_rows == N ∧ unique == N ∧ duplicates == 0`（wp7 R1）；② `resume_started_from == 首个非 complete 片`（wp7 实测 3）；③ 续跑耗时 ≈ 剩余片比例 × 全量（允许 ±30%）；④ 全程零 `CUI-E-204`。 |
| **回退** | 若续跑产生 `duplicates>0` 或 `final_rows>N`，立即停并 `QUARANTINED`（说明行水位不可信），回场景 1 全量重建。 |

实测：`gap/wp7_cold/findings.md:68-74`、`GAP_REPORT.md:131`。

### 2.5 场景 5 · 预构建索引导入（版本 / 漂移校验）

| 字段 | 内容 |
|---|---|
| **状态** | `UNKNOWN` → `REBUILDING`（校验期）→ `FRESH` / `QUARANTINED` |
| **触发** | 随包/随镜像带入一份索引（`index_present=true` 但非本机产生） |
| **机制** | ① 校验三元组：`schema_version`（`cui.constants.CORE_VERSION`/`ROOT_STRUCT_VERSION`）、`extractor_version`、`hash_alg`；② 校验 `generation` 与 `manifest_set.root_hash` 自洽；③ **抽样重算**（建议 ≥1% 且 ≥100 文件）比对 `content_oid`；④ 抽样不一致率 >0 → `QUARANTINED`；⑤ 通过后仍需一次**全覆盖对账**才允许进 `FRESH`（因导入索引与本地磁盘可能已漂移）。`[设计建议]` |
| **用户可见行为** | 「已载入预构建索引，正在核对与本机磁盘是否一致（抽样 X/Y）。核对完成前结果仅供参考。」 |
| **恢复** | 校验不过 → 场景 1 重建（弃导入索引）。 |
| **验收** | ① 版本不匹配必须拒绝加载（不得「尽力兼容」）；② 抽样不一致率 0 才可 `FRESH`；③ 导入后首次对账必须写 `reconcile_covered=true` 才允许 T17/T28。 |
| **回退** | `feature flag: lifecycle.prebuilt_import=off`，忽略随包索引强制本地冷启动。 |
| **判定** | 版本/漂移校验的**阈值**（1% 抽样是否足够）尚未标定 → 见 §5 `UNDECIDABLE`。 |

### 2.6 场景 6 · 迁移导入（旧索引 / 旧 manifest）

| 字段 | 内容 |
|---|---|
| **状态** | `QUARANTINED`（迁移期）→ `REBUILDING` → `FRESH` |
| **触发** | 检测到旧版 manifest（缺 `generation` / 缺 `shard_status` / 旧 op 词表 `change|add|unlink`） |
| **机制** | ① **迁移期强制隔离**：旧索引不得直接服务注入（因词表不一致会静默错配——CUI `change/add/unlink` vs HTM1 `modify/add/delete`，GAP-D1）；② 建立新代际 `generation+1`，按新 schema 重写；③ 旧代际保留只读作为回退点；④ 迁移落 `provenance={source_generation, migrated_at, migration_version}`。`[设计建议]` |
| **用户可见行为** | 「检测到旧版索引，正在升级（旧索引不参与本次判断）。升级完成后会提示；如需回退可保留旧版本。」 |
| **恢复** | 迁移失败 → 回旧代际只读（`STALE`，不可闭合）或重建。 |
| **验收** | ① 旧词表与新词表**双喂等价**（同一 fixture 双跑结果一致）；② 迁移期间 `QUARANTINED`，注入 `deny`；③ 迁移后 `integrity=ok` ∧ `entries` 对账相等；④ 旧代际可打开只读且 `verify=ok`。 |
| **回退** | 切回旧代际只读 + 标 `STALE`；不自动删除旧代际（保留 ≥1 个代数）。 |

`现状事实`：词表不一致已登记为 GAP-D1（`cui/core/runtime.py:892`、`cui/root/tree.py:788-824`、`exp3/adapters/htm1.py:301-322`；见 `GAP_REPORT.md:150`）。本叶未直读上述三处，引用经 GAP 登记。

### 2.7 冷启动验收判据（可机判汇总）

| ID | 判据 | 阈值 | 当前状态 |
|---|---|---|---|
| CS-1 | 1e4 分片索引段 | ≤0.5s | ✅ 实测 0.044s |
| CS-2 | 1e5 分片总构建 | ≤5s | ✅ 实测 1.192s |
| CS-3 | 1e6 构建 | ≤30s | ⚠️ 外推 11.92s（**未实测**） |
| CS-4 | 构建期注入 p95 比 | <5×（红线 >10×） | ✅ 实测 1.08–1.10× |
| CS-5 | 续跑终态 | `final=unique=N, dup=0` | ✅ 实测 |
| CS-6 | 半片冒充完整 | 必须为 0 次 | ✅ wp7 R2 红先证通过 |
| CS-7 | 单帧超限 | `CUI-E-204` 出现次数 = 0 | ❌ 现状必现（GAP-C1），修复后达标 |
| CS-8 | 启动阻塞 | 会话创建/首 token 路径上索引同步点 = 0 | ❓ 需实现期机测（当前注入为空段降级，判据不可直接套用） |
| CS-9 | 幂等双启 | `duplicates=0` 且不重写 `complete` 片 | ✅ 设计可判（wp7 续跑等价实证） |
| CS-10 | RSS | 1e6 构建 <200MB | ✅ 实测 34.95MB@1e5、量级安全 |

---

## 3. §C 增量扳机点表

### 3.1 七个扳机（逐条）

> 所有扳机统一产出**单一 `ChangeRecord`**（`op ∈ add|modify|delete|rename`, `path`, `from?`, `anchor_id?`, `content_oid?`, `before_hash?`, `version`、`change_seq`、`source`）。桥接层只映射不做语义裁决（承 `gap-plan.md:19-25,44-48`）。

#### A1 · 写路径自注册

| 项 | 内容 |
|---|---|
| **触发条件** | 合法写路径（Homura/治理写入、受管工具写）落盘时同步登记一条 `ChangeRecord` |
| **优先级** | **P0（热路径，最高）** |
| **去重键** | `(path, content_oid, source=a1)`；同事务内多次写同文件合并为最后态 |
| **失效/降级** | 旁路写（不走受管路径）不产生事件 → 覆盖率缺口，必须由 RDCW/对账兜底并标 `DEGRADED`；Homura 停摆时本扳机**整体失效**（但发现层不因此停摆，承 C-AD-8） |
| **成本量级** | O(1)/次；实测写索引 10,860 行/s、按 id 71.6µs（`experiments.md:19` E3） |
| **进入状态** | 不改变状态；仅推进 `q_event`/`q_write` |
| **与其它扳机先后** | 最先（权威 push）；先于 RDCW 去重；与 USN 冲突时 A1 胜（权威性更高） |

#### RDCW · watcher（ReadDirectoryChangesW）

| 项 | 内容 |
|---|---|
| **触发条件** | 卷/目录变更通知到达消费线程 |
| **优先级** | **P1（异步热路径）** |
| **去重键** | `(path, content_oid)`；目录事件按路径类型快照标注后剔除父目录 `modify`（GAP-S5） |
| **失效/降级** | ① `TRUE + lpBytesReturned=0` ⇒ **溢出**，必须 `overflow_count++` 并强制 rebaseline（否则静默丢事件）；② 停机窗口无事件 ⇒ 只能靠周期对账；③ watcher-only ⇒ 结构性 `DEGRADED`，永不 `FRESH` |
| **成本量级** | O(Δ)；实测 1e3/1e4 捕获 100%，延迟 p95 0.58–1.17ms（`GAP_REPORT.md:89-94`） |
| **进入状态** | 溢出 → `STALE`；无持久源 → `DEGRADED` |
| **与其它扳机先后** | 次于 A1；与 USN 二选一为主源；触发后**必须**由周期对账收敛 |

#### USN（提权）

| 项 | 内容 |
|---|---|
| **触发条件** | 读线程拉取 USN 记录（`FSCTL_READ_USN_JOURNAL`）越过 `next_usn` |
| **优先级** | **P1**（push，但可滞后） |
| **去重键** | `(file_ref/usn, path, content_oid)` |
| **失效/降级** | ① 当前 `CreateFileW(\\.\D:)` → `WinError 5`，**`BLOCKED`**（`GAP_REPORT.md:98`、`experiments.md:18`）；② 回绕（落后 > 保留窗口）⇒ `STALE(rebaseline_required)`；③ 非 NTFS ⇒ 转 git/轮询 |
| **成本量级** | O(Δ) |
| **进入状态** | 可用时为 `FRESH` 的必要条件；回绕 → `STALE` |
| **与其它扳机先后** | 与 RDCW 互斥为主源（择优而非叠加，避免双计） |

#### Git stat-cache

| 项 | 内容 |
|---|---|
| **触发条件** | 会话边界 / hook 时读 `git status --porcelain` + `stat`（不读内容） |
| **优先级** | **P2（pull，低频）** |
| **去重键** | `(path, blob_oid)`；`blob_oid` 相同即便 `mtime` 变也**不重抽** |
| **失效/降级** | `.gitignore` 盲区、非 git 工作区失效 ⇒ `DEGRADED` + `blind_spot_flags+=ignored_by_git` |
| **成本量级** | O(Δ_files)；仅 stat，不读全文 |
| **进入状态** | 作为唯一源时 → `DEGRADED`（结构性，同 watcher-only 口径） |
| **与其它扳机先后** | 在会话边界跑，晚于 A1/RDCW；可覆盖「关机期」但不如 USN 细 |

#### 周期对账（reconcile）

| 项 | 内容 |
|---|---|
| **触发条件** | 定时（建议 ≥10min 一次，可配）/ 状态机进 `STALE` 后自动触发 / 人类手动 |
| **优先级** | **P3（仅基线/对账窗口，永不进热路径）** |
| **去重键** | `(path, content_oid)`；以对账窗口 `window_id` 为事务边界 |
| **失效/降级** | 预算耗尽 → 记 `reconcile_covered=false`（不得当作已覆盖）；中断可续（按水位） |
| **成本量级** | O(N)，**分片、限速、可中断**；实测 1e5 全扫 159.5ms vs 索引 0.95ms（78×，`GAP_REPORT.md:50`），1e7 全扫外推 ≈16s |
| **进入状态** | 完成且覆盖全部 root ⇒ 是 `FRESH` 的必要条件；未完成 ⇒ `STALE` |
| **与其它扳机先后** | 最后兜底；对账结果**覆盖**热路径的漏检（以磁盘为真相） |

#### 会话边界

| 项 | 内容 |
|---|---|
| **触发条件** | 会话创建 / 恢复 / 关闭；`prepare_prompt` 首次进入；RN-004 边界（`pre_closure`/`pre_high_risk`） |
| **优先级** | **P1（每会话一次；检测 O(1)，可触发 O(Δ) 排空）** |
| **去重键** | `(session_id, boundary_kind)`；同一会话同一类边界只跑一次 |
| **失效/降级** | 长会话内无边界 ⇒ 不得依赖它做新鲜度保证（必须靠 pre-injection 检查兜底） |
| **成本量级** | 检测 O(1)（根哈希/水位比对，实测 3.45µs 与 N 无关，`experiments.md:21` E5）；若顺带 drain git stat → O(Δ_files) |
| **进入状态** | 检测到落后 → `STALE`；不改变时保持 |
| **与其它扳机先后** | 在 pre-injection 之前或同一事务；不得替代 pre-injection |

`现状事实`：会话边界目前只做**卡片注入**，不做新鲜度检查——`u0_hsg_signal.py:788-806`（`session_start`/`session_resume` 卡片）、`:824-840`（治理提交映射到 `pre_closure`/`pre_high_risk`）。⇒ 现状「会话边界」是**通知扳机**，不是**一致性扳机**。

#### 注入前检查（pre-injection）

| 项 | 内容 |
|---|---|
| **触发条件** | 每次 `prepare_prompt` 组装注入段之前 |
| **优先级** | **P0（热路径，每次回合）** |
| **去重键** | `(session_id, turn_hash, watermark_snapshot)`；同回合重复调用合并 |
| **失效/降级** | 超时（建议 ≤50ms）⇒ 注入 `annotate_only` 横幅 + `UNDECIDABLE`，**不得**当作空 |
| **成本量级** | O(1)：`root_hash` / `q_event` 与 `source_watermark` 比对；实测 3.45µs（`experiments.md:21`） |
| **进入状态** | 不一致 → `STALE`/`DEGRADED`（按判据）；一致 → 保持 `FRESH` |
| **与其它扳机先后** | **最后一道闸**：所有其它扳机的结果最终由它在注入前确认；它**不产生** Δ，只**判定可否信** |

`现状事实`：`u0_hsg_signal.py:767-821` 的 `prepare_prompt` 是注入唯一入口，但**没有**状态/水位检查——`:782` 只判 `enabled`，`:808-816` 直接按行预算构建 header。⇒ pre-injection 检查是**新增设计**。

### 3.2 热路径 vs 基线/对账窗口

| 分区 | 扳机 | 硬约束 |
|---|---|---|
| **热路径** | A1、RDCW 消费、会话边界（检测段）、pre-injection | 禁止 O(N)；禁止全扫；禁止同步等后台；每步有超时 |
| **基线/重建窗口** | 首次基线、rebaseline、分片构建 | O(N) 允许；必须后台 + 分片 + 可中断 + 预算 |
| **对账窗口** | 周期对账、USN 回灌、git stat 兜底 | O(N) 允许；必须限速/可中断/分片；不进注入路径 |
| **禁止混入** | 全扫进注入、`verify()` 进 prompt、建片进首 token | 任一出现即 P0 缺陷 |

### 3.3 优先级 / 去重矩阵

| 扳机 | 通道 | 优先级 | 成本 | 热路径？ | 去重键 | 失效即进入 | 权威性 |
|---|---|---|---|---|---|---|---|
| A1 写路径 | push | **P0** | O(1) | 是 | `(path,content_oid,source=a1)` | `DEGRADED`（覆盖率缺口） | 最高（合法写） |
| pre-injection | pull | **P0** | O(1) | 是 | `(session,turn,watermark)` | `STALE`/`DEGRADED` | 判定用（不产 Δ） |
| RDCW | push | P1 | O(Δ) | 是（消费） | `(path,content_oid)` | 溢出→`STALE`；仅 watcher→`DEGRADED` | 高 |
| 会话边界 | pull | P1 | O(1)+可选 O(Δ) | 是（检测） | `(session,boundary)` | 不保证新鲜度 | 中（通知） |
| USN | push | P1 | O(Δ) | 是（读线程） | `(usn,path,content_oid)` | 回绕→`STALE`；不可用→`BLOCKED` | 高（若可用） |
| git stat | pull | P2 | O(Δ_files) | 否（会话边界） | `(path,blob_oid)` | `DEGRADED`（ignored/非 git） | 中 |
| 周期对账 | pull | P3 | O(N) | **否** | `(path,content_oid)` + `window_id` | 未完成→`STALE` | 兜底真相 |

### 3.4 多扳机合并与幂等

`[设计建议]`

1. **单一流**：所有扳机写入同一条 `ChangeRecord` 流，带单调 `change_seq`（per-source 子水位 + 全局归并水位）；**任何下游只消费这条流**。
2. **幂等键**：`idem = hash(source | path | content_oid | op | version)`。
   - `content_oid` 不变 + `op=modify` ⇒ **吸收**（只更新 `mtime`，不重跑 D2 抽取）。
   - 同一 `path` 在合并窗口内多次变更 ⇒ 折叠为「首条 `before_hash` + 末条 `content_oid`」一条。
   - `rename` ⇒ 一条 `op=rename(from,to)`；若内容也变，则 `rename` + `modify` 两条且共享 `rename_seq`。
3. **合并窗口**：RDCW/USN 200–500ms 去抖（**可配**）；**A1 与 pre-injection 不参与去抖**（必须即时）。
4. **跨源去重**：同一 `(path, content_oid)` 被 A1 与 RDCW 同时报告 ⇒ 保留 A1 一条，RDCW 条目标记 `dup_of` 后丢弃；**不得**双计 `q_event`。
5. **状态推进**：合并后的流每批提交推进 `q_event`；`q_write`/`q_effect` 只在真正落盘/注入后推进（`cui/core/coverage.py:64-100` 的水位不变量 `q_event ≥ q_write ≥ q_effect`）。
6. **同一 `anchor_id` 不重复处理**：`(anchor_id, generation)` 为主键；`anchor_id` 相同但 `body_hash` 变 ⇒ 新 `version`，旧版本保留（内容寻址 `claim=f(blob_oid, extractor_version)`）。
7. **注入段去重**：`anchor_id` 去重 + `path` 排序 + 版本头（承 OQ-N 推荐 N1，`gap-plan.md:133`、`GAP_REPORT.md:167` GAP-D4）。

---

## 4. 开放问题（选择题 + 推荐）

> 只给选项与推荐，**不自行裁决**。每题均与组级契约「不裁决、呈裁」一致。

**Q1 · `FRESH` 的必要条件是否要求「持久变更源」？**
- (a) 【推荐】要求 `source_kind=persistent`（USN 或持久账本 + 周期对账 + 根哈希一致）；watcher-only 恒 `DEGRADED`。与 `gap-plan.md:65-72` 冻结四值一致。
- (b) 允许「持久账本 + 周期对账」在无 USN 时算 `FRESH`。
- (c) 只要根哈希一致就算 `FRESH`（不推荐：会放过停机期变更）。
- **推荐 (a)**：理由——(c) 直接违反「watcher-only 永不 FRESH」；(b) 的「周期对账」本质就是 O(N) rebaseline，与 (a) 差别只在措辞，容易漂移。

**Q2 · `DRAINING` 是否为独立状态？**
- (a) 【推荐】独立状态（可观测、可写快照、可阻断闭合）。
- (b) 作为 `FRESH` 上的 `closing=true` 标志位。
- (c) 不入状态机，由进程生命周期管理。
- **推荐 (a)**：注入与闭合 preflight 都需要一个明确的「不接受新 Δ、不得宣称新鲜」的态；标志位会被旧代码忽略。

**Q3 · `INITIALIZING` 期间的注入策略？**
- (a) 【推荐】`annotate_only`：横幅 + 零 claim（防止「空=没有锚点」）。
- (b) 完全 `deny`（不注入任何东西）。
- (c) 注入已完成片的 claim。
- **推荐 (a)**；(b) 会让 agent 误以为「没有锚点」，是最坏的静默形态；(c) 在首片即全量前几乎恒为空，等价于 (b)。

**Q4 · `QUARANTINED` 的解除方式？**
- (a) 【推荐】`QUARANTINED → REBUILDING`（自动）→ 校验通过 → `FRESH`，同时 L2 通知人类；硬重置（→`INITIALIZING`）必须人类授权。
- (b) 一律等人类裁决后才允许任何迁移。
- (c) 自动重建且不通知（不推荐）。
- **推荐 (a)**：隔离不能被「重开」洗白，但也不该让一次 CRC 抖动把系统永久冻住。

**Q5 · `DEGRADED` 的注入是「标注可用」还是「拒绝声明」？**
- (a) 【推荐】`annotate` + 条目前缀「〔可能不完整〕」+ 盲区清单；**禁止**作为闭合证据。
- (b) 完全 `deny`（与 `QUARANTINED` 同处理）。
- (c) 正常注入（不标注）（不推荐）。
- **推荐 (a)**：watcher-only 是**常态**（非管理员环境），全拒会让功能不可用；但必须让调用方看见盲区。

**Q6 · 基线 worker 并发度？**
- (a) 【推荐】1 个构建 worker + 分片读（P0 读侧不受阻）；`avail>8GB` 时允许 2 worker。
- (b) 固定 4 worker（追冷启动速度）。
- (c) 单线程（与现状一致）。
- **推荐 (a)**：wp7 实测「分片隔离下构建期 p95 1.08–1.10×」已满足非阻塞，增加并发换不来数量级收益，却扩大资源风险（§4.15/§4.16）。

**Q7 · 片状态的粒度？**
- (a) 【推荐】`per-shard manifest` + 片内 `rows` 行水位（chunk 级只在内存）。
- (b) `per-shard` + `per-chunk` 持久化状态（重启粒度更细，写放大）。
- (c) 只有一个全局 `status`。
- **推荐 (a)**：wp7 已证明 per-shard 足以支撑续跑到 `unique=N`；per-chunk 会让 manifest 写频率翻倍，而收益只在「片很大」时体现。

**Q8 · 预构建索引 / 迁移索引的信任级别？**
- (a) 【推荐】**一律不直接信任**：版本三元组校验 + 抽样重算 + 强制一次全覆盖对账后才可 `FRESH`。
- (b) 版本匹配即信任（快，但会把漂移带进来）。
- (c) 禁止导入（只允许本地重建）。
- **推荐 (a)**：(b) 会把「别人的索引」当本机真相；(c) 放弃随包分发的部署收益。

**Q9 · `lag_threshold` 的口径？**
- (a) 【推荐】双阈值：事件数（如 >1000 条）+ 时间（如 >10min 无对账）任一超限即 `STALE`。
- (b) 只按事件数。
- (c) 只按时间。
- **推荐 (a)**：只按事件数会漏「长时间零变更但停机过一次」；只按时间会对突发写入不敏感。

---

## 5. 未闭合 / 不可判定项

| # | 项 | 状态 | 原因 / 需要什么前置 |
|---|---|---|---|
| U-1 | 1e6 冷启动实测 | `UNDECIDABLE(未实测)` | 11.92s 是外推（`GAP_REPORT.md:133`）；需在 ≤120s 单案墙内跑 1e6 构建（可能需人类批 >2min 单轮或分片计数） |
| U-2 | 1e7 / 1e8 冷启动 | `BLOCKED(规模边界)` | 1e7 构建 141–219s 超单案墙；1e8 本机不可达（`GAP_REPORT.md:209-215`） |
| U-3 | USN 作为主源 | `BLOCKED(WinError 5)` | `CreateFileW(\\.\D:)` 需提权（`GAP_REPORT.md:98`）；本叶未做提权验证 |
| U-4 | 「reader 与写者同 DB 并发」的锁行为 | `UNDECIDABLE(未测)` | wp7 边界 3：reader 为独立进程查已完成 shard，同 DB 并发读写不在其范围（`gap/wp7_cold/findings.md:140`） |
| U-5 | 预构建导入的抽样阈值（1%/100 文件） | `UNDECIDABLE(阈值未标定)` | 缺误判率/漏判率实测；需构造「漂移比例 p」的注入实验 |
| U-6 | `QUARANTINED` 判定阈值（几次 CRC 失败、多少行差异算矛盾） | `UNDECIDABLE(阈值未标定)` | 需故障注入矩阵（L5）标定，避免误隔离 |
| U-7 | 构建期注入 p95 比的精确值 | 定性成立，精确倍数不采信 | 叶 1.102× vs 核验 1.08×；按 D-T4 跨会话敏感处理（`GAP_REPORT.md:132`） |
| U-8 | `lag_threshold` 默认值 | `[设计建议]` 未裁决 | 需按 watch root 规模与变更率标定；本叶只给双阈值口径（Q9） |
| U-9 | `DRAINING` 与租约释放的原子性 | `BLOCKED(未实测)` | `cui/lock.py:324` release 与 manifest 冲刷的先后未做故障注入 |
| U-10 | `INITIALIZING` 横幅对 agent 行为的实际影响 | `UNDECIDABLE(行为层)` | 属 L6 模型行为层，不属本叶（§4.10 明确 L6 不做） |

---

## 6. 本叶自证

### 6.1 实际写过的路径（逐条）

| 路径 | 操作 |
|---|---|
| `test_reports/f37/drift/anchor-discovery/lifecycle/drafts/L1_lifecycle-core.md` | 新建（本文件） |

**未写**（逐项确认）：`public/**`、`.eureka/**`、`.anchors/**`、`modules/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`f37-drift-repair/**`、`f37-homura-s-gun/**`、`.trae/specs/**`（只读）、`lifecycle/` 下其他叶的 drafts/evidence/verify。

### 6.2 只读引用清单（读过原文）

- 组级契约：`lifecycle/GL_LIFE_GROUP_CONTRACT.md`（全文）
- 上游 spec：`.trae/specs/f37-anchor-discovery/spec.md`、`gap-plan.md`、`decision.md`、`experiments.md`（全文）
- 缺口报告：`gap/GAP_REPORT.md`（全文）、`gap/wp7_cold/findings.md`（全文）
- CUI 只读：`cui/ports.py`（类清单）、`cui/core/journal.py`（帧格式/上限/扫描/截断）、`cui/core/checkpoint.py`（发布器头部）、`cui/core/runtime.py`（state/checkpoint/persist_reverse）、`cui/core/coverage.py`（三水位+分类）、`cui/root/tree.py`（方法清单）、`cui/adapters/sqlite/storage.py`（WAL/FULL/append 路径）、`cui/constants.py`（版本/分片几何/门限）、`cui/lock.py`（租约/只读/抢占）
- 现行发现链：`modules/模块0_核适配层/u0_hsg_signal.py`（:270-509、:760-849）

### 6.3 逐字 task_id 台账

| 项 | 值 |
|---|---|
| 本叶 `subagent_type` | `general` |
| 本叶 `actual_agent_id` | 由拉起方 GL-LIFE 从 `task` 工具返回结果捕获并逐字回填至 `GL_LIFE_GROUP_CONTRACT.md §6`；本叶自述不构成 ID 证据 |
| 嵌套 | 未嵌套（本叶未向下拉起任何 subagent） |

### 6.4 本叶边界声明

- 本草案是**设计输入**，不是契约、不是裁决、不是闭合证据；其中所有 `[设计建议]` 在人类裁决前不得被下游当作既定口径。
- 本叶未跑 dev/live、未重启共享核/桥、未 pip 安装、未弹窗、未执行任何构建或测试脚本（全程只读文件 + 只读查询）。
- 本叶设计成果的独立核对由 GL-LIFE 整合期与 P2 `L7 verify` 承担；**本叶不自审自判闭环**。
