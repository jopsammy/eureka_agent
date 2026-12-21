# f34 T3 live 逐层样本（S5 W1 · 2026-11-03）

> 承接 `task_id = ses_e6195d1b9ffeVK6H3XT3vyEv5D` 的离线结论
> （`test_reports/f34/w1/t3_strict_20261103/`：live `layer1 evidence=0` 未闭合）。
> 本波**不依赖人类裁决判据歧义**：直接构造满足**最严格解释 C** 的真实核样本
> （target 自身 + layer1 至少 2 个后代均处于挂起态），使「每层 ≥2 条独立证据」
> 与「每层 ≥2 个被终止会话」两种读法同时成立。

## 1. 结论（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| T3-1（strict，解释 A/C 同时通过） | **已闭合** | required_layers=[0,1] 均 `meets_min=true`：layer0=2、layer1=4；`missing_layers=[]` / `under_min_layers=[]` |
| T3-2（delivered + 零裸父消息 + fallback=0） | **已闭合** | notifications=3、delivered=3/3、fallback=0、parent_delta=0、root_delta=0、parent_message_calls=0 |
| T3-4（回归） | **已闭合（回归级）** | pytest 4 套件 / vitest 22+68 / typecheck 基线全绿；`fix_r3_live` record=`guard/failed/arbitrated` + `mismatch=false`；human 路径未被误判为 guard |
| T3-4（本 live 新样本） | **不适用（非产品红）** | 样本走 kernel-direct（`--no-main-action`，main-action sidecar 已死），不产生 M13 `terminalAttribution` record ⇒ `evaluable=false`；不得冒充绿 |
| C-f34-3 / f34 总闭合 | **未由本叶判定** | 需上级/人类裁决（本叶只提交 T3-1/2/4 证据） |

## 2. 真实核样本（无 dev UI）

- 共享核 `http://127.0.0.1:4096`（owner 30864）直连；**未重启核/桥**；未连 CDP；未起 dev；未碰 Cherry `23333`（owner 3620）。
- 真实 `task` 委派链：`root(eureka)` → `A(general)` → `B(general, target)` → `C1,C2(general)`；
  `B` 与 `C1,C2` 同时以 `python -c "import time; time.sleep(300)"` 挂起。
- guard：pid `8536`，`--window-ms 8000 --tick-ms 3000 --root-mode never --no-repacing --no-main-action`；
  按**最深优先**终止 C1(depth3) → C2(depth3) → B(depth2)。

| 角色 | kernel id | depth（相对 root） |
|---|---|---|
| root | `ses_e61741b49ffekvd3dVhkSI3lzW` | 0 |
| A | `ses_e61740152ffeuAdMleg85G65pp` | 1 |
| **B（target）** | `ses_e6173f612ffeuDNjyrW82l3Va0` | **2** |
| C1 | `ses_e6173ea2fffehQpl0WTV6jO4SG` | 3 |
| C2 | `ses_e6173ec16ffe17DUAqvJIWsw5e` | 3 |

终止证据（`live_evidence.json` / guard 账本）：

| session | depth | silenceMs | cancelReason | deliveredToParent | confirmed |
|---|---|---|---|---|---|
| C1 `…Qpl0WTV6jO4SG` | 3 | 9269 | `hung / arbiter` | true | true |
| C2 `…17DUAqvJIWsw5e` | 3 | 12795 | `hung / arbiter` | true | true |
| B `…uDNjyrW82l3Va0` | 2 | 12220 | `hung / arbiter` | true | true |

## 3. 逐层计数表（严格口径）

来源：`analyze_t3_strict.py --artifact T3/result.json` → `live_layered_table.md` / `live_layered_strict.json`。

| layer | required | sessions | terminated_sessions | arbitration | kernel_terminal | projection | evidence_total | meets_min |
|---|---|---|---|---|---|---|---|---|
| 0 | Y | 1 | 1 | 1 | 1 | 0 | **2** | **PASS** |
| 1 | Y | 2 | 2 | 2 | 2 | 0 | **4** | **PASS** |

- `T3_1.ok = true` / `evaluable = true` / `missing_layers=[]` / `under_min_layers=[]`
- `legacy`（旧口径 layers>=depth）：`subtree_terminated_layers=2 / required_min=2 / ok=true`
- projection=0 是**诚实边界面**：kernel-direct 路径没有 Cherry 主进程投影；层判定靠
  `arbitration + kernel_terminal` 两个独立证据面即已满足 ≥2。

## 4. T3-2（可复算）

`analyze_t3_strict.py` T3_2 字段：

```text
notifications=3  delivered_count=3  all_delivered=true
skipped_count=0  fallback_count=0   forbid_fallback=true
parent_delta=0   root_delta=0       parent_message_calls=0
=> ok=true
```

三条 `parent_notification` 的 `cancelReason` 均为 `reason=hung/source=arbiter`，
`deliveryDetail` 命中父 task part 的结构化 cancelReason（非裸 user prompt）。

## 5. T3-4（回归，含 human 路径）

| 项 | 观测 | 结论 |
|---|---|---|
| pytest（eureka_guard / logic / integration / session_mapping） | exit=0（60.8s） | 绿 |
| vitest F34EMainActionServer | exit=0（6.5s） | 绿 |
| vitest T3-4 归属回归 4 文件 | exit=0（10.4s，68） | 绿 |
| typecheck:node | exit=2，仅既有 `R9BusContract.test.ts:140` 基线 | 绿（基线） |
| `fix_r3_live` 复算 | `guard/failed/arbitrated` + `mismatch=false` | ok=true |
| `guard_map`（human） | `human/cancelled/human_terminated` + `mismatch=true` | 正确判非 guard（ok=false），human 路径未被吞并 |

> 新 live 样本的 `criteria.attribution.record_terminal=null`、`source=kernel_direct`：
> **不是产品缺陷**，只是该样本没有走主进程动作链。T3-4 的证据来自回归 + 既有真实
> main-action 样本（fix_r3_live）。

## 6. 器械自检 + 红先证

`red_first_live_layered.py`（两跑制；先自检，后判定）：

- **自检 14/14 = true**：artifact 可加载、target depth=2、subtree=3、三个会话均在核 DB
  且有 message、三个会话均有 `MessageAbortedError`（kernel terminal）、guard 账本
  terminated 覆盖全部 subtree、`guard.pid=8536` 与心跳一致、心跳 kernelBaseUrl=:4096、
  `stream.frames=1996` 且 `activity_events=932`（观测确实发生）、`terminate_confirmed=3`、
  终止顺序 depth 3→3→2（最深优先）、parent_notification 全 delivered、guard 已停且无残留。
- **红先证 14/14 = OK**（每组 RED 均 `AssertionError`，GREEN 通过），包括：
  - `T3-1-strict.ok`（反事实 false → 正向 true）
  - `T3-1.layer0.evidence_total>=2`（反事实 1 → 正向 2）
  - `T3-1.layer1.terminated_sessions>=2 (reading C)`（反事实 1 → 正向 2）
  - 单证据面 / 只终止 target 的反事实必失败
  - `T3-2.ok` + 注入 fallback/undelivered 的反事实必失败
  - 样本前置（depth=2、children>=2）
  - `kernel_terminal.all_subtree`
  - `T3-4.regression.fix_r3_live` / `T3-4.human-path-is-not-guard`

## 7. 复算入口

```powershell
# 逐层表（任一 artifact）
python D:\eureka_agent\test_reports\f34\w1\t3_strict_20261103\analyze_t3_strict.py `
  --artifact D:\eureka_agent\test_reports\f34\w1\t3_live_layered_20261103\T3\result.json `
  --json-out D:\eureka_agent\test_reports\f34\w1\t3_live_layered_20261103\live_layered_strict.json `
  --md-out   D:\eureka_agent\test_reports\f34\w1\t3_live_layered_20261103\live_layered_table.md

# 器械自检 + 红先证两跑
python D:\eureka_agent\test_reports\f34\w1\t3_live_layered_20261103\red_first_live_layered.py

# 三方证据面（核 DB / guard 账本 / 心跳）
python D:\eureka_agent\test_reports\f34\w1\t3_live_layered_20261103\collect_live_evidence.py

# 回归（无窗；<5min/项）
python D:\eureka_agent\test_reports\f34\w1\t3_live_layered_20261103\run_regression_live.py

# 重新构造样本（会新建真实核会话并调用模型；<=5min）
python D:\eureka_agent\test_reports\f34\w1\t3_live_layered_20261103\conductor_live_layered.py
```

## 8. 文件清单

| 文件 | 作用 |
|---|---|
| `conductor_live_layered.py` | 样本构造（真实 task 委派链 + guard 触发 + artifact 落盘） |
| `T3/result.json` | 本样本 artifact（events / target / deltas / criteria） |
| `T3/guard/events.jsonl` `heartbeat.json` `guard.pid` `guard_launcher_pid.txt` | guard 原始账本与心跳 |
| `live_layered_strict.json` / `live_layered_table.md` | 逐层计数表（严格口径） |
| `live_evidence.json` | 三方证据面（核 DB / guard / 心跳） |
| `red_first_live_layered.py` / `red_first_live_layered.json` | 器械自检 + 14 组红先证两跑 |
| `run_regression_live.py` + `pytest_all_f34.log` + `vitest_main_action_server.log` + `vitest_regression.log` + `typecheck_node.log` | T3-4 回归日志 |
| `run_conductor.log` | 构造时间线（含资源、终止顺序、guard pid） |

## 9. 边界与诚实说明

1. **未重启共享核/桥**，未触碰人类 Cherry；无 dev UI / CDP。
2. 样本只终止本样本创建的 3 个会话；guard 由精确 pid 停止；事后检查无 `time.sleep(300)` 残留。
3. 新会话留在共享核 DB 中（与既有 live 样本一致，不删除）；仅 `opencode-dev.db` 只读复算。
4. projection 面 = 0 是 kernel-direct 的结构性事实，不是证据缺失。
5. T3-4 的 `evaluable=false` 已显式登记，**不得**被读成产品红，也不得被读成产品绿。
6. `current-note.md` / `tasks.md` 只追加，不改历史结论。
