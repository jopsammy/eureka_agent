# W6-G1b · B2 未执行 11 案补跑 + 4 TIMEOUT 复核 live 叶（offset 47）· brief

> **角色**：W6-G1b（B2 未执行 11 案 live 叶）。**日期**：2026-11-08。
> **性质**：live 复跑（经 F40 唯一入口 + MDLT v2 墙）。**不宣称 V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合。**
> **写面**：`test_reports/f24gb/w6_g1b/**` + 本 brief + `test_reports/instances/OFFSET_REGISTRY.md`（领用/释放两行）。**未写** `public/**`、`current-note.md`、用户 `DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、legacy `.trae/documents/f13-infra-sweep/evidence/**`。
> **四锚**：委派 brief 声明「四锚已读」（`.trae/specs/f24-golden-baseline/{spec,topology,tasks,checklist}.md`）；本叶复核 checklist 六值/硬闸门段，未重述全文。
> **纪律**：未把 `FAIL/BLOCKED/UNDECIDABLE/TIMEOUT` 写成 PASS；每案经 `test_entry_adapter.py`；本刀实跑 5 案，case≤120s / whole≤120s / stall 30s；未碰 23333 / 共享核 4096 / 桥 8770 的启停；未按名杀进程。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 前置门 | **PASS 14/14**（vite 5220 / cdp 9380 / api 23380） |
| 11 个 `—` 案 | 实跑 **1**（B01-G02 → TIMEOUT）；**10** 因「未接线 / 硬编码基线 CDP9333 / 自起实例安全边界 / 结构性超墙」判 **BLOCKED**（未硬跑，见 §三） |
| 4 TIMEOUT 复核 | **B03-D10 → PASS（20.0s，TIMEOUT 消除）**；B03-D02 / B05-E04 / B05-E06 **仍 TIMEOUT**（120s 墙） |
| 23 BLOCKED 分类 | 超墙 16 / 缺探针或 oracle 3 / 缺前置或 override 3 / 资源 1（见 §四） |
| legacy MD5 | 前=`9235D64AE9578C89EF609111DFE763C2` → 后=`9235D64AE9578C89EF609111DFE763C2`（**未变**） |
| 共享面 owner | 4096=9892 / 8770=12960 / 23333=16492 **前后不变** |
| 清理 | launcher 18048 / electron 26944 / vite 17092 精确 PID 树终止；5220/9380/23380 全 FREE；无 orphan |
| 不宣称 | V-GB-2 / B2 / GB1 / 136↔65 / 基线可信 — **均未闭合** |

---

## 一、前置门（PASS 14/14）

- 领用前：5220/9380/23380 三口 FREE；avail **12017MB**（≥6144）；共享核 4096(pid 9892) / 桥 8770(pid 12960) / 人类 Cherry 23333(pid 16492) 均在且未被触。
- `launch_instance.py --offset 47` → launcher_pid **18048**；实例 electron **26944**、vite **17092**。
- `preflight_offset.py --offset 47` = **PASS 14/14**（`test_reports/f24gb/w6_g1b/preflight_47_w6g1b.json`，2026-11-08T03:25）。
- 端口：vite **5220** / cdp **9380** / api **23380**；共享核/桥/Cherry 只读 attach。

---

## 二、4 TIMEOUT 复核（同一 120s 墙）

| case | 探针 / 入口 | 本刀六值 | wall | 说明 |
|---|---|---|---|---|
| **B03-D02** | `f13_b5_case26.py` / run_f13_offset | **TIMEOUT** | 120.731s | `wait_ask(task,240)` + `wait_done(…,360)` 结构性超墙；且 verdict 为非布尔观测字典（L-1c 已判 not_oracle_viable）。**不申 700s**（700s 仅 B2-04） |
| **B05-E04** | `f13_b7_case62.py` / run_f13_offset | **TIMEOUT** | 120.795s | 固定 `SID=ses_f3347e…`（D-T5）+ staged reload ~200s；非 offset 可解析，未 shard |
| **B05-E06** | `f13_t9ob28_recon.py` / run_case_override（ready） | **TIMEOUT** | 120.637s | recon 仅观测、无二元 oracle；fiber 75s + 80×0.7s poll >120s。路径判据在 r3/readout 链 |
| **B03-D10** | `f13_t9n_e28_live.py` / run_case_override（ready，patch 23333→23380 / 9333→9380） | **PASS** | **20.001s** | 委派在 **t=13.2s** 完成，探针提前退出：`dom_hit.delegatedN=1`、`backfill_log_lines≥1`、`db_children≥1`；自身 verdict `LIVE1/LIVE2/LIVE3=true, GREEN=true`。**TIMEOUT 消除**（非长窗放行） |

> B03-D10 器械自检：观测动作确实发生（DOM 命中 delegatedN=1；核/账本 backfill 行 ≥1；DB governance child 行 ≥1），且 GREEN 为探针自身二元 verdict，非 wrapper 代判。

---

## 三、11 个 `—` 案逐案处置（六值）

> **关键事实**：这 11 案**不在** `chains/override_plans/override_plan_47.json` 的 38 项 ready/blocked 清单内；多数探针**硬编码基线 CDP 9333 / 人类 Cherry 数据目录 / 自起 dev**，不能在本窗口内安全经 adapter 运行。按「不碰 23333/共享核/桥、不自起双实例、不伪造」的更高红线，只硬跑可安全接线者，其余诚实登记 BLOCKED 并给出下一批 shard 方案。

| # | case | 探针 | 本刀六值 | 依据 / 阻塞原因 |
|---|---|---|---|---|
| 1 | **B01-G02** | `f13_b3_case2_multiturn_v3.py`（run1） | **TIMEOUT** | 多轮+reload >120s 墙（`adapter_runs/w6_B01_G02`，120.909s）。历史仅单轮子路径 PASS（非整路径） |
| 2 | **B01-G08** | `f21/r15/m3/m3_run.py` | **BLOCKED** | 经 `e1_cdp_lib` 硬编码基线 CDP **9333** + `cdp_run.lock`(f16_live) + DEADLINE **240s** >120s；非 offset 参数化 |
| 3 | **B01-G09** | `bb6_live5_20260922.py` | **BLOCKED** | 硬编码 `CDP=http://127.0.0.1:9333`（=人类 Cherry 基线）；脚本仅 f17 快照，未恢复/重写为 offset 版 |
| 4 | **B02-V11** | `f23/live/e5b3/mdlt_question_chain.py` | **BLOCKED** | 未接线到 offset 证据域；`KERNEL=4096` + `SHARED_BRIDGE=8770` reply + DEADLINE **270s** >120s |
| 5 | **B02-V12** | `f23/live/scripts/g1b.py` | **BLOCKED** | 裸 `BASE=4096` 且写 `%Temp%\f23_evidence`（非 offset 证据域）；budget **170s** >120s；wrapper 无法取 verdict |
| 6 | **B02-V13** | `f23/live/scripts/g23_batch.py / r23_batch.py / gts_matrix.py` | **BLOCKED** | 3 脚本批量、每 ask budget **130–170s**、多次 ask；未接线 |
| 7 | **B03-D06** | `f19_live/e8nest_construct.py` | **BLOCKED** | 硬编码 `CDP 9333` + `CORE 4096` + `DEADLINE_S=540` >120s；非 offset 参数化 |
| 8 | **B03-D08** | `f21/live/rverifyB/r1b_inject.py(+case/poll)` | **BLOCKED** | 断言 `"5173" in page.url`；硬编码 `5173/9333/4096/8770/23334`；非 offset 参数化 |
| 9 | **B03-D09** | `f19_live/f19_case1..4` | **BLOCKED** | 经 `e1_cdp_lib` 基线 CDP 9333 + `CORE 4096`；需 live 委派 fixture；未接线 |
| 10 | **B04-F09** | `sb8_l3_e2e/e2e_probe.py` | **BLOCKED** | 探针**自起 dev 实例**（subprocess/A/B 双实例，620s timeout）；安全边界未读头确认 → 本窗口禁跑 |
| 11 | **B05-E14** | `f19_live/f19_case1..4`（同 B03-D09） | **BLOCKED** | 同 #9：基线 CDP 9333 + 4096；未接线 |

> **B01-G02 之外 10 案的 `—` → BLOCKED 不是产品红**：属于「器械未接线 / 非 offset 参数化 / 自起实例安全边界 / 结构性超墙」。下一批如何转可跑见 §五。

---

## 四、23 BLOCKED 快速分类（不逐一硬跑）

| 桶 | n | case | 下一批建议 |
|---|---:|---|---|
| **结构性超墙**（exceeds_mdlt_case_wall 类） | **16** | B03-D11；B04-F01/F02/F03/F04/F05/F06/F08/F12/F13；B05-E05/E07/E10/E11；B04-F16(部分) | 按 `chains/long_shards.json` 4-phase shard（preflight/inject/observe/reconcile，每片≤120s）；f20 wave 需先拆 internal cdp_lock；B04-F08 需 **SI 私有桥 8775 + 跨线协同** |
| **缺探针 / 缺 oracle** | **3** | B05-E12、B05-E13、B05-E15 | 走 B1 brief P-N3/P-N4 新探针（`file_big_probe.py` / `ledger_burst_probe.py`）+ 红先证；E15 为处置规程，格式登记/人工判据 |
| **缺前置 / override 未打平** | **3** | B04-F07（composite）、B04-F16（partial）、B05-E03（override_unresolvable） | B04-F07 一 case 一 adapter（case38–45/48/49 ready）；B04-F16 d4b_live 走 live、d4b_regress 走通道 A 重载；B05-E03 固定 SID/shared side-effects 需专用窗口 |
| **资源** | **1** | B02-V01 | 资源恢复后按 heavy-case 分片复跑 |

> 统计口径源：`chains/path_status.json` 的 `six_value=BLOCKED` 23 条（reason_code：exceeds 12 + probe_not_produced 3 + shared_restricted 2 + resource 1 + composite/partial/unresolvable 3 + 超墙&port-assert 1 + not_offset 1）。

---

## 五、下一批 shard 建议（把 11 案转可跑）

1. **B02-V11/V12/V13**：在 `run_case_override.py` 增 SPECS（EV 重定向到 `f13_evidence/B_47`；kernel 4096 可读、bridge reply 仅对 offset 会话）；按 phase（create/inject/poll/settle）切 ≤120s 片。
2. **B03-D08**：增 SPECS 把 `5173→5220 / 9333→9380 / 23334→23381`，去 `page.url` 5173 断言；inject/case/poll 三片。
3. **B01-G08**：增 SPECS 把 `e1_cdp_lib` CDP 指向 9380；DEADLINE 240 拆 2 片。
4. **B01-G09**：按 f17 快照重写 offset 参数化探针（当前仅硬编码 9333）。
5. **B03-D06**：增 SPECS 把 CDP 9333→9380（CORE 4096 只读可用）；`DEADLINE_S=540` 拆 5 片。
6. **B03-D09 / B05-E14**：为 f19_live 增 offset runner（e1_cdp_lib 端口化 + 父/子会话 fixture）；或专用 f19 offset 探针。
7. **B04-F09**：先读头确认自起双实例安全边界；允许则用 **SI 私有面**独立窗口，A/B 实例 owner 分别登记。

---

## 六、legacy 证据 MD5（前后不变）

- legacy 文件：`.trae/documents/f13-infra-sweep/evidence/B6/case40_chat_jump/r1_entry_scan.json`
- 前（本叶开始）：**`9235D64AE9578C89EF609111DFE763C2`**
- 后（全部 run + 清理前）：**`9235D64AE9578C89EF609111DFE763C2`**（**未变**）
- 本叶证据全部落 `test_reports/f24gb/w6_g1b/**` 与 `f24gb/channelB/live/f13_evidence/B_47/**`，**不复发 legacy 写**。

---

## 七、资源 / 墙 / orphan

- 实跑 5 案 wall：B01-G02 120.909 / B03-D02 120.731 / B05-E04 120.795 / B05-E06 120.637 / B03-D10 **20.001**。**单案 ≤120s；无 >120s 人工超墙；无 >300s；无 >5min**。
- 资源：avail 起始 12017MB、结束 8794MB（≥6144）；adapter/child RSS <1GB；**orphans 全 `[]`**（5 案）。
- 未起第二 dev；未重启/停共享核 4096 / 桥 8770 / 人类 Cherry 23333。
- 时间墙：全部经 `test_entry_adapter.py`（`--case-timeout-s 120 --whole-timeout-s 120`，step/stall 默认 30s）。

---

## 八、清理证据（精确 PID，不按名）

- `taskkill /PID 18048 /T /F`（本实例 launcher 树）→ 终止 launcher 18048 / electron 26944 / vite 17092 及子树。
- 复核：5220 / 9380 / 23380 **全 FREE**；PID 18048/26944/17092 均 gone。
- 共享面 owner **前后不变**：4096=**9892**、8770=**12960**、23333=**16492**。
- OFFSET_REGISTRY 已追加「47 (W6-G1b) 领用」与「47 (W6-G1b·释放)」两行。

---

## 九、残余 / 不宣称

1. **11 案只实跑 1（B01-G02→TIMEOUT）**；其余 10 为 BLOCKED（未接线/基线硬编码/自起实例/超墙），**下一批按 §五 接线后再跑**；**未伪造 PASS**。
2. **4 TIMEOUT 中 B03-D10 已 PASS**（20s，TIMEOUT 消除）；B03-D02/B05-E04/B05-E06 仍 TIMEOUT（B03-D02 另缺二元 oracle；B05-E04 固定 SID；B05-E06 仅观测）。
3. **23 BLOCKED** 仅分类，未硬跑。
4. **未宣称** V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合；`mapping_verified` 未触碰。

---

## 十、三段交接

### (1) 工程过程
1. 读必读（w6g1a_live_brief / w1b_repair_brief / w6_replay_manifest 11 案 / l1_b2_shard2_brief / F40 README）；落 legacy MD5 基线；确认资源与端口。
2. 登记 offset 47 → `launch_instance.py --offset 47`（launcher 18048）→ preflight **PASS 14/14**。
3. 11 案逐案判定：实跑 B01-G02（TIMEOUT）；其余 10 按红线判 BLOCKED 并记原因。
4. 4 TIMEOUT 120s 复核：B03-D02/B05-E04/B05-E06 → TIMEOUT；B03-D10 → PASS（20s）。
5. 23 BLOCKED 按 4 桶快速分类；出下一批 shard 建议。
6. 复核 legacy MD5 不变、共享 owner 不变、orphan=0；精确清理 dev-47；登记释放。

### (2) 交接状态
- **本叶 B2 未执行 11 案补跑 + 4 TIMEOUT 复核完成；V-GB-2 / B2 / GB1 未闭合。**
- 逐案：实跑 PASS 1（B03-D10）/ TIMEOUT 4（B01-G02、B03-D02、B05-E04、B05-E06）/ BLOCKED 10（其余 `—` 案）。
- **下一批入口**：按 §五 为 10 个 BLOCKED 接线；B03-D02/B05-E04/B05-E06 需 probe 改造或专用窗口。

### (3) 最终结果
- 证据目录：`test_reports/f24gb/w6_g1b/**`（`summary.json` + `preflight_47_w6g1b.json` + `adapter_runs/` 5 案 × 9 件 + wrapper 结果）。
- B03-D10 产物：`f24gb/channelB/live/f13_evidence/B_47/cases/f13_t9n_e28_live/live_delegation_dom.json`（GREEN）。
- legacy 未改、public 未写、current-note 未写、共享面未重启、无 orphan、dev-47 已精确释放。

---

## 十一、证据索引

| 产物 | 路径 |
|---|---|
| preflight | `test_reports/f24gb/w6_g1b/preflight_47_w6g1b.json` |
| 汇总 | `test_reports/f24gb/w6_g1b/summary.json` |
| B01-G02 | `test_reports/f24gb/w6_g1b/adapter_runs/w6_B01_G02/**` |
| B03-D02 | `test_reports/f24gb/w6_g1b/adapter_runs/w6_B03_D02/**` |
| B05-E04 | `test_reports/f24gb/w6_g1b/adapter_runs/w6_B05_E04/**` |
| B05-E06 | `test_reports/f24gb/w6_g1b/adapter_runs/w6_B05_E06/**` |
| B03-D10 | `test_reports/f24gb/w6_g1b/adapter_runs/w6_B03_D10/**` + `f24gb/channelB/live/f13_evidence/B_47/cases/f13_t9n_e28_live/live_delegation_dom.json` |
| registry | `test_reports/instances/OFFSET_REGISTRY.md`（W6-G1b 领用/释放） |

---

**声明：本文件不宣称任何支线/基线/S5 闭合，不宣称 B2/V-GB-2/GB1/136↔65 翻转；未把 FAIL/BLOCKED/UNDECIDABLE/TIMEOUT 改成 PASS；未申 700s；未写 `public/` / `current-note.md` / 用户 `DECISION_SHEET.md` / 产品码 / rules / 根 `AGENTS.md` / legacy 证据；未重启共享核/桥/人类 Cherry。**
