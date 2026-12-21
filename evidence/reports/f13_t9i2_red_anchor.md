# T9-I.2 红归因锚三件套（通道A 先红证据 · 2026-09-29）

> 红跑命令与原始输出：`test_reports/f13_t9i2_red_final.txt`（exit=1，**7 failed | 2 passed**）。
> 2 个 passed = fail-open / 成功路径契约钉定用例（A1 防误绑、A3 成功路径零劣化——预期绿，非缺陷遮蔽）。
> 测试自身缺陷修正 2 处（红侧一/二轮间，诚实登记）：
> ① A3 未 mock `@renderer/store` → writeKernelMessageMap 动态 import 拉真身 store 链失败、put 永不发出（putCalls=0）→ 补 mock；
> ② A3 `drainMicrotasks`（单宏任务）不足以等 dynamic import 首载 settle → 改 `waitForFirstPut`（确定性事件等待）。
> 修正后红全部可归因产品缺陷。承重验证（消融）见 `f13_t9i2_ablation_*`。

## A1（P1/R1 · user 域双键空间）— 3 红

```yaml
red_attribution_anchor:
  defect_stack:
    - "FAIL[1/7]: expected [ 'test-uuid-3', …(1) ] to deeply equal [ 'msg_e18a1userrecord01' ] —— fetchMessages 输出 user 域双实体 [uuid, msg_*]（e18_p1_userEchoRekey.test.ts:174）"
    - "产品代码 AgentMessageDataSource.ts:363 keptLocal.push(localMsg)（user 域 uuid 行查 map 恒未命中 → 结构性必保留）；根因 BlockManager.ts:187-191 scheduleMessageRekey「user 显式不触发」→ map 零 user 行"
    - "FAIL[2/7]: entities[msg_e18a1userrecord01] undefined —— user 行未 rekey（块归属改写用例，:207）"
    - "FAIL[3/7]: entities[msg_e18a1userrecord01] undefined —— 单次绑定用例（首帧即未绑定，:263）"
  log_line:
    - "f13_t9i2_red_final.txt:91 'Loaded 3 messages for agent session ses_e18a1fixtures'（blockCount: 0）—— 3 条 = 历史 msg_*×1 + keptLocal 保留 uuid×2（user uuid + assistant uuid），超核真值 user 计数（1）= 双实体实证"
    - "f13_t9i2_red_final.txt:62-69 'Raw data received {type: message.updated, recordId: msg_e18a1userrecord01, role: user}' —— user 回声帧确已进入观测层（帧在场而 rekey 不发生）"
  state_snapshot:
    - "注入前：store user 行 = [test-uuid-3(uuid)]（addChannelUserMessage 预置）+ 历史信封 = [msg_e18a1userrecord01(user)]（核真值固定）+ map = {}（结构性空）"
    - "窗口结束时：fetchMessages 输出 = [test-uuid-3, msg_e18a1userrecord01]（user 域）同 topic 并存 = P1 同物双实体；messageIdsByTopic 仍含 uuid 元素（未 rekey）"
  attribution_argument:
    - "红的触发路径 = S3（rekey 仅 assistant → map 零 user 行）→ S4（keptLocal 对 user uuid 必保留）；历史集由 invoke mock 按核真值固定、uuid 行由 addChannelUserMessage 固定、回声帧契约与 fixture 实帧同构——三件套共同排除测试自身缺陷解释"
  secondary_check: "换视角自审：帧驱动走 setupChannelStream 真管线（observeChunkIdentity → adapter 全链），非直接调私有方法；'Loaded 3 messages' 独立佐证 keptLocal 并入路径真实执行 ✓"
```

## A2（P3/R2 · 回调闭包 id 不随 rekey 迁移）— 1 红

```yaml
red_attribution_anchor:
  defect_stack:
    - "FAIL[4/7]: expected 'processing' to be 'success' —— onComplete 后 entities[round_msg_e18a2assistant].status 残留 processing（e18_p3_callbackAlias.test.ts:192）"
    - "产品代码 callbacks/index.ts:25 解构 deps.assistantMsgId 即字符串拷贝 + baseCallbacks.ts:300 finalAssistantMsg = entities[assistantMsgId(旧uuid)] = undefined → :374-379 updateMessage({messageId: 旧uuid}) no-op"
  log_line:
    - "f13_t9i2_red_final.txt:34 'onComplete finished' —— 回调执行完毕而状态未收敛 = 静默不收敛（无异常、无报错）"
    - "EventEmitter 探针（mock 记录）：MESSAGE_COMPLETE emit id = 旧 uuid ≠ round_*（分叉形态——UI 侧按 emit id 找消息同样 miss）"
  state_snapshot:
    - "注入前（rekey 前提锚，断言通过）：entities[liveId(test-uuid-3)] = undefined（已 rekey 移除）/ entities[round_*] = defined / mapRows[liveId].roundMessageId = round_*（rekey 确已发生）"
    - "窗口结束时：entities[round_*].status = 'processing'（onComplete 的 status='success' 写到旧 uuid 键上被丢弃）= P3 实证"
  attribution_argument:
    - "rekey 已发生的三重前提锚（实体键替换 + map 行 + 本地自洽）先于 onComplete 断言通过，排除『rekey 未发生导致 miss』的替代解释；闭包拷贝位（index.ts:25）为唯一变量——归因唯一"
  secondary_check: "换视角自审：onComplete 为 createCallbacks 真身返回（消费方契约直钉），非 mock 复述实现 ✓"
```

## A3（P2/R3-1 · map 写 fire-and-forget 失败即弃）— 2 红

```yaml
red_attribution_anchor:
  defect_stack:
    - "FAIL[5/7]: expected undefined to match object {cherryMessageId, kernelMessageId, roundMessageId, topicId} —— waitFor 1500ms 窗口内 map 恒缺行（e18_p2_mapWriteRetry.test.ts:158-168）"
    - "FAIL[6/7]: expected [ {…(5)} ] to have a length of 2 but got 1 —— flushPendingRekey 后 putCalls 恒 1（无重试，:181-188）"
    - "产品代码 BlockManager.ts:229-239 void writeKernelMessageMap({...}).catch(error => logger.warn(...)) —— fire-and-forget 失败即弃（catch 仅 warn，无补偿）"
  log_line:
    - "put 调用序列探针：put#1(record row) → [inject reject 'injected map put failure (E18-A3 transient)'] → 无 put#2 —— 写侧放弃波形"
    - "putCalls=1 断言通过（注入生效锚）后 flush 仍无第二次调用 —— flush 无补偿路径直接可见"
  state_snapshot:
    - "注入前：store entities[round_msg_e18a3assistant] = defined（rekey 同步完成、本地自洽锚通过）/ mapRows = {}"
    - "窗口结束时（flush 后 1500ms）：mapRows.get(liveId) = undefined —— 对账桥读侧去重依据缺失 = uuid+round 双显暴露窗口（S8）"
  attribution_argument:
    - "注入为确定性 put 首调 reject（非概率故障）；本地 rekey 状态自洽锚先通过排除『rekey 未执行』；putCalls 计数波形（1 → flush → 仍 1）与 BlockManager.ts:229-239 的 catch-only-warn 代码形态逐位对应"
  secondary_check: "换视角自审：A3 it3（failMode=none 成功路径）通过 = 注入机制本身不干扰正常写；it2（恒败）红 = 重试缺位而非 put mock 损坏 ✓"
```

## A4（P2/R3-2 · 双 stub 后到覆盖丢 blocks）— 1 红（取证锚，R3-2 本批不改码）

```yaml
red_attribution_anchor:
  defect_stack:
    - "FAIL[7/7]: expected [ 'round_msg_e18a4kernel', …(1) ] to have a length of 1 but got 2 —— 第二次 rekey 后 messageIdsByTopic 出现 round_* 双引用（e18_p2_doubleStubOverlap.test.ts:100）；同链主断言（blocks 并集 {blkA1,blkA2,blkB1}）在其后同源必红——旧实现 entities 被 stub-B 覆盖后 blocks=[blkB1]，blkA1/blkA2 成孤儿"
    - "产品代码 newMessage.ts:292-294：newId 已在场 → logger.warn + removeOne(newId) 后以 stub 覆盖（后到覆盖非内容合并）"
  log_line:
    - "f13_t9i2_red_final.txt:282 '[rekeyMessage] newId round_msg_e18a4kernel already present (topic agent-session:ses_e18a4fixtures); live stub overrides' —— 覆盖语义执行点直接可见"
  state_snapshot:
    - "注入前：entities = {uuid-stub-a(blocks=[blkA1,blkA2]), uuid-stub-b(blocks=[blkB1])}，双 stub 均在场（kmm 8 组双 uuid stub 同 round 落账同构形态，i1_recon §三.2）"
    - "窗口结束时：entities = {round_*(blocks=[blkB1])}，messageBlocks 中 blkA1/blkA2 不可达（孤儿）+ ids=[round_*, round_*] 双引用"
  attribution_argument:
    - "纯 reducer 层确定性复现（无 mock 无时序）：warn 日志行与 newMessage.ts:292-294 代码逐字对应；生产触发时序由 kmm 落账坐实（8 组同 kernel 双 uuid stub 同 topic 同 round）"
  secondary_check: "换视角自审：驱动仅两次 rekeyMessage dispatch（生产 BlockManager.executePendingRekey 同款动作）；『同核两次实体化』前提由 I.1 数据面（kmm 双 stub 行）背书，非测试臆造 ✓"
```

## 红绿对比占位（绿侧回填见 f13_t9i2_green_final.txt）

| 用例 | 红（旧码） | 绿（R1/R2/R3-1 落地后，预期） |
|---|---|---|
| A1 主断言 | user 域 [uuid, msg_*] 双实体 | [msg_*] 单实体 + map user 行在场 |
| A2 主断言 | round_* status=processing | round_* status=success + emit id=round_* |
| A3 it1/it2 | map 恒缺行 / putCalls 恒 1 | map 1500ms 内最终一致 / putCalls=2 |
| A4 | round_* 双引用 + blocks 孤儿 | **保持红（it.fails 已知缺陷锚——R3-2 留通道B）** |
