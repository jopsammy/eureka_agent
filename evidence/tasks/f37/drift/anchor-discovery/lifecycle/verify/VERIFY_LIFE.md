# L7 独立核验报告 · f37 锚点发现生命周期与鲁棒性方案

- 日期：2026-11-13
- 角色：**L7 叶（只读独立核验）**，独立闭合
- 核验对象：`lifecycle-plan.md`（GL-LIFE 整合）+ `GL_LIFE_GROUP_CONTRACT.md` + L1–L5 草案/证据 + 关键 CUI/桥/Homura 代码
- 性质：**只读核验，不写产品代码、不改主方案/草案/证据/报告**；只写 `lifecycle/verify/**`
- 方法：显式加载 `G0-zero-mask-meta-discipline-ritual` + `popper-sword-coding`，按六步执行；不采信 GL-LIFE/L1–L5 自述，PASS 必须有独立证据（代码行 / 复跑输出 / 复算数字）
- 复跑入口：`test_reports/_harness/test_entry_adapter.py`（F40 唯一入口，代码级时间墙 + 无窗）

> **结论先行（只给核验结论，不宣称闭合）**：方案在**代码事实、灾难矩阵、降级 Homura、人工/迁移/净化、对账预算、多写者**六个面上基本扎实，且 L5 三个 FAIL 经本次独立复跑全部重现；但作为**可冻结设计**仍有 **4 个 MISMATCH + 6 个 GAP**，其中「状态机迁移执行层缺失」「REBUILDING 部分影响闭合 vs I-4」「torn_tail 语义前后不一致」是进入执行批前必须先修的三个前置项。**当前状态：可交付人类裁决的设计输入，不可直接作为冻结设计进入执行批。**

---

## 0. 核验范围与独立证据基线

### 0.1 已独立读原文

- 主方案：`.trae/specs/f37-anchor-discovery/lifecycle-plan.md`（全文 777 行）
- 组级契约：`lifecycle/GL_LIFE_GROUP_CONTRACT.md`（全文）
- 草案：`L1_lifecycle-core.md`、`L2_disaster-degrade.md`、`L3_human-purify.md`、`L4_reconcile-multi.md`、`L5_evidence-summary.md`
- 证据：`evidence/L5_EVIDENCE.md`、`result_matrix.json`、`results/*.json`、`_lib_l5.py`、`probe_root_mismatch.py`、`probe_cas_missing.py`
- 代码：`cui/adapters/sqlite/storage.py`、`cui/core/journal.py`、`cui/core/runtime.py`、`cui/core/checkpoint.py`、`cui/root/tree.py`、`cui/api.py`、`cui/lock.py`、`cui/migration.py`、`u0_hsg_signal.py`、`u0_governance_consumer.py`、`u0_http_bridge.py`、`Homura_prompt.md`、原型 `gap/wp4_source/rdcw_watcher.py`

### 0.2 独立复跑（经 F40 适配器，写入 `verify/runs/**`）

| 案 | 复跑判定 | 关键观测（本次新产出） | 适配器证据 |
|---|---|---|---|
| `root_mismatch` | **FAIL**（重现） | ROOT 32B 指针翻转 1B 后 `state=ready, reasons=[], verify.ok=True`；节点篡改/内容漂移均显式失败 | `runs/root_mismatch/**`，orphans=[] |
| `cas_missing` | **FAIL**（重现） | blob 缺失时 `cas.get→CUI-E-202`，但 `runtime.verify()` 仍 `ok=True, checked=3` 且 entries 列全 | `runs/cas_missing/**`，orphans=[] |
| `checkpoint_bad` | **FAIL**（重现） | ghost root 重开 `state=ready, revert_enabled=True`；registry 删除后 `seq 2→0`、新 checkpoint 从 1 重来 | `runs/checkpoint_bad/**`，orphans=[] |

复跑命令（原文）：

```text
python test_reports/_harness/test_entry_adapter.py \
  --script .../probe_root_mismatch.py --script-arg --results-dir --script-arg .../verify/runs/root_mismatch/probe_results --case-id root_mismatch \
  --script .../probe_cas_missing.py   --script-arg --results-dir --script-arg .../verify/runs/cas_missing/probe_results   --case-id cas_missing \
  --script .../probe_checkpoint_bad.py --script-arg --results-dir --script-arg .../verify/runs/checkpoint_bad/probe_results --case-id checkpoint_bad \
  --evidence-dir .../verify/runs --case-timeout-s 120 --whole-timeout-s 120 --stall-s 30 --no-window --parallel 1
```

复跑结果：`run_id=20261113T031505Z_41712`，`counts={FAIL:3}`，`total_wall=12.103s`，三案 `orphans=[]`，preflight `avail≈13.1GB`，`cmd.json` `creationflags=134217728 (0x08000000 = CREATE_NO_WINDOW)`。三次观测与 L5 原 `results/*.json` **逐字段一致**。

---

## A. 状态机核验

### A1 · 40 条合法迁移：完整、无重复、无遗漏 — **PASS**

独立枚举 8 态 × 7 目标 = 56 有序对，主方案 §2.2 与 L1 §1.4（T01–T40）逐态计数一致：

| from | 合法目标数 | L1 编号 |
|---|---:|---|
| INITIALIZING | 6 | T01–T06 |
| FRESH | 6 | T07–T12 |
| STALE | 4 | T13–T16 |
| DEGRADED | 6 | T17–T22 |
| UNKNOWN | 5 | T23–T27 |
| REBUILDING | 6 | T28–T33 |
| QUARANTINED | 3 | T34–T36 |
| DRAINING | 4 | T37–T40 |
| **合计** | **40** | — |

56 − 40 = 16，非法数正确；40 条无重复（同一 from 下目标不重复）、无自环。**PASS**。

### A2 · 16 条非法迁移的显式枚举 — **GAP（轻）**

16 条非法有序对复算为：`I→R`、`F→I`、`S→F`、`S→D`、`S→I`、`D→I`、`U→F`、`U→S`、`R→I`、`Q→F`、`Q→D`、`Q→S`、`Q→U`、`DR→F`、`DR→S`、`DR→Q`。

- L1 §1.5 把它们分散在「条件子例」（如 `INITIALIZING→FRESH 当且仅当任一片非 complete`）+「显式 pair」+「其余未列出…共 16 组」三类中；「其余」行实际只列 10 条却写「共 16 组」，**措辞与计数不符**（其余应为 10，另 6 条在显式行）。
- 主方案 §2.2 **只给合法目标表，完全没有列 16 条非法对**；§2.2 的「表外迁移一律拒绝」只是规则，不是逐条清单。

⇒ 「40 合法 + 16 非法」的**数字成立**，但「16 条全部逐条列出」在整合层不成立。建议补一张干净的 16 行非法表（from→to / 禁止理由 / 守卫）。

### A3 · 非法迁移的守卫是否真的能阻止 — **GAP（前置）**

主方案 §2.2 与 L1 §1.8 的 `classify(s)` 是**无状态函数**（只读输入字段，不读当前 state）。因此它会计算表外目标：

- 当前 `STALE`，落后消除、对账覆盖、根一致 → `classify` 返回 `FRESH`，即计算 `STALE→FRESH`（表外）；
- 当前 `DRAINING`，drain 完成且其余正常 → `classify` 返回 `FRESH`，即 `DRAINING→FRESH`（表外）；
- 当前 `DEGRADED`（因 `lock_state=read_only`），锁释放但源未升级 → `classify` 返回 `FRESH`，即 `DEGRADED→FRESH`（表外，且违反「须源升级+全覆盖对账」）。

方案只说「以白名单表驱动，表外即拒」（I-9），但**没有规定 classify 目标与白名单冲突时的处置**（保持原态？报错？强制插入中间态？）。守卫因此只存在于文字，缺少可执行执行层。**必须在 LIFE-02 明确「迁移执行器」：`(current_state, classify(inputs))` 不在白名单 → 保持 current + 写 `state_reason=transition_blocked`，或强制走 `REBUILDING` 中间态。**

### A4 · I-1..I-10 是否每条都有可机判检测 — **GAP**

| 不变量 | 可机判性 | 结论 |
|---|---|---|
| I-1 INITIALIZING≠FRESH | 需 `shard_status`；产品无 per-shard manifest（F-5） | 设计可判，**产品当前不可判** |
| I-2 watcher-only 永不 FRESH | `source_kind` + state 可判 | PASS |
| I-3 QUARANTINED 不进闭合 | preflight 状态可判 | PASS |
| I-4 只有 FRESH 可影响闭合 | 需每条 claim 盖「来源 state」；方案未定义该字段/盖章点 | **声明了但当前不可判** |
| I-5 无静默降级 | `state_reason/state_since/evidence_ref` 可判 | PASS |
| I-6 代际单调/根不复用 | generation/root 可判 | PASS |
| I-7 超时/未就绪≠空 | 依赖 `not_ready` 契约；产品无（F-5/F-8） | **产品当前不可判** |
| I-8 同代根唯一 | generation/root 可判 | PASS |
| I-9 白名单 | 需 A3 的迁移执行器 | 规则可判，执行层缺失 |
| I-10 隔离不自动解除 | `authorized_by` 可判 | PASS |

⇒ I-4、I-7、I-1 的片级部分属「声明了但当前无法判」。其中 **I-4 是设计缺口**（需定义 claim 级 `source_state` 字段或注入段状态盖章），不只是产品未实现。

### A5 · 机判顺序是否导致错判（尤其「落后且 watcher-only」） — **MISMATCH（前置）**

- 顺序本身（损坏→drain→rebaseline→无源→无索引→片不全→落后→降级→FRESH）与 L1 §1.8 一致；L1 已正确指出「落后必须排在结构性降级之前」，否则会把「落后且 watcher-only」错判为 DEGRADED。**这一点 PASS**。
- 但该顺序与迁移白名单**自相矛盾**：`STALE`（因落后）→ 落后消除后 `classify=FRESH`，而白名单明确 `STALE→FRESH` 非法（L1 §1.5）；且 `STALE→DEGRADED` 也非法，导致「落后且 watcher-only」在 rebaseline 后无法落到 DEGRADED（只能经 `STALE→REBUILDING→DEGRADED`，但 classify 不会自动插入 REBUILDING）。**这是 A3 同一根因在顺序语义上的表现，判 MISMATCH。**

### A6 · 「允许影响闭合」与注入行为是否自洽 — **MISMATCH（前置）**

- §2.1 注入行为：FRESH=`allow`、QUARANTINED=`deny`、REBUILDING=`annotate`+仅 complete 片 —— 与 §2.1「允许影响闭合」列基本自洽。
- **但**：§2.1 `REBUILDING` 行写「允许影响闭合？**部分**（仅 complete 片）」，而不变量 **I-4 写「只有 FRESH 可影响闭合」**，§3.3 闭合 preflight 也写「拿不到 FRESH 证据则显式拒绝」。三者直接冲突。
- 若「部分」指 complete 片 claim 可作闭合证据，则 I-4 必须放宽；若 I-4 为准，则 §2.1 应改为「否」。**必须二选一并统一到 I-4/§3.3/§11.1。**

---

## B. 灾难 / 降级核验

### B1 · 8 类灾难是否都有「检测→隔离→来源→状态→验收→回退」 — **PASS（L2）／GAP（轻，整合层列缺）**

- L2 §1.4 的 D1–D8 **每一类都有七字段**（状态/触发/机制/用户可见/恢复/验收/回退），并额外给「检测观测面/隔离/来源优先级」。7/7 字段在 D1–D8 均出现 → **PASS**。
- 但主方案 §5.1 的灾难矩阵只有「检测首查 / 第一隔离 / 恢复来源 / 目标状态 / 自动？」五列，**没有验收/回退列**；读者若只看整合层会误以为缺项。建议在 §5.1 加「验收判据 / 回退」两列或显式指向 L2 §1.4。

### B2 · 主方案关键断言 vs 代码事实 — **PASS（6/6 独立确认）**

| 断言 | 代码事实 | 判定 |
|---|---|---|
| sqlite `synchronous=FULL` | `cui/adapters/sqlite/storage.py:106-107` 确有 `PRAGMA synchronous=FULL` | PASS |
| journal 单帧上限 1MB | `cui/core/journal.py:25` `DEFAULT_MAX_FRAME_BYTES=1_048_576`；`:71-73` 超限抛 `CUI-E-204` | PASS |
| ROOT 只校验长度、不比对摘要 | `runtime.py:691-695` 健康门仅 `len(raw_root)!=32`；`storage.py:300-307` 只校验 32 字节；`api.py:444-453` publisher 根取自 registry 而非 ROOT | PASS |
| `verify()` 不校验 CAS 内容可达 | `runtime.py:1297-1335` 只做 entry hash vs 工作区文件；`tree.py:1076-1169` 校验节点可达但**不遍历 content blob** | PASS |
| registry 丢失不回退 journal、seq 归零 | `api.py:419-425` registry 为空即 `return`（不 load journal）；`storage.py:259-265` 新 checkpoint `max(seq)+1` → 首次必为 1 | PASS（复跑重现 seq 2→0→新 1） |
| `count==0` 溢出被当正常 | 原型 `gap/wp4_source/rdcw_watcher.py:199-207`：仅 `ERROR_INSUFFICIENT_BUFFER` 计 overflow，`count.value>0` 才 parse，`count==0` 静默继续 | PASS |

补充：产品 CUI 全目录 `integrity_check/quick_check` 命中 **0**（与 L2 F-6 一致）；`migration.py:192-199,241,291` 确实 `apply=True → CUI-E-400`。

### B3 · L5 三项 FAIL 归因是否成立 — **PASS（归因成立，3/3 复跑重现）**

- root 指针篡改：`api.py:444-453` 用 registry root 恢复 publisher，健康门只看 ROOT 长度 → 1B 篡改后 ready + verify ok。复跑观测 `state=ready, verify.ok=True`。**成立。**
- CAS blob 缺失：`runtime.verify()` 只比 entry hash 与工作区文件，不读 CAS blob → blob 缺失仍 ok。复跑观测 `cas.get→CUI-E-202` 但 `verify.ok=True, entries=[a0,a1,a2]`。**成立。**
- ghost checkpoint + registry 丢失：`api.py` 直接把 registry 的 `root` 设为 publisher 根，不校验可解析；registry 空则提前 return → seq 归零。复跑观测 `state=ready, revert_enabled=True` 与 `seq 2→0, new_checkpoint_seq=1`。**成立。**

### B4 · 独立复跑 ≥2 条 — **PASS（实际复跑 3 条）**

见 §0.2。三案均 `FAIL`、观测逐字段一致、`orphans=[]`、无窗（`creationflags=0x08000000`）、总墙 12.103s < 120s、avail≈13.1GB。**不是采信 L5 自述，是本次新产出。**

### B5 · 降级 Homura：直写路径与「不得 task 直拉」 — **PASS**

- 三条直写路径全部确认：
  1. `_write_checkpoint_anchor` 直接 `os.makedirs + open(path,"w")`：`u0_governance_consumer.py:651-719`（写盘在 `:714-718`）；
  2. spawn 失败兜底调用它：`:1010-1020`（`:1020` 调用）；
  3. `homura_mode=="direct"` 直接调用：`:3416-3417`。
- 「不得 task 直拉」引用准确：`Homura_prompt.md:18` 原文「本代理经治理上交通道被拉起……**不得经 `task` 直拉**」。
- 结论：主方案 §6.5 P-1 与 L2 F-8 对现状违规的描述**准确**，不是虚构。

### B6 · pending 队列容量/过期/幂等/冲突 — **GAP**

主方案 §6.4 与 L2 §2.5 的容量（4096/32MB、软 512、T1 24h、T2 7d、硬 TTL 30d）、重试（1s/5s/30s/2m/10m、8 次、jitter）、批量（≤50、在飞≤4）、冲突（同 anchor_id 异 body_hash → ESCALATED）**自洽**。但有三处漏洞：

1. **幂等键含 `path` 与「path 是元数据」矛盾**：§6.4 幂等键 = `sha256(anchor_id|path|body_hash|extractor_version|claim_type|generation)`；而 §7.1 A3/§7.4 明确「anchor_id 是身份、path 是元数据，rename 不改 generation/body_hash」。一次 rename 会改变幂等键 → 同一 claim 可能被当成新候选二次正式化。建议键去掉 `path`，或加 rename-aware 归并。
2. **`closure_relevant` 无机判定义**：方案只说该字段决定闭合是否可继续（HB-3/HD-3），但**谁、按什么规则设置**未定义。若闭合开始后新发现的候选被默认标 `false`，就会「closure-relevant 假绿」。需定义「候选 anchor_id ∈ 当前闭合引用集」的机判规则与重算时机。
3. **HD-2「候选 100% 入 pending」与「队列满停止接收」张力**：cap 满时显式拒绝新候选（HB-6）意味着无法 100% 入队。需明确溢出去向（落盘溢出区/阻断发现/审计丢弃），否则 HD-2 与 HB-6 不可同时成立。

---

## C. 人工 / 迁移 / 净化 / 对账 / 多写者核验

### C1 · 人工/迁移 A1–A8 覆盖 — **PASS**

L3 §1.1 的 A1–A8 与主方案 §7.1 逐项对应，均给七字段；覆盖任务要求的全部人工/迁移场景（任意路径手写、迁移/复制、rename/move/delete、无 header、未知/多 scope、重复 id、generation/supersedes、隔离区进出）。**PASS**。

### C2 · provenance 分级与 id 裁决顺序自洽 — **PASS**

- L3 §1.2 的 declared/imported/inferred/legacy/unknown 五级与「能否闭合」正交，且建议独立 `origin` 字段而非扩 `provenance` 枚举（避免 L-01/s0601 连锁），与主方案 §7.2/Q6 一致。
- L3 §1.4 的 8 步 id 裁决顺序（身份聚合→幂等→世代前进→I6 唯一→同代异内容→跨 scope→权威只标来源→隔离升级）自洽，且明确「时间戳不作为裁决」。**PASS**。

### C3 · rename 语义 vs `cui/root/tree.py` 现状 — **GAP**

- 现状 `tree.apply` 的 `kind` 仅接受 `unlink/symlink/add/change`（`tree.py:788-824`），**无 `rename`**；`_pair_renames` 只在 diff 里产 `rename_hint`（`tree.py:1027-1067`），且要求 content+size 全同。独立 grep `"rename"` 在 `tree.apply` 区段命中 0。
- L3 §1.1 A3 **正确登记了「现状无 rename」**；但**主方案 §7.4 把 rename 当一等语义直接写进设计，未携带「需扩展 tree.apply」这一实现依赖**。不是设计错误（属新增能力），但执行批若按主方案直接调用 rename 会 `CUI-E-100 invalid delta kind`。建议在主方案 §7.4/LIFE-07 明确「新增 `rename` delta kind 或由桥拆成 tombstone+add 两阶段」。

### C4 · 净化协调「不全局暂停」+「防半成品」+ 二次校验 + skill 交接 — **PASS**

- 主方案 §8.3 / L3 §2.3 明确按 scope/path 租约局部隔离、注入用 last-good、无 last-good 则不注入（宁缺勿假），**不全局暂停**。
- §8.4 二次校验五条（计数守恒 / 未改 shard 根不变 / ≥10 组抽样 / 路由真断链=0 / 注入 dry-run 差异仅限预期 path）均可机判（抽样类可用脚本，grep 双证）。
- §8.2 / L3 §2.2 与 `anchor-purification` skill 的 8 个交接环节完整；命名漂移 `X1-anchor-purification` 已登记（Homura_prompt.md:38）。**PASS**（抽样项建议补机器可判脚本）。

### C5 · 对账预算/限速/让路/游标/五值状态机 + 四判据 + anti-explosion — **PASS**

- 预算：20k files / 64MiB / 15–20s 每片、300s 每轮；限速 1,000 files/s + 4MiB/s；与 L4 §3.2/3.3 逐项一致。
- 让路四判据：`preempt p95≤50ms` ∧ `injection p95 ratio≤2.0` ∧ `slice≤20s` ∧ `RSS<1GB`，四项同时成立才可声明；缺一 → UNDECIDABLE。**可机判**（需实现探针）。
- 游标 `cui.reconcile.cursor/1` 字段完整、原子发布、只推进 `q_effect`。
- 五值状态机 IDLE/RUNNING/PAUSED/BUDGET_EXHAUSTED/FAILED 的迁移表（L4 §3.8）无未定义迁移；PAUSED 重启不装 IDLE。
- anti-explosion 七条 E1–E7 覆盖热路径 O(N)、注入 k、无界集合、无界循环、分页/流式、RSS、可分片。**PASS**。

### C6 · 多写者：矩阵/决策树/七场景/静默丢写零容忍 — **PASS（含一处口径注解）**

- L4 §4.1 能力矩阵、§4.2 争用决策树、§4.3 七场景与主方案 §10.1–10.3 一致；wp6 实测（两写者 20/20、naive RMW final=1）作为正向/反例基线。
- 「静默丢写零容忍」判据 `accepted == applied + explicitly_rejected` 成立；但**幂等重复提交的计数口径未定义**：若 idempotent 重放计入 accepted 却不计入 applied，等式会误报。建议明确「accepted 仅计新写；idempotent 重复单列，不计入等式」。**PASS（口径注解）**。

### C7 · 可观测性：8 态 + 对账 5 态覆盖 — **MISMATCH**

- 对账 5 态（IDLE/RUNNING/PAUSED/BUDGET_EXHAUSTED/FAILED）在 §11.1 与 L4 §5.6 均覆盖。**PASS**。
- **发现侧 8 态未全覆盖**：主方案 §11.1 与 L4 §5.6 的表**缺 `INITIALIZING` 与 `DRAINING`**（只有 FRESH/STALE/DEGRADED/UNKNOWN/REBUILDING/QUARANTINED + FAILED/只读）。而 §2.1/L1 §1.3 明确这两态有用户文案与注入行为。**必须补两行**，否则「状态×指标×文案×注入」表不满足 8 态全覆盖。

### C8 · healthz 是否 O(1) — **PASS（含 IO 措辞注解）**

- `runtime.py:725-741` `healthz()` 只读内存状态，无扫描，O(1)。**PASS**。
- 但当前 `healthz()` 会调 `report_health → _health_gates_ok → storage.read_root()`（一次 DB 查询），与主方案 §11.2「禁扫描/IO」的措辞有轻微出入；仍是 O(1)，建议把「禁 IO」改为「禁全表扫描/全量 verify，允许 O(1) 元数据读」。

---

## D. 交叉一致性

### D1 · 主方案 vs L1–L4：数字/状态名/阈值/来源优先级 — **PASS**

逐项比对一致：

| 项 | 主方案 | L1–L4 | 结论 |
|---|---|---|---|
| 状态数与合法迁移 | 8 态 / 40 | L1 8 态 / T01–T40 | 一致 |
| 对账预算 | 20k/64MiB/15–20s/300s | L4 同 | 一致 |
| 限速 | 1,000 files/s、4MiB/s | L4 同 | 一致 |
| pending 容量/过期 | 4096/32MB、512、24h、7d、30d | L2 同 | 一致 |
| 重试/批量 | 1s/5s/30s/2m/10m×8、≤50、在飞≤4 | L2 同 | 一致 |
| 来源优先级 | 按对象分轴（历史 journal→…；当前真值 fs 第 1） | L2 §1.2 同 | 一致 |
| 净化批上限 | ≤500/≤256MB/≤5min | L3 同 | 一致 |
| 多写者 | 单写者 + BEGIN IMMEDIATE/busy_timeout | L4 同 | 一致 |

### D2 · 主方案内部：torn_tail 语义前后不一致 — **MISMATCH（前置）**

- §2.2 机判顺序首条「**损坏 → QUARANTINED**」；L1 §1.2/I-1 把 `journal_chain=torn` 直接归 QUARANTINED。
- 但 §5.1 D2 写「torn→DEGRADED→复核→原态；corrupt→QUARANTINED」，L2 §0.2 更明确建议把 `journal_chain` 拆为 `ok|torn_tail|corrupt`，**torn_tail（仅尾部）自动截断恢复、不得隔离整个代际**。
- 同一份主方案 §2.2 与 §5.1 对「torn」的处理相反（QUARANTINED vs DEGRADED）。执行批若照 §2.2 实现，会把一次崩溃尾部撕裂误判为整代隔离，与 L2 的红先证/F-4 修复目标冲突。**必须把 §2.2 首条改为「corrupt → QUARANTINED；torn_tail → DEGRADED（截断复核）」并与 §5.1 对齐。**

### D3 · 任务要求的 10 类生命周期场景是否全覆盖 — **UNDECIDABLE（清单级）／PASS（域级）**

- 在 `.trae/specs/f37-anchor-discovery/**` 与 `lifecycle/**` 中检索「10 类/十类/10类」，**只有 GL 契约 §0/§4 的引用，没有任何锚点逐项枚举这 10 类**。
- 按方案结构可辨识 10 个域：①状态机 ②初始化/冷启动 ③增量扳机 ④灾难恢复 ⑤降级 Homura ⑥人工/迁移 ⑦净化 ⑧对账/预算 ⑨多写者 ⑩可观测性/边界；这 10 个域在 L1–L4 + 主方案均有覆盖，且多数有七字段。
- ⇒ **域级 PASS；清单级 UNDECIDABLE**（无权威清单可做 1:1 核对）。建议 GL-LIFE 在组契约中显式列出 10 类名称，供后续核验可复算。

### D4 · 是否有「把 BLOCKED/UNDECIDABLE 写成 PASS」或「不可测写成绿」 — **GAP**

总体诚实：`reader_not_ready` 正确标 UNDECIDABLE；产品未实现项（分片 manifest、integrity_check、USN、持久 pending）均标 BLOCKED/UNDECIDABLE；1e6/1e7/1e8 明确区分实测/外推/不可达。**没有发现把 BLOCKED/UNDECIDABLE 直接写成产品 PASS 的痕迹。**

但存在一处**证据叙事过强**：

- L5 摘要与主方案 §13.1 称「**8/8 判据有区分力（redfirst discriminating）**」、L5_EVIDENCE.md:26 写「8/8 案 judge_discriminating=true（每个判据都能在反事实上抛 AssertionError，**非恒真**）」。
- 独立复算 `results/*.json`：`judge_discriminating=True` 为 8/8（该字段定义 = 全部 `red_ok`），但更严格的 `redfirst_all_non_tautological` 仅 **6/8**——`root_mismatch`、`checkpoint_bad` 为 `False`（其绿色侧 `green_ok=False`，因产品红）。
- 按 AGENTS §4.13「RED + GREEN 同时成立方判判据非恒真」，这 2 案的「非恒真」**未被证明**；把它们写成「每个判据都非恒真」属方法学过强表述。产品红结论仍由观测直接成立（state=ready / verify ok 等），不受影响；但证据叙事应改为「8/8 red-only 有区分力；6/8 两跑非恒真；2 案因产品红未取得绿色侧」。

---

## E. 逐项统计

| 判定 | 数量 | 条目 |
|---|---:|---|
| **PASS** | 13 | A1、B1、B2、B3、B4、B5、C1、C2、C4、C5、C6、C8、D1 |
| **MISMATCH** | 4 | A5、A6、C7、D2 |
| **GAP** | 6 | A2、A3、A4、B6、C3、D4 |
| **UNDECIDABLE** | 1 | D3 |
| **合计** | **24** | — |

> 口径：B1 的「整合层矩阵缺验收/回退列」作为轻注释并入 PASS；C6 的幂等计数口径作为注解并入 PASS；A4 内部 I-4/I-7 为「声明但当前不可判」，整体判 GAP。

---

## F. 关键 MISMATCH / GAP 清单（含证据与建议修正）

| # | 类型 | 问题 | 证据 | 建议修正 |
|---|---|---|---|---|
| 1 | **MISMATCH（前置）** | 无状态 `classify()` 会算出表外迁移（STALE→FRESH、DRAINING→FRESH、DEGRADED→FRESH 无源升级），方案未定义冲突处置 | 主方案 §2.2；L1 §1.8:262-294；L1 §1.5:156-158 | 增加「迁移执行器」：`(current, classify)` 非白名单 → 保持 current + `transition_blocked`，或强制经 REBUILDING |
| 2 | **MISMATCH（前置）** | REBUILDING「部分可影响闭合」与 I-4「只有 FRESH 可影响闭合」冲突 | 主方案 §2.1:78 vs §2.3:108；§3.3:150 | 二选一：要么 I-4 放宽为「FRESH 或 REBUILDING 的 complete 片」，要么 §2.1 改「否」 |
| 3 | **MISMATCH（前置）** | §2.2「损坏→QUARANTINED」与 §5.1 D2/L2「torn_tail→DEGRADED」相反 | 主方案 §2.2:99 vs §5.1:197；L2 §0.2:29 | §2.2 首条拆为 corrupt→QUARANTINED / torn_tail→DEGRADED |
| 4 | **MISMATCH** | 可观测性表缺 INITIALIZING、DRAINING 两态 | 主方案 §11.1:530-542；L4 §5.6:516-528；对照 §2.1/L1 §1.3 | 补两行（指标/文案/注入行为） |
| 5 | **GAP** | 16 条非法迁移未逐条列出；L1 §1.5「其余…共16组」实际列 10 条 | L1 §1.5:167；主方案 §2.2 无非法表 | 补 16 行非法表 |
| 6 | **GAP** | I-4 无 claim 级来源状态盖章点；I-7/I-1 依赖未实现的 not_ready/manifest | 主方案 §2.3:108-111；L2 F-5/F-8 | 定义 `claim.source_state` 或注入段状态戳；明确 I-7 落地依赖 |
| 7 | **GAP（前置）** | rename 一等语义无 `tree.apply` 支撑（现状仅 add/change/unlink/symlink） | `tree.py:788-824`；grep `"rename"` 命中 0；L3 A3 已注 | 主方案 §7.4/LIFE-07 明确新增 delta kind 或桥拆两阶段 |
| 8 | **GAP** | pending 幂等键含 `path`，与「path 是元数据」矛盾；rename 破坏幂等 | 主方案 §6.4:295；§7.1 A3/§7.4 | 幂等键去 `path` 或加 rename-aware 归并 |
| 9 | **GAP** | `closure_relevant` 无机判定义 → 假绿风险 | 主方案 §6.3:289；L2 §2.3:494；HB-3/HD-3 | 定义「候选 anchor_id ∈ 当前闭合引用集」并规定重算时机 |
| 10 | **GAP** | HD-2「100% 入 pending」与「队列满停止接收」张力 | 主方案 §6.6:314；L2 HB-6/§2.5.2 | 明确溢出去向（溢出区/阻断发现/审计丢弃） |
| 11 | **GAP** | L5「8/8 判据非恒真」过强；严格两跑仅 6/8 | `results/root_mismatch.json`、`checkpoint_bad.json` `redfirst_all_non_tautological=False`；L5_EVIDENCE.md:26 | 改为「8/8 red-only；6/8 两跑非恒真；2 案因产品红未得绿色侧」 |
| 12 | **GAP（执行前置）** | f37-anchor-discovery 缺 `topology.md/tasks.md/checklist.md`（L3 §0.3 已诚实登记） | L3 §0.3:32-34 | 执行批前补齐四锚，否则按 rules-5 重入闸门不得开工 |

---

## G. 可交付性结论（只给核验结论，不宣称闭合）

1. **可作为「设计输入」交付人类裁决**：代码事实 6/6 准确；8 类灾难七字段完整；人工/迁移 A1–A8、净化交接、对账预算、多写者矩阵均自洽；L5 三个产品级 FAIL 经独立复跑 3/3 重现，归因成立。
2. **不可直接作为「冻结设计」进入执行批**：先修 3 个前置 MISMATCH（#1 迁移执行层、#2 REBUILDING 闭合口径、#3 torn_tail 语义），再修 #4 可观测性缺态与 #5–#12 的 GAP。否则执行批会出现「迁移守卫只在文字」「状态语义自相矛盾」「rename 调用即报错」「pending 幂等被 rename 破坏」等结构性问题。
3. **证据方法学**：产品红结论由本次复跑直接观测支撑，**不依赖** GL-LIFE/L5 自述；但 L5 的「8/8 非恒真」措辞需按 #11 更正，避免把「red-only 有区分力」误读为「两跑非恒真」。
4. **本核验不宣称闭合**：D3（10 类清单）仍 UNDECIDABLE；I-4/I-7 的产品可判性依赖未实现能力；执行批四锚缺失。

---

## H. 写面自证（只读核验）

- **已写（唯一）**：
  - `test_reports/f37/drift/anchor-discovery/lifecycle/verify/VERIFY_LIFE.md`（本文件）
  - `test_reports/f37/drift/anchor-discovery/lifecycle/verify/result.json`
  - `test_reports/f37/drift/anchor-discovery/lifecycle/verify/runs/**`（F40 九件套 + probe_results）
- **未写**：主方案 `lifecycle-plan.md`、组契约、`drafts/**`、`evidence/**`、`report_lifecycle/**`、`public/**`、`.eureka/**`、`.anchors/**`、`modules/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`。
- **未执行**：未启动/重启 dev/live；未触碰共享核/桥；未 pip 安装；未弹窗（复跑 `creationflags=0x08000000`）；未写产品代码。
- **复跑纪律**：经 F40 唯一入口；`case=120s`、`whole=120s`、`stall=30s`；实际总墙 12.103s；`orphans=[]`；无 `>120s` 审批需求。

---

## I. 核验限制

- 产品侧 per-shard manifest、`not_ready`、`PRAGMA integrity_check`、持久 pending 队列均**未实现**，相关判据只能对原型/设计成立，已按 BLOCKED/UNDECIDABLE 登记，未报绿。
- 1e6/1e7/1e8 构建与对账未在本核验复跑（超出单案 120s 墙），沿用 L1/L4 的实测/外推标注，本核验只核对标注诚实性，不重新实测。
- `closure_relevant`、`I-4` 来源状态盖章等属设计缺口，非本次可机测项；结论为 GAP，不是产品红/绿。
