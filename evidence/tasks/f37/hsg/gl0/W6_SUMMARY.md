# f37 · W6 / H-13 UI 产品化汇总（GL-0）

> 日期：2026-10-31
> 状态：**W6 P0 产品 dev 验证通过（archive 86 可见）**；待人类观感/签收；W6 未闭合；F37 未最终闭合。

## task_id

| 叶 | task_id | 结果 |
|---|---|---|
| H-13a | `ses_e721f201effetkEc06vQeqBT6L` | `@eureka/hsg-ui` dist；30 tests；12/12 红先证 |
| H-13b | `ses_e71f7b06affe07tOK7h65poUFJ` | 全局 AgentNavbar 挂载；旧入口移除；12 browser tests |
| H-13c | `ses_e721f11e0ffe0Khq2I2KhwlUpF` | 真实 archive 快照；seq 10160；active 0/archived 86 |
| H-13d | `ses_e71d70cf9ffeIWM6begiDUnpwM` | dist harness 12 tests；18/18 红先证；12 截图；dev 待重启 |

## P0 产物

- 入口：全局 `AgentNavbar` HStack 常驻 `HsgEntry`（madokaEnabled 门控）；`data-hsg-trigger`；不依赖 activeAgent/session。
- 形态：应用内全屏 overlay `role=dialog aria-modal`、z=2100、X/Esc 关闭、焦点归还；非系统浏览器。
- 数据：真实 `hsg-ui-snapshot/v1`（archive、seq 10160、generated_at；active 0 / archived 86；无活跃显示「无活跃锚点 / 归档 86」）。
- 外壳：HUD 顶/底、来源 badge、loading/error/empty/refresh、局部边界；五视图 orbit/layered/bipartite/timeline/grouped；真实指针下钻；详情 claim/evidence/root。
- 构建：`ui/dist/index.js` + d.ts；React/react-dom/styled-components externalize。

## 验证

- H-13a：tsc 0 / vite build 0 / 30 tests / 12-12 红先证。
- H-13b：renderer-browser 12 passed；旧入口移除红先证 2 failed；alias guard 通过。
- H-13d：真实 Chromium dist harness 12 tests；入口/overlay/关闭焦点/五视图/真实指针/真实 badge；18/18 红先证；12 截图；当前 dev 5173 只读：`hsgTrigger=0`（旧构建），`HsgEntry.tsx` 500 → 需重启。
- H-13c：`.anchors` 87 文件 + events.jsonl 前后 SHA256 不变；未写 `.anchors`。

## 未闭合 / 风险

- 产品 dev 已重启并验证：入口 trigger=1、overlay=1、archive 86（86 gems/1 cluster/87 nodes）、五视图 87/88/173/87/88；P0 成立。
- 未跑产品 live/真实回合；五视图非空交互用合成交互快照验证，真实 active=0 时为空属事实。
- `typecheck:web` 受 f27 他支线 untracked `R2C1DetailSafe.r2c1.test.tsx` 阻断（H-13 文件零诊断）。
- 模块13 ui 依赖模块12 node_modules junction；重建需保持。
- 8779 仅保留 QA harness，不再作为产品入口。
- W6 未闭合；F37 未最终闭合；GN-004/人类签收未做。
