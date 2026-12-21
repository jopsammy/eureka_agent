# F20 C2 独立批（Task 7）—— 红先证两跑制 + 通道 A 证据

> **变更档**：`.trae/documents/20261008_模块0_F20C2终态帧发射与收帧.md`（issue_id `模块0-20261008-02`）
> **权威依据**：协同 MD `.trae/documents/20261007_模块0_F20F19_终止语义与集群事件架构协同.md` §4.2（修订版）/§5.1/§5.3/§10.1-2/§10.2/§11.1-2 + f20 tasks.md Task 7 + spec §5.1 P1' v3。
> **纪律**：本批**零进程操作**（未启动/杀/重启任何进程；未碰探针与桥）；写面 = `EurekaAgentService.ts` + 新渲染模块 + `AgentSessionMessages.tsx` 分支 + 5 个既有测试 mock 面补齐（§4.8）+ 2 个新测试文件 + `vitest.config.ts` include + 本目录证据；未碰 `public/`、`opencode/`、`modules/`、`.trae/specs/`；不 commit。
> **证据时间**：2026-10-08 01:18~01:27（本机）。

---

## 一、两跑制总表

**复算命令**（python subprocess → pnpm.cmd；主进程测试一律 `pnpm.cmd exec vitest run`，禁止 bare node vitest.mjs——vi.mock 失效=器械假绿，B6-2d 已登记）：

```powershell
cd D:\eureka_agent
# RED（实施前：main 对未改代码；renderer 模块未实施）
python -X utf8 test_reports/f20_live/b6/task7/run_vitest.py red_main --project main src/main/services/agents/services/__tests__/EurekaAgentService.terminalFrame.test.ts
python -X utf8 test_reports/f20_live/b6/task7/run_vitest.py red_renderer --project renderer-browser src/renderer/src/services/subagent/__tests__/subagentTerminal.test.ts
# GREEN（实施后）
python -X utf8 test_reports/f20_live/b6/task7/run_vitest.py green_main --project main src/main/services/agents/services/__tests__/EurekaAgentService.terminalFrame.test.ts
python -X utf8 test_reports/f20_live/b6/task7/run_vitest.py green_renderer --project renderer-browser src/renderer/src/services/subagent/__tests__/subagentTerminal.test.ts
# 受面/全量/tsgo
python -X utf8 test_reports/f20_live/b6/task7/run_vitest.py green_renderer_affected --project renderer-browser AgentSessionMessages DelegationDrilldownE2E subagentTerminal
python -X utf8 test_reports/f20_live/b6/task7/run_vitest.py green_main_affected --project main src/main/services/agents/services/__tests__/EurekaAgentService.e1e2.test.ts src/main/services/agents/services/__tests__/EurekaAgentService.c13ShortCircuit.test.ts src/main/services/agents/services/__tests__/EurekaAgentService.b6_6StopRetry.test.ts src/main/services/agents/services/__tests__/EurekaAgentService.actorGate.test.ts src/main/services/agents/services/__tests__/EurekaAgentService.f19e2.test.ts src/main/services/agents/services/__tests__/EurekaAgentService.timing.test.ts
python -X utf8 test_reports/f20_live/b6/task7/run_vitest.py green_main_dir --project main src/main/services/agents/services/__tests__/
python -X utf8 test_reports/f20_live/b6/task7/run_vitest.py green_renderer_full --project renderer-browser
python -X utf8 test_reports/f20_live/b6/task7/run_tsgo.py web
python -X utf8 test_reports/f20_live/b6/task7/run_tsgo.py node
```

### 1.1 main 侧（`EurekaAgentService.terminalFrame.test.ts`）

| 案 | 判据 | RED 跑（改前，`red_main.log`） | GREEN 跑（改后，`green_main.log`） |
|---|---|---|---|
| PIN-1 | 字面表双镜像 + 契约枚举钉死（只读 public schema） | **FAIL** `expected undefined to be 'subagent-terminal'` | **PASS** |
| KB-1a | 终态确证 ⇒ 恰一帧；字段完备 + 封装层钉死 | **FAIL** `每子恰一帧: expected [] to have a length of 1 but got +0` | **PASS** |
| KB-1b | 同子同终态一帧幂等（重复停止零重发） | **FAIL** `同子同终态一帧: expected [] to have a length of 1 but got +0` | **PASS** |
| KB-2a | 路由 registry 腿 → 呈现父频道（嵌套直接父） | **FAIL** `expected [] to have a length of 1 but got +0` | **PASS** |
| KB-2b | 路由 kernel-only 腿 → 发起者频道（cause=cascade-complete） | **FAIL** `kernel-only 腿恰一帧: expected [] to have a length of 1 but got +0` | **PASS** |
| KB-3a | succeeded 竞态帧 + 收口后零重发 | **FAIL** `终态才发（含 succeeded 竞态）: expected [] to have a length of 1 but got +0` | **PASS** |
| KB-3b | unknown 不发（T-13）：两停全败 ⇒ 零帧零脏 | PASS（护栏红绿同态——改前本就零帧） | **PASS** |
| KC-1 | 级联三子：outcomes 3× failed/human_aborted ∧ 帧数=3 ∧ 帧序=确证序 | **FAIL** `帧数=子数: expected [] to have a length of 3 but got +0` | **PASS** |
| KC-2a | 断订阅不炸 + dirty 兜底置位 | **FAIL** `丢帧 ⇒ 置脏: expected false to be true` | **PASS** |
| KC-2b | 有订阅：帧实达且不置脏 | **FAIL** `expected [] to have a length of 1 but got +0` | **PASS** |
| SW-1 | 开关 off：零帧零脏（系统回 C1 + 兜底） | PASS（护栏红绿同态——off 与未实施同形态） | **PASS** |

**两跑结果**：RED = **9 failed / 2 passed**（11 案）→ GREEN = **11/11 全绿**。9 条判别性判据全部经「能红」证明（AssertionError 原文如上）；2 条护栏（KB-3b unknown 不发 / SW-1 off）红绿同态 = 证明「unknown 绝不发帧」「开关直返」语义未被新路径污染。

> RED 第一轮曾暴露器械缺陷（`mod.sessionStreamBus` 不存在——该单例不在 `EurekaAgentService` 导出面，e1e2 先例同法经 `../channels/SessionStreamBus` 动态 import 取当前 resetModules 世代单例）；修正后重跑得上表（首轮日志被覆盖前含 11/11 failed，其中 10 条为器械错误形态——已按器械自检纪律修正后重取）。

### 1.2 renderer 侧（`subagentTerminal.test.ts`）

| 案 | 判据 | RED 跑（实施前，`red_renderer.log`） | GREEN 跑（实施后，`green_renderer.log`） |
|---|---|---|---|
| 全文件（PIN-R1 / KA-1a~f / KA-2a~c / KA-3 / KA-4a~e / ENV-1 / KB-3R 共 18 案） | 收帧收口/禁降级/registry/半终止/载荷/封装 | **FAIL（collect 级）** `Internal server error: Failed to resolve import "../subagentTerminal" ... Does the file exist?`——实施前消费模块不存在（零测试可执行，最严红） | **PASS** 18/18 |

> 终版用例内联**反事实红锚**（`green_renderer.log` 原文留痕，判据非恒真）：
> - `[C2-T 红锚] KA-1a 反事实 AssertionError: expected "spy" to not be called at all, but actually been called 1 times`
> - `[C2-T 红锚] KA-3 反事实 AssertionError: expected false to be true`
> - `[C2-T 红锚] KA-4b 反事实 AssertionError: expected false to be true`

---

## 二、器械自检（观测动作发生性，§4.13）

- **帧观测面**：main 侧全部帧断言经 `sessionStreamBus.subscribe` **实收**（订阅在前、停止在后；非「未观测即判」）；RED 跑 `[] ` 证明零帧不是采集器恒空（GREEN 同采集器收到帧 ⇒ 采集器有效）。
- **路由观测面**：KB-2a 同时订阅父/祖父双频道（父 1 帧 ∧ 祖父 0 帧）；KB-2b 订阅发起者频道（1 帧）。
- **确认动作发生性**：KB-1a 断言 `governanceInterrupts===1` + `governanceStatusFetches≥1`；KC-1 经延迟应答制造确证序（A→B→C，帧序逐一断言）；KB-2b 断言 `sessionInterrupts===1` + `busyFetches≥2`。
- **契约读取**：PIN-1 经 `vi.importActual('node:fs'/'node:path')` 读 `public/schema/subagent/subagent_state.schema.json`（main setup 全局 mock node:fs/path——mock 下 readFileSync 返 undefined 会假红，已登记修正）；断言 `terminalStates/default` 与 `failureKinds/default` 原文值 + 帧值域子集关系。
- **dirty 观测面**：KC-2a 置位 / KC-2b 不置位 / SW-1 off 不置位——三态可判。
- **反事实红锚**：渲染侧 3 处内联（见上）；main 侧 RED 表 9 条真实 AssertionError。
- **未匹配 URL 抛错**：两套 fetch 路由器兜底 `unexpected fetch in test`（防静默假绿；RED/GREEN 均未误伤）。

---

## 三、回归（改后）

| 套件 | 结果 | 日志 |
|---|---|---|
| main 新文件（11 案） | **11/11** | `green_main.log` |
| main 受面 6 文件（e1e2 8 + c13 13 + b6_6 8 + actorGate 16 + f19e2 9 + timing 32） | **86/86 全绿** | `green_main_affected.log` |
| main 目录全量（services/__tests__/，33 文件 300 案） | **299 通过 + 1 既有基线红**（`SessionMessageService.e1e2abort.test.ts`「cancelled 事件路径」`expected undefined to be truthy`——B6-6 已登记，非本批因果）；**零新增红** | `green_main_dir.log` |
| renderer 新文件（18 案） | **18/18** | `green_renderer.log` |
| renderer 受面 7 文件（AgentSessionMessages ×5 + DelegationDrilldownE2E + 新文件） | **45/45 全绿** | `green_renderer_affected.log` |
| renderer-browser 全量（49 文件 342 案） | **338 通过 / 4 失败——全部既有基线**：AgentChat collect（TDZ MermaidPreview）、IdePanelBatch3 E6（R8 登记）、DelegationGroup.f18a5 ×3（`to have a length of 8 but got 16`——与 `c1_final_acceptance/renderer_browser_full.log` 同签名同计数，改前基线）；**零新增红** | `green_renderer_full.log` |
| tsgo node | **EXIT 0** | `tsgo_node.txt` |
| tsgo web | **EXIT 2——1 条外部在飞批错误**（`idePanelHost.ts:37 'useChildSessions' does not exist in type 'IdePanelHostDeps'`；该文件 mtime 2026-10-08 01:19:24 = **F21 R10 W3 在飞批写入**，非本批写面；本批写面零错误——首轮 3 条本批测试类型错误已修复，终轮仅余此外部项） | `tsgo_web.txt` |

**计数对照（防假闭合）**：main 目录 B6-6 末态 = 32 文件 / 289 案（288+1 红）→ 本批 = 33 文件 / 300 案（299+1 红）。**本批净增 = 1 文件 / 11 案，零新增红。** renderer-browser：B6-3d-A 末态 = 47 文件 / 320 案（316+4 红）→ 本批 = 49 文件 / 342 案（338+4 红）。**本批净增 = 1 文件 / 18 案，零新增红**（差额 +1 文件/+4 案 = 在飞批并行增面，非本批）。

---

## 四、偏差与登记

1. **既有测试 mock 面补齐（§4.8 链接期纪律，5 文件）**：`AgentSessionMessages.tsx` 新增 `subagentTerminal` 导入后，5 个既有组件测试对 `@renderer/store/messageBlock` 的部分 mock 缺 `updateOneBlock` ⇒ Browser Mode ESM 链接期将炸。已按「按真实导出面补齐」纪律在 5 个 mock 工厂补 `updateOneBlock`（最小面，不改测试语义）。
2. **消费模块静态依赖收敛**：`subagentTerminal.ts` 对 `persistDelegationBlockFields` 采用**按需动态导入**——避免 `AgentSessionMessages` 模块图静态拖入 `@renderer/databases`（→ `@renderer/types` 桶），否则既有测试的 `@renderer/types` 部分 mock（如 sb5）会因缺 `FILE_TYPE` 链接期炸（本批 RED 期实测暴露）。帧低频，导入缓存后零额外成本。
3. **写者分权 literal 口径**：C2 收帧（确证级）保护集 = **raw token {DONE, FAILED}**——legacy 污染态（success/error）可被确证级真终态修复（分权表 literal + 权威路径不弱于 restore 写入者）。C1-2 兜底实现更保守（coerce 后终态保护），二者并存不冲突：C2 为权威路径，帧先达时兜底幂等补写无害。
4. **KB-3「30s 零回退」口径分层**：main 侧断言 = 收口后重复停止**零重发/零新中断**（幂等 Set）；renderer 侧断言 = 冲突终态帧**零回退**（块 raw token 保护 + registry 终态不可逆）。全量 30s 窗口（MB-6）由 7.6 通道 B 活测承载（本批不做装载）。
5. **tsgo web 外部项**：`idePanelHost.ts`（F21 R10 W3 在飞批，01:19:24 写入）类型面未同步——本批**不越界修**，登记为外部在飞项（本批写面零 tsgo 错误为判据）。
6. **行号漂移**：tasks 7.1 引用的 `:3530-3536`/`:3499` 等为协同 MD 编写时点行号；现行落点（B6-6 后）已漂移，按**语义**落地 = `stopGovernanceChild` 最终返回点 + 级联 `kernelStops` idle===false 确证点（子集经 `kernelOnlyIds` `!registryKernelIds.includes` 过滤保证不相交）。

---

## 五、工件表

| 工件 | 路径 |
|---|---|
| RED（main） | `test_reports/f20_live/b6/task7/red_main.log` |
| RED（renderer） | `test_reports/f20_live/b6/task7/red_renderer.log` |
| GREEN（main 新文件） | `test_reports/f20_live/b6/task7/green_main.log` |
| GREEN（renderer 新文件） | `test_reports/f20_live/b6/task7/green_renderer.log` |
| 受面回归（main 6 文件 / renderer 7 文件） | `green_main_affected.log` / `green_renderer_affected.log` |
| 目录全量（main services/__tests__） | `green_main_dir.log` |
| 全量（renderer-browser） | `green_renderer_full.log` |
| tsgo（web / node） | `tsgo_web.txt` / `tsgo_node.txt` |
| 拉起器（复算） | `run_vitest.py` / `run_tsgo.py` |

**三段交接**：(1) 工程过程 = 变更档 → 测试先行（RED 两跑）→ 主进程发射/单出口/开关 → 渲染层收帧模块 + onChunk 分支 → GREEN 两跑 → 受面/全量/tsgo；(2) 交接状态 = **代码相 + 通道 A 已闭合（本批范围内）**；未闭合 = 通道 B（7.6 活测，待装载）与 tsgo web 外部在飞项；(3) 最终结果 = 上述两跑/回归数字链 + 零新增红 + 本档。
