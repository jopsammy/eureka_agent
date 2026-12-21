# W6-G1e · B2 残余器械修复叶（静态，无 live）· brief

> **角色**：W6-G1e（B2 残余器械修复叶）。**日期**：2026-11-08。
> **性质**：**静态器械修复 + py_compile/参数解析/干跑/源码切片编译**。**不跑 live、不起 dev、不注入、不碰 23333 / 共享核 4096 / 桥 8770。**
> **写面**：`test_reports/f24gb/w6_g1e/**` + `test_reports/f24gb/w6_g1c/{run_case_offset.py,case_specs.py}`（器械层）+ `test_reports/f24gb/channelB/live/run_shard_offset.py`（器械层）+ 本 brief（+ `test_reports/f24/ledger/` 副本）。**未写** `public/**`、`.anchors/**`、`current-note.md`、用户 `DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、legacy `.trae/documents/f13-infra-sweep/evidence/**`。
> **四锚**：委派 brief 声明「四锚已读」；本叶按 brief 执行，未重述全文。
> **规划三问**：Q1=否｜Q2=是｜Q3=是（改共享测试器械 + 共享核只读语义；方案已由委派固定）｜定档=L2。
> **纪律**：**未把静态修复写成 case PASS**；未跑 live；未扩 120s；未申 700s（仅 B2-04 保留，本叶不用）；未按名杀进程。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 修复项 | **7 案器械修复 + 1 案（D10）无需修** |
| 静态自检 | **8/8 PASS**（py_compile / V13 锚点重定向 / V13 fail-closed 红测 / D06-D08 prewarm+观测自检 / G02 shard / D02 shard / E04 shard / E06 trim） |
| 11 案回归干跑 | **wiring 11/11 / gated 2 / runnable_now 9**（与 G1c 一致，无回归） |
| 可跑新增（下一轮 live） | **PASS 能力**：B02-V13 / B03-D06 / B03-D08 / B01-G02 / B05-E04；**观察可跑**：B03-D02 / B05-E06 |
| 23 BLOCKED | 分类落 `blocked_classification.{md,json}`：**16 超墙/结构受限 + 3 oracle + 3 前置 + 1 资源**；逐类给 patch 或明确不可修 |
| shard_plan / manifest | 已更新：`test_reports/f24gb/w6_g1e/{shard_plan,manifest}.json` |
| 未落 | B05-E05 探针源码 patch 未盲改；12 长窗逐案 shard handler 未实现；D06 2 层 settle / V13 3-ask 单跑墙风险；E04/E06 仅静态 |
| 不宣称 | 任何 case PASS / V-GB-2 / B2 / GB1 / 136↔65 / 基线可信 — **均未闭合** |

> **一句话**：本轮把「共享 `.anchors` 写面」「Playwright 握手端点错配」「G02 三轮结构墙」三个真缺陷修到可在下一轮 live 跑；把 3 个结构 TIMEOUT（D02/E04/E06）改成 act/settle 或 trim；23 BLOCKED 分类如实（不伪造可跑）。

---

## 一、逐项 改前 / 改后 / 可跑状态 / 未落

### 1. B02-V13 · 共享 `.anchors` → 实例域锚点（fail-closed）

- **改前**：`test_reports/f23/live/scripts/g23_batch.py` 以 repo `.anchors` 为**提示词目标 + 树快照 + 存在性判据**（`:88/92/93/100/108/109/131/137/138`）。`run_case_offset` 只重定向了 BASE/E，共享写面未迁移 → G1d2 判 BLOCKED。
- **改后**（`case_specs.py` + `run_case_offset.py`）：
  - 新增 `anchor_target: "instance"`；`_local_ctx` 计算 `anchor_root = <ev_root>/anchors`。
  - 9 条文本替换：`tree(ROOT/".anchors")`→`tree(Path(anchor_root))`（3 处）、`F23_G2A_test.json` / `F23_G3B_not_used.json` / `F23_G3B_test.json` 存在性检查、**两处提示词绝对路径**、1 处提示词 `.anchors/...` 相对路径。
  - **关键**：提示词目标与检查目标必须同一路径，否则「治理坏了写共享路径」会被临时路径检查误判成绿。已全部重定向。
  - runner 新增 fail-closed：`anchor_root` 落在 repo `.anchors` / `public` → `shared_anchor_target_refused`（gated，不执行）。
  - `_execute_case` 预建 `anchor_root` 目录（空树基线）。
- **保留红参照**：oracle 仍为「G2a/G3b 目标文件不存在 + 锚点树不变 + 拒写语义」——只换了目标根，判据语义未改。
- **可跑状态**：静态 9/9 锚点命中、0 residual、compile OK；fail-closed 红测触发 `shared_anchor_target_refused`。**下一轮可跑**（单跑）。
- **未落**：g23 是 3 个顺序 ask（budget 130 + 20s 施压），单跑可能 >120s；**per-phase shard（g2a/g2c/g3b）仅登记为设计，未实现**。

### 2. B03-D06 / B03-D08 · Playwright `connect_over_cdp` 握手超时

- **改前**：`pw_lib.pw_connect.__aenter__` 调 `prewarm()`（def-time 默认端点 **9333**）。offset 实例的空 page target 从未被唤醒 → Playwright 等「所有页初始化」恒超时；原始 CDP `/json/version` 与 `e1_cdp_lib` 原始 ws 均正常（G1d2 已证）。
- **改后**（`run_case_offset._apply_module_patches`）：
  - `pw_prewarm.ENDPOINT` + `pw_prewarm.prewarm.__defaults__[0]` 强制为 `http://127.0.0.1:<cdp>`。
  - 用 `_forced_prewarm` 包装 `pw_lib.prewarm`，`pw_connect()` 内部 `prewarm()` 必带 offset endpoint（根因修复）。
  - 新增 `_cdp_observe()`：**真实观测自检** = 原始 `GET /json/version`（browser ws） + `GET /json`（含 offset vite 的 `page` target）。观测结果写入执行证据 `patches.pw_lib.cdp_observe`。
  - `_execute_case` 新增门：观测未建立（version 不通或无 offset 页）→ `BLOCKED(cdp_observation_not_established)`，**不再尝试 connect_over_cdp**（不产生假 UNDECIDABLE）。
  - `_required_modules_ok` 增加 `pw_prewarm.ENDPOINT` 与 profile 一致校验（fail-closed）。
  - 附带：`e6c_restored_construct.port_owners()`（硬编码 5173/9333/23334）改为 offset 端口，D06 的 `S9_no_kernel_restart` 自检观测真实实例。
- **可跑状态**：静态验证 `pw_prewarm.ENDPOINT = pw_prewarm.prewarm default = pw_lib.ENDPOINT = http://127.0.0.1:9380`，wrapper=`_forced_prewarm`，观测键齐全（离线时 version_ok=false 符合预期，live 时会 true）。
- **未落**：**未 live 验证握手是否 100% 消除**（下轮首验）；D06 的 2 层委派 settle 子相位仍可能逼近 120s（未分片）。

### 3. B01-G02 · 3 轮 + reload 结构超 120s → shard

- **改前**：`f13_b3_case2_multiturn_v3.py` 顺序 3 轮（每轮 `wait_done(240)` + 45s 采样）+ reload + 双层扫盘；单跑 >120s（G1b/G1d2 TIMEOUT）。
- **改后**（`run_shard_offset.py::_phase_case2_shard`，注册 `B01-G02`）：
  - `r1/r2/r3`：把 `for i,p in enumerate(PROMPTS):` 切成 `PROMPTS[frm:to]`；`rndd/t0/sid/rounds` 经 state.json 传递（RNDD 在模块级先恢复，保证 MARK/PROMPTS 一致）；非 final 在轮循环后落 state 并 `SystemExit(0)`。
  - `final`：空轮切片，**逐字执行原探针的 post-loop 块**（核计数 3+3、reload `timeOrigin` 自校验、首屏/滚扫双层 truth 对账）——oracle 未改。
  - 原探针文件**零改动**（仅内存切片）。
- **可跑状态**：4 phase 源码切片均 compile；`loop_slice/pending_exit/state_merge/empty_loop/no_pending_exit` 全部断言通过。**下一轮按 4 个 adapter case 跑**，每片 ≤120s，链预期 ~100–135s（≤300s）。
- **未落**：非 live 验证链实际总墙。

### 4. 4 TIMEOUT（B03-D02 / B05-E04 / B05-E06 / B03-D10）

| case | 改前 | 改后 | 可跑状态 | 未落 |
|---|---|---|---|---|
| **B03-D02** | `wait_ask(240)` + `wait_done(360)` | `run_shard_offset` act（注入+基线+把空转 ask 收到 20s+reply+during 采样）/ settle（原 `wait_done` 收到 110s + DOM/dexie/往返观测） | 静态切片通过；**观察可跑** | verdict 是**非布尔观测字典**（L-1c），**无二元 oracle → 不判 PASS** |
| **B05-E04** | 固定 `SID=ses_f3347e…`（D-T5）+ 50s sleep + reload + 120s marker 等待 | act（**解析渲染层对齐的活会话**：active Cherry → agents.db `agent_session_id`，回退 b4b；发起长回合）/ settle（原 reload + fs 重放 + GES 重放 + C1..C4 oracle；跳过重复注入；rnd/t_msg0 从 state 恢复；marker 等待收 110s） | 静态切片通过；**PASS 能力（静态）** | 渲染层对齐/动态 SID **未 live 验证** |
| **B05-E06** | recon 仅观测；fiber 75s + 80×0.7s poll + 3×15s settle >120s | 单趟结构 trim：search 80→25、ev timeout 75→30、fiber 90→20×2、fiber 采样 4→2、settle 15→11；CDP/DEVLOG 走 offset | 静态切片通过；**观察可跑** | **无二元 oracle**；路径判据在 r3/readout 链 |
| **B03-D10** | 已 PASS（20.0s，TIMEOUT 消除） | **无需修** | 保持 PASS | — |

- **700s**：本叶**未申请、未扩用**；4 案全部以分片/trim 处理。
- **注意**：D02/E06 的「可跑」是**观察可跑**，不是 PASS；不伪造。

### 5. 23 BLOCKED 分类（16 / 3 / 3 / 1）

证据：`chains/path_status.json` 的 `six_value=BLOCKED` 23 条。完整表落 `test_reports/f24gb/w6_g1e/blocked_classification.{md,json}`。

| 桶 | n | case（reason_code） | 处置 |
|---|---:|---|---|
| **超墙/结构受限** | **16** | 12×`exceeds_mdlt_case_wall`（B03-D11；B04-F01..F06/F08/F12/F13；B05-E07/E10）+ B05-E05（port-assert+长窗）+ B05-E11（非 offset+共享输出）+ B04-F10/F11（shared_surface_restricted） | 12 长窗：分片设计在 `long_shards.json`，**逐案 handler 未实现（不可修本叶）**；E05：**可执行 patch（设计已定）**，未盲改源码；E11/F10/F11：**明确不可修（共享面/需专用窗口）** |
| **缺 oracle/探针** | **3** | B05-E12 / E13 / E15（`probe_not_produced`） | **明确不可修**：探针尚不存在，需新探针+红先证（另批） |
| **缺前置/override** | **3** | B04-F07（composite）、B04-F16（partial）、B05-E03（unresolvable） | F07/F16：**可执行（已注册 override-ready，逐脚本一 adapter case）**；case46 重启 dev / E03 固定 SID+共享 sandbox：**不可修于共享窗口** |
| **资源** | **1** | B02-V01（`resource_avail_low`） | **可修（环境门）**：avail≥6144 后复跑，非代码缺陷 |

> **未把任何 BLOCKED 改成 PASS/可跑**。

---

## 二、静态验证（8/8 PASS）

命令：`python test_reports/f24gb/w6_g1e/verify_repairs.py` → `ok:true, checks:8, errors:[]`。证据 `test_reports/f24gb/w6_g1e/static_verify.json`。

| # | 检查 | 结果 |
|---|---|---|
| 1 | `py_compile`（run_case_offset / case_specs / offset_profile / run_shard_offset） | PASS |
| 2 | B02-V13 锚点重定向（9/9 命中、0 residual、compile、提示词=实例路径、无 repo `.anchors` 残留） | PASS |
| 3 | B02-V13 fail-closed 红测（锚点根在 repo `.anchors` → `shared_anchor_target_refused`） | PASS |
| 4 | D06/D08 prewarm 端点=9380（module/default/wrapper）+ 观测自检键 | PASS |
| 5 | B01-G02 shard（r1/r2/r3 loop_slice+pending+state_merge；final empty_loop+no pending） | PASS |
| 6 | B03-D02 shard（ask trim / save+exit / sid+t0 恢复 / done 110 / 不重复注入） | PASS |
| 7 | B05-E04 shard（动态 SID / 无固定 SID / rnd+t_msg0 恢复 / 不重复 fire / marker 110） | PASS |
| 8 | B05-E06 trim（search/fiber/settle 收窗 / offset CDP / offset dev log） | PASS |

- **11 案回归干跑**：`--all --offset 47 --readonly-attach` → `wiring_ok 11 / gated 2 / runnable_now 9`，`dispositions migrated 6 / partial 4 / not_migratable 1`（与 G1c 一致）。
- **注意**：静态检查**不是** case PASS；shard handler 只做了「切片 + compile」，未执行。

---

## 三、shard_plan / manifest 更新

- `test_reports/f24gb/w6_g1e/shard_plan.json`：extends G1c；登记 B01-G02（r1/r2/r3/final）、B03-D02（act/settle）、B05-E04（act/settle）、B05-E06（observe）、B03-D10（unchanged PASS）；两道器械修复（V13 anchors / D06-D08 handshake）；默认墙不变（120/30/30/300）。
- `test_reports/f24gb/w6_g1e/manifest.json`：逐案 prior six-value → repair → runnable_next → residual；明确 `runnable_delta_this_leaf` 与 `not_live_run`。
- `test_reports/f24gb/w6_g1e/blocked_classification.{md,json}`：23 BLOCKED 分类。

---

## 四、残余 / 未落（不伪造）

1. **未 live**：所有修复只到静态/切片编译；下一轮 live 首验握手、V13 红线、G02/D02/E04/E06 shard 实际墙。
2. **V13 单跑墙风险**：3 顺序 ask 可能 >120s；per-phase shard 仅设计。
3. **D06 2 层 settle**：握手修好后仍可能逼近 120s；未分片。
4. **E04 渲染层对齐/动态 SID**：静态-only；live 若 alignment 失败，settle 会诚实报 `renderer_session_not_aligned`（不假装 PASS）。
5. **D02/E06 无二元 oracle**：可跑=观察可跑，路径判据另链。
6. **12 长窗逐案 handler 未实现**（long_shards 设计已有）；**E05 探针源码未改**（避免无 live 盲改）；F10/F11/E11/E03 共享面不可修；E12/E13/E15 需新探针。
7. **B03-D09/E05-E14 仍只跑 case1**（extra_scripts case2/3/4 仅静态）——非本叶范围。
8. **`mapping_verified` 仍 false**；136↔65 未动。

---

## 五、墙 / 资源 / 边界

- 本叶**纯静态**：无 CDP / 无核 / 无桥 / 无注入 / 无 dev。唯一子进程 = python 自身跑 harness（`verify_repairs.py` <120s；每次 `py_compile`/干跑 ≤30s）。
- **代码级墙**：`verify_repairs.py` 无网络等待；干跑走 `static_check_case`（无 I/O）；shard 验证用 `_fake_exec_factory` 只 `compile()` 不执行。
- **资源**：未 spawn 任何重实例；未触碰 23333 / 4096 / 8770。
- **写面**：仅 `test_reports/f24gb/w6_g1e/**` + 两个器械文件 + 本 brief/副本；legacy 证据、public、current-note、DECISION_SHEET 未写。

---

## 六、三段交接

### (1) 工程过程
1. 读必读（w6g1d2 / w6g1c / w6g1b brief + `test_reports/f24gb/w6_g1d2/**` + `w6_g1c/**` + F40 README）。
2. 定位三类真缺陷：g23 共享 `.anchors`、pw_lib prewarm 端点错配（9333）、G02/D02/E04/E06 结构墙。
3. 改 `case_specs.py`/`run_case_offset.py`（V13 anchors + fail-closed；prewarm+观测自检；port_owners offset）。
4. 改 `run_shard_offset.py`（G02/D02/E04/E06 handler + registry）。
5. `verify_repairs.py` 8/8；11 案回归干跑 11/11、runnable 9。
6. 写 `blocked_classification.{md,json}`、`shard_plan.json`、`manifest.json`、本 brief + 副本。

### (2) 交接状态
- **器械修复完成；下一轮 live 解锁就绪**。未 live，因此**无 case 六值产出**。
- 逐案：可跑新增 = 7（V13/D06/D08/G02/D02/E04/E06；其中 PASS 能力 5、观察 2）；D10 保持 PASS；5 PASS 不变。
- **下一批入口**（F40 唯一入口）：
  - 单案 `run_case_offset.py --script-arg --target --script-arg <case> --script-arg --execute ...`（V13/D06/D08）
  - shard `run_shard_offset.py --script-arg --case-id --script-arg <id> --script-arg --phase --script-arg <phase> --script-arg --execute ...`（G02/D02/E04/E06）。

### (3) 最终结果
- 静态证据：`test_reports/f24gb/w6_g1e/static_verify.json` + `dryrun*/**`。
- 未执行任何 live；未把静态修复写成 PASS；未改 oracle 语义；未扩 120s/700s；未碰共享面。

---

## 七、证据索引

| 产物 | 路径 |
|---|---|
| 静态自检 | `test_reports/f24gb/w6_g1e/static_verify.json` |
| 自检脚本 | `test_reports/f24gb/w6_g1e/verify_repairs.py` |
| V13/11 案干跑 | `test_reports/f24gb/w6_g1e/dryrun*/` |
| shard 计划（W6-G1e） | `test_reports/f24gb/w6_g1e/shard_plan.json` |
| manifest | `test_reports/f24gb/w6_g1e/manifest.json` |
| BLOCKED 分类 | `test_reports/f24gb/w6_g1e/blocked_classification.{md,json}` |
| 器械改动 | `test_reports/f24gb/w6_g1c/{run_case_offset.py,case_specs.py}`、`test_reports/f24gb/channelB/live/run_shard_offset.py` |
| 本 brief | `.trae/specs/f24-golden-baseline/ledger/w6g1e_repair_brief.md`（+ `test_reports/f24/ledger/w6g1e_repair_brief.md`） |

---

**声明：本文件不宣称任何 case PASS / V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合；未跑 live；未改 oracle；未把静态修复写成 PASS；未写 `public/` / `.anchors/` / `current-note.md` / 用户 `DECISION_SHEET.md` / 产品码 / rules / 根 `AGENTS.md` / legacy 证据；未启停共享核 4096 / 桥 8770 / 人类 Cherry 23333；未扩 120s；700s 仅 B2-04 保留、未扩用。**
