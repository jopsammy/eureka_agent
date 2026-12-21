# F20 修复批 Wave 3——MDLT 真栈验证报告（2026-10-12 17:28~18:00）

## 一、受控重启与装载核验（绿）

- **前栈**（15:18 旧构建）：start_dev 2616 单树 = {桥 15656 · node 19436(electron-vite) · electron 15772 · 核 3928}。
- **停**：`taskkill /PID 2616 /T /F`——20 进程全数终止（全为 2616 后代，按 PID 精确，未触他进程）；五口（5173/9333/23334/4096/8770）确认全空。
- **起**：`python start_dev.py`（新 start_dev **27200**，无窗旗标）；17:28:35 桥 sidecar 就绪（**24016**）；17:28:43 vite 就绪；17:28:45 API 实际口 23334（electron **31048**）；17:28:47 端口全链就绪；17:28:57 渲染层可交互。
- **核拉起**：GUI/ensureReady 惯例同构直调（= EurekaQuickStartButton.tsx:149 `window.api.kernel.ensureReady()`）→ 核 **29936** @17:37:10 就绪（`{restarted:false}`）。
- **三级装载核验全过**：① `out/main/index.js` 含 `getKernelRunningState`（1 处）；② `out/preload/index.js` 含之（1 处）；③ CDP 运行时探针 `window.api.agentSessionStream.getKernelRunningState` = `"function"`。renderer 修复经 vite dev 源码直供（挂载链运行实证见 console 帧 `[R18 J3] syncFromKernel`）。
- 证据：`restart_record.json`（五口前后 owner）/ `kernel_pull_*.json` / `kill_old_tree_*.txt` / `start_dev_latest.log`（本会话段 17:28:23 起）。

## 二、MDLT 剧本 `w_d4fastswitch.py` 结果：红（D4 残留复现，4/4 轮）

- **轮 1/2**（器械迭代，≤3 轮内闭合）：轮 1 = 备场缺口（#/chat 无 agents 面 → 当前不可判定）；轮 2 = keeper 全局单例夺回切换（B 的 `window.__f20Keeper` 复位 active=B）+ main() 把内层 TimeoutError 误标 260s。器械修补 3 处（判据面零改动）：① pre_hammer 前补 `keeper_off`；② TimeoutError 按实耗分类；③ teardown 自然窗 60→30s（标定：DUT child 210s ⇒ 自然收口不可能在窗内）。另：OUT_DIR `rt/t`→`rt/w3_live`。
- **轮 3（正式跑，219s ≤ 260s 预算）**：段 0 全就绪（A 委派子会话 ses_ed07c87d9 生 + 静默相位 busy=true 确认；B 就绪）；**段 1 四轮全红**：每轮切回 A 后 2s 窗内 `pause=0 ∧ working=0`，而**桥 busyIds 含 A 核 id = True**（核侧在飞真值）⇒ 三一致不满足 ×4。I7 每轮三证齐（migrated=True + 锚计数>0 + I8 红绿双 PASS=判据非恒真）。段 2 收尾：abort 自有会话 3 个全 200、busy 清空断言过。
- 证据：`w_d4fastswitch_20261012_174754.json`（三值快照 defects[4] 含 DOM snapshot）。

## 三、缺陷残留定性（红归因锚三件套）

**结论：D4 残留真实存在——修复 D2 的依赖腿（cherry↔核映射）在飞窗内不可见，属结构性时序缺陷。**

1. **缺陷栈**：渲染层消费端 AgentSessionMessages.tsx:216-234（D2 mount 探针，`running!==true` 静默返回）→ 主进程 EurekaAgentService.ts:3511-3515（`getKernelSessionMapping` 空映射 ⇒ `{running:false, source:'no-mapping'}`）→ 映射写入腿 SessionMessageService.ts:569-671 `persistAgentSessionId`（**回合收尾才回写 UI 行**；测试头注自证「映射回写发生在首回合之后」：SessionMessageService.persist.test.ts:5-6、getHistoryEnvelope.test.ts:89）。
2. **日志/时序行**：agents.db `updated_at` 实证——A(轮2) 17:44:48=自然收口 / A(轮3) 17:51:31=teardown abort / B 17:49:03=快速回复完 / C(诊断) 17:55:09=abort 边沿，**全部=回合终态时刻**；在飞窗内（gate +7s / 诊断 probe +8~15s / 锤击 +60~90s）映射恒缺席（gate `map_at_close=None`、probe `no-mapping`）。
3. **状态快照**：核侧 busy=True（桥 busyIds 含 A，四轮一致）↔ 库映射缺席（上述）↔ UI `pause=0 ∧ working=0`；基线对照（不切换、流式在飞）`working=1`（锚选择器有效性实证，排器械假红）。
4. **归因论证**：委派静默相位（D4 症状相位）恰是映射缺席窗——D2 探针在此窗内结构性答 `no-mapping`，mount busy 回放永不供能；切换只是触发条件，根因在映射写入时机。
5. **器械假红排除**：I7 三证 ×4 轮全齐；I8 busy 探针红绿双 PASS；锚为修复链自有件（AgentWorkingIndicator.tsx:57 / InputbarCore.tsx:624）；修复码装载与挂载链运行经 console 帧实证（`[R18 J3]`）。

## 四、次要观察（如实登记）

- **基线 pause=0**：不切换时（流式在飞）呼吸指示器在场（working=1）但暂停钮缺席——委派静默相位 canAbort 派生值疑同族问题，未深挖。
- **`[I18N] Missing key: eureka.quickStart.button`**：一键启动钮文本缺 key（本批找钮失败根因；装饰性）。
- **子视图入口 ×4 未命中**：`[data-gov-block="delegation-group"]` 内「在委派区查看」锚未匹配（delegation block 本体已渲染，delegated_items=1）——疑选择器过时，剧本按设计退化为 A→B→A，不影响三一致判据。
- 器械运行遗留空会话行若干（gxx4o7r10 等 `agent_session_id=''`），未清库（不触产品数据面）。

## 五、收尾

- dev 栈**留活**（人类后续用）：vite 29380 / cdp+api 31048(electron) / 核 29936 / 桥 24016；核 health 200 / 桥 healthz 200；无 cdp 僵锁；busy 无残留（`final_stack_health.json`）。
- OFFSET_REGISTRY 已 append 登记（本行 2026-10-12 17:28）。
