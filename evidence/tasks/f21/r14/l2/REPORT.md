# F21 R14 Lane2 案5「回合中断复现」调查报告（≤800字）

**结论：D_self 误结算已复现（受控等值）；根因 = (c) 核真值未参与结算——D_self 对「核 busy」盲区 + 探针瞬断误 latch 重连证据。**

## 一、哨兵机制摘要
「通道重连」触发源 = 哨兵自身轮询（唯一调用者，栈已实证）：`startTurnSentinel`（messageThunk:1120 SSE 路径）→ `tick()` 每 5s → `probeKernelBusyFromBridge` GET `{桥}/api/session/status`；某拍不可达置 `bridgeDownSince`，其后再可达即置 `reconnectAt`（sentinel:271-277）——**单次瞬断+恢复即完成 latch**。D_self（sentinel:280-287）条件：有执行证据 ∧ `now-reconnectAt≥15s` ∧ `lastEventAt≤reconnectAt` ∧ 仍 processing；**不查核 busy**。15s 窗起算=恢复拍；事件到达即永久失效（须再 latch）。`fallback`（messageThunk:1126-1128）→onError→消息 ERROR+错误块+可重试。与 R12-B 关系：R12-B 治的是 channel 路径 D_div（补产流）——本漏点是 SSE 路径 D_self；R12-B 的「无绑定核真值对账」不生效（有绑定），「迟到终态清理」未覆盖 SSE 路径。

## 二、人类实例时间线（磁盘实证）
- 12:14:52 发消息；核回合 12:14:52→12:21:45（7 分钟，步 msg_1292cadd5 于 12:15:56→12:17:58 等 2 个委派子代理）。
- 主会话流 12:16:10（子代理帧）后静默 54s；桥侧 12:16:20-33 请求风暴（大量 500/abort）。
- **12:17:04.154 落错误块**（D_self 文案，store 实证）；fire 时 tryResume 未拉 message 投影=探核 busy 即 fallback；**核当时仍 busy**（步完成于 12:17:58）。
- 12:19:52 主进程 90s 看门狗对账「completed」→ 12:19:54 M7 合成 finish→消息 success；错误块残留（至今可见）。

## 三、复现结果
- **α（回合中注入重连）:HIT**。v7（13:13:18 新回合 sleep70；13:13:37 注入 探针拒绝→合成恢复→busy）：13:13:59 落 D_self 错误块，**同刻核 busy=[ses_ed6b0fb06ffe]**；核 13:14:30 正常完成；消息终态 success+错误块残留。与人类实例形态全同。
- β（回合后注入）:负对照通过——哨兵已收兵，注入不被消费、无新错误块。
- γ（重连后事件应续传）：否证——静默是「主会话确无部件产出」的合法静默（核 DB 实证），事件恢复后正常续传，无订阅割裂。
- 器械自检：注入被消费计数=1；错误块文本逐字一致。补充：今日环境哨兵探针 8/8 未完整成功（6×TimeoutError+2×仅头 200）——自然复现窗口难遇「瞬断→成功」对，故用受控等值注入（探针面同路径）。

## 四、根因判定
**(c)**（非 a/b）。(a) 否：回合活跃且 β 证明收兵正确；(b) 否：无事件丢失。缺陷链：瞬断→单拍 latch 重连→长合法静默≥15s→busy 盲区下 fire→结算器把 busy 也当「断”→落「中断」。

## 五、修复预案
1. **主修**（sentinel:280-287）：D_self 加核 idle 前置（同 D_div 口径：`reachable∧!busyIds.includes(sid)`）；busy⇒不结算，交协调器/看门狗。
2. **次修**（messageThunk:1130-1144/3118-3158）：tryResumeOnSentinel 回报 attribution；busy⇒不 fallback（继续 processing）。
3. **加固**（sentinel:271-277）：latch 需瞬断持续≥1 拍（防单 blip）。
4. **残留清理**：SSE 路径补 R12 案2(c) 同款（迟到终态后移除 TurnConvergenceError 块）。
红先证：①单测「重连+15s+核 busy⇒不收敛」（现 G-D_self:157-175 恰把缺陷当预期，须拆分）；②messageThunk 集成「busy⇒不落错误块」；③回归 D_self idle 正例仍绿。

## 六、未闭合项
①「多次出现」仅坐实 1 块（余者或被切会话清理），机制可多次复现；②修复未实施（守令）；③环境侧 /api/session/status 十几次/秒外源洪峰+桥饱和（探针全超时）建议另案。
