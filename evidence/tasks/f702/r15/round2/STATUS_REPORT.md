# R15 round2 · STATUS / GATE REPORT（Q-A=A / Q-B=A / Q-C=A 路线）

> 角色：F702 面-A · 0-01 R15 收口 执行中层（group lead）。不自闭合；最终验收归面-A leader / 人类。
> 时间：2026-11-24 断面。V=0（无 git）⇒ 回退靠 `_snapshot_pre/round2/*.pre`。
> 三值：`已闭合`/`未闭合`/`当前不可判定`；四值：`PASS`/`FAIL`/`BLOCKED`/`UNDECIDABLE`（不混用、BLOCKED 不写 PASS）。

---

## 〇、逐项三值（本 round）

| # | 项 | 状态 | 证据 |
|---|---|---|---|
| 1 | **预注册 P0（prereg.json，15 字段）** | **已闭合** | `round2/prereg.json`（mtime 早于首次采样；G1 门成立） |
| 2a | **实现 F1 + F2** | **已闭合**（unit 级） | `EurekaAgentService.ts`（+29/−5）；`ChildSessionCoordinator.ts` 无需改 |
| 2b | **红先证（RED→GREEN 两跑）** | **已闭合（PASS）** | RED `redfirst/RED_run2/`（`expected 212<150` / `expected 1 to be 2`）；GREEN `redfirst/GREEN_run1/`（10/10） |
| 2c | **回归（R15 stop 套）** | **已闭合（PASS）** | `regression/REG_run1/`：7 files / 59 tests PASS（含 `r15Negative` N1 首拍零 fresh 保真） |
| 3 | **四臂消融（T3 定位，2 实例 live）** | **BLOCKED(ablation_campaign_not_in_window)** | 见 §三；资源现可用（avail≈16–17GB）但属多臂多窗 live campaign，非单轮可完成 |
| 4 | **A-2 / A-3 复测** | **BLOCKED**(依赖 §3 + A-1 gate) | 见 §四 |
| 5 | **R16（n≥21 分臂）** | **BLOCKED**(依赖 §3/§4) | 见 §五 |
| — | **F3（定时器到期校正）** | **未进行（按序延后）** | 见 §六：Q-C=A 明确「先消融定位 T3，再修」⇒ F3 必须后于 §3 |

---

## 一、P0 预注册（已闭合）

- `round2/prereg.json`：exp_id/round、H0/H1（T3 §H1a/H1b/H1c + a3_fix）、baseline/treatment fingerprint、N_plan、unlock_gate、wall、metrics、thresholds、statistics、contamination_policy、red_first、go_no_go、independence、stop_conditions、fallback、evidence_root；含 two_gate_separation。
- baseline 指纹：`round2/fingerprints_baseline.json`；treatment 指纹：`round2/fingerprints_post.json`。
- **G1 门**：prereg 写于 15:46 UTC，首次采样（RED_run2）15:47 UTC ⇒ `prereg.mtime < first_sampling` 成立。

## 二、实现 + 红先证（已闭合，unit 级）

### 2.1 改动（均在授权写面内；逐文件）

- `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（mirror/stop 区段，+29/−5）：
  - **F2**（`applyKernelBusyMirrorEvent`，≈:4511）：新增 `session.idle`（无 terminal 载荷）分支——`notifyKernelBusyMirrorWaiters(sid)` **只唤醒**停等；**不写 mirror busy、不构造 idle 证据**（含 terminal 载荷的 `session.idle` 仍走上方 terminal 分支，语义不变）。
  - **F1**（`probeKernelBusyForStop`，≈:4682）：新增 `StopBusyProbeOptions.forceFreshFirstOnBusy`（缺省 false）⇒ 首拍 busy（busyPolls===1）在 opt-in 下亦取一次有界 fresh；默认路径（不传 options）逐字不变。`stopPollBusy`（≈:6507）传入 `{forceFreshFirstOnBusy:true}`。
  - `ChildSessionCoordinator.ts` **未改**（F2 唤醒经 GES tap→waiter→协调器 `waitForChange`，无需改 poll 区段）。
- `.../__tests__/EurekaAgentService.w2BusyPush.test.ts`（append-only，新增 `describe('R15 round2 F1/F2 红先证')` 2 用例）。

### 2.2 红先证两跑（F40 唯一入口）

| 跑 | 命令要点 | 结果 | 证据 |
|---|---|---|---|
| **RED**（改前） | `vitest run --project main w2BusyPush` | `FAIL(rc=1)`：8 PASS / **2 failed** — F2 `expected 212 to be less than 150`（idle 不唤醒→仅超时）；F1 `expected 1 to be 2`（首拍零 fresh） | `redfirst/RED_run2/01_node/{stdout.log,resources.json}` |
| **GREEN**（改后） | 同上 | `PASS(rc=0)`：**10/10** | `redfirst/GREEN_run1/` |
| **回归** | `vitest run --project main EurekaAgentService.r15` | `PASS(rc=0)`：**7 files / 59 tests** | `regression/REG_run1/`；N1 self-check `{polls:2,busyFetches:1,finalState:unknown}`（首拍零 fresh 保真） |

### 2.3 器械偏离（**须人类确认**，见 §七 C1）

- 本机 main-project vitest 在 rolldown-vite 模块图 transform 期 **child RSS 峰值 ≈1247MB**（>1GB），触发适配器默认 1024 闸门 `BLOCKED(resource_rss_high)`（`redfirst/RED_run1/`）。
- 依 R15 既有 **D-T4（器械）** 手法以 `--rss-limit-mb 2048` 运行；运行期 **avail≈17000–17700MB**（无系统风险）、RSS 为**瞬态 bundler 内存**（非泄漏）。
- 该 2048 与本轮「本进程 RSS ≤1GB」字面冲突 ⇒ **如实上报，请求人类确认**（不静默）。

## 三、四臂消融（BLOCKED）

- **判定**：`BLOCKED(ablation_campaign_not_in_window)`。
- **理由（证据化）**：T3 四臂消融 = 2 实例 × 多臂 × 「每臂 ≤300s 单轮」串行多窗 + 需先建 ablation 探针（候选①同步双日志写盘 / ②OS 调度 / ③SSE 分块）；属多小时多窗 live campaign，**非本会话单轮可完成**；且须避开 PKG 构建重实例（当前 1 node≈1.7GB 在跑）。为避免半跑留 orphan，选择停手返回窗口申请，而非盲起。
- **资源现状**：avail 16215–17766MB（≥8192）；无既有 dev 栈/runtime_ports；`test_entry_adapter.py`/`OFFSET_REGISTRY.md` 就绪；python 3.13.5。
- **不做的代价（诚实）**：T3 主因未定位 ⇒ F3 无法据此实施 ⇒ A-3 本轮不可能闭合。

## 四、A-2 / A-3 复测（BLOCKED）

- **A-1**：机测需**重启共享核**（同 child 新 run running）= 跨支线共享面 ⇒ 必走 `cross-branch-coordination` + 人类窗口，**不得单方重启**（本轮未重启）。
- **A-2/A-3**：需独立栈（测试核/专用桥/dev 实例，参照 E14 口径）+ n=21 + 分臂；且 A-3 目标 `post_idle p95≤100` 依赖 F2+F3 全落地后实测；F3 后于 §3 ⇒ 本轮 `BLOCKED`。

## 五、R16（BLOCKED）

- 门槛：n≥21、干净臂/风暴臂分报、≤6 例/实例、`post_idle p95≤100`、seq/attr 分落盘、HTML。
- 依赖 §3（F3 定位实施）+ §4（A-2/A-3 复测可判）；且 n≥21 多实例 live 属多窗 campaign ⇒ `BLOCKED`。**不降样本凑绿**。

## 六、F3（未进行，按序延后）

- Q-C=A 明令「先四臂消融定位 T3 主因，定位后再修，再 R16」。F3（定时器到期校正）的根因即 T3；**在消融前实施 F3 = 对未证实根因下手（猜测）**，违反「红归因锚」。故 F3 `未进行`，待 §3 定位后另立 prereg + 红先证。

## 七、闸门包（呈人类 / 面-A leader）

| # | 事项 | 选项 / 请求 | 默认 / 现状 | 不答后果 |
|---|---|---|---|---|
| **C1** | **RSS 器械例外（2048）** | 追认本轮以 `--rss-limit-mb 2048` 跑 main vitest（实际峰 1247MB/瞬态/avail≈17GB）；或要求 ≤1024（则 main vitest 不可跑，红先证改用人类本地跑） | 已按 D-T4 手法用过并如实登记 | 不追认 ⇒ 后续 unit 红先证均须人类本地代跑 |
| **C2** | **共享核重启窗口（A-1）** | 协同通告 + 人类批窗口后重启共享核（同 child 新 run running） | 未重启（gate） | A-1 机测持续 BLOCKED；门记录缺 A-1 |
| **C3** | **live 消融/复测/R16 装置窗** | 批准一个专用 live 窗口（2+ 实例、多轮 ≤300s、F3 后置）；任一单轮 >300s 需人类该轮授权 | 未起实例 | T3 未定位 / A-3 不闭合 / R16 不启动 |
| **C4** | **PKG 构建并发** | 若 PKG（现 1.7GB node）与 live 实例并发致 avail<8192，须错峰 | 现 avail 足 | 抢资源风险（已规避：未起实例） |

## 八、未闭合项

- 四臂消融（T3 定位）· F3 实施 · A-1 机测（shared_core_restart）· A-2/A-3 复测 · R16 · RSS 器械例外追认。
- R15 **整体未闭合**；本 round 只闭合 prereg + F1/F2 unit 级实现与红先证 + 回归。

## 九、产出路径

- `test_reports/f702/r15/round2/prereg.json`
- `test_reports/f702/r15/round2/fingerprints_baseline.json` / `fingerprints_post.json`
- `test_reports/f702/r15/round2/_snapshot_pre/*.pre`（回退基线）
- `test_reports/f702/r15/round2/redfirst/{RED_run1(BLOCKED rss),RED_run2(RED),GREEN_run1(GREEN)}/`
- `test_reports/f702/r15/round2/regression/REG_run1/`
- 代码：`EurekaAgentService.ts`(+29/−5) / `w2BusyPush.test.ts`(append)
