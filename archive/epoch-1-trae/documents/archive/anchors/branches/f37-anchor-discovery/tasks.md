# f37-anchor-discovery · Tasks（执行面：批次 / [P] 组 / 三值状态 / 台账 / 顺序 / 回退点）

- 日期：2026-11-13
- 作者：PRE 批四锚叶 SPEC（general，叶角色）
- 性质：**执行面任务锚点**。PRE 批 6 案实现侧 + 独立核验 + GN-004 第三轮均通过（G-2/G-3/G-6 独立闭合，G-6 含消融）；WP-01 契约门已闭合；**落地 WP-01..09 已执行（LAND 审查完成）**；2026-11-16 LAND-GN004 R2 CAUTION-PASS；**人类 [V] 已接受（带残差）；LAND-G2 done；不可宣称全包闭合**。
- 三值状态：`已闭合` / `未闭合` / `当前不可判定`（禁止二值化；禁止把 BLOCKED/UNDECIDABLE 写成 PASS）。
- 判据映射见 `checklist.md`；结构/写面/冲突见 `topology.md`；定形见 `spec.md §13`。

---

## 0. 状态图例与纪律

| 记号 | 含义 |
|---|---|
| `已闭合` | 交付物存在 + 验收判据有独立证据 + 台账已落 |
| `未闭合` | 已开工但验收判据未满足 / 证据不足 |
| `当前不可判定` | 观测面缺失、前置未满足、或证据未落盘；**不等于失败，也不等于通过** |
| `BLOCKED(reason)` | 明确外部阻断 |
| `未开始` | 未启动（无产物） |

**纪律**：本文件不产生 PASS；任何任务闭合须由 `checklist.md` 对应行 + 证据指针支撑。
**命名域提醒**：`[P1]/[P2]/[P3]` = 并行组编号（哪些任务可同时做）；`P0..P5` = PRE 段推进波次；两者不同名域，不得混读。

---

## 1. PRE 批任务（进行中）

| ID | 批次 | [P]组 | 任务 | 依赖 | 三值状态 | 交付/证据落点 | 回退点 |
|---|---|---|---|---|---|---|---|
| PRE-T0 | P0 | — | 变更档（rules-6 先行）：`20261113_模块14_CUI鲁棒性前置批.md` | 人类授权 | **已闭合**（四章齐备 + §五 实施结果已回填；status=`已完成`） | `.trae/documents/20261113_模块14_CUI鲁棒性前置批.md` | 保持文档现状，不补造结果 |
| PRE-T1 | P1 | `[P1]` | FIX 叶：原 4 项修复（PRE-F1..F4）+ 红先证 + f38 定向回归 | PRE-T0 | **已闭合（实现侧）**（6 案 F40 `PASS` + f38 `PASS`；G-2/G-3/G-6 已独立核验闭合；GN-004 警示放行，待复核；不代表整体闭合） | `runs/20261113_prebatchFIX_g6_131948/**`、`prebatch/evidence/RESULTS.md`、`runs/20261113_f38regression_g6_132012/**` | 回滚该最小改动，保留 partial 证据 |
| PRE-T1a | P1 | `[P1]` | FIX 叶补修：G-2（registry+journal 双丢）/ G-6（registry rootless）/ G-3（`read_entries` 受 guard 读入口） | PRE-T1 | **已闭合（实现侧）**（G-2/G-6 F40 `PASS`；G-3 `read_entries` partial→`CUI-E-900`、无 checkpoint→`CUI-E-901`、complete 放行；**G-2/G-3/G-6 均已独立核验闭合（G-6 含消融）**；GN-004 警示放行，待复核） | `runs/20261113_prebatchFIX_g6_131948/{checkpoint_double_loss,checkpoint_registry_rootless,reader_not_ready}/**` + `probe_results/**`；独立 `prebatch/verify/runs/verify_independent_g6/**`、`verify_g6_special/**` | 回滚 G-2/G-6 守卫与 `read_entries`，保留 partial 证据 |
| PRE-T1b | P1 | `[P1]` | f38 定向回归（不破既有正常路径） | PRE-T1 | **已闭合**（F40 `run_id=20261113T052012Z_34552`，`103 passed, 37 subtests passed in 25.54s`；独立 `run_id=20261113T052443Z_29396`，27.73s；均 exit 0 / `orphans=[]`） | `runs/20261113_f38regression_g6_132012/**`；独立 `prebatch/verify/runs/verify_f38_g6/**` | 回滚该最小改动；不放宽断言 |
| PRE-T2 | P1 | `[P1]` | SPEC 叶（本叶）：补齐 spec/topology/tasks/checklist/note + 同步 FIX 证据 + GN-004 观察项收口 | PRE-T0、PRE-T1、既有设计基线 | **已闭合（本轮交付；复核归 PRE-T5）** | `.trae/specs/f37-anchor-discovery/**` | 用现有 spec + lifecycle-plan 重派叶 |
| PRE-T3 | P2 | — | GL-PRE 收口：整合修复摘要 + 证据索引 + 四锚校对 | PRE-T1、PRE-T2 | **已闭合（收口：组契约 + 四锚校对）** | `prebatch/GL_PRE_GROUP_CONTRACT.md` §4 + 收口包 | 回到未闭合项 |
| PRE-T4 | P3 | — | VERIFY 叶：独立核验（三轮：原 4 案 + G-2/G-3/G-6） | PRE-T3 | **已闭合（独立核验）**（6 案 `run_id=20261113T052327Z_1496`，`{PASS:6}`，`10.654s`；G-6 专项含消融；报告 `prebatch/verify/VERIFY_REPORT.md` §0–§12） | `prebatch/verify/**` | 报红 → FIX 叶同 task_id 续接 |
| PRE-T5 | P4 | — | GN-004：审四锚 + 修复证据（第三轮最终） | PRE-T4 | **已闭合（GN-004 第三轮 PASS）**（HARD=0 / SOFT_BLOCK=0；第一/二轮观察项已处置） | 组契约 §6 台账 + `ses_e2c9a4449ffegg1YHmr1rftYJ8` | 观察项未收口 → 修到复核通过 |
| PRE-T6 | P5 | — | GL-PRE 返回人类：8 项返回 + 启动 Homura's Gun 落地判定 | PRE-T5 | **已闭合（GL-PRE 已返回人类；待人类 [V]）** | 组契约 §4 清单 | — |
| **PRE-G2-CLOSEOUT** | **P5** | **—** | **主线程 G2 closeout（全局锚点同步）** | PRE-T6 | **N/A** | — | — |

### 1.1 PRE-G2-CLOSEOUT = N/A 的理由（硬边界）

- 本批硬边界：**禁写根 `current-note.md`**（本叶写边界，且组契约 §2 全批禁写）。
- 按 `rules-5 §1.4`：G2 由**主线程**在允许断面执行；本叶不代写、不代宣全局闭合。
- 故本任务标 `N/A`，并在 `note.md §2` 登记「G2 待主线程在人类 `[V]` / 交付后执行」。
- **未过 G2 不得宣称全局闭合**；本四锚只宣称「锚点齐备，待审查」。

---

## 2. 落地 WP 任务（已执行；LAND 审查完成（[V] 已接受））

> 启动前置 = `spec.md §13.0` 四道门（PRE 门 / 契约门 / 治理门 / 人类门）；**四门已开，WP-01..09 已执行**。现行状态见 §7 与 §2.27。

| ID | 批次 | [P]组 | 任务 | 依赖 | 三值状态 | 关键验收（判据 ID） |
|---|---|---|---|---|---|---|
| WP-01 | L0 | — | 契约冻结：`ChangeRecord` / `AnchorRecord` / `InjectionSegment` / `PendingCandidate` / `ShardManifest` 落 **`public/schema/anchor/`（1B 裁决）**（s0601；Geass + 人类）；F-7/F-8 已补齐（`topology.md §4/§10`） | 无 | **已闭合（契约门）**（五类落位 + 族/全局 CHANGELOG；52 案 + 双喂 + 红先证 52/52 + 族内共存 PASS；直拉 Geass；GN-004 未执行，已留痕；不置已关闭） | 合法/非法双通过双拒绝；同 fixture 双喂等价（C-AD-9 前置）；F-7/F-8 可复核 |
| WP-02 | L1 | `[P2]` | CUI 持久核：WAL+NORMAL+批 500+缓存 seq/offset；reverse 256KB 分段+清单+流式 undo | WP-01 | **已闭合（持久化口径）**（1e4 13.15s / 读回 N/N / 崩溃 PASS；Δ100 storage 30–38ms ≤50ms；端到端 322–532ms 红转 WP-09） | 1e4 baseline ≤30s、Δ100 ≤50ms、无 `CUI-E-204`、读回 N/N、崩溃恢复（C-AD-7） |
| WP-03 | L1 | `[P2]` | 分片索引 + 注入：hash/scope 分片 SQLite；O(k) 注入段；memory ≤1e5 | WP-01 | **已闭合（Stage 2: Δ≤8.0ms 让步）**（ledger=closed_stage2；D1 207.211/D2 289.98/per-shard 25.992/raw 207.54/cold 49.72/G-9 PASS；残差 COMPACT/LOAD/OPEN-13/15/16；通道 B BLOCKED；Stage 1 5ms 历史 fail；WP-07 gate allowed） | 1e6 query ≤100µs、segment k100 ≤5ms、Δ100 ≤5ms、RSS<200MB（C-AD-2/3/6） |
| WP-04 | L1 | `[P2]` | D2 边界：事件带 anchor_id/content_oid 或消费 bytes；delete before；>4KB 策略 | WP-01 | **BLK-8 PASS（`15EA17B3`；F40 4/4；独立 4/4；WP-04 区 hash 不变）** | recall=1.0；delete 消失；>4KB 显式策略（C-AD-1/5） |
| WP-05 | L2 | `[P3]` | 变更源四值：`count==0`→overflow+rebaseline；目录事件分类；周期对账；四值状态机 | WP-02/03 | **R5 CAUTION-PASS；O-1 PASS（clear-order/armed=false）；待 LAND-VERIFY/LAND-GN004/人类 [V]**（46 tests；1e4 100%；f38 103/37；独立 67） | 1e4 捕获 100%；overflow 显式；停机 STALE/DEGRADED；无静默 FRESH（C-AD-4/11） |
| WP-06 | L2 | `[P3]` | 冷启动分片：per-shard manifest、后台、resume、reader `not_ready` | WP-02/03 | **生产接线完成（runtime→sharding；1e5 1.73s/resume/not_ready；f38 103/37）；MDLT 未跑；整体未闭合**（F40 2 PASS；独立） | 1e5 baseline ≤5s；resume final/unique=N；构建期注入 <5×（C-AD-7/10） |
| WP-07 | L2 | `[P3]` | 多写者：单写者 + `BEGIN IMMEDIATE`/busy_timeout 或版本号 | WP-03 | **A-C02 fixed（lock_status.result 可读 + holder）；P0 复跑 20/0/1（A-B07 UNDECIDABLE）；C-AD-19 PASS**（C-AD-15 通道A+独立核验） | 无静默丢写；争用显式 busy；`integrity_check=ok`（C-AD-15）；C-AD-19 顺序两实例+锁关闭 |
| WP-08 | L3 | — | 对账/边界：`last_cui_seq/root` 水位；rename；>4KB；crc32c；fs 退役；**ROOT↔journal digest 交叉校验（G-7）**；**compat.verify 消费 `missing_content`（F-2）** | 全部 | **C-AD-14 product I/O PASS；P0 21 当前码 20/0/1（A-B07 UNDECIDABLE；generated_at 11:29:43；all_current_cases_from_full_run=true）；B-REC-01/B-HOM-01 PASS；closure_preflight runtime wired；MDLT PASS；BLK-9 PASS**（preempt 0.62–0.69/slice 24–27ms/RSS 82–102；ratio I/O 0.93–1.07） | 双投影可对账；rename 语义；边界显式；性能回归（C-AD-14/16）；**G-7 组合注入 ⇒ 非 ready/显式 stale（C-AD-18）；F-2 消费或标注「仓内无生产消费者」** |
| WP-09 | L1/W3 | — | **Δ100 端到端 tree/checkpoint 优化**：`cui/root/tree.py` rebuild 热路径（`runtime.py:909/928/965 → tree.py:776/843-882`）→ 1e4 Δ100 字面 ≤50ms；保持 root/崩溃/f38 回归 | WP-02 | **GN-004 R3 CAUTION-PASS；SB-B 消；1e4 pack 5/5 ≤50（38.95–49.60）；V3/cache-off 红；ledger/checklist/补偿/f38 recheck 待收；can_close=false**（1e5 61.28） | 1e4 Δ100 字面 ≤50ms；崩溃恢复/root/f38 回归无损；F40/RED（C-AD-7 扩展） |
| LAND-VERIFY | L4 | — | 独立核验（不采信实现叶自述） | WP-08 | **已完成（2026-11-16 更新；见 `land/verify/**`）** | 四值结论 + 代码事实核对 |
| LAND-GN004 | L4 | — | 治理独立审查 | LAND-VERIFY | **CAUTION-PASS（2026-11-16；1 SOFT_BLOCK C-AD-14；BLK-8 新漂移）** | 通过 / 警示放行且已处理 |
| LAND-HUMAN | L4 | — | 人类 `[V]`（价值判断：是否接受落地） | LAND-GN004 | **未开始（待人类 [V]）** | 双重闸门（GN-004 + 人类） |
| **LAND-G2** | L4 | — | 主线程 G2 closeout（允许断面执行） | LAND-HUMAN | **未开始（待主线程）** | current-note 七字段同步 |

### 2.1 WP 顺序 / 依赖 / 回退点

```
W1 WP-01 → W2 {WP-02, WP-04} → W3 {WP-03, WP-09} → W4 {WP-05, WP-07} → W5 WP-06 → W6 WP-08
```

- **关键路径（F-7 6 波 + WP-09 并入 W3）**：WP-01 → WP-02 → WP-03 → WP-05 → WP-06 → WP-08；WP-09 与 WP-03 并行，不延长波次。
- **[P] 组**：W2 = WP-02 ∥ WP-04；W3 = WP-03 ∥ WP-09（HTM1 vs CUI tree/checkpoint，写面不相交）；W4 = WP-05 ∥ WP-07；W5 = WP-06；W6 = WP-08。旧 `[P2]=WP-02∥03∥04` 与 4 波表已由 F-7 纠正（见 `topology.md §4`）。
- **回退点**：每个 WP 验收后为一个检查点；所有 P0 改动带 feature flag；`public/` 变更必须 s0601；失败回退详见 `topology.md §7`。

### 2.2 W2 结果（2026-11-13）

| WP | 结果 | 关键数据 | 残差 |
|---|---|---|---|
| WP-02 | **已闭合（持久化口径）** | 1e4 baseline 13.15s（≤30s）；读回 10000/10000；崩溃恢复 0 丢失；无 `CUI-E-204`；**Δ100 storage 30–38ms ≤50ms**；端到端 322–532ms 红转 WP-09 | R1 sqlite append 无 1MB 帧守卫；R2 Δ100 F 对 before 镜像敏感；R3 crash 上界标定；R4 replay(0) 物化；R5 >256KB 单条；R6 durable truncate fsync；R7 GAP-D1/D2 → WP-05/08 |
| WP-04 | **未闭合**（通道 A PASS；通道 B BLOCKED） | recall 1.0（42/42）；delete 无残留；>4KB `oversize_blind+DEGRADED`；disk_reads=0 | GAP-D1 → WP-02/桥；GAP-D2 → WP-02/08；GAP-A2 → WP-03；GAP-S1 → WP-05；F8-G1 回 WP-01；V6 桥接线需令牌 |

- **裁决（2026-11-13）**：WP-02 按持久化口径闭合；端到端 Δ100 红另立 **WP-09**，并入 W3 与 WP-03 并行（写面不相交，不延长波次）。
- **W2 拓扑复核**：W3 的 WP-03（GL-B）不依赖 WP-02，可先启动；GL-A 在 Δ100 裁决前不得宣称 WP-02 闭合。
  - 若裁 **storage 口径**：WP-02 可闭合，GL-A 准备 WP-05/06（待 WP-03）。
  - 若裁 **字面口径**：WP-02 需增补 `root/tree.py` 重建优化；W3 可 **WP-03 ∥ Δ100 修复**（写面不相交）。
  - 若裁 **重基线**：WP-02 按新阈值闭合；W3 只跑 WP-03。
  - 若裁 **暂停**：WP-02 保持未闭合；W3 只跑 WP-03。

### 2.3 W3 结果（2026-11-15）

| WP | 结果 | 关键数据 | 闸门包 |
|---|---|---|---|
| WP-03 | **未闭合**（独立核验推翻 Leaf-2 PASS） | query 22.3–22.7µs（≤100µs）；segment 0.317–0.331ms（≤5ms）；**Δ100 mixed 6/8 >5ms**（median 4.795–7.146，p90 5.17–27.27；body-only 2.10–2.70ms 才过）；**RSS 203–215MB >200MB**（MMR 全层 64MB）；memory/截断/not_ready/契约 PASS | D1 body≤5ms+mixed≤10ms 重标定；D2 继续优化；D3 append-only peaks-only MMR；D4 接受红；R1 peaks-only；R2 MMR 落盘；R3 重标定 210MB；R4 降 cache |
| WP-09 | **未闭合**（字面红） | **Δ100 55.4–57.9ms >50ms**（较 WP-02 322–532ms 改善 6–9×）；legacy 消融 121.8–191.2ms（RED）；checkpoint 38.11–49.45ms + ingest 13.52–16.32ms；baseline 3.14s；P 15.65ms；f38 103/37；crash 0 丢失；tree 33/33 | ① 接受 checkpoint-only/P=15.65ms 或重基线 ≤60ms；② 格式/几何优化（batch node pack / 减 shard / 压缩单 child 链 / depth-jump radix，需 s0601+人类）；③ 维持红 |

- **拓扑影响**：W4 {WP-05, WP-07} 正式验收依赖 WP-03；WP-09 与 WP-03 均未闭合前不得写成已验收。若裁「继续优化」，W4 可先做只读/schema 准备，不得正式验收；若裁「重标定/接受」，W4 可开正式验收。
- **裁决（2026-11-15）**：WP-03 = **D3+R1（peaks-only，保持 5ms/200MB）**；WP-09 = **格式/几何优化（保持 50ms）**；若涉 public 契约，回闸门包，不自行写。W4 仍暂不正式验收。

### 2.4 2026-11-15 系统崩溃与 W3 恢复纪律

- **事故**：12:52:44 异常关机（Kernel-Power 41 / 6008）；最后活动 = WP-09 `microbench` `STALL no progress`（`STALL_LIMIT_S=90s`）+ WP-03 1e6 重 I/O；五类 public schema 哈希完好；无残留 python。
- **根因边界**：并发重 I/O + 90s stall 为最高置信度根因链；事件日志不支持唯一归因。详见 `.trae/documents/20261115_模块13_W3资源事故检讨.md`。
- **修复**：新增 `test_reports/_harness/heavy_case_lock.py`（全局重活锁 + preflight：avail≥6144MB、D free≥10GB、CPU≤90%、stale 检测）；self-test **PASS**；`README §8` 已登记。
- **恢复纪律**：W3 重活**串行**；先 GL-B WP-03（1e5 迭代、1e6 单跑持锁），完成后再 GL-A WP-09（1e4；`STALL_LIMIT_S=30`）；**不得并发 1e6**；1e6 单跑，8 跑仅最终方差且持锁。
- **D3+R1 首轮（2026-11-15）**：RSS **123–132MB**（≤200）解决；**Δ100 mixed 散布池 7.46–9.98ms（>5）仍红**；连续 id 池 3.3–4.7ms 为 **D-T1 夹具局部性**，独立核验必须用散布池。
- **锁缺陷**：`run` 初版 acquire 后 preflight 把自身锁判 held → BLOCKED；已修 `preflight(allow_own_lock=True)`；self-test **8/8 PASS**（含 `run_smoke`）。
- **下一步**：GL-B L1/L2/L3（`apply_changes` 分型、cache 16/32MB、S=4/single-shard），保持 5ms/200MB；1e5 迭代、1e6 单跑持锁。
- **L1/L2/L3 结果（2026-11-15）**：RSS **126–140MB**（<200）已解；Δ mixed 散布 **8.15–10.0ms（探针 6.99）**仍红；L1 承重（1e5 3.46 vs 3.80）；**L3 S=4 覆盖下降**（62MB/片 / 16MB cache ≈26%），对随机 Δ 净负。
- **O1/O2/O3 计划**：O1 回 S=8 + 16/32MB cache；O2 批内按 `(shard, anchor_id)` 排序；O3 必要时 cache 32MB（RSS<200）；一轮后仍红 → 闸门包 O4，不得无界迭代。
- **O1+O2 结果（2026-11-15）**：S=8/16MB **RSS 227–229 / mixed 5.72–6.96**；S=8/8MB **RSS 139 / mixed 7.70**；S=4/16MB **RSS 138–140 / mixed 8.15–10.0**；**无配置同时满足 5ms/200MB**；`shrink_memory` 后 **56MB**（page cache 可回收）。O4 待裁：A 改 RSS 口径 + 继续降 Δ；B 守 raw 200 + 结构降提交；C 重标定；D 接受红/先 WP-09；E 暂停 WP-03。
- **裁决（2026-11-15，最终）**：独立 Gate 任务理解 200MB 原意并分离 **storage / per-shard / raw hot / cold working set**；**先升级质量门**（Stage 1：storage ≤210MB、per-shard ≤26MB、raw hot ≤230MB、cold ≤200MB、Δ 5ms），再测量技术降 Δ（**soft delete/tombstone + 全局 delete 预排序**）；技术不行→**Stage 2 Δ7ms**；都不行→**二次呈裁**。**8 保持 8**（1e7 才 80）；不先打宽 8。WP-09 同时启动（1e4，不跑 1e6；重活持锁）。
- **Gate R2（2026-11-15）**：OPEN-1 取 **D1=206.85**（原意；D2=292.92 另报）；OPEN-7 钉 **`delta`**（一次 TRUNCATE + ≥5 跑 median；`delta_steady` 仅诊断）；Stage 1 **D1≤215 / D2≤300 / per-shard≤27 / raw≤235 / cold≤200 / Δ5**；Stage 2 **Δ7.5**（3 跑 max 余量）；GL-B 1e5 soft mixed **7.964**；1e6 待门。
- **Gate R3.1（2026-11-15）**：OPEN-1/OPEN-7 关闭；Stage 1 **215/300/27/235/200/Δ5**；**G-9 router 直测**；soft 1e5 mixed **6.77–7.96**、delete **−59%**；Stage 2 预注册 **Δ8.0**（O-9a，2% 余量）；1e6 待测。
- **WP-09 V3（2026-11-15）**：depth0 是**阈值红**（69.06ms）非崩溃；V3 304 写，Δ **68.60/73.59**、P 32.03、f38/tree/crash PASS；仍红；下一步 batch node pack 或口径裁。
- **1e6 Gate（2026-11-15）**：G-1 **207.2/208.0**、D2 **290/294**、per-shard **26.0**、raw **207–214**、cold **49–56**、G-9 **0%** PASS；Δ soft **8.300/7.334/8.864**、off **11.948**、independent **6.580**；**Stage 1 Δ5 FAIL**；Stage 2 8.0 **borderline**（main median 8.300 vs combined 4 median 7.817）；**quiet re-run pending**。
- **WP-09 Pack（2026-11-15）**：304→2 CAS 写；best Δ **56.12**、P **25.04**、f38/tree/crash PASS；仍 >50；pack 回退/GC 红线；选项 accept P/重基线/继续/维持红。
- **安静窗 BLOCKED（2026-11-15）**：6 尝试，3 spawn build **55.6/77.8/76.6s** >35s；3 跑 load-invalid Δ **6.228/6.903/6.721** 不判门；Stage 2 **未判**；需释放主机或 delta-only 预建索引协议。
- **quiet2（2026-11-15）**：CPU quiet **12.5–19%**，build **52.7–68.7s** >35s；8 跑 mixed **median 5.832**（min 4.10/max 8.33）；D1/D2/G-9 PASS；**BLOCKED(load_window)**；35s 门贴底噪（process CPU **33.9s**；历史 25.5–34.75s）；磁盘非瓶颈（523–540MB/s）；待 gate 校准/裁决。
- **裁决（2026-11-15）**：**修订 quiet 门**（CPU pre/post <20% + build ≤70s + disk 非瓶颈；**产品门 Stage 2 8.0 不变**）；接受 8 跑 median **5.832**；**Stage 2 8.0 PASS**；Stage 1 5ms 历史 fail；WP-03 待 Gate 形式化/GL-B 收口。
- **Gate R4.2（2026-11-15）**：quiet 门修订（CPU<20% + build≤70s + disk≥500MB/s；产品门 8.0 不变）；8 跑 median **5.831**、run-max **7.312** → **Stage 2 PASS**；Stage 1 5ms 历史 fail；残差 **COMPACT/LOAD/OPEN-13/15/16**；通道 B **BLOCKED**；GL-B 收口/ledger 更新中。

### 2.5 W4 + WP-09 结果（2026-11-15）

| 节点 | 结果 | 关键数据 | 下一步 |
|---|---|---|---|
| WP-05 | **已完成（实现/独立核验）** | 四值 freshness；1e4/1e5 捕获 100%；f38 103/37；redteam 14+45 | GN-004/人类 [V] |
| WP-07 | **已完成（C-AD-15 通道 A+独立核验）** | `BEGIN IMMEDIATE`/busy_timeout + `row_version`/`expected_versions`；1e4 10000；无静默丢写/busy/integrity | **W-VERIFY-1 入 WP-08**；GN-004 |
| WP-09 | **1e4 目标达成（临界 PASS）** | Δ **36.87/45.22/34.45/39.77**；`NODE_PACK=0` 46.59；`COMPACT=0` 112.40；P 18.33；baseline 3.01；f38/tree/crash PASS；1e5 61.28 | GN-004/人类 [V]；pack prev/GC 残差 |

### 2.6 W5/W6 与 GN-004 结果（2026-11-15）

| 节点 | 结果 | 关键数据/裁决 |
|---|---|---|
| WP-05 | **GN-004 CAUTION-PASS** | 3 必改；**人类裁决**：C-AD-8/9/12 归 WP-05 四值层还是 LIFE-02 |
| WP-07 | **GN-004 CAUTION-PASS** | O-1..O-7；W-VERIFY-1 由 WP-08 修复；**人类裁决**：单写者强制 vs 多写承诺 |
| WP-09 | **GN-004 CAUTION-PASS** | OB-1 **人类裁决**：1e4 median vs max/p95；OB-2 pack default/retention；OB-3 GC（WP-08） |
| WP-06 | **实现/独立核验完成** | 1e5 1.53–1.65s；resume 3/3,9/9；f38 103/37；59/59；待 GN-004/人类 |
| WP-08 | **W-VERIFY-1 修复；G-7/F-2/rename/>4KB/crc32c** | C-AD-14 待 WP-06（已返回）；fs/8态/WM 残差 |

### 2.7 人类裁决（2026-11-15）

- **WP-05**：补 **8 态 / 40 迁移 / 16 非法 / `transition_56.json` / C-AD-8/9/12**；GL-A 补做，待 GN-004 重审。
- **WP-07**：**强制单写者（运行时锁）**；W-VERIFY-1 已修，跨片 2PC R4 仍为残差；GL-C 补做。
- **WP-09**：**1e4 用 median ≤50ms**（当前 PASS）；max/p95 样本记录不作门；1e5 61.28 留残差。
- **下一步**：GL-A WP-05 扩展 + WP-09 收口；GL-C WP-07 锁 + WP-08 C-AD-14/WM；GN-004 WP-06。

### 2.8 2026-11-15 追加裁决

- **C-AD-14**：做**产品接线**（reconcile 预算循环 + preempt 抢占点）再测；有界段预计 PASS，满扫 2.13 留压力残差。
- **WP-09**：**pack on**；retention/GC → **WP-08**。
- **下一步**：GL-C C-AD-14 接线/GC/retention/fs；GL-A WP-09 ledger + WP-06 收尾。

### 2.9 2026-11-15 C-AD-14 产品接线结果

- **C-AD-14 产品**：preempt p95 **0.62–0.69ms**；slice **24.5–27.6ms / 10k files / 20.56MB**；RSS **82–102MB**；ratio **I/O 0.93–1.07**（≤2.0），**CPU-spin 2.06–2.64**（>2.0）；**during 定义待裁**。
- **WP-08 GC/pack/fs**：`CUI-E-226` fixed；pack chain 1→13→**max3**；fs retired `CUI-E-506`；f38 103/37；F40 13/13。
- **WP-09**：pack on；retention WP-08；1e4 median PASS；1e5 61.28。

### 2.10 GN-004 R2 结果（2026-11-15）

- **WP-05**：CAUTION-PASS；8 态/40/16 PASS；台账/P2 待裁。
- **WP-07**：CAUTION-PASS；锁 PASS；C-AD-19 未注册/scope 待裁。
- **WP-08**：CAUTION-PASS；C-AD-14 during 未冻结；GC/pack/fs PASS；O-1..O-12。
- **WP-09**：CAUTION-PASS + **SOFT_BLOCK SB-B**；当前代码 pack **73.94/76.19 >50**（retention `_pack_chain_depth` O(chain)）；历史 36–45 为冻结代码；修 O(chain) 后重测。

### 2.11 WP-09 O(1) 修复（2026-11-15）

- `_pack_chain_depth` 改 **LRU depth memo**（O(1) 命中；未命中冷走一次回填整链）；`CUI_TREE_PACK_DEPTH_CACHE` 默认 on；root 编码不变（hash 不变）。
- 1e4 pack default **38.95/41.41/43.50/43.64/49.60 ≤50（5/5）**；V3（pack off）**56.9–71.1 >50**；cache off **73.5–87.5 红**。
- f38 103/37；独立 6 PASS；残差：worst **49.60**（余量 0.40ms）、compaction 单轮 **537ms** 离群、1e5 61.28、V3 scope。

### 2.12 WP-09 R3（2026-11-15）

- **GN-004 R3 CAUTION-PASS**；SB-B 消；1e4 pack 5/5 ≤50；V3/cache-off 红。
- 残差：worst 49.60；compaction 537ms；O-5 f38/crash 未独立重跑；O-6 verify 未锁；O-7/O-8 task_id；O-9 冷走；O-10 docs。
- `can_close_wp09=false`：tasks/checklist/ledger/change doc + 人类 [V] 未收。

### 2.13 2026-11-15 WP-05/WP-07 追加裁决

- **WP-05 严格全修**：`authorized_by` 必填；`DEGRADED→FRESH` 五项证据；`drain` 拒绝/精确名。
- **WP-07 C-AD-19**：顺序两实例+锁关闭；空库 **40** / seed **41**；关锁旧覆盖 **21** red；开锁 reload **40/41**；第二写者 busy；不承诺真实多写者。

### 2.14 2026-11-15 WP-05 strict / WP-07 C-AD-19 结果

- **WP-05 strict**：`authorized_by` 必填；`DEGRADED→FRESH` 五项证据；`drain` 拒绝/精确名；29 tests；1e4 100%；f38 103/37；独立 40/40；P2 0；`can_close=false`（GN-004 R3/人类）。
- **WP-07 C-AD-19**：RED **21** / GREEN **40**（seed **41**）/ busy；1e4 **10000/10001**；F40 6 PASS；注册文本；不承诺真实多写者；R4 残差；待 GN-004 R3/人类。

### 2.15 WP-05/WP-07 R3（2026-11-15）

- **WP-05 R3 CAUTION-PASS**：B-1 `QUARANTINED→INITIALIZING/DRAINING` 未授权 + `quarantine_flag` 不一致；B-2 task_id 台账；O-1..O-6。
- **WP-07 R3 CAUTION-PASS**：C-AD-19 测试 PASS（21/40/41/busy）；O-R3-1 证据指针、O-R3-2 RED 前置、O-R3-3 四锚/checklist 限定、O-R3-4 GREEN 承重、O-R3-5 组包文档、O-R3-6 读侧/顺序。

### 2.16 WP-05 O-1（2026-11-15）

- `on_repair` 先 transition 成功再清 `quarantine_flag/integrity/op`；blocked 时三者不变。
- `armed=false` 构造测试：corrupt→QUARANTINED；授权 on_repair→REBUILDING 且清标记；classify UNKNOWN 为契约前提（armed 正常时 `state==classify==target`）。
- 46 tests；1e4 100%；f38 103/37；独立 67 checks；R5 待审。

### 2.17 WP-05 R5（2026-11-15）

- **R5 CAUTION-PASS；O-1 PASS**：clear-order/armed=false 独立复得；46 tests；1e4/f38/独立 67；契约前提（armed 正常 `state==classify==target`；未 armed → UNKNOWN）。
- `can_close_wp05=false`；待 LAND-VERIFY/LAND-GN004/人类 [V]。

### 2.18 LAND-VERIFY（2026-11-15）

- **可交 LAND-GN004 / 人类 [V] 作落地包审查；不可宣称全包闭合。**
- BLK-1 C-AD-14 during；BLK-2 WP-04 桥接线；BLK-3 WP-08 C-AD-14/8态/G-7/GC/R4；BLK-4 WP-05/06/07/09 `can_close=false`；BLK-5 通道 B；BLK-6 文档漂移；BLK-7 WP-02 仅持久化/WP-09 未闭合。
- 无 HARD 假闭合；C-AD-19 四锚一致；C-AD-14 provisional。

### 2.19 2026-11-15 最终签收条件（用户裁决）

- **C-AD-14 during = 产品 I/O**（confirmed；CPU-spin 2.06–2.64 残差）。
- **WP-04 桥接线、WP-06 生产接线、WP-08 场景压测（两 subagent 发散 + 脚本）、MDLT 必须补**。
- **端到端才算闭合**；最终 = **文档同步 + LAND-GN004 + 人类 [V]**；**2026-11-16 [V] 已接受（带残差）；LAND-G2 done；current-note 已同步**。

### 2.20 端到端接线/场景/MDLT（2026-11-16）

- **WP-04**：桥接线完成（**消费函数体级端到端**；recall 1.0 1e4/1e5、delete、>4KB、桥 down；F40 4 PASS；独立 4/4；U1 stub/SSE 静态；MDLT blocked）。
- **WP-06**：生产接线完成（runtime→sharding；1e5 1.73s、resume、not_ready；f38 103/37；F40 2 PASS；独立；MDLT blocked）。
- **场景**：A 52 案 / B 40 案已收集；P0 20/10；脚本大纲；P0 headless 压测待跑。
- **MDLT**：`BLOCKED(no_dev_instance)`；桥/核/Madoka/provider 就绪；offset 57 投影但端口全 CLOSED；需 offset 58 + R1 模型 ID。

### 2.21 场景 P0（2026-11-16）

- **21 P0**：**18 PASS / 2 FAIL / 2 UNDECIDABLE**；A-C02 `lock_status.result` 空；B-REC-01 缺 `BUDGET_EXHAUSTED/coverage=partial/undecided_ranges/cursor/resume/PAUSED`；A-B07 断连/replay 面；B-HOM-01 closure preflight 不可观测。
- MDLT 已授权 **offset 58**；R1 以 **`deepseek-flash`** 为准。

### 2.22 P0 修复 / MDLT model blocker（2026-11-16）

- **A-C02 / B-REC-01 / B-HOM-01 产品修复**；B-REC-01 P0 probe 仍硬编码 `False`；B-HOM-01 `closure_preflight` **API 级、runtime 接线待**；P0 重跑待。
- **MDLT `BLOCKED(model_unavailable)`**：dev-58 启动、CDP/桥/核/Madoka/`#/agents`/textarea 就绪；真实 UI picker 仅 `deepseek-v4-flash`/`v4-pro`；`deepseek-flash` 在内核 builtin `deepseek` provider，但 kernel config 只启用 `Cherry-deepseek`；**未注入**。
- 选项：绑定内核 `deepseek`/`deepseek-flash`（配置级/共享核/跨线）｜启用 provider settings｜`v4-flash` 书面豁免｜暂缓。

### 2.23 P0 复跑 / MDLT waiver（2026-11-16）

- **P0 21：20 PASS / 0 FAIL / 1 UNDECIDABLE（A-B07）**；A-C02/B-REC-01/B-HOM-01 PASS；`closure_preflight` 已接 runtime `checkpoint()`；f38 103/37。
- **MDLT**：人类批准**本轮** `deepseek-v4-flash`（仅本轮；v47 `deepseek-flash` 仍标准；provider 侧后续对齐）；dev-58 为 co-tenant；不新起、不 kill。

### 2.24 MDLT PASS（2026-11-16）

- **MDLT PASS**：dev-58 co-tenant；session `ses_e1c4c84a7ffeqpslt3t3LpdYFO`；model `deepseek-v4-flash`（本轮豁免）；user/assistant/事件/UI/独立核对全环 PASS；attempt1 因 co-tenant 外部重启 UNDECIDABLE（如实保留）。
- P0 **20 PASS / 0 FAIL / 1 UNDECIDABLE（A-B07）**；B-REC-01/B-HOM-01 PASS；`closure_preflight` runtime wired。
- 最终序列：**文档同步 + LAND-VERIFY 更新 + LAND-GN004 + 人类 [V]**。

### 2.25 LAND-VERIFY 更新（2026-11-16）

- WP-04/06 通道 A PASS；WP-08 P0 **20/0/1**；MDLT PASS；BLK-8 当前 bridge `15C12BD5` ≠ 验收 `C056AE61`；BLK-9 B-HOM F40 **9/1**（`test_a_rto` D-T4）；BLK-6 文档漂移仍在。
- 可交 LAND-GN004/[V]，**不可宣称全包闭合**；先重跑 BLK-8/9 + 文档同步。

### 2.26 BLK-8/9（2026-11-16）

- **BLK-8 PASS**：当前 bridge `15C12BD5`；WP-04 1e4/1e5 recall 1.0、delete、>4KB、桥 down；F40 4/4；独立 4/4；与 `C056AE61` 无行为变化。
- **BLK-9 PASS**：当前码 B-HOM 三态 PASS；f38 103/37 全绿（重跑+独立）；`test_a_rto` PASS（薄余量 D-T4 记录）。

### 2.27 LAND-GN004（2026-11-16）

- **R2 CAUTION-PASS**；C-AD-14 人类 **2026-11-16** 确认 during=产品 I/O；CPU-spin 2.06–2.64 为接受残差；**BLK-8 当前 `15EA17B3` PASS**；**P0 当前码 20/0/1（all_current=true）**；BLK-6 旧句已清。
- **BLK-8 当前 PASS**：`15EA17B3` 4/4 + HSG 12；F40 4/4；独立 4/4；WP-04 区 hash 不变。
- **人类 [V] 已接受（带残差）；LAND-G2 done；不可宣称全包闭合**；R2 已完成。

### 2.28 最终收口（2026-11-16）

- **BLK-8 当前 `15EA17B3` PASS**（F40 4/4；独立 4/4；WP-04 区 hash 不变）。
- **P0 21 当前码 20/0/1**（A-B07 UNDECIDABLE；generated_at 11:29:43；all_current_cases_from_full_run=true）。
- **C-AD-14**：人类 **2026-11-16** 确认 during=产品 I/O；CPU-spin 2.06–2.64 为接受残差。
- 四锚文档已同步；**LAND-GN004 R2 = CAUTION-PASS**；**人类 [V] 已接受（带残差）；LAND-G2 done；current-note 已同步**。

### 2.29 [V] 接受 / LAND-G2（2026-11-16）

- 人类接受 f37 落地包（带残差）；LAND-G2 = done；`current-note` 已同步；**不宣称全包/S5 全局闭合**。
- 依据：`land/verify/LAND_G2.md`；LAND-GN004 R2 `gn004/LAND_R2/**`；BLK-8 `15EA17B3`；P0 当前码 20/0/1。

---

## 3. Subagent 调度台账（强制字段）

> `actual_agent_id` 必须为 `task` 工具返回的**逐字 `task_id`**；本叶不采信自述、不自填他节点 ID。
> 父子关系：PRE 段全部由 GL-PRE 拉起；落地段由各自组 lead 拉起。

### 3.1 PRE 段

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual_agent_id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| PRE-FIX | `[P1]` | general | 原 4 案 + G-2/G-6 补修 + G-3 读入口 | `ses_e2cd68008ffe3Bx7BfYmfwpiaV`（source=GL-PRE 从 `task` 工具结果捕获，逐字） | `runs/20261113_prebatchFIX_g6_131948/**` + `prebatch/evidence/RESULTS.md` | 组级契约（GL-PRE） | 回滚最小改动 | **已闭合（实现侧）**；G-2/G-3/G-6 均已独立闭合（G-6 含消融）；GN-004 第三轮 PASS |
| PRE-SPEC（本叶） | `[P1]` | general | 四锚 + note + 证据同步 | `ses_e2cd63ef0ffe0o7cgrbLf44t1Y`（source=GL-PRE 从 `task` 工具结果捕获，逐字） | `.trae/specs/f37-anchor-discovery/note.md` | 组级契约（GL-PRE） | 用现有设计基线重派叶 | 已交付（本轮收口；复核归 PRE-T5） |
| PRE-VERIFY | — | general | 独立核验报告（三轮） | `ses_e2cbff84fffeMT7azAUURv3vlM`（source=GL-PRE 从 `task` 工具结果捕获，逐字） | `prebatch/verify/VERIFY_REPORT.md` | 组级契约（GL-PRE） | 回 FIX 检查点 | **已闭合**（6 案 + G-6 含消融；§0–§12） |
| PRE-GN004 | — | GN-004 | 审查结论（第三轮） | `ses_e2c9a4449ffegg1YHmr1rftYJ8`（source=GL-PRE 从 `task` 工具结果捕获，逐字） | `prebatch/GL_PRE_GROUP_CONTRACT.md` §6 + 本目录 note §6.2 | — | — | **通过（第三轮 PASS）** |

> `actual_agent_id` 来源：由 GL-PRE 从 `task` 工具返回结果逐字捕获；本叶不采信自述、不自填他节点 ID。PRE 段 FIX / SPEC / VERIFY / GN-004 的 task_id 均已回填（见上表）；落地段仍为「启动后回填」。

### 3.2 落地段（已执行）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual_agent_id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| WP-01 | — | general + Geass | 契约 + CHANGELOG + 测试 | GL-L0 `ses_e2b0613f5ffevwzLllnTEPmPZJ`；L0-A `ses_e2b039f25ffeu2It4f0P22YD6Q`；L0-B `ses_e2b034f86ffe4u19j26UThdLJe`；L0-B3 `ses_e2ab5e649ffe49m6Pv4DJNm26B`；GN-004 `ses_e2af571b0ffer0fRD3gNNpYUt6`；Geass `ses_e2a5a40bcffexr2ca9uwAWXweo` | `wp01/**` + `public/schema/anchor/**` + `wp01/landing/**` | 契约包 / 人类 + Geass | 版本 pin | **已闭合（契约门）**（Geass 落位；52 案 + 双喂 + 红先证 52/52；GN-004 未执行，已留痕） |
| GL-A lead | — | general | 组级基线 + 收口包 | 已执行（lead 会话 id 未在组包 ledger 逐字登记；组包见 `landing/GL_A/**`） | 本目录 note（追加） | GL-A 组级包 / GL-A | 回最近 WP 检查点 | 已执行（收口） |
| GL-B lead | — | general | 组级基线 + 收口包 | 已执行（lead 会话 id 未在组包 ledger 逐字登记；组包见 `landing/GL_B/**`） | 本目录 note（追加） | GL-B 组级包 / GL-B | 回最近 WP 检查点 | 已执行（收口） |
| GL-C lead | — | general | 组级基线 + 收口包 | 已执行（lead 会话 id 未在组包 ledger 逐字登记；组包见 `landing/GL_C/**`） | 本目录 note（追加） | GL-C 组级包 / GL-C | 回最近 WP 检查点 | 已执行（收口） |
| WP-02..08 | `[P2]/[P3]` | general | 见 §2 | GL-A `ses_e2a4c9f89ffeS4EFuhR8gGecXY`；GL-B `ses_e2a4c8c63ffeSV1F1IkX48ZRX9`；WP-02 L1 `ses_e2a432006ffeVbF7ZKeM3B7NJU`、L2 `ses_e2a42e8c5ffeKdpS6IvSduMV0c`、L3 `ses_e2a4298c3ffee8cWkrcnVgCGF4`、L4 `ses_e2a0d791dffeTINgvqGIqOwTh4`；WP-04 Leaf-1 `ses_e2a43a22cffeD3ahvDIJDCr7wz`、Leaf-2 `ses_e2a36f4c2ffewE7hp35csv7b5O` | 各 WP 证据目录（GL_A/WP02、GL_B/WP04） | 对应组 lead（GL-A/GL-B） | 见 `topology.md §7` | **WP-02 已闭合（持久化口径）；WP-04 通道 A PASS / 通道 B BLOCKED；WP-09 并入 W3** |
| WP-05 | W4 | general | freshness 8 态/40/16 strict B-1 | B-1 L1 `ses_e1d524781ffe3kXeEGknONX3kH`；V `ses_e1d4c1ec3ffeinQOnSmzJPj4z5`；strict L1 `ses_e1d826980ffejgIKCCRHvcdVMD`；L3 `ses_e1d7a0320ffeo0wlnQY40DZCjs`；基线 `ses_e2080d840ffeV3qVl8oqA3muYM`；L4 `ses_e2069485cffeuWA06GAHM3Lisf` | `landing/GL_A/WP05/**` | GL-A | 回 WP-04 检查点 | GN-004 R3 CAUTION-PASS；B-1 fixed；待 R4/人类 |
| WP-09 | W3 | general | Δ100 tree/checkpoint 优化（pack on 产品路径；O(1) pack-depth） | L1 `ses_e297c783dffe4cORmnwN9ofk9E`；L2 `ses_e2080c289ffekfVKMJkSleYlDM`；L3 `ses_e297c23cdffeLgU3c0bPKfpbux`；L4_V3 `ses_e21475b0affeft6P2Q0VSasZ2w`；L4_PACK `ses_e21298e31ffeP8g9gC9gDU0Hp4`；R3_RERUN `ses_e1dc08d58ffeTAa1LZ7JuZ4Xtw`；GN-004 R3 `ses_e1dd72b0bffeBvx25z14llRZth` | `landing/GL_A/WP09/**` | GL-A | 回 WP-02 检查点 | **未闭合（待 GN-004 汇总/人类 [V]）**；1e4 pack 5/5 ≤50（38.9494/43.6423/43.5048/41.4107/49.6005；rerun 47.5483）；V3 56.9–71.1 非产品门；f38 103/37；crash 1000/1000；`can_close=false` |
| WP-03 | W3 | general | 分片索引 + 注入（Stage 2 闭合） | Leaf-1 `ses_e29850d11ffehV230HI3hybC9p`；Leaf-2 `ses_e296c2e8bffe95S2tisxj17Ugv`；Leaf-3（独立核验）`ses_e22bc7706ffeDGaXRJc7gL6wts` | `landing/GL_B/WP03/**`（ledger.json / RESULTS / CLOSEOUT / GATE_200MB） | GL-B | 回 WP-01 检查点 | Stage 2 闭合（GN-004 round 7 PASS） |
| WP-06 | W5 | general | 生产接线 + 冷启动分片 | Leaf-1 `ses_e20472d44ffevubTTr25w98VZ3`；Leaf-2 `ses_e203fe846ffexKbGk0oCqgStLC`；Leaf-3（独立核验）`ses_e203155e3ffeknl9ASr50HejrC`；生产实现 `ses_e1cf576ccffeTu28i0pBD6q5um`；独立验证 `ses_e1cd9db1effexLkyDiS9R36N7o` | `landing/GL_A/WP06/**`（GL_A_WP06_STATUS / PRODUCTION_RESULTS） | GL-A | 回 WP-03 检查点 | 生产接线完成；MDLT 未跑（整体未闭合） |
| WP-07 | W4 | general | 单写者锁 + C-AD-19 | Leaf-1 `ses_e207ae246ffemNIBZIYy1lXITw`；Leaf-2（通道 A）`ses_e2075c7dbffexVghsbmuDLsQnd`；Leaf-3（独立核验）`ses_e206f6f58fferr95suUOe6c8KG`；锁轮 `ses_e20086aceffeAnCgrQcjYCKMI1` / `ses_e20019d72ffeqtFagOjCQM9q3y` / `ses_e1ff96f24ffen28MmsVRym2s4l`；C-AD-19 test `ses_e1d824984ffefLzAYhh6wK6cgI`；C-AD-19 verify `ses_e1d7ce633ffeLEaLJmVz2fBqCC` | `landing/GL_C/WP07/**` | GL-C | 回 WP-03 检查点 | C-AD-19 PASS；R4；不承诺真实多写者 |
| WP-08 | W6 | general | 对账 / 边界 + P0 + BLK-9 | Leaf-1 `ses_e20493941ffe8cefY5i493fXBT`；Leaf-2 `ses_e204912c7ffedr0b4aCOf3xQ4C`；Leaf-3 `ses_e20424d45ffeSUaiqfdBA0C7QK`；Leaf-4（独立）`ses_e203ba6a6ffePSLPSCgWOH41ta`；P0 leaf1/leaf2/probe/verify `ses_e1c9ef904ffeTdJT0U8669yKqG` / `ses_e1c9ec454ffeOUMcv8EhSh1H53` / `ses_e1c93fb7cffeqbxBfGvBJOHmxC` / `ses_e1c93d59fffeG2I47AnJA8BkyY`；B-HOM wire/verify `ses_e1c7c8a08fferRq0I5DAufa1rv` / `ses_e1c621cbcffe5AQ0zgPPuRi2UL`；BLK-9 rerun/verify `ses_e1c25f471ffeFTxAqxpdo6C5NO` / `ses_e1c1f58f1ffe2QpgW4d8k02YjP` | `landing/GL_C/WP08/**` | GL-C | 回 WP-06 检查点 | P0 20/0/1；MDLT PASS；BLK-9 PASS；整体未闭合（8态 / G-7 stale / GC / R4） |
| LAND-VERIFY | — | general | 独立核验 | **已完成（2026-11-16 更新）**（见 `land/verify/**`） | 落地证据目录 | — | 回实现叶 | 可交 LAND-GN004/[V]；不可宣称全包闭合 |
| LAND-GN004 | — | GN-004 | 审查结论 | **R2 CAUTION-PASS（2026-11-16）**；C-AD-14 人类 2026-11-16 确认；BLK-8 当前 `15EA17B3` PASS；P0 当前码 20/0/1；BLK-6 已清 | 本目录 note | — | — | 可 [V] 但不可全包闭合 |

### 3.3 本叶嵌套委派

- **无嵌套**：本叶（PRE-SPEC）未拉起任何子代理；全部读取为直接 `read`/`grep`/`bash`（只读）。
- 台账链：PRE-SPEC 的 `task_id` 由 **GL-PRE** 捕获并逐字回填（本叶无自述权限）。

---

## 4. 顺序 / 依赖 / 回退（执行面汇总）

1. **PRE 段**：T0 → `[P1]` T1/T1a/T1b ∥ T2 → T3 → T4 → T5 → T6（PRE-G2-CLOSEOUT=N/A）。
2. **落地段（F-7 形式化 6 波 + WP-09 并入 W3）**：WP-01 → W2 {WP-02, WP-04} → W3 {WP-03, WP-09} → W4 {WP-05, WP-07} → W5 WP-06 → W6 WP-08 → LAND-VERIFY → LAND-GN004 → LAND-HUMAN → LAND-G2。
3. **强制门**：PRE 门 + 契约门 + 治理门 + 人类门（`spec.md §13.0`）；四门已开、落地段已执行；**LAND 审查完成：人类 [V] 已接受（带残差）；LAND-G2 done；不可全包闭合**。
4. **回退纪律**：不得跨组回退到未验收点；不得删除组级语义层；不得以「窗口难等」跳过验收。

---

## 5. 残余与未闭合（执行面）

| # | 项 | 状态 | 说明 |
|---|---|---|---|
| R-1 | 人类 [V] | **已给（2026-11-13）** | 正式启动落地 + 四决策 1B/2A/3A/4A；GN-004 第三轮 PASS（HARD=0 / SOFT_BLOCK=0）；仍不得写「整体闭合」 |
| R-2 | WP-01 契约门 | **已闭合（契约门）** | 五类落位 `public/schema/anchor/`；52 案 + 双喂 + 红先证 52/52 + 族内共存 PASS；直拉 Geass（人类授权，仅本批）；GN-004 未执行，已留痕；不置 `已关闭` |
| R-3 | 16 项裁决 | **已按推荐批准（2026-11-13）** | 四决策另裁：1B/2A/3A/4A |
| R-4 | `public/schema` 契约 | **已闭合（WP-01）** | 五类落 `public/schema/anchor/`；〔旧态引文〕「未开始；WP-01；本批禁写」 |
| R-5 | G2 全局同步 | N/A（本批） | 待主线程在允许断面执行 |
| R-6 | 通道 B（MDLT） | `BLOCKED(no_dev_live_boundary)` | 见 `checklist.md §3` |
| R-7 | 1e8 实测 | 不可达 | 只允许外推/外部语料/分布式 |
| R-8 | rename 一等语义 | 设计待落地 | `tree.apply` 现状无 `rename`（`cui/root/tree.py:788-824`） |
| R-9 | 四锚 GN-004 | **已闭合** | 第三轮 PASS（HARD=0 / SOFT_BLOCK=0）；不代表整体闭合、不代表人类 [V] |
| R-10 | PRE 修复残余边界 | 已登记 / 后续批次 | G-1（旧代 ROOT 回退 ready，`status().root_pointer.rollback` 可见）、**G-7（registry 缺失 + ROOT 篡改时 journal 重建 head 仍 ready；journal 帧尚无 `checkpoint_digest`，ROOT↔journal 交叉校验归 WP-08；未注入验证，WP-08 前不得宣称该组合 fail-closed）**、**F-2（compat.verify 不消费 `missing_content`：归 WP-08 消费，或显式接受「仓内无生产消费者」）**、G-4（`complete` 调用方声明，无 ShardManifest → WP-06）、G-5（非 typed 端口异常 fail-open，低）、U-1（marker-only head 精度，UNDECIDABLE）、G-3 余量（`tree.entries` 绕过 guard，f38 兼容）。G-2/G-3 受 guard 入口/G-6 已独立闭合，不属残留；以上均不得写成已闭合 |
| R-11 | 锚点结构补齐（GN-004 F-7/F-8） | **已补齐（2026-11-13）** | F-7：`topology.md §4`（6 波、宽度 2、反例）；F-8：`topology.md §10.1–§10.6`；GL-L0 交付，GN-004 CAUTION-PASS |

---

## 7. LAND 状态（2026-11-16）

| WP | 状态 | 残余 |
|---|---|---|
| WP-02 | 持久化口径闭合 | 端到端 Δ 转 WP-09 |
| WP-03 | Stage 2 闭合 | Δ8.0/quiet；1e5 61.28 |
| WP-04 | 桥接线 BLK-8 PASS（消费函数体级；当前 `15EA17B3` PASS，F40 4/4；独立 4/4） | U1 stub/SSE 静态；全 UI 后置 |
| WP-05 | R5 CAUTION-PASS；O-1 PASS | 待 LAND-GN004/[V] |
| WP-06 | 生产接线 PASS | 无专属 MDLT/1e6 |
| WP-07 | C-AD-19 PASS；R4 | 不承诺真实多写者/R4 2PC |
| WP-08 | P0 当前码 20/0/1（all_current=true；generated_at 11:29:43）；MDLT PASS | A-B07；8态/G-7/GC/R4 |
| WP-09 | 1e4 5/5 ≤50 | 0.40ms/1e5 61.28 |
| 通道 B | 最小 MDLT PASS | 全 UI 组后置 |
| 1e6/1e8 | WP-03 1e6；06/08/09 未跑；1e8 不可达 | 残差 |
| LAND-GN004 | R2 CAUTION-PASS（2026-11-16）；C-AD-14 人类 2026-11-16 确认；BLK-8 `15EA17B3` PASS；P0 当前码 20/0/1 | 可 [V] 但不可全包闭合；R2 已审 |
