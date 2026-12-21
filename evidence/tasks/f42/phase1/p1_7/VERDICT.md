# P1.7 VERDICT — 只读集群树（cluster tree, read-only）

- 判据：**FC6**（`spec.md` / `topology.md` P1.7 行：只读集群树 + 无写/控制）
- 三值：**未闭合**（FC6 真实子会话活测 + 渲染接线未做；本叶仅完成通道 A 只读断言）
- 通道 A：**PASS（11/11 本叶单测绿；全量 87 passed / 0 failed）**
- 通道 B：**当前不可判定**（8770 桥未运行 + `f42.p17` manifest 未登记）
- 日期：2026-11-26

## 1. 交付范围（仅本叶写面）

| 文件 | 说明 | sha256 |
|---|---|---|
| `modules/模块16_TUI终端面/src/ui/cluster_tree.rs` | 只读集群树：`ClusterNode`/`ClusterTree`/`SessionRef`/`build`/`push_node`/`render_lines`/`is_empty`；`#[cfg(test)]` 11 单测 | `D85AA97F24547B146544508711A508A74453A61F6346F7D690A75B6EC52B5BA8` |
| `test_reports/f42/phase1/p1_7/{green_run.log,red_run.log,readonly_grep.log,VERDICT.md}` | 证据 | — |

**未改（冻结三文件）**：`Cargo.toml` / `src/main.rs` / `src/app.rs`；**未改** `src/ui/mod.rs` / `src/ui/layout.rs` / 其他 P1.2/P1.3 文件；**未改** bridge/surface/decision/glue。**不引入新依赖**（仅用 std 的 `BTreeMap`/`BTreeSet`/`HashMap`）。

## 2. 接口（保 Default、保留既有形状、可扩展）

- `pub struct ClusterNode { id: String, label: String, depth: usize }`（`#[derive(Default)]` 保留；可加字段）。
- `pub struct ClusterTree { nodes: Vec<ClusterNode> }`（`#[derive(Default)]` 保留；`ViewState` 继续用 `ClusterTree::default()`，`layout.rs` 的 `view.cluster.nodes.len()` 不受影响）。
- `pub type SessionRef = (String, Option<String>, String)` = `(id, parent_id, display_label)`。
- 只读/构建方法：`is_empty()` / `push_node(id,label,depth)` / `build(&[SessionRef]) -> ClusterTree` / `render_lines() -> Vec<String>`。

## 3. 实现要点（只读，关键）

- **构建**：从扁平会话引用 `(id, parent_id, label)` 建树；按 parent 关系算 `depth`（根 = 0），`roots` 与每个节点的 children 均按 id 排序，再**前序（pre-order）展平** → 输入顺序无关的确定性输出。
- **确定性兜底（不 panic / 不死循环）**：
  - 重复 id：去重，首次出现为准。
  - 缺 parent（parent 不在集合内）或自指（parent == id）→ 该节点挂为根（depth 0），不丢节点。
  - 环：`visited` 集合破环；无「可达根」的纯环从其最小 id 进入；每次遍历另有 `cap = 2*N+8` 的迭代上限作为第二道保险，结构上保证终止。
- **渲染**：`render_lines` 每行 = `"  ".repeat(depth)` + label（label 空则回退用 id）→ 缩进 + 文本的可渲染行。
- **无写/控制副作用的 API**：不存在任何 terminate / close / kill / delete / spawn / request_ 之类方法；树渲染路径不触达桥写端点（本模块根本不引用 bridge）。

## 4. 通道 A：命令与结果

构建隔离：`$env:CARGO_TARGET_DIR="target\leaf_p17"`；dev profile。

| 项 | 命令 | 结果 |
|---|---|---|
| GREEN（全量） | `cargo test` | `test result: ok. 87 passed; 0 failed`，EXIT=0（`green_run.log`；本叶 11 项全绿） |
| RED（两跑制） | `$env:P17_RED="1"; cargo test build_and_render_red_first -- --nocapture` | `FAILED. 0 passed; 1 failed`，panic `assertion left == right failed: flattened tree lines mismatch`，EXIT=101（`red_run.log`） |

## 5. 红先证（两跑制，同一判据能红）

- 判据载体：`ui::cluster_tree::tests::build_and_render_red_first`（构造 `root/child_a/child_b/grand` 样例）。
- **GREEN**：不置 `P17_RED` 时期望正确展平序 `["根会话","  子会话A","    孙会话","  子会话B"]` → 通过（见 `green_run.log` 中 `build_and_render_red_first ... ok`）。
- **RED**：置 `P17_RED=1` 时期望反事实序 `["根会话","  子会话B","  子会话A","    孙会话"]`（子序反转）→ `left(correct) != right(bogus)` 真失败，EXIT=101（见 `red_run.log`）。
- 结论：判据**非恒真**（能红），两跑成立。

## 6. 只读证据（无写/控制 API）

- 索引测：`ui::cluster_tree::tests::has_no_write_or_control_api` —— 用 `include_str!("cluster_tree.rs")` 自读源码，逐行断言**不含** `terminate`/`close`/`kill`/`delete`/`spawn`/`request_`（token 运行时拼接，避免守卫自触发）；GREEN 通过。
- 外部 grep：`readonly_grep.log` —— `Select-String -Pattern 'terminate|close|kill|delete|spawn|request_'` 对 `cluster_tree.rs` = **0 matches (clean)**。
- 暴露面枚举：`readonly_grep.log` 列出全部 `pub fn` = `is_empty` / `push_node` / `build` / `render_lines`——**无任何写/控制方法**。

## 7. 通道 B — 当前不可判定

- recipe 目标：`f42.p17`（子会话 → 文本树正确）。
- 三项同时不满足（未进入被测路径）：① 8770 桥未运行；② `f42.p17` manifest 未在 `mdlt-machinery` 注册表登记；③ 无真实子会话可供注入。
- 故按 `rules-MDLT.md` 记 **`BLOCKED`（当前不可判定）**，**不以任何 stub 冒充实测**，不写产品红/绿。

## 8. 接线 honest 边界

- `run_terminal` / `app.tick()` 位于**冻结文件** `src/ui/layout.rs` / `src/app.rs`，当前只驱动 bridge drain / scroll tick / surface；**尚未调用 `ClusterTree::build` / `render_lines`**。
- 即：**树模块 + 单测已完成**，但树**尚未被渲染 loop 显示**；实际接线点（在何处把事件投影喂给 `view.cluster`、在哪块区域渲染树）需**主线程裁决**（解冻 app.rs 增加调用点，或改 P1.2 layout.rs）。本叶不越界改冻结/兄弟文件，**不谎称已显示**。

## 9. 未闭合 / 阻塞 / 猜测项

1. **FC6 未闭合**：缺通道 B 真实子会话活测；缺渲染接线（见 §8）。
2. **通道 B 不可判定**：Manifest 未登记 + 无桥/无子会话。
3. 猜测：`SessionRef` 第三字段（label）由上游把 title/status 合并成显示串；若上游需分列，后续可加字段（保 Default）。
4. 排序口径为「roots 与 children 按 id 升序 + 前序」，非按时间/状态；如需其它口径属后续增强。

## 10. 证据文件

- `green_run.log`、`red_run.log`、`readonly_grep.log`、本 `VERDICT.md`。
- 源码：`modules/模块16_TUI终端面/src/ui/cluster_tree.rs`。
- 构建目录：`modules/模块16_TUI终端面/target/leaf_p17/`（隔离，不入库）。

## 11. 本轮接线（R1，组 lead 执行；三值仍 未闭合）

- 主线程裁决 R1 已解冻 `src/app.rs`；组 lead 增装配调用点 `App::set_cluster(&[SessionRef])`（内部 `ClusterTree::build`）+ `render_ui` 状态栏显示 `cluster:<n>`（树节点计数）。
- 即：`cluster_tree` 现已**有调用点可达**（`App::set_cluster` + 渲染计数）；从桥事件到 `view.cluster` 的喂数路径仍待桥活测/事件投影接线（Phase1 无真实桥）。
- 新增 app 接线单测 `set_cluster_builds_readonly_tree`（2 节点建树）；全量 `cargo test` = **107 passed / 0 failed**。
- **三值仍 `未闭合`**：FC6 仍需通道 B 真实子会话活测 `f42.p17`（桥未起 + manifest 未登记 + 无子会话）；完整树面板独立渲染区域仍属后续增强，本轮仅接入 set_cluster + 计数显示。
- 只读性质不变（`cluster_tree.rs` 无写/控制 API，grep 0 命中）。
## Round update (2026-11-26 live-fix)
- D4 wired: event_adapter indexes session.created/updated from global SSE into ViewState.sessions -> ClusterTree::build; render_ui shows read-only cluster panel when non-empty.
- Live PASS: cluster panel + node rendered after real session created (d4_probe.json). FC6 still NOT closed (read-only preserved; no write/control API).

## FINAL closure-package block (2026-11-26)
- judgement: FC6
- three_value: CLOSED (real parent/child sessions; cluster=2; read-only) [per closure facts]
- key_command: cargo test cluster_tree:: ; conpty tree probe (R4)
- red_first: P17_RED => fail ; GREEN pass (p1_7/red_run.log, p1_7/green_run.log) ; readonly_grep.log
- evidence: p1_7/VERDICT.md ; p1_7/green_run.log ; p1_7/red_run.log ; p1_7/readonly_grep.log ; _LIVE/evidence/R4_tree.json ; _LIVE/evidence/R4_tree.txt
- residual/unproven: none per closure facts (read-only preserved)
- NOTE: closure = human ruling + G2; NOT a closure declaration.
