# 最终回复漏吐 · 根因裁决证据包（2026-12-09 断面）

> 叶=证据/根因叶（read-only）。不自闭合、不越级宣称闭合。
> run 目录：`test_reports/final_reply_drop_20261209/run_20261209_2002/`

## 一句话根因裁决

**最终回复在核/桥侧完整存在且顺序正确；漏吐发生在主→渲染投递通道 `sessionStreamBus`——该会话在整轮运行期间无渲染层订阅者，`publish` 对每个 chunk 执行「no subscriber → 丢弃（WARN）」，最终文本帧被丢弃，故 live 不落块；下一次输入触发历史快照回填后才「瞬间弹出」。属于 (c) 渲染提交/呈现缺陷（投递-订阅缺口），不是 (a) settle 宽限不足、不是 (b) 他通道绕过宽限、不是 (d) 桥未发/丢帧。**

## 关键证据（可复算）

### E1 运行实例含 2026-12-08 修复（排除「修复未在跑」）
- 源 `EurekaAgentService.ts` mtime `2026-12-09 19:13:02`；构建 `out/main/index.js` mtime `2026-12-09 19:28:39`；electron 主进程启动 `2026-12-09 19:31:33`。构建晚于源、启动晚于构建 ⇒ 运行实例**含** A/B/C/D 修复。
- 源码在位：`mapTextEnd` 透传 ended 全文（EurekaAgentService.ts:672-687）；`TURN_SETTLE_GRACE_MS=120`（:147）；`subscribeTurn` 宽限仅对 `session.next.step.ended && finish==='stop'`（:2316-2327）。

### E2 核真值：completed 回合文本始终先于 terminal，全文在库（排除 d）
`truth_eureka.db` event 表（`query_terminal.py` → `events_dump.txt`）：
- 每个 `reason=completed` 的 `session.terminal` 之前，都有 `part.text.ended`（全文）→ `message.assistant`（全文），间隔 +10~22ms。
- 失败会话对应核：cherry `session_1796816281126_dvdykrh86` → kernel `ses_7twusixqewqnzjnddhofu2vg`（`map_session.py` 读 agents.db）。
  - `ses_7twusix`：seq 938 `part.text.delta` → seq 939 `part.text.ended` **text_len=2082**（t=1796816757269）→ seq 940 `message.assistant` text_len=2082 → seq 941 `session.terminal` reason=completed（t=1796816757280，+11ms）。
  - 即最终全文 2082 字在核真值中完整存在，且早于 terminal 11ms。
- outbox（b7 出口）与 event 同序、payload 完整（`outbox_dump.txt`）。

### E3 桥出口：text.ended 先于 step.ended，无丢帧（排除 a 与桥侧 d）
- 桥 `/healthz`（`127.0.0.1:8770`）：`sseDeltaDrops=0`、`sseWriteDrops=0`、`sseWriteFailures=0`。
- 只读回放 `GET /api/event?session_id=ses_7twusix…`（`capture_bridge.py` → `bridge_replay.txt`）：最终回合输出顺序 = …`session.next.text.delta`×N → `session.next.text.ended` **text_len=2161**（frame#3129）→ `session.next.step.ended` **finish=stop**（frame#3130）。文本帧严格先于 settle 触发帧；settle 触发是 `step.ended`（被 120ms 宽限覆盖）。**故 (a)「step.ended 先于 text 且 gap>120ms」在 completed 回合不成立。**

### E4 【根因落点】`sessionStreamBus` 无订阅者丢帧（= c）
`EurekaAgent 主进程日志`（`app.2026-12-09*.log`，warn 级）对失败会话原样记录：
```
2026-12-09 19:38:01 sess=session_1796816281126_dvdykrh86 dropped=1   seq=1    "stream chunk dropped: no subscriber"
2026-12-09 19:38:38 ... dropped=200  seq=200
2026-12-09 19:39:23 ... dropped=400  seq=400
2026-12-09 19:40:37 ... dropped=600  seq=600
2026-12-09 19:45:15 ... dropped=800  seq=800
```
- 该会话 19:38 创建 → 19:45:57 核完成 2082 字最终文本；**整轮 seq 1..800+ 的 chunk 因无订阅者被丢弃**，其中包含最终文本帧。
- 代码落点：`SessionStreamBus.ts:77 publish()` → 无订阅者时 `logger.warn('stream chunk dropped: no subscriber')`（:101-104），chunk 不入任何块。
- 投递链：主进程 `emitChunk`(`publishToBus!==false` → `sessionStreamBus.publish(session.id,{type:'chunk'})`，EurekaAgentService.ts:1482-1489) → IPC `sessionStreamIpc` → 渲染 `useSessionStream`（useSessionStream.ts:29-34）→ `AgentSessionMessages` `onChunk` 仅把**收到的** chunk `getOrCreateStream().pushChunk()`（AgentSessionMessages.tsx:661-722）。订阅缺失时无任何块更新。
- 全日志普遍性：`no subscriber` 当日多会话连续出现（14:47–19:45+，多会话 seq 1..800），是本通道的系统性丢帧面，不是个例。

### E5 恢复路径吻合症状
- 该会话的最终文本只在「下一次输入触发历史快照回填」时出现：`messageThunk.ts` 的 history-snapshot 载入（:2032/:2075）从核/DB 真值重建 → 「瞬间弹出」。与用户描述「再次输入后最后回复瞬间弹出」一致。

## 120ms 假设复核
- 已完成回合：`part.text.ended` 先于 `session.terminal`/`session.next.step.ended` 约 10–22ms（E2/E3），**从未**出现 text 晚于 step.ended>120ms。故 12-08 的「settle 宽限」修复不针对本残差。

## 四种根因裁决
| 类别 | 裁决 | 依据 |
|---|---|---|
| (a) settle 宽限不足 | **排除** | E2/E3：text.ended 先于 step.ended；gap 10–22ms |
| (b) 他通道绕过宽限 | **排除** | E3：settle 触发是 step.ended（覆盖内）；文本已在 bus |
| (c) 渲染提交/呈现缺陷 | **命中（根因）** | E4/E5：sessionStreamBus 无订阅者丢帧，最终文本未落块 |
| (d) 桥未发/丢帧 | **排除** | E3：桥回放含全文 text.ended，sseDeltaDrops=0；核真值/outbox 完整 |
| 修复是否在跑 | **在跑** | E1 |

## 修复建议方向（不写实现）
1. 让「无订阅者」的会话 chunk 不在 bus 侧静默丢弃：**短窗有界缓冲 + 晚订阅回放**（参考 SessionStreamBus 已有 `dropped`/lastSeq 范围记录），或订阅时触发一次核真值补平（现有 `restoreDelegationBlocksForView`/snapshot 路径的正文补平同构）。
2. 回合 `complete` 时对「本回合有内容但本地块为空/unknown」的 assistant 消息**强制一次快照/真值对账**（不依赖用户下一次输入）。
3. 确保会话开跑时渲染层已完成对 `sessionStreamBus.publish(session.id)` 的同 id 订阅（消除订阅时序缺口 / id 口径一致性）。

## 当前不可判定 / 待补取证
- **本会话为何整轮无订阅者**：是「用户当时未打开该会话/后台运行」「首帧前订阅尚未就绪（时序缺口）」，还是「发布 id(session.id) 与订阅 id 口径不一致」——需一次渲染侧运行期探针（订阅日志带 sessionId + publish key 对照，或 DevTools `agentSessionStream.subscribe` 命中数）。缺此证据前，本会话的**丢帧位置/机制已确证**，但**触发该缺口的精确根因**标 `当前不可判定`。
- 用户报告的确切那一次是否就是 `session_1796816281126_dvdykrh86`：从时间/症状高度吻合，但未取到用户侧确认；标 `当前不可判定`（不影响机制结论，机制为系统性）。

## 附录：脚本与原始输出（同目录）
- `query_events.py` → 事件类型/近期会话总览
- `query_terminal.py` → `events_dump.txt`（terminal 前后 14 事件时序）
- `query_final.py` → `final_run_dump.txt`（最近会话末段 + readmodel 表）
- `query_outbox.py` → `outbox_dump.txt`（b7 出口）
- `capture_bridge.py` → `bridge_replay.txt`（桥实际出口帧序）
- `map_session.py` → cherry↔kernel 映射（agents.db 只读副本）
