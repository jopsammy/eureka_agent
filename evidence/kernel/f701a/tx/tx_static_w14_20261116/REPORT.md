# TX-STATIC-W14 · TX-4 scope/cascade 静态分类 + TX-6 commit 路径静态残余（叶报告）

> 叶：TX-STATIC-W14（F701-a TX 子支线）。日期：2026-11-16。
> 边界：**不跑 live / 不重启共享核桥 / 不 spawn dev / 不写 `public/**` / 不写 adapter/bridge/产品码**；只写模块 i 测试与证据。
> 结论：**TX-4 纯函数静态判据复证通过；路由层 subtree/set 明确分类 `UNCLOSED(static_wiring)`（TX-4 仍为「部分」）**；**TX-6 旧 token 直接 `commit` 用例补上（`TX_FENCED`，terminal 0 条）**；16 并发 split-brain/接管/幂等证据保留（16/16、terminal 恰 1）。
> 写面：`modules/模块i_EurekaProkaryon/session/test_tx4_scope_static.py`（新增）、`session/test_tx6_fencing.py`（测试用例追加/器械修正）、`test_reports/f701a/tx/tx_static_w14_20261116/**`。**未触碰禁止写面：是（应为否）。**

---

## 一、TX-4 scope/cascade 静态分类

### 1.1 纯函数（已复证，红先证 + 正向）

| 判据 | 观测 | 产品 file:line | 测试 |
|---|---|---|---|
| node 目标集 | `["ses_root"]`，`targets_total=1` | `event/terminal_txn.py:1169` `resolve_scope`（node 分支 `:1210-1212`） | `test_tx4_scope_static.py` `_green_target_sets` |
| subtree 目标集 | `["ses_a","ses_a1","ses_b","ses_root"]`（排序去重、多层） | `resolve_scope` subtree 分支 `:1213-1218`；`_descendants_of:1149` | 同上 |
| set 目标集 | 输入 `[b,a,a]` → `["ses_a","ses_b"]`（去重排序） | `resolve_scope` set 分支 `:1219-1223`；`validate_scope_shape:1073` | 同上 |
| scope_snapshot/digest | 树序置换同 digest；`tree_version` 变则变；重复调用同值；`sha256:` 前缀 | `_scope_digest:1068`；payload 组装 `:1238-1252` | `_green_digest_snapshot` |
| 非法组合 fail-closed | node+all_in_scope / set+inherit / subtree+independent / subtree+best_effort / subtree+report_only(all_in_scope) 全 `TX_INVALID_SCOPE` | `validate_cascade:1107`（组合判据 `:1125-1140`） | `_green_illegal_combinations` |
| cascade partial report | `{targets_total:4, confirmed:[a,a1], failed:[b], missing:[root], late_targets:[late]}` | `build_cascade_report:1256` | `_green_cascade_report` |
| children_first 父屏障 | 子未 confirmed → `blocked=[b]` + `TX_CASCADE_CHILD_FAILED`；全 confirmed 放行 | `children_first_blocked:1289`；`assert_parent_confirmable:1298` | 同上 |
| 越界/漏停 | 越界 `[ses_c]`→`TX_INVALID_SCOPE`；漏停 `[ses_b]`→`TX_CASCADE_CHILD_FAILED`；已归因不算漏停；policy=none 不判漏停 | `check_scope_violations:1318`；`assert_no_scope_violation:1345` | `_green_violations` |

红先证（反事实断言必须 `AssertionError`）：node 错目标 / subtree 截断 / digest 版本不敏感 / 越界放行 / 漏停放行 / 非法组合放行 / 报告隐藏 failed / 父误放行 / 路由接受 subtree / 路由静默窄化 —— **RED 10/10 均命中**；GREEN 7/7 通过（`run_final/TX4-STATIC/{red_green,assertions}.json`）。

### 1.2 路由层：subtree / set 当前 `TX_INVALID_SCOPE`（未接线）

**证据（产品码）**：`session/router.py:528-541` 在 `validate_request_fields` 通过后、受理前显式拒绝非 `node`：

- `400` + `code=TX_INVALID_SCOPE`；
- `message` = 「durable V2 终止路由当前仅支持 scope.kind=node；kind='subtree' 的 cascade 执行未接线（**拒绝静默窄化**为 node）」；
- `transaction_id=None` / `terminal_ref=None`；
- 拒绝路径**不调用** `_txn_store()`（`_terminal_txn` 保持 `None`），即不创建控制面事务、不伪造受理。

**静态分类**：`UNCLOSED(static_wiring)` / **TX-4 部分**。
- 已落地：纯函数解析 / 快照 digest / cascade 报告 / 越界漏停 / `children_first` 屏障（`terminal_txn.py` TX-4 段）。
- **未接线**：路由层 subtree/set 受理、级联执行、`scope_snapshot` 落库、`cascade_report` 接线、迟到子继承执行。
- 服从 spec §5.2/§5.3：**不得静默窄化为 node**；路由当前选择显式拒绝（fail-closed），本报告不把「未接线」写成「已闭合」。

测试：`test_tx4_scope_static.py::test_tx4_route_subtree_set_unwired_static`；控件 `_green_route_node_control` 证明 `node` 路径真实受理 `202 TX_ACCEPTED` + `transaction_id`（器械自检：观测动作确实发生）。

---

## 二、TX-6 commit 路径覆盖

### 2.1 旧 token `txn.commit(..., fencing_token=old)` 直接静态用例（新增）

- 产品路径：`event/terminal_txn.py:430` `commit` → `:553-561` 将 store 的 `EUREKA_FENCING_STALE` 映射为 `TX_FENCED` / `TX_LEASE_EXPIRED`；store 侧 fence 门 `event/store.py:797-808`。
- 用例：接管后（old token=1，new token=2）直接 `txn.commit(txn_id, fencing_token=old_token)`。
- 观测（F40 `TX6-FENCING`）：`code="TX_FENCED"`、`terminal_count=0`；新 holder 提交同一 txn 亦未产生第二条 terminal（`terminal_count_after=0`）。
- 红先证：`_red_commit_old_token_succeeds`（反事实「旧 token 应成功」→ `AssertionError`）；GREEN `commit_old_token_fenced`。
- 结论：TX-6.1「旧 token 写入显式失败」由**直接提交路径**覆盖（不再只由 `store.append` 间接覆盖）。

### 2.2 保留项（未弱化）

- 16 并发（8 old / 8 new）append：old 成功 **0**、new 成功 **8**、old 全 `EUREKA_FENCING_STALE`、`threads_total=16`、`thread_errors=0`。
- 接管单调：token `[1,2,3]`；旧 token append（含续租后）`EUREKA_FENCING_STALE`。
- 幂等/冲突：`TerminalTxnControlStore` 与 `TerminalTxnStore` 口径一致（`TX_IDEMPOTENT_REPLAY` / `TX_IDEMPOTENCY_MISMATCH` / `TX_CONFLICT_TERMINAL_CONFIRMED`）；控制面跨实例重开仍幂等。
- split-brain：`terminal_count=1`、`distinct_terminal_tokens=[2]`、`split_brain=false`。
- RED **9/9** / GREEN **7/7**（`run_final/TX6-FENCING/{red_green,assertions}.json`）。

---

## 三、F40 唯一入口执行

| 项 | 值 |
|---|---|
| 入口 | `test_reports/_harness/test_entry_adapter.py` |
| run_id | `20261116T141341Z_29108` |
| counts | `PASS=3 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`；exit_code=0；`wall_actual_total=59.73s` |
| 墙 | case=120s / whole=300s（`--approved-overrun --approval-ref TX-STATIC-W14-20261116-whole300`）/ step=30s / stall=30s；实际 case: TX4 0.531s、TX6 0.541s、回归 58.618s |
| 资源门 | avail 11011.8MB ≥ 6144MB；`orphans` 见各 case 目录 |
| 用例 | `TX4-STATIC`（RED 10/10 + GREEN 7/7 + 器械自检 4/4）· `TX6-FENCING`（RED 9/9 + GREEN 7/7）· `MODULEI-REGRESSION`（**350 passed / 56.88s**） |
| 证据 | `test_reports/f701a/tx/tx_static_w14_20261116/run_final/**`（九件套 + 各脚本 `assertions/red_green/fixture`） |

模块 i 回归：`python -m pytest -q` @ `modules/模块i_EurekaProkaryon` → **350 passed**（含新增 `test_tx4_scope_static.py` 2 例；`test_tx6_fencing.py` 证据用例仍通过）。

---

## 四、模块 i 文件 sha256（证据固化）

| 文件 | sha256 |
|---|---|
| `modules/模块i_EurekaProkaryon/event/terminal_txn.py` | `8ed96318197d140a0a977d9d72c074abdc13cbad0a5e190a55ce8244a847a3bb` |
| `modules/模块i_EurekaProkaryon/session/router.py` | `7977f797f1ade0da0a7481ea6eba53cafb18ad8db7d074b0cf7f9fad840d274b` |
| `modules/模块i_EurekaProkaryon/session/test_tx6_fencing.py` | `b6566efdfa05f0af3819c4f5f7bcede180b478de79820c38d93212d6e5cdbc96` |
| `modules/模块i_EurekaProkaryon/session/test_tx4_scope_static.py` | `4b219d0a44b51b3f759562144465504c1e98fefc5449a02dc1d67a0971da7d26` |

（`TX4-STATIC/fixture.json` 与 `TX6-FENCING/fixture.json` 已内嵌对应 sha，可复算。）

---

## 五、残余（显式，不伪造）

| # | 残余 | 级别 | 分类 / 去向 |
|---|---|---|---|
| 1 | 路由层 `subtree`/`set` **未接线**（显式 `TX_INVALID_SCOPE`，不静默窄化）；级联执行 / `scope_snapshot` 落库 / `cascade_report` 接线 / 迟到子继承执行未做 | 未闭合 | **`UNCLOSED(static_wiring)` / TX-4 部分**；归 TX-4 剩余执行批（不允许以本报告宣称 TX-4 闭合） |
| 2 | 单实例多线程**并发** `TerminalTxnStore.commit`（越出「单写者」契约）偶发 `TX_NOT_FOUND` / `TX_INVALID_TRANSITION(unknown state None)` | 观察 / 未修 | **`RESIDUAL_UNCLOSED(concurrent_commit_race_out_of_contract)`**；split-brain 不变量仍成立（terminal 恰 1、token 唯一）；见 `diagnostics/CONCURRENT_COMMIT_RACE.json`（Direct probe 0/60 locked vs 5/60 unlocked，**非 F40 门禁**）。测试器械按单写者契约串行化（D-T4 修正，判据未放松） |
| 3 | 旧 token 提交失败会把控制记录推进到终态 `failed`；新 holder 无法复用同一 txn（`TX_INVALID_TRANSITION`） | 观察 / 未裁定 | 仅记录事实（`facts.commit_old_token.state_after=failed`），**不**当作已证正确；转 TX-2/TX-6 owner 裁定「接管是否应新建 txn / 复用」 |
| 4 | `.eureka/specs/.../checklist.md` / TX 报告的第二落点更新 | 未做 | 属 anchor owner（f25）写面；本报告为**测试写面内的 TX 报告**，建议合并行：TX-4「route subtree/set = `UNCLOSED(static_wiring)`」、TX-6「旧 token 直接 commit = TX_FENCED（terminal 0）」 |

> 未跑 live / 未重启共享面 / 未触碰 adapter/bridge/public；以上残余不改变三值：`TX-4=未闭合(部分)`、`TX-6=已证明（限定：单写者契约）`、`TX 子支线=未闭合`。

---

## 六、过程纪律留痕

- G0（Zero/lelouch）已在节点前加载并逐节点召回；popper-sword + popper-sword-coding 已加载，六步按 coding 域执行：定标尺（不变量）→ 布探针（纯函数事实 + 路由拒绝观测 + node 控件）→ 证据勘察（file:line）→ 结构性触发（静态输入矩阵，无 sleep）→ 先红（反事实断言）→ 收口（F40 三重证据 + 回归）。
- 器械自检：`route_node_accept_observed` / `route_reject_observed` / `reject_created_no_txn` / `pure_functions_evaluated` 全 true（`TX4-STATIC/assertions.json`）。
- D-T4 归因：`test_tx6_fencing.py` 的重复 commit 相位原以 8 线程并发调用单写者 `TerminalTxnStore`，实证间歇失败；以「外部串行 0/60 vs 不串行 5/60」归因，属**器械越界用法**而非 split-brain 产品红；已按单写者契约串行化并保留原判据（8/8、terminal 1、token 唯一）。
