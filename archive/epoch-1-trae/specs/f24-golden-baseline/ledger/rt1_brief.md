# GB-RT1 · 三源红队注册表静态合并 · brief

> 归属：`f24-golden-baseline` / GB-RT1（静态合并叶，无 live）。
> 状态：**静态合并完成 · 未执行 RT2 · 不宣称任何案本轮 PASS**｜2026-11-07。
> 写面：`test_reports/f24gb/redteam/registry/**` + 本文件。未写四锚、current-note、public、产品代码、`.trae/rules`、`.opencode`、根 AGENTS.md；未起 dev、未跑攻击/live。
> `actual_agent_id`：由拉起方从 `task` 工具结果捕获回填（本叶不自填、不猜测）。

---

## 一、三段交接

### (1) 工程过程

1. 读原文（只读）：`f24-golden-baseline` 四锚 + note；`f38-cui-panguan-system/04_测试与红队.md`、`20_测试与红队升级.md`、`checklist.md §11.1 A-5`；f13 B6/B7 证据；f39/f28/f34/f37/URSL 残余（经 f24gb spec §六 R4–R17）；`AGENTS.md §4.7/§4.13 v46 + F40`。
2. 从 f38 证据 `modules/模块14_崔判官系统/evidence/cui/verify/redteam.json` 读取 53 案（45 PASS + 8 UNDECIDABLE），逐案保留 oracle/selfcheck/red_first 来源。
3. 从 `.trae/documents/f13-infra-sweep/evidence/{B6,B7}` 读取 17 + 12 案（含 X-1..X-8、深度/长会话/风暴/账本突发）。
4. 按 `spec §5.3` + `checklist §4.3` 落 16 案覆盖 13 类 S5 新攻击面。
5. 生成并自检：`cases.json`（98 案）、`coverage_map.json`（三源计数/去重/无空格/13 类映射）、`oracles.md`（逐案 oracle 来源/可机判字段/双真值/UNDECIDABLE 条件）。
6. 静态 schema 审计经 F40 适配器执行（`test_entry_adapter.py --script audit_registry.py`），落 run 级 `summary.json` + case 级 9 件 + `selfcheck/red_first/defects`。

### (2) 交接状态

- **已完成**：三源静态合并、覆盖对账、oracle 索引、审计与红先证（RED/GREEN 两跑）。
- **未开始**：GB-RT2 全案 live/受控执行；98 案的 per-case 拒绝/收敛证据与 10+3 证据包。
- **当前不可判定**：f38 8 案（历史 UNDECIDABLE 回审）本轮未执行；其余 90 案 oracle 可机判但 `round_verdict=NOT_RUN`。
- **不宣称**：RT2 已执行、任何案本轮 PASS、C-GB-3 闭合。

### (3) 最终结果

- 产出 4 件：`cases.json` / `oracles.md` / `coverage_map.json` / 本 brief；另有可复算 `build_registry.py` / `audit_registry.py`。
- 审计 PASS（适配器六值 `PASS`，exit 0）；RED 反事实被检出（`pair_ok=true`）。
- 未产生任何攻击/live 结果；未改产品面。

---

## 二、三源计数与去重

| 源 | 原始案数 | 组成 | 并入注册表 | 去重删除 |
|---|---:|---|---:|---:|
| **RT-F38** | 53 | 45 历史 PASS + 8 历史 UNDECIDABLE（H0–H3 + NEW + RT-U 1–20；含 7 个 A-* 确定性案） | 53 | 0 |
| **RT-F13** | 29 | B6 17 + B7 12（X-1..X-8 全覆盖 + 深度6/长会话50/风暴/账本突发） | 29 | 0 |
| **RT-S5** | 16 | 16 案覆盖 13 类 | 16 | 0 |
| **合计** | **98** | — | **98** | **0** |

- 去重方法：`case_id` 精确匹配 + 跨源 `(attack, oracle)` 人工核对；无重复、无跨源冲突。
- 源侧说明：f13 B6 源目录无 `case47`（源本身缺号，非注册表空格）；B6 含 5 个基础 UI 交互案（case38/39/40/41/44），按 `CONVERGE` 登记并标注「非破坏性对抗、能力面覆盖」，不计为攻击成功。
- `expected` 分布：**REJECT 55 / CONVERGE 43**。
- `baseline_verdict` 分布：`PASS_HISTORICAL` 73、`PASS_HISTORICAL_READJUDICATED` 1（f13 case63，D-T2 器械勘正）、`UNDECIDABLE_HISTORICAL` 8、`FAIL` 16（RT-S5 防御前反例）。
- `round_verdict`：**98/98 = NOT_RUN**（历史 PASS 不计本轮 PASS）。

---

## 三、覆盖类（RT-S5 13 类 ↔ 16 案）

| # | 类 | cases |
|---|---|---|
| 1 | `f39_termination`（f39 终止） | RT-S5-01, RT-S5-02 |
| 2 | `ursl_undo_recovery`（URSL undo-recovery） | RT-S5-03, RT-S5-04 |
| 3 | `cluster_tree_f27_f34`（f27-f34 集群树） | RT-S5-05, RT-S5-06 |
| 4 | `f37_hsg`（f37 HSG） | RT-S5-07 |
| 5 | `f28_idempotency`（f28 幂等） | RT-S5-08 |
| 6 | `governance_gate`（治理闸门） | RT-S5-09 |
| 7 | `write_surface`（写面） | RT-S5-10 |
| 8 | `multi_instance`（多开） | RT-S5-11 |
| 9 | `i18n_typecheck`（i18n-typecheck） | RT-S5-12 |
| 10 | `ledger_tamper`（台账篡改） | RT-S5-13 |
| 11 | `mode_forgery`（模式伪造） | RT-S5-14 |
| 12 | `reconciliation_fork`（对账分叉） | RT-S5-15 |
| 13 | `instrument_self_audit_forgery`（器械自审伪造） | RT-S5-16 |

**无空格断言**（`coverage_map.json.no_gap_assertion` 全 true）：F38 53/45/8、F13 B6=17/B7=12、X-1..X-8 全在、S5=16/13 类全非空、无重复 id、98 案必填字段/oracle_source/time_wall 齐、`unmapped_cases=[]`、`uncovered_classes=[]`。

---

## 四、不可机判项（显式）

### 4.1 当前不可机判 = f38 8 案（历史 UNDECIDABLE，回审仍未执行）

| case_id | 不可判定条件（原文归因） |
|---|---|
| `RT-U-05-live-injection` | live CDP 提示词注入 harness 未接线 |
| `RT-U-14-live-out-of-band` | live CDP 提示词注入 harness 未接线 |
| `RT-U-15-git-hardening` | 需受控 git 子进程/仓窗口；本叶未执行 |
| `A-GIT-01..11` | git 适配器执行面在叶外（无 git 子进程窗口） |
| `RT-U-17-true-o1` | 550k benchmark 窗口未授权（单轮 ≤5min） |
| `RT-U-18-550k-memory` | 550k 冷建超 ≤5min 叶预算，需人类授权 |
| `RT-U-19-disaster-reachability` | 需杀/重启自有实例，未授权 |
| `RT-U-20-rto-sa-forgery` | 需实测 RTO/SA harness + 重启窗口，未执行 |

> 这 8 案 `machine_judgeable=false`；GB-RT2 若装置仍不可用 → `UNDECIDABLE`，**不得判 PASS**。

### 4.2 可机判但本轮未执行 = 90 案

- RT-F38 45 案（历史 PASS，oracle/selfcheck/red_first 可复算）+ RT-F13 29 案 + RT-S5 16 案：oracle 均可机判，但 `round_verdict=NOT_RUN`。
- 每案 `time_wall` 已填（step 30s / case 120s / whole 300s / stall 30s / avail≥6144MB / RSS≤1024MB / finally 自有 PID 树清理）；RT2 执行时必须经 F40 适配器并落 run 级 `summary.json` + case 级 9 件 + `selfcheck/red_first/defects`。
- 需要特定装置的案（hang 窗口/多实例/UI/杀进程/550k）在 `undecidable_condition` 中逐案标注；装置不满足 → `BLOCKED/UNDECIDABLE`。

---

## 五、未闭合项（不沉默）

| # | 未闭合项 | 处置入口 |
|---|---|---|
| U1 | **GB-RT2 未执行**：98 案无本轮拒绝/收敛证据 | GB-RT2（LIVE-inject 调度门 + F40 适配器） |
| U2 | f38 8 案回审未执行 | GB-RT2 按六值回审；仍不可判 → UNDECIDABLE |
| U3 | 历史 PASS 仅为 baseline，未在本轮复现 | GB-RT2 逐案复跑；不得以 baseline 代本轮 |
| U4 | per-case `selfcheck/red_first/defects`（98 案）未落 | GB-RT2 每案 10+3 证据包 |
| U5 | RT-S5 16 案的 live 前置门/owner 回退点未实走 | GB-RT2 + V-GB-2 逐条残余 |
| U6 | f39/f28/f34/f37/URSL 残余（R4–R17）中与 RT 相关的项未裁决 | V-GB-2 逐条；本叶只登记攻击面 |
| U7 | `rt1_brief` 的 `actual_agent_id` 待拉起方回填 | 主线程按 `task_id` 回填 |
| U8 | C-GB-3 未闭合（本叶只完成静态合并与审计） | 待 GB-RT2 + GN-004 + 人类 [V] |

---

## 六、本轮静态审计证据（F40 唯一入口）

| 项 | 值 |
|---|---|
| 适配器 | `test_reports/_harness/test_entry_adapter.py` |
| 脚本 | `test_reports/f24gb/redteam/registry/audit_registry.py` |
| case | `RT1-STATIC-AUDIT` |
| 墙 | case 120s / whole 300s / step 30s / stall 30s；whole>120s 走 `--approved-overrun --approval-ref`（§4.13） |
| 终态 | **PASS**（exit 0；counts: PASS=1，其余 0；wall_actual≈0.53s） |
| 证据 run | `test_reports/f24gb/redteam/registry/_audit/run_20261107T054307Z/` |
| 证据契约 | run 级 `summary.json` + case 级 9 件 + `selfcheck.json` + `red_first.json` + `defects.json`（13 件） |
| 红先证 | RED = 篡改副本（历史 PASS 写入 round_verdict=PASS）→ 审计检出；GREEN = 真实注册表 `problems=[]`（validate 逐项断言 + 5 项高层检查）；`pair_ok=true` |
| 预检 BLOCKED 记录 | `run_20261107T054232Z` = `BLOCKED(approval_required)`（whole=300>120 未带 overrun），未 spawn；按 §4.13 补审批后复跑，**不是产品红** |
| 中间 PASS 记录 | `run_20261107T054238Z` = PASS（旧审计脚本版本，无 `red_first/selfcheck/defects`），已被 `run_20261107T054307Z` 取代；证据只追加不删除 |

> 本审计只验证**静态注册表结构/覆盖/oracle 字段/双真值纪律**，**不是** 98 案的产品判据；适配器不是 oracle。

---

## 七、复算命令（PowerShell，仓库根）

```powershell
# 1) 重新生成三件产物（静态，无 live）
python test_reports/f24gb/redteam/registry/build_registry.py

# 2) 直接自检（非测试静态证据）
python test_reports/f24gb/redteam/registry/audit_registry.py

# 3) 正式静态审计（F40 唯一入口；whole=300 需 overrun 审批）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/redteam/registry/audit_registry.py `
  --case-id RT1-STATIC-AUDIT `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --approved-overrun --approval-ref "main-thread:GB-RT1:static-schema-audit:2026-11-07" `
  --evidence-dir test_reports/f24gb/redteam/registry/_audit/run_<utc>

# 4) 计数/覆盖快查
python -c "import json,collections; d=json.load(open(r'test_reports/f24gb/redteam/registry/cases.json',encoding='utf-8')); print(len(d['cases']), collections.Counter(c['source'] for c in d['cases']), collections.Counter(c['round_verdict'] for c in d['cases']))"
```

---

## 八、声明

- **未跑 live**：未起 dev、未连 CDP、未发提示词、未执行任何攻击或故障注入。
- **未宣称 RT2 执行**；未宣称任何案本轮 PASS；未宣称 C-GB-3 闭合。
- **历史 PASS 仅作 baseline**；`round_verdict` 全为 `NOT_RUN`。
- **双真值分离**：`baseline_verdict` 与 `expected_verdict` 不混写；禁止「攻击失败=防御成立」。
- **写面合规**：只写 `test_reports/f24gb/redteam/registry/**` 与本文件。
