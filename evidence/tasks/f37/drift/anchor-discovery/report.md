# f37 锚点发现机制 · 研究报告（GL-AD 整合）

- 日期：2026-11-12
- 角色：中层 lead（GL-AD），由主线程派发；本报告为组级整合/收口产物
- 性质：**只做研究 + 设计，不写产品代码、不裁决契约、不宣称闭合**
- 结论对象为自建产物，已外置独立核验（见 §五）
- 写面：仅 `test_reports/f37/drift/anchor-discovery/**` + `.trae/specs/f37-anchor-discovery/**` + `.trae/documents/20261112_模块13_锚点发现机制设计研究.md`
- 未跑 dev/live；无网络；无 LLM 调用；单命令 ≤120s、总时长 ≤5min；无弹窗；无受保护路径写入

---

## 〇、结论速览

| 问题 | 结论 | 关键证据 |
|---|---|---|
| 原始 spec 是否明确表达「高性能锚点发现」意图？ | **否（明确层面）**。只有一条原则性硬口径与一个非目标，无机制、无作用集合定义、无验收判据 | `f37-homura-s-gun/spec.md:52`（O(1)/O(log n)）、`:61`（不做全量扫描）、C-HSG-1..21 无发现项 |
| 现有实现是否有「高性能发现」方案？ | **没有**。生产发现 = 逐 scope 前缀 `os.walk` + 只收 `.md` + cap=64 截断 + 逐文件解析；无持久索引、无增量、Merkle O(n²) | `u0_hsg_signal.py:767→624→435→389→header_declared.py:345`；1e5 外推扫描 ≈43–66s |
| 能否给 O(1)/O(log n)？ | **能，但须先定义语义**：首次/重建 Ω(N)；稳态检测 O(1)（根哈希/水位）；增量 O(Δ)；诊断 O(log A+k) | 见 §四「复杂度契约」 |
| 推荐方案 | **分级变更信号源（USN 为主 + 写路径快路径 + git 兜底）× MMR 新鲜度预言机 × 内容寻址 claim 缓存 × 待确认队列** | 见 §四 |
| 对 f37-drift-repair P1-9 的处置 | **作废**：显式清单/前缀/会话集不是发现机制；注入层「文档集合来源」退回发现机制层，待裁决后再实现 | 见 §六 |

---

## 一、意图考古结论（A-Intent）

### 1.1 有 / 无

**结论：无（明确层面）。** 原始 f37 spec 没有把「高性能锚点发现」写成意图/机制/验收项。唯一相关的是 §1.3 的一条**原则**和 §1.4 的一条**非目标**，二者张力未被裁决。

### 1.2 原文引文

| 主题 | 原文（唯一子串） | 文件:行 |
|---|---|---|
| 检测/诊断分离（唯一 O 记号） | 「**检测与诊断分离**：全局检测必须 O(1)/O(log n)；诊断按需拉取。」 | `.trae/specs/f37-homura-s-gun/spec.md:52` |
| 非目标：不做全量扫描 | 「不做全量历史扫描；不做每步注入；不做 ZK（现阶段负收益）。」 | 同上 `:61` |
| 只对声明了 claim 的文档负责 | 「不要求所有文档都成为锚点；只对"声明了 claim"的文档负责。」 | 同上 `:63` |
| 结构三件套（设计层） | 「完整性/版本：Merkle DAG……语义关系：类型化属性图……管辖：范围偏序（DAG/lattice，不是树）」 | 同上 `:179`–`:181` |
| 三件套是「已声明节点」的组织 | 「三层共享同一批内容寻址节点；视图是投影，不是三套数据。」 | 同上 `:183` |
| B7 的「锚点维度便宜」前提 | 「**便宜的维度 = 锚点数 A**：A=86；`c_stat = 5.8 µs/锚点`…⇒ **每趟全扫**」；「A=1k/10k 有显式拐点」 | `.trae/specs/f37-b7-reconcile-overhaul/spec.md:80`–`:81` |
| P1-9 现行处置（被人类否定） | 「**权威枚举源 = `core/scopes.yaml` 的 `derivation_rules`（路径前缀 → scope 的确定性映射）**；运行期候选集 = 会话 scope 对应 `allowed_path_prefixes` 下的 `.md`……**不得**以"扫描全仓 md"作为枚举源」 | `.trae/specs/f37-drift-repair/spec.md:220` |

### 1.3 Q2：机制还是原则？

**原则 + 数据结构，非机制。** §4.5 的 Merkle DAG / 属性图 / 范围偏序回答的是「节点**怎么组织与证明**」，不回答「节点**怎么被找到**」。L3 `readmodel.sqlite` / notary index 被定义为「可弃 / 可重建」缓存（`spec.md:152`、`:468`），其重建输入是**已知锚点集**——重建本身不产生发现能力。

### 1.4 Q3：现状假设

现状隐含假设 = **固定目录 + 固定 `.md` 类型 + registry 路径前缀 + 显式清单 + 会话 scope 绑定**。反例实证：5 份 F701 文档因路径不在 `f37/homura-s-gun` 前缀内 → 即使放开 cap 也发现不到（`impl/findings.md:140`）。

### 1.5 Q5：Homura 依赖方向

三目录 0 命中「基座 / 推理」；方向相反——I12/I13 把**合法性 / 完整性 / 正式化**最终责任集中到 Homura（`spec.md:90`–`:91`），人类裁决明确拒绝削权（`spec.md:497`）。唯一「降负担」是降**判断**负担（`anchor_validate` 确定性、无网络、无 LLM），**不降发现负担**。

---

## 二、实现考古结论（B-Impl，实测）

### 2.1 现有发现路径（调用链，file:line）

**没有 anchor registry/index。发现 = 目录前缀枚举 + 固定后缀 `*.md` + 逐文件正则/JSON 解析。** `scopes.yaml` 是 **scope（路径前缀）注册表**，不是锚点索引。

```
u0_hsg_signal.prepare_prompt                     modules/模块0_核适配层/u0_hsg_signal.py:767
└─ header_context                                 :624
   └─ capture_declared_docs                       :435
      ├─ enumerate_scope_documents                :389
      │  ├─ registry_scope_prefixes               :371   ← 读 scopes.yaml allowed_path_prefixes
      │  ├─ os.walk(base)                         :415
      │  │    · depth cap 6 / 只收 `.md` / 文件 cap 64   :417/:423/:281,:394
      │  └─ _load_registry_cached                 :348   ← 只缓存 scopes.yaml 解析
      └─ header_declared.extract_declared         :487 → extractors/header_declared.py:345
```

旁路路径：`ui/live_snapshot.load_anchors:147`（固定 `.anchors`、只收 `*.json`）、`anchor_validate.expand_inputs:1923`（`glob("*.md")`）。**发现链无 LLM/Homura 调用**；L3 是确定性注入/桩（`l3_llm_proposal.py:74,140`）。

### 2.2 复杂度与实测（135 份语料，verify 复跑）

| 规模 | 路径 | 实测/外推 | 性质 |
|---|---|---|---|
| 135 份 / 1,077,105 B | 全量枚举 + 解析 | 0.049–0.082s | 实测 |
| 135 | `anchor_validate` 全量（schema+全哈希） | 0.485s | 实测 |
| cap=64 | 生产发现（默认） | 0.094–0.103s / 64 候选 / **语料命中 0 份** | 实测（verify 确认） |
| cap=4096 | 生产发现 | 0.271–0.279s / **422 候选** | 实测 |
| 1,000 | 合成 flat 目录枚举 + 解析 | 0.433s | 实测 |
| 1e4 / 1e5 | 枚举+解析 | ≈4.3s / ≈43–66s | 外推 |
| 1e5 | `anchor_validate` 全量 | ≈359s | 外推 |
| Merkle 建树 125/250/500/1000 | `MerkleDAG.add_leaf` | 0.09/0.39/1.56/6.31s；500→1000 = **4.04×** | 实测（≈O(n²)） |
| Merkle 1e4 / 1e5 | 同上 | ≈707s / **≈19.6h** | 外推 |
| U1 11,004 events | watermark/replay/replay_fold | 11.1/111/109.8ms | 实测 |

**定性**：发现 = `O(N_files × (stat+read+parse))`，**每回合/每次调用重扫**；`MerkleDAG.add_leaf` 每次重算整根 = **O(n²)**；`prove` 用 `list.index` = **O(n)** 后再 O(log n) 路径。

### 2.3 O(1)/O(log n) 路径有无

| 候选 | 实际 | 可用于发现？ |
|---|---|---|
| `MerkleDAG._by_identity` dict | O(1) 查 | **否**：仅内存 DAG、建树 O(n²)、不落盘 |
| `SnapshotStore.load_snapshot` | 单文件读全量 | **否（未接线）**：全仓无生产消费者 |
| U1 账本 | 全文件线性扫 | 否（无 checkpoint→offset 索引） |
| mtime/watcher 增量 | 无 | 否 |

**结论：生产路径上不存在任何 O(1)/O(log n) 的锚点发现或查询路径。**

### 2.4 依赖分析

| 依赖 | 证据 | 后果 |
|---|---|---|
| 固定目录前缀 | `core/scopes.yaml:75-78` 仅 3 条；聚合 scope `f37` 的 `allowed_path_prefixes: []` | 前缀外锚点**不可发现**；聚合查询实测 **0 条** |
| 固定 `.md` | `u0_hsg_signal.py:423`、`anchor_validate.py:1931`、`h14_snapshot.py:68` | 非 md 载体不进发现；legacy 只收 `.json` |
| 容量上限 + 粗前缀 + 字典序 | cap=64 + `test_reports/f37/hsg/` 前缀下 401 份 `.md` | 默认 cap=64 时 135 语料 **0 命中**（verify 确认，剔 node_modules 仍 0） |
| 目录 junction 被跟随 | module13 `ui/node_modules` → module12 | 16 个依赖目录候选混入、占预算 |
| Homura 推理 | 发现链无 LLM | 发现**不依赖** Homura；覆盖面问题不能靠 Homura 补 |

### 2.5 缺口（按影响）

G1 无持久锚点索引；G2 无增量/变更检测；G3 候选上限截断；G4 聚合 scope 无边；G5 载体面过窄；G6 内容寻址构件不可查询（Merkle O(n²)、SnapshotStore 未接线）；G7 U1 账本无索引；G8 无「是否变化」短路；G9 无依赖目录忽略/语料清单。

> **关键事实**：当前 135 份规模**不是性能痛点**（0.14s）；**痛点是覆盖面（G3/G4/G5）与重复扫描（G1/G2）**。规模放大后目录遍历是主导项。

---

## 三、理论/设计考古结论（C-Theory）

- **理论只有原则，没有机制**：三篇论文 `.tex` 全量检索 `Merkle|lattice|property graph` = **0 命中**（verify 独立确认 132 个 .tex 0 命中）。锚点被定义为「外置约束」，七类是「下限而非上限」、未写死（`理论基础/AC技术报告/CN/sections/04_design.tex:179,216,224`）。
- **Merkle DAG / 属性图 / 范围偏序 = 已声明锚点的组织与证明层**，不能发现未声明锚点；对非标文档的唯一合法通道是「声明块 / 适配器注册 / 低可信提案 + 权威确认」（`f37 spec.md:250-265`）。
- **成本原则指向「禁全量扫描」**：检索成本属媒介强制、中间位置检索 70%→<50%、$2^k$ 枚举成本、开放空间穷举失效（`理论基础/长程实践…/03_sources.tex:62,66,81`；`AC…/04_design.tex:88`）。
- **六稿落点**：U1 = append-only 且**不反向依赖任何 Unit**（`六稿:309`）⇒ 不宜承载发现；U2 = 投影器注册表 + 断面查询 + 只读不干预（`六稿:261,685`）⇒ **唯一自然落点**；L3 可弃缓存承载索引物化。六稿未为「发现/索引」预留挂载点（属新增，须按 §4.11/rules-5 呈裁）。
- **必须由上层先裁的边界**：P-A 文档级 vs claim 级；P-B 发现 vs 声明；P-C 性能指标缺失（N 未定义）。

---

## 四、候选方案与推荐（E-Schemes + GL-AD 整合）

### 4.0 先把「发现」拆成三层（判据基座）

| 层 | 问题 | 天然复杂度 | 承担者 |
|---|---|---|---|
| **D1 文档级枚举** | 哪些文件**可能**是载体？ | 基线 O(N)；增量 O(Δ)；稳态检测 O(1) | **变更信号源** + 持久索引（**不是** Homura，**不是** LLM） |
| **D2 claim 级抽取** | 文件里哪段是声明？ | O(doc_bytes)，仅对命中变更文档 | 确定性提取器（L0/L1 可影响闭合；L2/L3 只提案） |
| **D3 变更检测/陈旧** | 自上次什么变了？还作不作数？ | O(Δ) / 纯检测 O(1) | 变更源 + 一致性对账 worker |

> **诚实下界**：对任意位置、任意类型的首次发现，**任何方案都不能低于 Ω(N)**——未被观测过的文件不可能被证明不含锚点。故本文 O(1)/O(log n) 一律指**稳态检测/查询**；首次/重建 O(N)，增量 O(Δ)。

### 4.1 四候选

| # | 方案 | 一句话 | 依赖固定目录 | 依赖 Homura 推理 | 稳态发现 |
|---|---|---|---|---|---|
| **S1** | 写路径自注册 + L3 投影索引 | 锚点写入经 Homura 单调写路径，写入即登记 | 否 | **是（写路径位置，非推理）** | O(1)/O(log A) |
| **S2** ★ | **文件系统变更日志（USN Journal/MFT）+ 内容寻址 L3 索引** | 用 OS 内核本就在维护的卷级变更流水当发现源，全卷任意文件 O(Δ) | 否 | 否 | O(Δ)+O(1) 命中 |
| **S3** | Git 对象树 + stat-cache 增量 + CAS | claim = f(blob_oid, extractor_ver)，复用 git index 快路径 | 否 | 否 | O(Δ_files) |
| **S4** | 增量 MMR + roaring 倒排 + bloom（正交索引层） | 把已发现集合变成 O(1)/O(log A) 可证索引；顺带修 O(n²) Merkle | 否 | 否 | 查询 O(1)/O(log A) |

**非显然方案 = S2（USN Journal）**：把「谁变了」外包给操作系统——不需要自造 watcher、不需要遍历目录、不需要每回合扫；OS 已为此付出记账成本，我们只复用。它覆盖**进程不在场/关机期间**的变更，天然解决陈旧问题。

### 4.2 推荐拓扑

```
发现层（D1/D3）
  S1 写路径自注册（权威 push 快路径，合法写入 0 延迟可查，前向覆盖 100%）
  S2 USN journal（OS push 兜底：legacy/旁路/关机期/非标目录全覆盖，O(Δ) 稳态）
  S3 git 增量（非 NTFS / 无卷权限环境的等价备选）
        │ Δ
        ▼
索引层（L3，可弃可重建）
  S4 增量 MMR（完整性/包含证明，修 O(n²)）+ roaring 倒排（scope×type×status, O(log A+k)）
     + bloom/cuckoo（O(1) 成员判定，bloom FP 需二次确认）
        │ 查询
        ▼
  pull: anchor_view / 信号卡（O(1) 全局检测 + O(log A+k) 诊断）
```

**推荐：S1 + S2 + S4（S3 兜底）**。理由：
- 只选 S1：会把「发现」变成「信任一条尚未被强制执行的纪律」（当前 5 份 F701 不可见即反例）。
- 只选 S2：需卷权限 + 常驻 worker，CI/容器/非 Windows 不可用；S1 是其零成本快路径。
- S4 必须有：没有 MMR/roaring，O(1)/O(log n) 只是口号；现有 O(n²) Merkle 在 1e5 直接不可用。
- **Homura 不被当作发现引擎**：发现产出「候选/提案」入 L3 待确认队列，Homura 只负责**正式化**（I12/I13）——这既守住「不能过度依赖 Homura 基座」，也不违反现行责任划分。

### 4.3 复杂度契约（把 C1 从原则变成可验收事实）

| 操作 | 复杂度 | 定义 |
|---|---|---|
| 首次发现 / 重建基线 | O(N)，N=需观测文件数 | 一次性，低优先级窗口 |
| 稳态增量发现 | O(Δ)，Δ=变更记录数 | 每回合热路径**不遍历目录** |
| 全局新鲜度检测 | **O(1)** | 比对持久根哈希 / `next_usn` / git tree oid |
| 按 id 查询 | O(1) | 哈希主键 |
| 范围诊断（scope×type×status） | O(log A+k) | roaring 倒排 |
| 成员判定 | O(1) | bloom（FP 二次确认）/ cuckoo |
| Merkle 追加 / 证明 | O(log A) | MMR（替换现 O(n²)） |

### 4.4 一致性与陈旧（四值，不静默）

`FRESH` / `STALE(rebaseline_required)` / `DEGRADED(watcher-only，可能漏关机期变更)` / `UNKNOWN`。
USN 落后超保留窗口 ⇒ 显式 `STALE(rebaseline_required)`，**绝不静默重建**；非 NTFS/无权限 ⇒ `DEGRADED` 并标注盲区。

### 4.5 与 f37 现有契约的关系

- I1/I5：索引是 L3 可弃投影，事件可进 U1；USN 原始记录**只入 L3**，U1 只记「发现/确认」治理事件 → 兼容（不违反 U1 低耦合）。
- I12/I13：发现 ≠ 正式化；候选入待确认队列，Homura 正式化 → 兼容。
- **X1 正面张力**：S2/S3 的一次性基线在字面上是「全量枚举」，与 `drift:220`「不得以扫描全仓 md 作为枚举源」冲突 → 须改述（见 OQ-A）。
- C12/C13：L2/L3 发现只提案，不影响闭合；L0 显式块可影响 → 分层（OQ-B）。
- C-HSG-14：MMR/roaring 直接服务 Merkle 包含证明 / roll-up / 范围偏序 → 正合。

### 4.6 开放问题（选择题化，供人类裁决）

- **OQ-A（基线扫描边界，最关键）**：是否允许「一次性全量基线 O(N) + 增量位点」？
  A1 允许，并把 D6 改述为「**禁止把全仓扫描作为每回合枚举源**」（推荐）｜A2 不允许（则任意非标锚点永久排除）｜A3 仅离线/低优先级窗口｜A4 分域允许。
- **OQ-B（发现结果权威等级）**：B1 仅提案，须 Homura 确认｜B2 分层：显式 `anchor-header` 块可影响闭合、自由文本/正则/LLM 只提案（推荐）｜B3 发现即认领（不推荐）。
- **OQ-C（发现源首选 / Homura 依赖上限）**：C1 S2 首选 + S1 快路径（推荐，需卷权限）｜C2 S1 首选｜C3 S3 首选｜C4 双源自动降级。
- **OQ-D（排名加权口径）**：D1 覆盖率/性能为主｜D2 部署可用性/零权限为主｜D3 契约零冲突为主。
- **OQ-E（发现→正式化边界）**：E1 发现器产出候选入 L3 待确认队列，Homura 批量确认（推荐）｜E2 只报告不落候选｜E3 L0 显式块直接入册。
- **OQ-F（索引落点）**：F1 单库 L3 `readmodel.sqlite` + U2 投影器注册（推荐）｜F2 独立 L3 库 + 独立 worker｜F3 不落盘（与 O(1) 冲突）。
- **OQ-G（陈旧/回绕语义）**：G1 落后超阈值 → 显式 `STALE(rebaseline_required)`（推荐）｜G2 静默重建（不推荐）｜G3 降级 watcher + 周期对账。
- **OQ-H（N 的定义与预算）**：N1 N=文档数（D1）｜N2 N=claim 数（A）｜N3 双指标分别定义（推荐，C18 明确预算非系统约束）。
- **OQ-I（文档级 vs claim 级，理论 P-A）**：I1 发现域含「未注册载体的文档级」需改 D6｜I2 仅「已注册载体内的 claim 级」（现口径）｜I3 分层：文档级用变更源、claim 级在文档内全文（推荐）。

---

## 五、独立核验结论（D-Verify）与 task_id 台账

### 5.1 核验结论

- **总判定：0 项 FAIL；1 项 UNDECIDABLE；1 项 GAP。** A/B/C/D 全部 PASS（除下列）。
- **B4-UNDECIDABLE**：`fsutil usn queryjournal D:` **未提权即成功**（journal 存在，Max 652.8MB / Delta 81.5MB）；但完整 `FSCTL_READ_USN_JOURNAL` 记录读取与权限**未测**。MMR/roaring 无标准库，`pyroaring`/`roaringbitmap`/`mmr`/`bloom_filter` **均未安装**（确定事实）。
- **D4-GAP**：schemes §八 未把「journal 回绕阈值」列入未验证清单（USN 权限、MMR/roaring 常数、SnapshotStore 接线均已标）。
- **复跑一致性**：语料 135/1,077,105B 完全一致；135 解析 0.0824→0.0491s；cap=64 0.0942→0.1025s（语料命中 **0** 确认）；cap=4096 422 候选一致；Merkle 500→1000 = 4.04×（O(n²) 成立）；U1 数字 ≤15% 偏差。
- **失实/夸饰（已在本报告吸收）**：① `impl/findings.md:99` 候选构成 module13 实为 **4**（非 5），423 与 422 不一致（轻微）；② S2「USN 需管理员」表述过强（queryjournal 未提权成功，完整读取未测）；③ X6 引 `theory/findings.md:256`，原文在 `六稿:309`；④ `measure_discovery.py` 的 U1 分支有既有 `ModuleNotFoundError` 缺陷（非本次回归）。

> 以上均已在本报告 §四/§五修正；设计结论不受影响（无 FAIL）。

### 5.2 task_id 台账（逐字捕获）

| 阶段 | 角色 | description | actual_agent_id（task_id） | 状态 |
|---|---|---|---|---|
| Wave1 | general | f37 意图考古叶 | `ses_e345f9396ffew6E6uQ4Q8h1ZCD` | 已完成 |
| Wave1 | general | f37 实现考古叶 | `ses_e345f81fbffeT9OK6SsEKl0sfv` | 已完成 |
| Wave1 | general | f37 理论考古叶 | `ses_e345f7237ffea7C72xY0azh13W` | 已完成 |
| Wave2 | general | f37 方案构造叶 | `ses_e344f4c8fffelcsO23TPvIHDvh` | 已完成 |
| Wave3 | general | f37 独立核验叶 | `ses_e344b6c6affes75VnQKexYEC4Y` | 已完成 |

（父子链：均由 GL-AD 拉起；无嵌套。续接任一节点用上表 `task_id`。）

---

## 六、对 f37-drift-repair 修复支线的处置（强制）

1. **P1-9 现行处置作废**：`.trae/specs/f37-drift-repair/spec.md:220` 把「文档集合来源」解成「显式清单（manifest + `RETIRED_CARRIERS`）+ 路径前缀映射（`derivation_rules`→`allowed_path_prefixes`）+ 会话 scope 集」三重钉死 + 禁全仓扫描——**人类已否定**。这不是发现机制，只是硬编码枚举源。
2. **归属回退**：注入层的「文档集合来源」应回到**发现机制层**（本设计的 D1/D3），**不由注入层自行钉死**。
3. **实现冻结**：在该支线按本方案裁决（OQ-A/B/C/E/F/H/I）落地前，**不得**再把「显式清单/前缀/会话集」作为闭合依据；相关实现等待本设计裁决后再做。
4. 本组**未写** `.trae/specs/f37-drift-repair/**`，仅在此登记处置建议。

---

## 七、写路径自证

- 已写：`test_reports/f37/drift/anchor-discovery/{report.md,intent/findings.md,impl/findings.md + measure_*.py/json,theory/findings.md,schemes/candidates.md,verify/verify.md + 复跑脚本/输出}`、`.trae/specs/f37-anchor-discovery/{spec.md,decision.md}`、`.trae/documents/20261112_模块13_锚点发现机制设计研究.md`。
- 未写：`public/**`、`.eureka/**`、`.anchors/**`、`modules/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/f37-homura-s-gun/**`、`.trae/specs/f37-drift-repair/**`、`.trae/specs/f37-b7-reconcile-overhaul/**`。

---

## 八、附件索引

| 文件 | 内容 |
|---|---|
| `intent/findings.md` | A-Intent 意图考古（引文表） |
| `impl/findings.md` + `impl/measure_*.py/.json` | B-Impl 实现考古 + 只读实测 |
| `theory/findings.md` | C-Theory 理论/设计考古（59 条引文） |
| `schemes/candidates.md` | E-Schemes 4 候选 + 推荐 + 开放问题 |
| `verify/verify.md` + `verify/*` | D-Verify 独立核验 + 复跑证据 |
| `.trae/specs/f37-anchor-discovery/spec.md` | 设计 spec（定形面） |
| `.trae/specs/f37-anchor-discovery/decision.md` | 决策表 + 开放问题（供人类呈裁） |
