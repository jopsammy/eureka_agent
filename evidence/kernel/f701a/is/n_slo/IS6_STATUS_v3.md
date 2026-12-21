# F701-a-IS · IS-6 第二轮（offset 56）状态与判定（2026-11-15）

> **结论**：装置合规性问题已解除（seed 硬门 + 三源校验），但 **dev-56 在 ~24s 内冻结（electron 95.3% CPU 自旋、HTTP 无响应）**，本轮 **0 个有效样本**。IS-6 = **`BLOCKED(instance_frozen_high_cpu)`**；N/SLO 全部 `undecidable`。**这是需 PL 优先分诊的 P0 信号**（CPU 100% 持续 = §4.16 规则 7 停手红线）。

## 1. 执行轨迹

| # | 时间 | 动作 | 结果 | 证据 |
|---|---|---|---|---|
| 1 | 20:04:32 | FREE 预检 + 领用 56 | 5229/9389/23389 FREE；avail 14008.5MB；registry `IN USE` 追加 | `dev56_boot.json`；registry |
| 2 | 20:04:32→56 | `dev_up_56.py`（`start_dev.py --no-kill`，无窗） | **DEV_READY** 23.8s | `dev56_boot.json` |
| 3 | 20:04:56 | 健康门 | `:9389/json/version` **200**、`:23389/` **200** | 本轮实测（终端输出） |
| 4 | 20:05–20:06 | 写 IS-6 sampler（只读复用 MB 原语 + 新 seed 硬门 `--own-offset 56`） | 代码就绪；未采样 | `live/run_is6_live.py` |
| 5 | 20:06:24 | dev-56 日志最后一行 = **10 条 `Kernel mirror session registered`** | 此后**无任何日志** | `dev56_stdout.log`（尾部） |
| 6 | ~20:14 | 预检复测 | TCP 三端口 open；`/json/version`、`/` **15s 超时** | `live/_smoke.json preflight` |
| 7 | ~20:16 | 进程快照 | `electron.exe` **PID 14836 CPU 95.3%、RSS 707MB** | psutil 1.2s 采样 |
| 8 | 20:17 | `dev_down_56.py` | **CLEANUP PASS**：5229/9389/23389 全 closed；14836 已退出；shared owner 不变 | `dev/cleanup_52.json`（offset=56 内容）+ registry |

## 2. 判定（0 样本，全部不可判定）

| 项 | 判定 | 理由 |
|---|---|---|
| N=10/20/50（21 样本） | `undecidable(instance_frozen_high_cpu)` | 实例在采样前冻结；无有效样本 |
| N=100/160/200 rendered/path | `undecidable(rendered_capped_at_65)` + `undecidable(instance_frozen)` | 参照实测 65（MB）；本轮未采 |
| FPS（V4 60Hz 口径） | `undecidable(display_refresh_coupling)` | 参照 110–119Hz；本轮无样本 |
| 状态-only R1–R10（live） | `undecidable(no_state_only_injection_surface)` | 装置无注入面 |
| 终止最小终态 | `undecidable(no_confirmed_terminal)` | 桥未暴露 |
| 探针计数（isoNodeRenders / labelSolves / cameraApplies / fitCalls） | `undecidable(no_counter_exposure_without_product_change)` | 本轮禁改产品；计数器未上 `window` |
| SLO 逐项 met/not_met | `undecidable` | 无样本 |

> **不得**写「达标 / 不达标 / N=200 已测 / 增量收益已证明」。

## 3. P0 信号与假设（必须交 PL 分诊）

**观察**：dev-53（19:02 起）与 dev-56（20:04 起）**都在约 2 分钟内**出现「10 条 kernel mirror session registered → 日志停止 → HTTP 假就绪（TCP LISTEN/HTTP 超时）→ electron 高 CPU」。两次的共同点：**实例 DB 有 10 条新 mirror 会话**。

**可证伪假设（未排序，需独立分诊）**：

| # | 假设 | 判别观察 |
|---|---|---|
| H1 | 会话登记路径进入重试/自旋（mirror 注册失败循环） | 冻结时 electron 主进程 95% CPU；日志无 error（静默自旋） |
| H2 | 与 IS-P1 视图改动相关（本次同仓编译） | 用 `git stash` 前版本起同 offset 实例对照；或 `__eureka_is_incremental=false` 已默认 OFF 但 `isProbeBump` 常开 |
| H3 | 与实例 DB 状态相关（10 条 seed/mirror 行触发 UI 渲染路径） | 清空实例 DB 后起实例，观察是否仍冻结 |
| H4 | 与共享核/桥交互相关（mirror 注册批量请求） | 冻结窗口内抓桥 `/healthz` 计数器与核日志 |

**未证明**：以上均**未定因**；不得据此判产品红/绿。

## 4. 本轮"合规采到多少算多少"的实际产出

- **合规装置已就绪**：`live/run_is6_live.py`（seed 硬门 `resolve_targets(own_offset=56)` + `do_backup/do_seed/do_restore` + 三源端口校验 + `addScriptToEvaluateOnNewDocument` 注入 `__eureka_is_*` + 代码级 Deadline + finally restore/close）。**未与 MB 装置文件冲突**（只读 import）。
- **实际样本数 = 0**（实例冻结，符合「不过门不采样」）。
- R8（DOM mutation 观测）沿用上一轮结论：`已证明（测试窗口）`。

## 5. 清理与共享面

| 项 | 结果 |
|---|---|
| 本实例端口 | 5229/9389/23389 **全 closed** |
| 冻结进程 | `electron.exe 14836` 已不存在 |
| 共享核/桥/Cherry | `4096`/`8770`/`23333` 仍 open；cleanup `shared_same=True`（owner PID 未变） |
| registry | `IN USE` + `RELEASED` 行已追加 |

## 6. 下一步（建议，待 PL）

1. **先分诊 H1–H4**；在冻结根因未明前**不再起新 live 实例**（避免重复制造高 CPU）。
2. 若确认与本支线代码无关：修实例/环境后，用 `live/run_is6_live.py` 直接跑 6 个 case（3 档 × ON/OFF，各 21 样本）+ 3 个封顶 case。
3. 若要 live 探针计数：需**产品侧一行** `globalThis` 镜像（本叶禁改产品），由 PL 授权后另行提交。

## 7. 变更区（append-only）

> v1（2026-11-15，IS lead）：第二轮 IS-6；装置合规化完成；dev-56 冻结（高 CPU/HTTP 假就绪）；0 样本；判定 `BLOCKED(instance_frozen_high_cpu)`。
