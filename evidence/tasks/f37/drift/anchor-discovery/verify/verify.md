# f37 锚点发现机制 · D-Verify 独立核验报告

- 日期：2026-11-12
- 角色：叶（只读独立核验 D-Verify），由 GL-AD 派发
- 已加载/召回：`G0-zero-mask-meta-discipline-ritual`（叶角色，读 `references/leaf.md`）+ M4/TSL 纪律块
- 方法：逐条回查原文 `file:line`；复跑脚本**复制到 `verify/` 后运行**（`impl/` 原产物未被覆盖）；原始输出落 `verify/`
- 纪律：无 dev/live、无网络、无 LLM；单命令 ≤120s（脚本内建 105s/90s 墙）、本叶总时长 <5min；未写任何受保护路径
- 性质：**只给原始材料 + match/mismatch 判读**；不做产品红/绿裁决、不重新设计、不裁决方案

---

## 一、核验总表

### A. 意图引文（intent/findings.md）

| # | 主张 | 方法 | 原始证据 | 判定 |
|---|---|---|---|---|
| A1 | `f37-homura-s-gun/spec.md:52` = 「全局检测必须 O(1)/O(log n)；诊断按需拉取」 | 逐字读 L52 | 「- **检测与诊断分离**：全局检测必须 O(1)/O(log n)；诊断按需拉取。」（原文逐字命中） | **PASS** |
| A2 | `spec.md:61`「不做全量历史扫描」 | 逐字读 L61 | 「- 不做全量历史扫描；不做每步注入；不做 ZK（现阶段负收益）。」 | **PASS** |
| A3 | `spec.md:183`「三层共享同一批内容寻址节点；视图是投影」 | 逐字读 L179-185 | L183：「- 三层共享同一批内容寻址节点；视图是投影，不是三套数据。」（L179-181 为 Merkle DAG / 类型化属性图 / 范围偏序） | **PASS** |
| A4 | `f37-b7-reconcile-overhaul/spec.md:80-81`「每趟全扫 / A=1k/10k 有显式拐点」 | 逐字读 L76-82 | L80：「便宜的维度 = 锚点数 A：A=86……⇒ **每趟全扫**」；L81：「A=1k/10k 有显式拐点（目录通知/回退全扫）」 | **PASS** |
| A5 | `f37-drift-repair/spec.md:220` P1-9 原文 = 「权威枚举源 = scopes.yaml 的 derivation_rules…不得以"扫描全仓 md"作为枚举源」 | 逐字读 L220（表格行） | L220 同时含「**权威枚举源 = `core/scopes.yaml` 的 `derivation_rules`（路径前缀 → scope 的确定性映射）**」与「**不得**以"扫描全仓 md"作为枚举源。」 | **PASS** |

> 附带抽查（非 checklist 必填）：I9/L87、I12/L90、I13/L91、L302、L497、L535-536、L539、L147-152 均与 intent/findings.md 引文一致。

### B. 实现实测（impl/findings.md + 复跑）

| # | 主张 | 方法 | 复跑原始值 vs 声称值 | 判定 |
|---|---|---|---|---|
| B1 | 135 文件；135 全量枚举+解析 0.0824s；cap=64 生产发现 0.0942s；cap=4096 → 422 候选 0.2791s | 复制 `measure_discovery.py` 到 `verify/` 复跑 | 总数 **135**（86+44+5，1,077,105B）；135 解析 **0.0491s**（stage wall 0.0939s）vs 0.0824s；cap=64 **0.1025s** / 64 候选 vs 0.0942s；cap=4096 **0.2707s** / **422** vs 0.2791s | **PASS**（数量全对；最大偏差 0.0824/0.0491≈1.68×，未超 2×） |
| B2 | Merkle 125/250/500/1000 = 0.0935/0.381/1.4809/7.067s，O(n²) | 复制 `measure_fixup.py` 复跑 | **0.0925 / 0.3921 / 1.562 / 6.3109s**；500→1000 = **4.04×**（impl 原跑 3.98×，声称值推算 4.77×） | **PASS**（各点差 ≤12.6%；增长比 ≈4 确认 O(n²)） |
| B3 | 默认 cap=64 时 135 份语料在前 64 里命中 **0** 份 | 复跑 `measure_fixup.py:J` + `measure_junction.py` | `corpus_in_first64 = 0`；`corpus_in_first64_without_node_modules = 0`；`corpus_in_scope = 130`；`scope_candidates_full = 422` | **PASS**（原始命中数 = 0，剔 node_modules 后仍 0） |
| B4 | USN journal 可读性未验证；MMR/roaring 可用性未验证 | `fsutil usn queryjournal D:`（只读）；Python 查已安装实现 | **USN：可读**（未提权即成功）→ ID `0x01d9f89690c9218f`，Maximum Size 652.8MB，Allocation Delta 81.5MB，NextUsn 两次运行间增长（日志活跃）；**MMR/roaring：无标准库实现，`pyroaring`/`roaringbitmap`/`mmr`/`bloom_filter` 等均未安装** | **PASS（USN 元数据可读）**；完整 `FSCTL_READ_USN_JOURNAL` 记录读取 **UNDECIDABLE（未测）**；MMR/roaring“无现成实现”= **确定事实（否）** |

> B4 补充：`measure_discovery.py` 的 `G_u1_ledger_scan` 复跑报 `ModuleNotFoundError: u1_governance_ledger`。核对 `impl/measure_raw.json` 原跑同样为 `status=error`——**这是脚本既有缺陷（U1_DIR 未加入 sys.path），不是本次回归**；impl 引用的 U1 数字来自 `measure_fixup.py:I`，该 stage 复跑正常（见下）。
> U1 复跑（measure_fixup.py:I）：watermark **11.1ms** vs 9.7ms；replay miss **111ms** vs 112ms；replay_fold hit **109.8ms** vs 101ms（均 <15% 偏差）。

### C. 理论引文（theory/findings.md）

| # | 主张 | 方法 | 原始证据 | 判定 |
|---|---|---|---|---|
| C1 | 三篇论文 `.tex` 检索 `Merkle|lattice|property graph` = **0 命中** | PowerShell 全量 `Select-String`（既有 132 个 `.tex`） | **大小写敏感 0 行 / 不敏感 0 行**；`tex_files=132` | **PASS** |
| C2 | 「U1 不反向依赖任何 Unit」在六稿有原文定位 | 读 `六稿:303-310` | L309：「2. **只有 U1 被所有人写**（虚线单向指入），但 U1 不反向依赖任何 Unit。」 | **PASS** |
| C3 | 「Merkle DAG/属性图/范围偏序是已声明锚点的组织与证明层，不能发现未声明锚点」有原文支撑 | 找 2-3 条支撑引文 | ① `spec.md:179-181`：三种结构职责 = 完整性/版本、语义关系、管辖；② `spec.md:183`：三层共享**同一批内容寻址节点**，视图是投影；③ `spec.md:201-202`「每个承载锚点的文档最多一个 fenced `anchor` JSON 块；不引入 sidecar」+ `spec.md:63`「只对"声明了 claim"的文档负责」；④ `spec.md:171` anchor root = 叶子 `(content_hash, generation, scope, status)` 的 Merkle 根 | **PASS**（结论是“组织/证明层”的合理归纳；原文未出现“发现”职能） |

### D. 方案假设与复杂度（schemes/candidates.md）

| # | 主张 | 方法 | 结果 | 判定 |
|---|---|---|---|---|
| D1 | §〇「对任意位置任意类型锚点首次发现不能低于 Ω(N)」成立 | 逻辑检查 + 反例寻找 | 成立（**最坏情况下界**）：无先验信息时，未观测文件无法证明不含锚点；OS 索引（USN/MFT）只把 Ω(N) 的观测成本前移给 OS，首次基线仍是 O(N)；内容寻址/布隆只能给“近似存在性”，且填充仍需 Ω(N)。**注意**：(a) 其对 N 的定义（“需观测的文件数”）近乎同义反复；(b) 仅约束首次/最坏情况，稳态 O(1) 与增量 O(Δ) 不在其限（文中已自述）| **PASS（带界定）** |
| D2 | MMR 摊还 O(log n)；roaring O(log A+k)；bloom O(1) 但有 FP | 通行定义常识核对（无外部资料，按本域常识标注） | MMR：**可接受的上界**（严格：每次 append 摊销哈希合并近 O(1)，维护 peaks / 取根 O(log n)，最坏单次 O(log n)）；roaring：**简化表述**（纯 roaring 集合运算为 O(容器数)=O(A/2^16)，rank/select O(log 容器数)；scheme 写的是「B-tree/roaring」即索引查找 O(log A)+输出 O(k)，可接受）；bloom：**正确**（常数哈希函数下 O(1)，有 FP） | **PASS（MMR/bloom 无异议；roaring 为近似表述）** |
| D3 | §六 X1/X3/X6 引文与原文一致 | 逐条回查 | X1：`drift/spec.md:220` 禁令命中 + `f37/spec.md:61` 命中；X3：`spec.md:250-257` L2「不可以，只提案」、L3「不可以，须确认」，L0/L1 可；X6：`六稿:309` 命中（schemes 引 `theory/findings.md:256` 为二手，原文在 `六稿:309`）| **PASS**（X6 为二手引文，非失实） |
| D4 | schemes 所有未验证假设均显式标为未验证 | 对照 §八 与正文 | USN 权限/可读性：已标 ✓；MMR/roaring 常数：已标 ✓；SnapshotStore 接线：已标 ✓；**journal 回绕阈值：未列入 §八 未验证清单** → **GAP** | **PASS（1 处 gap）** |

> D4 附：本次 `queryjournal` 证明 USN 元数据**未提权可读**，schemes 中「读 USN 通常需管理员/`SeBackupPrivilege`」作为**部署硬门**属**过强表述**（至少对元数据查询不成立；完整记录枚举未测）。另 `SnapshotStore` 全仓仅有定义（`core/snapshot.py:271`、`core/api.py:163`、`core/INTERFACES.md:39`），无生产消费者——与 impl 结论一致。

---

## 二、复跑关键数字 vs 声称数字

| 指标 | 声称 | 复跑 | 偏差 |
|---|---|---|---|
| 语料文件数 | 135 | **135** | 0 |
| 语料字节 | 1,077,105 | **1,077,105** | 0 |
| 135 解析耗时 | 0.0824s | **0.0491s**（stage 0.0939s） | 0.60× |
| cap=64 生产发现 | 0.0942s / 64 | **0.1025s / 64** | 1.09× |
| cap=4096 生产发现 | 0.2791s / 422 | **0.2707s / 422** | 0.97× |
| corpus∩前64 | 0 | **0** | — |
| corpus∩前64（剔 node_modules） | 0 | **0** | — |
| Merkle 125/250/500/1000 | 0.0935/0.381/1.4809/7.067s | **0.0925/0.3921/1.562/6.3109s** | ≤12.6% |
| Merkle 500→1000 增长比 | 4.77× | **4.04×** | 均 ≈4 ⇒ O(n²) |
| U1 watermark / replay miss / fold hit | 9.7/112/101ms | **11.1/111/109.8ms** | ≤15% |
| 1000 合成目录扫描 | 0.4331s（glob 0.0071+parse 0.4260） | **0.4157s（glob 0.0057+extract 0.4099）** | ≤4% |
| 论文 Merkle/lattice/property graph 命中 | 0 | **0**（132 tex） | — |

---

## 三、失实 / 夸饰 / 引文漂移清单

1. **（数值失实，轻微）`impl/findings.md:99` 候选构成计数错误**：原文写「7 `.trae/specs/...` + **5** 真实 module13 文档 + 16 node_modules + 395 hsg」，但 7+5+16+395 = **423 ≠ 422**。复跑分桶：`.trae/specs` = **7**、`module13` 实为 **4**、node_modules = **16**、`test_reports/f37/hsg` = **395**，合计 **422**。即「5 真实 module13」应为 **4**。（不影响 B1/B3 的 422 总数结论）
2. **（表述过强）`schemes/candidates.md` S2 失败模式 1「USN 读盘需卷句柄（通常管理员 / SeBackupPrivilege）· 这是部署硬门」**：本次只读 `queryjournal` **未提权成功**。元数据查询不需要管理员；完整 USN 记录读取（FSCTL_READ_USN_JOURNAL）未测，故“硬门”应降级为“完整枚举可能需权限/未验证”。
3. **（未标为未验证的假设，gap）journal 回绕阈值**：S2 失败模式 2 描述了回绕，但 §八「未验证」清单**未列**该阈值；本次实测可提供原始事实（Maximum Size 652.8MB / Allocation Delta 81.5MB），具体 rebaseline 阈值仍是未定设计量。
4. **（二手引文，非失实）X6** 引 `theory/findings.md:256` 而非原文 `六稿:309`；语义一致。
5. **（脚本既有缺陷，非本次回归）`measure_discovery.py` 的 `G_u1_ledger_scan` 必报 `ModuleNotFoundError`**：`impl/measure_raw.json` 原跑同样 error；U1 数字实际来自 `measure_fixup.py`。建议后续修正脚本（非本次写面）。

> 未发现：A 组引文逐字漂移、C1 的“0 命中”被推翻、B3 的“0 命中”被推翻、Merkle O(n²) 主张被推翻。

---

## 四、schemes 未验证假设清单

| 假设 | 是否显式标未验证 | 本次核验 |
|---|---|---|
| USN journal 在本机可读 / 权限 | **是**（§八） | 元数据查询**可读**（未提权）；完整记录读取 **UNDECIDABLE** |
| journal 回绕阈值 / rebaseline 门槛 | **否（gap）** | 原始事实：Max 652.8MB / Delta 81.5MB；阈值仍未定 |
| MMR / roaring 实际常数 | **是**（§八） | 无标准库/已安装实现（`pyroaring` 等均 False）⇒ 常数未测属实 |
| `SnapshotStore` 接线可行性 | **是**（§八） | 全仓仅有定义，无生产消费者（与 impl 一致） |
| 仓库为 git 工作区 | 正文称“实测存在” | **成立**：`.git` 存在，`git rev-parse --is-inside-work-tree` = true |
| “drift 期块已挪到文档头” | 正文引 `drift:201-206` | **成立**：`drift/spec.md:201`「anchor-header 块（唯一，顶部）」 |
| “Everything 以 MFT 索引数百万文件” | 未标（外部事实） | 未核（非本机可判，属常识性外部引用） |

---

## 五、证据路径

| 对象 | 路径 |
|---|---|
| 复跑脚本（副本） | `verify/measure_discovery.py`、`verify/measure_fixup.py`、`verify/measure_junction.py`、`verify/bucket_422.py` |
| 复跑原始输出 | `verify/measure_raw.json`、`verify/measure_fixup.json`、`verify/measure_junction.json` |
| USN 证据 | `verify/usn_queryjournal.txt` |
| 前序叶产物（只读，未改） | `../intent/findings.md`、`../impl/findings.md`、`../theory/findings.md`、`../schemes/candidates.md` |

---

## 六、边界与局限（不冒充闭合）

1. 本叶只做**核验**，不做产品红/绿，不裁决 X1/X2 等需求口径冲突。
2. B4 的 USN 结论仅覆盖 `fsutil usn queryjournal`（元数据）；`FSCTL_READ_USN_JOURNAL` / `FSCTL_ENUM_USN_DATA` 的完整枚举与权限**未测**（UNDECIDABLE），未提权、未改卷。
3. 计时数字受机器负载影响；B1/B2 以“数量一致 + 偏差 <2× + 增长比 ≈4”判 PASS，非逐毫秒复刻。
4. C3 是“原文支撑是否存在”的判读，不是对方案能力的证明；原文本无“发现”职能表述。
5. 写面仅 `verify/**`；未写 `public/**`、`.eureka/**`、`.anchors/**`、`modules/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/**`，也未覆盖前序叶产物。
