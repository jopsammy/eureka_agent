# f28 · 能力融汇 —— 跨断面接力（note.md）

> **锚位**：f28 的**长程分析中间锚点**（rules-5 §一 锚点⑤）。**跨断面状态接力**，与 `.trae/documents/` 的逐变更留痕分工（后者待执行期产生）。
> **定位**：新上下文接手本支线时，读本文件即可判定「做到哪、为什么、未闭合、从哪接」。
> **生命周期**：随 WP 推进滚动更新；**Task 闭合 / GN-004 审查 / 回退后立即更新**。
> **T5 4 条阻断已裁（2026-10-20）**：C1/C2/C3/C9=A；阻断 4→0、待裁 28→24、未闭 44→42；G10 解除，G3/G4/G5/G6 仍阻塞。
> **T5 B0 输入（2026-10-20）**：T5 B0 语义层已交付统一设计基线 `test_reports/t5/b0/package.md`（四份 B0 + `consistency.md`；9 一致性问题 / 28 待裁）。**设计面可消费；落码待 C-f24-5 十三组前置与阻断项裁决**；本支线四锚状态未因此改变。
> **修订记录 v1（2026-10-15）**：初版（规划期）。
> **修订记录 v2（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（brief §八 / 回退 §十 / 接口 §九；文件所有权图 §6.3；审查记录内既有指向 topology 的裸节号一并归一）；**本节号同步含他锚引用**（同批改 spec/tasks/checklist 三锚）。

---

## 〇、note 元原则（语义标注强制）

| 字段 | 内容 |
|---|---|
| **做到哪了** | **执行期 rev.2（2026-11-03）**：WP6 触核判定已落（不触核）；C3 四能力真机 200（部分）；C5 三面呈现成立（判据整体未闭合）；C4-a~d 成立；C1/C2/C4/C6/C8 未闭合、C7 public 半项当前不可判定。**f28 无一条判据整条「已闭合」**，收口预审 = 闸门包（见 §二十）。 |
| **为什么** | 见 §二 诊断草稿（关键决策及理由）+ §二十（收口预审判定与 GN-004 结论）。 |
| **未闭合项** | 见 §四（原 U 项）+ §二十（rev.2 逐项缺口）。 |
| **接续入口** | 下一断面 = **人类裁 Q1–Q7（`test_reports/f28/closeout_package.md` §五）**；按裁决决定 P0 文档/口径修正与 P1 实现范围。 |

---

## 一、阅读记录（原始材料摘要 · 不做判断）

- **上游**：`.trae/specs/s5-finalization/`（四锚 v4，9 支）。f28 = 支线「能力融汇」，覆盖**备忘点 17**；S5 波次 **W2**（依赖 f23）；装置 **s0601 + ⚠️核授权**；门 **[V] V2**；回退=**cherry/核原生能力（未融汇）**；写面含 `modules/模块3` madoka、U0 桥（`modules/模块0`）、cherry 渲染；闭合判据（S5-C10）=「核回滚/压缩/分叉 + cherry chatbox/会话栏能力在机制/桥/渲染贯通」；协调=与 f26（共享 madoka/U3）、f29（触核错峰）自洽；`modules/模块3` 串行令牌 `f26 → f28`（f29 无 madoka 写面，不占）。
- **教训**（`03_S5规划优质实践记录.md`）：§六（支线 spec 必须落地深化→工作包/闭包/逐次委派级）；§七（先判 spec 层级；整体方案必须作为一条支线，内部再拆并行/嵌套）。
- **方法论**（`02_S5_Spec方法论建设总纲.md`）：§4.6 拆点四步（从交付物反推）；§4.7 拓扑自检 A–E；§4.8 树级自检 F。
- **备忘点 17**：把 opencode 的回滚/压缩/分叉能力做进**机制层、桥层、渲染层**，同样归入 madoka 机制上；**注意幂等架构原则**。核/桌面版均有「回滚对话、压缩对话、分叉」按钮；cherry 原生 chatbox 有删除聊天/修改输入输出/导出（图片或 md）/多选/分支；cherry 左侧会话栏有编辑话题名/导出/重新生成话题名。**「现在是没有的」**；要求**系统性罗列梳理 + 融汇贯通制作融合**；**「合理地融汇贯通，而不是一根筋地搬过来」**（例：压缩之后怎么显示？按钮怎么设计摆放）；**从用户意图对齐出发**。
- **源材料**：
  - 核：`opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts`（路由 `revert`/`unrevert`/`fork`/`summarize`/`init`/`update`(title)/`deleteMessage`/`deletePart`/`updatePart`）；`opencode/packages/core/src/session/revert.ts`（`SessionRevert.stage/clear/commit`，快照恢复）；`opencode/packages/core/src/session/compaction.ts`（`auto/buffer/tokens` 设置 + 摘要模板）。
  - 桥：`modules/模块0_核适配层/u0_http_bridge.py`（端点映射：create_session/send_prompt/event/permission/question/interrupt/messages + 异常映射 + SSE 透传；`{"data": ...}` / 200 空 body 形状）+ `u0_kernel_adapter.py`（唯一碰核）。
  - 机制：`modules/模块3_控制面闸门/{madoka_compiler.py, madoka_orchestrator.py, u3_control_plane_gate.py}`。
  - 渲染：cherry `src/renderer/src/pages/home/Messages/MessageMenubar.tsx`（编辑/删除/重生成/new-branch/多选/保存/导出[plain/image/md/word/notion/yuque]/翻译/复制）；`src/renderer/src/pages/home/Tabs/components/Topics.tsx`（重新生成话题名/编辑话题名/pin/保存笔记/清除/删除 + 导出）；`hooks/useMessageOperations.ts`、`hooks/useTopic.ts`。

---

## 二、诊断草稿（分析判断 · 允许修改）

### 2.1 关键决策及理由

1. **f28 = 一个整体方案，不拆多支线**：核能力 + cherry 能力须**融汇贯通**到机制/桥/渲染三处、**幂等键同源**——拆三层=割裂融汇贯通（教训三 §7.1）。→ 内部拆 8 工作包 + 必要时递归嵌套。
2. **8 工作包，粒度=最小可独立闭合交付单元**：从交付物反推（§4.6），非按工作流。WP0（能力盘点与融汇设计）+ WP1（机制语义/幂等）+ WP2（桥端点适配）+ WP3（chatbox 菜单）+ WP4（会话栏）+ WP5（跨层幂等贯通）+ WP6（触核，条件）+ WP7（收口）。
3. **WP0 是唯一前置（B1）**：能力矩阵（含**幂等键**）与用户意图对齐设计是全部下游的**接口基准**；未冻结矩阵即下游开发=双源漂移。
4. **WP1/WP2/WP3/WP4 并行（B2 宽 4）**：写面两两不相交（`模块3` / `模块0` / cherry `Messages` / cherry `Tabs`）；接口由 **WP0 冻结的矩阵**消解（能力↔核路由↔端点↔幂等键）；渲染对**接口**编程，端到端归 WP5。
5. **不设中层（扁平成立）**：工作包簇结构弱、接口窄（仅三处收口于 WP0 矩阵）；建层=空壳层。WP 内如需再拆，由 WP 执行时自设子锚（递归同构）。
6. **触核判定前置**：核既有路由（revert/unrevert/fork/summarize）**可能已足够**（→不触核）；**仅当贯通确需改核**才走 [V] V2 + WP6。此判定由 WP0 出（避免"先改核再说"）。
7. **幂等键同源是核心**：机制/桥/渲染对同一能力的幂等键**取自 WP0 矩阵**；f28-C6 专判（跨层重复触发幂等 + 静态断言无第二套实现）。
8. **融汇=用户意图对齐（非照搬）**：WP0 强制产出「每能力摆在哪/怎么显示/触发什么」的设计；GN-004 专问「是否两套平行按钮」（备忘点 17 明确禁止形态）。
9. **契约变更走追加批**：若 WP0 判定需新/改 `public/` 契约 → 以**追加批**入场（走 s0601 + [V]），不污染 B2 既有闭合。

### 2.2 独立集/调度要点（可复算）

- 独立集：B1{WP0} / B2{WP1,WP2,WP3,WP4} / B3{WP5,(WP6 条件)} / B4{WP7}（8=1+4+1~2+1）。
- B2 宽 4：开发可并行；活测因单一重栈串行（§4.16）。
- `i18n` key 区段隔离（WP3 独占 `messageMenubar.*` / WP4 独占 `topics.*`，禁跨区段改）；`模块3` 令牌 f26→f28（f29 无 madoka 写面不占）；U0 桥与 f26/f29 区段隔离；`opencode/` 与 f29 错峰。

### 2.3 漂移自检

- 当前路径与上游 S5 topology 一致（W2/依赖 f23/装置 s0601+核授权/回退 cherry 核原生/[V] V2/写面一致/令牌 f26→f28；f29 无 madoka 写面不占）。**未检出漂移。**

---

## 三、审查记录（只追加不修改）

### 审查记录（T1）
- **GN-004 T1（本支线，2026-10-15）= 警示放行（无 HARD / 无 `[SOFT_BLOCK]`）**；登记 SOFT 2 项（F1 坐签序号引用、F2 WP3↔WP4 i18n 独立性）+ 观察 3 项（F3 共享面 AgentNavbar、F4 [V]V2 拉起主体、F5 §4.4 自相矛盾）。**v2 就地修正已闭合**（见 §九）。
- GN-004 T2/T3：[待填充]。

---

## 四、未闭合项（显式列出 · 不沉默）

| # | 未闭合项 | 性质 | 影响/接续 |
|---|---|---|---|
| U1 | **触核是否必要**（核既有路由是否足以支撑全部融汇能力） | 待刺探（WP0 判定） | 决定 WP6 与 [V] V2；不触核则 WP6 记「不适用」 |
| U2 | **契约是否需变更**（是否有能力描述需落为新/改 `public/` 契约） | 待判定（WP0） | 若需→追加批（s0601）；影响 WP1/WP2 接口 |
| U3 | **幂等键在机制/桥/渲染的一致性** | 设计关键（WP0 冻结） | 漂移则回 WP0 重冻矩阵；f28-C6 专判 |
| U4 | f26 compact 接口（`self_compaction_gate`）就绪时序 | 跨支线接口 | WP2 compact 侧消费；未就绪则 f26 侧先以核原生路由 |
| U5 | f29 会话命名链就绪时序与 `useTopic` 区段边界 | 跨支线 | WP4 占位避让；命名链由 f29 主导 |
| U6 | eureka 会话当前是否已部分暴露消息菜单（差异盘点） | 待刺探 | WP3 的现状差异；避免重复实现 |
| U7 | `[V] V2` 未裁决（规划期） | 门未过 | 执行期 WP0 判定后拉起（需触核时） |
| U8 | 与 f25/f26/f27/f30 在 cherry 渲染层的文件级避让细节 | 跨支线 | 执行时按文件所有权图占位避让 |

> **规则**：未闭合项不降级为"默认完成"；同一项连续 2 检查点仍"当前不可判定"→ 触发 L3（rules-5 §2.4）。

---

## 五、接续入口（可操作起点）

- **下一断面 = WP0（能力盘点与融汇设计 + [V] V2 判定门）**（B1，唯一前置）。
- 入口清单（读即可开工）：
  1. 本目录 `spec.md`（不变量/判据/接口/红线）→ 确认 I1（核零改动）/I2（幂等）/I4（唯一碰核=U0）/I5（三处同源）约束。
  2. 本目录 `topology.md §三`（WP0 行）+ `§八`（WP0 brief）+ `§四`（冲突图）。
  3. 源材料：`opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts`、`opencode/packages/core/src/session/{revert,compaction}.ts`、`modules/模块0_核适配层/u0_http_bridge.py`、`modules/模块3_控制面闸门/`、cherry `pages/home/Messages/MessageMenubar.tsx`、`pages/home/Tabs/components/Topics.tsx`。
  4. 上下游：`.trae/specs/s5-finalization/`（f28 一致性）、`.trae/specs/f26-mode-switch-system/`（令牌/compact 接口）。
- **WP0 动作**：读源材料 → 产出能力矩阵（核×cherry×三处落点×幂等键）+ 用户意图对齐设计 → 判定触核（需/不需）与契约（需/不需）→ 若需触核拉起 [V] V2。
- **B2 动作（WP0 后）**：WP1（机制语义/幂等，取 `模块3` 令牌）∥ WP2（桥端点）∥ WP3（chatbox）∥ WP4（会话栏）。

---

## 六、三段交接结构

- **(1) 工程过程**：S5 总规划 v4（9 支）→ f28 立项 → 读上游四锚 + 教训 §六/§七 + 方法论 §4.6/§4.7/§4.8 → 刺探源材料（备忘点 17、核 session 路由 + SessionRevert/SessionCompaction、U0 桥、madoka、cherry MessageMenubar/Topics）→ 产出四锚 + note。
- **(2) 交接状态**：**未闭合**。三值标记：`未闭合`。WP0~WP7 全部 `未开始`。下一断面 = WP0（B1）。
- **(3) 最终结果**：规划期产出四锚 + note（本目录 5 文件）；实现产物为零；验证结论待执行期填充。

---

## 七、七字段交接（rules-5 · current-note 对齐）

| 字段 | 内容 |
|---|---|
| ① 定位 | S5 支线 f28「能力融汇」= 一个整体方案（核回滚/压缩/分叉 + cherry chatbox/会话栏 → 机制/桥/渲染 贯通 + 幂等）|
| ② 上级 | S5 总规划（`.trae/specs/s5-finalization/`）；覆盖备忘点 17 |
| ③ 依赖 | f23（W0 基座）；装置 s0601 + ⚠️核授权；门 [V] V2；`modules/模块3` 令牌（f26→f28；f29 无 madoka 写面不占）；`opencode/` 与 f29 错峰 |
| ④ 阶段 | 规划期闭合（四锚+note 落盘）；执行期未开始 |
| ⑤ 闭合判据 | S5-C10 = f28-C2/C3/C4/C5/C6（本支线细化 f28-C1~C8）|
| ⑥ 未闭合 | U1~U8（见 §四）|
| ⑦ 回退 | cherry/核原生能力（未融汇）；逐 WP 回退见 topology §十 |

---

## 八、终态处理

- （暂无。执行期闭合后：四项终态标注 + 吸收/删除登记。）

---

## 九、v2 修正记录（GN-004 T1 警示放行后 · 就地修正）

> 触发：GN-004 T1 = **警示放行（无 HARD / 无 `[SOFT_BLOCK]`）**。修正范围=**仅本支线目录**，不触 core，保留已达标内容。

| 档 | 级别 | 发现 | 修正动作 | 落点 |
|---|---|---|---|---|
| **F1** | SOFT | 两处引「S5 checklist §二.1『坐签④ 集群+能力』」序号错误 | 序号 ④→**③**，名称对齐上游「集群+能力体验」 | `spec.md`（§二.1 [V]f28-1 行）、`checklist.md`（§三 人类坐签行） |
| **F2** | SOFT | WP3↔WP4 同写 cherry `i18n`（每语言单文件），独立性仅纸面声明 | 采用方案②**同文件 key 区段隔离**（比照 U0 桥区段隔离）：WP3 独占 `messageMenubar.*` 区段、WP4 独占 `topics.*` 区段，禁跨区段/行级覆盖 | `topology.md` §4.3、§4.4、§五 B2、§六、§十一 B；`checklist.md` §二 WP3/WP4；`tasks.md` §二台账 WP3/WP4 |
| **F3** | 观察 | 接口表把共享面写「`i18n`、`AgentNavbar` 邻域」，但 f28 写面=`Messages/`+`Tabs/` 不触 `AgentNavbar` | 共享面改为「`i18n`（仅）」，与 S5 §6.3 f28 行（交集=`i18n`）对齐 | `spec.md` §七、`topology.md` §九 |
| **F4** | 观察 | [V] V2 登记于 WP0（subagent 任务包内），但 [V] 须主线程拉起 | WP0 brief/台账补「判定后交主线程拉起 V2，subagent 不自拉」 | `topology.md` §八 WP0 brief、`tasks.md` §二台账 WP0 行 |
| **F5** | 观察 | §4.4「WP3 ↔ WP4 …写面不相交（`i18n` 占位避让）」自相矛盾 | 改为「除 `i18n` 外写面不相交；`i18n` 以**同文件 key 区段隔离**调度」 | `topology.md` §4.4 |

> 修正后 F1~F5 逐条清（F1/F2 SOFT 已闭合；F3/F4/F5 观察已闭合）。修正仅动本支线 5 档，未触 core。

---

## 十、W1-MODE 执行批（2026-11-01 · M 车道）

**（1）做到哪了（三值）**

| WP | 状态 | 证据 |
|---|---|---|
| WP0 | W0 基线（设计草案；未正式收口） | `test_reports/f28/w0/` |
| WP1 | 叶完成 / 跨层未闭合 | `test_reports/f28/wp1_mechanism/`（11 passed/1 skipped，红先证成立） |
| WP2 | 叶完成 / 未接 handler | `test_reports/f28/wp2_bridge/`（27 passed/2 skipped；`u0_http_bridge.py` 零改动） |
| WP3 | **阻塞**（写面未授权） | — |
| WP4 | **阻塞**（写面未授权） | — |
| WP5 | 机制↔桥贯通完成 / 三处未闭合 | `test_reports/f28/wp5_idempotency/`（8 passed） |
| WP6 | 已完成（判定不触核） | `test_reports/f28/wp6_kernel/kernel_decision.json` |
| WP7 | 未闭合（部分达成） | `test_reports/f28/wp7_closure/SUMMARY.md` |

**（2）为什么**
- 幂等键唯一派生点 = `modules/模块3_控制面闸门/capability_keys.py`（纯函数）；桥层**不自拼键**（源码无 `cap.` 字面量），键由注入的派生器或调用方提供 → 三处同源的结构前提成立。
- `compact` 对外能力 id 保持 `compact`，核路由名 `summarize` 显式映射；`branch` 复用 fork 路由但保留独立 capability id（**不把两种语义硬并为一个键**）。
- 不触核：所需路由均在 `session.ts`，本轮只做桥形状适配；[V] V2 未触发。

**（3）未闭合项**
1. f28-C3：桥端点未接入 `u0_http_bridge.py` 实际 handler（需 f28 WP2 收口授权）。
2. f28-C4/C5：渲染层 `MessageMenubar.tsx` / `Topics.tsx` / `useTopic.ts` **不在 W1-MODE 允许写面** → **阻塞**。
3. f28-C6：三处同源仅两处（机制↔桥）；渲染层缺位。
4. f28-C8：通道 B（MDLT）与回退演练未执行 → 未闭合。
5. 桥层持久化幂等账本未实现（W0 §五 建议分工待架构确认）。

**（4）接续入口**：申请 f28 渲染层写面授权（WP3/WP4）→ 接 `u0_http_bridge` handler → 三处同源断言 → 通道 B。

**（5）本轮 task_id（逐字）**：WP2 `ses_e6788b29dffeOSrIcZ2B9DaS9Q`；WP1/WP5/WP6/WP7 = 主线程（非 subagent）。

**（6）写面自检**：未改 `opencode/`、`u0_http_bridge.py`、`u0_kernel_adapter.py`；`public/**` 指纹核对未变。

---

## 十一、W1-MODE 第二批（2026-11-02 · 渲染层 + 桥 handler + 通道 B）

**（1）做到哪了**
- **WP3**：`useMessageOperations` 增 `capabilityPath` / `callEurekaCapability` / `useEurekaCapabilityActions`；`MessageMenubar` 增回滚/压缩/分叉 3 项（`data-eureka-capability` 锚）；i18n 三语 `messageMenubar.eureka.*` 4 key。16 passed。
- **WP4**：`Topics` 增 `data-eureka-topic-state` 呈现锚 + i18n `chat.topics.eureka.*` 2 key；`useTopic.ts` **零改动**（命名链归 f29）。6 passed。
- **WP2 收口**：`u0_http_bridge.py` 尾部 append 9 条能力端点（revert/unrevert/summarize/fork/title/delete/message/part x2）+ 2 条档位端点；冻结 17 条不动（总数 24→35，`test_u0_blackbox` 已按 add-only 更新）。模块0 全量回归：951 passed / 1 failed（既有 f36 A10f 静态红）。
- **通道 B（offset 25）**：`/#/agents` 模式工具与 `MadokaSwitch` 可见；f28 菜单尝试打开会话 → 消息未加载（`capabilities=0`）→ **当前不可判定**（无消息 fixture；桥旧码亦 404）。

**（2）未闭合**
- f28-C3：handler 已落源码，但**共享桥未重启** → 真机 404；需协同窗口或 SI 私面复跑。
- f28-C4/C5：live 未取证（无消息 fixture）；C6 三处同源缺渲染层实际调用链。
- f28-C8：无通道 B 端到端。

**（3）接续入口**：共享桥协同窗口重启 8770 → 复跑菜单 404→200；准备含助手消息的会话 fixture（或经桥 create+prompt 造一条）再跑 WP3/WP4 CDP。

**（4）本轮 task_id**：WP3 `ses_e63ce12edffeurGEbEclQUHe2n`；WP4 `ses_e63cdff17ffeSbEki1LAt9gug8`；WP2 handler/通道 B/收口 = 主线程（非 subagent）。

---

## 十二、SI 私面补证（2026-11-02 晚）

- SI 私面（桥 28770；替代覆盖，非共享面执行）：`test_reports/f28/wp2_bridge/si_route_hit.json` — revert/fork/unrevert/title 均 **502**（桥已转发，SI 核 24096 未就绪），**非 404** → 路由已挂。
- f28-C3 仍为**部分**：handler 已验路由命中；端到端（真实核/会话）未成（SI 核未拉起）。
- f28-C4/C5 live 仍未取证（无消息 fixture）；C6 三处同源缺渲染层实际调用链。
- SI 已清理（`test_reports/f26/wp3_compaction/si_cleanup.json`；共享 4096/8770 owner 不变）。

---

## 十三、共享桥新码端到端（2026-11-02 晚）

- **f28-C3 端到端绿**：`wp3_chatbox/f28_c3_real_messages.json` — create 200 / title 200 / revert 200 / fork 200（child `ses_e62fa2428ffe61snFXPe6rKj9o`）/ unrevert 200；桥 message 投影 200。
- **C4/C5 CDP 未判定**：`wp3_chatbox/f28_cdp_anchors.json` — reload 后 UI 会话列表无条目（`open=false`），`data-eureka-capability`=0、`data-eureka-topic-state`=0 → **当前不可判定**（非产品红；需可复现的 UI 会话列表 fixture）。
- **C6**：机制↔桥同源仍绿；渲染层实际点击链未取证。
- 共享桥 = 39560（新码）；核 4096 owner 34132 不变。

---

## 十四、UI fixture 诊断（2026-11-02 深夜）

- 起 dev-25 三轮；列表 **15 项存在**（上轮 `open=false` 为探针误判）；但消息区显示 **「Eureka Agent 未绑定模型」** → 不能发消息，`[data-eureka-capability]=0`、`[data-eureka-topic-state]=0`。
- 归因：**环境前置缺失（模型未绑定）**，非产品红；器械自检 = 列表/锚点选择器可用、URL 与 timeOrigin 可读。
- 结论：C4/C5 live **当前不可判定**；需先绑定模型（设置→Provider）或提供已绑定模型的可复现 fixture。
- 设备已清理（`f26/w1/dev25_r3_cleanup.json`）；共享面 owner 不变。

---

## 十五、模型绑定后 live 复测（2026-11-03）

- 人类授权写 DB：eureka.model `''` → `Cherry-deepseek:deepseek-flash`（备份 `db_backup_20261103_020358.db`，sha256 `735DF8C8…7AAD25`）。
- 起 dev-25 四轮：**未绑定模型提示消失**（`f28/wp3_chatbox/f28_live_bound.json: model_hint_absent=true`）。
- 但本轮会话列表 **0 项 / mode tool 0**（上轮同一实例为 15 项）→ 无法打开会话 → `data-eureka-capability`/`data-eureka-topic-state` 仍 0；f28-C4/C5 **当前不可判定**（加载/渲染前置，非产品红）。
- f28-C6 渲染点击链未取证。
- 设备：dev 已清理；**核 4096 owner 34132→40016（guardian 重锚，非本车道指令）**，核 health 200、桥 39560 up；free 8.28→9.68GB。

---

## 十六、深链不可用 → 根因交 f27（2026-11-03）

- **深链不支持**：`Router.tsx` 无 `/agents/:sessionId`；实测 `#/agents/ses_…` = 空白（bodyTextLen 9）。
- **`/#/agents` 亦 0 项**：`agentRow=0 / sessions=0 / modeTool=0` → 侧栏与输入栏未挂载；根因候选 = 无 active agent 自动选中（需手动选）。
- f28-C4/C5、C6、f26 WP3 UI 仍**当前不可判定**（前置：会话面板不挂载）。
- 修复需求（只读交 f27/集成叶，不改码）：`Router.tsx` 加会话深链 + `AgentPage` 自动选中首个 eureka agent。
- 设备：dev-25 六轮已清理；核 4096=36228 / 桥 39560 / 23333=38440；free 7.76→9.39GB。

---

## 十七、激活失败 → agents 列表校验红（2026-11-03）

- `persist:cherry-studio` 无 activeAgentId（A 不可用）；DB eureka 行存在（B 成立，`deleted_at=null`）。
- 点击 Eureka 后主进程日志：**`AgentApiClient: Failed to list agents. Error: Not a valid Agents array.`**（`dev25_r7_launcher_stdout.log`）→ **agents 列表响应未通过 zod 校验**，侧栏/消息区因此不挂载。
- 疑点：行字段 `mcps=null / allowed_tools=null`（schema 可能要求数组），或核 `/agent` 返回形状。
- 影响：f28-C4/C5、C6、f26 WP3 UI 仍**当前不可判定**（非 f28 代码问题）。
- 交办：f27/集成叶或 f31 修 agents 列表校验；修复后一次性复跑。
- 设备：dev-25 七轮已清理；free 8.09→9.61GB；共享 owner 不变。

---

## 十八、C5 接线叶（2026-11-03）

- **授权**：AGENTS §4.2.1 H 组批#5（人类裁「f28 内接（需扩写面）」）。
- **落地**：新增 `R/hooks/useTopicState.ts`（只读选择器：话题防御字段 → 消息 `metadata.eurekaTopicState` → null）；`useMessageOperations.ts` 在能力成功后把真实桥结果投影为 metadata（revert/fork 标记、unrevert 清除）；`Tabs/index.tsx` 调 `useTopicState` 并透传 `getSessionState`；`TopicsTab.tsx` 补 prop 类型；`Topics.tsx` 零改动；`useTopic.ts` 零改动。
- **通道 A**：`useTopicState.f28.test.ts` 12/12 PASS；RED 4 AssertionError（`red_first_RED.txt`）；typecheck 仅 2 条既有错误。
- **通道 B（dev-25 / offset 25）**：真实回合 needle 在 DOM/核 HTTP/核 SQLite 可检索；UI revert/fork 桥 **200**；`window.store` 消息 `metadata.eurekaTopicState` 实测 `revert`/`fork`；home Topics 挂载面注入真实 `agent-session:<cherrySessionId>` topic 后 anchor=**1**，两态 `revert`→`fork`；**agents 页 `.sessions-tab=true` / `.topics-tab=false` / anchor=0**（结构事实）。
- **三值**：C5 数据链/呈现链 **已闭合**；C5 agents 页 anchor **未闭合（结构性阻塞）** —— agents 页会话行由 `SessionItem.tsx` 承载，不在 H 组授权写面。最后一跳建议选项 A：授权 `SessionItem.tsx` 单文件渲染徽标（`useTopicState` 已就绪）。
- **红先证两跑**：`check_c5.py red` = 5 AssertionError；`check_c5.py green` = 20/20 PASS（G14/G15 为结构事实断言，非产品绿）。
- **资源/清理**：起前 avail 13.63GB / 运行后 11.23GB；树 RSS 峰值 1.91GB；自管 PID 精确清理，共享核 4096=30864 / 桥 8770=25880 / 人类 23333=3620 owner 前后不变。
- **证据**：`test_reports/f28/w1/c5_wire_20261103/`（README / c5_live.json / check_c5.py / 两跑文本 / 截图 / pre + diff + 哈希 / cleanup）。

---

## 十九、C5 最后一跳（agents 会话行徽标，2026-11-03）

- **授权**：人类 2026-11-03「f28 内接（需扩写面）」+「授权 SessionItem」→ AGENTS §4.2.1 H 组批#5（仅徽标渲染区段）。
- **落地**：`R/pages/agents/components/SessionItem.tsx` 单文件——`useTopicState()` + `useMemo` 取 `buildAgentSessionTopicId(session.id)` 的 topic 状态；**有状态才渲染** `data-eureka-topic-state` 徽标（`null` 不渲染节点）；复用既有 `chat.topics.eureka.revertState` / `forkState`；新增 `TopicStateBadge` 样式（对齐 `Topics.tsx`）。`useTopic.ts` / `Topics.tsx` / `Tabs/index.tsx` / `TopicsTab.tsx` / `useTopicState.ts` 零改动；无新增 i18n key、无 `public/` 改动。
- **通道 A**：`typecheck:web` 仅 2 条既有测试文件错误（`R2C1DetailSafe.r2c1.test.tsx`）；本次改动零错误。
- **通道 B（dev-25 / offset 25）**：真实回合 needle 三面可检索；真实 UI `revert` → agents 页 anchor=**1** 值 `revert`（仅活动行）；真实 UI `fork` → anchor=**1** 值 `fork`；桥均 **200**。回归：home 两态 `revert`→`fork` 仍可见；无状态会话行几何逐行一致（34×190，除活动行外 badge=0）；f26 三档 `sage/command/madness` 未回退。
- **三值**：**C5 agents 页 anchor = 已闭合**；C5 数据链 / home 呈现链维持已闭合 ⇒ **C5 三面全部已闭合**。f28 支线整体闭合仍待上级/GN-004/人类裁定（C6 等其余判据不在本叶范围）。
- **红先证两跑**：`check_c5_agents.py red` = 6 AssertionError（rc=0）；`green` = 25/25 PASS（rc=0）。
- **器械自检**：`page_is_agents=true` / `sessions_root=true` / `rows=15` / `badge_dom_anchor_hits=1` / `active_row_badges=1` / needle DOM+核 HTTP+核 DB / `ui_round_id_observed=true`。
- **资源/清理**：avail 起 18.76GB → 运行 16.13~16.33GB；树 RSS 1.89GB/10 进程；单次 live 42.2s；自管 PID 精确清理，5198/9358/23358 closed；共享核 4096=30864 / 桥 8770=25880 / 人类 23333=3620 owner 前后不变。
- **证据**：`test_reports/f28/w1/c5_agents_20261103/`（README / live JSON / 两跑 / 4 图 / pre + diff + SHA256 / 资源快照 / cleanup）；变更档 = `.trae/documents/20261103_模块8_f28agents会话行Topics徽标.md`。

---

## 二十、收口预审 rev.2（2026-11-03）

**（1）做到哪了（三值）**

| 判据 | 三值 | 关键证据 / 缺口 |
|---|---|---|
| C1 | **未闭合** | `w0/` 设计基线；WP0 未正式收口、矩阵穷尽无机判 |
| C2 | **未闭合** | `capability_keys.py` 键派生绿；能力语义/运行时幂等未落；生产无消费者 |
| C3 | **未闭合（部分达成）** | 真机 revert/unrevert/fork/title **200**；compact 无 200 + `providerID/modelID` 缺口；生产 handler 裸转发；账本未落 |
| C4 | **未闭合** | C4-a/b/c/d 成立；C4-e 口径归 f29；原生项接桥判据未对齐 |
| C5 | **未闭合（三面呈现成立）** | 数据链 / agents / home 注入式成立；项集合一致性、reload 持久化、f29 对账缺 |
| C6 | **未闭合** | 渲染不传幂等键；桥无账本；**「同源」仅测试契约**；重复 fork 未去重 |
| C7 | **当前不可判定** | 触核判定 + `session.ts` 单文件哈希（弱）；public 无改前基线 |
| C8 | **未闭合** | 无回退演练；回退清单不完整；无双通道聚合；i18n 自身键序红 |

**（2）为什么**
- 首次收口预审把 C3/C5 判为「已闭合」；GN-004 首轮**阻断**指出 C3 假绿（compact 缺证据、生产未消费 capability bridge/keys）、C5 过 claim（项集合/持久化/f29 对账缺）。经实体证据复核后下调为现口径。
- i18n `messageMenubar.eureka` 键序红属 **f28 自身通道 A 红**（首轮误归因他车道，rev.2 已纠正；受「不改 cherry」约束本叶未修）。
- public 指纹仅有当前快照（聚合 `CACF58…7830`，46 文件逐文件可复算）；**无改前基线**，且窗口内有他车道 mtime 变动 → 不能证明 f28 未改 public。

**（3）未闭合项**
1. C1 WP0 正式收口 + 矩阵穷尽机判 + 契约判定冻结。
2. C2 能力语义模块 / 运行时幂等。
3. C3 compact 参数来源 + 生产 handler 消费 capability bridge/keys + 桥层幂等账本。
4. C4 判据口径（C4-e 归 f29；原生项是否接桥）。
5. C5 项集合一致性 / reload 持久化 / f29 对账。
6. C6 渲染幂等键透传 / 桥层账本 / 跨层重复触发 / 重复 fork 去重。
7. C7 public 改前基线；`opencode/` 全树基线。
8. C8 双通道聚合 / 回退 manifest 补全 / 真实回退演练 / i18n 4-key 重排（需授权）。

**（4）接续入口**
- 人类裁 `test_reports/f28/closeout_package.md` §五 Q1–Q7 + 总体 A/B/C。
- 裁决后：P0 = 口径/台账/证据表述；P1 = 实现补齐（见总体 A）。

**（5）GN-004**
- `task_id = ses_e5e5d6337ffed6elt5cQizdkcV`（`subagent_type='GN-004'`，首轮 + resume 复审）。
- 首轮 = **阻断**；rev.2 = **警示放行**（可呈人类裁决，**f28 不可签收**）。

**（6）本叶边界**
- 未起 dev、未碰共享核/桥/Cherry、未改 `public/`/cherry/`opencode/`/`modules/`、未 git。
- 新增：`test_reports/f28/closeout_package.md`、`test_reports/f28/public_fingerprint_snapshot_20261103.json`。


---

## 二十一、做干净批（2026-11-04，人类「不签收，做干净再说」）

**① 做到哪了（三值）**：C3 compact **200 已实测**；C6 fork **同 key 同 child**；C8 回退清单+沙箱演练+双通道聚合已补，i18n f28 自身红清零；C7 强化（public 与 11-03 快照一致、opencode 自 11-01 零修改）；**C1/C2/C4/C5/C7 仍有残余，f28 整体未闭合**。

**② 为什么**：rev.2 明确列出 C3 compact 无 200、C6 重复 fork 未去重、C8 回退清单缺渲染层 7+i18n。本批按「能修则修」：
- compact：桥层从 session→messages 回退解析 `providerID/modelID`，不伪造；
- fork：账本键唯一来源 = `模块3.capability_keys`，渲染层传 `ui-<messageId>` 稳定 requestID；
- i18n：三语言 `messageMenubar.eureka` 字典序；不碰他车道 `message.subagent`。

**③ 未闭合/残余**：C1 WP0 正式收口；C2 能力语义运行时 + f26→f28 令牌；C4/C5 rev.2 残余；C7 无 pre-f28 public 基线；渲染层 UI fork 头取证因 dev-26 `kernel/bridge fetch failed` 未完成。

**④ 接续入口**：`test_reports/f28/w1/clean_20261103/README.md`（总入口）→ §四残余 / §五 C7 / §六事故；人类裁 Q1–Q7 仍待。

**⑤ 事故**：共享核 4096 于 01:22:19 被 guardian respawn（17984→25096）；本叶未执行 kill/restart，真实回合负载间接触发；详见 README §六。

**⑥ 本叶边界**：只改 H 组 + f28 自有模块；未改 `public/`/`opencode/`/`messageThunk.ts`/`useTopic.ts`/`Sessions.tsx`；未重启共享桥；dev-26 按 PID 精确清理；私有桥 28770 已停。

## 二十二、clean2 接力（2026-11-04）

- **做到哪了**：C3 生产桥 9 handler 经 `_build_capability_request` 消费 `CAPABILITY_ROUTES`（12 矩阵 / 9 handler / 11 有核路径 / 10 唯一 method+path）；真机 200/403；C6 dev-26 真实 UI fork 头取证（同 key 同 child + 旧桥两 child 红先证）；C8 渲染面 MDLT + 回退演练修正（drill verdict=true，但 **C8 回退判据未达成**）；C7 public 与 11-03 快照一致。
- **为什么**：C3 残余是「生产不消费路由表」，本轮把路径构造收敛到唯一函数；C6 残余是「UI 头未取证」，本轮用 CDP Fetch 捕获并改写至新码桥；C8 上一轮 drill 存在 `routes_removed` 假绿，本轮改为非自指判定并登记。
- **未闭合项**：C1（WP0 收口） / C2（模块3 令牌与运行时幂等） / C4（C4-e 归 f29） / C5（项集合/reload/f29） / C6（账本失效边、跨层其余能力） / C7（无 pre-f28 基线；git 无 commit） / C8（回退判据未达成；他车道 i18n 红）。**C3 = 未闭合（机器面达成，待 T3）**；C6 = 未闭合（fork 子项达成，限新码桥测试面）；C8 = 未闭合（通道 B 渲染面达成）。
- **接续入口**：`test_reports/f28/w1/clean2_20261103/README.md` / `gate_package.md`；GN-004 首轮 clean2 = **阻断**（H-1 回退假达成、H-2 C3 越级/全量口径、H-3 测试不钉 handler、H-4 I4 跨模块 import），已按 H-1/H-2/H-3 修正、H-4 登记待裁；下一步 = 人类 Q1–Q6 + GN-004 复审。
- **偏差**：`test_f28_capability_ledger.py` 未做改前快照（测试断言，生产无变更）；UI 能力请求经 CDP Fetch 改写至 28770（测试装置，不落盘）；`probe_c3_routes` 的 `mode_restore` 首次 500，随后 `probe_c3_parts` 以默认 preset 恢复 200。
- **副作用**：MDLT 向 f34 测试会话 `ses_e5dbcc9a…` 追加 1 轮 user/assistant 并 revert→unrevert 恢复；未删其历史；建议通知 f34 归属方。
- **证据**：`c3_routes_live.json` / `c3_parts_live.json` / `route_coverage.json` / `mdlt_dev26.json` / `red_first_verified.json` / `rollback_drill.json` / `c7_fingerprint.json` / `pytest_green.txt` / `pytest_red_first.txt` / `pytest_u0_http_bridge*.txt`。

## 二十三、C2 叶：模块3 令牌释放 + 能力语义（2026-11-04）

- **令牌释放登记（append-only）**：人类 2026-11-03 裁「f28 不签收，全部补干净」；f26 机器面已闭 → **f26 → f28 的 `modules/模块3` 令牌正式释放**（2026-11-04）。本叶在令牌内只写 `modules/模块3_控制面闸门/` 的新增文件（`capability_semantics.py` + `test_capability_semantics.py`），未改模块3 既有实现。
- **做到哪了（三值）**：C2 **未闭合（机制侧达成）**——12/12 能力逐项 `eureka_semantic` + `idempotency`（`natural`/`convergent`/`replay`/`creative`/`terminal`/`local`）+ `key_source`（唯一指向 `capability_keys.idempotency_key`，不拼串）；`SEMANTIC_VERSION` / `semantics_for` / `all_capabilities` / `validate_semantics`；纯函数、无 IO、无状态；**不 import 模块0**（I4）。机制侧幂等判据：同输入同键 / 创意型 requestID 区分 / 缺 target·requestID 稳定 `ValueError`（fail-closed）；键来源逐能力与 `capability_keys` 等值。
- **一致性**：能力集合 12/12 ↔ `capability_keys.CAPABILITIES`；`creative` ⟺ `CREATIVE_CAPABILITIES`；`requires_target` ⟺ `_TARGET_REQUIRED`；测试内交叉核对 ↔ 桥层 `CAPABILITY_ROUTES` 集合相等、`local` ⟺ 无核路由（唯一 `export`）。生产不跨模块，仅测试交叉核对。
- **证据**：`test_reports/f28/wp1_mechanism/README.md` / `pytest_green.txt`（24 passed, 2 skipped）/ `pytest_red_first.txt`（2 failed = 2 AssertionError）/ `runtime_idempotency_link.md`。
- **红先证（两跑制）**：`F28_SEMANTICS_RED=1` → 语义缺失（删 export）与分类错误（fork→natural）均 `AssertionError`，证明 `validate_semantics` 非恒真。
- **残余**：① 运行时重复触发 live 归同批 **C6 叶**（`runtime_idempotency_link.md` 当前「待回填」，C6 回填后改「已接 C6」）；② 语义文本口径待组级 T3 / 人类确认（改动按 `SEMANTIC_VERSION` 升版）；③ `replay` 分类暂未使用（保留位，收敛需跨 WP 裁定）。
- **本叶边界**：只写 `modules/模块3_控制面闸门/`（新增）+ `.trae/specs/f28-capability-fusion/`（append-only）+ `test_reports/f28/wp1_mechanism/`；未写 `public/`/`opencode/`/cherry/模块0；未 git；未起 dev；未碰共享核 4096 / 桥 8770；未调用 question。
- **台账**：见 `tasks.md` 行 `f28-c2-20261104`。

## 二十四-α、C2 收口（2026-11-04，C6 回填；**历史，已被 §二十七 S2 更正**）

> 说明：本节与 C1 叶并发追加撞到同一节号（C1 为 §二十四）；以 `-α` 后缀区分，结构性重排归组级。
> **状态更正（GN-004 S2）**：本节原记「C2 已闭合」已失效；现行口径 = **C2 未闭合（机制侧达成；运行时 live 由 C6 新码承接，8770 部署面未生效）**（见 §二十七）。

- **做到哪了（三值，历史原文）**：**C2 = 已闭合（机制侧 + 运行时 live 由 C6 承接）**。机制语义/幂等判据 26 passed / 2 skipped；红先证 2 `AssertionError`；模块3 全包回归 379 passed / 4 skipped。
- **语义 ↔ C6 实现核对（一致）**：`compact` 由 `convergent` 改判 **`replay`**（对齐 `REPLAYABLE_CAPABILITIES` + 内容边界键 + `dedupe=True`）；`revert` 保持 `convergent` 且不纳入回放（核语义收敛）；`fork`/`branch` 为 `creative` 且可回放；`regenerate` 为 `creative` 但不回放。机判：`replay == REPLAYABLE − CREATIVE == {compact}`；测试新增 `test_replay_matches_c6_ledger` / `test_revert_is_not_replayed_but_convergent`。
- **运行时证据（C6 承接）**：`test_reports/f28/wp5_idempotency/`（README / `live_28770.json` verdict=PASS / pytest 两跑）——revert 同 target 一致、compact 同边界 compaction `0→1→1`、fork 同 key 同 child + 删除后新 child（liveness/tombstone）；生产复跑 `test_reports/f28/w1/prod_8770_20261104/`（C3 compact 200 / C6 fork 同 key 同 child = PASS）。
- **口径边界**：8770 启动早于 C6 改动（14:23:42 < 14:35/14:41），部署面仍无 tombstone / compact 内容边界键 → 归 **C6 部署面**残余；C2 运行时判据以当前工作区代码 + 私有桥 28770 为准。
- **证据**：`test_reports/f28/wp1_mechanism/README.md` / `pytest_green.txt` / `pytest_red_first.txt` / `runtime_idempotency_link.md`（状态 = 已接 C6）。
- **残余**：① 8770 部署面（C6）；② 语义文本口径待 T3/人类确认；③ 跨进程 in-flight（C6 登记）。**无闸门包**；f28 整体闭合仍待组级 / GN-004 / 人类裁定。
- **台账**：见 `tasks.md` 行 `f28-c2-close-20261104`。

## 二十四、C1 叶：WP0 正式收口（2026-11-04）

**① 做到哪了（三值）**：**C1 / WP0 = 已闭合（设计面）**。矩阵/意图对齐/契约/触核四件齐；矩阵穷尽真机判 GREEN 两跑；红先证 `extra`/`missing` 两跑均 AssertionError。**f28 整体仍未闭合**（C2–C8 另行判）。

**② 为什么**：rev.2 + clean/clean2 §四 的 C1 残余是「WP0 未正式收口 + 矩阵穷尽无机判 + 意图对齐未冻结 + 契约判定为初步」，不是新增功能缺失。按人类 2026-11-03 Q1-A 与批次 L-C1（补收口记录、不重跑盘点）执行。

**③ 等价证据认定**：`test_reports/f28/w0/` 认定为 `wp0_design/` 等价证据（同源同范围、可复算、原件只读）；冻结时 5 项纠偏（compact 端点定稿 / regenerate 实际通道 prompt_async / branch≠fork / unrevert UI 未实现 / 触核与契约由初步转定稿）见 `wp0_design/README.md §三`。

**④ 机判计数**：核 in-scope 10 唯一 method+path（11 有核路径条目）/ 矩阵行 12 / `CAPABILITIES` 12 / `CAPABILITY_ROUTES` 12 / `session.ts` 28 路由（out 18）/ chatbox 12 按钮 + 24 下拉 key、会话栏 27 key（未知分类 0）/ eureka 锚点 `{revert,compact,fork}`。

**⑤ 判定**：**不触核**（V2 = 不适用（设计不触核）；`session.ts` sha256 `e7cd3f89…47c75`，22734 B，与 wp6 一致）；**不需新增/修改 `public/` 契约**（未写 public/）；条件闸门 **G-C1-1**（C3 的 I4 若改走 public 契约 → s0601）登记待裁。

**⑥ 残余**：R1 `regenerate` 的 `CAPABILITY_ROUTES.path` 复用哨兵（`/session/{sid}/prompt`）≠ 实际 `prompt_async` → 归 C3；R2 `unrevert` 无 UI 触发点 → C5；R3 `part.delete` 保留原生（设计登记）；R4 I4 跨模块 import → C3/人类或 Geass；R5 核全树无 pre-f28 基线（C7 弱闭合口径不变）。

**⑦ 接续入口**：`test_reports/f28/wp0_design/README.md`（总入口）→ `capability_matrix_frozen.md` / `intent_alignment_frozen.md` / `matrix_exhaustive.json` / `red_first.txt`；组级下一步 = 其余叶 + 四锚整合 + GN-004 T3。

**⑧ 本叶边界**：只写 `test_reports/f28/wp0_design/` + 四锚 append-only；未写 `public/`/`opencode/`/`modules/`/cherry、未改 `w0/` 原件；未起 dev；未碰共享核 4096 / 桥 8770；未 git；未调用 question。

**⑨ 台账**：见 `tasks.md` 行 `f28-c1-wp0-20261104`。

## 二十五、全量补干净批 · 组级收口（2026-11-04）

**① 做到哪**：人类 2026-11-03 裁「f28 不签收，全部补干净（无基线如实登记）」→ 组级 lead 拆 6 叶（C1 / C2 / C6 / C45 / C78 / PROD）并全部回收。批次变更档 = `.trae/documents/20261104_模块0_f28全量补干净.md`。

**② 逐项三值（本批后）**：
- **已闭合**：C1（设计面）；C4（rev.2 收窄，人类 2026-11-04 任务指令授权）；C5-1（冻结矩阵唯一源）/ C5-3（f29 对账）。
- **未闭合**：C2（机制侧达成；运行时 live 由 C6 新码承接，8770 部署面未生效）；C3（compact 200 已观测；MDLT v2 正式 BLOCKED(resource)；`map_error` test-only + I4 待裁）；C5（2/3：项集合 + f29 对账闭合；reload 真机 BLOCKED(resource)）；C6（新码 28770 live PASS；8770 部署面仍旧码；PROD 正式 BLOCKED(resource)；O3/in-flight 残余）；C8（i18n 他车道 `message.subagent` 红 + typecheck 基线；回退=沙箱最低口径待人类确认）。
- **当前不可判定**：C7 public 半项（无 pre-f28 基线；已按人类裁定如实登记，**不声称零未授权改动**）。

**③ 为什么**：能机判的补到可复算（矩阵穷尽 / 语义 12/12 / 项集合 / 账本失效边 / 生产复跑 / 回退沙箱）；不能在本批闭合的（资源窗、跨车道 i18n、共享桥部署窗、I4 架构取舍）**一律如实登记为残余 + 闸门包**，不以「补干净」之名假闭合。

**④ 生产复跑（8770 新码 PID 23848）**：
- 前置门：owner/端口三源/桥核健康/档位切换恢复均 PASS；**资源 avail 5.1–5.35GB < 6144MB → 正式四值 = BLOCKED(resource)**（GN-004 S4 修正；`PASS_WITH_NOTE` 撤销）。
- **C3 附带观测（不计 PASS）**：compact 无 body → 200 `{"data": true}`；核 compaction 0→1。
- **C6 附带观测（不计 PASS）**：同 key 两次 fork → 同一 child `ses_e5a8e2e71ffe3N1m7ryWW19aYE`；账本 fork 行 1；反事实断言红先证成立。
- 升格条件：`free ≥6144MB`（目标 8192MB）窗口 + 同一探针（≤120s）复跑全前置 PASS。
- 证据：`test_reports/f28/w1/prod_8770_20261104/`。

**⑤ 残余 / 闸门包**：
1. **G-C6-1 部署窗**：8770 需受控重启加载 C6 新修（tombstone + compact 边界键）；本批未重启。
2. **G-C8-1 i18n 他车道**：A 授权 f28 机械排序 `message.subagent`（补丁未应用）/ B 转 f8·W1-β / C 登记残余。
3. **G-C1-1 / I4**：模块0→模块3 import（A 例外 / B public+s0601 / C 维持未闭合）。
4. **G-C5-1 资源窗**：C5-2 reload MDLT 待 avail ≥6144MB 复跑（当前 BLOCKED，非产品红）。
5. **C6 跨进程 in-flight**：单进程锁已收敛顺序重复；跨进程并发去重未硬互斥（架构取舍）。
6. **C7**：无历史基线（不得伪造）；opencode 文件计数口径差异（8113 vs 6123）已登记。

**⑥ 已知偏差**：
- C5-2 MDLT 资源轮询 240s 超过 MDLT v2「单案 ≤120s」口径（等资源窗导致；登记为流程偏差，不判产品红）。
- C45 单测沿用 `--project renderer`（jsdom）先例（renderer-browser include 在 A 组 token 文件，不可写）。
- C6 live 为 API 级（私有桥 28770）；渲染层 fork 头由 clean2 覆盖。

**⑦ 接续入口**：`test_reports/f28/w1/clean2_20261103/`（前序）→ 本批六叶目录 → `spec.md §16` / `checklist.md §23`；GN-004 T3 见 §二十七。

**⑧ 本批边界**：未写 `public/`；未改 `opencode/` / `useTopic.ts` / `Sessions.tsx`；未重启共享核 4096 / 桥 8770；未 git；dev-32 按 PID 精确清理；共享 owner 前后不变（4096=25096 / 8770=23848 / 23333=26436）。

## 二十六、C1 叶追补：GN-004 T3 H1/H2 整改（2026-11-04）

**① 做到哪了（三值）**：**C1 / WP0 仍 = 已闭合（设计面）**。H1/H2 两项 HARD 已修；O3 作为残余如实登记；f28 整体仍未闭合。

**② 为什么**：GN-004 T3 判阻断——H1「C5 矩阵源三套口径」（w0 / 本冻结矩阵 / spec C5）；H2「compact 键漂移」（冻结 `mid/session` vs C6 实现 `content-...`）。两项都在 C1 基线，按「不重跑盘点」就地修正。

**③ H1 修法**：冻结矩阵新增 §四-2，spec C5 原文 5 项（编辑话题名/导出/重新生成话题名/固定/清除）逐项列入，新增 `f28_wiring = in | out(native)`：`in` = rename / export / session.delete / revert.state / fork.state；`out(native)` = auto-rename / pin / clear / topic-prompt。取代声明：冻结矩阵为唯一真相源（I5），w0 旧矩阵冲突处让位；`c45_20261104/item_sets.json` 的 `matrix_source=w0` 为历史输入，按 §四-2 重判。机判改为**从 md 解析** C5 表。

**④ H2 修法**：compact 键改为 `cap.compact:{sid}:content-<nonCompactionCount>-<sha1(messageIdSequence)[:16]>`（空内容 `content-0-empty`），并写明 w0 `mid/session` 旧公式已被 C6 实现与 live 证据取代（2026-11-04）；机判 ↔ `u0_http_bridge.py:385-413,3601-3606`。

**⑤ O3 残余（不写成已解决）**：边界基于消息 id 序列；编辑既有 part / 切换 provider-model 不改变键 → 可能回放旧响应；本批无资源窗重跑 live，保留为 C6/后续批残余。

**⑥ 证据**：`wp0_design/README.md §九-2`、`capability_matrix_frozen.md §四-2/§五/§六`、`intent_alignment_frozen.md §三`、`matrix_exhaustive.json`（`c5_matrix_source_of_truth` / `compact_key_matches_implementation`）、`red_first.txt`（5 个反事实）、`pytest_or_run.txt`（GREEN 两跑）。

**⑦ 接续入口**：组级 T3 复审（同叶产出）；若 O3 需闭环 → C6/后续批需资源窗重跑 live。

**⑧ 本叶边界**：只写 `test_reports/f28/wp0_design/` + 四锚 append-only；未改 w0 原件；未写 `public/`/`opencode/`/`modules/`/cherry；未起 dev；未碰共享核 4096 / 桥 8770；未 git；未调用 question。

## 二十七、GN-004 T3 首轮阻断 + 整改登记（2026-11-04）

- **GN-004 T3** = `ses_e5a8363f2ffetpbVh88sqy8H1W`（真实拉起，只读审查）。首轮 = **阻断**：H1（C5 矩阵源三套口径）、H2（C1 compact 键与 C6 实现漂移）+ S1–S11。
- **整改**（详见 `spec.md §十八` 表）：
  - **H1/H2 已修**：冻结矩阵为 C5 唯一源（9 行 / in 5 / out(native) 4 + `f28_wiring`）；compact 键改 `content-<count>-<sha1(idSeq)[:16]>`；机判 ↔ 实现；红先证 5 反事实。
  - **S1**：C4 收窄授权留痕（人类 2026-11-04 任务指令原文）。
  - **S2**：C2 统一为「未闭合（机制侧达成；运行时 live 由 C6 新码承接，8770 部署面未生效）」。
  - **S3**：批次变更档 status/步骤/结果回填。
  - **S4**：PROD 正式改判 `BLOCKED(resource)`；200/同 child = 附带观测；`deadline_s=120`。
  - **S5**：C45 240s 流程偏差保留登记；BLOCKED 判定正确。
  - **S6**：C45 RED 退出码改 rc=1（expected-fail 契约）。
  - **S7**：C8 回退改「沙箱最低口径达成（无 live 冒烟；待人类确认）」。
  - **S8**：spec §16 / checklist §23 / note §25 / tasks §八 / topology v8 / current-note 同步。
  - **S9**：模块0 常量改名 `LEDGER_CREATIVE_CAPABILITIES`（与模块3 区分）。
  - **S10**：f26→f28 令牌授权依据 = 人类 2026-11-04 任务指令「释放令牌（f26 机器面已闭）」；f26 人类未闭合项不占 `modules/模块3` 写面；如需 f26 后续写面按 TSL 协同。
  - **S11**：6 叶 `task_id` 已列 tasks §八 + 变更档；本节补列：C1 `ses_e5abf5783ffeMD1XOWSphukR8W` / C2 `ses_e5abf2d2affe7bYeKHOyFA1gpI` / C6 `ses_e5abef935ffeLq3C5roV0X9ugS` / C45 `ses_e5aad5e20ffeWg8UsJRLcgC8RE` / C78 `ses_e5aad35c4ffeCidoH4Zkegm696` / PROD `ses_e5a9519f8ffeNfdTljaD8hIedN`；clean2 GN-004 = `ses_e5d1b2d6cffeWZa2rRWbE2Bwp0`。
- **观察项**：O1 已复跑；O2 已加断言（12 能力表仍为脚本常量，见 §二十八 SOFT-4）；**O3（compact 边界 id 序列盲区）保留残余**；O4–O8 登记。
- **第二轮**：见 §二十八。**第二轮前 f28 不可签收。**

## 二十八、GN-004 T3 第二轮（2026-11-04，append-only）

> **结论：警示放行（CAUTION-PASS）；HARD=0；`[SOFT_BLOCK]` 无；f28 不可签收。**
> 同一 `task_id = ses_e5a8363f2ffetpbVh88sqy8H1W`（续接，真实复审）。
>
> - **H1/H2 已真修**：H1 冻结矩阵为 C5 唯一源（C45 机判解析冻结矩阵、9/5/4、RED rc=1）；H2 compact `content-<count>-<sha1(idSeq)[:16]>` 与实现绑定（`compact_key_matches_implementation=true`、`compact-old` RED）。O3 如实保留。
> - **SOFT 未清（登记，不阻断本批复审，但阻断最终签收）**：
>   1. **S2 残余**：`wp1_mechanism/README.md` / `runtime_idempotency_link.md` / note §24-α / current-note frontmatter 的 C2 已闭合表述 → **已在本轮同步修正**（README/link/note §24-α/current-note frontmatter）；`note §24-α` 保留历史原文 + 更正声明。
>   2. **S4 残余**：current-note 字段 6「f28 生产复跑已 PASS」→ **已改**「正式 BLOCKED(resource)；200/同 child 附带观测」。
>   3. **S1**：C4 收窄授权来源为人类 2026-11-04 任务指令（执行侧引述）；**待人类在终审确认**。
>   4. **O2**：12 能力表仍为 `check_matrix_exhaustive.py` 常量（C5/compact 已解析 md）；**登记残余**。
>   5. **S10**：f26 ack/TSL 仍缺；以人类指令为依据，**f26 后续写面再走 TSL**。
>   6. **S11**：note 现已列全 6 叶 task_id（本节上方）。
>   7. **C8 drill**：S9 仅常量改名，pre 字节恢复证明仍有效；`current post` 已过期（`current_drift_after_drill` 已登记）；未在 S9 后重跑。
>   8. **PROD `preflight.four_value`** 仍为 null（`run_summary` 已正式 BLOCKED）；**登记残余**。
>   9. **C1 H2 红先证**：`compact-old` 覆盖公式分支；`compact_code_missing` 未做 RED 注入；**登记残余**。
>   10. **C2 语义模块生产无消费者**（仅测试导入）；因 C2 已统一为未闭合，不构成假闭合；**登记残余**。
>   11. **C5-3**：f29 对账为只读自分析（无 f29 owner ack）；**登记为占位避让自洽证据**。
>   12. **C8 回退最低口径**：待人类确认是否接受。
>
> **f28 签收条件**：C2/C3/C5-2/C6/C7/C8 残余全部闭合或人类裁 + 人类 `[V]`；本批 T3 仅 `警示放行`。

## 二十六、残余 live 收口（2026-11-04，append-only）

> 前置：8770 于 16:26 受控重启为**新码 23416**（kernelChannel up）；4096=25096；23333=26436 仅观测。

- **做到哪了**：C3/C6 生产面 PASS（8770 新码）；C2 语义校验 PASS 但**无生产消费者**（8770 实际加载 `capability_keys`，未加载 `capability_semantics`）；C5-2 offset 34 前置门资源 FAIL → BLOCKED(resource)；C8 i18n/typecheck 复核。
- **为什么**：任务书前提「8770 已加载 capability_semantics」经静态扫描与运行时行为核实**不成立**；不按前提写口径，如实登记。C5-2 资源门（free 4543.6MB < 6144）未过，故不注入、不报假绿。
- **未闭合项**：C2（G-C2-1 语义生产消费者）；C5-2（G-C5-1 资源窗）；C8 i18n（G-C8-1）；C1-1/I4；C7 public 无 pre 基线（前批）。
- **接续入口**：资源窗恢复后跑 `python test_reports/f28/w1/residual_live_20261104/mdlt_c52.py`（需 dev-34 在跑）；C3/C6 证据可并入组级 GN-004 T3 复审。
- **证据**：`test_reports/f28/w1/residual_live_20261104/{README,run_summary,c3_compact,c6_fork_tombstone,c2_semantics_check,mdlt_c52,cleanup_dev34}.json`。
- **口径**：C3/C6 生产面已闭合 ≠ f28 闭合；本叶不签收、不代签。

## 二十、C2 生产消费 + C5-2 reload 复跑叶（2026-11-04，append-only）

> 前置：8770 = PID 23416（新码，kernelChannel up）；4096 = 25096；23333 = 26436（仅观测）。offset 34。

- **做到哪了**：**C2 已闭合（本叶 scope）**——`capability_semantics` 接成最小生产只读消费者：桥导入即 `validate_semantics()`（fail-closed）+ `capability_semantics_projection()` + `GET /api/capability/semantics`。**C5-2 = PASS（四值）**：真实 dev-34 UI fork/revert × reload，徽标与 localStorage 两轮均保留。**C6/C3 回归 PASS 无回退**。
- **为什么**：C2 此前 `production_hits=[]`（仅测试导入），GN-004 统一为未闭合；本叶补真实生产导入点并用「新进程生产路径 200/12 + 8770 旧码 404 负对照 + 篡改源 AssertionError」三证。C5-2 前次 BLOCKED(resource)；本轮资源窗口（preflight free 6528.6MB）通过并一次 PASS。
- **未闭合项**：① 8770 为改码前进程，**需协同重启窗口**才加载 C2 消费点（禁止单方重启；G-C2-8770-1）；② 新增 `模块0 → 模块3` 只读 import 属 I4/G-C1-1 残余类别（G-C2-I4-1）；③ UI 菜单在 601px 视口外，探针用 DOM `.click()` 派发（Fetch 已证请求真实，G-C5-2-1）；④ C8 i18n/typecheck 他车道红未改判 → 不称双通道全绿。
- **接续入口**：证据 `test_reports/f28/w2/c2_c5_20261104/README.md`；复算见其 §十。**f28 整体未闭合、不可签收。**
- **证据**：`c2_consumer_live.json` / `mdlt_c52.json` / `preflight.json` / `c3_compact.json` / `c6_fork_tombstone.json` / `run_summary.json` / `cleanup_dev34.json`；变更档 `.trae/documents/20261104_模块0_f28C2语义生产消费.md`。

## 二十七、URSL P2c 一等撤销 UI 叶（2026-11-05，append-only）

- **做到哪了**：在 f28 H 组写面加入 URSL 撤销/重做/恢复入口与收据面板；渲染层只构造 intent 并 POST 桥路径，收据字段原样呈现；`OUT_OF_SCOPE` 独立区块（非空必显），`BlockedOutcome` 独立终态。browser-mode 10 passed + 红先证 4 failed/10 passed + 自检 PASS。
- **为什么**：P2c 要求 UI 不重算语义（UM-3/UM-4）且不得把 `OUT_OF_SCOPE` 伪装成 complete；现有 `revert/unrevert/compact/fork` 端口是内核能力面，不能承载 URSL 收据语义。
- **未闭合项**：① 桥无 `/undo` `/recovery` 端点（G-P2C-1）；② 新测试未登记 `vitest.config.ts` browser include（G-P2C-2，A 组集成叶写面）；③ live MDLT 因①前置 BLOCKED，未执行、不报假绿。
- **接续入口**：`test_reports/ursl/p2c_ui_20261105/SUMMARY.md` + `gate_package.md`；复算命令见 `commands.txt`。**f28 整体未闭合、不可签收。**

## 二十八、S-C3 静态收口包（2026-11-07，append-only）

- **角色**：S-C3（f28 静态收口叶）；不跑 live、不改产品码、不写 `public/`/`current-note.md`/rules/根 AGENTS/模块0/3 写面。
- **产出**：`.trae/specs/f28-capability-fusion/ledger/s_c3_package.md`（C1/C2/C4/C6残余/C8 + C7 + Q1–Q7 + 8770 部署面 + P0/P1 最短路径 + 三段交接）。
- **四锚已读**：`spec.md / topology.md / tasks.md / checklist.md`（原文，2026-11-07 10:20-10:35）+ 同族 `note.md`。
- **锚点后新事实**（比本 note 既有 append 更新，必须并入现状）：① 11-05 `i18n:check` 红→绿（canonical 收口，f28 键绿、值零变更）；② 11-06 I4 契约化实现落位（生产者+public schema+模块0 消费者，EVIDENCE 自记 **f28 I4 仍未闭合**，待独立核验/合流/部署）；③ 11-07 10:41 只读实测 8770 owner=11180（start 11-06 22:21:31），4096 owner=9892（start 11-07 09:45:01）；`u0_http_bridge.py` mtime=11-07 08:45:57（含 F3-A 等**非 f28** 变更）→ “8770 仍旧码”需按进程 start/文件 mtime/端点三维重判，见包 §四。
- **状态**：**f28 仍未闭合、不可签收**；Q1 已裁，Q2–Q7 有待裁项；8770 部署未执行；GN-004 T3 仍为警示放行。本包**不宣称 C10/f28 闭合**。
- **资源/wall**：free ≈10.7GB（≥6144）、本进程 RSS ≈82MB（<1GB）；静态只读整理约 25min（超任务 5min 静态口径，登记为流程偏差；无 live/spawn/共享面副作用）。
- **边界**：未写 `current-note.md`、`public/**`、产品码、rules、根 AGENTS、模块0/3 写面；未起 dev；未重启共享面；未触碰 Cherry 23333；未 git；未调用 question。

## 二十九、W4-M2 · Q3/Q5/Q6/Q7 + madoka 令牌消费（2026-11-08，append-only）

> **角色**：W4-M2（f28 madoka 令牌 + 非核能力实现组 lead）。brief = `ledger/w4m2_impl_brief.md`；变更档 = `.trae/documents/20261108_模块0_f28W4M2_Q3Q5Q6Q7实现.md`。

- **① 做到哪了（三值）**：**代码+静态 GREEN（不宣称闭合）**。
  - **Q3 / C3**：生产 handler 消费 `map_error`（`_capability_error_payload`）——用户可见语义文案 + `internal.{name,message,status,code}` 保留；`_forward_capability` 错误语义化。
  - **Q5 / C5**：`useTopicState.ts` 版本化缓存 `{v,state,ts,scope}` + `reclaimTopicStateCache`（malformed/TTL/已删除 home）+ `useTopicState` 订阅 assistants 自动回收；`useMessageOperations.ts` 写 scope。
  - **Q6 / C6**：compact 键 `content-v2-<count>-<sha1(id+parts)[:16]>-<provider>_<model|nomodel>`（修 O3）；`interprocess_key_lock` 目录锁（stale + 有界等待降级）+ dedupe 叠加；`migrate_legacy_compact_keys` 旧键 tombstone（启动执行）。
  - **madoka 令牌消费**：`_forward_capability` 前置 `is_madoka_enabled`；chat 态 503 `madoka_inactive`（带 capability）；不写 f26 madoka 写面。
  - **Q7**：C7 `w4m2/c7_public_authorization_ledger.md`（授权链映射骨架；sha256 待 Geass）；C8 `import_smoke2` PASS + `typecheck_web/node` BLOCKED(resource)。
- **② 为什么**：Q3/Q5/Q6 人类选 B（投资修键/锁/缓存/错误语义）；Q7=投资补证（不伪造）。资源门禁止 typecheck 超 1536MB → 不伪造 PASS。
- **③ 证据（全部经 F40）**：`test_reports/f28/w4m2/{py_green(18P/4S),py_red(3F 预期),py_regress(58P/5S/35sub),c5_green2(20P),c5_red2(1F 预期),c5_ops_green(16P),import_smoke2(PASS),typecheck_web(BLOCKED 1722MB),typecheck_node(BLOCKED≈1559MB)}`。
- **④ 红先证**：Python `F28_W4M2_RED_FIRST=1` → 3 failed / 19 passed（rc=1）；cherry `F28_W4M2_C5_RED=1` → 1 failed（rc=1）。
- **⑤ 未闭合 / 残余**：C3/C5/C6/madoka **live 未跑**；Q6 键格式变更 → **旧 C6 live 证据作废、必须重跑**；跨进程锁超时降级；旧账本迁移=失效（非保留回放）；8770 部署面未生效（TK-6 协同）；C8 typecheck BLOCKED；C7 逐文件 sha256 待 Geass/人类。
- **⑥ 接续入口**：`ledger/w4m2_impl_brief.md` §八/§九；W5 live 窗跑 C3/C5/C6/madoka；8770 按 `s_c3_package §四` 迁移包。
- **⑦ 本叶边界**：未写 `public/` / `current-note` / `opencode/` / f26 madoka 写面；未重启共享核/桥；未 git；未调用 question。**f28 整体仍未闭合、不可签收。**



---

## F03-DEPLOY · 8770 部署窗（F-03=A，2026-11-09，append-only）

- **(1) 工程过程**：读四锚 + F-03 + w4m2/w5 brief + s_c3 部署包 + f36 D15 + coord → 只读基线/账本 → 发现 8770 自 00:17 已运行 W4-M2（Q3 可证）、head 增量=F05-D10、活跃旧键=0 → 静默窗确认（0 客户端）→ head 字节快照 → 00:51 精确 PID 重启（14904→7544，排除核 21340/守护 13600）→ F40 复验 PASS → 清理临时会话 → 证据 + 四锚 append。
- **(2) 交接状态**：**部署面达成**（W4-M2 生产生效；current head 已上 8770）；残余：Q6 live compact（常规档位不暴露，UNDECIDABLE）、DF-2（无原始字节基线）、F05-D10 live（f24）、23333 真人 UI/madoka chat 503 UI。**f28 仍未闭合、不可签收。**
- **(3) 最终结果**：证据 `test_reports/f28/f03_deploy/**`；brief `ledger/f03_deploy_brief.md`；核 4096(21340) 与 23333 未被波及；`public/current-note/DECISION_SHEET` 未改。
- **接续入口**：Q6 live 需指挥档窗口（f26 档位域）；DF-2 需人类决定是否投资原始基线；F05-D10 live 由 f24 承接。
