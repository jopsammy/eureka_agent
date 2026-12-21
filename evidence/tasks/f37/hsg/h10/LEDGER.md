# f37 · Homura-s-gun · H-10 · 执行台账（LEDGER）

> 写面：`modules/模块13_Homura-s-gun锚点契约/ui/**`、`test_reports/f37/hsg/h10/**`。
> 不宣称 W5 / F37 闭合；未提交 git；未写 `public/` / `.anchors`；未改 H-08/H-09。
> **续接方式**：同一叶会话 `task_id`（H-11 B-10 报障后原叶续接，未新建叶）。本台账不虚构
> `ses_` 字符串；若需要平台 ID，以拉起方 `task` 工具返回值中的 `task_id` 为准。

**actual_agent_id**：`ses_e73bbe7a6ffe3Qx6tLg1EfMAE7`（GL-0 于 2026-10-30 回填；source = task 工具返回）。

## 一、叶级记录

| # | 阶段 | 内容 | 产物 | 状态 |
|---|---|---|---|---|
| 1 | H-10 初版 | 快照导出 + 宝石星座 + 语义缩放 + 五视图 + 下钻/高亮/空态/预算 + 测试 | `ui/**`、`h10/**` | 已完成（叶级 PASS） |
| 2 | H-11 B-10（P3） | 缺失/坏视图错误态：`buildSceneSafe` + `#view-error`、清空旧视图、切回恢复、红先证 | `ui/src/{scene,main,dom}.js`、`ui/index.html`、`ui/styles.css`、`h10/tests/*` | 已完成（同 ID 续接） |
| 3 | G-HSG-W5 P2-2 | 错误态徽章/预算改为「—/不可判定」，禁止 0/「全部对象已展开」伪值；纯函数 `badgeValues`/`budgetLabel` + 红先证 | `ui/src/{scene,dom}.js`、`ui/styles.css`、`h10/tests/*` | 已完成（同 ID 续接） |

## 二、B-10 修复台账

| 字段 | 内容 |
|---|---|
| 缺陷来源 | H-11 通道 B 机械活测（B-10，P3） |
| 现象 | 删除 `views.task` 后点「任务」→ `snapshot has no view 'task'` 未捕获；旧视图滞留、无显式错误；切回可恢复 |
| 修复面 | 仅 `ui/**`；H-08/H-09/core/views/signal_api 零改动 |
| 错误语义 | `view_missing` → `视图不可用：task`；`view_broken` → `视图不可用：task（视图数据结构异常）` |
| 不滞留 | 错误场景 `nodes/edges/detail` 全空；`renderStage` 清旧 `.gem`+SVG；`renderDetail(null)` 清卡 |
| 恢复 | 切回任意可用视图 → 正常 `buildScene`，错误面板隐藏 |
| 未捕获异常 | `buildSceneSafe` 全捕获；节点/push 点击改走安全 `nodeById` |
| 测试 | `node --test` 27/27；红先证 27/27（B-10 新增 5 + P2-2 新增 4）；`run_h10.py` 56/56、exit=0 |
| 未闭合 | 真实 DOM 复验归 H-11；GN-004/人类复核、W5/F37 闭合未发生 |

## 三、P2-2 修复台账

| 字段 | 内容 |
|---|---|
| 缺陷来源 | G-HSG-W5 P2-2 复审 |
| 现象 | 错误态显示「关键簇 0 / 冲突 0 / 回滚 0」「预算 0 · 已省略 0 · 全部对象已展开」，误导为 0/已完成 |
| 根因 | 错误场景沿用合法零值 budget；徽章/预算渲染未区分「已知 0」与「不可判定」 |
| 修复 | 错误场景 `budget.unknown=true` 且计数/预算/omitted 全 `null`；`badgeValues` → `—`；`budgetLabel` → 「预算 — · 已省略 — · 不可判定」；不出现「全部对象已展开」 |
| 测试 | `node --test` 27/27；红先证 27/27（新增 `missing_view_budget_unknown` / `missing_view_badges_unknown` / `missing_view_no_all_expanded_success` / `missing_view_budget_recovers`） |
| 恢复 | 切回可用视图后 `unknown` 消失，数值恢复；错误面板保留策略见 B-10 |
| 未闭合 | 真实 DOM 复验归 H-11；W5/F37 未闭合 |

## 四、复跑命令

```powershell
python test_reports/f37/hsg/h10/tools/run_h10.py
```

最新计数（以 `summary.json` 为准）：**56/56 checks；node 27/27；red-first 27/27；exit=0**。

## 五、W5.1 入口按钮验证

- actual_agent_id：`ses_e72d2ca14ffefyt6bE5xqOQUXw`（GL-0 回填）
- AgentContent 静态核对通过；组件测试 4 passed / 0 failed；红先证 2 failed；全量 typecheck:web exit 2（他支线 untracked `R2C1DetailSafe.r2c1.test.tsx` 缺 `ISO_DEPTH_FACTOR`/`ISO_SLOT_FACTOR`，本入口零诊断）。
- 证据：`test_reports/f37/hsg/h10/entry/**`。
