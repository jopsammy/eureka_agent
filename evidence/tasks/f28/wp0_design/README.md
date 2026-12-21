# f28 WP0 正式收口（C1 叶，2026-11-04）

> **判据**：`.trae/specs/f28-capability-fusion/spec.md §三 f28-C1`（能力矩阵与融汇设计）。
> **批次**：`.trae/documents/20261104_模块0_f28全量补干净.md`（L-C1）。
> **三值（C1 / WP0）**：**已闭合**（设计面；见 §一 的判据口径与 §九 的残余边界）。
> **边界**：只读核/cherry/模块源码 + 文档落盘；**未写** `public/` / `opencode/` / `modules/` / cherry；未起 dev；未碰共享核 4096 / 桥 8770；未 git 提交。
> **不自宣 f28 支线闭合**：C1 闭合 ≠ f28 闭合（C2–C8 另有台账）。

---

## 一、结论（三值 + 判据口径）

| 项 | 三值 | 说明 |
|---|---|---|
| **C1 能力矩阵与融汇设计** | **已闭合（设计面）** | 矩阵穷尽机判通过；三处落点齐；用户意图对齐冻结；触核/契约判定落盘 |
| **WP0** | **已闭合（设计面）** | C1 承载；[V] V2 = 「不适用（设计不触核）」 |
| f28 支线整体 | 未闭合（不变） | C2/C3/C4/C5/C6/C7/C8 残余由各组台账承载；本叶不代判 |

**口径声明（防歧义）**：C1 判据文本是「能力矩阵与融汇**设计**」（矩阵穷尽 + 三处落点 + 意图对齐 + 触核/契约判定落盘），因此 C1 的「已闭合」= **设计/判定面已冻结且有独立机判证据**。它**不**代表任何能力的实现已闭合；实现闭合由 C2–C6 判据各自承担。本 README 的 §九 逐条登记实现残余，不做「以设计闭合掩盖实现缺口」的假闭合。

### 1.1 C1 判据逐条对照

| # | spec / checklist 要求（WP0 闭合信号） | 本叶达成 | 证据 |
|---|---|---|---|
| 1 | 能力矩阵穷尽（核 × cherry，无漏无余） | ✅ 机判双向：核 28 路由 = in 10 + out 18（显式理由）；chatbox 12 按钮 + 24 下拉 key、会话栏 27 key 全部逐 key 分类，未知 = 0 | `matrix_exhaustive.json` checks[0..4]；`capability_matrix_frozen.md §二/§三/§四` |
| 2 | 每能力三处落点齐 | ✅ 12 项均有机制/桥/渲染落点（含 `export` 的「无核路由」显式设计；`unrevert` UI 触发点缺 = 已登记，不是矩阵漏项） | `capability_matrix_frozen.md §二`；`matrix_exhaustive.json` check[design_renderer_anchors_present] |
| 3 | 幂等键落定 | ✅ 12 项键格式冻结；创造型/非创造型规则明确；`branch` 与 `fork` 键分离 | `capability_matrix_frozen.md §五` |
| 4 | 用户意图对齐设计成稿 | ✅ 12 项「摆在哪 / 怎么显示 / 触发什么」+ out 项处理，标 `frozen 2026-11-04` | `intent_alignment_frozen.md` |
| 5 | 触核判定落盘（不触核 / 需触核→[V] V2） | ✅ **不触核**；`[V] V2` 记「不适用（设计不触核）」；10 条核路由逐条 file:line + sha256 校验 | `kernel_touch_decision.json` |
| 6 | 契约判定落盘 | ✅ **不需要新增/修改 `public/` 契约**；条件闸门 G-C1-1（I4 若改走 public 契约 → s0601）已登记；未写 public/ | `contract_decision.json` |
| 7 | 矩阵 ↔ `CAPABILITIES` ↔ `CAPABILITY_ROUTES` 集合相等 | ✅ 12 = 12 = 12（真机 import 模块真值，非抄写） | `matrix_exhaustive.json` check[capability_id_set_equality] |
| 8 | 红先证（非恒真） | ✅ `extra`/`missing`（能力集）+ `c5-missing`/`c5-extra`（C5 缺项/多项）+ `compact-old`（旧公式）均 `AssertionError` + rc=1；随后 GREEN 复跑 PASS | `red_first.txt`；`pytest_or_run.txt` |
| 9 | **H1：C5 项集合单一源** | ✅ 冻结矩阵 §四-2 `f28_wiring` 表；spec C5 原文 5 项逐项落位（`in`/`out(native)` 显式），机判从 md 解析（非脚本常量） | `capability_matrix_frozen.md §四-2`；`matrix_exhaustive.json` check[c5_matrix_source_of_truth] |
| 10 | **H2：compact 键 = 实际公式** | ✅ `content-<nonCompactionCount>-<sha1(messageIdSequence)[:16]>`；机判 ↔ `u0_http_bridge.py:385-413,3601-3606` | `capability_matrix_frozen.md §五`；`matrix_exhaustive.json` check[compact_key_matches_implementation] |

---

## 二、`w0/` 认定为 `wp0_design/` 等价证据（人类 2026-11-03 Q1-A）

**裁决方向**：人类 2026-11-03 对收口预审 Q1 选择 **A（建议）**——「授权把 `test_reports/f28/w0/` 认定为 `wp0_design/` 等价证据，补『WP0 正式收口记录』；文档面，不改代码」；批次变更档 L-C1 同口径：「认定 w0/ 为 wp0_design/ 等价证据；补正式收口记录；新增矩阵穷尽机判脚本；**重跑 WP0 盘点：净收益低，现有基线可复算**」。
**本叶执行**：**不重跑盘点**；`w0/` 原件**只读不改**；本目录是正式收口落点（新冻结矩阵 + 意图对齐 + 两项判定 + 真机判 + 红先证）。

**等价理由（逐条）**：

1. **同源同范围**：`w0/f28_w0_capability_matrix.md` 与 `w0/f28_w0_interface_and_patch_drafts.md` 由同一 W0 批（2026-11-01）产出，盘点范围（`session.ts` 路由 + `SessionRevert/SessionCompaction` 语义 + cherry `MessageMenubar`/`Topics` + U0 桥 + madoka）与本叶 C1 判据范围一致。
2. **内容可复算**：w0 的每条能力项/落点/幂等键草案均可在源码 file:line 复核；本叶已逐项复核并冻结（差异见 §三）。
3. **净收益判断**：重跑盘点不会产生新事实，只会重复读取同一批冻结源码；C1 缺的不是「再盘一次」，而是「冻结 + 穷尽机判 + 判定落盘」。故按 Q1-A 补记录。
4. **原件保真**：`w0/` 两个文件字节未改；本目录不回写、不复制替代其历史地位，只承接「正式收口」职能。
5. **可追溯**：本 README §三 明列冻结时对 w0 草案的纠偏项，避免「等价 = 原样照抄」。

---

## 三、冻结时对 w0 草案的纠偏（等价认定的实质内容）

| # | w0 草案（2026-11-01） | 冻结（2026-11-04） | 理由 |
|---|---|---|---|
| 1 | `compact` 桥端点「`/compact` 或 `/summarize` 二选一，需 WP0 确认」 | 桥对外 `/api/session/:sid/summarize`（生产已实现）；capability id=`compact`；核路由名=`summarize` | 生产桥 `u0_http_bridge.py:2831` 已定；w0 开放项关闭 |
| 2 | `regenerate`「复用既有 prompt/send 通道（是否新端点待 WP0）」 | 复用 `POST /session/:sid/prompt_async`（U0 `send_prompt` 实际路径）；`CAPABILITY_ROUTES.path=/session/{sid}/prompt` 是**复用哨兵**，登记为字面漂移（归 C3） | 核 `SessionPaths.prompt` 实为 `/message`；实际通道见 `u0_kernel_adapter.py:869` |
| 3 | `branch`「若走核 fork 则复用 cap.fork 端点；同 cap.fork（若归并）」 | **不归并**：`branch` 与 `fork` 是两个 capability id、两套幂等键；桥 `reuse="fork"` 仅作形状参考；渲染层保留 cherry 原生 `new-branch` | 二者语义不同（UI 内消息分支 vs 核会话分叉）；避免幂等键双源 |
| 4 | `unrevert` 渲染层「回滚态横幅恢复」 | 冻结为「revert 态上下文动作」；当前只有钩子、**UI 触发点未实现**（登记 C5 追加批） | 源码中无 unrevert UI 入口；不假装已实现 |
| 5 | 触核 / 契约 = 「初步」 | 冻结：不触核（V2=不适用）+ 不需 public 契约（条件闸门 G-C1-1） | 逐路由 file:line + sha256 复核完成 |

---

## 四、交付物索引

| 文件 | 内容 |
|---|---|
| `README.md` | 本文件：WP0 正式收口三段交接 + 三值 + 等价认定与纠偏 |
| `capability_matrix_frozen.md` | 冻结矩阵：12 项 × 核/cherry/三处落点/幂等键/三值 + 核/ cherry 的 in/out 全分类 |
| `intent_alignment_frozen.md` | 用户意图对齐（摆在哪/怎么显示/触发什么），`frozen 2026-11-04` |
| `contract_decision.json` | 契约判定：不需 public 变更 + 证据 + 条件闸门 G-C1-1 |
| `kernel_touch_decision.json` | 触核判定：不触核 + V2「不适用」+ 10 路由 file:line + sha256 |
| `check_matrix_exhaustive.py` | 真机判脚本（三向核对 + 红先证注入） |
| `matrix_exhaustive.json` | GREEN 产物：计数 / 逐检查结果 / 全部分类明细 |
| `pytest_or_run.txt` | GREEN 两跑命令与输出（rc=0） |
| `red_first.txt` | RED 两跑（extra/missing，均 AssertionError + rc=1）+ GREEN 复跑 |

---

## 五、计数（GREEN 实测，2026-11-04）

| 项 | 数值 |
|---|---|
| 核侧 in-scope 唯一 method+path | **10**（11 个有核路径的 capability 条目；`branch` 复用 `fork`） |
| 矩阵行（in-scope capability） | **12** |
| `模块3.capability_keys.CAPABILITIES` | **12** |
| `模块0.u0_session_capability_bridge.CAPABILITY_ROUTES` | **12** |
| `session.ts` 会话路由总数 | 28 = in 10 + out 18 |
| 生产桥能力 handler | 9（`regenerate`/`branch`/`export` 无独立 handler） |
| chatbox 分类 | 12 registry 按钮 + 24 下拉 key（未分类 0） |
| 会话栏分类 | 27 key（未分类 0） |
| eureka chatbox 锚点 | `{revert, compact, fork}` |
| **C5 冻结项集合** | **9 行**（spec 原文 5 项 + 删除话题 + revert/fork 状态 + 编辑话题提示词）；其中 `f28_wiring=in` 5 / `out(native)` 4 |
| **compact 幂等键公式** | `cap.compact:{sid}:content-<nonCompactionCount>-<sha1(messageIdSequence)[:16]>`（空内容 `content-0-empty`） |

---

## 六、红先证两跑（判据非恒真）

- **RED `extra`**：向矩阵注入多余能力 `phantom.cap` → `AssertionError`，rc=1。
- **RED `missing`**：从矩阵移除 `revert` → `AssertionError`，rc=1。
- **RED `c5-missing`**：从 C5 冻结表移除 spec 原文「固定」行 → `AssertionError`，rc=1。
- **RED `c5-extra`**：向 C5 表注入 `ghost.cap`（`f28_wiring=in` 且不在矩阵）→ `AssertionError`，rc=1。
- **RED `compact-old`**：注入 w0 旧公式 `{mid}/{session}` → `AssertionError`，rc=1。
- **GREEN**：正向断言全过，rc=0；两跑留档。

失败信息分别指向：能力 id 集合相等（`extra`/`missing`）、C5 缺项/多项分类（`c5-*`）、compact 公式与实现不一致（`compact-old`）。六组断言 GREEN 时均通过。详见 `red_first.txt` / `pytest_or_run.txt`。

---

## 七、判定结论（摘要）

- **触核**：**不触核**。所需 10 条核路由全部存在于 `session.ts`；`session.ts` sha256 = `e7cd3f89…47c75`（22734 B，与 `wp6_kernel/kernel_decision.json` 一致，2026-11-04 复算）；`[V] V2` = **不适用（设计不触核）**。
- **契约**：**不需要新增/修改 `public/` 契约**。能力 id / 幂等键 / 桥端点均为 eurekaagent 内部约定，沿用既有 U0 `/api/session/*` 边界；未写 `public/`。**条件闸门 G-C1-1**：若 C3 的「模块0 直接 import 模块3」最终选择改走 public 契约（而非例外/注入式），则按 s0601 另行立项——本叶只登记，不写 public/。

---

## 八、边界声明（本叶实际动作）

- **只写**：`test_reports/f28/wp0_design/**` + 对 f28 四锚 `{spec,note,checklist,tasks}.md` 的 **append-only** 收口登记。
- **未写**：`public/`、`opencode/`、`modules/`、cherry、`w0/` 原件、`.trae/rules/`、根 `AGENTS.md`。
- **未执行**：git 提交、起 dev、CDP、重启/触碰共享核 4096 / 桥 8770 / 人类 Cherry 23333。
- **只读**：核 session 路由、模块0/模块3 源码、cherry 三个 H 组文件、w0 证据、closeout/clean/clean2 报告。

---

## 九、残余与闸门包（不掩盖）

| # | 残余 | 归属 / 状态 | 说明 |
|---|---|---|---|
| R1 | `regenerate` 的 `CAPABILITY_ROUTES.path` 字面漂移（`/session/{sid}/prompt` 哨兵 vs 实际 `prompt_async`） | **C3 追加批** | 本叶只登记（`DOCUMENTED_ROUTE_DRIFT` 钉住，改错即红）；不改模块0 |
| R2 | `unrevert` 无 UI 触发点 | **C5 追加批** | 钩子已备；设计已冻结（revert 态恢复动作）；不假装已实现 |
| R3 | `part.delete` 无 f28 新增入口（保留 cherry 原生） | 设计登记 | 矩阵记录为「保留原生」，非缺口 |
| R4 | I4「模块0 → 模块3 直接 import」 | **C3 / 人类或 Geass 待裁** | 条件闸门 G-C1-1；三选一（例外 / 注入式 / public 契约+s0601） |
| R5 | `opencode/**` 全树无 pre-f28 哈希基线 | C7（弱闭合） | 本叶触核判定为「不触核」；不把 mtime 证据升格为强闭合 |
| R6 | f28 整体未闭合 | 组级 | C2/C3/C4/C5/C6/C7/C8 由各组台账承载；C1 不代判 |
| R7 | **O3：compact 内容边界键对「编辑既有 part / 切换 provider-model」不敏感** | **C6 / 后续批（本批无资源窗重跑 live）** | 边界键基于消息 id 序列（排除 compaction 消息）；编辑 part 或换模型不改变 id 序列 → 同键回放旧响应。**如实登记为残余，不写成已解决** |

**闸门包（需人类裁决时才返回，本叶不调用 question）**：

```yaml
gate: G-C1-1
question: "C3 的『模块0 直接 import 模块3.capability_keys』如何消解 I4/红线 5？"
options:
  A: "人工例外（登记 + 理由 + 范围）；不改架构"
  B: "改注入式（模块0 不 import 模块3；由装配层注入派生函数）"
  C: "改为 public/ 契约（走 s0601 新增契约）"
current: "未决；本叶不裁、不写 public/、不改模块"
impact: "只影响 C3 架构面；不影响 C1 的契约判定结论（当前无 public 契约需求）"
```

---

## 九-2、GN-004 T3 整改（H1 / H2，2026-11-04 追补）

> GN-004 T3 判 **阻断**，HARD 两项落在本叶矩阵基线。本叶按「不重跑盘点」原则就地修正。

### H1 — C5 矩阵源冲突（已修）

- **原冲突**：`c45_20261104/item_sets.json` 用 `w0` 旧矩阵；本叶冻结矩阵把 `pin/clear/auto-rename/topic-prompt` 列为 out；spec C5 又把它们列为 C5 范围 → 三套口径。
- **修法**：冻结矩阵新增 **§四-2「会话栏（C5）项集合冻结」**，spec C5 原文 5 项（编辑话题名 / 导出 / 重新生成话题名 / 固定 / 清除）**逐项落位**，并新增显式列 **`f28_wiring = in | out(native)`**：
  - `in`：`rename`（接桥）、`export`（矩阵归口，原生多格式）、`session.delete`（接桥）、`revert.state` / `fork.state`（新增呈现锚）。
  - `out(native)`：`auto-rename`、`pin`、`clear-messages`、`topic-prompt`（保留 cherry 原生、不接桥）。
- **取代声明**：冻结矩阵为 f28 能力口径**唯一真相源**（I5）；`w0` 旧矩阵在冲突处以本冻结矩阵为准；`item_sets.json` 的 `matrix_source=w0` 属历史输入，C5-1 项集合口径按 §四-2 重判。
- **机判**：`check_matrix_exhaustive.py` **从 md 解析** C5 表（不再用脚本常量），逐项核对 spec 5 项 + `f28_wiring` 合法性 + `in` 项 ∈ 12 矩阵 / `out(native)` 项 ∈ 显式集合 + cherry 落点存在。红先证 `c5-missing` / `c5-extra` 均 AssertionError。

### H2 — compact 键漂移（已修）

- **原冲突**：本叶 §五 冻结 `cap.compact:{sid}:{mid}[:{pid}]` / `:session`；C6 实际实现 = `content-<非 compaction 消息数>-<sha1(消息 id 序列)[:16]>`。
- **修法**：§二/§五 改为实际公式 `cap.compact:{sid}:content-<nonCompactionCount>-<sha1(messageIdSequence)[:16]>`（空内容 `content-0-empty`），并写明「w0 `mid/session` 旧公式已被 C6 实现与 live 证据取代（2026-11-04）」。
- **机判**：从 md 解析 compact 公式，断言含 `content-` / `nonCompactionCount` / `sha1(messageIdSequence)[:16]`；并断言桥层存在 `compact_boundary_targets` / `_fetch_compact_boundary_targets` / compaction 排除 / `sha1[:16]` / `content-{len}-{digest}` / `content-0-empty` / handler `targets=targets, dedupe=True`。红先证 `compact-old`（旧公式）→ AssertionError。
- **O3 残余（如实登记，不写成已解决）**：边界基于**消息 id 序列**；「编辑既有 part」或「切换 provider-model」不改 id 序列 → 键不变、会回放旧响应。本批无资源窗重跑 live，保留 **O3 残余**（归 C6/后续批）。

### 整改后状态

- **C1 / WP0**：仍 **已闭合（设计面）**（H1/H2 属基线修正，不是新判据）。
- 新增计数：C5 表 9 行（spec 5 + 证据 4），`in` 5 / `out(native)` 4；compact 公式已与实现对齐。
- 证据：`capability_matrix_frozen.md §四-2/§五`、`intent_alignment_frozen.md §三`、`matrix_exhaustive.json`（新增 `c5_matrix_source_of_truth` / `compact_key_matches_implementation` 两检查）、`red_first.txt`。

---

## 十、三段交接（rules-5 §二）

- **(1) 工程过程**：读批次变更档 + closeout rev.2 + clean/clean2 §四 + w0 两份设计基线 + f28 四锚 + 模块0/模块3 源码 + `session.ts` + `kernel_decision.json` → 逐项补冻结（矩阵 / 意图对齐 / 契约 / 触核）→ 写真机判脚本（三向核对）→ RED（extra/missing）+ GREEN（两跑）→ 产出本目录 → append-only 回填四锚。
- **(2) 交接状态**：**C1 / WP0 = 已闭合（设计面）**。GN-004 T3 的 H1/H2 已修；实现面残余 R1–R7（含 O3）已显式登记；f28 支线整体仍 **未闭合**，不呈人类签收。
- **(3) 最终结果**：9 件交付物（本 README + 2 冻结文档 + 2 判定 JSON + 脚本 + 机判 JSON + 两份跑日志）；GREEN 计数 10/12/12/12、C5 9 行、compact 内容边界键；RED 5 跑均 AssertionError；未触核、未改 public、未起 dev。GN-004 复核由组级 T3 承载（本叶未自宣闭合）。

---

## 十一、复算命令

```powershell
# GREEN（两跑留档 = pytest_or_run.txt）
python test_reports/f28/wp0_design/check_matrix_exhaustive.py

# 红先证（两跑制；5 个反事实）
$env:F28_WP0_RED="extra";       python test_reports/f28/wp0_design/check_matrix_exhaustive.py   # 期望 rc=1
$env:F28_WP0_RED="missing";     python test_reports/f28/wp0_design/check_matrix_exhaustive.py   # 期望 rc=1
$env:F28_WP0_RED="c5-missing";  python test_reports/f28/wp0_design/check_matrix_exhaustive.py   # 期望 rc=1
$env:F28_WP0_RED="c5-extra";    python test_reports/f28/wp0_design/check_matrix_exhaustive.py   # 期望 rc=1
$env:F28_WP0_RED="compact-old"; python test_reports/f28/wp0_design/check_matrix_exhaustive.py   # 期望 rc=1
Remove-Item Env:F28_WP0_RED

# 触核哈希复算（应与 kernel_touch_decision.json 一致）
python -c "import hashlib;d=open(r'opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts','rb').read();print(hashlib.sha256(d).hexdigest(),len(d))"
```
