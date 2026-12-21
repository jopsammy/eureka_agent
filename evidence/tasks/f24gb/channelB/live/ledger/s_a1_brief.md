# S-A1 · GB-B2 静态解锁叶 · brief（三段交接 + 可复算命令 + 残余）

> **状态**：**静态解锁完成；B2 / GB1 未闭合**｜2026-11-07｜S-A1（GB-B2 静态解锁叶）。
> **写面**：`test_reports/f24gb/channelB/**` + 本文件。**未写** `current-note.md` / `public/**` / 产品码 / `.trae/rules/**` / `.opencode/**` / 根 `AGENTS.md`；未改 f24 旧证据/冻结值。
> **纪律**：未跑 live / 未注入 / 未启动 dev；静态校验经 F40 适配器；单案 ≤120s、整轮 ≤120s、step/stall 30s、RSS<1GB、avail≥6144。
> **结论级别**：只把结构性阻断转为 adapter-ready / shard-ready / design-only；**未产生任何新 PASS**；不宣称 B2/GB1/136 闭合。

---

## 一、四锚已读 + 前置门

- **四锚已读（原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-07）。
- 同读：`ledger/b2_brief.md`、`s5-finalization/topology.md §16`（S-A1 车道/L-1/offset 47）、`test_reports/_harness/README.md`、`test_reports/f24gb/channelB/live/chains/**`、`run_f13_offset.py`、`run_b2_todo.py`。
- **静态前置门**：avail ≈ **10674.8MB**（≥6144）；本进程 RSS ≈ **27.4MB**（<1GB）；未启动 dev / CDP / 核 / 桥。
- **F40 静态审计**：`audit_s_a1_static.py` 经适配器 **PASS**（case/whole 均 120s，实际 **0.572–0.582s**；无 orphan）；证据 `adapter_runs/s_a1_static_20261107d/**`（run 级 summary + case 9 件 + selfcheck/red_first/defects）。
- 首次 300s whole 未带审批 → `BLOCKED(approval_required)`（诚实 preflight 拒绝，0.017s，未 spawn）；改 120s 后 PASS。

---

## 二、任务 1 · 7 条 `probe_per_script_override`

新增 `run_case_override.py`：按 **per-script spec** 读取原探针源码，只替换 offset/DB/EV/OUT 锚，**不改原文件**；执行前校验「所有声明锚命中 + 无 baseline 锚残留」，缺失/残留即 `BLOCKED`（fail-closed）。

| 路径 | 结论 | 关键处理 | 残余 |
|---|---|---|---|
| **B01-G05** | **adapter-ready** | `case7` DB→dev-47 agents.db；base patch `b3.CORE/cdp_page/EV_ROOT` | L-1 需 `--case-dir case7_tri_diff` 定位 verdict |
| **B01-G06** | **adapter-ready** | `case9` DB→dev-47；base patch 同上 | L-1 需 `--case-dir case9_golden` |
| **B01-G07** | **adapter-ready（wall risk）** | `e29a/e29b` CDP/EVID→offset；`f13_t9n_e29b_cdp` 模块 CDP/page_ws patch | **e29b `AGENT_WINDOW_S=200` >120s**：需缩短窗口或该轮显式审批；未审批不得硬跑 |
| **B02-V10** | **adapter-ready** | `e27` CDP/AGENTS_DB/CFG/url→offset | 无独立 artifact；verdict 以 stdout/rc 复核 |
| **B04-F07** | **partial（复合）** | case38-45,48,49 已逐脚本 override-ready；**case46 kill/restart dev 5173 = 专用隔离窗口** | 复合路径整体仍 `BLOCKED(composite_partial_override_ready)`；不可单案串跑 |
| **B05-E03** | **不可解（as-is）** | case60 改共享 `d:/eureka_agent/sandbox` 且断言 watched-root 锁语义；case61 硬编码 `SID=ses_f3347e…` + `WAIT_ANCHOR_S=360` | `BLOCKED(override_unresolvable_fixed_session_shared_side_effects)`；需 probe 语义改造 + 专用窗口 |
| **B05-E05** | **不可解（as-is）/ 长窗** | case64 断言 `dev_5173/cdp_9333` + `wait_done 900s`；case65-67 120-300s；**casegroupC_diffattr 短读可 override-ready** | `BLOCKED(exceeds_mdlt_case_wall_and_baseline_port_assert)`；EV 重定向可由 `b7.EV_ROOT` 覆盖，但 wall/端口需 probe 编辑 + shard |

**小计**：4 ready / 1 partial / 1 unresolvable / 1 wall-reclassified。

---

## 三、任务 2 · 9 条 `probe_local_output_path`

统一由 `run_case_override.py` 把 OUT/EV/EV_DIR/OUT_DIR 重定向到本 offset 证据子目录
`test_reports/f24gb/channelB/live/f13_evidence/B_<offset>/cases/<case>/`（`b3/b4/b5/b6/b7.EV_ROOT` 同步重定向）。

| 路径 | 结论 | 处理 |
|---|---|---|
| **B02-V09** | **adapter-ready** | `t9k` OUT→case ev；CDP/AGENTS_DB→offset |
| **B02-V14** | **adapter-ready** | `d8_allow` EV_DIR→case ev |
| **B03-D03** | **adapter-ready** | case27 EV→case ev；case28/29 经 `b5.EV_ROOT`；case29 嵌套可能偏长 |
| **B03-D07** | **adapter-ready** | e18/e19 OUT + CDP/DB→offset |
| **B03-D10** | **adapter-ready** | e28 OUT + CDP/CFG/AGENTS_DB→offset |
| **B04-F14** | **adapter-ready** | b8 EV→case ev；`CHERRY_DB` 经 `b5` patch |
| **B04-F16** | **partial** | `d4b_live` override-ready；**`d4b_regress` 是 14 文件 vitest 重回归（per-file timeout 900s）→ 通道 A/重载车道，不是 ≤120s MDLT** |
| **B05-E06** | **adapter-ready** | recon/r3 OUT + readout 输入路径联动重定向 |
| **B05-E08** | **adapter-ready** | e31 EV_DIR/OUT + CDP/url→offset |

**小计**：8 ready / 1 partial（F16 拆分）。

---

## 四、任务 3 · G2 面板 R3

静态复核见 `ledger/g2_r3_static_review.md`。要点：

- 面板挂载：`AgentChat.tsx:61,983`；空态 `PinnedTodoPanel.tsx:52`；默认 `isCollapsed=true`（`:35`）。
- 头部：折叠且 `activeTodo` 存在时显示 `activeTodo.content/activeForm`；**只有展开或无 activeTodo 才显示 i18n title「个任务」**（`:64-73`）。
- TodoWrite 在消息流 **恒 `return null`**（`MessageAgentTools/index.tsx:245-248`）→ 3 个 key 只能来自 PinnedTodoPanel。
- 探针 `run_b2_todo.py:42` 只用 `/个任务/` 作 panel_title → 实测 `key_hits=3`、`panel_title=false`，是**预期**。
- **结论**：R3 = 器械/判据失配（D-T2/D-T1），**不是产品红/绿**；当前 `UNDECIDABLE` 保持。
- **消除方案**：ring6 改为 `panel_title OR (key_hits>=1 AND todowrite_excluded_from_message_stream)`；L-1 执行前补红先证（RED ghost key→0；GREEN real key→≥1）。备选 = f27 加 `data-testid="pinned-todo-panel"`（本轮不改产品）。

---

## 五、任务 4 · 12 条 `exceeds_mdlt_case_wall`

`chains/long_shards.json` 已补 **逐案 shard_plan**：每案 ≤120s 分片、原 oracle 不删不改、最终 reconcile shard 复算；逐案标 owner / depends_on / oracle_source。

- 覆盖：`B03-D11`、`B04-F01..F06`、`B04-F08`、`B04-F12`、`B04-F13`、`B05-E07`、`B05-E10`（12/12）。
- 每案 3–4 个 shard（preflight / inject / observe / reconcile），单 shard ≤120s，chain ≤300s。
- **未执行**；`shard_plan_ready=12`、`executed=0`；未申请 >120s 授权、未硬跑。

---

## 六、任务 5 · 3 条缺失探针

`edge/README_design.md` + 设计桩：

| 路径 | 处置 | 可执行 |
|---|---|---|
| **B05-E12**（P-N3 大文件） | 设计/桩 `edge/file_big_probe.py`；trigger/oracle/selfcheck/red-first/time_wall/cleanup 全列 | **否**（默认 exit 2 NOT_IMPLEMENTED；`--design-dump` 仅静态输出） |
| **B05-E13**（P-N4 账本高频） | 设计/桩 `edge/ledger_burst_probe.py` | **否** |
| **B05-E15**（处置规程） | 人工判据 `edge/E15_disposition.md`；不可机判 → `UNDECIDABLE` | 无脚本 |

`chains/missing_probes.json` 已重写为 UTF-8 并补 `design_ref`/`stub_ref`/`executable=false`；**未伪造 PASS**。

---

## 七、chains 更新（只改本轮静态解锁状态）

| 文件 | 变化 |
|---|---|
| `chains/path_status.json` | 12 条结构性阻断 → `adapter_override_ready_resource_gated`（six_value `—`，this_round `not_executed`）；4 条保留 BLOCKED 并换精确 reason（B04-F07 composite / B04-F16 heavy split / B05-E03 fixed-SID / B05-E05 wall+port）；3 条 missing 补 design_ref |
| `chains/point_chains.json` | 按 path 重算点级六值：BLOCKED **54→39**、`—` **80→95**、UNDECIDABLE **2** 不变；加 `s_a1_static_unlock` 标记 |
| `chains/counts.json` | 路径：BLOCKED **34→22**、`—` **30→42**、UNDECIDABLE **1**；点：BLOCKED **39**、`—` **95**、UNDECIDABLE **2**；新增 `static_unlock_round_s_a1` |
| `chains/long_shards.json` | 12/12 shard_plan |
| `chains/missing_probes.json` | 3 条 design refs（UTF-8） |

> 口径：本轮**新增 PASS = 0**；12 条只是**结构解锁为 adapter-ready**，仍需 L-1 live 真实执行才能判六值。

---

## 八、可复算命令

```powershell
# 1) per-script override 静态计划（无 dev）
python -X utf8 test_reports/f24gb/channelB/live/run_case_override.py --dry-run-all --offset 47

# 2) 静态审计（必须经 F40 适配器；证据落本支线）
python -X utf8 test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/channelB/live/audit_s_a1_static.py `
  --script-arg --out-dir --script-arg test_reports/f24gb/channelB/live/adapter_runs/s_a1_static_20261107d/s-a1-static-audit `
  --case-id s-a1-static-audit `
  --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/s_a1_static_20261107d `
  --case-timeout-s 120 --whole-timeout-s 120

# 3) 重算五段链/计数（幂等）
python -X utf8 test_reports/f24gb/channelB/live/build_s_a1_static_chains.py
```

**L-1 单案执行模板（待资源窗口；未执行）**：

```powershell
python -X utf8 test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/channelB/live/run_case_override.py `
  --script-arg --target --script-arg test_reports/f13_b3_case7_tri_diff_v3.py `
  --script-arg --case-dir --script-arg case7_tri_diff `
  --script-arg --offset --script-arg 47 `
  --script-arg --execute `
  --case-id B01-G05 `
  --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/b2_B01_G05_<utc> `
  --case-timeout-s 120 --whole-timeout-s 120
```

`--case-dir` 建议：case7→`case7_tri_diff`；case9→`case9_golden`；d4b_live→`d4b_fix`；其余可省略（wrapper 扫描 case-ev + B3..B7，取最新含 verdict 的 JSON，并在 `override_result.json` 记 `verdict`/`artifact`）。

---

## 九、三段交接

### (1) 工程过程

1. 读四锚原文 + §16 + b2_brief + F40 README + chains + `run_f13_offset.py` / `run_b2_todo.py`。
2. 扫描 7 条 per-script override + 9 条 local-output 的源码头/尾/常量，逐条判定可参数化性。
3. 写 `run_case_override.py`（per-script spec + fail-closed 锚校验 + base lib patch + verdict 提取）。
4. 写 `audit_s_a1_static.py`（静态审计 + R3 链 + long shard + missing probes + red-first 两跑）。
5. 经 F40 适配器跑静态审计（首次 300s 未审批→BLOCKED；120s→PASS 0.57s）。
6. 补 `long_shards.json` 12 案 shard_plan；建 `edge/` 3 条设计/桩；重写 `missing_probes.json`。
7. 写 `build_s_a1_static_chains.py` 重算 path/point/counts（路径 BLOCKED 34→22；点 54→39）。
8. 写 `ledger/g2_r3_static_review.md` 与本 brief。

### (2) 交接状态

- **S-A1 静态解锁 = 已完成（叶级）**；**GB-B2 仍未闭合**。
- 路径：PASS 0 / UNDECIDABLE 1 / **BLOCKED 22** / `—` 42。
- 点：PASS 0 / UNDECIDABLE 2 / **BLOCKED 39** / `—` 95。
- 结构性解锁 12（4 per-script + 8 local-output）；partial 2（B04-F07 / B04-F16）；unresolvable/wall 2（B05-E03 / B05-E05）；long shard-ready 12；missing design-only 3。
- 无 live 执行；无新 PASS；未写 current-note。

### (3) 最终结果

- 新增静态产物：`run_case_override.py`、`audit_s_a1_static.py`、`build_s_a1_static_chains.py`、`edge/**`、`ledger/g2_r3_static_review.md`、本 brief。
- F40 证据：`adapter_runs/s_a1_static_20261107d/**`（PASS / 0.572s / 无 orphan / red_first pair_ok=true）。
- 残余：见 §十。

---

## 十、残余与下一步（不虚报）

### 仍 BLOCKED（22 路径）

`B02-V01`（资源）、`B03-D11`、`B04-F01..F08`（长窗/复合/共享面）、`B04-F10/F11`（共享面）、`B04-F12/F13`（长窗）、`B04-F16`（heavy regression）、`B05-E03`（fixed SID/共享 sandbox）、`B05-E05`（长窗+baseline 端口断言）、`B05-E07/E10`（长窗）、`B05-E12/E13/E15`（探针未产出）。

### 下一步（按收益）

1. **L-1 资源窗口 ≥7000MB**：逐案跑 12 条 adapter-ready（B-01/G05,G06,G07 + B-02/V09,V10,V14 + B-03/D03,D07,D10 + B-04/F14 + B-05/E06,E08）；每案独立证据目录。
2. **B01-G07 先行**：决定 `e29b` 200s 窗口是「缩短窗口」还是「该轮 >120s 显式审批」；未决前不跑。
3. **B04-F07**：拆 case38-45/48/49 逐案跑；**case46 单独专用窗口**（kill/restart dev）并取得重启授权。
4. **B04-F16**：`d4b_live` 可跑；`d4b_regress` 转通道 A/重载车道（1536 例外需人类审批，仍不得改写 BLOCKED）。
5. **G2 R3**：按 `g2_r3_static_review.md` 方案 A 打探针补丁 + 红先证，再重跑 `b2-todo-g2`。
6. **长窗 12**：按 `long_shards.json` 实现 shard 入口（不改 oracle），逐片 ≤120s；未实现前不跑。
7. **缺失 3**：实现 `edge/file_big_probe.py` / `ledger_burst_probe.py` + 红先证；E15 走人工判据。

### 实际 wall

- 静态审计（F40）：**0.572s**（case 120s / whole 120s / step 30s / stall 30s；RSS 27.4MB；avail 10672.7→10681.4MB；orphans 0）。
- 首次审批拒绝：0.017s（未 spawn）。
- 全文未跑 live、未启动 dev、未触碰共享核 4096 / 桥 8770 / 人类 Cherry。

> **不宣称**：B2 闭合 / GB1 闭合 / 136 点闭合 / 12 条为 PASS。仅静态解锁与设计。
