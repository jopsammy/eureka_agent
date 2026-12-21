# f43 E2E via adapter（真实 bat 等价脏现场 · run-scoped）

> 执行：f43 闭合证据中层组 lead（续接）。唯一入口：`test_reports/_harness/test_entry_adapter.py`。
> 器械（复用）：`test_reports/f43/show/test_f43_real_e2e.py`。

## 结果（四值 = PASS 1/1）

- adapter：`run_id=20261203T094909Z_15376`，exit_code=0，`total_wall=41.931s`，counts `{PASS:1, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`。
- 场景（脏现场等价双击）：pre-start 起启动演出窗口 + start_dev；共享核 23336(23064)/桥 8770(22060) 复用；dummy 占 23333 等价外部 Cherry；外部 pid（23064/22060 + 现场存活）全程存活。
- 14/14 checks PASS（`case_result.json`）：
  - E0/E0b 外部 pid 存活 + 脏 state 观测；
  - E1 UI 拉起（pythonw）；E2 parent 150s 内返回 rc=0（elapsed 15.6s）；
  - E3 run terminal ok（events=26）；E4a seq 连续且单 run_id；E4b 13 真实阶段齐；E4c renderer_interactive(seq25) 早于 terminal(seq26)；
  - E5 api 外占顺延（actual_api=23334，state=ready）；
  - E6 UI ready 后自动关闭（rc=0）；E7 UI 显示阶段 == 事件阶段（13/13）；
  - E8/E11 外部进程清理前后存活一致；E9 阶段耗时 ≥8 阶段；E10 只停本实例 dev。
- 阶段耗时（`phase_elapsed.json`）：total_ms=34231；renderer_interactive=19381；vite=8103；api=4215；bridge=1019；kernel=346。

## 口径

- `--case-timeout-s 240 --whole-timeout-s 300 --rss-limit-mb 3072 --avail-floor-mb 6144 --approved-overrun --approval-ref f43-DUT-child-rss-exempt-closure-20261203`。
- DUT 子进程 RSS 峰值 ~2.77GB（dev 栈）在案豁免；adapter 自身 RSS ~32MB（<1GB 门）。

## 证据

- 运行目录：`test_reports/f43/closure/ADAPTER_E2E/e2e_20261203_174909/`
  - `summary.json`、`f43_e2e_closure/case_result.json`、`phase_elapsed.json`、`resources.json`、`bringup/`、`01_…/stdout.log`
