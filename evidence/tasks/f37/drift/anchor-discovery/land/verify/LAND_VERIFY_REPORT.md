# LAND-VERIFY · f37 Homura's Gun 落地全包独立核验（只读汇总）

- 日期：2026-11-16
- 角色：LAND-VERIFY 独立汇总核验叶（`general`；只读；不重跑重活）
- 核验根：`test_reports/f37/drift/anchor-discovery/`（下称 `AD/`）
- 边界：只读产品 / 契约 / 组包 / 四锚；只写 `AD/land/verify/**`。**未跑 1e6 / dev / live / F40**，未重启核/桥，未 pip，未弹窗；本报告为**指针级核验 + 1e4/1e5 证据采信**，不是复跑。
- 元纪律：已加载 `G0-zero-mask-meta-discipline-ritual`（lelouch / Zero）并按**叶**角色读 `references/leaf.md`；本闭合要求独立核验（不采信实现叶自述），故**未再下派子代理**，由本叶亲自只读收口；本报告不是实现方自审。

---

## 0. 结论先行

**可交 LAND-GN004 / 人类 `[V]` 作「落地包审查与裁决」，但不可作为「全包闭合」交付。**

- **无 HARD 假闭合**：WP-03 GN-004 round 7 = PASS；WP-05 R5 / WP-06 / WP-07 R4 / WP-08 R2 / WP-09 R3 = CAUTION-PASS（HARD=0 / SOFT_BLOCK=0）。
- **`BLOCKED` / `UNDECIDABLE` 未被写成 PASS**：C-AD-14 = `UNDECIDABLE(during_def / scope)`；通道 B = `BLOCKED(no_dev_live_boundary)`；WP-04 整体未闭合；WP-05/06/07/08/09 `can_close=false`。
- **C-AD-19 四锚一致**（spec / topology / tasks / checklist），判据 PASS，闭合待人类 `[V]`。
- **C-AD-14 仍为 provisional**：产品原语已接线并实测，但 `during` 定义未冻结；四项「同时成立」不成立。
- **[V] 前必须清掉「状态锚点 / 台账」漂移**（checklist 多行仍「未测」、WP-08 ledger 自相矛盾、tasks §3.2 落地台账未回填、WP-02 CLOSEOUT 未回填裁决），否则人类签收会被误导（GN-004 WP-08 R2 O-1/O-7、WP-06 O-1、WP-05 O-R5-2、WP-07 O-R4-2、WP-09 O-6 已分别指出）。

---

## 1. 全包状态表（WP-02..09 + C-AD-19/14）

| WP | 组包/四锚判定 | 关键实测（已核指针） | 我的核验判定 |
|---|---|---|---|
| **WP-02** | **已闭合（仅持久化口径）**（note §7 / tasks L57/L87 裁决；端到端 Δ100 红转 WP-09） | 1e4 **13.15s**（L4 14.38s）≤30s；读回 N/N；崩溃 0 丢失；Δ100 storage **30–38ms**≤50；Δ100 字面 **531.6ms** >50 → WP-09 | **闭合（限持久化口径）**；`CLOSEOUT.md` 仍写「未闭合/待裁决」= 文档漂移（未回填 11-13 裁决） |
| **WP-03** | **已闭合（Stage 2: Δ≤8.0ms 让步）**；Stage 1 5ms = 历史 FAIL | `gate_stage2_quiet2_runs.json`：D1 **207.211** / D2 **289.98** / per-shard **25.992** / cold **48.801** / G-9 0.0%；Stage 2 median **5.831**、run-max **7.312**；Stage 1 G-5=false | **闭合（Stage 2）**；运行包线 = CPU-quiet；旧 200MB/5ms 保留为历史，未写成达标 |
| **WP-04** | **通道 A PASS（WP-04 scoped）；通道 B BLOCKED；整体未闭合** | recall **1.0（42/42）**；delete 无残留；>4KB `oversize_blind+DEGRADED`；`disk_reads=0`；独立 B1–B9 PASS；`u0_anchor_d2.py` SHA256 `A8F3ADD3…C97FF` | **未闭合**（R-WP04-V6 桥未接线；GAP-D1/D2；通道 B） |
| **WP-05** | **R5 CAUTION-PASS；O-1 PASS**；`can_close_wp05=false` | strict **40/40**；B-1 独立 26/26；O-1 独立 **67 checks**；1e4 **10000/10000**；f38 **103/37**；46 tests | **未闭合**（整体闭合待 GN-004 全量 + 人类 `[V]`）；O-R5-1..4 观察项 |
| **WP-06** | **实现 + 独立核验 + GN-004 CAUTION-PASS**；整体未闭合 | 1e4 **0.284648s**；1e5 **1.529614s**（三跑 1.53/1.65/1.78，均≤5）；resume **3/3、9/9**；final=unique=**10000**、dup=0；f38 103/37；独立 **59/59** | **未闭合**（无生产接线、无通道 B；C-AD-17 仅 1e5）；checklist C-AD-7/10/17 仍「未测」= 漂移 |
| **WP-07** | **C-AD-15 PASS；C-AD-19 PASS（判据）；R4 CAUTION-PASS**；整体未闭合 | C-AD-19：GREEN **40**（seed **41**）/ RED **21** / CONTROL **41** / BUSY；1e4 **10000/10001**；root 与 replay 逐字一致 | **未闭合**（不承诺真实并发多写者；R4 跨片 2PC；C-AD-19 文本/证据列仍有缩写观察） |
| **WP-08** | **GN-004 R2 CAUTION-PASS**；GC / pack / fs **PASS**；WM 双投影对账 PASS；**C-AD-14 UNDECIDABLE**；整体未闭合 | preempt p95 **0.62/0.685ms**；slice **24.5–27.61ms**（10k files / 20.56MB）；RSS **82–102MB**；ratio I/O **0.79–1.12**、CPU-spin **2.06–3.84**；GC red→green；pack 13→1；fs `CUI-E-506` | **未闭合**（C-AD-14 during 未冻结；C-AD-16 8 态 PARTIAL；G-7 stale 字段；GC keep-roots；R4；O-1..O-12 中 O-1/O-5/O-6/O-7/O-10 待修） |
| **WP-09** | **GN-004 R3 CAUTION-PASS**；1e4 pack **5/5 ≤50**；`can_close_wp09=false` | 5/5 medians **38.9494 / 43.6423 / 43.5048 / 41.4107 / 49.6005**；本轮 rerun **47.5483ms**（6 轮 median；**1/6 >50**，max 51.8917）；V3 56.9–71.1 = 非产品门；f38 103/37；crash 1000/1000 | **未闭合**（0.40ms 余量；compaction 轮不在 median 门；1e5 61.28 非目标） |
| **C-AD-19** | **PASS（判据；GN-004 R4 CAUTION-PASS；待人类 `[V]`）** | 四锚一致：spec:487 / topology:487,503 / tasks:62,186 / checklist:49 | **一致，判据 PASS**；不承诺真实多写者 |
| **C-AD-14** | **UNDECIDABLE(scope / during_def)**（provisional） | 四项不同时成立：ratio 同公式可 ≤2 可 >2（I/O vs CPU-spin） | **不可判定**；不得写 PASS / FAIL |

---

## 2. Blockers（阻断「全包闭合 / 无条款签收」，不阻断「交 LAND-GN004 审查」）

| ID | Blocker | 依据 / 后果 |
|---|---|---|
| **BLK-1** | **C-AD-14 `during` 定义未冻结**（I/O-bound 单次 walk vs CPU-bound 重负载；单次 vs 连续；暖机） | GN-004 WP-08 R2 O-3/D1；四项「同时成立」不成立 ⇒ C-AD-14 只能 `UNDECIDABLE(scope)`，WP-08 不能闭合 |
| **BLK-2** | **WP-04 整体未闭合**：`R-WP04-V6` 桥接线未做（`u0_http_bridge.py` 未接入 D2）、GAP-D1/D2 跨层缺口、`C-AD-5/13` 跨 WP | `GL_B_WP04_CLOSEOUT.md` §7/§8；tasks L59 |
| **BLK-3** | **WP-08 整体未闭合**：C-AD-14 UNDECIDABLE、C-AD-16 仅 4/8 态有 producer、G-7 `root_pointer.stale=null`、GC keep-roots 语义收紧、R4 跨片 2PC 未解 | `GL_C_WP08_CLOSEOUT.md` §0/§2；GN-004 WP-08 R2 §3/§4 |
| **BLK-4** | **WP-05 / WP-06 / WP-07 / WP-09 均 `can_close=false`**：WP-05 待 GN-004 全量 + 人类；WP-06 无生产接线/C-AD-17 仅 1e5；WP-07 不承诺真实多写者；WP-09 仅 1e4 且余量 0.40ms | 各自 ledger/STATUS/RESULTS；GN-004 对应轮次 |
| **BLK-5** | **通道 B 全局 `BLOCKED(no_dev_live_boundary)`**：无任何真实 dev/live 行为链证据 | checklist §3；WP-03/04/06 组契约；其余 WP 仅「未跑 dev/live」 |
| **BLK-6** | **状态锚点 / 台账漂移**（文档可信度，非产品缺陷但必须在 `[V]` 前清）：checklist C-AD-1..18 多行仍「未测」；C-AD-14/16/18 三行仍是接线前/未测口径；tasks WP-06 行仍「待 GN-004」；tasks §3.2 落地台账仍「未启动/待回填」；WP-02 CLOSEOUT 未回填裁决；WP-08 ledger 的 `c_ad_14` / `fs_retirement` / `did_not_write` / `leaves` 与接线轮矛盾 | GN-004 WP-08 R2 O-1/O-7；WP-06 O-1；WP-05 O-R5-2；WP-07 O-R4-2；WP-09 O-6 |
| **BLK-7** | **WP-02 仅持久化口径闭合**：Δ100 端到端字面红已转 WP-09；WP-09 自身仍 `can_close=false` 且 1/6 样本 >50 | note §7 L297；tasks L57/L87；WP-09 rerun 47.5483（max 51.8917） |

---

## 3. Residuals（随闭合保留，不得写成「已解决」）

| WP | 残差（登记项） |
|---|---|
| **WP-02** | R1 sqlite `append_journal` 无 1MB 帧守卫；R2 Δ100 F 对 `before` 镜像敏感；R3 crash 上界未标定；R4 `replay_journal(0)` 瞬时物化段行；R5 单条 >256KB 未测；R6 durable truncate 未显式 fsync；R7 GAP-D1/D2 归 WP-05/08 |
| **WP-03** | R-WP03-COMPACT（墓碑 2,510 无 compaction）；R-WP03-LOAD（争用窗 8.300/8.864 >8.0，Stage 2 仅 quiet 包线）；OPEN-13/15/16；D-T1/D-T2/D-T4；R4 `router.db`↔`shard_n.db` 非原子；R3 `supersedes` 未持久化；R8 无 scope range 退化；GN-004 round 7 原始审查文件不在本证据树（仅 GATE report / ledger / CLOSEOUT 引用） |
| **WP-04** | GAP-D1（CUI 侧 op 映射）、GAP-D2（内容层 reverse / `(path,content_oid)`）、F8-G1（>4KB 无逐条 visibility）、R-WP04-V3/V4/V5、**V6 桥接线未做**；C-AD-5 子面 preflight 归 WP-08 |
| **WP-05** | O-R5-1 独立报告相对 ledger 已陈旧；O-R5-2 checklist C-AD-8/9/12 未测；O-R5-3 capture stdout 缺 expected/observed/ratio；O-R5-4 探针 RSS 断言未生效（adapter 承担）；`signal("drain")` 兼容语义变更；1e6/dev/live 未跑 |
| **WP-06** | O-5 零片 manifest 边界；O-6 half-shard 为术后构造；O-7 历史一次未加锁 37.5s；O-8 无 git 机械 diff；O-9 无生产接线 / 无通道 B；O-1 锚点未传播；1e6 未跑、C-AD-17 未按 1e6 判 |
| **WP-07** | R4 跨片 2PC 非原子；C-AD-19-NO-MW 不承诺真实并发多写者；CAD19-LEGACY（storage 反事实需 legacy 隔离）；CAD19-EVID（测试叶证据目录复用）；O-R4-1 checklist 行缩写、O-R4-2 tasks 状态滞后、O-R4-3 C-AD-15 标题未内联 scope；1e6 未跑 |
| **WP-08** | C-AD-14 during 未冻结；C-AD-16 8 态 PARTIAL/UNDECIDABLE（仅 FRESH/STALE/DEGRADED/UNKNOWN 有 producer）；G-7 `root_pointer.stale=null`（需 runtime 接线）；GC-KEEP-ROOTS（未保留旧 root 可回收）；PACK-PREV-LIVE；TOMBSTONE-NS；COMPACT-BUDGET；R4 跨片 2PC；O-2 reconcile_walk 无生产调用者/无触发接线；O-4 slice/RSS 1e4 结构性绿；O-8 GC keep-roots 需人类显式接受；O-10 「read-only」注释不准确；O-11 旧 reader v2 非真实历史产物；O-12 `CUI_TREE_PACK_COMPACT` 默认 ON 是默认行为变更；1e5 上限 |
| **WP-09** | WP09-V3-SCOPE（pack off 56.9–71.1 >50 非产品门）；WP09-COMPACT-O(N)（每 8 checkpoint 一次 O(n) compaction，801ms/537ms，median 门不覆盖）；WP09-MARGIN（最差 49.60、余量 0.40ms；rerun 1/6 >50）；1e5 Δ 61.28 非目标；R3 未独立重跑 f38/crash；tasks §3.2 台账未回填（checklist §9.3 已补行） |
| **全局** | 1e8 本机不可达（honest labeling，未写实测）；WP-06/08/09 未跑 1e6（WP-03 已跑 1e6）；旧 5ms/200MB 保留历史（Stage 2 后仍不得写「5ms 达标」）；F40 `PASS` = 脚本墙内 exit 0，不是产品 PASS |

---

## 4. 证据指针核验（实际存在 + 关键值对得上）

| 证据指针 | 存在 | 关键值 / 核对结论 |
|---|---|---|
| `AD/landing/GL_A/WP02/evidence/RESULTS.json`、`RESULTS.md`、`verify/VERIFY_REPORT.md`；`evidence/runs/20261114_wp02_{A,A2,B1,B2}`；`verify/runs/*` | ✅ | 1e4 13.1499s / L4 14.38s；Δ100 P **38.0473ms** ≤50、F **531.6346ms** >50；崩溃 1000/1000；与 CLOSEOUT 一致 |
| `AD/landing/GL_B/WP03/GATE_200MB/{GATE_200MB_REPORT.md,checklist_addendum.md,gate_proposal.json}` | ✅ | R4.2 quiet 门 + Stage 2 PASS + GN-004 round 7 引用；旧 200MB/5ms 保留 |
| `AD/impl/wp03/artifacts/gate_stage2_quiet2_runs.json` | ✅ | D1 **207.211** / D2 **289.98** / per-shard **25.992** / cold **48.801** / G-9 **0.0%**；G-5 Stage1 false；median 5.831（attempts 原始值） |
| `AD/impl/wp03/verify/VERIFY_WP03.md`、`CLOSEOUT_CONSISTENCY_R42.md`；`AD/landing/GL_B/WP03/stage2_evidence.md` | ✅ | Stage 2 收口；`stage2_evidence` 顶部已加 R4.2 覆盖注记；F1–F3 已修复；5.831 为权威（5.832 仅早期舍入） |
| `AD/impl/wp04/verify/{VERIFY_WP04.md,independent_result.json}` + `u0_anchor_d2.py` | ✅ | 3 案 PASS；独立 B1–B9 non-tautological；D2 SHA256 `A8F3ADD31EE8CFF5649C1B1DC87BB0E20B2550C2957D01312F39301AFABC97FF` 实测一致 |
| `AD/landing/GL_A/WP05/{STRICT_RESULTS.md,verify_strict/VERIFY_STRICT.md}`；`strict_evidence_*_{b1,o1}{,_independent,_final}` | ✅ | strict 40/40、B-1 26/26、O-1 67 checks；1e4 10000/10000；f38 103/37；`can_close_wp05=false` |
| `AD/gn004/WP05_R5/GN004_WP05_R5_REVIEW.md` | ✅ | CAUTION-PASS；HARD=0 / SOFT_BLOCK=0；O-1 PASS；46 tests / 1e4 / f38 独立复得 |
| `AD/impl/wp06/artifacts/summary.json`；`AD/impl/wp06/verify/independent.json` | ✅ | 1e4 **0.284648s**；1e5 **1.529614s**；rows 10000/100000；resume final 10000；p95_ratio **1.5853**；independent 59 pass / 0 fail；closures closed |
| `AD/gn004/WP06/GN004_WP06_REVIEW.md` + `evidence_f40/gn004_wp06/summary.json` | ✅ | CAUTION-PASS；HARD=0 / SOFT_BLOCK=0；9 观察项（O-1 checklist 漂移/O-2 API 登记已处理等） |
| `AD/impl/wp07/cad19/results_{GREEN_EMPTY,GREEN_SEED,RED_OLD,CONTROL_RELOAD,BUSY,SCALE_1E4}.json`；`evidence_f40/run_all_final` | ✅ | GREEN 40/40、seed 41；RED 21（rows 41）；root `sha256:2cc93339…f02900` 与 replay 一致；F40 PASS 6 |
| `AD/gn004/WP07_R4/GN004_WP07_R4_REVIEW.md` | ✅ | CAUTION-PASS；HARD=0 / SOFT_BLOCK=0；O-R4-1..3 文本级观察 |
| `AD/impl/wp08/probe/results/{CAD14_PREEMPT,CAD14_SLICE,CAD14_RATIO,CAD14_RSS,WP08_GC,WP08_PACK,WP08_FS}.json`；`verify2/results/*.json` | ✅ | preempt p95 **0.6208** / 独立 **0.685**；slice **27.61ms** / 24.50ms；RSS **102.168** / 82.31；ratio I/O 与 CPU-spin 两套；GC `CUI-E-226`→green；pack 13→3/1；fs `CUI-E-506` |
| `AD/impl/wp08/pack_fs/LEAF2_SMOKE_RESULT.json`；`impl/wp08/pack_depth/verify/independent_result.json` | ✅ | GC A.red `abort_oid=bd08d43f…` 两叶一致；pack_depth 4 medians **38.9494/43.6423/43.5048/41.4107**；CACHE_OFF 75.25；V3 56.925 |
| `AD/gn004/WP08_R2/GN004_WP08_R2_REVIEW.md` | ✅ | **CAUTION-PASS**；C-AD-14 = UNDECIDABLE(scope)；O-1..O-12 全列 |
| `AD/landing/GL_A/WP09/rerun_20261116/run2/pack_default_r3/result.json` | ✅ | `median_ms=47.5483`；max 51.8917；6 samples `[51.89,41.53,49.23,46.88,48.22,43.33]`；`f_median_le_50ms=true` |
| `AD/landing/GL_A/WP09/verify/VERIFY_REPORT_FINAL_PACK.md`、`WP09_PACK_ON_VERIFY.md`、`OB_CLOSEOUT_20261115.md` | ✅ | 5/5 median ≤50；最差 49.60；1e5 61.28 非目标；`can_close_wp09=false` |
| `AD/gn004/WP09_R3/GN004_REVIEW_R3.md` | ✅ | CAUTION-PASS；SB-B 消解；5/5 ≤50；V3/cache-off 红；台账/checklist/compaction 残差列出 |
| 四锚：`.trae/specs/f37-anchor-discovery/{spec.md:482/484/486/487,topology.md:487/503,tasks.md:57-64/186-206,checklist.md:45/47/49/50/§9.3}` | ✅ | C-AD-19 一致；C-AD-14 仍为 UNDECIDABLE；C-AD-16/18 checklist 行未同步（漂移） |

> 说明：部分组包文档中的 `impl/wp03/**`、`impl/wp07/cad19/**`、`impl/wp08/**` 是**相对 `AD/` 根**的写法；实际路径均已按根校验存在。

---

## 5. 四锚一致性 / 状态漂移

### 5.1 C-AD-19（一致，PASS 判据）

- `spec.md:487`：判据 = 顺序两实例 + 锁关闭反事实；GREEN 40/41、RED 21、CONTROL 41、第二写者 busy；不承诺真实多写者；R4 残差。
- `topology.md:487/503`：同口径，证据 `impl/wp07/cad19/**`。
- `checklist.md:49`：**PASS（判据；GN-004 R4 CAUTION-PASS；待人类 `[V]`）**。
- `tasks.md:62/186`：C-AD-19 已注册（21/40/41/busy）；待 LAND-VERIFY/LAND-GN004/人类 `[V]`。
- 唯一文本级残差：checklist 证据列/断言列仍为缩写（O-R4-1），非可解析路径；不影响数值。

### 5.2 C-AD-14（provisional，未最终确认）

- `note.md:338`：**C-AD-14 产品 I/O 暂记 provisional**；`tasks.md:63/160`：**during 未冻结**；`checklist.md:45` 仍写 `UNDECIDABLE(product_wiring)` + 接线前数值（旧标签，与 `tasks.md` 的接线后数值不一致）→ **O-1 未清**。
- GN-004 WP-08 R2：**只能 `UNDECIDABLE(scope)`**，四项「同时成立」不成立；D1 during / D2 规模 / D3 preempt 语义 / D4 G-7 stale / D5 GC keep-roots 交人类。

### 5.3 其余漂移（[V] 前应清）

1. `checklist.md:32-44`：C-AD-1..13 多行仍「未测」，而 WP-03/04/05/06/07 组包与 GN-004 已完成（O-R5-2、WP-06 O-1）。
2. `checklist.md:47/50`：C-AD-16「未测」、C-AD-18「未测（G-7 未验证）」，而 WP-08 已给 healthz PASS / 8 态 PARTIAL、G-7 非 ready 已达成。
3. `tasks.md:61`：WP-06 行仍「待 GN-004/人类」，GN-004 WP-06 已完成（CAUTION-PASS）。
4. `tasks.md:227-234`（§3.2 落地段）：仍「未启动/待回填」，未回填 WP-02..09 的 `actual_agent_id`（组 ledger 已有，但四锚台账未同步；rules-7-a §四）。
5. `WP-02/CLOSEOUT.md`：仍「未闭合（Δ100 字面红 + R1/R2 待裁决）」，未回填 11-13「持久化口径闭合、端到端红转 WP-09」裁决。
6. `WP-08/{ledger.json,RESULTS.md,CLOSEOUT.md}`：仍停在接线前——`items.c_ad_14=BLOCKED(pending_WP06)`、`fs_retirement=not_done_gate`、`did_not_write` 列出本轮**实际写过**的 `runtime.py/tree.py`、`leaves` 缺接线轮 4 个 task_id（仅在 `WIRING_ADDENDUM §5`）。GN-004 WP-08 R2 **O-1/O-7** 明确要求修正。
7. `WP-08/WP08_GC_RETENTION_FS.md §1`：仍把 `pack_fs/GC_REPRO.json` 当 RED 引用，实际该文件为 post-fix GREEN；真 RED 在 `LEAF2_SMOKE_RESULT.json#A.red`（**O-5**）。
8. `WP-08/WM_CAD14_ROUND.md §3`：仍留「有界段四项全过 → PASS」旧代理结论（**O-6**），与现行 `UNDECIDABLE` 并存。
9. `WP-08` 代码注释「reconcile_walk / iter_oids_interruptible read-only」不准确（`iter_oids_interruptible` 会 flush 节点缓冲；**O-10**）。
10. `WP-03`：GN-004 round 7 的原始审查文件不在 `AD/**` 证据树，只有 GATE report / ledger / CLOSEOUT 引用（低风险指针缺口）。
11. `WP-09`：checklist §9.3 已补 WP-09 行、ledger 已改 `3/6`/provenance/残差；但 `tasks.md §3.2` 仍未回填（O-6 部分）。

---

## 6. 无假 PASS / 诚实边界

- **通道 B**：全局 `BLOCKED(no_dev_live_boundary)`；WP-03/04/06 明确写，WP-02/05/07/08/09 仅「未跑 dev/live」，均**未写成 PASS**。
- **1e8**：WP-03 明确「本机不可达」，未写实测；checklist §7 亦禁止写 PASS。
- **1e6**：WP-06/08/09 未跑并已标注；WP-03 跑 1e6 并已标注；无「1e6 已覆盖」的越权表述。
- **旧 5ms / 200MB**：Stage 1 5ms 明确「历史 FAIL」，旧 200MB 门被 Gate 新口径（D1/D2/per-shard/raw/cold）取代并保留历史；未出现「5ms 达标」「RSS<200 达标」。
- **artifact `BLOCKED`**：WP-03 `gate_stage2_quiet2_runs.json` 的旧 `BLOCKED(load_window)` 已被 R4.2 重新判定；文档明确「旧 artifact 不得读成 PASS」。
- **F40 PASS**：多处明确「F40 PASS = 脚本墙内 exit 0，不是产品 PASS」；WP-09 rerun 的 `FAIL:1`（V3 控制）被如实披露为**非产品门**，未改写成 PASS。
- **唯一「文档口径冲突」**：WP-02 CLOSEOUT / WP-08 ledger 的陈旧状态（见 §5.3）；属**状态漂移**，不是把红写成绿，但会在人类签收时误导，故列为 BLK-6。

---

## 7. 是否可交 LAND-GN004 / 人类 `[V]`

**可以交 LAND-GN004 与人类 `[V]` 作「落地包审查 / 裁决」，但必须带上以下条件；不能交「全包已闭合」。**

**建议 `[V]` 议程（选择题，非开放填空）**：

1. **C-AD-14 during 定义**：(A) 冻结为 I/O-bound 单次/连续 `reconcile_walk`（ratio 可能 ≤2）；(B) 冻结为 CPU-bound 重负载（ratio >2 → FAIL）；(C) 保留 `UNDECIDABLE`、不设门。
2. **规模**：(A) 接受 1e4 为闭合规模、1e6 记残差；(B) 要求 1e6 满扫后再判。
3. **preempt 语义**：(A) 接受「cancel→stop」为 preempt 指标（触发器由调用方提供）；(B) 要求接入真实触发条件后再测。
4. **G-7 stale**：(A) 接受「非 ready」即满足 C-AD-18；(B) 要求 `root_pointer.stale` 显式（runtime 接线 / GL-A 令牌）。
5. **GC keep-roots**：(A) 接受新 retention 语义（未保留旧 root 可失 blob）；(B) 要求保留旧 root 语义/兼容期。
6. **WP-03 Stage 2**：(A) 接受 Stage 2（Δ≤8.0、quiet 包线）；(B) 要求继续优化至 Stage 1 5ms；(C) 接受红。
7. **WP-04 整体**：(A) 接受「通道 A scoped PASS、桥接线后续」； (B) 要求先接桥再验收。
8. **WP-05/06/07/09 闭合**：是否按「叶级 + 通道 A + 独立核验 + GN-004 CAUTION-PASS」放行，抑或要求补 1e6/生产接线/真实多写者后再闭合。
9. **通道 B**：是否接受本批全部 `BLOCKED(no_dev_live_boundary)`、留待落地后补。
10. **状态/台账清理**：是否要求先在 `[V]` 前完成 BLK-6 的 checklist/ledger/tasks 同步（GN-004 多次明确要求）。

**我的建议**：先做 BLK-6 的**纯文档同步**（不改任何产品判据/数字），再交人类 `[V]`；否则人类会在「checklist 未测 / ledger 说 BLOCKED / CLOSEOUT 说未闭合 / tasks 说已注册」的多套口径中做签收，审计可信度不足。

---

## 8. 实际写过路径 / 未做事项

**本叶写**：
- `test_reports/f37/drift/anchor-discovery/land/verify/LAND_VERIFY_REPORT.md`（本文件）
- `test_reports/f37/drift/anchor-discovery/land/verify/LAND_VERIFY_SUMMARY.json`（同结论的机读摘要）

**未写**：`public/**`、`.trae/**`、`cui/**`、`current-note.md`、根 `AGENTS.md`、任何产品/测试/证据/组包文件。

**未执行**：未跑 1e6 / dev / live / F40 / 探针复跑；未重启共享核/桥；未 pip；未弹窗；未杀任何进程；未复跑任何 1e4/1e5 数字（采信既有证据 + 指针核对）。

**核验口径声明**：本报告是**独立汇总核验**（只读 + 指针核对 + 组包/四锚/证据交叉比对），不替代 LAND-GN004 的独立审查，也不替代人类 `[V]`。
