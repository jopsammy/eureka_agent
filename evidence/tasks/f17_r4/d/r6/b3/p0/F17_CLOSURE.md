# F17 支线闭合登记

> 支线：F17 — 核-渲染一致性（"慢"与"割裂"，渐进深化）
> 闭合裁决：**人类 2026-10-09 批准「门口保留，锚点对齐，批准闭合 F17」**
> 日期：2026-10-09 ｜ 执行：锚点/文档闭合登记批（**零产品码改动、不 commit**）
> 权威现状源：`.trae/specs/f17-core-render-consistency/note.md`（唯一进度源）+ `current-note.md` 七字段。

---

## 0. 状态

| 项 | 值 |
|---|---|
| **F17 支线** | **已闭合（2026-10-09 人类批准）** |
| 核心刀口 | B3-P2 = 订阅面过宽（over-subscription）·订阅收窄 |
| 修复 | `cherry-studio-v1.9/src/renderer/src/hooks/agents/useDelegatedSubagentBlocks.ts`（整表 `messageBlocks.entities` map〔引用相等〕→ 派生 SUBAGENT 数组 + `shallowEqual`） |
| 验证 | 双通道独立验证（因果级闭合）——通道 A 全绿 + 通道 B 三态 |
| 独立审查 | GN-004 = **警示放行（CAUTION-PASS，无 `[SOFT_BLOCK]`）** |
| 门控保留 | 6 个默认关 `__b3_ablate*`（声明为 B3-P3 复验器械） |
| 残余 | B3-P3~P5 未跑 / crown p95 未直测 / 目标块自身余 ~10ms / GN-004 观察项（显式登记，不阻塞闭合） |

---

## 1. B3-P2 修复已落盘

- **落点**：`cherry-studio-v1.9/src/renderer/src/hooks/agents/useDelegatedSubagentBlocks.ts`。
- **改动**：订阅由「整张 `messageBlocks.entities` map（引用相等）」收窄为「**派生 SUBAGENT 数组 + `shallowEqual`**」（selector 内遍历 `messages × blocks` 取 `type === SUBAGENT`）；删 a2 `prevRef`/`useMemo`（职能上移至订阅层，更彻底）。
- **语义**：默认 `undefined` ⇒ 与改前逐字等价（同块/同序/同引用）；无关块更新时派生数组引用不变 ⇒ react-redux 返回上一引用 ⇒ 调用点不重渲。
- **门控语义重定义**：`window.__b3_ablate_delsub === 1` ⇒ equalityFn 退化为引用相等（复现旧宽订阅＝红）；默认关 = 新窄订阅（绿）。
- **取消订阅前**：根因 = `useDelegatedSubagentBlocks.ts:32-35` 整表 `entities` 订阅 → 任意 `updateOneBlock`（含孤儿块 / 同内容 noop）触发调用点 `pages/agents/AgentChat.tsx:175` / `pages/agents/components/AgentSessionInputbar.tsx:386`（未 memo）重渲 ~40ms（剂量-响应固定、非线性）。

## 2. 双通道独立验证（因果级闭合）

> **执行者 = 独立验证会话**（与实施者不同会话，独立重推、不信实施者摘要）。证据 = `B3P2_VERIFY.md`。

### 通道 A（过饱和机械化测试）— 全绿

- 实施者等价单测 **6/6**（独立复跑）。
- 本会话新增验证用例 **9/9**：含 **V2-RED**（能红：旧整表订阅对无关更新 → 反事实断言 `shallowEqual(before,after)` 为 `true` ⇒ 如实抛 `AssertionError`）+ **V3-GREEN**（正向成立）+ 边界（topic 切换 / 空·null / 同 ref 多轮 / 混入非 SUBAGENT / 跨消息）。
- 回归（与实施者逐项一致）：combo **13f/97/6** · thunk **12f/63/3** · browser **6f**（5 passed / 26 passed；`AgentChat.test.tsx` = 既有 `MermaidPreview` TDZ，非本修复因果）· typecheck web/node **0/0** · lint oxlint/eslint **0/0**。

### 通道 B（机械活测 MDLT）— 红/绿/消融三态独立复现

| 相位 | `delsub_hits` | TGT `root_ms` (×3) | 孤儿 `root_ms` | `inputbar`/`agentchat` | longtask max |
|---|---|---|---|---|---|
| **GREEN**（修复态窄订阅） | 0 | **10.0 / 10.3 / 10.4** | **3.0** | **0 / 0** | **0（无 longtask）** |
| **RED**（消融 = 旧宽订阅） | 55 | **88.0 / 75.8 / 83.1** | **64.8** | **1 / 1** | 139 / 125 / 139 / 108 |

- **对照判读**：同一 `updateOneBlock`，旧宽订阅提交含 `AgentChat`＋`AgentSessionInputbar`（`inputbar=1`），修复态**不含**（`inputbar=0`）——订阅源修复的直接证据。
- **投递**：目标块 **75~88→10ms（~8×）**；孤儿块 **64.8→3.0ms（~21.6×）**；>50ms longtask **消除**。
- **器械自检**：就绪门 / 合成目标挂载 / `__st1b` 仪器在场 / 门控命中区分力 / env（rAF 非节流）/ 单会时限（~58s <5min）均通过。

## 3. GN-004

- **结论 = 警示放行（CAUTION-PASS，无 `[SOFT_BLOCK]`）**（主线程拉起）。
- **须落实项（本批处置回执）见 §6**。

## 4. 门控保留（人类裁决「门口保留」）

**6 个默认关闭的 `__b3_ablate*` 门控保留于产品码**（不删除），**声明为 B3-P3 复验器械**：

| # | 门控变量 | 落点 | 命中计数 | 默认态 |
|---|---|---|---|---|
| 1 | `__b3_ablate_dnd` | `.../components/.../Sortable.tsx` | `__b3_abl_hit_dnd` | 默认关 |
| 2 | `__b3_ablate_presence` | `.../Blocks/index.tsx` | `__b3_abl_hit_presence` | 默认关 |
| 3 | `__b3_ablate_notif` | `.../NotificationProvider.tsx` | `__b3_abl_hit_notif` | 默认关 |
| 4 | `__b3_ablate_mdstub` | `.../pages/home/Markdown/Markdown.tsx` | `__b3_abl_hit_mdstub` | 默认关 |
| 5 | `__b3_ablate_asmsg` | `.../pages/agents/components/AgentSessionMessages.tsx` | `__b3_abl_hit_asmsg` | 默认关 |
| 6 | `__b3_ablate_delsub` | `.../hooks/agents/useDelegatedSubagentBlocks.ts` | `__b3_abl_hit_delsub` | 默认关 |

- **性质**：默认 `undefined` ⇒ 与无门控**逐字等价**；纯测量插桩，不改产品可见语义。
- **回退方式**：逐文件删除对应门控段（`window.__b3_ablate_*` 分支 + `<pre>`/equalityFn 退化 + 命中计数）。`useDelegatedSubagentBlocks.ts` 回退 = 恢复 `useAppSelector(selectEntities) + useMemo/prevRef` + 删派生 selector/`shallowEqual` 导入（见 `20261009_模块0_F17R7B3P2订阅窄化修复.md §4`）；`Markdown.tsx` 改前快照 = `snap_pre/Markdown.tsx.p2bak`（SHA256 `1B83061C8CEF78F4B727743DBFDC269C30F842D9502CBACB293F2C81B0E46837`）。

## 5. 残余显式登记（不沉默）

| # | 残余 | 性质 | 处置 |
|---|---|---|---|
| R-1 | **B3-P3 真实核 prompt-injection 端到端未跑**——B3-P2 触发为 `store.dispatch(updateOneBlock)`（与真实流式同一条 store action，因果 faithful），未走 §4.13「textarea 注入 → 真实 agent 行为链」 | 需共享核/LLM（当前 down）；拉起共享核 = 跨支线共享面变更（§4.15 需协调）⇒ 超本批授权 | 登记；呈主干按需补（F17 后续可选） |
| R-2 | **crown 可见更新间隔 p95 未直测**（`b3p2fix_live.py` 无 env-keeper，测窗 rAF 节流伪影） | 器械能力边界 | 以 longtask 有无 + 提交 `root_ms` 代理判定；literal raf-gap 复测需 `b3_seq.py` + env-keeper（需核） |
| R-3 | **目标块自身渲染残余 ~10ms**（≤16.7ms 单帧预算内） | 本刀范围外 | F17 后续刀口（流式期目标块渲染抑制 / 多更新叠加） |
| R-4 | **GN-004 观察项** F-02（时间戳疑不一致）/ F-03（hook 行号漂移 `:24` vs `:32-35`）/ F-05（`B3LOC_FINAL` 缺推翻指针）/ F-06（B3 台账缺 task_id）；**§4.16 v32 自报违规**（`B3ABL5` 首跑 ~10min / `B3R7ABL2` 306s >5min） | 登记性 / 元数据 | 已登记备查；v32 违规如实登记 |
| R-5 | **F-08 命名二义**「B3-P2」= spec 批次定义（实施主刀）与 `B3P2_78MS.md`（单提交归因批）共用 | 口径歧义 | spec §15.5 末尾「命名口径登记」区分 |

## 6. GN-004 须落实 1–3 处置回执

| 须落实项 | 处置 | 状态 |
|---|---|---|
| **① 锚点对齐** | 六处锚点更新为「B3-P2 修复已落盘 + 双通道独立验证（因果级闭合）+ B3-P3 真实端到端待（共享核不可用）」+ F17 支线状态 = 已闭合：`f17-core-render-consistency/{note,spec,checklist,tasks}.md` + `current-note.md` + `AGENTS.md`（v34）+ 主控 `converge-s45-render-alignment/spec.md`（§三/§八） | ✅ |
| **② 重复 issue_id** | `20261009_模块0_F17R7B3P2单提交归因与markdown消融.md`：`模块0-20261009-03` → **`-06`**；`20261009_模块0_F17R7B3P2订阅窄化修复.md`：`模块0-20261009-04` → **`-07`**（不动被引正文；复核实测 0 重复组） | ✅ |
| **③ F-07 矛盾** | `20261009_模块0_F17R7B3P2单提交归因与markdown消融.md` 首行「产品码改动**仅一处**」→「**3 处**」+ 更正登记（原文保真保留） | ✅ |

## 7. AGENTS.md 改前/改后（核心资产）

- **改前快照** = `.trae/documents/archive/assets/entry/20261009_F17闭合登记_改前快照/{AGENTS.md,current-note.md}`。
- **AGENTS.md 改前 SHA256** = `2E9ED548B06C3D4CE6EF84101CA1205397A8B4C9CEFBFF460E7D81D5B258FD50`（长度 85566）。
- **AGENTS.md 改后 SHA256** = `343C716EBD48C64E5EBEE62ABD363BA7B9B768A24406E2298F4D1961C656E526`（长度 87756）。
- **current-note.md 改前 SHA256** = `4193D1E890FA1DDB25237D799E048A36DE95FD1E5A81E93612BC557BC2CEB8AA`。
- **current-note.md 改后 SHA256** = `ECE06A8C6497BF8A05FE08A767ABE14AEFFE250C64D4B2E2E9332888ABD03125`。

## 8. 回退

- **全批回退**：以改前快照还原 `AGENTS.md` / `current-note.md`；F17 三件套 + note + 主控 spec 的旧表述以各锚点内联〔原文保真〕+ `archive/anchors/note/` 回溯。
- **门控回退**：见 §4。
- **产品码**：**本批零改动**；B3-P2 修复的独立回退见 `20261009_模块0_F17R7B3P2订阅窄化修复.md §4`。
- **不 commit**。

## 9. 产物索引

| 件 | 位置 |
|---|---|
| 双通道独立验证报告 | `test_reports/f17_r4/d/r6/b3/p0/B3P2_VERIFY.md` |
| 修复变更档 | `.trae/documents/20261009_模块0_F17R7B3P2订阅窄化修复.md` |
| 归因变更档 | `.trae/documents/20261009_模块0_F17R7B3P2单提交归因与markdown消融.md` |
| 审计档 | `test_reports/f17_r4/d/r6/b3/p0/B3_ANCHOR_AUDIT.md` |
| 本闭合登记批留痕 | `.trae/documents/20261009_模块0_F17支线闭合登记.md` |
| 改前快照 | `.trae/documents/archive/assets/entry/20261009_F17闭合登记_改前快照/` |
