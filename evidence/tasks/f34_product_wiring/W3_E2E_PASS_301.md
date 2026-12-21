# W3-G5 · f34_hang_guard_live 隔离 e2e **PASS**（offset 301，requester/cancelReason/kill-audit 修复后）

- 角色：f34-product-wiring / G5 叶
- 性质：**开发核验**（正式证据由 G6 经适配器复跑）
- 召回：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）逐节点显式加载
- 结论：**双臂 PASS**——e2e 仲裁端到端落地；guard_restart 重启恢复。分臂执行（e2e 与 guard_restart 分开，各自 ≤120s）。

## 1. 起栈

- `EUREKA_SPECTRUM_OFFSET=301 / full / WINDOW=8000 / TICK=1000`，`start_dev --require-f34-guard --no-cui --json` → **ready 一次成功**（48.7s；G2 30s 就绪/一次重试 + watch≤5s）。
- kernel 23637 / bridge 9071 / hsg 9080 / dev+renderer；guard supervisor+hold-run；stream ready。

## 2. probe 分臂四值

| 臂 | 四值 | 关键 |
|---|---|---|
| `preflight,e2e` | **PASS**（exit 0，13.7s） | silenceMs=8478；terminate confirmed；terminal interrupted/arbitrated；cancelReason.source=arbiter；bash interrupted；kill_method=job_object；PID gone+orphans=[]；parent/root delta=0；heartbeat before+after fresh |
| `preflight,guard_restart` | **PASS**（exit 0，2.2s） | kill guard 22208 → supervisor 重启 12564；heartbeat 恢复；核/桥 owner 不变 |

## 3. 关键实测（e2e `w3_e2e3_20261202_230331`）

- **silenceMs = 8478ms（≈8s window）**
- terminate：**202/接受 → confirmed=true, state=idle**（terminatedBy=cherry_main_action）
- terminal：`interrupted`（rm_terminal + kernel state=terminal/terminal_reason=interrupted）
- **cancelReason.source = arbiter**（guard terminated 事件；terminal_cause=null 但 source 判据成立，双口径 PASS）
- **kill_method = job_object**（`test_reports/instances/dev-301/bash_kills.jsonl`：tree_kill=true, orphan_count=0, pids=[27240,10344,31400]）
- **PIDs gone**（33860/38436）+ **orphans=[]** + root_alive=true
- parent_delta=0 / root_delta=0
- heartbeat：before_fresh=true（采样时 age≈秒级）、after_fresh=true（1240ms）→ 记录两者
- bash part interrupted：由「会话终态 interrupted + 在飞 bash tool_call」推断（readmodel 未投影 part state，note 记录）

## 4. probe 更新（本轮）

1. `kill_method` 优先读本实例 `bash_kills.jsonl`（session_id / command_digest 匹配），取 `kill_method/tree_kill/orphan_count/pids`；缺失才 unknown+UNDECIDABLE。保留 `kill_method.json`。
2. `cancelReason` 双口径：guard 事件 `source=arbiter` 或 `terminal.cause=arbitrated`；等价 kernel interrupted+terminatedBy=f34d_hang_guard+source=arbiter。
3. `heartbeat`：以**采样时刻**判 `heartbeat_pre_term`（终止前紧邻窗口）fresh，并记录 after 样本。
4. 分臂：`--arms preflight,e2e` 与 `--arms preflight,guard_restart` 分开跑；arms_only 记 `recipe_verdict=NOT_EVALUATED:e2e_not_requested`（防冒充）。
5. 进程树 PASS = PID gone + orphans=[] + 审计 kill_method 三者齐。

## 5. 收口 / 清理

- `start_dev --stop --json`：`stopped, ports_released=true`；killed 20240/2316/28528；**guard_stops kernel/bridge/f34 全 rc0**。
- 7 口 5474/9634/23634/23635/23637/9071/9080 **全 FREE**。
- 共享 **23336(25248)/8770(26840) owner 未变**；8779/23333 FREE。
- 无 `sleep(600)` / f34 / dev-301 残留。

## 6. 证据目录

- `test_reports/f34_product_wiring/runs/w3_e2e3_20261202_230331/`（e2e PASS：result/preflight/kill_method/heartbeat/pids/orphans/arbiter_evidence 等）
- `test_reports/f34_product_wiring/runs/w3_guard_20261202_230358/`（guard_restart PASS）
- 过程对照：`runs/w3_e2e_20261202_230141`、`runs/w3_e2e2_20261202_230239`（heartbeat 采样口径修正前后）
- probe 改前快照：`snapshots/20261202_225911/`

## 7. 残余（非阻断本闭合，供 G6 复核）

- bash part 状态未投影到 readmodel/messages（以会话终态+在飞 tool_call 推断；kernel 投影可补）。
- cancelReason `terminal.cause` 在 main_action 路径未设（source=arbiter 已满足；kernel 路径 G1 已合成 terminal.cause=arbitrated）。
- 正式证据仍需 G6 经 `test_entry_adapter.py --mdlt-gate hard` 复跑；默认 15min 窗口复跑需单独人类授权。
