# F701 · eureka prokaryon · note（三段交接）
```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "s5",
  "claims": [
    {
      "id": "F701.eureka-prokaryon.doc.note",
      "subject": {
        "kind": "document",
        "id": ".eureka/.anchors/specs/F701_eureka-prokaryon/note.md"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合（program-level, human directive 2026-11-24）；技术残余按人类指令转为 accepted residual（见 note §18.3），不作技术全绿",
      "asserted_by": {
        "kind": "agent",
        "actor": "Homura"
      },
      "asserted_at": "2026-11-24T10:30:06+08:00",
      "generation": 18,
      "supersedes": "F701.eureka-prokaryon.doc.note",
      "status": "closed",
      "body_hash": "sha256:2487eb8bf2ff4808f5e6fc782931a8ab7847ea8dac0024420a2fc6b4ae92c9b0",
      "evidence": [
        {
          "kind": "report",
          "ref": ".trae/specs/F701_eureka-prokaryon/GN004_F701_R7_SUMMARY.md",
          "hash": "sha256:0bc99faee9ee9e09c72d6c43ad2b4f5f9e1faf6e71e684694d810abc0465f5be"
        },
        {
          "kind": "file",
          "ref": ".eureka/specs/F701_eureka-prokaryon/note.md",
          "hash": "sha256:029c5f17d33c3c180b9d89ee75e9a09e97fd2cc463f67f3ed20f4c7692636376"
        },
        {
          "kind": "report",
          "ref": "test_reports/r18/R18_FINAL_REPORT.md",
          "hash": "sha256:c847c1080b02357e5282ccefd7545ff81bec627597dd2c528cb4ec8292c75a8a"
        },
        {
          "kind": "file",
          "ref": "test_reports/r18/R18_FIX_ARM_RESULT.json",
          "hash": "sha256:c6ab54cb32ada78f1688ce8999ea99a0f28ef89abc75a6a57593e5613b83aa12"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "human (directive 2026-11-24)",
        "decided_at": "2026-11-24T10:30:06+08:00"
      },
      "valid_until": {
        "dependency": "sha256:2487eb8bf2ff4808f5e6fc782931a8ab7847ea8dac0024420a2fc6b4ae92c9b0"
      },
      "provenance": "declared"
    }
  ]
}
```

> **锚位**：跨断面状态接力锚点（与四锚并列的交接件）。
> **性质**：承载**工程过程 / 交接状态 / 最终结果**三段；**不作规范性判据**（判据见 `spec.md §十一`）。
> **纪律**：**外置不占常驻**；审查记录**只追加不修改**。

## 一、工程过程（已完成哪些 task / check，以什么顺序）

1. **读输入**：`STRATEGY.md`（v2）；`AEP_DESIGN.md`（人类裁决）；`GN004_F701_R1_SUMMARY.md`（R1）；旧草案（仅 salvage）；既有实测报告；理论 03/05/06；opencode 源码。
2. **显式加载**：`X4-kongming-spec-forge`、`popper-sword`、`G0-zero-mask-meta-discipline-ritual`（lelouch）。
3. **首版（v1）**：从零重锻（迭代环 / 预注册 / 四指标 / 四平面 / 权威层级 / 账单禁区）。
4. **R1 审查**：`ses_e3c697143ffe9Tt5cS9I0i0xtJ` → **阻断（3 HARD + 14 SOFT）**。
5. **v2 修正**：
   - **HARD-1**：prereg（procedure，`thresholds="UNMEASURED"` + `threshold_source_plan`）与 `threshold_manifest`（基线后派生）**分离**；时序门；`derived_from` 移入 manifest；路径统一；**E0 角色写死**。
   - **HARD-2**：`topology.md §四` **唯一权威边表**；补 `EXEC/HOT/METER→TREAT`、`TREAT→SEM`；**依赖边与装置串行边分列**；MIS 重算；SP-03/D1 更正。
   - **HARD-3**：**M2 全程必须超越**。
   - **SOFT S-1..S-14** + **AEP 并入** + **三项人类裁决**。
6. **R2 全量重审**：同审查器 → **阻断（2 新 HARD + 30 SOFT；R1 的 3 HARD 已关闭）**。
7. **v3 修正**：
   - **HARD-1**：M1 改**两臂共同端点**（`interrupt → 外部可观测静止`；处理臂附加 durable 终态一次 + 无 post-terminal）；M4 改**两臂共同注入对象**（基线 = kill 唯一 opencode executor；处理 = kill N 分片之一）；消除「基线不可测 vs 必须超越」互斥。
   - **HARD-2**：新增 **`E{n}-VERDICT` 独立裁判**（owner 独立于 A 与 ANALYSIS；`verdict.json`；FC-28）；F 在 verdict 后归因；GN 跨轮复核。
   - **S-15..S-30**：见 §4.2。
8. **R3 全量重审**：同审查器 → **阻断（3 残留 HARD + SOFT；R2 的 2 HARD 已关闭；性质 = v2 文本残留）**。
9. **v4 修正**：
   - **HARD-1/2/3**：判定权残留清零（= `E{n}-VERDICT`；GN 只跨轮复核）；测量顺序残留清零（`fixed` 先）；`MIS-C-2={COLD,READ}` / `MIS-C-3={BASE}`。
   - **N 口径（人类裁决）**：`N_sweep` + `N_declared=max(N_sweep)`；M3 全扫描、M2 用最大值。
   - **VERDICT 范围（人类裁决）**：只 M1–M4；语义 = `GN-SEM` 独立门；AEP = FC-26 独立门；轮内 go = 三者均过才启动 F。
   - **N3-1..N3-8 + S-15/16/20/23/25/26**：见 §4.2.2。
10. **R4 全量复审**：同审查器 → **阻断（3 新 HARD + SOFT；R3 的 3 HARD 已关闭；性质 = 机判/门控未同步）**。
11. **v4-r4 修正**：checklist §4.2 与 spec 逐字对齐；`red_first` 命名空间；F 启动统一 `G-ROUND-GO`；S4-1..12。
12. **R5 二次独立复审**：`ses_e3c193843ffetCEcOnv01CyP4F` → **警示放行（无 HARD）**；要求固定前清 S5-1/S5-2 + V3/M2 人类裁决。
13. **v4-r5 收尾**：S5-1 控制字符清零；S5-2 状态/记录统一；**V3 = 两次人类证据审**（HTML+Python 图表）；**M2 = 双面可观测**；S5-3..16。
14. **落盘**：五件 v4-r5。
15. **旧草案 superseded（不删）**：`.eureka/specs/eureka-prokaryon/SUPERSEDED.md`。

**过程纪律**：先取证再判（2 路核对先于落盘）；先结构后策略（迭代环 → 工作流 → 唯一边表 → MIS → 调度）；**未 spawn 执行叶**。

## 二、交接状态（当前处于哪个 task / check / 三值）

- **当前断面**：`F701 / eureka prokaryon` 规划期 C0 收口（五件 **v4-r7**）。
- **三值状态**：
  - **四锚 + note** = **`未闭合`**（v4-r7 已落；**R6 阻断** → v4-r6 → **R7 警示放行（无 HARD）** → v4-r7）；待人类 `[V]`（**基本批准已落**）+ Homura 固定
  - **P0** = `已完成`（动作）／**闭合未成立**（FC-02/FC-03 未过）
  - **Campaign 1** = `未开始`；**E0 预注册** = `未闭合`；**E0-VERDICT** = `未开始`
  - **`[V]`**：V1 = 人类裁决留痕（2026-11-10）；V3 = 两门（未开始）；V2/V4/V5/V6 = 未开始
- **未闭合项（显式列举）**：
  1. **GN-004 R7 = 警示放行（无 HARD）**；人类**基本批准**；SOFT-1..17 已清（**v4-r7**）。**不再跑 GN-004**。
  2. **人类 `[V]` 未批 + Homura 未固定**。
  3. **FC-04 落点/拓扑登记**（写权在 owner；Campaign 1 前须闭合）。
  4. **E0 预注册未落盘**（`N_sweep` / `prereg.load.W_ms` / M4 对象 / `n_min_design` 待填）。
  5. **四指标零基线**（M1–M4 全 `[UNMEASURED]`）。
  6. **AEP 扩缩/迁移开销 `[UNMEASURED]`**；防抖参数为推断（须 E 轮校准）。
  7. **夹具语义覆盖度未验**。
  8. **A0-COLD `N/A`** 为推断；**F0 必须复核**（S-13）。
  9. **`E0-VERDICT` 独立 owner 未指派**（须与 A / ANALYSIS / G-M 组长不同人）。
  10. **`current-note.md` G2 未同步**（主线程 closeout 义务；本 group lead 不写）。
- **未决风险**：AEP thrash / 迁移 split-brain / OOM；改名不可逆（V2）；双执行路径收敛回归；SQLite 单写者；`remove()` 硬删（J2 须新建保证）；**VERDICT 独立性被侵蚀（自审）**。

## 三、最终结果（验证结论 / 产出物清单 / 接续入口）

- **产出物清单**：
  - `spec.md`（v4-r7：AEP、预注册/manifest 分离、M1/M4 共同端点、M2 双面、VERDICT（只 M1–M4）、V3 两门、N 口径）
  - `topology.md`（v4-r7：唯一权威边表 + 门边、MIS-D/MIS-C、AEP、VERDICT、21 类型）
  - `tasks.md`（v4-r7：Campaign 0..N、双登记 + verdict 登记、G-V3-a/b、AEP 两臂（fixed 先）、设置页、六值 gate、G-ROUND-GO）
  - `checklist.md`（v4-r7：FC-01..29、双门机判（与 spec 逐字）、verdict 机判、V3 两门、AEP 证据、CP3a/b）
  - `note.md`（本文件）
  - `.eureka/specs/eureka-prokaryon/SUPERSEDED.md`（旧草案标记）
- **验证结论（已完成部分）**：FC-01 **草案态成立**（五件 + SP-01..04/06/07/09；SP-03 = R7 修正，SP-05 = 字段收口后，SP-08 = R5 发现、R7 复算）；FC-02/03/04 未闭合；迭代环、唯一边表 + 门边、MIS 最大反链 6 / level-sync 5、**21 类型**、双门时序、M1/M4 共同端点、**FC-28 verdict（只 M1–M4）**、`G-ROUND-GO` 门控、**FC-29 V3 两门**已可复算。**FC-28 判定机制可复算；`run_0/verdict.json` 未产生，FC-28 仍未闭合**。
- **接续入口**：① 人类 `[V]`（**基本批准已落**）→ ② Homura 固定 → ③ `[P-A0-1]`（Campaign 1）；不再跑 GN-004。

## 四、认知分区

- **阅读记录（事实摘录）**：
  - `remove()` 硬删两表且公开（`opencode/packages/core/src/event.ts:146/514-523/631`），调用点 `opencode/packages/opencode/src/session/session.ts:630`。
  - fencing 默认静默（`event.ts:291-293`）；`claim()` 无条件覆盖（`:525-532`）。
  - 事件信封无 causation/correlation/ack/outbox（`opencode/packages/schema/src/event.ts:29-40`）。
  - `event_id` **主键**（`opencode/packages/core/src/event/sql.ts:13`）；`(aggregate_id,seq)` **唯一索引**（`:22`）。
  - 双执行路径都接线：V1 `opencode/packages/opencode/src/session/prompt.ts:1352` / `processor.ts:650`；V2 `opencode/packages/core/src/session.ts:360-382` → `execution/local.ts:16-20` → `run-coordinator.ts:67-79`。
  - interrupt 只置内存 idle（`opencode/packages/opencode/src/session/run-state.ts:163-171` + `effect/runner.ts:171-202`），**不写 durable 终态**；终止端点返回**受理回执**（`opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts:336-346`；路由说明 `opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts:295-309`）。
  - 指标口径：端到端 363.4/757.1；投影段 356.7/743.7；主进程段 119.0；渲染层 **170.4=store→commit / 48.4=commit→DOM / 231.4=渲染总段(p50)**；`store→commit` 占 `D_proj` 47.8%。**均不属核侧**。**S-25 更正**：旧记录未写回三段语义，本轮已写回。
  - N=10/50/100 全 `[UNMEASURED]`；`0.1273MB/session` = 全局平均上限；`0.9GB/subagent` = **进程脚印**（非每会话内存）。
  - 既有实测报告集**无**核侧四指标定义、**无**任何核侧实测基线。
- **诊断草稿（关键判断 + 理由）**：
  1. **旧草案的根因是结构错**：把外部支线的验证链当主线 → FULL 才验证、反馈不回流。新判据 = 「每轮都能独立证伪」。
  2. **四指标必须外部探针**：核内埋点 = 被测者自证；外部探针才满足 I-4。
  3. **prereg 与 manifest 必须分离**：E0 无前轮基线；若预注册填阈值，必然回填 → 时序自相矛盾（R1 HARD-1 的根因）。
  4. **装置串行 ≠ 依赖**：`BASE` 不产出 `TREAT` 输入；混成依赖边会扩大关键路径并让 MIS 失真（R1 HARD-2 的根因）。
  5. **M2 必须全程超越**：把「不劣化」留在轮内，等于允许以「没变差」冒充进展（人类裁决 H-4）。
  6. **AEP 的正确抽象是「进程 = 执行分片」**：session 身份在真相面；因此扩缩/迁移不改权威，M4 也可按**分片**定义隔离（比「杀共享核」更干净）。
  7. **ANALYSIS 只产草稿**：判定权在 **`E{n}-VERDICT`**（v3 起；R1 期曾写 GN）；否则 ANALYSIS owner 既算又判 = 自审（S-7）。
  8. **A0-COLD `N/A` 是进度换取**：必须由 F0 复核，否则复现旧草案的「末段才补」。
- **审查记录（只追加不修改）**：
  - 2026-11-10：GN-004 **R1 = 阻断**（3 HARD + 14 SOFT，`ses_e3c697143ffe9Tt5cS9I0i0xtJ`）。
  - 2026-11-10：v2 修正完成 → **R2 = 阻断**（2 HARD + 30 SOFT；R1 的 3 HARD 关闭）。
  - 2026-11-10：v3 修正完成 → **R3 = 阻断**（3 残留 HARD + SOFT；R2 的 2 HARD 关闭）。
  - 2026-11-10：v4 修正完成 → **R4 = 阻断**（3 新 HARD + SOFT；R3 的 3 HARD 关闭）。
  - 2026-11-10：v4-r4 修正完成 → **R5 = 警示放行（无 HARD）**（`ses_e3c193843ffetCEcOnv01CyP4F`）。
  - 2026-11-10：v4-r5 收尾（S5-1/S5-2 + V3/M2）→ **R6 = 阻断**（2 HARD，`ses_e3c0ab910ffeT2hD1TE13qckY9`）；v4-r6 修正（R5 摘要 / G-V3-a 触发点 / 字段绑定 / MIS 6 vs 5）；**R7 = 警示放行（无 HARD，`ses_e3bfb5904ffeQhABzy3ThQwAT2`）** → v4-r7 修正（SOFT-1..17）。
- **终态处理**：`未到终态`（草案待审）。

### 4.1 独立核对触发的口径更正（不静默）

| # | 旧说法 | 核对结论 | 影响 |
|---|---|---|---|
| **C-1** | 主进程段 `119.0` 属渲染层 | **不成立**：是**主进程段**（`t_frame_emit − t_record`） | §5.2 不作任何基线 |
| **C-2** | 核侧四指标可从既有报告继承 | **不成立**：无定义、无核侧实测基线 | §五 新定义 + 零继承 |
| **C-3** | 「禁止 process-per-agent」是硬约束 | **不成立**：原文 `[推断, INFERRED-STRONG]` | **人类裁决 H-3**：移出红线，改 AEP 默认 + V4 隔离层 |
| **C-4** | `0.1273MB/session` 可当每会话内存 | **不成立**：全局平均上限 | 不得当 M3 基线 |
| **C-5** | opencode durable event 天然不可变 | **不成立**：`remove()` 硬删且被调用 | J2 须新建保证 |
| **C-6** | `owner_id` 可作单写者栅栏 | **不成立**：默认静默 + `claim()` 无条件覆盖 | 显式 lease/fencing（AEP 依赖） |
| **C-7** | 双执行路径可能是死代码 | **不成立**：V1/V2 都真实接线 | A0 收敛是硬前置 |
| **C-8** | 预注册可含阈值 | **不成立**（R1 HARD-1）：E0 无基线 → 必然回填 | **拆 prereg / manifest** |
| **C-9** | `BASE→TREAT` 是依赖边 | **不成立**（R1 HARD-2）：是**装置串行** | 唯一边表分列 |
| **C-10** | M1 可用「durable 终态事实」作两臂共同端点 | **不成立**（R2 HARD-1）：基线不写 durable 终态 → 共同端点改 `interrupt → 外部可观测静止`；durable 终态降为**处理臂附加** | `spec.md §5.1` |
| **C-11** | M4 可用「AEP 分片」作两臂共同注入对象 | **不成立**（R2 HARD-1）：基线无 AEP → 基线 = kill **唯一** opencode executor；处理 = kill N 分片之一 | `spec.md §5.1` |
| **C-12** | ANALYSIS 或 A 可以出逐轮判定 | **不成立**（R2 HARD-2）：自审；新增 `E{n}-VERDICT` 独立 owner | FC-28 / `topology.md §七` |
| **C-13** | 判定权在 `GN-METRIC` / `GN-REVIEW` | **不成立**（R3 HARD-1）：逐轮判定权在 `E{n}-VERDICT`；GN 只跨轮复核/最终裁决 | `topology.md §七` |
| **C-14** | 测量顺序 `BASE → TA → TF → SEM` | **不成立**（R3 HARD-2）：须 `BASE → TF(fixed) → TA(adaptive) → SEM`（AEP manifest 前置） | `topology.md §六.1` |
| **C-15** | `MIS-C-2` 可含 BASE | **不成立**（R3 HARD-3）：BASE 独占测量窗 → `MIS-C-3={BASE}` | `topology.md §五` |

### 4.2 R1 阻断 → v2 修正记录

| 项 | 修复 |
|---|---|
| **HARD-1** 预注册 ↔ 阈值时序循环 | 拆 `prereg`（procedure，`thresholds="UNMEASURED"` + `threshold_source_plan`）与 `threshold_manifest`（基线后派生）；`derived_from` 只在 manifest；路径统一；E0 角色写死；`baseline.end < manifest.mtime < treatment.start` |
| **HARD-2** 依赖链四处不一致 | 唯一权威边表（D1-D23 / E1-E4 / I1-I4 / C1-C3）；补 `EXEC/HOT/METER→TREAT`、`TREAT→SEM`；依赖边与装置边分列；MIS 重算；SP-03/D1 更正 |
| **HARD-3** M2 三处冲突 | **M2 全程必须超越**；删除「轮内不劣化」；GN 同口径 |
| **S-1** | `process-per-agent` **移出红线**（人类裁决 H-3）；改由 **AEP 默认 + V4 隔离层**；禁区总数 15 → **14** |
| **S-2** | 词表纪律改正则 `\bA_main\b(?!_kernel)`；`A_main_kernel` 豁免 |
| **S-3** | `run_<n>/a_main/**` → `run_<n>/m1_kernel_stop/**`，加注「M1 核侧 stop 观测」 |
| **S-4** | 引用改为 `handlers/session.ts:336-346`（受理回执）+ `groups/session.ts:295-309`（路由说明） |
| **S-5** | `event_id` 主键 `event/sql.ts:13`；`(aggregate_id,seq)` 唯一索引 `:22` |
| **S-6** | 全路径引用（`opencode/packages/...`） |
| **S-7** | ANALYSIS 只产草稿；判定权在 **VERDICT**（v3 起）；owner 非 A 实现者；G-M 组长不兼 ANALYSIS / VERDICT |
| **S-8** | M4 = 隔离核实例（独立 PID/端口/offset）+ 注入前协同；禁杀共享核 |
| **S-9** | out-of-scope 段只留路径 + 一行说明（删除依赖顺序） |
| **S-10** | `checklist.md §十八` 增本文件 append-only 变更区 |
| **S-11** | 规划期变更档豁免**显式声明** + **G2 待办**（`checklist.md §十七`） |
| **S-12** | N 集合由预注册声明（默认参考轴 1/10/50/100，不硬断言） |
| **S-13** | `A0-COLD N/A` 由 **F0 复核**；实证影响 → A1 提前纳入 |
| **S-14** | `G-BASE` 六值映射（PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT） |
| **AEP** | 执行面默认；process=executor shard；设置页；隔离层 V4；5 不变量；`fixed` vs `adaptive` 轴 |
| **人类裁决** | H-1 V1/落点留痕；H-2 落点；H-3 AEP/隔离层；H-4 M2；H-5 重开口径 |

### 4.2.1 R2 → v3 修正记录（2026-11-10）

| 项 | 修复 |
|---|---|
| **HARD-1** M1/M4 两臂共同端点未定义 | M1 共同端点 = `interrupt → 外部可观测静止`（≥`prereg.load.W_ms` 无新增 durable 事件 **且** 外部状态帧 idle/非 busy）；处理臂**附加** durable 终态一次 + 无 post-terminal。M4：基线 = kill **唯一** opencode executor；处理 = kill N 分片之一；比较受影响比例 / fail-closed / 恢复。消除「基线不可测 vs 必须超越」互斥 |
| **HARD-2** 逐轮判定 owner 缺失 | 新增 `E{n}-VERDICT`（FC-28）：owner 独立于 A 与 ANALYSIS；按 manifest 机械计算；`verdict.json` + 回链 + 红绿并排；F 在 verdict 后 |
| **S-15** | AEP 五不变量唯一（补「无 split-brain」）；「真相单写」移出，由 FC-10 + J2 + I-5 覆盖 |
| **S-16** | J11 改「禁 process-per-agent 作为默认执行面；有界隔离层走 V4 + 资源-收益证明；多会话共享 executor；session 身份不绑定进程」（R7 修正口径） |
| **S-17** | MIS 定义统一：**MIS-D**（依赖独立集）/ **MIS-C**（可并发集）；宽 5 |
| **S-18** | 门边 G1-G5 入 `topology §4.2.1` |
| **S-19** | BASE/PREREG 闭合去未来谓词（SP-02） |
| **S-20** | 红先证 ↔ 指标 1:1（补 M1 附加 / AEP-4 OOM / 扩缩） |
| **S-21** | `N_sweep`（集合）+ `N_declared=max(N_sweep)`（M2/容量）；M3 全扫描 |
| **S-22** | `scale_events` 入 manifest 枚举；阈值来自 `secondary_aep` |
| **S-23** | 指纹时序措辞（同轮必须重跑；可复用指纹但不复用运行） |
| **S-24** | G-M 组长不得兼 ANALYSIS / VERDICT owner |
| **S-25** | 诚实映射写回：`verdict.evidence_unchanged` / 不许改证据 |
| **S-26** | 路径补全（`opencode/packages/...`） |
| **S-27** | AEP 多进程资源口径 = **进程树合计 RSS/WS** |
| **S-28** | `fixed` 入口：`Manual` 且 `min=max=target` 或 env/JSON `mode=fixed` |
| **S-29** | 恢复 `n_min ≥ n_min_design` |
| **S-30** | `tasks.md §十五` 变更区 |

> **v4 更正（S4-9/S4-10）**：本表为 v3 记录；S-23 / S-25 / S-26 的**实际落地**见 §4.2.2（checklist 逐字对齐、路径补全、指纹口径）。历史行不覆写，只追加更正。

### 4.2.2 R3 → v4 修正记录（2026-11-10）

| 项 | 修复 |
|---|---|
| **HARD-1** 判定权残留 | `topology §七` 改「判定权 = `E{n}-VERDICT`（独立 owner，非 A/ANALYSIS/G-M 组长）；GN-METRIC/GN-REVIEW 只跨轮复核与最终裁决」；全文 `判定权` 上下文清理 |
| **HARD-2** 测量顺序残留 | `topology §六.1` 串行项改 `BASE → TF(fixed) → TA(adaptive) → SEM`；全量 TA/TF 顺序核对 |
| **HARD-3** MIS-C 含 BASE | `MIS-C-2={COLD,READ}(2)`、`MIS-C-3={BASE}(1，独占测量窗)`，顺延至 MIS-C-8；组数 7→8；`tasks §七` 同步；宽 5 |
| **N 口径（人类裁决）** | `load.N_sweep={1,10,50,100}` + `N_declared=max(N_sweep)`；M2 用 `N_declared`、M3 全扫描；spec/checklist/tasks 断言同步 |
| **VERDICT 范围（人类裁决）** | `verdict` 只 M1–M4；语义 = `E{n}-SEM`（最终 `GN-SEM`）独立门；AEP = FC-26 独立门；`G-ROUND-GO = verdict met ∧ 语义 ∧ AEP`；F 仅在 go 后启动；不过 → 修复重跑 |
| **S-15** | `AEP_DESIGN §6` 第 3 项（真相单写）不在五条内；以 spec 五条 + 人类裁决为准 |
| **S-16** | 「7–246MB」与「约束税」统一改为「多会话共享 executor」 |
| **S-20** | 红先证改**按名称 1:1**（`M1_additional` / `AEP-1..5` / `aep_scale_events`），不再只比长度 |
| **S-23** | 指纹 = **预注册登记计划 commit/指纹 → BASE/TREAT 现场校验并记录校验值** |
| **S-25** | 写回 `170.4=store→commit / 48.4=commit→DOM / 231.4=渲染总段(p50)` |
| **S-26** | 补全 `opencode/packages/opencode/src/server/routes/instance/httpapi/...` |
| **N3-1..N3-8** | VERDICT 范围 / 独立性字段 / `secondary_aep` 指纹取 fixed / 计数（10 工作流、12 推断、v4）/ `GN 只用 M1–M4` 措辞 / 布尔不变量字段 / CP3a·b / 变更记录与实际对齐 |

### 4.2.3 R4 → v4-r4 修正记录（2026-11-10）

| 项 | 修复 |
|---|---|
| **HARD-1** checklist §4.2 仍旧 v3 | 用 `spec §4.2` 机判块**逐字替换**：scope 分支 + `source_fingerprint`（primary=baseline / secondary_aep=fixed）+ `boolean_invariants`；删 `baseline_fingerprint` 与无条件 `relative_threshold` |
| **HARD-2** red_first 双断言互斥 | 采纳方案 A：`red_first` = **判据键命名空间**，断言 `keys ⊇ metrics ∪ {M1_additional, AEP-1..5, honesty}`（metrics 仍 9 项）；独立性统一 `prereg.independence.{implementers,analysis_owner,gm_lead,verdict_owner}` |
| **HARD-3** F 启动条件四处不一致 | 统一 `G-ROUND-GO = verdict met ∧ 语义门 ∧ AEP 门`；不过 → **不启动 F**，`A{n}-REWORK` + 新 `exp_id` 重跑（AEP 回退 `fixed`）；连续 2 次 → L3。冲突图/串行项/F brief/G-METRIC 全文同步 |
| **S4-1** | `MIS-C-1..8` |
| **S4-2** | 状态/计数 v4、R1+R2+R3+R4、摘要落点 |
| **S4-3** | checklist M2 = `N_declared`、M3 = `N_sweep` |
| **S4-5** | `N_sweep` 类型 `array[int]` |
| **S4-6** | 路径补全（note/topology） |
| **S4-7** | 旧术语残词统一为「多会话共享 executor」 |
| **S4-9/10** | v2/v3 历史行追加 v4 更正注记 |
| **SP-05/08** | 改「有条件（修正后复判）」 |

### 4.2.4 R5 → v4-r5 收尾记录（2026-11-10）

| 项 | 修复 |
|---|---|
| **S5-1** 控制字符 | `spec`/`checklist`/`tasks` 的 U+0008/U+000D/U+0009 行**用纯 UTF-8 重写**；恢复 `boolean_invariants` / `source_fingerprint`（`baseline_fingerprint` 已于 v4-r4 删除）/ `relative_threshold` / `red_first` / `tasks`；**复扫字节：badctrl=0 / loneCR=0 / tabs=0** |
| **S5-2** 状态/记录 | 统一「R4 阻断 → v4-r4 → R5 警示放行 → **R6 阻断** → v4-r6 → 待 R7 / `[V]`」；补 R4 `ses_e3c697143ffe9Tt5cS9I0i0xtJ` / R5 `ses_e3c193843ffetCEcOnv01CyP4F` |
| **V3 两门** | `G-V3-a`（最小架构 + E0 + `G-ROUND-GO` 通过 + **F0 后**；HTML + Python 图表：四指标 A/B / 红先证 / 架构 / 差距 / 下一步 AR0）；`G-V3-b`（全量 + 接线 + MDLT 黄金基线后；HTML + Python 图表：全核 / 接线 / 兼容 / 四指标 / MDLT / 回归 / 账单 / 风险）。**删除 per-round manifest 人类确认**；轮内由 `E{n}-VERDICT` 机械判 M1–M4 |
| **M2 双面** | M2 = **吞吐面 ∧ 队列面**；任一面不可观测 → M2 = `当前不可判定` → `G-ROUND-GO` 不过；删除「吞吐单面判 M2」余地 |
| **S5-3..16** | topology 补 v4 行；门控简写；`G-METRIC` FAIL = GN 段不进 FULL；`red_first` 16 键↔红表 13 行映射；metrics=9 与 AEP 子项口径；M2 复合标量 / M3 多 N 归约 / M4 三分量；S-23 现场校验断言；M4 基线对象枚举；诚实映射；SP-05/08 →「通过（R5 复算）」；v2 历史行注记；AEP_DESIGN §6 映射 |

### 4.2.5 R6 → v4-r6 修正记录（2026-11-10）

| 项 | 修复 |
|---|---|
| **HARD-1** R5 摘要实体 | `GN004_F701_R5_SUMMARY.md` 已落盘（`ses_e3c193843ffetCEcOnv01CyP4F`）；spec/note/tasks 引用统一 R1–R6（v4-r7 起统一为 R1–R7）；R4/R5/R6/R7 task_id 全部入台账 |
| **HARD-2** G-V3-a 触发点 | 统一「E0 + VERDICT → `G-ROUND-GO` 通过 → **F0（AR0 产出）后**」；spec §6.1/§6.2/FC-29、checklist §6.3/CP-V3a、note §4.2.4/H-8 同步 |
| **SOFT-1** | CP0 = v4-r6（v4-r7 起 = v4-r7）；CP0a = R6 阻断 → 待 R7（R7 后 = **警示放行 → [V] 基本批准 → SOFT 清理 v4-r7 → Homura**） |
| **SOFT-2** | M1/M2/M3 判定式字段绑定入 `spec §4.2`（`m1_ratio`/`m2_ratio`/`queue_bound`/`mem_threshold`/`m4_components`）；SP-05 = R6 复算 |
| **SOFT-3** | 拓扑口径：**最大反链 6**（`A_max`）/ **level-sync 5**；不再并称「最大独立集=5 / 未缩宽」 |
| **SOFT-4** | S5-1 记录改为 `source_fingerprint`（`baseline_fingerprint` 已于 v4-r4 删除） |
| **SOFT-5** | FC-15 = **`fixed` 先 → `adaptive` 后** |
| **SOFT-6** | 诚实映射限定为「不复制**核侧四指标**数字」 |

### 4.2.6 R7 → v4-r7 修正记录（2026-11-10）

| 项 | 修复 |
|---|---|
| **SOFT-1** 版本/记录 | 统一 **v4-r7 / R1–R7**；`checklist` CP0 = v4-r7；CP0a = R7 警示放行 → `[V]` 基本批准 → SOFT 清理（v4-r7）→ Homura；`tasks:6` = R1..R7；`spec` 引用 = R1–R7 |
| **SOFT-2** M3/M4 字段 | `relative_threshold` 限定 `A_main_kernel`/`throughput_queue`/`aep_scale_events`/`aep_migration`；M3/M4 = `None`；统一 `mem_threshold[N]`；补 M2 队列面不可观测 `BLOCKED/undecidable` 分支；SP-05 = 字段收口后 |
| **SOFT-7** | `spec §二十一` 补 H-8（V3 两门）/ H-9（M2 双面） |
| **SOFT-8** | J11 = **禁 process-per-agent 作为默认执行面**；有界隔离层例外走 V4 + 资源-收益证明 |
| **SOFT-9** | 三处字面换行符改真实换行；复扫 `badctrl=0 / loneCR=0 / tabs=0` |
| **SOFT-10** | FC-26 入 `tasks` E-TREAT（fixed/adaptive）、`topology` E-BASE/TREAT/SEM brief；SP-03 = R7 修正 |
| **SOFT-11** | VERDICT 区分 `manifest_backlink`（回链 provenance）与 `inputs_judged`（只 M1–M4） |
| **SOFT-12** | 本文件 §三 加「FC-28 判定机制可复算；`run_0/verdict.json` 未产生，FC-28 仍未闭合」 |
| **SOFT-13** | `tasks §十/§十二` 补 FC-24（双通道）/ FC-25（禁区+时间墙）指针 |
| **SOFT-14** | GN-REVIEW 加「FC-26 五不变量最终复核」 |
| **SOFT-15** | E0 序列补 `G-ROUND-GO` 箭头（VERDICT → G-ROUND-GO → F0） |
| **SOFT-16** | `W` / `W_ms` 统一 `prereg.load.W_ms` |
| **SOFT-17** | SP-08 标签 = 「R5 发现、R7 复算」 |

## 五、superseded 记录（旧草案）

- **旧草案**：`.eureka/specs/eureka-prokaryon/{spec,topology,tasks,checklist,note}.md`（v4）。
- **标记**：同目录 `SUPERSEDED.md`（不删旧件）。
- **取代原因**：①范围混入（外部支线工作包进入 F701）；②缺迭代环；③拓扑线性瀑布。
- **salvage（只取事实，不取结构）**：落点 `modules/模块i_EurekaProkaryon/`（人类裁决留痕）；权威层级「维度分权威」；`[UNMEASURED]` 纪律 / F40 / 时间墙；opencode 代码事实（按 §4.1 更正后使用）。
- **不沿用**：18 点瀑布、外部支线工作包、下游集成工作包、旧波次结构、旧 `[V]` V4/V5。

## 六、out-of-scope 指针

> 以下**不属于 F701**；本文件只挂**路径 + 一行说明**，不复制正文、不抄依赖顺序。

- `.trae/specs/f34-subagent-hang-guard/ledger/F34_ENHANCEMENT_BACKLOG.md` —— F34 增强的**唯一策略落点**。
- `.trae/specs/f34-subagent-hang-guard/**` —— F34 支线本体；本支线只读其证据面作夹具。
- `test_reports/f34/r10_1/wp6/R11_INPUT_PACKAGE.md` —— 只用于边界认知与口径校正，**不作核侧基线**。

**F701 的承诺边界**：仅「F701 完成后可供其消费核侧事实 / 接线契约」；**不承诺**渲染层目标由核单独达成。

## 七、委派台账与 task_id 链（真实 ID，逐字）

| 标签 | subagent_type | 用途 | actual agent id（真实 `task_id`） | 状态 | 第二落点 |
|---|---|---|---|---|---|
| V-SRC | general | opencode 源码事实核对（11 条） | `ses_e3c73cabbffeLy0Nw6zgfx22FT` | 已完成 | 本文件 §七 + `tasks.md §八` |
| V-MET | general | 既有报告指标口径核对（9 条） | `ses_e3c73bc51ffeAKeK0uoeDR2xto` | 已完成 | 本文件 §七 + `tasks.md §八` |
| P0 | —（主线程内联） | 四锚 + note（v1 → v2 → v3 → v4） | 主线程（非 subagent） | 已完成（动作） | 本目录五件 |
| R1 | GN-004（**外部审查器**，非本 group lead 拉起） | 独立审查（全量） | `ses_e3c697143ffe9Tt5cS9I0i0xtJ` | 阻断（3H+14S） | `GN004_F701_R1_SUMMARY.md` |
| R2 | GN-004（同一审查器，全量重审） | 独立审查（全量重审） | `ses_e3c697143ffe9Tt5cS9I0i0xtJ` | 阻断（2H+30S） | `GN004_F701_R2_SUMMARY.md` |
| R3 | GN-004（同一审查器，全量重审） | 独立审查（全量重审） | `ses_e3c697143ffe9Tt5cS9I0i0xtJ` | 阻断（3 残留 HARD + SOFT） | `GN004_F701_R3_SUMMARY.md` |
| R4 | GN-004（同一审查器，全量复审） | 独立审查（全量复审） | `ses_e3c697143ffe9Tt5cS9I0i0xtJ` | 阻断（3 新 HARD） | `GN004_F701_R4_SUMMARY.md` |
| R5 | GN-004（二次独立复审） | 独立审查（二次复审） | `ses_e3c193843ffetCEcOnv01CyP4F` | **警示放行（无 HARD）** | `GN004_F701_R5_SUMMARY.md` |
| R6 | GN-004（最终复审） | 独立审查（最终复审） | `ses_e3c0ab910ffeT2hD1TE13qckY9` | **阻断（2 HARD + 6 SOFT）** | `GN004_F701_R6_SUMMARY.md` |
| R7 | GN-004（最终复审；外部） | 独立审查（R1–R7 全量） | `ses_e3bfb5904ffeQhABzy3ThQwAT2` | **警示放行（无 HARD；SOFT-1..17）** | `GN004_F701_R7_SUMMARY.md` |

- **链式登记**：执行期若再下拉叶，由**拉起方**捕获 `task_id` 并逐字追加本表 + `tasks.md §八`；**不得编造**。

## 八、显式调用记录（X4 九步 / popper 六步 / lelouch 八节点）

### 8.1 X4-kongming-spec-forge（九步）

| 步 | 动作 | 落到哪 |
|---|---|---|
| 1 定形 | 目的/价值/闭合判据/边界/红线 | `spec.md §一/§二/§六/§十/§十一` |
| 2 刺探 | 2 路只读核对 + group lead 直验 | 本文件 §一/§四/§七 |
| 3 归类 | L2 | `spec.md §〇` |
| 4 点级矩阵 | 21 类型 × 六列 | `topology.md §三` |
| 5 冲突图 → MIS | **唯一权威边表** + **门边 G1-G5** + MIS-D/MIS-C（最大反链 6 / level-sync 5） | `topology.md §四/§五` |
| 6 委派树 | 3 中层 + 4 直派叶 + 横切 | `topology.md §七` |
| 7 调度设计 | 测量独占 / AEP 进程上限 / 资源门 / 时间墙 | `topology.md §六` |
| 8 四锚落盘 | 只写 `.eureka/specs/F701_eureka-prokaryon/` | 本目录五件 |
| 9 GN-004 | **不自行拉起**；R1 由主策略官另起 | `checklist.md §三 CP0a` |

### 8.2 popper-sword（六步 + 出口）

| 步 | 动作 | 落到哪 |
|---|---|---|
| ① 定标尺 | 三选一不变量 + 四指标（M1/M2 超越、M3/M4 不劣化） | `spec.md §五`；`checklist §六` |
| ② 布探针 | **外部**观测面 / 基线来源 / 触发条件 | `tasks.md §十` |
| ③ 证据勘察 | 假设先行（15 验证 / **12 推断**） | `topology.md §十二` |
| ④ 注入设计 | 结构性触发（stop / N 会话 / 杀分片 / AEP 抢占） | `tasks.md §十` |
| ⑤ 先红 + 红归因锚 | RED 反事实 + 归因二次验证 | `checklist §五` |
| ⑥ 收口验证 | 红绿并排 + 回归无损 + 判据入库 | `checklist §六/§七` |
| ⑦ 新域候选 | 核/事件面 + AEP 调度；登记验证域候选 | 本文件 §四 |

### 8.3 lelouch（G0）八节点自检

| # | 节点 | 本轮执行 |
|---|---|---|
| 1 | **角色锚定** | group lead = 中层/主线程；不降格为叶，不越位跑 GN-004 |
| 2 | **进度最大化** | 2 路核对并行；五件收口；最大反链 6 / level-sync 5 如实登记 |
| 3 | **独立核对** | 规划产物不自我闭合（R1/R2 外部审查）；事实由两路独立核对 |
| 4 | **拓扑复核** | 21 类型 → 唯一边表 → MIS 重算 → 每轮问「串并行/宽度/装置是否最优」 |
| 5 | **净收益门槛** | 3 中层过三问；4 单 WP 直派叶（G-E/G-R/G-V/G-F）；F/ANALYSIS/VERDICT 分离 |
| 6 | **共享口径冻结** | V1 权威层级；四指标；`UNMEASURED`；两臂同探针；AEP 不变量 |
| 7 | **写边界** | 只写 `.eureka/specs/`；不写产品代码 / `public/` / 核 / `opencode/` |
| 8 | **自检与留痕** | 三段交接 + 假设清单 + 双门时序 + 红先证/自检 + superseded + 变更区 |

## 九、降级声明

- **GN-004**：R1 由主策略官另起（**不是降级**，是分工）；本 group lead 不跑。
- **skill 工具位**：X4 / popper / G0 均显式加载成功（无降级）。
- **装置**：本轮无 live；未 spawn 执行叶；两路核对全部返回。
- **写门**：`.eureka/specs/F701_eureka-prokaryon/**` 命中白名单 → s0401 轻量 `ALLOWED`；未越界。

## 十、失败回退点

| 触发 | 回退到 |
|---|---|
| 写门阻塞 | 闸门包升级；不得绕过 |
| GN-004 有 HARD | 修正后**完整重审**；不得只审修正点 |
| `[V]` 未批 | 保持草案态；不得执行 |
| 预注册不全 | `BLOCKED(prereg_incomplete)`；不 spawn |
| manifest 时序违规 | `BLOCKED(manifest_timing)`；不开跑处理臂 |
| 基线不可得 | `当前不可判定`；不得判绿 |
| M1/M2 连续 2 轮未超越 | 停迭代 → L3 请示 |
| AEP thrash/split-brain/OOM | 回退 `fixed`；**不启动 F**（`G-ROUND-GO` 不过）；修复重跑；V4 |
| 权威层级 / 落点冲突 | 按 §九 校正；**重开须人类显式授权** |
| 夹具缺口 | E 轮 `BLOCKED` |

## 十一、未闭合 / 当前不可判定清单（汇总）

| # | 项 | 性质 | 三值 |
|---|---|---|---|
| 1 | **GN-004 R7 警示放行（无 HARD）→ 待人类 [V]（基本批准已落）/ Homura** | 审查/固定缺口 | 未闭合 |
| 2 | 人类 `[V]` V2–V6 未裁（V1 留痕） | 决策缺口 | 未闭合 |
| 3 | Homura 未固定 | 锚点草案态 | 未闭合 |
| 4 | FC-04 落点/拓扑登记（写权在 owner） | 前置门 | 未闭合 |
| 5 | E0 预注册未落盘（`prereg.load.W_ms` / M4 对象 / `n_min_design` 待填） | 实验前置 | 未闭合 |
| 6 | 四指标基线（M1–M4 全 `[UNMEASURED]`） | 实验无对照 | **当前不可判定** |
| 7 | AEP 扩缩/迁移开销 + 防抖参数 | `[UNMEASURED]` / 推断 | **当前不可判定** |
| 8 | 夹具语义覆盖度未验 | 夹具风险 | 未闭合 |
| 9 | A0-COLD `N/A`（F0 复核） | 进度换取 | 未闭合 |
| 10 | **`E{n}-VERDICT` 独立 owner 未指派** | 判定独立性 | 未闭合 |
| 11 | 双执行路径收敛回归 | 技术风险 | 未闭合 |
| 12 | SQLite 单写者并发 | 重写项 | 未闭合 |
| 13 | 改名对外部 API 影响 | 不可逆 | 未闭合（V2/s0601） |
| 14 | `[推断]` AEP / 多会话共享 executor 未实测 | 架构前提 | **当前不可判定** |
| 15 | `current-note.md` G2 未同步 | 主线程义务 | 未闭合 |

## 十二、证据落点

| 内容 | 主落点 | 第二落点 |
|---|---|---|
| 四锚 + note | `.eureka/specs/F701_eureka-prokaryon/` | Homura 固定后 `.eureka/.anchors/specs/F701_eureka-prokaryon/` |
| 两路核对 | 本文件 §四/§七 | `tasks.md §八` |
| R1–R7 摘要 | `.trae/specs/F701_eureka-prokaryon/GN004_F701_R1_SUMMARY.md` … `R7_SUMMARY.md` | 本文件 §4.2 / §4.2.1 / §4.2.2 / §4.2.3 / §4.2.4 / §4.2.5 / §4.2.6 |
| AEP 设计 | `.trae/specs/F701_eureka-prokaryon/AEP_DESIGN.md` | `spec.md §7.2` |
| superseded | `.eureka/specs/eureka-prokaryon/SUPERSEDED.md` | 本文件 §五 |
| 预注册 / manifest / 实验 / 反馈 / GN | `test_reports/f701_eureka_prokaryon/**` | `checklist.md §十六` |

## 十三、人类裁决留痕（2026-11-10）

> **性质**：以**本轮对话**为人类裁决记录（不另立 `.anchors` / Homura 单独批准文件）。重开须按 `spec.md §10.2 #14` 走人类显式授权。

| # | 裁决 | 内容 |
|---|---|---|
| **H-1** | **V1 权威层级** | 维度分权威：技术事实 → V2 事实源；治理 → Eukaryon；legacy `SessionV1` → 只读兼容；读模型 → 派生非权威。**以本轮对话为裁决记录**。 |
| **H-2** | **新核落点** | `modules/模块i_EurekaProkaryon/`（`i` = 虚数 i / 独立族；非顺延 16、非占位符）；既有 `模块13_Homura-s-gun锚点契约/` 不动；不碰 `opencode/`。**以本轮对话为裁决记录**。 |
| **H-3** | **执行面默认 = AEP** | `process-per-agent` **不是红线、不是默认**；仅作**有界隔离层（V4 门 + 资源-收益证明）**。 |
| **H-4** | **M2 全程必须超越** | 每轮 E 的 M1/M2 均必须超越；M3/M4 不劣化；**删除「轮内只要求不劣化」**。 |
| **H-5** | **重开口径** | 重开 V1 / 落点 = **须人类显式授权**（非「永久不得重开」）；V2/V4/V5/V6 走 `[V]` 双闸门。 |
| **H-6** | **M1/M4 两臂共同端点** | M1 = `interrupt → 外部可观测静止`（≥`prereg.load.W_ms` 无新增 durable 事件 **且** 外部状态帧 idle/非 busy）；处理臂**附加** durable 终态一次 + 无 post-terminal。M4：基线 = kill **唯一** opencode executor；处理 = kill N 分片之一；比较受影响比例 / fail-closed / 恢复。 |
| **H-7** | **逐轮独立裁判** | 新增 `E{n}-VERDICT`：owner 独立于 A 与 ANALYSIS（及 G-M 组长）；按 `threshold_manifest` 机械计算，**范围只 M1–M4**；`verdict.json`（达标/未达标/不可判定 + 回链 + 红绿并排）。**轮内 go = verdict met ∧ 语义门（`E{n}-SEM`）∧ AEP 门（FC-26）**；三者过才启动 F；GN 跨轮复核。 |
| **H-8** | **V3 = 两次人类证据审** | **G-V3-a**（最小架构 + E0 + `G-ROUND-GO` 通过 + **F0（AR0）后**）与 **G-V3-b**（全量 + 全部接线 + MDLT 黄金基线后）；各提交 **HTML 报告 + Python 图表** 的充分证据。**删除** per-round manifest 人类确认；轮内 M1–M4 仍由 `E{n}-VERDICT` 机械判。 |
| **H-9** | **M2 = 双面可观测** | M2 要求**吞吐面与队列面都可观测**；任一面不可观测 → **M2 = `当前不可判定` → `G-ROUND-GO` 不过**；删除「吞吐单面判 M2」的余地。 |

> **与旧草案的关系**：V1 与落点在旧草案曾记「已定稿」但缺独立批准记录；本轮以对话补记为裁决留痕，**不新增第五本账**。

## 附：接手者速读（4 行）

1. **不要沿用旧草案结构**（`eureka-prokaryon/` = superseded）：主线是 **A→E→V→F 迭代环**（`V` = VERDICT）。
2. **两门不可混**：预注册只写 **procedure + `thresholds="UNMEASURED"`**；阈值 **manifest 在基线/对照后派生**（`primary: baseline.end < mtime < fixed.start`；`secondary_aep: fixed.end < mtime < adaptive.start`）。
3. **M1/M4 有共同端点**：M1 = `interrupt → 外部可观测静止`（durable 终态是**处理臂附加**）；M4 基线 = kill **唯一** executor，处理 = kill 1 个分片。
4. **M2 必须超越**（不是「不劣化」）；**ANALYSIS 只产草稿、VERDICT 独立判定、F 异手**；**AEP 是默认执行面**，process-per-agent 只是 V4 隔离层。

---

## 十四、本轮裁决落锚（2026-11-10 · S5 内特殊支线 · append-only）

> **性质**：人类裁决**逐条原文落锚**（不改写、不解释性扩写）；**不覆写** §一~§十三 历史。
> **版本记录**：`v4-r7`（R7 SOFT 清理）+ **本轮 = `v4-r8`（裁决落锚 + C1 执行登记；非 GN 重审）**；GN-004 轮次仍为 **R1–R7**（不再跑）。
> **落锚口径**：本 section 与 `spec.md §二十二` / `topology.md §十六` / `tasks.md §十六` / `checklist.md §十八` 同批；`current-note.md` 已由主线程写入 2026-11-10 F701 段（G2 已同步）。

### 14.1 裁决原文（六条）

| # | 裁决（原文） | 落点 |
|---|---|---|
| **D-1** | **F701 纳入 S5**，是新核前置/并行特殊支线；整体进度最大化，必须做依赖图，不要把所有 S5 压成等 F701。 | 本节 14.2 / `topology.md §十六` |
| **D-2** | **F34 立即冻结**：保留 R1–R10 证据，停止 R11；F701 完成并接线后再解冻。不要动 F34 代码/实验。 | 本节 14.3 / F34 `note.md` 冻结登记 |
| **D-3** | **V2 = A0 立即冻结契约/改名**：A0-COMPAT 必须产出改名映射 + 契约变更提案，走 s0601 + Geas；**不得直写 `public/`**，不得自行批准契约。 | 本节 14.4 / `tasks.md §十六` |
| **D-4** | **V3 = 批准 G-V3-a / G-V3-b 两门 + HTML + Python 图表**；轮内只由独立 `E{n}-VERDICT` 机械判 M1–M4。 | 本节 14.4 / `spec.md §6.2`（不变，仅确认） |
| **D-5** | **V4 = 默认不启用 process-per-agent 隔离层**，触发（thrash / split-brain / OOM / 高风险 pin）再裁。 | 本节 14.4 / `spec.md §7.2` |
| **D-6** | **V5 = GN 三段全过才进 FULL**。 | 本节 14.4 / `tasks.md §五` |
| **D-7** | **V6 = FULL + 全接线 + MDLT 黄金基线 + 回归 + GN-004/人类终审后交付**。 | 本节 14.4 / `tasks.md §六` |

### 14.2 F701 与 S5 的关系（D-1 落地）

- **F701 = S5 内特殊支线**（不是 S5 之外的第 10 条功能支线；不改变 S5 九支功能支线的划分）。
- **前置/并行**：F701 是**新核前置**——它未接线前，**任何支线不得宣称「旧核被替代」**（见 14.5）。
- **不等 F701 的 S5 面**：`f24`（双通道测试套装/语义映射）、`f25`（产品侧规划体系）、`f26`（模式与启闭）、`f27`（集群树）、`f28`（能力融汇）、`f30`（品牌）、`f31`（架构审计）、`f35`（音效）、`f37`（锚点契约）、`f38`（崔判官）、`f39`（run-state）等**继续按各自锚点推进**，不因 F701 冻结。
- **等 F701 的面**：① `f34` 解冻/R11（D-2）；② 任何**核替换类**收口（`f28` 的核能力贯通若需新核、`f29` 的核侧配置迁移若需新核、`URSL` 的核侧静态面）；③ `V6` 交付门。
- **口径**：F701 自身**只对核侧四指标 + 语义对齐 + AEP 不变量负责**（J7）；不承诺渲染层/跨层目标由核单独达成。

### 14.3 F34 冻结登记（D-2 落地）

| 项 | 内容 |
|---|---|
| **状态** | **立即冻结**（2026-11-10）；F701 完成并接线后**再解冻** |
| **保留** | R1–R10 证据（`test_reports/f34/**`、`F02_*` 报告、四锚与 note 历史）**只读保留，不删不改** |
| **停止** | **R11 停止**（不启动、不复跑、不推进） |
| **禁止** | **不动 F34 代码/实验**（不改 `modules/模块0_核适配层/f34_*.py`、不跑 F34 探针、不重启 F34 guard） |
| **解冻条件** | F701 `FULL-WIRE` 完成并接线验收后，由人类/主线程解冻（本支线不自行解冻） |
| **已知遗留（冻结态，不处置）** | `<300ms` 未达（single p50 363.4 / gap +63.4）；f34 完全闭合未宣称；R11 输入包仅作口径校正，**不作核侧基线** |

### 14.4 V2–V6 落锚（D-3..D-7）

| 门 | 本轮裁决落锚 | 执行约束（不变部分） |
|---|---|---|
| **V2** | **A0 立即冻结契约/改名** | `A0-COMPAT` **只产**「改名映射 + 契约变更提案」+ s0601 材料；**不得直写 `public/`**；**不得自行批准契约**；外部 API 改名影响必须**列全**（见 `tasks.md §十六`）。需写 `public/` 时**只能** `governance_submit`（`submission_type=contract`），不得编辑/重试/绕过。 |
| **V3** | **批准两门**：`G-V3-a`（最小架构 + E0 + `G-ROUND-GO` + **F0 后**）/ `G-V3-b`（全量 + 全接线 + **MDLT 黄金基线**后）；各交 **HTML 报告 + Python 图表** | 轮内 M1–M4 **只**由独立 `E{n}-VERDICT` 机械判；**不得**把 per-round manifest 人类确认重新引入 |
| **V4** | **默认不启用** process-per-agent 隔离层 | 触发条件 = **thrash / split-brain / OOM / 高风险 pin**；触发后走 `[V]` 双闸门 + 资源-收益证明 |
| **V5** | **GN 三段全过才进 FULL** | 三段 = `GN-SEM` ∧ `GN-METRIC` ∧ `GN-REVIEW`（含 `[V]`）；任一不过 → 回迭代 |
| **V6** | **FULL + 全接线 + MDLT 黄金基线 + 回归 + GN-004/人类终审后交付** | 四项**同时**满足才可交付；缺一不得宣称交付 |

### 14.5 不得宣称的边界（D-1/D-2 派生）

1. **F701 未接线前不得宣称其替代旧核**（含「新核已可用」「旧核已废弃」）。
2. **F34 冻结期间不得宣称 f34 已闭合/已达标**；`<300ms` 仍为**未达**。
3. 四指标未实测前一律 `[UNMEASURED]`；`BLOCKED` / `UNDECIDABLE` 不得写成产品红/绿。

### 14.6 本轮版本记录（append-only）

| 版本 | 内容 |
|---|---|
| v1 → v4-r7 | 见 §一 / §4.2~§4.2.6（R1–R7，历史不覆写） |
| **v4-r8**（本轮） | **裁决落锚**（D-1..D-7）+ 依赖图（`topology.md §十六`）+ C1 执行登记（`tasks.md §十六`）+ 执行期台账（真实 `task_id`）+ F34 冻结登记（本 §14.3） |

---

## 十五、C1 执行记录（2026-11-10；append-only）

### 15.1 工程过程（顺序）

1. **重入闸门**：逐份读四锚原文（`spec.md` / `topology.md` / `tasks.md` / `checklist.md`）+ 本 note + `STRATEGY.md` / `AEP_DESIGN.md` / `R1–R7 摘要` / `s5-finalization/topology.md` / `current-note.md`；显式加载 **X4** / **popper-sword**（骨架）/ **G0（lelouch）**。
2. **裁决落锚**（先做）：D-1..D-7 append 到本 note §十四 / `spec.md §二十二` / `topology.md §十六` / `tasks.md §十六` / `checklist.md §十八`；**F34 `note.md` 冻结登记**。
3. **Homura 固定**：五份固定文档就地各加顶部 `anchor-header`（F701@inplace；`.eureka/.anchors/specs/F701_eureka-prokaryon/{spec,topology,tasks,checklist,note}.md`）；原 `FIXATION.md` 已按人类裁决移除（原五件 SHA256 记录改由各文档 `anchor-header` 的 `body_hash`/evidence 承载）。
4. **A0-ARCH**（`[P-A0-1]`）：架构修订包 v0 + 13 契约（四平面 / 执行 / 真相 / 读模型 / 指标 / 兼容提案 / 权威层级 / 账单 / 禁区）。
5. **`[P-A0-2]` 五路并行**：A0-EXEC / A0-HOT / A0-METER / A0-COMPAT / E0-PREREG（写面两两不相交）。
6. **`[P-A0-3]`**：A0-COLD（`N/A` 声明）/ A0-READ。
7. **接线续轮**：A0-HOT 补写通道网关（`/internal/*` + lease 权威）；A0-EXEC 接网关 + **真 OS 进程分片**（M3/M4 可测）。
8. **集成 smoke**：经 **F40 唯一入口适配器** → `PASS`（1.594s）。
9. **E0 前置门 preflight**：端口/offset、资源、**基线实例可启动性（隔离 XDG，4097 HTTP 200 / RSS 386MB / 精确停止）**、预注册机判、基线指纹。
10. **G-V3-a**：因 E0 未跑 → 产 **PARTIAL**（HTML + 5 张 Python 图）。

### 15.2 关键发现（诚实登记，不静默）

| # | 发现 | 证据 | 影响 / 处置 |
|---|---|---|---|
| **F-1** | **opencode 基线非 pristine**：worktree `dirty=39` 行（含 `run-state.ts` / `prompt.ts` / `task.ts` / `config.ts` / `provider.ts` 等） | `git status --porcelain`；`dirty_diff_sha256=0a6baf4d…` | A/B 结论必须标注「**对当前 dev 核**」；不得称「对上游 clean opencode」。**处置 = AR0-4（人类裁决）** |
| **F-2** | **探针↔臂适配层缺失**：A0-METER 探针只实现 prokaryon 契约形状；opencode 1.19 无 `/session/{id}/interrupt`、`/state` | `probe_m1.py` / `probe_lib.py` | `E0-BASE = BLOCKED(arm_adapter_missing)`；**处置 = AR0-1** |
| **F-3** | **M2 口径超单轮墙**：`N_declared=100` 需真实模型驱动；单轮 ≤5min 不可行（无分片/超墙授权） | `spec §4.1 load` / §4.13 v46 | `E0-BASE = BLOCKED(m2_scale_over_wall)`；**处置 = AR0-3（可能 V2/s0601）** |
| **F-4** | **凭据注入方式未定**：provider key 在 `~/.config/opencode/opencode.json`；隔离 `XDG_CONFIG_HOME` 需注入 | 基线 preflight | 不复制密钥到临时目录；**处置 = AR0-2（人类裁决三选一）** |
| **F-5** | 网关缺口：无 `/internal/lease/drain`（draining 不落账）、`event/query` 强制 `aggregate_id`、counters 把自身请求计入 `queue_depth` | A0-HOT / A0-EXEC 自述 | 不阻塞 A0 自测；**处置 = AR0-5** |
| **F-6** | 读模型缺 5 字段：`fencing_token` / `executor_shard_id` / `executor_pid` / `active_message_id`（`execution_contract §2.4/§2.6` 要求，`readmodel_contract §二` 无列） | A0-READ 自述 | 显式 `not_projected`，**不臆造**；加列或关联 `aep_lease` 须 A0-ARCH 裁定 |
| **F-7** | **A0-ARCH 超墙**：写入 ~455s + 必读，总 ~18–20min（目标 900s） | A0-ARCH 自述 | 已登记；**不重跑**；后续同类包拆小 |
| **F-8** | A0-EXEC 首轮分片为**逻辑分片**（`pid`=本进程），M3/M4 不可测 | 首轮自述 | **已由续轮修复**：真 OS 子进程分片（`shard_worker`），`/healthz.pool.shards[].pid` 真实 |
| **F-9** | `renew` 轮换 fencing token（+1） | A0-HOT 实现 | A0-EXEC 已按「使用返回的新 token」实现；跨包语义须在 FULL 前写进契约正文（AR0-5） |

### 15.3 三值状态（本轮结束）

| 对象 | 三值 | 说明 |
|---|---|---|
| **四锚 + note** | **未闭合** | v4-r8；**Homura 已固定**；GN-004 R7 警示放行（**不再跑**） |
| **CP0b（`[V]` + Homura）** | **已闭合（动作）** | V1 留痕 + D-1..D-7 裁决 + Homura 固定（五份固定文档顶部 `anchor-header`（F701@inplace）；原 `FIXATION.md` 已按人类裁决移除） |
| **A0-ARCH / EXEC / HOT / METER / COMPAT / COLD / READ** | **未闭合（动作已完成）** | 各自证据已具（`checklist.md §二十`）；FC-05..FC-12 未做独立审查 |
| **E0-PREREG** | **未闭合（动作已完成）** | 41/41 机判 PASS；`UNMEASURED` |
| **E0-BASE** | **BLOCKED** | 三项并列原因（F-2/F-3/F-4）；**不是产品红** |
| **E0-TREAT / SEM / ANALYSIS / VERDICT / F0** | **未开始** | 依赖 BASE + manifest 时序门 |
| **G-V3-a** | **PARTIAL（未达门）** | `human_review/G-V3-a/PARTIAL_REPORT.html` |
| **M1–M4** | **全 `[UNMEASURED]`**（M2 = `BLOCKED`） | 无任何实测数值进入结论 |

### 15.4 接续入口（下一轮从哪开始）

1. **AR0-1**：基线臂适配层（canonical probe ↔ opencode 1.19）——**先做**，否则 E0 无法开跑。
2. **AR0-2**：凭据注入裁决（人类三选一）。
3. **AR0-3**：M2 口径与单轮墙（分片方案或超墙授权）。
4. **AR0-4**：基线指纹口径（「对 dev 核」或「重建 clean」）。
5. **AR0-5 / F-6**：网关缺口 + 读模型 5 字段（契约 MINOR，走 A0-ARCH 裁定）。
6. 上述解阻后：`E0-BASE → MANIFEST(primary) → TREAT(fixed) → MANIFEST(secondary_aep) → TREAT(adaptive) → SEM → ANALYSIS → VERDICT → G-ROUND-GO → F0 → G-V3-a（正式）`。

### 15.5 本轮 wall

| 段 | 实测 | 墙 | 结论 |
|---|---|---|---|
| A0-ARCH | ~18–20min | 900s（自设） | **超墙**（已登记，不重跑） |
| A0-EXEC / HOT / READ / COMPAT / METER / PREREG / COLD | pytest 0.72–8.33s；selfcheck 0.13s；扫描 4.0s | 单例 30s / 整轮 120s | 未超 |
| 集成 smoke（F40 适配器） | 1.594s | case 120s / whole 120s | 未超 |
| 基线 preflight（起停 4097） | ~3s（含 1s 就绪 + 停止） | 90s（外层） | 未超；按 PID 精确清理，端口已释放 |

---

## 十六、E0 执行记录（2026-11-10 · 续接 C1 · append-only）

> **版本**：`v4-r8`（裁决落锚 + C1 登记）→ **本轮 `v4-r9`（E0 执行 + 三处解阻）**；GN-004 仍 R1–R7（不再跑）。

### 16.1 工程过程（顺序）

1. **重入**：读上轮报告（本文件 §十五）+ `metrics/**` + `prereg/**` + `G-V3-a/PARTIAL_REPORT.html`。
2. **解阻 arm_adapter**：实测 opencode 1.19 端点（`POST /session` 200 / `prompt_async` 204 / `GET /session/status` `{busy|retry|idle}` / `POST /abort` 200 / `GET /event`；DB `event` 表列 = `id,aggregate_id,seq,type,data`，**无** `event_id/appended_at_ms`）→ 建 `arms/{baseline_adapter,mirror,arm_env,run_case}.py`：
   canonical API ↔ opencode 翻译；`mirror.py` 5ms 轮询把 opencode 事件镜像到**兼容 `event` 表**（`event_id=id`、`appended_at_ms=观察时刻`，偏置 ≤5ms）。
3. **解阻凭据**：**不复制任何真实密钥**；改用本地 deterministic `fake_openai_server.py`（OpenAI 兼容、SSE、可控 chunk），基线臂以隔离 `XDG_CONFIG_HOME` 指向只含 fake provider 的配置。
4. **解阻 M2 规模**：`N=100` concurrency + fake provider（2 chunk / 5ms）+ 5s 稳态窗 → 实测 **27–28s/案**（≤110s 内墙），**未降 N**。
5. **E0-BASE**：M1(n=40)/M2(N=100)/M3(1,10,50,100)/M4(kill 唯一 executor)，四案经 F40 适配器落 `run_0/baseline/**`（九件齐）。
6. **器械修正（D-T2）**：M2 首跑 `UNDECIDABLE`（`db_growth` vs `counter_growth` 差 1–3 行）→ `probe_m2.sample_window` 改 **v2 边界对齐**（DB 行数与 counters 同一采样时刻成对读取；判据/容差未改）；基线 M2 重跑 **PASS**（12.041 eps）。
7. **manifest(primary)**：`run_0/make_manifest.py` 按规则 R1–R5 机械派生（M1 `m1_ratio=0.8615`→≤397.1ms；M2 `m2_ratio=1.6918`→≥20.371eps、`queue_bound=10`；M3 `mem_threshold` N1 8.077/其余 1.0MB；M4 三分量）；`rss_noise.json` 独立测 σ_idle=2.69MB。
8. **E0-TREAT(fixed)** → **manifest(secondary_aep) = MISSING（AEP 探针未接）** → **E0-TREAT(adaptive)**；两臂各 4 案，经 F40 适配器。
9. **时序门修复**：发现 manifest 更正（p95 取全 40 样本）晚于首轮 fixed 启动 → **两臂全部重跑（run2）**，`run1` 保留；时序门 `baseline.end < manifest.mtime < fixed.start < adaptive.start` 复算 **primary_ok=true**。
10. **E0-SEM = BLOCKED**（fake provider ⇒ 语义不可比）→ 落 `run_0/semantics/E0_SEM_BLOCKED.md`。
11. **E0-ANALYSIS（草稿，独立 owner）**：`run_0/analysis/**`（204/204 一致性自检）。
12. **E0-VERDICT（独立 owner，非 A/ANALYSIS/G-M）**：`run_0/verdict.json`（64/64 自检，`evidence_unchanged=true`）。
13. **G-ROUND-GO = false** → **F0 未启动**（`run_0/G_ROUND_GO.md`）。
14. **G-V3-a PARTIAL v2**（真实数值）：`human_review/G-V3-a/E0_PARTIAL_REPORT.html` + `make_e0_charts.py` + 5 图。

### 16.2 E0 实测结果（真实数值；主臂=fixed）

| 指标 | baseline | fixed | adaptive | 门限 | VERDICT |
|---|---|---|---|---|---|
| **M1** p50 | 461.0 ms（p95 552.2，n=40） | **63.5 ms**（p95 89.2） | **31.5 ms** | ≤397.1 ms | **PASS**（0.138） |
| **M2** eps | 12.041（qmax 1） | 1.576（qmax 4） | 0.988（qmax 4） | ≥20.371；q≤10 | **FAIL**（0.131） |
| **M3** MB/session | −40.2 / −3.78 / −0.65 / −1.24 | 2.684 / 0.547 / 0.110 / 0.056 | 2.672 / 0.545 / 0.108 / 0.055 | 8.077 / 1.0 / 1.0 / 1.0 | **PASS**（全 ≤） |
| **M4** | aff 1.00 / fc ✓ / rb ✓ | 1.00 / ✓ / ✓ | 1.00 / ✓ / ✓ | treat ≤ base ∧ fc ∧ rb | **PASS**（fixture_limited） |

**VERDICT = `not_met`**（M2 未达标）｜**G-ROUND-GO = false**（verdict ∧ SEM ∧ AEP 三者均未过）｜**F0 未启动**。

### 16.3 新发现（本轮，需裁决/下轮）

| # | 发现 | 证据 | 性质 |
|---|---|---|---|
| **F-10** | **M2 口径奖励「事件更多」**：A0 单次 run 后静默（+6 行/5s）vs opencode 持续 churn（+61 行/5s）→ A0「更省」反被判低 | `M2.*.json` `db_rows` / `evidence.detail` | **度量语义** → 需人类裁决（改口径 = V2/s0601）或补模型/流式面 |
| **F-11** | 语义门不可测（fake provider；处理臂无模型） | `run_0/semantics/E0_SEM_BLOCKED.md` | 夹具/provider → 需真实 provider（凭据注入待裁） |
| **F-12** | AEP 实验轴缺失 → `secondary_aep` 无法派生 | `threshold_manifest.secondary_aep.MISSING.md` | 装置未接（probe_aep 未入 run_case） |
| **F-13** | M4 三臂 affected 均 1.0：种子会话全落同一分片；kill 对象与受影响集合不一致 | `M4.fixed.json` evidence | 夹具区分力 → 须按 shard 分配种子 |
| **F-14** | M3 基线边际为负（RSS 噪声主导） | `rss_noise.json` σ_idle=2.69MB | 口径限制 → 门限按 σ 派生，N≥10 分辨率 1MB |
| **F-15** | manifest 更正晚于首轮 fixed（时序违规）→ 已两臂重跑修复 | `run_0/verdict.json.timing_gate.primary_ok=true` | 流程缺陷（已闭合） |
| **F-16** | opencode 启动 RSS 峰值 ~1030MB > F40 默认 1024MB → 以 1536MB + approval_ref 例外执行 | 各案 `preflight.json` / `resources.json` | 重载运行器例外（人类已批准同类 1536） |

### 16.4 三值状态（本轮结束）

| 对象 | 三值 | 说明 |
|---|---|---|
| 四锚 + note | **未闭合** | v4-r9；Homura 固定 = 五份固定文档顶部 `anchor-header`（F701@inplace；原「待换代（Gen3）」记录随 `FIXATION.md` 已按人类裁决移除） |
| A0 八包 | **未闭合（动作完成）** | FC-05..FC-12 证据已具；未做独立审查 |
| E0-PREREG | **未闭合（动作完成）** | 41/41 |
| **E0-BASE** | **已闭合（证据齐）** | 四案 PASS（M2 为 v2 器械）；`run_0/baseline/**` |
| **E0-TREAT(fixed)** | **已闭合（证据齐）** | 四案（M2 FAIL 为产品/口径结论，不是器械失败） |
| **E0-TREAT(adaptive)** | **已闭合（证据齐）** | 同上 |
| **E0-SEM** | **BLOCKED** | fake provider |
| **manifest(primary)** | **已派生**（时序门 true） | `run_0/threshold_manifest.json` |
| **manifest(secondary_aep)** | **MISSING** | AEP 探针未接 |
| **E0-ANALYSIS** | **已闭合（草稿）** | 204/204 |
| **E0-VERDICT** | **已产出**（`not_met`） | 64/64；独立 owner |
| **G-ROUND-GO** | **false** | `run_0/G_ROUND_GO.md` |
| **F0** | **未启动** | gate 未过 |
| **G-V3-a** | **PARTIAL v2**（真实数据） | `human_review/G-V3-a/E0_PARTIAL_REPORT.html` |
| M1/M2/M3/M4 | **已实测**（M2 = 未达标） | 不再是 `[UNMEASURED]` |

### 16.5 接续入口

1. **人类裁决（2 项）**：① M2 口径（改定义 vs 补模型面 vs 接受本轮 FAIL）；② provider（真实 provider 注入方式 / 或批准 SEM 降为控制面语义）。
2. **A0-REWORK**（A owner）：① 接 `probe_aep` → 派生 `secondary_aep`；② M4 种子按 shard 分配；③ 视裁决处理 M2。
3. **G-V3-a 正式门**：仅在 `G-ROUND-GO` 过 + F0 后触发（本轮不具备）。

### 16.7 口径澄清（2026-11-10 人类明确；**先落盘再动手**）

| # | 澄清（原文） | 效力 |
|---|---|---|
| **C-A0** | **A0 = 新 eureka prokaryon 最小核**，**不是** opencode | A0 八包（`event/`/`session/`/`aep/`/`readmodel/`/`compat/`/`reconcile/`）即**新核本体**；opencode 仅作**基线臂**（外部对照）与**只读蓝本**。任何「A0 = 改造 opencode」的表述错误。 |
| **C-REWORK** | **A0-REWORK = 改新核架构/事件模型**，**不是**回滚 opencode | `A0-REWORK` 的写面 = `modules/模块i_EurekaProkaryon/**`；**禁止**以「回滚/改用 opencode」作为修复手段；opencode 目录继续零改动。 |
| **C-OBJ** | **本轮目标不是把 FAIL 改绿**，而是诊断 **12.9× 差异**的性质（架构缺陷 / 实验语义缺陷 / 当前不可判定） | 不得改判据、不得重跑刷绿；结论三选一 + 证据 |

> 派生纪律：本支线的「差距」= **新核 vs 基线**；「修复」= **改新核**；「基线变化」不在选项中（除非人类另裁）。

> **节序说明**：§16.7 / §16.8 与 §16.9 为**追加顺序**，非编号顺序；历史节不改号。

### 16.8 E0-M2-DIAG（2026-11-10 · 诊断轮；append-only）

**问题**：E0 的 M2 差距 `required 20.3711 ÷ actual 1.5757 = 12.93×` 是架构缺陷还是实验语义/器械缺陷？

**fake + real 双口径实测（real = 本机 DeepSeek `deepseek/deepseek-v4-pro`，只读 auth.json → env，零落盘）**

| 口径 | baseline | A0 fixed | 比值 |
|---|---|---|---|
| M2 raw eps（5s 窗）fake | 12.041（n=1） | 1.192 / 1.576（mean 1.384） | **8.70×** |
| M2 raw eps real（N=20） | 11.909 / 13.859（mean 12.884） | 1.377 / 1.379（mean 1.378） | **9.35×** |
| M1 p50 fake | 461.0 | 53.0 / 63.5 | 0.126× |
| M1 p50 real | 397.5 / 410.5 | 42.5 / 37.5 | 0.099×（口径缺陷：疑测 title 流） |
| 事件/会话 fake | 8.55 | 5.0 | 1.71× |
| 事件/会话 real | 11.625 | 5.0 | 2.33× |
| **整轮 events/s（case elapsed）fake** | 35.43 | 27.69 / 28.38 | **1.28×** |

**12.9× 分解**：窗口占比 4.46×（run2）× 事件粒度 1.71× × 窗长比 0.998 ≈ 7.61×（≈raw 8.70×）；**整轮分母仅 1.28×** → 差异主因 = **事件落在 5s 窗口内的比例**（baseline 7.1% vs A0 1.6%）与**事件粒度**，非单位时间容量。

**事件分类（有效/无效）**：baseline 855 = 有效 462 / 无效 393（`session.updated` 331 全为 churn）；A0 500 = 有效 300 / 无效 200（`part.text.delta` 的重复为 churn）[derived]。**有效事件机判规则**见 `run_0/diag/taxonomy_report.json#/definition`。

**控制面**：`NOT_EQUIVALENT`，但**方向对 A0 有利**——A0 `session.terminal` 恰 1/会话且 `seq` 无空洞、幂等 `REJECTED`；baseline **0 个 durable 终态**、缺 causation/correlation、缺 terminal 唯一索引。
**A0 真实缺口（新发现）**：A0 账本**无 `session.created` 事件** → 出生未入账（功能缺失，非粒度）；须 A0-REWORK。
**内容面**：`BLOCKED`（baseline 有模型；A0 无模型执行面）→ SEM 内容层不可比。

**输入等价**：等价 2 面（注入脚本/N、prompt 文本模板）；**不等价 6 面**（事件源语义、模型配置、chunk 时序、权限/工具面、prompt 线形、case 墙钟）；`BLOCKED` 2 项（A0 M2 逐类实测 DB 被后续 case 覆盖 → 派生值）。

**fake 代理质量**：比值 8.70× vs real 9.35× → **相对误差 6.95%**；对**比值方向**是可接受代理，对**绝对容量**不是（两臂均无持续负载）；fake 会低估 baseline 粒度（8.55 vs 11.625）。

**结论（三选一）**：**`实验语义缺陷`** —— 理由链 ①整轮 eps 仅 1.28× ②窗口占比×粒度≈raw ③fake/real 比值一致（6.95%）④控制面 A0 不劣（终态更完整）。
**反证/未测面**：**A0 持续负载容量未测**（无 closed-loop 压载）；**A0 无模型执行面**；**A0 缺 `session.created`**；real M1 疑测 title 流；n=1–2 无 CI。若问「A0 持续容量是否达标」→ **当前不可判定**。

**器械/夹具缺陷登记**：`D-T2-3` M2 窗口在注入**之后**开启（测尾流）；`D-T3-2` real M1 疑测 title 流；`D-T3-3` A0 M2 快照被后续 case 覆盖；`D-T2-4` mirror 侧 `arm.interrupt` 合成事件需从有效计数剔除。

**下一步（不自行裁）**：① E0b closed-loop 持续压载（真容量）；② A0-REWORK 补 `session.created` 与模型执行面；③ 口径修正提案（M2 定义/窗口）交人类裁决（不改本轮 verdict）；④ 调 fake（chunk/粒度）以提升对「绝对容量」的代理力。

**费用/限流**：real 87 次 provider 流请求、总墙 ≈216s；`429=0`、无超时重试；密钥零落盘（隔离 root 内 `auth.json` 副本数 = 0）。

### 16.10 A0-REWORK（A1）与 E0b closed-loop（2026-11-10 · append-only）

#### A. A0-REWORK = **A1**（新核；非 opencode 改造）
| 项 | 内容 | 证据 |
|---|---|---|
| `session.created` | 每会话**恰一次**（并发同 id 10 线程测试）；`seq=0`、`fencing_token=lease`、幂等重放不增行；落账失败 → 会话不可用（fail-closed） | `session/test_execution.py`、pytest 96 passed |
| 模型执行面 | `session/model_runner.py` + `builtin_tools.py`：OpenAI 兼容非流式；`deepseek-v4-pro`；密钥**只从 env**；`usage/latency/http_status` 写 `message.assistant.data`；失败 → `session.terminal(reason=failed, error_code)` | `session/test_a1_model.py` 11 passed |
| 工具 | 白名单仅 `f701_echo`（1 轮 / ≤2 次模型调用）；不接 shell/文件 | 同上 |
| 事件模型 | `session.created / message.user / message.assistant / part.text / tool.call / tool.result / session.terminal`；**状态帧不入账**、无逐 token churn | `contracts/architecture_contract@1.{json,md}` |
| 真实 smoke | `PASS`：types=`[session.created,message.user,message.assistant,part.text,session.terminal]`、`seq=[0..4]`、`session_created_count=1`、tokens 375/31、latency 1523ms、**1 次真实 API** | `modules/模块i_EurekaProkaryon/arms/smoke_a1.py` |
| 回归 | M1/M3/M4/AEP-1..5 用例全绿（96 passed / 16.67s） | pytest |

#### B. E0b（closed-loop，`run_e0b`；`thresholds=UNMEASURED` → manifest 后派生）
| 口径 | baseline | A0(A1) | 比值 |
|---|---|---|---|
| **fake N=20**（cps） | 0.2 / 0.2 | 40.6 / 38.4（mean 39.5） | ~198× |
| **fake N=50**（cps） | **0（FAIL，0 完成）** | 未测 | — |
| **fake N=100**（cps） | **0（BLOCKED；queue=100；turn>13s）** | **44.8**（queue 39） | — |
| **real N=20**（cps） | 0.4 / 0.2（mean 0.3） | **17.6 / 16.8（mean 17.2）** | **~57×** |
| real events/s_window | 3.8 / 3.2 | 64.2 / 66.6~72.2 | ~20× |
| M1 p50（fake） | 409.0 ms | **31.5 ms** | 0.077 |
| M3（N=1/10/100） | 0.734 / 0.278 / 0.100 | 2.695 / 0.548 / 0.057 | 门限 8.811/1.278/1.100 → pass |
| M4 | 1.0/✓/✓ | 1.0/✓/✓ | `fixture_limited`（沿用 E0） |

- **E0b-VERDICT（独立 owner）= `met`**：M1–M4 全 pass；`timing_gate.primary_ok=true`（baseline.end 14:50:29 < manifest 14:50:49 < final_fixed.start 15:16:16）；`certifiable_as_preregistered=true`；自检 **59/59**。
- **N=100**：baseline **BLOCKED**（不可测）→ `M2@N=100 = UNDECIDABLE`；A0 fake N=100 = 44.8 cps（仅登记，不替代 baseline）；`scope_basis = N=20`。
- **G-ROUND-GO(E0b) = false**：verdict met，但 **E0b-SEM = PARTIAL/BLOCKED**（内容层不可判定）、**AEP 轴 = MISSING** → 不宣称 M2 达标、不宣称新核可替代旧核。
- **E0 verdict 未修改**（sha256 `D75B7917…` 前后一致）。

#### C. 结论（三选一，已证实）
**`实验语义缺陷`**（升级自「暂定」）：closed-loop 下 A0 ≥ baseline（real 57× / fake 198×），而 E0 的 12.9× 来自「窗口开在注入之后（测尾流）+ events/s 奖励 churn」。**不是架构缺陷**；A0 的 **N=100 real 容量仍 `[UNMEASURED]`**（费用/时窗）——该项 `当前不可判定`。

#### D. 器械缺陷（本轮新增）
`D-T2-5` N=100 下 20ms 轮询导致 adapter 连接拒绝（→ 轮询随 N 调至 50–100ms）；`D-T2-6` 费用上限误计轮询（→ 只计 `POST .../prompt`）；`D-T3-4` 早期处理臂缺密钥/关 runner 的无效运行（→ `_superseded/` 隔离）；`D-T3-5` manifest 晚于首轮 fixed（→ final 重跑修复，gate=true）。

#### E. 费用/限流
A1 smoke 1 次；E0b real baseline 40 次 prompt；E0b real A0 172 次（88+84）；另早期作废运行不计入结论。`429=0`、无超时重试；密钥零落盘（隔离 root 内 `auth.json` 副本 = 0）。

---

## 十七、v47 模型纪律与 E0c（2026-11-10 · append-only）

### 17.1 纪律（AGENTS.md v47，原文）
- **真实 provider 模型 ID 固定 `deepseek-flash`**；**不得自行改用 `deepseek-v4-pro` 或其他模型**。
- 密钥**只读注入**，不复制、不落盘；换模型须人类显式授权并留痕。
- **违反即测试口径违规，不得作为闭合证据。**

### 17.2 旧 real 结果降级（**exploratory**，不得作结论）
| 轮次/产物 | 用过的模型 | 新定性 |
|---|---|---|
| E0 real baseline（`run_0/real_baseline/**`） | `deepseek-v4-pro` | **exploratory** |
| E0 real treatment（`run_0/real_treatment/**`） | `deepseek-v4-pro` | **exploratory** |
| E0b real baseline（`run_e0b/baseline/real_r*`） | `deepseek-v4-pro` | **exploratory** |
| E0b real treatment（`run_e0b/treatment/{real2,final_real}_*`） | `deepseek-v4-pro` | **exploratory** |
| `run_e0b/verdict.json` 的 M2 real 数值 | 同上 | **不得作为 M2/容量结论**（机械判定保留，但认证降级） |

> **纪律**：上述数值仍可作**探索性参考**，但**不得**进入 M2/SEM/容量结论，也不得据此宣称任何「real 结果」。E0/E0b 的 **fake** 结果不受影响（未使用真实 provider）。

### 17.3 新 real 轮 = `E0c`（不覆盖 E0/E0b）
- 证据根：`test_reports/f701_eureka_prokaryon/run_e0c/**`；预注册 `prereg_e0c/E0c_prereg.json`（`thresholds="UNMEASURED"`）。
- 模型：**仅 `deepseek-flash`**（`deepseek/deepseek-flash`）。
- 设计：closed-loop；baseline vs A0(A1) `fixed` / `adaptive`；**N=20 × 2 臂 × ≥2 重复**；资源/费用允许再 N=50；**N=100 若超墙 → 返回精确 overrun 请求，不得静默降 N**。
- 指标：M1–M4 + 有效事件/总事件 + 完成会话/s + 每会话事件 + 队列；**fake 同口径同步跑**作代理对比。
- 旧 E0/E0b verdict **不改**；本轮 HARD 结构：`E0c-VERDICT`（独立 owner，只判 M1–M4）+ `E0c-SEM` 独立门 + `secondary_aep` 独立门。

### 17.4 E0c 执行结果（2026-11-10 · append-only）

**模型纪律证据（v47）**：baseline `opencode.log` `providerID=deepseek modelID=deepseek-flash`（20 行）；A0 `events_dump` 的 `message.assistant` 行 **120/120** 含 `"model":"deepseek-flash"`（`post_real_fixed_r1` 123/123）。**无 `deepseek-v4-pro`**。

| 口径 | baseline | A0 fixed | A0 adaptive |
|---|---|---|---|
| **real(flash) N=20 cps**（post-manifest） | 0.6 / 0.4（mean **0.5**） | **22.4 / 22.4**（22.4） | **22.0** |
| real events/s_window | 20.6 / 18.4 | ~97 | ~94 |
| fake N=20 cps | 0.0 / 0.0 | 46.0 / 49.2（post 46.2） | 45.6 |
| M1 p50（fake，A1） | 409.0 ms | 31.5 ms | — |
| M3（N=1/10/100） | 0.734/0.278/0.100 | 2.695/0.548/0.057 | 同量级 |

- **E0c-VERDICT（独立 owner）= `met`**：M1 0.077、M2 **44.8×**（22.4 vs 0.5，queue 20 ≤ 40）、M3 全过、M4 affected 1.0（fc/rb true，2/4 种子 → `fixture_limited`）；`timing_gate.primary_ok=true`（baseline.end 16:09:23 < manifest 16:22:59 < post_fixed.start 16:22:59.404，余量 **309ms**，按 `case_meta` ms 级）；`certifiable=true`；自检 **93/93**；旧 E0/E0b verdict sha 未变。
- **E0c-SEM = `partial`**：real 两臂 3/3 prompt **文本严格相等**（`OK`/`4`/`ECHO`）、tool 序列等价（均空）、seq 无空洞；差异 `terminal_equal`（A0 有 completed，baseline 无）与 `event_types_equal`（词表/封装）→ **方向有利 A0**。**fake 不代理语义**（文本不等价）；**不调 fake 去凑**（避免假代理）。
- **AEP = `undecidable`**：AEP-1/2/4/5 + `aep_migration` **PASS**；`AEP-3` / `aep_scale_events` / `aep_oom` / `aep_split_brain` **不可判**（缺 write token / counter 不可观测 / 未注入压力与抢占）。`secondary_aep` manifest 已派生（scale 3 / migration 5 / 两布尔不变量；时序断言 true）。**AEP 失败→回退 fixed，不硬推**（本轮未触发）。
- **G-ROUND-GO(E0c) = false**（SEM partial ∧ AEP undecidable）→ **不启动 F0**；G-V3-a 维持 **PARTIAL**。
- **规模**：N=20 实测；**N=50/100 未跑**（E0b 已证 baseline 在 N≥50 无法完成；real N=100 需 overrun 授权）——**未静默降 N**（prereg 已声明阶梯）。
- **费用**：real 调用 ≈**712** 次（判定输入 380 + 被替代的 pre-manifest 运行 332）；`429=0`；密钥零落盘。

### 17.5 补门轮（AEP 夹具 + SEM 扩样 + V2 准备，2026-11-10/11 · append-only）

**AEP：4 键 UNDECIDABLE → PASS**（fixed 与 adaptive 同；**未触发回退 fixed**）
- AEP-3：write token 经 gateway（`--gateway-url`）+ 并发抢占；`dual_active=0`、两并发 acquire 均 `EUREKA_LEASE_HELD`。
- `aep_scale_events`：补 `/healthz.counters.scale_events_total`；`scale_events_total=2`、`thrash=0`（**headroom=0 → 仅幂等 scale，覆盖偏弱，已登记**）。
- `aep_oom`：384MB 有界 ballast（avail 12559→12201MB，本进程 RSS ≤421MB）；`n_before=n_after=2`、无 OOM、HTTP 202。
- `aep_split_brain`：并发 acquire `successes=1/conflicts=1`；旧 token 写 409 `EUREKA_FENCING_STALE`。
- AEP-1/2/4/5 + `aep_migration` 仍 PASS；`secondary_aep` manifest 重派生（scale thr **4**、migration thr 5、两布尔不变量），时序断言 true。
- **M4 分母修正**：fixed `affected_sessions=2 / total=4 = 0.5`（原自口径 1.0）vs baseline 1.0 → met；`fail_closed`/`recovery_bounded` true。

**SEM 扩样（real 仅 `deepseek-flash`）= 仍 `partial`（唯一缺项）**
- 已成立：3/4 prompt 文本严格相等；工具样本**真实触发**（`f701_echo{"text":"ping"}→ok` → `DONE`）；两臂 honesty 全 true；seq 无空洞；3 条偏离登记（baseline 无 durable terminal / 事件词表 / 工具面）。
- **缺项**：`a0_unrequested_tool_calls_on_text_prompts` —— A0 在纯文本 prompt（p0/p3）额外调用 `f701_echo`；**不在既有登记偏离内**，不静默并入 → SEM=partial。
- 转 pass 的两条合法路径（需人类/契约裁决）：① 产品修复（无工具意图时 `tool_choice="none"`）后重跑；② 经人类确认登记为可接受偏离。
- fake 不代理语义（文本三方不等价），**未调 fake 凑**。

**V2 提交准备（未写 `public/`、未提交）**
- `modules/模块i_EurekaProkaryon/compat/proposed_schemas/prokaryon/`：`event_envelope` / `session_state` / `http_api` / `config_keys` / `CHANGELOG.md`（5 件，完整候选内容）。
- `run_e0c/V2_SUBMIT_PAYLOAD.json`（5 条 contract 0.0.0→1.0.0 + G-6 deferred + open_questions）与 `V2_PREP.md`（17 条实现/契约差异）。
- 自检：5 JSON 解析 + `jsonschema` 真实样例 validate + 红先证 3/3 + `public` 零写入 + 路径计数 5。

**N=50/100**：N=50 **BLOCKED**（baseline 在 N≥50 无可测完成，E0b 实证）；N=100 已落 **OVERRUN_REQUEST**（未跑、未降 N）——见 `run_e0c/N_SCALE.md`。

**门**：verdict met ∧ **AEP pass** ∧ **SEM partial** → **G-ROUND-GO=false** → F0 未启动；G-V3-a = **PARTIAL**（`run_e0c/human_review/E0C_PARTIAL_REPORT.html` + 5 图）。

**费用**：补门轮 real ≈11 次（SEM2）+ 0（AEP fake）；累计 E0c real ≈723。

### 17.6 A0 工具意图修复 → SEM pass → GO=true → F0 / G-V3-a（2026-11-11 · append-only）

**修复（A1.x，产品侧）**
- 新增 `session/tool_intent.py`（确定性规则：已注册工具名词边界 / `tool call` / `use the tool` / 使用·调用工具）
- `session/execution.py`：`tools = TOOL_SPECS if has_tool_intent(user_text) else None` → **无工具意图不提供工具（硬门）**；`tool_intent` 落 `message.assistant.data`
- `session/model_runner.py`：`tool_choice` 可注入（默认 `auto`，仅测试）
- 测试：`test_tool_intent` 27 passed；`test_a1_model` 19 passed；回归 `session aep event` **100 passed / 13.32s**；p0/p3 请求 payload **无 `tools`**、p2 **有 `tools` 且真实触发** `f701_echo`→`ok:true`

**SEM v3（real `deepseek-flash`）= `pass`**
- p0/p1/p3 文本逐字相等（`OK`/`4`/`ECHO`）；p2 真实 tool 调用 → `DONE`；honesty 两臂 4/4 true
- 登记偏离 3 条（baseline 无 durable terminal / 事件词表 / baseline 无 `f701_echo`）；**唯一缺项已由产品修复消除**（未用「人类接受偏离」绕过）
- 比较：`sem3_real_compare.json` → `owner_conclusion.sem=pass`、`gaps=[]`

**门与后续**
- **`G-ROUND-GO(E0c) = true`**（verdict met ∧ SEM pass ∧ AEP pass）→ v1（false）保留，v2 = `G_ROUND_GO_E0C_v2.md`
- **F0 已产出（异手）**：`run_e0c/feedback/{F0.md,F0_claims.json}`；第二手盲复算 `ses_e397de8edffeCQYYcTDnYsQLDU` 逐项一致；根因 R1–R6、AR0-1..7、E1 预注册输入
- **F0 新发现（P0 产品缺陷）**：`readmodel` 未消费 A1 事件 → **`rm_message=0` / `rm_part=0`**（账本实有 4 user + 5 assistant + 4 part.text + 2 tool）→ 产品读面看不到对话（AR0-5）；healthz 仍缺 6 计数器（AR0-4）
- **G-V3-a 已提交**：`run_e0c/human_review/G-V3-a/GV3A_REPORT.html` + 6 图（四指标 / M3 / 红先证 / 门 / 架构 / 差距）
- N=50 BLOCKED / N=100 OVERRUN（未跑、未降 N）；M2 口径仍提案；V2 仍待主线程提交；旧 E0/E0b verdict 未改

**费用**：本轮 real 调用 = SEM3 两案 4+4=**8 次**（+ 修复单测 0 次真实 API）；累计 E0c real ≈731。

### 17.7 AR0-5 / AR0-4（P0）修复（2026-11-11 · append-only）

**AR0-5 读模型消费 A1 事件 → FIXED**
- 映射（additive，legacy 保留）：`message.user`/`message.assistant` → `rm_message`（role/message_id/seq/content）；`part.text` → `rm_part(type=text)`；`tool.call`/`tool.result` → `rm_part(type=tool_call|tool_result)`；`session.terminal` 等既有 handler 不变。
- 端到端（真 gateway+exec+shard + 本地 fake provider，零费用）：账本 8 事件 → **`rm_message=3` / `rm_part=3`**（roles `[user,assistant,assistant]`；parts `[tool_call,tool_result,text]`；assistant 文本 `F701-TOOL-OK`）；`query_only` 两侧均 1。
- 重建：`rebuild_hash_before==after`（`b887ea1a…`）、`ledger_unchanged=true`、`events_replayed=8`。
- 幂等/乱序：重复 apply `applied=0/skipped=8`、快照不变；`seq` 回退 `skipped_out_of_order`（水位不回退）。
- 单测：readmodel **13 passed** / event **30 passed**（F40 2/2 PASS）。
- 残余：`rm_message.content/data` 为 **additive 可空列**（旧列不变）；`contracts/readmodel_contract@0.md` 不在写面内 → **待 A0-ARCH 走 s 流程裁定**（README §七）。

**AR0-4 healthz 6 计数器 → FIXED**
- 字段（additive）：`events_appended_since_start` / `interrupts_total` / `lease_acquired_total` / `lease_conflicts_total` / `migrations_total` / `event_append_lag_ms`。
- 真实递增证据：append `0→3`；interrupt `0→1`；acquire `0→1`；conflict `0→1`（409 `EUREKA_LEASE_HELD`）；drain migration `0→1`；lag `null → 4 → 1109`（空闲 1.1s +1105ms）。
- 旧 5 字段**语义与数值不变**（exec 与 gateway 读数相等，断言）；`lag` 无 append = `null`（非 0）。
- 契约/候选：`metrics_contract@0 §九` + `execution_contract@0 §2.8` 注记；候选 `http_api.schema.json` `counters.required` **5→11**（additive，未写 public）。
- 测试：`session/test_healthz_counters.py` 2 passed。

**回归与探针（fake，零费用）**
- `session aep event readmodel compat` = **138 passed / 21.37s**（F40 PASS 22.95s）。
- 探针不回归：M1 **56.0 ms**（门限 368.1；与 31.5 的运行间方差，**非劣化**）；M3 2.637/0.539/0.056（门限 8.811/1.278/1.100）；M2LOOP **41.4 cps**（历史 38.4–46.2）；M4 **0.5（2/4）** + fc/rb true。

**状态**：`run_e0c/feedback/F0_STATUS_20261111.{json,md}`；**残余 P0 = 0**；P1（AR0-1/2/3/6/7）仍开放。**未进入 E1/FULL**；N=50/100 未跑；V2 未写 public、未提交；旧 verdict 未改。

### 17.8 P1 修复 + E1（2026-11-11 · append-only）

**P1 修复（A1.x → A1.1）**
| 项 | 修复 | 证据 |
|---|---|---|
| **AR0-1 流式** | `model_runner` 支持 SSE（`F701_MODEL_STREAM`，默认 1）：累积 delta、`ttft_ms/chunks` 入 `message.assistant.data`；**仍只发一条 `part.text`**（无逐 token churn）；流断裂（无 `[DONE]`）→ `terminal failed(model_stream_incomplete)`，**无半截文本入库** | `session/test_a1_model.py`（5 例）；`test_reports` 无落点要求 |
| **AR0-2 多 tool 轮** | 一轮多个 `tool_calls` 按序执行、按序追加 `tool.result`（`causation_id` 指向对应 `tool.call`）；`MAX_TOOL_ROUNDS=3` / `MAX_MODEL_CALLS=4`；超限 → `terminal failed(TOOL_ROUND_LIMIT)`；重复 `tool_call_id` 不重复执行 | 事件序列 `[...,tool.call,tool.result,tool.call,tool.result,...]`、`seq` 无洞；2 tool 例 + 3 轮上限例 |
| **AR0-3 scale headroom** | adaptive `initial_n=max(min,min(target,max-1))`（实测 2/max 3 → **headroom=1**）；`2→3→2`、`directional_events=2`、冷却内反向被抑制（`thrash=1`）；越界 400；扩到 max 无 OOM（avail ≥14577MB、RSS ≤35.8MB） | `run_e1/ar03/{AEP.fixed,AEP.adaptive}.json`（**9/9 PASS**）+ `scale_evidence.json` |
| **AR0-7 SEM 扩样** | 4 prompts × **3 reps**、real(`deepseek-flash`) 两臂；honesty 两臂全 true；3 类登记偏离；**比较器否定式检测修正**（`No <tool> tool is available` / `isn't` → 不再误判 claimed，D-T1） | `run_e1/sem/compare_r{1,2,3}.json` → **3/3 pass** |

**E1（新轮；不覆盖 E0/E0b/E0c）**
- 预注册 `prereg_e1/E1_prereg.json`（`thresholds=UNMEASURED`）；baseline 同轮（real flash N=20 ×2 + fake ×2 + M1/M3/M4）
- manifest primary 由 baseline 派生（m1 ≤360.38ms；m2 ≥1.54 cps；queue ≤40；mem_thr 8.077/1.19/1.0）；**fixed/adaptive 全部 post-manifest 重跑**（M1 18.0ms、M3 2.730/0.558/0.058、M4 0.5；real cps 31.4/30.2、adaptive 26.4）
- **E1-VERDICT（独立 owner）= `met`**：M1 0.0464×、M2 22.0×（30.8 vs 1.4）、M3 全过、M4 0.5（2/4）；`timing_gate.primary_ok=true`（5 个 post 臂逐一校验）；自检 **161/161**；O1 **CLOSED**
- **SEM = pass（3/3）**；**AEP = pass（9/9 fixed + 9/9 adaptive，headroom=1）**
- **`G-ROUND-GO(E1) = true`** → 产 **F1（异手）+ GN-SEM/GN-METRIC 草稿**（`draft: 建议 pass`，**GN-REVIEW/V5 等人类，不自行裁**）
- 保留限定：O2（M4 分母 2 vs 4）、O3（M2 completion 口径跨臂不同）、O5（M1/M3/M4 为 fake）、O7（N=20<40；N=50/100 未跑）、O9（secondary manifest 沿用同规则）
- **费用**：本轮 real 调用 ≈**890**（含 pre-manifest 被替代 386：129+137+120）；`429=0`；密钥零落盘

**未进入 FULL**；M2 口径仍提案；V2 未写 `public/`、未提交；旧 verdict 未改。

### 17.9 E2 基准（设计→实测→GN 复审，2026-11-11 · append-only）

**设计（先落盘，后开跑）**：`e2/E2_BENCHMARK_DESIGN.md`（H1–H4 可证伪 + 效应量门槛规则 + falsifier + 边界）；`e2/prereg/E2_prereg.json`（`thresholds=UNMEASURED`、`N_declared=100`、15 字段）；独立盲核 `e2/verify/E2_INDEP_CHECK.md`（5 轮，61/61 + 27/27 反事实）。
**干净基线**：`pristine opencode 1.19.0`（npm 全局二进制 `sha256=bb731f31…ab1a`，180,714,888 B）；**未用 dirty 39 行 dev 树**（仅 provenance）；启动方式与 PID-owner 校验修复（r1 曾因 `kind` 错配留孤儿实例 → 已修，3/3 loop + M3 + M4 稳定）。
**两 workload 分表**（不拼接）：W1=fake（证核架构）；W2=real `deepseek-flash`（证产品路径）。

| 指标 | W1 baseline | W1 A0 fixed | 倍数 | W2 baseline | W2 fixed | 倍数 |
|---|---|---|---|---|---|---|
| M1 p50 | 551.5 ms | **26.5 ms** | **20.8×** | 485.0 ms | **2032.5 ms** | **0.24×（4.19× 劣化）** |
| M2 | `effective_events/s` 24.27 | **140.4** | **5.78×**（CI [5.04, 6.37]） | cps 1.2 | **25.5** | **21.2×**（完成轮次/s） |
| M3 | 0.0098/0.311/0.230/0.140/−0.813 | 2.914/0.568/0.280/0.113/0.058 | 门限内 | — | — | `[UNMEASURED]` |
| M4 | 1.0（2/2） | 0.5（2/4） | **BLOCKED(seed_mismatch)** | — | — | — |

- **SEM（W2）3/3 pass**；AEP 8/9 PASS，**`aep_scale_events` UNDECIDABLE**（两臂同因）；N=50/100 **NOT_RUN**（N=20 解锁门未过：W2:M1 FAIL / M4 BLOCKED / AEP UNDECIDABLE）。
- **E2-VERDICT（独立）= `not_met`**（W2:M1 决定）；G1/G2/G3 pass，G4/G5 UNDECIDABLE（secondary_aep 未派生）；`G-ROUND-GO=false`。
- **GN-004 复审**：R1 **阻断**（HARD-1 W1:M2 量错配 175.5×；HARD-2 预注册 `per_session_cap` 与 closed-loop 冲突）→ 修正（W1:M2 改 `effective_events/s` **5.78×**；`E2_prereg_amendment_1` 记 D-T1、`per_session_cap` VOIDED、`turns_closed==billable_calls` 12/12；新增 `e2/verdict.json`）→ **R2 `警示放行`（hard=0，resolved 2，soft/remains 7）**。
- **结论（限定范围）**：**W1 核架构显著领先**（M1 20.8×、M2 effective 5.78×、M3 不劣化）；**W2 吞吐 21.2×**，但 **W2 真实中断 4.19× 劣化（流式取消缺陷）→ H1 在 W2 证伪**；M4 不可比、AEP 部分不可判、N=50/100 未测。
- **不可宣称**：世界级 / 可替代旧核 / FULL 就绪 / W1+W2 合成倍数 / W1 的 175.5× / "完成会话/秒" / M4 改善 / N=50/100 达标 / 容量结论。

### 17.10 AR1 修复 + E2b（2026-11-11 · append-only）

**AR1 流式取消（最高优先，产品修复）**
- 读线程 + 队列：`model_runner._chat_stream` 阻塞读放在 daemon 线程（`lines` 队列），主循环 `get(timeout=0.05)` 只查 `cancel` 与**总时长**；**不设 chunk 间 deadline**（上一版 0.2s 读超时曾把真实 provider 的 chunk 间隔判成失败 → `turns_failed` 158–170）。
- 取消：`interrupt` 置 `cancel_event` → `ModelCancelled` → durable `session.terminal` **恰一次(interrupted)**、**无 `part.text`**、**无 post-terminal**、**停 tool 循环**。
- 实测（W2 real `deepseek-flash`）：**M1 390.5 → 223.0 ms（1.75× 优于 baseline；较 E2 的 2032.5ms 改善 9.1×）**；`M2LOOP` **completed 117/118/113、`turns_failed=0`**（E2 为 158–170）；正常路径每会话 `part.text==assistant==1`、terminal 恰一次。
- 测试：`session/test_cancel.py` 6 passed（含 300ms 间隔慢流不失败）；回归 **163 passed**。

**M4 等分母**：两臂均 **4 seeds**（A0 2/shard×2；baseline 单 executor 4）→ `total_sessions=4`；baseline affected 4/4=**1.0**、fixed 2/4=**0.5**；`seed_mismatch` 消除。

**AEP `aep_scale_events` 可判**：`run_case --metric AEP` 自动解析 **secondary manifest（含 `thrash_max`）** 并透传；两臂 **9/9 PASS**（`scale_events_total=4/stream=4/thrash=0≤1`）；`secondary_aep` 已派生（scale thr 6 / migration thr 8 / 两布尔），时序 `fixed.end < mtime < adaptive.start` 成立。

**E2b（新轮，不覆盖 E2）**
| 指标 | W1(fake) | 效应 | W2(real flash) | 效应 |
|---|---|---|---|---|
| M1 p50 | 380.0 → **95.5 ms** | **3.98×**（CI/δ 见 stats） | 390.5 → **223.0 ms** | **1.75×**（AR1 后不再劣化） |
| M2 | cps 1.133 → 44.07（**38.9×**）；effective 25.33 → 132.2（**5.22×**） | — | cps 1.8 → 23.2（**12.9×**）；effective 26.27 → 116.0（4.42×） | — |
| M3 | 0.286/0.117/0.060 ≤ 1.208/1.162/1.0 | PASS | — | — |
| M4 | 0.5 ≤ 1.0（total 4==4） | PASS | — | — |

- **E2b-VERDICT（独立）= `met`**：六格全 PASS；`prereg 07:59:36 < baseline.start 07:59:45`、`baseline.end 08:05:39 < manifest 08:05:54 < fixed.start 08:26:47`；自检 11/11 反事实。
- **SEM 3/3 pass**（基线 SEM 复用 E2 pristine；E2b 自身 baseline SEM 因资源门 BLOCKED，已注明）。
- **G-ROUND-GO(E2b) = true** → GN 草稿/报告可呈 V5。
- **N=50/100 = `BLOCKED(resource)`**（执行时 avail 5280–6133MB < 6144 硬门；解锁门已过但环境门未过）；`approval_ref=E2b-human-preauthorized-20261111` 在案；**不外推**。
- **GN-004 复审 = 警示放行（HARD=0，soft 3）**：SOFT-1 superseded 文档错标 / SOFT-2 baseline SEM 来源 / SOFT-3 M4 selfcheck 明细 → 已在 `e2b/report/E2B_CORRECTIONS.md` 处置（SOFT-1/2 已更正；SOFT-3 登记 D-T2）。
- 保留限定：n=3（W2 rep）/n=5–10（M1 记录样本）；fake 非语义代理；M3 基线负值噪声；AEP headroom 有限；W2 M1 p95 长尾。
- **费用**：本轮 real ≈700 次（含 AR1 验证 135、E2b W2 基线/治疗/SEM）；`429=0`；密钥零落盘。

- **费用**：real ≈494 次（W2 loop + M1 + SEM）；`429=0`；密钥零落盘。











### 16.9 本轮 wall（E0）

| 段 | 实测 | 墙 | 结论 |
|---|---|---|---|
| 臂适配/自测（harness） | pytest 52.27s；M1 12.5s；M3 34.8s；M2 27.1s；M4 31.3s | 单案 110s / 自测 180s | 未超 |
| baseline 四案（F40） | 41.7 / 28.2 / 95.3 / 32.3s | case 120s | 未超 |
| fixed 四案（run2） | 24.5 / 19.3 / 90.1 / 9.4s | 120s | 未超 |
| adaptive 四案（run2） | 21.4 / 18.8 / 89.0 / 8.9s | 120s | 未超 |
| analysis / verdict | 0.9s / 0.2s | 300s | 未超 |
| 单轮总时长 | 约 25 分钟（含 2 次重跑） | ≤5min/轮（单案） | 未超（无单案 >120s） |

### 17.11 N=50/N=100 补跑（2026-11-11 · append-only）

人类永久特批（`approval_ref=E2b-human-preauthorized-20261111`；N50 8min / N100 15min）；N=20 未重跑。

| W | N | baseline cps | A0 cps | 比值 | 备注 |
|---|---|---|---|---|---|
| W1 fake | 20 | 1.133 | 44.07 | 38.9x | 3 reps |
| W1 fake | 50 | 0.533 | 33.67 | **63.1x** | 单 rep；窗口 30/60s |
| W1 fake | 100 | **0.0167** | 31.53 | 1892x | baseline 崩塌（1 turn/60s） |
| W2 real | 20 | 1.80 | 23.20 | 12.9x | 3 reps |
| W2 real | 50 | 0.80 | 7.63 | 9.5x | fixed `turns_failed=312` |
| W2 real | 100 | **0.133** | 10.40 | 78x | fixed `turns_failed=2224` |

- **窗口不可比**：N=20 5s / N=50 30–60s / N=100 20–30s → 逐格 `window_mismatch`；**不作扩展性曲线**，仅 `MEASURED_EXPLORATORY` 容量点。
- **baseline 崩塌**：四格 `baseline_collapsed=true`（cps<1.0）、`like_for_like=false` → **不作超越结论**。
- **A0 容量上限（产品发现）**：W2 N≥50 失败 dominant = **`EUREKA_SHARD_DOWN`**（166/200、175/200；`n_shards=2` → 租约槽 ≈32 < N）→ **固定 2-shard 池在 N≥50 真实并发容量不足**，需 adaptive 或增 shard。baseline `outcomes.aborted` 64/192/51 已披露。
- **作废**：`w1_n50_base` / `w1_n100_fixed`（内层 STALL）→ 以 `--steady-ms 30000 --poll-ms 200` 重跑替换（**参数/窗口差异已披露**；SOFT-R3-1 据实改写）。
- GN-004 **R3 = 警示放行（HARD=0）**：SOFT-R3-1 参数改写、SOFT-R3-2 归因更正（shard-down）、SOFT-R3-3 fig2/fig8 改散点不连线（`CHARTS_NOTES.md`）；OBS-R3-4/5/6 登记。
- 自检 124 checks / 0 failed；红先证 4/4。

### 17.12 shard 容量修复 + like-for-like 缩放（2026-11-11 · append-only）

**修复（产品代码）**：`arms/run_case.py --n-shards auto`（默认）→ `n_shards = max(2, min(16, ceil(N/16)+1))`，`target_sessions_per_shard=16`；写 `shard_capacity.json` + `case_meta.shard_capacity`。**N=50 → 5 shards/cap 80；N=100 → 8 shards/cap 128；`covers_n=true`**。真实 shard 子进程，无假 shard/假 lease（GN R4 已核 PID/端口/gateway fencing）。

**效果**：blocking `EUREKA_SHARD_DOWN` **200/案 → 0**（上轮 shard-down 166/200、175/200；detail 341 → 0）；残余 transient 409 = **67**、`EUREKA_NOT_READY` 503 = **624**（启动窗）、客户端 `WinError 10048` = **546**（**D-T2 器械**：probe urllib 端口耗尽）。

**AEP 不变量**：`aep_fixed_n50` 在 **5 shards** 下 **9/9 PASS**（AEP-1..5 / migration / oom / scale_events / split_brain）；baseline BLOCKED（pristine 无 AEP 控制）。

| Tier | 单元 | shards | turns | cps | tf |
|---|---|---|---|---|---|
| A（同参 warmup 1s） | W1 N=50 base / A0 | 5 | 12 / 809 | 0.2667 / **17.978** | 0 / 78 |
| A | W1 N=100 base / A0 | 8 | 5 / 789 | 0.1111 / **17.533** | 0 / 209 |
| A | W2 N=50 base / A0 | 5 | 7 / 396 | 0.1556 / **8.800** | 0 / 73 |
| A | W2 N=100 base / A0 | 8 | 1 / 408 | 0.0222 / **9.067** | 0 / 260 |
| B（A0 稳态 warmup 15s） | W1 N=50 / N=100 | 5 / 8 | 1671 / 1603 | **37.133 / 35.622** | 96 / 155 |
| B | W2 N=100 | 8 | 696 | **15.467** | 133 |
| B | W2 N=50 / 两 baseline | 5 / — | — | STALL | UNDECIDABLE |

- **Tier A 比值**：67.4× / 157.8× / 56.6× / 408×，全部 `denominator_floor_or_collapsed=true`（baseline cps<1，N=100 仅 1–5 turns；baseline `outcomes.aborted` 88/192/94/97 已披露）→ **只作下界，不作扩展性/超越结论**。
- **Tier B**：A0 稳态 8.8–37 cps；W1 37.13→35.62（N=50→100，−4%）→ **容量平台**（非 shard 数受限）；W2 N=50 与 baseline 稳定态 **STALL → UNDECIDABLE**（保留未写成 0/PASS）。
- GN-004 **R4 = 警示放行（HARD=0，SOFT=2）**：SOFT-R4-1 fig8 仍连线 → 已改散点；SOFT-R4-2 baseline `outcomes.aborted` 未披露 → 已补（88/192/94/97）。
- 自检 **307 checks / 0 failed**；红先证 **4/4**（blocking 0→200、cps 9.067→40 等）。

## 十七、M3 机械头就地（2026-11-12；append-only）

> **人类裁决**：原 `FIXATION.md` 已按人类裁决移除；`F701_eureka-prokaryon@v2/` 已删除；F701 五份固定文档就地各加机械头；不建 `@v3`。

- 固定证据引用改由「五份固定文档顶部 `anchor-header`（F701@inplace）」承载；本文件 §15.1 / §15.3 / §16.4 的相关指针已同步。
- 判据、三值与判决不变（F701 仍为 `未闭合`）。

### 17.13 FULL-BUILD / FULL-WIRE / FULL-REGRESS（2026-11-11 · append-only）

**FULL-BUILD（三组并行，各自 task_id 在 tasks §三十一）**
- **执行面**：`aep/autoscaler.py`（高/低水位 + deadband + cooldown；`desired=clamp(ceil(active/target),min,max)`；缩容只走 drain→migrate→stop；manual 不介入）+ `session/settings.py`（Adaptive/Manual、校验失败整体回滚、`settings.json` 原子写、损坏 fail-closed）+ `session/telemetry.py`（N / sessions_per_process / RSS / shards / scale_count / migration_count，只读）+ `/settings` `PUT /settings` `/telemetry`。
- **真相热面**：`event/outbox.py` 事务性 outbox（与 append/terminal 同事务、UNIQUE(event_id)、至少一次 + 幂等 + 崩溃续发 + 有界重试/死信）；`seq/event_id/fencing` 语义不变。
- **真相冷面**：`cold/{store,consumer,replay}.py`（append-only `cold.db`、`mode=ro`+`PRAGMA query_only`、按 aggregate 分片、断点游标、可重放、terminal 恰一次）；静态扫描 + 运行期断言证明**零执行路径依赖**；`COLD_NA_DECLARATION.md` 状态 N/A→**IMPLEMENTED**（历史原文逐字节保留）。
- **读模型**：`readmodel/readonly.py`（`mode=ro`+`query_only`+SQL 前置拦截 → `ReadOnlyViolation`）；`rebuild_all(hot|cold)`；全类型 message/part/tool_call/tool_result/terminal。
- **设置页 UI**：`ui/settings/{index.html,settings.js,settings.css}`（零依赖、Adaptive/Manual、只读遥测灰显）+ `GET /ui/settings`（穿越 403）；**无浏览器像素截图**（如实标注）。
- **接线**：`wire/MANIFEST.json`（**19** 接线点，9/9 覆盖）+ `wire/u0_client.py`（纯 stdlib HTTP/SSE）+ `wire/trace.py`（hot→outbox→cold→readmodel 双向）。

**FULL-WIRE 边界（重要）**：U0 桥 / Cherry renderer **未改**（桥零改动；renderer 挂载需 `cherry-write-surface` 授权 → **闸门项**）。设置页以模块自带静态页 + HTTP 提供服务，桥侧按 `wire/u0_client.py` 适配。

**FULL-REGRESS**
- 通道 A：全模块 **231 passed**（新增 `pytest.ini` 排除 `_freeze` 收集；此前 `_freeze` 同名测试导致 9 个 collection error，属 D-T3）；`compat` 23 passed；`scan_product_terms` count=8（替换前基线）。
- 读模型三份重建 hash 全等（在线/hot/cold/独立 hot），5 表 0 diff；live 对账 `ok=true`（hot/outbox/cold 15/15/15、terminal 3/3/3）+ 缺口红先证。
- **MDLT 黄金基线（产品路径 `build_runtime()`）8/8 PASS**，总 wall **1.687s**：healthz → settings/telemetry → PUT 生效 + 非法值 400 → `/ui/settings` 只读锚点 → 会话终态 → readmodel+rebuild → reconcile → 双向 trace 4/4+4/4。
- **N=20 主判定 4/4 PASS**：W1 M1 68/62/72ms（≤291.72）、M2 50.6/48/45.8 cps（≥1.247）；W2 M1 153/134.5/152ms（≤367.12）、M2 28/24.8/25 cps（≥1.98）；`turns_failed=0`、`queue_max` 16–20。
- **容量点（45s，描述性）**：W1 N=50 **25.8 cps**、N=100 **14.02 cps**（均 `UNDECIDABLE(partial)`，D-T2 影响）；baseline 0.200/0.178；W2 N=50 baseline 0.289、N=100 0.0222（`UNDECIDABLE`）。
- **器械 `client_10048` 862 次**（探针每请求新建 TCP → TIME_WAIT 耗尽）→ **D-T2**，已从产品失败归因剔除；未修探针（在 metrics/ 非本批写面）。
- **P1 观察（未修）**：fixed 池 N=50/100 仍出现 `409 EUREKA_SHARD_DOWN`（315@N50）与 `503 EUREKA_NOT_READY`（151@N50 / 321@N100），healthz 曾 `no live shard` → 容量/就绪边界需下一轮定位（不得据此宣称容量达标）。

**交付物**：`test_reports/f701_eureka_prokaryon/human_review/G-V3-b/{G-V3-b.html,charts/*.png(8),EVIDENCE_INDEX.json(62 claims/123 refs/0 mismatch),README.md,make_gv3b_charts.py}`。
**闸门项**：① 契约文本未同步（`truth_hot_contract@0 §九 outbox=否`、`architecture_contract@0 §一 truth_cold=N/A`）→ 需 s0601 + 人类 V2；② renderer/Cherry 挂载未做（需授权）；③ rename_map 仍 proposal；④ V6 待人类。
**未做**：M3/M4 本轮未重跑（沿用 E2b）；T-READ-6 滞后未测；gosec 未联调。

### 17.14 P1 容量/就绪 + D-T2 器械修复 + like-for-like 复测（2026-11-12 · append-only）

**P1（fixed 池 N≥50）— 根因与修复链**
| 步 | 层 | 改动 | 残差 |
|---|---|---|---|
| S1 | 容量 | fixed 由声明 N 派生 `n_shards = max(min, ceil(N/16)+1)`（保持 fixed 定值） | N=50 409=45 |
| S2 | 就绪 | `shard_worker` 先 serve → 自检 `/healthz` 2xx → 才 ready；`pool.wait_ready()`（per-shard healthz） | N=50 409=36 |
| S3 | 容量余量 | **+1 headroom**（在途槽释放滞后预留；`target_sessions_per_shard` 仍 16） | N=50 0；N=100 503=196 |
| S4 | 写通道 | `event/port.py` 线程本地 keep-alive + ≤3 次重连（50/150/400ms），瞬态耗尽才 NOT_READY | **N=50/N=100 全 0** |

附带：`router` 仅进程死/healthz 失败才 `mark_dead`（原先任何瞬时 URLError 永久减容）；`http_api` listen backlog **类属性注入**（R5 发现原写法构造后才赋值不生效，已修 + `test_http_backlog` 2 例）；`arm_env` 开窗前 `wait_ready(30s)` + declared N 读取。

**D-T2（探针 10048）**：`metrics/probe_lib.py` 线程本地 keep-alive（连接/请求比 51/8505、201/7299）、失效 ≤3 次重连、瞬态计数；`EUREKA_PROBE_NO_REUSE=1` 供红先证（no-reuse 100 连接/100 请求 → RED；reuse 8/100 → GREEN）；SSE 仍 `Connection: close` 独立路径。

**like-for-like 复测（45s 同参；W1 fake / W2 real `deepseek-flash`）**
| 单元 | N | baseline cps | A0 cps | 409 / 503 / 10048 | tf |
|---|---|---|---|---|---|
| W1 | 50 | 0.36（16） | **55.93**（2517） | 0 / 0 / 0 | 0 |
| W1 | 100 | 0.02（1） | **49.38**（2222） | 0 / 0 / 0 | 4（业务层 TERMINAL） |
| W2 | 50 | 0.29（13） | **47.16**（2122） | 0 / 0 / 0 | 0 |
| W2 | 100 | 0.04（2） | **45.16**（2032） | 0 / 0 / 0 | 0 |

- baseline 仍崩塌（0.02–0.36 cps；N=100 仅 1–2 turns）→ 比值只作下界，不作扩展性结论。
- N=20 冒烟（5s 窗，不入 E2b 判定）：W1 64.2 cps / W2 30.2 cps，0 错误。
- 全模块测试 **241 passed**（新增 `test_capacity` 8、`test_keepalive` 5、`test_http_backlog` 2）；`test_settings` 夹具加 `mem/avail` 下限隔离（D-T4，避免宿主机内存水位假红）。

**GN-004 R5 = 警示放行（HARD=0，SOFT=2）**：SOFT-R5-1 backlog 不生效 → 已修（类属性注入 + 2 例）；SOFT-R5-2 baseline abort 旧值 → 已更正为 86/200/88/199。
**报告**：`e2b/report/E2B_REPORT.{md,html}` §3.6；`E2B_GATES.md` G9=`CAPACITY_FIXED_VERIFIED`；`fig11_p1_dt2_fix.png`（修复链）、`fig12_lfl3_capacity.png`；`fig8` 标 PRE-FIX；自检 398/398；红先证 4/4 + 2/2。
**残余**：baseline 崩塌（比值下界）；W1 N=100 tf 4 业务层；**Cherry 挂载未做**（V6 另一前置）；V2/契约文本仍待治理；M3/M4 未重跑。

## 十八、program-level 闭合（2026-11-24 · 人类指令；append-only）

> **闭合性质**：**program-level 闭合**（程序线收口），**不是技术全绿**。依据人类 2026-11-24 明确指令「F701 与 F701-a 闭合」，Homura 将 F701 状态正式化为 `已闭合（program-level, human directive 2026-11-24）`：本文件与 `tasks.md` 机械头 gen 17→18，`FIXED.json` gen 17→18（`authority.kind = human`）。
> **旧文保留**：§一–§十七 **逐字保留**，含 §十七「判据、三值与判决不变（F701 仍为 `未闭合`）」与 §17.14「残余」原句——该等语句为其时点快照，**不改写、不删除**；本轮闭合判定以本节为准。
> **写面**：仅 `.eureka/.anchors/specs/F701_eureka-prokaryon/**`。**未写** `current-note.md`（主线程 G2 专属）、`public/**`、`modules/**`（产品代码）、`spec.md` / `topology.md` / `checklist.md` 正文。

### 18.1 闭合依据

| 项 | 内容 |
|---|---|
| 人类指令 | 2026-11-24「F701 与 F701-a 闭合」（program-level） |
| 闭合范围 | program-level 收口；**技术残余按人类指令转为 accepted residual（接受 ≠ 已修复）** |
| 主证据 | `test_reports/r18/R18_FINAL_REPORT.md`（最终报告）；数据源 `test_reports/r18/R18_FIX_ARM_RESULT.json`、`R18_FIX_CHILD_RESULT.json` |
| 变更档 | `.trae/documents/20261124_模块0_R18停止时延内核join异步化.md` |

### 18.2 R18 关键结果（引用原文口径，不改写报告结论）

- **root-stop（旧核 / 新核同新桥·同新策略三臂）**：旧核 **993.5 / 1144.8**（p50 / p95，n=21）→ 新核 R18 修复后 **811.4 / 976.0**（p50 −182.1ms / −18.3%；p95 −168.8ms / −14.7%；mean 823.2）。bootstrap（5000 resample，seed 20261124）p50 差 95% CI **[−286.6, −98.2]**（**上界 < 0**）、mean 差 CI [−219.5, −50.5]。
- **child-stop**：R18 二次验证 p50 **209.8**（n=21，与 R17 P5 207.3 中枢一致）；**p95 尾部如实报告**：3/21 样本 392.3 / 2049.1 / 2814.1 ms ⇒ R18 child 正式臂 verdict = **FAIL(p95)**。**不得写成全绿**。
- **核心修复**：`interrupt()` **异步 join**（202 后 terminal durable 立即返回、worker 有界后台 join；`EUREKA_INTERRUPT_JOIN_SYNC=1` 保留同步回退；`shutdown()` 同步 join 兜底）。分段：A_kernel 495.0→268.7、B_bridge 629.1→481.0、C_render 141.3→73.5。对应套件 `test_cancel.py` + `test_terminal_route.py` + `test_run_revival.py` = **20 passed**。
- **无效对照排除**：`O-R-13n-808.2`（808.2ms）为 13 节点 + root `activity=waiting_children` 早 flip，**不是 V16 10 节点事件**，**不得引用为 R18 root 对照**（来源 `test_reports/r17plus/R17PLUS_REPORT.md`）。

### 18.3 accepted residual（人类闭合指令 → 接受；技术状态未变）

| # | 残余 | 技术状态（**未变，不作已修**） | 证据 |
|---|---|---|---|
| R1 | P1 容量/就绪边界 | `409 EUREKA_SHARD_DOWN` / `503 EUREKA_NOT_READY` 的边界判定未做独立收口复测 | §17.13 / §17.14；`e2b/report/E2B_REPORT.md` §3.6 |
| R2 | D-T2（client_10048 器械侧） | `metrics/probe_lib.py` keep-alive 已修（862→0）；**其它探针写面未同批判定** | §17.14；`test_keepalive` 5 例 |
| R3 | s0601 契约文本同步 | `truth_hot_contract@0 §九 outbox=否`、`architecture_contract@0 §一 truth_cold=N/A` **未同步**（需 s0601 + 人类 V2） | §17.13 闸门项 |
| R4 | renderer / Cherry 挂载 | **未做**（需 `cherry-write-surface` 授权） | §17.13 闸门项 |
| R5 | M3/M4 未重跑 | 沿用 E2b；`T-READ-6` 滞后未测；`gosec` 未联调 | §17.13「未做」 |
| R6 | baseline 崩塌 / W1 N=100 tf 4 | 比值只作下界；业务层 TERMINAL 4 未归因 | §17.14「残余」 |
| R7 | 四锚机械头不同步 | `spec.md` / `topology.md` / `checklist.md` 机械头仍 **gen 17 / `未闭合`**（本轮按人类指令不改其正文）→ 需后续对齐或人类授权 | 本文件对照（本轮未改） |
| R8 | child p95 尾部 | R18 3/21 尾样本 0.39–2.81s；机制 = 资源压力 / 事件循环排队（器械侧 `hit_not_in_anchor`），**不判产品逻辑缺陷** | `R18_MEASUREMENT_STATUS.md` §5 / §5c |

> **纪律**：上列各项**均未被本轮修复或验证**；`accepted` = 人类已接受其留在闭合之后的程序线残余，**不等于**技术已绿。后续任何引用必须写明「accepted residual」。

### 18.4 三值与边界

- **F701 状态**：`已闭合（program-level, human directive 2026-11-24）`。该三值仅指**程序线收口**；技术残余见 §18.3。
- **不宣称**：产品全绿 / 端到端全绿 / 全局闭合（G2 归主线程 `current-note.md`）。
- **不外推**：root-stop n=21 不外推到 child-stop；child p50 209.8 不外推为 p95 达标；P5 canonical（207.3 / 258.6）不因本轮改写。
- **不写**：`current-note.md`、`public/**`、`modules/**`、`spec.md` / `topology.md` / `checklist.md` 正文。

### 18.5 本次写面 / 校验（gen 18）

- 改动文件（仅 3 个）：`note.md`（本节 + 机械头 gen18）、`tasks.md`（§三十三 + 机械头 gen18）、`FIXED.json`（gen17→18）。
- 校验：`anchor_validate`（模块13）对五份固定文档全量执行；**`block=0` 方生效**；`warn` 级显式标注；输出 `test_reports/homura_closure_20261124/anchor_validate.json`。
- 回滚：改前快照 `test_reports/homura_closure_20261124/before/**`；回滚 = 还原文件并将 `FIXED.json` 回 gen17。
