# F702 面-D · D6 正式复跑 verdict（run-20261126T103447Z）

> 叶：D6 续接（同任务）。上一轮 U-1=A 接线已完成、生产 caller 扫描命中；本轮按授权复跑正式两跑。
> **最终四值 = `BLOCKED(resource_avail_low)`**（RED 已 spawn 但运行期 avail 跌破硬门被判 BLOCKED；
> GREEN 按纪律**未再发起**）。
> verdict 仍 `待独立复核`（不自称面级闭合）。

## 一、结论（四值）

| 模式 | 状态 | 说明 |
|---|---|---|
| RED | **BLOCKED** | 已 spawn；运行期 `avail` 5713.9MB < 6144 硬门持续 3 confirm ticks ⇒ 适配器 `resource_avail_low` kill |
| GREEN | **未执行（BLOCKED）** | 依委派 #3「中途判 BLOCKED → 停手、不得重试轰炸」不再发起 |

> 依据 AGENTS §4.16：`avail < 6144MB` ⇒ 停手；`BLOCKED` 不得写成 PASS。

## 二、逐条判据（本轮不重判——因 BLOCKED 未进入被测路径）

| 判据 | 本轮 | 既有证据（仍有效） |
|---|---|---|
| D6.1 canonical terminal → terminal（非 settling） | **BLOCKED**（未执行） | 上轮正式 `run-20261126T094014Z/p2/final_probe_green/green.json`（16/16）；接线 dev 3/3 |
| D6.2 runId 门（旧 run 不封新 run） | **BLOCKED**（未执行） | 上轮 `D6.2` + 接线 dev「经 caller 旧 run 拒绝，`rejectedOldRun=1`」 |
| D6.3 12/14 漂移 fail-closed | **BLOCKED**（未执行） | 上轮 `D6.3`（`subagentState.ts` 未改） |
| D6.4 `fast_terminal>0` | **BLOCKED**（未执行） | 上轮 `D6.4` |
| D6.5 生产 caller 存在 | **PASS（静态扫描，本轮重跑）** | 本目录 `caller_scan.json`：`AgentChat.tsx` 命中 |

> 说明：D6.1–D6.4 本轮因资源门未进入被测路径，按 rules-MDLT 四值记 `BLOCKED`，**不得**沿用旧 PASS 冒充本轮；上表仅列既有证据供复核，不构成本轮正式结论。

## 三、资源实测曲线（RED case）

- 适配器 preflight：`avail_mb=6169.2`（过 6144 门）→ spawn。
- 探针侧 `avail_mb_before=6151.4`；`rss_limit=2048`；`child_rss_mb_max=899.9`；`adapter_rss_mb_max=31.8`。
- 采样（`p1/adapter_red/01_d6_probe.py/resources.json`）：
  | t(s) | avail_mb | child_rss_mb | low_streak |
  |---|---|---|---|
  | 0.03 | 6150.9 | 12.7 | 0 |
  | 0.55 | 6152.5 | 117.8 | 0 |
  | 1.08 | 6059.6 | 204.4 | 1 |
  | 1.61 | 5981.0 | 283.5 | 2 |
  | 2.14 | **5713.9** | **899.9** | **3（confirmed）** |
- 终止原因：`resource_avail_low`（`avail_low_streak_max=3` = `avail_confirm_ticks=3`）。
- 收尾后复测 `avail≈6095MB`（仍 <6144）——环境（`opencode.exe`/`electron-vite dev` 共享负载，面-B 占约 1GB）无法支撑 vitest 启动峰值（~0.9–1.3GB）。**非本叶启动；按 §4.15 不清理他人。**

## 四、复算命令（待 `avail` 稳定 ≥6144MB，且峰值余量足够）

```powershell
# RED
python test_reports/_harness/test_entry_adapter.py --script test_reports/f702/d/d6/run-20261126T103447Z/d6_probe.py --script-arg --mode --script-arg red --script-arg --out --script-arg test_reports/f702/d/d6/run-20261126T103447Z/p1/rerun_probe_red --evidence-dir test_reports/f702/d/d6/run-20261126T103447Z/p1/rerun_adapter_red --json-out test_reports/f702/d/d6/run-20261126T103447Z/p1/rerun_adapter_red/summary.json --cwd "D:\eureka_agent" --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 --rss-limit-mb 2048 --approval-ref "F702-D6-renderer-2048-AGENTS-4.16-2026-11-16" --mdlt-gate off

# GREEN（unit 16 + wiring 3）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f702/d/d6/run-20261126T103447Z/d6_probe.py --script-arg --mode --script-arg green --script-arg --out --script-arg test_reports/f702/d/d6/run-20261126T103447Z/p2/rerun_probe_green --evidence-dir test_reports/f702/d/d6/run-20261126T103447Z/p2/rerun_adapter_green --json-out test_reports/f702/d/d6/run-20261126T103447Z/p2/rerun_adapter_green/summary.json --cwd "D:\eureka_agent" --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 --rss-limit-mb 2048 --approval-ref "F702-D6-renderer-2048-AGENTS-4.16-2026-11-16" --mdlt-gate off
```
> 建议门槛：开跑前 `avail ≥ 6144 + ~1300（vitest 峰值）≈ 7450MB` 更稳（本轮 6151 起跑、峰值跌至 5714）。每次复跑换新 `--evidence-dir`。

## 五、回退 / 残差

- **回退（legacy）**：产品接线已在上一轮落（`AgentChat.tsx` 收口段 1 行调用）；删该行即回 D6 前语义。本轮**未改任何产品码**。
- **R-D6-1**：D6 正式四值仍为 `BLOCKED(resource_avail_low)`（本轮同因）；须资源余量足够后复跑转正式。
- **R-D6-2**：环境为边界态（verdict 轮 preflight 6169、运行期跌 5714、收尾 6095）——资源门真实生效，非测试缺陷。
- **R-D6-3**：既有正式证据（`run-20261126T094014Z`：GREEN 16/16 / RED 4/4）+ 接线 dev 3/3 + 本轮 `caller_scan.json`（生产 caller PASS）为当前可用证据池；不替代本轮 BLOCKED。
