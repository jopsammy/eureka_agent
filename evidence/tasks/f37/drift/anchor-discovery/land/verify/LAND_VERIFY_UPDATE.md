# LAND-VERIFY 更新 · f37 Homura's Gun 落地全包（纳入端到端接线 / MDLT / P0 后）

- 日期：2026-11-16
- 角色：LAND-VERIFY 更新叶（只读；不跑重活）
- 读面：`test_reports/f37/drift/anchor-discovery/**`（下称 `AD/`）+ 根 `mdlt/RUN_20261116T092540Z/**` + 四锚 + `public/schema/anchor/**`（只读）
- 边界：**只读**产品 / 契约 / 组包 / 四锚；只写 `AD/land/verify/LAND_VERIFY_UPDATE.md` 与 `.json`。**未跑 1e6 / dev / live / F40；未重启核/桥；未 pip；未弹窗；未杀进程；未复跑任何数字**。
- 元纪律：已加载 `G0-zero-mask-meta-discipline-ritual`（lelouch / Zero），按**叶**角色读 `references/leaf.md`；本闭合要求独立核对，故由本叶只读收口、不采信实现叶自述，未再下派子代理。
- 前版：`LAND_VERIFY_REPORT.md`（2026-11-16 14:08，早于本轮接线/MDLT/P0 证据）。本文件为**增量更新**，不覆盖前版。

---

## 0. 结论先行

**可交 LAND-GN004 与人类 `[V]` 作「落地包审查 / 裁决」；仍不可作为「全包已闭合」交付。**

- **无 HARD 假闭合**：WP-03 GN-004 round 7 = PASS；WP-05 R5 / WP-06 / WP-07 R4 / WP-08 R2 / WP-09 R3 = CAUTION-PASS（HARD=0 / SOFT_BLOCK=0）。新证据（WP-04 桥接线、WP-06 生产接线、WP-08 P0、场景 P0、MDLT）**尚未经 LAND-GN004 审查**。
- **BLOCKED / UNDECIDABLE 未被写成 PASS**：A-B07 = `UNDECIDABLE(bridge_disconnect_not_runnable_headless)`；通道 B 整体仍非全量（仅 MDLT 最小注入 PASS）；WP-04 通道 B、WP-06/08/09 的 1e6/dev/live 未跑均如实标注。
- **新证据使三项旧阻断降级**：WP-04 桥接线（R-WP04-V6）= 通道 A「消费函数体级端到端」PASS；WP-06 生产接线 = runtime→sharding PASS；WP-08 P0 三红 = 20 PASS / 0 FAIL / 1 UNDECIDABLE（A-B07）。
- **仍存实际阻断**：WP-08 C-AD-16 8 态仅 4/8 有 producer；G-7 显式 `root_pointer.stale` 字段仍 null；GC keep-roots 语义待人类接受；R4 跨片 2PC；WP-09 余量 0.40ms + 1/6 样本 >50；1e6/1e8 边界；**文档/台账漂移（BLK-6）仍在**，并新增 WP-04 桥指纹与 WP-08 台账矛盾。
- **C-AD-14 已按人类 2026-11-15 裁决 = `产品 I/O` 记账 PASS**；但 CPU-spin ratio 2.06–2.64 残差保留，最终 `[V]` 需显式接受该口径。

---

## 1. 全包状态表（纳入新证据）

| WP / 项 | 新证据判定 | 关键实测（已核指针） | 我的核验判定 |
|---|---|---|---|
| **WP-02** | **已闭合（仅持久化口径）** | `RESULTS.json`：1e4 **13.1499s** ≤30s；Δ100 P **median 30.0732ms** ≤50、F **median 322.5397ms** >50（F 字面红转 WP-09）；崩溃 1000/1000、integrity ok | **闭合（限持久化口径）**；`CLOSEOUT.md` 仍写「未闭合/待裁决」= 旧漂移未回填 |
| **WP-03** | **已闭合（Stage 2：Δ≤8.0ms 让步）** | `gate_stage2_quiet2_runs.json`：D1 **207.211** / D2 **289.98** / per-shard **25.992** / cold **48.801** / G-9 **0.0%**；Stage 2 median **5.831**、run-max **7.312**；Stage 1 5ms = 历史 FAIL | **闭合（Stage 2）**；包线 = CPU-quiet；旧 5ms/200MB 保留历史，未写成达标 |
| **WP-04** | **通道 A PASS（消费函数体级端到端）；通道 B BLOCKED；整体未闭合** | recall **1.0**（1e4 10000/10000；1e5 100000/100000）；delete 无残留；>4KB `blind_spots=1` + `degraded`；桥 down `d2_unavailable` + `capture_calls=0`；F40 4 PASS、独立 4/4；HSG 回归 12 passed | **未闭合（整体）**；R-WP04-V6 桥接线在通道 A 内已闭合候选；U1 `feed_kernel_event` 打桩、SSE→队列→线程仅静态确认 |
| **WP-05** | **R5 CAUTION-PASS；O-1 PASS**；`can_close_wp05=false` | strict **40/40**；B-1 独立 26/26；O-1 独立 **67 checks**；46 tests；1e4 **10000/10000**；f38 **103/37** | **未闭合**（整体待人类 `[V]`）；O-R5-1..4 观察项保留 |
| **WP-06** | **生产接线 PASS（通道 A）；整体未闭合** | 生产 reader 惰性→`ok` **0.4767s**、items 10000、`fallback_used=false`；1e5 baseline **1.729771s** ≤5s；resume **0.506396s** / 100000 unique / 10/10 片复用；half `hs:03=partial` → items **90000** not_ready；f38 **103/37**；F40 canonical PASS=2；独立 1e5 **2.289093s**、lazy **0.5787s**、resume **0.612s** | **未闭合**（无 WP-06 专属 MDLT / 1e6；HTM1 真实调用方止于 `read_sharded_entries()` 出口） |
| **WP-07** | **C-AD-15 PASS；C-AD-19 PASS（判据）；R4 CAUTION-PASS**；整体未闭合 | C-AD-19：GREEN **40**（seed **41**）/ RED **21** / CONTROL **41** / BUSY；1e4 **10000/10001**；root 与 replay 逐字一致 | **未闭合**（不承诺真实并发多写者；R4 跨片 2PC；C-AD-19 文本/证据列缩写观察保留） |
| **WP-08** | **P0 三红修复 + B-HOM runtime 接线；C-AD-14 PASS（产品 I/O）；GC/pack/fs PASS；整体未闭合** | 场景 P0 **20 PASS / 0 FAIL / 1 UNDECIDABLE（A-B07）**；A-C02 `lock_status.result.reason=lock_held_in_process`；B-REC-01 `BUDGET_EXHAUSTED/partial/paused` + cursor fsync + resume 22+278=300；B-HOM `closure_preflight` pending→REJECTED / homura down→PENDING_ARBITRATION / fresh→ALLOWED，且 `checkpoint()` 首行 `closure_gate()`；C-AD-14 preempt p95 **0.62–0.69ms**、slice **24.5–27.6ms/10k files/20.56MB**、RSS **82–102MB**、ratio I/O **0.93–1.07**（CPU-spin **2.06–2.64** 残差） | **未闭合**（C-AD-16 8 态 PARTIAL；G-7 `stale` 字段 null；GC keep-roots；R4；O-1/O-5/O-6/O-7/O-10 等） |
| **WP-09** | **GN-004 R3 CAUTION-PASS；1e4 pack 5/5 ≤50；`can_close_wp09=false`** | 5/5 medians **38.9494 / 43.6423 / 43.5048 / 41.4107 / 49.6005**；rerun median **47.5483**（6 样本，**1/6 >50**，max 51.8917）；V3 56.9–71.1 = 非产品门；1e5 **61.28** 非目标 | **未闭合**（余量 0.40ms；compaction 轮不在 median 门；f38/crash 未独立重跑） |
| **C-AD-19** | **PASS（判据；GN-004 R4 CAUTION-PASS；待人类 `[V]`）** | 四锚一致：spec:487 / topology:487,503 / tasks:62,186 / checklist:49 | **一致，判据 PASS**；不承诺真实多写者 |
| **C-AD-14** | **PASS（产品 I/O；人类 2026-11-15 裁决）** | 四项：preempt / slice / RSS 过；ratio 在 I/O 定义下 0.93–1.07；CPU-spin 2.06–2.64 **不满足 ≤2.0** | **按 I/O 口径 PASS；CPU-spin 残差需 `[V]` 显式接受**；不得写成「无条件四项同时成立」 |
| **场景 P0** | **21 案：20 PASS / 0 FAIL / 1 UNDECIDABLE** | `RUNNER_ROLLUP.json`：current-per-case PASS=20 / UNDECIDABLE=1；历史 24 PASS / 2 FAIL / 2 UNDECIDABLE（旧红已复跑取代）；九件套齐、`orphans=0`、`wall_violation=false` | **事实成立**；A-B07 为唯一 UNDECIDABLE；FAIL 0 |
| **通道 B / MDLT** | **最小 MDLT PASS；全 UI 组未全** | `mdlt/RUN_20261116T092540Z/RESULT.md`：真实 UI 注入 `MDLT-MIN-173225` → session `ses_e1c4c84a7ffeqpslt3t3LpdYFO` → assistant `OK`（`deepseek-v4-flash` / `Cherry-deepseek` / finish=stop）；桥 +24 SSE / +6 accepted；UI needle/assistant 命中；登记行存在；attempt1 因 co-tenant 重启 `UNDECIDABLE` | **MDLT 最小 PASS**；模型 = `deepseek-v4-flash`（**仅本轮人类豁免**；v47 标准仍 `deepseek-flash`）；B-UI-01..05 等全 UI 组**未跑** |

---

## 2. Blockers / Residuals（更新）

### 2.1 Blockers（阻断「全包闭合 / 无条款签收」，不阻断「交 LAND-GN004 审查」）

| ID | 状态 | Blocker | 依据 / 后果 |
|---|---|---|---|
| **BLK-1** | **已由人类裁决降级** | C-AD-14 `during` 定义未冻结 | 人类 2026-11-15 裁 **`during = 产品 I/O`**；checklist:45 已记 PASS（product I/O）。**残留**：CPU-spin 2.06–2.64 >2.0；最终 `[V]` 须显式接受 I/O 口径 |
| **BLK-2** | **部分解除** | WP-04 整体未闭合 | R-WP04-V6 桥接线通道 A 已闭合候选；仍余：通道 B `BLOCKED`、GAP-D1/D2、U1 stub / SSE 静态、D2-E-PATH 仅静态；**新**：当前 `u0_http_bridge.py` 指纹 `15C12BD5…`（17:43）≠ 接线验收指纹 `C056AE61…`（14:44） |
| **BLK-3** | **仍存（范围收窄）** | WP-08 整体未闭合 | C-AD-16 仅 FRESH/STALE/DEGRADED/UNKNOWN 有 producer（4/8）；G-7 `root_pointer.stale=null`；GC keep-roots 语义；R4 跨片 2PC；PACK-PREV-LIVE / TOMBSTONE-NS / COMPACT-BUDGET；O-2/O-4/O-8/O-10/O-11/O-12 |
| **BLK-4** | **部分解除** | WP-05 / WP-06 / WP-07 / WP-09 均 `can_close=false` | WP-06 已有生产接线（旧「无生产接线」解除），但仍无 WP-06 专属 MDLT/1e6；WP-05 R5 待人类；WP-07 不承诺真实多写者；WP-09 余量 0.40ms / 1/6 >50 |
| **BLK-5** | **部分解除** | 通道 B 非全量 | 仅 MDLT 最小注入 PASS；WP-04/06 的专属 MDLT、B-UI-01..05 全 UI 组、真实断连（A-B07）仍未跑；其余 WP 通道 B 仍 `BLOCKED` |
| **BLK-6** | **仍在（并有新增）** | 状态锚点 / 台账漂移 | 见 §2.3；新增 WP-04 桥指纹、WP-04 ledger 旧 hash / 旧 R-V6 / 自证矛盾、WP-08 ledger `did_not_write` 与 `P0-HOM-WIRING` 矛盾 |
| **BLK-7** | **仍成立** | WP-02 仅持久化口径闭合；Δ100 字面红转 WP-09，而 WP-09 自身 `can_close=false` | `RESULTS.json` F median 322.5397ms >50；WP-09 rerun 1/6 >50（max 51.8917） |
| **BLK-8（新）** | **待裁决** | WP-04 桥指纹 provenance 漂移 | 接线验收版本 `C056AE61…`（14:44:24，299120B）；当前 `15C12BD5…`（17:43:24，327036B）。静态复核：`_consume_governance_event:596` / `_governance_consumer_loop:619` / `_get_anchor_d2:573` / 启动 `set_wired(True):6547` / healthz `anchorD2:4920` 均在，接线标记完整；**但未在 17:43 版本上复跑动态证据** |
| **BLK-9（新）** | **观察项** | WP-08 B-HOM F40 批次有 1 FAIL（D-T4） | `evidence_f40_run4`：9 PASS / 1 FAIL（`test_a_rto` RTO p50，`test_cui_anti_disaster.py:600`）；同轮独立 f38 专用批 `evidence_f40_reg_f38` = PASS 1（23.604s）；`B_HOM_01_WIRING.md §3` 已标 RTO 为已知负载敏感 D-T4。**非产品红**，但「最终全绿批次」不存在，建议 `[V]` 显式接受或补一次全绿复跑 |

### 2.2 Residuals（随闭合保留，不得写成「已解决」）

| 域 | 残差 |
|---|---|
| **WP-02** | R1 sqlite append 无 1MB 帧守卫；R2 Δ100 F 对 `before` 镜像敏感；R3 crash 上界未标定；R4 `replay_journal(0)` 瞬时物化；R5 单条 >256KB 未测；R6 durable truncate 未显式 fsync；R7 GAP-D1/D2 |
| **WP-03** | COMPACT（墓碑 2,510 无 compaction）；LOAD（争用窗 8.300/8.864 >8.0）；OPEN-13/15/16；D-T1/D-T2/D-T4；R4 router↔shard 非原子；R3 `supersedes` 未持久化；R8 无 scope range 退化；GN-004 round 7 原始审查文件不在 `AD/**` 证据树（仅 GATE/ledger/CLOSEOUT 引用） |
| **WP-04** | GAP-D1（CUI 侧 op 映射）、GAP-D2（内容层 reverse / `(path,content_oid)`）、F8-G1（>4KB 无逐条 visibility）；R-WP04-V3/V4/V5；U1 `feed_kernel_event` 打桩 / SSE 闭环仅静态；`D2-E-PATH` 仅静态；O(N) 注入；**当前桥指纹 15C12BD5 未经动态复跑** |
| **WP-05** | O-R5-1 报告相对 ledger 陈旧；O-R5-2 checklist C-AD-8/9/12 未测；O-R5-3 capture stdout 缺 expected/observed/ratio；O-R5-4 探针 RSS 断言未生效；`signal("drain")` 兼容语义变更；1e6/dev/live 未跑 |
| **WP-06** | O-5 零片 manifest 边界；O-6 half-shard 为术后构造；O-7 历史一次未加锁 37.5s；O-8 无 git 机械 diff；O-9 无 WP-06 专属生产 MDLT / 无 1e6；O-1 锚点未传播；HTM1 真实调用方止于 `read_sharded_entries()`；锁记录被后续支线覆盖（run 3 无锁记录，run 2 为转录） |
| **WP-07** | R4 跨片 2PC；C-AD-19-NO-MW 不承诺真实并发多写者；CAD19-LEGACY；CAD19-EVID；O-R4-1..3 文本；1e6 未跑 |
| **WP-08** | C-AD-14 CPU-spin 2.06–2.64；C-AD-16 8 态 PARTIAL（4/8 producer）；G-7 `stale` null；GC-KEEP-ROOTS；PACK-PREV-LIVE；TOMBSTONE-NS；COMPACT-BUDGET；R4；O-2 reconcile_walk 无生产触发接线；O-4 slice/RSS 1e4 结构性绿；O-8 GC keep-roots 需人类接受；O-10 read-only 注释不准确；O-11 旧 reader v2 非真实历史产物；O-12 `CUI_TREE_PACK_COMPACT` 默认 ON；**B-HOM F40 批次 D-T4 flake** |
| **WP-09** | V3-SCOPE（pack off 56.9–71.1 >50 非产品门）；COMPACT-O(N)（每 8 checkpoint 一次 O(n) compaction，537/801ms；median 门不覆盖）；MARGIN（最差 49.60，余量 0.40ms；rerun 1/6 >50）；1e5 61.28 非目标；O-5 f38/crash 未独立重跑；tasks §3.2 台账未回填 |
| **全局** | 1e8 本机不可达（honest labeling，未写实测）；WP-06/08/09 未跑 1e6（WP-03 已跑 1e6）；旧 5ms/200MB 保留历史；F40 `PASS` = 脚本墙内 exit 0，不是产品 PASS；MDLT `deepseek-v4-flash` 仅本轮豁免，v47 标准仍 `deepseek-flash`；全 UI 组（B-UI-01..05）未跑 |

### 2.3 文档漂移（BLK-6）逐项（仍在）

1. **`tasks.md:65-68`**：`LAND-VERIFY` 仍「未开始」；`tasks §3.2` 仍「落地段（未启动）」、GL-A/B/C lead「未开始/待回填」——与本轮 WP-02..09 已落地矛盾。
2. **`tasks.md:62`**：WP-07 仍「A-C02 fixed；P0 重跑待」——场景 P0 已复跑 PASS（A-C02）。
3. **`checklist.md §1`**：C-AD-1..13 多行仍「未测」；C-AD-16「未测」；C-AD-18「未测（G-7 未验证）」——WP-03/04/05/06/07 已完成、WP-08 G-7 已注入（非 ready），文本严重滞后（**未改写为 PASS，但会误导签收**）。
4. **`note.md §2`**：仍为「14:20 结项快照」；最新状态只在 `§13` 追加，七字段首屏未同步（`G2` 仍 N/A）。
5. **`landing/GL_A/WP02/CLOSEOUT.md`**：仍「未闭合 / 待裁决」，未回填 11-13「持久化口径闭合、端到端 Δ100 转 WP-09」裁决。
6. **`landing/GL_B/WP04/ledger.json`**：`product_module.sha256=A8F3ADD3…`（旧）与当前 d2 `58ED069B…` 不符；`residuals` 仍列 R-WP04-V6「needs main-thread token」而 `wire_wave` 已闭合；`write_surface_self_proof.gl_b_not_wrote` 列 `u0_http_bridge.py`/`u0_hsg_signal.py`，与 `wire_wave.files` 矛盾。
7. **`landing/GL_C/WP08/ledger.json`**：`items.c_ad_14=BLOCKED(pending_WP06)`、`fs_retirement=not_done_gate` 未回填后续接线轮；`p0_round.residuals` 仍含「P0-HOM-WIRING ... API-level only」而 `B_HOM_01_WIRING.md` 已接线；`write_surface_self_proof.did_not_write` 列 `cui/core/runtime.py`/`checkpoint.py`，与本轮实际写 `runtime.py` 矛盾（GN-004 WP-08 R2 O-1/O-7 已指出）。
8. **`landing/GL_C/WP08/WP08_GC_RETENTION_FS.md §1`**：仍把 `pack_fs/GC_REPRO.json` 当 RED 引用，实际该文件为 post-fix GREEN；真 RED 在 `LEAF2_SMOKE_RESULT.json#A.red`（O-5）。
9. **`landing/GL_C/WP08/WM_CAD14_ROUND.md §3`**：仍留「有界段四项全过 → PASS」旧代理结论（O-6），与现行 `UNDECIDABLE`/I/O 口径并存。
10. **`landing/GL_B/WP04/GL_B_WP04_WIRE_CLOSEOUT.md §4`**：产品指纹仍写 `C056AE61…`（14:44），当前桥为 `15C12BD5…`（17:43）——见 BLK-8。
11. **`landing/GL_B/WP04/ledger.json` vs WIRE_CLOSEOUT**：W-5 数值 `1e4 6.40s / 1e5 20.83s`（ledger）与 `1e4 6.64s / 1e5 18.64s`（closeout）不同源；两值均远小于墙，但 provenance 未统一。
12. **`landing/GL_A/WP06/GL_A_WP06_STATUS.md`**：仍写「未跑 MDLT」——与全局最小 MDLT PASS 并存（需区分「WP-06 专属 MDLT」与「全局最小 MDLT」）。

> 注：以上为**文档可信度问题**，不是把产品红写成绿；但 `[V]` 前应先做纯文档同步，否则人类会在多套口径中签收。

---

## 3. 证据指针（实际存在 + 关键值核对）

| 新证据指针 | 存在 | 关键值 / 核对结论 |
|---|---|---|
| `AD/landing/GL_B/WP04/GL_B_WP04_WIRE_CONTRACT.md`；`GL_B_WP04_WIRE_CLOSEOUT.md`；`ledger.json` | ✅ | 契约 §2/§3/§4 与 closeout §1/§2 一致；`wire_wave.status=group_closeout_done_channel_A`；R1 closed；R2 provenance 已对账（历史版本） |
| `AD/landing/GL_B/WP04/wire/verify/VERIFY_WP04_WIRE.md`；`verify/artifacts_independent/result.json`；`verify/evidence/{probe_wire_run_leaf2,hsg_regression_run_leaf2,verify_independent_run,r1_recheck_run}/**` | ✅ | 独立 4/4 PASS；recall 1e4/1e5=1.0；delete/oversize/bridge-down/消融全绿；HSG 12 passed；R1 6/6 RED 自复现；**当前桥指纹漂移已在报告 §6 标注** |
| 产品代码（只读静态核对） | ✅ | `u0_anchor_d2.py` SHA256 `58ED069B…`（与 closeout 一致）；`u0_hsg_signal.py` `25AFFF4D…`（一致）；`u0_http_bridge.py` `15C12BD5…`（**≠** closeout `C056AE61…`）；接线符号均在：`:573 _get_anchor_d2`、`:596 _consume_governance_event`、`:619 _governance_consumer_loop`、`:6547 set_wired(True)`、`:4920 payload["anchorD2"]` |
| `AD/landing/GL_A/WP06/PRODUCTION_RESULTS.md`；`GL_A_WP06_STATUS.md`；`GROUP_CONTRACT_PRODUCTION.md` | ✅ | 1e4 lazy→ok 0.4767s；1e5 1.729771s；resume 0.506396s / 10/10；half 90000 not_ready；f38 103/37；checks 54/54；machinery 6/6；红先证 4/4 |
| `AD/landing/GL_A/WP06/production/evidence_20261116/f40_canonical_20261116T070232Z/summary.json` | ✅ | run `20261116T070233Z_26004`；PASS=2 / FAIL=0；wall 9.3s + 10.852s；whole 20.17s；`orphans=[]` |
| `AD/landing/GL_A/WP06/production/evidence_20261116/independent_verify_20261116T065926Z/{VERIFY_REPORT.md,verify_summary.json}` | ✅ | 独立 1e5 **2.289093s**；lazy **0.5787s**；resume **0.612s**；half **90000**；f38 `103 passed, 37 subtests passed`；54/54；machinery ok |
| 产品代码（只读静态核对） | ✅ | `runtime.py` `read_sharded_entries:2427` 惰性 `start_sharded_baseline(resume=True)` 且 `fallback_used=False`；`start_sharded_baseline:2318`；`sharding.py` mtime 2026-11-15 23:31:58（未改） |
| `AD/landing/GL_C/WP08/{P0_THREE_RED.md,B_HOM_01_WIRING.md,ledger.json}` | ✅ | A-C02 / B-REC-01 / B-HOM-01 修复与三态；`runtime.checkpoint()` 首行 `gate=self.closure_gate()`（`runtime.py:1119`）；`compat.py:81 _closure_policy` / `:371 closure_preflight`；`lock.py` `_result`（`:146/251/264/274/400`）；`reconcile_walk:2491` |
| `AD/impl/wp08/p0/wire/evidence_f40_run4/summary.json`；`evidence_f40_reg_f38/summary.json`；`LEAF_W_SMOKE_RESULT_reg_f38.json` | ✅ | run4 = 9 PASS / 1 FAIL（`test_a_rto` RTO p50，`test_cui_anti_disaster.py:600`，D-T4）；专用 f38 批 = PASS 1（23.604s）；`LEAF_W_SMOKE_RESULT_reg_f38` 如实记录 `1 failed, 102 passed, 37 subtests` |
| `AD/scenarios/RUN_REPORT.md`；`AD/scenarios/evidence/RUNNER_ROLLUP.json`；`AD/scenarios/evidence/rerun_20261116/{ac02,rec01,hom01,verify_all}/**` | ✅ | current-per-case **PASS=20 / FAIL=0 / UNDECIDABLE=1（A-B07）**；历史 24/2/2；A-B07 reason `bridge_disconnect_not_runnable_headless`；B-COL-02 1e5 **6.239s**；9 件套 + `orphans=0` |
| `AD/scenarios/A/SCENARIOS.md`；`AD/scenarios/B/SCENARIOS.md` | ✅ | A/B 场景清单存在（RUN_REPORT 记 A 52 案 / B 40 案收集）；P0 21 案执行 |
| `mdlt/RUN_20261116T092540Z/WAIVER.md`；`RESULT.md`；`evidence/mdlt_min_result.json`；`evidence/independent/independent_verdict.json` | ✅ | 最小 MDLT **PASS**；session `ses_e1c4c84a7ffeqpslt3t3LpdYFO`；`deepseek-v4-flash` / `Cherry-deepseek`；+24 SSE / +6 accepted；attempt1 `UNDECIDABLE`；独立复算 PASS（纠错 needle 173225） |
| `AD/mdlt/READINESS.md`；`readiness.json` | ✅ | 就绪/前置口径记录（与本轮 dev-58 co-tenant 运行一致；不替代 MDLT 结果） |
| `public/schema/anchor/**`（只读） | ✅ | 12 文件：`signal` / `shard_manifest` / `pending_candidate` / `injection_segment` / `inconsistency` / `change_record` / `anchor_scope` / `anchor_record` / `anchor_header` / `anchor_evidence` / `anchor_adapter.interface` + `CHANGELOG.md` |
| 四锚 | ✅ | `spec.md:482/484/486/487`；`topology.md:487/503`；`tasks.md:59-64/186/221-248`；`checklist.md:45/46/47/49/50/§9.3`；`note.md §13` 最新状态（§2 首屏滞后） |

---

## 4. 四锚 / 状态漂移摘要

- **C-AD-19：四锚一致，判据 PASS**（spec:487 / topology:487,503 / tasks:62,186 / checklist:49）。不承诺真实并发多写者。
- **C-AD-14：checklist:45 已按产品 I/O 记 PASS**，与人类 2026-11-15 裁决一致；`tasks.md:63/160` 的「during 未冻结」为历史文本（未回填）；CPU-spin 残差需 `[V]` 接受。
- **C-AD-16：仍 PARTIAL**（4/8 producer）；checklist 仍写「未测」= 双向漂移（既低估 WP-08 已观测事实，也未写 PASS）。
- **C-AD-18 / G-7**：非 ready 已达成（`degraded` + `CUI-E-213`），但 `root_pointer.stale=null`；checklist 仍「未测（G-7 未验证）」。
- **BLK-6 仍在**，并新增 WP-04 桥指纹与 WP-08 台账矛盾（§2.3）。

---

## 5. 是否可交 LAND-GN004 / 人类 `[V]`

**可以交 LAND-GN004 与人类 `[V]` 作「落地包审查 / 裁决」；不可交「全包已闭合」。**

建议顺序：**先做 BLK-6 纯文档同步（不改产品判据/数字）→ LAND-GN004 审查本轮新证据 → 人类 `[V]`**。

### 5.1 最终 `[V]` 需明确接受 / 裁决的项（选择题）

1. **C-AD-14 口径**：(A) 接受 `during = 产品 I/O`（ratio 0.93–1.07）并接受 CPU-spin 2.06–2.64 残差；(B) 要求 CPU-bound 下 ratio ≤2.0 才闭合。
2. **规模**：(A) 接受 1e4/1e5 为本轮闭合规模、1e6 记残差；(B) 要求 WP-06/08/09 补 1e6 后再判。
3. **WP-04 端到端口径**：(A) 接受「消费函数体级」（D2/HSG 真实；U1 `feed_kernel_event` 打桩、SSE 闭环静态）；(B) 要求动态 SSE→队列→线程全链路后再判。
4. **WP-04 当前桥指纹**：(A) 接受对 `15C12BD5…`（17:43）的静态接线复核；(B) 要求在 `15C12BD5…` 上复跑动态证据后再判。
5. **WP-06 生产接线**：(A) 接受 `read_sharded_entries()` 为生产消费入口（HTM1 真实链路止于出口）；(B) 要求接通 HTM1 真实调用方 / 补 1e6。
6. **WP-08 C-AD-16**：(A) 接受 4/8 producer 的 PARTIAL（其余状态设计保留）；(B) 要求 8 态全部有 producer 才闭合。
7. **G-7 / C-AD-18**：(A) 接受「非 ready + `CUI-E-213`」即满足；(B) 要求 `root_pointer.stale` 显式字段（runtime 接线）。
8. **GC keep-roots**：(A) 接受新 retention 语义（未保留旧 root 可失 blob）；(B) 要求保留旧 root 兼容期。
9. **R4 跨片 2PC**：(A) 接受为残差；(B) 要求修复后再判。
10. **WP-09 判据**：(A) 接受 1e4 median ≤50 + 0.40ms 余量 + 1/6 样本 >50（按人类已裁 median）；(B) 要求 max/p95 或更大余量。
11. **WP-05 / WP-07 闭合基础**：(A) 接受「叶级 + 通道 A + 独立核验 + GN-004 CAUTION-PASS」；(B) 要求 1e6 / 真实并发多写者后再闭合。
12. **通道 B**：(A) 接受「最小 MDLT PASS + 全 UI 组（B-UI-01..05）留待后续」；(B) 要求全 UI 组与 WP-04/06 专属 MDLT 后再 `[V]`。
13. **WP-08 B-HOM F40 D-T4 flake**：(A) 接受专用 f38 PASS + 已知负载敏感为测试缺陷；(B) 要求补一次全绿批次。
14. **BLK-6 文档漂移**：(A) 要求 `[V]` 前完成 checklist / tasks / ledger / CLOSEOUT / note 首屏同步；(B) 接受当前口径并在 `[V]` 记录。
15. **WP-02 持久化口径**：(A) 接受持久化口径闭合、Δ100 F 字面红转 WP-09；(B) 要求 WP-09 字面 ≤50 才闭合。
16. **1e8**：(A) 接受「本机不可达」为诚实边界；(B) 要求外部语料/分布式再判。

### 5.2 我的建议

- **LAND-GN004 现在可以接**：新证据链（WP-04 wire / WP-06 production / P0 / 场景 / MDLT）已齐九件套与独立核验；但 GN-004 尚未审这些新证据，建议以本轮更新为输入单开一轮。
- **人类 `[V]` 建议在 LAND-GN004 + BLK-6 文档同步后**：否则人类会在「checklist 未测 / ledger 说 BLOCKED / CLOSEOUT 说未闭合 / tasks 说已落地」的多套口径中签收。
- **不建议**将本轮写成「全包闭合」：BLK-3/4/5/6/7/8/9 仍开放。

---

## 6. 实际写过路径 / 未做事项

**本叶写（仅此两路径）**：
- `test_reports/f37/drift/anchor-discovery/land/verify/LAND_VERIFY_UPDATE.md`
- `test_reports/f37/drift/anchor-discovery/land/verify/LAND_VERIFY_UPDATE.json`

**未写**：`public/**`、`.trae/**`、`.eureka/**`、`.anchors/**`、`current-note.md`、根 `AGENTS.md`、产品代码/测试/组包/证据文件、`mdlt/**`。

**未执行**：未跑 1e6 / dev / live / F40 / 探针复跑；未重启共享核/桥；未 pip；未弹窗；未杀进程；未复算任何 1e4/1e5 数字（采信既有证据 + 指针/哈希/符号静态核对）。

**核验口径声明**：本文件是**独立汇总更新核验**（只读 + 指针核对 + 组包/四锚/证据交叉比对 + 产品指纹/符号静态复核），不替代 LAND-GN004 的独立审查，也不替代人类 `[V]`。
