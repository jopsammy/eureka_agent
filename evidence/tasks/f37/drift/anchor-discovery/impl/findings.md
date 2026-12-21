# f37 锚点发现机制 · 实现考古（B-Impl，只读实测）

- 日期：2026-11-12
- 角色：叶（只读实现考古 + 只读测量脚本）
- 测量脚本：`impl/measure_discovery.py`、`impl/measure_fixup.py`、`impl/measure_junction.py`
- 原始输出：`impl/measure_raw.json`、`impl/measure_fixup.json`、`impl/measure_junction.json`（辅助视图 `impl/_overlap_view.txt`）
- 纪律：无 dev/live、无网络、无 LLM；脚本内 `time.monotonic()` + `threading.Timer` 硬墙（105s / 90s），单次实测总时长 9.03s + 9.76s ≤5min；未写任何产品文件。

---

## ① 当前“锚点发现”到底怎么做（调用链，file:line）

结论：**没有 anchor registry / index；发现 = 目录前缀枚举 + 固定后缀 `*.md` + 逐文件正则/JSON 解析**。`scopes.yaml` 是 **scope 注册表（路径前缀 → scope）**，不是锚点索引。

### 路径 1：agent 每回合的“锚点声明头发现”（生产路径）

```
u0_hsg_signal.prepare_prompt                      modules/模块0_核适配层/u0_hsg_signal.py:767
└─ header_context                                  :624
   └─ capture_declared_docs                        :435
      ├─ enumerate_scope_documents                 :389
      │  ├─ registry_scope_prefixes                :371   ← 读 scopes.yaml 的 allowed_path_prefixes
      │  ├─ os.walk(base)                          :415   ← 逐目录遍历
      │  │    · depth cap 6                        :417 (HEADER_SCAN_MAX_DEPTH, :282)
      │  │    · 只收 `.md`                          :423
      │  │    · 文件上限 64（默认）                  :281 HEADER_SCAN_MAX_FILES / :394
      │  └─ _load_registry_cached                  :348   ← 只缓存 scopes.yaml 解析（mtime+size）
      └─ header_declared.extract_declared(root/rel):487
         └─ extractors/header_declared.py:345
            ├─ scan_blocks                        :167   ← ```anchor-header / ```anchor 围栏正则
            ├─ json.loads(block.content)          ← 块内 JSON
            └─ compute_body_hash                  :222   ← 全文去块后 SHA256
```

关键点：这是 **per-scope 有界遍历**，不是全仓扫描；候选集只来自 `scopes.yaml` 的 `allowed_path_prefixes`（`f37/homura-s-gun` 只有 3 条前缀，见 `core/scopes.yaml:75-78`）。

### 路径 2：legacy 锚点集投影（快照/UI 生产）

```
ui/live_snapshot.load_inputs                      modules/模块13_Homura-s-gun锚点契约/ui/live_snapshot.py:355
├─ load_anchors                                   :147
│  ├─ hash_tree                                   :97   ← os.listdir(directory) :99 + 逐文件 SHA256
│  └─ 只收 `*.json`                               :151
├─ load_draft                                     :269  → extract_l0(...) :271
│  └─ extractors/l0_declared.py:162                ← 旧 ```anchor 围栏解析（L0）
└─ load_ledger                                    :330  ← 5.6MB events.jsonl 逐行 json.loads（:340-349）
```

`ui/h14_snapshot.load_claims` 亦为固定目录 `sorted(doc_dir.glob("*.md"))`（`ui/h14_snapshot.py:64-81`）。

### 路径 3：校验/漂移扫描（测试与工具路径）

```
anchor_validate.validate_paths                     modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py:1961
├─ expand_inputs                                   :1923
│  └─ p.is_dir() → sorted(p.glob("*.md"))           :1930-1933  ← 固定后缀
└─ validate_document（逐文件）                      :1690
```

调用方（如 `test_reports/f37/drift/wp2/wp2_corpus.py:76-89`）以 **硬编码目录列表 + `glob("*.md")`** 给出语料；没有任何“自动发现”入口。

### 路径 4：事件账本查询（不是锚点发现，但常被当作“查状态”路径）

```
u1_governance_ledger.replay / replay_fold / watermark   modules/模块1_治理事件日志/u1_governance_ledger.py:179 / :192 / :209
└─ _replay_fold                                   :649  ← 全文件线性扫，按 checkpoint_ref 过滤
└─ _watermark                                     :684  ← 全文件逐行数 seq / committed_bytes
```

### 是否“推给 Homura”？

- **发现阶段不调用 Homura，也不调用任何 LLM**。L3 是确定性注入/桩：`extractors/l3_llm_proposal.py:74`（接收 injected candidates）+ `deterministic_stub_candidates`（`:140`）。
- Homura 是**下游消费者/状态写者**（`scope_hint.apply_scope_hints` 只在记录上标 `unknown_scope_rejected_from_active_set`，`extractors/scope_hint.py:121-146`）；发现结果先被扫出来，才谈同化/修正。
- 固定清单 `core/retired_carriers.py` 是显式逐条 manifest（模块自述 “never a pattern”），不是发现器。

---

## ② 复杂度与 135 份语料实测

### 语料形态（实测，`measure_raw.json` stage A）

| 项 | 值 |
|---|---|
| `new_standard/documents/*.md` | 86 |
| `h14/documents/*.md` | 44 |
| `F701_eureka-prokaryon/*.md` | 5 |
| 合计 | **135 文件** |
| 合计字节 | **1,077,105 B**（均值 7,978.6 B） |

### 扫描成本表（标注实测/外推）

| 规模 | 路径 | 结果 | 性质 |
|---|---|---|---|
| 135 | 目录枚举 + `extract_declared`（135 文件全量） | **0.0824s**（0.61ms/文件均值；p50 0.53ms；p95 1.28ms；max 3.53ms） | 实测 |
| 135 | 同上 + 目录 glob/stat（stage 壁钟） | **0.1428s** | 实测 |
| 135 | `anchor_validate.validate_paths`（schema + `hash_scope=all`） | **0.4852s**（135 claims；21 条 L-03 已知残差） | 实测 |
| 64 | 生产发现（`f37/homura-s-gun`，默认 cap=64） | **0.0942s** / 64 候选 / 1 份 header | 实测 |
| 422 | 生产发现（同 scope，cap=4096） | **0.2791s** | 实测 |
| 422 → 构成 | 7 `.trae/specs/...` + 5 真实 module13 文档 + **16 经 junction 进入 `modules/模块12/.../node_modules`** + 395 `test_reports/f37/hsg/**.md` | 其中 corpus 130，其余 265 为 h01/h02/... 等测试夹具 | 实测（`measure_junction.json`） |
| 1,000 | 合成目录：flat `glob("*.md")` + `extract_declared` | **0.4331s**（glob 0.0071s + parse 0.4260s；0.433ms/文件） | 实测（临时目录，已清理） |
| 1,000 | 纯解析（同文本重复 1000 次） | 0.2087s（0.209ms/次） | 实测 |
| 2,000 | 纯解析 | 0.5191s（0.260ms/次） | 实测 |
| 10,000 | 目录枚举+解析（按 1,000 实测线性外推） | **≈4.3s** | 外推 |
| 100,000 | 同上 | **≈43s** | 外推 |
| 100,000 | 生产式 `os.walk` 遍历（按 422 候选 0.279s 的 0.66ms/文件外推） | **≈66s**（目录结构相关） | 外推 |
| 100,000 | `anchor_validate` 全量（按 135=0.485s 线性外推） | **≈359s** | 外推 |
| 11,004 events | U1 `watermark()` / `replay()` miss / `replay_fold()` hit | 9.7ms / 112ms / 101ms（5.64MB 账本） | 实测 |
| 1e6 events | U1 单次 replay（线性外推） | **≈10s** | 外推 |
| Merkle 建树 125 / 250 / 500 / 1000 | `MerkleDAG.add_leaf` | 0.0935 / 0.381 / 1.4809 / **7.067s** | 实测 |
| Merkle 建树 1e4 / 1e5 | 同上（500→1000 增长 4.77×，确认 O(n²)） | **≈707s / ≈70,700s（≈19.6h）** | 外推 |

> 说明：`measure_raw.json` 的 `F_validator_135` 观测到 21 条 `L-03` block（135 文件）。这是 WP2 自己登记过的已知残差类别（WP2 对 217 文件预期 L-03=37，`wp2_corpus.py:249-265`），**本次只作为“扫描确实执行”的观测记录，不据此判产品红/绿**。

**复杂度定性**：
- 发现 = `O(N_files × (stat + read + parse))` ≈ `O(total_bytes)`，**每回合/每次调用重扫**。
- `scope_hint.resolve_scope` 每次调用都重建索引（`_registry_index`，`scope_hint.py:49-62,65-75`）⇒ `O(#scopes)`/次；`derive_scope` 线性扫 `derivation_rules`（`:91-118`）。
- `MerkleDAG.add_leaf` 每次重算整棵根（`merkle.py:165-179`，`:178 _mth(self._hashes)`）⇒ **O(n²)**；`prove` 用 `self._hashes.index(digest)`（`:209`）⇒ **O(n)** 查找后才 O(log n) 路径。

---

## ③ 是否存在 O(1) / O(log n) 的发现/查询路径？

| 候选 | 实际 | 是否可用于“锚点发现” |
|---|---|---|
| `MerkleDAG._by_identity` dict（`merkle.py:161`） | `contains` / `commit_of` = **O(1)** | **否**：只在已建好的内存 DAG 里按 `(anchor_id, generation)` 查；建树本身 O(n²)，且不落盘/不跨进程复用 |
| `MerkleDAG.prove` | `list.index` = **O(n)** + 审计路径 O(log n) | 否（且慢，n=1000 实测 15.4ms） |
| `SnapshotStore.load_snapshot`（`core/snapshot.py:319`） | 读**单个**快照文件 + O(#leaves) 反序列化/校验；**无需目录扫描** | **否（未接线）**：全仓 grep 无任何生产消费者（仅 module13 自身协议/测试 harness 用） |
| `scopes.yaml` 注册表 | scope 解析 O(1)（dict，但每次重建）；派生 O(#rules) | 否：是 **scope** 索引，不是锚点索引 |
| U1 账本 | 无索引；`replay`/`replay_fold` 全文件线性扫；只有 seq/watermark | 否 |
| 文件系统 watcher / mtime 增量 | 无（module13 内仅 schema/registry 的 mtime 缓存，`anchor_validate.py:281-309`） | 否 |

**结论：生产路径上不存在任何 O(1)/O(log n) 的锚点发现或查询路径。** 唯一真实的 O(1) 是内存 DAG 的 identity dict，但其建树成本是 O(n²) 且不持久化。

---

## ④ 依赖分析（目录 / 文件类型 / Homura）

| 依赖 | 证据 | 后果 |
|---|---|---|
| **固定目录前缀** | `core/scopes.yaml:75-78` 仅 3 条 `allowed_path_prefixes`；`u0_hsg_signal.enumerate_scope_documents:389-432` 只走这些前缀 | 前缀外的锚点**不可发现**；实测 135 中仅 130 落在 `f37/homura-s-gun` 前缀内，**5 份 F701 文档（`.eureka/.anchors/specs/...`）即使 cap 放开也发现不到** |
| **聚合 scope 无边** | `scopes.yaml:60` `f37` 的 `allowed_path_prefixes: []` | 实测 `enumerate_scope_documents("f37", 4096)` = **0 条** |
| **容量上限 + 粗前缀 + 字典序** | `HEADER_SCAN_MAX_FILES=64`（`u0_hsg_signal.py:281`）、`HEADER_SCAN_MAX_DEPTH=6`（`:282`）；`test_reports/f37/hsg/` 前缀下共 **401** 份 `.md`（corpus 仅 130） | 实测：默认 cap=64 时，135 份语料在候选前 64 名中命中 **0 份**；即使剔除 node_modules 仍为 **0**（前 64 落在 `ch1/ch2/gl0/h00/h01` 等夹具，尚未走到 `h14`/`new_standard`）；扫 64 份只得到 1 份 header ⇒ **生产路径当前实际“看不见”这 135 份** |
| **目录 junction 被跟随** | `modules/模块13_.../ui/node_modules` 是指向 `modules/模块12_集群树可视化/node_modules` 的 junction（`measure_junction.json`）；`os.walk` 跟随；dirnames 仅过滤 `.` 前缀与 `__pycache__` | 16 个 module12 node_modules `README.md` 混入候选并占用预算；无 `node_modules`/依赖目录忽略策略 |
| **固定文件类型 `.md`** | `u0_hsg_signal.py:423`、`anchor_validate.py:1931`、`h14_snapshot.py:68` | 非 md 载体不进入发现；legacy 快照路径则只收 `*.json`（`live_snapshot.py:151`）——两套发现各锁一种后缀，互不覆盖 |
| **Homura 推理** | 发现链无 LLM/Homura 调用；L2 仅标 `requires_homura_confirmation`（`extractors/l2_pattern.py:98-103`）；L3 为注入/确定性桩（`l3_llm_proposal.py:74,140`） | 发现不依赖 Homura；Homura 是发现之后的同化/修正者。发现的**覆盖面**问题不能靠 Homura 补 |
| **无持久索引** | `.eureka/.anchors` 实查：`README.md + .gitkeep×4 + 5 份 F701 文档`，**无 index/registry/cache 文件**；全仓 grep 无 `anchor_index`/`anchors_index` | 每次都要重新扫 |

---

## ⑤ 结论：是否存在已实现的“高性能锚点发现”方案？

**没有。** 现状是“**逐前缀 os.walk + `.md` 后缀 + 逐文件正则/JSON 解析**”，每回合重复，且被 64 文件上限截断。`MerkleDAG`/`SnapshotStore` 提供了“内容寻址/单文件快照”的**构件**，但没有一条已接线的发现/查询路径使用它们。

### 缺口清单（按影响排序）

1. **G1 无持久锚点索引**：没有 `anchor_id → (path, generation, body_hash, content_hash)` 的持久映射；无法按 id 直接定位，只能全扫。
2. **G2 无增量/变更检测**：没有语料 mtime/size/哈希水位缓存；`header_context` 每个用户回合重走 `os.walk` + 重解析（会话内仅按 `(path, body_hash, generation)` 去重，`u0_hsg_signal.py:687-694`，跨会话/跨进程丢失）。
3. **G3 候选上限截断**：默认 64 文件；实测 135 份语料在候选前 64 中 **0 命中** ⇒ 生产发现当前实际漏掉整个 135 语料。
4. **G4 聚合 scope 无路径**：`f37` scope 的 `allowed_path_prefixes` 为空 ⇒ 聚合查询 0 结果。
5. **G5 载体面过窄**：发现锁 `.md`；legacy 快照锁 `.json`；`scopes.yaml` 前缀把 5 份 F701 文档排除在外（其路径不在 `f37/homura-s-gun` 前缀内）。
6. **G6 内容寻址构件不可用于查询**：`MerkleDAG` 建树 O(n²)（1e3=7.07s；1e5 外推 ≈19.6h），`prove` O(n) 查找；`SnapshotStore` 单文件快照能力**无人消费**，无法提供“读一个文件即得全量状态”捷径。
7. **G7 事件账本无索引**：U1 `replay`/`replay_fold` 全文件线性（11,004 事件 ≈101–112ms；1e6 外推 ≈10s/次），没有 checkpoint→offset 索引，也没有“锚点变更事件 → 锚点”的索引。
8. **G8 “是否变化”无低成本判据**：`integrity_before.json`/`hash_tree` 只在测试/快照生产器中使用，未接入发现路径做短路。
9. **G9 遍历面不设依赖目录边界 + 粗前缀**：`test_reports/f37/hsg/` 粗前缀下 401 份 `.md`（corpus 仅 130），叠加字典序遍历 + 64 上限 ⇒ 语料被夹具挤出窗口；module13 的 junction 又额外引入 16 个 node_modules 候选。发现器没有“目录白名单/忽略表/语料清单”概念。

### 给下一阶段（高性能方案设计）的最低事实基线

- 135 份 / 1.08MB：全量扫 = **0.14s**（实测）——当前规模不是性能痛点；**痛点是覆盖面（G3/G4/G5）与重复扫描（G1/G2）**。
- 规模放大后：目录遍历是**主导项**（1e5 ≈ 43–66s 外推），而不是单文件解析（≈0.2–0.6ms/文件）。
- 若要做 O(log n)/O(1)：现有可用构件是 `SnapshotStore`（单文件快照，O(#leaves) 读）和 `MerkleDAG._by_identity`（O(1) 查），但**必须先解决落盘、接线与 O(n²) 建树**。
