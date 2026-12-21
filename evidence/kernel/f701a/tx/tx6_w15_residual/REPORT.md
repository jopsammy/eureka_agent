# TX6-RESIDUAL · W15 只读残余评估（三值结论）

> 叶：`TX6-RESIDUAL`。日期：2026-11-16。模式：**只读评估**（不改 module i 测试、不改产品码；不跑 live；命令 ≤30s）。
> G0（Zero/lelouch）逐节点召回；按 `popper-sword` + `popper-sword-coding`（定标尺→布探针→证据勘察→结构性触发→先红→收口）。
> 边界：仅写 `test_reports/f701a/tx/tx6_w15_residual/**`；未写 module i / public / current-note / adapter / bridge。

## 〇、总体结论

**`PARTIAL_UNDECIDABLE`（逐条：A = `PASS_STATIC`；B = `PARTIAL_UNDECIDABLE`）**

- **A（old-token failed txn state）可静态闭合**：失败显式、状态/cause/last_error 可观测、契约一致、无 terminal、无 fail-open；新 idempotency key 可接管并确认一次。
- **B（越界并发 commit typed error）不能在不改产品码的前提下静态闭合「并发安全」**：只能闭合为「按单写者契约不得依赖并发 commit」。其失败是**显式 typed error**、**split-brain 不变量全轮成立**，故**不是产品红**，也不得报绿；标 `PARTIAL_UNDECIDABLE`。
- **无静默 split-brain / fail-open**（证据见 §三）。

---

## 一、A · 旧 token commit 失败后的控制记录（`PASS_STATIC`）

### 1.1 实测事实（F40 `TX6-RESIDUAL-W15`，in-process temp sqlite）

`old_token=1 → new_token=2` 接管后，`txn.commit(txn_id, fencing_token=old_token)`：

| 观测 | 值 | 判读 |
|---|---|---|
| 提交结果 | `TX_FENCED` | 显式失败（FC-TX-6.1） |
| 控制记录 `state` | `failed` | 终态，可观测 |
| `cause` | `lease_lost` | 可观测 |
| `last_error` | `{"code":"TX_FENCED","message":"lease_lost","retryable":false}` | 可观测、typed、不可重试 |
| `finished_at` | 非空（`2026-11-16T14:46:31.148Z`） | 收口时间可观测 |
| `terminal_count` | `0` | **失败不写 terminal**（不伪造已停） |
| `recover().scanned` | `0` | `failed` 不被 recover 接管（显式） |
| 同 key 回放 | `TX_IDEMPOTENT_REPLAY` + `state=failed` + `last_error` 保留 | 回放不把失败洗成成功 |
| 新 key 受理 | `TX_ACCEPTED` | 接管可继续 |
| 新 key 提交 | `state=confirmed`，`terminal_count=1` | 恰确认一次 |

证据：`f40/TX6-RESIDUAL-W15/residual_facts.json#old_token_failed_state`（14/14 checks 全 true）。

### 1.2 契约一致性（file:line）

- 提交与 fence 映射：`event/terminal_txn.py:430`（`commit`）→ `:553-561`（`EUREKA_FENCING_STALE` → `TX_FENCED`/`TX_LEASE_EXPIRED`，并 `_finish_failed`）；store 侧门 `event/store.py:788-808`。
- `failed` 写入：`event/terminal_txn.py:646-677`（`state=failed` + `cause` + `last_error_json` + `finished_at`）。
- 可观测：`event/terminal_txn.py:249-263`（`_view` 解析 `last_error`）。
- 状态机：`event/terminal_txn.py:35-43`（`failed` 无出边）。
- recover 跳过 failed：`event/terminal_txn.py:680-723`（SQL 只扫 `accepted/terminal_pending`）。
- 同 key 回放：`event/terminal_txn.py:314-332`（返回既有 view，保留 `state/cause/last_error`）。

**判定**：`PASS_STATIC`。残余「同一 txn 在新 holder 下不可复用」是**设计内显式行为**（failed 为终态），接管路径 = 新 idempotency key 重新受理（实测 `TX_ACCEPTED` → `confirmed` 一次）。**不属产品红**；仅建议 TX-2/TX-6 owner 在文档中写明「failed 控制记录需新 key 接管」。

---

## 二、B · 越界并发 commit 的 typed error（`PARTIAL_UNDECIDABLE`）

### 2.1 实测事实

| 模式 | 轮数 | `bad`（非 8/8 成功） | 观测错误码 | split-brain 不变量违反 |
|---|---|---|---|---|
| 外部串行锁（守单写者契约） | 16 | **0** | — | **0** |
| 8 线程并发（越界用法） | 16 | **1** | `TX_INVALID_TRANSITION` | **0** |

（W14 诊断另见：不串行 **5/60** bad，`TX_NOT_FOUND` / `TX_INVALID_TRANSITION(unknown state None)`；串行 **0/60**。证据：`../tx_static_w14_20261116/diagnostics/CONCURRENT_COMMIT_RACE.json`。）

**关键判读**：
- 失败一律**显式 typed error**，非静默；**无 fail-open**（没有把失败当成功返回）。
- **split-brain 不变量全轮成立**：`terminal_count == 1`、`distinct_terminal_tokens == [new_token]`、16 线程 append 相位 old 0 成功 / new 8 成功。
- 该现象发生在 `TerminalTxnStore`（**单写者**控制面存储，docstring `event/terminal_txn.py:202` 区域「与 EventStore 同库同写者，单锁串行」；TX-6 失败回退 = fixed 单写者）被**同一实例 8 线程并发 commit**时，属**越界用法**。

### 2.2 测试如何吸收（非门禁）

- 门禁用例 `session/test_tx6_fencing.py:236-257` 已将重复 commit 相位**按单写者契约串行化**，判据**未放松**（仍 `commit_ok==8`、`terminal 恰 1`、`token 唯一`）。
- 越界并发证据只落在 **diagnostic**（W14 `CONCURRENT_COMMIT_RACE.json`，明标 `diagnostic_only_not_f40_gate`）；本跑 `residual_facts.json` 对 parallel 相位**只记录** `bad/codes`，并断言「失败码 ∈ typed 集合」与「split-brain 不变量 0 违反」，**不**把并发必成功当门禁。
- 因此：**typed error 已被吸收为诊断而非门禁**（符合 FC-TX-6「冲突显式失败」；并发安全本身不在契约要求内）。

### 2.3 为什么不能静态闭合

- 要证明「并发 commit 安全」，需要**改产品码**（覆盖整个 `commit` 临界区的实例级提交互斥，或并发时返回语义化 BUSY/明确拒绝），或改契约允许并发提交。本叶**不得改产品码**，故该能力保持 `PARTIAL_UNDECIDABLE`。
- 在**现有单写者契约**内可闭合：`serial 0/16 bad` + `parallel split-brain 0 违反` + 显式 typed error。结论落为「**不得依赖越界并发 commit；若未来需要，立产品任务**」。
- **不得**把本项写成产品红（无静默分叉/无双终态）或产品绿（并发安全未证）。

---

## 三、静默 split-brain / fail-open 检查

| 检查 | 结论 | 证据 |
|---|---|---|
| 是否存在两条 terminal | 否 | `terminal_count==1`、`distinct_terminal_tokens==[new]`（serial 16/16、parallel 16/16） |
| 旧 token 是否被静默接受 | 否 | append/commit 均 `EUREKA_FENCING_STALE` → `TX_FENCED`；`event/store.py:788-808`、`terminal_txn.py:553-561` |
| 失败是否被当成功 | 否 | `commit` 失败路径 `_finish_failed` + `raise`（`terminal_txn.py:544-566`）；probe checks 全 true |
| `_adopt` 是否 fail-open | 否（adopt 仅用于已有 terminal；非终态返回不写） | `terminal_txn.py:725-739` |
| `recover` 是否把 failed 当成功 | 否（跳过 failed，需新 key） | `terminal_txn.py:680-723` |
| 同 key 回放是否洗成 accepted | `TerminalTxnStore`：否（保留 `state=failed`）；**风险注**：router 控制面回放硬编码 `state:"accepted"`（`session/router.py:612-628`），当前 `TerminalTxnControlStore` 无 failed 转移 → **不可达**；若未来控制面出现 failed 行需修 | 见 §五 patch 建议 |

---

## 四、F40 唯一入口执行

| 项 | 值 |
|---|---|
| 入口 | `test_reports/_harness/test_entry_adapter.py` |
| run_id | `20261116T144630Z_34912` |
| 用例 | `TX6-RESIDUAL-W15`（`probe_residual.py`） |
| counts | `PASS=1 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`；exit=0；wall 2.631s |
| 墙 | case=30s / whole=30s / step=30s / stall=30s；`wall_violation=false`；脚本内另有 25s 代码级 watchdog |
| 资源 | avail_before 11617.8MB ≥ 6144MB；child RSS max 37MB < 1024MB；isolated temp；`orphans=[]` |
| 证据 | `test_reports/f701a/tx/tx6_w15_residual/f40/**`（九件套 + `residual_facts.json`） |

输入 sha（与 W14 一致，证明本叶未改 module i/product）：`terminal_txn.py=8ed96318…`、`store.py=0336ffeb…`、`test_tx6_fencing.py=b6566efd…`（完整 sha 见 `residual_facts.json.inputs`）。

---

## 五、最小 patch 建议（**未落盘**；TX4-WIRE 正在写 module i）

### 5.1 测试（若要把 A 的观测固化进 module i 回归）

在 `session/test_tx6_fencing.py::_commit_old_token_facts`（`:415-462`）返回字典追加，并在 `_green_commit_old_token_fenced`（`:595-600`）断言：

```python
view = txn.get(txn_id)
"cause_after": view.get("cause"),
"last_error_after": view.get("last_error"),
"finished_at_after": view.get("finished_at"),
"recover_scanned_after": txn.recover()["scanned"],
# 断言：
assert view["cause"] == "lease_lost"
assert view["last_error"]["code"] in ("TX_FENCED", "TX_LEASE_EXPIRED")
assert view["last_error"]["retryable"] is False
assert view["finished_at"]
assert recover_scanned == 0
```

> 说明：本叶**未改**该测试（避免与 TX4-WIRE 写面冲突）；A 的可观测性已由本叶只读探针独立取证。

### 5.2 产品（仅当「并发 commit」成为需求才做）

- `TerminalTxnStore.commit`（`event/terminal_txn.py:430-612`）增加**实例级提交互斥**，覆盖整个 read→write→confirm 临界区（现锁只覆盖各 DB 调用段，跨段 read-modify-write 相互交错）；或并发调用时显式返回 `TX_BUSY`（语义化拒绝，仍 fail-closed）。
- `session/router.py:623` 回放 `state` 改为 `view.get("state") or "accepted"`（当前控制面无 failed 转移，低优先）。
- **不建议**在单写者契约内为越界并发做补丁；应在文档/调用约定中禁止并发 commit（TX-6 fixed 单写者）。

---

## 六、未自闭合声明

- 本叶**只读评估**：未修改 module i 测试、未修改产品码、未写 `public/`、未写 `current-note.md`、未跑 live、未重启共享核/桥。
- A 判 `PASS_STATIC`（只读证据充足）；B 判 `PARTIAL_UNDECIDABLE`（并发安全需产品变更，不能在只读面闭合）。
- 本报告**不**宣称 TX-6 全局闭合、不宣称 `RESIDUAL_UNCLOSED(concurrent_commit_race_out_of_contract)` 已修复；该残余转 TX-2/TX-6 owner 按 §五 决策。
- 未自闭合：本叶结论需上级/GN-004 独立核验后方可并入 TX 清单。
