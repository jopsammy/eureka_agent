# f37 · Homura-s-gun · H-10（UI：宝石星座 + 四视图）

> **叶**：H-10（W5，单叶；写面 = `modules/模块13_Homura-s-gun锚点契约/ui/**`、`test_reports/f37/hsg/h10/**`）。
> **不宣称**：W5 闭合、F37 闭合；**未提交 git**；未接产品运行时；未跑 live；未写 `public/` / `.anchors` / 共享核桥；未改 `core/**`、`views/**`、`signal_api/**`、`validators/**`。
> **状态**：叶级自测 **PASS**（56/56 checks；`node --test` 27/27；红先证 27/27）。H-11 通道 B **B-10** 与 G-HSG-W5 **P2-2** 均已同 `task_id` 修复并复跑。GN-004 / 人类复核未发生。
> **运行**：`python test_reports/f37/hsg/h10/tools/run_h10.py`（本地、无网络、无子进程可见窗；内部 deadline 180s，实测 ≈1.5s）。
> **只读依赖**：H-09 `views.registry.build_view` / `ViewGraph.to_dict()` / `signal_api.push.push`；H-08 `core.fold_epoch.ConstellationFolder`（根由 H-07a `MerkleDAG` 产生）；H-09 报告 `test_reports/f37/hsg/h09/REPORT.md`。

---

## 〇、三段交接

### (1) 工程过程

1. 读 spec §7.1（星座折叠）/ §7.3（push/pull）/ §8（五视图/交互/数据模型）、tasks H-10 与 §13 W4 闭合登记、checklist A-C9-01 / C-HSG-10。
2. 只读核对 H-09 `views/registry.py`、`views/model.py`、`views/*.py`、`signal_api/push.py` 与 H-08 `core/fold.py` / `core/fold_epoch.py`。
3. 确认模块13 无前端栈 → 采用 **静态 HTML/CSS/ES modules + 本地静态 harness**；Node 仅用于 `node --test`，不引入 vite/webpack/依赖。
4. 写 `ui/**`：数据消费层（snapshot 导出）、纯状态机、纯场景、确定性布局、DOM 适配、样式与入口。
5. 写 `h10/**`：导出器、运行器、27 项纯逻辑测试、27 案红先证、空态 fixture、证据。
6. 跑 `run_h10.py`：确定性导出 + 源一致性 + 静态 HTML/JS 审计 + 本地静态 harness + 27/27 node + 27/27 红先证 + 有界性能探针，落盘证据。
7. H-11 通道 B 报 **B-10（P3）**：缺失视图时 UI 未捕获 `snapshot has no view 'task'`。同 `task_id` 续接：新增 `buildSceneSafe` 错误态、`#view-error` 面板、清空旧视图与恢复测试；复跑全绿。

### (2) 交接状态

- 叶级实现与自测：**完成（PASS）**。
- 未闭合：真实浏览器 DOM / 双通道（H-11）、W5 汇总、GN-004、F37 收口（H-12）均未执行。
- 下一接续：H-11 直接打开 `ui/serve.py` 服务面做真实 DOM 与提示词注入/UI 级活测；本叶已提供快照、静态元素与纯函数判据。

### (3) 最终结果

- 实现：`ui/index.html`、`ui/styles.css`、`ui/src/{state,scene,layout,dom,main}.js`、`ui/data/snapshot.json`、`ui/serve.py`、`ui/package.json`、`ui/README.md`。
- 证据：`summary.json`（56/56）、`export_check.json`、`static_check.json`、`selfcheck.json`、`red_first.json`（27/27）、`node_tests.txt`（27/27）、`perf.json`、`fixtures/empty_view.json`、`LEDGER.md`。
- 结论：叶级 PASS；**不等于 W5/F37 闭合**。

---

## 一、技术栈与运行方式

| 层 | 选型 | 依赖 |
|---|---|---|
| 页面 | 静态 HTML + CSS（无框架） | 无 |
| 逻辑 | 原生 ES modules（`ui/src/*.js`） | 无 |
| 包声明 | `ui/package.json`：仅 `"type": "module"` | 无 dependencies |
| 导出/服务 | Python stdlib（`export_snapshot.py` / `serve.py`） | 无第三方 |
| 测试 | Node 24 `node --test` | 仅 Node 自带 test runner |

```powershell
# 1) 生成快照
python test_reports/f37/hsg/h10/tools/export_snapshot.py
# 2) 本地打开（file:// 会被浏览器禁止 fetch）
python modules/模块13_Homura-s-gun锚点契约/ui/serve.py   # http://127.0.0.1:8779/
# 3) 测试 + 证据
python test_reports/f37/hsg/h10/tools/run_h10.py
```

---

## 二、数据消费（硬约束：不重算）

`ui/data/snapshot.json` **只**由 `h10/tools/export_snapshot.py` 调用公共 API 生成：

| snapshot 字段 | 来源 | UI 用法 |
|---|---|---|
| `constellation` | H-08 `ConstellationFolder.update/snapshot`（根由 H-07a `MerkleDAG`） | 仅用于证据核对与 root/state 展示，UI 不重算 |
| `views.constellation/task/evidence/time/responsibility` | H-09 `views.registry.build_view(...).to_dict()` | 五视图节点/边/标签/状态/proof/omitted 原样消费 |
| `push` | H-09 `signal_api.push.push("pre_closure", ...)` | 状态/meaning/action/items/remaining/root 原样展示 |
| `ui` | 导出器读取 H-08/H-09 结果后的索引（hot/critical/conflict keys、view counts） | 仅作 UI 索引，不派生状态 |

**“不重算”证据**：

1. `run_h10.py` 重新调用 H-08/H-09 构建 `rebuilt`，与磁盘 snapshot 逐字段比对：constellation root/state/clusters 全等；五视图 `view/depth/root/omitted/note/nodes/edges` 全等；`push` 全等（含 `meaning/action/line_count/remaining`）→ `static_check.json` / 56 checks 全绿。
2. 导出器 AST 审计：无 `hashlib` / `merkle` / `commitment` / `state_vector` 导入，无 `sha256` / `merkle_root` / `MerkleDAG` / `StateVectorFolder` 调用；实际使用 `ConstellationFolder`、`build_view`、`push_api`。
3. UI 源码审计：无 `sha256` / `merkle` / `crypto.` / `fold_constellation` / `from_leaves` / `computeRoot|deriveRoot|deriveState` / `state_vector`；消费点包含 `snapshot.views`、`snapshot.push`、`proof?.claim/evidence/root`。
4. 所有视图节点 `proof.root` == 视图 `root` == `constellation.root`（单一来源）；详情卡只读 `node.proof`。

---

## 三、UI 功能清单（对应 spec §8）

| 项 | 落地 |
|---|---|
| **默认宝石星座** | 默认 `constellation` + `far`；簇=星团、锚点=宝石 |
| 视觉通道 | `color`→状态色、`impact`→半径、`brightness`→透明度/光晕、`pulse`→CSS 脉冲 |
| **语义缩放** | 远=顶层簇/域/范围/纪元；中=顶层+热/关键/冲突/回滚；近=单焦点宝石 + 直接邻居 + 卡 + 证明 |
| **四视图标签** | 星座/任务/证据/时间/责任 5 标签；切换重置下钻；键盘 1–5 |
| **点击下钻** | 簇/域/范围 → `mid`；成员/证据/宝石 → `near`；面包屑 + 返回（trail 回退） |
| **claim/evidence/root** | 右侧详情卡逐项展示 `node.proof`；簇节点显示成员列表 |
| **冲突高亮** | `labels=conflict` / `attributes.conflict` / `state.S=conflict` → 虚线红环；责任视图冲突簇同标 |
| **回滚高亮** | `rollback_epoch` / `anchor_ref` / rollback 边 → 琥珀点线环 + 高亮边；时间视图可见 |
| **空态** | 0 节点 → 「当前无簇」，不伪造节点 |
| **超预算** | 原样显示 H-09 `note`（「还有 K 个对象未展开」）；预算条独立展示 omitted |
| **关键簇可见** | 远景即显示 H-09 保留的全部关键簇；右栏徽章显示关键/冲突/回滚计数 |
| **不一次性铺开** | 远景只渲染顶层；中景仅异常成员；近景仅焦点邻域；每次只渲染当前视图/缩放 |
| **证明确认** | push 卡展示 status/meaning/action/items；点击 item 定位簇 |

---

## 四、测试与红先证

### 4.1 `node --test`（27/27）

- 状态机：默认视图/缩放、5 视图切换、非法视图/缩放拒绝、缩放边界、簇→中/成员→近、返回、trail 重置、选择校验。
- 场景：五视图同根、远/中/近可见集、五视图不越界、证据虚线、时间回滚、责任冲突、下钻 proof、超预算原文、关键簇保留、push meaning/action 原样、空态、布局有限性、选中详情 root。

### 4.2 红先证（27/27，RED/GREEN 两跑）

`red_first.json`：每案 RED = 反事实断言必须抛 `AssertionError`；GREEN = 正向断言通过。

| # | case | RED（反事实） | GREEN |
|---|---|---|---|
| 1 | default_zoom_far | 默认缩放=near | =far |
| 2 | default_view_constellation | 默认视图=task | =constellation |
| 3 | zoom_in_mid | 放大后=far | =mid |
| 4 | zoom_out_clamps_at_far | 缩小后=mid | =far（clamp） |
| 5 | invalid_view_rejected | 非法视图被接受 | 必拒绝 |
| 6 | invalid_zoom_rejected | 非法缩放被接受 | 必拒绝 |
| 7 | view_switch_resets_trail | 切视图后 trail 仍为 1 | 清零 |
| 8 | cluster_drill_goes_mid | 簇下钻后=far | =mid |
| 9 | anchor_drill_goes_near | 成员下钻后=mid | =near |
| 10 | back_restores_intermediate_zoom | 返回后=near | =mid |
| 11 | far_zoom_does_not_spread_members | 远景含成员锚点 | 远景仅顶层 |
| 12 | critical_clusters_visible_at_far | 远景关键簇计数=0 | 全部关键簇可见 |
| 13 | over_budget_note_is_explicit | 超预算文案=“全部对象已展开” | =H-09 note 且含“还有” |
| 14 | conflict_highlighted | 冲突簇 conflict=false | true |
| 15 | rollback_epoch_highlighted | 时间视图无回滚纪元 | 有且高亮 |
| 16 | proof_root_passthrough | 详情 root ≠ snapshot root | 相等 + claim/evidence |
| 17 | push_meaning_verbatim | push meaning 与 snapshot 不同 | 原样相等 |
| 18 | empty_projection_is_empty | 空投影 empty=false | true + 0 节点 |
| 19 | missing_view_error_state | 缺失 task 视图时 error=null | `view_missing` + “视图不可用：task” |
| 20 | missing_view_no_stale_nodes | 错误态仍残留节点 | 0 节点 / 0 边 / detail=null |
| 21 | missing_view_recovers_on_switch | 切回星座仍错误 | error=undefined 且节点 >0 |
| 22 | broken_view_error_state | 坏视图 error=null | `view_broken` + 不抛异常 |
| 23 | missing_view_tabs_preserved | 错误态标签 <5 | 5 标签保留且 task active |
| 24 | missing_view_budget_unknown | 错误态 criticalCount=0 | `unknown=true`、计数全 null |
| 25 | missing_view_badges_unknown | 错误态徽章 critical=“0” | “—”（冲突/回滚同） |
| 26 | missing_view_no_all_expanded_success | 错误态预算含“全部对象已展开” | 含“不可判定”/“—”，无 0/“全部展开” |
| 27 | missing_view_budget_recovers | 切回后仍 unknown | unknown 消失、数值恢复 |

### 4.3 器械自检（观测确实发生）

`selfcheck.json.ok=true`：

- snapshot 文件存在、字节数 > 10k、重复导出字节一致；
- 五视图 root 全部相等；HTML 解析到 31 个 id、5 个 `data-view`、3 个 `data-zoom`；
- fixture 计数：12 簇 / 6 关键 / 1 冲突 / 3 热 / 5 视图 / omitted 6 / push items 8；`evidence_missing`、`rollback_epoch`、`unknown/scope` 节点存在；
- 本地静态 harness 实际 HTTP 200 拉取 `/`、`/styles.css`、`/src/main.js`、`/data/snapshot.json`；
- `node --test` 实际执行（27 tests / 0 fail，TAP 解析）；红先证实际执行（27 案）；
- 性能探针实际执行 1500 场景；
- 无网络、无 live、无产品运行时接线；Node 子进程带 `CREATE_NO_WINDOW (0x08000000)`。

### 4.4 性能与护栏（负载敏感）

| 项 | 实测 |
|---|---|
| 1500 次 `buildScene`（5 视图 × 3 缩放 × 100 轮） | **26.5 ms**（≈0.018 ms/场景） |
| 单命令墙钟 | **1.5 s**（deadline 180s，内部子进程 timeout 120s） |
| 可用内存 | 15,550 MB → 15,419 MB（≥6144 门） |

护栏：布局循环按节点数有界；测试/导出/服务均单命令完成；无 `sleep` 长循环；无可见窗；无子进程树杀。

---

## 五、未闭合项与风险（如实登记）

1. **GN-004 / 人类未审**：本叶只到叶级自测 PASS；**W5/F37 未闭合**。
2. **真实 DOM / 双通道未跑**：真实浏览器渲染、提示词注入、UI 级机判、live 归 **H-11**；本叶仅静态 HTML 解析 + 纯函数 + 本地 HTTP harness。
3. **数据为确定性 fixture**：不是线上 86 legacy 锚点的真实会话投影；真实数据接入需 H-11/H-12 或后续运行时接线，替换 snapshot 即可（字段契约不变）。
4. **只读展示**：无 ack / 无写回 / 无产品运行时；hot 由导出器传入 `hot_keys`，过期由 `expired_claims` 传入，回滚纪元由 `RollbackEpoch` 传入（不猜语义）。
5. **近景默认焦点**：未选中时自动聚焦第一个 anchor（有则）以便展示卡+证明；真实交互下的焦点策略留 H-11 观感裁决。
6. **浏览器能力**：CSS 使用 `color-mix()` 与 `:has` 无关特性（Chromium/Electron 现代版可用）；旧浏览器降级未验证。
7. **可访问性**：提供 `aria-label`/键盘操作/`prefers-reduced-motion`，但未做完整 a11y 审计。
8. **B-10 已修（P3）**：缺失/坏视图现在清旧画布并显示「视图不可用：&lt;kind&gt;」，可切回恢复；真实 DOM 复验仍归 H-11。
9. **未做**：未改 spec/tasks/checklist；未写 `public/` / `.anchors`；未提交 git。

---

## 六、证据清单

| 文件 | 内容 |
|---|---|
| `summary.json` | 56/56、失败清单、耗时/内存、node/red/perf 摘要 |
| `export_check.json` | snapshot 路径/字节/root/state/簇数/视图计数/push |
| `static_check.json` | HTML 元素、五视图/三缩放、JS 语法、源码审计、本地 harness、fixture 计数 |
| `selfcheck.json` | 观测自检布尔集 + 全量 checks |
| `red_first.json` | 27 案 RED/GREEN 两跑明细 |
| `node_tests.txt` | `node --test` TAP 原始输出（27/27） |
| `LEDGER.md` | 叶级执行台账（含 B-10 同 ID 续接记录） |
| `perf.json` | 有界性能探针（负载敏感） |
| `fixtures/empty_view.json` | 空投影 fixture（空态判据） |
| `tools/export_snapshot.py` | 唯一数据导出入口（H-08/H-09 公共 API） |
| `tools/run_h10.py` | 测试/证据运行器 |

---

## 七、H-11 通道 B · B-10（P3）修复（同 `task_id` 续接）

### 7.1 现象与根因

- **现象**：删除 `snapshot.views.task` 后点击「任务」标签，`buildScene → getViewGraph` 抛出
  `snapshot has no view 'task'`；`main.render()` 无捕获，异常中断渲染，**旧星座画布/DOM 滞留**，
  界面无显式错误；切回星座可恢复。
- **根因**：视图缺失/坏数据是**预期可发生的输入状态**，但渲染入口把它当成不可恢复异常；
  同时 `render()` 在 `buildScene` 之前未准备“清空旧画布 + 错误面板”的分支。

### 7.2 修复点（仅 `ui/**`）

| 文件 | 修改 |
|---|---|
| `ui/src/scene.js` | 新增 `buildSceneSafe`：视图缺失 → `{error:{kind:'view_missing', view, message:'视图不可用：<kind>'}, nodes:[], edges:[], detail:null, ...}`；`graph.nodes/edges` 非数组 → `view_broken`；其余构建异常兜底捕获；保留 `buildScene` 原抛错语义供纯逻辑测试/调用方使用 |
| `ui/src/main.js` | 渲染入口改用 `buildSceneSafe`；错误场景仍重绘 tabs（5 标签、当前缺失视图 active）、清空 stage/detail/badge/budget，调用 `renderViewError`；节点点击/push item 点击改走安全 `nodeById`，不再触发未捕获异常 |
| `ui/src/dom.js` | 新增 `renderViewError`：显式 `role=alert` 面板——“视图不可用：task” + 切换提示 + 异常细节；无错误时隐藏 |
| `ui/index.html` / `ui/styles.css` | 新增 `#view-error` 错误面板与红色告警样式 |
| `test_reports/.../tests/*` | 新增 3 项纯逻辑测试 + 5 案红先证（缺失/坏视图、无旧节点、恢复、标签保留） |

**不滞留旧视图**：错误场景的 `nodes/edges/detail` 全为空，`renderStage` 会移除旧 `.gem` 并清空 SVG；
`renderDetail(null)` 清空证明卡；恢复时重新走正常 `buildScene`。

### 7.3 复跑结果

```text
python test_reports/f37/hsg/h10/tools/run_h10.py
PASS: 56/56 checks; node={'tests': 27, 'pass': 27, 'fail': 0}; red_first=27
exit=0
```

- `node --test`：27/27（含缺失视图错误态、坏视图、切回恢复、错误态未知徽章/预算）。
- 红先证：27/27（原 18 + B-10 5 + P2-2 4），RED/GREEN 均成立。
- 证据已刷新：`summary.json` / `red_first.json` / `node_tests.txt` / `selfcheck.json` / `static_check.json` / `LEDGER.md`。
- **同 `task_id` 续接**：是（H-11 B-10 报障后的同一叶会话；未新建叶）。
- 真实 DOM 复验仍归 **H-11**；本叶提供纯逻辑/静态判据与修复实现。

---

## 八、G-HSG-W5 P2-2 修复（错误态“0/已完成”误导）

### 8.1 现象与根因

- **现象**：缺失/坏视图的错误态仍显示「关键簇 0 · 冲突 0 · 回滚 0」与
  「预算 0 · 已省略 0 · 全部对象已展开」，把**不可判定**伪装成 0/已完成。
- **根因**：B-10 的错误场景把 `budget` 填成合法零值，`renderBadge`/`renderBudget`
  未区分「已知 0」与「不可判定」。

### 8.2 修复点（仅 `ui/**`）

| 文件 | 修改 |
|---|---|
| `ui/src/scene.js` | 错误场景 budget 改为 `unknown:true`，`budget/omitted/criticalCount/conflictCount/rollbackCount = null`；新增纯函数 `badgeValues(scene)`（unknown → `—`）与 `budgetLabel(budget)`（unknown → 「预算 — · 已省略 — · 不可判定」） |
| `ui/src/dom.js` | `renderBadge`/`renderBudget` 改用上述纯函数；错误态徽章 `—`、预算 `—/不可判定`，不再出现「全部对象已展开」 |
| `ui/styles.css` | 错误态徽章/预算灰色 `unknown` 样式 |
| `tests/*` | 新增 1 项纯逻辑测试 + 4 案红先证：错误态无 0/“全部展开”伪值、切回恢复为已知计数 |

**判据**：错误态 `budget.unknown === true`、计数全 `null`；`badgeValues().critical/conflict/rollback === "—"`；
`budgetLabel()` 含「不可判定」且不含「全部对象已展开」或 `0`；切回星座后 `unknown` 消失、数值恢复。

### 8.3 复跑结果

```text
python test_reports/f37/hsg/h10/tools/run_h10.py
PASS: 56/56 checks; node={'tests': 27, 'pass': 27, 'fail': 0}; red_first=27
exit=0
```

- 红先证新增：`missing_view_budget_unknown` / `missing_view_badges_unknown` /
  `missing_view_no_all_expanded_success` / `missing_view_budget_recovers`。
- `LEDGER.md` 陈旧计数已同步为 **56/56 checks / node 27/27 / red-first 27/27**。
- 同 `task_id` 续接：是；W5/F37 仍未闭合。
