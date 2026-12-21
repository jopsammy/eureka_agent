# W2-D · f38 全范围抗灾重规划 / 记录召回 / 复现归因 / external oracle

> **叶身份**：W2-D（f38 全范围重规划叶）。
> **性质**：**静态重规划 / 记录召回 / 复现与归因设计**。**不跑 live、不起 dev、不跑测试、不启动 550k、不改产品码、不改 `current-note.md` / `public/**` / 用户 `DECISION_SHEET.md`、不调用 `question`、不宣称 f38 / V1.1 / FC / CP5 闭合。**
> **权威输入**：`s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2}.md` 卷 04 + `volume_04_alignment.md`；`s5-finalization/ledger/branch_gap_audit.md`；f38 四锚（`spec/topology/tasks/checklist`）+ `note.md` + `ledger/s_d1_package.md`；`_contract §15`（原文落点 = `16A_Git兼容修复方案.md §15.1–15.12`）；`.trae/documents/20261104_模块14_F38闭合口径裁决说明.md §3.1/§3.1.1`。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 同族 `note.md`（2026-11-08 本叶作业前逐份原文，非摘要）。
> **写面**：本文件（`ledger/**`）+ f38 四锚/`note.md` 的 append 区段。未写 `current-note.md` / `public/**` / 产品码 / `.trae/rules/**` / 根 `AGENTS.md` / 其它支线文件。
> **三值**：**未闭合**。本文件是「人类 D-01..D-15 裁决 → 可执行重规划」的重排件，**不是执行结果**；一切未执行项按 `未开始 / 未实测 / UNDECIDABLE` 登记。
> **资源与 wall**：纯静态只读 + 文档写入；无子进程、无测试、无 live、无 550k。**文档整理 wall** 见 §W（非仪器化精确计时，不用于产品红/绿判据）。

---

## 〇、逐项状态速览（D-01..D-15）

> 状态词：`RECALLED` = 原文/记录已定位并引用；`PLANNED` = 只出计划/设计，未执行；`DESIGN` = 只出设计，未实测；`PENDING` = 待后续批次执行；`PARTIAL` = 记录/证据部分满足。**本列不是产品红/绿。**

| # | 人类裁决要点 | 本叶动作 | 记录召回 | 状态 |
|---|---|---|---|---|
| D-01 | 全范围抗灾（FC19–FC29 全科）+ 分批次/护栏 | 全范围科目清单 + 批次映射（§一/§B） | — | PLANNED |
| D-02 | A 拆 FC22a/b | V1 门 = FC22a；FC22b 后置（§二） | — | PLANNED |
| D-03 | A 分层 Merkle 唯一 root | root 单源；git OID 只读导出（§三） | — | PLANNED |
| D-04 | 与 D-01 同构 → **B 全量 shard/proof** | B 全量；`shard_count=1` 不再作收窄判据；未闭合算法标 seam（§一.2） | — | PLANNED |
| D-05 | X 找原始设计，按原设计走 | `_contract §15` 原文引用 + 执行口径（§四） | **RECALLED** | RECALLED |
| D-06 | X 找 550k 特批记录 | §3.1/§3.1.1 + `03 §2.3` + `PREREG-CHG-06`（§五） | **RECALLED（部分：subagent 身份不可判定）** | PARTIAL |
| D-07 | A RTO/SA 硬前置 + 构造场景模拟 | 硬前置 + 场景/数据模拟设计（§六） | — | DESIGN |
| D-08 | A 10/50/300 唯一门 | 门/告警单点（§七） | — | PLANNED |
| D-09 | B 复现 18.55% + 追 19% 系统性线索 | 复现/归因计划与判据（§八） | 现状数值 RECALLED（0.129/0.190/0.1855） | PLANNED |
| D-10 | A 9.9 常数定位 + 召回二次确认记录 | 双层标签 + 勘误 + 二次检索（§九） | **未定位（记录缺失）** | PARTIAL |
| D-11 | A 阈值不放宽 + held-out + 追 p50/p95 | held-out + p50/p95 + 刚好超归因计划（§十） | 现状数值 RECALLED（0.028–0.061） | PLANNED |
| D-12 | A external oracle 三阶段 | 19 核心→29 红队→B live；未接线 UNDECIDABLE（§十一） | — | PLANNED |
| D-13 | A `cui.core` + 双适配 | Track A/B 冻结历史；术语活性口径（§十二） | — | PLANNED |
| D-14 | A 只认执行级证据 | V1.1 入口证据等级（§十三） | — | PLANNED |
| D-15 | A 产品码只落模块14；新公共契约 s0601 | 写面清单 + 契约路径（§十四） | — | PLANNED |

> **关键纠偏（相对 `s_d1_package.md`）**：`s_d1_package §一` 的 D-01=A / D-04=A 是**最小安全网**口径，已被人类 D-01/D-04 明确否决。本文件按 **D-01 全范围 + D-04=B 全量** 重排；`shard_count=1` **不再**作为 V1 收窄判据，只可作为**过渡期临时运行配置**并在证据中标注，不得写成 V1 通过判据。

---

## 一、D-01 / D-04 · 全范围抗灾（FC19–FC29）

### 1.1 全范围科目清单（FC 层）

| 科目 | FC | WP | 是否 V1 门 | 未闭合标 | 备注 |
|---|---|---|---|---|---|
| 统一底座核心与端口 | FC20 | WP7 | 是（机制前提） | — | 13 端口（9 必需）+ import 四零 |
| 分层 root / 存储 | FC19 | WP8 | 是（机制前提） | proof / shard split-merge 未实测处标 `[未实测]/seam` | D-04=B 全量范围 |
| 双适配（opencode / eurekaagent） | FC21 | WP9 | opencode = 是；eurekaagent 随产品排期 | eurekaagent 标 `[未实测]/seam` | 共享 `cui.core` |
| Python/Rust | FC22a / FC22b | WP10 | **V1 门 = FC22a**（§二） | FC22b 三平台 `[未实测]/seam` | 纯 Python + C 库优先 |
| IDE 时间线 | FC23 | WP11 | 全范围保留；V1 不强制门 | `[未实测]/seam` | 不写 IDE 文件 |
| 开源解耦 | FC24 | WP12 | 全范围保留 | 文档/安全默认可静态；实现 `[未实测]/seam` | — |
| 验证 / 红队 | FC25 / FC28 | WP13 | 是（支撑门） | orchestration 未接处 `UNDECIDABLE` | external oracle 三阶段 |
| 迁移 | FC26 | WP12 | 全范围保留 | 旧测试绿需复跑 | 旧证据仅迁移输入 |
| 抗灾不变量 | FC27 | WP14 | **是（结果门，硬前置）** | RTO/SA `[未实测]` | §六 |
| 性能预注册 | FC29 | WP13 | 是（支撑门） | 550k `[未实测]` | §五/§七 |

> **结果 vs 机制（承 checklist §十）**：FC19–FC26 全绿 = **平台机制正确**，**≠ 抗灾达成**；抗灾达成须 **FC27 + 人类 `[V]`**。不得以机制全绿替代抗灾。

### 1.2 D-04 = B 全量 shard/proof（不是 A 单箱 seam）

- **范围**：保留 `cui.root` 全量能力——HAMT / 固定 256 shard / shard Merkle / Merkle proof / split-merge / GC / 路径规范化。
- **`shard_count=1` 的定位纠偏**：降为**过渡期临时运行配置**（可在小样本/早期批次使用），**不再作为 V1 收窄判据**、**不删除** split/merge 能力；证据中若使用 `shard_count=1` 必须同时标注「临时运行配置，非 V1 通过判据」。
- **未闭合算法**：`split/merge`、覆盖全部 256 shard 的 proof 路径、550k 单目录最坏（`F-550K-SINGLE-DIR`）在实测前一律标 `[未实测]` 或 `seam`；**禁止**把 seam 写成「已实现/已通过」。
- **交付方式**：按 D-01 的「分批次 + 护栏 + 资源门 + 独立证据」交付（§B），阶段门不得写成「全范围已完成」。

### 1.3 全范围交付纪律（贯穿所有批次）

1. **分批次**：每批自带闭合判据 / 负责人 / 三值 / 回退点；批次完成 ≠ 全范围达成。
2. **护栏**：所有正式执行经 `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）；代码级时间墙（case ≤120s / whole ≤300s / step ≤30s / stall ≤30s / 资源阈值 / finally 清理）；无可见窗（`creationflags=0x08000000` / `windowsHide`）；按 PID 树精确清理。
3. **资源门**：`avail ≥ 6144MB`（目标 8192MB）；本实例 RSS < 1GB；单实例 ≈2.6GB；串行启动；不得无界循环/无 deadline 挂跑。
4. **独立证据**：每批产 `modules/模块14_崔判官系统/evidence/**` + oracle `result/selfcheck/red/green/time_wall` + 红先证 `pair_ok` + 器械自检；**缺证据不得 PASS**。
5. **三值**：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；`BLOCKED/UNDECIDABLE` 不得写成产品红/绿；计划 ≠ 已通过。

---

## 二、D-02 · FC22 拆分为 FC22a / FC22b

- **FC22a（V1 门）**：纯 Python 核心 + C 库路径（无 native wheel 依赖）；热路径纯 Python 回退 + 逐字节等价（在可执行范围内）；`root/OID/proof` 与纯 Python 参考实现逐字节对拍（本机可执行范围）；`CUI_NATIVE=off` 可运行。
- **FC22b（后置批次）**：Rust/PyO3 native 扩展、10 函数逐字节对拍、fuzz、三平台 CI、wheel 分发、跨平台 ABI 矩阵。**后置 ≠ 删除**；在实测前标 `[未实测]/seam`。
- **V1 判据只引 FC22a**；FC22b 在批次表（§B）登记为后置批次 B4b。
- **口径落地**：`_contract §14.3` 与 `checklist §10.1` 的 FC22 行在后续变更档中拆 a/b（本叶未改 `_contract`，只给重排；契约编号变更如涉及公共契约需走 s0601）。

---

## 三、D-03 · root 身份单源

- **唯一 root 身份** = 分层 Merkle `global_root_hash`（`cui.root/1.0.0`，域分离 HAMT/Merkle，64 hex SHA-256）。
- **git tree OID = 只读导出**：`git_tree_oid` 仅由 `export-git(root_hash, scope, object_format)` 从 CUI CAS **重物化**后 `write-tree` 得到；**不作 checkpoint 身份**、不入 `checkpoint_ref.root` / `ROOT` / rollback 依据 / 迁移主键（承 `_contract §15` / 16A H2）。
- **旧数据**：`manifest_oid` 仅迁移输入；迁移只走 `manifest-v0 → hamt-merkle-v1`；外部 git-tree 形态 → `CUI-E-915`。
- **单源断言**：无第二 root 路径；`A-GIT-06`（无 git-tree root）/ `A-GIT-03`（root 不变）为机判索引。

---

## 四、D-05 · 记录召回：`_contract §15` 原始设计（RECALLED）

### 4.1 召回结果

- **原始设计落点**：`_contract §15`（`cui.adapters.git/1.0.0`），**原文全文 = `16A_Git兼容修复方案.md §15.1–15.12`**（`16A` H1.4 为可直接粘贴的契约正文；`16A §八` 为裁决说明）。另见 `21_全方位修复记录.md §GIT-H1`、`16_Git兼容专项审查.md`（审计建议 Defer/Narrow，被人类「全范围修完」否决）。
- **原始结论关键句（逐字引用）**：
  - `§15.1`：「`cui.adapters.git` = **可选只读导出适配器**；协议 `cui.adapters.git/1.0.0`（适配器本地；不是 core 协议）。」「`GitExportPort` = 适配器本地协作接口（`export/root_to_git/verify_export/list_exports/gc_exports/capabilities`），**不计入 core 13 端口**，不是第 14 个 core port；`cui.core` 不依赖它。」「**默认关闭**；缺失时核心不受影响；`cui[git]` 只声明可选依赖，安装它不等于系统有 `git` 二进制。」
  - `§15.2`：`root_to_git(...)` 注「**deprecated 兼容命名；等价 export**」。
  - `16A H2.2`：「**不落权威表**：`export_index` = 可重建派生索引……`global_root_hash` 唯一权威。」「**可逆性边界**：……当前**不实现 import**，故 round-trip 一律不承诺。」
  - `16A §八`（Narrow 处置）：「**保留 `root_to_git`**，但定义为 **`export` 的派生别名 + deprecated 兼容命名**、非权威、推荐不使用；**仍不做 import/回写/commit**」。

### 4.2 执行口径（按原设计走，不升 R）

- 只读 export；默认关闭；非 root 权威；`GitExportPort` 不计 core 13 端口；不做 import / 回写 / commit；实现可后置（V1.1 后置批次）。
- **分歧清单 = 空**：`_contract §15` 原文与「全范围修完契约完整性」不冲突——人类「全范围修完」指**契约完整性**（6 HARD 全修、§15 定义齐），**不等于「V1 必须实现 import/export」**。故 **D-05 当前不升 R**。
- **条件升级观察（仅登记，不触发）**：若后续执行方坚持「V1 必须完整实现/做 import」且无法与 §15 原文调和 → 独立 md 二次呈裁（R）。

---

## 五、D-06 · 记录召回：550k/600s/150MB/1GB 特批记录（PARTIAL）

### 5.1 召回结果

- **特批/裁决记录**：`.trae/documents/20261104_模块14_F38闭合口径裁决说明.md` §3.1（550k 冷建缺口 + 10min/10G 资源墙）、§3.1.1（资源估算依据：n=1k/5k/10k/20k/50k 实测 + OLS 拟合 `total_s=7.2594e-4·n−0.0736` R²=0.999926；`ΔRSS_MB=0.0128135·n−7.8599` R²=0.999887；550k 投影中心 399.2s / 7071.7MB，保守上界 421.2s / 8866.3MB）。
- **口径单点记录**：`03_实验预注册.md §2.3` + `PREREG-CHG-06`：**验收门 = 600s / 150MB / 1GB**；`300s / 256MB` = 设计目标（非门）；单次物理跑 ≤300s（S-1）。
- **原始数据**：`modules/模块14_崔判官系统/evidence/cui_perf/550k_scaling.json`。
- **人类裁决口径**：该文档 §六 选项 A（确定性闭环）为人类 2026-11-04 选择；550k 全量跑**不是**「已通过」，10min/10G 是**该次全量跑的受控资源墙**（文档明言「即使按你特批的 10min/10G 跑全量，按当前实现大概率仍过不了 1GB RSS 门」）。

### 5.2 执行口径（不自行放宽）

- 验收门 **600s / 150MB / 1GB** 不变；单轮/单分片 **≤300s**；**>300s 的特定轮次必须逐轮人类显式授权并留 `approval_ref`**（F40 `--approved-overrun` / `--human-approved`）。
- `10min / 10G` = **一次性受控窗口**，不替代门、不写成「已过门」；墙内仍须代码级时间墙（600s/10240MB 立即中止并落 `ABORTED`）。
- 550k 真测前标 `[未实测]`；当前实现 550k 投影 RSS≈7GB > 1GB → **需 streaming/外部归并重构**（工程信号，不是重裁）。
- **诚实边界**：「由 subagent 执行」在记录中**未见逐字记载** → 身份标「当前不可判定」；不影响按记录口径执行。
- **二次检索路径（若后续需再确认）**：① `.trae/documents/20261104_*F38*`（尤其闭合口径裁决说明）；② `03_实验预注册.md §2.3/§10 PREREG-CHG-06`；③ `19_性能预注册专项.md`（`K550-TIME-NORM` / `K550-MEM-MERGE` / `K550-RSS-PEAK`）；④ `modules/模块14_崔判官系统/evidence/cui_perf/550k_scaling.json`。**本叶已定位，不标「记录缺失」**；唯一缺口 = subagent 身份逐字记载。
- **条件升级观察**：仅当记录不可得且 `03 §2.3`/`PREREG-CHG-06` 也无法复原口径时才升 R；本叶不触发。

---

## 六、D-07 · RTO/SA 硬前置 + 场景/数据模拟设计

### 6.1 硬前置（V1 成立性）

- **RTO（FC27-A）与 SA（FC27-B）是 V1 `[V]` 硬前置**；未实测 → **V1 抗灾不成立**，不得以 spec/旧证据签 V1。
- 当前 `rto_ms=null` / `sa=null`（URSL T2 口径）；P3.2 DR drill 只提供 **FC27-C 补充证据**，**不替代** FC27-A/B。

### 6.2 RTO 设计（只设计，不执行）

- **目标**：单路径 `rto_k=7` 热恢复 p95 ≤ 10ms；整断面 Δ=100 热恢复 p50 ≤ 500ms（与 D-08 的 O(Δ) 10/50/300 门区分：后者是 checkpoint O(Δ) 门，不是 RTO 门）。
- **Fixture**：`F-70K`（70,000 文件，`dir{i%512}`，`fixture_sha256` 入库）；每路径预置 7 版本；整断面对照 Δ=100。
- **样本量**：单路径 n≥20；整断面 n≥20；warmup 1；p50/p95 用全部 raw runs，**不删 outlier**（删须登记理由）；n<20 只报 p50 `[小样本]`，不判 p95 门。
- **测量**：`time.monotonic_ns()` 包 `runtime.restore(path, checkpoint_ref)`；只计恢复墙钟；记录 `pid/start/end/root/seq/n/raw_ms[]`。
- **红先证**：RED = 反事实 `p95>10` 或 `p50>500` 必须失败；GREEN = 正常阈值通过；`pair_ok` 成立。
- **自检**：PID、fixture SHA-256、checkpoint root/seq、raw runs 长度、RSS 峰值、`deadline_ok`。
- **证据**：`evidence/cui_anti_disaster/rto.json`（single/full 两段 + raw runs + selfcheck）。

### 6.3 SA 设计（只设计，不执行）

- **目标**：`R(D)=a/D+b` 可复算；SA 按**最终 root 净变更**实测并与 100% 对账。
- **数据**：≥5 个 D 点（如 90d/45d/30d/10d/5d；D 单位小时，`D=D_exp=gap/2`）；每点记 `(D_i, R_i)`。
- **拟合**：`a=(R1-R2)/(1/D1-1/D2)`，`b=R1-a/D1`；`R2≥0.99`；bootstrap 1000 次给 `a,b` 95% CI。
- **SA 口径**：`retained_bytes(reachable(final_root)) / working_set_bytes`；**按最终 root 净变更**，不得用发射量/中间 root；与 100% reachable/unique 对账。
- **判据**：`SA-FIT-R2 ≥0.99`；`SA-FINAL-RECON == 100%`；`a,b,D*` 标条件值；P5（`retained/written >1%`）只告警、不作 V1 门。
- **红先证**：RED = 用中间 root/发射量冒充 → 复算必须失败；GREEN = 最终 root 对账通过。
- **自检**：D 点清单、raw `(D,R)`、bootstrap 种子、最终 root、reachable 集合哈希、`retained/working` 字节数。
- **证据**：`evidence/cui_anti_disaster/sa.json`。

### 6.4 场景 / 数据模拟设计（先构造合理场景，再真测）

> **模拟 ≠ 实测**：模拟只用于构造场景/数据，**不得**替代 RTO/SA 证据。

| 场景 | 构造（数据模拟） | 观测 | 判据 |
|---|---|---|---|
| 坏模型破坏（corruption） | 在隔离 worktree 注入坏文件 + DS 元数据破坏；CAS/journal 预置 | 恢复后目标 MD5 / journal/ROOT 一致 | 目标复原；邻域不变；`applied==affected` |
| 崩溃掉电（torn journal+ROOT） | 半写 journal 尾 + 半写 ROOT；两段截断组合 | `compile_recovery(last_safe)` 选最近安全祖先 | 恢复后可解释；`false_complete==0` |
| torn journal + checkpoint tail（非 head） | 追加 tail 截断，`restore` 非 head 安全点 | τ 后累计 reverse delta | 非 head restore 生效；`affected` 非空 |
| 分支分叉 + quarantine | 同 seq 异 root 分支；quarantine 标记 | DAG 祖先判定；keep-set pinned | 旧分支保留；receipt/open branch 不删 |
| 稀疏恢复（FC27-C） | 小 fixture：目标 + 邻域 N≥5 + 排除/保护 E≥3 | 目标/邻域/排除面 MD5 | 目标复原；N/E 不变；`applied∩(N∪E)=∅` |
| 事件保真（FC27-D） | 3,748 工具写语料 + bash V1–V14 | reconstructable/actual | ≥99.9%；`bash ∧ complete == 0` |
| 五时点灾难可达性（FC27-E） | 5 宿主触发点各注入 1 次崩溃/截断 | checkpoint_ref 可解释 | `unclassified==0`；`false_complete==0` |

- **执行入口**：所有真测经 F40 适配器；证据落 `modules/模块14_崔判官系统/evidence/cui_anti_disaster/**`。
- **未测声明**：本叶**不产生**任何 RTO/SA 数值；FC27 = 未闭合。

---

## 七、D-08 · 性能阈值单点 10 / 50 / 300

- **唯一门**：O(Δ) checkpoint `Δ=0 → p50 ≤10ms`、`Δ≤10 → p50 ≤50ms`、`Δ=100 → p50 ≤300ms`。
- **告警线（非门）**：`20 / 100 / 500ms` 仅内部软预算/告警；**不得**作为 FC19/FC27 通过判据。
- **RTO**：p95 n≥20（与 §六 区分，RTO 阈值用它自己的 10ms/500ms 口径）。
- **纪律**：全项目判据只引 10/50/300；告警线出现处必须带「非门」限定；不得事后放宽。

---

## 八、D-09 · 复现 18.55% + 追溯「接近 19% 未复现」的系统性线索

### 8.1 现状（只引用，不重开）

- `02 V4.14` / `01 §6.3` / `03 DE-CORR`：**18.55% 标 `[未复现]`**；当前实现实测 `de_uncorrected ≈ 0.129`、`de_corrected ≈ 0.0123`（口径不同）；**过散模型解析值 ≈ `1−Φ(1.96/√5) ≈ 0.190` `[推导]`**（与 0.1855 同量级但不等值）。
- `17A H-ALG-13`：实现 `de_false_escalation_rate` 用 `n_eff=n/DE` 抽样 `p_hat`，再对 corrected/uncorrected 共用 `n` 作 SE ⇒ 两者**不是同一 `p_hat` 分布**、SE 方向也错 ⇒ `uncorrected` 被低估（0.1292，不是 18.55%）。

### 8.2 系统性线索（为什么「接近 19%」没复现）

**初步归因（可复算，非定论）**：19% ≈ 过散模型的**解析预测**（0.190），18.55% 是**特定方差模型**下的另一解析值；0.129 是**当前实现的缺陷值**。三者差距不是随机噪音，而是：
1. **口径差（variance model）**：null / score / robust 方差选择不同 → 18.55% vs 0.190 的差异；
2. **实现缺陷（systematic）**：`p_hat` 分布与 SE 因子错配（`n_eff` 抽样 + `n` 作 SE）→ 0.129 的偏低；
3. **样本/仿真设置**：`n`、`n_sim`、seed、`p_true` 不同 → 数值漂移（但线性外推 R²≈0.9999，说明不是纯噪音）。

> **结论方向**：这更像**系统性口径/实现缺陷**，不是基建噪音。18.55% 不得当事实；19% 可作**解析线索**（标 `[推导]`），但必须写明对应哪种方差模型。

### 8.3 复现 / 归因计划与判据

| 步骤 | 动作 | 判据 |
|---|---|---|
| R1 | 修正 `de_false_escalation_rate`：corrected/uncorrected 使用**同一 `p_hat` 分布**，只变 SE 的 √DE 因子 | 代码级断言 `same_p_hat_distribution==true` |
| R2 | 对每种方差模型（null / score / robust）跑固定 seed 的仿真（`p_true, n, DE=5, n_sim, seed` 全记录） | 报告 `corrected / uncorrected / p_true / n / DE / n_sim / seed` |
| R3 | 解析复算 `1−Φ(z/√DE)`，与仿真对照 | 解析值可复算，标 `[推导]` + 假设 |
| R4 | 与 18.55% 对照：写明其对应方差模型；若无法对上，保留 `[未复现]` | 复现判据见下 |
| R5 | 三值结论回写 `02/03`：18.55% 是否可作门 | 未复现 → 独立 md 呈裁是否改 V1.1 入口判据 |

**复现判定（RED/GREEN）**：
- **GREEN（可称复现）**：在明确方差模型 + 固定参数下，仿真 `uncorrected` 的 95% CI 覆盖 0.1855，且与解析值一致（容差按预注册，例如 `|sim−0.1855| ≤ 0.005`，`n_sim` 足够大）；**必须同时写明方差模型**。
- **RED（不可称复现）**：修正实现后 `uncorrected` 仍显著偏离 0.1855（CI 不覆盖），或只能对上 0.190 而对不上 0.1855 → 标 `[未复现]`，18.55% 删除作事实、保留历史引文。
- **门**：主判据 `corrected ≤ 0.05` **不删**；18.55% 是否作门由 R5 结论决定（若不可复现且需改入口判据 = 设计取舍 → 独立 md 呈裁，条件升 R，见 §U）。
- **代价**：D-09=B 可能长期阻断；**不得**因阻断静默降回 A（「标未复现即过」）。

---

## 九、D-10 · 9.9 常数：记录召回结果 + 双层标签 / 勘误

### 9.1 召回结果（未定位 → 记录缺失）

- **二次确认记录**：**在本仓 `.trae/**`、`modules/模块14_崔判官系统/evidence/**` 中未定位到「专门委派 subagent 对 9.9 恒等性做口径二次确认」的独立留痕文档**。现有可回溯材料：
  - `01_理论推导.md §2.2`：`9.9` 的准确身份 = **口径命名常数**；`ALPHA_RET = NINE_NINE·2/(H·100)` 由命名值反算 ⇒ `α_ret·H·100/2 = 9.912` 是**同义反复**，不是可证伪预测；「升级为模型预测的条件（当前未满足，保留为未来项）：必须独立测量 `α_ret` 并给 95% CI」。
  - `03 §1 H-RD` / `PREREG-CHG-08/10` / `ID-99`：9.9 = **口径命名常数**；`ID-99` 只作「常数未被改动回归」；删除「恒等式复算」判据；**若要称恒等式，必须独立测 `α_ret` 并给区间**。
- **状态**：记录定位 = **未命中（记录缺失）**；**不假装坐实**「曾经有该 subagent 记录」。**二次检索路径**：① `.trae/documents/`（`20261102_模块0_崔判官系统*` 9 篇 / `test_reports/investigation/cui_theory_20261102/`）；② `modules/模块14_崔判官系统/evidence/wp1_*.json` / `evidence/cui_perf/*`；③ 全仓 grep `9.912|NINE_NINE|口径命名常数|恒等性`。若后续检索命中，回填本段并加「来源」；未命中则维持「记录缺失」并写勘误说明。

### 9.2 双层标签 / 勘误（不静默改，不替代 α_ret 独立测量）

- **唯一实现身份（第一层）**：`NINE_NINE = 9.912` = **口径命名常数**（`R%·D_exp = α_ret·H·100/2`，H=90d）；由命名值反算 `α_ret`，故 `α_ret·H·100/2 = 9.912` 是**同义反复**。
- **历史表述（第二层，条件）**：历史称「模型恒等式」**仅在独立测 `α_ret` 并给区间时可讨论**；人类允许「宣称经验拟合恒等式」，但必须满足：
  - 附**拟合统计 / 95% CI / 样本来源**；
  - 明确「**非定律**、不承诺跨口径/跨负载成立」；
  - **不得**升为「模型预测」；**不得**替代 `α_ret` 的独立测量。
- **勘误处理**：`01 §2.2` 的「不是拟合、不是模型等式、同义反复」与人类「经验拟合恒等式也没问题」存在**口径张力**。处理：
  1. 保留「口径命名常数」为**唯一实现身份**（不改）；
  2. 若未来取到拟合统计，可**并列**写「经验拟合恒等式（有统计支撑、非定律）」；
  3. **当前拟合统计/记录未取到** → 该并列句标 `[未实测/记录缺失]`，**不得**直接写成既成事实；
  4. 所有引用带限定（命名常数 / 条件恒等式），不静默改写。
- **α_ret 独立测量**：仍未满足 → 保留为「未来项」；不得因 D-10 允许「经验拟合」就跳过。

---

## 十、D-11 · 跨域 ECE 0.061：阈值不放宽 + held-out + p50/p95 + 刚好超归因

### 10.1 现状

- `02 V5.3`：每域 clean ECE 实测 **0.028–0.061**；预注册阈值 **≤0.06**；上界 0.061 **刚好超**。
- `03 RK-1`：**阈值 ≤0.06 保持不变、不得事后放宽**；0.061 域须 **held-out 重测**；held-out 仍 >0.06 ⇒ 该域判 `当前不可判定`；冻结后仅允许加严；放宽须新 `PREREG-ID` + GN-004 + 人类签字并声明「已见结果」。

### 10.2 计划与判据

| 步骤 | 动作 | 判据 |
|---|---|---|
| E1 | 锁定 0.061 域 + 原始校准集/runs（不删 outlier） | 原始数据可复算；域标识明确 |
| E2 | **held-out 重测**（独立集，同一预注册阈值 0.06） | 仍 >0.06 → 该域 `UNDECIDABLE`；≤0.06 → 记录但不下调阈值 |
| E3 | **p50/p95 实证**：对每域在多次 run/seed/bootstrap 上计算 ECE 分布，报 p50/p95 与 95% CI（raw runs，不删 outlier） | p50/p95 可复算；CI 给出 |
| E4 | 追「刚好超」：样本量 / 分箱数 / seed / 域难度敏感度；判断是**边界抖动（CI 覆盖 0.06）**还是**系统性 >0.06** | 结论写「系统性 / 边界抖动 / 不可判定」 |
| E5 | 若系统性缺陷 → 登记修复项（不在本裁内自动闭合）；若边界抖动 → 仍维持阈值不放宽、标 `UNDECIDABLE`（不得因 CI 覆盖就放行） | 无事后改阈；结论有证据 |

- **红线**：0.06 不放宽；held-out 仍 >0.06 → 该域 `UNDECIDABLE`（不得写 PASS/FAIL）；p50/p95 用原始 runs，不删 outlier；禁止事后改阈。
- **p50/p95 说明**：ECE 本身是每个域的单一估计；「p50/p95」通过**重采样/多 seed/多次 run 的分布**取得，不是把单个 ECE 当分位数；若只能得单点，则明确标「单点、无分布」，不得伪造 p50/p95。

---

## 十一、D-12 · external oracle 三阶段接线

- **阶段 O-1（19 核心）**：A 八类本体 19 个核心 oracle（`A-CON/A-PROP/A-INT/A-PERF/A-FI/A-CONC/A-SEC/A-CAL`）；每 case `PASS/FAIL` 可判 + 红先证 `pair_ok` + 自检 pass。
- **阶段 O-2（29 红队）**：H0 4 / H1 6 / H2 10 / H3 4 / NEW 5；`expected_verdict → actual`；除真实不可判定外无 `UNDECIDABLE`。
- **阶段 O-3（B live）**：`B-DES-01..15` / `B-SCN-01..07` / `B-U-01..08`；真实提示词注入 + 八环逐环机判；**仅 UI 点选 ≠ 通过**。
- **O-4（FC27 抗灾）**：`A-ANTI-01..05` / `B-ANTI-01..05`；FC27-A..E 全 pass。
- **接线架构**（目标态，本叶不实现）：runner（spec 剧本）→ oracle registry（`tests/oracles/registry.py`）→ module14 真实实现 / 临时 FS / 受控子进程 → 证据 JSON。
- **verdict 合并**：未接线 / 无 `--execute-external` → `UNDECIDABLE(external_not_wired)`；oracle 超时 / 自检不成立 → `UNDECIDABLE`；任一 assertion 失败 → `FAIL`；全 pass + `pair_ok` + 自检 pass → `PASS`。
- **红线**：未接线保持 `UNDECIDABLE`，**禁人工点选替代**；不得把「剧本齐备」写成「产品通过」；正式执行经 F40。
- **当前状态**：external oracle **未接线**；A 通道带 external 的 case 仍 `UNDECIDABLE`（48/48 根因 = runner 只记录不执行 + external 红先证 `not_run` + B live 只做端口自检，**不是产品失败**）。

---

## 十二、D-13 · 统一 `cui.core` + 双适配

- **活性架构** = 统一底座 `cui.core` + `cui.adapters.opencode` / `cui.adapters.eurekaagent`；共享 core，差异仅在事件源 / scope / 生命周期 / 设置 / 治理边界。
- **Track A / Track B = 冻结历史**：只作历史引文 / 迁移输入；不得再写「Track A/B 未实现」作为活性计划；执行统一写 `cui.core` + 双适配。
- **术语清扫**：`branch_gap_audit`、部分 tasks 的「Track A/B 未实现」在后续变更档中改为活性口径（本叶只给重排，未越界改他文件）。
- **不影响**：已冻结 R1–R10；F7 术语单点。

---

## 十三、D-14 · V1.1 证据等级：只认执行级证据

- **V1.1 入口只认执行级证据**：`modules/模块14_崔判官系统/evidence/**` + oracle `result` + 器械 `selfcheck` + 红先证 `pair_ok` + F40 `time_wall`。
- **文档齐备**（spec/04/20/21 等）**只判「就绪」**，**不算闭合**；GN-004 无 HARD 也不等于人类 `[V]`。
- **A 口径**（确定性闭环）**不等于** FC19–FC29 / CP5 全量闭合；`[未实测]/UNDECIDABLE` 不得写成 PASS。
- **本叶自身**：本文件是规划/召回件，**按 D-14 只能判「就绪」，不算任何 FC/CP5 证据**。

---

## 十四、D-15 · 写面纪律

- **产品码 / 测试 / 证据只落** `modules/模块14_崔判官系统/**`；相邻面（f28 / 模块8 / U6 / cherry / U0）只经接口/弱边，不直接写。
- **新公共契约走 s0601**；不直接编辑 `public/**`；`_contract` 的 FC22 拆分 / §15 编号变更若涉及公共契约，需 s0601。
- **本叶写面**：仅 `f38-cui-panguan-system/**`（本 brief + 四锚/note append）；未写产品码 / current-note / public / rules / 根 AGENTS。
- **不改 `opencode/` 基线**。

---

## §B 全范围批次表（FC19–FC29）

> 批次 = 交付单元，不是日历。每批可并行/串行；`[P]` 表示与同批或相邻批在令牌不冲突时可并行。**表内状态一律 `未开始`（本叶只规划，不执行）。**

| 批次 | 覆盖 FC-WP | 内容 | 前置 | 护栏 + 资源门 | 独立证据 | 三值 | 回退 |
|---|---|---|---|---|---|---|---|
| **B1 核心/端口** | FC20 · WP7 | 13 端口（9 必需）+ 7 子模块 + 状态机 + 幂等/watermark/锁/背压/G8 + import 四零 | 无 | F40；本地；RSS<1GB | `evidence/wp7_core.json` + `import_boundary` | 未开始 | 回 `_contract §11.3` |
| **B2 全量 root/存储** | FC19 · WP8 | HAMT / 256 shard / shard Merkle / **proof 全量** / **split-merge** / GC / 迁移；550k 见 B8 | B1 | F40；小样本先；550k 逐轮授权 | `evidence/wp8_root*.json` + proof/merge/gc | 未开始 | 回 `11 §7.7`；`shard_count=1` 临时配置 |
| **B3 双适配 + 抗灾首跑** | FC21 · WP9 / FC27 · WP14 | opencode（+eurekaagent `[未实测]/seam`）；RTO/SA/稀疏/事件/五时点（小 fixture） | B1、B2 | F40；RTO/SA ≤300s；无 live 注入则 `UNDECIDABLE` | `wp9_adapters.json` + `cui_anti_disaster/*` | 未开始 | 关 sidecar；回最近绿点 |
| **B4a Python/C** | FC22a · WP10 | 纯 Python 核心 + C 库路径 + fallback + 可执行范围逐字节 | B2 | F40；本地 | `wp10_native.json`（a 段） | 未开始 | `CUI_NATIVE=off` |
| **B4b native（后置）** | FC22b · WP10 | PyO3 10 函数 + fuzz + 三平台 CI + wheel | B4a | F40；三平台 CI 另排 | `native/{equivalence,fuzz,packaging}.json` | 未开始（`[未实测]/seam`） | 纯 Python 回退 |
| **B5 IDE 时间线** | FC23 · WP11 | `cui.timeline/1.0.0` 8 方法 + get_content + 归因 + coverage + Monaco 保留 + 回退 12 行 | B1 | F40；不写 IDE 文件 | `evidence/wp11_ide.json` | 未开始 | 旧 baseline 只读 |
| **B6 开源 + 迁移** | FC24 / FC26 · WP12 | 协议/semver/可选依赖/安全默认/文档；KEEP/REFACTOR/RETIRE + 旧测试绿 | B1、B2、B3 | F40；静态为主 | `wp12_oss.json` / `wp12_migration.json` | 未开始 | 旧模块只读 |
| **B7 验证/红队/性能** | FC25 / FC28 / FC29 · WP13 | external oracle 三阶段（O-1/O-2/O-3/O-4）+ 红先证/自检 + 10/50/300 + 600s/150MB/1GB | B1–B6 对应 | F40；单案 ≤120s；整轮 ≤300s | `evidence/cui/verify/*` / `cui_perf/*` | 未开始 | 该案 `UNDECIDABLE` |
| **B8 全量 550k + RTO/SA 真测** | FC19 / FC27 · WP8/WP14 | 550k 冷建（streaming 重构后）；RTO/SA 真测（§六）；单目录最坏 | B2、B3、B4a | 600s/150MB/1GB；单轮≤300s；>300s 逐轮 `approval_ref`；>5min 另需人类授权 | `cui_perf/550k*.json` / `rto.json` / `sa.json` | 未开始（`[未实测]`） | 分片 ≤300s + 双口径；RSS>1GB 停手 |

**批次级红线**：
- 每批完成 = 该批判据通过，**≠ 全范围完成**；阶段门不得写成「全范围已完成」。
- 未实测/未接线一律 `[未实测]/UNDECIDABLE/seam`；不得写 PASS。
- `shard_count=1` 仅临时运行配置，不作 V1 通过判据。
- 550k / RTO / SA / live 进入前必须过资源门 + F40 + 逐轮授权（如需）。

---

## §R 记录召回结果汇总

| ID | 目标记录 | 召回结果 | 关键引用 | 缺口 |
|---|---|---|---|---|
| D-05 | `_contract §15` 原始设计 | **RECALLED** | `16A §15.1–15.12`（只读 export/默认关/非 root/`GitExportPort` 不计端口/`root_to_git` deprecated/不做 import） | 无（分歧清单空 → 不升 R） |
| D-06 | 550k/600s/150MB/1GB 特批 | **RECALLED（部分）** | `20261104_模块14_F38闭合口径裁决说明 §3.1/§3.1.1` + `03 §2.3` + `PREREG-CHG-06` + `550k_scaling.json` | 「由 subagent 执行」未见逐字 → 身份当前不可判定 |
| D-09 | 18.55% 复现/归因 | **数值 RECALLED，复现 PLANNED** | `02 V4.14` / `17A H-ALG-13`（0.129 / 0.190 / 0.1855） | 未复现；系统性线索方向已给（口径差 + 实现缺陷） |
| D-10 | 9.9 subagent 二次确认记录 | **未定位（记录缺失）** | `01 §2.2`（同义反复）/ `03 H-RD`（若要称恒等式须独立测 α_ret） | 记录缺失；给二次检索路径 + 双层标签/勘误 |
| D-11 | 0.061 域 held-out / p50/p95 | **数值 RECALLED，计划 PLANNED** | `02 V5.3`（0.028–0.061）/ `03 RK-1`（不放宽） | held-out 未重测；p50/p95 未实证 |

> **「记录缺失」处理**：不自行放宽、不假装坐实、不伪造 authority；给二次检索路径与「当前不可判定」状态。

---

## §U 未决 / 条件升级观察（当前不升 R）

| ID | 未决内容 | 升级条件 | 升级动作 |
|---|---|---|---|
| D-01/D-04 | 全范围 vs 缩范围 | **执行方要说服人类改窄**（非意图内工程取舍） | 独立 md 二次呈裁（R） |
| D-05 | V1 是否必须 import/export | 找回 §15 后仍与「V1 必须完整实现/import」冲突 | 独立 md → R |
| D-06 | 550k 记录口径 | 记录不可得且 `03 §2.3`/`PREREG-CHG-06` 无法复原 | 呈裁资源口径（R） |
| D-09 | 18.55% 复现失败且需改 V1.1 入口判据 | 复现失败 + 改入口判据（设计取舍） | 独立 md → R |
| D-10 | 9.9 升为模型预测 | 需把 9.9 从「口径命名常数」升为「模型预测」 | 呈裁（R）；仅文档勘误 → 不走 R |
| D-11 | 0.061 域 | 若归因为系统性缺陷且需改阈值 | 阈值不得放宽；修复项另登记，不自动闭合 |

> **当前均不是 R**；不得用「可能升级」为由停手。

---

## §W wall（本次静态作业）

- **性质**：纯静态只读 + 文档写入（本 brief + 四锚/note append）；**未跑测试、未起 dev、未跑 live、未启动 550k、未 spawn 子进程**。
- **wall**：自 `2026-11-07T18:23Z`（`2026-11-08 02:23` CST）开始写入；结束 `2026-11-07T18:25Z`（`2026-11-08 02:25` CST）；**文档写入/整理 wall ≈ 131s**（≤5min）。**文档整理耗时**，非仪器化精确计时（全会话含阅读，未仪器化），按 §4.13 v46 如实登记为「文档整理 wall」，不用于任何产品红/绿判据。
- **资源门**：静态文档，无重负载；未新增测试进程；符合 §4.16（无 spawn 门触发）。

## §声明

- 本文件**不宣称** f38 / V1.1 / FC19–FC29 / CP5 闭合；**不代** GN-004 裁决、**不代**人类 `[V]`。
- 未写 `current-note.md` / `public/**` / 产品码 / `.trae/rules/**` / 根 `AGENTS.md` / 用户 `DECISION_SHEET.md` / 其它支线文件；未跑 live、未起 dev、未测资源、未启动 550k。
- 所有未执行项按 `未开始 / 未实测 / UNDECIDABLE / seam` 登记；**未把「计划」写成「已通过」**。
- 落款：W2-D · 开工 `2026-11-07T18:23Z`（`2026-11-08 02:23` CST）；结束 `2026-11-07T18:25Z`（`2026-11-08 02:25` CST）；文档写入 wall ≈ 131s。

---

## §续接：W2-D2 静态实现件（append-only，2026-11-08）

- **接续件** = [`w2d2_oracle_brief.md`](./w2d2_oracle_brief.md)（W2-D2 叶）。落地：external oracle 静态 registry（D-12）、D-09 复现/归因 harness + **静态复算数值**、D-11 0.06/held-out/p50p95 harness、D-07 RTO/SA + 6 类灾难场景设计、D-01/D-04 全范围批次 + B 全量 shard/proof seam。
- **不改本文件既有结论**；本文件 §〇 D-09/D-11 的 `PLANNED` 状态在 `w2d2` 中细化为 `STATIC-COMPUTED`（D-09 数值）/ `DESIGNED`（D-11 harness），**仍未闭合**。
- **三值**：oracle 未接线；18.55% 未复现；held-out/p50p95/RTO/SA/550k 未执行/未实测。**不宣称闭合。**

---

## §续接：W2-D3 external oracle 接线件（append-only，2026-11-08）

- **接续件** = [`w2d3_oracle_wiring.md`](./w2d3_oracle_wiring.md)（W2-D3 叶）。落地：`scenarios/oracles/registry.py`（O-1 19 / O-2 29 / O-2b 6 / O-3 30 = 84 条 callable）；runner 三开关（默认关闭）；`refine/b_u_01_05.yaml` 补 B-U-01..05（`--list` 107，A77/B30）。
- **不改本文件既有结论**；W2-D2 的「未接线 UNDECIDABLE」在本文件细化为「结构接线完成 / fixture-ready 0 / 运行时 UNDECIDABLE」。
- **三值**：结构接线 84；fixture-ready 0；运行时 `UNDECIDABLE(external_not_wired)`；O-1/O-2/O-3 **均未通过**（无产品证据）；**不宣称闭合**。

---

## §续接：W2-D4 external oracle 可执行 fixture（append-only，2026-11-08）

- **接续件** = [`w2d4_oracle_fixture.md`](./w2d4_oracle_fixture.md)（W2-D4 叶）。落地：8 个真实 oracle callable（O-1 5 / O-2 3），经 F40 正式执行；registry `fixture_ready` **0 → 7**；全 84 求值 = **PASS 6 / FAIL 1 / UNDECIDABLE 77 / BLOCKED 0**。
- **不改本文件既有结论**；W2-D3 的「fixture-ready 0 / 全 UNDECIDABLE」在本文件细化为「8 案已执行、7 案 fixture-ready、其余仍 UNDECIDABLE」。
- **三值**：执行级完成；**f38 / V1.1 / FC / CP5 仍未闭合**；O-3 live 30 仍 `live_injection_executor_not_wired`；RTO/SA/550k 未实测/未授权；**不宣称闭合**。
