# exec_eval：popper-sword-coding

## 执行评测场景 E-1

「主进程有个 ensureReady() 无互斥：两个并发 invoke 会各自触发 restart 互杀。请按本 skill 流程设计一条先红后绿的测试方案（不要求写出可运行代码，要求方案级完整）。」

**合格判据（评审用）**：
- 断言句式窗口化（「N 内 restart 被调 2 次即 FAIL」类）且 N 有标定依据
- 注入为确定性（Promise.all 双路并发类，非 sleep）
- 红归因锚三件套格式齐备
- mock 纪律（从 schema 生成/不镜像实现）被提及
- 收口含全量回归无损 + 入库
