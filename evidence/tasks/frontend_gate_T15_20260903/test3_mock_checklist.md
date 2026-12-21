# T15 s0402 Test3 — Mock/依赖消费回归清单

> 闸门目录：`test_reports/frontend_gate_T15_20260903/`
> 场景：S4.5 T15「治理渲染视觉区隔」（模块8 载体 + cherry 消费面）。本工程无 Streamlit UI，Test3 按 s0402 适用部分执行：**dist/alias 消费链 Mock 回归 + browser 真渲染全量**。

## 一、回归清单（逐项核对）

- [x] 模块8 dist 重建完整性：`modules/模块8_IDE协同面/dist/` 含 `governance.js` / `governance.d.ts`（T15 新增导出 `./governance` 子路径），全量重建于 T15 实施时完成（21:57）
- [x] cherry 经 vite alias 消费模块8 **dist**（非源码直引）：IdePanel 渲染链在 renderer-browser 真浏览器项目下通过（`test3_browser_full.txt` 12 files / 66 tests passed，含 IdePanel 系列）
- [x] 治理视觉语言双仓一致性：`模块8/src/governance.ts`（语义 class + 样式源）与 cherry 侧 U6/SubagentBlock/AgentChat 治理块使用的语义 token 一致，由 `GovernanceVisualLanguage.test.tsx`（jsdom）+ `GovernanceVisualSeparation.test.tsx`（browser，computed 色域断言）双向钉住
- [x] Mock/真实现切换路径未破坏：模块8 导出契约 `.` 与 `./governance` 均指向 dist（package.json exports），无 global_mock 覆盖项被 T15 改动触及
- [x] browser 全量回归零损：Test Files 12 passed (12)；Tests 66 passed (66)，0 failed —— 基线 64 → +2（GovernanceVisualSeparation 注册入 renderer-browser + IdePanel 内 T15 describe）

## 二、已知无害告警（非失败）

- jsdom 下 xterm `HTMLCanvasElement.getContext not implemented`：xterm 内部色彩探测，browser 项目真渲染不受影响（T14 起既有）
- IdePanel 测试内 `no diff result available`：空 diff 状态场景数据，断言已覆盖该分支
- test3 日志第 23 行 `"status": "execution_failed"` 为**测试数据**（委派块失败态场景断言），非测试失败

## 三、结论

Test3 适用部分全部通过。依赖消费链（alias → dist → governance 子路径）与治理视觉回归零损闭合。
