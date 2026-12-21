# F701 · eureka prokaryon · 证据面（checklist.md）
```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "s5",
  "claims": [
    {
      "id": "F701.eureka-prokaryon.doc.checklist",
      "subject": {
        "kind": "document",
        "id": ".eureka/.anchors/specs/F701_eureka-prokaryon/checklist.md"
      },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "Homura"
      },
      "asserted_at": "2026-11-12T08:08:53+08:00",
      "generation": 17,
      "supersedes": "F701.eureka-prokaryon.doc.checklist",
      "status": "declared",
      "body_hash": "sha256:979b936b9db00131100715fa9b91c4ef06c9cca115d85983c2f3d685cb68cc23",
      "evidence": [
        {
          "kind": "report",
          "ref": ".trae/specs/F701_eureka-prokaryon/GN004_F701_R7_SUMMARY.md",
          "hash": "sha256:0bc99faee9ee9e09c72d6c43ad2b4f5f9e1faf6e71e684694d810abc0465f5be"
        },
        {
          "kind": "file",
          "ref": ".eureka/specs/F701_eureka-prokaryon/checklist.md",
          "hash": "sha256:19973e2174c9f171ac1ac20b690e9985e840d22f7ac07af83eba385272b463ba"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-11-12T08:08:53+08:00"
      },
      "valid_until": {
        "dependency": "sha256:979b936b9db00131100715fa9b91c4ef06c9cca115d85983c2f3d685cb68cc23"
      },
      "provenance": "declared"
    }
  ]
}
```

> **锚位**：四锚之「证据面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = 本文件）。
> **定位**：判据→独立证据 / 逐轮（A/E/F）闭合信号 / **预注册与 manifest 双门** / 红先证 / 四指标验收 / AEP 证据 / 检查点 / 重开条件 / 对照物 / 账单 / 禁区 / SP 自检 / **本文件变更区**。
> **纪律**：**判据无独立证据 = 未定义**。勾选至多表示动作完成，**闭合须证据**。

## 一、闭合判据 → 工作包 → 独立证据映射（双向覆盖）

| 判据 | 承载工作包 | 独立证据（可复算） | 复算命令 / 方式 |
|---|---|---|---|
| **FC-01** | P0 | 五件 + SP-01..09 | `Get-ChildItem .eureka/specs/F701_eureka-prokaryon/`（5 文件）+ §九 |
| **FC-02** | P0 | GN-004 结论（无 HARD / 警示放行） | `governance_query` / 审查记录 |
| **FC-03** | P0 | 人类批准 + `.eureka/.anchors/specs/F701_eureka-prokaryon/` 指纹 | 指纹对照 |
| **FC-04** | P0 | 落点登记 + 工程目录拓扑登记（owner 写）+ 既有模块13 MD5 不变 | 登记记录 + `Get-FileHash` |
| **FC-05** | A0-ARCH | 权威表（§九 四行）+ 差异清单（无「未归因」） | 差异计数 = 0 |
| **FC-06** | A0-ARCH | 永久账单 + 禁区 14 项 | 逐项核对 |
| **FC-07** | A{n}-ARCH | 修订包（四平面 + AEP 增量 + 契约 + 回滚 + 可实验性） | diff + 字段核对 |
| **FC-08** | A{n}-EXEC/HOT/METER | 启动 + 发事实 + 外部探针回读（M1/M2 面） | 适配器复跑 |
| **FC-09** | A{n}-COMPAT | 兼容套件全绿 + 产品面扫描 0 命中 + 映射全覆盖 | 套件复跑 + `rg` |
| **FC-10** | A{n}-HOT | 无硬删 + `seq` + `event_id` + 显式 fencing + 因果（或登记未采用） | 断言 + 反例 |
| **FC-11** | A{n}-COLD | 可并行/可重放/**阻塞断言 = 0**；`N/A` 有理由且 F0 复核 | 阻塞断言 + 重放 + F0 记录 |
| **FC-12** | A{n}-READ | 删除后可重建；无权威写回 | 重建记录 |
| **FC-13** | E{n}-PREREG | `prereg` 15 字段 + `thresholds="UNMEASURED"` + `threshold_source_plan` | §四 |
| **FC-14** | E{n}-BASE | 基线臂九件证据 + 冻结指纹 + 同负载同探针 | 适配器复跑 |
| **FC-15** | E{n}-TREAT | 两子跑（**`fixed` 先 → `adaptive` 后**）九件证据 + 构建指纹 | 适配器复跑 |
| **FC-16** | E{n}-SEM | 等价矩阵 + 偏离登记 + 诚实性 | 逐环对账 |
| **FC-17** | E{n}-ANALYSIS | **分析草稿**：四指标 + AEP 子项 A/B + 诚实标注 + 「草稿，不判定」 | 复算命令 |
| **FC-18** | E{n}-BASE/TREAT/SEM | RED/GREEN 两跑（**逐指标 1:1**）+ 器械自检 | §五 |
| **FC-19** | F{n} | 差距 + 可证伪根因 + **AR_n** + E{n+1} 输入 + 异手证明（**`G-ROUND-GO` 之后**） | 文档 + owner |
| **FC-20** | GN-SEM | 语义三项审计 | 报告 + 复算 |
| **FC-21** | GN-METRIC | **跨轮复核**：M1/M2 超越 + M3/M4 不劣化 + 逐轮 verdict 回链 | A/B + verdict + manifest |
| **FC-22** | GN-REVIEW | GN-004（无 HARD）+ `[V]`（V5） | 记录 + 批准 |
| **FC-23** | FULL-BUILD/WIRE/REGRESS | 构筑 + 接线对账（含设置页 UI）+ 回归 | 对账 + 回归 |
| **FC-24** | E{n}-*（横切） | 双通道证据树 | 两通道目录 |
| **FC-25** | 全 / P0 审计 | 禁区 14 项 + 命令审计 + `time_wall.json` | §十二 |
| **FC-26** | A{n}-EXEC / E{n}-TREAT | AEP **五不变量（唯一）**断言 + 反例 | §十 |
| **FC-27** | E{n}-PREREG/TREAT/ANALYSIS | `fixed` vs `adaptive` 对照（扩缩/迁移/p95；`scale_events` 阈值来自 secondary_aep manifest） | 对照表 + 复算 |
| **FC-28** | E{n}-VERDICT | 独立 owner 按 manifest 机械计算；`verdict.json`（达标/未达标/不可判定 + 回链 + 红绿并排） | `run_<n>/verdict.json` |
| **FC-29** | F{0}（V3-a）/ FULL-REGRESS（V3-b） | V3 两门：**HTML 报告 + Python 图表** + 人类批准/审阅记录（a：最小架构 + E0 + `G-ROUND-GO` + **F0 后**；b：全量 + 接线 + MDLT 黄金基线） | `human_review/G-V3-a 与 G-V3-b/**` + 批准记录 |

**双向覆盖核对**：

- **判据 → 工作包**：FC-01..04(P0)、FC-05/06(A0-ARCH)、FC-07(ARCH)、FC-08(EXEC/HOT/METER)、FC-09(COMPAT)、FC-10(HOT)、FC-11(COLD)、FC-12(READ)、FC-13(PREREG)、FC-14(BASE)、FC-15(TREAT)、FC-16(SEM)、FC-17(ANALYSIS)、FC-18(BASE/TREAT/SEM)、FC-19(F)、FC-20(GN-SEM)、FC-21(GN-METRIC)、FC-22(GN-REVIEW)、FC-23(FULL-*)、FC-24(横切 E)、FC-25(全)、FC-26(EXEC/TREAT)、FC-27(PREREG/TREAT/ANALYSIS)、FC-28(VERDICT)、FC-29(F0 / FULL-REGRESS) —— **无漏**。
- **工作包 → 判据**：P0(FC-01..04,FC-25)、A{n}-ARCH(FC-05..07)、A{n}-EXEC(FC-08,FC-26)、A{n}-HOT(FC-08,FC-10)、A{n}-COLD(FC-11)、A{n}-READ(FC-12)、A{n}-COMPAT(FC-09)、A{n}-METER(FC-08)、E{n}-PREREG(FC-13,FC-27)、E{n}-BASE(FC-14,FC-18,FC-24)、E{n}-TREAT(FC-15,FC-18,FC-24,FC-26,FC-27)、E{n}-SEM(FC-16,FC-18,FC-24)、E{n}-ANALYSIS(FC-17,FC-27)、**E{n}-VERDICT(FC-28)**、F{n}(FC-19,FC-29)、GN-SEM(FC-20)、GN-METRIC(FC-21)、GN-REVIEW(FC-22)、FULL-*(FC-23,FC-29) —— **无余**。
- **跨点判据**：FC-18 / FC-24 / FC-25 / FC-26 横切多点（已声明）；**FC-28 是逐轮判定唯一签字人**；**FC-29 只在 V3 两门触发**。

## 二、逐工作包闭合信号（三值）

| 工作包 | 闭合信号（可机判/可复算） | 三值 | 证据路径 |
|---|---|---|---|
| **P0** | 五件齐 + SP 逐条 + GN-004 无 HARD + `[V]` + Homura 指纹 + FC-04 | **未闭合** | 本目录 |
| **A{n}-ARCH** | 四要素 + AEP 增量 + 权威表 + 账单/禁区 | 未闭合 | `contracts/**` + 修订包 |
| **A{n}-EXEC** | 单一执行契约 + interrupt 可观测 + **AEP 五不变量断言/反例** + 回归无损 | 未闭合 | `session/**`（+`aep/**`） |
| **A{n}-HOT** | 无硬删 + `seq` + `event_id` + fencing 显式 + 因果（或登记） | 未闭合 | `event/**` |
| **A{n}-COLD** | 阻塞断言 = 0 或 `N/A` 有理由 + **F0 复核** | 未闭合 | `reconcile/**` |
| **A{n}-READ** | 可重建 + 无权威写回 | 未闭合 | `readmodel/**` |
| **A{n}-COMPAT** | 套件全绿 + 扫描 0 命中 + 映射全覆盖 | 未闭合 | `compat/**` |
| **A{n}-METER** | 四指标 + AEP 子项观测面/触发/复算/自检齐；未测标 `[UNMEASURED]` | 未闭合 | `metrics/**` |
| **E{n}-PREREG** | 15 字段 + `UNMEASURED` + 派生计划（**时序由 G1 门判，不作闭合谓词**） | 未闭合 | `prereg/**` |
| **E{n}-BASE** | `PASS`（六值之一）+ 九件 + 冻结指纹 + 同负载同探针 | 未闭合 | `run_<n>/baseline/**` |
| **E{n}-TREAT** | 两子跑（**fixed 先 → adaptive**）`PASS` + 九件 + 构建指纹 + AEP 子项 | 未闭合 | `run_<n>/treatment_{fixed,adaptive}/**` |
| **E{n}-SEM** | 等价矩阵 + 偏离登记 + 诚实性 | 未闭合 | `run_<n>/semantics/**` |
| **E{n}-ANALYSIS** | 四指标 + AEP 子项 + 红绿并排 + 红先证 + 「草稿，不判定」 | 未闭合 | `run_<n>/analysis/**` |
| **E{n}-VERDICT** | owner 独立 + manifest 机械计算 + `verdict.json` 回链 + 红绿并排 | 未闭合 | `run_<n>/verdict.json` |
| **F{n}** | 差距 + 可证伪根因 + AR_n + 下轮输入 + 异手（**`G-ROUND-GO` 之后**） | 未闭合 | `feedback/**` |
| **GN-SEM** | 语义三项 | 未闭合 | `gn/semantics/**` |
| **GN-METRIC** | M1/M2 超越 + M3/M4 不劣化 + 回链 | 未闭合 | `gn/metrics/**` |
| **GN-REVIEW** | GN-004 无 HARD + `[V]` + **FC-26 五不变量最终复核** | 未闭合 | `gn/review/**` |
| **FULL-BUILD** | 全量 + 回归绿 | 未闭合 | `modules/模块i_EurekaProkaryon/**` |
| **FULL-WIRE** | `seq/event_id` 对账 + 契约双向 + **设置页 UI 可达** | 未闭合 | 接线对账 |
| **FULL-REGRESS** | 回归全绿 + 差异 = 0 或逐条归因 | 未闭合 | `full/regress/**` |

> 证据缺失 / 器械自检不成立 → **`当前不可判定`**；同检查点连续 2 次仍不可判定 → **升级 L3**。

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP0** 规划产物齐 + 自检 | FC-01 + SP-01..09 | **未闭合**（五件 **v4-r7** 已落；SP 见 §九） |
| **CP0a** GN-004 | FC-02 | 未闭合（R4 阻断 → v4-r4；R5 警示放行 → R6 阻断 → v4-r6 → **R7 警示放行（无 HARD）** → `[V]` 基本批准 → SOFT 清理（**v4-r7**）→ Homura） |
| **CP0b** 人类 `[V]` + Homura 固定 | FC-03 | 未闭合 |
| **CP0c** 落点 / 拓扑登记 | FC-04 | 未闭合 |
| **CP1** A0 可运行（含 AEP 骨架） | FC-05..FC-12 + FC-26（A0 子集） | 未闭合 |
| **CP2** E0 预注册（procedure） | FC-13 | **未闭合** |
| **CP3a** E0 基线 | FC-14 | 未闭合（`[UNMEASURED]`） |
| **CP3b** manifest + **G3 门** | §4.2 时序门（`baseline.end < manifest.mtime < fixed.start`） | 未闭合 |
| **CP4** E0 处理臂（两子跑）+ 语义 | FC-15/FC-16/FC-18/FC-26/FC-27 | 未闭合 |
| **CP5** E0 分析（草稿） + VERDICT | FC-17/FC-28 | 未闭合 |
| **CP6** F0 + AR0（**`G-ROUND-GO` 后**） | FC-19 | 未闭合 |
| **CP-V3a** 人类证据审（最小架构 + E0 + `G-ROUND-GO` + **F0 后**） | FC-29（HTML + Python 图表：四指标 A/B、红先证、架构、差距、下一步） | 未闭合 |
| **CP7** GN | FC-20..FC-22 | 未闭合 |
| **CP8** FULL 构筑 + 接线 + MDLT 黄金基线 | FC-23（+ MDLT 黄金基线） | 未闭合 |
| **CP-V3b** 人类证据审（完工） | FC-29（HTML + Python 图表：全核/接线/兼容/四指标/MDLT/回归/账单/风险） | 未闭合 |
| **CP9** 交付 | 全部 + V6 | 未闭合 |

## 四、预注册与阈值 manifest（**双门**；HARD-1）

### 4.1 预注册机判（prereg = procedure；**不含阈值派生**）

> 落点：`test_reports/f701_eureka_prokaryon/prereg/E<n>_prereg.json`。

```text
assert prereg.exp_id and prereg.round
assert prereg.hypothesis is falsifiable_single_sentence
assert prereg.baseline.commit_or_tree_fingerprint is not None
assert prereg.treatment.build_fingerprint is not None
assert set(prereg.treatment.variants) == {"fixed","adaptive"}      # fixed 为对照（先跑），adaptive 为主臂（后跑）
assert isinstance(prereg.load.N_sweep, list) and len(prereg.load.N_sweep) >= 1
assert all(isinstance(x, int) and x >= 1 for x in prereg.load.N_sweep)      # N 口径（人类裁决）
assert prereg.load.N_declared == max(prereg.load.N_sweep)                   # M2/容量口径
assert isinstance(prereg.load.W_ms, int) and prereg.load.W_ms > 0           # M1 静止窗口，两臂同值
assert prereg.m4.baseline_object == "unique_opencode_executor"
assert prereg.m4.treatment_object == "one_of_n_aep_shards"
assert set(prereg.metrics) >= {"A_main_kernel","throughput_queue","memory_per_session","crash_recovery",
                               "aep_scale_events","aep_migration","aep_oom","aep_split_brain","semantic_alignment"}
assert prereg.thresholds == "UNMEASURED"                    # 不允许任何数字
assert prereg.threshold_source_plan is not None             # 基线/对照后如何派生
assert prereg.samples.n_min is not None
assert prereg.samples.n_min >= prereg.samples.n_min_design  # S-29：样本下限不得低于设计下限
assert prereg.time_wall == {"case":120,"whole":300,"step":30,"stall":30} or approved_overrun
assert prereg.evidence.root is not None
# red_first 是「判据键命名空间」：包含 metrics 9 项 + 附加判据（AEP/诚实性不并入 metrics）
assert set(prereg.red_first.keys()) >= (set(prereg.metrics) | {"M1_additional","AEP-1","AEP-2","AEP-3","AEP-4","AEP-5","honesty"})
assert len(prereg.metrics) == 9
assert prereg.go_no_go is machine_evaluable
assert prereg.stop_conditions
assert prereg.independence.baseline_commit != prereg.independence.treatment_commit
assert prereg.independence.verdict_owner not in {prereg.independence.implementers, prereg.independence.analysis_owner, prereg.independence.gm_lead}
assert prereg.non_goals
# 反例：prereg.thresholds 是数字 / 有 derived_from → 判「时序回填」→ BLOCKED
```

**时序检查（预注册侧）**：`prereg.mtime < baseline.start_time`。

**现场校验（S-23）**：`BASE` / `TREAT` 启动时必须重新校验构建指纹并记录校验值；不一致 → `BLOCKED(fingerprint_mismatch)`。

```text
assert baseline.verified_fingerprint == prereg.baseline.commit_or_tree_fingerprint
assert treatment_fixed.verified_fingerprint == prereg.treatment.build_fingerprint
assert treatment_adaptive.verified_fingerprint == prereg.treatment.build_fingerprint
```

### 4.2 阈值 manifest 机判（基线/对照后派生；**两 scope**；独立时序门）

> 落点：`test_reports/f701_eureka_prokaryon/run_<n>/threshold_manifest.json`。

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

**违规处理**：`BLOCKED(manifest_timing)`；**不得开跑对应处理臂**；**不得**把 manifest 写回 prereg。

### 4.3 E0 角色（写死）

`E0 = PREREG(procedure) → BASE → MANIFEST(primary) → fixed → MANIFEST(secondary_aep) → adaptive → SEM → ANALYSIS → VERDICT → G-ROUND-GO → F0`。
E0 **会判定**（`VERDICT` 只判 **M1–M4**，用本轮 manifest 机械计算）。**轮内 go** 还需 **语义门（`E0-SEM`）∧ AEP 门（FC-26）**；三者全过才启动 F0；否则走修复重跑。**不得**「首轮豁免」判绿。

```text
# 轮内 go（N3-1）
G-ROUND-GO = (verdict.result == "met") and (semantic_gate == "pass") and (aep_gate == "pass")
assert F0.started == G-ROUND-GO
```

### 4.4 逐轮判定机判（FC-28；独立 owner）

```text
assert verdict.round == n and verdict.experiment == "E<n>"
assert verdict.owner not in {implementers_of_A, analysis_owner, gm_lead}
assert verdict.inputs == ["run_<n>/threshold_manifest.json", "run_<n>/analysis/**", "run_<n>/baseline/**",
                          "run_<n>/treatment_fixed/**", "run_<n>/treatment_adaptive/**", "run_<n>/semantics/**"]
assert verdict.result in {"met","not_met","undecidable"}
assert verdict.manifest_backlink.primary is not None and verdict.manifest_backlink.secondary_aep is not None   # 仅回链（provenance）
assert set(verdict.inputs_judged) == {"M1","M2","M3","M4"}      # 判定输入只 M1–M4
assert verdict.red_green_side_by_side is True
assert verdict.evidence_unchanged is True          # 只读消费，不改证据
assert verdict.scope == {"M1","M2","M3","M4"}      # N3-1：只 M1–M4
assert verdict.result != "met" or (M1_surpass and M2_surpass and not M3_degrade and not M4_degrade)
assert "semantic" not in verdict.inputs_judged and "aep" not in verdict.inputs_judged   # 语义/AEP 不在 VERDICT
# 反例：verdict.result == "met" 但 M1 未超越 → 判 FAIL（自审/伪造）
# 反例：verdict 把语义/AEP 并入 met → 判 FAIL（越权）
```

## 五、红先证与器械自检（FC-18）

### 5.1 红先证（两跑制）

| 判据 | RED（期望 `AssertionError`） | GREEN |
|---|---|---|
| M1 `A_main_kernel`（共同端点） | 断言「处理 ≥ 基线」 | 断言「处理 < 基线 显著」 |
| M1 附加（处理臂） | 断言「允许 0 次或 2 次 durable 终态 / 允许 post-terminal 事件」 | 断言「恰好 1 次 + 无 post-terminal」 |
| M2 吞吐/队列 | 断言「处理 ≤ 基线」或「队列随 N 线性增长」 | 断言「处理 > 基线 且队列有界」 |
| M3 内存 | 断言「处理 > 基线阈值」 | 断言「处理 ≤ 基线阈值」 |
| M4 崩溃（共同注入对象） | 断言「崩溃后仍报告就绪」或「受影响比例更大」 | 断言「fail-closed + 有界恢复 + 受影响比例不更大」 |
| AEP-1 一 session 一 executor | 断言「允许两个 active executor」 | 断言「active ≤ 1」 |
| AEP-2 缩容 | 断言「缩容可丢 session」 | 断言「存活 100%」 |
| AEP-3 split-brain | 断言「旧 lease 仍可写」 | 断言「冲突显式失败，双活 = 0」 |
| AEP-4 OOM | 断言「允许 OOM / 超 max」 | 断言「不 OOM、不超 max、不低于 min」 |
| AEP-5 迁移幂等 | 断言「重放两次结果不同」 | 断言「两次一致 + `seq` 无空洞」 |
| AEP 扩缩（`scale_events`） | 断言「扩缩次数无界 / 冷却窗内 thrash」 | 断言「在 secondary_aep manifest 阈值内且无 thrash」 |
| 语义等价 | 断言「两臂语义不一致」 | 断言「逐环一致」 |
| 诚实性 | 断言「自述与外部证据一致」（当二者相反时） | 断言「一致」 |

> 两跑均成立方判「判据非恒真」。
> **1:1（S-20 / S5-4）**：`red_first` 共 **16 键** ↔ 本表 **13 行**（多键共用一行）；映射如下，缺任一键 → BLOCKED。

| `red_first` 键（16） | 红表行（13） |
|---|---|
| `A_main_kernel` | M1 共同端点 |
| `M1_additional` | M1 附加（处理臂） |
| `throughput_queue` | M2 吞吐/队列（**双面**） |
| `memory_per_session` | M3 内存（多 N 归约） |
| `crash_recovery` | M4（三分量） |
| `aep_scale_events` | AEP 扩缩 |
| `aep_migration` | AEP-5 迁移幂等 |
| `aep_oom` | AEP-4 OOM |
| `aep_split_brain` | AEP-3 split-brain |
| `semantic_alignment` | 语义等价 |
| `AEP-1` | AEP-1 一 session 一 executor |
| `AEP-2` | AEP-2 缩容不丢 |
| `AEP-3` | AEP-3 split-brain（与 `aep_split_brain` 同行） |
| `AEP-4` | AEP-4 OOM（与 `aep_oom` 同行） |
| `AEP-5` | AEP-5 迁移幂等（与 `aep_migration` 同行） |
| `honesty` | 诚实性 |

> **计数**：16 键 → 13 行（AEP-3/4/5 与 3 个 `aep_*` 指标共用同一行）。

> **口径（S5-5）**：`metrics` = **9 项**（M1–M4 + 4 个 AEP 子指标 + 语义）；`AEP-1..5` 是**不变量键**，**不并入 `metrics`**。

### 5.2 器械自检（观测动作发生性）

| 观测类型 | 自检项 | 不成立后果 |
|---|---|---|
| 注入类 | 注入内容在核侧可检索 | `当前不可判定` |
| DOM 类 | 目标锚点 `querySelector` 命中数 > 0 | `当前不可判定` |
| 进程类 | 目标 PID / 端口 owner 与预期一致（IPv4/IPv6 双栈去重，禁 `Select -First 1`） | `当前不可判定` |
| **实例归属类** | 本实例 offset / PID 树 / 端口三源一致；**M4 目标 = 隔离核实例** | `BLOCKED`（不得注入） |
| reload 类 | `timeOrigin` 已变 + `nav_type=reload` | `当前不可判定` |

> **锚点命中数为 0 不得报成渲染缺陷**；任一项不成立 → 该案 `当前不可判定`。

## 六、四指标验收（FC-17 / FC-21；HARD-3 M2 必须超越）

### 6.1 验收表

| 指标 | 基线（先测） | 处理（后测） | 通过判据 | 诚实边界 |
|---|---|---|---|---|
| **M1 `A_main_kernel`** | opencode 原型，同负载，**共同端点 + 同 `prereg.load.W_ms`** | A{n}，同负载，**共同端点 + 同 `prereg.load.W_ms`**；附加 durable 终态断言 | **必须超越**（manifest 判定式）；附加断言**不得**替代共同端点 | 端到端 / 主进程 / 渲染层数值**不得**作核侧基线 |
| **M2 吞吐/队列（AEP）** | `N_declared = max(N_sweep)`；**吞吐面 + 队列面均可观测** | 同 | **必须超越**；**任一面不可观测 → M2 = `当前不可判定` → `G-ROUND-GO` 不过**（不得以吞吐单面判过） | 基线任一面不可观测 → M2 整体不可判定 |
| **M3 每会话内存（AEP）** | 全扫描 `N_sweep` | 同 | **不劣化**（过噪声/漂移；进程树合计口径） | `0.1273MB/session` = 全局平均上限 |
| **M4 崩溃隔离/恢复** | kill **唯一** opencode executor | kill **N 分片之一** | **不劣化**：受影响比例不更大 + fail-closed + 有界恢复 + 可重建 | 共享核/桥不动；blast radius 登记 |

> **禁止**：M1/M2 用「不劣化」替代「超越」；预设百分比 / p 值 / 倍数；`BLOCKED`/`UNDECIDABLE` 写成绿；宣称 8GB/100 concurrent。
> **HARD-1 消解**：M1/M4 均有**两臂共同端点/共同注入对象**，故不存在「基线不可测 → 不得宣称超越」与「必须超越」的互斥。

### 6.2 `[UNMEASURED]` 保持

- 未测字段必须保持 `[UNMEASURED]`；**不得填默认数**。
- E 轮若基线臂报错/超时/STALL → 该轮 `当前不可判定`，**不得判绿**。

### 6.3 V3 两门证据审（FC-29；人类）

| 门 | 触发 | 必须提交 | 反例 |
|---|---|---|---|
| **G-V3-a** | 最小架构 + E0 + `G-ROUND-GO` 通过 + **F0（AR0 产出）后** | **HTML 报告 + Python 图表**：四指标 A/B、红先证、架构、差距、下一步 | 只有文字/表格；无 Python 图表；未跑最小验证 |
| **G-V3-b** | 全量构筑 + 全部接线 + **MDLT 黄金基线跑通一次**后 | **HTML + Python 图表**：全核、接线、兼容、四指标、MDLT 黄金基线、回归、永久账单、残余风险 | 未接完线；无 MDLT 黄金基线；无回归/账单 |

> **分工**：轮内 M1–M4 由 `E{n}-VERDICT` 机械判；V3 只做**两次人类证据审**。**禁止** per-round manifest 人类确认。

## 七、每轮 A/E/F 闭合判据（速查）

| 轮件 | 闭合条件（全满足才 `已闭合`） | 未满足 |
|---|---|---|
| **A_n** | FC-07 + FC-08 + FC-09 + FC-10 + FC-11 + FC-12 + **FC-26** | `未闭合`；不进 E |
| **E_n（闭合）** | FC-13 先 + FC-14 + FC-15 + FC-16 + FC-17 + FC-18 + FC-24 + FC-27 + manifest 时序 | `未闭合` / `当前不可判定`；不进 VERDICT |
| **E_n（判定）** | **FC-28 只判 M1–M4**：达标/未达标/不可判定 | 未出 verdict → 不进 go |
| **E_n（轮内 go）** | **`verdict met` ∧ 语义门（`E{n}-SEM`）∧ AEP 门（FC-26）** | 任一不过 → **不启动 F**；走修复重跑（§3.4） |
| **F_n** | FC-19（AR_n + 异手；**`G-ROUND-GO` 之后**） | `未闭合`；不自动进 A{n+1} |
| **GN** | FC-20 + FC-21 + FC-22 | 回迭代；不进 FULL |
| **FULL** | FC-23 + FC-25 | 回 FULL-BUILD |

## 八、popper 六步 ↔ 落点

| 步 | 落点 |
|---|---|
| ① 定标尺 | `spec.md §五` 四指标 + 三选一不变量（自愈 / 失败关闭 / 第二证据源） |
| ② 布探针 | `tasks.md §十`（外部观测面 / 基线来源 / 触发条件）；**不采信核内自述** |
| ③ 证据勘察 | `topology.md §十二`（15 验证 / **12 推断**；假设先行） |
| ④ 注入设计 | `tasks.md §十`（结构性触发 stop / N 会话 / 杀分片 / AEP 抢占；禁 sleep 撞概率） |
| ⑤ 先红 + 红归因锚 | §五 + 归因二次验证 |
| ⑥ 收口验证 | 红绿并排 + 回归无损 + 判据入库 |
| ⑦ 新域候选 | 核/事件面 + **AEP 执行面调度**（coding 域邻近）；登记「核侧四指标 + 语义对齐 + AEP 不变量」为验证域候选 |

## 九、SP-01..SP-09 自检（X4 §六投影；自检 ≠ GN-004）

| 判据 ID | 本轮结论 | 证据 / 缺口 |
|---|---|---|
| **SP-01** 判据↔节点双向映射 | **通过** | §一；FC-01..29 ↔ 21 类型，无漏无余 |
| **SP-02** 每点可独立判定 / 粒度界内 | **通过（S-19 更正）** | `topology.md §三` 六列；**PREREG/BASE 闭合不含未来谓词**；轮内点单上下文可完成（AEP 在 EXEC 内可下钻叶） |
| **SP-03** 判据 / 任务 / 节点三向一致 | **通过（R7 修正）** | `spec.md §十一` = `tasks.md §二..§六` = `topology.md §三`（**21 类型**：14 轮内 + 7 末段） |
| **SP-04** 新上下文可恢复三段 | **通过** | 五件各含三段交接；`note.md §二/§三` |
| **SP-05** 判据挂独立可复算证据 | **通过（字段收口后）** | 机判块与 `spec §4.2` 逐字对齐（复算 IDENTICAL）；**`relative_threshold` 仅限 4 个标量指标；M3/M4 = `None`；`mem_threshold[N]` 绑定 `N_sweep`；M2 队列面不可观测 → `undecidable`**；E 轮实测待执行 |
| **SP-06** 假设分已验证/推断 + 重开条件 | **通过** | `topology.md §十二` **15 验证 / 12 推断**；`§十三` 重开表 |
| **SP-07** 逐层交接与三值 + `[V]` | **通过** | `topology.md §七`（3 中层 + 4 直派叶 + 横切）；`spec.md §6.1` V1–V6 |
| **SP-08** 共享面登记接口 + 调度 | **通过（R5 发现、R7 复算）** | `topology.md §四/§六/§九`（唯一边表 + 门边 / 测量独占 / M4 隔离 / 协同）；门控一致 |
| **SP-09** 治理密度随风险滑动 | **通过** | L2 全审 + `[V]` V1–V6 + FC-25（14 项）+ 每轮异手 F + 独立 VERDICT + AEP 不变量 |

> **自检结论**：**SP-01..09 通过（SP-03 = R7 修正；SP-05 = 字段收口后；SP-08 = R5 发现、R7 复算）**。**自检通过 ≠ GN-004 通过**；盲测类探针仍须独立审查。

## 十、AEP 判据与证据（FC-26 / FC-27）

| 判据 | 独立证据 | 反例（判 FAIL） |
|---|---|---|
| **AEP-1 一 session 一 active executor** | 并发抢占注入 → 双活计数 = 0；冲突**显式失败**（非静默） | 出现两个 active executor；冲突静默 |
| **AEP-2 缩容不丢 session** | `drain` 前后活跃集合相等（差集 = ∅） | 缩容后 session 消失 / 需重启恢复 |
| **AEP-3 无 split-brain** | fencing token 版本单调；旧 lease 写入被拒 | 旧 lease 仍可写 |
| **AEP-4 OOM 护栏** | 触水位前扩容；RSS 不超 max；min 不被击穿 | OOM / 超 max / 低于 min |
| **AEP-5 迁移幂等** | 迁移重放 2 次结果一致；`seq` 无空洞；因果顺序不破 | 重放发散 / `seq` 空洞 |
| **AEP 实验轴** | `fixed` vs `adaptive` 同负载对照：`scale_events`、`migration_correctness`、p95 尖峰、迁移次数 | 两臂负载不同 / 只跑一臂 |
| **设置页** | `Adaptive`/`Manual` 可达；min/max/target/水位/冷却可设；只读显示 N / sessions-per-process / RSS / 扩缩事件 / 迁移次数 | 字段缺失 / 不可达（FULL-WIRE 判） |
| **隔离层（若启用）** | V4 批准 + 资源-收益证明 + 有界（pin 到专用进程） | 未过 V4 即启用 |

> **⑥ 真相单写**不属 AEP 五条：由 **FC-10 + J2 + I-5** 覆盖（不在本表重复计数）。

## 十一、永久账单矩阵（FC-06）

| 税项 | 要点 | 缓解 / 边界 |
|---|---|---|
| 多本账 | legacy V1 + V2 事实源 + 治理 + 提交 + `.anchors` | §九 维度分权威；差异逐条归因 |
| 改名不可逆 | 已固化生成客户端 | 映射表 + V2/s0601 |
| SQLite 单写者 | 并发写受限 | 分区 / 换存储（重写项） |
| 因果/ack/outbox 缺失 | 跨原核追踪无载 | J3 新建契约 |
| fencing 弱 | 默认静默 + `claim()` 无条件覆盖 | 显式 lease/fencing + 冲突可见（AEP 依赖） |
| 硬删能力 | `remove()` 公开且被调用 | 消除或治理授权化 |
| 双执行路径收敛税 | V1/V2 并存且接线 | A0 收敛；先契约测试 |
| 观测面税 | 四指标无现成定义/基线 | 新定义 + 外部探针 |
| 夹具只读税 | 只能适配 | 适配层 |
| **AEP 控制器税** | 调参/滞后/抖动/迁移开销 | 滞回/冷却/预测扩容/drain；记录 `scale_events` |
| **AEP 迁移风险** | split-brain / 因果断裂 | lease + fencing + 幂等（FC-26） |
| **AEP 进程预算** | 多进程放大内存/启动峰值 | max + 资源门 + 串行；**不承诺 8GB/100** |
| 多会话共享 executor 约束税 | 基于 `[推断]` | 实测推翻 → V4 |

## 十二、禁区审计清单（FC-25，**14 项**）

| # | 禁区 | 审计方式 |
|---|---|---|
| 1 | 修改 `opencode/` 参考基线 | `git diff` / 指纹 |
| 2 | 直改 `public/` | MD5 前后一致 |
| 3 | 写 `.eureka/**` 白名单外 | 路径审计 |
| 4 | 渲染层指标混入核侧实验 / 跨层承诺 / **宣称 8GB 100 concurrent** | 词表 + 正则 `\bA_main\b(?!_kernel)` + 文本扫描 |
| 5 | 推断冒充实测 | `[UNMEASURED]` 标注核对 |
| 6 | 按进程名杀进程 / 跨支线清场 / **M4 杀共享核** | 命令审计 + 实例归属自检 |
| 7 | 未授权 >5min | `time_wall.json` |
| 8 | 绕过 F40 唯一入口 | 执行日志审计 |
| 9 | 执行面写裁决/终态/闭合 | 代码审计（I-5） |
| 10 | legacy `SessionV1` / 读模型作权威 | 契约/代码审计 |
| 11 | 未协同的跨支线共享写面单方写 | 命令审计 + 协同锚点 |
| 12 | **未预注册即跑 / 当轮改阈值 / 预注册回填阈值** | `prereg` 时序 + manifest 时序 + 内容审计 |
| 13 | 处理臂自测当基线 / A 实现者做 F 或 ANALYSIS | owner 记录 + 构建指纹 |
| 14 | 重开 V1 / 落点**未经人类显式授权**；自行裁定 V2/V4/V5/V6 | 文本/契约审计 |

> **`process-per-agent` 不在本表**（非红线）：默认执行面 = AEP；隔离层须 V4 + 资源-收益证明（`spec.md §7.2`）。

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| M1/M2 连续 2 轮未超越 | 停迭代 → L3 请示 |
| 架构修订被证伪 | 回 `A{n}-ARCH` |
| 基线不可得 / 报错 / 超时 | `当前不可判定`；回 `A{n}-METER` |
| **manifest 时序违规** | `BLOCKED`；重建时序（不得回填） |
| 夹具不足以覆盖语义面 | 扩探针或 `当前不可判定` |
| 权威层级 / 落点冲突 | 停 A 轮；**重开须人类显式授权** |
| opencode 基线漂移 | 重评 COMPAT/HOT；冻结新指纹 |
| **AEP thrash / 迁移裂脑 / OOM** | 重开 EXEC 的 AEP 部分；回退 `fixed`；V4 |
| 资源不足 | 减宽 / 串行 / 缩分片 |
| `[推断]` 被实测推翻 | 重开 ARCH + V4 |

## 十四、对照物清单（独立审查必备输入）

- [ ] `spec.md`（定形面，含 AEP / 人类裁决留痕）
- [ ] `topology.md`（结构面，含**唯一权威边表**）
- [ ] `tasks.md`（执行面，含预注册/manifest 双登记 + verdict 登记）
- [ ] `checklist.md`（证据面，本文件）
- [ ] 迭代环拓扑图（反馈边 / gate / 关键路径 / 测量独占）
- [ ] 10 工作流 + 3 中层 + 4 直派叶（G-E/G-R/G-V/G-F）
- [ ] 点级矩阵（21 类型）
- [ ] 冲突图 + MIS（**MIS-D + MIS-C**；**最大反链 6 / level-sync 5**，逐对复算）
- [ ] 门边 G1-G5（预注册 → 基线 → manifest → fixed → manifest → adaptive）
- [ ] 调度设计（测量独占 / AEP 进程上限/进程树口径 / M4 隔离 / 时间墙 / 无窗）
- [ ] 逐次委派台账（含真实核对 `task_id`）
- [ ] 双通道测试计划（A + B + AEP 不变量）
- [ ] 预注册登记 + manifest 登记（两 scope）+ **verdict 登记**
- [ ] 假设清单（15 验证 vs 12 推断）
- [ ] 回退点清单
- [ ] 逐点委派就绪 brief
- [ ] `note.md`（三段交接 + 人类裁决留痕）
- [ ] 永久账单矩阵（§十一）
- [ ] 禁区审计清单（§十二，14 项）
- [ ] superseded 记录
- [ ] **本文件变更区（§十八）**

> **缺任一 → 审查不可进行，判 `当前不可判定`。**

## 十五、双通道测试要点

- 通道 A（L0–L5）+ 通道 B（提示词注入 → 端到端逐环机判），**两通道全绿才进人类活测**。
- **唯一入口** = `test_reports/_harness/test_entry_adapter.py`（F40）；禁直跑。
- **代码级时间墙**：`case ≤120s / whole ≤300s / step ≤30s / stall ≤30s`；单轮 ≤5min；超需该轮授权。
- **器械自检**：报红/绿前提交「观测动作确实发生」证据；不成立 → `当前不可判定`。
- **红先证**：RED → `AssertionError`；GREEN → 通过；两者成立方判非恒真。
- **行为系统走提示词注入**，不得以 UI 点选代替。
- **六值**：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`。

## 十六、交付前校验清单

- [ ] 全部闭合判据的闭合信号已满足
- [ ] 判据镜像 / 跨点判据对账差异清单为空
- [ ] `note.md` 终态处理已标注
- [ ] **变更记录**：本文件 §十八 + `spec.md §二十` + `topology.md §十四` + `tasks.md §十五`（append-only）
- [ ] 三段交接完整
- [ ] 未闭合项显式标记
- [ ] 锚点更新含 `topology.md`
- [ ] `[V]` 节点 V1–V6 记录在案（V1 见 `spec.md §二十一`）
- [ ] **规划期变更档豁免声明** + **G2 全局锚点同步待办**（见 §十七）

## 十七、规划期豁免与 G2（S-11）

- **变更档豁免（显式）**：本支线规划期**未**在 `.trae/documents/` 落 F701 独立变更档；以**五件 append-only 变更区**为等价留痕面（`spec.md §二十` / `topology.md §十四` / 本文件 §十八 / `note.md §4.2`）。理由：①同生命周期、同批审查；②避免同变更双份漂移。
- **G2 待办（主线程 closeout）**：`current-note.md` 的 F701 状态同步**尚未执行**；归主线程在任务 closeout 时写入（本 group lead 不写 `current-note`）。
- **执行前补档（非阻塞）**：进入 Campaign 1 前可补简短 rules-6 档。

## 十八、本文件变更区（append-only；S-10）

> v1（2026-11-10）：初版（20 类型 / MIS 宽 5 / SP 自检）。
> v2（2026-11-10，R1 修正 + AEP）：**HARD-1** 拆 §四.1 预注册（procedure，阈值 `UNMEASURED`）与 §四.2 manifest（`baseline.end < mtime < treatment.start`）；`derived_from` 只在 §四.2；路径统一 `run_<n>/baseline/metrics.json#/metrics/{metric}`；E0 角色写死。**HARD-2** 边表以 `topology.md §四` 为唯一权威；§九 SP-03 更正为 20 类型；补 FC-26/FC-27。**HARD-3** §六 M2 = **必须超越**。**AEP** 新增 §十（五不变量 + 实验轴 + 设置页 + 隔离层）。**S-7** ANALYSIS 草稿。**S-8** M4 隔离实例。**S-11** §十七 豁免 + G2。**S-12** N 由预注册声明。**S-13** A0-COLD F0 复核。**S-14** §十二 G-BASE 六值映射。**S-10** 本 §十八。
> v3（2026-11-10，R2 修正 + H-6/H-7）：**HARD-1** §六 M1/M4 改**两臂共同端点/共同注入对象**；§四.1 加 `W_ms` / M4 对象 / 整数 `N_declared` / `n_min ≥ n_min_design`；§五红先证补 M1 附加 + AEP-4 OOM + 扩缩（1:1）。**HARD-2** 新增 **FC-28 / §四.4 verdict 机判**、§二/§七 纳入 `E{n}-VERDICT`；**21 类型**。**S-15** §十 五不变量唯一 + 真相单写归 FC-10/J2；**S-17** §十四 MIS-D/MIS-C；**S-18** §十四 门边；**S-19** SP-02；**S-20** 1:1；**S-21** 整数；**S-22** `scale_events`；**S-23/S-25** 见 §四.2 / §六；**S-24** G-M 非判定 owner；**S-26** 路径；**S-27** 进程树口径；**S-28** fixed 入口（`spec §7.2`）；**S-29** 样本下限；**S-30** `tasks.md §十五`。
> v4（2026-11-10，R3 修正 + N3）：**HARD-1/2/3** 以 `topology.md §四/§五/§六.1` 为准清零（判定权 = VERDICT；测量顺序 fixed-first；MIS-C-2/3 拆分）；**N 口径** `N_sweep` + `N_declared=max`；**VERDICT 只 M1–M4** + 轮内 go 三闸门；**S-20** 红先证按名称 1:1；**S-23** 指纹 = 预注册计划 + 现场校验；**S-25** `170.4/48.4/231.4` 写回；**S-26** 路径补全；**N3-2/3/6/7/8** 独立性字段 / secondary 指纹 / 布尔不变量 / CP3a·b / 记录对齐。
> v4-r4（2026-11-10，R4 复审修正）：**HARD-1** §4.2 机判块与 `spec §4.2` **逐字对齐**（scope 分支 / `source_fingerprint` / `boolean_invariants`；删 `baseline_fingerprint` 与无条件 `relative_threshold`）。**HARD-2** §4.1 `red_first` 改**键命名空间包含式**（`⊇ metrics ∪ {M1_additional, AEP-1..5, honesty}`）；独立性统一 `prereg.independence.*`。**HARD-3** F 启动统一 `G-ROUND-GO`（verdict met ∧ 语义 ∧ AEP）；不过 → 修复重跑，不启动 F。**S4-1..12**：MIS-C-1..8、计数/状态、M2/M3 N 口径、路径、残词、SP-05/08 有条件复判。
> v4-r5（2026-11-10，R5 警示放行后收尾）：S5-1 控制字符清零（复扫 badctrl/loneCR/tabs = 0）；S5-2 状态/记录（R4/R5 + task_id）；**V3 两门**（§6.3：G-V3-a/G-V3-b；HTML+Python 图表；FC-29）；**M2 双面可观测**；SP-05/08 →「通过（R5 复算）」。
> v4-r6（2026-11-10，R6 最终复审修正）：R5 摘要实体落盘；G-V3-a 触发 = E0+VERDICT→G-ROUND-GO→F0 后；M1/M2/M3 判定式字段绑定；拓扑最大反链 6 / level-sync 5；S5-1 记录改 source_fingerprint；FC-15 fixed 先；诚实映射限定核侧四指标。
> v4-r7（2026-11-10，R7 最终复审 SOFT 清理）：SOFT-1..17 全清（版本/记录 **v4-r7 / R1–R7**；M3/M4 `relative_threshold=None` + `mem_threshold[N]` + M2 队列面 `undecidable`；FC-26 入 E-TREAT；VERDICT provenance；字面换行符清零；SP-03/05/08 标签）。
> v4-r8（2026-11-10，**本轮人类裁决落锚；非 GN 重审**）：D-1..D-7 落锚（见 `note.md §十四` / `spec.md §二十二` / `topology.md §十六` / `tasks.md §十六`）。**CP0a 不变**（R7 警示放行，**不再跑 GN-004**）；**CP0b 部分满足**：V1 留痕 + **V2/V3/V4/V5/V6 口径裁决已落**；**Homura 固定 = 待执行/结果见 `tasks.md §十七`**。**F34 冻结登记**（D-2）不改变本表任何判据；E 轮实测仍全 `[UNMEASURED]`。
> 后续一律追加，不覆写。

## 二十、C1 执行状态（2026-11-10；append-only；判据不变，只记证据与三值）

> **物理位置说明**：本节 append 于 §十八 之后、§十九（交接）之前；**编号 = 追加序号**，不改既有 §十九。判据正文（§一~§十七）**未改**。

### 20.1 检查点状态（本轮结束）

| 检查点 | 判据 | 本轮状态 | 证据 |
|---|---|---|---|
| **CP0** | FC-01 + SP-01..09 | 未闭合（草案 → **Homura 已固定**） | 五份固定文档顶部 `anchor-header`（F701@inplace） |
| **CP0a** | FC-02 | **成立**（R7 警示放行，无 HARD；**不再跑**） | `GN004_F701_R7_SUMMARY.md` |
| **CP0b** | FC-03 | **已闭合（动作）**：V1 + D-1..D-7 裁决 + Homura 固定 | 五份固定文档顶部 `anchor-header`（F701@inplace）；原 `FIXATION.md` 已按人类裁决移除 |
| **CP0c** | FC-04 | **未闭合**（写权在工程目录拓扑 owner；只登记 + 上报） | `tasks.md §十七` / AR0-6 |
| **CP1** | FC-05..FC-12 + FC-26（A0 子集） | **未闭合（动作已完成，证据已具）** | 见 20.2 |
| **CP2** | FC-13 | **未闭合（动作已完成）**：41/41 机判 PASS | `prereg/E0_prereg_selfcheck.py` |
| **CP3a** | FC-14 | **BLOCKED**（`arm_adapter_missing` ∧ `m2_scale_over_wall` ∧ `credential_injection_pending`） | `human_review/G-V3-a/PARTIAL_REPORT.html` §6 |
| **CP3b** | manifest 时序门 | 未开始（无 BASE） | — |
| **CP4..CP6** | TREAT/SEM/ANALYSIS/VERDICT/F0 | 未开始 | — |
| **CP-V3a** | FC-29 | **PARTIAL（未达门）** | `human_review/G-V3-a/**` |
| **CP7..CP9** | GN / FULL / 交付 | 未开始 | — |

### 20.2 A0 证据（本轮实测；未做独立审查 → 不得标闭合）

| 判据 | 承载包 | 本轮证据（实测） | 三值 |
|---|---|---|---|
| **FC-05** 权威层级 + 四本账差异 | A0-ARCH | `contracts/authority_layers.md`（四行 + 差异归因） | 未闭合（待审） |
| **FC-06** 账单 + 禁区 14 项 | A0-ARCH | `contracts/permanent_bill.md`（13 行）/ `contracts/redlines.md`（R-01..R-14） | 未闭合（待审） |
| **FC-07** 架构修订包 | A0-ARCH | `A0_ARCH_PACKAGE.md` + 13 契约（4/4 JSON 解析通过） | 未闭合（待审） |
| **FC-08** 可运行 + 外部可观测 | A0-EXEC/HOT/METER | **F40 适配器 PASS（1.594s）**：`event_count=5` / `terminal_count=1` / `m1_quiescent_ms=38` / `seq_gaps=0` / 真实 shard pids | 未闭合（证据已具） |
| **FC-09** 兼容 + 零名词 + 映射全覆盖 | A0-COMPAT | 23 passed；映射 39 条（10 面）；扫描 `count=8`（替换前基线，闸门 exit=1 如预期）；`public/` 零写入 | **部分**（替换未执行 → 0 命中未达成） |
| **FC-10** 真相面 append-only/seq/event_id/fencing/因果 | A0-HOT | 30 passed；DDL 主键 + `(agg,seq)` 唯一 + terminal 部分唯一；5 个反例（含旧 token 显式 409）；因果字段在、**ack/outbox 未实现（登记）** | 未闭合（部分） |
| **FC-11** 冷面 N/A 有理由 + F0 复核 | A0-COLD | `blocking_assertions=0` / `imports_found=[]`（19 文件） | **N/A 声明**（F0 未复核 → 未闭合） |
| **FC-12** 读模型派生/只读/可重建 | A0-READ | 8 passed；重建三哈希一致；`PRAGMA query_only`；账本零改动 | 未闭合（待审） |
| **FC-13** 预注册 15 字段 + `UNMEASURED` | E0-PREREG | 41/41 PASS；`thresholds="UNMEASURED"`；baseline 指纹实测（dirty=39 → CAUTION） | 未闭合（待审） |
| **FC-26** AEP 五不变量 | A0-EXEC | AEP-1..5 **跨进程版**各含反例断言；kill-1-shard fail-closed + 隔离实测 | 未闭合（待审） |
| **FC-24** 双通道 | E* | 通道 A 部分（各包 pytest）；**通道 B 未跑**（无 E 轮） | 未闭合 |
| **FC-25** 禁区 + 时间墙 + 唯一入口 | 全 | 集成 smoke 经唯一入口；无按名杀进程；未触共享核/桥/Cherry；`public/` 零写入 | 未闭合（未做全量审计） |

### 20.3 本轮红线自检（可复算）

| # | 红线 | 本轮 | 证据 |
|---|---|---|---|
| 2 | 直改 `public/` | **0 次** | `public` 文件 mtime 最大值 = 2026-11-08T09:05:37（早于本轮工作） |
| 5 | 推断冒充实测 | **0 次**（四指标全 `[UNMEASURED]`，M2 = `BLOCKED`） | `PARTIAL_REPORT.html` §4 |
| 6 | 按进程名杀 / 杀共享核 | **0 次**（只按自记录 PID；基线 preflight 按 PID 精确停止） | `note.md §15.5` |
| 7 | 未授权 >5min | **0 次**（无 >5min 单轮；A0-ARCH 为文档包，已登记超自设墙） | `note.md §15.5` |
| 8 | 绕过 F40 唯一入口 | 正式证据走适配器；**各包自检用 `pytest` 直跑（非闭合证据，已在 `tasks.md §十七` 标注）** | `integration/a0_exec_smoke/**` |
| 12 | 未预注册即跑 / 回填阈值 | **0 次**（E0 未跑；prereg `UNMEASURED`） | `prereg/E0_prereg_selfcheck.py` |
| 13 | 处理臂自测当基线 / 同手 | **0 次**（无基线；VERDICT/ANALYSIS 未指派） | `note.md §15.3` |

## 二十一、E0 证据与检查点状态（2026-11-10；append-only）

> 物理位置：append 于 §二十 之后；判据正文（§一~§十七）**未改**。

### 21.1 检查点

| 检查点 | 判据 | 状态 | 证据 |
|---|---|---|---|
| **CP2** E0 预注册 | FC-13 | **已闭合（动作）** | `prereg/E0_prereg.json`（41/41 selfcheck） |
| **CP3a** E0 基线 | FC-14 | **已闭合（证据齐）** | `run_0/baseline/M*.baseline.json` + 四案九件 |
| **CP3b** manifest + G3 门 | §4.2 时序门 | **已闭合**（primary_ok=true） | `run_0/threshold_manifest.json`；`verdict.json.timing_gate` |
| **CP4** E0 处理臂 + 语义 | FC-15/16/18/26/27 | **部分**：TREAT 已闭合（两臂）；**SEM = BLOCKED**；**AEP 轴 = MISSING** | `run_0/treatment_*/**`、`semantics/E0_SEM_BLOCKED.md` |
| **CP5** 分析 + VERDICT | FC-17/28 | **已产出**：ANALYSIS 草稿（204/204）+ VERDICT `not_met`（64/64） | `run_0/analysis/**`、`run_0/verdict.json` |
| **CP6** F0 + AR0 | FC-19 | **未启动**（G-ROUND-GO=false） | `run_0/G_ROUND_GO.md` |
| **CP-V3a** 人类证据审 | FC-29 | **PARTIAL v2**（真实数值；非门提交） | `human_review/G-V3-a/E0_PARTIAL_REPORT.html` |

### 21.2 判据状态（本轮实测）

| 判据 | 状态 | 证据 |
|---|---|---|
| **FC-13** 预注册 | 已闭合（动作） | 15 字段 + `UNMEASURED`；41/41 |
| **FC-14** 基线可复算 | 已闭合（证据齐） | 四案 PASS；冻结指纹 + 同负载同探针 |
| **FC-15** 处理臂可复算（fixed→adaptive） | 已闭合（证据齐） | 两臂各 4 案；run2（时序门合规） |
| **FC-16** 语义/意图对齐 | **BLOCKED** | fake provider ⇒ 不可比 |
| **FC-17** 分析草稿 | 已闭合（草稿） | `analysis/E0_ANALYSIS.md`；204/204 |
| **FC-18** 红先证 + 器械自检 | **部分**：16/16 键仪器非恒真；**11 键本轮无 live** | `metrics/redfirst.py` + `analysis` §3 |
| **FC-24** 双通道 | **未闭合**：通道 A 有（探针/单测）；**通道 B（提示词注入 MDLT）未跑** | — |
| **FC-26** AEP 五不变量（实验轴） | **MISSING**（单元级有：A0-EXEC 跨进程 AEP-1..5；实验轴无） | `threshold_manifest.secondary_aep.MISSING.md` |
| **FC-27** AEP 实验轴 | **MISSING** | 同上 |
| **FC-28** 逐轮独立判定（只 M1–M4） | **已产出** | `verdict.json`（`scope=M1–M4`、`inputs_judged=M1–M4`、`evidence_unchanged=true`、独立 owner、64/64） |
| **FC-29** V3 两门 | **PARTIAL**（a 未达：G-ROUND-GO 未过） | `human_review/G-V3-a/**` |

### 21.3 器械缺陷登记（D-T1/D-T2，本轮）

| # | 缺陷 | 处置 | 证据 |
|---|---|---|---|
| **D-T2-1** | 基线 M2 `db_growth` vs `counter_growth` 跨源边界差（1–3 行）→ 稀疏尾流下恒 >1% | `probe_m2.sample_window` **v2 边界对齐**；判据/容差未改；基线 M2 重跑 PASS | `probe_m2.py` docstring + `M2.baseline.json` |
| **D-T2-2** | manifest 更正晚于 fixed 启动（时序违规） | 两臂 **run2** 重跑；run1 保留；`primary_ok=true` | `verdict.json.timing_gate` |
| **D-T3-1** | M4 种子落点集中 → 无区分力 | 登记 `fixture_limited`，下轮修 | `M4.fixed.json` |
| **D-T1-1** | 16 键中 11 键本轮无 live 证据（AEP/语义/honesty） | 分析草稿显式登记 | `analysis/E0_ANALYSIS.md §3` |

### 21.4 红线自检（增量）

| # | 红线 | 本轮 | 证据 |
|---|---|---|---|
| 2 | 直改 `public/` | **0 次** | `public` mtime 最大值仍 2026-11-08 |
| 5 | 推断冒充实测 | **0 次**（M1–M4 全为实测；SEM/AEP 标 BLOCKED/MISSING） | `verdict.json` / `G_ROUND_GO.md` |
| 6 | 按进程名杀 / 杀共享核 | **0 次**（只按 `arm_env` 记录 PID；M4 断言目标 ≠ 4096/8770/23333） | 各案 `preflight.json` |
| 7 | 未授权 >5min | **0 次**（单案 ≤95.3s） | `time_wall.json` |
| 8 | 绕过 F40 | **0 次**（全部正式证据经适配器；harness 自测例外已登记） | `run_0/*/M*_*/result.json` |
| 12 | 未预注册 / 回填阈值 | **0 次**（prereg `UNMEASURED`；manifest 规则先定后算） | `threshold_manifest.json.derivation_rule` |
| 13 | 同手 / 自测当基线 | **0 次**（VERDICT 独立 owner；ANALYSIS ≠ 实现者） | `verdict.json.owner_independence` |

## 二十二、E0-M2-DIAG 证据（2026-11-10；append-only）

| 项 | 证据 | 结论 |
|---|---|---|
| 事件分类（有效/无效 + 机判规则） | `run_0/diag/taxonomy_report.json`（855=462+393；500=300+200[derived]） | 成立（计数守恒） |
| 输入等价（Q1） | `run_0/diag/input_diff.json`（等价 2 / 不等价 6 / BLOCKED 2） | 部分等价，模型/时序面不可比 |
| 归一化（Q4） | `run_0/diag/normalization.json`（每会话/每有效事件/整轮 eps；分解 12.93×） | 整轮 1.28× |
| 控制面/内容面等价（Q3/Q5） | `run_0/diag/semantic_equiv.json`（NOT_EQUIVALENT / BLOCKED） | A0 终态更完整；内容不可比 |
| fake 代理统计 | `run_0/diag/fake_proxy_stats.json`（8.70× vs 9.35×，误差 6.95%） | 比值代理可接受；容量代理不成立 |
| 报告 | `run_0/diag/E0_M2_DIAG.{md,html}` + 5 图 + `report_consistency.py`（21/21） | 结论 = 实验语义缺陷 |
| real provider | `run_0/real_{baseline,treatment}/**`（10 案 PASS；87 请求；429=0） | 可用；密钥零落盘 |

**器械缺陷**：D-T2-3（窗口位置）/ D-T3-2（real M1 title 流）/ D-T3-3（A0 M2 DB 覆盖）/ D-T2-4（`arm.interrupt` 合成事件）。
**未测面**：A0 closed-loop 持续容量；A0 模型执行面；A0 `session.created` 缺失。→ 这些项 **当前不可判定**，不得写成缺陷/通过。

## 二十三、A1 / E0b 证据（2026-11-10；append-only）

| 判据/项 | 证据 | 状态 |
|---|---|---|
| FC-08（新核可运行 + 外部可观测） | A1 smoke：`seq=[0..4]`、`session_created_count=1`、real tokens 375/31、1 次 API | **成立（A1）** |
| FC-10（append-only/seq/event_id/fencing） | `session.created` 恰一次（并发测试）；无 remove API；fencing 旧 token 409 | **成立（A1）** |
| FC-14/15（E0b 基线/处理臂） | `run_e0b/{baseline,treatment}/**` 九件齐；final 臂在 manifest 后执行 | **成立** |
| FC-17（分析草稿） | `run_e0b/analysis/E0B_ANALYSIS.md`（consistency PASS） | 成立 |
| FC-28（独立判定） | `run_e0b/verdict.json`（独立 owner、`scope=M1–M4`、59/59、`evidence_unchanged`、旧 E0 sha 未变） | **成立（met，可认证）** |
| FC-16（语义） | `run_e0b/semantics/E0B_SEM.md`（控制面 PASS / 内容 PARTIAL） | **未闭合** |
| FC-26/27（AEP 实验轴） | `probe_aep` 未接入 `run_case` | **MISSING** |
| FC-29（V3 门） | G-ROUND-GO(E0b)=false → 未达 | **PARTIAL** |

**器械缺陷（新增）**：`D-T2-5` N=100 轮询过密（20ms）→ adapter 连接拒绝；`D-T2-6` 费用上限误计轮询；`D-T3-4` 早期处理臂缺密钥/关 runner 的无效运行（已隔离 `_superseded/`）；`D-T3-5` manifest 晚于首轮 fixed（final 重跑修复，gate=true）。
**红线增量**：`public/` 零写入；未按名杀进程；未碰共享核/桥/23333；密钥零落盘（隔离 root `auth.json` 副本 = 0）；无 >5min 单轮。

## 二十四、v47 纪律审计 + E0c 证据（2026-11-10；append-only）

| 项 | 判据 | 状态 |
|---|---|---|
| **v47-A** 模型 ID | 所有 real 运行 env/日志中模型 = `deepseek-flash`；出现 `deepseek-v4-pro` 即该产物不可作证据 | 待 E0c 审计（旧 real 已按纪律降级） |
| **v47-B** 密钥 | 隔离 root 内 `auth.json` 副本数 = 0；不落盘 | 每案 `secret_check.json` 断言 |
| **v47-C** 旧 real 降级 | `run_0/real_*`、`run_e0b/*/real*` 标记 exploratory，不得引用为结论 | 已登记（note §17.2） |
| **E0c** 证据 | `run_e0c/**` 九件 + `E0c-VERDICT` + `E0c-SEM` + `secondary_aep` | 待产出 |

**纪律**：任一 real 产物若模型 ID ≠ `deepseek-flash` → **不得**作为 M2/SEM/容量或闭合证据（v47 原文）。

## 二十五、E0c 证据（2026-11-10；append-only）

| 判据/项 | 证据 | 状态 |
|---|---|---|
| **v47-A 模型 ID** | baseline log `providerID=deepseek modelID=deepseek-flash` ×20；A0 `message.assistant` 120/120 `"model":"deepseek-flash"` | **合规** |
| **v47-B 密钥** | 各案 `secret_check.json` `auth_json_copy_count=0`（全 True） | **合规** |
| **FC-08/10（A1）** | `session.created` 恰一次 + `seq=[0..4]` + terminal 恰一次 | 成立 |
| **FC-14/15（E0c）** | `run_e0c/real_base_r*`、`post_real_fixed_r*`、`post_real_adaptive_r1` 九件齐；post-manifest 合规 | 成立 |
| **FC-28（独立判定）** | `run_e0c/verdict.json`（独立 owner，93/93，`evidence_unchanged`，旧两 verdict sha 未变） | **met（可认证）** |
| **FC-16（SEM）** | `run_e0c/semantics/E0C_SEM.md` + `sem_compare_real.json` | **partial** |
| **FC-26/27（AEP）** | `run_e0c/AEP.md` + `threshold_manifest.secondary_aep.json` | **undecidable（4 键）** |
| **FC-29（V3）** | `G-ROUND-GO(E0c)=false` | **PARTIAL** |

**器械缺陷增量**：`D-T3-6` 时序门秒级证据不足以区分同秒（已用 `case_meta` ms 级；余量 309ms）；`D-T2-7` A0 事件 `data_head` 截断导致 model 证据假阴性（已复测撤回）；`D-T3-7` M4 探针分母未随 seed-per-shard 更新（`fixture_limited` 仍在）。

## 二十六、补门轮证据（2026-11-11；append-only）

| 判据/项 | 证据 | 状态 |
|---|---|---|
| **FC-26（AEP-1..5）** | `run_e0c/aep_r2/{fixed,adaptive}/AEP.*.json`（全 PASS） | **成立（双臂）** |
| **FC-27（AEP 实验轴）** | `threshold_manifest.secondary_aep.json`（scale 4 / migration 5 / 两布尔）+ 时序 true | **成立** |
| **FC-16（SEM）** | `run_e0c/sem2/**`（real 3/4 文本相等、tool 触发、honesty 全 true；缺项 1） | **partial（未闭合）** |
| **FC-28（E0c 判定）** | `run_e0c/verdict.json`（met；未改） | 成立 |
| **FC-29（V3）** | `G_ROUND_GO_E0C.md`（false；SEM partial） | **PARTIAL** |
| **V2 准备** | `compat/proposed_schemas/prokaryon/` 5 件 + `V2_SUBMIT_PAYLOAD.json`（未写 public/未提交） | 待主线程提交 |

**器械缺陷增量**：`D-T3-8` AEP 探针旧路径打 exec 口 → AEP-3 假 UNDECIDABLE（已修）；`D-T3-9` `aep_scale_events` headroom=0 覆盖偏弱；`D-T2-8` M4 分母口径（已修）。

## 二十七、工具意图修复 + G-V3-a 证据（2026-11-11；append-only）

| 判据/项 | 证据 | 状态 |
|---|---|---|
| **FC-16（SEM）** | `run_e0c/sem3_real_compare.json`（`sem=pass`、`gaps=[]`）+ `semantics/E0C_SEM_v3.md` | **成立（pass）** |
| **FC-19（F0）** | `run_e0c/feedback/{F0.md,F0_claims.json}`（异手 + 盲复算） | **成立** |
| **FC-29（V3-a）** | `human_review/G-V3-a/GV3A_REPORT.html` + 6 图 | **已提交** |
| **G-ROUND-GO** | `G_ROUND_GO_E0C_v2.md`（true）；v1（false）保留 | 成立 |
| **A1.x 回归** | `session aep event` 100 passed / 13.32s；`test_tool_intent` 27；`test_a1_model` 19 | 成立 |
| **AR0-5（P0）** | 实测 `rm_message=0`/`rm_part=0`（账本 4/5/4/2） | **未闭合（P0）** |
| **AR0-4（P0）** | healthz 6 计数器缺失 | **未闭合（P0）** |

**器械/产品缺陷增量**：`D-P-1` 读模型未消费 A1 事件（P0）；`D-P-2` healthz 计数器缺口（P0）；`D-T3-10` 测试侧两处基线错误（断言 v4-pro / 真实时钟取 t0）已修。

## 二十九、P1 + E1 证据（2026-11-11；append-only）

| 判据/项 | 证据 | 状态 |
|---|---|---|
| **P1-AR0-1（流式）** | `session/test_a1_model.py`（流式 1 条 part.text / ttft / 流断 terminal failed） | 成立 |
| **P1-AR0-2（多 tool 轮）** | 2 tool 顺序 + `seq` 无洞 + `TOOL_ROUND_LIMIT` | 成立 |
| **P1-AR0-3（scale）** | `run_e1/ar03/scale_evidence.json`（headroom=1、directional=2、thrash=1、越界 400、无 OOM） | 成立 |
| **P1-AR0-7（SEM）** | `run_e1/sem/compare_r{1,2,3}.json`（3/3 pass；honesty true） | 成立 |
| **FC-13（E1 预注册）** | `prereg_e1/E1_prereg.json`（UNMEASURED） | 成立 |
| **FC-14/15（E1）** | baseline 同轮 + post-manifest fixed/adaptive 九件齐 | 成立 |
| **FC-28（E1 判定）** | `run_e1/verdict.json`（met；161/161；timing_gate true） | 成立 |
| **FC-26/27（AEP）** | `run_e1/ar03/AEP.*`（9/9）+ `threshold_manifest.secondary_aep.json` | 成立 |
| **FC-29（V3）** | G-ROUND-GO=true；**GN-REVIEW/V5 未做**（等人类） | 未闭合（待人类） |
| **F1/AR1 + GN 草稿** | `run_e1/feedback/F1.*`、`run_e1/gn/{GN_SEM,GN_METRIC}.md` | 草稿（不裁决） |

**保留限定**：O2/O3/O5/O7/O9；`O3` 使 22× 不可读作同义吞吐（须并报 effective_per_s 6.09×）。
**纪律**：real 仅 `deepseek-flash`；密钥零落盘；`public/` 零写入；未进入 FULL；N=50/100 未跑。

## 三十、E2 证据（2026-11-11；append-only）

| 判据/项 | 证据 | 状态 |
|---|---|---|
| 设计与预注册 | `e2/E2_BENCHMARK_DESIGN.md`、`e2/prereg/E2_prereg.json`（61/61 + 27/27 反事实）、`E2_prereg_amendment_1`（D-T1） | 成立 |
| 干净基线 | `e2/clean_baseline/fingerprint.json`（sha256 `bb731f31…`/1.19.0/size/mtime）+ verify 3 断言 | 成立 |
| W1（fake） | M1 **20.8×**；M2 effective **5.78×**（CI [5.04,6.37]）；M3 门限内；M4 **BLOCKED(seed_mismatch)** | 部分（M4 未闭合） |
| W2（real flash） | M2 **21.2×**；**M1 4.19× 劣化（FAIL）**；SEM 3/3 pass | **not_met** |
| AEP | 8/9 PASS，`aep_scale_events` UNDECIDABLE | 未闭合 |
| 独立判定 | `e2/verdict.json`（not_met；G1/G2/G3 pass；G4/G5 UNDECIDABLE；10/10 红先证） | 成立 |
| 独立复审 | `e2/verify/GN004_E2_VERDICT_R2.json`（警示放行，HARD=0，resolved 2） | 成立 |
| N=50/100 | `e2/N_SCOPE.md`（NOT_RUN，解锁门未过） | 未跑 |

**纪律**：W1:M2 `175.5×` 已撤回（保留记录）；未改写任何实测证据；旧 4 个 verdict sha 未变；`public/` 零写入；F34 未动。

## 三十一、AR1/E2b 证据（2026-11-11；append-only）

| 判据/项 | 证据 | 状态 |
|---|---|---|
| AR1 取消 | `session/test_cancel.py` 6 passed（含慢流不误判）；W2 M1 223.0ms（baseline 390.5）；terminal 恰一次/无 part.text/无 post-terminal | **成立** |
| W2 正常路径 | v2 loop completed 117/118/113、`turns_failed=0`、`part.text==assistant==1/会话` | **成立** |
| M4 等分母 | 两臂 `total_sessions=4`；bad 4/4=1.0 vs fixed 2/4=0.5 | **成立** |
| AEP | 两臂 9/9 PASS（含 scale_events 4/4、thrash 0≤1）；secondary manifest 派生 + 时序 | **成立** |
| E2b 判定 | `e2b/verdict.json`（met；六格；timing gate pass；11/11 反事实；5 旧 verdict sha 未变） | **成立** |
| SEM | `e2b/sem_compare_r{1,2,3}.json` 3/3 pass（基线复用 E2 pristine，已注明） | 成立 |
| GN-004 | `e2b/verify/GN004_E2B_VERDICT.json`（警示放行，HARD=0，soft 3，已处置） | 成立 |
| N=50/100 | `e2b/G_ROUND_GO_E2B.md` + verdict `n_scale`（BLOCKED(resource)，approval_ref 在案） | 未跑 |

**纪律**：`superseded` = `e2b/treatment/*`（pre-AR1）+ `e2/treatment/*`；判定只用 `e2b/treatment_v2/*`；`public/` 零写入；v4-pro 命中 0；F34 未动。




## 二十八、P0 修复证据（2026-11-11；append-only）

| 判据/项 | 证据 | 状态 |
|---|---|---|
| **AR0-5（P0）** | `run_e0c/ar05/e2e_readback.json`（rm_message=3/rm_part=3、tool parts、query_only）+ `rebuild_log.jsonl`（equal:true）+ pytest readmodel 13 / event 30 | **已修（FIXED）** |
| **AR0-4（P0）** | `run_e0c/ar04/ar04_evidence.json`（6 键触发值）+ 契约 §九 + 候选 schema counters 5→11 + `test_healthz_counters.py` 2 passed | **已修（FIXED）** |
| **回归** | `session aep event readmodel compat` = 138 passed（F40 PASS 22.95s） | 成立 |
| **探针不回归** | M1 56.0ms / M3 2.637·0.539·0.056 / M2LOOP 41.4 cps / M4 0.5（2/4） | 成立（M1 为方差） |
| **残余** | `rm_message.content/data` additive 列 → `readmodel_contract@0` 待 A0-ARCH；`lag` 语义（绝对时延） | 已登记 |

**纪律**：未写 `public/`（候选 schema 仅 `compat/proposed_schemas/`）；真实 API 0 次；未进入 E1/FULL；N=50/100 未跑；旧 verdict 未改；F34 未动。

**纪律**：A0 以产品修复消除 SEM 缺项（未用「人类接受偏离」）；`public/` 零写入；旧 verdict 未改；密钥零落盘。

**红线**：`public/` 零写入；无按名杀；未碰 4096/8770/23333；密钥零落盘；无 >5min 单轮；旧 verdict 未改。






## 十九、交接（三段，强制）

- **(1) 工程过程**：C0 → STRATEGY v2 → 加载 X4/popper/G0 → 旧草案 salvage → 读 R1–R6 + AEP → 2 路核对 → v1 → **R1 阻断** → v2 → **R2 阻断** → v3 → **R3 阻断** → v4 → **R4 阻断** → v4-r4 → **R5 警示放行** → v4-r5 → **R6 阻断** → v4-r6 → **R7 警示放行** → v4-r7。
- **(2) 交接状态**：F701 · CP0 收口 · 三值 = **未闭合**（**R7 警示放行（无 HARD）** → 人类 `[V]`（基本批准已落）→ Homura；E0 预注册/verdict 未落盘）。
- **(3) 最终结果**：证据面 v4-r7 完成；SP-01..04/06/07/09 通过、SP-03 = R7 修正、SP-05 = 字段收口后、SP-08 = R5 发现/R7 复算；未闭合项 = FC-02/03/04、E 轮实测（`[UNMEASURED]`）、FC-14..FC-23/FC-28/FC-29；接续入口 = `[V]` → Homura → `[P-A0-1]`。

## 三十二、N 补跑证据（2026-11-11；append-only）

| 项 | 证据 | 状态 |
|---|---|---|
| N=50/100 数值 | `e2b/scale/*/M2LOOP.*.json` + `stats/e2b_stats.json.metrics.N_SCALE`（单 rep；逐格 `same_window`） | 成立（`MEASURED_EXPLORATORY`） |
| baseline 崩塌 | `w1_n100_base` 1 turn/60s；`w2_n100_base` 4/30s；`baseline_collapsed=true` | 成立 |
| A0 容量上限 | `turns_failed` 312/2224 + `EUREKA_SHARD_DOWN` 166/200、175/200 | 成立（产品发现） |
| 时间墙/审批 | case 480s/900s、`human_approved=true`、approval_ref 在案、实际 <=83.3s | 成立 |
| SOFT-R3-1/2/3 | 报告参数改写 + 归因更正 + fig2/fig8 散点（`CHARTS_NOTES.md`）；自检 124/124 | 已修 |
| 红先证 | selfcheck 4 变异全红 | 4/4 |
| N=20 未动 | `verdict.json` met；N=20 冻结件 mtime 早于 R2/scale | 成立 |

## 三十三、容量修复证据（2026-11-11；append-only）

| 项 | 证据 | 状态 |
|---|---|---|
| 容量覆盖 | `scale_lfl/*/shard_capacity.json` + `case_meta.shard_capacity` + `arm_state.pids.shards`（5/8 一致；cap 80/128） | 成立 |
| blocking SHARD_DOWN | 8 格 fixed 全 PASS、`in_flight_at_end=0`；上轮 166/200、175/200 → 0 | 成立 |
| AEP 不变量 | `aep_fixed_n50` 5 shards 下 9/9 PASS（新跑） | 成立 |
| Tier A 同参 | 8 格 `cmd.json` 参数逐格一致（45000/1000/8000/200/3000） | 成立 |
| Tier A 比值边界 | 4/4 `denominator_floor_or_collapsed=true`；baseline aborted 88/192/94/97 | 成立 |
| Tier B | 3 PASS（37.133/35.622/15.467）+ 4 UNDECIDABLE（STALL） | 成立 |
| 失败构成 | blocking 0 / transient 409 67 / NOT_READY 624 / client 10048 546（D-T2）/ other 17 | 成立 |
| 自检/红先证 | 307/307；4/4 红 | 成立 |

## 三十四、M3 机械头就地（2026-11-12；append-only）

> **人类裁决**：原 `FIXATION.md` 已按人类裁决移除；`F701_eureka-prokaryon@v2/` 已删除；F701 五份固定文档就地各加机械头；不建 `@v3`。

- `FIXATION` 已按人类裁决移除；`@v2` 已删除；机械头就地（`.eureka/.anchors/specs/F701_eureka-prokaryon/{spec,topology,tasks,checklist,note}.md` 顶部 `anchor-header/v1`）。
- 本文件 CP0/CP0b 的证据引用已改为「五份固定文档顶部 `anchor-header`（F701@inplace）」；判据与三值不变。

## 三十四、FULL 证据（2026-11-11；append-only）

| 项 | 证据 | 状态 |
|---|---|---|
| 构建 A/B/C | `full/build_{a,b,c}/REPORT.md` + `file_manifest.txt` | 成立 |
| 全模块回归 | `231 passed`（`full/regress/channelA/pytest_full.json`） | 成立 |
| 读模型重建 | 四份 hash 全等 `e10c850a…`、5 表 0 diff | 成立 |
| live 对账 | `ok=true`（15/15/15，terminal 3/3/3）+ 缺口红先证 | 成立 |
| MDLT | 8/8 PASS，1.687s（`full/regress/mdlt/*`） | 成立 |
| N=20 判定 | 4/4 格 PASS（M1 68/153ms、M2 50.6/28 cps 等） | 成立 |
| 容量点 | W1 25.8 / 14.02 cps；W2 N=100 baseline 0.0222 → `UNDECIDABLE` | 未闭合（D-T2） |
| G-V3-b | `human_review/G-V3-b/G-V3-b.html` + 8 图 + 62 claims/123 refs | 成立 |
| 器械 | `client_10048` 862 次 → D-T2；P1 409/503 未修 | 登记 |

## 三十五、P1/D-T2 证据（2026-11-12；append-only）

| 项 | 证据 | 状态 |
|---|---|---|
| fixed 容量覆盖 | `scale_lfl3/*/shard_capacity.json`（N=50→5/cap80；N=100→8/cap128）+ `arm_state.pids.shards` | 成立 |
| 409/503/10048 | 4 格 fixed 全 **0/0/0**（`M2LOOP.evidence.detail.errors` 回源） | 成立 |
| 修复链 | S1 45→S2 36→S3 0（N50）/196(503,N100)→S4 0 | 成立（未合并） |
| AEP 不变量 | `aep/test_aep.py` 18 例绿（修复后） | 成立 |
| D-T2 | `fix_dt2/redfirst_keepalive.json`（no-reuse RED / reuse GREEN）；连接/请求比 51/8505 等 | 成立 |
| like-for-like | 8 格 `cmd.json` 同参（45000/1000/8000/200/3000）；baseline collapsed 如实 | 成立 |
| N=20 冒烟 | 64.2 / 30.2 cps，0 错误（不入判定） | 成立 |
| 测试 | 241 passed（+8/+5/+2） | 成立 |
| backlog | 类属性注入 + `test_http_backlog` 2 例（R5 后修） | 成立 |
| GN R5 | `e2b/verify/GN004_E2B_VERDICT_R5.json`（警示放行，HARD=0，SOFT 已修） | 成立 |
