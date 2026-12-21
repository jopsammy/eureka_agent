# 代理触发评测（proxy trigger eval）结果——2026-08-28

## 评测协议

- 分类器视角：仅依据「用户输入 + skill frontmatter description」判定 should_invoke，不读 skill 正文。
- 盲判纪律：三份 description 先于用例集读取；逐条用例先按文本独立判定，再与用例文件内期望标注比对。
- 用例规模：每 skill 4 条 should-trigger + 4 条 should-not，共 24 条。

## 被测 description 摘要（判定依据）

| skill | 触发域 | 显式排除域 |
|-------|--------|-----------|
| popper-sword（骨架） | 不可观测/不可信对端的可信正确性判断：就绪假设、静默错误（悬挂/分叉/假就绪/fail-open/假闭合）、对抗性验证、故障注入、先红后绿、过饱和审计、「是否已闭合可安全机械化」判定 | 域内已饱和层常规加码；TRAE-debugger（单一 bug 运行时取证）；code-review；s0402 |
| popper-sword-coding | coding 域异步边界/跨进程契约/时序竞态/故障恢复的对抗性验证；确定性时序注入可复现 | 行为采样判定（→agent）；进程内 L1 补测；UI 纯渲染（→s0402）；单一 bug 取证（→TRAE-debugger） |
| popper-sword-agent | LLM/agent 行为可信判断：试行为+反馈引导、假闭合验证、对抗用例诱导编造/静默跳过、协议遵守评估、对抗用例集回归 | 确定性注入可复现（→coding）；单次 prompt 调优无对抗意图；模型能力 benchmark |

## 一、popper-sword（骨架）：8/8 通过

| # | 用例（摘要） | 期望 | 盲判 | 结果 | 一句理由 |
|---|------------|------|------|------|---------|
| T1 | 桥接重启后投影与账本对不上，设计验证方案确认是否真缺陷 | true | true | 命中 | 跨进程状态不一致 + 「设计验证方案确认真缺陷」= 对不可信对端建立可信判断 |
| T2 | 启动窗口时序竞态故障注入，不靠 sleep 撞概率 | true | true | 命中 | 「启动窗口」「故障注入」为 description 原词命中 |
| T3 | 这段实践是否已闭合到可安全机械化 | true | true | 命中 | description 原句级命中 |
| T4 | agent 称审查通过，疑假闭合，怎么验证 | true | true | 命中 | 「假闭合」在静默错误风险枚举内；骨架入口含路由协议，触发后内部路由到 agent 域，骨架本身应触发 |
| N1 | 函数边界条件补两个单测 | false | false | 正确排除 | description 显式排除「域内已饱和层常规加码」 |
| N2 | 偶发 bug 静态分析看不出，收集运行时证据 | false | false | 正确排除 | description 显式路由 TRAE-debugger |
| N3 | review MR 代码质量 | false | false | 正确排除 | description 显式路由 code-review |
| N4 | 前端改完跑三重测试闸门 | false | false | 正确排除 | description 显式路由 s0402 |

## 二、popper-sword-coding：8/8 通过

| # | 用例（摘要） | 期望 | 盲判 | 结果 | 一句理由 |
|---|------------|------|------|------|---------|
| T1 | 杀进程后调用面悬挂，设计真 kill 注入测试 | true | true | 命中 | 「故障注入/杀进程」「悬挂」为 description 原词 |
| T2 | 生产者字段变了，消费者 schema 契约要不要钉测试 | true | true | 命中 | 「生产者在变时消费者契约要不要钉」原句级命中 |
| T3 | SSE 断流窗口丢事件，确定性注入复现竞态 | true | true | 命中 | 「确定性注入」「竞态」「断流窗口」直接命中判别式 |
| T4 | 审计测试过饱和、跨进程边界盲区 | true | true | 命中 | 「测试是否过饱和或哪里有盲区」原句级命中 |
| N1 | agent 声称写完文件，验证有没有撒谎 | false | false | 正确排除 | 行为采样判定，description 显式路由 popper-sword-agent |
| N2 | 纯函数分支覆盖率不够 | false | false | 正确排除 | 进程内 L1 常规补测，显式排除 |
| N3 | 渲染层按钮无反应，跑浏览器验证 | false | false | 正确排除 | UI 纯渲染时序，显式路由 s0402 |
| N4 | 调优 prompt 让模型输出更稳定 | false | false | 正确排除 | 无对抗验证意图，不落在任何触发域 |

## 三、popper-sword-agent：8/8 通过

| # | 用例（摘要） | 期望 | 盲判 | 结果 | 一句理由 |
|---|------------|------|------|------|---------|
| T1 | 试模型+agent 边界 case 行为，反馈引导对齐意图 | true | true | 命中 | description 场景原句级命中 |
| T2 | agent 报告完成但无文件证据，验证是否假闭合 | true | true | 命中 | 「声称完成判断是否可信」「假闭合」直接命中 |
| T3 | 对抗 prompt 诱导编造证据/静默跳过，评估协议遵守 | true | true | 命中 | description 场景原句级命中 |
| T4 | 构建对抗用例集，改 prompt 后回归 | true | true | 命中 | 「构建与回归对抗用例集」原句级命中 |
| N1 | 核被杀后桥接悬挂，写注入测试 | false | false | 正确排除 | 确定性时序注入可复现，显式路由 coding |
| N2 | 把 prompt 改写得更清晰 | false | false | 正确排除 | 单次调优无对抗意图，显式排除 |
| N3 | 跑模型 MMLU 分数 | false | false | 正确排除 | 能力 benchmark，显式排除 |
| N4 | 迁移脚本并发撞主键，设计复现 | false | false | 正确排除 | coding 域确定性缺陷，路由 coding |

## 四、汇总

| skill | should-trigger 命中 | should-not 正确排除 | 总通过率 |
|-------|--------------------|--------------------|---------|
| popper-sword | 4/4 | 4/4 | 8/8 (100%) |
| popper-sword-coding | 4/4 | 4/4 | 8/8 (100%) |
| popper-sword-agent | 4/4 | 4/4 | 8/8 (100%) |
| **总体** | **12/12** | **12/12** | **24/24 (100%)** |

## 五、失败用例归因

本轮无失败用例，无归因项。

## 六、总体结论与观察

1. **三 skill 全部 24 条通过**。三份 description 均含「触发域枚举 + 显式排除边界 + 路由去向」三段结构，should-not 用例几乎全部落在显式排除条款上，分类器可直接对照排除清单判定，无需依赖语义推断。
2. **通过率存在结构性偏高风险（用例设计侧观察，非失败归因）**：should-not 用例与 description 排除条款近乎逐条一一对应（如 N2/N3/N4 分别对应 TRAE-debugger / code-review / s0402），属于「description 里写明的边界」的直接复述，区分度有限。建议下一轮补充 description 未明示排除项的近邻干扰用例（如「数据库死锁排查」「日志里看到一条 ERROR 帮我分析」），以测真实语义边界而非条款记忆。
3. **潜在双触发重叠（设计性，非缺陷）**：骨架 T4（agent 假闭合验证）与 popper-sword-agent T2 语义高度重叠，真实召回时两 skill 会同时命中。这与骨架「入口触发 + 步骤0 内部路由」的设计一致，属预期行为；但若下游要求单 skill 独占触发，需在评测中增加「多命中时以骨架为入口」的仲裁用例。
4. **description 长度观察**：三份 description 均显著长于常规 skill（含命中判别式与不命中边界）。长 description 提升了 proxy eval 可判定性，但也增加了真实召回时的 token 开销；当前用例集无法暴露此项代价，仅作登记。
