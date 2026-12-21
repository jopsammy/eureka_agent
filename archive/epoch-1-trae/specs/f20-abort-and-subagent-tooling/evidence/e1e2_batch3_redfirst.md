# E1/E2 批 3 红先证证据（代码相）

> 本档 = 红先证两跑制记录 + 测试基建修复留痕。活测方案另见 `e1e2_batch3_liveplan.md`。
> 本波纪律：禁活测；内核零改动；public/ 零触碰。

## 〇、执行前置：测试基建修复（harness repair，非产品改动）

**触发**：批 3 红先证要求先拿到可用测试通道；实测 `vitest --project main` 全图崩溃（器械假红，非产品红）。

### 故障链（逐环实证）

| # | 环节 | 证据 |
|---|------|------|
| 1 | `vi.mock('@main/apiServer/utils')` 在 rolldown-vite 下**拦截失效**（§4.9 已知失效域的又一实例） | 探针测试（zzHarnessProbe，已删）：mock 期返回 `['probe-mock']`，实际拿到真模块的 Promise |
| 2 | 真 `apiServer/utils/index.ts` 入图 → `providerConfig.ts:15` → `api.ts:1` → `ReduxService.ts:22` → `WindowService.ts:2` → `ThemeService.ts:48`（模块级 `new ThemeService()`）→ `configManager.getTheme()` | CFGTRACE 临时插桩全栈（`ConfigManager.get` → … → `EurekaAgentService.ts:45` → `loadService`），插桩已回退 |
| 3 | 真 LoggerService 亦入图（utils→`@main/services/LoggerService`，不经 `@logger` alias）→ 9/30 E32 新增 `TransportRecoveryGuard.attachAll()` 调 `this.logger.add` | 报错 `this.logger.add is not a function`（LoggerTransportGuard.ts:52） |
| 4 | **restoreAllMocks 交互**（本批新发现，解释「单跑绿/全量红」）：测试文件普遍 `afterEach(vi.restoreAllMocks())`，会把 main.setup.ts 里 setup 级 mock 的 `vi.fn` 实现一并重置 → 第二用例起 `createLogger`/`new Store()`/`new DailyRotateFile()` 返 undefined/残缺实例 | 单 `-t` 跑单用例绿、全文件跑 32/32 全崩；改普通函数后崩面清零 |

### 修复（全部测试基建侧，产品源码零改动）

1. `vitest.config.ts` main project：`resolve.alias` 改数组形，**锚定正则** `{ find: /^@main\/apiServer\/utils$/, replacement: tests/__mocks__/apiServerUtils.ts }` 置于 mainConfig alias 之前——对象形字符串键有前缀吞并语义（会把子路径 `@main/apiServer/utils/mcp` 误钉替身，实测炸 MCPService 解析）+ 数组序优先（`@main` 前缀键会先吞精确键）。
2. 新增 `tests/__mocks__/apiServerUtils.ts`：仅 `getAvailableProviders = async () => []`（src/main 唯一消费者 = EurekaAgentService:45/:1000；16 个测试文件原 vi.mock 统一期望 `[]` 同语义）。
3. `tests/main.setup.ts`：winston / winston-daily-rotate-file / electron-store 三件 mock 由 `vi.fn` 改**普通函数/类**（restoreAllMocks 免疫），并补齐 E32 后真实 LoggerService 构造期触达面（`add/remove/clear/close`、transport `logStream.on`/`close`）+ `__esModule: true`。

### 修复后基线（2026-10-06 00:33 实测）——**〔2026-10-06 全面更正：下表归因错误，见 §〇-2〕**

| 文件 | 修复前 | 修复后 | 判读 |
|---|---|---|---|
| `EurekaAgentService.actorGate.test.ts` | 15/16 崩（CFGTRACE 链） | **16/16 绿** | harness 修复有效 |
| `EurekaAgentService.timing.test.ts` | 32/32 崩（store.get / transport.on） | 8 绿 / 24 红（全部**断言级**，零崩溃） | ~~剩余红 = F19 在途改动~~ **〔更正 2026-10-06：器械假红〕** |
| `EurekaAgentService.f19e2.test.ts`（F19 自有） | — | 4 绿 / 5 红 | ~~F19 支线自身即在红态在途~~ **〔更正 2026-10-06：器械假红〕** |

**⚠️ 基线结论〔原文保真，已失效〕**：timing 24 红含 F-A 停止链路族 4 红——「正好是批 3 E2 目标区」「F19 会话正在同区施工」云云。

### §〇-2 器械假红全面翻案（2026-10-06 主线程复测实锤）

- **根因 = 跑法**：直连 `node node_modules\vitest\vitest.mjs run --project main` 会绕过 vi.mock 拦截（alias 与**相对路径本地模块**两类 mock 皆失效，真 `SessionService`/真 `apiServer/utils` 入图）；**`pnpm.cmd exec vitest run --project main` 一切正常**。F19 全程（`e3_run_vitest.py` = pnpm exec）绿；F20 批 3 红先证基线全程直连 node ⇒ 假红。
- **复测证据（2026-10-06，pnpm exec，三文件）**：`f19e2` **9/9 绿**（5 红形态 = `EUREKA_TASK_CHILD_KERNEL_RECONCILE=off` 全局消融形态，即 mock 全失效→真库异常→catch 透传→可信门拒——与 `e2_r2_ablation_red.log` 逐用例同形）；`timing` **32/32 绿**；`actorGate` **16/16 绿**。探针测试（已删）直证：直连 node 下 `vi.mock('../SessionService')` 工厂从未执行，真 `DatabaseManager` 入图（`app.getAppPath is not a function`）。
- **判读修正**：① 上表「timing 24 红 / f19e2 5 红 = F19 在途态」归因**不成立**——F19 代码已终态且其自测全绿（17:43/18:05 绿档在案）；② §一 FI-1 矛盾裁定的「现行代码+测试绿」一侧同样基于直连 node 假象（timing:581-601 在 pnpm exec 下的真实行为待批 3 重钉）；③ 「23:40 全图崩溃」的原始触发（`vi.mock('@main/apiServer/utils')` 拦截失效）也是直连 node 跑法产物——harness 修复（alias 锚 + 普通函数 mock）本身无害且稳健，但其动机记录建立在误判上。
- **批 3 纪律（生效）**：main 项目一切 vitest 跑法 = `pnpm.cmd exec vitest run`（经 python subprocess，绕本机 node.exe 直调拦截）；**禁直连 `node vitest.mjs` 跑 main 项目**。renderer-browser 项目沿用既有直连 runner（F18 系列，实证无恙）。
- **已知残留瑕疵（登记，批 3 顺手修）**：vitest.config.ts main 项目数组形 alias 中 `...mainAliasEntries` 的 `@logger→真身` 键排在 mock 替身键**之前**——数组序 first-match-wins 使 `@logger` 实际钉到真身（对象形时代后键覆盖 = mock）。当前全绿（setup 级 winston vi.mock 兜住构造面）但语义违背 §4.9 初衷，应把 mock 键前移或从 mainAliasEntries 剔除 `@logger`。

## 一、FI-1 矛盾实证裁定（R1 残件）

- **R1 活测观测**：fake id `session_f20r1_fake_8cfebo` 经 preload `interruptGovernanceChild` → `{ok:false}` 且桥日志零 POST（bridge.log 15695 条 governance/child 命中无 fake）。
- **代码追踪**（现行）：`stopGovernanceChild` → `resolveGovernanceChildId`（:3173，映射缺失**透传原 id** :3192）→ `coordinator.stop`（idle→stopping 经 requested→settling 可达合法）→ `interruptGovernanceChildConfirmed` → fetch POST。
- **既有测试** `timing.test.ts:581-601`「映射缺失时原样透传」在修复后基线上**绿** ⇒ 现行行为 = 未解析 id 也会发 POST。
- **裁定**：R1 的零 POST 与现行代码+测试矛盾；结合 FI-1 时窗主进程日志管线近死（14 行）且桥日志无 POST，最可能形态 = IPC 未达 stopGovernanceChild（或更上游短路），**而非** stopGovernanceChild 内部静默吞。E2-① 修复（未解析 fail-close、不发 POST）落地后该矛盾面消失——届时行为统一为「无映射 → 显式拒绝 + 零 POST」。

### §一-b 批 3 终裁（2026-10-06，pnpm exec 正道重钉 + 红跑实证）

- **现行真值 = 透传发 POST（实锤）**：RED 跑（`red_e1e2.log`，pnpm.cmd exec vitest，2026-10-06 02:47）A-1 用例对**未改代码**断言「零治理 POST」⇒ **失败形态 = `expected [ Array(1) ] to deeply equal []`**——未解析 id `session_f20_fake_no_mapping` 的治理中断 POST **确实发出**。与 timing:581-601 绿互证，§一 裁定中「IPC 上游短路」解释对 R1 活测仍成立（活测零 POST = 上游未达），但现行代码面 = 透传无怀疑空间。
- **E2-① 已按「透传 → fail-close」翻转落地**（非回归钉定项）：修后同断言全绿（`green_e1e2.log`）+ `timing.test.ts:581-601` 改钉 fail-close（连带论证见变更档 §三）。

## 二、E2-① 红先证（未解析 id fail-close）——两跑证据

- **判据**：`stopGovernanceChild('<非 ses_ 且无映射 id>')` ⇒ ① 桥治理端点零 POST ② 桥会话流端点零 POST ③ 返回 `{state:'unknown'}` ④ 主进程 error 落盘含 `reason:'no-mapping'`。
- **RED**（2026-10-06 02:47，`test_reports/f20_live/batch3/red_e1e2.log`）：断言①失败——治理 POST 实发 1 条（`expected [ Array(1) ] to deeply equal []`）⇒ 判据有区分力（非恒真）✓。
- **GREEN**（2026-10-06 02:50，`test_reports/f20_live/batch3/green_e1e2.log`）：8/8 全绿（含 A-1 四断言 + A-2 ses_ 直通回归钉定——FI-2 v2 形态不变）✓。
- **复算**：`python <runner> <label> --project main src/main/services/agents/services/__tests__/EurekaAgentService.e1e2.test.ts`（runner = 本批 python subprocess → `pnpm.cmd exec vitest run` 纪律，§〇-2）。
- **实现面**：`EurekaAgentService.ts` `stopGovernanceChild` 头部 fail-close 分支（guard 之后、resolve 之后：`kernelSessionId === childSessionId && !ses_` 前缀 ⇒ error 落盘 + return `{state:'unknown'}`，零 POST）；`resolveGovernanceChildId` 透传契约**不变**（P0-3 阶段 1 灰度计数测试零改动）。

## 三、E1 级联红先证——两跑证据

- **C-RED（真行为红）**：task 类子会话（治理真无记录：桥应答 `{ok:false, 未找到子会话对应的上交记录}`、核 busy 表已不含该 id）经 `stopGovernanceChild` 手动停 ⇒ 断言终态 `failed/human_aborted` **修前失败**（`red_e1e2.log` C-1：`expected { childSessionId: 'ses_task_1', … } to match { state:'failed' }`——实际 `{state:'unknown'}`）⇒ liveplan L-4 的代码相缺口实锤 ✓。
- **C-GREEN**：修后同用例绿——核真相腿回收：首停 unknown ⇒ 会话流端点（`/api/session/:id/interrupt`，无上交记录门）补中断 + 核 busy 真相表确认 idle ⇒ `failed(human_aborted)`；`sessionInterrupts` 含该 id + `busyFetches ≥ 1`（回收腿证据）。
- **级联面判据（新增函数面）**：`stopSessionCascade` 三用例（registry 腿孙代全停 + busy 过滤 + 不越树 / kernel 腿树外子会话直停〔FI-5 宿主补偿〕/ 主 idle 补停无 invoke 可达）——RED = `mod.stopSessionCascade is not a function`（修前无级联入口——判据非恒真）⇒ GREEN 全绿（含 S4 观测面 `F20-E1 cascade stop` info 落盘断言：children/tree/source 逐字段）。
- **S4 观测面**：主进程一行 `logger.info('F20-E1 cascade stop', { actor, children, tree, source, busyTruth, outcomes })`；渲染层不落盘是历史盲区（20260828 立项），主进程落盘为唯一观测面——活测 L-1 判据（级联日志含完整 child id 集合）的观测面就此就位。
- **双层轮询/unknown 毒化防复发（C.6）**：`ChildSessionCoordinator.ts:166-223` 既有语义**零改动**（读码复核：isTerminal 短路对级联的影响 = 已终态子会话跳过重停——设计内 no-op，**不吞**未终态子会话的级联停止；unknown 可重试语义（F-D）被核真相腿复用而非修改）；T-13 用例（轮询至上限落 unknown）在回归中保持全绿 = 口径未放宽的回归证据。

## 四、E2-② ok 判定 + R1-F1 + R1-F3 裁定

### E2-②（B 项）——到达形态勘察 + 两跑

- **human_aborted 结算在 IPC 层的实际到达形态 = 协调器 `{state:'failed', reason:'human_aborted'}`**（停止确认闭环唯一产出；桥侧事务结算词 `execution_failed`〔u0_governance_consumer `settle_submission_human_aborted` → `report_execution(False)`，`_TERMINAL_SUBMISSION_STATUSES` 同词〕经 `isGovernanceChildBusy` 终态短路后仍落 failed 终态）⇒ **修前 `ok = state==='failed'` 对 human_aborted 已为 true——spec §二#4 / §四-E2-②「漏 human_aborted」前提不成立**（口径更正登记；「构造 human_aborted 结算 → 修前 ok=false」的反事实不可达，如实登记不虚构红）。
- **真实扩面（已修）**：`succeeded` 终态（自然完成与停止点击竞态）修前 ok=false ⇒ 用户误收「停止失败」toast。两跑：RED = `mod.isGovernanceStopConfirmedState is not a function`（修前无谓词；语义红锚 = 修前表达式 `state==='failed'` 对 succeeded 恒 false，B-1 断言在其上必败）⇒ GREEN = `{failed, succeeded}` 全绿 + `{unknown, idle, stopping, running}` 全 false（B-2 用例逐态钉定）。
- **消费面影响**：`reconcileDelegationHumanAbort`（delegationAbort.ts:34）仅对 `state==='failed' && reason==='human_aborted'` 写副标——不受 succeeded 扩面影响（F18/F19 呈现逻辑兼容）。

### R1-F1（D 项）——两跑 + 活体复核

- **活体复核（本轮直查 agents.db，2026-10-06）**：R1 主会话 `session_1791205786247_zug2cxon8` **至今无行**、核 id `ses_ef3d0a6a…` 全库无映射（`SELECT … WHERE id LIKE '%zug2cxon8%'` 零行 / `agent_session_id LIKE '%ef3d0%'` 零行）——R1-F1 登记属实；根因层级：行缺失时 `persistAgentSessionId` 的 UPDATE 命中 0 行即静默丢映射，且 `registerChildSession` 因「parent session not found」连锁全灭。
- **RED**（`red_e1e2abort.log`，2026-10-06 02:47）：cancelled 事件路径与 cancel 回调路径，行缺失时断言「先补登记（INSERT）」⇒ **双双失败**（`expected false to be true`——修前零 INSERT，映射 UPDATE 落空）✓；行在场用例修前绿（幂等面不存在回归风险）。
- **GREEN**（`green_e1e2abort.log` + rerun）：3/3 绿——两 abort 路径均「查行 → 缺行 INSERT 最小行（source='user'）→ 映射 UPDATE → `F20 R1-F1 cancelled-turn mapping persisted` info 落盘（活测 L-5 观测面）」；行在场 ⇒ 零 INSERT（幂等钉定）。
- **实现面**：`SessionMessageService.ensureSessionRowForAbortPersistence(session)`（新增私有方法）+ `case 'cancelled':` / `cancel:` 两路径接入（cancel 回调 fire-and-forget 链带 catch 落盘）。

### R1-F3 首跳通道裁定（SubTask 2.10，file:line 终裁）

- **裁定：cherry 侧不存在「桥外直连通道」**——0.5s 时差 = **单请求生命周期内的时间戳口径差**：
  - 核日志在**收到 abort 即记 cancel**（`13:10:07.846-861` cancel×4 + `error=Aborted`×4，直查 `opencode.log` 本轮复核）；
  - 桥 httpx 日志在**收到核响应才记**（`21:10:08,375 POST …/session/ses_ef3d0a6a…/abort "HTTP/1.1 200 OK"`，直查 bridge.log 本轮复核）——0.5s = 核侧 abort 处理（含子树级联）至 HTTP 200 返回的耗时；
  - cherry 主进程内唯一核直连代码 = KERNEL_MIRROR 只读 GET（`EurekaAgentService.ts:3801/:3813`〔现行行号〕，GET /session 与 GET /session/:id），无任何写通道。
- **首跳链 file:line**（级联收口点 = 链上主进程唯一汇合处）：渲染层 `AgentSessionInputbar.tsx:433-435` `abortCompletion(askId)` → 渲染层 abort fn（`messageThunk.ts:977-979`）→ apiServer `req.on('aborted')`（`apiServer/routes/agents/handlers/messages.ts:153-158`）→ `reader.cancel` → **`SessionMessageService.ts` cancel 回调（现行 :358-390 区）** → `abortController.abort()` → `subscribeTurn.onAbort`（`EurekaAgentService.ts` 现行 :1279-1284 区）reject → **`runInvocation` isAborted catch（现行 :936-960 区，`interruptKernelSession` 调用点）** → 桥 `/api/session/:id/interrupt`（`u0_http_bridge.py:1132-1142`）→ 核 `/session/:id/abort`。**级联挂点即此处**（`runInvocation` isAborted catch 内 fire-and-forget `stopSessionCascade(session.id)`）。
- 原文保真（裁定前推定）：「候选：cherry 主进程直打核 HTTP」——被上列三源证据否决。

## 五、E 项登记：background 对象约束（SubTask 2.5，显式登记不重设计）

- **口径（主线程已裁，本批遵从）**：bg/task 子会话**无 Madoka 上交记录**、不可经治理 interrupt 通道（桥 `/api/governance/child/{id}/interrupt` 结算段）手动停 = **已知对象约束**，非本批缺陷。证据引用：R1 FI-3（核原生 task 子树级联 15ms 内 cancel×4，**bg 已被覆盖**——绿）+ FI-4（「主停后手动停单个 bg」对象不存在——当前不可判定）+ S5（治理端点 = 上交记录门）。
- **本批落地的宿主侧补偿（不改对象约束本身）**：① 级联面含 bg/task 后代（会话树全集派生，不依赖委派块枚举——FI-3 场景核级联失效时兜底）；② `stopGovernanceChild` 核真相腿（§三 C-GREEN）使 task 类子会话的手动停/级联停收敛到 `failed(human_aborted)` 而非终局 unknown——「不可经治理通道停」的**观感缺口**消除，结算仍按无事务记录处理（不虚构上交）。

## 六、回归与验证汇总（2026-10-06 02:51-02:53）

| 项 | 命令（经 python subprocess → pnpm.cmd exec） | 结果 | 日志 |
|---|---|---|---|
| 目标三件套单跑 | `vitest run --project main …/EurekaAgentService.e1e2.test.ts` | 8/8 绿 | `green_e1e2.log` |
| （D 件） | `vitest run --project main …/SessionMessageService.e1e2abort.test.ts` | 3/3 绿 | `green_e1e2abort.log`（+rerun） |
| 目录全量回归 | `vitest run --project main src/main/services/agents/services/__tests__/` | **28 文件 / 253 用例全绿**（timing 32/32〔含 :581-601 改钉 + T-13 id 更名〕、actorGate 16/16〔含 d3 映射连带〕、f19e2 9/9、persist 4/4、既有全部） | `regression_services_dir.log` + `regression_final.log`（终态复核，02:57 同 253 全绿） |
| typecheck | `tsgo --noEmit -p tsconfig.node.json --composite false` / `…web.json…` | 双 EXIT 0 零错误（含渲染层 Inputbar 改动） | `typecheck_tsconfig.{node,web}.log` |

- **两层验证口径（SubTask 2.8，防 F-B 假闭合）承载**：单测层以协调器状态（`failed/human_aborted` = 核端确认停）与桥应答形态（治理端点结算 ok / busy 表不含）**分别断言**（`EurekaAgentService.e1e2.test.ts` 文件头注 + C 组用例结构）；活测层（L-1/L-3）待后续波次按 `e1e2_batch3_liveplan.md` 执行。
- **红先证两跑全录**：§二/§三/§四 各项均含 RED（期望失败形态原文）+ GREEN + 复算命令；器械自检（fetch 路由器计数 / 协调器状态快照 / logger spy / DB mock 调用记录）为全部断言的观测面，无恒真判据。
- **遗留登记（不擅改，报告主线程）**：`vitest.config.ts` main 项目数组形 alias 中 `@logger→真身` 键序违背 §4.9 初衷（§〇-2 已知残留「批 3 顺手修」）——本批**未动**（本波硬红线：vitest.config.ts 主线程在改，发现必改项只报告）；建议主线程在并行改动中一并处理。
