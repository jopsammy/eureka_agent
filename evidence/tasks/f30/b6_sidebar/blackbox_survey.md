# f30 · B6 · D5b-anim · blackbox（启动演出）调研报告

> **任务**：D5b-anim（动效细化叶）之 blackbox 调研——弄清「启动演出（bringup）」现状与**可供外部消费的运营信号**，供开关「E+弧呼吸 ↔ 演出完毕 → 圆飞入」联动设计。
> **性质**：纯只读调研（零代码改动）；行号以 2026-10-17/18 工作区快照为准（按语义锚点定位）。
> **读取面**：`modules/模块10_黑盒真相感知/**`（src 全文清单 + AGENTS.md + 关键实现）· `cherry-studio-v1.9/src/main/services/blackbox/**`（index/export）· `src/renderer/src/pages/agents/blackboxHost.ts`（全文）· `AgentNavbar.tsx` 挂载区 · `depDag.assert.test.ts`（反向 allowlist 边界）。

---

## 〇、结论速览（TL;DR）

1. **演出本体 = 模块10 的「启动演出」（bringup）**：居中 CRT 卡片（黑幕灯 + 雪花干扰 + 逐行低保展开 + 收束行 `▕ EUREKA ALIVE`）；**时长是真相的函数**（探针就绪驱动），暖启动典型 **≈2.8s**，冷项超时 3s/项转「不明」后照样收束——**不会无限占屏**。
2. **触发 = 黑盒角（BlackboxCorner）挂载时**（即首次进入 `/agents` 页面时），**每渲染会话一次性**（sessionStorage 守卫）；**与「engage 拨动」当前无任何直接耦合**。
3. **「演出开始/完毕」的正式可订阅事件：不存在**。可选观测面 = **DOM 标记 `[data-blackbox="bringup"]`（现/无）** + `data-revealed`/`data-pending` 属性；主进程仅以 `panelVisibility`（tier③ 租约）感知「演出活跃」，**无 bringup 语义回传**；`@eureka/blackbox` 的 bringup 实现**不在反向 allowlist 内**（开关文件不得 import）。
4. **联动可行性结论**：engage 流程与演出时序**天然可对齐**（engage 链 → 导航 `/agents` → corner 挂载 → 演出 → 收束）；每会话**首次** engage 恰逢首演（自然同步），**后续** engage 无演出（需兜底节拍）。**推荐方案 = DOM 观测（+兜底），零模块10 改动**；「正式信号 + 可选重放」为升级项（需 f9 授权，见 §四闸门包）。
5. 关键边界：演出只在 **corner 挂载（= /agents 页）** 时才可能发生；演出卡片居中悬浮（zIndex 1300）不遮开关（开关在左上角）；engage 冷启动的长耗时（可达数十秒级）发生在**导航之前**——应在弧呼吸循环期度过，与演出时长无关。

---

## 一、演出本体（现状逐项取证）

### 1.1 触发与生命周期

| 事实 | 证据（file:line） |
|---|---|
| 演出挂在「黑盒角」组合件内；随 `BlackboxCorner` 挂载创建 `BringupModel` | `modules/模块10_黑盒真相感知/src/ui/BlackboxCorner.tsx:76-80`（`useMemo(() => new BringupModel…)`；`bringupActive` 初值 = `!bringupAlreadyDone()`） |
| **每次调用挂载即 `bringup.start()`**（若本会话未演过） | `BlackboxCorner.tsx:148-149`（`bringupStartAtRef…; bringup.start()`） |
| **每渲染会话一次性守卫**（HMR/刷新不重弹） | `BlackboxCorner.tsx:58-74`（sessionStorage 键 `eureka.blackbox.bringup.done.v1`；`markBringupDone()` 于收束时调用） |
| 收束 = skip 即刻 / alive 或 settled 后经**停留 deadline**（`max(T_min, 演出总时长 − 已过时间)`，保证「低保演出」播完） | `BlackboxCorner.tsx:132-147`（`scheduler.arm(lingerMs, …)`；①:137-141 公式；②:142-145 收束） |
| 挂载点 = AgentNavbar 右侧 HStack（UpdateAppButton 之后、搜索之前） | `src/renderer/src/pages/agents/blackboxHost.ts:332-333`（`BlackboxCornerMount` = Guard('chain') + HostRoot）；`AgentNavbar.tsx:99-103`（`<BlackboxCornerMount />`） |
| 宿主装配（帧源注入 / 租约 / 面板） | `blackboxHost.ts:86-95`（`createVisibilityGate`；`panelVisibility(open)→gate.acquire('bringup')/release`）、`:280-323`（HostRoot 渲染 Corner + 面板 + 自迭代钮） |

### 1.2 模型语义（`bringupModel.ts`）

| 事实 | 证据 |
|---|---|
| 项超时（>3000ms 无回复）→「不明」 | `bringupModel.ts:25-26` |
| `T_end = max(max T_ready(i), start+T_min)`——**时长是真相的函数，不是动画时长** | `:262-270`（`tEnd = Math.max(this.startedAtMs + this.tMinMs, ...readyAts)`） |
| 收束权 `settled`：全 6 项「已定」（观测或越超时线）且过 `max(start+T_min, max 已定时刻)`；`settled ≠ alive`（不明/不在项如实收束、不宣告 ALIVE） | `:253-259`（`tSettle` 计算），`:235-279`（outcome 全量） |
| 人类「跳过」= 立即收束（缩短动画，不隐藏真相） | `:162-167`（`skip()`）；`BlackboxBringup.tsx:533-548`（按钮） |
| 结局字段 = `{alive, failed, skipped, tEndMs, settled, tSettleMs}` | `:49-66` |

### 1.3 演出呈现（`BlackboxBringup.tsx`）

| 事实 | 证据 |
|---|---|
| 居中固定卡片（420×282 起），CRT 上电三层：黑幕灯包络（~0.86s）+ canvas 雪花（~14fps）+ 内容层（逐行） | 头注 `:1-27`；`LAMP_VEIL_KEYFRAMES :76-90`（总时长 `LAMP_VEIL_TOTAL_SEC ≈0.86s`）；`:422-438`（wrap 样式）；`:553-563`（黑幕层） |
| 逐行「低保」节拍 `ITEM_BEAT_SEC = 0.28s`（每项至少占一个节拍；不快于低保、不慢于真实） | `:110-116`；`revealedCountAt :130-133` |
| **演出总时长（低保全量）** `BRINGUP_TOTAL_SEC = 0.86 + 0.28×(项数−1) + 0.22×2 + 0.4`——本仓项数 = 5 ⇒ **≈2.82s** | `:118-121`；项数见 §1.4 |
| 收束行如实三分：`▕ EUREKA ALIVE` / `N 项不在`（赤）/ `M 项不明`（暗） | `:450-456`、`:520-531` |
| 观测域 DOM 锚（对外可观测）：`data-blackbox="bringup"` + `data-revealed` + `data-pending` | `:459-464` |
| 晃动/撕裂/呼吸等动效包络（实现细节） | `:92-164`（NOISE_*）、`:165-192`（shake 纯函数） |

### 1.4 成员与时长特征

| 事实 | 证据 |
|---|---|
| 链成员 6 探针：N5 主进程事件环+API、KRL-HEALTH 核、N1 桥、N6 渲染、WCH watcher、N7(Vite/DEV) | `probesRegistry.ts:70-80`（N5 `:75`、N6 `:76`、N7 `:77`、KRL `:78`、WCH `:79`；含 phase 名如 `API LISTENING`/`KERNEL READY`/`UI MOUNTED`） |
| 演出序 = 链序去 WCH + DEV 末尾（**共 5 项**） | `spatialOrder.ts:16-35`（`BRINGUP_ORDER`；`:27-30`） |
| `T_MIN_MS = 1200`（人因下限：只影响演出放多久，不影响说什么） | `probesRegistry.ts:18-24`（`:20`） |
| 典型时长 **≈2.8s**（暖）；冷项经 3s 超时转「不明」，**settled 兜底收束**，不无限占屏 | 组合：`BRINGUP_TOTAL_SEC` + `:395`（项超时）+ `:253-259`（settled） |

### 1.5 主进程侧（`cherry/src/main/services/blackbox/`）

| 事实 | 证据 |
|---|---|
| 主进程存在 **BringupRecorder**——消费 chain 帧、记录「每项首次非 UNKNOWN」为导出账本（`bringup.log`），**是导出面记录器，不是面向渲染层的事件面** | `export.ts:56-70`（头注 + 接口）；`index.ts:458`（`new BringupRecorder(Date.now())`）、`:464-465`（chain 帧旁路记录） |
| 渲染层获得的 blackbox IPC 面（preload 投影）= `onPulse/onChain/getSnapshot/panelVisibility/onSnapshot/onExportProgress/renderReport/exportDiagnostics`——**无 bringup 事件** | `blackboxHost.ts:89-95`（帧源四件）、`:126-133`（面板订阅）、`:166-179`（上报）、`:260-271`（导出）；`BlackboxCorner.tsx:160-171`（tier③ 只报 booleans） |

### 1.6 与「engage 拨动」现状关系（重要边界）

- **当前无耦合**：演出由「corner 挂载」（= 进入 `/agents`）触发，与火箭/开关是否「engage」无关；且每渲染会话只演一次（`BlackboxCorner.tsx:58,80`）。
- **天然时序位置**：engage 链（Git Bash→核→API Server→模型→agent，可能数十秒）→ **导航 `/agents`** → AgentNavbar/Corner 挂载 → **演出（~2.8s）** → 收束（linger）→「演出完毕」。
- **每会话首次 engage = 首演对齐**（自然同步）；**同会话后续 engage 无演出**（守卫）→ 需兜底语义。
- 演出卡片居中（`fixed; 50%/50%; zIndex 1300`，`BlackboxBringup.tsx:422-437`）——不遮挡左上角开关。

---

## 二、「可订阅信号」可行性判定（逐候选）

| 候选 | 实况 | 判定 |
|---|---|---|
| preload blackbox 面事件 | 无 bringup 相关事件（只有 pulse/chain/snapshot/exportProgress/panelVisibility/renderReport/exportDiagnostics，见 §1.5） | ✗ 无 |
| 主进程事件/回传 | 仅收到 `panelVisibility(true/false)`（tier③ 采样语义）；**无 bringup 语义回传**；渲染层 `gate` 为 `blackboxHost.ts` 模块内私有 | ✗ 无 |
| `@eureka/blackbox` 导出（`ui/index.ts:18-28` 含 `bringupModel`/`BlackboxBringup`） | **反向 allowlist 仅两路径**（`depDag.assert.test.ts:76-79`：`cherry main/services/blackbox/` 与 `blackboxHost.ts`）——开关新文件 import 即触 depDag 断言红（模块10 AGENTS §3.2 硬边界） | ✗ 禁（越界） |
| **DOM 标记** `[data-blackbox="bringup"]`（+`data-revealed`/`data-pending`） | 演出活跃期间该节点在 DOM；收束即卸载（节点移除）。观测方式 = `MutationObserver`（出现=开始，移除=完毕） | ✓ **可用（最小可靠替代）** |
| sessionStorage 守卫键 `eureka.blackbox.bringup.done.v1` | 可读，但属他模块私有键（版本化 `v1`）——列可选辅助，**不推荐**作为判据 | △ 可选 |

**判定结论：现无正式「演出开始/完毕」事件；最小可靠替代 = DOM 观测；结构化升级 = 模块10 add-only 事件桥（需 f9 授权）。**

---

## 三、联动可行性结论（供动效 spec 使用）

1. **主路径（首演对齐，自然成立）**：开关在导航 `/agents` 后**短窗观测** `[data-blackbox="bringup"]`；节点出现 → 等待移除 → 「演出完毕」→ 圆飞入。若 engage 先完、演出未完，则圆等演出；若演出先完（罕见：engage 链在导航后仍需收尾？——实际导航在 engage 完成后，故通常演出在最后），以「两者皆完」为落圆条件。
2. **兜底（真实缺口）**：观测窗内无演出（同会话二次 engage / corner 未挂 / 异常）→ **最小节拍兜底**：engage 完成 + 弧呼吸最低节拍（建议 1200ms，与 `T_MIN_MS` 同族）→ 圆飞入。
3. **时长边界不冲突**：engage 冷启动长耗时发生在**导航前**（弧呼吸循环期消化）；演出自身受探针与 3s 超时界定（~2.8s 典型、有限），不会把「落圆」拖成分钟级。
4. **失败路径**：engage 链失败 → 不导航（无演出）→ 开关按失败回弹（弧停 + E 退云 + 红环闪 + toast）——与演出无关。

---

## 四、闸门包（无法从代码可靠推定的待决问题）

> 依任务纪律：以下属**真歧义**（产品行为 + 跨模块边界），不臆造；给选项 + 推荐 + 最小代替。

**待决问题 G-BB**：engage 联动blackbox 演出的**信号通道**与**播放政策**以何为准？

| 选项 | 内容 | 影响面 | 备注 |
|---|---|---|---|
| **G-A（推荐 · 最小）** | **DOM 观测 + 兜底**：观测 `[data-blackbox="bringup"]` 生命周期（grace ~4s / 硬顶 ~20s，一次性 deadline）；无演出走最小节拍兜底。**不重放**（首演对齐即主体验；二次 engage 用兜底） | 仅开关侧新增观测 hook（零模块10/主进程改动、零授权） | 与「每次 engage 都有演出」的期望有差（仅首演同步）——**差异明示** |
| **G-B（结构化信号 + 可选重放）** | 模块10 add-only 事件（`start/done/skipped` CustomEvent）由 `BlackboxCorner` 收束处发出；并（可选）将 sessionStorage 守卫改为「engage 可控重放」 | **触模块10**（需 f9 授权 + 构建/测试 + 观测域纪律核对）+ 跨支线登记；主进程零改动 | 收益：每次 engage 同步演出、信号结构化（不依赖 DOM）；成本：模块边界 + 授权链 |
| **G-C（最简 · 纯时间）** | 不消费任何信号：弧呼吸至 engage 完成 + 固定「演出节拍」（建议 2820ms = 现演出总时长）；「圆落=演出完毕」为语义**近似** | 开关侧纯计时（零观测零耦合） | 与真实演出可能错位（演出先完而弧还在呼吸，或反之）——「圆同时飞入」仅表意 |

**推荐**：**G-A**（本轮直接兑现「首演对齐」的主体验；零跨越边界）。**升级路径**：若人类期望「每次 engage 都重放演出 + 严格同步」，走 **G-B**（建议并入 f26 W2「拨动接演出」结算面——f26 spec 输入 5 已登记演出挂载点与降级口径，见 `f26 spec §四 输入5 / WP6`）。

---

## 五、未闭合 / 推断项登记

- 「演出在 engage 流程中的**目标体验**（每次重放 vs 首演对齐）」= 人类裁决面（G-BB）——本报告不代裁。
- `MutationObserver` 观测方案为**设计层可行性**（DOM 锚已实证存在于代码）；**运行期实证**（观测命中率 / 时序）归 D5b 通道 B（届时按 §4.13 器械自检 + 红先证执行）。
- 演出总时长计算依赖项数（现 5 项 ≈2.82s）；若演出成员集随他批变化，兜底节拍常量应引用「演出总时长语义」而非硬编码近似（D5b 实施时以模块10 导出常量语义为准——但**不得 import**，故取「近似值 + 复核点」口径）。
- 主进程 `BringupRecorder` 为导出账本，**不承担联动职责**（按现状留痕；若 G-B 落地，事件源建议放渲染层 Corner 而非主进程）。

---

*D5b-anim 调研产出：2026-10-18 · 仅写 `test_reports/f30/b6_sidebar/**`；模块10 / cherry 只读。*
