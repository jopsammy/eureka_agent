# SD-02 · f26 共享核 eureka 配置二次裁决卷

> **作者**：SD-02（f26 共享核 eureka 配置二次裁决卷作者）
> **日期**：2026-11-08
> **性质**：**二次裁决卷**（只供人类裁，不含裁决结论、不含闭合声明）。
> **写面边界（严格遵守）**：**只写本文件**；**不改代码 / 不改 `public/` / 不改 `current-note.md` / 不改用户 `DECISION_SHEET.md` / 不改任何四锚**。
> **输入（已读）**：f26 四锚（`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`）、`f26/ledger/w5_c5_live_brief.md`、`f26/ledger/w4m1c_c5_brief.md`、`f36-kernel-independence/spec.md` + `ledger/D15_canonical_lease_ports.md`、`AGENTS §5.4（Madoka 抽象定义）/ §4.15（多开并行与共享面）`、`DECISION_SHEET` 03 段 f26-Q2/Q5a/Q8、`second_decision/00_README_zero_R.md` 纪律。
> **非声明**：本卷**不宣称任何裁决已执行、不宣称 C5 / f26 / 坐签① 闭合**；接受 ≠ 闭合，暂缓 ≠ 拒绝，条件通过 ≠ 终态。

> 🔴 **人类裁决回写（2026-11-08，本卷头部追加）**：**人类裁决 = A**。**收窄后的语义 = 行为/直投关闭；核内部配置残余接受**——即「关 = 关 Madoka」的正式判据止于**用户可感知面 / 执行面（可达性）**：eureka 路由拒绝 + `/agents` 重定向 + 主进程 `MadokaInactiveError` 直投拒绝 + UI 特有面全 0 + 事件轨迹无 eureka；共享核 `/config` 中 `agent.eureka` + 三族 + eureka permission 面**保留并显式登记为架构残余（人类接受）**，不改共享核。**该裁决不等于 C5/f26 闭合**（C5 仍需 C3/C9/契约/签收等门项）；本卷正文选项/推荐/风险原文保真保留。

---

## 〇、一句话：人类要判断的到底是什么

> **要裁的不是「路由是否拦得住」**——W5-C5 已用行为层和直投 API 证明：关 eureka 后 eureka 路由被拒、`/agents` 被重定向、UI 特有面全 0。
>
> **要裁的是**：**共享核 4096 的内部配置文件里仍然保留 `agent.eureka` + 三族 + eureka permission 面，这算不算「Madoka 已关闭」？**
>
> 换言之——「关 = 关 Madoka」的语义边界，**止于用户可感知面 / 执行面（可达性）**，还是**必须深入核内部配置面（可见性）**？

---

## 一、背景（事实，不做推断）

| # | 事实 | 证据锚 |
|---|---|---|
| 1 | **共享核 4096 被所有实例 attach**（baseline / offset N / SI / MDLT / 人类 Cherry 均接同一核）。W5-C5 窗口内：核 4096 = pid 9892、桥 8770 = pid 24132、人类 Cherry 23333 = pid 16492，全程只读 attach、未重启/未替换。 | `w5_c5_live_brief.md` §一 / §六 |
| 2 | **`agent.eureka` + 三族（Geass/Homura/GN-004）+ prompts + eureka permission 面是核全局配置**，不是 per-instance 配置；`/config` 对所有 attach 实例可见同一份。 | `w5_c5_live_brief.md` §二（`/config`：agent 键 = general/explore/eureka/GN-004/Geass/Homura；prompt_len = eureka 2917 / GN-004 4724 / Geass 2505 / Homura 7194；eureka permission deny 计数 edit/bash/write/delete 各 12） |
| 3 | **W4-M1c 的关闭机制是两层**：① **per-instance 内存门控**（`madokaActivity.ts`：per-instance 覆盖 > env > 显式状态文件 > 默认 true；**默认不读工程级共享状态文件**，防多实例互相污染）；② **SI 投影**（仅**自迭代实例**用 per-instance 核配置剥离 `agent.eureka` + 三族并跳过 `--production-apply`；**共享 / baseline 的全局配置不动**，§4.15）。 | `w4m1c_c5_brief.md` §〇 / §二 / §四 R2 |
| 4 | **行为层已关闭**：chatbox 态路由守卫 `resolveGuardRedirect(false,'/agents')='/'`（3s 后仍 `#/`）；UI 面全 0（modeTool / instanceBadge / spawn / cluster-tree / ide-panel / width-stage / plan-entry / align-entry / agentRow / agentSidePanel）；`[data-u6-global-mount=off]`。 | `w5_c5_live_brief.md` §三 |
| 5 | **直投 API 已拒绝**：`POST /v1/agents/<eureka>/sessions/<sid>/messages` → SSE `internal_error / stream_creation_failed`，`kernel_trace=false`；主进程日志 `MadokaInactiveError{capability:"eureka-agent-routing", code:"madoka_inactive"}`。普通 chat 真实注入仍 PASS。 | `w5_c5_live_brief.md` §三 |
| 6 | **唯一未关闭面 = 核内部配置可见**：`kernel_config_retains_eureka=true` → 9 项（#3/5/6/7/8/17/18/19/20）按 W4-M1c 分类为 **BLOCKED（共享核跨实例）**；其「不可达」由路由/API 门保证。 | `w5_c5_live_brief.md` §三 / §五 R1；`w4m1c_c5_brief.md` §一 |
| 7 | **想彻底消除内部配置，只有剥离共享核全局配置一条路，而它会波及所有 attach 实例**——共享面重启/替换按 §4.15 必须先跨支线协同通告。f36 进一步把共享核做成独立看护 + lease 单源，重启/替换是**影响全部支线**的动作。 | `AGENTS §4.15`；`f36/spec.md` §一 / I1；`f36/ledger/D15` §2.3 |
| 8 | **人类既有意图存在张力**：f26-Q8「关 eureka = 关 Madoka = 一切都关掉（含内部全部能力）」；f26-Q5a「人类可感知面必须全面彻底清理，**内部工程面尽可能清理**；旧结构本身是预期内的内容」。 | `DECISION_SHEET` 03 段 f26-Q5a / f26-Q8 |

---

## 二、核心语义分歧（本卷真正要裁的点）

「关 = 关 Madoka」这句话，落到**共享核**这一层时，出现两个互不相同的解释面：

| 解释 | 关闭判据 | 当前状态 | 含义 |
|---|---|---|---|
| **A 语义：用户可感知面 / 执行面关闭** | eureka 路由拒绝 + API 拒绝 + UI 特有面不可达 + 事件流无 eureka 轨迹 | **已满足**（W5-C5 行为层 10/10 + 直投 MadokaInactiveError） | 「用户无法使用 eureka 能力」= 功能关闭 |
| **B 语义：核内部配置面关闭** | 核 `/config` 中不存在 `agent.eureka` / 三族 / eureka permission 产物 | **未满足**（9 项 BLOCKED） | 「核内部也不留 eureka 痕迹」= 彻底关闭 |

**分歧的本质**：不是技术能否做到，而是**跨实例安全 vs 彻底关闭**的取舍——
共享核是**一份**全局配置；要让它「内部无 eureka」，就必须**对所有 attach 实例同时剥离**，而任一实例（含他路支线、人类交互席位）都可能正需要 eureka 配置；单方剥离即违反 §4.15「共享面不得单方执行」。

> **本卷的判断对象收窄**：不问「W5-C5 的证据够不够」（够），只问「残留的核内部配置该不该算作 Madoka 尚未关闭」。

---

## 三、选项

### 选项 A（推荐）· 保留共享核配置，per-instance 门控 + 路由/API 拒绝 = 功能关闭

- **做法**：共享核 4096 的全局配置维持现状（`agent.eureka` + 三族 + permission 面保留）；关闭语义 = **可达性关闭**（渲染层 UI 全隐、路由守卫、主进程 `MadokaInactiveError` 直投拒绝、事件轨迹无 eureka）。
- **残留登记**：`/config` 内部配置残留**显式登记为「架构残余」**，写入 f26-C5 证据措辞与残余三值（R1），不作为缺陷、不作为闭合扣分项。
- **不改共享核**。

### 选项 B · per-instance 独立核 / 配置投影（eureka 实例独占核）

- **做法**：eureka 场景不使用共享核 4096，而是为 eureka 实例拉起**独占核 + 独占配置**（per-instance kernel config，彻底不含 eureka 或按态投影）；共享核只服务 chatbox/普通 chat。
- **效果**：**彻底**——eureka 实例的核内部配置与其开/关完全一致，无跨实例残留。
- **代价**：架构重、资源重、端口重、会话重。

### 选项 C · 全局剥离共享核 eureka 配置

- **做法**：在共享核 4096 上直接删除 `agent.eureka` + 三族 + eureka permission 面（即 W4-M1c SI 投影逻辑推广到共享核）。
- **效果**：**最彻底**——核内部也不留 eureka。
- **代价**：**影响所有 attach 实例**；他路支线 / 人类交互席位若正处 eureka 态会被即时破坏；重启/替换共享核须跨线协同；**可能破坏他路**。

### 选项 D · 混合演进：baseline 保持 A，未来 SI / 多实例走 B

- **做法**：**当前 baseline + 共享核 = A**（可达性关闭 + 残留登记）；**未来自迭代 / 多实例场景 = B**（这些实例本来就走向独占核/独占配置，天然可做到内部配置一致）。
- **效果**：当下不欠共享面债、不阻塞进度；长期以 B 收敛「彻底关闭」，且 B 只在**本就可隔离**的实例上做，不污染共享核。

---

## 四、比喻（帮助人类快速定位）

> **共享核 = 整栋楼的总配电箱**（所有住户共用；谁都不能为自家关灯去拉别人家电闸）。

| 选项 | 比喻 |
|---|---|
| **A** | **每户装独立断路器，并锁死自家 eureka 回路**——总配电箱里那一路线还在（内部配置残留），但你家这一路的开关被锁死，灯亮不了、插座没电（用户不可达）。 |
| **B** | **每户装独立配电箱**——你家配电箱里根本没有那一路线（内部也彻底没有），但每户一套配电箱 = 成本/空间/接线都翻倍。 |
| **C** | **拉总闸**——楼里那一路线彻底拆掉，但**全楼一起黑**（所有 attach 实例同时受影响），且拆线要全楼协同。 |
| **D** | **先给每户装断路器（A）**，等到有人真要独立配电箱（SI/多实例）时再给他装独立箱（B）。 |

---

## 五、逐选项代价 / 风险 / 可逆性 / 前置 / 验收

### 5.1 对照表

| 维度 | A（保留 + 门控） | B（独占核/配置） | C（全局剥离） | D（A 现状 + B 演进） |
|---|---|---|---|---|
| **功能关闭是否彻底（用户可达）** | ✅ 彻底（行为 + 直投已证） | ✅ 彻底 | ✅ 彻底 | ✅ 彻底 |
| **核内部配置是否彻底（可见）** | ❌ 残留（登记为架构残余） | ✅ 彻底 | ✅ 彻底 | 现状残留；未来 SI/多实例彻底 |
| **跨实例安全** | ✅ 不动共享核，零波及 | ✅ 各实例隔离，零波及 | ❌ **波及所有 attach 实例**，可能破坏他路 | ✅ baseline 零波及；B 只在本就隔离的实例上做 |
| **架构复杂度** | ✅ 最低（现状） | ❌ 高（独占核/端口/会话/看护/lease 都要 per-instance 化） | 中（改配置面小，但共享面治理重） | 中（现状 + 后续按实例演进） |
| **资源成本** | ✅ 无新增 | ❌ 高（每 eureka 实例 ~1GB 核 + 端口谱 + 看护） | ✅ 无新增 | ✅ 现在无新增；B 段按实例计 |
| **端口 / 会话成本** | ✅ 无 | ❌ 需独立端口谱与独立会话面（f36 lease 单源要扩到 per-instance 核） | ✅ 无 | ✅ 现在无；B 段需扩 f36 lease 语义 |
| **可逆性** | ✅ 完全可逆（改门控即可） | ⚠️ 中（架构级，回退成本高） | ❌ 差（共享面改动 + 重启窗口 + 他路影响，回退需再协调） | ✅ 前段完全可逆；B 段后置、可按实例回退 |
| **前置** | 无（现状即 A） | f36 per-instance 核/lease 扩展 + §4.15 资源评估 + 端口谱扩容 + 跨线协同 | 跨支线协同通告 + 全 attach 实例避让窗口 + 共享核重启/替换授权 + §4.15 | 无（A 立即生效）；B 段前置同 B |
| **验收** | W5-C5 行为层 10/10 + 直投 `MadokaInactiveError` + UI 全 0 + 普通 chat 可用（**已具备**）；残留 9 项显式登记 | 每 eureka 实例 `/config` 无 eureka 键 + 开关态一致 + 共享核不受影响 + 资源门通过 | 共享核 `/config` 无 eureka 键 + **所有 attach 实例回归**（含他路）+ 协同通告闭环 | A 段验收同 A；B 段验收同 B + 演进切换不破坏 A 段行为 |
| **是否需人类裁决** | 需确认语义边界（本卷核心） | 需（架构/资源/端口级 fork） | **强需**（不可逆 + 跨线 + 可能破坏他路） | 需确认「现状 A + 演进 B」是否作为正式路线 |

### 5.2 关键风险细化

- **A 的风险**：`/config` 残留可能被审计/人类观感视为「没关干净」；但它**不是可达面**，而是**核内部配置可见面**。风险等级 = **观感 / 语义口径**，非功能缺陷。
- **B 的风险**：资源（单实例核 ≈ 1GB + 看护）、端口（f36 canonical 4096 + 回退区间的单核假设要改为 per-instance）、会话（核镜像会话、lease 单源、桥寻址全部要 per-instance 化）、运维复杂度显著上升；且与 §4.15「共享 1 核 + 1 桥」的当前容量模型冲突。
- **C 的风险**：**共享面单方改动**（违反 §4.15「重启/替换共享核或桥 = 影响全部支线，必须协调」）；若任一 attach 实例正处于 eureka 态，会被即时剥夺；共享核重启/替换需要跨线协同窗口；回退需再协调。**不推荐**。
- **D 的风险**：需要明确「A 段何时收尾、B 段触发条件」，否则「演进」可能变成永不到来的空头承诺；需登记演进触发条件（SI/多实例真实铺开时）。

---

## 六、推荐：A 为当下答案，D 作为演进路线

**推荐 = A（当下）+ D（演进）**：

1. **当下（A）**：保留共享核配置，以 **per-instance 门控 + 路由/API 拒绝** 作为「功能关闭」的正式判据；`/config` 内部残留**显式登记为架构残余**，不改共享核。
2. **演进（D）**：当自迭代 / 多实例真实铺开、且这些实例本就需要独占核时，走 **B**（per-instance 独立核/配置投影）把「内部配置彻底关闭」在**本就隔离**的实例上兑现；**不把 B 强加给共享核**。

**理由**：
- W5-C5 行为层 + 直投证据已经证明「用户不可达」；把「内部配置可见」纳入关闭判据，会把一个**共享面架构约束**错误地升级为**功能缺陷**。
- C 违反 §4.15 共享面纪律且可能破坏他路；B 对共享核而言成本/复杂度不匹配当前收益；D 把「彻底关闭」放到它真正低成本的地方（独占实例）。
- 与 f26-Q5a「人类可感知面彻底清理、内部工程面尽可能清理」一致：**可达面零残留，内部面登记而非硬拆**。

---

## 七、为什么 A 已满足 W5-C5 的「行为 / 直投」证据；9 项 BLOCKED 不是「用户可达」

| 关闭面 | 判据 | W5-C5 实测 | 结论 |
|---|---|---|---|
| 路由 | `#/agents` 被守卫重定向 | 3s 后仍 `#/` | 用户不可达 |
| UI 特有面 | 特有按钮/面板/入口全隐 | 10 项全 0，u6 mount=off | 用户不可达 |
| 直投 API | eureka 投递被主进程拒 | `MadokaInactiveError{code=madoka_inactive}` | 程序不可达 |
| 普通 chat | 不被打断 | 真实注入 `W5C5-CHAT-…-OK` | 正常 |
| 核内部配置 | `/config` 无 eureka 键 | **仍有**（9 项 BLOCKED） | **内部可见，但不可达** |

**关键区分**：
- **BLOCKED 的含义 = 「这个判据在共享核上无法单方满足」，不是「功能没关」**。
- 9 项（#3/5/6/7/8/17/18/19/20）是**核配置可见性**判据；它们的「不可达」由**路由层 + 主进程门**保证，而非由「配置消失」保证。
- 因此，**若人类接受 A 语义**，9 项应从「BLOCKED（跨实例）」改写为「**残留在共享核内部配置面，已由可达性门控关闭；登记为架构残余**」，C5 可据行为/直投证据闭合。

---

## 八、不裁的后果（若不给出这条语义裁决）

- **C5 只能写「行为/直投关闭、内部配置残余」**，**不能写「核内部彻底关闭」**——因为共享核配置面既未消除、也无权单方消除。
- f26-C5 的闭合状态将**永久停留在「部分成立 + 残余未定」**：`checklist` 的 9 项无法转为 `N/A` 或 `PASS`，只能维持 `BLOCKED`。
- **不得**据「用户可见面关闭」单方宣称「切底关闭」——否则即为**过 claim**（把可达性关闭写成内核彻底关闭）。
- **不得**为了消除残余而单方改共享核（违反 §4.15）；若强行 C，将产生跨支线事故风险与治理违规。

---

## 九、本卷不做什么

- **不宣称裁决**：以上 A/D 为**推荐**，非裁决；最终由人类选择。
- **不宣称闭合**：C5 / f26 / 坐签① 均不因本卷而闭合。
- **不改代码 / 不改 `public/` / 不改 `current-note.md` / 不改 `DECISION_SHEET.md` / 不改任何四锚**。
- **不重启/不替换共享核 4096 / 共享桥 8770**。

---

## 十、证据入口（可复算）

| 证据 | 路径 |
|---|---|
| W5-C5 live 结论 | `.trae/specs/f26-mode-switch-system/ledger/w5_c5_live_brief.md`（§二 / §三 / §五 R1） |
| W5-C5 机器证据 | `test_reports/f26/w5_c5/{adapter_preflight5,adapter_eureka3,adapter_chatbox3,adapter_restore}`（经 F40 适配器） |
| W4-M1c 门控与 SI 投影 | `.trae/specs/f26-mode-switch-system/ledger/w4m1c_c5_brief.md`（§〇 / §二 / §四 R2）；证据 `test_reports/f26/w4m1c/**` |
| 共享面纪律 | `AGENTS.md §4.15` |
| Madoka 抽象定义 | `AGENTS.md §5.4`；f26 `spec.md §〇.1 / §〇.3` |
| 共享核独立看护 / lease | `.trae/specs/f36-kernel-independence/spec.md`（I1 / C-f36-1~10）+ `ledger/D15_canonical_lease_ports.md` |
| 人类既有语义裁决 | `.trae/specs/s5-finalization/ledger/human_review/DECISION_SHEET.md` 03 段 f26-Q5a / f26-Q8 |

复算命令（W5-C5，示意；需先起 dev-45 并只读 attach 共享核/桥）：

```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f26/w5_c5/probe_chatbox_surface.py \
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
  --approved-overrun --approval-ref W5-C5-f26-live-20261108 \
  --evidence-dir test_reports/f26/w5_c5/adapter_chatbox3
```

---

## 十一、本卷最终报告（选项 / 推荐 / 关键证据 / 是否真正需要人类裁决）

- **选项**：A（保留共享核配置 + per-instance 门控/路由/API 拒绝 = 功能关闭，残留登记）；B（per-instance 独立核/配置投影，彻底但重）；C（全局剥离共享核 eureka 配置，最彻底但波及全楼）；D（baseline 保持 A，未来 SI/多实例走 B）。
- **推荐**：**A（当下）+ D（演进）**。
- **关键证据**：W5-C5 行为层 10/10 PASS；直投 API `MadokaInactiveError{capability=eureka-agent-routing, code=madoka_inactive}`；路由守卫 `#/agents → #/`；UI 全 0；普通 chat PASS；9 项 BLOCKED 仅因共享核 `/config` 残留（`kernel_config_retains_eureka=true`），非用户可达。
- **是否真正需要人类裁决**：**是，但裁决对象收窄**。理由：
  1. f26-Q8（「一切关掉」）与 f26-Q5a（「内部工程面尽可能清理」）在**共享核**这一层存在**真实语义张力**，无法靠同构推断唯一确定；
  2. 若选 B/C，涉**架构/契约/不可逆/共享面/跨支线协同**（§4.11 奠基性权衡 + §4.15 共享面），**必须**人类裁决；C 还须跨线通告 + 可能破坏他路；
  3. 若选 A，则需人类**显式确认语义边界**——否则 C5 只能写「行为/直投关闭、内部配置残余」，不能写「核内部彻底关闭」。
  > 即：**行为/直投是否关闭不需要再裁（证据已成立）；是否需要「核内部配置也消失」必须由人类定这条语义边界**。定 A 则零动作、残余登记；定 B/C 则进入架构/共享面流程。
