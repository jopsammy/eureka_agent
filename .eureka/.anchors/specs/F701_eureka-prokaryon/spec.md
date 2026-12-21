# F701 · eureka prokaryon
```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "s5",
  "claims": [
    {
      "id": "F701.eureka-prokaryon.doc.spec",
      "subject": {
        "kind": "document",
        "id": ".eureka/.anchors/specs/F701_eureka-prokaryon/spec.md"
      },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "Homura"
      },
      "asserted_at": "2026-11-12T08:08:53+08:00",
      "generation": 17,
      "supersedes": "F701.eureka-prokaryon.doc.spec",
      "status": "declared",
      "body_hash": "sha256:139d3684ba82984372d0d2012ebeb32e55cc51a4445ec9ea285c97a656deee15",
      "evidence": [
        {
          "kind": "report",
          "ref": ".trae/specs/F701_eureka-prokaryon/GN004_F701_R7_SUMMARY.md",
          "hash": "sha256:0bc99faee9ee9e09c72d6c43ad2b4f5f9e1faf6e71e684694d810abc0465f5be"
        },
        {
          "kind": "file",
          "ref": ".eureka/specs/F701_eureka-prokaryon/spec.md",
          "hash": "sha256:12ecbfc4aa3b9d7fb775ccbf4e26d042778fe7e78a42b02a9bf36aa74346b677"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-11-12T08:08:53+08:00"
      },
      "valid_until": {
        "dependency": "sha256:139d3684ba82984372d0d2012ebeb32e55cc51a4445ec9ea285c97a656deee15"
      },
      "provenance": "declared"
    }
  ]
}
```

> **锚位**：四锚之「定形面」（定形 = 本文件 / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = `checklist.md`）；另配 `note.md`（三段交接）。
> **定位**：承载**身份 / 不变量 / 迭代环 / 预注册与阈值派生 / 四指标 / AEP / 权威层级 / 闭合判据 / 红线**。读者 = 验证者、人类、独立审查方。
> **生命周期**：**基线（少变）**；新工作走**追加批**（append-only），不覆写已闭合结论。
> **上游指令**：`.trae/specs/F701_eureka-prokaryon/STRATEGY.md`（主策略官 v2）；`AEP_DESIGN.md`（人类裁决 2026-11-10）；`GN004_F701_R1..R7_SUMMARY.md`（R1–R7 阻断/复审修正）。
> **取代关系**：`.eureka/specs/eureka-prokaryon/` 为**被取代草案**（方向漂移），保留追溯、不删除。见 `note.md §五`。
> **证据标注**：`[实测]` / `[报告声称]` / `[推断]` / `[UNMEASURED]`。**推断不得冒充实测。**

## 〇、元信息

| 字段 | 值 |
|---|---|
| 支线编号 | **F701** |
| 任务标识 | `F701 / eureka prokaryon` |
| 分级 | **L2**（跨会话、多分支、不可逆、多装置窗口） |
| 版本 | **v4-r7**（R7 最终复审 SOFT 清理：SOFT-1..17；版本/记录统一 v4-r7 / R1–R7；M3/M4 字段收口；FC-26 承载；字面换行符清零） |
| 建立日期 | 2026-11-10 |
| 三值状态 | **未闭合**（五件 **v4-r7** 已落；R4 阻断 → v4-r4 → R5 警示放行 → R6 阻断 → v4-r6 → **R7 警示放行（无 HARD）** → v4-r7（SOFT 清理）；待人类 `[V]`（**基本批准已落**）+ Homura 固定） |
| 规划执行者 | F701 group lead（中层语义层 / 主线程） |
| 独立核对 | `ses_e3c73cabbffeLy0Nw6zgfx22FT`（opencode 源码）/ `ses_e3c73bc51ffeAKeK0uoeDR2xto`（指标口径） |
| 独立审查 | R1–R4 = 阻断（R4 = 3 新 HARD，`ses_e3c697143ffe9Tt5cS9I0i0xtJ`）→ v4-r4 → R5 = 警示放行（无 HARD，`ses_e3c193843ffetCEcOnv01CyP4F`）→ **R6 = 阻断（2 HARD，`ses_e3c0ab910ffeT2hD1TE13qckY9`）** → v4-r6 → **R7 = 警示放行（无 HARD，`ses_e3bfb5904ffeQhABzy3ThQwAT2`）** → v4-r7 |
| 人类裁决 | 见 §二十一（2026-11-10） |

## 一、Why（目的与价值）

- **目的**：以 opencode 为**蓝本 + 兼容接口**，构筑 clean-room 新核 **eureka prokaryon**；执行面默认 = **AEP 自适应执行池**；用 **A→E→F 迭代环**逐轮验证，直到 **语义/意图对齐且 M1/M2 超越、M3/M4 不劣化**，再做 **FULL 全量构筑 + 接线**。
- **价值判据（可验收，非形容词）**：
  1. **每轮都有独立可复算的 A/B 证据**——预注册在前、阈值 manifest 在基线后派生、红先证两跑、外部探针逐环机判（FC-13..FC-18）。
  2. **四指标核侧可测且可对账**——`A_main_kernel` / 100 会话吞吐与队列（AEP 扩缩下）/ 每会话内存 / 崩溃隔离恢复，全部**外部探针**测量，不采信核内自述（FC-17）。
  3. **语义/意图对齐有独立判据**——行为语义等价 + 有意偏离全登记 + 自述与独立证据一致（FC-20）。
  4. **AEP 不变量可机判**——一 session 一 active executor / 缩容不丢 / 无 split-brain / OOM 护栏 / 迁移幂等（FC-26）。
  5. **权威层级先定、账单在案、红线不破**（FC-05/FC-06/FC-25）。

## 二、范围与非目标

### 2.1 In

| # | 范围内 |
|---|---|
| 1 | **双原核四平面**：执行面（**AEP**）/ 真相热面 / 真相冷面 / 读模型（§七） |
| 2 | **AEP 自适应执行池**：控制器、放置（session-affine）、扩缩、迁移、设置页需求（§7.2） |
| 3 | **opencode 兼容接口**与**改名映射**（§八） |
| 4 | **迭代架构**：A0 → E0 → F0 → A1 → …（§三） |
| 5 | **预注册 + 阈值 manifest**与四指标（§四 / §五） |
| 6 | **GN**（语义/意图对齐 + M1/M2 超越）与 **FULL** 全量构筑 + 接线 |
| 7 | 落点 `modules/模块i_EurekaProkaryon/`（`i` = 虚数 i / 独立族；人类裁决见 §二十一） |

### 2.2 Out

| # | 范围外 | 去处 |
|---|---|---|
| 1 | **F34 支线本体**（其 hang 判据、终止事实、收口、冻结包、信号等价复验） | F34 自有锚点；本支线只读消费其证据面作夹具 |
| 2 | **F34 增强**及其下游集成 | `.trae/specs/f34-subagent-hang-guard/ledger/F34_ENHANCEMENT_BACKLOG.md`（**唯一策略落点**，本文件只挂指针、不复制正文） |
| 3 | 渲染层多车道 / 提交帧预算 / 跨会话合拍 / Canvas / GPU / >1000 会话 | 上述 backlog 的归属支线；**不写入 F701** |
| 4 | 治理层（Madoka 三族 / Eukaryon 运行时逻辑）实现 | 治理层代码承载（`AGENTS.md §4.6`） |

> **口径纪律（S-2）**：本支线自有指标名 `A_main_kernel` 不受词表限制；对旧指标名的审计正则 = **`\bA_main\b(?!_kernel)`**（`A_main_kernel` 豁免）。词表纪律只约束命名审计脚本，不约束本 spec 对自有指标的使用。
> **夹具纪律**：实验夹具 = **冻结只读的既有消费面**（来源见本 §2.2 第 2 行）；不得修改夹具，只能适配。

## 三、迭代环（F701 主线）

### 3.1 环本体

```
A0 最小架构（含 AEP 骨架） → E0 预注册实验 → F0 反馈 → A1 修架构 → E1 → F1 …
                                        ↓（每轮独立闭合；不等 FULL）
                          GN 语义/意图对齐 + M1/M2 超越 opencode
                                        ↓
                                FULL 全量构筑 + 接线
```

| 轮件 | 定义 | 独立闭合判据 | 硬约束 |
|---|---|---|---|
| **A_n（架构轮）** | 可运行的最小架构增量：四平面受影响面 + AEP 控制器/迁移增量 + 契约增量 + 回滚点 + 可实验性声明 | FC-07/FC-08/FC-09/FC-10/FC-11/FC-12/FC-26 | 必须能被**外部探针**观测 |
| **E_n（实验轮）** | **预注册后**执行：基线臂（opencode 冻结指纹）× 处理臂（A_n，`adaptive` 主臂 + `fixed` 对照臂） | FC-13..FC-18 / FC-24 / FC-27 | 预注册先于跑；基线独立；阈值 manifest 时序门；红先证两跑；器械自检 |
| **E_n 判定（VERDICT）** | **独立裁判**按 `threshold_manifest` **机械计算**，产 `run_<n>/verdict.json`（达标/未达标/不可判定 + 红绿并排；`manifest_backlink` 仅作回链（provenance），`inputs_judged` 只 M1–M4）。**范围只 M1–M4**（N3-1） | **FC-28** | owner **独立于 A（架构/执行）、ANALYSIS、G-M 组长**；不得自判 |
| **E_n 轮内 go** | **`verdict met`（M1–M4）∧ 语义门（轮内 `E{n}-SEM`；最终由 `GN-SEM` 复核）∧ AEP 门（FC-26）** 三者均过 → **F 才启动** | FC-28 / FC-16 / FC-26 | 任一不过 → 不启动 F；走「修复重跑」路径（§3.4） |
| **F_n（反馈轮）** | **在 `G-ROUND-GO` 通过后**：差距归因 → 可证伪根因 → **架构修订指令 AR_n** → E_{n+1} 预注册输入 | FC-19 | 必须产出架构修订；**owner 独立于 A 实现者**；不得改判 verdict |

### 3.2 验收口径（人类裁决 H-4：M2 全程必须超越；H-6：M1/M4 共同端点）

| 指标 | 每轮 E 的判据 | 说明 |
|---|---|---|
| **M1 `A_main_kernel`** | **必须超越**基线 | 共同端点 = `interrupt → 外部可观测静止`（§5.1）；处理臂**附加** durable 终态一次 + 无 post-terminal 事件 |
| **M2 吞吐/队列（AEP 扩缩下）** | **必须超越**基线 | 删除一切「不劣化即可」口径 |
| **M3 每会话内存** | **不劣化** | 需过噪声/漂移判定 |
| **M4 崩溃隔离/恢复** | **不劣化** | 共同注入基线 = kill **唯一** opencode executor；处理 = kill N 分片之一；比较受影响 session 比例 / fail-closed / 恢复（§5.1） |

> **「实验闭合」≠「指标达标」≠「可进 F」**：E_n 的**闭合** = 程序完整（预注册 → 基线 → manifest → 处理 → 语义 → 分析 → 红先证/自检齐）；**`VERDICT` 只判 M1–M4**；**轮内 go** = `verdict met ∧ 语义门 ∧ AEP 门`。**任一不过 → 不启动 F**（走 §3.4 修复重跑）；**不得**判绿、不得宣称通过、不得用「不劣化」替代 M1/M2，**不得**由 ANALYSIS 或 A 自判。

### 3.3 终止条件

> **GN 通过 = 语义/意图对齐（FC-20）且 M1/M2 超越、M3/M4 不劣化（FC-21）且独立审查 + 人类 `[V]`（FC-22）**。

- GN 未通过 → 回 A_{n+1}；**不得局部补丁掩盖**；**不得直接进 FULL**。

### 3.4 无进展与止损

| 条件 | 动作 |
|---|---|
| 连续 **2 轮** M1 与 M2 均未超越，且语义对齐无新增通过项 | **停止迭代 → L3 请示**（选择题：换根因假设 / 收窄 / 暂停） |
| **`G-ROUND-GO` 不过**（verdict 未达标 / 语义门 / AEP 门） | **不启动 F**；走**修复重跑**：同轮 `A{n}-REWORK`（A owner）→ 新 `exp_id` 重跑 `E{n}`；连续 2 次仍不过 → 停迭代 + L3 |
| **`G-ROUND-GO` 通过**（verdict met ∧ 语义门 ∧ AEP 门） | **启动 F_n**：差距/演进归因 → AR_n → E_{n+1} |
| `BLOCKED` / `UNDECIDABLE` / `STALL` / `TIMEOUT` | 该轮不得判绿；按 §十八 回退；连续 2 次同因 → 升级 |
| AEP 控制器出现 thrash / split-brain / OOM | 该轮 `FAIL`；回退到 `fixed` 池（§7.2 回退）并登记 |
| 红线违反（§10.2） | **立即停手**，保留 partial 证据，上报人类 |

### 3.5 轮次预算

- 默认**不预设轮数上限**；由 §3.4 与人类裁决收敛。
- 每轮资源/时间墙见 `topology.md §六` 与 §4.1 第 9 项。

## 四、实验预注册与阈值派生（**两件分离**，HARD-1）

> **为什么分离**：E0 无前轮基线；若要求预注册时填阈值，只能回填 → 必然违反「先注册后跑」。故：
> **prereg = 程序**（阈值只写 `[UNMEASURED]` + 派生计划）；**threshold_manifest = 基线后派生**（独立时序门）。

### 4.1 预注册 `prereg`（procedure；阈值留 `[UNMEASURED]`）

落点：`test_reports/f701_eureka_prokaryon/prereg/E<n>_prereg.json` + `.md`。
判据：FC-13。任一字段缺失/为空 → `BLOCKED(prereg_incomplete)`。

| # | 字段 | 要求 |
|---|---|---|
| 1 | `exp_id` / `round` | `E<n>` + 轮次 |
| 2 | `hypothesis` | **可证伪**单句：哪项改动 → 哪个指标/语义面 → 何种方向 |
| 3 | `baseline` | opencode 原型 **commit/tree 指纹** + 运行参数 |
| 4 | `treatment` | A_n 构建指纹 + 两个变体：`adaptive`（主臂）/ `fixed`（对照臂） |
| 5 | `load` | 同负载定义：**`N_sweep`（`array[int]`，预注册声明；默认 `[1,10,50,100]`）** + **`N_declared = max(N_sweep)`**（用于 M2/容量口径）；M3 用**全扫描**、M2 用**最大值**；事件速率、注入脚本、时长、样本量、**M1 静止窗口 `prereg.load.W_ms`（ms，两臂同值；默认 200）** |
| 6 | `metrics` | 四指标 + AEP 子指标 + 语义探针清单；**M4 两臂注入对象写死**（`baseline_object ∈ {"unique_opencode_executor"}`；`treatment_object ∈ {"one_of_n_aep_shards"}`） |
| 7 | `thresholds` | **固定值 `"UNMEASURED"`** + `threshold_source_plan`（说明基线/对照臂后如何派生） |
| 8 | `samples` | 每指标 `n_min`（须满足 `n_min ≥ n_min_design`，`n_min_design` 由 A0-METER 给出）+ 统计口径（p50/p95、噪声底、漂移） |
| 9 | `time_wall` | `case ≤120s / whole ≤300s / step ≤30s / stall ≤30s`；超 5min 须该轮授权引用 |
| 10 | `evidence` | 证据根目录（九件证据契约） |
| 11 | `red_first` | 每条新判据的 RED（期望 `AssertionError`）+ GREEN |
| 12 | `go_no_go` | 判定式（可机判；引用 `threshold_manifest`，不引用预设常量） |
| 13 | `stop_conditions` | 早停条件（stall / 资源 / 红线 / 无进展 / AEP 异常） |
| 14 | `independence` | 基线臂与处理臂不同构建、同探针、同装置状态；AEP 两变体同夹具。**并须声明（N3-2）**：`implementers`（A 实现者集合）、`analysis_owner`、`gm_lead`、`verdict_owner`，且 `verdict_owner ∉ {implementers, analysis_owner, gm_lead}` |
| 15 | `non_goals` | 本实验**不**证明什么（防越界宣称） |

### 4.2 阈值 manifest（基线后派生；独立时序门）

落点：`test_reports/f701_eureka_prokaryon/run_<n>/threshold_manifest.json`。

```text
assert manifest.scope in {"primary","secondary_aep"}
assert manifest.metric in {"A_main_kernel","throughput_queue","memory_per_session","crash_recovery",
                           "aep_scale_events","aep_migration","aep_oom","aep_split_brain"}
# primary：基线 = opencode 原型；指纹 = baseline
if manifest.scope == "primary":
    assert manifest.derived_from == "run_<n>/baseline/metrics.json#/metrics/{metric}"
    assert manifest.source_fingerprint == prereg.baseline.commit_or_tree_fingerprint
    assert baseline.end_time < manifest.mtime < treatment_fixed.start_time < treatment_adaptive.start_time
# secondary_aep：对照 = fixed 臂（AEP 轴）；指纹 = treatment_fixed（N3-3）
if manifest.scope == "secondary_aep":
    assert manifest.derived_from == "run_<n>/treatment_fixed/metrics.json#/metrics/{metric}"
    assert manifest.source_fingerprint == treatment_fixed.build_fingerprint
    assert treatment_fixed.end_time < manifest.mtime < treatment_adaptive.start_time
assert manifest.samples_n >= manifest.samples_n_min >= manifest.samples_n_min_design
assert manifest.window_ms > 0 and manifest.noise_floor_sigma >= 0
# 标量指标需 relative_threshold（仅 A_main_kernel / throughput_queue / aep_scale_events / aep_migration）
# 布尔不变量用 boolean_invariants（N3-6）；M3/M4 用各自字段，relative_threshold = None（SOFT-2）
if manifest.metric in {"aep_oom","aep_split_brain"}:
    assert manifest.boolean_invariants[manifest.metric] is True
    assert manifest.relative_threshold is None
elif manifest.metric in {"A_main_kernel","throughput_queue","aep_scale_events","aep_migration"}:
    assert manifest.relative_threshold is not None
else:  # memory_per_session / crash_recovery
    assert manifest.relative_threshold is None
# 判定式字段绑定（SOFT-2；§5.5 使用）
if manifest.metric == "A_main_kernel":
    assert manifest.m1_ratio == manifest.relative_threshold
elif manifest.metric == "throughput_queue":
    assert manifest.m2_ratio == manifest.relative_threshold
    assert manifest.queue_bound > 0
    # 队列面不可观测 → M2 = undecidable（或 BLOCKED）；verdict 不得 met（SOFT-2）
    assert queue_observable or verdict.result != "met"
elif manifest.metric == "memory_per_session":
    assert set(manifest.mem_threshold.keys()) == set(prereg.load.N_sweep)
    assert all(isinstance(manifest.mem_threshold[N], (int, float)) for N in prereg.load.N_sweep)
elif manifest.metric == "crash_recovery":
    assert manifest.m4_components == {"affected_ratio","fail_closed","recovery_bounded"}
```

**测量顺序（写死）**：`BASE → MANIFEST(primary) → TREAT(fixed) → MANIFEST(secondary_aep) → TREAT(adaptive) → SEM`。
**时序门（可机判）**：

```text
primary:        baseline.end < manifest_primary.mtime < fixed.start < adaptive.start
secondary_aep:  fixed.end   < manifest_aep.mtime     < adaptive.start
```

- 违反任一侧 → `BLOCKED(manifest_timing)`；**不得开跑对应处理臂**。
- `derived_from` **只在此处校验**（预注册不校验）。
- **禁止**预设百分比 / p 值 / 倍数冒充 manifest。
- **`secondary_aep` 不 gate GN**（GN 只判 M1–M4）；它用于 AEP 轴证据（FC-27）。

### 4.3 E0 角色（写死）

> **E0 = 建立基线 + 派生 manifest + 同轮判定**（选「预注册判定 procedure」口径；与 H-4「M2 全程必须超越」一致）。

```
E0: PREREG(procedure) → BASE(opencode) → MANIFEST(primary) → TREAT(fixed)
    → MANIFEST(secondary_aep) → TREAT(adaptive) → SEM → ANALYSIS → VERDICT → G-ROUND-GO → F0
```

- E0 **会判定**（`VERDICT` 用本轮 manifest 机械计算，只 M1–M4）。**`G-ROUND-GO` 不过**（verdict 未达标 / 语义门 / AEP 门）→ **不启动 F0**；走 `A0-REWORK` + 新 `exp_id` 重跑；连续 2 次 → L3。**不得**以「首轮豁免」判绿。
- 该轮实验仍可**闭合**（程序完整、证据齐），与「指标达标」分开记录。

### 4.4 不可后验调整

- 阈值可在**下一轮**预注册中依新基线重定；**当轮**不得改。
- 若发现预注册缺陷：**停该轮** → 登记 → 重新预注册（新 `exp_id`），不得原地补。

## 五、四指标（F701 自有定义）与诚实边界

> **关键事实（独立核对）**：既有实测报告集**没有**核侧四指标定义，也**没有任何核侧已实测基线**。四指标必须**本支线新定义 + 新测量**。
> **测量原则**：**外部探针**（API/SSE/DB/进程指标），**不采信核内自述**；基线臂与处理臂**同一探针**。

### 5.1 指标定义

| # | 指标 | 定义（核侧，可机判） | 测量面（外部） |
|---|---|---|---|
| **M1** | `A_main_kernel`（**两臂共同端点**） | **共同端点** = `interrupt → 外部可观测静止`：设 interrupt 请求时刻 `t0`，取最早 `t` 使 ①`[t, t+prereg.load.W_ms]` 内**无新增 durable 事件**（外部读数不变）**且** ②外部状态帧在 `t` 报 `idle` / 非 busy；`M1 = t − t0`；p50/p95。`prereg.load.W_ms` 由预注册声明（默认 200ms，两臂同值）。<br>**处理臂附加断言（不替代共同端点）**：durable 终态事实**恰好一次** + 终态后**无** post-terminal 执行事件。 | API 请求 + 外部状态帧（SSE/status）+ DB `event` 计数（两臂同一探针） |
| **M2** | 100 会话吞吐 / 队列深度（**AEP 扩缩下**；口径 = `N_declared = max(N_sweep)`；**两面必须都可观测**） | 稳态事件吞吐（events/s）+ 队列深度峰值/稳态 + **有界性** + 背压可见；**AEP 子项**：扩缩次数、迁移正确性、p95 尖峰有界。**吞吐面与队列面任一不可观测 → M2 = `当前不可判定` → `G-ROUND-GO` 不过** | 注入器计数 + `/healthz` 计数 + DB 行增长 + 外部可观测 pending + 进程数/迁移日志 |
| **M3** | 每会话内存（AEP 下；**全扫描 `N_sweep`**） | `(Σ 进程树 RSS/Private @ N − @ N=0) / N`，对 **`N_sweep` 每个 N** 计算；**口径 = 进程树合计**（不按单进程） | OS 进程指标（按本实例进程树 PID 集合） |
| **M4** | 崩溃隔离 / 恢复（**两臂共同注入对象**） | **基线臂** = kill **唯一** opencode executor 进程；**处理臂** = kill **N 个 AEP executor 分片之一**。两臂比较：①**受影响 session 比例** ②**fail-closed**（显式失败关闭，无静默假就绪）③**恢复**（有界重放置/重建、状态可由真相面重建、无越界丢失）。 | 外部 kill（按本实例 PID 树）+ 消费者行为 + 重建对账（两臂同一探针） |

> **HARD-1 消解**：基线臂**不再**要求「durable 终态事实」——共同端点只依赖**外部可观测静止**，故基线 M1 可测；处理臂的 durable 终态是**附加正确性断言**。因此「基线不可测 → 不得宣称超越」与「M1 必须超越」**不再互斥**。
> **M2 双面纪律（R5/P 裁决）**：M2 = **吞吐面 ∧ 队列面**；**任一面不可观测 → M2 整体 `当前不可判定` → `G-ROUND-GO` 不过**。**删除**「仅凭吞吐单面判 M2」的余地。
> **M4 消解**：基线臂的注入对象 = 其**唯一** executor 进程（必然存在），处理臂 = 一个 AEP 分片；两臂都可比。
> **同一探针**：两臂使用同一外部探针脚本与同一 `prereg.load.W_ms`；探针差异即实验无效（FC-25 审计）。
> **AEP 轴（FC-27）**：`fixed`（对照，先跑）→ `adaptive`（主臂，后跑）；轴阈值由 `secondary_aep` manifest 派生，**不 gate GN 指标**；**GN 指标裁决只用 M1–M4；语义另由 `GN-SEM` 独立门**（N3-5）。

### 5.2 `[UNMEASURED]` 诚实边界（当前状态）

| 项 | 状态 | 说明 |
|---|---|---|
| M1/M2/M3/M4 基线 | **全 `[UNMEASURED]`** | 无任何核侧实测基线 |
| N=1 端到端 363.4 / 757.1 ms | `[实测]`，**端到端 UI 口径** | 含 click 前置 + 主进程段 + 渲染段；**不得作核侧基线** |
| 主进程段 `119.0` ms | `[实测]`，**主进程段**（非渲染层、非核内） | 本支线**不采用**该值作任何基线 |
| 渲染层 `170.4` / `48.4` / `231.4` ms | `[实测]`，**渲染层** | **口径写回（S-25）**：`170.4 = store→commit`；`48.4 = commit→DOM`；`231.4 = 渲染总段`（p50）。**不属本支线指标**；不得混入核侧实验 |
| `0.1273MB/session` | `[实测]` 的**全局平均上限**（Private ÷ 全部会话） | **不是**热会话边际，**不得**当 M3 基线 |
| `0.9GB/subagent` | `[实测]` 的**进程脚印**（进程级 WS/Private），非热会话边际 | **不得**当每会话内存；100 会话须实测 |
| 多会话共享 executor 7–246MB | **`[推断]`**（DB 冷载荷 ×3–8 膨胀） | 不得作实测 |
| process-per-agent 128.1–254.8GB | **`[推断]`**（进程 Private ×100） | 不得作实测；不作为红线依据 |
| **8GB 承载 100 concurrent** | **`[UNMEASURED]`** | **禁止宣称**；须由 M3 + AEP 实测 |
| AEP 扩缩/迁移开销 | **`[UNMEASURED]`** | 须由 M2 子项实测 |

### 5.3 「超越」的操作定义

- **方向性指标（必须超越）**：M1、M2。
- **非劣化指标**：M3、M4。
- 「超越」= 同负载同探针下，处理臂相对基线臂的差异过 **manifest** 的显著性判定式（阈值由基线实测派生）。
- **禁止**：预设百分比 / p 值 / 倍数；把 `[推断]` 当实测；`BLOCKED` 当绿；用「不劣化」替代 M1/M2 的「超越」。
- 基线臂某**子项**不可测 → 该子项**不进**「超越」判定（记 `当前不可判定`），但**不得**由单臂数据宣称整体超越。**M1/M4 已由共同端点保证两臂可测**，故该条不构成 GN 的合法阻断。

### 5.4 AEP 观测子项（并入 M2/M3/M4）

| 子项 | 定义 | 判据 |
|---|---|---|
| `scale_events` | 一轮实验中扩/缩次数与触发原因 | 记录完整；**无 thrash**（冷却窗内反向扩缩 ≤ 阈值，阈值由 manifest 定） |
| `migration_correctness` | 迁移 session 的因果/`seq` 连续性 | 迁移前后事件顺序不破；`seq` 无空洞 |
| `oom_guard` | 触及 max / 水位时的行为 | 不超 max；触水位前扩容；**不 OOM** |
| `split_brain` | 同 session 是否出现两个 active executor | **必须为 0**（fencing 冲突显式失败） |
| `live_sessions_on_shrink` | 缩容时活跃 session 的存活 | **必须 100% 存活**（drain + handoff） |

### 5.5 复合指标判定式（S5-4）

> `VERDICT` 机械计算时必须用以下**显式判定式**，不得用「看着更好」替代。

| 指标 | 判定式 | 不可判定条件 |
|---|---|---|
| **M1** | `M1_pass = (p50_treat / p50_base ≤ manifest.m1_ratio) ∧ additional_ok`；`additional_ok = (terminal_count == 1) ∧ (post_terminal_events == 0)`（仅处理臂） | 共同端点不可观测 |
| **M2** | `M2_pass = observable(throughput) ∧ observable(queue) ∧ (throughput_treat / throughput_base ≥ manifest.m2_ratio) ∧ queue_bounded`；`queue_bounded = (max_depth_treat ≤ manifest.queue_bound)` | **吞吐面或队列面任一不可观测 → `undecidable`（或 `BLOCKED`）→ go 不过；不得以吞吐单面判过** |
| **M3** | `M3_pass = ∀N∈N_sweep: mem_treat[N] ≤ manifest.mem_threshold[N]`；标量 = `max_N(mem_treat[N] / mem_base[N])`；**多 N 归约 = 全部通过**（不得只取最好 N） | 任一 N 不可测 → `undecidable` |
| **M4** | `M4_pass = (affected_ratio_treat ≤ affected_ratio_base) ∧ fail_closed ∧ recovery_bounded`；三分量**必须同时**成立 | 任一分量不可观测 → `undecidable` |

## 六、不变量（基线，少变）

| # | 不变量 | 理由 | 锚 |
|---|---|---|---|
| **I-1 治理即锚定** | 治理层不得产出连续轨迹式权威；对外状态锚定到离散、可恢复、可验证、可问责点 | 无锚点轨迹 = 黑箱 | `03_definition.tex:91,100` |
| **I-2 状态-权力不可互代** | 状态治理与权力治理同时存在、各自独立 | 修复位置错配即无效 | `06_eukaryon.tex:39-42` |
| **I-3 权限三闸合取** | 可见性 / 审批 / 隔离三层不得互替 | 「看不到」≠「不会执行」 | `03_definition.tex:96`；`06_eukaryon.tex:141-149` |
| **I-4 独立证据取代自述** | 「已闭合」不得由执行者自述承担；三值不得降级二值 | 自审不算审查 | `06_eukaryon.tex:129`；SC-3/EC-3 |
| **I-5 写入权与读模型分离** | 执行面只发事实；状态写入经提交-验证-接受；读模型派生、只读、可重建、非权威 | 状态写入权 = 最高权力 | `06_eukaryon.tex:44,77`；`07_eukaryon_extensions.tex:46-48` |
| **J1 双原核四平面（工程推论）** | 执行面 / 真相热面 / 真相冷面 / 读模型；冷面异步、可并行、可重放、不阻塞 | 四平面是**工程推论**，非论文四层 | `03_definition.tex:62-83`；`06:77` |
| **J2 append-only 不可硬删** | 真相热面 append-only 单写；禁止硬删/覆写已发生事实 | `remove()` 现状可硬删且被调用 ⇒ **必须新建保证** | `opencode/packages/core/src/event.ts:514-523` |
| **J3 至少一次 + 幂等 + 因果** | 事件契约至少含 `seq / event_id / causation_id / correlation_id / fencing_token / schema_version / durable`；至少一次 + 幂等 + 可重放 + 背压 + outbox | 现状缺 causation/correlation/ack/outbox | `opencode/packages/schema/src/event.ts:29-40` |
| **J4 单一权威层级** | 动工前排定权威顺序（§九） | 否则两本账变四本账 | §九 |
| **J5 同负载同消费面 A/B** | 基线臂 vs 处理臂：同消费面、同负载、红先绿、独立基线、可复算 | 推断不得冒充实测 | §五 |
| **J6 渲染层不入核实验** | 核实验只证核侧四指标 | 口径一混即不可比 | §5.2 |
| **J7 不承诺跨层目标由核单独达成** | 本支线只对核侧四指标负责 | 越界承诺 = 假闭合 | §2.2 |
| **J8 夹具只读** | 既有消费面为只读契约；新核适配它 | 冻结期不可逆 | §2.2 |
| **J9 产品面零 opencode 名词** | 保留兼容接口，产品面不出现 opencode 名词 | 改名可机判 | §八 |
| **J10 实验装置纪律** | 唯一入口 F40 适配器；代码级时间墙；六值状态 | `AGENTS.md §4.13 v46 / §4.16` | §4.1-9 / §4.2 |
| **J11 禁 process-per-agent 作为默认执行面；有界隔离层例外走 V4 + 资源-收益证明；多会话共享 executor（`[推断]`）** | process-per-agent 的 128–255GB 为推断；故默认 = **AEP（多会话共享 executor）**；**session 身份不绑定进程** | **`[推断, INFERRED-STRONG]`**；非红线依据 | §7.2 |
| **J12 AEP 执行面不变量** | ①一 session 一 active executor ②缩容不丢 session ③**无 split-brain** ④OOM 护栏 ⑤迁移幂等 | 执行面可扩缩但**真相单写不变**；**进程 ≠ agent 身份** | `AEP_DESIGN.md §6`；§7.2 |

### 6.1 [V] 价值判断节点（双重闸门：独立审查 + 人类裁决）

| # | [V] 节点 | 触发时机 | 说明 |
|---|---|---|---|
| **V1** | 权威层级（维度分权威） | **人类裁决留痕（2026-11-10）**；A0 落账 | §九 / §二十一 |
| **V2** | 契约变更 / 改名影响外部 API | 契约冻结前 / 任何 `public/` 或外部签名变更 | s0601 + 人类批准 |
| **V3** | **两次人类证据审（G-V3-a / G-V3-b）** | a = 最小架构 + E0 + `G-ROUND-GO` 通过 + **F0（AR0）后**；b = 全量构筑 + 全部接线 + MDLT 黄金基线后 | **只保留两处**：见 §6.2。**删除** per-round manifest 人类确认；轮内判定由 `E{n}-VERDICT` 机械判 M1–M4 |
| **V4** | 架构方向重大分叉（含 AEP 参数 / 隔离层启用） | 迭代中出现「局部补丁 vs 架构重做」；启用 process-per-agent 隔离层 | 不得自行推进 |
| **V5** | GN 结论（是否进 FULL） | GN 三段全过 / 未过时是否继续 | 不可逆推进口 |
| **V6** | 交付前最终批准 | FULL 完成 | 不可逆交付 |

### 6.2 V3 两门：人类证据审（G-V3-a / G-V3-b）

> **裁决（2026-11-10）**：**V3 只保留两个人类证据审**；**删除**「每轮 manifest 人类确认」。轮内 M1–M4 判定由 `E{n}-VERDICT`（独立 owner）机械完成；人类确认**只在** G-V3-a / G-V3-b。

| 门 | 触发点 | 人类看到的**充分证据** | 人类动作 |
|---|---|---|---|
| **G-V3-a（最小验证证据审）** | 完成**最小架构** + **第一轮最小验证实验**（A0 + E0 + VERDICT）**→ `G-ROUND-GO` 通过 → F0（AR0 产出）后** | **HTML 报告 + Python 绘制图表**：①四指标 A/B（M1–M4 与基线）②红先证（RED/GREEN）③架构图（四平面 + AEP）④差距（vs opencode）⑤下一步（AR0） | 审阅后**批准继续全面工程**；不批 → 回 A 修正 |
| **G-V3-b（完工证据审）** | **全量构筑 + 全部接线 + MDLT 跑通一次可用黄金基线**后 | **HTML 报告 + Python 绘制图表**：①全核（四平面）②接线（核→桥→IPC→读模型）③兼容/改名 ④四指标 ⑤MDLT 黄金基线 ⑥回归 ⑦永久账单 ⑧残余风险 | 审阅；不通过 → 回对应面修正 |

**硬要求**：

- 每次证据审**必须同时**提交 **HTML 报告**与**由 Python 生成的图表**（不得只给文字/表格；图表须可复算）。
- 证据落点：`test_reports/f701_eureka_prokaryon/human_review/G-V3-a/**`、`.../G-V3-b/**`。
- **与 `E{n}-VERDICT` 的分工**：VERDICT = 逐轮机械判 M1–M4（无人类）；V3 = 两次人类价值/充分性审（不看单轮阈值）。
- **禁止**把「每轮 manifest 人类确认」重新引入（FC-25 审计项）。

## 七、双原核四平面与 AEP

### 7.1 四平面

| 面 | 职责 | 不做什么 | 实验相关 |
|---|---|---|---|
| **执行面（AEP）** | session-affine；调模型→用工具→结果回注；**只发事实**；租约内执行（lease/fencing）；**进程 = 执行分片，非 agent 身份** | 不写裁决、不写终态、不做闭合 | M1 interrupt；M2 扩缩；M4 分片被杀 |
| **真相热面** | append-only 单写；per-session `seq`；`event_id` 去重；fencing；ack；outbox | 不重对账/闭合/审计；**不得硬删** | M1 终态 durable；M2 写入吞吐 |
| **真相冷面** | 异步消费：对账/闭合/锚点/审计；可并行可重放 | 不阻塞执行路径 | 早期轮可 `N/A`（须声明理由，F0 复核） |
| **读模型** | message/tree/archive/search/blackbox/renderer；只读可重建 | 不作为权威 | M1 外部可观测面之一 |

**现状差距（独立核对后的代码事实）**：

- 有：append-only **插入** `opencode/packages/core/src/event.ts:336-348`；per-aggregate `seq` `:294-302`；`event_id` **主键** `opencode/packages/core/src/event/sql.ts:13`；`(aggregate_id, seq)` **唯一索引** `:22`；重放 `event.ts:441-512`；事件↔投影同事务 `:239-352`。
- 缺/弱：causation/correlation/ack/outbox（`opencode/packages/schema/src/event.ts:29-40`）；fencing 默认**静默跳过**（`event.ts:291-293`）、`claim()` **无条件覆盖**（`:525-532`）；`remove()` **硬删两表**且公开（`:146/514-523/631`，调用点 `opencode/packages/opencode/src/session/session.ts:630`）；SQLite **单许可串行**（`opencode/packages/core/src/database/sqlite.node.ts:115-124`）。
- **双执行路径并接**：V1 = `opencode/packages/opencode/src/session/prompt.ts:1352` / `opencode/packages/opencode/src/session/processor.ts:650`（入口 `opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts:412-413`）；V2 = `opencode/packages/core/src/session.ts:360-382` → `opencode/packages/core/src/session/execution/local.ts:16-20` → `opencode/packages/core/src/session/run-coordinator.ts:67-79`（入口 `opencode/packages/server/src/handlers/session.ts:143-144`）⇒ **A0 必须先收敛为单一执行契约**。
- **interrupt 语义**：`opencode/packages/opencode/src/session/run-state.ts:163-171` 的 `interrupted()` 只返回描述对象；取消置内存 `idle`（`opencode/packages/opencode/src/effect/runner.ts:171-202`），**不写 durable 终态**；终止端点返回**受理回执**（`opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts:336-346`；路由说明 `opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts:295-309`）⇒ **M1 必须新建 durable 终态事实**。

### 7.2 AEP（Adaptive Executor Pool，执行面默认）

> 来源 `AEP_DESIGN.md`；人类裁决 H-3。

| 概念 | 定义 |
|---|---|
| **process** | **执行分片（executor shard）**，不是 agent 身份；一个进程承载很多 session |
| **session / agent** | **逻辑身份在真相面**（日志/读模型），**不绑定进程** |
| **AEP** | N 个执行进程，session-affine 放置，按资源/会话/事件自适应扩缩 |

**关系**：多对多 + affinity。一个 session 同一时刻**只有一个 active executor**（lease + fencing）；一个进程承载多个 session；进程可扩/缩；session 可迁移（drain + lease handoff）；**真相单一写者不变**；读模型不受影响；进程扩缩**不改变** session/agent 逻辑身份与因果顺序。

**控制器**：

- **输入**：avail / 总 RSS / 每进程 RSS、session 总数与活跃数、agent 数、事件率、队列深度、CPU、p95。
- **输出**：N（进程数）、每进程 session 上限、预热/排空/迁移。
- **模式**：`adaptive`（自动）/ `manual`（用户设 min/max/target）/ `fixed`（钉死）。
- **防抖**：deadband + 滞回 + cooldown + 预测性扩容 + 空闲缩容。
- **护栏**：max/min、每进程 session cap、OOM 水位、资源门（`AGENTS.md §4.15/§4.16`）、失败回退。

**设置页需求**：

- 标签：**`Adaptive` / `Manual`**。
- 字段：min/max processes、target sessions/process、内存水位、扩缩冷却。
- 只读展示：当前 N、sessions/process、每进程 RSS、最近扩缩事件、迁移次数。
- **阶段**：A0 只做**配置级**（env/JSON）；UI 在 **FULL-WIRE** 落（避免早期轮被 UI 阻塞）。

**隔离层（process-per-agent 特例）**：

- 高风险/不可信 agent 可 **pin 到专用进程**；**有界**、**V4 门**、须**资源-收益证明**；**默认不启用**。
- **不是红线、不是默认**；是 AEP 的一个**受限模式**。

**AEP 不变量（硬，J12；**唯一五条**，与 FC-26 / `checklist §十` 逐条一致）**：①**一 session 一 active executor**；②**缩容不丢 session**；③**无 split-brain**（同一 session 不同时存在两个 active executor；fencing 冲突**显式失败**）；④**OOM 护栏**（不 OOM、不超 max、不低于 min）；⑤**迁移幂等**（事件顺序/因果不破）。

> ⑥ **真相单写**不属 AEP 专属：由 **FC-10 + J2 + I-5** 覆盖；AEP 只要求「执行面可扩缩而真相单写不变」。
> **与 `AEP_DESIGN.md §6` 的映射（S-15）**：设计文档 §6 第 3 项写的是「真相单写」（**不在**本五条内）；本 spec 五条 + 人类裁决为准，二者冲突以本 spec 为准。
> **`fixed` 模式入口（S-28）**：`Manual` 且 `min = max = target`（UI/配置），或 env/JSON 显式 `mode=fixed`；三处等价且可机判。

## 八、opencode 兼容与改名

| 项 | 要求 | 判据 |
|---|---|---|
| **兼容面** | session/message/part schema；tool API / permission；Context Epoch；admit/promote；外部 API 签名 | FC-09（样例载荷双通过 + 非法载荷双拒绝 + 签名匹配） |
| **改名面** | 产品面**零 opencode 名词**；映射表全覆盖 | FC-09（机判扫描 0 命中） |
| **不可逆边界** | 已固化生成客户端；改名影响外部 API → **V2**（s0601 + 人类） | 变更单 |
| **状态** | 兼容接口是**契约**不是实现细节 | 回归套件 |

## 九、权威层级（V1 定稿：维度分权威）

| 维度 | 权威 | 载体 | 反例（判 FAIL） |
|---|---|---|---|
| **技术事实（session/message/part）** | **V2 事实源**（durable event 日志 + 派生投影） | 核真相热面；`session/message/part` 为其投影 | 以 legacy V1 覆盖技术事实；以读模型当事实源 |
| **治理决策 / 闭合 / 锚点** | **Eukaryon**（`.anchors` + 模块1 + 模块3） | `.eureka/.anchors/*.json`；`events.jsonl`；`submission_events.jsonl` | 执行面写终态/闭合；用核事件替代治理账 |
| **legacy `SessionV1`** | **只读兼容，不再裁决** | 兼容层 | 以 legacy 作新裁决/新写入权威 |
| **读模型** | **派生投影，非权威** | 读模型全部产物 | 任何以读模型作真相的路径 |

> **AEP 与该表的关系**：进程扩缩/迁移**不改变**权威——技术事实仍在真相面；执行面只是「谁在跑」，不是「什么是真的」。
> **四本账差异必须逐条归因**（差异计数 = 0 或每条带归因 + 处置）。

## 十、永久账单与禁区

### 10.1 永久账单

| 税项 | 形态 | 缓解 / 边界 |
|---|---|---|
| 多本账 | legacy V1 + V2 事实源 + 治理账 + 提交账 + `.anchors` | §九；差异逐条归因 |
| 改名不可逆 | 已固化生成客户端 | 映射表 + 兼容测试；V2/s0601 |
| SQLite 单写者串行 | 事务单许可 | 分区 / 换存储（重写项） |
| 因果/ack/outbox 缺失 | 跨原核追踪无载 | J3 新建契约 |
| fencing 弱 | 默认静默跳过 + `claim()` 无条件覆盖 | 显式 lease/fencing + 冲突显式失败（AEP 依赖此项） |
| 硬删能力 | `remove()` 公开且被调用 | 消除或降级为治理授权动作 |
| 双执行路径收敛税 | V1/V2 并存且都接线 | A0 收敛；先契约测试 |
| 观测面税 | 四指标无现成定义/基线 | 新定义 + 外部探针 |
| 夹具只读税 | 只能适配 | 适配层；不改造 |
| **AEP 控制器税** | 调参、滞后、抖动、迁移开销 | 滞回/冷却/预测扩容/drain；每轮记录 `scale_events` |
| **AEP 迁移风险** | split-brain / 因果断裂 | lease + fencing + 迁移幂等断言（FC-26） |
| **AEP 进程预算** | 多进程放大内存与启动峰值 | **资源口径 = 进程树合计 RSS/WS**（不按单进程）；max 上限 + 资源门 + 串行启动；**不承诺 8GB/100 concurrent** |
| 多会话共享 executor 约束税 | 基于 `[推断]` | 实测推翻 → V4 重开 |

### 10.2 禁区（红线，**14 项**）

> **`process-per-agent` 不在红线内**：默认执行面 = **AEP**；它只作**有界隔离层**（V4 门 + 资源-收益证明，见 §7.2）。

1. ❌ 修改 `opencode/` 参考基线（只读蓝本）。
2. ❌ 直改 `public/`（走 s0601 + 人类）。
3. ❌ 写 `.eureka/**` 白名单外路径（`AGENTS.md §4.1.1`）。
4. ❌ 把渲染层指标混入核侧实验；承诺跨层目标由核单独达成；**宣称 8GB 承载 100 concurrent**。
5. ❌ 以**推断**冒充**实测**（`[UNMEASURED]` 必须显式）。
6. ❌ 按进程名杀进程 / 跨支线清场（只许按自身 PID 树或端口 owner；M4 注入须隔离实例 + 协同）。
7. ❌ 未授权 >5min 测试。
8. ❌ 绕过 F40 唯一入口适配器。
9. ❌ 执行面写裁决 / 终态 / 闭合（I-5）。
10. ❌ 以 legacy `SessionV1` 或读模型作权威（§九）。
11. ❌ 未协同的跨支线共享写面单方写。
12. ❌ **未预注册即跑实验**；当轮改阈值；预注册回填阈值。
13. ❌ 用处理臂自测替代独立基线；用 A 的实现者做 F_n 的反馈归因（自审不算审查）。
14. ❌ **重开 V1 权威层级 / `模块i_EurekaProkaryon` 落点须人类显式授权**；V2/V4/V5/V6 须按 `[V]` 双闸门，不得自行裁定。（**不是「永久不得重开」**）

## 十一、闭合判据（每条挂独立证据，见 `checklist.md`）

| # | 闭合判据 | 承载工作包 | 证据形态 |
|---|---|---|---|
| **FC-01** | 五件齐备 + SP-01..09 自检逐条有结论 | P0 | 文件 + 自检表 |
| **FC-02** | GN-004 至少**无 HARD**；有 HARD → 完整重审 | P0 | GN-004 结论 |
| **FC-03** | 人类 `[V]` + Homura 固定 `.eureka/.anchors/specs/F701_eureka-prokaryon/` | P0 | 批准 + 指纹 |
| **FC-04** | 落点与写面登记（`模块i` + 工程目录拓扑；写权不在本支线时只登记 + 上报） | P0 | 登记 + MD5（既有模块13 不变） |
| **FC-05** | 权威层级表（§九 四行）+ 四本账差异逐条归因 | A0-ARCH | 表 + 差异清单 |
| **FC-06** | 永久账单（§10.1）+ 禁区（§10.2，14 项） | A0-ARCH | 账单 + 清单 |
| **FC-07** | A_n 架构修订包：四平面 + AEP 增量 + 契约增量 + 回滚点 + 可实验性声明 | A{n}-ARCH | 修订包 + diff |
| **FC-08** | A_n **可运行 + 外部可观测**：最小架构起得来、发事实、外部探针测得 M1/M2 面 | A{n}-EXEC / HOT / METER | 启动 + 探针回读 |
| **FC-09** | 兼容测试全绿 + 产品面零 opencode 名词 + 映射全覆盖 | A{n}-COMPAT | 契约测试 + 扫描 |
| **FC-10** | 真相面：append-only 无硬删 + `seq` + `event_id` + 显式 fencing + 因果字段（或登记未采用） | A{n}-HOT | 契约断言 + 反例 |
| **FC-11** | 冷面可并行、可重放、**不阻塞**（阻塞断言 = 0）；`N/A` 须理由 + F0 复核 | A{n}-COLD | 阻塞断言 + 重放 |
| **FC-12** | 读模型派生、只读、可重建、非权威 | A{n}-READ | 重建记录 |
| **FC-13** | 预注册（**procedure**）15 字段齐；`thresholds="UNMEASURED"` + `threshold_source_plan` | E{n}-PREREG | `prereg/E<n>_prereg.json` |
| **FC-14** | 基线臂可复算（独立指纹 + 同负载 + 同探针） | E{n}-BASE | 基线证据树 |
| **FC-15** | 处理臂可复算（**`fixed` 先 → `adaptive` 后**） | E{n}-TREAT | 处理证据树 |
| **FC-16** | 语义/意图对齐探针（等价 + 偏离登记 + 诚实性） | E{n}-SEM | 等价矩阵 + 偏离表 |
| **FC-17** | **分析草稿**：四指标结果可复算 + `[UNMEASURED]`/`当前不可判定` 诚实标注（**不含判定**） | E{n}-ANALYSIS | 指标 JSON + 复算 |
| **FC-18** | 红先证两跑 + 器械自检 | E{n}-BASE/TREAT/SEM | 两跑 + 自检 |
| **FC-19** | F_n 启动**须 `G-ROUND-GO` 通过**（verdict met ∧ 语义门 ∧ AEP 门）；内容 = 差距 + 可证伪根因 + **AR_n** + E_{n+1} 预注册输入 + 异手 | F{n} | `feedback/F<n>.md` |
| **FC-20** | GN 语义/意图对齐三项 | GN-SEM | 对齐审计 |
| **FC-21** | GN 指标**跨轮复核**（只用 M1–M4）：M1/M2 超越 + M3/M4 不劣化 + 逐轮 verdict 回链；**语义另由 FC-20（GN-SEM）** | GN-METRIC | A/B + verdict + manifest |
| **FC-22** | GN 独立审查 + 人类 `[V]`（V5） | GN-REVIEW | GN-004 + 批准 |
| **FC-23** | FULL 全量构筑 + 接线 + 回归无损 | FULL-* | 构筑 + 对账 + 回归 |
| **FC-24** | 双通道全绿（A 过饱和 + B 提示词注入逐环机判） | E{n}-*（横切） | 双通道证据树 |
| **FC-25** | 禁区零违反（14 项）+ 时间墙/唯一入口合规 | 全 / P0 审计 | 静态 + 命令 + `time_wall.json` |
| **FC-26** | **AEP 五不变量（唯一）**：一 session 一 active executor / 缩容不丢 / **无 split-brain** / OOM 护栏 / 迁移幂等 | A{n}-EXEC / E{n}-TREAT | 不变量测试 + 反例 |
| **FC-27** | **AEP 实验轴**：`fixed` vs `adaptive` 可复算（扩缩次数 / 迁移正确性 / p95 尖峰） | E{n}-PREREG / TREAT / ANALYSIS | 对照表 + 复算 |
| **FC-28** | **逐轮独立判定（只 M1–M4）**：`E{n}-VERDICT` 由**独立 owner** 按 manifest 机械计算，产 `verdict.json`（达标/未达标/不可判定 + 红绿并排；`manifest_backlink` = 回链 provenance，`inputs_judged` = 只 M1–M4）；owner 独立于 A / ANALYSIS / G-M 组长 | E{n}-VERDICT | `run_<n>/verdict.json` |
| **FC-29** | **V3 两门人类证据审**：`G-V3-a`（最小架构 + E0 + `G-ROUND-GO` 通过 + **F0 后**）与 `G-V3-b`（全量 + 接线 + MDLT 黄金基线后）各提交 **HTML 报告 + Python 图表**，人类批准/审阅记录在案；**不得**以 per-round manifest 人类确认替代 | F{0}（a）/ FULL-REGRESS（b） | `human_review/G-V3-a 与 G-V3-b/**` + 批准记录 |

> **双向覆盖**：FC-01..FC-29 每条至少映射 1 个工作包；每类工作包至少承载 1 条（见 `checklist.md §一`）。
> **跨点判据**：FC-18 / FC-24 / FC-25 / FC-26 横切多点；**FC-28 是逐轮判定的唯一签字人**；**FC-29 只在 V3 两门触发**。

## 十二、输入契约

| # | 输入 | 来源 | 稳定性 | 不可用降级 |
|---|---|---|---|---|
| 1 | 主策略官指令 v2 | `.trae/specs/F701_eureka-prokaryon/STRATEGY.md` | 稳定 | 缺失 → 阻断 |
| 2 | AEP 设计 + 人类裁决 | `.trae/specs/F701_eureka-prokaryon/AEP_DESIGN.md` | 稳定 | 缺失 → 阻断（执行面默认无法确定） |
| 3 | GN-004 R1–R7 摘要 | `.trae/specs/F701_eureka-prokaryon/GN004_F701_R1_SUMMARY.md` … `GN004_F701_R7_SUMMARY.md` | 稳定 | 缺失 → 阻断（修正依据缺失） |
| 4 | opencode 参考源码（零改动） | `opencode/packages/**` | 波动 | 冻结 commit 指纹；漂移重评 |
| 5 | 实验夹具（冻结只读消费面） | 见 §2.2 指针 | 冻结期稳定 | 缺失 → E 轮 `BLOCKED` |
| 6 | 理论锚 | `理论基础/.../CN/sections/03_definition.tex`、`05_prokaryon.tex`、`06_eukaryon.tex` | 稳定 | 缺失 → 推断降级并登记 |
| 7 | 工程规则 | 根 `AGENTS.md`、`.opencode/rules/**`、`.eureka/rules/**` | 稳定 | 缺失 → 阻断 |
| 8 | 测试装置 | `test_reports/_harness/test_entry_adapter.py` | 稳定 | 缺失 → 阻断 |
| 9 | 工程目录拓扑 | `.trae/specs/工程目录拓扑.md`（写权不在本支线） | 稳定 | 只登记 FC-04 |

## 十三、输出契约

| # | 产出 | 消费方 | 判据 | 载体 |
|---|---|---|---|---|
| 1 | 四锚 + note | GN-004 / 人类 / Homura / 执行者 | FC-01..FC-03 | 本目录 |
| 2 | 权威层级 + 账单 + 禁区 | 全体支线 | FC-05/FC-06 | §九 / §十 |
| 3 | 每轮架构修订包（含 AEP） | E/F/人类 | FC-07..FC-12/FC-26 | `modules/模块i_EurekaProkaryon/**` |
| 4 | 预注册（procedure） | 审查者 / 复跑者 | FC-13 | `test_reports/f701_eureka_prokaryon/prereg/**` |
| 5 | 阈值 manifest | 判定 / 人类 | §4.2 | `run_<n>/threshold_manifest.json` |
| 6 | 实验证据（基线 / 处理 / 语义 / 分析草稿） | VERDICT / F / GN | FC-14..FC-18/FC-27 | `test_reports/f701_eureka_prokaryon/run_<n>/**` |
| 7 | **逐轮判定** `verdict.json` | F / GN / 人类 | FC-28 | `run_<n>/verdict.json` |
| 8 | 反馈包 + AR | 下一轮 A | FC-19 | `feedback/**` |
| 9 | GN 包 | 人类 / 下游 | FC-20..FC-22 | `gn/**` |
| 10 | FULL 构筑 + 接线 + 回归（含设置页 UI） | 消费方 | FC-23 | `modules/模块i_EurekaProkaryon/**` |

## 十四、与相邻单元的接口

| 相邻单元 | 我依赖 | 我产出 | 共享面 | 边型 |
|---|---|---|---|---|
| **既有消费面夹具（只读）** | 只读消费面、证据面 | 适配证明（不改造） | 消费面契约 | 严格（单向只读） |
| **模块0 核适配层（U0 桥）** | 桥端点/容量/背压 | 新事件契约（`seq/event_id`） | 接线点（桥不改） | 接口（写面隔离） |
| **renderer** | 读模型契约 | 读模型 / `seq` 对账要求 | IPC | 接口（后续轮） |
| **Eukaryon 治理层** | ledger / 投影 / 校验 | 事件流接入契约 | `.anchors` / `events.jsonl` | 接口 + 权威层级 |
| **opencode 基线** | 源码（只读） | 无 | 无 | 只读边界 |
| **工程目录拓扑 owner** | 登记结果 | 登记请求 | `工程目录拓扑.md` | 接口（写权对方） |

## 十五、风险与降级

| 风险 | 缓解 |
|---|---|
| 四指标零基线 | E 轮同轮测基线臂；未测到 → `当前不可判定` |
| 口径混用 | §5.2 + FC-25 审计（正则 `\bA_main\b(?!_kernel)`） |
| 权威层级冲突 | §九 + 差异逐条归因；重开须人类授权 |
| 夹具未闭合 | 冻结当前可用只读面；缺口 → `BLOCKED` |
| 改名不可逆 | 映射表 + V2/s0601 |
| 双执行路径收敛回归 | A0 前契约测试（FC-09） |
| **AEP thrash / 迁移 split-brain / OOM** | 滞回/冷却/drain/fencing/水位；不变量测试（FC-26）；失败回退 `fixed` 池 |
| **AEP 多进程放大内存** | max + 资源门 + 串行启动；**不宣称 8GB/100 concurrent** |
| 资源（dev 2.6GB / 核 1GB / subagent 0.9GB） | `AGENTS.md §4.15/§4.16`；offset；单实例串行 |
| 迭代不收敛 | §3.4 → 人类裁决 |
| **VERDICT 与 A / ANALYSIS 同手** | FC-28 强制 owner 独立；台账登记 owner；违反即判 `FAIL`（自审） |
| GN-004 不可用 | `rules-0 §四-8` 降级；不得伪装 |

## 十六、独立审查记录

- **R1（2026-11-10）**：`ses_e3c697143ffe9Tt5cS9I0i0xtJ` → **阻断**（3 HARD + 14 SOFT）。
- **v2 修正**：HARD-1（prereg/manifest 分离 + 时序门 + E0 角色）、HARD-2（唯一边表 + MIS 重算 + SP-03/D1）、HARD-3（M2 全程超越）、S-1..S-14、AEP 并入、三项人类裁决。
- **R2（2026-11-10，全量重审）**：同一审查器 → **阻断**（2 新 HARD + 30 SOFT；R1 的 3 HARD 已关闭）。
- **v3 修正**：HARD-1（M1/M4 两臂共同端点 + 处理臂附加断言 + M4 基线注入对象）、HARD-2（新增 `E{n}-VERDICT` 独立裁判）、S-15..S-30。
- **R3（2026-11-10，全量重审）**：同一审查器 → **阻断**（3 残留 HARD + SOFT；R2 的 2 HARD 已关闭；性质 = v2 文本残留）。
- **v4 修正**：HARD-1（判定权残留）、HARD-2（测量顺序残留）、HARD-3（MIS-C 含 BASE）、N 口径（`N_sweep` / `N_declared`）、VERDICT 范围（只 M1–M4 + 独立门）、N3-1..N3-8。
- **R4（2026-11-10，全量复审）**：`ses_e3c697143ffe9Tt5cS9I0i0xtJ` → **阻断**（3 新 HARD：checklist §4.2 仍旧 / `red_first` 互斥 / F 启动不一致）。
- **v4-r4 修正**：checklist §4.2 与 spec 逐字对齐；`red_first` 命名空间；F 启动统一 `G-ROUND-GO`；S4-1..12。
- **R5（2026-11-10，二次独立复审）**：`ses_e3c193843ffetCEcOnv01CyP4F` → **警示放行（无 HARD）**；要求固定前清 S5-1/S5-2 + V3/M2 人类裁决。
- **v4-r5 修正**：S5-1 控制字符清零（纯 UTF-8 重写）；S5-2 状态/记录统一（R4/R5 + task_id）；V3 = 两次人类证据审；M2 双面可观测；S5-3..16。
- **R6（2026-11-10，最终复审）**：`ses_e3c0ab910ffeT2hD1TE13qckY9` → **阻断**（2 HARD：R5 摘要实体 / G-V3-a 触发点；6 SOFT）。
- **v4-r6 修正**：R5 摘要落盘并统一引用；`G-V3-a` = E0+VERDICT→`G-ROUND-GO`→F0 后；M1/M2/M3 判定式字段绑定；MIS 最大反链 6 vs level-sync 5；S5-1 记录改为 `source_fingerprint`；FC-15 顺序；诚实映射限定。
- **独立核对（非 GN-004）**：`ses_e3c73cabbffeLy0Nw6zgfx22FT` / `ses_e3c73bc51ffeAKeK0uoeDR2xto`。
- **R7（2026-11-10，最终复审）**：`ses_e3bfb5904ffeQhABzy3ThQwAT2` → **警示放行（无 HARD；SOFT-1..17）**；人类**基本批准**。
- **v4-r7 修正**：SOFT-1..17 全清（版本/记录统一 **v4-r7 / R1–R7**；M3/M4 `relative_threshold = None` + `mem_threshold[N]` + M2 队列面 `undecidable` 分支；FC-26 入 E-TREAT；H-8/H-9；J11 仅禁默认执行面；字面换行符清零；VERDICT provenance / judged inputs；note FC-28 未闭合；E0 序列 `G-ROUND-GO`；`prereg.load.W_ms`；SP-08 标签）。
- **待**：人类 `[V]`（基本批准已落）+ Homura 固定；本 group lead 不自行拉起 GN-004（**不再跑**）。

## 十七、交接状态（三段，强制）

- **(1) 工程过程**：读 STRATEGY v2 → 加载 X4/popper/G0 → 旧草案仅 salvage → 读 R1–R6 + AEP → 2 路核对 → v1 → **R1 阻断** → v2 → **R2 阻断** → v3 → **R3 阻断** → v4 → **R4 阻断** → v4-r4 → **R5 警示放行** → v4-r5 → **R6 阻断** → v4-r6 → **R7 警示放行** → v4-r7（SOFT-1..17 清理）。
- **(2) 交接状态**：F701 规划期 · 三值 = **未闭合**（五件 v4-r7 已落；R7 警示放行 → 人类 `[V]`（基本批准已落）+ Homura 固定）。
- **(3) 最终结果**：见 `note.md §三`；接续入口 = 人类 `[V]`（基本批准已落）→ Homura 固定 → Campaign 1（A0）。

## 十八、失败回退点

| 触发 | 回退到 |
|---|---|
| 预注册不全 | `BLOCKED(prereg_incomplete)`；不 spawn |
| manifest 时序违规 | `BLOCKED(manifest_timing)`；不开跑处理臂 |
| 基线臂不可得/报错/超时/STALL | 该轮 `当前不可判定` |
| **`G-ROUND-GO` 不过**（verdict 未达标 / 语义门 / AEP 门） | **不启动 F_n**；`A{n}-REWORK` + 新 `exp_id` 重跑；连续 2 次 → L3 |
| AEP thrash/split-brain/OOM | 回退 `fixed` 池；**不启动 F_n**（`G-ROUND-GO` 不过）；修复重跑 |
| 连续 2 轮无进展 | 停迭代 → L3 请示 |
| 写门阻塞 | 闸门包升级；不得绕过 |
| 落点/权威层级被推翻 | 停 A 轮 → 人类显式授权（V4/V1） |
| 夹具缺口 | E 轮 `BLOCKED` |
| 资源不足 | 减宽/串行/缩分片；不删语义层 |

## 十九、证据落点

| 判据 / 工作包 | 主落点 | 第二落点 |
|---|---|---|
| FC-01..FC-04 | `.eureka/specs/F701_eureka-prokaryon/` | `note.md §三` |
| FC-05..FC-08 | `modules/模块i_EurekaProkaryon/**` + 修订包 | §七/§九 + `topology.md §三` |
| FC-09..FC-12 | 契约测试 + 对账 + 重建记录 | `checklist.md §二` |
| FC-13 | `test_reports/f701_eureka_prokaryon/prereg/**` | `tasks.md §十一` |
| FC-14..FC-18 | `run_<n>/**` | `checklist.md §六` |
| **FC-28** | `run_<n>/verdict.json` | `tasks.md §八` / `checklist.md §七` |
| FC-19 | `feedback/**` | `tasks.md §八` |
| FC-20..FC-22 | `gn/**` | `note.md` |
| FC-23 | `modules/模块i_EurekaProkaryon/**` + 对账 | `topology.md §九` |
| FC-24/FC-25 | `audit/**` | `checklist.md §十一` |
| FC-26/FC-27 | `run_<n>/aep/**` | `checklist.md §十` |

## 二十、变更区（append-only）

> v1（2026-11-10）：从零重锻（取代旧草案）。
> v2（2026-11-10，R1 阻断修正 + 人类裁决）：**HARD-1** prereg（procedure，阈值 `[UNMEASURED]`）与 threshold_manifest（基线后派生，`baseline.end < manifest.mtime < treatment.start`）分离；`derived_from` 移入 manifest；路径统一 `run_<n>/baseline/metrics.json#/metrics/{metric}`；E0 角色写死（判 procedure，用本轮 manifest 判定）。**HARD-2** 唯一权威边表 + 补 `EXEC/HOT/METER→TREAT`、`TREAT→SEM` + 依赖边与装置串行边分列 + MIS 重算 + SP-03/D1 更正。**HARD-3** M2 全程必须超越（删除「轮内不劣化」）。**AEP** 并入（执行面默认；process=executor shard；设置页；隔离层 V4 门；5 条不变量；fixed vs adaptive 实验轴）。**人类裁决** V1/落点留痕；禁区 #5/#15 改写；M2 口径。**SOFT** S-1..S-14 全修。
> v3（2026-11-10，R2 全量重审修正 + 人类裁决 H-6/H-7）：**HARD-1** M1 改**两臂共同端点**（`interrupt → 外部可观测静止`，处理臂附加 durable 终态一次 + 无 post-terminal）+ M4 两臂共同注入对象（基线 kill 唯一 opencode executor / 处理 kill N 分片之一；比较受影响比例/fail-closed/恢复）+ 消除「基线不可测 vs 必须超越」互斥。**HARD-2** 新增 `E{n}-VERDICT` 独立裁判（owner 独立于 A 与 ANALYSIS，`verdict.json`，FC-28）；F 在 verdict 后归因；GN 跨轮复核。**S-15** AEP 五不变量唯一（补无 split-brain；真相单写由 FC-10/J2 覆盖）；**S-16** J11 改「禁 process-per-agent；多会话共享 executor；session 不绑定进程」；**S-17** MIS 拆「依赖独立集 / 可并发集」（宽 5）；**S-18** manifest 时序门入边表；**S-19** BASE/PREREG 闭合去未来谓词；**S-20** 红先证↔指标 1:1（补 OOM/扩缩）；**S-21** `N_declared` 整数类型；**S-22** `scale_events` 阈值枚举；**S-23** 指纹时序措辞；**S-24** G-M 非判定 owner；**S-25** 诚实映射写回；**S-26** 路径补全；**S-27** AEP 多进程资源口径（进程树合计）；**S-28** `fixed` 入口；**S-29** `n_min ≥ n_min_design`；**S-30** tasks 变更区。
> v4（2026-11-10，R3 全量重审修正 + 人类裁决 N3）：**HARD-1** `topology` 判定权残留清零（判定权 = `E{n}-VERDICT`；GN 只跨轮复核/最终裁决）；**HARD-2** 测量顺序残留清零（`BASE → TF(fixed) → TA(adaptive) → SEM`）；**HARD-3** `MIS-C-2={COLD,READ}(2)` / `MIS-C-3={BASE}(1，独占测量窗)`，顺延编号，宽度仍 5。**N 口径**：`N_sweep={1,10,50,100}`（声明）+ `N_declared=max(N_sweep)`（M2/容量）；M3 全扫描。**VERDICT 范围**：只 M1–M4；语义 = `GN-SEM` 独立门；AEP = FC-26 独立门；轮内 go = 三者均过才启动 F。**N3-1..N3-8**：独立性字段、`secondary_aep` 指纹取 fixed、布尔不变量字段、CP3a/CP3b、计数与记录对齐、`170.4/48.4/231.4` 写回、路径补全、`AEP_DESIGN §6` 映射说明。
> v4-r4（2026-11-10，R4 复审修正）：机判块与 F 门控同步——§4.2（scope / `source_fingerprint` / `boolean_invariants`）、§4.1 `red_first` 命名空间、§3.4/§18 F 启动统一 `G-ROUND-GO`、§5.1/§7.2 术语与路径对齐、计数与摘要落点（R1–R4）。
> v4-r5（2026-11-10，R5 警示放行后收尾）：**S5-1** 控制字符（U+0008/U+000D/U+0009）清零（纯 UTF-8 重写 v4-r4 行，恢复 `boolean_invariants` / `source_fingerprint`（`baseline_fingerprint` 已于 v4-r4 删除）/ `relative_threshold` / `red_first` / `tasks`）。**S5-2** 状态/记录统一（R4 阻断 → v4-r4 → R5 警示放行；R4 `ses_e3c697143ffe9Tt5cS9I0i0xtJ` / R5 `ses_e3c193843ffetCEcOnv01CyP4F`）。**V3** 改为两次人类证据审（G-V3-a / G-V3-b；HTML + Python 图表）；删除 per-round manifest 人类确认。**M2** 改为吞吐面 ∧ 队列面双可观测；任一面不可观测 → M2 不可判定 → go 不过。FC-29。
> v4-r6（2026-11-10，R6 最终复审修正）：**HARD-1** R5 摘要 `GN004_F701_R5_SUMMARY.md` 已落盘（`ses_e3c193843ffetCEcOnv01CyP4F`），spec/note/tasks 引用统一 R1–R7；**HARD-2** `G-V3-a` 触发统一「E0 + VERDICT → `G-ROUND-GO` 通过 → F0（AR0 产出）后」。**SOFT-2** M1/M2/M3 判定式字段绑定（`m1_ratio`/`m2_ratio`/`queue_bound`/`mem_threshold`）入 §4.2 机判块。**SOFT-3** 拓扑口径：最大反链 6 / level-sync 5。**SOFT-4** S5-1 记录改为 `source_fingerprint`（`baseline_fingerprint` 已删）。**SOFT-5** FC-15 = fixed 先 → adaptive 后。**SOFT-6** 诚实映射限定为「核侧四指标数字」。
> v4-r7（2026-11-10，R7 最终复审 SOFT 清理）：**SOFT-1** 版本/记录统一 **v4-r7 / R1–R7**（CP0 / CP0a / tasks / note 同步）。**SOFT-2** `relative_threshold` 限定 `A_main_kernel`/`throughput_queue`/`aep_scale_events`/`aep_migration`；M3/M4 = `None`；统一 `mem_threshold[N]`；M2 队列面不可观测 → `undecidable`；SP-05 = 字段收口后。**SOFT-7** §二十一 补 H-8/H-9。**SOFT-8** J11 仅禁 process-per-agent 作默认执行面（隔离层走 V4 + 资源-收益证明）。**SOFT-9** 字面换行符清零。**SOFT-10** FC-26 入 E-TREAT。**SOFT-11** VERDICT `manifest_backlink` 与 `inputs_judged` 区分。**SOFT-12** note 补 FC-28 未闭合限定。**SOFT-13** tasks 补 FC-24/FC-25 指针。**SOFT-14** GN-REVIEW 复核 FC-26。**SOFT-15** E0 序列 `G-ROUND-GO`。**SOFT-16** 统一 `prereg.load.W_ms`。**SOFT-17** SP-08 标签。
> v4-r8（2026-11-10，**本轮人类裁决落锚；非 GN 重审**）：**D-1** F701 纳入 S5（新核前置/并行特殊支线；必须做依赖图；不把 S5 压成等 F701）；**D-2** F34 立即冻结（保留 R1–R10，停止 R11，不动 F34 代码/实验，F701 接线后解冻）；**D-3** V2 = A0 立即冻结契约/改名（A0-COMPAT 只产映射 + 提案；s0601 + Geas；不得直写 `public/`，不得自批契约）；**D-4** V3 两门确认（HTML + Python 图表；轮内只由 `E{n}-VERDICT` 判 M1–M4）；**D-5** V4 默认不启用隔离层（thrash/split-brain/OOM/高风险 pin 再裁）；**D-6** V5 = GN 三段全过才进 FULL；**D-7** V6 = FULL + 全接线 + MDLT 黄金基线 + 回归 + GN-004/人类终审后交付。落点见 §二十二 + `topology.md §十六` + `tasks.md §十六` + `note.md §十四`。
> v4-r9（2026-11-10，**E0 执行；非 GN 重审**）：三处阻塞解阻（臂适配层 / fake provider / N=100 单案 27s）；E0 四指标两臂三跑实测（M1 63.5ms vs 461.0ms → PASS；M2 1.576 vs 12.041 eps → **FAIL**；M3 全 N 在噪声门限内 PASS；M4 1.0/1.0 PASS[fixture_limited]）；**VERDICT = not_met**（独立 owner，FC-28）；**SEM = BLOCKED**；**secondary_aep = MISSING**；**G-ROUND-GO = false → F0 未启动**；G-V3-a = **PARTIAL v2（真实数值）**。落点：`note.md §十六` / `tasks.md §十八` / `topology.md §十七` / `checklist.md §二十一`。
> v4-r10（2026-11-10，**A1 + E0b closed-loop；非 GN 重审**）：A0-REWORK=A1（`session.created` 恰一次 + 模型执行面 + 事件模型对齐 + `architecture_contract@1`）；E0b closed-loop：real N=20 cps baseline 0.3 vs A1 17.2（57×）、fake N=100 baseline BLOCKED vs A1 44.8；M1 409.0→31.5ms；E0b verdict=**met**（timing_gate=true、59/59）；E0b-SEM=PARTIAL、AEP=MISSING → **G-ROUND-GO(E0b)=false**；结论：**12.9× 属实验语义缺陷**（closed-loop 反转），A0 N=100 real = `[UNMEASURED]`；**E0 verdict 未改**。落点：`note §16.9` / `tasks §二十` / `topology §十九` / `checklist §二十三` / `run_e0b/**`。
> v4-r11（2026-11-10，**v47 模型纪律 + E0c 轮；非 GN 重审**）：真实 provider **模型固定 `deepseek-flash`**；旧 real（`deepseek-v4-pro`）**全部 exploratory**，不得作 M2/SEM/容量结论；新 real 轮 = **E0c**（`run_e0c/**`，不覆盖 E0/E0b；N=20×2 臂×≥2 复跑，N=50 视资源，N=100 超墙须 overrun）；E0c 门 = `E0c-VERDICT`（只判 M1–M4）∧ `E0c-SEM` ∧ `secondary_aep`；旧 verdict 不改；M2 口径仅提案。
> v4-r12（2026-11-10，**E0c：v47 合规 real(flash) 重跑；非 GN 重审**）：默认模型改 `deepseek-flash`；E0c real N=20 closed-loop：baseline 0.5 cps vs A0 22.4（44.8×）、adaptive 22.0；fake 0 → 46.2；M1 409→31.5ms；M3 全过；M4 fixture_limited；**verdict=met（可认证，timing_gate primary_ok=true、93/93）**；**SEM=partial（real 文本 3/3 相等；fake 不代理语义）**；**AEP=undecidable（4/8 键）**；**G-ROUND-GO=false → F0 未启动、G-V3-a=PARTIAL**；N=50/100 未跑（需 overrun 授权）；旧 E0/E0b verdict 未改。
> v4-r13（2026-11-11，**E0c 补门；非 GN 重审**）：AEP 四键补夹（token/scale counter/OOM/抢占）→ **AEP-1..5 + 4 子项全 PASS**（fixed/adaptive），`secondary_aep` 重派生（scale thr 4 / migration 5）；M4 分母修正（fixed 0.5 vs base 1.0）；**SEM 扩样仍 partial**（唯一缺项：A0 纯文本 prompt 额外工具调用，未静默并入）；**G-ROUND-GO=false → F0 未启动、G-V3-a=PARTIAL**；V2 五候选 schema + payload 已备（未写 public/未提交）；N=50 BLOCKED / N=100 OVERRUN_REQUEST（未跑）。
> v4-r14（2026-11-11，**工具意图修复 + E0c 门全过；非 GN 重审**）：A1.x 硬门 `tools only if has_tool_intent`（p0/p3 不再调工具；p2 真实触发）；SEM v3（real `deepseek-flash`）= **pass**；AEP = pass；**G-ROUND-GO(E0c)=true** → **F0 已产出（异手）** → **G-V3-a 已提交**（HTML + 6 图）；F0 新发现 P0：读模型未消费 A1 事件（`rm_message=0`/`rm_part=0`）与 healthz 6 计数器缺失（AR0-4/5）；N=50 BLOCKED / N=100 OVERRUN（未跑）；V2 未提交；旧 verdict 未改。
> v4-r15（2026-11-11，**AR0-5/AR0-4 P0 修复；非 GN 重审**）：读模型消费 A1 事件（`rm_message=3`/`rm_part=3`、重建/幂等/乱序/query_only 有证据）；healthz 6 计数器 additive 且真实递增（旧 5 不变、lag null 语义）；回归 **138 passed**；fake 探针不劣化（M1 56ms 方差 / M3 / M2LOOP 41.4 / M4 0.5）；**残余 P0=0**，P1（AR0-1/2/3/6/7）开放；未进入 E1/FULL；N=50/100 未跑；V2 未提交。
> v4-r16（2026-11-11，**P1 修复 + E1 通过；非 GN 重审**）：A1.1 流式（SSE、单 part.text、ttft）/ 多 tool 轮（顺序+因果，上限 3 轮）/ AEP headroom（2<3，2→3→2，thrash≤1）/ SEM 扩样（3/3 pass）；**E1（新轮，flash）**：verdict **met**（M1 18.0ms、M2 30.8 vs 1.4 cps=22×、M3 全过、M4 0.5）、`timing_gate primary_ok=true`（post-manifest 5 臂）、161/161；SEM 3/3、AEP 9/9 → **G-ROUND-GO=true**；F1/AR1 + GN-SEM/GN-METRIC **草稿**（GN-REVIEW/V5 等人类）；**保留 O2/O3/O5/O7/O9**（O3：22× 非同义吞吐，effective_per_s 6.09×）；未进入 FULL；N=50/100 未跑；V2 未提交。
> v4-r17（2026-11-11，**E2 基准；非 GN 重审**）：设计与 prereg 先落盘（H1–H4 + 两 workload + 干净基线 pristine 1.19.0 + N sweep/解锁门 + 统计/Holm + 报告叙事）；实测 **W1（fake）M1 20.8× / M2 effective 5.78× / M3 门限内 / M4 BLOCKED(seed_mismatch)**，**W2（real flash）吞吐 21.2× 但 M1 4.19× 劣化（H1 证伪）/ SEM 3/3**，AEP 8/9（`aep_scale_events` UNDECIDABLE）；**E2-VERDICT=not_met**、`G-ROUND-GO=false`；N=50/100 **NOT_RUN**；GN-004 **R1 阻断 → 修正（175.5× 撤回、改 5.78×；prereg amendment D-T1）→ R2 警示放行（HARD=0）**；不可宣称世界级/可替代旧核/FULL。
> v4-r18（2026-11-11，**AR1 + E2b；非 GN 重审**）：AR1 流式取消（读线程+队列，无 chunk deadline；中断恰一次 terminal、无 part.text、无 post-terminal）→ **W2 M1 390.5→223.0ms（1.75× 优于 baseline；较 E2 改善 9.1×）**、W2 loop `turns_failed=0`；M4 两臂 4 seeds（`total_sessions=4`）；AEP `scale_events` 可判（两臂 9/9）；**E2b verdict=met**（W1 M1 3.98×/M2 38.9×；W2 M2 12.9×；M3/M4 门限内）、SEM 3/3 → **G-ROUND-GO=true**；N=50/100 `BLOCKED(resource)`（未跑、不外推）；GN-004 **警示放行（HARD=0，soft 3 已处置）**；V5 待人类；未进 FULL。
> v4-r19（2026-11-11，N 补跑）：N=50/100 经人类特批（`approval_ref=E2b-human-preauthorized-20261111`）——W1 63.1x/1892x、W2 9.5x/78x，但 **baseline 在 N>=50 崩塌**（0.0167/0.133 cps）→ 全部 `MEASURED_EXPLORATORY`、`like_for_like=false`、**不作超越/扩展性结论**；**A0 固定 2-shard 在 N>=50 真实并发容量不足**（`EUREKA_SHARD_DOWN` 主导，槽 ≈32）；GN-004 **R3 警示放行**（HARD=0；SOFT-R3-1/2/3 已修）；自检 124/124；N=20 verdict(met) 未变；V5 仍人类。
> v4-r20（2026-11-11，容量修复）：`--n-shards auto`（N=50→5 shards/cap 80；N=100→8/cap 128）使 blocking `EUREKA_SHARD_DOWN` 200/案→**0**；AEP 在 5 shards 下 **9/9 PASS**；like-for-like Tier A（两臂同参）W1 67.4x/157.8x、W2 56.6x/408x（baseline 崩塌/地板，仅作下界）；Tier B（A0 稳态）W1 37.13/35.62、W2 N=100 15.47 cps，W2 N=50 与 baseline = UNDECIDABLE(STALL)；残余失败为 NOT_READY/客户端 10048（D-T2）；GN-004 **R4 警示放行**（HARD=0，SOFT 已修）；自检 307/307；V5 仍人类；未进 FULL。
> v4-r21（2026-11-11，FULL 阶段）：FULL-BUILD 落地 autoscaler/settings/telemetry/outbox/冷面/readmodel query_only/设置页 UI/wire MANIFEST（A/B/C 三组，231+60+33 tests）；FULL-REGRESS 全模块 **231 passed**、MDLT 产品路径 **8/8**、N=20 主判定 **4/4 PASS**、容量点 W1 25.8/14.02 cps（2 格 `UNDECIDABLE`，D-T2 `client_10048` 862 次）；**未改桥/Cherry**（renderer 挂载=授权闸门）；契约文本 outbox/truth_cold 待 s0601；P1 容量/就绪边界未闭合；G-V3-b 已出（62 claims/123 refs）；**V6 待人类，未宣称交付**。
> v4-r22（2026-11-12，P1/D-T2）：fixed 容量由声明 N 派生（`ceil(N/16)+1`，fixed 定值）+ per-shard `wait_ready` + `place` 有界等待；`router` 只在真死/healthz 失败时 mark_dead；`event/port` 写通道 keep-alive；探针线程本地 keep-alive。**N=50/100 的 409/503/10048 全部 0**（修复前 315/151/135、18/321/220）；LFL 复测 A0 W1 55.93/49.38 cps、W2 47.16/45.16 cps（baseline 0.02–0.36 仍崩塌，比值仅下界）；N=20 冒烟无回归；全模块 **241 passed**；GN-004 **R5 警示放行**（SOFT-1 backlog 已修、SOFT-2 abort 已更正）；**Cherry 挂载未做 → V6 未到**；V2/契约文本待治理。
> 后续一律追加，不覆写。

## 二十一、人类裁决留痕（2026-11-10）

> **性质**：以**本轮对话**为人类裁决记录（不另立 `.anchors` / Homura 单独批准文件）。后续重开须按 §10.2 #14 走人类显式授权。

| # | 裁决 | 内容 | 落点 |
|---|---|---|---|
| **H-1** | **V1 权威层级** | **维度分权威**：技术事实 → V2 事实源（durable event + 投影）；治理决策/闭合/锚点 → Eukaryon；legacy `SessionV1` → 只读兼容；读模型 → 派生非权威。**以本轮对话为裁决记录**。 | §九 / `note.md §4.3` |
| **H-2** | **新核落点** | `modules/模块i_EurekaProkaryon/`（`i` = **虚数 i** / 独立族；**不是**顺延 16、不是占位符）；既有 `模块13_Homura-s-gun锚点契约/` 不动；不碰 `opencode/` 基线。**以本轮对话为裁决记录**。 | §2.1 / §七 |
| **H-3** | **执行面默认 = AEP** | `process-per-agent` **不是红线、不是默认**；仅作**有界隔离层（V4 门，须资源-收益证明）**。 | §7.2 / §10.2 #5 |
| **H-4** | **M2 全程必须超越** | 每轮 E 的 **M1/M2 均必须超越** opencode；M3/M4 不劣化；**删除「轮内只要求不劣化」口径**。 | §三 / §五 |
| **H-5** | **重开口径** | 重开 V1 / 落点 = **须人类显式授权**（非「永久不得重开」）；V2/V4/V5/V6 仍走 `[V]` 双闸门。 | §10.2 #14 |
| **H-6** | **M1/M4 两臂共同端点** | M1 = `interrupt → 外部可观测静止`（≥`prereg.load.W_ms` 无新增 durable 事件 **且** 外部状态帧 idle/非 busy）；处理臂**附加** durable 终态一次 + 无 post-terminal（不替代共同端点）。M4：基线 = kill **唯一** opencode executor；处理 = kill N 分片之一；比较受影响 session 比例 / fail-closed / 恢复。 | §5.1 / `tasks.md §十` / `checklist.md §六` |
| **H-7** | **逐轮独立裁判** | 新增 `E{n}-VERDICT`：owner 独立于 A 与 ANALYSIS（及 G-M 组长）；按 `threshold_manifest` 机械计算，**范围只 M1–M4**；产 `verdict.json`（达标/未达标/不可判定 + 回链 + 红绿并排）。**轮内 go = verdict met ∧ 语义门（E{n}-SEM）∧ AEP 门（FC-26）**；三者过才启动 F；GN 跨轮复核。 | §3.1 / FC-28 / `topology.md §七` / `tasks.md §三` |
| **H-8** | **V3 = 两次人类证据审** | **G-V3-a**（最小架构 + E0 + `G-ROUND-GO` 通过 + **F0（AR0）后**）与 **G-V3-b**（全量 + 全部接线 + MDLT 黄金基线后）；各提交 **HTML 报告 + Python 图表** 的充分证据。**删除** per-round manifest 人类确认；轮内 M1–M4 仍由 `E{n}-VERDICT` 机械判。 | §6.1 / §6.2 / FC-29 |
| **H-9** | **M2 = 双面可观测** | M2 要求**吞吐面与队列面都可观测**；任一面不可观测 → **M2 = `当前不可判定` → `G-ROUND-GO` 不过**；删除「吞吐单面判 M2」的余地。 | §3.2 / §5.1 / §5.5 |

> **与旧草案的关系**：`modules/模块i_EurekaProkaryon/` 与 V1 在旧草案中曾记为「已定稿」但缺独立批准记录；本轮以对话补记为裁决留痕，**不新增第五本账**。

## 二十二、本轮人类裁决落锚（2026-11-10 · S5 内特殊支线；append-only）

> **性质**：**逐条原文落锚**，不改写、不解释性扩写；不覆写 §一~§二十一。
> **版本**：`v4-r7` + 本轮 **`v4-r8`**（裁决落锚 + C1 执行登记；**非 GN 重审**，GN-004 轮次仍 R1–R7）。

| # | 裁决（原文） | 对本 spec 的效力 |
|---|---|---|
| **D-1** | **F701 纳入 S5**，是新核前置/并行特殊支线；整体进度最大化，必须做依赖图，不要把所有 S5 压成等 F701。 | §〇 分级不变（L2）；§2.1 In 增「S5 内特殊支线」定位；依赖图 → `topology.md §十六`。**不改** 九支功能支线划分。 |
| **D-2** | **F34 立即冻结**：保留 R1–R10 证据，停止 R11；F701 完成并接线后再解冻。不要动 F34 代码/实验。 | §2.2 Out #1/#2 **强化为冻结**：F34 只读证据面；**禁止**任何 F34 代码/实验动作；解冻条件 = `FULL-WIRE` 后。 |
| **D-3** | **V2 = A0 立即冻结契约/改名**：A0-COMPAT 必须产出改名映射 + 契约变更提案，走 s0601 + Geas；**不得直写 `public/`**，不得自行批准契约。 | §6.1 V2 触发前移（**A0 即冻结**）；§8 兼容面：A0-COMPAT 产出 = 映射 + 提案（非落盘契约）；`public/` 写入唯一路径 = `governance_submit(contract)`。 |
| **D-4** | **V3 = 批准 G-V3-a / G-V3-b 两门 + HTML + Python 图表**；轮内只由独立 `E{n}-VERDICT` 机械判 M1–M4。 | §6.2 **确认批准**（两门 + HTML/Python 图表）；FC-28/FC-29 不变；**禁止** per-round manifest 人类确认。 |
| **D-5** | **V4 = 默认不启用 process-per-agent 隔离层**，触发（thrash / split-brain / OOM / 高风险 pin）再裁。 | §7.2 隔离层 = **默认关闭**；触发清单写死（四类）；启用仍走 `[V]` + 资源-收益证明。 |
| **D-6** | **V5 = GN 三段全过才进 FULL**。 | §3.3 / §6.1 V5：三段 = `GN-SEM` ∧ `GN-METRIC` ∧ `GN-REVIEW`；任一不过 → 回迭代。 |
| **D-7** | **V6 = FULL + 全接线 + MDLT 黄金基线 + 回归 + GN-004/人类终审后交付**。 | §6.1 V6：四项**同时**满足；缺一不得宣称交付。 |

**派生边界（不得宣称）**：

1. F701 **未接线前不得宣称替代旧核**（含「新核已可用」「旧核已废弃」）。
2. F34 冻结期间**不得宣称 f34 已闭合/已达标**；`<300ms` 仍为**未达**。
3. 四指标未实测前一律 `[UNMEASURED]`；`BLOCKED`/`UNDECIDABLE` 不得写成产品红/绿。
4. V2 未批准前，改名**只以提案存在**，不得作为已生效契约被下游消费。

## 二十三、M3 机械头就地（2026-11-12；append-only）

> **人类裁决**：原 `FIXATION.md` 已按人类裁决移除；`F701_eureka-prokaryon@v2/` 已删除；F701 五份固定文档就地各加机械头；不建 `@v3`。

- 固定证据引用改由「五份固定文档顶部 `anchor-header`（F701@inplace）」承载；本文无旧 `FIXATION` / `FIXED.json` / 「待换代（Gen3）」口径引用。
- `FIXATION` 已按人类裁决移除；`@v2` 已删除；五份固定文档就地 `anchor-header`；不建 `@v3`。
- 判据、三值与判决不变（F701 仍为 `未闭合`）。