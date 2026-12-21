# R8 P 红先证（RED）

> 叶：P（汇报来源/解析）。执行方式：临时回退 4 处修复后、用同一批测试复跑；随后恢复修复转绿。
> 环境：Windows / Chromium headless（`renderer-browser`）/ 无窗子进程 / 单次 < 300s。

## RED-1：解析（末条空 assistant 抹掉更早真实汇报）

- 命令：`node node_modules/vitest/vitest.mjs run --project renderer-browser src/renderer/src/pages/agents/components/__tests__/ClusterTreeDetail.r5b.test.tsx`
- 结果：`1 failed / 12 passed`
- 失败：`R8 P 汇报来源（多 assistant / 末条空正文） > 末条 assistant 无正文时回溯最后一条有正文的 assistant`
  - `expected null to be '首轮真实汇报'`
- 复算点：`parseChildSessionDetail` 原先 `report: messageTextOf(lastAssistant, ...)`。

## RED-2：hostDetailOf 终止回执/状态戳

- 命令：`node node_modules/vitest/vitest.mjs run --project renderer-browser src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.test.tsx`
- 结果：`3 failed / 19 passed`
- 失败：
  - `终止回执与 fact 摘要文本不逐字相等时仍归 termination` → `expected '人类终止（历史回执）…' to be null`
  - `真实生产终止回执「人类终止（已取消）」` → `expected '人类终止（已取消）' to be null`
  - `run 重激活状态文案不得投影为 block 汇报` → `expected 'run 重激活：…' to be null`

## RED-3：显示分区（report=termination 污染任务区）

- 命令：`node node_modules/vitest/vitest.mjs run --project renderer-browser src/renderer/src/pages/agents/components/__tests__/NodeDetailReportSource.r7.test.tsx`
- 结果：`1 failed / 9 passed`
- 失败：`report=termination 不得把任务区也标成终止摘要`
  - `expected 'termination' to be null`（任务区 `data-detail-source` 继承了 report source）

## RED-4：真实生产回执文本形态（CJK `\b` 死分支 / 状态戳）

- 命令：`node node_modules/vitest/vitest.mjs run src/__tests__/reportSourceModel.r8e3.test.ts`
- 结果：`8 failed / 13 passed`
- 失败：`人类终止（已取消）` / `人类终止 · 方向不对` / `人类终止（无理由）` / `停止确证：…` / `执行失败 · …` / `执行失败` / `run 重激活：…` / `权威状态戳：…`
  - `expected false to be true`（终止/状态文本未被识别）
