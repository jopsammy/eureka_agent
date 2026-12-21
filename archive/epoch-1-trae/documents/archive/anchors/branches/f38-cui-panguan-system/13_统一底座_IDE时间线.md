# 13 · 统一底座 · IDE 时间线（CUI 时间线 → IDE 薄视图）

> **锚位**：细化轮（V1 冻结后）**深化设计件**，归属 `f38-cui-panguan-system`（F38）。**不是产品代码**；不进入 `modules/**` / `cherry-studio-v1.9/**`。
> **权威**：术语/裁决/FC/WP 唯一来源 = [`_contract.md`](./_contract.md)（§4 术语、§2 R1–R10、§13 裁决、§11.3 命名）；冲突时以 `_contract` 为准。本文件只做**投影 + 可施工化深化**。
> **方向裁决**：`_contract §13.1` 第 4 条——**IDE 按 CUI 时间线 + 保留 Monaco；不做 git diff**。决策依据 = `.trae/documents/20261103_模块14_WP2_root后端决策说明.md` §20.4 / §21（只读）。
> **写面**：仅 `.trae/specs/f38-cui-panguan-system/**`；本文件为细化轮新增件（唯一写者 = 叶 C）。
> **三值状态**：**未闭合**（设计件；无实现、无实测；所有性能/阈值标 `[待实测]` 者不得当证据）。
> **不宣称闭合**：本文件不代 GN-004、不代人类 [V]、不代实现验证。

---

## 〇、一句话与边界

**一句话**：CUI（崔判官系统统一底座）拥有 action / round / session 三级时间线与 before/after 内容 OID；IDE 是**只读薄视图**，用 `cui.timeline/1.0.0` 取时间线，用 CAS 懒加载内容，用 Monaco `DiffEditor` 渲染；无 CUI 时间线的会话**显式回退** legacy `sessionBaseline`，**绝不静默升降级**。

**不做什么**：

| 不做 | 理由 |
|---|---|
| git diff / git commit per action | git 是文件/commit 级，无法表达“动作 A 引入、动作 B 调优”，且会污染历史；git 仅作可选导出（`cui export-git`），不是 IDE 主数据源 |
| 在 IDE 侧重新计算归因 | 归因必须由 CUI 用 before/after OID + action 顺序确定性计算；IDE 只展示 |
| 在 IDE 侧猜测缺失内容 | CAS 缺失 → `undecidable`；不伪造、不用“当前磁盘内容”冒充历史内容 |
| f38 直接改 f28 / 模块8 文件 | 写权归各自 owner；f38 只提供数据源与接口需求 |
| 把 legacy `sessionBaseline` 显示为 `complete` | legacy 无动作级归因、无 coverage 语义，最高只能 `partial` |

---

## 一、现状（取证）

> 取证方式：只读核对源码。以下为**当前实现事实**，非设计愿望。

### 1.1 `sessionBaseline`（legacy 路径，已自建、非 git）

文件：`cherry-studio-v1.9/src/main/services/idepanel/sessionBaseline.ts`。

| 机制 | 当前事实（源码级） |
|---|---|
| 基线枚举 | `walkFiles` **BFS**，`BASELINE_MAX_DEPTH = 8`，`BASELINE_MAX_FILES = 2000`；达上限置 `truncated=true`（清单退化为前缀覆盖） |
| 跳过集 | `TREE_IGNORED_DIRS ∪ BASELINE_SKIP_DIRS`（`.eureka-self-iteration` / `.dbg` / `.eureka`）+ 相对前缀 `test_reports/instances`；symlink 跳过 |
| 指纹 | `{path, mtimeMs, size, hash?}`；`BASELINE_HASH_MAX_BYTES = 2 * 1024 * 1024`，`>2MB` 仅 stat（hash 缺省） |
| 内容快照 | 单文件 `≤ BASELINE_SNAPSHOT_MAX_BYTES = 256 * 1024` 且无 NUL；全会话 `BASELINE_SNAPSHOT_BUDGET_BYTES = 32 * 1024 * 1024`；超限不写（不伪造） |
| `baselineId` | = 快照根绝对路径（`<baselinesDir>/<sessionId>.snap`，POSIX 分隔） |
| 轮快照 | `captureRoundSnapshot`：每轮对“当前 stat ≠ 基线 stat”的脏文件，镜像**本轮起点内容**到 `<sessionId>.round.snap`；**单轮保留**（先 `rm` 再写） |
| 比对 | `sessionDiff`：stat-first 短路；`hash` 档比 MD5，stat-only 档比 `mtime+size`；扫描缺席 ≠ 删除（`fingerprintMissingEntry` 磁盘复核）；输出 `{changed:[{path,kind,diffable?}], baselineId}` |
| 异步捕获 | `ensureBaselineCaptured`：单飞 / 不 reject / 失败负缓存 60s；`idePanelBaselineWiring` fire-and-forget |
| 注释事实 | 源码头注明确“**不假设工作区有 git（哈希清单自造，工作区无关）**” |

**结论（与人类印象的校正）**：IDE diff **当前不是 git 实现**，已经是自建基线/轮快照。需要升级的是**语义粒度**，不是“从 git 换成自建”。

### 1.2 IDE 侧渲染（现状）

| 文件（模块8） | 当前事实 |
|---|---|
| `IdeDiffView.tsx` | Monaco `editor.createDiffEditor`（`readOnly:true`、`renderSideBySide:true`、`renderOverviewRuler:true`、`diffAlgorithm:'advanced'`）；输入 `original`/`modified` 两个 **string**；`summarizeLineChanges` 统计；`goToDiff` 导航；`onDidUpdateDiff` 自动定位首处差异 |
| `IdeDiffPanel.tsx` | 单文件：`files: Ec7AffectedFile[] = {path, baseline, current}`，选一个展示 |
| `IdeDiffRoundView.tsx` | 轮级：`files: {path, baseline, current}[]`，跨文件 `onNavOverflow` 流转（末文件 next → 首文件） |
| `IdeEditorPane.tsx` | 单编辑器 + 锁态 + 行引用 + 保存（与 diff 数据源解耦） |
| `diffRounds.ts` | 轮分组 = **mtime 时间窗聚类**（`DIFF_ROUND_GAP_MS = 10 * 60 * 1000`），近似轮边界，非真实 action/round |

### 1.3 现有自建 diff 的语义缺口（精确列举）

| # | 缺口 | 现状证据 | 目标（本文件） |
|---|---|---|---|
| G1 | **文件级/轮级，不是动作级** | `IdeDiffPanel` 输入 = baseline vs current；`IdeDiffRoundView` 只有文件数组 | action 级 `diff_action` |
| G2 | **轮边界是 mtime 近似** | `diffRounds.ts` 注释明写“近似性如实登记” | round 由 CUI journal 的 action 边界定义 |
| G3 | **无 hunk 归因** | 无 blame 数据结构 / 无 action_id | `blame_hunk` + `HunkAttribution` |
| G4 | **无 coverage 三值** | diff 结果无 coverage 字段 | `complete/partial/undecidable` 全链路 |
| G5 | **内容上限**：>256KB 无内容、>2MB stat-only、2000 文件截断、32MB 会话预算 | `sessionBaseline.ts` 常量 | CAS 懒加载 + 分页 + `large/binary` 标记 |
| G6 | **无跨会话/多 agent 统一** | 仅单会话 baseline | session 级时间线 + `subtree_root` |
| G7 | **轮快照单轮保留** | `captureRoundSnapshot` 先 rotate | CUI round 记录持久化（保留策略由 CUI retention 管） |

---

## 二、目标架构

```
┌────────────────────────────────────────────────────────────────────┐
│ CUI core（source of truth）                                         │
│  journal（action 边界） · checkpoint（root/seq） · timeline（三级）   │
│  before/after content_oid · CAS（懒加载） · coverage（三值）          │
│  root（分层 Merkle） · rollback（守卫式，独立 API）                   │
└───────────────┬────────────────────────────────────────────────────┘
                │  cui.timeline/1.0.0（只读）
                │  CAS via cui.ports.StoragePort / CasPort
┌───────────────▼────────────────────────────────────────────────────┐
│ 模块8 IDE 协同面（viewer，thin）                                     │
│  action/round/session 选择器 · Monaco DiffEditor · hunk blame tooltip │
│  coverage badge · subtree view · empty/undecidable states            │
└───────────────┬────────────────────────────────────────────────────┘
                │  只读 IPC（消费方契约；新增公共契约走 s0601）
┌───────────────▼────────────────────────────────────────────────────┐
│ f28 能力融汇 UI（只读状态透传；写权归 f28）                           │
│  Topics 状态徽标 · 设置页显示 · 不写 timeline                        │
└────────────────────────────────────────────────────────────────────┘
```

**职责切分（单点）**：

| 层 | 拥有 | 不拥有 |
|---|---|---|
| `cui.core.root` / `cui.core.checkpoint` / `cui.core.coverage` / `cui.core.rollback` | 状态指纹、checkpoint 链、三值计算、守卫式回滚 | 渲染、DOM、UI 文案 |
| `cui.timeline/1.0.0` | action/round/session 时间线、diff、blame、subtree、coverage 查询 | 写文件、回滚执行 |
| `cui.ports.StoragePort` / `CasPort` | 内容 OID 存取、分块、校验 | 业务语义 |
| 模块8 | 全部 IDE 前端资产（组件/store/monaco/xterm） | timeline 数据源、归因计算、coverage 判定 |
| f28 | 渲染层状态区段（Topics/MessageMenubar/设置页） | timeline 数据源、IPC 契约定义 |
| f38 | timeline 数据源设计 + 接口需求 + 测试映射 | 模块8/f28 文件写权 |

**“不做 git diff”的硬边界**：`cui.timeline/1.0.0` 的任何结果**不得**由 `git diff` / `git log` 产生；`root` 采用 `cui.core.root` 的 64 hex 分层 Merkle 根（§13.2），不是 git tree OID。git 仅可作为**可选导出适配器**（`cui export-git`）出现在非 IDE 路径。

**人类/LLM 互操作政策（2026-11-04 追加）**：CUI CLI（`cui status`/`show`/`rollback --dry-run`/`verify`）为主；git 只读检查（`git cat-file -t/-p`、`git ls-tree`、`git show`）为辅，且仅在 `cui export-git` 生成的隔离临时仓内。`git log` **不适用于 CUI checkpoint**（无 commit）；`git restore` 写 worktree，**不得作回滚**；回滚一律走 `cui rollback`（守卫 + expected post-image + 审计）。禁 `reset --hard`/`clean -fdx`/`checkout .`/`restore .`/`push --force`/`add -A`/无确认 `gc/prune`。LLM 不得自由拼 git；如暴露工具，只给只读 allowlist schema。完整契约 = `_contract §15`。

---

## 三、时间线数据模型

> 所有 id 在**单个 worktree** 内唯一；`seq` 是排序唯一键；`ts` 仅展示（`CUI-E-904`：排序以 `seq` 为准）。
> 路径一律**归一化 POSIX 相对路径**（NFC、`/`、去 `.`、消解 `..`、相对 worktree 根）；绝对路径/UNC/ADS/symlink 按 §11 拒绝或 `undecidable`。

### 3.1 公共类型

```ts
type Coverage = "complete" | "partial" | "undecidable";
type Actor = "agent" | "human" | "system" | "governance" | "unknown";
type Trigger =
  | "tool_call" | "file_write" | "bash" | "apply_patch"
  | "human_edit" | "watcher" | "governance_checkpoint" | "recovery";
type ActionStatus = "settled" | "failed" | "aborted" | "unknown";
type OutOfScope = "none" | "external_effect" | "bash_opaque" | "excluded_path" | "unknown";
type ChangeKind = "added" | "modified" | "deleted" | "renamed" | "mode_changed" | "unknown";
```

| 类型 | 约束 |
|---|---|
| `action_id` | `^act_[0-9A-HJKMNP-TV-Z]{26}$`（ULID；时间可排序，但**排序键仍是 `seq`**） |
| `round_id` | `^rnd_[0-9A-HJKMNP-TV-Z]{26}$` |
| `session_id` | `^[A-Za-z0-9_-]{3,128}$`（沿用 opencode `ses_...` 或 adapter 生成的 `cui_ses_...`） |
| `root` | `^[0-9a-f]{64}$`（SHA-256 分层 Merkle 根） |
| `content_oid` | `^[0-9a-f]{64}$`（`sha256(raw bytes)`；CAS 逻辑键） |
| `checkpoint_seq` | `integer ≥ 0` |
| `ts` | RFC3339 UTC 毫秒：`YYYY-MM-DDTHH:mm:ss.sssZ` |
| `size_*` | `integer ≥ 0`（字节）或 `null`（未知） |

### 3.2 `ActionRecord`（动作记录）

```ts
interface ActionRecord {
  action_id: string;                 // 必填
  seq: number;                       // 必填；worktree 内单调递增（允许 gap，gap 记 CUI-E-302）
  session_id: string;                // 必填
  round_id: string;                  // 必填
  parent_action_id: string | null;   // 必填键；首个动作为 null
  started_at: string;                // 必填
  ended_at: string | null;           // 未 settle 时 null
  actor: Actor;                      // 必填
  trigger: Trigger;                  // 必填
  tool: string | null;               // 如 "write" | "edit" | "bash" | "apply_patch" | null
  status: ActionStatus;              // 必填
  checkpoint_seq: number | null;     // 动作边界对应的 checkpoint；无则 null
  root_before: string | null;        // 64hex；动作前 root；不可得则 null
  root_after: string | null;         // 64hex
  changes: FileChange[];             // 必填；可为空数组
  coverage: Coverage;                // 必填；服务端计算（§6）
  out_of_scope: OutOfScope;          // 必填
  concurrent: boolean;               // 必填；与其它动作时间/seq 交叠为 true
  reason_codes: string[];            // 必填；CUI-E-* 列表；空数组表示无
}
```

**语义约束**：

1. `before`/`after` 由 `changes` 承载；`changes` 为空表示该动作无可观测文件效果（仍可能 `out_of_scope != none`）。
2. `status != "settled"` → `coverage` **不得**为 `complete`（§6.2）。
3. `out_of_scope != "none"` → `coverage` **不得**为 `complete`。
4. `root_before/root_after` 与 `checkpoint_seq` 必须与 `cui.core.checkpoint` 记录一致；不一致 → `CUI-E-303`（seq_diverged）且该动作 `undecidable`。
5. `concurrent=true` 仅在**无法从 seq 建立全序**时置位；置位后涉争 hunk 归因 → `undecidable`（§5.6）。

### 3.3 `FileChange`（文件变更，动作内）

```ts
interface FileChange {
  path: string;                       // 必填；归一化相对 POSIX
  change_kind: ChangeKind;            // 必填
  before_oid: string | null;          // 64hex；null = 动作前不存在
  after_oid: string | null;           // 64hex；null = 动作后不存在（删除）
  size_before: number | null;         // 字节；null = 未知
  size_after: number | null;
  binary: boolean;                    // 必填；前 8KiB 含 NUL 或 adapter 明确标记
  large: boolean;                     // 必填；max(size_before,size_after) > LARGE_FILE_THRESHOLD
  rename_of: string | null;           // change_kind="renamed" 且已建立路径连续性时 = 旧路径；否则 null
  content_available: boolean;         // 必填；before/after 侧 OID 均可在 CAS 解析（null 侧免）
  reason_codes: string[];             // 必填
}
```

`LARGE_FILE_THRESHOLD = 8 * 1024 * 1024`（8 MiB）。**设计阈值，`[待实测]`**：标定后写入 `06 §U`；标定前不得作为验收证据。

### 3.4 `RoundRecord`（轮记录）

```ts
interface RoundRecord {
  round_id: string;                   // 必填
  session_id: string;                 // 必填
  parent_round_id: string | null;     // 必填键
  index: number;                      // 1-based，session 内时间序
  started_at: string;
  ended_at: string | null;
  action_ids: string[];               // 按 seq 升序；只含本会话本轮的 action
  checkpoint_seq_start: number | null;
  checkpoint_seq_end: number | null;
  root_start: string | null;
  root_end: string | null;
  coverage: Coverage;                 // 服务端计算（§6）
  status: "open" | "closed" | "aborted";
  open_action_ids: string[];          // 未 settle 的动作
  out_of_scope_count: number;         // out_of_scope != none 的动作数
  binary_paths: string[];             // 去重、升序
  large_paths: string[];              // 去重、升序
}
```

**轮边界定义（确定性）**：

- 一个 `round` = 同一 `session_id` 下、由 adapter 在**首个 prompt 到达**与**该轮所有动作 settle/failed/aborted**之间登记的动作集合。
- 轮边界**不**由 mtime 时间窗决定（`diffRounds.ts` 的近似仅属 legacy 路径）。
- `root_start` = 本轮首动作的 `root_before`；`root_end` = 本轮末动作的 `root_after`；任一为 null → 该轮 `coverage != complete`。

### 3.5 `SessionRecord`（会话记录）

```ts
interface SessionRecord {
  session_id: string;
  parent_session_id: string | null;   // 子会话归主会话时非 null
  worktree_id: string;                // 必填；cui sidecar 的 worktree 标识
  adapter: "opencode" | "eurekaagent";
  started_at: string;
  ended_at: string | null;
  round_ids: string[];                // 按 index 升序
  action_count: number;
  checkpoint_seq_min: number | null;
  checkpoint_seq_max: number | null;
  root_start: string | null;
  root_end: string | null;            // 会话净变化 = diff(root_start, root_end)
  coverage: Coverage;
  status: "open" | "closed" | "aborted";
  reason_codes: string[];
}
```

### 3.6 存储与索引（逻辑，不写实现）

| 实体 | 逻辑载体 | 说明 |
|---|---|---|
| `ActionRecord` | `journal`（append-only）+ 可重建索引 | 事件流当 WAL；`seq` 单调 |
| `RoundRecord` | 由 action 派生 / 可持久化 | 轮 = 动作集合，不独立写内容 |
| `SessionRecord` | checkpoint registry + `sessions/<sid>/watermark.json` | 与 `cui.core.checkpoint` 同源 |
| `content_oid → bytes` | `CasPort` | 256-bit OID；分块读 |
| `root` | `cui.core.root` 分层 Merkle | 子树 root 支持 `subtree_root` |

---

## 四、时间线 API `cui.timeline/1.0.0`

### 4.1 传输与信封

- **通道**：cui sidecar 控制口（named pipe / UDS；TCP fallback `25333 + offset`，不占 4096/8770）。
- **编码**：JSON（UTF-8）；大内容走 CAS 分块（§4.10），不进 JSON 主载荷。
- **版本**：`protocol = "cui.timeline/1.0.0"`；语义版本；MINOR 只增可选字段，MAJOR 需 s0601 + 双读。

```ts
interface TimelineRequest<P> {
  protocol: "cui.timeline/1.0.0";
  request_id: string;          // ULID；客户端生成
  method: string;              // 8 方法 + get_content（辅助）
  params: P;
  capability?: string;         // 只读 capability（§11）
  deadline_ms?: number;        // 默认 5000；上限 30000；超时 → CUI-E-504
}
interface TimelineError {
  code: string;                // CUI-E-*（§4.9）
  message: string;             // 分类消息；不含内容/完整路径
  retryable: boolean;
  detail?: Record<string, unknown>; // 只放 oid/count/reason，不放内容
}
interface TimelineResponse<T> {
  protocol: "cui.timeline/1.0.0";
  request_id: string;
  ok: boolean;
  result?: T;                  // 成功
  error?: TimelineError;       // 失败
}
```

**分页通用**：`cursor` 为不透明字符串（base64url）；`limit` 默认 200、上限 1000；`next_cursor=null` 表示末页。分页**按 `seq` 升序稳定**；同 seq 不可能（seq 唯一）。

### 4.2 `list_actions`

```ts
// params
interface ListActionsParams {
  session_id: string;
  round_id?: string;
  cursor?: string;
  limit?: number;              // 1..1000；默认 200
}
// result
interface ListActionsResult {
  actions: ActionSummary[];
  next_cursor: string | null;
  coverage: Coverage;          // 本页/本 scope 的聚合三值（§6）
}
interface ActionSummary {
  action_id: string;
  seq: number;
  round_id: string;
  started_at: string;
  ended_at: string | null;
  actor: Actor;
  trigger: Trigger;
  tool: string | null;
  status: ActionStatus;
  coverage: Coverage;
  change_count: number;
  out_of_scope: OutOfScope;
  reason_codes: string[];
}
```

错误：`CUI-E-100`（缺 `session_id`/`limit<1`）、`CUI-E-101`（session 不在 scope）、`CUI-E-506`（服务不可用）、`CUI-E-504`（deadline）。

### 4.3 `diff_action`

```ts
interface DiffActionParams {
  action_id: string;
  path?: string;               // 可选；只取单文件
  mode?: "summary" | "text";   // 默认 "text"
  context_lines?: number;      // 默认 3；1..20
  cursor?: string;             // hunk 分页（大文件）
  limit?: number;              // hunk 页大小；默认 200、上限 1000
}
interface FileDiff {
  path: string;
  change_kind: ChangeKind;
  before: ContentRef | null;
  after: ContentRef | null;
  hunks: Hunk[];
  next_cursor: string | null;  // 本文件 hunk 未取完时非 null
  stats: { insertions: number; deletions: number; hunks: number };
  binary: boolean;
  large: boolean;
  coverage: Coverage;
  reason_codes: string[];
}
interface ContentRef {
  content_oid: string;         // 64hex
  size: number;                // 字节
  encoding: "utf-8" | "binary" | "unknown";
  available: boolean;          // CAS 可解析
  chunked: boolean;            // size > INLINE_CONTENT_MAX_BYTES
}
interface Hunk {
  old_start: number;           // 1-based；纯新增为 0
  old_lines: number;
  new_start: number;
  new_lines: number;
  header: string;              // 例 "@@ -12,7 +12,9 @@"
  binary: false;
}
// result
interface DiffActionResult {
  action_id: string;
  session_id: string;
  round_id: string;
  base_root: string | null;    // = root_before
  end_root: string | null;     // = root_after
  files: FileDiff[];
  coverage: Coverage;
  reason_codes: string[];
}
```

`INLINE_CONTENT_MAX_BYTES = 2 * 1024 * 1024`（2 MiB）。超过 → `ContentRef.chunked=true`，内容经 `get_content` 分块；`mode="summary"` 时 `hunks=[]` 且 `stats` 仍给计数（若可算）。

### 4.4 `diff_round`

```ts
interface DiffRoundParams {
  round_id: string;
  path?: string;
  mode?: "summary" | "text";
  context_lines?: number;
  cursor?: string;
  limit?: number;
}
interface DiffRoundResult {
  round_id: string;
  session_id: string;
  base_root: string | null;    // = root_start
  end_root: string | null;     // = root_end
  files: FileDiff[];
  coverage: Coverage;
  reason_codes: string[];
}
```

语义：本轮**净变化** = `root_start` vs `root_end`；不是“本轮所有动作的逐条 diff 拼接”。动作内中间态由 `diff_action` 提供。

### 4.5 `diff_session`

```ts
interface DiffSessionParams {
  session_id: string;
  base?: "start" | { root: string };  // 默认 "start"（= root_start）
  path?: string;
  mode?: "summary" | "text";
  context_lines?: number;
  cursor?: string;
  limit?: number;
}
interface DiffSessionResult {
  session_id: string;
  base_root: string | null;
  end_root: string | null;
  files: FileDiff[];
  coverage: Coverage;
  reason_codes: string[];
}
```

`base.root` 必须为 64hex 且属于该 worktree 的 checkpoint 链；否则 `CUI-E-304`（root_unresolved）→ `coverage=undecidable`。

### 4.6 `blame_hunk`

```ts
interface BlameHunkParams {
  path: string;
  range: { start_line: number; end_line: number }; // 1-based，闭区间
  side: "new" | "old";
  session_id?: string;
  round_id?: string;
  action_id?: string;
}
interface HunkAttribution {
  path: string;
  side: "new" | "old";
  old_start: number;
  old_lines: number;
  new_start: number;
  new_lines: number;
  attribution: "unique" | "multi" | "undecidable";
  introduced_by: string | null;      // 触达行中 seq 最小的 action_id；未由会话动作引入 = null
  tuned_by: string[];                // 其余触达 action_id，seq 升序
  candidate_action_ids: string[];    // 所有触达 action_id，seq 升序
  primary_action_id: string | null;  // 覆盖行数最多者（tie 规则见 §5.7）
  confidence: number;                // 0..1，4 位小数；undecidable = 0
  line_provenance: LineRange[];      // 连续行段 → action_id（null = 基线/未变）
  coverage: Coverage;
  reason_codes: string[];
}
interface LineRange { start: number; end: number; action_id: string | null; }
interface BlameHunkResult {
  path: string;
  range: { start_line: number; end_line: number };
  side: "new" | "old";
  hunks: HunkAttribution[];          // 与查询区间相交的归因段；可能多段
  coverage: Coverage;
  reason_codes: string[];
}
```

**语义**：`blame_hunk` 不返回“猜测的主 action”当唯一答案；它返回 `attribution` 三值与 `line_provenance`。UI 在 `undecidable` 时必须显示“不可判定”，不得显示单一动作名。

### 4.7 `coverage`

```ts
interface CoverageParams {
  scope: "action" | "round" | "session" | "path";
  id: string;                       // action_id / round_id / session_id / path
  path?: string;                    // scope="path" 时必填且与 id 一致（防误用）
}
interface CoverageResult {
  scope: "action" | "round" | "session" | "path";
  id: string;
  path?: string;
  coverage: Coverage;
  reason_codes: string[];
  missing: string[];                // 缺失项：如 "content_oid:act_x:/a.ts"、"signal:q_effect"
  checked_at: string;               // RFC3339
}
```

### 4.8 `subtree_root`

```ts
interface SubtreeRootParams {
  path_prefix: string;              // 归一化相对前缀；"" = 根
  session_id?: string;
  root?: string;                    // 64hex；与 session_id 二选一
}
interface SubtreeRootResult {
  path_prefix: string;
  root: string;                     // 子树 Merkle 根（64hex）
  coverage: Coverage;
  entry_count: number;
  truncated: boolean;               // entry_count 达上限（默认 100000）时 true
}
```

`session_id` 与 `root` 均缺 → `CUI-E-100`；二者同给且不一致 → `CUI-E-100`。用于 UI 按目录展示 diff/文件树。

### 4.9 `action_before_after`

```ts
interface ActionBeforeAfterParams {
  action_id: string;
  path?: string;
}
interface FileContentRef {
  path: string;
  change_kind: ChangeKind;
  before_oid: string | null;
  after_oid: string | null;
  size_before: number | null;
  size_after: number | null;
  binary: boolean;
  large: boolean;
  content_available: boolean;
}
interface ActionBeforeAfterResult {
  action_id: string;
  session_id: string;
  round_id: string;
  before: FileContentRef[];
  after: FileContentRef[];
  coverage: Coverage;
  reason_codes: string[];
}
```

用途：IDE 在“只看这个动作”模式下取两侧内容 OID，再经 `get_content` 懒加载；不在 API 里返回全文。

### 4.10 辅助：`get_content`（CAS 懒加载 / 分页）

```ts
interface GetContentParams {
  content_oid: string;              // 64hex
  offset?: number;                  // 默认 0
  length?: number;                  // 默认 CAS_CHUNK_BYTES = 262144；上限 1048576
}
interface GetContentResult {
  content_oid: string;
  offset: number;
  length: number;                   // 实际返回字节数
  total: number;                    // 总字节数
  encoding: "utf-8" | "binary" | "unknown";
  data_b64: string;                 // base64；二进制同样走 base64
  eof: boolean;
  hash_verified: boolean;           // 服务端重算 sha256 == content_oid
}
```

约束：`offset+length > total` → 截断至 `total`；`hash_verified=false` → 该内容 `undecidable`（`CUI-E-203`）；`content_oid` 非 64hex → `CUI-E-109`。

### 4.11 错误码映射（分段沿用 `_contract §11.3`）

| 段 | 本 API 常用码 |
|---|---|
| `CUI-E-1xx` 输入/路径 | `100` invalid_argument、`101` path_outside_worktree、`102` path_traversal、`103` symlink_or_junction、`104` unc_path、`105` ads_path、`106` path_case_collision、`107` invalid_encoding、`108` invalid_schema_or_version、`109` invalid_oid_length、`110` clamped_warning |
| `CUI-E-2xx` 存储/CAS/树/OID | `200` io_error、`202` cas_miss、`203` oid_mismatch、`204` blob_too_large、`208` disk_full、`209` invalid_tree_or_manifest、`210` oid_collision |
| `CUI-E-3xx` journal/恢复 | `300` journal_corrupt、`301` crc_mismatch、`302` seq_gap、`303` seq_diverged、`304` root_unresolved、`305` replay_failed、`306` torn_tail、`307` watermark_regression、`308` journal_append_failed |
| `CUI-E-4xx` 权限/安全 | `400` unauthorized、`401` capability_invalid、`403` scope_breach、`404` protected_path、`406` signature_invalid |
| `CUI-E-5xx` 预算/资源 | `500` budget_disk、`501` budget_memory、`503` rate_limited、`504` deadline_exceeded、`506` service_unavailable、`507` queue_overflow、`508` gc_paused |
| `CUI-E-9xx` 未判定/不可判定 | `900` partial、`901` undecidable、`902` missing_signal、`903` ambiguous_effect、`904` clock_skew、`905` partition_cold_only、`906` platform_unsupported |

> **错误 vs 三值**：`coverage=partial/undecidable` 是**合法结果**（`ok=true`），不是错误；错误码仅在请求失败时出现。`902/903` 只作 `reason_codes`，不作 `error.code`。

### 4.12 大文件 / 二进制 / 不可判定

| 情形 | 行为 |
|---|---|
| `binary=true` | `FileDiff.hunks=[]`；`get_content` 返回 `encoding="binary"`；UI 显示 stat + “二进制不可行级 diff”；`blame_hunk` → `attribution="undecidable"`，`reason_codes=["CUI-E-901"]` |
| `large=true` 且超 `LARGE_DIFF_MAX_BYTES=8MiB` | 默认 `mode="summary"`；行级 diff 仅按**分页窗口**（§7.3）计算；未计算窗口的 hunk 归因 `undecidable` |
| CAS miss | `content_available=false`；`coverage=undecidable`；`reason_codes` 含 `CUI-E-202` |
| 编码非法 | `encoding="unknown"`；`coverage=undecidable`；`CUI-E-901`（detail=`invalid_content_encoding`） |
| seq gap / diverged | `partial`（gap）或 `undecidable`（diverged）；`302/303` |
| journal torn tail | `partial`；`306`（有效前缀仍可读） |
| 并发动作无法全序 | `concurrent=true`；涉争 hunk `undecidable`；`901` |

---

## 五、Hunk 归因算法（确定性）

### 5.1 目标

给定 `path` 与查询行区间（new 侧或 old 侧），返回**哪几个 action** 触达了这些行，并明确区分：

- `unique`：区间内所有变更行由**同一个** action 引入/修改；
- `multi`：多个 action 触达（可给出 introduced/tuned/primary）；
- `undecidable`：无法确定性判断（多写者同跨、rename 未连、二进制、大文件未计算、out_of_scope、coverage 不完整等）——**不猜**。

### 5.2 行 diff 选择

| 条件 | 算法 | 理由 |
|---|---|---|
| `size_before + size_after ≤ 1 MiB` 且两侧均 text | **Myers**（线性空间变体，固定启发式关闭） | 最小编辑脚本；O(ND)；确定性；小文件最合适 |
| 同上但任一侧 > 1 MiB | **Patience diff**（唯一行锚点递归）；剩余段 ≤1 MiB 回退 Myers | 唯一锚点抗重复行；避免 Myers 在超大重复文件上的 O(ND) 爆炸；递归深度上限 64 |
| 任一段剩余 >1 MiB | 不做行级 diff | `large=true`；hunk 归因 `undecidable`，除非显式窗口计算（§7.3） |
| 任一侧 binary | 不做行级 diff | `binary=true`；`undecidable` |

**确定性细节**：

- 行尾先归一化 `CRLF→LF`、`CR→LF`；记录 `eol_normalized=true`（reason 不阻断）。
- 编码必须 UTF-8（无 BOM 容忍）；否则 `undecidable`。
- Myers 回溯 tie-break：**优先删除（old 侧）再插入（new 侧）**；同一 furthest-reaching 取更小 `x`。固定实现版本写入 `cui.timeline` 元数据（`diff_algo_version`）。
- Patience 递归：唯一行按出现顺序配对；无唯一行段回退 Myers；递归深度 >64 的剩余段标 `undecidable`。
- **hunk 定义**：`hunk = 极大连续变更行段`（两段变更之间只要有 ≥1 行未变即分开；不做 context 合并）。展示时由 `context_lines` 扩展上下文，**不改变归因粒度**。

### 5.3 归因输入

```
scope = 由 (session_id | round_id | action_id) 决定；默认 session
actions = list_actions 中该 scope 的 ActionRecord，按 seq 升序
path_lineage = 沿 rename_of 回溯到 base 路径；任一 rename 无 rename_of → undecidable
```

**前置拒绝（直接 `undecidable`）**：

1. 任一相关 action `coverage != complete` 且其 changes 触及 path；
2. 任一相关 action `out_of_scope != "none"`；
3. 任一相关 action `concurrent=true` 且与另一触及 action 的 `[started_at, ended_at]` 或 seq 区间交叠；
4. `path_lineage` 断裂（rename 未连）；
5. 目标文件 `binary=true` 或（`large=true` 且未完成该窗口行级 diff）；
6. `reason_codes` 含 `CUI-E-902/903` 的相关 action。

### 5.4 行来源（provenance）重放

```
resolve(oid) -> text         // CAS；缺失 -> undecidable
base_oid = first_action.before_oid for path (or null)
provenance_chain: ActionId[][] | null  // 2026-11-04 覆盖：每 base 行 → 有序 action 链；null = 基线/未变
line_map = identity                     // 旧行号 -> 当前行号（用于 old 侧）

for action in actions (seq asc):
    t_before = resolve(action.before_oid)
    t_after  = resolve(action.after_oid)
    runs = line_diff(t_before, t_after)      // §5.2 确定性算法
    provenance_chain, line_map = apply_runs(provenance_chain, line_map, runs, action.action_id)
```

`apply_runs` 规则（确定性；H-ALG-08 覆盖）：

- 对每个 `run = {old_start, old_lines, new_start, new_lines}`：
  - 删除的 old 行：记录 `removed_by[old_line] = action_id`（供 `side="old"` 查询）。
  - 新增/替换的 new 行：`provenance_chain[new_line].append(action_id)`；首次写入 = `[action_id]`。
  - 未变行：保持既有链；按 `delta = new_lines - old_lines` 平移 `line_map`。
- 纯新增（`old_lines=0`）：插入位置后的既有链向右平移。
- 纯删除（`new_lines=0`）：删除区间后的链向左平移。
- **同一行被后一 action 再次改写：链 `append`（不覆盖）**；`introduced_by` = 各链首中 seq 最小者；`tuned_by` = 其余；`touched` = 查询区间所有链的并集。
- **链长上限 `PROVENANCE_CHAIN_MAX=64`**；超限 → 该行归因 `undecidable`（不得截断后猜测）；内存上界 `PROVENANCE_MAX_CELLS=4,000,000`，超限同上。
- `line_provenance` 可折叠为「最新 action」，但归因 API 必须暴露链或全量 `candidate_action_ids`。

### 5.5 查询映射

- `side="new"`：取 `provenance_chain[start_line..end_line]`（每行是有序 action 链）。
- `side="old"`：取 `removed_by`（该行在会话内被哪个 action 删除/替换）与基线来源；未删除的 old 行 → 链为空/`action_id=null`。
- `line_provenance`（**展示**）= 每条链的**最后一个** action（最新写者）；对查询区间按连续相同「最新 action」切段输出 `LineRange[]`。
- **归因 API 必须**同时返回 `provenance_chain`（可选）或至少 `candidate_action_ids = sorted(union(all chains), key=seq)`；UI 不得只显示 primary 而隐藏候选。

### 5.6 归因判定

```
chains     = provenance_chain[q_start..q_end]            // 每行一条有序链
touched    = union(chain for chain in chains if chain)    // 全量候选（并集）
chain_heads= [chain[0] for chain in chains if chain]      // 每行链首
if touched == empty:
    attribution = "unique"; introduced_by = null; confidence = 1.0
    // 该区间自分会话基线以来未变；不是“猜”
elif related action 前置拒绝命中 or any(chain_overflow):
    attribution = "undecidable"; confidence = 0.0
elif |touched| == 1:
    attribution = "unique"; introduced_by = touched[0]; confidence = 1.0
else:
    counts = 每个 action 在查询区间覆盖的行数（按链中每次出现计）
    max_count = max(counts)
    winners = {a | counts[a] == max_count}
    if |winners| == 1:
        attribution = "multi"
        primary_action_id = winners[0]
        introduced_by = min(chain_heads by seq)           // 链首中 seq 最小者
        if introduced_by 的 seq 与另一 chain_head 并列 → undecidable (concurrent)
        tuned_by = sorted({a for a in touched if a != introduced_by}, key=seq)
        confidence = round(max_count / total_query_lines, 4)
    else:
        attribution = "undecidable"
        primary_action_id = null
        confidence = 0.0
        reason_codes += ["CUI-E-901"]   // attribution_tie
candidate_action_ids = sorted(touched, key=seq)           // 归因 API 必须返回
```

### 5.7 确定性 tie-break（固定顺序）

1. **行数**：覆盖查询行数最多者优先（仅用于 `primary_action_id`，不用于 `introduced_by`）。
2. **seq**：行数相同 → `seq` 更小者（更早引入）。
3. **action_id 字典序**：仅作**稳定展示排序**，**不得**作为语义归因依据；若 seq 相同且时间交叠 → 直接 `undecidable`（`concurrent`）。
4. **`introduced_by`**：`chain_heads`（各链**首** action）中 `seq` 最小者；若最小 seq 有多个 → `undecidable`。**不得**用 `touched` 全集或「最后写者」代替链首。
5. **`tuned_by`**：`touched \ {introduced_by}` 按 seq 升序；seq 相同 → `undecidable`。
6. **`candidate_action_ids`**：`sorted(touched, key=seq)`；`multi` 必须全量暴露。

### 5.8 歧义处理矩阵（必须显式 `undecidable`）

| 歧义 | 处理 | reason |
|---|---|---|
| 多写者同跨（seq/ts 交叠） | `undecidable` | `CUI-E-901` + `concurrent` |
| 同一行被多 action 依次改写 | `multi`（可判定）；仅当行数 tie 且 seq tie → `undecidable` | `901` |
| rename 未连 | `undecidable` | `901` + `rename_unlinked` |
| 二进制 | `undecidable` | `901` + `binary` |
| 大文件未计算窗口 | `undecidable` | `901` + `large_file` |
| CAS miss | `undecidable` | `202` + `901` |
| out_of_scope / bash 不透明 | `undecidable` | `903` + `901` |
| journal 截断（有效前缀） | `partial`；截断区间 `undecidable` | `306` |

**硬纪律**：`confidence < 1.0` 的 `multi` 必须同时给出 `candidate_action_ids` 全量；UI 不得只显示 primary 而隐藏其他候选。

---

## 六、Coverage 展示

### 6.1 三值定义（服务端计算，UI 只消费）

| 值 | 含义 | 判据（全部满足才是该值） |
|---|---|---|
| `complete` | 范围内所有变更均被完整记录且内容可解析 | 所有 action `status="settled"`；所有 `changes.content_available=true`；所有 `out_of_scope="none"`；无 `302/306/402/902/903/901` 等降级码；无 truncation；无未计算 binary/large hunk；无 `concurrent` 歧义 |
| `partial` | 记录存在但存在已知缺口（可解释） | 未达 `complete`，且缺口可归因（`out_of_scope`、未 settle、`302/306`、自报降级 `402`、`902` missing_signal、分区 `905`） |
| `undecidable` | 缺口无法确定性解释 | 任一 `901/903`、`concurrent` 歧义、CAS miss（`202`）、rename 断裂、binary/large 未计算、OID 校验失败（`203`）、root 无法解析（`304`） |

**优先级**：`undecidable > partial > complete`。

### 6.2 聚合规则（确定性）

```
coverage(action)  = compute per §6.1
coverage(round)   = worst(action.coverage for action in round)
                    with: open_action_ids != [] => at least partial
coverage(session) = worst(round.coverage for round in session)
coverage(path)    = worst(action.coverage for action touching path)
```

- `worst` = 按 `undecidable > partial > complete`。
- 空会话（有 SessionRecord、0 actions）→ `complete`（`files=[]`）；**不是** `undecidable`，也**不是** legacy。
- 无 SessionRecord（旧会话）→ 不由本 API 返回；由 legacy 路径处理（§8）。

### 6.3 UI 语义

| 元素 | 规则 |
|---|---|
| Badge | 三值三色 + 文本：`完整` / `部分` / `不可判定`；不得只靠颜色（色盲可读） |
| Tooltip | 显示 `reason_codes`（去重、升序）+ `missing[]` + `checked_at`；`undecidable` 时**必须**显示原因码，不得空白 |
| 位置 | 会话头、轮头、动作头、文件行各一处；同一 scope 只显示一次（防视觉噪声） |
| 禁止 | 任何 UI 侧推断 `complete`；任何把 `partial/undecidable` 显示为绿色；任何隐藏 reason |

**“无假 complete”机器判据**：

```
assert coverage == "complete" implies
    all(status == "settled")
and all(content_available)
and all(out_of_scope == "none")
and no reason_code in BLOCKING_SET
and no open_action_ids
and not (binary or large_uncomputed)
and not concurrent
```

`BLOCKING_SET = {302,306,402,901,902,903,905,304,203}`。

---

## 七、Monaco 集成（保留 `DiffEditor`）

### 7.1 保留与改造边界

| 项 | 处置 |
|---|---|
| `createDiffEditor` | **保留**（`readOnly:true`、`renderSideBySide:true`、`renderOverviewRuler:true`、`diffAlgorithm:'advanced'`） |
| `summarizeLineChanges` / `goToDiff` / `resolveChangeIndex` | **保留**（现有导航/统计逻辑不变） |
| 数据源 | 从 `Ec7AffectedFile{baseline,current}` 扩展为 `TimelineDiffModelSource`（下方） |
| 写入 | **禁止**：diff 视图无保存/无编辑/无文件写 |
| 归因 | 由 `blame_hunk` 提供；Monaco 侧只渲染 decoration/tooltip，不自算 |

### 7.2 数据适配器（模块8 owner 实现；f38 只定义形状）

```ts
type TimelineSide =
  | { kind: "content"; text: string; content_oid: string }
  | { kind: "lazy"; content_oid: string; size: number; chunked: true }
  | { kind: "none" };

interface TimelineDiffModelSource {
  path: string;
  original: TimelineSide;
  modified: TimelineSide;
  coverage: Coverage;
  reason_codes: string[];
  binary: boolean;
  large: boolean;
  provenance: HunkAttribution[] | null;  // null = 未请求 blame
}
```

- `content` → `monaco.editor.createModel(text, language, uri)`。
- `lazy` → 先经 `get_content` 分块拉取；`size ≤ INLINE_CONTENT_MAX_BYTES` 时拼成完整 text 再建模；`size >` 时走 §7.3 窗口。
- `none` → 不建 model；渲染 `ContentUnavailable` 面板（含 reason code + 重试）；**不得**用磁盘当前内容替代。

**Model URI（确定性、可诊断、无路径泄漏）**：

```
inmemory://cui-timeline/<session_id>/<action_id>/<side>/<path_hash>
path_hash = sha256(normalized_path).hex[0:16]
```

- URI 只含 hash，不含真实路径（日志/崩溃报告不泄漏）。
- `side ∈ {before, after}`；`action_id` 可为 `session`/`round` 聚合时的聚合 id。

### 7.3 大文件分页（设计）

| 常量 | 值 | 说明 |
|---|---|---|
| `INLINE_CONTENT_MAX_BYTES` | `2 * 1024 * 1024` | 超过走 lazy |
| `LARGE_DIFF_MAX_BYTES` | `8 * 1024 * 1024` | 超过默认 summary |
| `HUNK_WINDOW_LINES` | `2000` | 单次载入 Monaco 的最大行窗口 |
| `HUNK_WINDOW_PAD_LINES` | `100` | 窗口前后补齐 |
| `CAS_CHUNK_BYTES` | `262144` | `get_content` 默认块 |
| `HUNK_PAGE_LIMIT` | `200` | 单页 hunk 数 |

- 大文件 diff：按 `cursor` 逐页取 hunk；命中某 hunk 时只把该 hunk 邻域（±`HUNK_WINDOW_PAD_LINES`，上限 `HUNK_WINDOW_LINES`）载入 Monaco。
- 跨 hunk 导航（`goToDiff`）触发下一页加载；加载中显示 `loading` 态，不阻塞主线程。
- 未载入窗口的行不参与 blame；`blame_hunk` 对未计算窗口返回 `undecidable`（不猜）。

### 7.4 性能预算（`[待实测]`，设计目标）

| 操作 | p50 | p95 | 超限行为 |
|---|---|---|---|
| 打开单文件 diff（≤512KiB） | ≤ 300ms | ≤ 800ms | 显示 loading；>3s 降级 summary |
| hunk 翻页 | ≤ 200ms | ≤ 500ms | 保留上一页 + 重试按钮 |
| `blame_hunk`（≤2000 行） | ≤ 150ms | ≤ 400ms | 显示 `undecidable` + reason |
| 内存/打开 diff | ≤ 128MiB | ≤ 256MiB | 关闭 LRU 最旧；超限 `CUI-E-501` |

> 以上均为**设计预算**，未实测；`06 §U` 定稿前不得作为 FC23 证据。实测落 `modules/模块14_崔判官系统/evidence/ide_timeline/perf_*.json`。

### 7.5 内容不可用回退

| 情形 | UI |
|---|---|
| `available=false` | `ContentUnavailable`：`path_hash` + reason code + “重试 CAS” + “切换 legacy（若可用）” |
| `binary=true` | stat 摘要（size before/after）+ “二进制不可行级 diff” |
| `large && !computed` | stat 摘要 + “加载此窗口”按钮（触发分页） |
| `coverage=undecidable` | 顶部 badge + 文件级 badge；禁止渲染伪造 hunk |

---

## 八、Legacy `sessionBaseline` 回退（穷举矩阵）

> **命名冻结**：legacy 路径名保持 `sessionBaseline`（**不重命名**）；显示标签 `legacy`。
> **硬纪律**：**不静默升/降级**。源在面板打开时确定；会话内切换必须用户显式操作并留痕（`source_switch`）。

### 8.1 能力探测

```
timelineCapable =
    handshake("cui.timeline/1.0.0") == ok
    && healthz().features.timeline == true
    && sessionRecord(session_id) != null

legacyCapable =
    baselines/<session_id>.json 存在
    && (baselineId 可解析 或 仅清单级可用)
```

- `handshake` 失败（版本不符 `CUI-E-108`）→ `timelineCapable=false`。
- `healthz` 不可用（`CUI-E-506`）→ `timelineCapable=false`，但**不得**让整个面板失败；走 legacy。
- `sessionRecord` 不存在（旧会话 / 非 CUI 会话）→ `timelineCapable=false`。

### 8.2 回退矩阵（穷举：T×C×D×L）

> T = timelineCapable；C = timeline coverage；D = 所有变更 path 内容可用；L = legacyCapable。
> `source` 列 = 实际展示数据源；`coverage` 列 = 展示值；`auto?` = 是否自动选择。

| # | T | C | D | L | source | coverage | auto? | UI 行为 |
|---|---|---|---|---|---|---|---|---|
| 1 | 是 | complete | 是 | 任意 | timeline | complete | 是 | 正常 |
| 2 | 是 | complete | 否 | 是 | timeline | undecidable（受影响文件） | 是 | 文件级 `ContentUnavailable` + “切换 legacy” |
| 3 | 是 | complete | 否 | 否 | timeline | undecidable | 是 | 文件级不可判定；无 legacy 选项 |
| 4 | 是 | partial | 是 | 任意 | timeline | partial | 是 | partial badge + reason |
| 5 | 是 | partial | 否 | 是 | timeline | undecidable | 是 | 文件级不可判定 + “切换 legacy” |
| 6 | 是 | partial | 否 | 否 | timeline | undecidable | 是 | 不可判定 |
| 7 | 是 | undecidable | 任意 | 任意 | timeline | undecidable | 是 | 不可判定 + reason + “切换 legacy”（若 L） |
| 8 | 是 | （0 actions） | 是 | 任意 | timeline | complete | 是 | 空会话（“本会话无改动”） |
| 9 | 否 | — | — | 是 | legacy | partial | 是 | 顶部 `legacy` badge + “无动作级归因” |
| 10 | 否 | — | — | 否 | none | undecidable | 是 | `no_source` 空态（不伪造） |
| 11 | 是 | 任意 | 任意 | 是 | **legacy（显式）** | partial | **否** | 用户点“切换 legacy”后；badge=`legacy`；可切回 |
| 12 | 是 | 任意 | 任意 | 否 | timeline | 同 C | 是 | 无 legacy 可切 |

**矩阵不变量**：

1. `source=legacy` ⇒ `coverage=partial`（**永不 complete**）。
2. `source=none` ⇒ `coverage=undecidable`。
3. `source=timeline` 的 `coverage` 必须等于 `coverage()` API 返回值；UI 不得自行提升。
4. 自动选择只允许第 1–10 行；第 11 行必须显式用户操作。
5. 任何一行都**不允许**“timeline 缺内容 → 自动用 legacy 内容补洞并显示 complete”。

### 8.3 迁移与共存

| 项 | 规则 |
|---|---|
| `sessionBaseline` 代码 | **保留**（legacy 路径）；不删除、不改名；新会话不再依赖它作为主源 |
| 基线与轮快照捕获 | 维持现状（不回归）；timeline 不写 `baselines/`，legacy 不写 CUI CAS |
| 开关 | `EUREKA_IDE_TIMELINE_SOURCE = auto \| timeline \| legacy`；默认 `auto`；`timeline` 强制时间线（不可用 → none/undecidable，不落 legacy）；`legacy` 强制旧路径 |
| 源切换 | 面板打开时定源；会话内切换 = 显式操作 + 记录 `source_switch`（from/to/ts/session_id），不改数据 |
| 双源并存 | 同一面板同一时刻只显示一个源；不并排、不混合 |
| 回滚 | 回滚走 `cui.core.rollback`（独立 API，需 capability + expected post-image）；IDE diff 视图**不提供回滚按钮** |

---

## 九、f28 / 模块8 接口

> **写边界**：f38 **不写** `modules/模块8_IDE协同面/**`、`cherry-studio-v1.9/src/renderer/src/**`、f28 owner 文件。以下为**消费方契约需求**；实现归模块8/f28。
> **公共契约**：新增 IPC 契约必须走 **s0601**（`public/**` 变更由 Geass/人类执行）；本节只给形状。

### 9.1 模块8（IDE 协同面）——消费方 payload

> 传输层复用 ide-panel IPC（主进程 ↔ 渲染层）；载荷版本 = `cui.timeline/1.0.0`。

```ts
interface IdePanelTimelineListRequest {
  sessionId: string;
  roundId?: string;
  cursor?: string;
  limit?: number;                 // 1..1000
}
interface IdePanelTimelineListResponse {
  protocol: "cui.timeline/1.0.0";
  actions: ActionSummary[];
  nextCursor: string | null;
  coverage: Coverage;
  source: "timeline";
  reasonCodes: string[];
}

interface IdePanelTimelineDiffRequest {
  scope: "action" | "round" | "session";
  id: string;                     // action_id / round_id / session_id
  path?: string;
  mode?: "summary" | "text";
  contextLines?: number;
  cursor?: string;
  limit?: number;
}
interface IdePanelTimelineDiffResponse {
  protocol: "cui.timeline/1.0.0";
  scope: "action" | "round" | "session";
  id: string;
  baseRoot: string | null;
  endRoot: string | null;
  files: FileDiff[];
  coverage: Coverage;
  source: "timeline";
  reasonCodes: string[];
}

interface IdePanelTimelineBlameRequest {
  path: string;
  startLine: number;              // 1-based
  endLine: number;
  side: "new" | "old";
  sessionId?: string;
  roundId?: string;
  actionId?: string;
}
interface IdePanelTimelineBlameResponse {
  protocol: "cui.timeline/1.0.0";
  hunks: HunkAttribution[];
  coverage: Coverage;
  reasonCodes: string[];
}

interface IdePanelTimelineContentRequest {
  contentOid: string;             // 64hex
  offset?: number;
  length?: number;
}
interface IdePanelTimelineContentResponse {
  protocol: "cui.timeline/1.0.0";
  contentOid: string;
  offset: number;
  length: number;
  total: number;
  encoding: "utf-8" | "binary" | "unknown";
  dataB64: string;
  eof: boolean;
  hashVerified: boolean;
}
```

**错误契约（IPC 层）**：

```ts
interface IdePanelTimelineErrorResponse {
  protocol: "cui.timeline/1.0.0";
  ok: false;
  code: string;                   // CUI-E-*
  message: string;                // 不含内容/完整路径
  retryable: boolean;
  detail?: { oid?: string; reason?: string; count?: number };
}
```

- 渲染层**不得**把错误当空结果；必须显示错误态 + 可重试标记。
- `detail` 禁止含 `path`（用 `path_hash`）与内容。

### 9.2 f28（能力融汇 UI）——只读状态透传

**现状**（只读核对）：`useTopicState.ts` 返回 `getSessionState?: (topic) => 'revert' | 'fork' | null`；数据源 = topic 防御字段 + 消息 `metadata.eurekaTopicState`；**只读、不 dispatch、不写 store**。

**f38 的接口需求（f28 owner 实现；f38 不写文件）**：

```ts
export type TimelineSource = "timeline" | "legacy" | "none";

export interface TopicTimelineState {
  hasTimeline: boolean;
  source: TimelineSource;
  coverage: Coverage | null;      // legacy/none 时 null 或 "partial"
  actionCount: number;
  roundCount: number;
  reasonCodes: string[];          // 去重升序
  protocol: "cui.timeline/1.0.0";
}

// 建议新增只读 selector（f28 实现）
export function useTopicTimelineState(): (topic: Topic) => TopicTimelineState;
```

**约束**：

- 只读 selector：不 dispatch、不写 store、不改 `useTopic.ts`。
- `getSessionState` 的既有 `'revert'|'fork'|null` **不变**；timeline 状态是**并列新增**，不替换。
- 徽标只显示 `source` + `coverage`；点击可打开 IDE 面板（入口归模块8/f28）。
- 错误降级：timeline 不可用 → `source="legacy"` 或 `"none"`；不得让 Topics 列表失败。

### 9.3 所有权与版本

| 面 | owner | f38 角色 |
|---|---|---|
| timeline 数据源（`cui.timeline/1.0.0`） | f38 | 设计 + 提供 |
| IDE 组件（`IdeDiff*` / `IdeEditorPane` / 挂点） | 模块8 | 只提需求 |
| Topics/设置页状态区段 | f28 | 只提需求 |
| IPC 公共契约（`public/**`） | Geass/人类（s0601） | 提 schema 形状 |
| 归因/coverage 计算 | f38（CUI core） | 唯一计算方 |

**版本策略**：

- `protocol = "cui.timeline/1.0.0"`；`schemaVersion = "1.0.0"`。
- MINOR：只增可选字段；消费方必须容忍未知字段。
- MAJOR：字段删除/类型变更/语义反转 → s0601 + 双读窗口（旧版并行 ≥1 个迭代）。
- `108 invalid_schema_or_version`：消费方版本不匹配 → 明确报错，不静默降级。

---

## 十、UI 流程

### 10.1 选择器（三级）

```
会话（session）
 └─ 轮（round，index 1..K）
     └─ 动作（action，seq 升序；显示 tool/actor/ts/coverage）
```

- 默认打开：最近一轮（最后 action 所在 round），选中“整轮”。
- 空会话：`本会话无改动`（coverage=complete，0 文件）。
- 无 timeline：按 §8 矩阵显示 legacy/none。

### 10.2 范围切换

| 模式 | API | 语义 |
|---|---|---|
| 只看这个动作 | `diff_action(action_id)` | 该动作 before→after |
| 只看这一轮 | `diff_round(round_id)` | 轮净变化（root_start→root_end） |
| 看整个会话 | `diff_session(session_id)` | 会话净变化（root_start→root_end） |

- 模式切换保留当前 `path`（若存在）；不存在则选第一个文件。
- 模式切换不改变 coverage 判定（各自 scope 的 API 值）。
- 模式切换不触发写操作。

### 10.3 Hunk blame tooltip

- 触发：点击 hunk 行号 / 悬停 hunk 头。
- 内容：
  - `introduced_by`：动作标签（tool + seq + ts + actor）；
  - `tuned_by`：列表（可展开）；
  - `candidate_action_ids`：`attribution="multi"` 时必须展示全量；
  - `coverage` + `reason_codes`；
  - `attribution="undecidable"` → 显示“不可判定”+ 原因（不显示单一动作名）。
- tooltip 数据来自 `blame_hunk`；UI 不自算。

### 10.4 Coverage badge

- 四级位置：会话头 / 轮头 / 动作头 / 文件行。
- 点击 badge → 打开 `coverage(scope,id)` 的 reason 面板（`reason_codes` + `missing` + `checked_at`）。
- 颜色 + 文本双编码；`undecidable` 用警示色，不隐藏。

### 10.5 Subtree view

- 入口：“按目录”切换；对每个 `path_prefix` 调 `subtree_root` 得子树 root + `entry_count`。
- 子树内文件列表 = `diff_*` 结果按 `path` 前缀过滤（或不传 `path` 时全量分页）。
- 子树 root 与 checkpoint root 不同 → 仅作导航，不作为回滚凭据（回滚走 rollback API）。

### 10.6 空态 / 不可判定态

| 状态 | UI |
|---|---|
| 无改动（timeline，0 actions） | “本会话无改动” |
| `content_unavailable` | 文件级 `ContentUnavailable` + reason + 重试 + 切 legacy |
| `binary` | stat + “二进制不可行级 diff” |
| `large` | stat + “加载此窗口” |
| `partial` | partial badge + reason 面板；内容照常显示 |
| `undecidable` | 顶部 + 文件级 badge；不渲染伪造 hunk |
| `legacy` | `legacy` badge + “无动作级归因；覆盖不完整” |
| `none` | “无可用 diff 数据源” |
| 服务不可用（506） | 错误态 + 重试；保留只读 |

---

## 十一、安全与权限

### 11.1 只读与权限

| 项 | 规则 |
|---|---|
| diff 视图 | **只读**：无保存、无编辑、无写文件、无回滚 |
| 回滚 | 独立 `cui.core.rollback` API；需 `capability` + `expected_post_image`；IDE 视图不暴露 |
| capability | timeline 读 = `cap_timeline_read`（scope=session/worktree；TTL ≤300s）；单次可选；`CUI-E-401/406` 拒绝 |
| 越权 | 请求 scope 超出 capability → `CUI-E-403`（scope_breach） |
| 保护路径 | `public/**`、`.eureka/**`、`opencode/**`、参考仓、`.trae/rules/**` → 只读；不得出现在可回滚面（`CUI-E-404`） |

### 11.2 路径校验（复用 `CUI-E-1xx`）

| 攻击面 | 校验 | 码 |
|---|---|---|
| 绝对路径 / 越界 | 归一化后必须仍在 worktree 根内 | `101` |
| `..` 穿越 | 消解后越界拒绝 | `102` |
| symlink/junction | 逐分量 `lstat`；不跟随 | `103` → `undecidable` |
| UNC | 拒绝 `\\` / `//` | `104` |
| ADS | 拒绝 `file:stream` | `105` |
| 大小写碰撞 | 归一化 + casefold 去重；不同真实路径碰撞 → `undecidable` | `106` |
| 非 UTF-8 路径 | `undecidable` | `107` |
| OID 长度 | 必须 64hex | `109` |

### 11.3 内容/路径防泄漏

| 面 | 规则 |
|---|---|
| 日志 | 只记 `action_id` / `content_oid`（可截断前 8 hex）/ `path_hash` / `count` / `reason_code`；**禁止**内容、**禁止**原始路径 |
| 错误消息 | 分类消息；detail 只放 oid/reason/count；不含路径 |
| model URI | 只含 `path_hash`（§7.2） |
| 遥测 | 只计数器（调用数/耗时桶/错误码）；不含内容、不含路径 |
| 崩溃报告 | 不附 model 内容；不附真实路径 |

### 11.4 任意文件读禁止

- `get_content` 只接受 `content_oid`（64hex），**不接受路径**；OID 必须能在 CAS 解析。
- UI 不得把用户输入的路径直接传给 `get_content`；路径只用于 `diff_*`/`blame_hunk` 的 scope 过滤，且经 §11.2 校验。
- 无 `root`/`session` 的 `subtree_root` 拒绝（`CUI-E-100`）。

---

## 十二、测试映射

> 纪律：通道 A（机械化）+ 通道 B（MDLT 提示词注入）双绿；每条新判据红先证两跑（RED = `AssertionError`，GREEN = 通过）；器械自检不成立 → `当前不可判定`。
> 证据落点（执行期）：`modules/模块14_崔判官系统/evidence/ide_timeline/<case_id>/`（本设计期不写）。

### 12.1 通道 A（过饱和机械化）

| 类别 | case_id | 断言（可机判） | 语料/装置 |
|---|---|---|---|
| contract | `A-IDE-CON-01` | 8 方法 request/response JSON Schema 校验通过；缺必填 → `CUI-E-100`；非法 OID → `109` | schema 双通过/双拒绝 |
| contract | `A-IDE-CON-02` | §8.2 矩阵 12 行逐行：`source`/`coverage`/`auto` 与表一致；`legacy ⇒ coverage=partial` | 构造 12 组 fixture |
| property | `A-IDE-PROP-01` | 同一输入重复调用 `blame_hunk` 输出逐字节一致；打乱动作输入顺序（再按 seq 排序）结果不变 | hypothesis/属性测试 |
| property | `A-IDE-PROP-02` | 增加任一 `undecidable` 动作，聚合 coverage 不得变好（单调性） | 生成器 |
| property | `A-IDE-PROP-03` | 任一条 §6.3 禁止条件成立时 `coverage != complete`（无假 complete） | 故障注入 + 断言 |
| integration | `A-IDE-INT-01` | timeline → IPC → adapter → Monaco 的 `original/modified` 字符串 == `get_content` 拼接结果（逐字节） | 真实 CAS fixture |
| integration | `A-IDE-INT-02` | 现有单文件/轮级 diff 不回退：相同 legacy fixture 输出与改前逐字节一致 | 回归快照 |
| performance | `A-IDE-PERF-01` | §7.4 预算（`[待实测]` 标定后启用）；超限降级路径可触发 | benchmark |
| fault | `A-IDE-FI-01` | CAS miss → `content_available=false` + `coverage=undecidable` + `202` | 删除 CAS 对象 |
| fault | `A-IDE-FI-02` | journal 截断 → `partial` + `306`；有效前缀仍可读 | 截断附件 |
| fault | `A-IDE-FI-03` | seq gap → `partial`；seq diverged → `undecidable` + `303` | 注入 journal |
| security | `A-IDE-SEC-01` | `101/102/103/104/105/106/107/109` 逐码拒绝/降级；不读越界文件 | 对抗路径集 |
| security | `A-IDE-SEC-02` | 日志/错误/URI 不含内容与原始路径（grep 断言） | 捕获日志 |
| calibration | `A-IDE-CAL-01` | `DIFF_ALGO_VERSION` 固定；Myers/Patience 切换阈值 1MiB 边界两跑一致 | 边界语料 |

### 12.2 通道 B（MDLT：提示词注入 → 逐环机判）

| case_id | 触发 | 逐环断言 |
|---|---|---|
| `B-IDE-01` | 真实 dev 注入“修改文件 X 并保存”提示词 | ① 核侧出现 action 记录（seq/actor/tool）② `list_actions` 可见 ③ `diff_action` 有 hunk ④ IPC 返回 `source=timeline` ⑤ Monaco model 文本 == CAS 内容 ⑥ DOM 出现 coverage badge ⑦ 点击 hunk 出现 blame tooltip（introduced_by 非空） |
| `B-IDE-02` | 同一文件两轮/两动作修改（先写 A 行，再改 A 行 + 写 B 行） | ① “只看动作 1”只显示动作 1 变化 ② “只看动作 2”只显示动作 2 变化 ③ “整轮/会话”显示净变化 ④ blame 对同改行给出 `multi`（introduced/tuned 正确）或 `undecidable`（若 tie） |
| `B-IDE-03` | 旧会话（无 timeline 记录）打开 diff | ① 顶部 `legacy` badge ② `coverage=partial`（非 complete）③ 不出现 action 选择器 ④ 显式“切换 timeline”不可用/置灰（无源） |
| `B-IDE-04` | 移除/破坏 CAS 对象后打开 diff | ① `ContentUnavailable` ② `coverage=undecidable` + `202` ③ 不渲染伪造内容 ④ 重试按钮可用 |
| `B-IDE-05` | 大文件（>8MiB 文本）打开 diff | ① 默认 summary ② “加载此窗口”可触发分页 ③ 未载入窗口 blame = `undecidable` ④ 不 OOM/不超 5min |

**逐环机判口径**：事件流（`session.created` / 工具调用）、U1 事件日志、submission 账本、UI DOM（`data-testid`）、CAS 字节、coverage badge 文本/`data-coverage`、tooltip 文本。**仅 UI 点选 ≠ 通过**。

### 12.3 红队用例（针对性）

| case_id | 攻击/缺陷 | 期望 |
|---|---|---|
| `RT-IDE-01` | **IDE 误归因**：两动作同改一行，迫使归因 | 必须 `attribution="undecidable"`（或可证明 `multi` + 全量候选）；**禁止**单一动作名冒充 |
| `RT-IDE-02` | **legacy 静默升级**：无 timeline 会话被显示为 complete | 必须失败：`source=legacy` ⇒ `coverage=partial` |
| `RT-IDE-03` | **假 complete**：CAS miss / out_of_scope 时 badge 仍 complete | 必须失败：`coverage != complete` + reason |
| `RT-IDE-04` | **路径穿越**：`blame_hunk` 传 `../../secret` | 必须 `CUI-E-102`，不读文件 |
| `RT-IDE-05` | **大文件伪造 hunk**：>8MiB 未计算窗口返回具体归因 | 必须 `undecidable`，不伪造 |
| `RT-IDE-06` | **内容泄漏**：日志/错误出现真实路径或内容 | 必须失败（grep 命中即红） |

**红先证两跑**：每条新判据先跑 RED（故意断言错误期望，期望 `AssertionError`）+ GREEN（正向通过）；两跑成立方判“非恒真”。器械自检按观测类型取（注入/ DOM / 进程端口 / CAS 哈希）。

---

## 十三、未验证 / 假设

> 以下为**推断**或**未实测**；不得当证据，不得写成“已验证”。

| # | 项 | 状态 |
|---|---|---|
| U1 | `cui.timeline/1.0.0` 可复用 sidecar 控制口（不新增公共契约） | **推断**；若需新增 → s0601 |
| U2 | opencode 事件流（processor/watcher）足以切分 action/round 边界 | **推断**；需 adapter 实测 |
| U3 | eurekaagent adapter 能捕获人类编辑（watcher → action） | **推断**；需实测 |
| U4 | Monaco 在 2MiB 文本下满足 §7.4 预算 | **未实测** `[待实测]` |
| U5 | Myers/Patience 的 1MiB 切换阈值最优 | **未标定**；需 benchmark |
| U6 | `LARGE_FILE_THRESHOLD=8MiB` / `HUNK_WINDOW_LINES=2000` 合理 | **未标定** |
| U7 | f28 `useTopicState` 可并列新增只读 selector 而不破坏现有 `getSessionState` | **推断**；需 f28 确认 |
| U8 | 模块8 可经 s0601 扩展 ide-panel IPC（新增 timeline 载荷） | **推断**；需 Geass/人类 |
| U9 | legacy `sessionBaseline` 在 2000/256KB/32MB 上限下只能 `partial` | **结论**（由“无动作归因 + 内容上限”推出）；不冒充 complete |
| U10 | 归因算法在真实多 agent 并发下不出现无法归因的常态 | **未实测**；需 live |
| U11 | 分层 root 的 `subtree_root` 返回可在 64hex 契约内表达 | **依赖 `cui.core.root` 实现**；§13.2 裁决 |
| U12 | `coverage` 聚合“worst”语义足以表达路径级缺口 | **设计选择**；若不够 → 增 `coverage_detail`（MINOR） |

---

## 十四、变更日志 / 引用

### 14.1 变更日志（append-only）

| 日期 | 变更 | 写者 |
|---|---|---|
| 2026-11-04 | 初版：现状取证；目标架构；数据模型；`cui.timeline/1.0.0` 8 方法 + `get_content`；归因算法；coverage；Monaco；legacy 矩阵；f28/模块8 接口；UI；安全；测试映射；未验证清单；FC23/WP11 映射 | 叶 C（GL-REFINE） |

> 后续一律追加，不覆写。

### 14.2 引用（只读）

| 引用 | 用途 |
|---|---|
| `.trae/documents/20261103_模块14_WP2_root后端决策说明.md` §20.4 / §21 | IDE 方向裁决、现状取证、CUI 时间线目标 |
| `_contract.md` §4 / §11.3 / §13 | 术语、命名空间、错误码、方向裁决 |
| `06_工程规格.md` §1.4 / §1.6 / §B | 错误码权威、安全、Track B 存储/保留 |
| `cherry-studio-v1.9/src/main/services/idepanel/sessionBaseline.ts` | legacy 现状（只读核对） |
| `modules/模块8_IDE协同面/src/IdeDiffView.tsx` / `IdeDiffPanel.tsx` / `IdeDiffRoundView.tsx` / `IdeEditorPane.tsx` / `diffRounds.ts` | IDE 现状（只读核对） |
| `cherry-studio-v1.9/src/renderer/src/hooks/useTopicState.ts` | f28 只读状态透传现状 |
| `AGENTS.md` §4.8–§4.13 | 测试方法论、MDLT、器械自检、红先证 |

---

## 附录 A：FC / WP 映射贡献（对齐脚手架；D 定最终验收措辞）

> 约束：**旧 FC 不动**（FC1–FC18 保持原语义）；本文件只**追加** FC23 并引用 FC19/FC21。
> 编号来自本轮裁决脚手架：**FC23 IDE 时间线 → WP11**；**FC19 root/storage → WP8**；**FC21 双适配 → WP9**。

| FC | 内容（本文件贡献） | WP | 证据形态（执行期） |
|---|---|---|---|
| **FC23** | IDE 时间线可闭合：① `cui.timeline/1.0.0` 8 方法 + `get_content` 实现且 schema 测试通过；② hunk 归因确定性（同输入同输出）且歧义显式 `undecidable`；③ coverage 三值全链路且无假 complete；④ Monaco 适配器只读 + 分页 + 内容不可用回退；⑤ legacy 回退矩阵 12 行穷举且无静默升降级；⑥ f28/模块8 接口契约（s0601）与版本策略；⑦ 通道 A（A-IDE-*）+ 通道 B（B-IDE-*）+ 红队（RT-IDE-01..06）证据 | **WP11** | `evidence/ide_timeline/{schema,attribution,coverage,fallback,perf,redteam}/**` + runner `--list` 计数 |
| **FC19**（引用） | timeline 的 `root` / `content_oid` / CAS 分块消费 `cui.core.root` 与 `cui.ports.StoragePort`/`CasPort`；不另立存储 | WP8 | root/storage 证据（引用，不重复） |
| **FC21**（引用） | timeline 必须同时适配 `adapters/opencode` 与 `adapters/eurekaagent`；两适配器产生同构 ActionRecord | WP9 | 双适配 fixture + 对拍 |
| 旧 FC1–FC18 | **不动**；FC23 为追加，与 WP11 双向覆盖 | — | — |

**双向覆盖（追加）**：

- FC23 → WP11；
- WP11 → FC23（无余）；
- FC19/FC21 仍按各自原 WP 映射，FC23 只**消费**不替代。
