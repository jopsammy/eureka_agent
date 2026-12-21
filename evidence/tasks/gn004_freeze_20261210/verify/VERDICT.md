# VERDICT · GN-004 后冻结残修（A 订阅引用计数 / B 停滞追加式合并）· 独立验证叶

> 角色：独立验证叶（read-only 审查 + 独立复跑）。不改产品代码；本目录为唯一写面。
> 前置：已按召回块显式加载 `G0-zero-mask-meta-discipline-ritual`（leaf 参考），并做拓扑复核：7 项交由本叶单一闭包完成（V3 需跨 BlockManager/投影/历史构造器三处同源论证，拆分收益 < 整合成本，且独立性要求使证据链须由验证叶自己闭环；故不转中层、不外置）。
> 纪律：**未采信实现叶结论与日志**；测试全部独立复跑；红先证以磁盘源码/pre-edit 快照独立核验；不允许重启/终止运行实例、不构建 out/。
> 原始命令与输出：`verify/raw/`（见文末索引）。

---

## 一句话裁决

**B（停滞追加式合并）可合流（核心 no-clobber/幂等/有界成立，仅残留「身份缺失下的潜在重复」需一次廉价守卫）；A（订阅引用计数）IPC 层本身正确但与本组件 `reattach` 重订阅未配平 ⇒ 引入监听器/计数泄漏并永久抑制 `no-subscriber→markDirty`，须合流前修；另有一处类型错误（`MessageBlock` 未 import）必修，否则过不了 L0-e typecheck。合计 3 处需修（1 高 / 1 中 / 1 低-必修）。**

---

## V1–V7 判定表

| 项 | 判定 | 证据（file:line / 日志） |
|---|---|---|
| **V1 独立复跑 / 红先证** | **PASS** | 独立复跑全绿：main 26、renderer 27、renderer-browser 10（`raw/V1_*.log`）。红为真红：refcount 红态对 `pre_edit_snapshot/sessionStreamIpc.ts`（旧单句柄 `Map<string,()=>void>`，见 `pre_edit_snapshot/sessionStreamIpc.ts` 头/`if has return`/无条件 delete）语义自证；reconcile 停滞红态对 `pre_edit_snapshot/finalReplyReconcile.ts`（无 `maybeStallMerge`/`visibleSignature`）自证；planner 为新模块、红由「中性化为恒空计划」产生，断言取具体 append/position/update 数值（`liveTurnStallMerge.test.ts:72-176`），非恒真/非跳过。 |
| **V2 A 订阅引用计数** | **FAIL（集成）** | IPC 逻辑本身正确（`sessionStreamIpc.ts:523-527` count+1、`:556-566` 归零才移除；4 用例绿）。**缺陷**：唯一消费者 `AgentSessionMessages.tsx` 在 `reattach` 内再次 `subscribe`（`:549`）却**无配对 unsubscribe**（全文件仅 `:790` 挂载订阅、`:837` 卸载退订）；`reattach` 由 `connectionRecoveryCoordinator.tryReattach`（`:687-702`）在静默超窗时多次触发。旧单句柄下该重订阅是幂等 no-op，**新 refcount 下每次 +1** ⇒ 卸载只 -1，count 永不归零 ⇒ bus listener 泄漏且该会话 `SessionStreamBus` 恒视为「有订阅者」，**永久关闭 `no-subscriber` 丢帧→markDirty**。未知 id/先退后订/StrictMode 双挂载本身无问题（用例 ③④ + 逐行推演）。 |
| **V3 B 合并安全性（重点）** | **PASS（核心）+ UNDECIDABLE（重复子项）** | ① **绝不 REPLACE**：`runStallMerge` 只 import/用 `upsertOneBlock`/`updateOneBlock`/`newMessagesActions.updateMessage`（`liveTurnStallMerge.ts:207-277`），全模块对 `loadAgentSessionMessagesThunk`/`messagesReceived`/`removeOneBlock` 仅注释出现（grep 证）；reducer 为纯 store 实体适配器（`store/messageBlock.ts:59/83`），不触 DB。② **不改在飞块**：`isInFlightBlockStatus` 对 STREAMING/PROCESSING/PENDING `continue`（`:62-68,174`）；从不删除。③ **重复风险**：正常身份完整路径下 live 与快照 tool 块 id **公式恒等**（live=`blk_tool_<toolCallId>`，`BlockManager.consumeFifoIdentity` + `deriveBlockId` `projection/index.ts:105-137`；快照=`blk_tool_<orderedParts.tool.id=callID>`，`deriveHistoryBlockId` `EurekaAgentService.ts:3564-3566`；`mapToolCall` 透传 `toolCallId/partID/messageID` `:851-863`）⇒ 同 id upsert，无重复。**但**若某 tool-call 帧缺 partID/role（旧核/身份降级）→ live 落 uuid 块，而同消息 text 块 id 命中（target 被选中）→ 追加派生 id 的 tool 块 ⇒ **同内容两块潜在重复**：当前运行配置（UPC on + partID 透传，fixtures `identityPassthrough`/`char chunks_round1` 证）不触发，属旧核/身份缺失残差（正式文档已列当前不可判定 `FIX_DESIGN.md §6`）。④ **messageId 改写**安全：追加块 `messageId=liveMessage.id`（`:254`）与 live 其余块口径一致、纯 store、不触 DB/滚动。⑤ **顺序**：`previousPresentIndex+1` 在「快照块全在/live 有额外块」的常规场景保序（用例 ② 覆盖）；**反例边界**：live 含快照外 live-only 块夹在中间时，插入位相对该 live-only 块不确定（纯视觉，不删不改，非正确性 bug）。⑥ **幂等**：同输入同计划、执行一次后二次计划空（用例 ⑤，纯函数级）。⑦ **陈旧更新**仅当「非在飞 ∧ 双方文本类 ∧ snapshot 更长」（`:174-178`），不会把更长的本地块缩短（只更长才覆盖），仅文本类（`:71-83`）。 |
| **V4 触发/节流/副作用** | **PASS（含性能残差）** | `maybeStallMerge` **先于** dirty 判定并在命中时 `return`（`:212-213`）——但仅在 `running===true`（活跃回合）且停滞时命中；此时 dirty 路径本会 `shouldDeferWhileStreaming` 恒 defer，故**不饿死合法 dirty 收口**：回合结算后 `turnActive=false → resetStallBaseline`（`:282-286`），dirty 路径照常。节流/上限：`stallMs`+`mergeIntervalMs`+`maxStallMergeAttempts`（`:299-301`）；合法 2–3 分钟无内容工具等待下约每 30s 一次 `GetHistory`、本回合 ≤10 次（`DEFAULT_*` `:97-104`），有界可接受；签名不变时 `plan` 空、`runStallMerge` 虽拉取但不 dispatch。timer：`start` 幂等、`stop` 清定时器、effect cleanup 调 stop（`:165-180` + 组件 `:1087-1090`）；StrictMode 双挂载 mount→cleanup→mount 净 1 实例，无泄漏。 |
| **V5 交互回归** | **PASS** | 既有 dirty/isStreaming/isTurnInProgress 分支**逐字未改**（diff `V6_diff_finalReplyReconcile.diff` 仅新增 deps/metrics/resetStallBaseline/maybeStallMerge 与 runAttempt 顶部两行）；`finalizeDroppedTerminal`（`:1013-1020`）、`notifyTurnSettled`（`:1100-1108`）、`syncFromKernel` 未改；`running===false` 确认态仍走 `onTerminalWhileStreaming + REPLACE`（用例 ③ 绿）；23:40「回合未收口不 REPLACE」语义保持（merge 只在 running=true 走 add-only，不清 dirty、不 REPLACE）。 |
| **V6 变更面与合规** | **PASS** | 三文件 diff 仅命中声明区段：sessionStreamIpc 仅 `:47`+Subscribe/Unsubscribe 段（`V6_diff_sessionStreamIpc.diff`）；finalReplyReconcile 仅新增段（`V6_diff_finalReplyReconcile.diff`）；AgentSessionMessages 仅 50 增 1 删于安全网区（import + 签名/merge 接线 + deps，`V6_diff_AgentSessionMessages.diff`）。变更档 `.trae/documents/20261210_模块8_GN004后冻结与订阅计数修复.md` 命名/元数据/四章/结果齐备（rules-6 合规）；`cherry-write-surface.md` **AR 行**逐文件列名全部改动/新增（含 `liveTurnStallMerge.ts` 与两测试）+ 边界。**注**：`git -C cherry-studio-v1.9 status --porcelain` 基线已广泛脏（数百 M/??，非本叶所致）⇒ 不能作「无新改动」判据，改以 pre-edit 快照 diff + 声明集比对，二者一致。 |
| **V7 类型/构建可行性** | **FAIL（1 处归属本改动）** | `tsgo --noEmit -p tsconfig.web.json`（已完成，非超时）报 `AgentSessionMessages.tsx(1037,83): error TS2552: Cannot find name 'MessageBlock'`（`raw/V7_tsgo_web.log`）：新代码 `:1037` `as Record<string, MessageBlock \| undefined>` 使用 `MessageBlock`，而 `:88` 仅 import 了 `MainTextMessageBlock/Message/MessageBlockStatus/MessageBlockType`，**漏 `MessageBlock`**。运行期由 esbuild 剥类型不报错（故 vitest 绿），但违反类型门。其余 3 条 tsgo 错误在无关测试文件（SemGuiSidebar/SemGuiInputbarTools/remarkClickableFilePaths），基线既有、非本叶。循环依赖：`liveTurnStallMerge` 仅静态 import 类型 + 动态 import db/store/actions，`BlockManager` 未被其静态引入；测试导入并运行通过 ⇒ 无加载期环/TDZ。 |

---

## 缺陷清单（按严重度）

### D1【高 · A】订阅 refcount 与组件 `reattach` 未配平 → 监听器泄漏 + 永久抑制 drop→dirty
- 证据：`sessionStreamIpc.ts:523-527/556-566`（refcount）；`AgentSessionMessages.tsx:549`（reattach 再 subscribe）、`:790`（挂载 subscribe）、`:837`（唯一 unsubscribe）；`connectionRecoveryCoordinator.ts:687-702`（tryReattach 多次调用）。
- 机制：refcount 语义要求「每次 subscribe 有配对 unsubscribe」。`reattach` 的「R0 重订阅（幂等）」在旧单句柄下无害，在新 refcount 下每次 +1；卸载仅 -1 ⇒ count 恒 >0 ⇒ bus listener 不释放、`SessionStreamBus.listenerCount>0` 永真 ⇒ 该会话丢帧不再 `markDirty`（安全网 dirty 通道被关）。
- 最小修复（建议）：让 `reattach` 的订阅与卸载配平。优先「`reattach` 不再重复 subscribe（IPC 订阅仅卸载时丢失，R0' 管线重建/R0'' 快照收敛已足够）」或「组件侧本地订阅令牌使 reattach subscribe 幂等」。**不建议按 webContents 去重**（同一窗口多视图共用 sender，会回退到原 bug）。补测：subscribe×3 + unsubscribe×1 ⇒ 断言 count 仍 2（现行 refcount 应如实反映），并加组件级「挂载 + reattach + 卸载 ⇒ bus listenerCount 归 0」回归。

### D2【中 · V7】`MessageBlock` 类型漏 import（`AgentSessionMessages.tsx:1037`）
- 最小修复：`:88` 改为 `import { type MainTextMessageBlock, type Message, type MessageBlock, MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'`。零运行期影响，修后重跑 tsgo 应无该项。

### D3【低-中 · V3 残差】身份缺失下的潜在重复 tool 块
- 仅在「同消息 text 块 id 命中（target 选中）∧ 某 tool-call 帧缺 partID/role 落 uuid」时，快照派生 id 的 tool 块被当「缺失」追加 ⇒ 同内容两块。
- 最小修复（可选，一处守卫）：`runStallMerge` 追加 tool/其他块前，若 live 已存在等价块（按 `toolCallId`/类型+文本签名）则跳过；或对 append 块打「merge-origin」标记并在 live 同位帧到达时去重。当前内核（partID 透传）不触发，可列为已知残差并在重启用真实旧核样本复测。

---

## 残余风险

1. **D3 条件重复**（旧核/身份降级）：当前配置安全，缺旧核样本无法在机测层定谳 → 对旧核路径 `UNDECIDABLE`。
2. **合并覆盖面**：若当前回合 assistant 尚未在 store 物化（`liveMessage` 取「最后一条带块 assistant」为空/为上一回合），`runStallMerge` 不新建消息 ⇒ 该窗口合并不生效（不重复、不破坏，仅不补）——属设计取舍（不新建消息）。
3. **顺序边界**：live 含快照外 live-only 块时追加位相对该块不确定（视觉级）。
4. **停滞参数标定**：`stallMs=15s / mergeInterval=30s / max=10` 为初值，真实长回合需人类活测校准（与实现档 §未闭合一致）。
5. **V6 git 判据不可用**：仓基线整体脏，无法用 status 证明「本叶零额外改动」；以快照 diff + 声明集替代，已一致。

---

## 是否建议重启前先修

**建议合流/重建前先修 D1 + D2**（均为小改：D2 一行 import；D1 一处 reattach 订阅配平）。理由：运行实例将重建 `out/` + 重启，若不修 D1，修复 A 在真实「发生过 reattach 的会话」上会泄漏并关掉 `drop→markDirty`，抵消其硬化的意图；D2 一行可同时清掉 typecheck 门。D3 可随后以守卫加固，不阻塞重启（当前内核路径不触发）。

---

## 原始证据索引（`verify/raw/`）

- `V1_main_refcount_and_existing.log` — refcount 4 + r17d5 2 + f27 15 + arbitration 5 = 26 passed。
- `V1_renderer_merge_reconcile_guard.log` — liveTurnStallMerge 8 + finalReplyReconcile 14 + guard 5 = 27 passed。
- `V1_browser_snapshot_r15f.log` — snapshotLoop 6 + r15f 4 = 10 passed（chromium）。
- `V6_diff_sessionStreamIpc.diff` / `V6_diff_finalReplyReconcile.diff` / `V6_diff_AgentSessionMessages.diff` — 三文件 vs pre-edit 快照。
- `V7_tsgo_web.log` — tsgo web typecheck 输出（含 `:1037` TS2552 归属项 + 3 条无关基线错）。

> 说明：命令统一经 `python run_pnpm.py exec vitest run --project <main|renderer|renderer-browser> <files>`（本机 node 安全层，python subprocess 转发 `pnpm.cmd`，无窗）。单轮均 < 5min，符合 §4.16。
