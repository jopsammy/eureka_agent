# F17 R5 B2+B3 STATUS（检查点 / 续接点）

> 更新：2026-10-06 21:00（B2+B3 批收口；B1 版 STATUS 的「未闭合项」处置见本档）
> 变更档：`.trae/documents/20261006_模块0_F17R5B2B3断线自愈核心.md`

## 状态：Stage 0 已完成 · B2 已完成 · B3 已完成（本批目标达成；零 live，B6 负责）

### (1) 工程过程（按序）

1. Skill `popper-sword-coding` 显式调用（判据红先证 + 恢复机制坏法 H1~H8 自查）。
2. **Stage 0**：`b1_analyze.py` v2 标定修正（M4 → 6/8 推导式口径；anchor 从 dev 日志时间戳独立复算；
   m7 缺席改健康注记）→ 复判 `run_XR1.json` → **终判绿**（M1 无悬挂 / M2 success / M3 文本对账 /
   M4 无重发 四项全成立；器械自检 7 项全过）。留档 `_b1_analysis_XR1_v2.json` + `_b1_summary_XR1_v2.txt`。
3. **B2**：M1 连接态通道（GES 边沿回调 → bus `$global` → IPC → 渲染层）+ M2 协调器骨架
   （per-session 单飞 / 退避 1s→30s / 进步性三元组 + stall / attempt+生存期双界 / try-catch 包壳 /
   `featureFlag.connectionRecovery` 消融开关）。
4. **B3**：M3 核真相对账（healthz + busy + message 三查，fail-closed；痕迹四级 + 归因五态）+
   M4 断面续接（卡 B1/B2/B3 三门 → 快照幂等采纳 → success + exchangeGuard 收口；不重发）+
   messageThunk 接线（路径1 直发 / 路径2 频道流：哨兵收敛前先试 M4，失败/无证据回落 R4 原路径）。
5. **测试**：RED 反事实 4 条（pnpm 权威跑，4×AssertionError 留档 `red_pnpm_b3_renderer.log`）+
   GREEN 24/24（`green_b3_renderer.log`，jsdom 口径见下注）+ 回归 + typecheck 双 0 + 配置补口一项。
6. 变因对照实验（popper-sword 手法 #7）闭环：messageThunk 本批 imports 临时摘除复跑 → 目标失败形态不变
   ⇒ 证伪「本批引入」；已还原（`messageThunk.ts.exp.bak` 为还原源；还原后复跑全绿）。
   探针文件已删；无半编辑态。

### (2) 交接状态

- **Stage 0 = 已闭合**；**B2 = 已闭合**；**B3 = 已闭合**。
- **本批不触**：Q-R5-1 保活改造 / Q-R5-2（B4/B5 落）；无 live 运行（B6）；桥/核/public/rules 零触碰。
- 未闭合项：① XR1 复跑的注入强度注记（kill 落点=轮完成后，seq 锚缺陷——B4/B6 输入，见发现③）；
  ② busy 态「重订阅/管线重建」（M8）与 absent 态「安全重投」（M6）本批无动作（失败语义归 R4，
  动作分别 B4/B5）；③ 消融开关 off 的**live** 回红（本文只覆盖单测级 off；live 归 B6）。

### (3) 最终结果（落点清单 file:line + 证据）

**M1（连接态信号）**
- `cherry/src/main/services/agents/services/channels/GlobalEventStream.ts`：options `onConnectionChange` :39-44；
  `setConnected` 边沿置位 :145-157（断/回各调用点 :242/:251/:259/:297）。
- `channels/SessionStreamBus.ts`：`GLOBAL_STREAM_CHANNEL='$global'` :13；type 联合 +`connection-state` :18；
  `connection` 载荷 :28-29。
- `services/EurekaAgentService.ts`：`globalEventStream` 构造注入回调 :2423-2432（bus 广播）。
- `channels/sessionStreamIpc.ts`：全局频道转发 :33-38；订阅即回放「断」态 :51-60。
- `src/preload/index.ts`：`onChunk` 载荷 +`connection` :757/:781（双处）。
- 渲染层消费：`AgentSessionMessages.tsx` :257-264（`connection-state` 分派 → coordinator）。

**M2（协调器）**
- 新文件 `cherry/src/renderer/src/services/messageStreaming/connectionRecoveryCoordinator.ts`：
  常量（退避/上限/生存期/STALL_K）:34-49；`register/unregister/stop` :123-190；
  `notifyConnectionState` :175-195；`tryResumeOnSentinel` :197-235；`tick`（单飞/进步性/界）:284+；
  `schedule/scheduleNext/exhaust` :243-282/:360+。单例 :398。
- 开关：`renderer/src/utils/featureFlags.ts` :96-110（`isConnectionRecoveryEnabled`，默认 ON，
  localStorage `featureFlag.connectionRecovery='off'` 全旁路）。

**M3（核真相对账）**
- 新文件 `.../messageStreaming/kernelTruth.ts`：解析 `parseKernelMessages` :90；分级
  `classifyKernelTraces` :123；三查对账 `reconcileKernelTruth` :156（任失败 ⇒ unreachable）；卡 B
  `checkAdoptionGates` :209；采纳复认 `hasAdoptedSuccess` :228。

**M4（pull-resume）**
- `store/thunk/messageThunk.ts`：`buildPullResume` :163-222（三门 → `loadAgentSessionMessagesThunk`
  幂等 REPLACE → success 复认 → `exchangeGuard.markComplete`）；超界错误 :225-230；
  路径1 绑定+哨兵前拦截 :891-950；路径2 绑定+哨兵前拦截 :2689-2750；收口解绑 :959（finally）。

**配置补口（发现②）**
- `cherry/tsconfig.web.json`：exclude 追加 `tests/__mocks__/EurekaAgentService.ts`（B1 替身，防止
  主树被拖入 web 编译；证据 `_exp_web_typecheck_nomocks.log`（摘除后 exit 0））。

### 测试 / 红先证 / 类型检查（证据文件均在 test_reports/f17_r5/**）

| 项 | 结果 | 证据 |
|---|---|---|
| RED（反事实，期望 AssertionError） | 4 failed（恰 4 条 RED-FIRST） | `red_pnpm_b3_renderer.log`（pnpm 权威；首跑 `red_b3_renderer.log` npm 同态） |
| GREEN（新套件） | 24 passed / 4 skipped | `green_b3_renderer.log`、`reg_pnpm_renderer_b3.log` |
| 渲染层回归（sentinel / messageThunk.f17r4 / f19e4 / threeValue + 新套件） | 5 文件 58 passed / 9 skipped | `reg_pnpm_renderer_b3.log` |
| 主进程回归（channels 6 件 + f19r4） | 7 文件 54 passed | `reg_pnpm_main_b3.log` |
| B1 测试缝回归（terminalSynthesis） | 4 passed | `reg_pnpm_main_b1seam.log` |
| F19 e4/e5 浏览器套件抽样 | 2 文件 12 passed | `reg_browser_f19e4e5.log` |
| typecheck node / web | **双 0** | `typecheck_node_b3_fixed.log` / `typecheck_web_b3_fixed.log` |
| Stage 0 终判 | 绿（四判据全成立） | `_b1_analysis_XR1_v2.json` / `_b1_summary_XR1_v2.txt` |

### 发现与请示候选（回流主线程）

1. **[环境·非阻塞] npm 调用形态假红**：`npm run test:main/test:renderer` 下 vitest 本地 `vi.mock`
   拦截大面积失效（`vi.mocked(...)... is not a function`；渲染层 i18next/xterm 收集期炸）——
   同文件同代码 `pnpm exec vitest ...` 全绿（证据：`_solo_channel_manager.log` vs `_pnpm_channel_manager.log`;
   `_exp_shim_threeValue.log`（摘除本批 imports 后同败，证伪本批引入）+ `_pnpm_threevalue.log`）。
   **本批后回归一律以 pnpm 形态为权威**（对齐 e9 等既有基线调用）；建议登记为工艺候选（B6 沿用）。
2. **[B1 残留·已最小补口] B1 替身拖垮 web typecheck**：`tests/__mocks__/EurekaAgentService.ts`
   （B1，18:15 加入）被 `tsconfig.web.json` include 命中并 `export *` 真实主树 → TS2307 洪泛
   （node 不受影响）。本批以 tsconfig.web.json 单文件 exclude 补口，typecheck 双 0 恢复。
3. **[B6 输入] XR1 seq 锚时序缺陷**：`f17_r5_run_arm.py:1656-1667` `_ps0` 快照晚于提交检测 ⇒
   本轮 prompt 日志已被消费 ⇒ 空等 20s ⇒ kill 延迟至轮完成后（kill 落点=post-turn，弱于「中途断帧」
   设计强度；r4 证据：核 completed 20:01:12.36 / stream finished 20:01:18.534 / kill≈20:01:32）。
   建议 B6 复跑 XR1 前修正锚（fire 前快照计数或用轮次行号锚定），使断点击中「核运行期」。
4. **[登记] stage 0 判读口径**：`_b1_summary_XR1_v2.txt` 为 XR1 复跑终判权威（v1 产物保留不重写）。

### B4~B5 输入

- B4（M5 重订阅 + M6 安全重投）：协调器 `ticks` 对 `absent`（重投判据卡 A）与 `busy` 静默超窗
  （M8 重订阅/管线重建）已留出分支位（`tick` switch 前两态均走 `scheduleNext` 观察）；`stop()` 已备
  （Q-R5-9 独立停止语义，不杀核）。
- B5（D3 第三态 + D4 UI）：`interrupted` 枚举与恢复条 UI 未做；协调器 `getStateForTest` 快照接口
  可直接作 UI 数据源雏形；活动集谓词扩展（`isActiveAssistantStatus` + INTERRUPTED）同批落。

### 器械产物 / 临时物登记（全部在 test_reports/f17_r5/**）

- 运行器：`run_renderer.py` / `run_browser.py` / `run_pnpm.py` / `run_pnpm_main.py` / `run_typecheck.py`
  / `run_typecheck_direct.py`（B2+B3 新增）。
- 排查脚本：`_trace_idepanel_import.py` / `_scan_baseline_logs.py` / `_scan_xtermcss_logs.py`
  / `_scan_channel_tests.py`（发现①/②的证据链）。
- 实验/证据：`red_pnpm_b3_renderer.log`、`green_b3_renderer.log`、`reg_pnpm_*.log`、
  `reg_browser_f19e4e5.log`、`typecheck_*_b3*.log`、`_exp_*.log`、`messageThunk.ts.exp.bak`（还原源）。
