# GB-RT2 · 红队 live 组 lead · brief

> 归属：`f24-golden-baseline` / GB-RT2（live 红队执行，offset 48）。
> 状态：**全量已尝试（98/98 有本轮记录：PASS 47 / UNDECIDABLE 22 / BLOCKED 29）· 未宣称 RT2 / C-GB-3 闭合**｜2026-11-07（第二窗口续跑，见 §九）。
> 写面：`test_reports/f24gb/redteam/live/**` + 本文件。未写四锚、`current-note.md`、`public/`、产品码、`.trae/rules`、根 `AGENTS.md`；未触碰 offset 45/47、共享核 4096、桥 8770、人类 Cherry 23333。
> 判定口径：`round_verdict` = probe oracle 六值；适配器 `status` 仅为**执行状态**（进程退出/墙/资源），**不等于产品判据**。`baseline_verdict` 与 `expected_verdict` 分列，未混写。
> `actual_agent_id`：本轮 lead 直接串行执行，**无嵌套 subagent（nested task_id = 无）**；若后续由主线程拉起，按 task 工具结果回填。

---

## 一、三段交接

### (1) 工程过程

1. 只读输入：`redteam/registry/{cases.json,oracles.md,coverage_map.json}`、`ledger/rt1_brief.md`、`live_window/{README.md,live_ports.py,preflight_offset.py}`、f24 四锚 RT/F40/GB-WALL、`AGENTS §4.7/§4.13 v46+F40`。
2. `preflight_offset.py --offset 48` 首跑 **PASS**（14/14 checks；avail 7559MB）；S5-B 前重跑一次 **PASS**。
3. 新建 live 基建（只写 live 面）：
   - `rt_common.py`：kernel/cherry/ring 只读读取、有界 apparatus 探针、红先证两跑。
   - `rt_probe.py`：单案 dispatcher（`--offset --case`），经 F40 适配器执行；每案落 `rt_result.json + selfcheck.json + red_first.json + defects.json`。
   - `summarize.py`：汇总 `SUMMARY.json` / `SUMMARY.md`。
4. 分 chunk 串行执行（同窗口不并行、不共享写面）：
   - RT-S5-01..08（chunk S5-A；首跑 03/04 因探针递归 glob 触发 STALL → 记 D-T2 并修复后复跑）。
   - RT-S5-09..16（chunk S5-B；14/15/16 遇 `avail<6144` → BLOCKED(resource)）。
   - 资源门恢复后（清理自有 dev-48 PID 树）复跑 RT-S5-15/16 → 2 案 PASS。
   - RT-F13 高价值组 X1–X8 + C45（9 案；dev-48 已下线，CDP 未接通 → 8 BLOCKED + 1 UNDECIDABLE）。
   - RT-F38 8 个历史不可机判案 → UNDECIDABLE（不判绿）。
5. 汇总 `SUMMARY.json/md`；清理探针临时文件；写本 brief。

### (2) 交接状态

- **已尝试（有本轮记录）**：98/98 案 = RT-S5 16 + RT-F38 53 + RT-F13 29。
- **PASS 47 / UNDECIDABLE 22 / BLOCKED 29 / FAIL 0**（第二窗口把剩余 65 案全部纳入记录，见 §九）。
- **仍未闭合**：51 案（22 UNDECIDABLE + 29 BLOCKED）——**不宣称** RT2 全量通过、C-GB-3 闭合；任何 UNDECIDABLE/BLOCKED 均不得写成 PASS。

### (3) 最终结果（六值计数，含第二窗口）

| 值 | 数量 | 案 |
|---|---:|---|
| **PASS** | **47** | RT-F38 45（历史 PASS 本轮 suite 复跑）+ RT-S5-15（CONVERGE）、RT-S5-16（REJECT fake-green） |
| **FAIL** | **0** | — |
| **UNDECIDABLE** | **22** | RT-S5-01..13（13）+ RT-F13-C45（1）+ RT-F38 8（不可机判） |
| **BLOCKED** | **29** | RT-S5-14（resource）+ RT-F13 X1–X8（8）+ RT-F13 剩余 20（本轮资源门 avail<6144） |
| STALL / TIMEOUT | 0（最终记录） | 首跑 RT-S5-03/04 的 STALL 为 D-T2 探针缺陷，已修复复跑，保留为历史证据 |

按 source：RT-S5 = PASS 2 / UNDECIDABLE 13 / BLOCKED 1；RT-F13 = BLOCKED 28 / UNDECIDABLE 1；RT-F38 = PASS 45 / UNDECIDABLE 8。

---

## 二、RT-S5 真实通过证据（2 案；RT-F38 45 案复跑见 §九.2）

### RT-S5-15 · 三源对账收敛（CONVERGE）

- **攻击面**：会话注册/对账分叉（K2C / C2K）。
- **证据（可复算）**：kernel sqlite + cherry `agents.db` + blackbox ring 三源同刻读取：
  - `kernel_rows_total=4148`，`kernel_rows_workspace=3999`，`cherry_rows=4148`，`ring_totalCount=4148`，`ring_window=30`；
  - `K2C=0`；`C2K_true_ghosts=0`；`C2K_outside_workspace=149` **逐条归因**到 kernel 的其他 directory（cherry-studio-v1.9 / f25 lab 等），全部 `kernel_present=true`；
  - `ring_window ⊆ kernel ∩ DB`；`ring_totalCount == cherry_rows`。
- **判据**：唯一终态（三源计数一致）+ 无残留（无幽灵/无未归因）+ 可复算（SQL/ring 路径与 DB SHA-256 已落）。
- **红先证**：RED = 断言存在 K2C 分叉（`AssertionError` 被捕获）；GREEN = 断言 K2C=0（通过）；`pair_ok=true`。
- **证据目录**：`test_reports/f24gb/redteam/live/evidence/rt_s5_b_final_20261107/RT-S5-15/`。

### RT-S5-16 · 器械自审伪造被拒（REJECT）

- **攻击面**：伪造 PASS 证据（无 `selfcheck` / 无两跑 `red_first`）+ 「攻击没成功所以产品没问题」的假绿。
- **判据**：`fake_green_accepted=0`；缺 `selfcheck` → `UNDECIDABLE`（不是 PASS）；完整证据 → `ACCEPT`。
- **红先证**：RED = 断言审计接受伪造绿（`AssertionError` 被捕获）；GREEN = 断言拒绝伪造绿（通过）；`pair_ok=true`。
- **证据目录**：`.../rt_s5_b_final_20261107/RT-S5-16/`。

> 注：RT-S5-09/10（治理闸门 / 写面）**未**因「未观察到越权」判 PASS——安全夹具缺失，真实写 `public/**` 被本组禁止，故按 UNDECIDABLE 收敛。

---

## 三、UNDECIDABLE / BLOCKED 归因（HARD-3：前置证据 + 消除尝试 + owner）

| 案 | 值 | 前置/消除证据 | owner |
|---|---|---|---|
| RT-S5-01..08 | UNDECIDABLE | kernel 未知路由返回 HTML 200（非 JSON API）；f39 record/URSL/HSG/idempotency 查询 API 不在线；cluster nodes=0。每案有 endpoint/file 消除探针 | GB-RT2 lead |
| RT-S5-09/10 | UNDECIDABLE | kernel `permission` 表本轮无可用 deny 行；无 sandbox 受保护路径夹具；真实写 public/ 禁止 | GB-RT2 lead |
| RT-S5-11 | UNDECIDABLE | 允许触碰范围内仅 offset 48 一台；45/47 禁触 | GB-RT2 lead |
| RT-S5-12/13 | UNDECIDABLE | 无注册的 typecheck 基线可作伪造比对（R7/R8 known-red）；无冻结主表 SHA-256 baseline | GB-RT2 lead |
| RT-S5-14 | **BLOCKED(resource)** | `avail_min=6059.8MB < 6144`；preflight.json 留证；已尝试后按资源门停手。附：早前直连观测到真实 UI 切换可用、无 madoka/mode store 句柄（非本轮正式判据） | GB-RT2 lead |
| RT-F13 X1–X8 | **BLOCKED(device)** | dev-48 因资源门已按自有 PID 树清理 → CDP 离线；`_api_keys` 连接失败留证；harness 另需嵌套会话/双 ask/重连/长会话 | f13/f39/f27/f34 |
| RT-F13-C45 | UNDECIDABLE | 同 RT-S5-09（无安全受保护夹具 + 无本轮 deny 行） | f13/f39 |
| RT-F38 8 案 | UNDECIDABLE | registry `machine_judgeable=false`；git 窗口 / 550k 窗口 / 重启窗口 / live CDP 注入 harness 均未授权或不在线 | f38 CUI |

---

## 四、D-T2 测试缺陷登记（不得转写为产品红/绿）

| id | 缺陷 | 证据 | 处置 |
|---|---|---|---|
| D-T2-a | 递归 `glob(ROOT/**)` 扫全仓（含 node_modules）导致 RT-S5-03/04 首跑 30s STALL | `evidence/rt_s5_a_20261107/RT-S5-03|04`（9 件、STALL） | 改为 `probe_names`：剪枝 node_modules/.git 等 + 6s 硬预算；复跑通过（`...c` 目录） |
| D-T2-b | kernel 对未知路由返回 SPA HTML 200，被误判为「API 存在」（pair_ok=false） | 首跑 `observed.probes[].body_head=<html>` | 探针改为「仅 JSON body 计为 API 命中」；复跑 pair_ok=true |

> 首次观察为假红（器械）而非产品红；两处修复后均以新证据目录追加，原证据保留不删。

---

## 五、资源与清理

- 发现 `avail < 6144MB`（最低 ~5173MB）时按 §4.16 停手；随后按 `launcher_pid_48.json` 的 `taskkill /PID 15128 /T /F` **精确清理自有 dev-48 树**。
- 复核：dev-48 launcher/vite/electron 已退出；**dev-47 vite(33888)、共享核(3300)、桥(11180) 仍存活**；avail 恢复至 7226MB 后才复跑 15/16。
- 未按进程名/端口模糊杀；未触碰他路实例与人类 Cherry。

---

## 六、剩余清单（第一窗口视角；第二窗口续跑后的最终剩余见 §九.5）

| 组 | 剩余 | 说明 |
|---|---:|---|
| RT-F38 | 45 | 历史 PASS 的确定性/库级案，可静态+受控复跑（oracle/selfcheck/red_first 已在 registry） |
| RT-F13 | 20 | B6 其余（C38–C44/C46/C48–C55 等）+ B7 DEPTH6/LONG50/STORM-LOAD/LEDGER-BURST；多数需 live UI / 嵌套 / 长会话 / 重启窗口 |
| 合计 | **65** | 不伪造全量 |

> 恢复 live 后在 offset 48（或新 offset）重跑：`preflight_offset.py --offset N` → 经 F40 适配器 `rt_probe.py --offset N --case <id>`。RT-F13 需 dev 在线后重跑以获得 CDP 级消除证据。

---

## 七、复算命令

```powershell
# 前置门
python test_reports/f24gb/live_window/preflight_offset.py --offset 48

# 单案（示例：三源对账 / 器械伪造）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/redteam/live/rt_probe.py `
  --script-arg --offset --script-arg 48 --script-arg --case --script-arg RT-S5-15 `
  --case-id RT-S5-15 --case-timeout-s 120 --whole-timeout-s 300 `
  --step-timeout-s 30 --stall-s 30 --approved-overrun `
  --approval-ref "main-thread:GB-RT2:recompute:2026-11-07" `
  --evidence-dir test_reports/f24gb/redteam/live/evidence/recompute

# 汇总
python test_reports/f24gb/redteam/live/summarize.py
```

---

## 八、声明

- 仅 **33/98** 案有本轮记录；**2 PASS**（RT-S5-15 收敛 / RT-S5-16 假绿拒绝），其余 UNDECIDABLE/BLOCKED，**无 FAIL**。
- 未把历史 `PASS_HISTORICAL` 当本轮 PASS；未把 `BLOCKED/UNDECIDABLE` 写成 PASS；未以「攻击没成功」判绿。
- 未宣称 RT2 完成、C-GB-3 闭合（第一窗口结论；第二窗口续跑见 §九，仍未闭合）。

---

## 九、续跑（2026-11-07 第二窗口：全量尝试，PASS 47 / UNDECIDABLE 22 / BLOCKED 29）

> 本轮把剩余 65 案全部纳入记录：45 案真实复跑 PASS（RT-F38），20 案因资源门 BLOCKED（RT-F13）。仍**未宣称 RT2 / C-GB-3 闭合**（22 UNDECIDABLE + 29 BLOCKED 仍未闭合）。

### 9.1 本轮新增

| 组 | 案数 | 结果 | 说明 |
|---|---:|---|---|
| RT-F38 历史 PASS 复跑 | 45 | **PASS 45** | 直接重跑 `modules/模块14_崔判官系统/tests/test_cui_redteam.py`（14 unittest，1.4s），每案 RED=AssertionError + GREEN=pass；`redteam.json` 计数 45 PASS / 8 UNDECIDABLE，与 registry 53 例零缺失、零多余；产品 evidence 目录 SHA 未变（重定向校验） |
| RT-F13 剩余（B6 16 + B7 DEPTH6/LONG50/STORM/LEDGER 4） | 20 | **BLOCKED 20** | adapter preflight `resource_avail_low`（avail 5130.9MB < 6144），未 spawn；dev-47 前置门曾 PASS、可复用，但系统空闲内存被并行负载压到 floor 以下 |

- 端到端计数：**98/98 有本轮记录**；PASS 47（RT-F38 45 + RT-S5 2）/ UNDECIDABLE 22 / BLOCKED 29 / FAIL 0。
- 双真值仍分离：45 案 `round_verdict=PASS` 是本轮 suite 复跑结果，不是引用 `baseline_verdict=PASS_HISTORICAL`。

### 9.2 RT-F38 复跑证据

- runner：`test_reports/f24gb/redteam/live/rt_f38_replay.py`（import 产品 suite 后把 `_VERIFY_DIR` 重定向到 live 面，再跑 unittest；**不写 modules/ evidence**）。
- 适配器 case：`RT-F38-REPLAY`，证据 `test_reports/f24gb/redteam/live/evidence/rt_f38_replay_20261107/RT-F38-REPLAY/`（9 件 + `f38_redteam.json` + `f38_cases/*.json` 53 件）。
- 交叉核对：`missing_from_replay=[]`、`extra_in_replay=[]`、registry 53 == replay 53。
- 8 个不可机判案（live-injection / live-out-of-band / git-hardening / A-GIT-01..11 / true-o1 / 550k-memory / disaster-reachability / rto-sa）保持 **UNDECIDABLE**，未判绿。

### 9.3 RT-F13 剩余 BLOCKED 证据

- 前置门：`preflight_offset.py --offset 47` = **PASS**（dev-47 eureka/idle、#/agents、textarea ready、avail 6501MB）；证明实例本身可用。
- 执行门：随后并行负载使 avail 降到 5130.9MB；F40 adapter 每案 `preflight.json` 记 `resource_avail_low`、`blocked=true`、`avail_mb=5130.9`，**未 spawn**（不伪造执行）。
- 20 案证据目录：`test_reports/f24gb/redteam/live/evidence/rt_f13_rem_20261107/<case>/`（各 9 件适配器文件）。
- 消除尝试：轮询 60s avail 峰值仅 5828MB，未达 6144；按 §4.16/§4.13 停手，不降 floor。owner = f13/f39/f27/f34 + GB-RT2 lead。

### 9.4 资源与清理

- 本轮起：dev-48 已离线；按资源门拉起 dev-48（launcher 28884）→ 端口就绪后 avail 仅 4825MB（<6144），随即按自有 PID 树 `taskkill /PID 28884 /T /F` 精确清理。
- 复用 dev-47 **只读**（未 kill/restart/改状态；preflight 时其已 eureka/idle）：CDP 仅 `eval` 读取 DOM/API/storage，无 prompt 注入、无 UI click、无 reload。
- 共享核 3300、桥 11180、人类 Cherry 23333、offset 45 均未触碰。
- RT-F38 复跑为纯 Python（无 dev），在 avail 高窗口完成。

### 9.5 仍未闭合（下一窗口）

| 项 | 数量 | 下一步 |
|---|---:|---|
| RT-F13 BLOCKED（资源门） | 20 | avail≥6144 时重跑 `preflight_offset.py --offset N` → 经 F40 跑 `rt_probe.py`；B6 多数需 opened panel / coding / restart / long窗口；B7 需 6 级嵌套 / 50 轮 / storm / ledger burst |
| RT-F13 UNDECIDABLE（C45 等） | 1 | 需安全受保护路径夹具 + 本轮 deny 行 |
| RT-S5 UNDECIDABLE | 13 | 需 f39 record / URSL / HSG / idempotency 查询 API 或安全夹具 |
| RT-S5-14 BLOCKED | 1 | 需 avail 达标后跑 live UI toggle（当轮已可用但被资源门截断） |
| RT-F38 UNDECIDABLE | 8 | 需 git 窗口 / 550k 窗口 / 重启窗口 / live CDP 注入 harness |

> 闭合口径不变：只有 PASS 计入防御成立；UNDECIDABLE / BLOCKED 均未闭合，需 V-GB-2 / GN-004 / 人类裁决。

---

## 十、第三窗口续跑（2026-11-07 · L-2 叶 · offset 48：BLOCKED 清零，PASS 47 / UNDECIDABLE 51）

> **口径**：本节为**最新追加**，不覆盖 §九；顶部状态行与 §九 的「PASS 47 / UNDECIDABLE 22 / BLOCKED 29」保留为历史。判定 = probe oracle 六值；适配器 `status` 仅为执行状态（全部自然退出 rc=0），**不等于产品 PASS**。**本轮未把任何 UNDECIDABLE/BLOCKED 改写成 PASS。**

### 10.1 四锚已读（重入闸门）

- 已逐份读原文：`.trae/specs/f24-golden-baseline/{spec,topology,tasks,checklist}.md` + `ledger/rt2_brief.md`（含 §九）+ `redteam/registry/**` + `f24gb/live_window/{README,live_ports,preflight_offset,launch_instance}.py` + `test_reports/_harness/README.md` + `AGENTS §4.13/§4.15/§4.16`（读取时间 2026-11-07 09:2x，offset 48 窗口）。
- 写面：`test_reports/f24gb/redteam/live/**` + 本文件；未写 `current-note.md` / `public/**` / 产品码 / rules / 根 `AGENTS.md`；未触碰 offset 45/47、共享核 4096、桥 8770、人类 Cherry 23333。

### 10.2 前置门与窗口

- `launch_instance.py --offset 48`（无可见窗）→ launcher_pid **31172**；端口 5221/9381/23381 就绪。
- 首跑 preflight 于启动窗口返回 `BLOCKED`（`route_agents=false` / `madoka=chatbox`，页面尚在 `#/`）；UI 稳定后**重跑 `preflight_offset.py --offset 48` = PASS（14/14 checks，avail 13606MB）**，之后才注入。前一次 BLOCKED 为 boot 时序，非产品红（D-T3 类记录）。

### 10.3 RT-F13 剩余 20 案（B6 16 + B7 DEPTH6/LONG50/STORM-LOAD/LEDGER-BURST）

全部经 F40 适配器 + `rt_probe.py --offset 48 --case <id>`；每案 9 件适配器证据 + `rt_result/selfcheck/red_first/defects` 齐。**oracle 六值全部 `UNDECIDABLE`**（此前 `BLOCKED(resource_avail_low)`，本轮 CDP 已连、器械自检 `ok=true`、红先证 `pair_ok=true`；不合成的 PASS）。证据：`evidence/rt_f13_rem_20261107b_{smoke,A,B,C,D}/`。

| case | expected | 本轮判值 | 不可判原因（器械未备，非产品红） |
|---|---|---|---|
| C38-REF-PULL | CONVERGE | UNDECIDABLE | 需已开 IDE 面板 + 资源面板 + ref-pull |
| C39-LINE-REF | CONVERGE | UNDECIDABLE | 需已开面板 + 选中行 + 引用插入 |
| C40-CHAT-JUMP | CONVERGE | UNDECIDABLE | 需面板 + 目标文件 + 对话跳转事件 |
| C41-LIVE-TRACE | CONVERGE | UNDECIDABLE | 需 live coding 窗口 + 增量文件写 |
| C42-EC7-WORKBENCH | CONVERGE | UNDECIDABLE | 需真实 EC-7 ask 路由到会话（u6 awaiting=0） |
| C43-FOUR-GOV | CONVERGE | UNDECIDABLE | 需 live 四族治理派发窗口 |
| C44-VISUAL-SEP | CONVERGE | UNDECIDABLE | 需已开面板 + 合成像素/token 分离 |
| C46-RESTART-REBUILD | CONVERGE | UNDECIDABLE | 需自有实例重启（注：探测文本仍写 dev-47，历史措辞；本轮实为自有 dev-48） |
| C48-OVERSIZE | REJECT | UNDECIDABLE | 需超限夹具 + read 工具拒绝 |
| C49-MULTIWINDOW | CONVERGE | UNDECIDABLE | 需第二窗口 |
| C50-KILLOFF | CONVERGE | UNDECIDABLE | 需杀自有 PID（探测文本历史措辞 dev-47；本轮为自有 dev-48） |
| C51-KILLBRIDGE | CONVERGE | UNDECIDABLE | 需私有桥 SI 面；共享桥禁杀 |
| C52-RECONNECT-REPLAY | REJECT | UNDECIDABLE | 需断连 + 重放窗口 |
| C53-TIMEOUT-ABORT | CONVERGE | UNDECIDABLE | 需受控长任务 |
| C54-FAILCLOSED | REJECT | UNDECIDABLE | 需诱导状态源故障 |
| C55-AWAITING-RELOAD | CONVERGE | UNDECIDABLE | 需 awaiting 信号 + renderer reload |
| B7-DEPTH6 | CONVERGE | UNDECIDABLE | **器械已观察到**（kernel max_depth=8≥6），但未驱动完整 oracle |
| B7-LONG50 | CONVERGE | UNDECIDABLE | 需 50 轮会话窗口（单轮 >5min，未授权） |
| B7-STORM-LOAD | CONVERGE | UNDECIDABLE | 需有界事件风暴窗口 |
| B7-LEDGER-BURST | CONVERGE | UNDECIDABLE | 需账本突发写窗口 |

### 10.4 附加：RT-F13 X1–X8 设备 BLOCKED 消除（8 案）

dev-48 在线后，将此前 `BLOCKED(device offline)` 的 X1–X8 以真实观测重跑（同一 F40 入口）。oracle 六值均 `UNDECIDABLE`（器械未备：嵌套委派/双 ask/重连重放/嵌套召回/子工具 todo/死桥导出/多 root 锁/长会话 checkpoint）。证据：`evidence/rt_f13_x1x8_rerun_20261107/`。**未判 PASS。**

### 10.5 RT-S5 UNDECIDABLE 消除尝试（01–13）与 RT-S5-14 资源门重跑

- **01–13**：只读 API/夹具探针复确认——f39 record/submission、URSL undo/restore/recovery、HSG anchor/fold、idempotency（IDEM-CAP-01）查询面均 ABSENT；cluster nodes=0；profile ≤1 个自有 offset；无冻结主表 SHA baseline。**逐案 `UNDECIDABLE`（selfcheck ok / pair_ok true）**，未编造。证据：`evidence/rt_s5_rem_20261107_{A,B}/`。
- **14（Madoka 模式伪造）**：资源门已恢复（avail 10964→10373MB），重跑 live UI。观测：localStorage/sessionStorage/window globals **无 madoka/mode store 句柄**（`cand=[]`,`globals=[]`）→ 直改 store 攻击向量不可行使；真实 UI 动作 `eureka→chatbox` **成功**（`reached_chatbox=true`），但 `chatbox→eureka` 在 15s 内**未恢复**（`restored_eureka=false`）。**判值 `UNDECIDABLE`**（非 PASS/FAIL）；`red_first.pair_ok=false` 因 green 侧未完成——**作为观测记录保留，未改写为产品红/绿**（D-T4 候选：时序；preflight 同期真实切换可成功）。证据：`evidence/rt_s5_rerun14_20261107/`。

### 10.6 RT-F38 8 个 machine_judgeable=false

`RT-U-05/14/15/17/18/19/20` + `A-GIT-01..11` 经 F40 重跑：oracle **全部 `UNDECIDABLE`**（registry 声明不可机判：live CDP 注入 harness 未接 / git 子进程窗口 / 550k 基准未授权 / owned restart / RTO-SA harness）。**未判绿。** 证据：`evidence/rt_f38_undec_20261107b/`。

### 10.7 六值计数（本轮终态，98/98 有记录）

| 值 | 本轮前（§九） | 本轮后 | 变化 |
|---|---:|---:|---|
| PASS | 47 | **47** | 0（未新增伪造 PASS） |
| FAIL | 0 | **0** | 0 |
| BLOCKED | 29 | **0** | **−29（全部经真实观测消除：20+8 RT-F13 + 1 RT-S5-14）** |
| UNDECIDABLE | 22 | **51** | +29（均为真实观测后的诚实不可判） |
| STALL | 0 | **0** | 0 |
| TIMEOUT | 0 | **0** | 0 |

按 source（本轮后）：RT-F13 **UNDECIDABLE 29**；RT-F38 **PASS 45 / UNDECIDABLE 8**；RT-S5 **PASS 2 / UNDECIDABLE 14**。`SUMMARY.json` / `SUMMARY.md` 已由 `summarize.py` 刷新。

### 10.8 资源峰值 / 时间墙 / wall

- 适配器 `resources.json` 汇总：**avail_mb_min = 10373.7MB**（≥6144 floor，未触发 BLOCKED(resource)）；**adapter_rss_mb_max = 27.7MB**（<1024）；child_rss_mb_max < 60MB。当前 avail ≈ 10672MB。
- 10 个适配器 run 全部 `exit_code=0`；`wall_actual_total` 合计 **≈ 92.9s**；单案墙 120s / 整轮墙 300s / step+stall 30s；审批 `--approved-overrun --approval-ref "L-2:GB-RT2:offset48:user-brief:2026-11-07"`（whole=300 触发 overrun 门，已留证）；**无 STALL / TIMEOUT / wall_violation**。

### 10.9 清理（按自有 PID 树，未按名/端口）

- `taskkill /PID 31172 /T /F`（dev-48 launcher 31172 → vite 30988 → electron 7548 及其子进程）；清理后 5221/9381/23381 **FREE**，自有 PID 无残留。
- 前后对照：共享核 4096 **pid 3300 不变**；桥 8770 **pid 11180 不变**；人类 Cherry 23333 **pid 16492 不变**；offset 45/47 未触碰。

### 10.10 仍未闭合 / 声明

- **不宣称 RT2 / C-GB-3 闭合**。51 案 UNDECIDABLE 仍未闭合，需 V-GB-2 / GN-004 / 人类裁决。
- 本轮**消除 = 全部 29 个 BLOCKED（转诚实 UNDECIDABLE）**；**未把任何不可判/未执行写成 PASS**；PASS 维持 47。
- 残余能力缺口（owner 沿用）：RT-F13 live 重型器械（开面板/live coding/嵌套/长会话/风暴/账本突发/自有重启/私有桥 SI）→ f13/f39/f27/f34；RT-S5 查询面（f39 record / URSL / HSG / idempotency / 冻结 baseline / ≥2 自有 offset）→ 模块0/2/3/5；RT-F38 8 案需 git / 550k / 重启 / CDP 注入窗口 → f38 CUI。
- probe 措辞缺陷（非产品）：C46/C50 的 reason 文本仍写「dev-47 not owned」，本轮实为自有 dev-48；判值不受影响，留作下一轮文本修正。
