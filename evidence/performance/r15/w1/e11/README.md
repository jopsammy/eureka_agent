# R15 W1-E11 证据：停止确认 mirror-busy 的有界 fresh 复核

> 结论：**已闭合（叶 A–F 范围内）**。未闭合 / 裁决项见 §8。
> 写面：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` **仅停止确认 /
> `probeKernelBusyForStop` / `stopPollBusy` 区段**；新增测试 `__tests__/EurekaAgentService.r15StopBoundedFresh.test.ts`；
> 变更档 `.trae/documents/20261118_模块0_停止有界fresh复核.md`（issue_id `模块0-20261118-14`）。
> 未触碰：`public/**`、`modules/**`、`.trae/specs/**`、current-note、mirror 消费区段（E2）、
> 1200/500/120 三个 TTL、缓存删除。
> 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40）→
> `test_reports/r15/_harness/run_vitest_r15.py` / `test_reports/r15/w1/e11/typecheck/run_tsgo_r15.py`。
> 时间墙：case ≤120s（本轮最大 5.31s）、whole 300s（`--approved-overrun --approval-ref
> R15-W1-E11-delegation-whole300`，委派契约「整轮 ≤300s」）、stall 30s、RSS ≤1536MB（重载例外，
> runner+adapter 同参）、avail ≥6144MB。

## 1. 假设 → 证据（file:line）→ 判定

| # | 假设 | 证据 | 判定 |
|---|---|---|---|
| H1 | fresh 请求下 mirror **busy** 直接 `return true`，不取 fresh | `EurekaAgentService.ts:4534`（`if (!fresh \|\| r) … return r`）、日志分支 `:4537` | **成立** |
| H2 | 只有 mirror **idle** 才落回 fresh 确认腿 | `:4534` → `:4551` `getKernelBusySessionIdsCoalesced({fresh})` | **成立** |
| H3 | 停止确认 `pollBusy` 一律走 `probeKernelBusyForStop`（唯一停止专用接缝） | `:6357-6365`（`stopPollBusy`）、`:4596`（改前 `probeKernelBusyForStop`） | **成立** |
| H4 | 确认节奏 50ms×40；`waitForChange` 可早于 interval 唤醒 | `:164-165`；`channels/ChildSessionCoordinator.ts:296-320`、`:374-395` | **成立** |
| H5 | 既有测试钉死「busy 首拍不取 fresh」 | `__tests__/EurekaAgentService.r15Negative.test.ts:164-167` | **成立** ⇒ 触发条件延后到第 2 拍 |
| H6 | live 上该分支确实零 fresh 且持续 ~1s | `test_reports/r15/w1/e5r/cases/c01/frames.jsonl:105-121`（`fast-fresh` ageMs 24→951，13 拍零 `?fresh=1`） | **成立**（E5R 第二证据源） |

作者意图：mirror 快路径（无 HTTP）是 F20 O11(i) push 化收益；1200ms / 120ms / 500ms 均为容量标定
（`:4222-4229`、`:199-206`、E3 变更档 §1.4）——不改。缺陷只在「busy 侧没有第二证据源」。

## 2. 改动清单（触发 / 上限 / 间隔 / 超时 / 结果语义）

### `EurekaAgentService.ts`

1. **常量**（紧随 `STOP_PRECHECK_DEDUP_MS`，env 可覆写，`off/0/false` ⇒ 0 ⇒ 关闭复核）：
   - `STOP_FRESH_RECHECK_AFTER_BUSY_POLLS=2`（第 1 拍零等待可读到刚 seed 的真值；第 2 拍起
     mirror 至少陈旧 1×50ms；同时保持 N1 单次直调语义不变）；
   - `STOP_FRESH_RECHECK_MAX=3`（2000ms 预算内最坏 3×RTT ≈ ≤10% 预算；防核真忙时无界轮询）；
   - `STOP_FRESH_RECHECK_MIN_INTERVAL_MS=50`（同确认拍间隔，防 `waitForChange` 唤醒簇连打）；
   - `STOP_FRESH_RECHECK_TIMEOUT_MS=500`（桥 RTT 10~50ms / 风暴 ~300ms ×1.6；3×500 < 2000）。
2. **`StopBusyProbeState` + `createStopBusyProbeState()`**：每 stop 一份预算（`busyPolls` /
   `freshUsed` / `lastFreshAt` / `inflightFresh`），跨确认拍复用 ⇒ 上限严格「每 stop」。
3. **`readKernelBusyFreshBounded(sid)`**：一次 `getKernelBusySessionIdsCoalesced({fresh:true})`，
   500ms 窗口；超时/失败 ⇒ `'unknown'`（底层请求不取消，落地后照常重播种 mirror）。
4. **`probeKernelBusyForStop(sid, state = createStopBusyProbeState())`**：
   - mirror **非 busy / 非权威** ⇒ `probeKernelBusyNearRealTime(sid,{fresh:true})`（E3 逐字语义，
     **不消耗** busy 预算）；
   - mirror **busy** ⇒ `busyPolls += 1`；满足「≥2 拍 ∧ 已用 < 3 ∧ 距上次 ≥50ms ∧ 无在途」时取
     一次 fresh 复核；否则直接 `true`（零新增请求）；
   - 结果语义：fresh **idle ⇒ false**（可结算）；fresh **busy ⇒ true**；fresh **不可达 ⇒ true**
     （保持 mirror busy 原语义，**绝不伪造 idle**）。日志分支 `bounded-fresh`（`F20-MIRROR-DIAG
     probe` + `f02R9b`）。
5. **`stopPollBusy` 接线**：每次停止创建一份 `stopBusyState` 并在短路路径与 unknown 回收腿
   共用（F02 插桩包装同步）。

### 新增测试 `EurekaAgentService.r15StopBoundedFresh.test.ts`（6 例）

| 例 | 钉住 |
|---|---|
| B1 | mirror busy ⇒ 第 1 拍零 fresh，第 2 拍恰 1 次 `?fresh=1` |
| B2 | fresh 明确 idle ⇒ `false`（并重播种 mirror） |
| B3 | fresh 持续 busy ⇒ `true`；40 拍内 fresh 次数 = 3（间隔 + 硬上限） |
| B4 | fresh 拒绝 ⇒ `true`（不伪造 idle） |
| B5 | mirror idle 仍走 E3 fresh 确认（1 次），busy 预算计数 0/0（不变性） |
| B6 | 同 scope 并发 ⇒ 在途峰值 = 1，第 3 拍不重复发请求 |

## 3. 红先证（两跑制）

| 轮 | 用例 | 结果 | 断言原文 | 证据 |
|---|---|---|---|---|
| **RED-A**（改前实现） | B1/B2/B3/B4/B6 | `6 tests \| 5 failed \| 1 passed`（B5 是 E3 已有不变性，改前即绿） | B1 `expected +0 to be 1`；B2 `expected true to be false`；B3 `expected +0 to be 3`；B4 `expected +0 to be 1`；B6 `expected +0 to be 1` | `f40/redA/r15_e11_redA/`（`stdout.log`、`result.json`）；摘要 `red/redA_summary.json` |
| **RED-B**（消融：`STOP_FRESH_RECHECK_MAX` 默认 3 → 9999） | B3 | `1 failed \| 5 skipped` | `expected 39 to be less than or equal to 3` | `f40/redB/r15_e11_redB_ablation/`；摘要 `red/redB_summary.json`（含还原后 sha256） |
| **GREEN**（还原后实现） | B1–B6 | `1 file \| 6 passed` | — | `f40/green/r15_e11_green/`；摘要 `green/green_summary.json` |
| **GREEN-recheck**（RED-B 还原后复跑） | B1–B6 | `6 passed` | — | `f40/green_recheck/r15_e11_green_recheck/`（产品文件 sha256 与 GREEN 轮一致） |

红归因锚（三件套，RED-A）：

- **缺陷栈**：断言失败行（本测试文件）`:182`（B1）/ `:251`（B3）/ `:283`（B4）/ `:355`（B6），
  B2 为 `.resolves.toBe(false)`；被测路径为产品代码 `EurekaAgentService.ts:4534`（fast-fresh 直接
  return）——失败由产品行为产生，非测试代码抛错。
- **日志行**：RED-A `stdout.log` 中 B1/B3/B4/B6 均在 `freshCalls` 断言处失败（`+0`），说明
  **没有一条 `?fresh=1` 请求发生**；B5 的 `[R15-E11-SELFCHECK]` 打印出
  `urls=["…/api/session/status","…/api/session/status?fresh=1"]` ⇒ 同一器械在 idle 腿能观测到
  fresh 请求（排除「mock 不生效」）。
- **状态快照**：RED-A 各例 `state={}`（旧签名忽略 scope 参数）；GREEN 各例
  `state={busyPolls:2,freshUsed:1,…}` / B3 `{busyPolls:40,freshUsed:3}` ⇒ 预算状态确实被驱动。
- **归因论证**：红只出现在「mirror busy 且要求 fresh 证据」的断言上；同一文件在改前对
  「mirror idle 的 fresh 确认」（B5）通过 ⇒ 红来自 `:4534` 的 busy 短路，而非测试/mock 自身缺陷。
  独立视角复核（换视角自审）：mock 只回 `/api/session/status*`（其它 URL 直接抛错），故任何
  非预期请求都会以异常暴露；B6 另证在途峰值 = 1，排除「请求发出但没被计数」。

## 4. 器械自检（观测动作发生性）

| 案 | 计数 | 在途峰值 | scope 计数 |
|---|---|---|---|
| B1 | total 2 / fresh 1；末 URL `?fresh=1` | 1 | `busyPolls=2, freshUsed=1` |
| B2 | fresh 1；URL 序列 `status` → `status?fresh=1`；mirrorAfter `[]` | 未打印（串行 await） | `busyPolls=2, freshUsed=1` |
| B3 | 40 拍 → total 4 / fresh 3 | 1 | `busyPolls=40, freshUsed=3` |
| B4 | fresh 1（第 2 次请求注入 reject） | 未打印（串行 await） | `busyPolls=2, freshUsed=1` |
| B5 | fresh 1（E3 idle 腿） | 未打印（串行 await） | `busyPolls=0, freshUsed=0` |
| B6 | fresh 1（并发第 3 拍照样不发） | **1** | `busyPolls=3, freshUsed=1` |

- **typecheck 器械自检**：`tsgo -p tsconfig.__e11_nonexistent__.json` ⇒ `error TS5058` + rc=2
  （`f40/typecheck_selfcheck/`）⇒ 清跑（rc=0、空输出）是真「0 error」，不是器械假绿。
- 注：`portSpectrum` WARN（bridge sidecar 缺席 → 回退 8770）是单测预期噪声，与本次判定无关。

## 5. 回归（7 套 + typecheck，全绿；F40 唯一入口）

| 套件 | 数字 | 证据子目录 |
|---|---|---|
| `EurekaAgentService.w2BusyPush.test.ts` | **8/8** | `f40/regress/r15_e11_regress_w2busy/` |
| `EurekaAgentService.r15MirrorTerminal.test.ts` | **10/10** | `f40/regress/r15_e11_regress_mirrorterm/` |
| `EurekaAgentService.r15StopFresh.test.ts` | **7/7** | `f40/regress/r15_e11_regress_stopfresh/` |
| `EurekaAgentService.r15NativeTerminal.test.ts` | **4/4** | `f40/regress/r15_e11_regress_nativeterm/` |
| `EurekaAgentService.r15Negative.test.ts` | **6/6** | `f40/regress/r15_e11_regress_negative/` |
| 附加 `EurekaAgentService.c13ShortCircuit.test.ts` | 13/13 | `f40/regress_extra/r15_e11_regress_extra_c13/` |
| 附加 `EurekaAgentService.wp4MirrorWake.test.ts` | 4/4 | `f40/regress_extra/r15_e11_regress_extra_wp4/` |
| typecheck（node） | **0 error**（rc=0） | `f40/typecheck/r15_e11_typecheck/` |

`cleanup.json` 记录：所有 case orphans = `[]`；无 dev/核/桥/端口触碰；产品文件 sha256
`f9a1e3f8…cb7dec`（消融后已字节级还原）。

## 6. 四值判据

- **PASS**（前置 = 无实例依赖；器械自检成立；逐环判据满足）；**RED-A / RED-B 判为「FAIL-as-expected
  （红先证）」**，不是产品失败；typecheck_selfcheck 判 `FAIL` 是**器械红先证**（预期 oracle 可红）。
- 未出现 `BLOCKED` / `UNDECIDABLE`。

## 7. 边界

- `public/**`、`modules/**`、`.trae/specs/**`、current-note：未写；
- mirror 消费区段（E2）、mirror 快路径（`probeKernelBusyNearRealTime`）、缓存与 TTL：未改；
- 未起 dev / live、未重启共享核或桥、未 kill 任何进程（本叶只跑 vitest/tsgo 子进程树，按 PID 清理）；
- 单命令最长 5.31s（≤30s）；单测试 ≤120s；整轮 ≤300s；RSS 峰值 1321.75MB（typecheck，<1536 例外）、
  avail 最低 8595.2MB（>6144）。

## 8. 未闭合 / 裁决（呈中层）

1. **R-1（观察，未改）**：`probeKernelBusyNearRealTime` 的 `fresh ∧ busy` 直接返回（`:4534`）仍存在——
   该函数是非停止路径共用面（`getSessionRunningState:4628`），按 D 项不得改；本叶只在停止专用
   包装上补有界复核。若门控/列表也需要「busy 的新鲜度」，需另立 WP。
2. **R-2（口径选择）**：fresh 不可达时返回 `true`（= mirror busy 原语义）而非 `'unknown'`。
   理由：既有契约在 busy 腿返回 `true`（协调器对 `true`/`'unknown'` 都继续轮询），改成 `'unknown'`
   会改变既有口径且无收益。若中层要求「不可达必须显式 unknown」，属契约取舍，请裁决。
3. **R-3（常量标定）**：AFTER=2 / MAX=3 / 50ms / 500ms 均按现有预算与 RTT 标定（注释含算式）；
   如后续把 `STOP_CONFIRM_INTERVAL_MS`/`ATTEMPTS` 调小，需按新预算重算 MAX（代码注释已写明依赖）。
4. **R-4（live 未复跑）**：本叶禁 live/dev；E5R 已给第二证据源（13 拍零 fresh），修复后的 live
   收敛（应在第 2 拍 ≈50~100ms 结算）留给后续 MDLT/人类活测复核。
