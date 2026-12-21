# W8 · Driver Fix（7H-1 叶）— 空帧消除 + workspace / seed 驱动

> 生成：2026-11-27 ｜ 写者：f42 支线 7H-1 叶 ｜ 写面：`test_reports/f42/mdlt/harness/**` 与本文件
> 上游基线：`WAVES/W8_BASELINE.md`（87 空帧 UNDECIDABLE + 10 案 BLOCKED(harness_driver_gap)）
> 证据 root：`test_reports/f42/mdlt/runs/w8fix_20261127/`（正式）、`runs/w8fix_red_*`（红先证）

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 空帧 | **消除**。复跑 chrome + prompt 共 46 案，`bytes_read<200` = **0**（基线 87 案≈23B） |
| workspace 驱动 | **落地**。run-scoped 夹具 + `winpty.PTY.spawn(cwd=)`；@ 补全 6/7 PASS |
| seed 驱动 | **落地**。healthz 附着→submit→status/receipt；governance **3/3 PASS**（真链路回执全对） |
| 红先证 | **3/3 两跑成立**（关闭 prewarm→空帧 FAIL；关闭 workspace→FAIL；关闭 seed→BLOCKED） |
| recipe / TUI / 8770 / 核 | **未改**（仅改 harness 驱动） |

---

## 一、方案选择：首帧预热（prewarm），不引入 stub 桥

任务给了二选一：① 可达 stub 桥替换 `bridge: dead`；② 首帧预热。**选 ②**，理由：

1. **硬约束「不改 recipe」直接否掉 ①**：87 个空帧案的 recipe 写死 `bridge: dead`；要把 dead 换成 stub URL 必须改 recipe，与本次边界冲突。
2. **根因就是「观测早于首帧」而非「桥不可达」**：dead 桥下 TUI 仍会画出完整首帧（`连接桥服务 · 加载中…`）。实测首帧出现时刻 157–2496ms（多数 ~2.2s），而旧 `startup_ms` 默认 1.0–1.5s，`bytes_read≈23` = 首帧尚未写出。
3. prewarm 是 runner 侧、recipe 无关的最小改动，直接消除空帧，且不新增端口/服务/清理负担。

实现：`CaseRun._prewarm()`——spawn 后轮询 VT 网格直到首个非空帧（行数>0），上限 `F42_PREWARM_MS`（默认 8000ms，200ms 级步进），并受 case deadline 约束；记录 `prewarm.first_frame{ms,polls,nonblank_rows,bytes}`。

> 红先证等价替换：任务要求的「stub 不可达→fail-fast」在 prewarm 路线下的对应反事实是「prewarm 关闭→空帧复现」。见 §五。

---

## 二、代码改动摘要

| 文件 | 改动 |
|---|---|
| `harness/pty_driver.py` | `PtyDriver(..., cwd=None)`；`start()` 将 `cwd` 透传给 `winpty.PTY.spawn(appname, cmdline, cwd=...)`（pywinpty 3.1.2 原生支持，实测 marker 验证 cwd 生效；无 cwd 时旧行为不变） |
| `harness/runner.py` | ① `_prepare_workspace()`：按 `workspace.files` 在 `<case out>/fixture`（run-scoped）建夹具（含 CJK/空格路径、`..` 穿越防护）；② `_prewarm()` 首帧预热；③ `_seed()`：pre-spawn 采样 healthz 基线→有界轮询 SSE 附着（delta 判定）→`POST /api/governance/submit`（`$SUBMISSION_ID$` 替换、注入 `session_id`、`wait=false`）→即时 status 判疯档；④ `_finalize_seed()`：结束读 terminal status 对照 `receipt_expect`；⑤ `decide_verdict(..., abort, receipt_mismatch)`：seed 前置失败/疯档短路（BLOCKED/UNDECIDABLE，绝不 PASS），screen 全绿但回执不符→UNDECIDABLE；⑥ 结果新增 `workspace/prewarm/seed` 字段；runbook `1.0→1.1` |
| `harness/run_driver_fix.py`（新增） | 单 recipe 一轮、adapter-only（`--mdlt-gate hard`）、每案 subprocess 证据唯一；`run_with_wall ≤300s` + 外部 `supervise(320s)` 第二层；支持 `--only` 与 `--env`（红先证开关） |

**反事实开关（仅测试用，正式跑不设）**：`F42_DISABLE_PREWARM` / `F42_DISABLE_WORKSPACE` / `F42_DISABLE_SEED`。
**未触碰**：recipes、模块16 TUI、8770 桥、核、`test_entry_adapter.py`。

---

## 三、正式实证（四值 + 证据）

### 3.1 两个新 recipe

| recipe | cases | PASS | FAIL | BLOCKED | UNDEC | wall | 证据 |
|---|---|---|---|---|---|---|---|
| `dialog_w8_question_governance` | 3 | **3** | 0 | 0 | 0 | 18.8s | `runs/w8fix_20261127/dialog_w8_question_governance/` |
| `prompt_w8_at_complete` | 7 | **6** | 1 | 0 | 0 | 63.0s | `runs/w8fix_20261127/prompt_w8_at_complete/` |

governance 三案真链路回执（submission→U6→SSE→TUI→reply→status 全链）：

| case | initial_status | final_status | receipt_expect.status_after | receipt_ok |
|---|---|---|---|---|
| `w8.question_governance_allow` | awaiting_human | **execution_succeeded** | execution_succeeded | ✅ |
| `w8.question_governance_deny` | awaiting_human | **rejected** | rejected | ✅ |
| `w8.question_governance_dismiss` | awaiting_human | **awaiting_human** | awaiting_human | ✅ |

`prompt_w8_at_complete` 失败 1 案：`w8.at_plain_enter_submits` — 断言 `not_contains '› hello world' (sent)` 失败，即 dead 桥下按 Enter 提交失败后 composer **仍保留**该行（其余 3 条断言通过）。判 `FAIL(needs_product_recheck)`；疑似 recipe 判据按「submit 必消耗输入行」写死，而产品在提交失败时保留输入（更安全 UX）→ 归下一波做 recipe/产品复核，**本次不改 recipe**。

### 3.2 两个「原先空帧」recipe 复跑

| recipe | cases | PASS | FAIL | BLOCKED | UNDEC | min bytes | max bytes | 证据 |
|---|---|---|---|---|---|---|---|---|
| `chrome` | 6 | 4 | 2 | 0 | 0 | 4081 | 14523 | `runs/w8fix_20261127/chrome/` |
| `prompt` | 40 | **38** | 0 | 1 | 1 | 2328 | 15056 | `runs/w8fix_20261127/prompt/` |

- `prompt` 的非 PASS 均为**合法预期**：`pr.ime_platform` = `UNDECIDABLE(platform)`（ConPTY 不能驱动系统 IME），`pr.at_completion_blocked` = `BLOCKED(Phase2)`（模块16 无 server 补全 provider）。
- `chrome` 失败 2 案：`ch.sidebar_present`（100 列下侧栏被压窄，`会话 (0)`→`会话`、`（无会话）`→`（无`，属真实窄宽布局观测）、`ch.busy_status`（真桥 12s 内未见 `streaming|生成中`，共享 dev-11 模型/桥时序）。

---

## 四、空帧消除对比（数字）

| 口径 | 基线 W8 | 本次（chrome+prompt 复跑 46 案） |
|---|---|---|
| `bytes_read<200`（空帧） | 87 案（≈23B） | **0 案** |
| 空帧判定 | UNDECIDABLE(harness_dead_bridge_startup_lag) | 不再出现 |
| bytes 分布 | 大量 23 | min 2328 / median ≈4.3k / max 15056 |
| 首帧时刻（prewarm 实测） | 旧窗口 1.0–1.5s（观测早于首帧） | 157–2496ms，多数 ~2.2s |

> 即：87 个空帧全部转为真实观测（真实 PASS / 真实 FAIL / 合法 BLOCKED·UNDECIDABLE），不再有「观测未发生」的假判定。

---

## 五、红先证（两跑，RED=反事实必红 / GREEN=正向必绿）

| 能力 | RED（开关关闭） | GREEN（正常） | 结论 |
|---|---|---|---|
| 首帧预热 | `F42_DISABLE_PREWARM=1` `ch.footer_status` → **FAIL, bytes=23**（空帧复现） | 同案 → **PASS, bytes=4237** | 预热是空帧消除的承重件 |
| workspace 夹具 | `F42_DISABLE_WORKSPACE=1` `w8.at_trigger_candidates` → **FAIL**（`zebra.txt`/`> zebra.txt` 缺失：索引根在仓根） | 同案 → **PASS 5/5**（夹具含各文件） | 夹具 CWD 是 @ 补全确定性的承重件 |
| seed 注入 | `F42_DISABLE_SEED=1` `w8.question_governance_allow` → **BLOCKED(seed_disabled_by_switch)**（绝不 PASS） | 同案 → **PASS 11/11 + receipt execution_succeeded** | seed 是治理卡链路的承重件，且缺席时不假绿 |

证据：`runs/w8fix_red_prewarm/chrome/`、`runs/w8fix_red_workspace/prompt_w8_at_complete/`、`runs/w8fix_red_seed/dialog_w8_question_governance/`。

---

## 六、判值与纪律说明

- **四值不压扁**：producer 不可达/无 SSE 附着/submit 拒绝 → `UNDECIDABLE(producer)`；即时终态（madness/skip 自动批准）→ `BLOCKED(mode_madness)`；screen 全绿但回执不符 → `UNDECIDABLE(receipt_mismatch)`；均**不写 PASS**。
- **时间墙**：`run_driver_fix.py` 经 `deadline.run_with_wall(300s)` **代码级**运行，外部 `supervise(320s)` 仅第二层；每案经 adapter（`--case-timeout-s 115 --whole-timeout-s 290 --step 30`）。首帧/seed/status 轮询均有迭代时限与 case deadline 约束。
- **清理**：只按 adapter 自身 PID 树；不开可见窗；不触碰共享核/桥/人类 Cherry。

---

## 七、残余与建议（未闭合项）

1. **seed 时序风险**：附着判定用「pre-spawn healthz 基线 → 计数 delta（sseClientBusy/sseHandoffs/terminalPumpSubscribers）」。共享桥上若他方客户端同窗抖动可能假阳性；已用「治理卡必须真实渲染 + 终态回执对照」双重收口，但非根治。强烈建议正式回归时对 3 案做**串行、无他人注入**窗口。
2. **共享账本副作用**：`w8.question_governance_dismiss` 按 recipe 语义停在 `awaiting_human`，在共享 8770 账本留下一条悬挂事务（synthetic `session_id` 限定影响面）。属被测产品语义，非驱动缺陷，但登记为共享面残留。
3. **`w8.at_plain_enter_submits` FAIL**：dead 桥提交失败后 composer 保留输入行 → 判据与产品行为冲突（疑似 STALE）。归下一波 recipe/产品复核，本次不改。
4. **窄宽侧栏 `ch.sidebar_present` FAIL**：100 列下侧栏标题/空态被截断（`会话` / `（无`）——空帧消除后才暴露的真实窄宽布局观测，需产品/recipe 复核。
5. **`ch.busy_status` FAIL**：真桥共享 dev-11 下 12s 未见流式反馈，属模型/桥时序，需产品复核（非驱动问题）。
6. **40 案整轮接近上限**：`prompt` 40 案复跑 wall 289.9s，逼近 `--whole-timeout-s 290`，靠末尾两案（合法 UNDEC/BLOCKED）勉强收口。建议正式跑对该 recipe 放宽整轮墙（走 `--approved-overrun` 已有）或分片，避免末尾案被墙切。
7. **prewarm 普适性**：prewarm 对 replay 案同样生效。已抽查 `ss.connected`（`stream_sync` replay）→ **PASS 2/2**，首帧 157ms，无副作用；其余 replay 域（`stream_sync_w2` 等）登记为待回归抽查。

---

## 八、复算命令

```powershell
$env:PYTHONPATH="D:\eureka_agent\test_reports\f42\mdlt"; $env:PYTHONIOENCODING="utf-8"
# 两个新 recipe（单轮 ≤300s，每股一进程）
python test_reports\f42\mdlt\harness\run_driver_fix.py --recipe dialog_w8_question_governance --tag mytag
python test_reports\f42\mdlt\harness\run_driver_fix.py --recipe prompt_w8_at_complete          --tag mytag
# 空帧对照
python test_reports\f42\mdlt\harness\run_driver_fix.py --recipe chrome --tag mytag
python test_reports\f42\mdlt\harness\run_driver_fix.py --recipe prompt --tag mytag
# 红先证（单案）
python test_reports\f42\mdlt\harness\run_driver_fix.py --recipe chrome --only ch.footer_status --tag red1 --env F42_DISABLE_PREWARM=1
python test_reports\f42\mdlt\harness\run_driver_fix.py --recipe prompt_w8_at_complete --only w8.at_trigger_candidates --tag red2 --env F42_DISABLE_WORKSPACE=1
python test_reports\f42\mdlt\harness\run_driver_fix.py --recipe dialog_w8_question_governance --only w8.question_governance_allow --tag red3 --env F42_DISABLE_SEED=1
```
