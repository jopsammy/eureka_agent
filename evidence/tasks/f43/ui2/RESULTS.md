# f43 启动演出 UI 重构 · ui2 证据

日期：2026-12-04 · 支线：f43（模块0 startup_ui）

## 1. 阶段表 / 事件源
- 事件源从 `bringup/`（13 相）切到 **`runtime/`**（真实 chatbox+prewarm 事件）。
- 展示序（真实 runtime 事件驱动）：
  `[prebuilt_build] → chatbox → kernel → bridge → api → models → agent → prewarm_done`
  = 默认 **7 行**（含 prebuilt_build 时 8 行）。`run` / `prewarm_started` 为 meta，不占分母。
- 旧 13 相（boot/config_seed/preflight/disk_gate/dev_spawn/vite/runtime_ports/hsg/ports_ready/renderer_interactive）不再进入产品展示路径。

## 2. 真实事件投影（headless replay，真实日志文件）
| 输入真实事件 | 结果 |
|---|---|
| `runtime/main@20261204T030621Z-31476.jsonl`（9 条：chatbox_ready + kernel/bridge/api/models/agent + prewarm_done） | display=`READY_CLOSING`，**7/7**，close_permitted=True |
| `runtime/dev-default@20261204T110615+0800-34596.jsonl`（3 条 chatbox-only + run ok terminal） | display=`READY_CLOSING`，**1/1**，close_permitted=True |

观测文件：`replay_main_obs.json` / `replay_chatboxonly_obs.json`（含 display 投影）。

## 3. 真实 bat 冷/温启动（chatbox-only live）
- 入口：`启动Eureka座签活测.bat`（唯一 UI 入口），实际 runtime run = `dev-default@20261204T121353+0800-34312`。
- runtime 事件：`run started → chatbox_ready(5091ms) → run ok(terminal)`。
- UI 观测（`test_reports/instances/dev-default/runtime/ui/observation.json`）：
  - `auto_closed = True`，`state = READY_CLOSING`，`progress = 1/1`，`displayed_phases=[chatbox ok]`
  - `mock=False`，`renders=39`，first_render→last_render ≈ 6.1s（随后自动关闭）
- 结论：真实 bat 下 UI 读 runtime 事件、到达就绪并**自动关闭**，不再 8/14、不再无限挂。
- 说明：本机存在他支线 dev-default 遗留实例，为避免干扰共享核/桥，该次 live 用 `EUREKA_LAZY_RUNTIME=0`（chatbox-only）。完整 **prewarm 7/7** 路径由上面真实 `main@` 事件 replay 覆盖。

## 4. 强制终止（精确定位）
- UI「强制终止启动」→ 后台 `start_dev.py --stop`，环境注入 `EUREKA_INSTANCE_TAG=<本实例 tag>`（单测 `test_force_stop_targets_instance` 锁定 cmd=--stop、tag、offset）。
- 实测清理（我本次自起的 dev-default）：`--stop` 仅 kill `start_dev child` + `dev(owned)`，`guard_stops=[]`，端口释放；**未触碰共享核/桥/他实例**。

## 5. 截图（真实 Tk 渲染）
`2_success.png`(3/7) · `3_ready.png`(7/7) · `4_degraded.png`(降级+继续/终止) ·
`5_failed.png`(失败+终止/重试/日志) · `6_timeout.png`(无法确认+终止/日志) ·
`7_chatbox_only.png`(1/1) · `8_details.png`(详情折叠=技术字段区)

视觉：Solarized Light（base3 背景 / base2 卡片 / 蓝主进度 / 绿成功 / 黄警告 / 红失败）；
无系统标题栏；可拖动；右上「强制终止启动」+ ×；干净卡片、阶段圆点/对勾、右对齐耗时、单行当前动作、详情折叠。

## 6. 测试
- `python -m pytest modules/模块0_核适配层/startup_ui/tests` → **130 passed**（原 112 + 18 新增）。
- 变更 2 条旧用例的语义（需求变更，非放宽）：prewarm_skipped→FAILED_HOLD；prewarm_done→close-eligible。
- 红先证（`test_runtime_closeout.py`）：
  - 部分阶段（无 prewarm_done）必须 RUNNING 不关闭；反事实置 READY_CLOSING → 判据捕获（红）。
  - stale runtime 文件必须被过滤（不假绿）；main 优先；main 未现时按窗口回退 chatbox-only。
  - 停滞（无新事件）必须收敛为「无法确认」页，终态不被误标。
  - skipped（fail）必须 FAILED_HOLD，不被当降级/就绪。

## 7. 剩余风险
- live 全量 prewarm（lazy runtime）UI 端到端未在本机跑（他实例/共享桥在场）；已用真实 `main@` 事件 replay 覆盖 7/7。
- live 那次 start_dev 报 `prebuilt_no_cdp_first_screen_ready`（degraded），但 runtime 仍发 chatbox_ready+run ok，UI 正常关闭。
- bat 第 21/22 行显式清空 `EUREKA_SPECTRUM_OFFSET`/`EUREKA_INSTANCE_TAG` → 单实例 dev-default（既有设计，本任务未改）；多开请直接用 start_dev 参数。
- 「重试」会再次拉起 bat（可能闪控制台）。
- 像素级美术无自动断言，截图为人工证据。
