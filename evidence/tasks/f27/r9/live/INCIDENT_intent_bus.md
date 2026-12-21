# LIVE INCIDENT 01 · intent 帧在 GUI eureka 会话不可达（R9 V2b 阻断）

- 时间：2026-10-27 19:27–19:40（本地）
- 实例：dev-14（5187/9347/23347）
- 性质：**产品缺陷**（R9-1 预委派 intent 投递路径），非探针缺陷；另有 1 个探针缺陷（已修）
- 处置：**停 live → 退出冻结窗口 → 修（主进程）→ 单测 + 红先证 → G-T2b 复审 → 重启 dev-14 → 重跑受影响序列**

## 一、现象

V2a 标定（第一次有效跑）通过相位观测：`preparing@816ms → working@9379ms → idle@46155ms`，
真实节点首现 9500.7ms（新 child），ghost 未出现（快速路径，符合预期）。
但两处异常：

1. `window.__R9_INTENT_TIMINGS__` **全程不存在**（`ring_present=false`）⇒ `intent→start` / `start→DOM` P50/P95 全 null。
2. 该轮真实委派已发生（`/v1` 与主日志均有 child 创建），说明「无 intent」不是「无委派」。

## 二、根因（实体证据）

1. **GUI eureka 会话以 `publishToBus:false` 创建**：
   `SessionMessageService.ts:201-204` `new ServiceCtor({ publishToBus: false })`（注释：经 ReadableStream 走 HTTP SSE，防双渲染）。
2. **turn 路径 `emitChunk` 受该开关抑制**：
   `EurekaAgentService.ts:1161-1178`（修前）`if (this.options.publishToBus !== false || isU6SignalPart)` → intent raw part 不 publish 到 `sessionStreamBus`。
3. **SSE 路径不消费未知 raw part**：`SessionMessageService` 只 `controller.enqueue(chunk)`；渲染层 adapter 对未知 raw part 走 default（同 U6 carve-out 注释：`EurekaAgentService.ts:1164-1170` 已记载该失效模式）。
4. **relay 路径在活动 turn 被跳过**：主日志 `[probe] SKIPPED(active-turn)`（consumer=relay），turn-listener 才 delivered ⇒ relay 的 intent publish 分支（`:3398`）不覆盖 turn 内。
5. **渲染层桥只旁听 bus**：`useClusterIntentBridge.ts` 仅 `window.api.agentSessionStream.onChunk`（bus IPC），故收不到 SSE-only 的 intent。
6. 服务端源码核对：vite 已服务最新桥代码（`/src/pages/agents/hooks/useClusterIntentBridge.ts` 含 `__R9_INTENT_TIMINGS__` / `recordFrameTiming`）⇒ 不是 HMR/缓存问题。

⇒ **结论：GUI 会话形态下，`subagent-intent` / `subagent-intent-cancelled` 永远到不了渲染层 ⇒ ghost 不可能出现（V2b 六例全阻断）。**

## 三、修复（主进程 carve-out，U6 同款先例）

- `EurekaAgentService.ts`：
  - 新增 `SUBAGENT_INTENT_PART_TYPES` / `isSubagentIntentPart(chunk)` / `shouldPublishChunkToBus(publishToBus, chunk)`；
  - `emitChunk` 条件改为 `publishToBus !== false || isU6SignalPart || isSubagentIntentPart(chunk)`。
- 语义：intent/cancel 为**非文本**帧，SSE 路径不消费，推 bus 无双渲染风险；文本 chunk 仍严格抑制（既有语义不变）。
- 单测：`EurekaAgentService.R9Intent.test.ts` 新增 2 例（publishToBus=false 下 text 抑制 / intent·cancel·U6 放行；true/undefined 全放行 + guard），**13/13 rc=0**；含反事实断言。

## 四、探针缺陷（另计，已在 probes 修）

`v2a_calibration.py` live 首跑 `NameError: t0_perf`（采样轴基准未定义）⇒ 探针失败，非产品红。
修复：`t0_perf = probe_perf`（采样轴 = probe_start；注入时刻另有 `injected_at_rel_ms`）。
`py_compile rc=0`；`--selftest-judge` 7/7 ok。

## 五、影响与重跑范围

| 项 | 影响 | 处置 |
|---|---|---|
| V2a 相位（preparing/working/idle） | 已取得有效绿（相位源修复有效） | 修复后**重跑**以补 timings（旧结果保留为「相位有效、timings 不可用」） |
| V2b 6 例 | 全部依赖 intent/ghost | 修复 + 复审后重跑 |
| V3 / V4 | 未跑 | 受同一窗口/门约束，按序执行 |
| prelive gate | 修复后主进程需重启 ⇒ 指纹变化 | 重启后**重新**受控 reload + gate |

## 六、纪律声明

- 本 incident 发生在 live 窗口内；按主线程指令：**停 live → 退出冻结窗口 → 修 → G-T2b（或等价 GN-004 复审）→ 重跑受影响序列**。
- 未改 `public/**` / `.trae/rules/**` / 根 AGENTS；未动 baseline（5173/9333/23333）与共享核/桥（4096/8770）。
- 重启仅针对 dev-14（launcher 23992 子树 / 三口 owner），不按进程名树杀。
