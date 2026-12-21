# f38-b W6/W7 · 独立复核报告（独立复核叶 · 只读批判性核对）

> **角色**：独立复核叶（同一会话，独立于执行组）。**不做**实现、修复、裁定、宣称闭合。
> **对象**：`f38b_w6_trace_20261124T161218Z/`、`f38b_w7_arms_20261124T163559Z/`、`f38b_w7_faults_20261124T163455Z/`、`f38b_w7_consistency_20261124T{165017,165053}Z/`、`E3/{ARMS_ACQ_W7_REPORT,FAULT_INJECTION_W7_REPORT}.md`、`E3/FIXTURE_V4_PREREG.md`、`bench/f38b/fixture_v4.py`、`modules/模块0_核适配层/u0_cui_producer.py`、`GROUP_CONTRACT §4.1`、`E2/J_FROZEN.md`。
> **写面**：本文件（唯一）。未改 `.trae/**`、`modules/**`、`public/**`、`current-note.md`；未启实例、未碰共享核/桥、未调用 `question`。
> **claim 上限**：只判 P* 与 7 问；**不**构成 G3 / 产品结论 / 策略有效 / 九成 / causal。
> **生成时间（UTC）**：2026-11-24T16:54:38Z

---

## §0 召回记录（每节点点名；未点名 = 未召回）

> 我是谁：**独立复核叶**（同一会话，上级链指定为叶；不建代表、不主持协商、不裁定、不宣称闭合、不升格中层）。未向下委派。

| 节点 | ① M4-ringofamphoreus | ② TSL=cross-branch-coordination | ③ lelouch（G0） | 产物/证据落点 |
|---|---|---|---|---|
| N1 读入 | 叶：只读+只写自身写面 | 卡4 只读供料叶：I-1 锚点先行；无涉争面 | 叶：判闭合/接口/验收；"自算≠独立验证"⇒ 从零复算 P* | 本文件头+§1 |
| N2 复算 | 只读复算，不自闭合 | 证据带路径 | 多源核对 → 先复算再判 | §2–§4 |
| N3 四问/红线 | 给判据与三值，不裁 | 逐条判据；回溯处标"不可判定" | 结论交 group lead 复核 | §5–§6 |
| N4 收口 | 交回，不宣称 G2–G7 | I-7 各锚其锚 | 叶：交付物+证据+未闭合+回退 | §7 |

---

## §1 依据与复算方法

- `J_FROZEN.md` body sha 未复核亦不依赖；本报告结论只依赖 §4.1 度量 + W6 trace 事实。
- 复算：Python 独立读 `trace.jsonl`/`records_live_s0.jsonl` 逐窗聚合；自实现 §4.1 `d_usable`（同会话 + counted∧verified + 严格早于 + `d_w≤d`）在 **W6 real** 上按 **(session,window,seq)** 注入（因 real `step.seq` 是**会话内**、非全局唯一）；静态计算 v3 无成功写窗贡献；核 `fixture_v4.py` 划分/拟合代码；读 `u0_cui_producer.py` argparse 与 `CheckpointProducer(` 构造；读 6 类 `inject_report.json`。

---

## §2 对命题 P* 的判定：**不成立**（关键推理方向被颠倒）

P* 由四段组成，逐段复算：

| 段 | 声明 | 我的复算 | 成立? |
|---|---|---|---|
| (a) W6 real「0 个无成功写窗」 | 0 | **used 窗（rounds1–6=12 + smoke4=13）确实 0 个零写窗**（每窗 6 或 8 个成功写）；但**全部原始 W6 run（含被弃 smoke，14 窗）有 1 个零写窗**（`smoke/sid_daf308df870b`：2 tools、0 写） | **基本成立（限定 used 窗）** |
| (b) 因此 S0 coverage **饱和=1.0** | 1.0 | **0.0000**（d∈{1,2,5,10}，69 次内部灾点试验；A=0 恒成立） | **不成立（相反）** |
| (c) 因此 oracle 严格优于 S0 **不可达** | 不可达 | oracle coverage=**0.8116** > S0=**0** ⇒ oracle 严格优于 S0 **trivially 可达** | **不成立（相反）** |
| (d) W4/v3 区分力来自「无成功写窗」 | 是 | v3：原布局 S0 d1=0.2857/d≥2=0.7143；**把无成功写窗设为成功**后 S0 d1=**0.7143**/d≥2=**0.7143** ⇒ 无成功写窗**只影响 d=1**；**d≥2 的残余 headroom（5/7→1 差 2/7）来自「首窗灾点（无更早同会话窗）」**，与无成功写无关 | **不成立（归因错误/不完整）** |

**最有说服力的单条复算证据**：W6 real 每个会话**恰 1 个 window**（14 会话 14 窗，`windows-per-session={1:14}`；manifest `windows=13=sessions=13`）。S0 的 checkpoint = 该窗 **最后一个 seq**（如 round1 `sid_aadab…` 记录 `step.seq=18`，窗 seq 4..18）。在 §4.1「严格早于」下，窗内任何灾点（seq≤18）都不满足 `(wi,seq_r) < (w_f,seq_f)`（18<18 或 18>fault 均假），且无「更早的同会话窗口」（只有 1 窗）⇒ **S0 coverage 恒 = 0**；oracle（每步全密度）仍有预灾步 ⇒ oracle≈0.81。故 **S0 非饱和=1.0，而是 0**；**oracle 严格优于 S0 在真实 single-turn 数据上反而最易成立**。

> 结论：**P\* 不成立**。真正与 P* 相反的图景是：「real W6 = 单回合会话（1 窗/会话）⇒ S0（仅窗末打点）无任何 intra-turn 可用安全点 ⇒ S0=0；oracle 轻易严格优于 S0」。P* 的「S0 饱和 1.0 ⇒ oracle>S0 不可达」在 §4.1 严格早于 + 1 窗/会话下**无法成立**（唯一能让 S0=1.0 的情形是「灾点在窗末之后且同会话」——single-turn 下不存在）。**另：W7-D 一致性门本身从未计算 coverage@loss（SUMMARY 明确 `outcome ablation = NOT_RUN`）**，故 P* 的「S0=1.0」没有任何计算产物支撑，是未经检验的断言。

---

## §3 七问结论

**Q1｜"0 个无成功写窗口"是否成立** — **used 窗成立、全域不成立（附范围）。** rounds1–6=12 窗 + smoke4=13 窗，**每窗成功写=6 或 8（0 个零写窗）**；但**全部原始 W6 trace（含被弃初始 `smoke`）=14 窗，有 1 个零写窗**（`smoke/sid_daf308df870b`，2 tools / 0 写 / seq5..8），manifest `sample_counts` 已将其排除（successful_writes=82 不含它）。执行组称 0 是"按 included runs 计"，**范围一说即清楚**。**三值：基本成立（限定 included 13 窗；含被弃 smoke 则 1 零写窗）。**

**Q2｜S0 coverage 是否饱和** — **不饱和，=0.0。** 自实现 §4.1，在 W6 real 逐窗内部灾点上：d=1/2/5/10 全部 **S0 coverage=0.0000（A=0，69/69 试验）**，oracle=0.8116。与 W7-D「报告值」**无从对比——W7-D 根本没算 coverage@loss（NOT_RUN）**。差异来源概念上 = **1 窗/会话 + 严格早于** 使 S0 点永不早于窗内灾点。**三值：不成立（S0≠1.0，实为 0）。**

**Q3｜W4/v3 headroom 是否来自「无成功写窗」** — **仅部分（d=1），主体不来自它。** v3 无成功写窗 4/10（A w2,A w4,B w2,B w5）；静态设它们为成功写：S0 d1 由 0.2857→**0.7143**（改变）、**d≥2 仍 0.7143（不变）**。d≥2 的 headroom（2/7 个 inject A=0：seq3=A w1、seq23=B w1，均**首窗**）来自「首窗内灾点（无更早同会话窗）」，与无成功写无关。**三值：部分不成立（原命题把 headroom 归因于无成功写窗，实为 predominantly 首窗机制）。**

**Q4｜校准/检验划分是否无泄漏** — **无泄漏。** `fixture_v4.py`：`CALIB_ROUNDS=(1,2,3,4)`、`HOLDOUT_ROUNDS=(5,6)`；`split_windows()` 用 `w["round"] in CALIB_ROUNDS/HOLDOUT_ROUNDS`；`fit_params(calib)` **只吃 calib**，holdout 仅用于后续分布比对、**从不入拟合**。划分/生成器（mtime 16:35:32 / prereg md 16:36:39）**早于** 实跑（fixture_v4_single.jsonl 16:50:17）；prereg body sha 复算=`fa78dd94…3827`==声明==生成器常量。**三值：成立（三方一致，先冻划分后拟合/跑）。**

**Q5｜6 类故障注入是否真的发生** — **6/6 真实，各有独立可验证痕迹。** crash：5/5，`guard/child pid` 真死、`death_wall`、`alive_after=false`、`port 24817 FREE`、`health=ERR:URLError`、relaunch PASS；write_interrupt：5/5，`worker_pid`、半写 131072B/目标 2097152B（ratio 0.0625）、sha≠全长；storage_window：5/5，`before sha≠after sha`（size 260 同）、`corrupted_window_index=0`、span 8B；silent_corruption：5/5，`sha_changed=true, verify_detected=false`（同尺寸篡改、系统 verify 只看 exists∧size>0）；event_loss：5/5，`rows 19→16`、dropped seq、gaps；total_loss：5/5，`before 5 文件/8236B → after exists:false`、`fail_closed=true`。**无"只写报告、未见效果"类。** 边界：均为**私面/私数据副本 + 记录级模型**（crash 打私桥 child 非 kernel；storage 打 window_store 副本非核 DB），非产品、非真实 journal 撕裂（报告 §5 已诚实登记）。**三值：逐类全部成立（注入真实发生）。**

**Q6｜real S2/S3 "BLOCKED(real_arm_not_wired)" 是否如实** — **属实。** `u0_cui_producer.py` argparse **无 `--arm`**（我给的全部 add_argument 无 arm/strategy；`--arm S2 --k 1` → `rc=2 unrecognized arguments`，见 `w7_probe_summary.arm_arg_attempt`）；`CheckpointProducer(...)` 构造**未传 arm**（读回 `arm={S0,enabled:false}`）；`cui/producer.py` 仅 ctor 传参、不读 env/config。`after_mismatch:write` 有实证：`s2_probe/producer_snapshot.json` `frames=47`、`published=0`、`history=[{skipped,session.idle,degraded:["after_mismatch:write"]}]`、`tool_events_since_cp=0`。**判定：两因叠加——(i) 接线缺失（可修：加 `--arm` 透传，小改）；(ii) producer 的 before/after 重建 vs prokaryon post-exec 写语义不兼容（after_mismatch，**需设计改动**，非仅加参数）。** 故 `real_arm_not_wired` 标签**基本如实**，但把 after_mismatch 也统称"not wired"略简化（它是语义不兼容）。**三值：如实（附"接线+不兼容"两因说明）。**

**Q7｜最重要剩余风险 + 自欺点** — 见 §6。

---

## §4 关键复算表

| 项 | 执行组/文档声明 | 我的复算 | 一致 |
|---|---|---|---|
| W6 used 窗零成功写数（rounds1–6=12 / +smoke4=13） | 0 | **0**（每窗 6 或 8 成功写） | ✔ |
| W6 全部原始 run（含被弃 smoke，14 窗）零写窗 | （声明 0，未含弃跑） | **1**（smoke sid_daf3：0 写/2 tools） | 范围差 |
| windows/session | 1（prereg 明写） | **1/1（14 会话全 1 窗）** | ✔ |
| **W6 real S0 coverage@loss** | **（P\*称 1.0；W7-D 未算=NOT_RUN）** | **0.0000（d=1/2/5/10，69 试验，A=0）** | **✗ 相反** |
| W6 real oracle coverage@loss | （≥S0） | **0.8116**（>S0=0） | oracle 严格优于 S0 |
| v3 S0 d1 / d≥2 | 0.2857 / 0.7143 | 0.2857 / 0.7143 | ✔ |
| v3「无成功写窗→成功写」后 S0 d1 / d≥2 | — | **0.7143 / 0.7143**（d1 变、d≥2 不变） | 证 d≥2 非无成功写驱动 |
| fixture_v4 划分泄漏 | 无 | **fit 仅读 CALIB_ROUNDS(1–4)，holdout(5–6) 不入拟合** | ✔ |
| fixture_v4 prereg body sha | fa78dd94…3827 | fa78dd94…3827（==生成器常量） | ✔ |
| 6 类注入 | 6/6 PASS | 6/6 有独立痕迹（pid死/sha变/行减/目录空/半写/坏窗） | ✔ |
| S2/S3 BLOCKED | real_arm_not_wired | 无 --arm(rc2)+arm=S0 硬编码+after_mismatch:write | ✔ |

> W7-D 一致性门：G3_status=**UNDECIDABLE**（分布 n_real=4<n_min；ranking/effect=real 仅 S0 无 S2/S3；failure_mode=W7-B 未对齐 holdout；validity=real 无 oracle/random）。此四值判断**诚实且与证据一致**（我核对 gate json 各维 reason 成立）。

---

## §5 红线/诚实性抽查（W7 报告自述）

- 探针/采集均经唯一入口适配器、`mdlt_gate=off`、标"非 MDLT 正式证据"——**属实**（W7 faults 各 class `adapter/*/summary.json` 存在）。
- 产品默认保持 `S0/off`、未改产品源码/契约/config——W7-A report §4 有读回 + wr它清单；`u0_cui_producer`/`cui` 默认确为 S0/off（我读到 argparse 无 arm、构造不传 arm）。
- 未把 probe-scale 说成生产、未宣称 G3/九成/causal——W7 各报告**均显式 NOT_RUN**，且 ARMS_ACQ/FAULT 报告标题均标"非 G3/非 CUI/非 causal"。**诚实。**

---

## §6 Q7｜最重要剩余风险 + 最可能自欺

**最重要剩余风险：执行组可能据【P\*（不成立）】得出"G3 的 oracle 严格优于 S0 在真实数据上结构性不可满足 ⇒ 应改判据/口径"，从而放松或废弃一个在真实数据上其实【轻松可满足】的判据。**
- 真实图景（本报告复算）：W6 real = **单回合会话（1 窗/会话）**，S0 仅在窗末打点 ⇒ 对任何 intra-turn 灾点 **S0 coverage=0**，oracle≈0.81 ⇒ **oracle 严格优于 S0 是 trivially 可达**，不是"不可达"。真正的阻塞是 (i) real 只接了 S0、S2/S3 未接线（W7-A BLOCKED），(ii) real 没有 oracle/random（它们只是 synthetic），故 G3「四维」因**缺 real 多臂/缺 holdout 对齐**而 UNDECIDABLE——**这是"缺真实数据/缺接线"，不是"S0 饱和导致判据不可满足"**。

**最可能自欺之处：把 W4/v3 的 headroom 归因于「无成功写窗」（真实 W6 恰好缺这个特征），却忽略真正主因——「首窗/无更早同会话窗」机制；而 W6 real（1 窗/会话）恰恰是该机制的极端。** 结果：用「real 无无成功写窗」推出「real 无 headroom / S0 饱和」，方向整整颠倒（real 是 headroom 最大的一档，S0=0）。次之：W7-D 从未计算 coverage@loss 却让"P\*"以"已结论"语气传播；以及 `tools/窗=7` 实为「6 真 tool + 1 idle 事件」。

---

## §7 三值交接

- **(1) 过程**：N1 读入（W6 trace/records、W7-A/B/C/D 报告、gate、fixture_v4、u0_cui_producer、inject reports）→ N2 从零聚合 W6 逐窗成功写 + 自实现 §4.1 在 real 上算 S0/oracle coverage + v3 无成功写窗静态贡献 → N3 fixture_v4 划分/拟合/ sha + 6 类注入 + producer argparse/构造/after_mismatch 核对 → N4 成文。
- **(2) 交接状态**：**P\* = 不成立**（S0 非饱和=1.0，实为 0；oracle 严格优于 S0 可达；headroom 归因错误）。Q1 基本成立（限定 used 窗）；Q2 不成立；Q3 部分不成立；Q4 成立；Q5 6/6 成立；Q6 如实（附两因）；Q7 见 §6。**本叶不宣称 G2–G7 / 全局闭合。**
- **(3) 结果**：见 §2–§6。报告唯一写面 = 本文件。
