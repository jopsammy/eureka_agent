# F19 craft 候选报告（入册申请：族实例 `10_机器活测与对账手册.md` §B-增补7）

> 流程：本报告（craft 候选）→ GN-004 审查 → H4 人类批准（**已批**：2026-10-06 人类裁决「批准入册」）→ 追加族实例 §B。
> 纪律：每条带 `作用域标签[实现内通用]` + `证据` + `日期` + `失效条件`（rules-8 §5.6 写入纪律六条）。

## 一、来源 7-E（收口呈报批，9 条）

1. **[实现内通用] 中断续做盘点留痕粒度**（O4）：subagent 会话中断/配额失败续做时，盘点须落到「子任务粒度 + 证据在/不在」而非整体完成度自述。证据：批次2/3 首发 subagent 失联后收尾核验模式（note Task 2 执行记录）；日期 2026-10-05。失效条件：subagent 调度协议内建中断续接盘点时。
2. **[实现内通用] ensureReady 触发 backfill 的无重启构造路径**：渲染层调 `window.api.kernel.ensureReady()` → onReady 再武装 → backfill 触发（`EurekaAgentService.ts` onReady 链）；免重启构造「未 bridged 核窗子会话」采集场景。证据：e6c `backfilled=3+3` 因果链（`e6c_restored_construct.json`）；日期 2026-10-05。失效条件：backfill 触发协议重构。
3. **[实现内通用] CDP `Input.dispatchKeyEvent` 逐字符 trusted 输入法**：单连接、与 tracing 帧轴同采兼容；替代 textarea setter 路径的又一手法。证据：`e6c_case2_calib.json` + `e6c_s8_frames.json` 同采；日期 2026-10-05。失效条件：CDP 协议面变更。
4. **[实现内通用] 共享窗 UI 输入竞争判污法**：并发会话驱动同一 UI 时 trusted 计数可重置、消息可互落他方会话——委派轮判据须 needle（提示词）+ 子会话标题双核验，时滞 needle 未中不得当轮失败。证据：e6b R5/R6 实证；日期 2026-10-05。失效条件：UI 输入面会话隔离机制落地。
5. **[实现内通用] ports 文件 kernel 字段 ≠ 实际核**：配置期望 vs 行为实然——跨实例寻址以行为验证为准。证据：F17 写 4097 实走 4096（e6b 登记）；日期 2026-10-05。失效条件：端口谱强制对账落地。
6. **[实现内通用] 实例替换窗工作法**：owner-PID 边沿守望 + 探针增量 flush + 全部断言按 id 圈定（8-15min 替换窗内完成主批采集的实操配方）。证据：e6b 前批；日期 2026-10-05。失效条件：dev 实例常驻化。
7. **[实现内通用] tracing 并发占用预查**：`Browser.start_tracing` 被他会话占用时报 already started——帧轴采集前查在飞 tracing 或用独立窗。证据：e6b S8 ✗ 根因；日期 2026-10-05。失效条件：CDP tracing 独立会话化。
8. **[实现内通用] 新建会话入口词 =「添加会话」**：非「新建会话/新建」——锚点勘定防失配假红（D-B5-1 族）。证据：e6b/e6c 探针实操；日期 2026-10-05。失效条件：UI 文案变更。
9. **[实现内通用] agent 会话内零进程操作/零 dev 重启；环境脚本只杀自起组件**：按名杀 opencode/node 或按端口杀共享核（4096）= 杀 agent 宿主/客户端（三起「命令自杀」事故实证）；环境编排脚本清场清单须「只含自己拉起的组件」。证据：三起事故登记 + `20261005_模块0_start_dev防自杀修复.md`；日期 2026-10-05。失效条件：agent 运行时与 dev 环境进程空间彻底隔离。

## 二、来源 R2 追修批（变更档 §5.5，2 条）

10. **[实现内通用] 静态布尔假 BlockManager 对 getter 翻转类缺陷零区分力**：假件把 `hasInitialPlaceholder` 实现为静态布尔，掩盖「转换即同步翻转」真语义（`BlockManager.ts:106-108`/`:497`）——涉 BlockManager 状态语义的测试须用真类（最小 deps 构造，blockStateGuard.nullBlockId 先例）。证据：R2 假设 A 诊断（E1 测试未拦根因）+ `SubagentCoverageConsistency.test.ts` 真类复现；日期 2026-10-06。失效条件：BlockManager 测试基建提供官方真类工厂。
11. **[实现内通用] 建块后滞留 activeBlockInfo = stream 收尾 legacy finalize 的污染入口**：终态块建块后须清活跃指向，否则第三方 store-only 写（如 `findBlockIdForCompletion`）命中滞留指向产生状态分叉。证据：R2 假设 B 归因 + 污染入口拆除（subagentCallbacks `:322`）；日期 2026-10-06。失效条件：stream 收尾重构后不再读 activeBlockInfo。

## 三、呈请

GN-004 审查本报告 → 通过后按 H4（已批）追加族实例 `10_机器活测与对账手册.md` §B-增补7（编号接续既有增补序列）。
