# F701 · eureka prokaryon · 结构面（topology.md）
```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "s5",
  "claims": [
    {
      "id": "F701.eureka-prokaryon.doc.topology",
      "subject": {
        "kind": "document",
        "id": ".eureka/.anchors/specs/F701_eureka-prokaryon/topology.md"
      },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "Homura"
      },
      "asserted_at": "2026-11-12T08:08:53+08:00",
      "generation": 17,
      "supersedes": "F701.eureka-prokaryon.doc.topology",
      "status": "declared",
      "body_hash": "sha256:43f67c18d0b83ff03688db932fba483f1221d34a9f03f9fc577875c75c8aab1e",
      "evidence": [
        {
          "kind": "report",
          "ref": ".trae/specs/F701_eureka-prokaryon/GN004_F701_R7_SUMMARY.md",
          "hash": "sha256:0bc99faee9ee9e09c72d6c43ad2b4f5f9e1faf6e71e684694d810abc0465f5be"
        },
        {
          "kind": "file",
          "ref": ".eureka/specs/F701_eureka-prokaryon/topology.md",
          "hash": "sha256:a68bd5171a1ab9ffa02ab8955a3c299e6c929132e31d54cfa940fc7ba60d0f27"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-11-12T08:08:53+08:00"
      },
      "valid_until": {
        "dependency": "sha256:43f67c18d0b83ff03688db932fba483f1221d34a9f03f9fc577875c75c8aab1e"
      },
      "provenance": "declared"
    }
  ]
}
```

> **锚位**：四锚之「结构面」（定形 = `spec.md` / 结构 = 本文件 / 执行 = `tasks.md` / 证据 = `checklist.md`）。
> **定位**：**迭代环拓扑**（反馈边 / 并行 / gate / 关键路径）+ **10 工作流** + **唯一权威边表** + 点级矩阵 + 冲突图 / 独立集 + 委派树 / 组级产物 + 调度 / 资源窗口 + **进度最大化理由**。
> **生命周期**：**滚动（高频变）**；变更走 append 区，不覆写已闭合结论。
> **拆点纪律**：点 = **最小可独立闭合交付单元**；从交付物反推；矩阵六列；**边表 → 分层 → 独立集** 必须可复算。

## 〇、单元定位

`F701 / eureka prokaryon` 是**迭代式**整体方案：先立**可实验的最小架构**（执行面默认 **AEP**），用**预注册实验**测核侧四指标与语义/意图对齐，再由**独立反馈**产出架构修订，循环到 **GN**（对齐 + M1/M2 超越），最后 **FULL** 全量构筑 + 接线。三条不可拆的链：**架构 → 实验 → 反馈 → 架构**（学习链）、**执行面 → 真相面 → 读模型 → 外部探针**（证据链）、**蓝图（只读）→ 兼容/改名 → 产品面**（交付链）。

## 一、迭代环拓扑

### 1.1 环内工作图（第 n 轮）

```mermaid
flowchart TD
  ARCH["A{n}-ARCH 架构修订包（含 AEP 增量）"]
  EXEC["A{n}-EXEC 执行面（AEP 控制器/放置/迁移）"]
  HOT["A{n}-HOT 真相热面"]
  COLD["A{n}-COLD 真相冷面"]
  READ["A{n}-READ 读模型"]
  COMPAT["A{n}-COMPAT 兼容/改名"]
  METER["A{n}-METER 指标仪表（外部探针）"]
  PREREG["E{n}-PREREG 预注册（procedure）"]
  BASE["E{n}-BASE 基线臂（opencode）"]
  TA["E{n}-TREAT adaptive 主臂"]
  TF["E{n}-TREAT fixed 对照臂"]
  SEM["E{n}-SEM 语义/意图探针"]
  ANALYZE["E{n}-ANALYSIS 草稿（四指标+对齐）"]
  VERDICT["E{n}-VERDICT 独立裁判（manifest 机械计算）"]
  FB["F{n} 反馈 + 架构修订指令"]

  ARCH --> EXEC
  ARCH --> HOT
  ARCH --> METER
  ARCH --> COMPAT
  ARCH --> PREREG
  HOT --> COLD
  HOT --> READ
  EXEC --> TA
  HOT --> TA
  METER --> TA
  EXEC --> TF
  HOT --> TF
  METER --> TF
  PREREG --> BASE
  PREREG --> TA
  PREREG --> TF
  TA --> SEM
  BASE --> ANALYZE
  TA --> ANALYZE
  TF --> ANALYZE
  SEM --> ANALYZE
  ANALYZE --> VERDICT
  VERDICT --> FB
```

**图例**：实线 = 严格依赖边（前置产物必须已闭合）。**装置串行边不在图中**（§四单列），但它们强制 `BASE → TREAT → SEM` 顺序（§六）。`TA` / `TF` 是**同一工作包** `E{n}-TREAT` 的两个**串行子跑**（**`fixed` 对照先跑 → `adaptive` 主臂后跑**，以便 AEP 轴 manifest 在 adaptive 前派生），**不单独计数**（故总类型为 21）。

### 1.2 跨轮主环 + gate + 关键路径

```mermaid
flowchart LR
  P0["P0 四锚+note"] --> A0["A0 最小架构（AEP 骨架）"]
  A0 --> E0["E0 预注册实验"]
  E0 --> V0["E0-VERDICT 独立判定"]
  V0 --> F0["F0 反馈"]
  F0 -->|反馈边 E→V→F→A| A1["A1 修架构"]
  A1 --> E1["E1 再实验"]
  E1 --> V1["E1-VERDICT"]
  V1 --> F1["F1 反馈"]
  F1 --> GN{"GN gate<br/>语义/意图对齐 且 M1/M2 超越"}
  GN -->|否：继续迭代| A2["A{n+1}"]
  A2 --> E2["E{n+1}"]
  E2 --> V2["E{n+1}-VERDICT"]
  V2 --> F2["F{n+1}"]
  F2 --> GN
  GN -->|是| GNREV["GN-REVIEW 独立审查 + 人类 [V]"]
  GNREV --> FULL["FULL 全量构筑 + 接线"]
```

- **反馈边（双向）**：`E_n → VERDICT_n → F_n → A_{n+1}`；`A_n → E_n`；`F_n → E_{n+1}.PREREG`。**非线性瀑布**。
- **gate**：`GN` 为**跨轮**推进闸门；逐轮判定由 `E{n}-VERDICT` 出（§七）。
- **关键路径**：`P0 → ARCH0 → {EXEC,HOT,METER,COMPAT,PREREG} → BASE → manifest(primary) → TF(fixed) → manifest(aep) → TA(adaptive) → SEM → ANALYSIS → VERDICT → F0 → ARCH1 → … → GN → GN-REVIEW → FULL-BUILD → WIRE → REGRESS`。
- **测量窗口纪律**：`BASE` / `TF` / `TA` / `SEM` 是**测量窗口**，窗口内**不得有其它重负载**（构建 / 子代理 / 另一臂）。故实际顺序 = 「**构建波次完成 → 基线 → manifest(primary) → fixed → manifest(aep) → adaptive → 语义**」。
- **不等 FULL**：任一 A_n 可运行 + 外部可观测即可跑 E_n。

## 二、10 工作流（并行单元）

| # | 工作流 | 职责 | 独立闭合产物 | 写面 |
|---|---|---|---|---|
| **W1** | 架构 / 契约 | 四平面契约、权威层级落账、架构修订包 | `architecture_contract@n` | 本 spec + `modules/模块i_EurekaProkaryon/contracts/` |
| **W2** | 执行面（**AEP**） | 单一执行契约（V1/V2 收敛）、interrupt、lease/fencing、**AEP 控制器 / 放置 / 扩缩 / drain-迁移 / 设置页需求** | `execution_contract@n` + `aep_controller@n` | `modules/模块i_EurekaProkaryon/session/**`（+ `aep/**`） |
| **W3** | 真相热面 | append-only / `seq` / 去重 / fencing / 因果 / ack·outbox | `truth_hot_contract@n` | `modules/模块i_EurekaProkaryon/event/**` |
| **W4** | 真相冷面 | 异步对账 / 闭合 / 审计；可并行可重放不阻塞 | `truth_cold_report@n` | `modules/模块i_EurekaProkaryon/reconcile/**` |
| **W5** | 读模型 | message/tree/archive/search；只读可重建 | `readmodel_report@n` | `modules/模块i_EurekaProkaryon/readmodel/**` |
| **W6** | 实验夹具 / 基线 | 夹具适配、预注册、基线臂 / 两处理臂 / 语义探针 / 分析草稿 | `measurement_run@n` | `test_reports/f701_eureka_prokaryon/**` |
| **W7** | 兼容 / 改名 | 兼容接口测试、改名映射、产品面词表 | `compat_release@n` | `modules/模块i_EurekaProkaryon/compat/**` |
| **W8** | 性能指标 | 四指标 + **AEP 子指标**定义、外部探针、阈值 manifest（primary / secondary_aep） | `metrics_package@n`（与 W6 共用组级包） | `test_reports/f701_eureka_prokaryon/metrics/**` |
| **W9** | 迭代反馈 | 差距归因、根因假设、架构修订指令；**owner 独立于 A 且不兼 VERDICT** | `feedback@n` | `test_reports/f701_eureka_prokaryon/feedback/**` |
| **W10** | **逐轮判定（VERDICT）** | 按 manifest 机械计算，产 `verdict.json`（达标/未达标/不可判定 + 回链 + 红绿并排） | `verdict@n` | `test_reports/f701_eureka_prokaryon/run_<n>/verdict.json` |

**AEP 在工作流中的落点**：**W2 承载实现**（控制器/放置/迁移）；**W6/W8 承载实验**（`fixed` vs `adaptive` 两臂 + 扩缩/迁移子指标）；**W1 承载契约**（AEP 不变量 J12、设置页字段口径）。

> **W10 的独立性（S-24 / FC-28）**：VERDICT **不属于** W9（反馈）、**不属于** G-M 组长，**不属于**任何 A 工作流；它只消费 manifest + 三份证据，**不改任何证据**。G-M 组长只负责产 measurement_package，**不得兼 VERDICT owner**。

**组级产物（共享口径，命名冻结）**：

| 组 | 成员 | 组级产物 | 共享理由（§4.17 组级语义层正类） |
|---|---|---|---|
| **G-A 架构与契约组** | W1 + W7 | `architecture_contract@n`（四平面 + AEP + 兼容矩阵 + 改名映射口径） | 改架构必查兼容，改兼容必回架构 |
| **G-T 真相面组** | W3 + W4 | `truth_plane_contract@n`（热面契约 + 冷面消费口径） | 同一账本；口径分家必漂 |
| **G-M 度量组** | W6 + W8 | `measurement_package@n`（夹具 + 探针 + 指标 + manifest + 证据契约） | 共用探针与证据契约；分家出现「两套量法」 |
| **G-E 执行面** | W2（单 WP） | `execution_contract@n` + `aep_controller@n` | 单 WP → 直派叶 |
| **G-R 读模型** | W5（单 WP） | `readmodel_report@n` | 单 WP → 直派叶 |
| **G-F 反馈** | W9（单 WP） | `feedback@n` | 单 WP，但**必须异手** → 直派叶 |
| **G-V 判定** | W10（单 WP） | `verdict@n` | 单 WP，**owner 独立**（非 A / 非 ANALYSIS / 非 G-M 组长） |

> **S-7 / H-7 纪律**：`E{n}-ANALYSIS` **只产草稿**；**判定权属于 `E{n}-VERDICT`**（独立 owner，非 A / 非 ANALYSIS / 非 G-M 组长）；`GN-METRIC` / `GN-REVIEW` **只做跨轮复核与最终裁决**。ANALYSIS owner 不得是 A 轮实现者。

## 三、点级矩阵（六列；21 个工作包类型）

| 点 | 写面 | 装置 | 依赖 | 验证批次 | 上下文 | **独立闭合判据** |
|---|---|---|---|---|---|---|
| **P0** | `.eureka/specs/F701_eureka-prokaryon/{spec,topology,tasks,checklist,note}.md` | 无 | STRATEGY + AEP + R1 | VB-0 | 可隔离 | 当五件齐备且 SP-01..09 逐条有结论，应可通过 GN-004 至少无 HARD |
| **A{n}-ARCH** | 本 spec §七/§九 + `contracts/**` + 修订包 | 无 | P0（n=0）/ F{n-1} | VB-1 | 可隔离 | 当修订包含四平面 + AEP 增量 + 契约增量 + 回滚点 + 可实验性声明，且权威表/账单齐，应可复算 |
| **A{n}-EXEC** | `modules/模块i_EurekaProkaryon/session/**`（+ `aep/**`） | 核 | A{n}-ARCH | VB-2 | 可隔离 | 当单一执行契约落地、interrupt→停止发事实可外部观测、**AEP 五不变量有断言与反例**、回归无损，应可复算 |
| **A{n}-HOT** | `modules/模块i_EurekaProkaryon/event/**` | 核 | A{n}-ARCH | VB-2 | 可隔离 | 当 append-only 无硬删 + `seq` + `event_id` + 显式 fencing + 因果字段（或登记未采用）各有断言与反例，应可复算 |
| **A{n}-COLD** | `modules/模块i_EurekaProkaryon/reconcile/**` | 核 | A{n}-HOT | VB-3 | 可隔离 | 当可并行、可重放、**阻塞断言 = 0**；`N/A` 须写明「为何不影响本轮指标」且 **F0 复核**（S-13） |
| **A{n}-READ** | `modules/模块i_EurekaProkaryon/readmodel/**` | 核 | A{n}-HOT | VB-3 | 可隔离 | 当派生、只读、删除后可重建、无权威写回路径，应可复算 |
| **A{n}-COMPAT** | `modules/模块i_EurekaProkaryon/compat/**` + 映射表 | 核 | A{n}-ARCH | VB-3 | 可隔离 | 当兼容套件全绿 + 产品面零 opencode 名词（机判 0）+ 映射全覆盖，应可复算 |
| **A{n}-METER** | `test_reports/f701_eureka_prokaryon/metrics/**` | 无（设计 + 外部探针定义） | A{n}-ARCH | VB-4 | 可隔离 | 当 M1–M4 + AEP 子项各有观测面/触发/复算命令/器械自检项，**且含 M1 共同端点与 `prereg.load.W_ms`、M4 两臂注入对象、`n_min_design`**，未测标 `[UNMEASURED]`，应可执行 |
| **E{n}-PREREG** | `test_reports/f701_eureka_prokaryon/prereg/E<n>_prereg.{json,md}` | 无 | A{n}-ARCH / F{n-1} | VB-4 | 可隔离 | 当 15 字段全填、**`thresholds="UNMEASURED"` + `threshold_source_plan`**、`go_no_go` 可机判（**时序由 G1 门判，不作闭合谓词**），应可执行 |
| **E{n}-BASE** | `run_<n>/baseline/**` | 核 + 桥 + dev（**独占测量窗**） | E{n}-PREREG + 夹具 | VB-5 | 可隔离 | 当基线臂以冻结指纹运行、同负载同探针、九件证据齐；**闭合只看自身动作与既有证据**（不含 manifest / treatment 等未来谓词）；超时/STALL 记 `当前不可判定` |
| **E{n}-TREAT** | `run_<n>/treatment_fixed/**` + `run_<n>/treatment_adaptive/**` | 核 + 桥 + dev（**独占测量窗**，BASE 之后） | E{n}-PREREG + **A{n}-EXEC/HOT/METER** | VB-6 | 可隔离 | 当**两个串行子跑（`fixed` 对照先 → `adaptive` 主臂后）**构建指纹可查、同负载同探针、九件证据齐、AEP 子项有记录，应可复算 |
| **E{n}-SEM** | `run_<n>/semantics/**` | 同上（TREAT 之后） | **E{n}-TREAT** | VB-6 | 可隔离 | 当等价矩阵 + 偏离登记 + 诚实性三项齐，应可复算 |
| **E{n}-ANALYSIS** | `run_<n>/analysis/**`（**草稿**） | 无（复算） | BASE / TREAT / SEM | VB-7 | 可隔离 | 当四指标 + AEP 子项 A/B + 红绿并排 + 红先证 + 诚实标注齐，且**注明「草稿」**，应可复算 |
| **E{n}-VERDICT** | `run_<n>/verdict.json`（**只读消费证据，不改证据**） | 无 | E{n}-ANALYSIS + manifest | VB-7 | 可隔离（**独立 owner**） | 当按 manifest 机械给出 达标/未达标/不可判定 + manifest 回链 + 红绿并排，且 owner 独立于 A 与 ANALYSIS，应可复算 |
| **F{n}** | `test_reports/f701_eureka_prokaryon/feedback/F<n>.md` | 无 | **E{n}-VERDICT** | VB-7 | 可隔离（**异手**） | 当含差距 + **可证伪**根因 + **AR_n** + E{n+1} 预注册输入，且由非 A 实现者产出，应可复算 |
| **GN-SEM** | `gn/semantics/**` | 无 | 全部 E/F | VB-8 | 可隔离 | 当语义三项全过，应可复算 |
| **GN-METRIC** | `gn/metrics/**` | 无 | 全部 E/F + manifest | VB-8 | 可隔离 | 当 **M1/M2 超越 + M3/M4 不劣化**、manifest 回链、两臂同探针，应可复算 |
| **GN-REVIEW** | `gn/review/**` | 无 | GN-SEM / GN-METRIC | VB-8 | 可隔离 | 当 GN-004 至少无 HARD + 人类 `[V]`（V5）+ **FC-26 五不变量最终复核**在案，应可复算 |
| **FULL-BUILD** | `modules/模块i_EurekaProkaryon/**`（全量） | 核 | GN-REVIEW | VB-9 | 分片可隔离 | 当全量构筑按 GN 定稿架构完成、回归套件全绿，应可复算 |
| **FULL-WIRE** | 接线点（U0 桥 / renderer / 治理接口 / **设置页 UI**） | 核 + 桥 + dev | FULL-BUILD | VB-10 | 可隔离 | 当 `seq/event_id` 端到端可对账 + 接线契约双向可追溯 + 设置页 `Adaptive/Manual` 可达，应可复算 |
| **FULL-REGRESS** | `test_reports/f701_eureka_prokaryon/full/regress/**` | 核 + 桥 + dev | FULL-WIRE | VB-10 | 可隔离 | 当既有消费面 + 兼容 + 读模型回归全绿，差异 = 0 或逐条归因，应可复算 |

> **六列填满**，无「待定」。落点 `modules/模块i_EurekaProkaryon/`（`i` = 虚数 i / 独立族；人类裁决 §二十一）。

## 四、唯一权威边表（HARD-2）

> **本表是唯一权威**：§1 图、§五 MIS、`tasks.md §九`、`checklist.md` 均从本表派生。任何新增/删除边必须改本表并重算 MIS。
> **三类边分列**：**依赖边**（逻辑上谁必须先产出）、**装置/测量串行边**（物理上不能同时）、**接口/协同边**（可并行但有契约）。

### 4.1 依赖边（严格）

| # | From → To | 依据 |
|---|---|---|
| D1 | `P0 → A0-ARCH` | 规划先于架构 |
| D2 | `A{n}-ARCH → A{n}-EXEC` | 执行契约来自架构 |
| D3 | `A{n}-ARCH → A{n}-HOT` | 事件契约来自架构 |
| D4 | `A{n}-ARCH → A{n}-METER` | 观测面须先定义 |
| D5 | `A{n}-ARCH → A{n}-COMPAT` | 契约基线先行 |
| D6 | `A{n}-ARCH → E{n}-PREREG` | 处理臂定义先于预注册 |
| D7 | `A{n}-HOT → A{n}-COLD` | 无热面则冷面无输入 |
| D8 | `A{n}-HOT → A{n}-READ` | 读模型派生自真相 |
| D9 | **`A{n}-EXEC → E{n}-TREAT`** | 处理臂必须含执行面（HARD-2 补） |
| D10 | **`A{n}-HOT → E{n}-TREAT`** | 处理臂必须含真相热面（HARD-2 补） |
| D11 | **`A{n}-METER → E{n}-TREAT`** | 无探针则无法测（HARD-2 补） |
| D12 | `E{n}-PREREG → E{n}-BASE` | 未预注册不得跑 |
| D13 | `E{n}-PREREG → E{n}-TREAT` | 未预注册不得跑 |
| D14 | **`E{n}-TREAT → E{n}-SEM`** | 语义探针须有运行中的处理臂（HARD-2 补） |
| D15 | `E{n}-BASE → E{n}-ANALYSIS` | 缺基线不分析 |
| D16 | `E{n}-TREAT → E{n}-ANALYSIS` | 缺处理臂（两子跑）不分析 |
| D17 | `E{n}-SEM → E{n}-ANALYSIS` | 缺语义不分析 |
| D18 | `E{n}-ANALYSIS → E{n}-VERDICT` | 判定须有分析草稿 + 证据（HARD-2 / FC-28） |
| D19 | `E{n}-VERDICT → F{n}` | 反馈须在判定之后（不得改判） |
| D20 | `F{n} → A{n+1}-ARCH` | 反馈驱动架构 |
| D21 | `F{n} → E{n+1}-PREREG` | 反馈是下轮预注册输入 |
| D22 | `{F0..F{n}} → {GN-SEM, GN-METRIC}` | GN 须全部轮证据 |
| D23 | `{GN-SEM, GN-METRIC} → GN-REVIEW` | 独立审查 |
| D24 | `GN-REVIEW → FULL-BUILD → FULL-WIRE → FULL-REGRESS` | 阶段门 |

### 4.2 装置 / 测量串行边（不是依赖边）

| # | 串行约束 | 依据 |
|---|---|---|
| E1 | `BASE → TREAT → SEM`；其中 `TREAT` 内部 = **`fixed`（对照）→ `adaptive`（主臂）**（同一工作包的两个串行子跑） | 同一装置/同一负载状态；**并发即 A/B 失效**；固定先跑使 AEP 轴 manifest 可在 adaptive 前派生 |
| E2 | `E{n}` 整体与 `E{n+1}` 不并发 | 单实例重栈；资源门 |
| E3 | 测量窗口内**不得有构建 / 子代理 / 另一臂** | 污染测量（CPU/RSS/IO） |
| E4 | 多进程 AEP 实验的进程上限受 `AGENTS.md §4.15/§4.16` 资源门约束；**资源口径 = 进程树合计** | 内存/启动峰值（S-27） |

### 4.2.1 门边（时序门，S-18）

| # | 门边 | 判据 |
|---|---|---|
| G1 | `PREREG(mtime) → BASE(start)` | 预注册先于基线：`prereg.mtime < baseline.start` |
| G2 | `BASE(end) → MANIFEST(primary)` | 基线完成后才能派生 primary manifest |
| G3 | `MANIFEST(primary) → TREAT(fixed, start)` | 阈值先于处理臂：`manifest_primary.mtime < fixed.start` |
| G4 | `TREAT(fixed, end) → MANIFEST(secondary_aep)` | AEP 轴阈值来自对照臂 |
| G5 | `MANIFEST(secondary_aep) → TREAT(adaptive, start)` | `manifest_aep.mtime < adaptive.start` |

> **门边不是依赖边**：它们约束**时刻**，不产出数据依赖；违反任一门 → `BLOCKED(..._timing)`，不得开跑对应臂。

### 4.3 接口 / 协同边

| # | 关系 | 处理 |
|---|---|---|
| I1 | `A{n}-EXEC ↔ A{n}-HOT` | 事实生产/消费契约；ARCH 定契约后可并行 |
| I2 | `A{n}-COMPAT ↔ EXEC / HOT / READ` | 兼容是消费者；只读检查，不改对方 |
| I3 | `A{n}-METER ↔ 全部` | 只读观测；不改被测实现（外部探针） |
| I4 | `A{n}-ARCH ↔ A{n}-COMPAT` | 架构变更须同步兼容口径 |
| C1 | 夹具证据面（只读） | 只读消费；写其账本须跨支线协同 |
| C2 | `工程目录拓扑.md`（FC-04） | 写权不在本支线；只登记 + 上报 |
| C3 | **M4 崩溃注入** | **必须用隔离核实例**（本实例 PID/端口/offset）+ 跨支线协同；禁杀共享核 |

### 4.4 冲突图（从边表派生）

```
依赖：P0 → ARCH → {EXEC,HOT,METER,COMPAT,PREREG}
      HOT → {COLD,READ}
      {EXEC,HOT,METER} → TREAT ; TREAT → SEM
      PREREG → {BASE,TREAT}
      {BASE,TREAT,SEM} → ANALYSIS → VERDICT → F → ARCH{n+1}
      {F*} → {GN-SEM,GN-METRIC} → GN-REVIEW → FULL-BUILD → WIRE → REGRESS
装置：BASE ══ TREAT（内部 fixed ══ adaptive）══ SEM（串行，非依赖）
      E{n} ══ E{n+1}（不并发）
接口：EXEC ↔ HOT ; COMPAT ↔ {EXEC,HOT,READ} ; METER ↔ 全部
```

## 五、最大独立集（MIS）+ 宽度声明（HARD-2 / S-17 重算）

> **定义统一（S-17 / SOFT-3）**：**MIS-D = 依赖独立集**（只扣依赖边，纯结构机会）；**MIS-C = 可并发集**（再扣装置/测量/写面冲突，可实际排程）。**最大可达反链 = 6**；**level-synchronous width = 5**（层内最大集）；排程以 MIS-C 为准；**不得再并称「最大独立集=5 / 未缩宽」**。

**① 依赖边分层（拓扑序）**：

```
L0 = {ARCH}
L1 = {EXEC, HOT, METER, COMPAT, PREREG}
L2 = {COLD, READ, BASE, TREAT}
L3 = {SEM}
L4 = {ANALYSIS}
L5 = {VERDICT}
L6 = {F}
```

**② 同层两两无边核对（依赖）**：

- L1：五者均只依赖 `ARCH`，彼此无依赖边 ✓
- L2：`COLD`/`READ` 只依赖 `HOT`；`BASE` 只依赖 `PREREG`；`TREAT` 依赖 `{EXEC,HOT,METER,PREREG}` —— **彼此无依赖边** ✓

**③ 最大反链（真实结构宽）**：

```
A_max = { EXEC, METER, COMPAT, PREREG, COLD, READ }   （6 点；逐对不可达）
```

- `EXEC/METER/COMPAT/PREREG` 只依赖 `ARCH`；`COLD/READ` 只依赖 `HOT`；两组之间**无依赖边**。
- **可达性**：`ARCH` 完成后 `EXEC/METER/COMPAT/PREREG` 可起；`HOT` 完成后 `COLD/READ` 可起（`EXEC` 继续跑）⇒ 6 点**可在同一时间窗共存**（构建/静态/设计，无装置互斥）。
- **结构宽 = 6**。

**④ MIS-D（依赖独立集；level-synchronous 分组，不是最大反链）**：

```
MIS-D-1 = { EXEC, HOT, METER, COMPAT, PREREG }   （宽 5；同层）
MIS-D-2 = { COLD, READ, BASE, TREAT }            （宽 4；同层）
MIS-D-3 = { SEM } (1) → MIS-D-4 = { ANALYSIS } (1) → MIS-D-5 = { VERDICT } (1) → MIS-D-6 = { F } (1)
末段：{ GN-SEM, GN-METRIC }（2）→ { GN-REVIEW } → { FULL-BUILD } → { FULL-WIRE } → { FULL-REGRESS }
```

> **口径（SOFT-3）**：`5` 是**层内最大集**；**最大可达反链 = 6**（`A_max`）。**不得**再把「最大独立集 = 5 / 未缩宽」并称。

**⑤ MIS-C（可并发集；再扣装置 E1/E3/E4 + 写面）**：

```
MIS-C-1 = { EXEC, HOT, METER, COMPAT, PREREG }   （宽 5；level-sync）
MIS-C-1b = { EXEC, METER, COMPAT, PREREG, COLD, READ }（宽 6；跨层最大反链，构建/静态可共存）
MIS-C-2 = { COLD, READ }                         （宽 2）
MIS-C-3 = { BASE }                               （1；独占测量窗）
MIS-C-4 = { TREAT }                              （1；内部 fixed ══ adaptive）
MIS-C-5 = { SEM }                                （1）
MIS-C-6 = { ANALYSIS }                           （1）
MIS-C-7 = { VERDICT }                            （1；只读证据）
MIS-C-8 = { F }                                  （1）
末段：{ GN-SEM, GN-METRIC }（2）→ { GN-REVIEW } → { FULL-BUILD } → { FULL-WIRE } → { FULL-REGRESS }
持续：{ FC-25 静态审计 }（只读，不冲突）
```

**⑥ 组数 / 宽度**：MIS-D 轮内 **6 组**、MIS-C 轮内 **9 组**（含 `MIS-C-1b`）；**level-synchronous width = 5**；**可达性最大反链 = 6**。

**⑦ 逐对复算（`A_max`，宽 6）**：

- 写面：`session/`(含 `aep/`) / `test_reports/.../metrics/` / `compat/` / `prereg/` / `reconcile/` / `readmodel/` —— 两两**不相交** ✓
- 依赖：`EXEC/METER/COMPAT/PREREG` 只依赖 `ARCH`；`COLD/READ` 只依赖 `HOT`；两组无交叉边 ✓
- 装置：仅 `METER` 为设计（不跑 live）；`EXEC/COMPAT/COLD/READ/PREREG` 为构建/静态/设计 → **可共存** ✓
- **B4 取最大核对**：**最大反链 = 6**；`BASE`/`TREAT` 因装置互斥（E1/E3）只在**测量时间窗**内串行——**限制时间窗，不降结构宽、不删语义层**。

> **宽度声明**：**结构可达宽 = 6**（`A_max`）；**level-synchronous width = 5**；实际宽度 = `min(6, 主线程注意力, 失效隔离, 资源余量)`；**测量窗口内实际宽 = 1**（E3）。规划期实际宽 = 1（只做 P0）。

## 六、调度设计（共享装置 / 共享写面 / 资源窗口）

| 共享面 / 装置 | 调度设计 |
|---|---|
| `modules/模块i_EurekaProkaryon/` 多目录 | **目录级隔离**（`session/` / `aep/` / `event/` / `reconcile/` / `readmodel/` / `compat/` / `contracts/`）；接口先行、文件不交叠 |
| `.eureka/specs/F701_eureka-prokaryon/` | 文件级隔离（各锚写各文件）；禁同文件并行 |
| **实验装置（核 + 桥 + dev）** | **测量独占 + 串行**：`BASE → TREAT（fixed → adaptive）→ SEM`；**测量窗内禁构建/子代理**；单实例启动；`EUREKA_SPECTRUM_OFFSET` 领用 + `OFFSET_REGISTRY.md` 登记 |
| **AEP 多进程** | 进程数受 `AGENTS.md §4.15/§4.16` 约束；**串行启动**；设置 max；**资源口径 = 进程树合计 RSS/WS**；**不承诺 8GB/100 concurrent** |
| **VERDICT** | **无装置**（只读证据 + manifest）；与 `E{n}-ANALYSIS` 不共 owner；可在 ANALYSIS 后立即执行 |
| 核 / 桥（全机共享） | 不随 offset；重启/替换前走 `cross-branch-coordination`；**禁按进程名杀** |
| **M4 崩溃注入** | **只用本实例隔离核**（独立 PID / 端口 / offset）；注入前落协同锚点；**禁杀共享核** |
| 夹具证据面（只读） | 只读；写其账本须令牌 + 协同锚点 + 对方 ack |
| `工程目录拓扑.md`（FC-04） | 写权不在本支线；只登记 + 上报 |
| `public/` 契约 | 禁直写；只产提案，走 s0601 + V2 |
| 资源门 | spawn 前 `avail ≥ 6144MB`（软目标 8192）；单实例 ≈2.6GB / 核 ≈1GB / subagent ≈0.9GB；**单支线 1 套重栈** |
| 时间墙（§4.13 v46） | `case ≤120s / whole ≤300s / step ≤30s / stall ≤30s`；单轮 ≤5min；超需该轮授权；唯一入口 F40 |
| 可见窗红线 | 一切探针/守护/轮询无窗（py `creationflags=0x08000000`；node `windowsHide`） |

> **不靠减路回避**：冲突一律「排程」；资源紧张时**减宽 / 串行 / 缩分片，不删语义层**。

### 6.1 进度最大化理由（为什么这样并行 / 串行）

**并行（结构机会 + 净收益）**：

1. **写面不相交**：10 工作流落在不同目录/证据域 → 目录级隔离成立。
2. **预注册与实现并行**：`ARCH` 给出处理臂定义即可落 `PREREG`，不必等实现完成。
3. **METER 与实现并行**：外部探针只依赖观测面契约，早定义还能反向约束架构（可观测性进 A0）。
4. **COMPAT 每轮随行**：兼容是契约消费者，不是末段收尾（旧草案放末段 = 瀑布根源）。
5. **COLD / READ 并行**：都只依赖 `HOT`，彼此不相交。
6. **GN-SEM ∥ GN-METRIC**：只读同一证据树。
7. **AEP 两臂共享夹具**：`fixed` / `adaptive` 只差池模式，工具链复用。

**串行（不可交换）**：

1. **`BASE → TF(fixed) → TA(adaptive) → SEM`**：测量窗口独占；并发即污染 A/B（E1/E3）。
2. **`PREREG` 先于跑**：否则阈值事后编造。
3. **`{EXEC,HOT,METER} → TREAT`**：缺任一面，处理臂不是被测架构（D9-D11）。
4. **`TREAT → SEM`**：语义探针须有运行中的处理臂（D14）。
5. **`ANALYSIS → VERDICT → F` 串行**：判定必须先于归因；**F 仅在 `G-ROUND-GO` 通过后启动**（I-4）。
6. **`HOT → READ/COLD`**：顺序颠倒会先造「权威读模型」，违反 I-5。
7. **`GN` 在全部轮之后、`FULL` 在 `GN` 之后**：否则回到「FULL 才验证」的瀑布。

**为什么不等 FULL**：每轮最小可测把架构错误暴露在低成本点；留到 FULL 返工面 = 全量。代价是每轮重跑基线 + 过预注册——用固定开销换早期证伪，对「架构未定型」是净收益。

**关键路径压缩**：关键路径 = `ARCH → 构建波次 → BASE → manifest(primary) → fixed → manifest(aep) → adaptive → SEM → ANALYSIS → VERDICT → F`。并行吸收 `COMPAT`/`METER`/`PREREG`/`COLD`/`READ`；测量段不可避免串行（正确性优先）。

## 七、委派结构与深度

| 分支 | ① 闭包证据 | ② 接口证据 | ③ 净收益 | 结论 |
|---|---|---|---|---|
| **G-A 架构与契约**（W1+W7） | `architecture_contract@n`（FC-07/FC-09） | 与 W2/W3/W5 契约边 | 共用契约基线 | **建层** |
| **G-T 真相面**（W3+W4） | `truth_plane_contract@n`（FC-10/FC-11） | 与 W2/W5 事件契约 | 热/冷口径同源 | **建层** |
| **G-M 度量**（W6+W8） | `measurement_package@n`（FC-13..FC-18/FC-27） | 探针跨两臂/两变体 | 防两套量法 | **建层（不含判定）** |
| **G-E 执行面**（W2，含 AEP） | `execution_contract@n` + `aep_controller@n`（FC-08/FC-26） | 与 G-T 契约 | 单 WP，但 AEP 规模较大 → 可在组内下钻叶 | **直派叶（可再拆）** |
| **G-R 读模型**（W5） | `readmodel_report@n`（FC-12） | 与 G-T | 单 WP | **直派叶** |
| **G-V 判定**（W10） | `verdict@n`（FC-28） | 只读 manifest + 证据 | 单 WP，**owner 独立** | **直派叶（独立）** |
| **G-F 反馈**（W9） | `feedback@n`（FC-19） | 消费 VERDICT + G-M 证据 | 单 WP，**须异手且不兼 VERDICT** | **直派叶（异手）** |
| **横切**（P0 / GN-* / FULL-*） | FC-01..FC-04 / FC-20..FC-23 | — | 全局 | **group lead + 独立审查** |

**深度自定**：默认 2（group lead → 组 → 叶）。G-E 可下钻 `AEP 控制器 / 放置与迁移 / 执行契约 / 设置页需求` 叶；G-T 可下钻热/冷叶；G-M 可下钻夹具/预注册/基线/两臂/语义/分析叶。每加一层过三问，**不固定级数**。

**组级 owner（S-24）**：持组级契约、组内调度、残差与三值；**不自我闭合**；叶不得越级宣称闭合。**G-M 组长不得兼 `E{n}-ANALYSIS` / `E{n}-VERDICT` owner**；`VERDICT` 不得由 A 或 ANALYSIS 的 owner 兼任。

**轮内 go 定义（`G-ROUND-GO`；H-7 / HARD-3）**：

```text
G-ROUND-GO = (E{n}-VERDICT.result == "met")      # 只 M1–M4
           ∧ (E{n}-SEM gate == "pass")           # 语义门
           ∧ (FC-26 AEP gate == "pass")          # AEP 门
F{n} 启动 ⇔ G-ROUND-GO == true
不过 ⇒ 不启动 F{n}；A{n}-REWORK（A owner）→ 新 exp_id 重跑 E{n}；连续 2 次 ⇒ L3
```

**V3 两门（人类证据审；非工作包）**：

| 门 | 触发 | 证据 |
|---|---|---|
| **G-V3-a** | `F0` 后（最小架构 + 第一轮最小验证实验） | **HTML 报告 + Python 图表**：四指标 A/B、红先证、架构、差距、下一步 |
| **G-V3-b** | `FULL-REGRESS` + **MDLT 黄金基线**后 | **HTML + Python 图表**：全核、接线、兼容、四指标、MDLT、回归、永久账单、残余风险 |

> 详见 `spec.md §6.2` / FC-29；**不含 per-round manifest 人类确认**。

## 八、逐点委派就绪 brief

**P0（本轮，group lead）**：只写本目录五件；不写产品代码；**不跑 GN-004**。判据 FC-01..FC-04。

**A{n}-ARCH（G-A）**：只写 spec 区段 + `contracts/**` + 修订包；不写核实现。判据 FC-05/06/07。禁区：不重开 V1 / 落点（须人类授权）；契约变更走 V2。

**A{n}-EXEC（G-E，含 AEP）**：
- 边界：`session/**`（+ `aep/**`）。
- 判据：FC-08 / **FC-26**。
- 禁区：不写裁决/终态/闭合（I-5）；不改 `opencode/`；**默认 AEP**；**process-per-agent 隔离层须 V4**。
- 可选叶：`执行契约` / `AEP 控制器与防抖` / `放置与迁移` / `设置页字段口径`。

**A{n}-HOT（G-T）**：只写 `event/**`。判据 FC-08/FC-10。禁区：不得保留硬删；不得静默 fencing 冲突（AEP 依赖显式 fencing）。

**A{n}-COLD（G-T）**：只写 `reconcile/**`。判据 FC-11。`N/A` 须写明理由且 **F0 复核**。

**A{n}-READ（G-R）**：只写 `readmodel/**`。判据 FC-12。不得作权威。

**A{n}-COMPAT（G-A）**：只写 `compat/**` + 映射表。判据 FC-09。外部 API 变更走 V2。

**A{n}-METER（G-M）**：
- 边界：只写 `test_reports/f701_eureka_prokaryon/metrics/**`（探针定义与复算命令）；**不实现核内埋点**（外部探针原则）。
- 判据：FC-08（观测面）；**必须给出 M1 共同端点与 `prereg.load.W_ms`、M4 两臂注入对象、`n_min_design`**。

**E{n}-PREREG（G-M）**：只写 `prereg/**`；`thresholds="UNMEASURED"`；判据 FC-13。禁区：不得先跑后补；不得回填阈值。

**E{n}-BASE / TREAT / SEM（G-M）**：
- 边界：各自证据目录；**测量独占**；`TREAT` 内部 **`fixed` 先 → `adaptive` 后**。
- 判据：FC-14/15/16/18/26/27（E-TREAT 承载 FC-26 AEP 五不变量）。
- 禁区：不得并发；不得用处理臂自测当基线；不得改夹具；时间墙 + 适配器强制；**M4 只用本实例隔离核与分片**。

**E{n}-ANALYSIS（G-M，非 A 实现者）**：只写 `analysis/**`（**草稿**）；判据 FC-17/18/27。禁区：**不得判定是否超越**（判定权在 VERDICT）；不改阈值。

**E{n}-VERDICT（G-V，独立 owner）**：
- 边界：只写 `run_<n>/verdict.json`；**只读** manifest + 证据，**不改证据**。
- 判据：FC-28。必须给出 达标 / 未达标 / 不可判定 + manifest 回链 + 红绿并排。
- 禁区：owner 不得是 A / ANALYSIS / G-M 组长；不得回改证据或阈值；不得以「不劣化」替代 M1/M2 超越。

**F{n}（G-F，异手）**：只写 `feedback/**`；判据 FC-19；**`G-ROUND-GO` 之后**；不得只产报告不产架构修订；不得改判 verdict。

**GN-SEM / GN-METRIC / GN-REVIEW**：只写 `gn/**`；只读全部证据。判据 FC-20/21/22。不得自审。

**FULL-BUILD / FULL-WIRE / FULL-REGRESS**：`modules/模块i_EurekaProkaryon/**` 全量 + 接线（桥不改）+ **设置页 UI**。判据 FC-23。

**证据落点（双落点）**：

| 点 | 主落点 | 第二落点 | 台账行 |
|---|---|---|---|
| P0 | 本目录 | `note.md §三` | `tasks.md §八` |
| A{n}-* | `modules/模块i_EurekaProkaryon/<面>/**` + 修订包 | `note.md` | `tasks.md §八` |
| E{n}-* | `test_reports/f701_eureka_prokaryon/run_<n>/**` | `note.md` | `tasks.md §八` |
| **E{n}-VERDICT** | `run_<n>/verdict.json` | `note.md` | `tasks.md §八` |
| F{n} | `feedback/**` | `note.md` | `tasks.md §八` |
| GN-* | `gn/**` | `note.md` | `tasks.md §八` |
| FULL-* | `modules/模块i_EurekaProkaryon/**` + 对账 | `note.md` | `tasks.md §八` |

## 九、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| **既有消费面夹具（只读）** | 适配证明（不改造） | 消费面契约、证据面 | 只读 |
| **模块0 桥** | 事件契约（`seq/event_id`） | 桥端点/容量/背压 | 接线点（桥不改） |
| **renderer** | 读模型契约、去重/`seq` 要求、设置页 UI 契约 | IPC | IPC（后续轮） |
| **Eukaryon 治理层** | 事件流接入契约 | ledger/投影/校验 | 权威层级（§九） |
| **opencode 基线** | 无（只读） | 源码 | 无 |
| **工程目录拓扑 owner** | 登记请求 | 登记结果 | 写权对方 |

## 十、失败回退锚点

| 点 | 回退锚点 |
|---|---|
| P0 | 闸门包升级；不得绕过 |
| A{n}-ARCH | 上一已闭合架构契约 |
| A{n}-EXEC | 上一有效执行契约；**AEP 异常 → 回退 `fixed` 池** |
| A{n}-HOT | 上一有效事件契约；不得降级为可硬删 |
| A{n}-COLD | `N/A` 声明态（须不影响本轮指标 + F0 复核） |
| A{n}-READ | 只读派生 |
| A{n}-COMPAT | 上一映射表；禁「先破后修」 |
| E{n}-PREREG | 不全即 `BLOCKED` |
| E{n}-BASE/TREAT/SEM | 报错/超时/STALL → `当前不可判定`；重建观测面 |
| E{n}-ANALYSIS | 判据恒真/恒假 → 重做红先证；不得改断言变绿 |
| **E{n}-VERDICT** | manifest 缺失/时序违例 → `不可判定`（不得猜）；owner 不独立 → 判 `FAIL`（自审） |
| F{n} | 根因不可证伪 / 无架构修订 → 交回 G-M 补证据 |
| GN-* | 任一项不过 → 回 `A{n+1}` |
| FULL-* | 回归非无损 → 回 FULL-BUILD |
| **单元级** | 保留基线臂 + 已闭合架构；`note.md` 留痕；上报人类 |

## 十一、树级自检（A-F；SP-03/D1 已更正）

- **A 结构完整**：A1 双向覆盖（FC-01..FC-29 ↔ 21 个工作包类型）✓；A2 六列填满 ✓；A3 边标型（依赖/装置/门/接口分列）✓。
- **B 并行合理性**：B1 逐对复算（MIS-D-1..6 / MIS-C-1..8 + `A_max`，§五）✓；B2 串行边归因（ARCH 先行 / PREREG 先于跑 / 测量独占 / `{EXEC,HOT,METER}→TREAT` / `TREAT→SEM` / `ANALYSIS→VERDICT→F`（`G-ROUND-GO` 后）/ GN 在全部后 / FULL 在 GN 后）✓；B3 前置真需（TREAT 需三面 + METER；VERDICT 需 ANALYSIS + manifest）✓；**B4 取最大核对：最大反链 = 6（`A_max`）；level-sync = 5；BASE/TREAT 仅在测量窗串行（限时间窗，不降结构宽/不删语义层）** ✓。
- **C 调度**：C1 每共享面有调度（§六）✓；C2 验证批次合并（VB-0..VB-10）✓。
- **D 可复算**：D1 重算一致（**21 个工作包类型 = 14 轮内 + 7 末段**；边数 **D1-D24** + **G1-G5** + E1-E4 + I1-I4 + C1-C3）✓；D2 假设清单（§十二）✓。
- **E 风险**：E1 回退点（§十）✓；E2 重开条件（§十三）✓。
- **F 树级**：F1 根唯一 ✓；F2 轮内 DAG 无环（跨轮反馈构成迭代环，由 gate 收敛）✓；F3 叶有独立判据 ✓；F4 中层有组级契约 ✓；F5 台账可追溯（`tasks.md §八`）✓；F6 无空壳层（三建层分支均 ≥2 叶且有组级产物）✓。

> **SP-03 更正**：三向一致 = `spec.md §十一`（FC-01..29）= `tasks.md §二..§六`（**21 类型**）= `topology.md §三`（**21 行**）；**不再以旧 18 点 / 旧 FC 集自检**。
> **D1 更正**：轮内 **14** = `ARCH, EXEC, HOT, COLD, READ, COMPAT, METER, PREREG, BASE, TREAT（含 fixed/adaptive 两串行子跑，仍属一个工作包）, SEM, ANALYSIS, VERDICT, F`；末段 **7** = `P0, GN-SEM, GN-METRIC, GN-REVIEW, FULL-BUILD, FULL-WIRE, FULL-REGRESS`。**合计 21**。
> **SP-02 更正（S-19）**：`E{n}-PREREG` / `E{n}-BASE` 的闭合判据**不得引用未来谓词**（如「同轮 manifest 已派生」「处理臂已跑」）；它们的闭合只看**自身动作 + 既有证据**。

## 十二、假设清单（推断项不得用于合并 / 拆分 / 判绿）

> **诚实映射（S5-7）**：核侧四指标的口径与 `[UNMEASURED]` 边界**以 `spec.md §5.2` 为唯一权威**；本文件不复制**核侧四指标**数字、不自行改写。

**已验证（事实 + 证据）**：

1. opencode 有 append-only **插入** `opencode/packages/core/src/event.ts:336-348`、per-aggregate `seq` `:294-302`、`event_id` **主键** `opencode/packages/core/src/event/sql.ts:13`、`(aggregate_id,seq)` **唯一索引** `:22`、重放 `:441-512`、事件↔投影同事务 `:239-352`。
2. causation / correlation / ack / outbox **均缺**（`opencode/packages/schema/src/event.ts:29-40`）。
3. fencing 仅聚合级 `owner_id`（`opencode/packages/core/src/event/sql.ts:7`）；默认冲突**静默 `return`**（`event.ts:291-293`）；`claim()` **无条件覆盖**（`:525-532`）。
4. `remove()` **硬删两表**且公开（`opencode/packages/core/src/event.ts:146/514-523/631`），调用点 `opencode/packages/opencode/src/session/session.ts:630`。
5. 双执行路径**都真实接线**：V1（`opencode/packages/opencode/src/session/prompt.ts:1352` / `processor.ts:650`；入口 `opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts:412-413`）与 V2（`opencode/packages/core/src/session.ts:360-382` → `execution/local.ts:16-20` → `run-coordinator.ts:67-79`；入口 `opencode/packages/server/src/handlers/session.ts:143-144`）。
6. interrupt 只置内存 `idle`（`opencode/packages/opencode/src/session/run-state.ts:163-171` + `effect/runner.ts:171-202`），**不写 durable 终态**；终止端点返回**受理回执**（`opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts:336-346`；路由说明 `opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts:295-309`）。
7. subagent = **同进程独立会话**（`opencode/packages/opencode/src/tool/task.ts:202-218`）；`hangWindow` 核内仅元数据（`:243`）。
8. `context-epoch.ts` = 每会话 SystemContext 基线与 `baseline_seq`；`history.ts` = 按 compaction/epoch 过滤解码；`projector.ts` = durable 事件投影落关系表。
9. SQLite **单许可串行**（`opencode/packages/core/src/database/sqlite.node.ts:115-124`）。
10. `SessionStreamBus` per-session seq 只进丢帧记录、不入帧载荷、无去重（`cherry-studio-v1.9/src/main/services/agents/services/channels/SessionStreamBus.ts:24-39,83-100,112`）。
11. 指标口径：端到端 `D_total_click` 363.4/757.1；投影段 `D_proj` 356.7/743.7；主进程段 119.0；渲染层 170.4 / 48.4 / 231.4；`store→commit` 占 `D_proj` 47.8%。**以上均不属核侧**。
12. N=10/50/100 的 p50/p95/队列/GC/CPU/GPU **全 `[UNMEASURED]`**；`multi-session` tier（n=20）不得当 N 基线。
13. 核 WS 321.9 / Private 971.6MB，7634 sessions → `0.1273MB/session` = **全局平均上限**。
14. 既有实测报告集**无**核侧四指标定义、**无**任何核侧实测基线。
15. 理论不变量 I-1..I-5 各有原文锚（`spec.md §六`）。

**推断（不得用于合并 / 拆分 / 判绿）**：

1. **四平面**是工程推论（原文仅三层同心模型）。
2. A_n 将在 M1/M2 上超越 opencode——待每轮 E 检验。
3. 多会话共享 executor ≈ 7–246MB `[推断]`。
4. process-per-agent 128.1–254.8GB `[推断]`；**AEP 形态为 `[推断, INFERRED-STRONG]` 驱动**，非实测。
5. **新核落点 `modules/模块i_EurekaProkaryon/`** —— **人类裁决**（非推断；§二十一）。
6. **早期轮冷面可 `N/A`** —— 推断「不影响 M1–M4」；**F0 必须复核**（S-13）；实证影响 → A1 提前纳入。
7. 语义对齐可用既有消费面做探针 —— 推断「夹具足够覆盖语义面」；不足 → 扩探针或 `当前不可判定`。
8. **AEP 防抖参数（deadband/滞回/冷却）** 的初始值 —— 推断；须由 E 轮 `scale_events` 实测校准。
9. **AEP 迁移无 split-brain** —— 推断（靠 lease+fencing 保证）；须由 FC-26 反例证明。
10. **M1 静止窗口 `prereg.load.W_ms`（默认 200ms）** —— **预注册声明参数，非实测**；两臂同值；若噪声导致误判，下一轮可重定（当轮不得改）。
11. **基线臂 M4 注入对象 = 唯一 opencode executor 进程** —— 基于「基线为单核进程」的事实推断；若基线实际多进程，须在预注册写死其进程选择规则。
12. **VERDICT 机械可判** —— 推断「manifest 判定式可完全机械化」；若出现需要人类解释的歧义 → `不可判定` 并升级 L3 人类（V3 不覆盖 manifest 歧义）。

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| M1/M2 连续 2 轮未超越 | 停迭代 → L3 请示 |
| 架构修订被证伪 | 回 `A{n}-ARCH`；不得局部补丁 |
| 基线不可得 / 报错 / 超时 | `当前不可判定`；回 `A{n}-METER` |
| manifest 时序违规 | `BLOCKED`；重建时序 |
| 夹具不足以覆盖语义面 | 扩探针或 `当前不可判定`；不得自制夹具 |
| 权威层级 / 落点冲突 | 停 A 轮；按 §九 校正；**重开须人类显式授权** |
| opencode 基线漂移 | 重评 COMPAT/HOT；冻结新指纹 |
| **AEP 控制器持续 thrash / 迁移裂脑 / OOM** | 重开 `A{n}-EXEC` AEP 部分；回退 `fixed`；V4 裁决 |
| **VERDICT 与 A / ANALYSIS 同手 / 判定歧义** | 判 `FAIL`（自审）；歧义 → `不可判定` + 升级 L3 人类（V3 不覆盖 manifest 歧义） |
| 资源不足 | 减宽 / 串行 / 缩分片；不删语义层 |
| `[推断]` 被实测推翻（AEP / 多会话共享 executor） | 重开 ARCH + V4 人类裁决 |

## 十四、变更区（append-only）

> v1（2026-11-10）：从零重锻（迭代环拓扑 + 20 类型 + MIS 宽 5）。
> v2（2026-11-10，R1 修正 + AEP）：**HARD-2** 建立**唯一权威边表**（D1-D23 / E1-E4 / I1-I4 / C1-C3），补 `EXEC/HOT/METER→TREAT`、`TREAT→SEM`，依赖边与装置串行边分列；MIS 重算（MIS-1..MIS-6，宽 5；BASE/TREAT 分属不同集）；SP-03/D1 更正（保持 **20 类型**：13 轮内 + 7 末段；TREAT 含 adaptive→fixed 两串行子跑（**v4 更正：fixed 先**））。**AEP** 执行面默认（W2 承载实现、W6/W8 承载实验、W1 承载契约）；设置页需求；隔离层 V4 门。**S-7** ANALYSIS 只产草稿、判定权在 GN（**v4 更正：判定权 = `E{n}-VERDICT`**）。**S-8** M4 隔离实例 + 协同。**S-13** A0-COLD `N/A` 由 F0 复核。**S-6** 全路径引用。
> v3（2026-11-10，R2 修正 + H-6/H-7）：**HARD-1** M1/M4 两臂共同端点（`spec.md §5.1` / §三）；`W` 与 M4 基线对象入矩阵；**HARD-2** 新增 **W10 / `E{n}-VERDICT`**（21 类型；14 轮内 + 7 末段）；边表加 `ANALYSIS→VERDICT→F` 与 **门边 G1-G5**；MIS 拆 **MIS-D / MIS-C**（宽 5）；测量顺序改 **`fixed` → `adaptive`**（AEP manifest 可前置）；**S-15** AEP 五不变量唯一；**S-16** J11 改写；**S-17** MIS 定义统一；**S-18** 门边入表；**S-19** BASE/PREREG 闭合去未来谓词；**S-20** 红先证 1:1；**S-21** `N_declared` 整数；**S-22** `scale_events` 入 manifest；**S-23** 指纹时序措辞；**S-24** G-M 非判定 owner；**S-25** 诚实映射写回；**S-26** 路径补全；**S-27** 资源口径进程树合计；**S-28** `fixed` 入口；**S-29** `n_min ≥ n_min_design`；**S-30** tasks 变更区。
> v4（2026-11-10，R3 修正 + N3）：判定权 / 测量顺序 / MIS-C 文本残留清零；N 口径 `N_sweep` + `N_declared=max`；VERDICT 只 M1–M4 + `G-ROUND-GO`；N3-1..N3-8。
> v4-r4（2026-11-10，R4 复审修正）：冲突图/串行项/F brief 统一 ANALYSIS→VERDICT→F（G-ROUND-GO 后）；MIS-C-1..8；路径补全；残词「多会话共享 executor」；§七补 G-ROUND-GO 定义；计数/记录对齐（R1–R4）。
> v4-r5（2026-11-10，R5 警示放行后收尾）：S5-1 控制字符清零；S5-2 状态/记录（R4/R5 + task_id）；V3 两门（G-V3-a/G-V3-b，HTML+Python 图表）；M2 双面可观测；S5-3..16（门控简写 / G-METRIC FAIL 语义 / 红表映射 / 指标口径 / 诚实映射 / AEP_DESIGN §6 映射）。
> v4-r6（2026-11-10，R6 最终复审修正）：R5 摘要实体落盘；G-V3-a 触发 = E0+VERDICT→G-ROUND-GO→F0 后；M1/M2/M3 判定式字段绑定；拓扑最大反链 6 / level-sync 5；S5-1 记录改 source_fingerprint；FC-15 fixed 先；诚实映射限定核侧四指标。
> v4-r7（2026-11-10，R7 最终复审 SOFT 清理）：SOFT-1..17 全清（版本/记录 **v4-r7 / R1–R7**；FC-26 入 E-TREAT；GN-REVIEW 复核 FC-26；`prereg.load.W_ms`；字面换行符清零）。
> v4-r8（2026-11-10，**本轮人类裁决落锚；非 GN 重审**）：新增 **§十六 S5 依赖图与 F701 前置关系**（D-1 落地）；D-2 F34 冻结（解冻条件 = `FULL-WIRE`）；D-3 V2 前移至 A0；D-4 V3 两门确认；D-5 V4 默认关闭；D-6 V5 三段；D-7 V6 四项。拓扑结构（21 类型 / 唯一边表 / MIS）**不变**。
> 后续一律追加，不覆写。

## 十五、交接（三段，强制）

- **(1) 工程过程**：STRATEGY v2 → 加载 X4/popper/G0 → 旧草案仅 salvage → 读 R1–R6 + AEP → 2 路独立核对 → v1 → **R1 阻断** → v2 → **R2 阻断** → v3 → **R3 阻断** → v4 → **R4 阻断** → v4-r4 → **R5 警示放行** → v4-r5 → **R6 阻断** → v4-r6 → **R7 警示放行** → v4-r7（S5 + V3/M2 + SOFT 清理）。
- **(2) 交接状态**：F701 规划期 · 三值 = **未闭合**（**R7 警示放行（无 HARD）** → v4-r7 → 人类 `[V]`（基本批准已落）+ Homura 固定）。
- **(3) 最终结果**：结构面 v4-r7 完成；未闭合项 = `[V]` / Homura / FC-04 / FC-28 owner / G2 / 全部 E 轮实测（`[UNMEASURED]`）；接续入口 = `[V]` → Homura → Campaign 1（A0）。

## 十六、S5 依赖图与 F701 前置关系（2026-11-10 人类裁决 D-1 落地；append-only）

> **口径**：F701 = **S5 内特殊支线（新核前置/并行）**；本节回答两件事——**哪些 S5 面等 F701**、**哪些不等**。
> **纪律**：依赖图是**调度依据**，不是「全 S5 等 F701」。**不得**把 S5 压成串行等 F701；也不得在 F701 未接线前宣称替代旧核。

### 16.1 依赖图（F701 视角）

```mermaid
flowchart LR
  subgraph NOW["不等 F701（并行推进）"]
    f23["f23 AC 范式基座（闭合）"]
    f25["f25 产品侧规划体系"]
    f26["f26 模式与启闭"]
    f27["f27 集群树"]
    f30["f30 品牌"]
    f31["f31 架构审计"]
    f35["f35 音效"]
    f37["f37 锚点契约"]
    f38["f38 崔判官"]
  end
  subgraph IFACE["接口依赖（契约先冻，工作面不等）"]
    f28["f28 能力融汇（核侧面）"]
    f29["f29 运行时配置（核侧迁移面）"]
    f39["f39 统一终止（核侧 run-state 面）"]
    URSL["URSL undo 语义（事件/恢复面）"]
    f36["f36 核独立看护（模式继承）"]
  end
  subgraph WAIT["等 F701（真前置）"]
    f34["f34 冻结 → 解冻 / R11"]
    f24b["f24-β 分发前最终冻结"]
    V6["V6 交付门"]
  end
  F701["F701 eureka prokaryon<br/>A0 → E0 → F0 → … → GN → FULL → WIRE"]
  f23 --> F701
  f24["f24 双通道套装 / F40 适配器（已落）"] --> F701
  F701 --> f28
  F701 --> f29
  F701 --> f39
  F701 --> URSL
  f36 -.-> F701
  F701 --> f34
  F701 --> f24b
  F701 --> V6
```

**图例**：实线 = 严格前置（后者需前者产物）；虚线 = 模式继承（不阻塞，但须遵守同一纪律）。

### 16.2 等 / 不等 明细（逐支线）

| 支线 | 与 F701 的关系 | 判据（为什么） | 谁等谁 |
|---|---|---|---|
| **f23** | 基座（已闭合） | rules/skills/prompt 载体；F701 已消费 | F701 等 f23（已完成） |
| **f24 / F40** | **F701 依赖其装置** | 唯一测试入口适配器 + 双通道纪律 + 语义映射 | F701 等 f24（已完成部分） |
| **f24-β（分发前最终冻结）** | **等 F701** | 分发基线须含新核接线后的最终态；先冻结会立即作废 | **f24-β 等 F701 `FULL-WIRE`** |
| **f24-golden-baseline** | 协调、不阻塞 | GB1 未开启；若其基线含核侧行为，须与 F701 的 MDLT 黄金基线错峰/共用口径 | 互不阻塞（协调窗口） |
| **f25** | 不等 | 产品侧规划体系（四锚/三问钩子/入口）与核实现无写面交叠 | 并行 |
| **f26** | 不等 | 模式/启闭（U7 + 治理子部分）；F701 不改 madoka 写面 | 并行 |
| **f27** | 不等 | 集群树（cherry 渲染 + 主进程）；不碰核执行面 | 并行 |
| **f28（核侧面）** | **接口依赖** | 核能力（回滚/压缩/分叉）挂哪套核由 **A0 执行契约** 决定；契约未冻前其核侧接线目标会漂移 | **f28 核侧面等 F701 `A0-EXEC` 契约冻结**；cherry 侧不等 |
| **f29（核侧迁移面）** | **接口依赖** | 运行时配置迁移若落核侧，须按新核 config 契约；`.eureka` init/迁移面不等 | **f29 核侧面等 F701 `FULL-WIRE`**；`.eureka` 面并行 |
| **f34** | **冻结（真前置）** | D-2：保留 R1–R10、停 R11、不动代码/实验；解冻 = F701 接线后 | **f34 等 F701 `FULL-WIRE`** |
| **f36** | 模式继承（不阻塞） | 核独立看护（脱离实例树、不连带杀共享核/桥）是 F701 新核托管的**同款纪律** | 并行；F701 遵守 |
| **f37** | 不等 | 锚点契约与信号体系；F701 经 Homura 写锚点 | 并行 |
| **f38** | 不等 | 崔判官系统（治理/判定侧） | 并行 |
| **f39（核侧 run-state 面）** | **强接口依赖** | A0-EXEC 收敛 V1/V2 执行路径 + 新建 durable 终态事实 ⇒ f39 的 run-state/终止语义目标面被重定义 | **f39 核侧面等 F701 `A0-EXEC` 冻结**；渲染/终止 UI 面不等 |
| **URSL（undo 语义）** | **接口依赖** | undo/recovery 依赖事件账本「append-only + 无硬删 + 可重放」口径（A0-HOT） | **URSL live/undo 面等 F701 `A0-HOT` 冻结**；U1 候选闭合不等 |
| **V6 交付** | **真前置** | D-7：FULL + 全接线 + MDLT 黄金基线 + 回归 + GN-004/人类终审 | **V6 等 F701** |

## 十七、E0 执行结果与装置事实（2026-11-10；append-only）

> **性质**：结果登记 + **装置/夹具限制**登记；**不改** §四 唯一边表、§五 MIS、§三 21 类型。

### 17.1 E0 结果（真实数值；主臂 = fixed）

| 指标 | baseline | fixed | adaptive | 门限 | 判定 |
|---|---|---|---|---|---|
| M1 p50 | 461.0 ms | **63.5 ms** | **31.5 ms** | ≤397.1 ms | PASS（0.138） |
| M2 eps | 12.041 | 1.576 | 0.988 | ≥20.371（q≤10） | **FAIL**（0.131） |
| M3 MB/session | −40.2/−3.78/−0.65/−1.24 | 2.684/0.547/0.110/0.056 | 2.672/0.545/0.108/0.055 | 8.077/1/1/1 | PASS |
| M4 | 1.00 / ✓ / ✓ | 1.00 / ✓ / ✓ | 1.00 / ✓ / ✓ | ≤base ∧ fc ∧ rb | PASS（fixture_limited） |

**VERDICT = not_met**；**G-ROUND-GO = false**（verdict ∧ SEM ∧ AEP 三者均未过）；**F0 未启动**。

### 17.2 装置新增事实（影响下一轮调度）

| # | 事实 | 影响 |
|---|---|---|
| **E0-ARM-1** | 基线臂 = `arms/baseline_adapter.py`（canonical ↔ opencode 1.19）+ `arms/mirror.py`（5ms 轮询镜像，偏置 ≤5ms） | 两臂**同探针**成立；M1 基线值含 ≤5ms 镜像偏置（已在 manifest/分析登记） |
| **E0-ARM-2** | 基线 provider = 本地 deterministic fake（**无密钥**） | M1–M4 可测；**SEM 不可比 → BLOCKED** |
| **E0-ARM-3** | opencode 启动 RSS 峰值 ~1030MB | F40 以 `--rss-limit-mb 1536 --approval-ref` 例外（人类已批同类） |
| **E0-FIX-1** | M4 种子会话落点集中（全落同一 shard） | M4 三臂 affected 均 1.0 → **无区分力**；下轮须按 shard 分配种子 |
| **E0-FIX-2** | M3 基线边际为负（SQLite 落盘 + RSS 噪声） | 门限按 `max(0,base)+max(3σ/N,1MB)`；N≥10 分辨率 1MB（`rss_noise.json` σ_idle 2.69MB） |
| **E0-MET-1** | AEP 实验轴（`scale_events`/`migration`/`oom`/`split_brain`）本轮未跑 | `secondary_aep` **MISSING**；AEP 门不成立（单元级 AEP-1..5 不替代） |
| **E0-MET-2** | M2 = 稳态事件吞吐（事件更多=更高） | A0「更省」反被判低（+6 vs +61 行/5s）→ **口径语义**，需人类裁决 |

### 17.3 调度含义

- E0 单案最大 95.3s（<120s），**测量独占仍成立**；两臂测量窗口互斥已由 `arm_env` 串行保证。
- 下轮（E0b）需 **A0-REWORK**：接 `probe_aep`、M4 种子按 shard 分配、视裁决处理 M2 口径；**不重做 A0 八包**。

## 十八、E0-M2-DIAG 装置事实与口径（2026-11-10；append-only）

| # | 事实 | 影响 |
|---|---|---|
| **DIAG-1** | 真实 provider 已接通：`deepseek/deepseek-v4-pro`（`deepseek-chat` 不在 catalog）；key 只读 auth.json → 子进程 env，**零落盘** | real 口径可用；SEM 内容层仍不可比（A0 无模型） |
| **DIAG-2** | **M2 窗口在注入之后开启** → 测的是「尾流 churn」，不是容量 | 口径缺陷 `D-T2-3`；须 E0b closed-loop |
| **DIAG-3** | 事件粒度：baseline 8.55（fake）/11.625（real） vs A0 5.0 per session | raw eps 差异主要来自粒度 × 窗口占比（4.46×） |
| **DIAG-4** | A0 账本**缺 `session.created`**；baseline **缺 durable terminal** | A0 真实功能缺口（出生）；baseline 控制面不完整 |
| **DIAG-5** | real M1 疑测 `agent=title` 流 | M1 real 口径缺陷 `D-T3-2`；下轮需禁用/替换 title |
| **DIAG-6** | A0 M2 逐类事件实测不可得（DB 被后续 case 覆盖） | 用派生值并标 `[derived]`；下轮须按 case 独立 DB |
| **DIAG-7** | fake/real raw-eps 比值一致（8.70× vs 9.35×，误差 6.95%） | fake 可作**比值**代理；**不可**作绝对容量代理 |

**结论**：12.9× = **实验语义缺陷**（窗口位置 + 指标定义 + 粒度），非架构缺陷；A0 持续容量未测 → 该问题 **当前不可判定**。

## 十九、E0b closed-loop 装置结果（2026-11-10；append-only）

| # | 事实 | 影响 |
|---|---|---|
| **E0B-1** | closed-loop = worker 持续 create→prompt→等完成→下一轮；稳态 5s；两臂同一探针（仅完成判定分支：baseline「busy→非 busy」/ A0「terminal 且 reason=completed」） | 12.9× 的窗口前提取消 |
| **E0B-2** | baseline **N≥50 不可承载**：N=50 → 0 完成；N=100 → 0 完成 + queue=100 + turn>13s | `N_declared=100` 的 M2 对 baseline **BLOCKED**；判定 scope = N=20 |
| **E0B-3** | A0 fake **N=100 = 44.8 cps**（queue 39）；real N=20 = 17.2 cps（queue 20，`turns_failed=0`） | A0 在声明 N 上不为零；real 受 provider 延迟限制 |
| **E0B-4** | E0b verdict = **met**（timing_gate=true、certifiable=true、59/59） | 门槛合规：baseline.end < manifest < final_fixed.start |
| **E0B-5** | E0b-SEM = PARTIAL/BLOCKED；AEP 轴 MISSING | **G-ROUND-GO(E0b) = false**；不宣称达标 |
| **E0B-6** | 结论：**实验语义缺陷**（closed-loop 反转）；A0 N=100 real = `[UNMEASURED]` | 下一步：real N=50/100（费用/超墙授权）+ 语义采集器 + probe_aep |

**新增器械纪律**：轮询随 N 调整（N≥50 → ≥100ms）；费用上限只计 `POST .../prompt`；无效运行隔离到 `run_e0b/_superseded/`。

## 二十、v47 模型纪律的拓扑影响（2026-11-10；append-only）

| # | 事实 | 影响 |
|---|---|---|
| **V47-1** | 真实 provider 只能用 `deepseek-flash` | `arm_env_real.DEFAULT_MODEL` 与 `session/model_runner.DEFAULT_MODEL` 必须改；否则产出不可作证据 |
| **V47-2** | 旧 real（`deepseek-v4-pro`）→ **exploratory** | E0/E0b 的 real 数值不进入任何 M2/SEM/容量结论；**fake 结果不受影响** |
| **V47-3** | 新 real = `E0c`（`run_e0c/**`） | 与新判据共存：E0/E0b 保留原 verdict；E0c 独立三门（VERDICT/SEM/AEP） |
| **V47-4** | 规模阶梯 N=20 → 50 → 100（超墙须 overrun） | N=100 只在两臂都可承载且 ≤120s/案时执行；否则 BLOCKED + overrun 请求 |

## 二十一、E0c 装置结果（v47；append-only）

| # | 事实 | 影响 |
|---|---|---|
| **E0C-1** | 模型纪律落地：默认模型已改 `deepseek/deepseek-flash` / `deepseek-flash`；实跑证据 baseline log 20 行 + A0 120/120 assistant 行 | real 产物符合 v47，可作证据 |
| **E0C-2** | real(flash) closed-loop N=20：baseline **0.5 cps** vs A0 **22.4 cps**（44.8×）；adaptive 22.0 | 与 E0b(v4-pro) 的 17.2 同量级；结论不依赖 v4-pro |
| **E0C-3** | SEM 采集（完整文本/tool/seq/terminal）已接入 `run_case --metric SEM`；real 文本 3/3 严格相等 | 语义门有真实证据；fake 仅为管道代理 |
| **E0C-4** | AEP 接入 `run_case --metric AEP`；AEP-1/2/4/5+migration PASS；4 键不可判 | AEP 门 = undecidable；`secondary_aep` manifest 已派生 |
| **E0C-5** | M4 种子按 shard 分配（2/shard）；affected 2/4 但探针自口径仍 1.0 | `fixture_limited` 仍在（判据分母未改） |
| **E0C-6** | 时序门 309ms 余量（ms 级来自 `case_meta`） | 秒级证据不足以区分；已在 verdict 登记 |

## 二十二、补门装置事实（2026-11-11；append-only）

| # | 事实 | 影响 |
|---|---|---|
| **E0C-7** | AEP-3 需 gateway 地址（`/internal/lease/*` 只在 gateway）→ 探针加 `--gateway-url` | AEP-3 由「永不可判」→ 可判 |
| **E0C-8** | `/healthz.counters.scale_events_total` 已补（router 1 行 + 单测） | `aep_scale_events` 可观测 |
| **E0C-9** | OOM 注入 = 有界 ballast ≤384MB（先断言资源、`finally` 释放） | 可判；零越阈 |
| **E0C-10** | 抢占注入 = 并发 acquire + 旧 token 写；判据 `dual_active=0` 且 409 `EUREKA_FENCING_STALE` | AEP-3/split_brain 可判 |
| **E0C-11** | M4 分母 = 种子总数（2/shard）；fixed 2/4=0.5 | 分母问题解除 |
| **E0C-12** | `scale_events` 覆盖偏弱：`initial_n==max`（headroom=0）→ 仅幂等 scale | thrash 抑制未真正检验（AR-B） |
| **E0C-13** | SEM2 采到完整 tool 序列 + honesty；A0 纯文本 prompt 额外调工具 | SEM 唯一缺项（AR-A） |

## 二十三、修复与门通过（2026-11-11；append-only）

| # | 事实 | 影响 |
|---|---|---|
| **E0C-14** | 工具意图硬门：`tools` 仅在 `has_tool_intent(text)` 时提供 | 消除 p0/p3 溢出调用；p2 仍可触发 |
| **E0C-15** | `tool_intent` 落账（`message.assistant.data.tool_intent`） | 可审计 |
| **E0C-16** | SEM v3 = pass（real flash；非工具 prompt 逐字相等 + tool 样本触发 + honesty 全 true） | 语义门成立 |
| **E0C-17** | `G-ROUND-GO=true`（v2）→ F0 → G-V3-a | 迭代环进入反馈/证据审 |
| **E0C-18** | **读模型未消费 A1 事件**（`rm_message=0`/`rm_part=0`）；healthz 缺 6 计数器 | **P0 缺陷**（AR0-5/AR0-4），F0 新发现 |

## 二十四、P0 修复的装置事实（2026-11-11；append-only）

| # | 事实 | 影响 |
|---|---|---|
| **E0C-19** | A1 事件→读模型映射（5 类新事件，legacy 保留） | 读面可见对话（`rm_message=3/rm_part=3`）；重建/幂等/乱序有证据 |
| **E0C-20** | `rm_message.content/data` 为 additive 可空列（就地补列） | 旧投影兼容；契约待裁定 |
| **E0C-21** | healthz 6 计数器 additive；旧 5 不变 | 观测面补齐；`lag` 为「距最近 append」绝对时延（非分位） |
| **E0C-22** | 回归 138 passed；fake 探针不劣化（M1 56ms 为方差） | 修复未引入退化 |
| **E0C-23** | 未进入 E1/FULL；N=50/100 未跑；V2 未提交 | 阶段边界保持 |

## 二十五、P1/E1 装置事实（2026-11-11；append-only）

| # | 事实 | 影响 |
|---|---|---|
| **E1-1** | 流式为**传输层**（SSE 累积），事件面仍单条 `part.text` | 不引入 churn；TTFT 可观测 |
| **E1-2** | 多 tool 一轮多调用 + 因果链（`causation_id`）；上限 3 轮/4 调用 | 顺序/因果可机判 |
| **E1-3** | adaptive `initial_n<max`（headroom=1）；2→3→2；thrash 冷却抑制 | scale 事件方向可测 |
| **E1-4** | E1 判定用 **post-manifest** 5 臂（M1/M3/M4 + real fixed×2 + adaptive） | 时序门 primary_ok=true；O1 闭合 |
| **E1-5** | M2 completion_rule 跨臂不同（O3）：A0 每轮 terminal 计一次（157>20），baseline 7 completed + 13 aborted | 22× 比值**不可读作同义吞吐**（须并报 effective_per_s） |
| **E1-6** | M4 分母 2 vs 4（O2）：affected 均 2，ratio 降由分母驱动 | 需等分母 + 等量种子（AR1-3） |
| **E1-7** | SEM 3/3 pass；比较器否定式误判已修（D-T1） | SEM 门成立 |

## 二十六、E2 装置事实（2026-11-11；append-only）

| # | 事实 | 影响 |
|---|---|---|
| **E2-1** | 干净基线 = pristine 1.19.0（sha256 `bb731f31…`）；dev dirty 仅 provenance | baseline 合规 |
| **E2-2** | clean 臂首版 `kind` 错配 → 孤儿实例占端口 → 假就绪 | 已修（owner 校验 + 端口预检）；3/3 稳定 |
| **E2-3** | closed-loop 下 `completed_sessions ≡ completed_turns`（loop_lib 同分支自增） | **口径缺陷 D-T1**；`per_session_cap` voided；主量改 `turns` |
| **E2-4** | W2 M1 = 2032.5ms（4.19× 劣化）：流式读取未支持中断取消 | **产品缺陷**（AR1 最高优先） |
| **E2-5** | M4 两臂 `total_sessions` 2 vs 4 → `BLOCKED(seed_mismatch)` | 需等分母（AR1-3） |
| **E2-6** | `aep_scale_events` UNDECIDABLE（两臂同因） | AEP 门 undecidable；G4/G5 UNDECIDABLE |
| **E2-7** | N=50/100 NOT_RUN（解锁门未过） | 不得外推 |

## 二十七、AR1/E2b 装置事实（2026-11-11；append-only）

| # | 事实 | 影响 |
|---|---|---|
| **E2B-1** | 流式取消 = 读线程 + 队列 + 主循环查 cancel（无 chunk 间 deadline） | 正常路径不误判；中断 ≤50ms 判定 |
| **E2B-2** | 上一版 0.2s 读超时曾致 W2 `turns_failed` 158–170（回归） | 已移除；回归护栏测试（300ms 间隔慢流）在案 |
| **E2B-3** | M4 两臂 4 seeds → `total_sessions=4` | `seed_mismatch` 消除 |
| **E2B-4** | AEP 探针按 secondary manifest（`thrash_max`）判 | `aep_scale_events` 可判；G4/G5 可派生 |
| **E2B-5** | N=50/100 `BLOCKED(resource)`（avail 5280–6133 < 6144） | 环境门；不得外推 |











### 16.3 三条不可越界的宣称

1. **F701 未接线前**：不得宣称「新核替代旧核」「旧核可废弃」「新核已可用」。
2. **F34 冻结期间**：不得宣称 f34 已闭合/已达标（`<300ms` 仍为未达）。
3. **V2 未批准前**：改名只是提案，不得被下游当作已生效契约消费。

### 16.4 调度含义（进度最大化）

- F701 的关键路径（§1.2）**不与** f25/f26/f27/f30/f31/f35/f37/f38 争窗口；F701 的**测量窗口独占**只约束自身实例（offset 49/50）。
- **f28 / f29 / f39 / URSL 的核侧面**在 F701 契约冻结（`A0-EXEC` / `A0-HOT`）后**再对齐**，避免按旧核写死。
- **f24-β / f34 / V6** 三项**明确挂起**等 F701；其余 S5 面继续推进——这是「不把 S5 压成等 F701」的执行口径。

## 二十八、N 缩放装置事实（2026-11-11；append-only）

| # | 事实 | 影响 |
|---|---|---|
| **SC-1** | baseline（pristine opencode）在 N>=50 崩塌（W1 0.0167 / W2 0.133 cps；aborted 64/192/51） | 分母不可用 → 比值标 `like_for_like=false` |
| **SC-2** | A0 `n_shards=2` → 租约槽 ≈32；W2 N>=50 失败 dominant `EUREKA_SHARD_DOWN` | **固定池并发上限**；覆盖 N>=50 需 adaptive/增 shard |
| **SC-3** | 窗口随 N 变（5 / 30–60 / 20–30s）；`poll 200ms` 用于避内层 STALL | 跨 N 不连线、不作扩展性曲线 |
| **SC-4** | 内层 STALL 触发 = 30s 无 progress（`steady 60s + poll 100ms` 组合） | 高 N 用 poll 200ms + steady <=30s |

## 二十九、容量修复装置事实（2026-11-11；append-only）

| # | 事实 | 影响 |
|---|---|---|
| **CF-1** | `--n-shards auto` = `max(2,min(16,ceil(N/16)+1))`，target 16/shard | N=50→5 shards/cap 80；N=100→8/cap 128 |
| **CF-2** | shard 池容量不足时 `pool.place` 抛 `EUREKA_SHARD_DOWN`（上轮 200/案） | 容量必须 `covers_n`，否则全员失败 |
| **CF-3** | 启动窗未就绪会返回 `EUREKA_NOT_READY` 503 | 预热需等 `warmup_ready_all`；否则污染窗内统计 |
| **CF-4** | probe 客户端每调用新建连接 → 高并发 `WinError 10048` | **D-T2 器械**，不得算产品失败 |
| **CF-5** | warmup 15s 在 W2 N=50 触发 `wall_stall:no-progress 30s` | 该单元记 UNDECIDABLE，不改判据 |

## 三十、M3 机械头就地（2026-11-12；append-only）

> **人类裁决**：原 `FIXATION.md` 已按人类裁决移除；`F701_eureka-prokaryon@v2/` 已删除；F701 五份固定文档就地各加机械头；不建 `@v3`。

- 固定证据引用改由「五份固定文档顶部 `anchor-header`（F701@inplace）」承载；本文无旧 `FIXATION` / `FIXED.json` / 「待换代（Gen3）」口径引用。
- `FIXATION` 已按人类裁决移除；`@v2` 已删除；五份固定文档就地 `anchor-header`；不建 `@v3`。
- 拓扑判据、三值与判决不变（F701 仍为 `未闭合`）。

## 三十、FULL 装置事实（2026-11-11；append-only）

| # | 事实 | 影响 |
|---|---|---|
| **FL-1** | `pytest` 会收集 `_freeze/**` 同名测试 → 9 个 collection error | 模块级 `pytest.ini` 排除 `_freeze`（D-T3） |
| **FL-2** | arm 装置不经 `build_runtime()`，autoscaler/cold 默认不参与 | MDLT 必须走产品路径，arm 只作对比 |
| **FL-3** | 探针每请求新建 TCP → 高并发 `WinError 10048`（862 次） | 容量点判 `UNDECIDABLE`；器械修复在 metrics/（本批未改） |
| **FL-4** | fixed 池 N≥50 仍有 409/503 与 `no live shard` | 容量/就绪边界未闭合（P1） |
| **FL-5** | 设置页为模块自带静态页（`/ui/settings`），非 Cherry 内嵌 | renderer 挂载是独立授权项 |

## 三十一、P1/D-T2 装置事实（2026-11-12；append-only）

| # | 事实 | 影响 |
|---|---|---|
| **PF-1** | ready 若只判「进程起」→ 启动竞态；须 per-shard `/healthz` | 否则开窗即 409/503 |
| **PF-2** | `router` 对瞬时 URLError 直接 `mark_dead` 且无复活 → 永久减容 | 改为仅进程死/healthz 失败才标记 |
| **PF-3** | 容量 `ceil(N/target)` 在闭环高翻台率下不足（terminal 槽释放滞后） | **+1 headroom**（target 不变） |
| **PF-4** | shard→gateway 写通道逐请求新建 TCP → 10048/timeout → 503 | 线程本地 keep-alive + 有界重连 |
| **PF-5** | `listen(backlog)` 在构造期发生；构造后赋值无效 | 必须类属性注入（R5 SOFT-1） |
| **PF-6** | settings 测试受宿主机内存水位影响（AEP resource guard） | 夹具固定 `mem/avail` 下限（D-T4） |
