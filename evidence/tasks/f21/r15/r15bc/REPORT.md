# F21 R15 lane R15BC 证据汇总：主进程渲染链修复（C 案主侧）+ §5.5 扫描洪泛环破除（B 案）

> 执行 = 2026-10-11 17:0x~17:3x · 变更档 = `.trae/documents/20261011_模块8_R15BC_主进程渲染链与扫描环修复.md` · 全链路 node 经 Python subprocess、无窗、单跑 ≤90s（§4.16）。

## 一、改动面与快照

| 文件 | 改前 SHA256 | 改后 SHA256 | 快照 |
|---|---|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | `5A6206F6…F7E3816` | `BFBE4A8C…F188C7F6` | `snapshots_before/` / `snapshots_after/` |
| `…/channels/SessionStreamBus.ts` | `15EF7DE1…5D4D29F9` | `71E08773…A70318096204` | 同上 |
| `…/channels/ChannelMessageHandler.ts` | `E92417F7…7A7C407F5` | `17C6D013…93EE6D389`（仅注释） | 同上 |

新增测试：`services/__tests__/EurekaAgentService.r15bc.test.ts`（15 例）、`channels/__tests__/SessionStreamBus.r15.test.ts`（5 例）。

## 二、红先证（两跑制；RED=改前代码）

- RED（`red_prefix_r15bc_v2.txt`，预修代码）：**13 failed / 7 passed**（20 例）。红锚逐条：
  - C-1 直接判：incident 形态→`'completed'`（期望 `'busy'`）×2；C-1 集成（subscribeTurn 直驱）：看门狗首窗即 `'settled'`（期望 `'pending'`）。
  - C-2：`takeDropRecord/peekDropRecord/onDrop is not a function`（bus 5 例全红）。
  - B-1：失败后第二次重查走真查 → `ok:true succeeded`（期望负缓存 `KERNEL_UNREACHABLE`）；B-单飞：同子并发 gov 命中 2（期望 1）；B-busy 单飞：busy 命中 2（期望 1）；B-warn：同窗 3 次调用 3 行 warn（期望 1）。
- GREEN（`green_r15bc_final.txt`，最终代码）：**20 passed / 0 failed**（护栏 = TTL 到期恢复 / 越权不经缓存 / 成功不入缓存 / 末条 stop 收口 / 旧投影兜底 / 降序数组 / stalled）。

## 三、回归（A/B 对照；BEFORE=改前快照，AFTER=改后）

| 批 | 套件 | BEFORE | AFTER | 差异 |
|---|---|---|---|---|
| 1 | terminalFrame + actorGate + e3IdSpace + subagentControl | 13F/28P | 13F/28P | **0**（`reg1_BEFORE_ab.txt` vs `reg1_terminal_actor_e3.txt`；最终态复跑 `reg_final_batch1_f19e2.txt` 同集） |
| 2 | EurekaAgentService.timing（32 例） | 24F/8P | 24F/8P | **0**（`check_timing_baseline.txt` vs `reg2_timing_after_v2.txt`；期间曾见 T-13 因负缓存拍数 10→1 翻转，已修：停止确认轮询 `bypassNegativeCache`） |
| 3 | b8Coalesce + c13ShortCircuit + w2BusyPush + w1PreflightDedup + kernelMirror + kernelMirrorRetry + b6_6StopRetry | 37F*/15P | 37F*/15P | **0**（`reg3_BEFORE_ab.txt` vs `reg3_busy_batch.txt`） |
| 4 | delegationBackfill + f19r4 + subagentRestoredReplay + saveAllOrder + subagentTreeRecursion + e1e2 + governance + blockOrderChunks + getHistoryEnvelope + identityPassthrough + u6AwaitingPersistence + upcProjection + subagentTree + preloadActorForward | 38F/60P | 38F/60P | **0**（`reg4_BEFORE_ab.txt` vs `reg4_eureka_rest.txt`） |
| 5 | channels 全目录（7 文件 54 例） | 18F/36P | 18F/36P | **0**（`reg5_BEFORE_ab.txt` vs `reg5_channels.txt`；ChannelManager/ChannelMessageHandler 为 `vi.mocked` 测试侧 API 退化） |
| + | f19e2（9 例） | 5F/4P | 5F/4P | **0**（`check_f19e2.txt` vs `reg_final_batch1_f19e2.txt`） |

\* 标题集提取口径含告警回声，以「BEFORE/AFTER 集合对称差 0」为准（A/B 逐例同集验证）。

**前置环境退化登记（非本批因果，A/B 已证）**：本机 vitest 环境存在 invoke 族 full-flow 退化（`EurekaAgentService.timing.test.ts` 改前即 24/32 败、T-01 三例 messageFetches=0；`sessionService` 映射 mock 旁路；`vi.mocked` API 退化）——与 R14A 登记的「R13B dist 重建 + rolldown-vite mock 旁路族」同源。本批新用例据此不依赖 invoke（C-1 集成经 `subscribeTurn` 直驱；B 案用核 id 直通形态）。诊断过程见 `scratch_debug.txt`（临时诊断文件 `_scratch_r15bc_debug.test.ts` 已删除）。

## 四、暴露给渲染层的丢帧信号接口（供另一 lane 消费；变更档 §二-C 同文）

| 接口 | 形态 | 说明 |
|---|---|---|
| `sessionStreamBus.takeDropRecord(sessionId)` | `SessionStreamDropRecord \| null`（读+清） | 重挂载强拉核快照前调用；非 null = 离开期间丢帧 |
| `sessionStreamBus.peekDropRecord(sessionId)` | 同上（只读） | 诊断/观测 |
| `sessionStreamBus.onDrop(listener)` / `STREAM_DROP_ALERT_CHANNEL='$stream-drop-alert'` | 订阅句柄；载荷快照 | 实时告警（本批已接线 → `sessionRelay.markDirty(alert.sessionId)`） |
| `AgentSessionStream_IsSessionDirty`（既有 IPC） | `{dirty}` | 丢帧强制置脏后即得「需强拉」信号（**渲染侧 pull 动作 = 另一 lane**） |
| `SessionStreamDropRecord` | `{sessionId, dropped, firstDroppedAtMs, lastDroppedAtMs, lastSeq, lastType}` | 丢帧范围口径 |

## 五、未闭合项（如实登记）

1. **通道 B（MDLT live）未跑**：主进程改动需重启 dev 生效，且并行 lane 在用实例（§4.15）——登记为合流后复验项；本批以通道 A + m2/m1 调查证据链定向。
2. **B 案「候选收窄」的行级扫描收窄未做**（仅 root 相关/非终态子会话，而非全表 1315）：该落点在 `gateState.ts` 扫描侧，超出本 lane 文件边界（禁触其它）——已实现部分 = 负缓存命中退出网络链 + 单飞/同窗去重；行级收窄留待门控侧 lane/主干。
3. **m2 放大环 3（`AgentMessageDataSource.ts:523` 冻结写异常）不在本 lane 文件边界**，另案。
4. **渲染层对丢帧信号的 pull 消费（重挂载强制 GetHistory）**由另一 lane 接线；本批仅到「信号暴露 + dirty 镜像」。
5. 环境退化族（invoke full-flow / 映射 mock 旁路）为**既有**状态，需另案处置（A/B 已证与本批无关）。

## 六、复跑入口

```powershell
python -X utf8 test_reports/f21/r15/r15bc/run_vitest_r15bc.py <log> <测试文件过滤...>
# 本批新用例：
#   …EurekaAgentService.r15bc.test.ts
#   …channels/__tests__/SessionStreamBus.r15.test.ts
```
