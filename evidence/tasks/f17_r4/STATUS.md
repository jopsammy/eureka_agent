# F17 R4 Batch B（K-d + K-c 实施）——检查点 STATUS

> 执行：R4-B subagent（2026-10-06）。变更档：`.trae/documents/20261006_模块0_F17R4超时收敛与帧预算哨兵.md`。
> 本批 = F17 支线首次产品码改动；零 live 运行（共享 dev 栈零触碰，Batch C 负责）。

## 做到哪了

1. **K-d 主案完整闭合**：`turnConvergenceSentinel.ts`（D_ack/D_div/D_self/D_end 状态机 +
   桥探针 + 流旁路观测）+ 双路径接线（`messageThunk.ts` fetchAndProcessAgentResponseImpl /
   setupChannelStream）+ 收敛动作复用 fail-loud 通道 + E4/E5 咬合。
2. **K-c 副案完整闭合**：`frameBudgetSentinel.ts`（F1 装饰动画降频/恢复 + WAAPI applier）
   + `AgentSessionMessages.tsx` 挂载；`messageThunk.ts` F2 delta 计数强制提交（周期保底保留）。
3. **消融开关**：3 枚 localStorage flag（turnSentinel / frameBudgetSentinel / deltaForceCommit）。
4. **测试**：3 新套件（39 用例，含 7 个 RED 反事实）= 32 passed / 7 skipped(RED 默认跳过)；
   RED 两跑 7/7 AssertionError 按期望；既有面回归 jsdom 19 files 115 passed + 浏览器 27 passed；
   typecheck node/web 双 0。
5. **证据**：`test_reports/f17_r4/{_pre_sha256.json, f17_r4_vitest_runner.py, t*.log, s0402_gate/}`。

## 为什么停在这

- 静态可跑面已跑全（s0402 适配口径三关之静态两关 + 清单）；**live 关（X1/X2 注入复测、
  CDP 帧真值校准、F16 复核）需真实 dev 栈**，按任务边界移交 Batch C（本批零 kill 零触碰）。
- 主进程 T-01 看门狗行为（X1 悬挂为何未被主进程收口）与 V-2 停顿根因需主进程日志，
  登记移交 Batch C。

## 未闭合项

| # | 项 | 三值 | 去向 |
|---|---|---|---|
| 1 | X1/X2 注入复测（收敛 ≤15s+ε + 消融回红） | 未闭合 | Batch C §七-1 |
| 2 | F1 口径校准（CDP 送显帧真值 vs 装饰在场代理） | 未闭合（偏离已登记） | Batch C §七-3 |
| 3 | F2 真环境 fpd / SP4 lt 复核 | 未闭合 | Batch C §七-4 |
| 4 | 主进程 T-01 行为 + V-2 根因 | 当前不可判定（缺主进程日志） | Batch C §七-2 |
| 5 | AgentChat.test.tsx（browser）环境级不可导入 | pre-existing（非本批） | F19 craft 候选①沿用；jsdom 面承载 |

## 接续入口

- 复算命令（全部经 Python subprocess，禁 node 裸调）：
  - 单跑：`python test_reports/f17_r4/f17_r4_vitest_runner.py <label> --project renderer <file…>`
  - RED 两跑：`$env:F17_R4_REDFIRST='1'` + `--testNamePattern RED-FIRST`
  - 浏览器：`--project renderer-browser <file…>`
  - typecheck：`pnpm.cmd run typecheck:node|typecheck:web`（Python subprocess）
- 首读：变更档 + 本 STATUS + `s0402_gate/summary.json`；差异起点 = `_pre_sha256.json`。

## pre-sha256（改前快照）

- `messageThunk.ts` = `1B4D1775E7C0A68D1C0D0C67DA43F2DEE3F38027092A04CF843075A4864CDC96`
- `featureFlags.ts` = `A6EC0A03F66EDA453C6DF083779D7227921060959E6A8741F993988586B3FAA3`
- `AgentSessionMessages.tsx` = `4014F01AE7BE25B0208E5B22BB90BF487570A89E685C45895D2CBCBB5E219DCF`
- 两新文件（turnConvergenceSentinel.ts / frameBudgetSentinel.ts）= 改前不存在（absent）
- 全量见 `_pre_sha256.json`

## 测试命令与结果索引

| 标签 | 命令要点 | 结果 |
|---|---|---|
| t1/t2 | K-d 单测 GREEN / RED | 17 passed / RED 3×AssertionError |
| t3/t4 | F1 单测 GREEN / RED | 10 passed / RED 2×AssertionError |
| t19/t8 | 路径2+F2 GREEN / RED | 32 passed(3 files) / RED 2×AssertionError |
| t16 | 既有 jsdom 簇（thunk+messageStreaming） | 19 files 115 passed |
| t15/t17/t18 | 浏览器子集 / AgentChat solo | 27 passed / pre-existing 复现 |
| t13/t12 | typecheck node+web / web 全量 | 双 exit=0 |
