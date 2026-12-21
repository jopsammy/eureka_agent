# f43 P4 · startup_ui 消费 `eureka-runtime-event/v0.1`（只读演出适配）

> 角色：P4 叶（只读演出适配）；不是中层，不宣称整体闭合。状态：**未闭合（叶级执行中 → 待中层验收）**。
> 组级契约：`test_reports/f43/p4/GROUP_CONTRACT.md`（§四/§五 已遵守）。权威：`EXECUTION_GUIDE.md §8/§10/§11`。
> 事件正本：`cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts`（只读，未改）。

## 一、改了什么（file:line）

| 文件 | 关键点 |
|---|---|
| `modules/模块0_核适配层/startup_ui/runtime_events.py`（新增） | SCHEMA(:25)、`is_ready_signal`(:87 唯一 ready 谓词)、`validate_event`(:101)、`RuntimeEventStream`(:180)、`feed_obj`(:215 seq 从 1 严格 +1，异常冻结)、`parse_all_lines`(:270) |
| `modules/模块0_核适配层/startup_ui/runtime_engine.py`（新增） | 状态常量(:31)、`RuntimeSnapshot`(:93，含 `as_dict`)、`evaluate`(:153)、状态判定单序(:249–275)、`to_display_snapshot`(:340 仅窗口渲染适配) |
| `modules/模块0_核适配层/startup_ui/app.py` | `--schema auto|bringup|runtime`(:71)、`_schema_from_file`(:115)、`_resolve_schema`(:143)、`_follow_source` 检测(:207)、`_ingest` 路由(:244)、`_recompute` 路由(:281)、`_run_headless_runtime_replay`(:510)、`_run_headless_runtime_live`(:524)、`main` 路由(:601) |
| `startup_ui/tests/runtime_fixtures.py`（新增） | 合成 runtime 事件；5 类 RED 反例 fixture |
| `startup_ui/tests/test_runtime_events.py`（新增） | 解析/严格 seq/异常 14 例 |
| `startup_ui/tests/test_runtime_engine.py`（新增） | 投影/ready 门/状态机 17 例 |
| `startup_ui/tests/test_runtime_redgreen.py`（新增） | 5 反例红先证 + 绿 13 例 |
| `startup_ui/tests/test_app_runtime_routing.py`（新增） | schema 路由/headless/只读 6 例 |

既有 bringup 代码路径（events/engine/observe/render_tk）**未改**；`app.py` 仅在 schema 分支新增 runtime 路线，bringup 分支行为不变。

## 二、事件 → 快照映射

| 事件（event / phase_id） | 投影 |
|---|---|
| `run` | run_id / run_terminal_seq 记账 |
| `chatbox_ready` / chatbox | `chatbox_ready=True`（**非 ready**） |
| `prewarm_started` / prewarm | `prewarm_state=started` → RUNNING |
| `prewarm_step` / kernel·bridge·api·models·agent | `prewarm[step]` 子步（status/detail/duration_ms） |
| `prewarm_done` / prewarm(ok) | `prewarm_state=done` → **PREWARMED**（非 ready） |
| `prewarm_degraded` / `prewarm_skipped` | `degraded=True` + reason → **DEGRADED**（不自动绿） |
| `eureka_engage_started` / engage | engaging → RUNNING |
| `eureka_step` / activation·governance | `eureka[step]` 子步 |
| `eureka_ready` / governance(ok) | **`ready=True` 唯一入口 → READY** |
| `eureka_hydrated` / hydrate | `hydrated=True`（非阻塞，不改 ready） |
| `eureka_error` / engage·governance·runtime | fail→**FAILED_HOLD**；degraded→**DEGRADED** |
| `eureka_cancelled` / runtime(skip) | **CANCELLED** |
| 任意结构异常 | **UNDECIDABLE**（冻结，不补绿） |

## 三、状态机（冻结判定）

`WAITING → RUNNING → PREWARMED → READY`；旁支 `DEGRADED / FAILED_HOLD / CANCELLED / UNDECIDABLE`。
- **READY 唯一信号** = `event=eureka_ready & status=ok`（`is_ready_signal`）；确定性守卫：`ready` 只在上述分支翻转。
- `prewarm_done` / `chatbox_ready` / 动画 / 端口 LISTENING / API listening / RC=0 / `phase=idle` **不产生 READY**（detail 含这些串也不生效——引擎不读取为信号）。
- 失败/降级/he 取消 → 展示原因，**不自动绿**。
- `ready` 且同时存在致命 `eureka_error` → **UNDECIDABLE（矛盾）**（对齐 bringup「致命失败 + run ok」口径）。

## 四、测试结果（GREEN）

命令（唯一既有入口 `run_all.py` 带 watchdog，python 直调）：
`cd modules/模块0_核适配层/startup_ui/tests; python run_all.py` → **107 passed in 0.59s**（原 57 + 新 50，零回归）。
分文件：`runtime_events` 14 / `runtime_engine` 17 / `runtime_redgreen` 13 / `app_runtime_routing` 6（均 passed）。
标准化命令：`python -m pytest startup_ui/tests -q --no-header -p no:cacheprovider` → **107 passed**。

## 五、红先证（两跑制，命令 + 原文摘录）

红例 1（真实源码反事实变异 = prewarm_done 即 READY）：
- 变异：`runtime_engine.py` 的 `elif snap.prewarm_state=="done"` 改为 `state=READY; ready=True`。
- RED：`python -m pytest ...test_prewarm_done_is_not_ready ...test_red_prewarm_done_as_ready` → **2 failed**。原文：`AssertionError: assert True is False ... RuntimeSnapshot(state='READY', ...).ready`；`'READY without a real eureka_ready event'`。
- 还原：恢复原分支后同命令 → **2 passed**（GREEN）。已核验无残留（`COUNTERFACTUAL` 计数 = 0）。

红例 2–5（反事实快照变异，`dataclasses.replace`，不改生产代码）：同一 judge 下真实输出 PASS、缺陷快照 FAIL——
① prewarm_done 假 ready → `READY without a real eureka_ready event / prewarm_done treated as ready`；
② 删中间 seq 行 → `snap.state=UNDECIDABLE`，改回 RUNNING 即被判 `anomaly present but state != UNDECIDABLE`；
③ eureka_error 后仍 READY → `READY after fatal eureka_error`；
④ 未知 schema/event → UNDECIDABLE，改回 READY 即被判 `anomaly present ...`；
⑤ 重复 seq → UNDECIDABLE，改回 RUNNING 即被判。
以上均落在 `test_runtime_redgreen.py`（13 passed）。

## 六、只读证明

- 代码审查：`runtime_events.py` 仅 `read_jsonl_lines` 读；`runtime_engine.py` 纯函数无 I/O；app runtime 路径只写 observation（`_write_runtime_observation`），不触碰事件文件。
- 测试断言：`test_runtime_replay_is_read_only` —— replay 前后事件文件 MD5 与 `st_mtime_ns` 均不变。

## 七、剩余风险

1. 窗口模式 runtime 走 `to_display_snapshot` 适配（PREWARMED→RUNNING、DEGRADED→DEGRADED_HOLD dwell-close）；本环境无显示、未跑 GUI，仅单测映射。
2. `--replay` + runtime 默认走 headless（不入窗口回放）；窗口 runtime 仅 tail 实时文件。
3. runtime live 路径未对真实 dev 栈联调（按约束不跑真实栈；机测走 replay fixture）。
4. schema 尚未进 `public/`（s0601 未走）；本解析器钉住当前 TS 契约，字段漂移需同步。
5. `eureka_ready` + 致命 `eureka_error` 共存 → UNDECIDABLE；真实 manager 不会同时发，属防御性口径。

## 八、证据路径

- 代码：`D:\eureka_agent\modules\模块0_核适配层\startup_ui\{runtime_events.py,runtime_engine.py,app.py}`
- 测试：`D:\eureka_agent\modules\模块0_核适配层\startup_ui\tests\{runtime_fixtures.py,test_runtime_events.py,test_runtime_engine.py,test_runtime_redgreen.py,test_app_runtime_routing.py}`
- 本报告：`D:\eureka_agent\test_reports\f43\p4\STARTUP_UI_REPORT.md`
