# f34 · Subagent 无响应仲裁 · 结构面（topology.md）

> **V10.3 冻结覆盖（2026-10-23）**：f34 final 的写入面与验证面按 W1-β R2 + infra train 重排；旧“父会话 user 消息命中”通讯面废弃。**H2=E**：终止/卡死走原子终止帧（= 单条 `TerminalRecord`），父级信号 = 终态投影，不走 `/prompt`；**H4=A**：仅 root 自身 continuation 例外；**H1=A**：人类终止 `cancelled` + `human_terminated`。**R0-M13 修订包已交付（G0-r2）；GN-004 阻断 P0/P1 修复批已落、待复审；R0-M13 已闭合（警示放行级）；R1~R5 未启动**。见 [W1-β 波次重排](file:///d:/eureka_agent/.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md)。

> **M13 覆盖（2026-10-23 已裁；G0-r2 修订批同步）**：终止语义 = 单条 **`TerminalRecord`**（`frameId / idempotencyKey / targetSessionId / parentSessionId / scope / affected / actor / state / cause / requestedAt / confirmedAt / evidence / note? / tags? / reasonCode?`），载体 = **`ClusterTerminateResult.record`**；M2（task error/tool_result）/ M3（后台 task-result continuation）/ M4（terminate IPC）/ M9/M10（事件/状态）均为**同一 record 的投影**；C2/C3 **不再分 frame/receipt 两套**；`parentProjection` 常量（`userMessagesAdded=0` 等）**下沉为测试断言，不作 schema 字段**；**UI 单步 terminate（一次携带 `note/tags/reasonCode`），不再第二步 `sendParentMessage`**；`subagent_state` **不加** `cause`，`subagent_signal` **不加** terminal。（本文旧称「原子终止帧」= 单条 `TerminalRecord` 的同义表述，不另有独立 frame/receipt 语义。）

> **H4=A（措辞修正）**：仅 root 自身 continuation 可以走 user message；**禁止 child→parent 的裸 user prompt；允许结构化 terminal projection / tool_result / frame**。M3 后台注入必须是 kernel 生成的 task-result continuation（`synthetic:true` + `taskResult:true` + `frameId`），不是 child→parent 裸 prompt。

> **锚位**：f34 四锚之「结构面」（定形=spec.md / 结构=本文件 / 执行=tasks.md / 证据=checklist.md / 设计=B0_design.md）。
> **依据**：`ledger/B0_design.md` v7（定向改核）+ 人类 2026-10-19 决策。
> **生命周期**：基线（少变）。

---

## 一、工作图（E / D 双支线）

```
F34（父：无响应仲裁机制 · 定向改核）
├── F34-E（eureka 侧）  ：eureka 运行时 subagent 仲裁 → 接 f27（集群树）
├── F34-D（本工程侧）   ：dev 执行面仲裁 → 外部看护进程
├── f36（基建，独立支线）：核独立看护（停实例不连带杀共享核/桥）→ 加入 W1-β
└── 共享：机制语义（B0_design）+ 测试配方
```

## 二、工作包（点级）

| WP | 归属 | 内容 | 写面 | 依赖 |
|---|---|---|---|---|
| W1 | 共享 | B0 v7 设计定稿（十三审警示放行）→ 人类批准 | `f34/ledger/**` | — |
| W2 | 共享 | 改核 K-1~K-11（逐项 [V] 留痕） | `opencode/**` | W1 |
| W3 | 共享 | 契约变更（`subagent_signal` payload / `graceMs/confirmMs`） | `public/**`（s0601） | W1 |
| W4 | E | F34-E 检测器 + 动作（主进程/桥侧/降级）+ 复用资产 | cherry 主进程 / `模块0` | W2 |
| W5 | D | F34-D 外部看护进程 + 生命周期/freshness | `模块0` + 看护脚本 | W2 |
| W6 | 共享 | 双通道测试（A 16+ / B 4+，含多级、父等待不误伤、自扰不计） | `test_reports/f34/**` | W4/W5 |
| W7 | 耦合 | F34↔F27 接口契约冻结（M2）+ f27 B6 接入 | `f27/**` + 契约 | W1 + f27 ack |
| W8 | 基建 | **f36 核独立看护** | `模块0` / 看护脚本 | 独立支线 |

## 三、点级矩阵（依赖 / 写面 / 闭合判据）

| WP | 严格依赖 | 写面 | 闭合判据 |
|---|---|---|---|
| W1 | — | `f34/ledger/**` | C-f34-1（设计定稿 + 十三审警示放行 + 人类） |
| W2 | W1 | `opencode/**`（授权） | 变更留痕 + 模块回归 |
| W3 | W1 | `public/**`（s0601） | 契约测试 + 人类 |
| W4 | W2,W3 | cherry 主进程 / `模块0` | C-f34-E-2/3 |
| W5 | W2 | `模块0` + 看护脚本 | C-f34-D-2/3 |
| W6 | W4,W5 | `test_reports/f34/**` | C-f34-E/D-3/4（双通道全绿） |
| W7 | W1 + f27 ack | `f27/**` + 契约 | C-f34-2/接口冻结 |
| W8 | — | `模块0` | f36 自闭合 |

## 四、冲突图（写面相交）

- **E-1**：W4/W5/W7 均触**主进程/shared faces** ⇒ 串行/错峰（§4.15）。
- **E-2**：W2（改核）+ W8（核独立化）均触核/核宿主 ⇒ 须协同通告 + 核重启窗口。
- **E-3**：W6（测试）与 W4/W5 共享 dev 实例 ⇒ offset 领用，不互判阻塞。

## 五、独立集与调度

- **W1 独立**（只读设计）。
- **W2/W3 串行**（改核 → 契约）。
- **W4 ∥ W5 ∥ W8**（不同落点，可并行；涉 shared face 时错峰）。
- **W6** 待 W4/W5 落地后。
- **W7** 待 W1 + f27 ack（M2 冻结点）。

## 六、委派

- 设计取证：`general` 子代理（已做，`ledger/v3/**`）。
- 实现：主线委派（E/D 分线）；改核项逐项 [V] 留痕。
- 审查：GN-004（十三审警示放行后每检查点 + T3）。

## 七、失败回退

- 设计回退 = `note.md` §⑫/§⑮ + `ledger/v3/**`。
- 改核回退 = 逐项快照（rules-6 变更档 + 回滚点）。
- 契约回退 = s0601 CHANGELOG。

---

*文件：`topology.md`｜2026-10-19 v2｜依据 B0_design v7*

---

## 八、2026-11-01 W1 门位与回退点（append-only）

> 依据：人类批#2 裁决 #5（root-auto 留 S5 残余）+ W1-INFRA 组级派发；本叶全离线核查，未执行 live。

### 8.1 门位（两类，互不阻塞）

```
f34 收口
├── 门位 A：T2/T3 真机窗口门（W1 同窗，本叶已备齐前置）
│    前置链：窗口协同 → offset 实例 → 部署态(M2/M3) → 短窗口实测 → 红先证+器械自检
│    阻塞面：共享核 4096 当前无监听；运行期部署态未确认
│    通过面：T2 七环 + T3 七环全绿（零父 user message 硬判据）
└── 门位 B：root-auto 真实路径（S5 残余，不在 W1 同窗）
     前置链：真实 provider/真实核 → syntheticContinuation=true / newTurn=false
     阻塞面：fake E-d 不可代；无合法 root busy 无 in-flight 样本
```

### 8.2 写面与装置

| 面 | 权限 | 说明 |
|---|---|---|
| `.trae/specs/f34-subagent-hang-guard/**` | 本支线可写 | 四锚 + note |
| `.trae/documents/**` | 可写 | 变更档 `20261101_模块0_f34_W1Live前置核查.md` |
| `test_reports/f34/w1/**` | 可写（本批） | 前置清单 |
| `test_reports/f34/w1_live/**` | 后续执行叶可写 | live 证据落点 |
| `test_reports/f34/w0/**` | **只读** | 离线基线，不得覆写 |
| `test_reports/f27/r9/t3t5/probes/**` | **只读引用** | T2/T3 事实执行器（`v4_probe.py`） |
| 共享核 4096 / 共享桥 8770 | **禁启停、禁替换** | 只在已运行时只读消费；跨线重启须协同通告 + 人类裁决 |

### 8.3 回退点

| 触发 | 回退到 | 说明 |
|---|---|---|
| 前置 §1（协同）失败 | 停手 + 落协同锚点 | 不得"先跑再说" |
| 前置 §2（offset）失败 | 换 offset 重来 | 不得抢他人实例、不得用 baseline 9333 |
| 前置 §3（部署态不可判定） | 判「当前不可判定」 | 不得据源码在位判绿；不得自行起核 |
| T2/T3 执行中装置自检失败 | 该案判「当前不可判定」 | 不得报产品红（器械假红先例：D-B5-1 / D-3a'） |
| T2/T3 判据口径冲突（actor/state/cause） | 返回闸门包交 GN-004 | 不得自行选一套判据判绿 |

> **本拓扑追加不改变 §一~§七 的 WP 结构与依赖；门位 A 属 W6（双通道测试），门位 B 属 W6 残余。**


## 九、2026-11-02 W1 真机窗口执行后的门位（append-only）

- **门位 A（T2/T3 真机窗口）**：已执行（22:46–23:16），**不再阻塞**；但结论未全绿：T2 缺 guard 三环、T3-5 红。
- **新增门位 C（T3-5 在途孙会话终止）**：B 被 human 终止后，C1/C2（尚在模型调用、未落工具）仍 running；属产品面缺陷，需裁决。
- **门位 B（root-auto）**：不变，仍 S5 残余。
- 拓扑结构未变（无新增 WP/依赖）；仅门位状态更新。共享面 owner 前后不变。

## 十、2026-11-03 守卫三项修复的门位（append-only）

- **门位 D（② 真实核 record 归因）**：守卫侧投影已修；真实 `TerminalRecord` 的
  `actor=human` 来自 Cherry 既有终止链，改它需授权
  `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`
  （L5501-5544 / L5618-5751 / L5675-5684）→ **人类授权门**。核侧无需改。
- **门位 E（live 复验）**：①②③ 离线单测绿，但 T2/T3 live 未重跑 ⇒ 产品级三值
  **未闭合 / 当前不可判定**；由 GL 排程单窗同目标样本。
- 拓扑结构未变（无新增 WP/依赖）；本轮未起 dev / 未碰共享面。共享面 owner 前后不变。


---

## 2026-11-03 结构面补记（append-only）：I 组归因写面

- 本次改动落在既有 I 组三文件（EurekaAgentService / F34EMainActionServer / 其测试），
  **无新增节点/边/分支**；拓扑结构与调度不变。
- 守卫侧仍为单进程 tick 驱动；T3-1 计量在 live 驱动（guard_case）修正，不改变拓扑。

## 十一、2026-11-03 收口准备的门位更新（append-only）

- **门位 E（live 验证）**：状态由「T2/T3 live 未执行 → 产品级三值未闭合 / 当前不可判定」
  更新为：**T2 + T3-1/T3-2/T3-4（同一样本 `t3_record_20261103`）技术面绿、可条件签收**；
  T3-5 仍 **当前不可判定**（N6/N7/N13 待裁）；T1/T8 为历史旧证据（**不属 W1 同窗**）。
- **门位 F（支线总闭合）**：`C-f34-3`（含根策略真实样本 + case 0）/ `C-f34-4` **未达成** ⇒
  支线总闭合硬阻断；`CP-f34-2 / CP-f34-final` 保持未闭合；root-auto 留 S5 残余。
- **门位 G（锚点登记）**：`C-f34-5` 由本批四锚 append 闭合（checklist §十九 / note 新段 / 本节 / spec 证据指针）。
- 拓扑结构、WP 层级、并行宽不变；本轮无 dev / 无 CDP / 共享面 owner 前后不变。



---

## 十二、2026-11-04 root-auto 红队样本拓扑定位（append-only）

- 拓扑：**单叶 + 共享核/桥 attach**；不新增 dev 实例（避免触发 guard `avail < 6144` 的 `resource_guard_stop`，也不触碰人类 Cherry 主行动 sidecar）。
- 攻击装置：本地 provider 上游（127.0.0.1:1234）+ 临时 provider 可用性注入；装置与证据落 `test_reports/f34/w1/redteam_20261104/**`。
- 终止路径：`kernel_direct`（`--no-main-action`），`terminatedBy=f34d_hang_guard`；main-action 路径未覆盖（见 spec 边界）。
- 资源：pre 8665MB / post 8245MB；4096=25096、8770=23416 前后不变；1234 释放；单案 18.9s。

---

## 十三、2026-11-04 C-f34-3 Cherry 主行动样本拓扑定位（append-only）

- 拓扑：**2 个 dev 实例并存**（本叶 dev-40 = offset 40：vite 5213 / cdp 9373 / api 23373；邻支线 dev-34 = 5207/9367/23367 在场，**未触**）+ 共享核 4096 / 桥 8770 attach 只读。
- **共享面冲突处置（sidecar）**：`f34e_main_action.json` 是单文件共享面；dev-34 先写、本叶 dev-40 后写。守卫一律使用**私有 sidecar 副本**（`sidecar_dev33.json`，pid/baseUrl 与 dev-40 main 一致），避免被邻实例改写重定向；不改 dev-34，不重启共享核/桥。
- 攻击装置：本叶 provider 上游 `127.0.0.1:1234` + 临时 provider/专用 child agent（`f34cm`）配置注入 + dummy credential；**全部精确还原**。
- 终止路径：样本 A（eureka root）主行动 403 → kernel-direct；样本 B（guard 作用域根 = Cherry task child）main-action 200 + TerminalRecord。
- **门位**：样本 B 技术面 PASS（main-action TerminalRecord 四路同帧）；**C-f34-3 仍未闭合**（eureka root 路径结构阻断）；CP-f34-2 / CP-f34-final 未闭合。
- 资源：canonical 首跑 avail ≥6144；二次复跑 avail 跌破 6144 → `resource_guard_stop`（BLOCKED(resource)，非产品红），原样留存 `resource_blocked_1800/`。


---

## 十四、2026-11-04 根会话语义特殊处理（append-only）

- **授权**：人类 2026-11-04「根会话语义在 eureka 产品 / Madoka 架构下必须存在；以特殊处理建设根会话根语义；技术选择自主」。
- **拓扑**：单叶 + dev-41（offset 41：vite 5214 / cdp 9374 / api 23374）；共享核 4096 / 桥 8770 attach 只读；人类 Cherry 23333 不触；未新增其他 dev。
- **写面**：cherry I 组（EurekaAgentService.ts / F34EMainActionServer.ts）+ __tests__/EurekaAgentService.rootTerminal.test.ts；模块0 f34_eureka_guard.py / test_f34_eureka_guard.py；本叶证据。**public/** 未写**（契约包交 Geass）。
- **门位**：root main-action RootTerminalRecord + 三路同帧 **技术面 PASS**（dev-41 live）；**C-f34-3 / CP-f34-2 / CP-f34-final 仍为未闭合**（待 GN-004 + 人类终签；T1/T8 另核）。
- **不变量**：human root 仍 FORBIDDEN；guard child M13 record 15 字段不变；f27 集群树语义不变；共享面 owner 前后不变（4096=25096 / 8770=32816 / 23333=26436）。
- 证据：test_reports/f34/w1/root_semantics_20261104/live/**；变更档 .trae/documents/20261104_模块0_f34根会话语义特殊处理.md。

---

## 十五、2026-11-04 GN-004 CAUTION-PASS 后回修（append-only）

- **拓扑**：单叶回修；未起 dev、未碰共享核/桥/人类 Cherry；无新增 WP/依赖/并行宽。
- **P1-3**：三路措辞精确化为「1 个 frameId + ②③ 两份 guard 投影」；③ 由 guard 再次 `terminate` 取得，核端点硬编码 `reason=hung`/`source=arbiter`，`nativeTerminalPresent=false`；父 task part = N/A；不是三个独立本源。
- **P2**：修复 change doc §5.1 及同位转义吞字；补 `pytest_f34_guard.log`（91 passed）、`typecheck_web.log`、`typecheck_node.log`、`contract_check.log`；登记双实现 / `scope` 语义 / F34E token 信任边界 / `cause` 超集 / human root 仅单测。
- **门位**：C-f34-3 / CP-f34-2 / CP-f34-final **仍未闭合**（待人类终签；T1/T8 未在本批重跑）。
- **边界**：`public/**` 未写；`R9BusContract.test.ts` / `R2C1DetailSafe.r2c1.test.tsx` 未改；无产品语义变更；未 git。

---

## 十六、2026-11-04 C-f34-3 收口门位（append-only）

- **拓扑**：收口叶（离线复验 + 文档登记）；未起 dev / 未碰共享核桥 / 未碰人类 Cherry；无新增 WP、依赖、并行宽。
- **契约面**：Geass 已落位 `public/schema/subagent/root_terminal_record.schema.json` 1.0.0 + `subagent_cluster_actions` 1.2.0 + 两份 CHANGELOG；落位后复验 38/38 PASS（`reverify_20261104/`）。
- **门位 F（支线总闭合）更新**：
  - **C-f34-3 = 已闭合（授权口径）**（人类显式批准；GN-004 警示放行；P1/P2 回修；通道 A/B 证据；T1/T8 本批未重跑按授权接受，登记残余）。
  - **CP-f34-2 = 未闭合（条件未闭合）**（T1/T8 未在本批重跑，不宣称全绿）。
  - **CP-f34-final = 未闭合**（W1-β 联合收口未启动）。
- **新增交接面（不属 f34 写面）**：渲染层 `useClusterTreeActions.ts` 的 `record` 类型窄于 1.2.0 契约 → 精确适配请求交 f27 所有者（closure ledger §四）；f34 不改该文件。
- **治理面差异**：submission 仍 `awaiting_human`、无 `human_approved` 事件；执行依据 = 人类 chat 批准 + Geass 落位；交治理面核对（closure ledger §五）。
- **拓扑结构、WP 层级、并行宽不变；共享面 owner 前后不变。**
- 登记 = [ledger/closure_f34_20261104.md](file:///d:/eureka_agent/.trae/specs/f34-subagent-hang-guard/ledger/closure_f34_20261104.md)。

---

## 十七、2026-11-09 F02-DEEP3 终止链路优化（append-only）

- **拓扑**：单组 lead（主线程内联）+ 共享核/桥只读 attach；未起 dev 实例（offset 45 端口 FREE 但未启动）；未碰共享核 4096 / 桥 8770 / 人类 Cherry 23333；无新增 WP/依赖/并行宽。
- **写面**：`test_reports/f34/w3i/f02deep3/**`、`test_reports/f34/f02_report/**`、`ledger/F02_DEEP_DIVE_3.md`、`.trae/documents/20261109_模块0_F02终止链路优化O1O8O9.md`；产品码 = `EurekaAgentService.ts`（O1，I 组/k 组授权面）、模块12 `view/preTerminationOverlay.ts` + `NodeActionPanel.tsx` + `ClusterTreeNode.tsx`（O8）、`ClusterTreeTrigger.tsx`（O9）；测试 = 模块12 `preTerminationOverlay.r1.test.ts`。**public/ 未写**。
- **实现与验证**：O1 children BFS + 全表回退（cherry typecheck:node RC0；微基准 30×2 PASS，集合等价）；O8 overlay（模块12 tsc RC0；store 6/6）；O9 panel open 持久化（cherry typecheck:web RC0）。
- **门位**：O1/O8/O9 代码 **已实现**；O1 live post-O1 D_abort / O8 live / O9 live = **UNDECIDABLE（未跑）**；2/11 reload running = **已定位未修**；f34 完全闭合 **未宣称**。
- **拓扑结构、WP 层级、并行宽不变；共享面 owner 前后不变。**

---

## 十八、2026-11-09 F02-DEEP3 委派说明（append-only）

- 本批为单组 lead 主线程内联执行，未拉起子代理（无独立闭包单元需要下沉；O1 代码改动 + 微基准 + 报告为同一收口链）。
- 若后续需补 live post-O1：建议拆 2 叶（① live 采样叶：single/parent/deep/chain 各 ≥10；② 报告回填叶），组级契约 = 同一 `deep3_analysis.json` 口径与同一 F40 证据根。


---

## 十九、2026-11-09 F02-EXTREME 第四轮（append-only）

- **拓扑**：主线程（lead）+ **2 个并行子流**：① explore 只读矩阵审计（`ses_e4319596cffeL5qQdPTqDuPKn6`）② general 构建 f02deep4 harness（`ses_e43193ef1ffeZ61slEaqgIu87S`）；主线程负责 live（dev-45 offset45，共享核/桥只读 attach，23333 未触）、复算、收口。
- **写面**：`test_reports/f34/w3i/f02deep4/**`、`test_reports/f34/f02_report/**`（HTML 追加）、`ledger/F02_DEEP_DIVE_4.md`、`ledger/F02_DEEP_DIVE_4_FORKS.md`、`.trae/documents/20261109_模块0_F02终止链第四轮极致优化.md`；产品码仅 `EurekaAgentService.ts`（N5，I/K 组授权面）；**public/ 未写**。
- **门位**：O1 live 前后对比 **已闭合**；N5 **已实现+live**；N2 **撤回**；reload 10/10 terminal；O2/O3/O5/契约分叉 **呈裁未实施**；f34 完全闭合 **未宣称**。
- **共享面 owner 前后不变；拓扑结构、WP 层级、并行宽度：本轮新增 2 个只读/构建子流，均已收口。**
