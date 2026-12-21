# f43 HMR live（临时改 .tsx → 热更 → 还原）

> 执行：f43 闭合证据中层组 lead（续接；主线程内联）。写面：`test_reports/f43/closure/**` + 测试参数；未改产品代码。
> 强制召回：`G0-zero-mask-meta-discipline-ritual`、`popper-sword-coding`、`X4-kongming-spec-forge`。

## 一、方法

- 器械（复用既有）：`test_reports/f43/speed/test_hmr_alive.py`，经唯一入口 `test_reports/_harness/test_entry_adapter.py` 执行。
- 流程：启 dev-default（offset 0，attach 共享核 23336 / 桥 8770）→ 等 `first-screen-interactive` → 对授权 renderer 文件 `cherry-studio-v1.9/src/renderer/src/pages/agents/AgentNavbar.tsx` **追加一行注释标记** 触发 Vite HMR → 在 `test_reports/start_dev_latest.log` 观察到 `hmr update` / `page reload` / `hot updated` → `finally` **按原字节还原**文件。
- adapter 口径：`--case-timeout-s 240 --whole-timeout-s 300 --stall-s 0 --rss-limit-mb 3072 --avail-floor-mb 6144 --approved-overrun`（DUT 子进程 RSS 豁免在案 `f43-DUT-child-rss-exempt-closure-20261203`；adapter 自身 RSS 远低于 1GB）。

## 二、结果（四值 = PASS）

| 检查 | 结果 |
|---|---|
| start_dev parent returned | PASS（rc=0） |
| first-screen interactive reached | PASS |
| HMR update observed after touch | PASS |

- adapter：**PASS 1/1**，exit_code=0，`total_wall=48.615s`，counts PASS=1（FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT=0）。
- 文件还原：**`git status --porcelain AgentNavbar.tsx` 为空**（临时标记已原字节还原，无残留改动）。

## 三、过程说明（诚实）

- 首次以默认 `--stall-s 30` 运行时，因该脚本不写 adapter heartbeat，被判 `STALL`（过程态，非产品结论；`HMR_LIVE/hmr_20261203_174958/`）。改以 `--stall-s 0`（脚本自带 170s deadline 仍生效，adapter 仍守 case/whole 墙）复跑即 PASS。此 STALL 属器械/参数交互，**不写成产品红/绿**。

## 四、证据路径

- PASS run：`test_reports/f43/closure/HMR_LIVE/hmr_20261203_175101/`
  - `summary.json`（counts/exit_code/wall）、`f43_hmr_live/case_result.json`（3/3 checks）、`f43_hmr_live/resources.json`、`f43_hmr_live/stdout.log`
- 首次 STALL run（过程态留痕）：`test_reports/f43/closure/HMR_LIVE/hmr_20261203_174958/`
