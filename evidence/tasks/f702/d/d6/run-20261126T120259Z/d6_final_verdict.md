# F702 面-D · D6 最终 verdict（正式两跑 · run-20261126T120259Z）

> 叶：D6 续接（同任务）。人类确认面-B 资源已释放（avail≈17GB），本轮复跑正式两跑。
> **最终四值 = `PASS`**（GREEN 19/19；RED 4/4；适配器 case_verdict=PASS，无 verdict_conflict）。
> verdict 仍 **`待独立复核`**（GN-004 / 面-D leader）——不自称面级闭合。

## 一、最终四值

| 模式 | 状态 | 关键 |
|---|---|---|
| GREEN | **PASS** | unit 16 + wiring 3 = **19/19 passed**，0 failed；`D6.1–D6.5` 全 PASS |
| RED | **PASS** | 4 反事实全过（`error_type=AssertionError`，`all_ok=true`） |
| 适配器 | **PASS** | 两 case `case_verdict=PASS`、`verdict_conflict=false` |

## 二、D6.1–D6.5 逐条（本轮正式）

| 判据 | 结论 | 证据 |
|---|---|---|
| D6.1 canonical terminal → terminal（**非 settling**） | **PASS** | `p2c/probe_green/d6_result.json` D6.1；unit「注入 terminal→终态（非 settling）」+ wiring「经 caller⇒succeeded，订阅者无 settling」 |
| D6.2 runId 门（旧 run 不封新 run） | **PASS** | D6.2；unit + wiring「经 caller：旧 run terminal ⇒ 保持 running，`rejectedOldRun=1`」 |
| D6.3 12/14 漂移 fail-closed | **PASS** | D6.3；unit「形状漂移（12/14）⇒ parse_failed 不落终态」 |
| D6.4 `fast_terminal>0` | **PASS** | D6.4；unit「接受后 fastTerminal≥1」 |
| D6.5 生产 caller 存在 | **PASS** | `caller_scan.json`：`AgentChat.tsx` 命中（`subagentStateRegistry.ingestCanonicalTerminal` via 收口段 `probeCanonicalTerminalIngest`） |

## 三、资源实测

| 模式 | child RSS max | avail before | avail min | rss_limit | wall |
|---|---|---|---|---|---|
| GREEN | **1995.5MB** | 14882.9MB | **13439.4MB** | 2048MB | 26.65s |
| RED | **1222.6MB** | ≈14952MB | **14269.3MB** | 2048MB | 4.25s |

- GREEN 峰值压到 <2048：探针对 vitest 子进程设 `NODE_OPTIONS=--max-old-space-size=512`（`green.json.vitest.node_options` 逐字可见）；**未改产品代码/测试断言**。
- 明细：`p2c/adapter_green/01_d6_probe.py/resources.json`、`p1b/adapter_red/01_d6_probe.py/resources.json`。
- 单案 ≤120s、整轮 ≤300s 均满足；代码级时间墙（探针 watchdog 110s + `time_wall.json`）。

## 四、红先证（RED，4 条）
`p1b/probe_red/red_first.json`：`red_count=4`、`all_ok=true`、`error_type=AssertionError`，锚点 `RED-1..RED-4`
（旧 run 封新 run / settling 停留 / 12-14 漂移被接受 / 缺 run 静默放行 —— 逐条反事实必抛）。

## 五、复算命令

```powershell
# GREEN（unit 16 + wiring 3；探针内已设 NODE_OPTIONS=--max-old-space-size=512）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f702/d/d6/run-20261126T120259Z/d6_probe.py --script-arg --mode --script-arg green --script-arg --out --script-arg test_reports/f702/d/d6/run-20261126T120259Z/p2c/rerun_probe_green --evidence-dir test_reports/f702/d/d6/run-20261126T120259Z/p2c/rerun_adapter_green --json-out test_reports/f702/d/d6/run-20261126T120259Z/p2c/rerun_adapter_green/summary.json --cwd "D:\eureka_agent" --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 --rss-limit-mb 2048 --approval-ref "F702-D6-renderer-2048-AGENTS-4.16-2026-11-16" --mdlt-gate off

# RED
python test_reports/_harness/test_entry_adapter.py --script test_reports/f702/d/d6/run-20261126T120259Z/d6_probe.py --script-arg --mode --script-arg red --script-arg --out --script-arg test_reports/f702/d/d6/run-20261126T120259Z/p1b/rerun_probe_red --evidence-dir test_reports/f702/d/d6/run-20261126T120259Z/p1b/rerun_adapter_red --json-out test_reports/f702/d/d6/run-20261126T120259Z/p1b/rerun_adapter_red/summary.json --cwd "D:\eureka_agent" --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 --rss-limit-mb 2048 --approval-ref "F702-D6-renderer-2048-AGENTS-4.16-2026-11-16" --mdlt-gate off
```
> 每次复跑换新 `--evidence-dir`（适配器 `evidence_dir_not_unique`）。

## 六、回退

- **legacy**：`AgentChat.tsx` 收口段删 1 行 `probeCanonicalTerminalIngest(...)` 即回 D6 前语义（新 API 纯附加）。本轮**未改产品码**。
- 资源回退：探针 `NODE_OPTIONS` 仅作用于本 vitest 子进程；删该常量即回默认堆（峰值 ~2.05GB，超出 2048 装置门，故保留）。

## 七、残差

- **R-D6-1**：装置 = jsdom `renderer`（非 RB；人类 U-3=A 认可纯逻辑 jsdom，RB include 属 A 组 token）。
- **R-D6-2**：wiring 套件直接驱动导出 `probeCanonicalTerminalIngest`（不挂载 React 树），并 `vi.mock`
  截断与接线无关的重型 UI 依赖（`idePanelHost`/`@ide-panel/governance`，仅压 RSS，**不改被调 caller 逻辑**）；
  未跑完整 AgentChat 挂载；挂载级由既有 `AgentChat.test.tsx`（RB）守护（本轮未跑）。
- **R-D6-3**：GREEN 峰值依赖 `NODE_OPTIONS=--max-old-space-size=512` 压入 2048 装置门（实测 1995.5MB，余量 ~52MB）；若环境/依赖增长可能触门，届时按 BLOCKED(rss) 记录，不放宽。
- **R-D6-4**：`f702_d6` recipe 未登记 `recipes.yaml` → 本轮 `--mdlt-gate off`（G-B lead run 期前置，非产品红）。
