# f43 UI 实装 · 验证与证据（ui4）

> 断面：2026-12-04。判定值冻结为 `PASS / FAIL / BLOCKED / UNDECIDABLE`；`BLOCKED` 不等于产品红/绿。

## 1. 变更面（已实装）
- splash：`modules/模块0_核适配层/startup_ui/render_tk.py` 重写（单列 / 负字号+DPI / 呼吸环 / 状态词 / 真实秒数 / hold 按钮 / 180ms 淡出；删除 7 行阶段表 / 百分比 / 进度条 / prewarm 阶段 / mock 徽标 / 元信息 / 详情）。
- 关闭点：`app.py` `_is_terminal` 只认 `ready|chatbox_ready|fatal|cancelled`；`_should_destroy` 仅 `READY_CLOSING+grace(600ms)`；错误态永不自动关；`_on_poll` 用 `renderer.fade_out(180)`。
- 投影：`runtime_engine._display_state` 令 `chatbox_ready` 优先于 prewarm 态。
- 呼吸灯：`hooks/useRuntimeStatus.ts`（模块级单轮询）+ `hooks/useMadokaMode.ts`（改为消费单例）+ `components/Eureka/prewarmLamp.ts`（纯状态机）+ `components/Eureka/PrewarmIndicator.tsx`（输入卡右上 18/10，24×24 热区，272px popover）+ `App.tsx` 挂载 + `MadokaSwitch.tsx` 退役 `PrewarmHint` + i18n `eureka.prewarm.*`（zh-cn 逐字；en/tw 等价）。

## 2. 判定矩阵
| 项 | 判定 | 证据 |
|---|---|---|
| startup_ui Python 套件 | **PASS** | `133 passed in 0.95s`（含新增 H1 fail-silent 回归：prewarm-without-chatbox 不关闭 / `_is_terminal` false） |
| renderer 纯逻辑（jsdom） | **PASS** | `prewarmLamp.test.ts` 15/15（G1/G2/G3/G5/G6、五步、0ms 瞬间、红先证反事实） |
| renderer 组件（React 真渲染） | **PASS（jsdom）** | `PrewarmIndicator.test.tsx` 7/7（逐字文案/五步/瞬间/可忽略/blocked 不可忽略/让位；反事实 `toThrow`） |
| 既有预 warm 事实测试 | **PASS** | `madokaP4.test.ts` 14/14（T4 改为单一预热面：不再含 `PrewarmHint`） |
| 类型检查 | **PASS（改动文件）** | `tsgo -p tsconfig.web.json` 仅 pre-existing 错误（`traceAggregator.ts:308`、`SemGui*` 测试）；改动文件无新增 |
| splash 真实 Tk 渲染 / 非重叠 / 禁用词 | **PASS** | `splash/splash_report.json`：5/5 `main_text_overlaps=[]`、`out_of_bounds=[]`、`forbidden_hits=[]`；PNG 5 张 |
| splash 关闭点（真实事件） | **PASS** | 真实 `main@20261204T042842Z-15868.jsonl`：`run→chatbox_ready elapsed_ms=2088`；截断到 chatbox_ready 的 replay `display_state=READY_CLOSING, close_permitted=true`（`real_chatbox_ready_obs.json`）；真实 Tk `run.py` 对真实事件文件启动窗口，`found=true, exit_code=0, elapsed_ms=3303, auto_closed=true`（`live_splash_check.json`，`--grace-ms 2500` 仅便于抓图，机制同 600ms dwell） |
| 真实冷机 bat 活测（splash 自动关 + 灯黄→绿→淡出 + hover） | **BLOCKED** | 见 §4；其中 splash 自动关已由上一条真实 Tk 证据覆盖，BLOCKED 专指呼吸灯活测 |

## 3. 红先证（关键判据非恒真）
- G1 挂载即终态不补绿：`expect(() => expect(mounted.phase).toBe('prewarmed')).toThrow()`（若回归为补绿则本断言不抛→红）。
- 组件失败 tone / blocked 不可忽略 / 挂载终态零 DOM：均附反事实 `toThrow` 断言。
- H1 fail-silent：`test_prewarm_done_without_chatbox_does_not_close` + `test_is_terminal_ignores_prewarm_without_chatbox`（若把 prewarm 当终态则红）。

## 4. BLOCKED 说明（真实冷机 bat 的灯活测）
1. 当前有 **dev-default Cherry 存活**（electron pid 15868，12:28 启动；CDP 9333 未监听、`start_dev --status` 报 unhealthy）。冷机 bat 需先停该实例（共享面周期），按 `AGENTS §4.15` 未取得协同窗口，**未擅自杀**。
2. 预构建 `cherry-studio-v1.9/out/` 早于本次新增 `PrewarmIndicator`；prebuilt bat 不会加载新灯，需先重建 renderer。重建 + 循环存活实例超出本次单轮安全窗口，未执行。
3. 因此「真实 bat 灯黄→绿→淡出 / hover」判 `BLOCKED`，不以单测/离线证据冒充通过。

## 5. 当前不可判定 / 决策
- `cancelled` 在 chatbox_ready 前的定序：保留 `FAILED_HOLD`（独立审查 S1，时序罕见，未改）。
- `EUREKA_PREWARM=0` 的 `lazyDisabled` 形参暂无调用点；G6 实际经 `blocked.error.code`（`lazy_runtime_disabled` / `*prewarm_disabled*`）落地（S3）。
- 独立审查残余 SOFT（静态源码断言占比、wp6 收集期已知 TDZ 环）不影响本次新增行为测试。

## 6. 证据路径
- 截图+结构报告：`test_reports/f43/ui4/splash/`
- 真实事件 replay：`test_reports/f43/ui4/real_chatbox_ready_only.jsonl`、`real_chatbox_ready_obs.json`、`real_replay_obs.json`
- 变更档：`.trae/documents/20261204_模块0_f43启动预热UI重构.md`
