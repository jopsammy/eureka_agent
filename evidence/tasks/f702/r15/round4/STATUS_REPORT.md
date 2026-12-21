# R15 round4 · STATUS（栈修复成功 → 采样 0 valid）

> 中层执行；时间 2026-11-25。四值不混用。本件为 STEP-4 收尾。

## 逐 STEP 三值

| STEP | 三值 | 说明 |
|---|---|---|
| STEP-1 修复+起栈 | **PASS** | 副本 kernel launcher 加 `--db <e14 隔离DB>`（与 start_dev 身份校验一致）+ DATA 指向 launch_dev64 期望的 e14 隔离 DB；**栈全起**：kernel 23334(27296)+bridge 8772(2852)+dev READY(vite5237/9540, cdp9397/electron26236, api23397)；readiness ok:true(8/8)、ownership ok:true、preflight PASS |
| STEP-2 A0 采样 | **FAIL（0 valid）** | `--cases 3`：3 attempted / **0 valid**；每条 `valid:false, rc=2, wall≈0.2s, post_idle=null, polls=0`；`instrument.injection.needle_found=0` ⇒ 注入未落核 ⇒ 无真实停止链 |
| STEP-2 A1 | **NOT RUN** | A0 已 0 valid（注入失败），A1（仪器 OFF，需 dev 以 env=0 重启）无意义先修注入 |
| STEP-3 A-1 | **NOT RUN** | 同上 |
| STEP-4 收尾 | **已闭合** | dev/bridge/kernel 全按自起 PID 树清理；实例端口全 FREE；共享 23333(10524) 未动；avail 18516MB |

## A0 实测（诚实，未伪造）
- attempted 3 / valid **0** / post_idle **null** / polls 0 / branch null。
- instrument（c01）：`injection.needle_found=0, ok:false`；`observation.stages_n=0, raw_bytes=0, ok:false`；`dom.hits=1, ok:true`；`process.instance_port_owners` ok。
- 判读：**注入未产生核事件**（needle 0）→ 无 stop chain → 无 post_idle。属 E14 同类无效（`ui_anchor_zero`/injection 类），**非资源/端口/栈启动失败**。

## 端口与 owner（前 → 后）
| 端口 | 起（自起） | 收尾后 |
|---|---|---|
| 23334 隔离核 | 27296（`--db e14/truth_eureka.db`） | FREE |
| 8772 专用桥 | 2852（guard 27952） | FREE |
| 5237/9397/23397 dev | node 9540 / electron 26236 | FREE |
| 23333 Cherry | 10524 | 10524（未动） |
| 8770/23336/4096 共享 | 无 | 无（unchanged) |

## 资源/时长
- avail：起 19738 → 起后 14452 → 收尾 18516MB（全程≥6144）。
- 修复起栈耗时（本回合累计 boot）：kernel ~5s / bridge ~15s / dev ~36.5s（READY）。
- `--cases 3`：run_e14 报 batch elapsed 0.9s（每条 0.2s 快退），**未生成有效样本**。

## 未跑部分与原因
- A1/A2/A3/A-1：A0 注入即失败（needle 0），停止链未发生；先修「注入落核」再谈臂。
- **注入失败并非前三类合法 BLOCKED**（栈已成功启动）；属 probe/应用注入前置问题（rc=2 快退 + needle 0）。下一窗需：①查 probe rc=2 快退原因（参数/前置）；②确认 dev 端 agent 真把 prompt 打到 kernel 23334（本轮 dev→bridge8772→kernel23334 三方 port owner 均自起、kernel /session/status 200，但 needle 未落库）。

## 修复内容（不改原文件/start_dev 本体）
- 新增：`test_reports/f702/r15/harness/kernel_launcher_r15r4.py`（副本；spawn argv 增 `--db str(DB)`，保留 `--config`；DATA 指向 e14 隔离 DB 以匹配 `launch_dev64` 的 EUREKA_TRUTH_DB）。
- 原 `test_reports/r15/_harness/e14/kernel_launcher_e14.py`、`start_dev.py` **未改**。
