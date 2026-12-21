# L1-e-1 语义 triage 台账（f27ClusterActions 6 失败）

> **角色**：C 类 L1-e-1 语义 triage 叶｜**日期**：2026-11-07
> **写面**：`test_reports/f24gb/channelA/static/l1e1/**` + 本文件；测试漂移情形下最小修 `EurekaAgentService.f27ClusterActions.test.ts`。
> **唯一入口**：全部正式执行经 `test_reports/_harness/test_entry_adapter.py`（F40）；未直跑 vitest 作为证据。
> **未写** `test_reports/f24/**`、`current-note`、`public/`、规则文件；未改产品语义。
> **规划三问结论**：Q1=否｜Q2=否｜Q3=否｜定档=L0（单闭合 triage；先查后修测试）。

---

## 0. 结论

| 值 | 计数 | 案 |
|---|---:|---|
| D-T5 测试漂移 | 6 | P1-4 busy / R8-E2 / R8-E2b③ / R8-E2b⑤ / R8-E2b⑦ / R8-E2b⑧ |
| 产品缺陷 | 0 | — |
| 仍不可判定 | 0 | — |

- **根因**：6 例的 `/api/session/status` mock 均未把 **target 核 id** 放入 busy 数组；受理快照（`preBusyKernelIds`）因此把 target 判为**空闲**。按 f39 A1 条件化（target 仅在自身有运行 run 时进入 affected），产品正确地**不把 target 放入 affected**；测试仍按旧「A1 无条件含 target」断言，故失败。
- **处置**：D-T5 → **最小修测试**：在 6 例的 `/api/session/status` mock 中把 target 核 id 标为 busy（修 fixture 使「target 运行」前提成立），**不放宽/删除任何断言与红先证**。未改产品实现。

---

## 1. 判定依据（spec + 实现机制）

- `.trae/specs/f39-unified-termination/spec.md §2.0.2 #3`：`affectedRuns[]` = 实际影响的运行 run；`affected[]` 仅为其 session 投影；**target 仅在自身有运行 run 时才在 affected[]（A1 条件化）**。
- 同文 `§2.1 affected[]`：target 有 run 时首位；**排除项含「target 空闲时 target 本身」**。
- 同文 `§2.1 A-AFFECTED`：A2（无论状态一律排除 target）已删除；A1 = **target 自身有运行 run 时**含 target。
- 实现：`EurekaAgentService.ts` `buildTerminationAffect`（约 L5968-6065）以 `targetRunning` 决定是否 `addRun(target)`；`terminateClusterNode`（约 L6443-6454）的 `targetBusy` = `activity.runningSessionIds` 含 target ∨ `abortK` 含 target 核 id ∨ `preBusyKernelIds` 含 target 核 id。
- `computeSubtreeActivity`（约 L5860-5908）：registry 默认 `idle→requested`；`requested` **只在 busy 未知（null）或出生宽限内**计为活动。6 例的 `/status` 返回**合法数组**（busy 已知）且不含 target ⇒ `requested` 不计活动 ⇒ `targetRunning=false`。
- 对照（非本次失败）：`F3-β` 等用例 `/status` 形状非法 ⇒ `preBusy=null` ⇒ `requested` 计活动 ⇒ target 进入 affected 并通过。二者差异与上述机制一致。

---

## 2. 逐案（详见 `test_reports/f24gb/channelA/static/l1e1/cases.json`）

| # | case | 原期望 | 实际收到 | target 受理态证据 | 判定 |
|---|---|---|---|---|---|
| 1 | P1-4 affected：subtree 仅 busy 后代计入 | `[p1ord_a, p1ord_b]` | `[p1ord_b]` | `/status = [kern_p1ord_b]`；无 `kern_p1ord_a` ⇒ idle | D-T5 |
| 2 | R8-E2 pre-stop busy 后代 | `[r8e2_a, r8e2_b, r8e2_c]` | `[r8e2_b, r8e2_c]` | `/status = [b,c]`（stop 前）；无 `kern_r8e2_a` ⇒ idle | D-T5 |
| 3 | R8-E2b③ 映射丢失 / kernel-only 腿 | `[r8e2b3_a, b, c]` | `[b, c]` | `/status = [b,c,kernelOnly]`；无 `kern_r8e2b3_a` ⇒ idle | D-T5 |
| 4 | R8-E2b⑤ 中途失败 | `[r8e2b5_a, c]` | `[c]` | `/status = [b,c]`；无 `kern_r8e2b5_a` ⇒ idle | D-T5 |
| 5 | R8-E2b⑦ 子代映射失效兜底 | `[r8e2b7_a, b, c]` | `[b, c]` | `/status = [b,c]`（stop 前）；无 `kern_r8e2b7_a` ⇒ idle | D-T5 |
| 6 | R8-E2b⑧ 同核多 cherry 去重 | `affected[0] === r8e2b8_a` | `affected[0] === r8e2b8_y` | `/status = [sharedKernel]`；无 `kern_r8e2b8_a` ⇒ idle | D-T5 |

每案的真正判据（busy 后代过滤 / pre-stop 快照 / kernel-only 腿 / 失败子排除 / 冻结 id 兜底 / 同核去重）在实际结果中**均已满足**；仅 target-first 的过期期望失败。

---

## 3. 最小修（测试漂移）

**范围**：`cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.f27ClusterActions.test.ts`，仅 6 处 `/api/session/status` mock 的 `data` 数组追加 `f.kernel[f.a]`：

| test | 修改 |
|---|---|
| P1-4 busy | `[f.kernel[f.b]]` → `[f.kernel[f.a], f.kernel[f.b]]` |
| R8-E2 | pre-stop `[b,c]` → `[a,b,c]` |
| R8-E2b③ | pre-stop `[b,c,kernelOnly]` → `[a,b,c,kernelOnly]` |
| R8-E2b⑤ | `[b,c]` → `[a,b,c]` |
| R8-E2b⑦ | pre-stop `[b,c]` → `[a,b,c]` |
| R8-E2b⑧ | `[sharedKernel]` → `[f.kernel[f.a], sharedKernel]` |

- **未放宽覆盖**：断言、期望、红先证（反事实 `toThrow`）全部保留；改的是 fixture 的「target 是否运行」前提。
- **A1 条件化的排除分支仍有覆盖**：纯函数用例 `EurekaAgentService.f39W2Pure.test.ts:342-357`（`targetRunning:false` ⇒ `affected=['session_child']`，不含 target）继续锁定「target 空闲不进 affected」。
- **退出码诚实**：本叶 runner `l1e1/run_f27_cluster_actions.py` 显式 `sys.exit(vitest rc)`，避免 f13 的历史 D-T2-1（恒 exit 0 → 假 PASS）。

---

## 4. 执行证据（F40）

| 阶段 | case id | adapter 状态 | inner exit | vitest 计数 | 证据 |
|---|---|---|---:|---|---|
| 修前复现 | `L1-e-1-prefix` | **FAIL** | 1 | 6 failed \| 37 passed (43) | `test_reports/f24gb/channelA/static/l1e1/evidence/L1-e-1-prefix/result.json`；原文 `l1e1/prefix_run.txt` |
| 修后 | `L1-e-1-postfix` | **PASS** | 0 | 43 passed (43) | `.../evidence/L1-e-1-postfix/result.json`；原文 `l1e1/postfix_run.txt` |
| 修后 verbose（器械自检） | `L1-e-1-postfix-verbose` | **PASS** | 0 | 43 passed (43)；6 个目标用例逐条 ✓ 可见 | `.../evidence/L1-e-1-postfix-verbose/result.json`；原文 `l1e1/postfix_verbose_run.txt` |

- 墙：case 120s / whole 120s / step 30s / stall 0；实际 wall_actual ≈ 5.2s；无超墙、无 orphan。
- 器械自检：verbose 日志可见 6 个目标测试均被收集并执行通过（观测动作发生）；adapter PASS 由 inner exit=0 支撑，非 f13 假绿。

---

## 5. 残余 / 未决

- 无产品缺陷、无未决项。
- 本台账**不宣称** A1 / GB1 / C-GB-1 全局闭合；仅闭合 L1-e-1 的 6 测试语义归因。
