# F40 收口准备叶 S-B3 — 静态收口 / 迁移方案 / 人类签收包

> **角色**：S-B3（f40 收口准备叶，只做静态收口 / 迁移方案 / 签收包）。
> **写面**：`.trae/specs/f40-test-entry-adapter/ledger/**` + `note.md`（append）；`test_reports/f40_test_adapter/**` 只读（未新增报告）。
> **禁写已遵守**：未写 `current-note.md`、`public/**`、产品码、rules、根 `AGENTS.md`；未接 dev / 核 / 桥 / Cherry；未跑 live。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（2026-11-07 09:41 +08:00，均为原文逐份读取）。
> **结论口径**：**不宣称 F40 闭合**。本文只输出「可签收 / 可全局强制」的缺口清单与执行包。

---

## 〇、一页摘要

| 项 | 结论 |
|---|---|
| 技术判据 | self-test **15/15**、trial **4/4**、GN-004 R1/R1b/R2 **均警示放行（无 HARD/SOFT_BLOCK）**、四锚齐备、证据齐备 |
| AGENTS 上提 | 根 `AGENTS.md` v46 已含 §4.10 测试执行纪律、§4.13 F40 唯一入口段、§4.16 引用；**文本已上提，正式全局强制仍待人类签收** |
| 最大缺口 | **人类签收 / 全局闭合裁决未发生**；CI 强制拦截未实现；现有脚本迁移未开始；非 Windows 未移植 |
| 残余 | O4（自然退出后后代不清扫）、O6（avail 未知 fail-open）R2 已接受为残余，未关闭；O8 `.eureka/skills/**` mtime 具体写者当前不可判定 |
| 迁移清单 | **P0 16 个闭合证据脚本** + **P1 31 个可复用套件/门脚本**（另 P2/P3 不迁移，仅冻结） |
| 非 Windows 阻塞 | **12 项**（进程树/信号/无窗旗标/内存 API/WinError/路径/`.cmd` 解析等） |
| 待人类项 | **8 项**（见 §五） |
| wall | S-B3 **未跑测试**；复用既有 self-test 证据 **8.635s / 9.567s（均 ≤60s）**；trial 合计约 1.67s；一次递归 CI 扫描超 120s 被 shell 终止（非测试、未产生结论） |

---

## 一、全局闭合判据逐条：现状与缺口

> 判据来源：`spec.md §十 C1–C12` + `checklist.md §一/§三` + `branch_gap_audit.md` f40 段（§3.7 / §四 / §五 / §七）。
> 判定说明：**「满足」= 有可独立读取的证据且本轮静态复核一致；「缺口」= 尚未满足或仅有部分证据。**

| # | 闭合判据 | 现状 | 可独立读取的证据 | 缺口 / 风险 | 签收判定 |
|---|---|---|---|---|---|
| G1 | self-test **15/15** | **满足**：最新既有 run `20261106T173336Z_31060` = 15/15、`all_passed=true`、8.635s；锚点引用 run `20261106T172321Z_28704` = 15/15、9.567s | `test_reports/f40_test_adapter/self_test/20261106T173336Z_31060/{summary,time_wall}.json`；`.../172321Z_28704/**`；adapter SHA256 `E7DC5DA8…8BD69E67C1`（1800 行 / 非空 1679） | 最新 8.635s run **未被根 AGENTS / checklist 引用**（文档滞后，不影响判据）；本轮按纪律**未重跑** | ✅ 技术判据满足 |
| G2 | trial **4/4** | **满足**：T1 1 case、T2 1 case、T3 2 case，全部 `PASS`、`orphans=[]`、`wall_violation=false` | `test_reports/f40_test_adapter/trial/{T1_python_ok,T2_existing_script,T3_parallel}/summary.json` 及每 case `result.json` | 非 MDLT 实机；只是入口可用性替代证据（`checklist §二` 已明示） | ✅ 技术判据满足（范围受限） |
| G3 | GN-004 **R1/R1b/R2** | **满足**：三次均 **CAUTION-PASS / 警示放行**，HARD_BLOCK=无、SOFT_BLOCK=无 | `test_reports/f40_test_adapter/gn004/{R1_review,R1b_review,R2_review}.md` | R2 原文明确「**整体未闭合**」；R2 接受 O1/O2/O3/O4/O6/O9/O11/O12 为观察/残余 | ✅ 独立审查通过（不等于闭合） |
| G4 | 任务四锚齐备 | **满足**：`spec/topology/tasks/checklist` + `note` 同目录；T5/T6 已完成 | `.trae/specs/f40-test-entry-adapter/*.md` | 四锚状态仍写「未闭合」（正确）；`tasks.md §三` 有 1 行条件触发项 `T3-W2b-gn004` 为「未开始」（条件未触发，非缺口）；**G2 = N/A** 已在 spec §十二 / checklist §七 声明 | ✅ 结构满足 |
| G5 | 证据齐备 | **满足（静态抽检）**：最新 self-test 每个 case 目录 13 个文件；trial 每 case 9 个文件；`summary/time_wall/result/orphans` 均可读 | `self_test/20261106T173336Z_31060/<case>/**`；`trial/**` | 证据只追加；未删除；**未见证据缺失** | ✅ 满足 |
| G6 | **AGENTS 上提** | **文本满足**：根 `AGENTS.md` v46 已含 §4.10「测试执行纪律（2026-11-07 F40 补）」、§4.13「唯一测试入口适配器（F40；2026-11-07 人类授权；强制）」、§4.16 规则 4 引用适配器 | 根 `AGENTS.md`：§4.10 约 L343；§4.13 F40 段约 L412–422；§4.16 规则 4 约 L512 | **「已上提」≠「已签收」**：正式全局强制需人类确认；本叶不得改根 AGENTS | ⚠️ 文本已上提，签收待决 |
| G7 | **人类签收 / 全局闭合** | **未满足** | 无签收记录；R2 只给「可进入主线程 AGENTS 强化」 | **这是当前唯一阻断全局闭合的硬缺口** | ❌ 未满足 |
| G8 | 迁移 / CI / 非 Windows（spec 明确为后续批次） | **未开始** | `spec §二 2.2`、`checklist §六`、`README §4/§5` | 不影响本批 C1–C12，但影响「全局强制」落地 | ⏭️ 后续批次 |

### 1.1 判据映射补充（C1–C12）

| C | 状态 | 说明 |
|---|---|---|
| C1 CLI | 满足 | `group_lead_acceptance/cli_help.txt` 当前已是 **S1–S12**（R2-N1 已关闭）；`param_checks.txt` 有参数错误 exit 2 |
| C2 代码级墙 | 满足 | `Popen` + watchdog + `time.monotonic`；S2/S3 |
| C3 无 PIPE | 满足 | 静态检索 `stdout=PIPE` / `stderr=PIPE` = 0 命中 |
| C4 资源门 | 满足 | S8 纯函数 + S11 preflight + S12 runtime |
| C5 并行/多发 | 满足 | S4 3×PASS + 3 独立证据目录；T3 2×PASS |
| C6 审批门 | 满足 | S5/S6a/S6b/S6c |
| C7 清理/orphan | 满足（受 O4 残余限制） | 13+4 case `orphans=[]`；未做 detached 对抗 |
| C8 六值 + 墙字段 | 满足 | S9 `problem_count=0`；S10a FAIL；S10b UNDECIDABLE 纯函数；**UNDECIDABLE 无真实 result.json e2e**（R2 判口径可接受） |
| C9 README | 满足 | 六项齐备；README SHA256 `0BFE8505…B53A38D`（207 行 / 非空 153） |
| C10 真实试用 | 满足 | trial 4/4 |
| C11 GN-004 | 满足 | R1/R1b/R2 均无 HARD/SOFT_BLOCK |
| C12 写面 | 满足（F40 范围内） | 未见 F40 写禁写面；O8 `.eureka/skills/**` 判非 F40、写者不可判定 |

### 1.2 全局闭合缺口（按阻断强度）

1. **P0 阻断**：人类签收 / 全局闭合裁决未发生（G7）。
2. **P1 强制落地缺口**：CI 强制拦截未实现（无法阻止绕过适配器直跑）；现有脚本迁移未开始。
3. **P1 平台缺口**：非 Windows 无支持；当前只能声明 Windows-only。
4. **P2 残余**：O4/O6 未关闭（R2 已接受为残余）；detached 孙进程逃逸未对抗测试；O8 mtime 具体写者不可判定。
5. **P3 文档**：最新 self-test run 未引用；根 AGENTS 引用 9.567s 而非最新 8.635s（非阻断）。

---

## 二、既有脚本迁移：清单 / 优先级 / 批量策略

### 2.1 口径与规模（静态盘点）

- `test_reports/**` 下 `.py` 总数 **95,717**；其中 **91,099 是环境副本**（`instances/**` 60,180 + `f17_r4/**` 30,919），**不属于迁移对象**。
- **非环境副本 `.py` ≈ 4,618**（静态过滤 `\instances\` 与 `\f17_r4\` 后）。其中含大量一次性 recon/diag、helper、历史 f13/f18 脚本。
- 迁移对象不是「全部 4,618」，而是**会产出闭合/委派/审查证据的测试入口**；一次性诊断脚本只冻结，不迁移。
- 活跃分支静态计数（含 helper，需 triage）：

| 分支 | `.py` | 含 `timeout=` | 含 `sleep(` | 含 deadline/monotonic 类 | 说明 |
|---|---:|---:|---:|---:|---|
| f21 | 1,278 | 762 | 448 | 321 | 历史最大；多数一次性/批处理 |
| f27 | 420 | 149 | 121 | 131 | 多轮 live/recon |
| f28 | 278 | 111 | 105 | 74 | 多轮 live/recon |
| f37 | 247 | 75 | 25 | 81 | live 证据多 |
| f24 | 233 | 95 | 53 | 44 | 双通道历史 |
| f20_live | 179 | 78 | 78 | 57 | live 探针 |
| f34 | 175 | 76 | 63 | 45 | hang guard |
| f31 | 148 | 47 | 27 | 29 | 审计 |
| f26 | 103 | 55 | 60 | 51 | 模式 live |
| f39 | 58 | 29 | 25 | 20 | **当前活跃闭合证据** |
| f24gb | 39 | 13 | 5 | 12 | **GB1 静态/红队/live** |
| mdlt_v2_20261104 | 21 | 8 | 12 | 9 | **MDLT v2 审计** |

> 说明：`timeout=` 含 `subprocess.run(timeout=)`（AGENTS 明确「仅外部 timeout 不算代码级墙」）；「含 deadline/monotonic 类」仅为文本命中，**不等于**该脚本已满足代码级墙，必须逐脚本复核。

### 2.2 迁移分级（M0–M4）

| 级 | 定义 | 规模（静态） | 是否必须经适配器兼容入口 | 是否进 CI 强制拦截 | 处置 |
|---|---|---|---:|---|---|
| **M0 已合规** | 适配器自身 `--self-test` + 已 trial 的配方 | 1 个适配器 + 3 条 trial 配方 | 是（self-test 为 bootstrap 自指例外，可直接跑） | 是（CI 直接跑 `--self-test`） | 保持；证据只追加 |
| **M1 = P0 闭合证据脚本** | 当前正在为 f39 / f24gb / mdlt 闭合提供证据的 live/红队/审计入口 | **16**（见 §2.3） | **是，立即** | **是**（迁移后） | 只做 **compatible entry** 配方 + 包装，**不改脚本、不改产品** |
| **M2 = P1 可复用套件/门脚本** | 可重复跑的静态套件、回归、审计、红队剧本 | **31**（见 §2.4） | **是** | **是**（迁移后） | 同上；补 `PROGRESS` 仅通过包装层，不动脚本 |
| **M3 = P2 一次性诊断/recon** | `diag_*` / `inspect_*` / `dump_*` / 一次性 `probe_*` / 历史 `bb_*` / `f13_*` 等 | 约 3,000+（f21/f24/f27/f28/f37/f34/f26/f20_live/f31 等） | 否（临时诊断可豁免；**若要产出闭合证据则必须经适配器**） | 否 | **冻结，不迁移**；只在需要复跑时套用适配器 |
| **M4 = P3 归档/环境副本** | `instances/**`、`f17_r4/**`、历史根级一次性脚本 | 约 91,000+ | 否 | 否 | **只读冻结**；不审计、不迁移 |

> **关键纪律**：M1/M2 的「迁移」= **兼容入口配方 + 包装层 + 清单登记**，不是把脚本改成 adapter-native。任何正式执行 / 复跑 / 取证必须经 `test_entry_adapter.py`；脚本自身 oracle / MDLT 前置门 / 器械自检 / 红先证仍归脚本与人类（适配器不是 oracle）。

### 2.3 P0 清单（16 个，必须立即经适配器兼容入口）

| # | 脚本 | 角色 | 迁移动作 | 备注 |
|---:|---|---|---|---|
| 1 | `test_reports/f39/w7/live_20261105/probe_t10_t11.py` | f39 T10/T11 live | 配方 + 包装 | 需 dev/核；无环境时只能 preflight，不得报绿 |
| 2 | `.../f39/w7/live_20261105/probe_case_t10_resume_leaf.py` | f39 T10 resume | 配方 + 包装 | 同上 |
| 3 | `.../f39/w7/live_20261105/probe_case_t3_kernel_k.py` | f39 T3 kernel | 配方 + 包装 | 同上 |
| 4 | `.../f39/w7/live_20261105/probe_case_idempotency.py` | 幂等对账 | 配方 + 包装 | 同上 |
| 5 | `.../f39/w7/live_20261105/probe_case_product_ui.py` | UI 取证 | 配方 + 包装 | 同上 |
| 6 | `.../f39/w7/live_20261105/probe_case_s3_s5.py` | S3-S5 live | 配方 + 包装 | 同上 |
| 7 | `.../f39/w7/live_20261105/red_first.py` | 红先证 | 配方 + 包装 | 脚本内判据不变 |
| 8 | `.../f39/w7/fix_20261106/live/probe_t10_t11_t13.py` | T10/T11/T13 | 配方 + 包装 | 同上 |
| 9 | `.../f39/w7/fix_20261106/runid_parity_20261107/live/probe_t10_t11_t13_parity.py` | runId parity | 配方 + 包装 | f39 闭合核心证据 |
| 10 | `.../runid_parity_20261107/live/probe_t11_turn_existence.py` | turn 存在性 | 配方 + 包装 | 同上 |
| 11 | `.../runid_parity_20261107/live/probe_t13_root.py` | T13 root | 配方 + 包装 | 同上 |
| 12 | `.../runid_parity_20261107/live/red_first_exit_mapping.py` | exit mapping 红先证 | 配方 + 包装 | 同上 |
| 13 | `.../f39/w7/fix_20261106/runstate_20261107/live/probe_t13_root.py` | T13 runstate | 配方 + 包装 | 与 #11 为不同目录版本，需按证据源区分 |
| 14 | `.../runstate_20261107/live/diag_runstate.py` | runstate 诊断 | 配方 + 包装（仅当用于闭合证据） | 纯诊断可降 P2 |
| 15 | `test_reports/f24gb/channelB/live/run_b2_session.py` | GB1 B2 session | 配方 + 包装 | 需 dev/offset |
| 16 | `test_reports/f24gb/redteam/live/rt_probe.py` | GB1 红队 | 配方 + 包装 | 红队判据不变 |

> 另：`test_reports/f39/graph/check_independent_set.py` 已在 trial T2 经适配器 PASS，视为 **M0 已示范**；可纳入 CI 静态门（见 §2.4）。

### 2.4 P1 清单（31 个，可复用套件/门脚本）

| # | 脚本 | 类别 |
|---:|---|---|
| 1 | `test_reports/f39/regression_20261105/run_regression.py` | 回归套件 |
| 2 | `.../f39/regression_20261105/aggregate.py` | 套件 helper（随主脚本） |
| 3 | `.../f39/testalign_20261105/run_align.py` | 对齐套件 |
| 4 | `.../f39/testalign_20261105/run_typecheck.py` | typecheck 包装 |
| 5 | `.../f39/w0/check_abort_truthiness.py` | 静态检查 |
| 6 | `.../f39/w0/check_activity_oracle.py` | 静态检查 |
| 7 | `.../f39/w0/check_invariants.py` | 静态检查 |
| 8 | `.../f39/w0/check_semantic_invariants.py` | 静态检查 |
| 9 | `.../f39/w0/diff_vs_public.py` | 契约 diff |
| 10 | `.../f39/w0/validate_schemas.py` | schema 校验 |
| 11 | `.../f39/w0/root2/check_oneof.py` | schema 检查 |
| 12 | `.../f39/w0/root2/reverify_root2_draft.py` | 复核 |
| 13 | `.../f39/graph/check_independent_set.py` | 独立集/顺序检查（已 trial） |
| 14 | `test_reports/f24gb/channelA/static/run_l1_gb.py` | GB1 L1 静态 |
| 15 | `.../f24gb/channelA/static/run_l2_gb.py` | GB1 L2 静态 |
| 16 | `.../f24gb/channelA/static/a_fix/run_l1_a1_gb.py` | GB1 A1 |
| 17 | `.../f24gb/channelA/static/final/run_l1_a1_final.py` | GB1 A1 final |
| 18 | `.../f24gb/channelA/static/final/vgb2_static_audit.py` | V-GB-2 静态审计 |
| 19 | `.../f24gb/channelA/static/final/gate_selftest.py` | 门自测 |
| 20 | `.../f24gb/channelA/static/l1e1/run_f27_cluster_actions.py` | f27 集群动作 |
| 21 | `.../f24gb/channelA/static/resource_opt/run_rb_opt.py` | 资源优化 |
| 22 | `.../f24gb/channelA/static/retry/run_rb_batch.py` | 重试批 |
| 23 | `.../f24gb/coverage/audit_coverage.py` | 覆盖审计 |
| 24 | `.../f24gb/m1/audit_delta.py` | M1 审计 |
| 25 | `.../f24gb/m1/supplement/audit.py` | M1 补审 |
| 26 | `.../f24gb/channelB/live/run_b2_todo.py` | GB1 B2 todo |
| 27 | `.../f24gb/channelB/live/run_case_override.py` | case override |
| 28 | `.../f24gb/channelB/live/run_f13_offset.py` | offset 实例 |
| 29 | `.../f24gb/redteam/live/rt_f38_replay.py` | 红队 replay |
| 30 | `test_reports/mdlt_v2_20261104/audit_rules.py` | MDLT v2 审计规则 |
| 31 | `test_reports/mdlt_v2_20261104/redfirst_v2_audit.py` | MDLT v2 红先证 |

> `mdlt_v2_20261104/build_audit.py` 为构建 helper，随 #30/#31 一起纳入，不单列为门。
> 计数口径：P0 **16**、P1 **31**（均不含 M3 一次性诊断与 M4 环境副本）。

### 2.5 兼容入口配方（不动脚本）

对 P0/P1 统一使用「**配方文件 + 薄包装**」；脚本本体零改动。

```text
python test_reports/_harness/test_entry_adapter.py ^
  --script <脚本路径> [--script-arg <原参数> ...] ^
  --cwd <原工作目录> ^
  --case-timeout-s <脚本自身合理上限，默认 120> ^
  --whole-timeout-s 300 ^
  --stall-s 30 ^
  --evidence-dir test_reports/f40_test_adapter/runs/<branch>/<case-id> ^
  --json-out <evidence-dir>/summary.json
```

约束：

1. **每个 case 独立证据子目录**；不得复用旧目录覆盖证据。
2. **`--case-timeout-s` 必须按脚本真实上限设置**；`>120s` 必须 `--approved-overrun + --approval-ref`；`>300s` 必须 `--human-approved + --approval-ref`。
3. **静默脚本**须在包装层设置合理的 `--stall-s`，或让脚本写 `TEST_WALL_PROGRESS_FILE`；**不得**通过放宽 stall 来「让它过」。
4. **交互 stdin** 脚本不兼容（stdin=DEVNULL）；须改由脚本自身读配置或拆非交互入口（属脚本改造，另批）。
5. **live 脚本**在无 dev/核/offset 时只能得到 `BLOCKED`，**不得**把 `BLOCKED` 写成产品绿/红。
6. **包装层不得改判据**：退出码只反映适配器六值；脚本 oracle 仍在脚本内。
7. **`.cmd` / `.ps1` / npm 脚本**：优先解析到 `node` / `python` 可执行本体；若必须经 `.cmd`，先做 Windows 兼容性 trial（风险 R-3）。

### 2.6 批量策略（5 批，全部不动产品）

| 批 | 内容 | 前置 | 产出 | 验收 |
|---|---|---|---|---|
| **B0 注册** | 生成迁移清单（本文 §2.3/§2.4）+ 每条配方；只读扫描，不改脚本 | 人类授权写面扩展 | `ledger/migration_manifest.md`（后续批） | P0/P1 每条有 owner / 证据源 / 超时 / 是否需要 dev |
| **B1 P0 兼容入口** | 16 个 P0 套配方；静态 preflight + 在所属支线各跑 1 次（有环境时） | B0；所属分支同意 | 每条 case `result.json` / `summary.json` | 无 orphan / 无 wall_violation；`BLOCKED` 如实记 |
| **B2 P1 兼容入口** | 31 个 P1 套配方；静态门优先（不依赖 dev） | B1 经验 | 每套 1 次基线证据 | 六值语义正确；无 PIPE；无 orphan |
| **B3 CI 强制拦截** | 注册表 + `ci_guard`（禁止直跑 P0/P1）+ CI job 只调用适配器 | B1/B2 至少各 1 次绿 | CI 配置 + guard 证据 | 直跑被拒、经适配器通过；`--self-test` 例外 |
| **B4 adapter-native（可选）** | 仅对高频门脚本补 `PROGRESS` 与统一退出语义 | B3 后按需 | 脚本改造（另授权） | 红先证 + 证据不退化 |
| **B5 非 Windows** | 见 §三，独立批 | 人类定优先级 | 平台抽象层 + 矩阵 | Windows 回归不退化；POSIX 红先证 |

> **不动产品承诺**：B0–B3 只新增/修改 `test_reports/_harness/**`（后续授权）与配方/CI 配置；**不改 `modules/**`、`public/**`、`opencode/**`、`.eureka/**`、现有脚本本体**。B4 才可能改测试脚本，且仍不碰产品码。

### 2.7 CI 强制拦截设计（后续批，不在本叶落地）

- **注册表**：`test_reports/_harness/migration_manifest.json`（P0/P1 路径 + owner + 允许的 CLI 模板 + 例外）。
- **guard**：CI 前置 job 扫描 CI 配置 / shell 历史 / PR diff 中的直接调用（`python test_reports/...`、`npx vitest`、`node .../playwright`、`python probe.py`）；命中且不在适配器 argv 内 → **失败**。
- **allowlist**：`test_entry_adapter.py --self-test`；适配器自身 bootstrap。
- **job**：`windows-latest` 必跑；Linux/macOS 在 §三 N4 前为 advisory。
- **证据**：CI 产物上传 `test_reports/f40_test_adapter/runs/ci/<run_id>/**`；缺证据不得 PASS。
- **现状**：仓库根 **无 `.github/`、无 `.gitlab-ci.yml`、无根 `package.json`**，CI 基础设施需另批建立。

### 2.8 迁移风险

| ID | 风险 | 影响 | 缓解 |
|---|---|---|---|
| R-1 | live 脚本依赖 dev/核/offset，CI 无法直接跑 | P0 部分只能本地/支线跑 | CI 只跑静态 P1；P0 由所属支线经适配器跑并上传证据 |
| R-2 | 脚本静默无输出 → STALL 误判 | 假红 | 包装层设合理 stall；脚本补 `PROGRESS`（B4） |
| R-3 | `.cmd` / `.ps1` 在 `Popen` 下解析差异 | 启动失败 | 优先解析 `node`/`python` 本体；先 trial |
| R-4 | 脚本自身 `subprocess.run(timeout=)` 仍是唯一墙 | 违规长跑 | 适配器外层墙兜底；B4 才移除内部唯一墙 |
| R-5 | 证据目录冲突 / 覆盖 | 证据串写 | 每 case 独立目录；只追加 |
| R-6 | 历史脚本有交互 stdin | 无法运行 | 不迁移，改非交互入口（另批） |

---

## 三、非 Windows 移植：阻塞点与分阶段方案（不执行）

### 3.1 阻塞点（静态定位）

| # | 阻塞点 | 代码位置 | Windows 依赖 | 非 Windows 后果 | 严重度 |
|---:|---|---|---|---|---|
| N-1 | 进程树终止 | `kill_pid_tree` L348–374；`_kill_tree` L655–677 | `taskkill /PID <pid> /T /F` | 无 `taskkill`；仅 psutil fallback；**无 psutil 时无法 kill** | 高 |
| N-2 | 无进程组/会话 | `_spawn` L527–546 `Popen(...)` 未设 `start_new_session` | Windows 父子关系天然可 `/T` | POSIX 下孙进程脱离进程组，`killpg` 也无从下手 | 高 |
| N-3 | 信号语义 | `kill_pid_tree` 仅 `/F` 或 `psutil.kill()` | 立即强杀 | 无 SIGTERM 宽限 → 可能丢清理；或 SIGTERM 被忽略后无升级 | 中 |
| N-4 | 无窗旗标 | `CREATE_NO_WINDOW` L35、L407；`Popen(creationflags=...)` L542 | `CREATE_NO_WINDOW=0x08000000` | POSIX 为 0（无害但无语义）；mac 无对应；`creationflags` 非 0 在 POSIX 可能报错（当前为 0，暂不触发） | 中 |
| N-5 | 可用内存 API | `_avail_mb_ctypes` L138–162；`read_avail_mb` L164–172 | `GlobalMemoryStatusEx` | 非 Windows 直接 `None`；无 psutil → **O6 fail-open** | 高 |
| N-6 | 孤儿识别 | `OS_HELPER_NAMES` L40；`_is_os_helper` L679–685 | `conhost.exe` 排除 | 非 Windows 的 OS helper 不排除 → 假 orphan；conhost 规则无意义 | 低 |
| N-7 | 异常/WinError 映射 | `run()` L429–476 捕 `BaseException`；无 `WinError`/`errno` 分型 | Windows 错误码 | spawn 失败统一 `internal_error: ...`，无可机判 `spawn_failed`；跨平台原因不稳定 | 中 |
| N-8 | 路径与分隔符 | `Path` 使用广泛；证据 JSON 字符串为原生分隔符；`REPO_ROOT` 相对解析 | Windows `\` | 适配器本体基本可移植；**下游脚本可能硬编码 `\` 或盘符** → 需脚本侧审计 | 中 |
| N-9 | 可执行解析 | `resolve_argv` L?（`.py` → `sys.executable`；否则 `shutil.which`） | `PATHEXT` / `.cmd` | POSIX 无 `.cmd`；Windows `.cmd` 经 `Popen` 有 shell 语义风险 | 中 |
| N-10 | 资源采样 | `tree_rss_mb` L179–196；`self_rss_mb` L174–177 | psutil 优先 | 无 psutil 时 RSS=0 → **资源断言失效**（RSS 高不触发） | 高 |
| N-11 | 进程存在性/PID 复用 | `_is_alive_match` L377–390 | psutil `create_time` | 无 psutil 一律 False → **orphan 判定不可用**（不得当绿） | 高 |
| N-12 | 自测期望 | S12 断言 `kill_method=taskkill`；S7 token 扫描 | `taskkill` / `conhost` | POSIX 需接受 `killpg`/`psutil` 并改期望；否则自测假红 | 中 |

> 结论：**当前是 Windows-only 设计**；非 Windows 不是「改几个常量」即可，核心是**进程组 + 信号 + 资源/孤儿读数**三条。

### 3.2 分阶段方案（不执行）

| 阶段 | 内容 | 验收 | 不改产品 |
|---|---|---|---|
| **N0 政策** | 明确 Windows-only；非 Windows 结果只能 `BLOCKED` / `UNDECIDABLE`，**不得报 PASS** | README / spec 失效条件保持 | 是 |
| **N1 平台抽象** | 新增 `_portable` 层：`no_window_flags()` / `kill_tree(pid)` / `avail_mb()` / `os_helpers()` / `spawn_group()`；CLI/六值/证据契约不变 | Windows 回归：`--self-test` 15/15、trial 4/4 不退化 | 是 |
| **N2 POSIX 进程树** | `start_new_session=True`；`SIGTERM` 宽限（≤5s）→ `SIGKILL`；`os.killpg(os.getpgid(pid))`；psutil fallback | Linux 红先证：孙进程必被清扫；`orphans=[]` | 是 |
| **N3 资源/孤儿** | Linux `/proc/meminfo MemAvailable`；macOS `psutil` / `sysctl`；无读数时按 O6 决策（见 §四） | S8/S11/S12 在 Linux 可复算；未知读数不 fail-open（或显式 flag） | 是 |
| **N4 CI 矩阵** | `windows-latest` 必跑；`ubuntu-latest` / `macos-latest` 先 advisory，N2/N3 绿后 required | 三平台证据齐；无平台特异性假红 | 是 |
| **N5 文档** | 更新 README §5 / spec §十一失效条件；平台矩阵与已知差异 | 文档与实测一致 | 是 |

> 本叶**不执行任何移植**；以上仅方案。当前任何非 Windows 运行不得产生闭合证据。

---

## 四、O4 / O6 残余：证据、owner、选项

> 来源：R2 审查 §3.4/§7；ACCEPTANCE §7.10/§7.11。R2 已将 O4/O6 **接受为残余**（不阻断），但**未关闭**。

### 4.1 O4：root 自然退出后，已记录后代不被清扫

| 项 | 内容 |
|---|---|
| 观察 | 只有「非自然决策」（TIMEOUT/STALL/BLOCKED(resource)/内部错误）会 kill PID 树；**root 自然退出时不扫后代**，仅在 `orphans.json` 报告 |
| 证据 | `_decide_exit` L644–653（自然退出只置 PASS/FAIL）；`_finalize` L714–716（仅 `proc.poll() is None` 时 kill）；`_collect_orphans` L687–711（记录不杀）；13 self-test + 4 trial case `orphans=[]`；detached 场景**未对抗测试**（topology B5） |
| 风险 | 脚本自然退出但留下后台孙进程 → 适配器报 PASS 且 `orphans=[]`（若未被 `_snapshot_tree` 捕获）或报告 orphan 但不清理；资源污染 |
| owner | f40 writer（下批 B4）/ 各 live 支线 owner（f39、f24gb）/ 适配器维护者 |
| 选项 A | **维持现状**（R2 已接受）：只报告，不清扫；文档标注 | 成本最低；不改变 PASS 语义 |
| 选项 B | **自然退出后按已记录 PID 清扫**（`--sweep-on-exit`，默认关；只按记录 PID + create_time，不按名） | 需新增红先证；可能误杀脚本有意保留的后台进程 |
| 选项 C | **严格门**：注册的闭合套件中 `PASS` 且 `orphans!=[]` → 降为 `FAIL` / `UNDECIDABLE` | 最安全；会改变门语义，需人类批 |
| 选项 D | **脚本契约**：要求 live 脚本自行清理后代；适配器只报告 | 责任前移；适配器不保证 |
| 建议 | **B（默认关）+ C（仅 CI 门/闭合套件）**；先补 detached 对抗红先证，再决定是否默认开 | 需人类裁决（PASS 语义变更） |

### 4.2 O6：`avail=None` 时资源门 fail-open

| 项 | 内容 |
|---|---|
| 观察 | 可用内存读不到（`None`）时：preflight **放行**；并发 cap **保持 requested**；runtime **跳过 avail 判定**。RSS 在无 psutil 时也为 0 → 资源断言整体失效 |
| 证据 | `_preflight` L515–520（`if avail is not None and avail < floor`）；`evaluate_resources` L198–208（`None` 不触发）；`read_avail_mb` L164–172；`_avail_mb_ctypes` L138–162（非 Windows 返回 None）；`tree_rss_mb` 无 psutil 返回 0；README §5 |
| 风险 | 无 psutil 的非 Windows / 受限环境 → 资源门静默失效，可能过载；且不会报 BLOCKED |
| owner | f40 writer / 非 Windows 移植批（N3）/ CI 维护者 |
| 选项 A | **维持现状**（R2 已接受）：未知不降并发；每 case preflight 仍尽力检查 | 成本最低；fail-open |
| 选项 B | **fail-closed**：未知 → `BLOCKED(resource_unverifiable)`（新增 reason） | 最安全；可能阻断合法无 psutil 环境 |
| 选项 C | **显式覆盖**：未知默认 `BLOCKED`；仅 `--allow-unknown-avail` 时放行并在证据标注 `degraded=true` | 可控；需新增 CLI |
| 选项 D | **要求 psutil**：无 psutil 直接 preflight BLOCKED | 简单；与「ctypes 兜底」设计冲突 |
| 建议 | **开发环境 C；CI/闭合门 B**；与 N3 一起落地，先红先证 | 需人类裁决（新增拒绝原因/CLI） |

### 4.3 其他残余（不展开，仅登记）

- O1/O2/O3/O9/O11/O12：R2 判为口径/文档/观察，不阻断。
- O8：`.eureka/skills/**` mtime 落在 F40 窗口，内容 0 F40 引用，R2 判非 F40 外部写入；**具体写者当前不可判定**（`branch_gap_audit §七`）。
- O13：`wall_actual` 含 cleanup/kill/reap 开销，已文档化。
- detached 孙进程逃逸：README §6.1 已知残余，未对抗测试。

---

## 五、人类签收包摘要（待人类项）

> 本叶**不能**代替人类签收；以下为需要人类明确裁决/授权的 8 项。

| # | 待人类项 | 选项 / 建议 | 为什么需要人类 |
|---:|---|---|---|
| H-1 | **确认全局闭合判据**：G1–G6 技术判据接受，G7 签收 | 建议：接受 G1–G6；G7 由人类签收后才可称「全局闭合」 | 闭合权归人类/主线，支线不得自称闭合 |
| H-2 | **AGENTS 全局强制正式化**：§4.10/§4.13/§4.16 文本已上提 | 建议：签收即视为全局强制生效；后续修改走 GN-004/人类授权 | 文本已存在，但「授权签收」需人类确认 |
| H-3 | **O4 决策**：A 维持 / B 清扫 flag / C 严格门 / D 脚本契约 | 建议：B（默认关）+ C（仅 CI/闭合套件），先红先证 | 改变 PASS 语义 / 可能影响 live 脚本 |
| H-4 | **O6 决策**：A 维持 / B fail-closed / C 显式覆盖 / D 要求 psutil | 建议：开发 C、CI/闭合门 B，随 N3 落地 | 新增拒绝原因/CLI；可能阻断无 psutil 环境 |
| H-5 | **迁移批授权**：B1 P0 / B2 P1 / B3 CI | 建议：先批 B0+B1（只读配方 + 16 个 P0），B2/B3 视 B1 证据 | 写面将扩展到 `test_reports/_harness/**` 与 CI 配置 |
| H-6 | **非 Windows 优先级**：N0–N5 | 建议：N0 立即（政策）；N1/N2/N3 在需要 Linux CI 前启动 | 工程资源取舍 |
| H-7 | **O8 mtime 归因**：具体写者不可判定 | 建议：接受 R2「非 F40」结论；若需追查，另立取证（不改 F40） | 证据不足，不得假装坐实 |
| H-8 | **文档更新授权**：最新 self-test `173336Z_31060` 引用；根 AGENTS 的 9.567s → 8.635s；R2-N2 变更档终态 | 建议：主线程 closeout 时统一更新；本叶只读 | 根 AGENTS / current-note 归主线程 |

### 5.1 人类签收最小清单（勾选式）

- [ ] 接受 self-test 15/15、trial 4/4、GN-004 R1/R1b/R2 无 HARD/SOFT_BLOCK
- [ ] 确认四锚与证据可独立复算（路径见 §一）
- [ ] 确认根 AGENTS §4.10/§4.13/§4.16 为全局强制
- [ ] 裁决 O4（A/B/C/D）
- [ ] 裁决 O6（A/B/C/D）
- [ ] 授权迁移 B1（P0 16 个）
- [ ] 授权/排期非 Windows N0–N5
- [ ] 决定 O8 是否另立取证
- [ ] **签收后**由主线程更新 `current-note.md`（G2 closeout）；**本叶未写**

---

## 六、三段交接（rules-5 §二）

### (1) 工程过程

1. 逐份读取四锚原文（`spec.md` / `topology.md` / `tasks.md` / `checklist.md`）+ `note.md`，记录「四锚已读」。
2. 读取 `test_reports/_harness/README.md`、`test_reports/f40_test_adapter/**` 证据、GN-004 R1/R1b/R2、`branch_gap_audit.md` f40 段、根 `AGENTS.md` §4.10/§4.13/§4.16。
3. 静态复核：adapter SHA256 / 行数 / 无 PIPE / taskkill 仅 `/PID` / 六值证据 / trial 计数 / README 哈希 / 最新 self-test 15/15。
4. 静态盘点迁移对象：区分环境副本（91,099）与非环境副本（≈4,618）；列出 P0 16 + P1 31。
5. 静态定位非 Windows 阻塞 12 项、O4/O6 代码位置与选项。
6. 产出本文件；append `note.md`；**未跑 live、未改产品、未重跑 self-test**。

### (2) 交接状态

- **当前节点**：S-B3 收口准备叶完成（静态）。
- **三值状态**：**未闭合**（F40 整体；本叶交付物已完成，但不等于 F40 闭合）。
- **已闭合（本叶范围）**：闭合判据逐条核对；迁移清单；非 Windows 阻塞清单；O4/O6 选项；签收包。
- **未闭合**：人类签收（G7）；CI 强制拦截；脚本迁移；非 Windows 移植；O4/O6 关闭；O8 归因。
- **当前不可判定**：O8 具体写者；detached 孙进程逃逸真实影响（未对抗测试）。

### (3) 最终结果

- **F40 技术判据满足**（self-test 15/15、trial 4/4、GN-004 三次 CAUTION-PASS、四锚/证据齐备、AGENTS 文本已上提）。
- **F40 未全局闭合**：唯一硬阻断是**人类签收 / 全局闭合裁决**；后续为 CI、迁移、非 Windows、O4/O6。
- **可进入主线程 AGENTS 强化 + 人类签收**，不得写成「已闭合」。

---

## 七、静态复算命令（不含测试执行）

```powershell
# adapter / README 哈希与行数
Get-FileHash -LiteralPath "test_reports/_harness/test_entry_adapter.py" -Algorithm SHA256
(Get-Content -LiteralPath "test_reports/_harness/test_entry_adapter.py").Count
Get-FileHash -LiteralPath "test_reports/_harness/README.md" -Algorithm SHA256
(Get-Content -LiteralPath "test_reports/_harness/README.md").Count

# 红线静态检索（应为 0 / 仅 /PID）
Select-String -Path "test_reports/_harness/test_entry_adapter.py" -Pattern "stdout=PIPE|stderr=PIPE|subprocess\.run\("
Select-String -Path "test_reports/_harness/test_entry_adapter.py" -Pattern "taskkill"

# 最新 self-test 结果
Get-Content -LiteralPath "test_reports/f40_test_adapter/self_test/20261106T173336Z_31060/summary.json" -Raw
Get-Content -LiteralPath "test_reports/f40_test_adapter/self_test/20261106T173336Z_31060/time_wall.json" -Raw

# trial 计数
Get-Content -LiteralPath "test_reports/f40_test_adapter/trial/T3_parallel/summary.json" -Raw

# 根 AGENTS 上提段
Select-String -Path "AGENTS.md" -Pattern "F40|test_entry_adapter"
```

> 注：以上为**只读**命令；不触发测试、不写证据。

---

## 八、停手条件与不宣称闭合

- 本叶**不宣称 F40 闭合**；任何「已闭合」表述均越权。
- 若后续有人要求把本文写成「已闭合」：**停手**，返回本文件 §五 待人类项。
- 若在迁移/移植中触碰 `public/**`、产品码、根 AGENTS、current-note、rules：**停手**并按写面规则上报。
- 若有人以「适配器已通过」替代脚本自身 oracle / MDLT 前置门 / 红先证：**停手**，该结论不成立。

---

## 九、本叶 wall / 资源

| 项 | 值 | 说明 |
|---|---|---|
| 测试执行 | **0 次** | 未跑 live / 未跑 self-test / 未接 dev/核/桥/Cherry |
| 复用 self-test 证据 | 8.635s（最新既有 run）/ 9.567s（锚点引用 run） | 均 ≤60s；未重跑 |
| trial 证据 | 0.551 + 0.541 + 0.578 ≈ 1.67s | 既有证据 |
| S-B3 静态审阅 | 约 10 分钟（会话内） | 非测试轮次，无测试墙 |
| 墙事件 | 1 次递归 CI 文件扫描超 120s 被 shell 终止 | 非测试、未产生结论；后续改定向扫描 |
| 资源操作 | 无 spawn / 无 kill / 无 dev / 无核 | 仅只读文件与 PowerShell 枚举 |

> **结尾**：F40 当前状态 = **技术判据满足 + 未全局闭合**；签收包已备，等待人类裁决。
