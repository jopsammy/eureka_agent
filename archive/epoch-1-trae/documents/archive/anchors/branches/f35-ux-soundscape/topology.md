# f35 · 关键行为音效系统（反馈音景）· 结构面（topology.md）

> **锚位**：四锚点之「结构面」（定形 = `spec.md` / 结构 = 本文件 / 执行 = `tasks.md` / 证据 = `checklist.md`）。
> **定位**：承载工作图 / 点级矩阵 / 冲突图 / 最大独立集 / 委派结构 / 调度设计 / 逐点 brief / 回退 / 证据落点。读者 = 调度者、独立审查方。
> **生命周期**：滚动；变更走 append 区，不覆写已闭合结论。
> **拆点纪律**：点 = 最小可独立闭合交付单元；从交付物反推；矩阵六列；矩阵 → 冲突图 → 独立集 → 调度必须可复算。
> **本波状态**：W3-F 设计已闭合；W4-P4 实现已交付；V1~V4 音景迭代完成、**V4 全冻结并经人类全量批准**；代码级接线完成；运行态受 12:45 整机重启影响（桥/核已由他方恢复、**F34-E guard 未运行**）；**f35 支线总标 = 未闭合**（见 §二十三）。

---

## 〇、单元定位

f35 把「eureka / chatbox 的关键事态」转译为**可听反馈**：17 项语义、20 个可播声音、一份 settings 契约、一套 OS 静音与 chatbox 两音边界。它是一个整体方案而非散件，因为**事件枚举 / 声音资产 / 播放器 / 设置 / 门控 / 测试**必须共享同一份契约；任一处各自造轮子都会产生「第二套拨动」式的多点漂移。

本结构面同时覆盖三段生命周期：

1. **W3-F 设计段**（已闭合）：四锚 + pytheory 核实 + 可执行设计；
2. **W4-P4 实现段**（已交付实现面）：资产生成 + SoundBridge + settings + OS 静音 + chatbox 门控；
3. **W9 人类审批段**（未开始）：20 音逐音听感审批 + chatbox 两音语义确认。

---

## 一、工作图总览

- **根**：f35 音景系统
- **分支（闭包单元）**：
  - **W3-F 设计**（已完成）
  - **W4-P4 实现**（实现面已交付；双通道/人类审批未开始）
  - **W9 人类审批**（未开始；人类门，不派 subagent）
- **当前工作包层（单点工作包）**：**W3-F 9 点 + W4-P4 5 点 + W9 1 点 = 15 点**
- **可选叶层**：W4-P4 的 20 音资产可按 sound ID 再拆叶；不改变 5 点计数。

```mermaid
flowchart TD
  ROOT["f35 音景系统"]
  W3["W3-F 设计（已闭合）"]
  W4["W4-P4 实现（实现面已交付）"]
  W9["W9 人类逐音审批（未开始）"]
  ROOT --> W3
  ROOT --> W4
  ROOT --> W9
  W3 --> W4
  W4 --> W9

  D1["D1 pytheory 核实"]
  D2["D2 settings 契约"]
  D3["D3 17 音清单"]
  D4["D4 OS 静音"]
  D5["D5 chatbox 两音"]
  D6["D6 合成/资产管线"]
  D7["D7 冷却/并发/降级"]
  D8["D8 双通道测试计划"]
  D9["D9 四锚补齐"]
  W3 --> D1 & D2 & D3 & D4 & D5 & D6 & D7 & D8 & D9

  A["A 资产/生成器"]
  B["B SoundBridge/门控"]
  C["C settings store/UI"]
  E["E OS 静音"]
  T["T 双通道执行"]
  W4 --> A & B & C & E & T
  A --> T
  B --> T
  C --> T
  E --> T
  T --> W9
```

**图例**：实线 = 严格依赖边；虚线 = 接口/协同边；装置调度边不入图（见 §六）。

**拟委派树清单**：

```
根 f35 音景系统
 ├─ 分支 W3-F 设计（写面 .trae/specs/f35-ux-soundscape/** + test_reports/f35/w3f/**）【已闭合】
 │    ├─ D1 pytheory 核实
 │    ├─ D2 settings 契约
 │    ├─ D3 17 音清单
 │    ├─ D4 OS 静音设计
 │    ├─ D5 chatbox 边界
 │    ├─ D6 合成/资产管线
 │    ├─ D7 冷却/并发/降级
 │    ├─ D8 双通道测试计划
 │    └─ D9 四锚补齐
 ├─ 分支 W4-P4 实现（group lead；写面 cherry token 逐文件）【实现面已交付】
 │    ├─ A 资产/生成器（新增，无共享写面）
 │    ├─ B SoundBridge/门控（新增 services/soundscape）
 │    ├─ C settings store/UI（token：settings.ts / index.ts / migrate.ts / GeneralSettings.tsx）
 │    ├─ E OS 静音（token：NotificationService.ts + 通知 payload）
 │    └─ T 双通道执行（F40 适配器；test_reports/f35/b3/**）
 └─ 分支 W9 人类逐音审批（人类；主线程排期）【未开始】
      └─ H 20 音逐音听感 + chatbox 两音语义
```

---

## 二、从交付物反推拆点

### 2.1 第 1 步 列交付物

| 交付物 | 候选点 |
|---|---|
| `test_reports/f35/w3f/pytheory_probe.md` | D1 |
| `ledger/w3f_design_brief.md` §四 + settings schema | D2 |
| `ledger/w3f_design_brief.md` §五（17 项 / 20 音） | D3 |
| `ledger/w3f_design_brief.md` §六 + cherry token 清单 | D4 |
| `ledger/w3f_design_brief.md` §七 | D5 |
| `ledger/w3f_design_brief.md` §三 + §3.4 管线 | D6 |
| `ledger/w3f_design_brief.md` §八/§九 | D7 |
| `ledger/w3f_design_brief.md` §十 + `checklist.md` §六 | D8 |
| `topology.md` + `checklist.md` + `spec.md`/`tasks.md`/`note.md` append | D9 |
| `assets/audio/f35/*.wav` + `manifest.json` + `gen_soundscape.py` | W4-A |
| `services/soundscape/**` + 事件适配器 | W4-B |
| `store/settings.ts` + `store/index.ts` + `migrate.ts` + `GeneralSettings.tsx` | W4-C |
| `NotificationService.ts` + 通知 payload | W4-E |
| `test_reports/f35/b3/**` + F40 证据 | W4-T |
| W9 逐音审批记录 | W9-H |

### 2.2 第 2 步 闭合检验

- **D1**：有 PyPI/npm/wheel/许可/离线/确定性证据 → 可独立闭合。
- **D2–D8**：均可由本简报对应章节 + 契约/表/计划独立判定；不依赖产品码 → 可独立闭合（设计面）。
- **D9**：四锚文件齐 + 三段交接 + 双向覆盖 → 可独立判定。
- **W4-A**：20 WAV + manifest + 哈希 + 两跑复现 → 已交付实现面；正式 A5 待 W4-T。
- **W4-B**：单点播放 + 门控 + 冷却/去重 + 失败降级单测 → 已交付实现面；通道 B 待 W4-T。
- **W4-C**：settings schema + 默认 100% + round-trip + 迁移 211 + UI 可达 → 已交付实现面；B10 待 W4-T。
- **W4-E**：Notification `silent` 透传 + eureka payload `silent:true` + 无双响 → 已交付实现面；B9 待 W4-T。
- **W4-T**：通道 A + 通道 B 全绿 + F40 证据齐 → 未开始。
- **W9-H**：20 音逐条记录 + 人类签收 → 未开始。

### 2.3 第 3 步 粒度双界（E1）

- `L_min` = 单个 sound ID 的资产/单条门控分支/单个 settings 字段组/单条 OS 静音契约。
- `S` = 单上下文可稳定完成量：W4-A 一次 20 音可完成；W4-B 一次桥+门控可完成；W4-C 一次 store+UI 可完成；W4-E 一次单文件可完成；W4-T 按 B1–B11 分案。
- **W3-F** 各点均在 `[L_min, S]`；**W4-P4** 各点亦在界内；**W9-H** 按音拆 20 次审批，避免单次过载。

### 2.4 第 4 步 冲突面标注

→ §三 六列矩阵 + §四 冲突图。

### 2.5 良构点五标准核对

| 点 | ①独立闭合判据 | ②产出可交付 | ③写面单一/已声明 | ④上下文可隔离 | ⑤粒度在界内 |
|---|---|---|---|---|---|
| D1–D9 | 是 | 是 | 是（`ledger/` + 四锚 + `test_reports/f35/w3f`） | 是 | 是 |
| W4-A | 是 | 是 | 是（新增 assets/scripts） | 是 | 是 |
| W4-B | 是 | 是 | 是（新增 services/soundscape） | 是 | 是 |
| W4-C | 是 | 是 | 是（cherry token 逐文件） | 是 | 是 |
| W4-E | 是 | 是 | 是（cherry token 逐文件） | 是 | 是 |
| W4-T | 是 | 是 | 是（`test_reports/f35/b3`） | 是 | 是 |
| W9-H | 是 | 是 | 是（审批记录） | 是（人类会话） | 是 |

---

## 三、点级矩阵（六列）

| 点 | 写面（文件 / 函数 / 区段） | 装置 | 依赖 | 验证批次 | 上下文 | **独立闭合判据** |
|---|---|---|---|---|---|---|
| **D1** | `test_reports/f35/w3f/pytheory_probe.md` | 无（离线 Python） | 无 | W3-F | 可隔离 | 当探针记录 PyPI/npm/wheel/许可/离线/确定性证据，应全部可复算，以便 B2 选型复核 |
| **D2** | `ledger/w3f_design_brief.md` §四 + settings schema | 无 | D1（无硬依赖） | W3-F | 可隔离 | 当 schema 含 `enabled/masterVolume/classes/events/focusPolicy/chatbox` 且默认 100% 全开，应可对照 `store/settings.ts` 落地 |
| **D3** | `ledger/w3f_design_brief.md` §五（17 项 / 20 音） | 无 | D1 | W3-F | 可隔离 | 当 17 项与 B0 普查的 MVP 9 + 后续 8 一一对应、20 音无孤立，应通过 A1 双向覆盖 |
| **D4** | `ledger/w3f_design_brief.md` §六 + cherry token 清单 | 无 | 无 | W3-F | 可隔离 | 当 `NotificationService` 透传 `silent` 且 eureka payload `silent:true`，应通过 A8/B9 |
| **D5** | `ledger/w3f_design_brief.md` §七 | 无 | D3 | W3-F | 可隔离 | 当 chatbox gate 只放行 P-01/P-04 语义、其余 18 ID `suppressed:layer`，应通过 A7/B8 |
| **D6** | `ledger/w3f_design_brief.md` §三 + §3.4 | 无（离线探针） | D1 | W3-F | 可隔离 | 当 20 音参数/管线/预算/manifest 字段齐，应可由 W4-A 直接执行 |
| **D7** | `ledger/w3f_design_brief.md` §八/§九 | 无 | D3 | W3-F | 可隔离 | 当冷却/去重/并发/降级参数与判据齐，应可被 A2/A6/A7 逐条断言 |
| **D8** | `ledger/w3f_design_brief.md` §十 + `checklist.md` §六 | 无 | D2–D7 | W3-F | 可隔离 | 当通道 A（A1–A10）+ 通道 B（B1–B11）+ 前置门 + 红先证 + 器械自检 + F40 齐，应可被 B3 直接执行 |
| **D9** | `topology.md` / `checklist.md` / `spec.md` / `tasks.md` / `note.md` | 无 | D1–D8 | W3-F | 可隔离 | 当四锚齐 + 三段交接 + 判据→证据双向覆盖，应通过 SP-01/SP-03/SP-05/SP-07 |
| **W4-A** | `cherry-studio-v1.9/scripts/f35/**` + `src/renderer/src/assets/audio/f35/**`（新增） | 无（离线生成） | D1/D6/D3 | W4-P4 | 可隔离 | 当 20 WAV + manifest + SHA-256 与 §5.2 参数一致、两跑复现，应通过 A5 |
| **W4-B** | `src/renderer/src/services/soundscape/**`（新增）+ 事件适配器 | dev 实例（B3） | D2/D3/D5/D7 | W4-P4 | 可隔离 | 当单 `AudioContext`/单播放出口、门控/冷却/去重/降级单测全绿，应通过 A1/A2/A3/A6/A7 |
| **W4-C** | `store/settings.ts`、`store/index.ts`、`store/migrate.ts`、`pages/settings/GeneralSettings.tsx`（cherry token） | dev 实例（B3） | D2 | W4-P4 | 可隔离 | 当 schema + 默认 100% + round-trip + 迁移 211 + UI 可达，应通过 A4/B10 |
| **W4-E** | `main/services/NotificationService.ts` + 通知 payload（cherry token） | dev 实例（B3；主进程需重启） | D4 | W4-P4 | 可隔离 | 当 `silent` 透传且 eureka payload `silent:true`、无双响，应通过 A8/B9 |
| **W4-T** | `test_reports/f35/b3/**` + F40 证据 | dev 实例 / F40 适配器 | W4-A/B/C/E | W4-P4 | 可隔离（按案） | 当通道 A + 通道 B 全绿 + 每案器械自检/红先证齐，应通过 `checklist.md` CP1 |
| **W9-H** | W9 审批记录（主线程排期） | 人类听感 | W4-T | W9 | 人类会话 | 当 20 音逐条有审批记录且无代批，应通过 `checklist.md` CP2/人类签收 |

---

## 四、冲突图（边型四分类）

### 4.1 边分类

| 关系 | 点对 | 边型 | 处理 |
|---|---|---|---|
| 共享写面（同文件） | D2 ↔ D9（`ledger`/四锚文件） | **串行边** | 同作者串行；W3-F 已串行完成 |
| 共享写面（同文件） | W4-C 内部 `store/settings.ts` ↔ `store/index.ts` ↔ `store/migrate.ts` | **串行边** | 同一 token 持有者串行；先 schema 再 version/migrate |
| 共享写面（同文件） | W4-C ↔ 其它 f26/f28/f29/f39 支线（`settings.ts`/`index.ts`/`migrate.ts`/`GeneralSettings.tsx`） | **串行边** | §4.2.1 cherry token；文件级隔离；不得覆盖他支线区段 |
| 共享写面（同目录，文件不相交） | W4-A（assets/scripts）↔ W4-B（services/soundscape） | **并行边** | 文件级隔离；W4-B 通过 manifest 消费 assets |
| 共享装置 | W4-T ↔ 其它 live 支线（dev 实例/共享核/桥） | **调度边** | OFFSET_REGISTRY + 本实例 CDP；F40 墙；不得重启共享面 |
| 严格依赖 | D1 → D6 → W4-A | **串行边** | D1 结论决定生成器；D6 参数决定资产 |
| 严格依赖 | D2 → W4-C；D4 → W4-E；D5/D7 → W4-B | **串行边** | 设计契约先行 |
| 严格依赖 | W4-A/B/C/E → W4-T | **串行边** | 实现齐才可执行双通道 |
| 严格依赖 | W4-T → W9-H | **串行边** | 双通道全绿才进人类听感（§4.13） |
| 非严格依赖 | W4-A ↔ W4-C（settings 增益可先于资产定） | **并行边 + 风险** | 契约以 D2 为准；资产按 §5.2 |
| 无关系 | W3-F ↔ 其它支线（只读/文档） | **并行边** | 进入独立集 |

### 4.2 冲突图

```
D1 ──(严格)── D6 ──(严格)── W4-A
D2 ──(严格)── W4-C
D4 ──(严格)── W4-E
D5/D7 ──(严格)── W4-B
{W4-A, W4-B, W4-C, W4-E} ──(严格)── W4-T ──(严格)── W9-H
W4-C ══(同文件·串行/token)══ 其它 cherry 支线
{W4-A, W4-B} ──(并行·文件隔离)──
W4-T ──(装置调度·F40/offset)── 其它 live 支线
```

---

## 五、最大独立集（MIS）+ 宽度声明

```
MIS-W3 = { D1, D2, D3, D4, D5, D6, D7, D8, D9 }  （9 点；同作者串行完成）
MIS-W4 = { W4-A, W4-B, W4-C, W4-E }              （4 点；写面不相交，可并行）
MIS-W4-T = { W4-T }                              （1 点；多案可并行，受 F40 墙）
MIS-W9 = { W9-H }                                （1 点；人类串行听感）
```

- **逐对复算（W4）**：
  - W4-A 写 `scripts/f35/**` + `assets/audio/f35/**`；W4-B 写 `services/soundscape/**`；W4-C 写 4 个 cherry 文件；W4-E 写 `NotificationService.ts` + payload。**两两文件不相交**。
  - W4-C 与 W4-E 共享 cherry token **流程**，但不共享文件；token 可同一批申请，写面独立。
  - W4-A/B/C/E 严格依赖 D1–D7（已完成设计），不互为前置；可并行。
  - W4-T 依赖四者，不可提前。
- **B4 取最大核对**：W4 结构宽度 = 4；未人为缩宽。实际宽度 = min(4, 主线程注意力, 失效隔离, 资源护栏)；cherry token 冲突时降为串行/分批，但**不删语义层**。
- **宽度声明**：结构可并行宽 = **4**（W4-A/B/C/E）；W3-F 设计宽 = 1（单设计叶，已串行交付）；W4-T 按 B1–B11 可分案并行（每案独立 F40 证据目录），受单实例/资源门约束。

---

## 六、调度设计（共享装置 / 共享写面）

| 共享面 / 装置 | 调度设计 |
|---|---|
| `store/settings.ts` / `store/index.ts` / `store/migrate.ts` / `GeneralSettings.tsx` | **cherry token 串行**：f35 先登记逐文件表 → 取 token → 单写；后到覆盖=违规；与 f26/f28/f29/f39 区段不得互相覆盖 |
| `main/services/NotificationService.ts` | **cherry token 单写**；D4 一行透传；不与他支线共享该文件 |
| 新增 `services/soundscape/**` / `assets/audio/f35/**` / `scripts/f35/**` | 文件级隔离；无共享；可与其它 W4 叶并行 |
| dev 实例 / 共享核 / 桥 | **OFFSET_REGISTRY + 本实例 CDP**；共享核/桥不重启；W4-T 按本实例口；资源门 ≥6144MB；单实例 ≈2.6GB |
| F40 适配器 | **唯一测试入口**；每案独立墙/证据目录；`case=120s / whole=300s / step=30s / stall=30s`；超时/异常按 PID 树清理 |
| W9 人类听感 | **串行/分批**：20 音按类分批（操作 10 / 提示 7 / 错误 3），每批 ≤10 音；人类可随时暂停；执行者不代批 |
| cherry token 与其它支线 | 按 §4.15/§4.2.1：跨支线写同文件前先取令牌；不得以「同类文件」外推 |

> **不靠减路回避**：冲突一律「排程」（token/分时/offset），不因共享而砍点。

---

## 七、委派结构与深度

### 7.1 中层准入三问

| 分支 | ① 闭包证据 | ② 接口证据 | ③ 净收益 | 结论 |
|---|---|---|---|---|
| **W3-F 设计** | 9 点各有独立闭合判据 | 产出被 W4-P4/W9 消费（brief/四锚/证据） | 单设计叶已覆盖；再拆只会增加接口 | **不建中层**（单叶） |
| **W4-P4 实现** | 5 叶各有独立闭合判据 | 共享组级契约（D2 settings schema / D3 20 音 / D4 token 表 / D8 测试计划）+ **同一 cherry token 窗口** | ≥2 叶共享组级产物与写面窗口 → 建中层可统一 token/契约/收口，净收益 > 开销 | **建 group lead（由子代理承载）** |
| **W9 人类审批** | 每音独立记录 | 消费 W4-T 资产/证据 | 人类门，不需 subagent 中层；主线程排期即可 | **不建中层**（人类门） |

### 7.2 深度

- **W4-P4 group lead** 下可再拆 5 叶；每叶可再按 sound ID / 测试案下钻（可选叶层），但不得越级宣称闭合。
- 深度不设固定级数；每加一层须过「闭包/接口/净收益」三问。
- **W3-F 与 W9** 不嵌套 subagent；W3-F 已完成，W9 为人类。

### 7.3 group lead 的组级契约（W4-P4）

| 组级契约 | 内容 | owner |
|---|---|---|
| G-1 设计基线 | `w3f_design_brief.md` + 四锚 | W3-F（已交付） |
| G-2 settings schema | §四 TypeScript 投影 + 默认 100% | W4-P4 lead |
| G-3 20 音 manifest | §5.2 参数 + 哈希 | W4-P4 lead |
| G-4 cherry token 表 | §6.3 逐文件表 | W4-P4 lead + 集成叶 |
| G-5 测试计划 | §十 + `checklist.md` §六 | W4-P4 lead |
| G-6 收口包 | B3 证据 + W9 审批记录 | W4-P4 lead |

---

## 八、逐点委派就绪 brief

### D1 pytheory 核实（已完成）
- 边界：只写 `test_reports/f35/w3f/pytheory_probe.md`。
- 接口：结论被 D6/W4-A 消费。
- 判据：PyPI/npm/wheel/许可/离线/确定性证据齐。
- 禁区：不得把 pytheory 写入产品运行时依赖。

### D2 settings 契约（已完成）
- 边界：只写 `ledger/w3f_design_brief.md` §四。
- 接口：被 W4-C 消费；与 `store/settings.ts` 对齐。
- 判据：schema + 默认 100% + 迁移 + fail-safe。
- 禁区：不得锁死默认值/音量；不得绕过持久化。

### D3 17 音清单（已完成）
- 边界：只写 §五。
- 接口：被 W4-A/W4-B/W9 消费。
- 判据：17 项 ↔ B0 MVP9+后续8；20 音无孤立。
- 禁区：不得自批听感；不得把 4 项不适用纳入。

### D4 OS 静音（已完成设计）
- 边界：只写 §六 + token 清单。
- 接口：被 W4-E 消费；cherry token。
- 判据：`silent` 透传 + eureka payload `silent:true`。
- 禁区：不得新增第二套通知通道。

### D5 chatbox 两音（已完成设计）
- 边界：只写 §七。
- 接口：与 f26-Q8 语义对齐；被 W4-B 消费。
- 判据：chatbox 只放行 P-01/P-04 语义；其余 18 ID 静默。
- 禁区：不得把 eureka 音景带入 chatbox。

### D6 合成/资产管线（已完成设计）
- 边界：只写 §三 + §3.4。
- 接口：被 W4-A 消费。
- 判据：20 音参数 + 后处理 + manifest + 预算。
- 禁区：不得引入第三方采样；不得跳过响度后处理。

### D7 冷却/并发/降级（已完成设计）
- 边界：只写 §八/§九。
- 接口：被 W4-B/W4-T 消费。
- 判据：参数表 + 降级表可被 A2/A6/A7 断言。
- 禁区：不得用固定长轮询/无界重试。

### D8 双通道计划（已完成设计）
- 边界：只写 §十 + `checklist.md` §六。
- 接口：被 W4-T 消费。
- 判据：A1–A10 + B1–B11 + 前置门 + 红先证 + 器械自检 + F40。
- 禁区：不得以 UI 点选替代行为链；不得跳过前置门。

### D9 四锚（已完成）
- 边界：`spec.md`/`topology.md`/`tasks.md`/`checklist.md` + `note.md`。
- 接口：被 GN-004/人类/W4-P4 消费。
- 判据：四锚齐 + 三段交接 + 双向覆盖。
- 禁区：不改 spec 原文实质；不写 current-note。

### W4-A 资产/生成器（已交付实现面）
- 边界：只写 `cherry-studio-v1.9/scripts/f35/**` + `src/renderer/src/assets/audio/f35/**`。
- 接口：产出 manifest 被 W4-B 消费；token 表已登记。
- 判据：20 WAV + manifest + SHA-256 + 两跑复现 + 预算。
- 禁区：不写运行时依赖 pytheory；不改 `public/`。

### W4-B SoundBridge/门控（已交付实现面）
- 边界：只写 `src/renderer/src/services/soundscape/**` + 事件适配器（cherry token）。
- 接口：消费 D2/D3/D5/D7；被 W4-T 观测。
- 判据：单 `AudioContext`/单播放出口；门控/冷却/去重/降级单测全绿；`__f35_soundlog`/`__f35_gate` 可用。
- 禁区：组件内不得 `new Audio()`/`new AudioContext()`；不得第二套映射表。

### W4-C settings store/UI（已交付实现面）
- 边界：cherry token 四文件。
- 接口：消费 D2；被 W4-B 读取。
- 判据：schema + 默认 100% + round-trip + 迁移 211 + UI 可达 + 试听。
- 禁区：不得覆盖他支线区段；不得直写 localStorage 绕过 store。

### W4-E OS 静音（已交付实现面）
- 边界：`NotificationService.ts` + 通知 payload（cherry token）。
- 接口：消费 D4；被 W4-T B9 验证。
- 判据：`silent` 透传 + eureka payload `silent:true` + 无双响。
- 禁区：不改通知 UI/点击行为；不新增通道。

### W4-T 双通道（未开始）
- 边界：只写 `test_reports/f35/b3/**`。
- 接口：消费 W4-A/B/C/E；F40 适配器。
- 判据：通道 A + B 全绿 + 每案器械自检/红先证 + 六值判定。
- 禁区：直跑测试/绕过 F40/无墙/按名杀进程 = 违规。

### W9-H 人类逐音审批（未开始）
- 边界：审批记录（20 音 + chatbox 两音语义）。
- 接口：消费 W4-T 资产/证据。
- 判据：每音一条记录；执行者不代批。
- 禁区：不得批量代签；不得把「功能通过」当「听感通过」。

**证据落点（双落点）**：

| 点 | 主落点 | 第二落点 | 台账行 |
|---|---|---|---|
| D1 | `test_reports/f35/w3f/pytheory_probe.md` | `ledger/w3f_design_brief.md` §二 | `tasks.md` §四 |
| D2–D8 | `ledger/w3f_design_brief.md` | `checklist.md` §一 | `tasks.md` §四 |
| D9 | 四锚文件 | `note.md` §六 | `tasks.md` §四 |
| W4-A | `test_reports/f35/b3/assets/**` | manifest | `tasks.md` 台账 |
| W4-B | `test_reports/f35/b3/channelA/**` | `__f35_soundlog` 证据 | `tasks.md` 台账 |
| W4-C | `test_reports/f35/b3/channelA/A4*` | `test_reports/f35/b3/channelB/B10*` | `tasks.md` 台账 |
| W4-E | `test_reports/f35/b3/channelA/A8*` | `test_reports/f35/b3/channelB/B9*` | `tasks.md` 台账 |
| W4-T | `test_reports/f35/b3/**` | F40 `result.json` 等 | `tasks.md` 台账 |
| W9-H | W9 审批记录 | `note.md` §六 | `tasks.md` 台账 |

---

## 九、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| f26（Madoka 启闭/模式） | 音景只读 `madokaEnabled` + `phase`；chatbox 两音语义 | f26 单一状态源；Q8 语义 | `settings.madokaEnabled` / `runtime.madoka.phase`（只读） |
| f30（品牌） | 母题 E-A-E 与 sonic tokens | f30 品牌资产（只读） | 无写面 |
| 模块8（IDE） | O-04/O-05/O-06 音效适配 | IDE 拖拽/面板事件 | `RefChipsBar` / `IdeFileTree` / `IdePanelDock`（只读挂点） |
| U6（裁决） | P-02/O-07 音效适配 | 裁决到达/提交事件 | `useU6AwaitingPull` / `U6QuestionCard`（只读挂点） |
| U1/U3（治理） | P-03 拒绝音（区分治理拒绝/普通失败） | 工具终态/deny 证据 | `toolCallbacks` / U1 事件（只读） |
| f24-golden-baseline / F40 | W4-T 证据经 F40 适配器 | F40 唯一入口/墙 | 测试装置窗口 |
| f28/f29/f39（cherry settings 共享） | f35 settings 区段 | cherry token | `store/settings.ts` / `index.ts` / `migrate.ts` / `GeneralSettings.tsx`（串行 token） |

---

## 十、失败回退锚点

| 点 | 回退锚点 |
|---|---|
| D1 | 删除 `pytheory_probe.md`；回到 B0 设计基线；改用替代方案 A 并登记 |
| D2–D8 | 回到 `w3f_design_brief.md` 上一版章节；不删原文，append 修正 |
| D9 | 保留 `spec.md`/`tasks.md`/`note.md` 原文；删除新增 `topology.md`/`checklist.md` 需人类确认（四锚缺失回到 W3-F 前状态） |
| W4-A | 删除新增 assets/scripts；manifest 不齐即整批回退；不产出半套 |
| W4-B | 删除新增 `services/soundscape/**`；回到无音景状态；不影响主流程 |
| W4-C | 回退 settings 字段/迁移 211；旧 profile 不崩；默认静音 fail-safe |
| W4-E | 回退 `silent` 透传；恢复原通知行为；无双响验证重跑 |
| W4-T | 删除 `test_reports/f35/b3/**`；保留 partial 证据；不宣称 PASS |
| **单元级** | 音景未闭合 → 保持默认静音/不发布；不把「设计通过」当「支线闭合」 |

---

## 十一、树级自检（A–E + F）

- **A 结构完整**：D1–D9 双向覆盖（交付物↔点）；W4-A/B/C/E/T 六列填满；边已标型。
- **B 并行合理性**：W4 逐对文件不相交；串行边均有依赖理由；前置真需（D1→D6→W4-A 等）；未人为缩宽（结构宽 4）。
- **C 调度**：每个共享面（cherry token / dev 实例 / F40 / W9）有调度；验证批次合并不冲突。
- **D 可复算**：矩阵→冲突图→MIS→调度可复算；假设清单分离已验证/推断。
- **E 风险**：每点有回退锚点；W4-T 失败不污染主流程；音景故障静默降级。
- **F 树级**：W3-F 单叶无中层；W4-P4 有 group lead（共享契约+token 窗口）；W9 人类门；深度不固定；未越级宣称闭合。

> 通过标准：A–F 全过 + 无「未归因项」。W3-F 设计段 A–F 成立；W4-P4 实现面 A–F 成立（验证面未闭合）。

---

## 十二、假设清单（推断项不得用于合并/拆分）

**已验证（事实 + 证据）**：

1. pytheory 0.57.13 在 PyPI，MIT，pure-python wheel，Python ≥3.10（`pytheory_probe.md` §一）。
2. npm 无 `pytheory` 包（HTTP 404，同上）。
3. `save()` 可离线生成 WAV，`sounddevice` 懒加载（同上 §二）。
4. SINE/PLUCK/MARIMBA 两跑 SHA-256 一致（同上 §三）。
5. `render_score()` 可渲染多音动机（22050×2、0.5s，同上 §四）。
6. `NotificationService.ts` 未透传 `silent`；类型已有 `silent?`（代码复核）。
7. `messageThunk.ts:1663` 是流 `finally` 收口；同文件另有多处 `setTopicLoading(false)`（`:321/:1860/:2888`）。
8. `useMadokaMode.ts` 当前行号为 `:97`（engaging）/`:105`（enabled）/`:121-124`（leave），与 B0 的 `:60/:93` 已漂移。
9. `useU6AwaitingPull.ts:71` 是 question_card 唯一投递闸；补拉同源。
10. `toolCallbacks.ts:150` 是工具 ERROR 分支；`baseCallbacks.ts:142` 是流错误回调。

**推断（不得用于合并/拆分）**：

1. O-09 的「复制/保存/导出成功」可收敛到单一 toast 成功出口（B2 复核）。
2. O-05/O-06/O-08/P-06/P-07/P-08 的当前行号（B0 快照）在 B2 时仍有效（B2 必复核）。
3. 20 音总资产 ≈490KB（按 44.1kHz/16-bit/mono 估算；B2 实测 **490,390 B**）。
4. chatbox 复用 P-01/P-04 资产可被人类听感接受（W9 决定；否则切中性变体）。
5. `focusPolicy='always'` 符合「默认全开」意图（W9 可改）。
6. eureka 通知始终 `silent:true` 不引起用户不满（B2/人类可微调）。

---

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| pytheory 在 B2 复核不可用/许可变化/复现失败 | 重评 D1/D6/W4-A；启用替代方案 A/B/C；登记不升 R（若语义不变） |
| D2 默认 100% 被人类听感否决 | 重评 D2/W4-C；只改默认值/响度，不改契约结构 |
| D5 chatbox 两音被 Q8 语义否决或听感泄漏 | 重评 D5/W4-B/W9；中性变体或调整 gate |
| D4 `silent` 严格口径被人类要求改为「f35 关时恢复 OS 音」 | 重评 D4/W4-E；只改 payload 条件 |
| cherry token 未批 / 与其它支线冲突 | 暂停 W4-C/W4-E；按 §4.15 协同；不私写 |
| 20 音审批中某音不通过 | 只重做该音资产/参数；重审该音；不重开全案 |
| 资源门不满足 / 共享核桥故障 | W4-T 暂停；按 §4.15/§4.16 协同；不盲启 |

---

## 十四、变更区（append-only）

> v1（2026-11-08）：W3-F 初版结构面——建立 W3-F 设计 / W4-P4 实现 / W9 人类审批三段；9 + 5 + 1 点；冲突图与 MIS；group lead 准入；cherry token 调度；双通道与 F40 装置。
> v2（2026-11-08）：W4-P4 实现面交付——资产/桥/settings/OS/chatbox 已落；§十六 append。**验证面未闭合**。

---

## 十五、交接（三段，强制）

- **(1) 工程过程**：读裁决卷 03 + B0 包 + 代码锚点 → 核实 pytheory（离线探针）→ 写设计简报 → 补 topology/checklist → append spec/tasks/note → 本文件 → W4-P4 实现/单测 → §十六 append。
- **(2) 交接状态**：**`未闭合`**。W3-F 设计点 = 已闭合；四锚 = 齐；W4-P4 实现面 = 已交付；W4-T/W9 = 未开始；人类听感/逐音审批 = 未开始。
- **(3) 最终结果**：D1–D9 设计交付；W4-A/B/C/E 实现交付；W4-T/W9-H 的写面/依赖/判据/回退已定义；结构宽 = 4（W4）。**未做**：live、双通道、GN-004、人类签收。

---

## 十六、W4-P4 实现段（2026-11-08 · append-only）

### 16.1 实际执行点

| 点 | 状态 | 写面 | 说明 |
|---|---|---|---|
| W4-A 资产/生成器 | **已交付** | `scripts/f35/**` + `assets/audio/f35/**` | 20 WAV + manifest + notices；两跑 SHA-256 一致；490,390 B。 |
| W4-B SoundBridge/门控 | **已交付** | `services/soundscape/**` | 单 `AudioContext`/单播放出口；gate/cooldown/dedupe/并发/降级；只读适配器覆盖 17 项。 |
| W4-C settings store/UI | **已交付** | store 四文件 + 面板 | 默认 100% 全开；persist 211；迁移；可调/试听/恢复默认。 |
| W4-E OS 静音 | **已交付** | `NotificationService.ts` + `userConfirmation.ts` | `silent` 透传 + eureka 审批 `silent:true`。 |
| W4-T 双通道 | **未开始** | `test_reports/f35/b3/**` | 本波不跑 live；仅单测/静态。 |
| W9-H 人类审批 | **未开始** | W9 记录 | 不代批。 |

### 16.2 调度与写面实况

- cherry TK-1 单写窗口（人类 2026-11-08 授权）；逐文件表已登记 `cherry-write-surface.md` M 组。
- 未改 `CodeToolsService.run()`、claudecode、23333；未写 `public/`；未改他支线触发文件（适配器只读订阅 + `newMessages/addMessage` 动作总线）。
- 测试经 F40：单测 33/33 PASS（证据 `test_reports/f35/w4p4/f40_run10/**`）；核心 `tsgo` PASS；集成/UI 类型 `BLOCKED(resource)`。

### 16.3 回退锚点（本波）

- 资产/生成器：整批删除 `scripts/f35/**` + `assets/audio/f35/**`；不产出半套。
- 桥/面板：删除 `services/soundscape/**` + 回退 store 四文件 f35 区段 + `NotificationService`/`userConfirmation` 两行；恢复无音景状态。
- settings：回退 211 迁移（持久化停留在 210 时 soundscape 缺失 → 读取 fail-safe 静音，不崩）。

> 本段不改变 §一~§十五 已闭合结论；W4-T/W9 仍未开始。

---

## 十七、W4-P6 脚本拆分与审查 HTML 段（2026-11-09 · append-only）

### 17.1 实际执行点

| 点 | 状态 | 写面 | 说明 |
|---|---|---|---|
| W4-P6-S 脚本拆分 | 已闭合（叶级） | `modules/模块15_音景资产/scripts/**` + README/DESIGN 复现句 | core + 20 per-sound + driver + verify_repro；SHA 20/20 不变 |
| W4-P6-H 审查 HTML | 已闭合（叶级） | `modules/模块15_音景资产/REVIEW.html` | 自包含；20 音内嵌；设计/逐音/场景/试听 |
| W4-P6-V 独立复核 | 已闭合（独立） | `test_reports/f35/verify_independent/**` | 重跑 SHA 与 HTML 完整性，全 PASS |

### 17.2 结构变化

- 原 `W4-A 资产/生成器` 中的「单文件生成器」细分为：共享 `soundscape_core.py` + 每音 `sounds/gen_<id>.py` ×20 + 总装配。
- 新增审查入口（人类面）：`REVIEW.html`；不改变运行时契约（catalog 仍指向 module15 WAV）。

### 17.3 边界

> 本段不改变 §一~§十六 已闭合结论；W4-T/W9 仍未开始；F35 未闭合。

---

## 十八、W4-P7 V2 音景优化与 A/B 审查段（2026-11-09 · append-only）

### 18.1 实际执行点

| 点 | 状态 | 写面 | 说明 |
|---|---|---|---|
| W4-P7-D V2 设计+资产 | 已闭合（叶级） | `scripts/*_v2.py`、`sounds_v2/**`、`assets/audio/v2/**`、`ledger/v2_design_brief.md` | 22 音；两跑 SHA 22/22；V1 未动 |
| W4-P7-H V2 审查 HTML | 已闭合（叶级） | `REVIEW_V2.html` | 42 音频 A/B；22 卡；自包含 |
| W4-P7-V 独立复核 | 已闭合（独立） | `test_reports/f35/verify_independent_v2/**` | V1 未动 / V2 22/22 / HTML 42/42 |

### 18.2 结构变化

- V1（现行，20 音）与 V2（候选，22 音）并存；V2 复用 V1 core 的纯函数 + 新增 `soundscape_core_v2.py`（reverb/saturation/lowpass/body）。
- 新语义：`question_asked`（P-02Q 候选）、`root_pacing`（P-12 候选）；未接线。
- 审查面：V1 `REVIEW.html` + V2 `REVIEW_V2.html` 并存。

### 18.3 边界

> 本段不改变 §一~§十七 已闭合结论；V2 未接线；W9/GN-004 未做；F35 未闭合。

---

## 十九、W4-P8 V3 调优与三版对比段（2026-11-09 · append-only）

### 19.1 实际执行点

| 点 | 状态 | 写面 | 说明 |
|---|---|---|---|
| W4-P8-D V3 设计+资产 | 已闭合（叶级） | `scripts/*_v3.py`、`sounds_v3/**`、`assets/audio/v3/**`、`ledger/v3_design_brief.md` | 22 音；两跑 SHA 22/22；V1/V2 未动 |
| W4-P8-H V3 审查 HTML | 已闭合（叶级） | `REVIEW_V3.html` | 64 音频（V1/V2/V3）；22 卡；自包含 |
| W4-P8-V 独立复核 | 已闭合（独立） | `test_reports/f35/verify_independent_v3/**` | V1/V2 未动 / V3 22/22 / HTML 64/64 |

### 19.2 结构变化

- V1（现行）/ V2（候选）/ V3（候选）三版并存；V3 新增 `soundscape_core_v3.py`（去 FM、峰切去鼻音、柔和包络、可控 reverb）。
- 审查面：`REVIEW.html` / `REVIEW_V2.html` / `REVIEW_V3.html` 三份并存。
- 新语义 question_asked / root_pacing 在 V2/V3 有候选资产，仍未接线。

### 19.3 边界

> 本段不改变 §一~§十八 已闭合结论；V3 未接线；W9/GN-004 未做；F35 未闭合。

---

## 二十、W4-P9 V4 去毛刺/圆润调优段（2026-11-09 · append-only）

### 20.1 实际执行点

| 点 | 状态 | 写面 | 说明 |
|---|---|---|---|
| W4-P9-D V4 生成 | 已闭合（叶级） | `scripts/*_v4.py`、`sounds_v4/**`、`assets/audio/v4/**`、`ledger/v4_design_brief.md` | 冻结 8（V4==V3）+ 调优 14；两跑 22/22 |
| W4-P9-H V4 审查 HTML | 已闭合（叶级） | `REVIEW_V4.html` | 86 音频（V1/V2/V3/V4）；22 卡 |
| W4-P9-V 独立复核 | 已闭合（独立） | `test_reports/f35/verify_independent_v4/**` | V1/V2/V3 未动 / V4 22/22 / 冻结 8==V3 |

### 20.2 结构变化

- V1（现行）/ V2 / V3 / V4（候选）四版并存；V4 新增 `soundscape_core_v4.py`（干净合成链：sine 主导+低阶谐波、无/极低 saturation、陡低通、smoothstep 包络、平滑短 IR、末端 fade）。
- 冻结 8 音在 V4 复用 V3 core/参数，保证逐字节相同。
- 审查面：`REVIEW.html` / `REVIEW_V2.html` / `REVIEW_V3.html` / `REVIEW_V4.html` 四份并存。

### 20.3 边界

> 本段不改变 §一~§十九 已闭合结论；V4 未接线；W9/GN-004 未做；F35 未闭合。

---

## 二十一、W4-P10 全冻结接线段（2026-11-09 · append-only）

### 21.1 实际执行点

| 点 | 状态 | 写面 | 说明 |
|---|---|---|---|
| W4-P10-A V4 资产切换 | 已闭合 | `services/soundscape/catalog.ts` | 22 条导入全指 `assets/audio/v4/` |
| W4-P10-B 新语义+迁移 | 已闭合 | `types/catalog/settings.ts` + `store/{index,migrate}.ts` | 22 ID / 19 inventory；settings v2 + 212 |
| W4-P10-C question_asked 触发 | 已闭合 | `services/soundscape/adapters.ts` | `question_card.source` 分流 |
| W4-P10-D root_pacing 触发 | **BLOCKED（闸门包）** | —（需跨支线） | 渲染层无合规事件源；未自造 |
| W4-P10-T 测试 | PASS（46/46） | `services/soundscape/__tests__/*` | F40 vitest + tsgo |
| W4-P10-W typecheck:web | BLOCKED(resource) | — | 1573MB > 1536 |

### 21.2 结构变化

- 运行时音景由 V1 切至 **V4**（catalog 单点）。
- 语义由 17 项/20 音扩展为 **19 项/22 音**（新增 question_asked=P-02Q、root_pacing=P-12）。
- `root_pacing` 触发器需新增 F34-E→主进程→渲染层通道（跨支线协同）；其余接线完成。

### 21.3 边界

> 本段不改变 §一~§二十 已闭合结论；root_pacing 触发器 BLOCKED；live/W9 行为面/GN-004 未做；F35 未全局闭合。

---

## 二十二、W4-P11 root_pacing 跨支线接线段（2026-11-09 · append-only）

### 22.1 实际执行点
| 点 | 状态 | 写面 | 说明 |
|---|---|---|---|
| W4-P11-B 桥路由 | 已闭合（代码级） | `u0_http_bridge.py` | `POST /api/u6/signal`，白名单+token，加法式 |
| W4-P11-G guard 发布 | 已闭合（代码级） | `f34_eureka_guard.py` | delivered 时发无 content notification |
| W4-P11-R 渲染层触发 | 已闭合（代码级） | `services/soundscape/adapters.ts` | `payload.kind===root_pacing` |
| W4-P11-T 测试 | PASS | 测试文件 + `test_reports/f35/root_pacing_wiring/**` | 桥/guard/vitest |
| W4-P11-D 生产部署 | **已部署：桥 + guard** | `u0_http_bridge.py` / `f34_eureka_guard.py`（运行态） | 桥 8770→PID 8400（路由 403/400/200）；guard PID 25800（保守 window=900000、SSE 120s、0 动作、会话数不变）；核未动 |

### 22.2 结构变化
- 新增桥→U6 SSE→主进程→渲染层的 root_pacing 事件链（复用既有 U6 通道）；不改既有语义/桶。
- `root_pacing` 由「目录就绪、无触发器」升级为「代码级接通、待部署」。

### 22.3 边界
> 本段不改变 §一~§二十一 已闭合结论；本段部署已在人类窗口执行（后遇 12:52 整机重启，运行态归零，见 §二十三）；live/MDLT/GN-004 未做；F35 未全局闭合。

---

## 二十三、现状对齐（2026-11-09 13:00 · 整机重启后）

- 12:45:17 意外关机（Kernel-Power 41），12:52:22 重启；**20:21** 共享栈已由他方恢复（核 4096=20004+guardian 8988、桥 8770=3084，新路由在线）；**F34-E guard 仍未运行**；5173/23333 FREE。
- 代码级接线（V4/catalog/question_asked/settings 212/root_pacing 三段）保留；运行态需人类确认后按 STARTUP 重新拉起。
- **F35 未全局闭合**。
