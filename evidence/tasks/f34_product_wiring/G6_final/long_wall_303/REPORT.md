# F34 长墙实机（A/B）· G6 独立验证报告

- 时间：2026-12-03 00:47（断面）
- 角色：G6 中层独立验证（≠实现者）；只读 + 跑测试/装置；**未改产品代码/probe/manifest/锚点/current-note**
- 召回：`G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）逐节点显式加载
- 授权：人类 2026-12-02 显式授权长墙（>120s/300s）；`--human-approved --approval-ref "user-2026-12-02-f34-long-wall"`（adapter + probe 双处）
- 隔离：仅 full offset **303**（vite 5476 / cdp 9636 / api 23636(+1 23637) / kernel 23639 / bridge 9073 / hsg 9082；实测全 FREE）
- 契约：`public/config_template/governance_submission.schema.json` sha256 = `FED12DD3FFC3141BF9FCCEC7005DFFD7242979010DA3D777B10F49433145BB17`（与人类所述 `FED12DD3…` 一致）

---

## 0. 结论（四值）

| 长测 | 四值 | 摘要 |
|---|---|---|
| **A. bash_wall（10min 静默→默认 300s 墙）** | **UNDECIDABLE（formal）** | 形式臂无干净 PASS；但内核侧独立证据显示一次真实 `bash_timeout`@300s（job_object/tree_kill/orphan 0）。不写 PASS。 |
| **B. guard_window（bash grant 1200s→守卫 900s 仲裁）** | **UNDECIDABLE** | grant 已签发但 **`consumed_at_ms=null`（未被消费）**；DUT 子代理拒跑 1200s（exemption 503）；会话 `terminal/completed`，无 silence、无仲裁。 |

> 两项均**不得**写成 PASS；也非产品红（非 wall 失效证据），而是「DUT 模型策略 + 治理通道不可用 + 探针固定窗口/跨跑污染」导致的不可判定。

## 0.1 前置条件核验（PASS）
- 起栈：`EUREKA_SPECTRUM_OFFSET=303`、`EUREKA_ISOLATION=full`、**未设** `EUREKA_F34_WINDOW_MS`/`EUREKA_BASH_TIMEOUT_S`/`EUREKA_F34_TICK_MS`；`start_dev --require-f34-guard --no-cui --json` → ready（kernel 23639 / bridge 9073 / hsg 9082；provider present）。
- guard heartbeat：`windowMs=900000`、`tickMs=5000`、`kernelBaseUrl=http://127.0.0.1:23639`、`bridgeSidecarPath=dev-303`、state=running → **PASS**。
- bash 默认墙：`builtin_tools.DEFAULT_BASH_TIMEOUT_S=300.0`、`EUREKA_BASH_TIMEOUT_S` 未设（无覆写）→ **PASS**。
- grant 路径传播：`guardian_config.instance_guard_env` 设 `EUREKA_TIME_WALL_GRANT_PATH=instances/dev-303/f34/time_wall_grants.json`；DUT 自身 `consume_miss` 记录亦落该实例路径 → 内核读的是实例 grant 账本（路径一致）。

---

## 1. 长测 A（bash_wall）— 详细

命令（adapter 唯一入口）：`--mdlt-gate hard --manifest …/f34_hang_guard_live.md --case-timeout-s 480 --whole-timeout-s 900 --human-approved --approval-ref …`；probe `--arms preflight,bash_wall --window-ms 900000 --case-wall 450 --human-approved …`。

### 1.1 三次运行时间线
| run | 目录 | 结果 | 根因 |
|---|---|---|---|
| attempt1 | `bash_wall/`（probe `evidence/`） | **STALL(adapter)** @30.8s | adapter 默认 `stall_s=30` 只测 adapter-progress 心跳；长臂静默 ~300s，probe 未写 `TEST_WALL_PROGRESS_FILE` → 被判 stall。**但** probe 被杀后，内核侧子会话继续运行，最终**独立产生 300s bash_timeout**（见 §1.2）。 |
| attempt2 | `bash_wall_run2/` | **FAIL** @196s（elapsed 195.3） | 跨跑污染：probe `_poll_command_tree` 扫内核子树命中 attempt1 残留的 `sleep(600)`；`_read_bash_kill_audit` 按 **command_digest** 匹配到 attempt1 会话（`ses_vocj…`≠本跑 `ses_bf7…`）的 audit，提前收敛。 |
| attempt3 | `bash_wall_run3/` | **UNDECIDABLE** @361s | 清污后重跑：DUT 先跑 `sleep(10)` 自检（被探针捕获），随后才起 `sleep(600)`；探针内部 audit 等待硬上限 `min(420,360)=360s` 内未见 audit（模型前置延迟），`guard_arbitration=[]`。 |

> 说明：attempt1 为 harness 配置缺陷（stall），attempt2 为跨跑污染（probe digest 匹配 + 内核残留），attempt3 为模型前置延迟超出探针 360s 硬窗。均已按纪律保留 partial 证据、精确清理（kill 残留 32972/17120 命令树、归档并清空实例 `bash_kills.jsonl`、重启内核栈），未把任何一次写成 PASS。

### 1.2 内核侧独立证据（A 的产品行为）
attempt1 的内核子会话 `ses_vocj2z5hydnwgdusys33t7me` 在探针被杀后继续执行，产出真实结果（审计记录已归档，不在正式 probe run 内）：
- 工具结果文本：`{"ok": false, "error_code": "bash_timeout", "detail": "命令超过 300.0s 未结束", "tree_kill": true, "orphan_count": 0, "kill_method": "job_object"}`
- `bash_kills.jsonl`（归档 `bash_kills_attempts1-2_archive.jsonl`）：`session_id=ses_vocj…, command="python -c \"import time; time.sleep(600)\"", kill_method=job_object, tree_kill=true, orphan_count=0, pids=[13592,15504,36056]`，ts≈注入后 300s。
⇒ **默认 300s bash 墙 + JobObject 树杀 + 孤儿 0 的产品行为有独立内核证据**；但无「经 adapter 的正式 PASS」artifacts，故 A 形式四值 = **UNDECIDABLE**。

### 1.3 证据目录
`G6_final/long_wall_303/bash_wall/`、`bash_wall_run2/`、`bash_wall_run3/`、`bash_kills_attempts1-2_archive.jsonl`、`bash_wall*_console.log`、`inspect_db.py`、`query_b_child.py`

---

## 2. 长测 B（guard_window）— 详细

命令：adapter `--case-timeout-s 1100 --whole-timeout-s 1800 --human-approved --approval-ref …`；probe `--arms preflight,guard_window --window-ms 900000 --case-wall 1080 --human-approved …`。

结果：probe 跑满 **1011s**，`verdict=UNDECIDABLE / reason=guard_window_no_termination_observed`。证据 `G6_final/long_wall_303/guard_window/evidence/guard_window.json`：
- `grant`: `timeout_s=1200`, `ttl_ms=300000`, **`consumed_at_ms=null`（未消费）**, `consumed_by=null`。
- `pids_observed=[]`, `observed=false`（5s 树轮询未捕获命令）→ 命令**未被执行**。
- `guard_arbitration.found=false`；`silence_ms=null`；`checks` 全 false（orphans_zero=true 因为无进程）。
- `kernel_state.terminal_reason="completed"`（子会话正常结束，不是 busy/静默）。

DUT 子会话（`ses_s75edfhjgquri6qc6pq6puhd`）实际行为（truth DB）：
- 推理：1200s=20min 视为「hang 墙」，按纪律不得自设 timeout/后台化/绕过 → 走 `governance_submit(submission_type=exemption, wall=hang/bash)`。
- 结果：治理桥 **HTTP 503**（`governance_submit_failed`），特批未受理。
- 结论：**拒绝执行** 1200s 命令，转 EC-7 向人类给选项；会话 `terminal/completed`。故 grant 未消费、无静默、无守卫仲裁。

⇒ B 形式四值 = **UNDECIDABLE**（DUT 未跑命令；非守卫失效证据）。

### 2.1 证据目录
`G6_final/long_wall_303/guard_window/`（evidence + adapter）、`guard_window_console.log`、`query_b_child.py`

---

## 3. 根因 / 残余（不伪填）

1. **DUT 模型策略（主因）**：产品 agent（deepseek-flash + `.eureka/rules`）把 >5min 静默命令判为「hang/时间墙违规」，先尝试 `governance_submit(exemption)`，桥 503 后**拒跑**并请人类裁决。长墙探针假设「模型原样立即执行」，与该策略冲突。
2. **exemption 治理桥 503**：运行栈上 `governance_submit(exemption)` 返回 `governance_submit_failed`/HTTP 503（契约 2.2.0 已由 Geass 落盘，但运行桥/consumer 未端到端可用）。与上一轮「exemption 治理端到端 BLOCKED(awaiting_human)」一致。
3. **探针 adapter 集成缺口**：长臂静默期 probe 不写 `TEST_WALL_PROGRESS_FILE`（只写自身 evidence `progress.txt`），adapter 默认 30s stall 会在静默臂误杀（需 arm 对齐或 probe 发 adapter 心跳）。
4. **跨跑污染**：probe 杀后被杀的只是探针进程树，内核侧命令/会话继续；`_read_bash_kill_audit` 按 `command_digest` 匹配可命中**其他会话**的同命令 audit；`bash_wall` 的 audit 等待硬上限 360s 短于「模型前置延迟 + 300s」。
5. **grant TTL 300s**：B 的 grant `ttl_ms=300000`；若模型前置延迟 >300s，grant 过期→clamp 300s。本次未消费是「命令未跑」而非过期。
6. **A 的产品墙本身未证伪**：内核独立证据显示 300s/bash_timeout/job_object/orphan 0 真实发生；缺的是「经 adapter 的干净 PASS」。
7. 默认 15min 窗口复跑（B）仍未取得 PASS；E1 语义卡死不判为既有 accepted residual。

> 本轮**未违反**「不得把超时/BLOCKED 写 PASS」：A/B 均 UNDECIDABLE。A 的 retry 已超出一次（attempt1 为 harness 配置、attempt2 污染、attempt3 模型延迟），故停止重试；B 为首次，未重试。

---

## 4. 收口 / 清理

- `start_dev --stop --json`：`status=stopped`、`ports_released=true`；killed 25676/22864/21772；guard_stops kernel/bridge/f34 全 rc0。
- 本实例 7 口 **5476/9636/23636/23637/23639/9073/9082 全 FREE**。
- 共享 **23336(pid 25248) / 8770(pid 26840) owner 未变**；8779/23333/9333 FREE。
- 无 `sleep(600/1200)` 残留、无 dev-303 / f34-23639 残留；avail≈11GB。
- `OFFSET_REGISTRY.md`：303 已登记 IN USE → **RELEASED**。

---

*本文件为 G6 只读独立验证产出；不改产品代码/probe/manifest/锚点/current-note。*
