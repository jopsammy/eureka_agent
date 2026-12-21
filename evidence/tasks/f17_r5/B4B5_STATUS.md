# F17 R5 B4+B5 STATUS（检查点 / 续接点）

> 更新：2026-10-06 22:45（B4+B5 批收口）
> 变更档：`.trae/documents/20261006_模块0_F17R5B4B5断线自愈动作与UI.md`

## 状态：B4 已完成 · B5 已完成（本批目标达成；零 live，B6 负责）

### (1) 工程过程（按序）

1. Skill `popper-sword-coding` / `s0401-safe-file-writing` / `s0402-frontend-triple-gate` 显式调用。
2. **D3**：`newMessage.ts` 加 `INTERRUPTED` + `Message.metadata`；`messageThunk.ts` 活动集/复用集扩面；
   全仓 `AssistantMessageStatus` 消费者 grep + 逐一判定（审计表见变更档 §2.1）。
3. **M5/M8**：协调器 `reattach`/`SessionHooks`/`noteLocalProgress`/`tryReattach`（busy 静默超窗）；
   组件 R0 重订阅 / R0' 管线重建（仅 channel 类）/ R0'' 快照收敛（同源签名比对）。
4. **M6**：协调器 `checkRequeueCardA`（A1~A6）+ `requeue` 动作；`hadExecutionEvidence`（path1 哨兵 getter /
   path2 帧观测）；`ensureKernelReady` 节流；path1 复用发送管线重投 + `f17RequeueGuard`；finally 条件解绑。
5. **D4**：新组件 `ConnectionRecoveryBar` + 挂载 + 停止/继续（只读视图 + `useSyncExternalStore`）。
6. **测试**：RED 反事实 3 条（`red_b4b5_final`，3×AssertionError）→ GREEN 15/18（`green_b4b5_final`）；
   浏览器条套件 3 例（`reg_browser_b4b5`）。
7. **回归**：messageStreaming 全簇 / thunk / store / db / main channels / 浏览器 F19 e4/e5 + AgentSessionMessages 受面。
8. **typecheck 双 0**；**lint 修复**（import 序 4 处 autofix → 0）；**变因对照**（未触文件 jsdom 假红复现）。
9. 中途遭遇网络异常断点（22:23），续接后自检工作树一致性并复跑关键 RED/GREEN（均同态）+ 补跑受影响回归。

### (2) 交接状态

- **D3 = 已闭合**；**M5/M8 = 已闭合**（动作 + 接线 + 单测）；**M6 = 已闭合（静态/单测；live exactly-once 归 B6）**；
  **D4 = 已闭合**（组件 + 浏览器测）。
- **本批不触**：主进程 abort 语义（Q-R5-1 的 B6 边界）；桥/核/public/rules；无 live 运行。
- **未闭合项**：① path1 requeue 严格 exactly-once（核 messageID 幂等未确证，G5）→ B6/XR6；
  ② path1 HTTP SSE 事件级续写（G1 无 replay）→ path1 的 M5 退化为快照收敛 → B6/XR2；
  ③ path2 requeue 未接线（主进程侧重派发）→ 只观察；④ D4 短断静默窗（C1）live 调优 → B6；
  ⑤ truncated 的「连续 K 轮不一致 ⇒ settled」当前映射到 stall/lifetime 界（live 标定）→ B6。

### (3) 最终结果（落点清单 file:line + 证据）

**D3（独立状态模型）**
- `cherry/src/renderer/src/types/newMessage.ts`：`INTERRUPTED = 'interrupted'` :233（语义注释 :225-232）；
  `Message.metadata?: Record<string, any>` :280。
- `store/thunk/messageThunk.ts`：`isActiveAssistantStatus` 纳入 INTERRUPTED（export）:133-137；
  `reuseActiveAssistant` 复用集纳入 INTERRUPTED :2630-2636；状态回落 = `store/newMessage.ts:344-356` 有意不排除
  （续帧 → PROCESSING）。
- 消费者审计：变更档 §2.1 表（9 类判定点逐一结论；无终态误判）。

**M5/M8（reattach）**
- `services/messageStreaming/connectionRecoveryCoordinator.ts`：`REATTACH_SILENCE_MS=15s` :57 /
  `REATTACH_STALL_K=2` :61；`SessionHooks` 注入 :264-270；`noteLocalProgress` :281；`getBindingKind` :~278；
  `tryReattach` :560-585；busy 分支 :651-659；`markRecovered` :477。
- `pages/agents/components/AgentSessionMessages.tsx`：`lastProgressAtRef` :207；reattach 阶梯 :243-283；
  `attachSessionHooks` :285；每帧 `noteLocalProgress` :325；卸载 `detachSessionHooks` :416。

**M6（卡 A 安全重投）**
- 协调器：`checkRequeueCardA`（A1~A6）:539-558；`REQUEUE_MAX_PER_BINDING=1` :64；
  `REQUEUE_CONFIRM_DELTA_MS=6s`（标定 = 桥 TTL 5s + 余量）:71；absent 分支（重投 + 观察）:661-684；
  unreachable 分支（`ENSURE_READY_EVERY=3` 节流触达）:686-704。
- `messageThunk.ts`：`f17RequeueGuard` :252；path1 binding（`kind:'sse'` :920 / `hadExecutionEvidence` :926 /
  `requeue` 重投 :931-947 / `onInterrupted` :950-963 / `onRecovered` / `onStopped` / `ensureKernelReady`）；
  `sentinelRef.current = sentinelHandle` :1035；finally 条件解绑 :1179-1182；
  path2 binding（`kind:'channel'` :2836 / `channelHadEvidence` :2784 / `reportChannelInterrupted` :2785 /
  帧证据置位 :2931）。
- `turnConvergenceSentinel.ts`：`get hasExecutionEvidence` :195 + 控制器接口只读字段 :332（additive）。

**D4（UI）**
- 新组件 `pages/agents/components/ConnectionRecoveryBar.tsx`（`data-recovery-bar` 锚点；停止/继续；
  busy 文案；只读模式不出按钮）。
- 挂载 `AgentSessionMessages.tsx:665`；数据源 = `getView` :323 / `subscribe` :328；`stop` :286 / `retry` :303。
- 测试 include 登记 `vitest.config.ts:234`。

**测试**
- 新协调器套件 `services/messageStreaming/__tests__/connectionRecovery.f17r5b4b5.test.ts`（18：15 GREEN + 3 RED）。
- 新浏览器条套件 `pages/agents/components/__tests__/ConnectionRecoveryBar.f17r5b4b5.test.tsx`（3）。
- F19 E4 复用集扩 1 行：`store/thunk/__tests__/setupChannelStream.f19e4.test.ts`（T2 增 INTERRUPTED→复用）。

### 测试 / 红先证 / 类型检查（证据文件均在 test_reports/f17_r5/**）

| 项 | 结果 | 证据 |
|---|---|---|
| RED（反事实，期望 AssertionError） | **3 failed**（卡 A 重投/静默 reattach/断边沿视图） | `red_b4b5_final`（pnpm 权威）；首跑 `red_b4b5_renderer` |
| GREEN（新协调器套件） | **15 passed / 3 skipped**（18） | `green_b4b5_final`、`green_b4b5_renderer2` |
| 浏览器条套件 | **3 passed** | `reg_browser_b4b5` |
| 回归 messageStreaming 全簇 | 19 文件 **139 passed / 12 skipped** | `reg_b4b5_final_msgstreaming` |
| 回归 store/thunk（含 F19 E4） | 8 文件 **47 passed / 2 skipped** | `reg_b4b5_final_thunk` |
| 回归 store/__tests__ | 12 文件 **70 passed** | `reg_b4b5_store` |
| 回归 services/db | 3 文件 **18 passed** | `reg_b4b5_servicesdb` |
| 回归 main channels | 11 文件 **149 passed** | `reg_b4b5_main` |
| 浏览器 F19 e4/e5 | 2 文件 **12 passed** | `reg_browser_b4b5` |
| 浏览器 AgentSessionMessages 受面 | 3 文件 **14 passed** | `reg_browser_b4b5_asmsg` |
| typecheck node / web | **双 0** | `b4_node` / `b4_web_final` |
| lint（本批 9 文件） | **0**（修前 4 错 → autofix） | `b4_lint_check.log` / `b4_lint_final.log` |
| 变因对照（未触文件复现 jsdom 假红） | `Sessions.f18a2` jsdom 6 red（同族环境假红）；浏览器正跑绿 | `_exp_jsdom_browserfile` / `reg_browser_b4b5` |

### 发现与请示候选（回流主线程）

1. **[环境·非阻塞] `pages/agents` 目录级过滤在 jsdom 项目必然假红**：浏览器模式测试被 jsdom include 命中 →
   `@vitest/browser/context` 导入错 / 布局几何 0px（15 red）。未触文件复现 ⇒ **非本批引入**。
   建议：回归一律「项目 = 测试登记项目」（`vitest.config.ts` renderer-browser 显式 include 清单为权威）。
2. **[能力边界登记] path1 requeue exactly-once**：核 legacy prompt messageID 去重未确证（设计 §5.3-G5）⇒
   本批以卡 A（零痕迹+双探）+ `f17RequeueGuard` 自保；B6 XR6 live 验证。
3. **[能力边界登记] path1 M5 退化为快照收敛**：SSE 无事件级 replay（G1）⇒ R0' 不适用 path1；live XR2 验证。
4. **[范围外登记] path2 无 requeue**：主进程侧 channel 重派发未接线；如需要另立。
5. **[B6 调优输入] D4 短断静默窗**：当前断边沿即显条（可见性优先）；C1 静默窗为 live 调优。

### 遗留与 B6 输入

- **B6 首要验证**：XR6 重放（卡 A 重投恰一次 + 无第二条 user 消息）；XR2（桥杀 + 核 busy → interrupted →
  续写 → success 无重复）；消融 off 的 live 回红（本批仅单测级 off）；XR8 正常轮 0 误报（reattach 不误伤）。
- **B6 注意**：live 前先修 XR1 seq 锚（B2B3 发现③）不属本批。
- **本批未做**：主进程 abort 保活改造（Q-R5-1 的 B6 前可选边界）；`ensureReady` 的主进程侧观测。

### 器械产物 / 临时物登记（全部在 test_reports/f17_r5/**）

- 新增证据：`green_b4b5_final`、`red_b4b5_final`、`reg_b4b5_final_msgstreaming`、`reg_b4b5_final_thunk`、
  `reg_browser_b4b5`、`reg_b4b5_main`、`reg_b4b5_store`、`reg_b4b5_servicesdb`、`reg_browser_b4b5_asmsg`、
  `b4_node`、`b4_web_final`、`b4_lint_check.log`、`b4_lint_final.log`、`_exp_jsdom_browserfile`。
- 复用运行器：`run_pnpm.py` / `run_pnpm_main.py` / `run_browser.py` / `run_typecheck.py`（无新运行器）。
- 无半编辑态（续接后自检：关键 RED/GREEN 复跑同态；lint autofix 后 typecheck 与回归复绿）。
