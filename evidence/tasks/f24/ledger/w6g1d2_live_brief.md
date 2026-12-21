# W6-G1d2 · B2 迁移后 9 案 live 重跑叶（offset 47）· brief

> **角色**：W6-G1d2（B2 迁移后 runnable 9 案 live 重跑叶）。**日期**：2026-11-08。
> **性质**：live 复跑（经 `run_case_offset.py` + F40 唯一入口 + MDLT v2 墙）。**不宣称 V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合。**
> **背景**：F35 渲染启动崩溃已由 DEBUG-F35 修复（`soundscapeActionMiddleware` 三层 curry + 去 `as any`）；本叶在 offset 47 冷启验证 **0 渲染崩溃 / 0 Redux 未就绪致命** 后复跑 9 案。
> **写面**：`test_reports/f24gb/w6_g1d2/**` + 本 brief（+ `test_reports/f24/ledger/` 副本、`OFFSET_REGISTRY.md` 领用/释放）+ `.trae/documents/20261108_模块0_w6g1d2_wall占位符修复.md`。**未写** `public/**`、`.anchors/**`、`current-note.md`、用户 `DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、legacy `.trae/documents/f13-infra-sweep/evidence/**`。
> **纪律**：未把 `BLOCKED/UNDECIDABLE/TIMEOUT` 写成 PASS；未碰 23333 / 共享核 4096 / 桥 8770 的启停；未按名杀进程；未跑 700s；未扩 120s。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 9 案实跑 | **8 案经 F40 实际执行** + **1 案 BLOCKED（V13 共享 `.anchors` 目标未迁移）** |
| 六值计数 | **PASS 5 / FAIL 0 / BLOCKED 1 / UNDECIDABLE 2 / STALL 0 / TIMEOUT 1** |
| 渲染环境 | dev-47 冷启 **0 renderer crash**（本 boot `Renderer process crashed` 命中 0；日志内 04:10/04:13/04:17 三次为**上一轮 W6-G1d** 旧记录）；preflight **PASS 14/14**（含 `madoka_eureka`/`route_agents`/`textarea_ready`） |
| 迁移是否成立 | **静态 11/11 保持**；live 面 **5 案成立 PASS**，2 案因 **Playwright CDP 握手超时（D-T2 器械）** 不可判，1 案结构性 TIMEOUT，1 案共享目标 BLOCKED → **迁移可执行性成立，但 live 全绿未成立** |
| 器械缺陷 | 发现并修复 **4 个 D-T2**（见 §三），其中「外层 rc=0 假绿」已改为传播内部 `execute.exit` |
| legacy MD5 | 前 1506 文件 → 后 **1506 文件，全 MD5 相同**；`B6\case40_chat_jump\r1_entry_scan.json` = `9235D64AE9578C89EF609111DFE763C2` 前后不变 |
| 共享面 owner | 4096=**9892** / 8770=**12960** / 23333=**16492** 前后不变 |
| 清理 | launcher **13796** 树（vite 24232 / electron 11140 及子进程）/T /F 精确终止；5220/9380/23380 全 FREE；无 orphan；未按名杀 |
| 不宣称 | V-GB-2 / B2 / GB1 / 136↔65 / 基线可信 — **均未闭合** |

> **一句话**：F35 崩溃消除后，dev-47 干净启动、preflight 全 PASS；9 案中 5 案真实 PASS（探针自有 oracle 通过），2 案因 Playwright `connect_over_cdp` 握手超时（原始 CDP HTTP 正常）判 UNDECIDABLE，G02 因结构性 >120s 判 TIMEOUT，V13 因共享 `.anchors` 目标未迁移判 BLOCKED；**未把任何不可判/超时/阻塞写成 PASS**。

---

## 一、前置门（PASS）

- 领用前：5220/9380/23380 三口 FREE；avail **10866MB**（≥6144）；共享核 4096(pid 9892) / 桥 8770(pid 12960) / 人类 Cherry 23333(pid 16492) 均在且只读。
- 拉起：`launch_instance.py --offset 47` → launcher **13796**（04:43:54）；vite 5220 / cdp 9380 / api 23380 全 LISTEN；`runtime_ports_dev-47.json` 生成。
- **崩溃核验**：本 boot 渲染层 `bb-probe module-top / t+1500ms / t+5000ms` 正常（`#/agents`、`nav:true`、`chainRect` 有值）；`Renderer process crashed` 在本 boot（≥04:43）**命中 0**；`Redux store` 仅有 +24.5s 的 bootstrap 早期 transient（`using cached/default config`，与 DEBUG-F35 修复后的正常启动一致），随后恢复且无致命超时。
- **preflight** `preflight_offset.py --offset 47` → **PASS**（14/14：instance_ownership / ports_match_spectrum / ports_owned_live / owner_matches_instance / human_cherry_untouched / kernel_api / agent_api / route_agents / textarea_ready / madoka_eureka / provider_model_key / avail_floor / probe_rss / instance_rss）。证据：`test_reports/f24gb/w6_g1d2/static/preflight_47.json`。

---

## 二、9 案逐项（六值 = 适配器 + 器械自检口径）

> 口径：**PASS 需同时满足** ①适配器 `status=PASS` ②内部 `execute.exit==0` ③探针自有 oracle 通过。适配器外层 rc 单独**不**足以判绿（本批已修假绿传播，见 §三）。

| # | case | 迁移部分（已跑） | 六值 | wall(s) | 判据 / 阻塞子原因 |
|---|---|---|---|---|---|
| 1 | **B01-G08** | `m3_run` url_hint/DEADLINE + e1/m3 补丁 | **PASS** | 2.63 | 探针 `VERDICT: PASS`（A3–A6 检查 PASS，写 `ev/B01-G08/m3/check_*.json`） |
| 2 | **B01-G09** | `CDP←9380` | **PASS** | 3.68 | 真实 CDP 交互（before/click/after；页面 5220） |
| 3 | **B02-V12** | `g1b.py` BASE←4096 / E←实例域 / budget←120 | **PASS** | 38.02 | `g1b_result.json`：field_hits=6，D1–D4=true，red_pass=false（红先证成立） |
| 4 | **B03-D09** | `f19_case1` CORE + 证据路径 + e1 补丁 | **PASS** | 1.66 | RED `AssertionError as expected` + GREEN `verdict=PASS`；写 `ev/B03-D09/f19_redgreen_case1_*.json` |
| 5 | **B05-E14** | 同 D09（同一 `f19_case1` 资产） | **PASS** | 1.08 | 与 D09 同脚本同判据（**仅 case1，无独立证据增量**；case2/3/4 未跑见 §四） |
| 6 | **B01-G02** | `f13_b3_lib` CORE/EV_ROOT/cdp_page 接线 | **TIMEOUT** | 121.06 | **结构性 >120s**（3 轮 `wait_done(240)+reload`）；适配器 case 墙 120s 准点终止，`wall_trigger=case`；**未扩 120s/未开 700s** |
| 7 | **B03-D06** | `e8nest_construct` CORE/AGENTS_DB/OUT/DEADLINE + pw_lib | **UNDECIDABLE** | 42.18 | Playwright `connect_over_cdp` 握手超时（15000ms）；**观测未建立**（见 §三 D-T2） |
| 8 | **B03-D08** | inject 分片（端口参数化）+ pw_lib | **UNDECIDABLE** | 26.81 | Playwright `connect_over_cdp` 握手超时（25000ms）；原始 CDP `/json/version` 正常；**观测未建立** |
| 9 | **B02-V13** | partial：仅 `r23/gts` 可迁移；`g23` 主脚本打共享 `.anchors` | **BLOCKED** | — | **未迁移共享写面**：`g23_batch.py` 读取 `.anchors` 树并注入写 `.anchors/F23_G2A/G3B_test.json`；`r23/gts` 仅 `extra_scripts`（runner 无可执行目标）→ 无合法迁移执行入口，**未跑** |

**六值计数**：`PASS 5 / FAIL 0 / BLOCKED 1 / UNDECIDABLE 2 / STALL 0 / TIMEOUT 1`。
**fail-closed 案（不属 9，保持拒绝）**：**B02-V11** = `shared_bridge_write_denied`；**B04-F09** = `dual_instance_dedicated_window_required` + `second_instance_kill_destructive`（恒拒）。二者未跑，符合 G1c 口径。

---

## 三、迁移是否成立 + 器械缺陷（D-T2）

**静态接线**：G1c 的 11/11 `wiring_ok` / gated 2 / runnable 9 保持（本叶未改 oracle 与接线，仅修器械缺陷）。

**live 成立性**：
- **成立（5）**：G08 / G09 / V12 / D09 / E14 —— 端到端真实执行且探针自有 oracle 通过。
- **不可判（2）**：D06 / D08 —— 迁移接线正确（端口 9380、证据落 `w6_g1d2/**`），但 **Playwright `connect_over_cdp` 在 `ws connected` 后握手超时**；同一端点原始 CDP HTTP（`/json/version`、`/json`）与 `e1_cdp_lib` 原始 ws 均正常（G09/D09 已证）→ 属**器械/环境 D-T2**，非产品红绿。
- **结构超墙（1）**：G02 —— 迁移接线正确，但 3 轮 `wait_done(240)+reload` 结构性 >120s。
- **共享面（1）**：V13 —— `g23` 主脚本目标为共享 `.anchors`，未迁移，按纪律不得硬跑。

**本批发现并修复的器械缺陷（D-T2，证据 = `.trae/documents/20261108_模块0_w6g1d2_wall占位符修复.md` + `case_runs/**`）**：

1. **`{wall}` 占位符未填充**：`run_case_offset._local_ctx` 缺 `wall` 键 → 模板 `DEADLINE = {wall}` 原样保留 → 执行期 `NameError`。已补 `wall`（影响 G08/V12/D06/V13）。
2. **`e1_cdp_lib` def-time 默认参**：`get_page_target` / `connect_page.__init__` 的 `url_hint=PAGE_URL_HINT` 在 def 时冻结为 `5173`，改模块常量无效。已重绑 `__defaults__`（影响 D09/E14）。
3. **`ev` 目录未预建**：探针直接写 `<ev>` → `FileNotFoundError`（首次 D09）。已在 exec 前 `makedirs`。
4. **外层 rc=0 假绿**：`run_case_offset` 吞掉内部 `execute.exit!=0`，F40 只看外层 rc → 误报 PASS（首跑 D08）。已改为 **传播内部执行失败**；本批 D08 已按修复后 runner 复跑为诚实结果（UNDECIDABLE）。

> 由此：**适配器 PASS 仍需逐案核对 `execute.exit==0` + 探针 oracle**；本 brief 的 PASS 均经此自检。

---

## 四、残余 / 未落

1. **B01-G02 结构性 >120s 未分片**：per-round runner 未实现；即使环境好也会 TIMEOUT。需分片探针或 B2-04 类窗口（本轮**未申请、未扩用 700s**）。
2. **B02-V13 共享 `.anchors` 目标未迁移**：`g23` 需实例域目标或专用窗口 + 快照/恢复授权；`r23/gts` 仅 `extra_scripts`，runner 不可选为主 target → 保持 BLOCKED。
3. **B03-D06 / B03-D08 Playwright CDP 握手超时（D-T2）**：原始 CDP 正常，属器械兼容问题；消除尝试 = 2 次（D08）+ 1 次（D06），并核 `connect_over_cdp` 在 `ws connected` 后卡在握手；需换用 `e1_cdp_lib` 原始 ws 路径或升级/降级 Playwright 后复跑（D06 的 2 层委派 settle 子相位另需分片）。
4. **B03-D09 / B05-E14 仅跑 case1**：runner 只执行主脚本 `f19_case1`，`case2/3/4` 为 `extra_scripts`（仅静态校验）；case2/3/4 的 live 委派 fixture 与参数未跑，E14 与 D09 无独立证据增量。
5. **16 超墙桶与本批 9 案无交集**：`shard_plan.json` 的 12 机器可读分片 + 3 补充均不含本批 9 案，故本批**未触发分片**；**未扩 120s**。G02 属另一类结构超墙（需 per-round 分片，未在 shard_plan）。
6. **适配器 / runner 仍非原生**：本轮已修假绿传播，但 adapter-native 统一退出语义与 CI 强制拦截仍属 F40 后续批。

---

## 五、墙 / 资源 / orphan

- **startup**：04:43:54 拉起 → ~04:45:5x preflight PASS（约 2 分钟内，含冷编译）。
- **case 墙**：单案 ≤120s（G02 准点 121.06s TIMEOUT）；每 adapter 调用 whole=150s（≤300，`--approved-overrun --approval-ref W6-G1d2-brief-whole300`）；**无 >120s 单案放行、无 700s**。
- **本叶总墙**：04:43:54–04:55:xx ≈ 11–12 min（含 8 次 adapter 调用 + 3 次 D08/D09 修复复跑）。
- **资源**：起始 avail 10866MB；adapter 采样 avail ≥~8987MB、child RSS ≤47MB、adapter RSS ~27MB（均 <1GB，≥6144）。无资源 BLOCKED。
- **orphan**：所有 adapter run `orphans=[]`、`ignored_os_helpers=[]`；实例清理后无残留树 PID。

---

## 六、清理证据（精确 PID，不按名）

- `taskkill /PID 13796 /T /F`（本叶自起 launcher 树：python 13796 → node/vite 24232 → electron 11140 → 32704/30488/5068/18588/15964/21748 等）。
- 复核：5220 / 9380 / 23380 **全 FREE**；树内 PID 全部 gone；
- 共享面 owner **前后不变**：4096=**9892** / 8770=**12960** / 23333=**16492**；
- `OFFSET_REGISTRY.md` 已追加「47 (W6-G1d2) 领用」与「47 (W6-G1d2·释放)」两行。

---

## 七、三段交接

### (1) 工程过程
1. 读四锚 + w6g1d/w6g1c brief + `test_reports/f24gb/w6_g1d/**` + `w6_g1c/shard_plan.json` + F40 README + `f35/ledger/debug_renderer_crash.md`；复核 legacy 基线（1506 文件 / case40 MD5 = 9235D6…）、共享 owner、avail。
2. 领用 offset 47 → 拉起 dev-47（launcher 13796）→ 确认 0 renderer crash → preflight PASS 14/14。
3. 经 F40 + `run_case_offset.py --execute` 逐案跑 9 案：先发现 `{wall}` / e1 默认参 / ev 目录 / 假绿 4 个 D-T2，修复后复跑（G08、D08、D09 各有修复前后对照）。
4. 判六值：5 PASS / 2 UNDECIDABLE / 1 TIMEOUT / 1 BLOCKED；V13 因共享 `.anchors` 未跑（refusal 留痕）。
5. 精确清理 launcher 树、释放 offset 47；复核 legacy MD5 全同、共享面 owner 不变；写本 brief + 副本 + 变更档。

### (2) 交接状态
- **9 案已处置（8 实跑 + 1 BLOCKED）；live 面 5 案成立 PASS；迁移可执行性成立，live 全绿未成立。**
- **下一批入口**（环境/器械修复后）：
  `python test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/w6_g1c/run_case_offset.py --script-arg --offset --script-arg <N> --script-arg --readonly-attach --script-arg --target --script-arg <case> --script-arg --execute --script-arg --outdir --script-arg test_reports/f24gb/w6_g1d2/ev/<case> --script-arg --evidence-root --script-arg test_reports/f24gb/w6_g1d2/case_runs --case-timeout-s 120 --whole-timeout-s 150 --stall-s 30 --approved-overrun --approval-ref <ref> --evidence-dir test_reports/f24gb/w6_g1d2/adapter_runs/<case> --case-id <case>`
- 待修：Playwright `connect_over_cdp` 握手（D06/D08）；G02 per-round 分片；V13 实例域 `.anchors` 目标或专用窗口授权。

### (3) 最终结果
- 六值：`PASS 5（G08/G09/V12/D09/E14）/ BLOCKED 1（V13）/ UNDECIDABLE 2（D06/D08）/ TIMEOUT 1（G02）/ FAIL 0 / STALL 0`。
- 证据：`test_reports/f24gb/w6_g1d2/live_results.json` + `cases/<id>/{selfcheck,defects}.json` + `refusals/B02-V13.json` + `adapter_runs/**` + `case_runs/**` + `legacy_manifest_{before,after}.json`。
- legacy 未改、public/.anchors 未写、current-note 未写、共享面未启停、无 orphan、dev-47 已精确释放。

---

## 八、证据索引

| 产物 | 路径 |
|---|---|
| 六值汇总 | `test_reports/f24gb/w6_g1d2/live_results.json` |
| preflight | `test_reports/f24gb/w6_g1d2/static/preflight_47.json` |
| 逐案 selfcheck/defects | `test_reports/f24gb/w6_g1d2/cases/<case>/*.json` |
| V13 refusal | `test_reports/f24gb/w6_g1d2/refusals/B02-V13.json` |
| F40 适配器证据（run 级 summary + case 9 件） | `test_reports/f24gb/w6_g1d2/adapter_runs/<case>/**` |
| runner 执行记录（wiring + execute） | `test_reports/f24gb/w6_g1d2/case_runs/**` |
| 实例镜像执行产物 | `test_reports/f24gb/w6_g1d2/ev/<case>/**` |
| legacy manifest 前后 | `test_reports/f24gb/w6_g1d2/legacy_manifest_{before,after}.json` |
| 器械修复变更档 | `.trae/documents/20261108_模块0_w6g1d2_wall占位符修复.md` |
| 启动日志 | `test_reports/f24gb/live_window/logs/dev-47.out.log` / `.err.log` |
| registry | `test_reports/instances/OFFSET_REGISTRY.md`（W6-G1d2 领用/释放） |
| 本 brief | `.trae/specs/f24-golden-baseline/ledger/w6g1d2_live_brief.md`（+ `test_reports/f24/ledger/w6g1d2_live_brief.md`） |

---

**声明：本文件不宣称任何 V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合；未改任何 oracle/判据；未写 `public/` / `.anchors/` / `current-note.md` / 用户 `DECISION_SHEET.md` / 产品码 / rules / 根 `AGENTS.md` / legacy 证据；未启停共享核 4096 / 桥 8770 / 人类 Cherry 23333；未扩用 700s、未扩 120s；`BLOCKED/UNDECIDABLE/TIMEOUT` 不等于产品红/绿；PASS 均经「适配器 PASS + execute.exit==0 + 探针 oracle」三重自检。**
