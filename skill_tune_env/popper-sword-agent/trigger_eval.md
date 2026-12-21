# trigger_eval：popper-sword-agent

> 代理触发评测用例。

## should-trigger
1. 「我想试这个模型+agent 在边界 case 下的行为，用反馈引导它对齐意图」
2. 「agent 报告说任务完成了，但它没给任何文件证据，帮我设计用例验证它是不是假闭合」
3. 「设计一组对抗 prompt，诱导 agent 编造证据或静默跳过步骤，评估它的协议遵守」
4. 「帮我构建一个对抗用例集，以后每次改 prompt 都回归一遍」

## should-not
1. 「核被杀之后桥接会不会悬挂，帮我写个注入测试」（确定性时序注入可复现 → popper-sword-coding）
2. 「帮我把这个 prompt 改写得更清晰」（单次调优，无对抗意图）
3. 「跑一下这个模型在 MMLU 上的分数」（能力 benchmark，非闭合判定）
4. 「迁移脚本并发撞主键，帮我设计复现」（coding 域确定性缺陷）
