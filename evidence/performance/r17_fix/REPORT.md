# R17-FIX REPORT — 只修好，不跑 R17 采样

> 执行线程：**R17-FIX 新中层（独立，不是旧 R17 lead）**。人类裁决（2026-11-20）：只修好，不跑 R17 采样；修完由另一个新中层重跑 R17。
> 结论：**FIX_READY**。不宣称 R17 重跑，不宣称 `D_total < 300ms`。
> 纪律：G0（middle-layer）→ popper-sword（六步，先布探针后判定）→ popper-sword-coding（Action Flow / 红归因锚 / 先红后绿）；所有正式测试执行经 `test_reports/_harness/test_entry_adapter.py`（F40）。

---

## 1. 修了哪些 file:line

| # | File:line | 改动 | 回滚点 |
|---|---|---|---|
| R-PANEL-1 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:9674` | `mapKernelSessionRecord`：行键 `r.id ?? r.session_id`；`timeCreated` 兜底 `created_at_ms`；parent 兜底 `metadata.parent_session_id` | 还原该函数区段 |
| R-PANEL-2 | 同文件 `:9708` | `parseKernelSessionListPayload`：新增 `{sessions:[...], next_cursor}` 信封（legacy 终页），保留 `Array` / `{data}` | 删除 `record.sessions` 分支 |
| R-PANEL-3 | 同文件 `:9748` | `listKernelSessionsLegacy`：复用同一形状解析；非法形状仍 `throw 'kernel session list payload shape invalid'` | 还原 rows 取值区段 |
| R-ROOT-NOOP-1 | 同文件 `:7849-7888` | no-op 前一次 `getKernelBusySessionIdsCoalesced({fresh:true})` 复核；root/已登记后代/kernel-only 任一 busy → 重算 activity 并继续；否则保持 `R-ALL-SILENT-NOOP` | 删除复核块 |
| R-ROOT-NOOP-2 | 同文件 `:7926-7933` | root record 发射条件追加 `affect.targetRunId !== null`（root 自身活跃由 targetRunId 承载） | 还原为仅 affectedRuns/kernelOnly 判空 |
| HB-1-1 | `test_reports/r17/paired/w16/batch_driver_w16.py:151-153` | 默认 `--per-case-s 112` / `--whole-s 285.0` / `--stall-s 30.0` | 恢复旧默认 = 重新引入事故面（不建议） |
| HB-1-2 | 同文件 `:158-172` | 启动前拒绝：`whole_s>300` / `per_case_s+8>120` / `stall_s>30` → exit 2，不 spawn | 删除闸门块 |
| HB-1-3 | 同文件 `:198` / `:176` | adapter `--stall-s 30`；`R17_TD_WALL_S=110` | 还原参数 |
| TEST | `.../__tests__/EurekaAgentService.r17Fix.test.ts`（新增） | 11 tests：R-PANEL legacy 新形 / 旧形回归 / 非法 fail-closed；R-ROOT-NOOP stale / normal / root-only / truly-silent | 删除文件 |
| TOOL | `test_reports/r17_fix/hb1_guard_check.py`（新增） | HB-1 默认值 + 消融红对照 + 三档拒绝 | 删除文件 |

未写：`public/**`、核、桥、`current-note.md`、`test_reports/r17` 既有证据（旧数据保持 invalid）。未跑 dev / R17 采样。

---

## 2. 测试结果（经 F40 adapter）

| 阶段 | 命令要点 | 状态 | 证据 |
|---|---|---|---|
| RED（首跑，未修） | `pnpm vitest run --project main ...EurekaAgentService.r17Fix.test.ts` | **FAIL**：6 failed / 5 passed。R-PANEL = `kernel session list payload shape invalid`；R-ROOT-NOOP = `expected null not to be null` | `test_reports/r17_fix/red_first2/**`（stdout.log） |
| GREEN（修复后） | 同上 | **PASS** 11/11 | `test_reports/r17_fix/green/**` |
| 相邻回归 | 7 files：kernelMirrorR17 / kernelMirror / delegationBackfill / rootTerminal / f39W2Pure / m13AbortTerminal / f27ClusterActions | **PASS** 118/118 | `test_reports/r17_fix/regression/**` |
| 合并 GREEN（最终） | 8 files（新测试 + 7 回归） | **PASS 129/129**（8 files） | `test_reports/r17_fix/green_final/**` |
| typecheck:node | `pnpm typecheck:node`（tsgo） | **PASS** rc=0 | `test_reports/r17_fix/typecheck_final/**` |
| HB-1 guard | 默认值断言 + 消融对照 + 拒绝三档 | **PASS**（ok=true） | `test_reports/r17_fix/hb1_adapter/**` + `hb1_guard_check/result.json` |

### 2.1 红先证（判据有区分力）

- R-PANEL：未修代码对真实 legacy 形状抛 `kernel session list payload shape invalid`；修复后 12 行全部识别（`session_id` → `kernelSessionId`；`created_at_ms` → `timeCreated`；`parentID`/`metadata.parent_session_id` → `parentKernelSessionId`）。
- R-ROOT-NOOP：未修代码在 (a) 过期空快照 `preBusy=∅`、(b) 正常快照 `preBusy={root}`、(c) root 忙碌无运行后代 三案均返回 `null`；修复后均产 root record。真正静默（fresh busy 仍为空）保持 `null`（不伪造）。
- 器械自检：R-ROOT-NOOP 用例断言 `fresh=1` busy 读确实发生（观测动作发生）；R-PANEL 用例断言 `reconcile` 真实登记 12 次。

### 2.2 HB-1 处理（时间墙）

- 合规默认：整轮 **285s**（≤300）/ 单案外层 **112+8=120s**（≤120）/ stall **30s**（≤30）。
- **>300s 必须拒绝**：`--whole-s 301` → exit 2 `whole_s>300 rejected`；`--per-case-s 118` → exit 2；`--stall-s 31` → exit 2；均在 spawn 前拒绝。
- **消融红对照**（popper-sword-coding 手法 7，空 schedule 零 spawn）：去掉闸门的控制副本接受 `--whole-s 301`（rc=0）⇒ 闸门是承重的；修复版拒绝（rc=2）。
- **W16 旧数据保持 invalid，不重跑**；本线程未运行任何 live 采样。

---

## 3. 时间墙 / 资源 / 清理（本次执行）

| 项 | 实测 |
|---|---|
| adapter case / whole | case 120s / whole 300s（`--approved-overrun --approval-ref R17-FIX-human-approved-20261120`） |
| 实际 wall | 新测试 ~3.1s；回归 ~4.1s；typecheck ~2.1s；HB-1 guard ~0.5s；全部自然结束，无 TIMEOUT/STALL |
| RSS | 主 vitest 子进程树峰值 ≈ **1.30GB**；typecheck ≈ **1.24GB** → `--rss-limit-mb 2048 --approval-ref R17-FIX-human-approved-20261120`（**范围说明**：该 2048 用于本 R17-FIX 的主进程 vitest / node typecheck；非 renderer-browser 预授权，已按人类本轮任务授权记录） |
| avail | ≥ 11.6GB（floor 6144MB） |
| 清理 | adapter finally 按自起 PID 树；各 `orphans.json` 无残留；无按名/端口模糊杀 |
| 无窗 | adapter `--no-window` 默认（`CREATE_NO_WINDOW`） |

---

## 4. 残余（不得写成 PASS）

1. **R-PANEL 因果充分性仍 UNDECIDABLE**：本次修复已消除**已证实的解析器缺陷**；但 GATE 记录的 006 同窗 DOM=10 共存事实意味着它不一定是唯一充分原因。需重跑中层用 live 采样复核 gate 命中率（本线程不跑）。
2. **R-ROOT-NOOP 未 live 验证**：单测覆盖过期快照/正常/真静默；live 频次与 `t_ui_root` 稳定性交重跑中层。
3. **HB-1 P0 分类待人类裁决**（A 批墙=P0 / B 文档语义）；本线程只做合规化，不改历史结论；W16 旧数据仍 invalid。
4. **R-N21 / R-LT300 未触碰**：n≥21、C0/C2 paired、`<300ms` 均未由本线程宣称。
5. **`g2 = N/A`**：`current-note.md` 归主线程，本线程不写。

---

## 5. 写面核对

- 产品：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（主进程必要文件，人类本轮授权）。
- 测试：`.../__tests__/EurekaAgentService.r17Fix.test.ts`（新增）。
- 器械：`test_reports/r17/paired/w16/batch_driver_w16.py`（HB-1 合规化）+ `test_reports/r17_fix/hb1_guard_check.py`（新增）。
- 证据/文档：`test_reports/r17_fix/**` + `.trae/documents/20261119_模块0_R17_FIX实施记录.md`。
- **未写**：`public/**`、核、桥、`current-note.md`、`.trae/specs/r17-dtotal-under-300/**`（本线程只读）、`test_reports/r17` 既有证据。
