# f43 · P4 委派台账（2026-12-03）

> 权威：`.trae/specs/f43-startup-runtime/EXECUTION_GUIDE.md`；组级契约 `test_reports/f43/p4/GROUP_CONTRACT.md`。

## 本中层

- 角色：f43 P4 中层组 lead（按钮/动画 + 启动演出适配）。
- 自闭合声明：**未闭合**（整体验收归上级/人类；真实 live 点击烟测与 P3 联调未发生）。
- 主线程内联：renderer 按钮/动画（`useMadokaMode.ts` / `useEurekaEngage.ts` / `MadokaSwitch.tsx`）+ 渲染测试 + 集成复跑/反证/报告。

## 委派叶（startup_ui 只读演出适配）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包/owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| P4-U startup_ui runtime events | —（单叶，与 renderer 无共享写面） | `general` | `startup_ui/runtime_events.py` + `runtime_engine.py` + `app.py` 路由 + tests + report | `ses_dc7937ed7fferexvKmD9xBjv1B` | `test_reports/f43/p4/STARTUP_UI_REPORT.md` | 组级契约 = `GROUP_CONTRACT.md`（事件/状态/data-prewarm 冻结）；owner = P4 中层 | 回到 P1 事件契约 + 既有 bringup 引擎（未改） | 已完成（中层独立复跑 107 passed + 反事实 RED 复证） |

## 中层独立复核（不采叶自述）

- `python run_all.py`（startup_ui/tests）→ 107 passed（本中层复跑）。
- 反事实变异 `snap.state = PREWARMED → READY` → 3 failed（`test_prewarm_done_is_not_ready` 等）→ 还原 → 107 passed（本中层复证，非叶自述）。
- CLI replay：`build_ok_runtime`→READY/ready=true；`build_prewarm_only`→PREWARMED/ready=false。
- renderer 受影响套件 28 passed；tsgo web 本波文件 0 error（仅 4 条既有无关错误）。

## 残余 / 上升

- P3 预热触发 / `EUREKA_LAZY_RUNTIME=1` 未落地 → renderer 默认走 legacy rollback（保产品）。
- appInstanceId 跨线合并需 P3 共享（main 无「取 renderer 实例 id」IPC，本波禁写 main）。
- 真实 live 点击烟测未跑；startup_ui 窗口 GUI 未跑（headless replay 验证）。
