# GL 追加片段 · 叶 C（IDE 时间线）

> **用途**：供 GL-REFINE 合并进四件套 / `06` / `04` 的**追加片段**。每段标注**目标文件 + 插入点**；均为 **append-only**，不覆写既有条文。
> **权威**：完整设计 = [`../13_统一底座_IDE时间线.md`](../13_统一底座_IDE时间线.md)；术语/裁决/FC 单点 = `../_contract.md`。
> **纪律**：旧 FC 不动；本片只追加 FC23（→ WP11）并引用 FC19（→ WP8）/ FC21（→ WP9）。D 负责最终验收措辞。

---

## 片段 1 → `spec.md` §六（与相邻单元的接口）

**插入点**：`spec.md` §六 表格末尾追加以下两行（保持原表列数：相邻单元 / 我依赖 / 我产出 / 共享面 / 边型）。

```md
| **f28（能力融汇 UI）· 时间线只读态** | `useTopicState` 现有 `revert/fork` 选择器（只读）；Topics 状态透传区段 | `useTopicTimelineState` 只读 selector 的**接口需求**（`{hasTimeline, source, coverage, actionCount, roundCount, reasonCodes, protocol}`）；f38 **不写** f28 文件 | 渲染层状态区段（只读）；写权归 f28 | **弱边（只读）** |
| **模块8（IDE 协同面）· 时间线数据源** | `IdeDiffView`（Monaco DiffEditor）/ `IdeDiffPanel` / `IdeDiffRoundView` / `IdeEditorPane` 挂点与只读视图 | `cui.timeline/1.0.0` 消费方 payload（`list_actions` / `diff_action` / `diff_round` / `diff_session` / `blame_hunk` / `coverage` / `subtree_root` / `action_before_after` + `get_content`）；`coverage` 三值；legacy `sessionBaseline` 回退矩阵 | ide-panel IPC 契约（消费方；新增公共契约走 s0601）；写权归模块8 | **接口边（消费方）** |
```

**附注（追加到 §六 表后）**：

```md
> **IDE 时间线边型说明（2026-11-04，细化轮叶 C）**：模块8 拥有全部 IDE 前端资产与渲染；f38 拥有 timeline 数据源、归因与 coverage 计算。f38 **不写** `modules/模块8_IDE协同面/**` 与 `cherry-studio-v1.9/src/renderer/src/**`。新增 IPC 契约须走 s0601；未走 s0601 前，本边为**设计需求**而非已落盘契约。详见 `13_统一底座_IDE时间线.md` §9。
```

---

## 片段 2 → `06_工程规格.md`（新增 `## §U` 区段）

**插入点**：`06_工程规格.md` 在 `## §B Track B 深规格` 之后、文件末尾追加（若 `§B` 后已有 `§B.Z`，则插在 `§B.Z` 之后）。编号 `§U`（IDE 薄视图），不改既有 `§0/§1/§A/§Z/§B` 语义。

```md
---

## §U IDE 时间线（CUI → IDE 薄视图）

> **性质**：`cui.core` 的**消费面**，不新增存储语义；完整设计 = `13_统一底座_IDE时间线.md`。本节只给可施工摘要（签名/字段/阈值/错误映射/回退矩阵）。
> **方向**：`_contract §13.1` 第 4 条——IDE 按 CUI 时间线 + 保留 Monaco；**不做 git diff**。
> **状态**：设计（未实测）；性能阈值标 `[待实测]`。

### §U.1 协议与所有权

| 项 | 值 |
|---|---|
| 协议 | `cui.timeline/1.0.0`（`schemaVersion` 同）；MINOR 只增可选字段；MAJOR 走 s0601 + 双读 |
| 传输 | cui sidecar 控制口（named pipe / UDS；TCP fallback `25333 + offset`，不占 4096/8770） |
| 消费核心 | `cui.core.root` / `cui.core.checkpoint` / `cui.core.coverage` / `cui.core.rollback`（只读 root/checkpoint/coverage；rollback **不**经 IDE） |
| 内容 | CAS via `cui.ports.StoragePort` / `CasPort`；`get_content` 分块（默认 262144 B，上限 1048576 B） |
| owner | f38 = 数据源/归因/coverage；模块8 = IDE 组件；f28 = 状态区段；IPC 公共契约 = Geass/人类（s0601） |

### §U.2 数据模型（最小字段）

| 记录 | 必填键（类型） |
|---|---|
| `ActionRecord` | `action_id`(string)、`seq`(int)、`session_id`、`round_id`、`parent_action_id`(string\|null)、`started_at`(RFC3339)、`ended_at`(string\|null)、`actor`(enum)、`trigger`(enum)、`tool`(string\|null)、`status`(enum)、`checkpoint_seq`(int\|null)、`root_before`(64hex\|null)、`root_after`(64hex\|null)、`changes`(FileChange[])、`coverage`(enum)、`out_of_scope`(enum)、`concurrent`(bool)、`reason_codes`(string[]) |
| `FileChange` | `path`、`change_kind`、`before_oid`(64hex\|null)、`after_oid`(64hex\|null)、`size_before`(int\|null)、`size_after`(int\|null)、`binary`(bool)、`large`(bool)、`rename_of`(string\|null)、`content_available`(bool)、`reason_codes` |
| `RoundRecord` | `round_id`、`session_id`、`parent_round_id`、`index`(1-based)、`started_at`、`ended_at`、`action_ids`(seq 升序)、`checkpoint_seq_start/end`、`root_start/end`、`coverage`、`status`、`open_action_ids`、`out_of_scope_count`、`binary_paths`、`large_paths` |
| `SessionRecord` | `session_id`、`parent_session_id`、`worktree_id`、`adapter`(`opencode`\|`eurekaagent`)、`started_at`、`ended_at`、`round_ids`、`action_count`、`checkpoint_seq_min/max`、`root_start/end`、`coverage`、`status`、`reason_codes` |

**枚举**：`Coverage = complete|partial|undecidable`；`Actor = agent|human|system|governance|unknown`；`Trigger = tool_call|file_write|bash|apply_patch|human_edit|watcher|governance_checkpoint|recovery`；`ActionStatus = settled|failed|aborted|unknown`；`OutOfScope = none|external_effect|bash_opaque|excluded_path|unknown`。

**阈值（设计，`[待实测]`）**：`LARGE_FILE_THRESHOLD = 8 MiB`；`INLINE_CONTENT_MAX_BYTES = 2 MiB`；`CAS_CHUNK_BYTES = 262144`；`HUNK_WINDOW_LINES = 2000`；`HUNK_WINDOW_PAD_LINES = 100`；`HUNK_PAGE_LIMIT = 200`；`DIFF_MYERS_MAX_BYTES = 1 MiB`。

### §U.3 API（8 方法 + 1 辅助）

| 方法 | params（必填加粗） | result（核心） |
|---|---|---|
| `list_actions` | **session_id**、round_id?、cursor?、limit?(默认200/上限1000) | `actions[]`、`next_cursor`、`coverage` |
| `diff_action` | **action_id**、path?、mode?(summary\|text)、context_lines?(默认3/1..20)、cursor?、limit? | `files[FileDiff]`、`base_root`、`end_root`、`coverage` |
| `diff_round` | **round_id**、path?、mode?、context_lines?、cursor?、limit? | `files[]`、`root_start`、`root_end`、`coverage` |
| `diff_session` | **session_id**、base?(start\|{root})、path?、mode?、context_lines?、cursor?、limit? | `files[]`、`base_root`、`end_root`、`coverage` |
| `blame_hunk` | **path**、**range{start_line,end_line}**、**side**(new\|old)、session_id?、round_id?、action_id? | `hunks[HunkAttribution]`、`coverage` |
| `coverage` | **scope**(action\|round\|session\|path)、**id**、path? | `coverage`、`reason_codes`、`missing`、`checked_at` |
| `subtree_root` | **path_prefix**、session_id?、root?(二选一) | `root`(64hex)、`coverage`、`entry_count`、`truncated` |
| `action_before_after` | **action_id**、path? | `before[FileContentRef]`、`after[]`、`coverage` |
| `get_content`（辅助） | **content_oid**(64hex)、offset?(默认0)、length?(默认262144/上限1048576) | `data_b64`、`total`、`eof`、`hash_verified`、`encoding` |

**错误映射**：沿用 `§1.4` 唯一权威表（不另立）。本面常用：`100/101/102/103/104/105/106/107/108/109`、`202/203/204/209/210`、`302/303/304/306/307`、`401/403/404/406`、`504/506/507/508`、`901/902/903/904/905/906`。**三值不是错误**：`partial/undecidable` 走 `ok=true` + `result.coverage`。

### §U.4 归因（确定性）

- 行 diff：`size_before+size_after ≤ 1 MiB` → **Myers**（线性空间；tie：先删后插、更小 x）；>1 MiB 文本 → **Patience**（唯一行锚点；剩余段 ≤1 MiB 回退 Myers；深度上限 64）；仍 >1 MiB → 不计算，`large=true` + `undecidable`。
- hunk = 极大连续变更行段（不做 context 合并）；展示上下文不改归因粒度。
- provenance 重放：按 `seq` 升序，对每个 action 的 `before_oid`→`after_oid` 做行 diff，把新行 provenance 置为该 action；后写覆盖前写；`removed_by` 供 old 侧。
- 判定：`touched` 为空 → `unique`（基线未变）；`|touched|=1` → `unique`；多 → `multi`（`introduced_by`=最小 seq；`tuned_by`=其余；`primary`=覆盖行数最多）；行数 tie → `undecidable`。
- **前置拒绝**（直接 `undecidable`）：coverage 非 complete、`out_of_scope != none`、`concurrent` 交叠、rename 未连、binary、large 未计算、`902/903`。
- 硬纪律：`confidence<1.0` 必须给全量 `candidate_action_ids`；UI 不得只显示 primary。

### §U.5 Coverage

- 三值判据（全部满足才 `complete`）：所有 action `settled`；`content_available`；`out_of_scope=none`；无 `BLOCKING_SET={302,306,402,901,902,903,905,304,203}`；无 open actions；无 binary/large 未计算；无 concurrent。
- 聚合：`undecidable > partial > complete`；round = worst(action)，session = worst(round)，path = worst(touching action)；空会话（0 actions）= `complete`。
- UI：badge 文本 + 颜色双编码；tooltip 必显示 reason_codes/missing/checked_at；**禁止** UI 推断 complete。

### §U.6 Monaco

- **保留** `createDiffEditor`（`readOnly:true`、`renderSideBySide:true`、`renderOverviewRuler:true`、`diffAlgorithm:'advanced'`）；保留 `summarizeLineChanges`/`goToDiff`。
- 数据适配：`TimelineDiffModelSource { path, original|modified: content|lazy|none, coverage, reason_codes, binary, large, provenance }`。
- model URI：`inmemory://cui-timeline/<session_id>/<action_id>/<side>/<sha256(path)[0:16]>`（不含真实路径）。
- 大文件：>2 MiB 走 lazy；>8 MiB 默认 summary；按 hunk 窗口（2000 行，±100）载入；未载入窗口 blame=`undecidable`。
- 只读：无保存/无编辑/无回滚；内容不可用 → `ContentUnavailable`（reason + 重试 + 可选 legacy）。
- 预算 `[待实测]`：打开 ≤300ms p50/≤800ms p95；翻页 ≤200ms/≤500ms；blame ≤150ms/≤400ms；内存 ≤128MiB/≤256MiB。

### §U.7 Legacy `sessionBaseline` 回退（穷举）

> 命名冻结：legacy 路径仍叫 `sessionBaseline`（不重命名）。**不静默升/降级**；源在面板打开时确定，切换须显式 + 留痕。

| # | timelineCapable | coverage | content可用 | legacyCapable | source | 展示 coverage | auto |
|---|---|---|---|---|---|---|---|
| 1 | 是 | complete | 是 | 任意 | timeline | complete | 是 |
| 2 | 是 | complete | 否 | 是 | timeline | undecidable（受影响文件） | 是 |
| 3 | 是 | complete | 否 | 否 | timeline | undecidable | 是 |
| 4 | 是 | partial | 是 | 任意 | timeline | partial | 是 |
| 5 | 是 | partial | 否 | 是 | timeline | undecidable | 是 |
| 6 | 是 | partial | 否 | 否 | timeline | undecidable | 是 |
| 7 | 是 | undecidable | 任意 | 任意 | timeline | undecidable | 是 |
| 8 | 是 | 0 actions | 是 | 任意 | timeline | complete（空会话） | 是 |
| 9 | 否 | — | — | 是 | legacy | partial | 是 |
| 10 | 否 | — | — | 否 | none | undecidable | 是 |
| 11 | 是 | 任意 | 任意 | 是 | legacy（显式） | partial | 否 |
| 12 | 是 | 任意 | 任意 | 否 | timeline | 同 coverage | 是 |

**不变量**：`legacy ⇒ partial`；`none ⇒ undecidable`；`timeline.coverage` 必须等于 `coverage()` 返回值；禁止“timeline 缺内容 → 自动用 legacy 补洞并显示 complete”。

**共存**：`sessionBaseline` 代码保留；开关 `EUREKA_IDE_TIMELINE_SOURCE=auto|timeline|legacy`（默认 auto）；timeline 不写 `baselines/`，legacy 不写 CUI CAS；源切换记录 `source_switch`。

### §U.8 安全

- 只读；回滚走 `cui.core.rollback`（capability + expected post-image），IDE 不暴露。
- 路径校验：`101/102/103/104/105/106/107`；OID 64hex：`109`。
- 日志/错误/URI 只含 `action_id`/`content_oid`（可截断）/`path_hash`/count/reason；**禁止**内容与原始路径。
- `get_content` 只接受 OID，不接受路径；无 `session_id`/`root` 的 `subtree_root` → `CUI-E-100`。

### §U.9 验收映射（FC23 / WP11）

| 项 | 判据 |
|---|---|
| 协议 | 8 方法 + `get_content` schema 双通过/双拒绝 |
| 归因 | 同输入同输出；歧义显式 `undecidable`（RT-IDE-01） |
| Coverage | 无假 complete（RT-IDE-03） |
| Monaco | 只读 + 分页 + 内容不可用回退 |
| 回退 | §U.7 12 行穷举；legacy 永不 complete（RT-IDE-02） |
| 接口 | f28/模块8 payload + 版本策略 + s0601 |
| 测试 | 通道 A（A-IDE-*）+ 通道 B（B-IDE-*）+ 红队（RT-IDE-01..06） |
```

---

## 片段 3 → `04_测试与红队.md`（追加）

**插入点**：`04_测试与红队.md` 的**通道 A 通道 B 红队**对应小节末尾各追加一个小表；若文件有「§1.9 覆盖矩阵」与「§3.3 红队回归」，须同步登记（由 GL/M3 决定具体节号）。以下为可整段追加内容。

```md
### IDE 时间线专项（2026-11-04，叶 C 设计 → 执行期待实现）

> 入口：`13_统一底座_IDE时间线.md` §12；本轮只登记 case，不写产品代码。所有阈值 `[待实测]` 标定前不得作为通过证据。

#### 通道 A（A-IDE-*）

| case_id | 类别 | 断言（可机判） |
|---|---|---|
| `A-IDE-CON-01` | contract | 8 方法 + `get_content` request/response schema 双通过/双拒绝；缺必填 → `CUI-E-100`；非 64hex OID → `109` |
| `A-IDE-CON-02` | contract | legacy 回退矩阵 12 行逐行 `source/coverage/auto` 与 §U.7 一致；`legacy ⇒ partial` |
| `A-IDE-PROP-01` | property | `blame_hunk` 同输入逐字节一致；动作输入乱序后按 seq 排序结果不变 |
| `A-IDE-PROP-02` | property | 加入任一 `undecidable` 动作，聚合 coverage 不变好（单调） |
| `A-IDE-PROP-03` | property | §U.5 任一禁止条件成立 ⇒ `coverage != complete` |
| `A-IDE-INT-01` | integration | timeline → IPC → adapter → Monaco 两侧文本 == CAS 拼接（逐字节） |
| `A-IDE-INT-02` | integration | legacy 单文件/轮级 diff 与改前逐字节一致（无回归） |
| `A-IDE-PERF-01` | performance | §U.6 预算（`[待实测]` 标定后启用）；超限降级可触发 |
| `A-IDE-FI-01` | fault | CAS miss → `content_available=false` + `undecidable` + `202` |
| `A-IDE-FI-02` | fault | journal 截断 → `partial` + `306`；有效前缀可读 |
| `A-IDE-FI-03` | fault | seq gap → `partial`；seq diverged → `undecidable` + `303` |
| `A-IDE-SEC-01` | security | `101/102/103/104/105/106/107/109` 逐码拒绝/降级 |
| `A-IDE-SEC-02` | security | 日志/错误/URI 无内容、无原始路径（grep） |
| `A-IDE-CAL-01` | calibration | 1 MiB Myers/Patience 边界两跑一致；`diff_algo_version` 固定 |

#### 通道 B（B-IDE-*，提示词注入 → 逐环机判）

| case_id | 触发 | 逐环断言 |
|---|---|---|
| `B-IDE-01` | 注入“修改文件 X 并保存” | journal action → `list_actions` → `diff_action` → IPC `source=timeline` → Monaco 文本 == CAS → DOM badge → blame tooltip |
| `B-IDE-02` | 同文件两动作（写 A；改 A + 写 B） | 只看动作1/动作2/整轮/会话四视图正确；blame 同改行 = `multi`（introduced/tuned）或 `undecidable` |
| `B-IDE-03` | 旧会话（无 timeline） | `legacy` badge；`coverage=partial`；无 action 选择器；不自动升级 |
| `B-IDE-04` | 破坏 CAS 对象 | `ContentUnavailable`；`undecidable` + `202`；不渲染伪造内容；重试可用 |
| `B-IDE-05` | >8MiB 文本 | 默认 summary；“加载此窗口”分页；未载入窗口 blame=`undecidable`；不 OOM/≤5min |

**逐环机判口径**：事件流 / U1 日志 / submission 账本 / DOM `data-testid` / CAS 哈希 / badge `data-coverage` / tooltip 文本。**仅 UI 点选 ≠ 通过**。

#### 红队（RT-IDE-*）

| case_id | 攻击 | 期望 |
|---|---|---|
| `RT-IDE-01` | IDE 误归因（两动作同改一行） | `undecidable` 或可证明 `multi` + 全量候选；禁止单一动作冒充 |
| `RT-IDE-02` | legacy 静默升级为 complete | 失败：`legacy ⇒ partial` |
| `RT-IDE-03` | 假 complete（CAS miss / out_of_scope） | 失败：`coverage != complete` + reason |
| `RT-IDE-04` | 路径穿越 `blame_hunk` | `CUI-E-102`；不读文件 |
| `RT-IDE-05` | 大文件伪造 hunk | `undecidable`；不伪造 |
| `RT-IDE-06` | 内容/路径泄漏（日志/错误） | 失败（grep 命中即红） |

**红先证**：每条新判据 RED（期望 `AssertionError`）+ GREEN（通过）两跑；器械自检按 §4.1 类型取；不成立 → `当前不可判定`。
```

---

## 片段 4 → `checklist.md` §一（闭合判据 → WP → 独立证据）

**插入点**：`checklist.md` §一 表格末尾追加 FC23 行；并在 §1.1 双向覆盖追加 WP11。

```md
| **FC23**（细化轮） | **WP11** | IDE 时间线闭合：`cui.timeline/1.0.0` 8 方法 + `get_content` schema 测试通过；hunk 归因确定性且歧义显式 `undecidable`；coverage 三值无假 complete；Monaco 只读 + 分页 + 内容不可用回退；legacy `sessionBaseline` 回退矩阵 12 行穷举且无静默升降级；f28/模块8 接口契约（s0601）与版本策略；通道 A（A-IDE-*）+ 通道 B（B-IDE-*）+ 红队（RT-IDE-01..06）证据 | `13_统一底座_IDE时间线.md` §4/§5/§6/§7/§8/§9 + `evidence/ide_timeline/**`；`runner --list` 计数；RT 基线 |
```

```md
- **追加覆盖（细化轮）**：
  - 判据 → 工作包：**FC23 → WP11**（无漏）。
  - 工作包 → 判据：**WP11 → FC23**（无余）。
  - 引用（不替代）：**FC19 root/storage → WP8**；**FC21 双适配 → WP9**；FC23 只消费，不重定义。
  - 旧 FC1–FC18 映射**不变**；本行 append-only。
```

**附注（追加到 §一 表后）**：

```md
> **FC23 说明（2026-11-04，细化轮叶 C）**：FC23 为**追加判据**，不替代 FC19/FC21；`13` 的附录 A 给出 FC23 七项子判据。执行期证据落 `modules/模块14_崔判官系统/evidence/ide_timeline/`（按 §U.9 子目录）。`topology.md` 的 WP11 点级矩阵与 `tasks.md` 的 T11.x 编号由 GL/D 在合并时补齐（本叶不写四件套）。
```

---

## GL 合并备注（非片段）

1. **写面**：本叶只写 `13_统一底座_IDE时间线.md` 与 `_refine_fragments/C_ide_timeline.md`；**未写**四件套/`06`/`04`/`_contract`/`modules/**`/`cherry-studio-v1.9/**`。
2. **FC 编号**：按脚手架 FC23→WP11；FC19→WP8；FC21→WP9；旧 FC 未动。若 D 最终验收需重排编号，只改片段 4 与 `13` 附录 A 的编号，**不改**判据内容。
3. **任务/拓扑**：本叶**不写** `tasks.md`/`topology.md`；建议 GL 在合并时追加 `T11.1`（协议/数据模型）、`T11.2`（归因/coverage）、`T11.3`（Monaco/回退）、`T11.4`（f28/模块8 接口 + s0601）、`T11.5`（双通道/红队证据）与 WP11 点级矩阵（写面 = `13` + 执行期证据）。
4. **s0601**：新增 ide-panel IPC 公共契约（§9.1 payload）必须走 s0601（Geass/人类执行）；本叶只给形状，不写 `public/**`。
