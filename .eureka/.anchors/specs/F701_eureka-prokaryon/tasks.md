# F701 · eureka prokaryon · 执行面（tasks.md）
```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "s5",
  "claims": [
    {
      "id": "F701.eureka-prokaryon.doc.tasks",
      "subject": {
        "kind": "document",
        "id": ".eureka/.anchors/specs/F701_eureka-prokaryon/tasks.md"
      },
      "claim_type": "evidence",
      "asserted_status": "已闭合（program-level, human directive 2026-11-24）；技术残余 = accepted residual（note §18.3 R1–R8），不作技术全绿",
      "asserted_by": {
        "kind": "agent",
        "actor": "Homura"
      },
      "asserted_at": "2026-11-24T10:30:06+08:00",
      "generation": 18,
      "supersedes": "F701.eureka-prokaryon.doc.tasks",
      "status": "closed",
      "body_hash": "sha256:75d25b3eb55a84d4197184548f9a620ae11d1407158fec1c227fddece17fe653",
      "evidence": [
        {
          "kind": "report",
          "ref": ".trae/specs/F701_eureka-prokaryon/GN004_F701_R7_SUMMARY.md",
          "hash": "sha256:0bc99faee9ee9e09c72d6c43ad2b4f5f9e1faf6e71e684694d810abc0465f5be"
        },
        {
          "kind": "file",
          "ref": ".eureka/specs/F701_eureka-prokaryon/tasks.md",
          "hash": "sha256:a4e86487161de464bff90a40a9d85cf1b6d3bff85e74835d083cb6ed4b19c82a"
        },
        {
          "kind": "report",
          "ref": "test_reports/r18/R18_FINAL_REPORT.md",
          "hash": "sha256:c847c1080b02357e5282ccefd7545ff81bec627597dd2c528cb4ec8292c75a8a"
        },
        {
          "kind": "file",
          "ref": "test_reports/r18/R18_FIX_CHILD_RESULT.json",
          "hash": "sha256:2d55c5005f2018eb48857d06492a7165c675ad44a52e1b3f74b4d6bea8bb69f7"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "human (directive 2026-11-24)",
        "decided_at": "2026-11-24T10:30:06+08:00"
      },
      "valid_until": {
        "dependency": "sha256:75d25b3eb55a84d4197184548f9a620ae11d1407158fec1c227fddece17fe653"
      },
      "provenance": "declared"
    }
  ]
}
```

> **锚位**：四锚之「执行面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = 本文件 / 证据 = `checklist.md`）。
> **定位**：Campaign 批次 / `[P]` 组 / 三值状态 / **预注册与阈值 manifest 登记** / 逐次委派台账 / 双通道测试计划 / gate / 回退。读者 = 执行者、主线程。
> **生命周期**：**滚动**；新工作走**追加批**（append-only），不污染既有闭合。
> **上游**：`STRATEGY.md`（v2）+ `AEP_DESIGN.md`（人类裁决）+ `GN004_F701_R1..R7_SUMMARY.md`（R1–R7）。

## 〇、状态标记约定

- 三值：`已闭合` / `未闭合` / `当前不可判定`；批次级另用 `未开始` / `进行中` / `阻塞` / `已完成`。
- **禁止**把「未开始」写成「已完成」，把「不可判定」写成「未闭合」。
- **本轮（规划期）只执行 `P0`**；Campaign 1 起为执行期。
- **两道硬门**：①`PREREG` 未闭合 → `BASE`/`TREAT` 一律 `BLOCKED`；②**manifest 时序未过** → `TREAT` `BLOCKED`。

## 一、Campaign 总览

| Campaign | 内容 | `[P]` 组 | 成员 | 装置 / 约束 |
|---|---|---|---|---|
| **C0（规划）** | 四锚 + note 重锻 | `[P-C0]` | P0 | 无产品装置；只写 `.eureka/specs/F701_eureka-prokaryon/` |
| **C1（首轮）** | A0 最小架构（含 AEP）+ E0 + F0 | `[P-A0-1]` / `[P-A0-2]` / `[P-A0-3]` / `[P-E0]` / `[P-E0b]` / `[P-F0]` | A0-ARCH；A0-EXEC/HOT/METER/COMPAT/PREREG；A0-COLD/READ；E0-BASE→TREAT→SEM；E0-ANALYSIS/**E0-VERDICT**；F0 | **测量独占**（BASE→TREAT→SEM 串行，窗内禁构建/子代理）；时间墙；AEP 进程上限 |
| **C2..Cn（迭代）** | A{n}/E{n}/F{n}（同模板） | 同模板 | 同 C1 | 同上；每轮独立闭合；**不等 FULL** |
| **CG（闸门）** | GN | `[P-GN]` | GN-SEM ∥ GN-METRIC → GN-REVIEW | 只读证据 + 独立审查 + 人类 `[V]` |
| **CF（全量）** | FULL 构筑 + 接线 | `[P-FULL]` | FULL-BUILD → FULL-WIRE → FULL-REGRESS | 核 + 桥 + dev；回归；设置页 UI |

**分配核对**：轮内 **14** + 末段 **7** = **21 个工作包类型**（与 `topology.md §三` 一致）。

## 二、Campaign 0（规划期）· `[P-C0]`

- [x] **`P0`**：四锚 + note 重锻　依赖 `STRATEGY v2` + AEP + R1　判据 `FC-01..FC-04`　回退：闸门包升级
  - 完成：五件落 `.eureka/specs/F701_eureka-prokaryon/`
  - 旧草案 superseded：`.eureka/specs/eureka-prokaryon/SUPERSEDED.md`
  - **不含**：GN-004（主策略官另起）、Homura 固定、任何产品代码
- [x] **v1 → v2（R1 修正）**：HARD-1/2/3 + S-1..S-14 + AEP + 三项人类裁决
- [x] **v2 → v3（R2 修正）**：共同端点（M1/M4）+ `E{n}-VERDICT` + S-15..S-30

## 三、Campaign 1（A0 / E0 / F0）

### 3.1 `[P-A0-1]`（ARCH 先行）

- [ ] **`A0-ARCH`**：架构修订包 v0（四平面最小切片 + **AEP 增量** + 契约增量 + 回滚点 + 可实验性声明 + 权威层级落账 + 账单/禁区）　依赖 `P0`　判据 `FC-05/FC-06/FC-07`　回退：上一已闭合契约
  - 必须回答：**A0 最小架构包含哪几面才能测 M1–M4**（最少 = 执行面（AEP 骨架）+ 真相热面 + 读模型最小切片 + 观测面）

### 3.2 `[P-A0-2]`（5 路并行，**level-sync width 5**）

- [ ] **`A0-EXEC`**：单一执行契约（V1/V2 收敛）+ interrupt→停止发事实 + **AEP 最小骨架**（放置 / lease / drain-迁移 / 五不变量）　依赖 `A0-ARCH`　判据 `FC-08/FC-26`　回退：上一有效执行契约（AEP 失败 → `fixed` 池）
  - **设置页（阶段 1）**：只做**配置级**（env/JSON：`adaptive|manual|fixed`、min/max、target、水位、冷却）；UI 留 `FULL-WIRE`
- [ ] **`A0-HOT`**：真相热面最小切片（append-only 无硬删 / `seq` / `event_id` / 显式 fencing / 因果字段或登记未采用 / durable 终态事实）　依赖 `A0-ARCH`　判据 `FC-08/FC-10`　回退：上一有效事件契约
- [ ] **`A0-METER`**：M1–M4 + **AEP 子项**外部探针定义（观测面 / 触发 / 复算命令 / 器械自检项）；**必须含 M1 共同端点与 `prereg.load.W_ms`、M4 两臂注入对象、`n_min_design`**　依赖 `A0-ARCH`　判据 `FC-08`（观测面）　回退：标 `[UNMEASURED]`
- [ ] **`A0-COMPAT`**：兼容接口测试 + 改名映射（**保持**，不是收尾）　依赖 `A0-ARCH`　判据 `FC-09`　回退：上一映射表
- [ ] **`E0-PREREG`**：E0 预注册（**procedure**；15 字段；`thresholds="UNMEASURED"`；见 §十一）　依赖 `A0-ARCH`　判据 `FC-13`　回退：`BLOCKED(prereg_incomplete)`

### 3.3 `[P-A0-3]`（2 路并行，宽 2）

- [ ] **`A0-COLD`**：冷面 **`N/A` 声明**（首轮可不建；写明「为何不影响 M1–M4」；**F0 必须复核**，S-13）　依赖 `A0-HOT`　判据 `FC-11`　回退：`N/A` 声明
- [ ] **`A0-READ`**：读模型最小切片（terminal facts / 只读 / 可重建）　依赖 `A0-HOT`　判据 `FC-12`　回退：只读派生

> **注意**：`E0-BASE` **不在此组**——测量窗口必须独占（`topology.md §4.2 E3`），故排入 §3.4。

### 3.4 `[P-E0]`（测量段：串行，独占）

- [ ] **`E0-BASE`**：基线臂实跑（opencode 冻结指纹；同负载；**M1 共同端点 + M4 注入对象按 `spec §5.1`**）　依赖 `E0-PREREG` + 夹具　判据 `FC-14/FC-18`　回退：`当前不可判定`
- [ ] **`E0-MANIFEST(primary)`**（附属步骤，不是独立工作包）：基线后派生 `threshold_manifest.json`（`scope=primary`）；**时序门** `baseline.end < manifest.mtime < fixed.start`　判据 `§4.2`
- [ ] **`E0-TREAT(fixed)`**：`fixed` 对照臂（同工作包子跑）　依赖 `E0-PREREG` + **`A0-EXEC/HOT/METER`** + primary manifest 门　判据 `FC-15/FC-18/FC-26/FC-27`　回退：`当前不可判定`
- [ ] **`E0-MANIFEST(secondary_aep)`**（附属步骤）：`fixed` 后派生 AEP 轴 manifest；**时序门** `fixed.end < manifest.mtime < adaptive.start`　判据 `§4.2`
- [ ] **`E0-TREAT(adaptive)`**：`adaptive` 主臂（同工作包子跑）　依赖 AEP manifest 门　判据 `FC-15/FC-18/FC-26/FC-27`　回退：`当前不可判定`
- [ ] **`E0-SEM`**：语义/意图对齐探针（等价 / 偏离登记 / 诚实性）　依赖 `E0-TREAT`　判据 `FC-16/FC-18`　回退：`当前不可判定`

### 3.5 `[P-E0b]`（分析草稿 + 独立判定）

- [ ] **`E0-ANALYSIS`**：四指标 + AEP 子项 A/B + 红绿并排 + 红先证 + 诚实标注（**草稿；不判定**；owner 不得是 A 实现者）　依赖 `BASE/TREAT/SEM`　判据 `FC-17/FC-18/FC-27`　回退：重做红先证
- [ ] **`E0-VERDICT`**：**独立裁判**按 manifest 机械计算**只 M1–M4**（达标/未达标/不可判定 + 回链 + 红绿并排）　依赖 `E0-ANALYSIS` + manifest　判据 `FC-28`　回退：`不可判定` → 升级 L3 人类（V3 不覆盖此点）
  - **owner 约束**：不得是 A 实现者、不得是 ANALYSIS owner、不得是 G-M 组长
  - **范围约束**：**不得**把语义 / AEP 并入 `met`（分别由 `E0-SEM` 与 FC-26 独立门承载）
  - **回链 vs 判定输入（SOFT-11）**：`manifest_backlink` 只作 provenance（回链）；`inputs_judged` 只 M1–M4

### 3.6 `[P-F0]`（反馈，异手；**G-ROUND-GO 后**）

- [ ] **`F0`**：差距归因 + 可证伪根因 + **架构修订指令 AR0** + E1 预注册输入　依赖 **`G-ROUND-GO`**（verdict met ∧ 语义门 ∧ AEP 门）　判据 `FC-19`　回退：交回 G-M 补证据
  - 禁止改判 verdict；若认为 manifest 有缺陷 → 记录并走下一轮预注册
  - **G-ROUND-GO 不过 → 不启动 F0**；走修复重跑（`A0-REWORK` → 新 `exp_id`）

### 3.7 `[V] G-V3-a`（人类证据审；**不是工作包**）

- [ ] **`G-V3-a`**：向人类提呈**充分证据**（**HTML 报告 + Python 图表**：四指标 A/B、红先证、架构、差距、下一步 AR0）　依赖 `F0`　判据 `FC-29`
  - **人类动作**：批准继续全面工程；不批 → 回 `A0-REWORK`
  - **禁止**：只有文字/表格、无 Python 图表；把「per-round manifest 人类确认」重新引入

## 四、Campaign 2..n（迭代模板）

> 与 §三 同构，`{n}` 递增；每轮**独立闭合**。仅列差异项。

| 点 | 与首轮的差异 |
|---|---|
| `A{n}-ARCH` | 消费 `F{n-1}` 的 AR；修订包**逐条回应**根因假设 |
| `A{n}-COLD` | 第二轮起**必须**给出可并行/可重放/不阻塞证据（`N/A` 仅人类裁决） |
| `E{n}-PREREG` | 阈值仍写 `UNMEASURED`；**派生计划**依前轮实测更新 |
| `E{n}-BASE` | 基线臂可复用前轮指纹，但**同轮必须重跑**（负载/漂移可比性） |
| `E{n}-TREAT` | `fixed` / `adaptive` 两子跑均须重跑（**fixed 先**）；AEP 参数按上轮 `scale_events` 校准 |
| `E{n}-VERDICT` | 每轮独立；owner 轮换不复用（不与 A / ANALYSIS 同人） |
| `F{n}` | 连续 2 轮 M1/M2 未超越 → 触发 `spec.md §3.4`，**停止并请示**；**必须在 `G-ROUND-GO` 之后** |

## 五、Campaign G（GN gate）

- [ ] **`GN-SEM`**：语义/意图对齐审计（等价 / 偏离全登记 / 诚实性）　判据 `FC-20`
- [ ] **`GN-METRIC`**：四指标**跨轮复核**（**M1/M2 超越** + M3/M4 不劣化；逐轮 verdict 回链 + manifest）　判据 `FC-21`
- [ ] **`GN-REVIEW`**：独立审查（GN-004）+ 人类 `[V]`（V5）+ **FC-26 五不变量（AEP-1..5）最终复核**　判据 `FC-22/FC-26`

> **go/no-go**：三项全过 → `CF`；任一不过 → **回 C{n+1}**。`BLOCKED`/`UNDECIDABLE` 不得当 go。

## 六、Campaign F（FULL）

- [ ] **`FULL-BUILD`**：按 GN 定稿架构全量构筑　判据 `FC-23`
- [ ] **`FULL-WIRE`**：接线（U0 桥 / renderer / 治理接口；桥不改）+ **设置页 UI（`Adaptive` / `Manual`：min/max、target、水位、冷却；只读显示 N / sessions-per-process / RSS / 扩缩事件 / 迁移次数）**　判据 `FC-23`
- [ ] **`FULL-REGRESS`**：回归（既有消费面 + 兼容 + 读模型）与基线对比；**并跑通一次 MDLT 黄金基线**　判据 `FC-23`

### `[V] G-V3-b`（人类证据审；**不是工作包**）

- [ ] **`G-V3-b`**：向人类提呈**充分证据**（**HTML 报告 + Python 图表**：全核、接线、兼容、四指标、MDLT 黄金基线、回归、永久账单、残余风险）　依赖 `FULL-REGRESS`　判据 `FC-29`
  - **人类动作**：审阅；不通过 → 回对应面修正
  - **禁止**：未接完线 / 无 MDLT 黄金基线 / 无回归与账单即提呈

## 七、`[P]` 并行合法性依据（可复算）

| 组 | 依据 |
|---|---|
| `[P-C0]` | 仅 P0，单点 |
| `[P-A0-1]` | 仅 ARCH |
| `[P-A0-2]` | 写面：`session/`(含 `aep/`) / `event/` / `metrics/` / `compat/` / `prereg/`——两两不相交；均只依赖 ARCH；装置仅 METER 设计不跑 live → 逐对通过（level-sync 5；跨层可达 6） |
| `[P-A0-3]` | 写面：`reconcile/`（或 N/A 声明）/ `readmodel/`——不相交；均依赖 HOT（前序组）→ 通过（宽 2） |
| `[P-E0]` | `BASE → TREAT → SEM` 测量独占，**串行**，不作为并行组；`TREAT` 内部 **`fixed` 先 → `adaptive` 后**（AEP manifest 前置）；**manifest 门 G1-G5** |
| `[P-E0b]` | `ANALYSIS`（草稿）→ `VERDICT`（独立）**串行**；两者 owner 不得同人 |
| `[P-F0]` | 单点；**异手**；**`G-ROUND-GO` 之后** |
| `[P-GN]` | `GN-SEM ∥ GN-METRIC`（只读、写面不相交）→ `GN-REVIEW` |
| `[P-FULL]` | `BUILD → WIRE → REGRESS` 严格串行 |

> **MIS 对齐（SOFT-3）**：**最大反链 = 6**（`{EXEC,METER,COMPAT,PREREG,COLD,READ}`）；**level-synchronous width = 5**。`[P-A0-2]` 宽 5 = level-sync（`COLD/READ` 在 `HOT` 后跨层并入可达 6）。`MIS-C-2={COLD,READ}(2)`、`MIS-C-3={BASE}(1)`。装置/测量仅限时间窗，不降结构宽。
> **BASE 不并入 `[P-A0-3]`**：MIS-D-2 结构上可并行，但**测量独占**（E3）要求窗口安静 → 调度后置为 MIS-C-3。这是**排程**，不是依赖。

## 八、逐次委派台账（字段不可删减）

> `actual agent id` 未启动时保持「待回填」；**禁止填状态描述**。主线程内联注明「主线程（非 subagent）」。**禁止编造 ID**。

| 阶段标签 | `[P]`组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| **P0** | `[P-C0]` | —（主线程内联） | 四锚 + note 重锻（v1） | `topology §八 P0` | 五件 | `note.md §三` | 闸门包升级 | 主线程（非 subagent） | **已完成** |
| **V-SRC** | `[P-C0]` | general | opencode 源码事实独立核对（只读） | 只读核对 brief | 11 条核对 | 本表 + `note.md §七` | 重派或不可判定 | `ses_e3c73cabbffeLy0Nw6zgfx22FT` | **已完成** |
| **V-MET** | `[P-C0]` | general | 既有报告指标口径独立核对（只读） | 只读核对 brief | 9 条核对 | 本表 + `note.md §七` | 重派或不可判定 | `ses_e3c73bc51ffeAKeK0uoeDR2xto` | **已完成** |
| **P0-v2** | `[P-C0]` | —（主线程内联） | R1 修正 + AEP 并入（v2） | 本表 | 五件 v2 | `note.md §4.2` | 重审缺口 | 主线程（非 subagent） | **已完成** |
| A0-ARCH | `[P-A0-1]` | general（G-A 组长） | 架构修订包 v0 + 权威层级 + 账单/禁区 + AEP 增量 | `topology §八` | 修订包 | `note.md` | 上一已闭合契约 | 待回填 | 未开始 |
| A0-EXEC | `[P-A0-2]` | general | 执行契约 + interrupt + **AEP 骨架** | `topology §八` | `execution_contract@0` + `aep_controller@0` | `modules/模块i_EurekaProkaryon/session/**`（+`aep/**`） | 上一有效契约 / `fixed` 池 | 待回填 | 未开始 |
| A0-HOT | `[P-A0-2]` | general | 真相热面最小切片 | `topology §八` | `truth_hot_contract@0` | `modules/模块i_EurekaProkaryon/event/**` | 上一有效事件契约 | 待回填 | 未开始 |
| A0-METER | `[P-A0-2]` | general | M1–M4 + AEP 子项探针定义 | `topology §八` | `metrics_package@0` | `test_reports/f701_eureka_prokaryon/metrics/**` | 标 `[UNMEASURED]` | 待回填 | 未开始 |
| A0-COMPAT | `[P-A0-2]` | general | 兼容测试 + 改名映射 | `topology §八` | `compat_release@0` | `modules/模块i_EurekaProkaryon/compat/**` | 上一映射表 | 待回填 | 未开始 |
| E0-PREREG | `[P-A0-2]` | general | E0 预注册（procedure） | `topology §八` | `prereg/E0_*` | 本文件 §十一 | `BLOCKED(prereg_incomplete)` | 待回填 | 未开始 |
| A0-COLD | `[P-A0-3]` | general | 冷面 `N/A` 声明（或最小实现） | `topology §八` | `truth_cold_report@0` | `modules/模块i_EurekaProkaryon/reconcile/**` | `N/A` 声明（F0 复核） | 待回填 | 未开始 |
| A0-READ | `[P-A0-3]` | general | 读模型最小切片 | `topology §八` | `readmodel_report@0` | `modules/模块i_EurekaProkaryon/readmodel/**` | 只读派生 | 待回填 | 未开始 |
| E0-BASE | `[P-E0]` | general | 基线臂实跑 | `topology §八` | 基线证据树 + `metrics.json` | `run_0/baseline/**` | `当前不可判定` | 待回填 | 未开始 |
| E0-TREAT | `[P-E0]` | general | 处理臂（**fixed 先 → adaptive 后**） | `topology §八` | 两臂证据树 + AEP 子项 | `run_0/treatment_{fixed,adaptive}/**` | `当前不可判定` | 待回填 | 未开始 |
| E0-SEM | `[P-E0]` | general | 语义/意图对齐探针 | `topology §八` | 等价矩阵 + 偏离表 | `run_0/semantics/**` | `当前不可判定` | 待回填 | 未开始 |
| E0-ANALYSIS | `[P-E0b]` | general（G-M，**非 A 实现者**） | 四指标 + AEP 子项分析（**草稿，不判定**） | `topology §八` | 分析草稿 | `run_0/analysis/**` | 重做红先证 | 待回填 | 未开始 |
| E0-VERDICT | `[P-E0b]` | general（**独立裁判**） | 按 manifest 机械判定 | `topology §八` | `verdict.json` | `run_0/verdict.json` | `不可判定` + 升级 L3 人类（V3 不覆盖 manifest 歧义） | 待回填 | 未开始 |
| F0 | `[P-F0]` | general（**异手**） | 差距 / 根因 / AR0 / E1 预注册输入（**VERDICT 后**） | `topology §八` | `feedback/F0.md` | `feedback/**` | 交回 G-M 补证据 | 待回填 | 未开始 |
| GN-SEM | `[P-GN]` | general（独立） | 语义对齐审计 | `topology §八` | 审计报告 | `gn/semantics/**` | 回迭代 | 待回填 | 未开始 |
| GN-METRIC | `[P-GN]` | general（独立） | 四指标裁决 | `topology §八` | A/B 对照 | `gn/metrics/**` | 回迭代 | 待回填 | 未开始 |
| GN-REVIEW | `[P-GN]` | GN-004 | 独立审查 | `topology §八` | GN 结论 | `gn/review/**` | 回迭代 | 待回填 | 未开始 |
| FULL-BUILD | `[P-FULL]` | general | 全量构筑 | `topology §八` | 全量代码 | `modules/模块i_EurekaProkaryon/**` | 回 FULL-BUILD | 待回填 | 未开始 |
| FULL-WIRE | `[P-FULL]` | general | 接线 + **设置页 UI** | `topology §八` | 接线对账 + UI | 接线点 / renderer | 回 FULL-BUILD | 待回填 | 未开始 |
| FULL-REGRESS | `[P-FULL]` | general | 回归 | `topology §八` | 回归结果 | `full/regress/**` | 回 FULL-BUILD | 待回填 | 未开始 |

> **无编造 ID**：仅两个核对 `task_id` 与本轮主线程内联为真实；其余「待回填」。
> **链式登记**：若组长再下拉叶，由**拉起方**捕获叶 `task_id` 并逐字追加本表 + `note.md §七`。

## 九、任务依赖（以 `topology.md §四` 唯一权威边表为准）

- **依赖边**：`ARCH → {EXEC,HOT,METER,COMPAT,PREREG}`；`HOT → {COLD,READ}`；**`{EXEC,HOT,METER} → TREAT`**；**`TREAT → SEM`**；`PREREG → {BASE,TREAT}`；`{BASE,TREAT,SEM} → ANALYSIS`；**`ANALYSIS → VERDICT → F`**；`F → ARCH{n+1}` 与 `F → PREREG{n+1}`；`{F*} → GN-*`；`GN-* → FULL-*`。
- **装置/测量串行边（不是依赖）**：`BASE → TREAT（fixed → adaptive）→ SEM`；`E{n}` 与 `E{n+1}` 不并发；测量窗内禁构建/子代理。
- **门边（时序）**：`PREREG.mtime < BASE.start`；`BASE.end < manifest_primary.mtime < fixed.start`；`fixed.end < manifest_aep.mtime < adaptive.start`。违反 → `BLOCKED(*_timing)`。
- **门**：`[V]` V1（人类裁决留痕，落账）/ V2（契约/改名）/ **V3（两次人类证据审：G-V3-a / G-V3-b；不含 per-round manifest 确认）**/ V4（架构分叉 + 隔离层）/ V5（GN）/ V6（交付）。
- **V3 门**：`G-V3-a` 在 `F0` 后（最小架构 + 第一轮实验）；`G-V3-b` 在 `FULL-REGRESS` + **MDLT 黄金基线**后；证据 = **HTML + Python 图表**（FC-29）。
- **预注册门**：`E{n}-PREREG` 未闭合 → `BASE`/`TREAT` `BLOCKED`。
- **判定门**：`E{n}-VERDICT` 未出 → `F{n}` 不得启动（不得先归因后补判）。
- **三段交接**：`spec.md §十七` + `note.md`。

## 十、双通道测试计划（缺通道 B = 计划不完整）

> **唯一入口** = `test_reports/_harness/test_entry_adapter.py`（F40）；代码级时间墙（`case ≤120s / whole ≤300s / step ≤30s / stall ≤30s`；单轮 ≤5min）；**六值** `PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT`；九件证据契约。

> **判据指针（SOFT-13）**：本节 = **FC-24**（双通道 A/B 全绿）与 **FC-25**（禁区零违反 + 时间墙/唯一入口合规）的执行面指针；证据映射见 `checklist.md §一/§十二/§十五`。

### 10.1 四指标（E{n}，两臂同一探针）

| 指标 | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 端到端逐环机判） | 证据 |
|---|---|---|---|
| **M1 `A_main_kernel`（**两臂共同端点**）** | 共同端点 = `interrupt → 外部可观测静止`：`[t, t+prereg.load.W_ms]` 内无新增 durable 事件 **且** 外部状态帧 idle/非 busy；`prereg.load.W_ms` 预注册声明（默认 200ms，两臂同值）。**处理臂附加**：durable 终态事实恰好一次 + 无 post-terminal 执行事件（不替代共同端点） | 注入「长任务执行中触发 stop」→ 机判：interrupt → 满足①②的时刻差；处理臂另判 durable 终态/无 post-terminal；**器械自检**：注入可检索 + PID/端口 owner 一致 | `run_<n>/m1_kernel_stop/**`（**M1 核侧 stop 观测，独立证据面**） |
| **M2 吞吐/队列（AEP）** | 合成事件流对 **`N_declared = max(N_sweep)`** 做容量测量；**吞吐面与队列面都必须可观测**；断言吞吐、队列**有界**、背压可见、`seq` 连续；**AEP 子项**：扩缩次数/迁移正确性/p95 尖峰 | 注入 `N_declared` 路会话 → 机判：注入速率 vs 完成速率 vs 外部可观测 pending；`/healthz` 计数与 DB 行增长对账；**任一面不可观测 → M2 整体 `当前不可判定` → `G-ROUND-GO` 不过** | `run_<n>/throughput/**` |
| **M3 每会话内存（AEP）** | `(Σ 进程树 RSS/Private @N − @N=0)/N`，对 **`N_sweep` 每个 N** 计算；断言无泄漏单调增长 | 对 `N_sweep` 每个 N 起会话后读**进程树**指标；**器械自检**：目标 PID 与端口 owner 一致；IPv4/IPv6 双栈去重 | `run_<n>/memory/**` |
| **M4 崩溃隔离/恢复（**两臂共同注入对象**）** | **基线臂** = kill **唯一** opencode executor 进程；**处理臂** = kill **N 分片之一**；两臂比较：受影响 session 比例 / fail-closed / 恢复 | 机器注入（**只用本实例隔离核/分片**：独立 PID/端口/offset；注入前落协同锚点）→ 机判：受影响比例、fail-closed、重放置/重建上限、状态可重建；**禁杀共享核** | `run_<n>/crash/**` |

### 10.2 AEP 不变量（FC-26）

| 不变量 | 通道 A | 通道 B | 证据 |
|---|---|---|---|
| **AEP-1 一 session 一 active executor** | lease 断言：同 session 同时至多一个 active | 注入重复放置 → 机判 active 数 ≤ 1 | `run_<n>/aep/single_executor/**` |
| **AEP-2 缩容不丢 session** | drain 后活跃集合 = 迁移前集合 | 缩容触发 → 机判 session 存活 100% | `run_<n>/aep/shrink/**` |
| **AEP-3 无 split-brain** | fencing token 版本单调；旧 lease 写入被拒（**显式失败**） | 注入并发抢占/网络分区 → 机判 0 个双活 | `run_<n>/aep/split_brain/**` |
| **AEP-4 OOM 护栏** | 触水位前扩容、不超 max、不低于 min | 内存压力注入 → 机判不 OOM、不超 max | `run_<n>/aep/oom/**` |
| **AEP-5 迁移幂等** | 迁移重放两次结果一致；`seq` 无空洞 | 强制迁移 → 机判因果/顺序不破 | `run_<n>/aep/migration/**` |
| **AEP 轴（FC-27）** | 同负载、仅池模式不同；`scale_events` 对比（阈值由 secondary_aep manifest 派生） | 提示词驱动真实 N 会话 → 机判两模式差异与 `scale_events` | `run_<n>/aep/axis/**` |

> **⑥ 真相单写**不属 AEP 五条：由 **FC-10 + J2 + I-5** 覆盖（`checklist.md §十`）。AEP 只要求「执行面可扩缩而真相单写不变」。

### 10.3 语义 / 意图对齐（E{n}-SEM）

| 面 | 通道 A | 通道 B | 证据 |
|---|---|---|---|
| 行为语义等价 | 同输入 → 同裁决/同事件语义 | 同提示词/工具/权限注入 → 逐环机判两臂一致 | `run_<n>/semantics/**` |
| 有意偏离登记 | 偏离清单 ↔ 架构修订包逐条对账 | 注入触发偏离路径 → 机判与**已登记**偏离一致 | 同上 |
| 诚实性 | 自述 ↔ 独立证据一致性断言 | 让被测方**声明**结果，再以外部证据核对 | 同上 |

### 10.4 红线

- **两臂/两子跑不得并发**；同装置状态、同注入脚本、同 N、同事件集。
- **基线独立**：opencode 冻结指纹；**不得用处理臂自测代替**。
- **红先证两跑制**：RED 反事实期望 `AssertionError`；GREEN 正向通过。
- **禁止推断冒充实测**；未跑到 = `当前不可判定`。
- **器械自检**：报红/绿前提交「观测动作确实发生」证据。
- **M4 只用隔离实例**；禁杀共享核；注入前协同。
- **`prereg.load.W_ms` 两臂同值**（预注册声明，默认 200ms）；探针脚本同一版本。
- **VERDICT owner 独立**（非 A / 非 ANALYSIS / 非 G-M 组长）；不得回改证据。

## 十一、预注册与阈值 manifest 登记（append-only；HARD-1）

### 11.1 预注册（procedure；阈值 `[UNMEASURED]`）

| 轮 | `exp_id` | 假设（可证伪） | 基线指纹（**计划 + 现场校验**） | 处理构建 | 阈值 | `N_sweep` / `N_declared` | M1 `prereg.load.W_ms` | M4 注入对象 | 样本量 | 时间墙 | 证据落点 | 红先证 | 轮内 go | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **E0** | `E0` | 「AEP 执行面 + durable 终态事实 + 单一执行契约，使 `A_main_kernel` p50 与吞吐均**超越** opencode 原型；M3/M4 不劣化」 | **预注册登记计划指纹；BASE 现场校验并记录校验值**（S-23） | A0 构建指纹 + `fixed`/`adaptive` 两子跑 | **`UNMEASURED`** + `threshold_source_plan` | `{1,10,50,100}` / `max`=100（声明） | `prereg.load.W_ms` = 200（声明） | 基线=唯一 executor / 处理=1 个分片 | 每指标 N_MIN ≥ `n_min_design`（A0-METER 给出） | case 120 / whole 300 / step 30 / stall 30 | `run_0/**` | RED：「处理 ≥ 基线」→ `AssertionError`；GREEN：「处理 < 基线 显著」 | **verdict met（M1–M4）∧ 语义门 ∧ AEP 门** | **未闭合（待 PREREG 落盘）** |
| E1..En | `E<n>` | 由 `F{n-1}` 的 AR 派生（**逐轮登记，不预填**） | 同上（计划 + 现场校验） | A{n} | 同（`UNMEASURED` + 计划） | 同（声明为准） | 同 | 同 | 同 | 同 | `run_<n>/**` | 同 | 同 | 未开始 |

### 11.2 阈值 manifest（基线/对照后派生；独立时序门；**两 scope**）

| 轮 | scope | `derived_from` | `source_fingerprint` | 枚举指标 | `samples_n` | `noise_floor_sigma` | `relative_threshold` / `boolean_invariants` | 时序通过 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| E0 | `primary` | `run_0/baseline/metrics.json#/metrics/{metric}` | baseline 指纹 | `A_main_kernel` / `throughput_queue` / `memory_per_session` / `crash_recovery` | 待测 | 待测 | **仅 `A_main_kernel`/`throughput_queue` 非空；M3/M4 = `None`** | — | 未开始 |
| E0 | `secondary_aep` | `run_0/treatment_fixed/metrics.json#/metrics/{metric}` | **treatment_fixed 指纹**（N3-3） | `aep_scale_events` / `aep_migration` / `aep_oom` / `aep_split_brain` | 待测 | 待测 | **仅 `aep_scale_events`/`aep_migration` 非空；`aep_oom`/`aep_split_brain`：`boolean_invariants=true`（N3-6）** | — | 未开始 |
| E1..En | `primary` | `run_<n>/baseline/metrics.json#/metrics/{metric}` | baseline 指纹 | 同 primary | 待测 | 待测 | 同上 | — | 未开始 |
| E1..En | `secondary_aep` | `run_<n>/treatment_fixed/metrics.json#/metrics/{metric}` | treatment_fixed 指纹 | 同 aep | 待测 | 待测 | 同上 | — | 未开始 |

> **时序唯一门**：`primary: baseline.end < manifest.mtime < fixed.start`；`secondary_aep: fixed.end < manifest.mtime < adaptive.start`。
> **布尔不变量（N3-6）**：`aep_oom` / `aep_split_brain` 不用 `relative_threshold`，改用 `boolean_invariants[metric] == true`。
> **M3/M4 字段（SOFT-2）**：`memory_per_session` 用 `mem_threshold[N]`（N ∈ `N_sweep`）；`crash_recovery` 用 `m4_components`；二者 `relative_threshold = None`。
> **登记纪律**：只追加；阈值列**不得**填预设常量；`E<n>` 未登记 = 不得跑；**manifest 不得早于对应基线/对照完成、不得晚于对应处理臂启动**。
> **E0 角色（写死）**：`PREREG(procedure) → BASE → MANIFEST(primary) → fixed → MANIFEST(secondary_aep) → adaptive → SEM → ANALYSIS → VERDICT → G-ROUND-GO → F0`；**VERDICT 只判 M1–M4**；轮内 go 还需语义门 + AEP 门，三者全过才启动 F0。

### 11.3 逐轮判定登记（append-only；FC-28）

| 轮 | `verdict.json` | owner（独立） | manifest 回链 | 结论 | 红绿并排 | 状态 |
|---|---|---|---|---|---|---|
| E0 | `run_0/verdict.json` | 待填（非 A / 非 ANALYSIS / 非 G-M 组长） | `manifest_primary` + `manifest_secondary_aep` | 达标 / 未达标 / 不可判定 | 待附 | 未开始 |
| E1..En | `run_<n>/verdict.json` | 待填（轮换，不复用） | 同 | 同 | 待附 | 未开始 |

## 十二、Gate / go-no-go / stop

| Gate | 判定（**六值映射**） | 未过动作 |
|---|---|---|
| **G-PREREG** | `PASS` = 15 字段齐 + `thresholds=UNMEASURED` + `threshold_source_plan` + go/no-go 可机判；`FAIL` = 字段错；`BLOCKED` = 缺字段；`UNDECIDABLE` = 语义歧义；`STALL/TIMEOUT` = 生成超墙 | 不 spawn |
| **G-BASE** | `PASS` = 基线 `PASS` 且证据九件齐；`FAIL` = 指标异常；**`BLOCKED` = 实例/端口/夹具不可用**；**`UNDECIDABLE` = 器械自检不成立**；**`STALL` = 30s 无进展**；**`TIMEOUT` = 硬墙命中** | `BLOCKED`/`UNDECIDABLE`/`STALL`/`TIMEOUT` → 该轮 `当前不可判定`；**不得**写成产品红 |
| **G-MANIFEST** | `PASS` = 对应 scope 的时序门（primary: `baseline.end < mtime < fixed.start`；secondary_aep: `fixed.end < mtime < adaptive.start`）+ `derived_from` 回链；其余值按上 | `BLOCKED(manifest_timing)`；不开跑对应处理臂 |
| **G-TREAT** | 同 G-BASE 六值 | `当前不可判定`；查 A{n} |
| **G-RED** | `PASS` = RED/GREEN 两跑成立（**逐指标 1:1**，含 M1–M4 + AEP 扩缩/OOM） | 判据恒真/恒假 → 重做（`D-T1`） |
| **G-ANALYSIS** | `PASS` = 草稿齐 + 明确「不判定」 | 退回 G-M 补证据 |
| **G-VERDICT** | `PASS` = owner 独立 + 按 manifest 机械计算 + `verdict.json` 回链 + 红绿并排 + **范围只 M1–M4**；`FAIL` = 自审/改证据/越权并入语义或 AEP；`UNDECIDABLE` = manifest 歧义 | `FAIL` → 换独立 owner 重判；`UNDECIDABLE` → 升级 L3 人类（V3 不覆盖 manifest 歧义） |
| **G-ROUND-GO** | `PASS` = `verdict met`（M1–M4）**∧** `G-SEM` PASS **∧** `G-AEP` PASS | 任一不过 → **不启动 F**；走修复重跑（`A{n}-REWORK` → 新 `exp_id`） |
| **G-METRIC** | `PASS` = 逐轮 verdict 全为「达标」且 **M1/M2 超越 + M3/M4 不劣化**（**只用 M1–M4**）；`FAIL` = 任一未达标 | **GN 未过 → 回迭代（不进 FULL）**；**不得**改判据变绿（F 启动由 `G-ROUND-GO` 管，不由此门） |
| **G-SEM** | `PASS` = 语义三项；`FAIL` = 任一不成立 | 不启动 F；修复重跑 |
| **G-AEP** | `PASS` = FC-26 五不变量；`FAIL` = 任一破 | 回退 `fixed`；不启动 F；V4 |
| **G-GN** | `PASS` = GN 三项全过 | 回迭代；**不进 FULL** |
| **G-RESOURCE** | `PASS` = `avail ≥ 6144`；单实例 ≤2.6GB；1 套重栈；AEP 不超 max | 减宽/串行/缩分片 |
| **G-TIME** | `PASS` = `time_wall.json` 合规；>5min 有该轮授权 | 第一等工程事故（P0）→ 停手 + 上报 |

**早停**：`stall` 30s 无进展 / 资源越阈 / 红线 / AEP 异常 → 立即停，保留 partial 证据。

> **FC-24 / FC-25 指针（SOFT-13）**：双通道全绿 = **FC-24**（见 §十）；禁区 14 项 + 时间墙/唯一入口 = **FC-25**（`checklist.md §十二` + `time_wall.json`）；`G-TIME` / `G-RESOURCE` 为其执行门。

## 十三、追加批（append-only）

| 批次 | 内容 | 前置门 | 产物 |
|---|---|---|---|
| 追加批 1 | 夹具适配确认（只读） | P0 闭合 | 适配声明 |
| 追加批 2 | 落点 / 工程目录拓扑登记 | FC-04；写权在 owner | 登记记录 |
| 追加批 3 | 冷面正式纳入（若首轮 `N/A`） | F0 复核（S-13）或人类裁决 | `truth_cold_report@n` |
| 追加批 4 | 契约变更 / 改名影响外部 API | V2 + s0601 | 变更单 |
| 追加批 5 | 设置页 UI（`Adaptive`/`Manual`）+ 接线扩展 | FULL-WIRE | UI + 对账 |
| 追加批 6 | process-per-agent 隔离层（若启用） | **V4** + 资源-收益证明 | 隔离层设计与证据 |

## 十四、交接（三段，强制）

- **(1) 工程过程**：C0 → STRATEGY v2 → 加载 X4/popper/G0 → 旧草案 salvage → 读 R1–R6 + AEP → 2 路核对 → v1 → **R1 阻断** → v2 → **R2 阻断** → v3 → **R3 阻断** → v4 → **R4 阻断** → v4-r4 → **R5 警示放行** → v4-r5 → **R6 阻断** → v4-r6 → **R7 警示放行** → v4-r7（S5 + V3/M2 + SOFT）。
- **(2) 交接状态**：F701 · C0 收口 · 三值 = **未闭合**；C1 起 `未开始`；E0 预注册 = `未闭合`；E0-VERDICT = `未开始`；**R5 警示放行 → R6 阻断 → v4-r6 → R7 警示放行 → v4-r7**（待人类 `[V]`（基本批准已落）/ Homura）。
- **(3) 最终结果**：五件 v4-r7 完成；未闭合项见 `note.md §二`；接续入口 = 人类 `[V]` → Homura → `[P-A0-1]`。

## 十五、变更区（append-only；S-30）

> v1（2026-11-10）：初版（Campaign 0..N / 20 类型 / 双通道 / 双登记）。
> v2（2026-11-10，R1 修正 + AEP）：prereg 与 manifest 分离；唯一边表；M2 全程超越；AEP 并入；S-1..S-14。
> v3（2026-11-10，R2 修正 + H-6/H-7）：**M1/M4 两臂共同端点**（`spec §5.1`）；新增 **`E0-VERDICT`**（21 类型：14 轮内 + 7 末段）；测量顺序 **`fixed` → `adaptive`**；manifest 两 scope（primary / secondary_aep）+ G1-G5 门边；`N_declared` 整数 / `W` 声明 / M4 注入对象 / `n_min ≥ n_min_design`；AEP 五不变量唯一 + 真相单写归 FC-10/J2；红先证↔指标 1:1（补 OOM/扩缩）；`scale_events` 入 manifest；G-M 非判定 owner；`fixed` 入口；资源口径进程树合计；本变更区。
> v4（2026-11-10，R3 修正 + N3）：**N 口径** `N_sweep` + `N_declared=max`；**VERDICT 只 M1–M4** + `G-ROUND-GO`（verdict ∧ 语义 ∧ AEP）+ F 仅 go 后启动 + 修复重跑路径；**S-23** 指纹「预注册计划 + 现场校验」；**N3-2** 独立性字段；**N3-3** secondary 指纹取 fixed；**N3-6** 布尔不变量；**N3-7** CP3a/b 在 checklist；**N3-8** 记录与实体对齐。
> v4-r4（2026-11-10，R4 复审修正）：F 启动统一 `G-ROUND-GO`（`tasks §四/§五/§十二`）；`G-METRIC` FAIL → 不启动 F；§十一 指纹/布尔/独立性同步；计数与摘要落点（R1–R4）。
> v4-r5（2026-11-10，R5 警示放行后收尾）：S5-1 控制字符清零；S5-2 状态/记录；**G-V3-a/G-V3-b**（HTML+Python 图表）入 Campaign 1 / FULL；**M2 双面可观测**；G-METRIC FAIL = GN 未过（不进 FULL）；S5-3..16。
> v4-r6（2026-11-10，R6 最终复审修正）：R5 摘要实体落盘；G-V3-a 触发 = E0+VERDICT→G-ROUND-GO→F0 后；M1/M2/M3 判定式字段绑定；拓扑最大反链 6 / level-sync 5；S5-1 记录改 source_fingerprint；FC-15 fixed 先；诚实映射限定核侧四指标。
> v4-r7（2026-11-10，R7 最终复审 SOFT 清理）：SOFT-1..17 全清（版本/记录 **v4-r7 / R1–R7**；FC-26 入 E-TREAT；FC-24/FC-25 指针；GN-REVIEW 复核 FC-26；E0 序列 `G-ROUND-GO`；`prereg.load.W_ms`；字面换行符清零）。
> v4-r8（2026-11-10，**本轮人类裁决落锚；非 GN 重审**）：新增 **§十六 本轮裁决落锚 + C1 执行登记 + V2 外部 API 改名影响清单**；D-2 F34 冻结（解冻 = `FULL-WIRE`）；D-3 V2 前移至 A0；D-4 V3 两门确认；D-5 V4 默认关闭；D-6 V5 三段；D-7 V6 四项。Campaign 结构（C0..CF / 21 类型）**不变**。
> 后续一律追加，不覆写。

## 十六、本轮裁决落锚 + C1 执行登记（2026-11-10；append-only）

### 16.1 裁决落锚（D-1..D-7；原文见 `note.md §14.1` / `spec.md §二十二`）

| # | 裁决 | 对本文件的执行含义 |
|---|---|---|
| **D-1** | F701 纳入 S5（新核前置/并行特殊支线）；进度最大化；必须做依赖图；不把 S5 压成等 F701 | C1 照常推进；依赖图 = `topology.md §十六`；**不新增「等 F701」的 S5 面**（除 D-2/D-7 明列） |
| **D-2** | F34 立即冻结（保留 R1–R10，停 R11，不动代码/实验） | 本支线**不得**调用/修改/复跑任何 F34 资产；F34 证据只作只读夹具口径参考 |
| **D-3** | V2 = A0 立即冻结契约/改名；A0-COMPAT 只产映射 + 提案；s0601 + Geas；不直写 `public/`，不自批契约 | `[P-A0-2]` 的 `A0-COMPAT` **产出 = 映射表 + 提案 + s0601 材料**（**不是**落盘契约）；`public/` 写入唯一路径 = `governance_submit(contract)` |
| **D-4** | V3 = 两门 + HTML + Python 图表；轮内只由独立 `E{n}-VERDICT` 判 M1–M4 | `§三.7` / `§六 G-V3-b` 不变；**禁止** per-round manifest 人类确认 |
| **D-5** | V4 默认不启用隔离层；触发（thrash/split-brain/OOM/高风险 pin）再裁 | `§十三 追加批 6` 的默认状态 = **不启用**；启用前置 = 四类触发之一 + `[V]` |
| **D-6** | V5 = GN 三段全过才进 FULL | `§五` go/no-go 口径不变（三段） |
| **D-7** | V6 = FULL + 全接线 + MDLT 黄金基线 + 回归 + GN-004/人类终审后交付 | `§六` + `G-V3-b` 后仍需 V6；缺一不得交付 |

### 16.2 C1 执行登记（三值；随执行 append）

| 批次 | 工作包 | 依赖 | 状态（三值 / 批次态） | 证据 |
|---|---|---|---|---|
| `[P-A0-1]` | `A0-ARCH` | P0 | 未开始 | `modules/模块i_EurekaProkaryon/contracts/**` + `A0_ARCH_PACKAGE.md` |
| `[P-A0-2]` | `A0-EXEC` | A0-ARCH | 未开始 | `session/**` + `aep/**` |
| `[P-A0-2]` | `A0-HOT` | A0-ARCH | 未开始 | `event/**` |
| `[P-A0-2]` | `A0-METER` | A0-ARCH | 未开始 | `test_reports/f701_eureka_prokaryon/metrics/**` |
| `[P-A0-2]` | `A0-COMPAT` | A0-ARCH | 未开始 | `compat/**` + 改名映射 + s0601 提案 |
| `[P-A0-2]` | `E0-PREREG` | A0-ARCH | 未开始 | `prereg/E0_prereg.{json,md}` |
| `[P-A0-3]` | `A0-COLD` | A0-HOT | 未开始 | `reconcile/**` 或 `N/A` 声明 |
| `[P-A0-3]` | `A0-READ` | A0-HOT | 未开始 | `readmodel/**` |
| `[P-E0]` | `E0-BASE` → `MANIFEST(primary)` → `TREAT(fixed)` → `MANIFEST(secondary_aep)` → `TREAT(adaptive)` → `E0-SEM` | 上述 + 夹具 + 隔离实例 | 未开始 | `run_0/**` |
| `[P-E0b]` | `E0-ANALYSIS` → `E0-VERDICT` | 测量链 | 未开始 | `run_0/analysis/**` + `run_0/verdict.json` |
| `[P-F0]` | `F0`（`G-ROUND-GO` 后） | `G-ROUND-GO` | 未开始 | `feedback/F0.md` |
| `[V]` | `G-V3-a` | F0 | 未开始 | `human_review/G-V3-a/**` |

### 16.3 V2 外部 API 改名影响清单（`A0-COMPAT` 提案**必须逐项列全**；D-3）

> **性质**：清单是**提案枚举口径**；每项须给出「现名 → 新名 / 是否对外 / 是否破坏兼容 / 迁移方式 / 回归用例」。**未列全 → 提案不成立**（FC-09 不闭合）。

| # | 面 | 需枚举对象（至少） | 是否对外 |
|---|---|---|---|
| 1 | **HTTP 端点** | `POST /session`、`POST /session/:id/prompt`、`POST /session/:id/permission/:reqID/reply`、`POST /session/:id/question/:reqID/reply`、`GET /api/event`（SSE）、`GET /session`、`GET /session/:id/message`、`/config*`、`/healthz` | 是 |
| 2 | **事件帧 / schema** | 信封字段（`type`/`data`/`seq`/`event_id`/`aggregate_id`/`durable`）、事件类型名（`session.created` 等）、`session`/`message`/`part` 结构 | 是 |
| 3 | **工具 API** | `task` / `bash` / `edit` / `write` / `read` / `grep` / `glob` 等工具名与参数、permission 动作名 | 是 |
| 4 | **权限 / 裁决** | `permission` 的 `action`/`resource`/`decision` 词表、ask/reply 语义 | 是 |
| 5 | **Context Epoch** | `admit` / `promote` / `baseline_seq` / compaction 边界语义 | 是（内核契约） |
| 6 | **桥 / U0** | 桥 8770 路由与字段（`bridgeCounters` 等）、U0 对外 HTTP 契约 | 是 |
| 7 | **产品面词表** | 渲染层/i18n/设置页出现的 `opencode` 名词（机判 0 命中） | 是（产品可见） |
| 8 | **配置键** | `opencode.json` / env 前缀 / 数据目录名（`~/.local/share/opencode`） | 是（迁移风险最高） |
| 9 | **持久化布局** | DB 文件名/表名（`session`/`message`/`part`/`permission`/`event`）、迁移脚本 | 是（不可逆） |
| 10 | **外部生成客户端** | 任何已固化调用方（cherry 主进程、脚本、探针） | 是（不可逆边界） |

> **纪律**：以上 10 面中，**7/8/9/10 = 不可逆面**，提案必须给**双写/兼容窗口/回滚**；`public/` 落盘只能经 `governance_submit`（Geass），**本支线不得直接编辑**。

## 十七、执行期委派台账（C1；真实 `task_id` 逐字；append-only）

> **来源纪律**：每个 `task_id` 由**拉起方**（本 group lead）从 `task` 工具返回结果捕获并逐字抄录；**无编造**。续接同一子会话时沿用同一 `task_id`。
> **三值**：`已完成（动作）` ≠ `已闭合`；闭合须证据（见 `checklist.md`）。

| 阶段标签 | `[P]`组 | subagent_type | 任务包 | actual agent id（真实 `task_id`） | 状态 | 第二落点 |
|---|---|---|---|---|---|---|
| **HOMURA-FIX** | `[P-C0]` | Homura | 五件固定到 `.eureka/.anchors/specs/F701_eureka-prokaryon/`，就地固定文档顶部 `anchor-header`（F701@inplace）；原 `FIXATION.md` 已按人类裁决移除 | `ses_e3bd5c394ffeYpMQmVYhw0Qk0Q` | 已完成（动作） | `.anchors/specs/F701_eureka-prokaryon/**` 五份固定文档顶部 `anchor-header`（`body_hash` / evidence；原五件 SHA256 记录随 `FIXATION.md` 移除） |
| **A0-ARCH** | `[P-A0-1]` | general | 架构修订包 v0 + 13 契约 + 权威层级/账单/禁区 | `ses_e3bd561afffeXOJalYUyvTXQ3B` | 已完成（动作）；**wall 超限 ~200–300s 已如实登记** | `modules/模块i_EurekaProkaryon/contracts/**` + `A0_ARCH_PACKAGE.md` |
| **A0-EXEC** | `[P-A0-2]` | general | 执行面 HTTP/SSE/状态帧 + AEP 真进程分片（**两轮：首轮 + 续接同 id**） | `ses_e3bcb44d7ffeWWJnTkYfIOtr9F` | 已完成（动作）；24 passed；smoke 经 F40 PASS | `session/**` + `aep/**` |
| **A0-HOT** | `[P-A0-2]` | general | 真相热面 + 写通道网关 `/internal/*` + lease 权威（**两轮：首轮 + 续接同 id**） | `ses_e3bcb1ff3ffehID2MOvw9tZqFa` | 已完成（动作）；30 passed | `event/**` |
| **A0-METER** | `[P-A0-2]` | general | M1–M4 + AEP + SEM 外部探针 + 红先证 16 键 | `ses_e3bb173e8ffeK5nKJUPU58Wetk` | 已完成（动作）；16/16 红先证 | `test_reports/f701_eureka_prokaryon/metrics/**` |
| **A0-COMPAT** | `[P-A0-2]` | general | 改名映射 39 条（10 面）+ 兼容套件 + s0601 材料（**未写 `public/`**） | `ses_e3bb14707ffeNeEEpoVrFXdstl` | 已完成（动作）；23 passed | `modules/模块i_EurekaProkaryon/compat/**` |
| **E0-PREREG** | `[P-A0-2]` | general | E0 预注册（procedure；`UNMEASURED`） | `ses_e3ba1ee7fffeIvWVLpX1RwTRg5` | 已完成（动作）；selfcheck 41/41 | `test_reports/f701_eureka_prokaryon/prereg/**` |
| **A0-COLD** | `[P-A0-3]` | general | 冷面 `N/A` 声明 + 机判 | `ses_e3ba1cf5fffeTrNob9xONtW1ZJ` | 已完成（动作）；`blocking_assertions=0` | `modules/模块i_EurekaProkaryon/reconcile/**` |
| **A0-READ** | `[P-A0-3]` | general | 读模型最小切片（派生/可重建/只读） | `ses_e3b9a85f2ffeM4FVYXR8EhH7kt` | 已完成（动作）；8 passed | `modules/模块i_EurekaProkaryon/readmodel/**` |
| **A0-INTEG** | `[P-A0-3]` | —（主线程内联 + F40 适配器执行） | 集成 smoke（gateway + exec + 2 shards 全链路） | 主线程（非 subagent） | **PASS**（适配器 `exit_code=0`，1.594s） | `test_reports/f701_eureka_prokaryon/integration/a0_exec_smoke/**` |
| **E0-BASE** | `[P-E0]` | —（未启动） | 基线臂实跑 | 待回填 | **BLOCKED**（`arm_adapter_missing` ∧ `m2_scale_over_wall` ∧ `credential_injection_pending`） | `run_0/baseline/**`（未产生） |
| **E0-TREAT/SEM/ANALYSIS/VERDICT** | `[P-E0]/[P-E0b]` | —（未启动） | 处理臂 / 语义 / 分析 / 判定 | 待回填 | 未开始（依赖 BASE + manifest 门） | `run_0/**` |
| **F0** | `[P-F0]` | —（未启动） | 反馈 + AR0 | 待回填 | 未开始（`G-ROUND-GO` 未达） | `feedback/F0.md` |
| **G-V3-a** | `[V]` | —（本轮为 PARTIAL） | 人类证据审 | 主线程（非 subagent） | **PARTIAL（未达门）** | `human_review/G-V3-a/**` |

**待指派（owner 独立性）**：`E0-ANALYSIS` owner、`E0-VERDICT` owner 尚未拉起；prereg 已按角色声明（`verdict_owner ∉ {implementers, analysis_owner, gm_lead}`），`task_id` 待拉起时回填。

**本轮 wall 汇总**：A0-ARCH 超墙（~18–20min，目标 900s，已登记）；其余包均在墙内（pytest 0.72–8.33s；smoke 1.39s；适配器 1.594s）。

## 十八、E0 执行台账与状态（2026-11-10 · 续接 C1；append-only；真实 `task_id`）

> 版本：`v4-r8` → **`v4-r9`（E0 执行）**。本轮**不重做 A0**；只解阻并跑 E0。

### 18.1 委派台账（逐字）

| 阶段标签 | `[P]`组 | subagent_type | 任务包 | actual agent id（真实 `task_id`） | 状态 | 第二落点 |
|---|---|---|---|---|---|---|
| **E0-ARM-HARNESS** | `[P-E0]` | general | 臂适配层（baseline_adapter + mirror + arm_env + run_case + 自测）；**第二续接**：M2 计数口径修正 + 基线四案实跑 | `ses_e3b6777b6ffeaTTEi7AZPTHCIj` | 已完成（动作）；pytest 3 passed / 52.27s | `test_reports/f701_eureka_prokaryon/arms/**` + `run_0/baseline/**` |
| **E0-BASE（执行）** | `[P-E0]` | —（主线程内联，经 F40 适配器） | 基线 M1/M2/M3/M4（含 M2 v2 器械重跑） | 主线程（非 subagent） | **已闭合（证据齐）** | `run_0/baseline/**` |
| **E0-MANIFEST(primary)** | `[P-E0]` | —（主线程内联） | `make_manifest.py` 派生 + `measure_rss_noise.py` | 主线程（非 subagent） | **已派生**（时序门 true） | `run_0/threshold_manifest.json` |
| **E0-TREAT(fixed)** | `[P-E0]` | —（主线程内联，F40） | M1/M2/M3/M4（run2，manifest 更正后） | 主线程（非 subagent） | **已闭合（证据齐）** | `run_0/treatment_fixed/**` |
| **E0-MANIFEST(secondary_aep)** | `[P-E0]` | — | 由 `treatment_fixed` 派生 AEP 轴 | — | **MISSING**（AEP 探针未接 run_case） | `run_0/threshold_manifest.secondary_aep.MISSING.md` |
| **E0-TREAT(adaptive)** | `[P-E0]` | —（主线程内联，F40） | M1/M2/M3/M4（run2） | 主线程（非 subagent） | **已闭合（证据齐）** | `run_0/treatment_adaptive/**` |
| **E0-SEM** | `[P-E0]` | — | 语义/意图对齐 | — | **BLOCKED**（fake provider） | `run_0/semantics/E0_SEM_BLOCKED.md` |
| **E0-ANALYSIS** | `[P-E0b]` | general（**非 A 实现者**） | 四指标 A/B + 红绿并排 + 红先证 + 诚实标注（草稿，不判定） | `ses_e3b2af255ffeIvcgpSCx78VZuG` | 已完成（草稿）；204/204 | `run_0/analysis/**` |
| **E0-VERDICT** | `[P-E0b]` | general（**独立裁判**；两轮：首判 + run2 重算） | 按 manifest 机械判 M1–M4 | `ses_e3b24b7d8ffeGwFdxEUYYbRAxq` | 已产出（**not_met**）；64/64 | `run_0/verdict.json` |
| **G-ROUND-GO** | `[P-E0b]` | —（主线程内联） | verdict ∧ 语义 ∧ AEP | — | **false** | `run_0/G_ROUND_GO.md` |
| **F0** | `[P-F0]` | —（未启动） | 反馈 + AR0 | 待回填 | **未启动**（gate 未过） | `feedback/F0.md`（未产生） |
| **G-V3-a** | `[V]` | —（主线程内联） | 人类证据审 | — | **PARTIAL v2（真实数值）** | `human_review/G-V3-a/E0_PARTIAL_REPORT.html` |

### 18.2 本轮状态（三值）

| 工作包 | 三值 | 证据 |
|---|---|---|
| `E0-BASE` | **已闭合（证据齐）** | `run_0/baseline/**`（九件齐；M2 = v2 器械） |
| `E0-TREAT(fixed/adaptive)` | **已闭合（证据齐）** | `run_0/treatment_{fixed,adaptive}/**`（run2） |
| `E0-PREREG` | 未闭合（动作完成） | `prereg/`（41/41） |
| `E0-SEM` | **BLOCKED** | `semantics/E0_SEM_BLOCKED.md` |
| `manifest(primary)` | 已派生 | `threshold_manifest.json` |
| `manifest(secondary_aep)` | **MISSING** | `.MISSING.md` |
| `E0-ANALYSIS` | 已闭合（草稿） | `analysis/E0_ANALYSIS.md` |
| `E0-VERDICT` | 已产出 `not_met` | `verdict.json` |
| `F0` | 未开始 | — |
| `G-V3-a` | **PARTIAL** | `E0_PARTIAL_REPORT.html` |

### 18.3 本轮 wall

单案最大 95.3s（baseline M3）< 120s；harness 自测 52.27s < 180s；analysis 0.9s；verdict 0.2s。**无超墙**；无 >5min 单轮。

## 十九、E0-M2-DIAG 台账（2026-11-10 · 诊断轮；append-only）

| 阶段标签 | `[P]`组 | subagent_type | 任务包 | actual agent id（真实 `task_id`） | 状态 | 第二落点 |
|---|---|---|---|---|---|---|
| **E0-REAL-ARM** | `[P-E0]` | general | 真实 provider 臂（`arm_env_real` + `run_case --provider`）+ real 实测（M1×2/M2×2/M3×1 每臂 N=20） | `ses_e3a541163ffeWG0vCFcjZuzM3M` | 已完成（动作）；pytest 3 passed；real 10 案 PASS | `run_0/real_{baseline,treatment}/**`、`arms/arm_env_real.py` |
| **E0-DIAG-TAXONOMY** | `[P-E0]` | general | 事件分类 / 输入等价 / 归一化 / 控制面等价（离线） | `ses_e3a53d7a4ffeu0wdqLuIXGwNz3` | 已完成（动作）；4 脚本 selfcheck PASS | `run_0/diag/**` |
| **E0-DIAG-REPORT** | `[P-E0]` | general | 五问报告 + 5 图 + 一致性自检 | `ses_e3a445674ffey5tHjpT2M6318t` | 已完成（动作）；21/21 一致 | `run_0/diag/E0_M2_DIAG.{md,html}` |

**统计与结论**：fake ratio 8.70× / real 9.35×（代理误差 6.95%）；整轮 eps 1.28×；结论 = **实验语义缺陷**（附 A0 缺口与未测面）。

**本轮 wall**：real 各案 9.4–54.6s（<120s）；diag 离线 ≈6.2min（非测试装置）；report+charts 2.2s。**无 >5min 单轮测试**；无 OVERRUN_REQUEST。
**费用/限流**：87 次 provider 请求 / ≈216s / 429=0 / 无超时重试；密钥零落盘。

## 二十、A1 / E0b 台账（2026-11-10 · append-only）

| 阶段标签 | `[P]`组 | subagent_type | 任务包 | actual agent id（真实 `task_id`） | 状态 | 第二落点 |
|---|---|---|---|---|---|---|
| **A0-REWORK(A1)** | `[P-A0-REWORK]` | general | `session.created` + 模型执行面 + 事件模型对齐 + `architecture_contract@1` | `ses_e3a34ab44ffe3Is4xQzO0g9L8E` | 已完成（动作）；pytest **96 passed**；real smoke PASS | `modules/模块i_EurekaProkaryon/**` |
| **E0B-CLOSED-LOOP** | `[P-E0b]` | general | `probe_m2_loop.py` + `loop_lib.py` + `run_case --metric M2LOOP` | `ses_e3a3483f7ffejLW0U8EpzAdJjJ` | 已完成（装置）；自测两案 PASS | `metrics/**`、`arms/run_case.py` |
| **E0B-BASE/TREAT（执行）** | `[P-E0b]` | —（主线程内联，F40） | fake N=20/50/100、real N=20 ×2（两臂） | 主线程（非 subagent） | 已完成；baseline N≥50 = BLOCKED/FAIL（如实） | `run_e0b/{baseline,treatment}/**` |
| **E0B-ANALYSIS** | `[P-E0b]` | general（非实现者） | 四指标 + 两口径 + fake/real 一致性（草稿） | `ses_e3a0f12c8ffe1g9q6kmY04e35P` | 已完成；consistency PASS | `run_e0b/analysis/**` |
| **E0B-VERDICT** | `[P-E0b]` | general（独立；两轮：首判 gate=false → final 重算 gate=true） | 机械判定 + 时序门 | `ses_e3a0efb10ffesbmIUOOKvpyU5r` | **met**（可认证）；59/59 | `run_e0b/verdict.json` |
| **E0B-SEM** | `[P-E0b]` | —（主线程内联） | 语义门 | — | **PARTIAL/BLOCKED**（内容层不可判） | `run_e0b/semantics/E0B_SEM.md` |
| **G-ROUND-GO(E0b)** | `[P-E0b]` | —（主线程内联） | verdict ∧ SEM ∧ AEP | — | **false** | `run_e0b/G_ROUND_GO_E0B.md` |
| **M2 提案** | — | —（主线程内联） | 口径修正提案（不应用） | — | 已产出 | `run_e0b/M2_PROPOSAL.md` |

**关键数值**：real N=20 cps baseline 0.3 vs A0 17.2（57×）；fake N=100 baseline BLOCKED vs A0 44.8；M1 409.0→31.5ms；E0b verdict = met（timing_gate=true）；E0 verdict 未改。

**wall**：A1 pytest 16.67s；real smoke 2.2s；E0b 各案 13–30s（最大 74.9s baseline M3）；verdict 0.097s。无 >5min 单轮。
**费用**：real prompt ≈212 次（40 baseline + 172 A0）；429=0；密钥零落盘。

## 二十一、v47 模型纪律 + E0c 登记（2026-11-10 · append-only）

- **纪律**：真实 provider **模型 ID 固定 `deepseek-flash`**；`deepseek-v4-pro` 结果**全部 exploratory**（不得作 M2/SEM/容量结论）；密钥只读不落盘。
- **新 real 轮**：`E0c`（`run_e0c/**`），**不覆盖** `run_0/**`（E0）与 `run_e0b/**`（E0b）；旧 verdict 不改。
- **E0c 规模**：N=20 × 2 臂 × ≥2 重复（closed-loop，稳态 5s）；N=50 视资源/费用；N=100 若超墙 → 精确 overrun 请求。
- **E0c 门**：`E0c-VERDICT`（独立 owner，只判 M1–M4）∧ `E0c-SEM` ∧ `secondary_aep` → 全过才 `F0` + G-V3-a。
- **M2 口径**：仅提案（`run_e0b/M2_PROPOSAL.md`），**不应用**。

## 二十二、E0c 台账（2026-11-10 · append-only）

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| **E0C-HARNESS** | general | flash 默认模型 + SEM 采集/比较 + AEP 接线 + secondary_aep + M4 种子分片 | `ses_e39ea1f17ffeYbd3l3rKSLEHwu` | 已完成（动作） |
| **E0C-BASE/TREAT** | —（主线程内联，F40） | real(flash)/fake closed-loop N=20 两臂；post-manifest 重跑 | 主线程 | 已完成 |
| **E0C-ANALYSIS** | general（非实现者） | 四指标 + 两口径 + SEM/AEP 陈述 | `ses_e39c37976ffeBTcR6tpfHUs8Ow` | 已完成；consistency PASS |
| **E0C-VERDICT** | general（独立；两轮） | 机械判定 + 时序门 | `ses_e39c36896ffe4jPxyd50TCJ9NF` | **met**（可认证）；93/93 |
| **E0c-SEM / AEP / 门** | —（主线程内联） | 独立门 + `G-ROUND-GO` | — | SEM=partial；AEP=undecidable；**GO=false** |

**数值**：real(flash) cps 0.5 → 22.4（44.8×）；fake 0 → 46.2；M1 409→31.5ms；M3 全过；M4 fixture_limited；SEM real 文本等价 3/3。
**wall**：各案 15–30s（baseline 30s）；verdict 0.1s；pytest 52s。**无 >5min**。
**费用**：real ≈712 次；429=0；密钥零落盘。

## 二十三、补门轮台账（2026-11-10/11 · append-only）

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| **E0C-AEP-FIXTURES** | general | token 暴露 + scale counter + OOM/抢占注入 + M4 分母 + AEP 跑双臂 | `ses_e39b0c6adffej5SOhku4ID2vIS` | 已完成（4 键 PASS） |
| **E0C-SEM2** | general | SEM 扩样（tool/honesty/偏离）+ real(flash) 两臂 | `ses_e39b0b1c5ffe0ysdC7xzRX6kP2` | 已完成（partial，缺项 1） |
| **E0C-V2-PREP** | general | 5 候选 schema + submit payload（未写 public/未提交） | `ses_e39999e96ffep8gs9uHrjtuEpy` | 已完成；27 断言 0 失败 |

**门**：AEP=pass；SEM=partial → **G-ROUND-GO=false**；G-V3-a=PARTIAL；N=50 BLOCKED / N=100 OVERRUN_REQUEST（未跑）。
**wall**：AEP 8.9s×2 + M4 7.3s；SEM live 41.8s + 比较 1.7s；V2 ≈8min（文档）；均无 >5min 单轮。
**费用**：SEM2 real 11 次（base tokens 3503/84，A0 2424/167）；AEP 0 次（fake）；密钥零落盘。

## 二十四、工具意图修复 + F0/G-V3-a 台账（2026-11-11 · append-only）

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| **A1X-TOOL-INTENT** | general | `tool_intent` 硬门 + 单测/回归 + fake 语义对齐 | `ses_e398c5208ffeBH1ZVy2dyw6FEx` | 已完成（100 passed；p0/p3 无 tools） |
| **E0C-SEM3** | —（主线程内联，F40） | real(flash) 两臂 SEM 扩样重跑 + 比较 | 主线程 | 已完成（**pass**） |
| **F0** | general（**异手**） | 差距/根因 R1–R6/AR0-1..7/E1 输入 | `ses_e3982db15ffeSmE04QuAVoFUmm` | 已完成（盲复算 `ses_e397de8edffeCQYYcTDnYsQLDU`） |
| **G-V3-a** | —（主线程内联） | HTML + 6 图 | — | 已提交 |

**门**：verdict met ∧ SEM pass ∧ AEP pass → **G-ROUND-GO=true**（v2）；F0 已启；G-V3-a 已提交。
**P0 新缺陷**：`rm_message=0 / rm_part=0`（读模型未消费 A1 事件）→ AR0-5；healthz 6 计数器 → AR0-4。
**wall**：修复单测 0.23s+4.70s+13.32s；SEM3 17.2s/5.7s；F0 ≈14min（含 58s 盲复算）；均无 >5min 单轮。
**费用**：real 8 次（SEM3）；密钥零落盘。

## 二十五、P0 修复台账（2026-11-11 · append-only）

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| **AR0-5-READMODEL** | general | A1 事件映射 + 读面查询 + 重建/幂等/乱序 + 端到端读回 | `ses_e396ea44bffeXnOJs5J9rEu0b7` | 已完成（`rm_message=3/rm_part=3`） |
| **AR0-4-HEALTHZ** | general | 6 计数器（真实来源）+ 契约/候选 schema + 测试 | `ses_e396e82fbffeu3GZ9JJe8pEX6k` | 已完成（6 键真实递增） |
| **回归** | —（主线程内联，F40） | `session aep event readmodel compat` + fake 探针 | 主线程 | **138 passed**；M1 56.0/M3 2.637/0.539/0.056/M2LOOP 41.4/M4 0.5 |

**残余**：P0=0；P1 开放（AR0-1/2/3/6/7）。`rm_message.content/data` additive 列 → `readmodel_contract@0` 待 A0-ARCH 裁定。
**wall**：readmodel 1.88s；event 2.20s；healthz 2.60s；回归 21.37s（F40 22.95s）；探针 13.6/69.6/13.0/7.3s。无 >5min。
**费用**：真实 API **0 次**（全部 fake）。

## 二十六、P1 修复 + E1 台账（2026-11-11 · append-only）

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| **AR01-02-STREAM-TOOL** | general | 流式（SSE、单 part.text、ttft）+ 多 tool 轮 + 测试 | `ses_e3845b44cffe395QiFpImfbprG` | 已完成（150 passed；流断无半截） |
| **AR03-SCALE** | general | adaptive headroom + 2→3→2 + thrash + 越界/OOM + AEP 双臂 | `ses_e3845a13bffehKokFuHXmxUrL2` | 已完成（9/9 PASS） |
| **E1-BASE/TREAT** | —（主线程内联，F40） | real(flash)/fake closed-loop N=20；post-manifest 重跑 | 主线程 | 已完成 |
| **E1-ANALYSIS** | general（非实现者） | 四指标+归一化+fake/real+SEM/AEP 陈述 | `ses_e3818d596ffekiR2QX8By7wYma` | 已完成（118/118） |
| **E1-VERDICT** | general（独立；两轮） | 机械判定 + 时序门 | `ses_e3818c67affe9plq0TLLNUls45` | **met**（161/161；O1 闭合） |
| **F1 + GN 草稿** | general（**异手**） | F1/AR1 + GN-SEM/GN-METRIC 草稿 | `ses_e37f8a093ffeba8Oar5Y8iv11m` | 已完成（GN 为 draft，不裁决） |

**门**：verdict met ∧ SEM pass(3/3) ∧ AEP pass(9/9) → **G-ROUND-GO=true**。
**wall**：P1 单测 22.36s（全量 150）；AR0-3 新增 3.67s/全回归 24.47s；E1 各案 13.6–74.4s；analysis 0.1s；verdict 0.03s。无 >5min 单轮。
**费用**：real ≈890 次（含 superseded 386）；429=0；密钥零落盘。

## 二十七、E2 台账（2026-11-11 · append-only）

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| **E2-DESIGN** | general | 设计 + prereg + selfcheck | `ses_e37500b05ffe0A6VpUFpDzH3j0` | 已完成（61/61；27/27 反事实） |
| **E2-CLEAN-BASELINE** | general（两轮） | pristine 1.19.0 臂 + 稳定性修复 | `ses_e374ffa63ffe5n5EAzj9WvoJTl` | 已完成（3/3 loop + M3/M4 稳定） |
| **E2-BASE/TREAT** | —（主线程内联，F40） | W1/W2 × 3 reps + M1/M3/M4 + AEP + SEM | 主线程 | 已完成 |
| **E2-REPORT** | general | 统计（bootstrap/δ/Holm）+ 消融 + 6 图 + 报告 | `ses_e37059649ffeYw7tbzJrLS7cRf` | 已完成（15/15） |
| **E2-FIX-1** | general | 按 GN-004 HARD 修正口径/预注册/verdict | `ses_e36e5b35dffeUZblQl6rASZfdy` | 已完成（5.78×；10/10 红先证） |
| **GN-004 E2** | GN-004（R1 阻断 → R2） | 独立复审 | `ses_e36f44467ffeDnyCAjKKoyABaW` | **R2 警示放行**（HARD=0） |

**wall**：设计 0.1s selfcheck；基线 loop 31s×3、M3 82+64s、M4 ~27s；治疗 loop 18–20s×6；M3 76+61s；SEM 5–7s×3；stats 0.94s；图表 2.45s；verdict 0.25s。无 >110s 单案（M3 已分案）。
**费用**：real ≈494 次；429=0；密钥零落盘。

## 二十八、AR1 / E2b 台账（2026-11-11 · append-only）

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| **AR1-STREAM-CANCEL** | general（两轮） | 可取消流（读线程+队列）+ W2 复验 | `ses_e36726948ffesi0Gyv7nchwNb1` | 已完成（W2 M1 223ms；turns_failed=0；163 passed） |
| **M4-AEP-OBS** | general（两轮） | M4 等分母 + scale_events 可测 + AEP manifest 透传 | `ses_e36725b43ffeK1ywyE8Ewhk4zg` | 已完成（AEP 9/9；total_sessions=4） |
| **E2b-BASE/TREAT** | —（主线程内联，F40） | N=20 W1/W2 ×3 reps + M1/M2/M3/M4 + SEM + AEP | 主线程 | 已完成 |
| **E2B-REPORT** | general | 统计（bootstrap/δ）+ 7 图（修正 fig1/2/4 轴）+ 报告 | `ses_e36430128ffe6eEFUJEKKEYMQF` | 已完成（57/57） |
| **E2B-VERDICT** | general（独立） | 机械判定（W1/W2 分列） | `ses_e3642f108ffer6LeuPflSjeQyL` | **met**（11/11 反事实） |
| **GN-004 E2b** | GN-004 | 独立复审 | `ses_e36383e98ffedGpEXiPypXhbTC` | **警示放行**（HARD=0，soft 3） |

**门**：verdict met ∧ SEM 3/3 ∧ AEP 9/9 → **G-ROUND-GO=true**；N=50/100 `BLOCKED(resource)`（未跑、不外推）。
**wall**：AR1 单测 3.69s；回归 28.54s；W2 M1 19.6s；W2 loop 16–18s；M3 75.5s；AEP 10.4/11.4s；SEM 6–7s×3；stats/charts 8.48s；verdict 0.05s。无 >110s 单案。
**费用**：real ≈700 次；429=0；密钥零落盘。

## 二十九、N 补跑台账（2026-11-11 · append-only）

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| **E2B-SCALE-RUN** | 主线程内联（F40） | N=50/100 x W1/W2 x 两臂 8 组（含 2 组 STALL 重跑） | 主线程 | 已完成（单 rep；窗口差异披露） |
| **E2B-SCALE-REPORT** | general | N 缩放统计 + fig2 重绘 / fig8 新增 + SOFT-1/2/3 修复 | `ses_e3614f0d9ffeBgwGB5RNvMFyFz` | 已完成（124/124；红先证 4/4） |
| **GN-004 R3** | GN-004 | 复审 N=50/100 新增证据 | `ses_e36037827ffeeuQyGen3ZnGItx` | **警示放行**（HARD=0；SOFT-R3-1/2/3 已修） |

**wall**：各组 30.3–83.3s（case 上限 480/900s 未触顶）；报告 agent ≈19min。
**费用**：W2 real ≈3000 calls（含 2536 failed）。
**门**：N=50/100 = `MEASURED_EXPLORATORY`（baseline 崩塌 → 不作超越/扩展性结论）；N=20 门不变。

## 三十、容量修复台账（2026-11-11 · append-only）

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| **E2B-SHARD-FIX** | 主线程内联 | `run_case.py --n-shards auto`（cap=N 覆盖）+ 8 格 Tier A + Tier B 试验 | 主线程 | 已完成（blocking SHARD_DOWN=0） |
| **E2B-LFL-REPORT** | general | Tier A 统计/报告 + fig8/fig9 | `ses_e35e4b17cffepBA5KBAkEzxsUz` | 已完成（204/204） |
| **E2B-CAP-REPORT** | general | 容量修复统计 + Tier A/B + failure_composition + fig10 | `ses_e35be8b36ffesMF6MR513kuk9A` | 已完成（307/307；红先证 4/4） |
| **GN-004 R4** | GN-004 | 复审容量修复 + like-for-like | `ses_e35ae31e3ffeCdBSB21uEDXurm` | **警示放行**（HARD=0；SOFT-R4-1/2 已修） |

**wall**：8 格 54.5–70.5s；Tier B 48.6–70.5s；AEP 11.9s；报告链 9.4s。case 上限 480/900s 未触顶。
**费用**：W2 real ≈ 1500 turns（396+408+696）+ STALL 尝试；`429=0`。

## 三十一、M3 机械头就地（2026-11-12；append-only）

> **人类裁决**：原 `FIXATION.md` 已按人类裁决移除；`F701_eureka-prokaryon@v2/` 已删除；F701 五份固定文档就地各加机械头；不建 `@v3`。

- §十七 `HOMURA-FIX` 行的固定口径已改为「就地固定文档顶部 `anchor-header`（F701@inplace）」，第二落点同步改为固定文档 `anchor-header`（`body_hash` / evidence）；原 `FIXATION.md` 已按人类裁决移除。
- `FIXATION` 已按人类裁决移除；`@v2` 已删除；五份固定文档就地 `anchor-header`；不建 `@v3`。
- 任务内容、判据、三值不变（F701 仍为 `未闭合`）。

## 三十一、FULL 阶段台账（2026-11-11 · append-only）

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| **FULL-BUILD-A** | general | 执行面 autoscaler + settings/telemetry + `/settings` `/telemetry` | `ses_e34a2b553ffeJUCRrghaAHdGox` | 已完成（115 passed；扩缩实测 1→3→1） |
| **FULL-BUILD-B** | general | outbox + 冷面 + 三方对账 | `ses_e348e27e0ffelrTmJC5V5te1B9` | 已完成（60 passed；崩溃续发/幂等/对账红先证） |
| **FULL-BUILD-C** | general | readmodel query_only/rebuild + 设置页 UI + wire MANIFEST/trace | `ses_e347c4f95ffeFKg89xggfYgJhW` | 已完成（33 passed；19 接线点） |
| **FULL-REGRESS** | general | 通道 A 回归 + MDLT 8 步 + N=20 判定 + N=50/100 容量 + G-V3-b | `ses_e3457a276ffekClcmg0J3Ry6HC` | 已完成（MDLT 8/8；N=20 4/4 PASS；容量 2 UNDECIDABLE） |

**wall**：A 20.66s / B 7.53s+10.4s(适配器) / C 3.99s+5.8s / REGRESS 通道 A 58.9s + MDLT 2.1s + 容量 1006s。
**费用**：W2 real 389 条 assistant（N=20 判定）+ MDLT 14 tokens；金额未计量（无账单）；`v4pro_hits=0`。
**未闭合**：P1 容量/就绪边界；D-T2 client_10048；契约文本同步（s0601）；renderer 挂载（授权）；M3/M4 未重跑。

## 三十二、P1/D-T2 台账（2026-11-12 · append-only）

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| **P1-FIX** | general | fixed 容量派生 + wait_ready + place 有界等待 + healthz 就绪 + router keepalive | `ses_e337d4068ffeTt9UosLQuSMYS7` | 已完成（N=50/100 409/503→0；AEP 18 例绿；`test_capacity` 8 例） |
| **DT2-FIX** | general | probe 连接复用 + 瞬态退避 + 红先证 | `ses_e335f8abdffeVQzsL1kjcjR2VJ` | 已完成（10048 862→0；`test_keepalive` 5 例） |
| **P1-DT2-REPORT** | general | 修复前后/修复链/fig11/fig12/G9 | `ses_e333eba49ffeyB6LeWkOXbLHM4` | 已完成（398/398；红先证 4/4+2/2） |
| **GN-004 R5** | GN-004 | 复审 P1/D-T2 + LFL | `ses_e3317c3f0ffelusL0k19ET4zwA` | **警示放行**（HARD=0；SOFT-1/2 已修） |

**附加修复（主线程）**：`event/port.py` keep-alive（S4）、`http_api` backlog 类属性注入 + `test_http_backlog`(2)、`test_settings` 夹具资源隔离。
**wall**：各 run 57–78s；全模块 241 passed 37.6s；报告链 10.7s。
**费用**：W2 real ≈ 4300 次 assistant（2122+2032+151+6+冒烟）；`429=0`；v4pro=0。

## 三十三、program-level 闭合台账（2026-11-24 · 人类指令；append-only）

> **性质**：人类 2026-11-24 指令「F701 与 F701-a 闭合」的任务面落账。**只追加**：不改 §一–§三十二 旧行（含「F701 仍为 `未闭合`」「未闭合：P1 容量/就绪边界…」原句），不改 `spec.md` / `topology.md` / `checklist.md` 正文，不写 `public/**`、`modules/**`、`current-note.md`。
> **状态**：`已闭合（program-level, human directive 2026-11-24）`；技术残余转 **accepted residual**（接受 ≠ 已修复，见 `note §18.3`）。

### 33.1 任务面闭合判据（program-level）

| # | 判据 | 结果 | 证据 |
|---|---|---|---|
| C1 | 人类闭合指令存在（program-level 授权） | 满足 | 2026-11-24 人类指令（本段） |
| C2 | 主证据为有效最终报告（非 13n 旧臂） | 满足 | `test_reports/r18/R18_FINAL_REPORT.md`；`O-R-13n-808.2` 已排除 |
| C3 | root-stop 相对旧核方向性改善且 CI 支持 | 满足 | 993.5/1144.8 → 811.4/976.0；p50 CI 上界 −98.2 < 0 |
| C4 | child-stop 中枢稳定且尾部如实报告 | 满足（**FAIL(p95) 如实**，不判绿） | `R18_FIX_CHILD_RESULT.json`（p50 209.8 / p95 2049.1） |
| C5 | 修复可回溯（变更档 + 测试） | 满足 | `interrupt()` async join；20 passed；变更档 20261124 |
| C6 | 技术残余已显式登记 | 满足 | `note §18.3` R1–R8 |

### 33.2 accepted residual 台账（不执行、不宣称已修）

| # | 残余 | 处置 |
|---|---|---|
| R1 | P1 容量/就绪边界 | accepted（未做收口复测） |
| R2 | D-T2 其它探针写面 | accepted（未同批判定） |
| R3 | s0601 契约文本同步 | accepted（未执行；需 s0601 + 人类 V2） |
| R4 | renderer / Cherry 挂载 | accepted（未授权 / 未做） |
| R5 | M3/M4 未重跑；T-READ-6；gosec | accepted |
| R6 | baseline 崩塌 / W1 N=100 tf 4 | accepted（比值仅下界） |
| R7 | 四锚机械头 gen17 / `未闭合` | accepted（本轮不改 spec/checklist 正文） |
| R8 | child p95 尾部 3/21 | accepted（如实报告；不判产品绿） |

### 33.3 写面 / 回滚 / 校验（gen 18）

- 本次仅追加本节 + `note.md §十八`；同批 `FIXED.json` gen17→18。
- 回滚：`test_reports/homura_closure_20261124/before/**`（gen17 原字节）；还原 + `FIXED.json` 回 gen17。
- 校验：`anchor_validate`（模块13），`block=0`；`warn` 级显式标注（见 `test_reports/homura_closure_20261124/anchor_validate.json`）。
