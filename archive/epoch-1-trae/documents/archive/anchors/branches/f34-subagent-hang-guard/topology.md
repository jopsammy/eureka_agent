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

---

## 二十、2026-11-09 F02-ROUND6 O5 永久切除（append-only）

- **拓扑**：单组 lead + **4 个串并混合 WP**：WP1 代码/测试（`general`，`ses_e4242444effeQzUg89dE27DPDA`）→ WP2 重建 binary + 重启核（`general`，`ses_e423cbc43ffeycNj6qMMreCXUf`）→ WP3 七类 live（`general`，`ses_e42373c90ffeLx985Iy38CV81t`）→ WP4 报告/文档（`general`，本任务，lead 回填）。依赖链 = WP1 → WP2 → WP3 → WP4；组级契约 = 同一 `stats_round6.json` 口径 + 同一 F40 证据根 + 同一 binary SHA。
- **写面**：`test_reports/f34/w3i/f02deep6/**`（脚本/证据/统计）、`test_reports/f34/f02_report/**`（HTML + `charts_round6/**` + 旧入口横幅）、`ledger/F02_DEEP_DIVE_6.md`、`ledger/F02_ROUND6_BRIEF.md`、四锚 + `note.md`（append）。产品码 = `opencode/packages/opencode/src/session/processor.ts`（f34 §九 定向改核授权面）+ 重建产物 `dist/opencode-windows-x64/bin/opencode.exe`。**public/ 未写**。
- **共享面（本轮唯一高风险动作）**：**共享核 4096 重启**——人类授权窗口内执行：备份旧 binary → 停旧 guard/kernel → 断言端口不监听 → 拉起新核 → 五项核验（lease / health / 真实 exe / 桥 / Cherry）。**桥 8770 未重启**；**23333 未触**；前后 owner：4096 2360→30504、8770 25644→25644、23333 6776→6776。回退 = `build/opencode.round5.bak.exe` 覆盖 + 停启核。
- **装置窗口**：dev-45（offset 45：5218/9378/23378）自管；七类 tier 经 F40 唯一入口串行采样（每 run ≤286.5s）；4 次资源门 BLOCKED 后重跑，headline 只用 PASS 批。
- **门位**：O5 代码/binary/核重启/live = **已闭合**；七类统计 = **已闭合（OBSERVABLE）**；＜300ms = **未达**；D_proj = **未动**（下一杠杆，需人类裁是否属 f34 授权面）；f34 完全闭合 = **未宣称**。
- **拓扑结构、WP 层级、并行宽**：本轮为 4 WP 串并链（WP1→WP2→WP3 串行依赖，WP4 收口）；共享面 owner 按上表变更（核）与不变（桥/Cherry）均已登记。

<!-- F02-ROUND7-ADDENDUM-20261109 -->


---

## F02-ROUND7（2026-11-09 · 只读再拆解拓扑）

> append-only；不改既有 R1–R6 拓扑。

- **本轮节点**（全只读，主线程 self-hosted 分析，未起 subagent / 未起 dev）：
  1. 证据对齐节点：R6 timeline × R6 主进程日志（`log_decompose.py`）。
  2. 报告节点：4 图 + 自包含 HTML（`make_round7_report.py`）。
  3. 文档节点：DEEP7 + BRIEF + 变更档 + 四锚 append。
- **依赖**：仅依赖 R6 已封存证据（`f02deep6/**`），不依赖新实例；核 4096/30504、桥 8770/25644、23333/6776 只读。
- **共享面**：无跨支线共享写面冲突；未改产品源码。
- **下一轮拓扑（建议）**：建叶执行 R7 live 插桩（offset 45，单实例），定性 `B_render` 内部 IPC vs commit；再依判因单点落 P1-a/P1-b（低风险 + 红先证），最后七类量化复测。


<!-- F02-ROUND8-ADDENDUM-20261109 -->

---

## 二十一、2026-11-09 F02-ROUND8 拓扑（append-only）

- **拓扑**：单组 lead（主线程内联）+ 只读离线复算 + 渲染层低风险代码 + 通道 A 测试；**未拉起子代理**（全链矩阵/反向取证/代码/报告为同一收口链，无独立闭包单元需下沉）；**未起 dev 实例**（offset 45 三口本批 FREE 但未启动）；共享核 4096 / 桥 8770 **DOWN，按指令未启动/未重启**；23333 未触。
- **写面**：`test_reports/f34/w3i/f02deep8/**`、`test_reports/f34/f02_report/**`（HTML + `charts_round8/**` + 旧版横幅）、`ledger/F02_DEEP_DIVE_8.md`、`ledger/F02_ROUND8_BRIEF.md`、`.trae/documents/20261109_模块0_F02第八轮Dproj渲染段攻坚.md`、f34 四锚+note（append）；产品码 = cherry 渲染层三文件 + 新测试；**public/ 未写**。
- **门位**：全链矩阵/R7 反向对照/P1-b 默认关 已闭合；R8 live = BLOCKED；B_render 内部/H6/R8 净收益 UNDECIDABLE；＜300ms 未达；f34 完全闭合未宣称。
- **共享面 owner 前后**：本批共享核/桥 DOWN（未启动），owner 无变化；23333 未触。
- **接续拓扑（建议）**：授权窗口 → 起共享核/桥 + dev-45（offset 45）→ 先 single n≈8 插桩定性 H6 → P1-b/流式降载 A/B → 七类 ≥150 复测。


<!-- F02-ROUND9-ADDENDUM-20261109 -->
---

## 二十二、2026-11-09 F02-ROUND9 拓扑（append-only）

- **拓扑**：单组 lead（主线程内联）；**未拉起子代理**（插桩/诊断/分账/报告为同一收口链；live 实例与共享面窗口为独占资源，多子流并行会互相污染）；dev-45（offset 45）自起自清；共享核 4096 / 桥 8770 只读 attach 未重启；23333 未触。
- **写面**：`test_reports/f34/w3i/f02deep9/**`、`test_reports/f34/f02_report/**`（HTML + `charts_round9/**`）、`ledger/F02_DEEP_DIVE_9.md`、`ledger/F02_ROUND9_BRIEF.md`、`.trae/documents/20261109_模块0_F02第九轮A-B全链插桩与极限优化.md`、f34 四锚+note（append）；产品码 = cherry 渲染层 5 文件 + 新 `f02Probe.ts` + `EurekaAgentService.ts` 阶段日志；**public/ 未写**。
- **门位**：双链插桩 = 已闭合；B_render 内部分账 = 已闭合（定性）；R9 七类 ≥150 = BLOCKED(host CPU)；配对 A/B = UNDECIDABLE；＜300ms = 未达；f34 完全闭合 = 未宣称。
- **共享面 owner 前后**：4096=20004、8770=3084 前后不变；23333 空（未启未触）；cleanup verdict=PASS。
- **接续拓扑（建议）**：干净主机窗口（关闭游戏/独占）→ dev-45 → 同实例/同剧本配对 A/B（facts flushSync ON/OFF、轮询 50/20、P1-a/P1-b/P2）→ 七类 ≥150；terminal 优先通道走 s0601 proposal。


---

## 二十三、2026-11-09 F02-ROUND9 完成轮拓扑（append-only）

- **拓扑**：单组 lead（主线程内联）；未拉起子代理（H6 实现/验证/矩阵为同一收口链；live 实例与共享面窗口独占）。dev-45 fresh userData 自起自清；共享核 4096 / 桥 8770 只读 attach 未重启；23333 人类 Cherry 未触。
- **写面**：`test_reports/f34/w3i/f02deep9/**`、`test_reports/f34/f02_report/**`（HTML + `charts_round9/**`）、`ledger/F02_DEEP_DIVE_9.md`、`ledger/F02_ROUND9_BRIEF.md`、`.trae/documents/20261109_模块0_F02第九轮A-B全链插桩与极限优化.md`、f34 四锚+note（append）；产品码 = cherry 渲染层/主进程/ preload 6 文件 + 新 `terminalFrameChannel.ts`；**public/ 未写**。
- **闸位**：H6 实现=已闭合；H6 净收益=无显著收益（默认 OFF）；七类=6/7 ≥20、multi=BLOCKED；A/B（P1-b/facts）=已闭合（均无收益）；总有效=161；＜300ms=未达；f34 完全闭合=未宣称。
- **共享面 owner 前后**：4096=20004、8770=3084、23333=27772（人类 Cherry）前后不变；cleanup verdict=PASS。
- **接续拓扑**：① multi 探针补第二 root 绑定后补 ≥20；② React commit 侧（共享 facts store / Canvas 分段 / 跳过终态重探）先 A/B；③ H6 保留 opt-in。


---

## 二十四、2026-11-10 F02-ROUND10 拓扑（append-only）

- **拓扑**：主线程（lead）+ **4 个并行叶**（独立写面）：P1 facts store（`ses_e3eb980f8ffeEKl26UqbonQIcK`）、P2 skip probe（`ses_e3eb966d8ffegL7c2P42kvmvok`）、P3 stable nodes（`ses_e3eb944b1ffetzQu2wuCq2J2gF`）、P4 mirror wake（`ses_e3eb91b3effe5V1oTfmLxSTBva`）。集成后单实例 live（dev-45 offset 45，自起自清）。
- **写面**：`test_reports/f34/w3i/f02deep10/**`、`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND10.html` + `charts_round10/**`、`ledger/F02_DEEP_DIVE_10.md`、`ledger/F02_ROUND10_BRIEF.md`、`.trae/documents/20261110_模块0_F02第十轮renderer主线程减负与配对AB.md`、f34 四锚+note（append）；产品码 = cherry renderer 3 文件 + main 3 文件 + preload 1 + module12 4 文件 + 测试；**public/ 未写**。
- **环境**：共享核 4096（pid 20004）/ 桥 8770（pid 3084）只读未重启；人类 Cherry 23333 未触；dev-45 fresh userData；用产品既有 env 旋钮把 kernel mirror 启动回填限制为 1 页 100 条（复现 R9 的 ~100 会话实例；共享核累计 ~6865 会话未清理）。
- **门位**：P1/P2/P3 实现=已闭合、净收益=无显著（回滚 OFF）；P4 实现=已闭合、净收益=显著（KEEP ON）；七类=7/7 ≥20（总 153，multi 20 可观测）；＜300ms=未达（single 363.4，gap +63.4）；f34 完全闭合=未宣称。
- **共享面 owner 前后**：4096=20004、8770=3084 前后不变；23333 未触；cleanup verdict=**PASS**（5218/9378/23378 全 FREE；avail 17414MB）。
- **接续拓扑**：① 攻 React 提交（store→commit ~170ms）或 A_main（~119ms）；Worker/Offscreen 卸载为候选（NOT_DONE）；② P3 的树规模效应在 parent/deep/long-tail 单独 A/B；③ multi 已可观测，可继续扩样；④ 不宣称 f34 闭合。
---

## F02-R13.5b 拓扑（append-only，2026-11-14）

- **拓扑**：中层（lead）+ 1 静态叶（`ses_e2a170febffexI9teeFIGhaoHU`）；lead 负责插桩/live/收口，静态叶负责只读代码/A0/F701/G5/G8。独立栈 dev-51 + bridge 8771 + prokaryon 23336；共享 4096/8770 未启动；23333 未触。
- **写面**：`test_reports/f34/r13_5b/**`、`.trae/documents/20261113_模块0_R13.5b归因插桩与编码恢复.md`、四锚+note append；产品码 = `EurekaAgentService.ts`（env 门控插桩 + 恢复）、`f02Probe.ts`/`ClusterTreeTrigger.tsx`（commit seq，默认 OFF）、`start_dev.py`（prokaryon base 显式保留，fail-closed 不回落 4096）。**public/ 未写**。
- **门位**：B-new 21/21 F40 执行 PASS；probe judge guard 面 UNDECIDABLE；mechanism-level ATTRIBUTED；不宣称 f34 闭合。
- **编码事故**：`EurekaAgentService.ts` 从 2026-11-09 snapshot 恢复；损坏件 `r13_5b/incident/**`；O2/O3 缺失登记。
- **接续**：R14-A status 端点；R14-B mirror 失效/abort confirmedAt；R14-C label layout；R14-D G5/G8。

---

## 二十五、2026-11-24 人类闭合门位（append-only）

- **门位 F（支线总闭合）**：由「未达成 / 硬阻断」更新为 `已闭合（program-level, human directive 2026-11-24）`。
- **拓扑结构、WP 层级、并行宽**：不变；本轮为闭合归档叶，未起 dev、未碰共享核/桥/人类 Cherry、未触 `public/`。
- **Accepted residual**：O2/O3、G5/G8、D_DOM 触发、commit→paint、post_idle 尾部、片墙过程违规、T1/T8 未重跑、typecheck 预存在错误、渲染层类型投影（交 f27）——均接受为残余，未修复、未宣称整体通过。
- **未回填**：`CP-f34-2` / `CP-f34-final` 未闭合；本闭合不外溢到 F701/F701-a（后者由 Homura 另行闭合）。
- **档**：`.trae/documents/20261124_模块0_F34_F701_F701a闭合.md`。
