# F702 面-D · B5/G20 渲染物化组（B5G20）— 根因定位 / 闸门包

> run-scoped: `test_reports/f702/f/f1fix/run-20261127T002331Z/`
> 角色：面-D 下中层 · B5/G20 渲染修复组（group lead） · 人类 2026-11-26 裁 A（扩大面-D 写面，面-D 修）
> 通道：通道 A（既有 D5 帧级/store 证据）+ 只读取证（F1 app.log + kernel truth DB）；**本组未新起 dev/核/桥，未跑 live**
> 结论：**W 组（renderer 侧）无可闭合修复；缺陷根因在面-B（主进程 turn 生命周期 + 桥 A3 投递）⇒ 停手返回闸门包**。四值：`BLOCKED(upstream_face_B)`（未进入 W 组可闭合路径，不写成产品红/绿）。

## 一、先证伪「renderer 物化缺口」（通道 A，既有独立证据）

| 断言 | 证据 | 结果 |
|---|---|---|
| A3 映射帧送达后，renderer 把 `text-start/delta/end` 物化为 `MAIN_TEXT` 且内容非空 | `test_reports/f702/d/d5/run-20261126T041422Z/p1_frames/green_store_renderer.txt`（真 `setupChannelStream`→`AiSdkToChunkAdapter`→`BlockManager`→redux，`Hello`，无 unknown 承载正文） | **PASS** |
| 同上 + 真核 live 事件流等价 | 同 run `p2_live/green_live_store_renderer.txt`（真核→桥 A3→真 EAS→真 store，marker 命中） | **PASS** |
| 红先证（判据非恒真） | 同 run `p1_frames/red_raw_vitest.txt`（喂 A3 前原始 `part.text*` → 4 failed）+ `red_first.md` | **RED 成立 / GREEN 通过** |
| callbacks 文本链路（MAIN_TEXT status=success + message success） | `streamCallback.integration.test.ts:404`（complete text streaming flow） | **PASS（既有）** |

⇒ 「`message.assistant`/`part.text` 在 renderer 被映射成 unknown 空块」**不是 renderer 代码缺 case**；`UNKNOWN` 只是上游文本帧未到达时残留的占位块（`baseCallbacks.onLLMResponseCreated`，`AgentSessionMessages.tsx:840` 主动隐藏它＝空气泡抑制，行为正确）。

## 二、F1 live 现场只读取证（决定性）

设备：dev-13（隔离）app 日志 + 该实例 kernel truth DB；探针会话 `cherry=session_1795706245919_yxxdjy652` ↔ `kernel=ses_2orkcko22mq3u2c22bi7up76`。

逐环（探针 turn 1 / turn 3）：

| seq | kernel truth DB 有 | 主进程 `Eureka kernel event` 收到 | 判定 |
|---|---|---|---|
| 1 message.user | ✅ | ✅ | — |
| 2 session.status(busy) | ✅ | ✅ | — |
| 3 message.assistant(tool) / 4 tool.call / 5 tool.result | ✅ | ✅ | — |
| 6 message.assistant(text) / 7 **part.text** | ✅ | ✅（turn1） | A3 正常 |
| 8 **session.terminal** | ✅ | 主进程未见 `session.terminal`，见 `session.idle`（compat） | 见 §三(1) |
| turn3 seq11–13 tool 帧 | ✅ | ✅ | — |
| turn3 seq14 message.assistant(text) | ✅ | ✅ | — |
| turn3 seq15 **part.text** | ✅ | ❌ **缺失** | **A3/桥投递丢失** |
| turn3 seq16 session.terminal | ✅ | 主进程仅见 `session.status(idle)` | 见 §三(1) |

时间线（app.log，探针会话）：
- turn1：`23:17:30` 收到 `part.text` + `session.next.text.started/delta/ended` + `session.idle`；**`session.idle` 未被 `isTurnComplete` 识别** ⇒ 直到 `23:17:38` 的 `session.status(idle)` 才 `Eureka stream finished`（滞后 ~8s）。
- turn3：`23:17:47–48` 仅 tool 帧 + `message.assistant` + `session.status`；**`part.text` / `session.next.text.*` 主进程全缺** ⇒ renderer 收不到文本，残留 UNKNOWN 空块；turn3 `totalAsstText` 停在 turn1 的 77。
- turn2：`F1S2-…-02` 在 kernel truth DB **不存在**（prompt 未入核）——turn1 未 settle 时注入被输入口/加载态吞掉（并叠加 `23:17:22–26` prokaryon 短暂 down 窗口）。

## 三、根因（面-B，两个必改点）

1. **H2「completion 不 settle」= 主进程 `isTurnComplete` 缺 compat terminal 识别**
   - 代码：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:2372 isTurnComplete` 只认 `session.next.step.ended/failed` 与 `session.status(idle)`。
   - 但 TX-MAP/A3 落地后，`session.terminal` 被 adapter 投影为 **terminal-bearing compat `session.idle`**（`u0_kernel_adapter.py:3358/3365` → `_map_terminal_compat`），桥 BP3 校验后原样投递；主进程 `mapTextStreamPart` 与 `isTurnComplete` 都不认 `session.idle`。
   - 证据：turn1 `session.idle` 于 `23:17:30` 到达却未 settle，`23:17:38` `session.status(idle)` 才 settle。
   - **必改**：`isTurnComplete` 增认 terminal-bearing `session.idle`（`terminal`/`terminal_seq`/`confirmed_at` 等标记，与 `EurekaAgentService.ts:4347–4359` 既有 mirror 判据同源）与 canonical `session.status` `state/status==='terminal'`。**属 D5/面-B，不在 W 组写面。**

2. **H1「assistant 文本空 / turn3 无文本」= 桥 A3/BP3 投递在复用 run 上丢失 `part.text`**
   - 代码：`modules/模块0_核适配层/u0_http_bridge.py:3000 _DurableTextMapper.map` 仅在 `_bp3_forward` 为真时执行（`:8596–8603`）；turn3 的 `part.text`（seq15）在 kernel truth DB 存在但主进程未收。
   - 高度可疑面：BP4 run 起点（`_bp4_run_start_seq_*`）在会话复用/新 run 时未推进，导致 BP3 `_post_terminal_gate` 把新 run 的文本帧当「post-terminal」抑制；或 compat 流中 terminal/status 先于 durable 文本到达 ⇒ A3 文本被 post-terminal 门吞。**属 A3/A2/BP3/BP4（面-B），不在 W 组写面。**
   - 需面-B 用桥级 live 插桩（`_is_durable_text_event` → `text_mapper.map` → `_bp3_forward`/`_post_terminal_gate` 三处）取证并修：run-scope 正确推进 + 文本帧按 seq 保序/不被 terminal 先行抑制；可选：`message.assistant(text)` 作为 `part.text` 缺失时的兜底映射（topology D5 判据已列 `message.assistant`）。

（附）`23:17:22–26` prokaryon down 为独立可用性事件，放大 turn2/turn3 失败；不属 W 组、不属本次根因主线。

## 四、为什么不在 W 组内修（边界）

- W 组写面 = `AiSdkToChunkAdapter.ts` + `AgentSessionMessages.tsx`（+ 文本链测试）。两者在「帧已到达」前提下均正确（§一）。
- 文本帧**根本未到** renderer（§二），renderer 无输入可物化；补 case 无法产生数据。
- settle 由主进程 `isTurnComplete` 决定，renderer 拿不到 `session.idle`（未映射为 chunk）。
- 任何 renderer 侧「从历史回补」属局部补丁（掩盖上游丢失、且需 `messageThunk`/主进程配合），按 `AGENTS §4.11` 须人类裁决，不擅自做。

## 五、物质化结论 / 选项（呈面-B + 上级）

- **选项 A（最小、推荐）**：面-B 修 `isTurnComplete` 识别 terminal-bearing `session.idle`/canonical terminal。→ 解 H2，并缩短 settle 以减少「注入被吞」。
- **选项 B（H1 根治）**：面-B 修 A3/BP3 在 run 复用下的文本投递（run-scope 推进 + 文本帧保序/不被 post-terminal 吞；`message.assistant` 兜底）。
- **选项 C（防御纵深，需人类裁）**：settle 后由 renderer 触发一次 `loadAgentSessionMessagesThunk` 从核真相回补（历史链 `kernelMessagesToPersisted` 已把 `part.text`→`main_text`）。可作 A/B 落地前的可见性补丁，但按 §4.11 需人类批准，且不替代 A/B。
- 之后 F1 以 **settle-aware 串行注入** 重跑 n=21（等每 turn `loading=false` + assistant `status=success`）。

## 六、纪律 / 清理

- 未启动任何 dev/核/桥/浏览器；未领用 offset；未触碰共享核/桥/他人实例/人类 Cherry。
- 单次只读命令均在时限内；无死循环/无子进程。
- 四值不压扁：本组产出 = `BLOCKED(upstream_face_B)`（根因跨面-B，未进入 W 组可闭合路径）；不写 PASS/FAIL。

## 七、三段交接

- **(1) 工程过程**：加载 G0+mdlt-machinery → 读 F1 证据/面锚点/写面 → 远端代码定位（adapter/callbacks/EAS/bridge A3/BP3/GES）→ 只读取证 dev-13 app.log + truth DB → 证伪 renderer 缺口（既有 D5 通道 A + live）。
- **(2) 交接状态**：本组 = `BLOCKED(upstream_face_B)`；W 组**零文件改动**；闸门包已具（必改点 + 选项 + 证据）。
- **(3) 最终结果**：H2 根因 = `isTurnComplete` 缺 terminal `session.idle`；H1 根因 = 桥 A3/BP3 文本投递在复用 run 丢失 `part.text`。均属面-B。
