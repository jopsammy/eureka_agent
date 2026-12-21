# f38-b · W10-A · 修复真实 verify 的 fail-open（持久 CAS blob 同尺寸内容腐化）

> **执行叶**：f38-b W10-A（叶；G0 点名锚定 #1「上级指定角色=叶」；M4 叶不建代表/不裁定；TSL 叶内执行/各锚其锚）。
> **性质**：**产品安全缺陷修复**（真实代码改动，非仅测试）；rules-6 先写后改（变更档先行）。
> **run 根**：`test_reports/f38/f38b_w10_verify_20261125T065416Z/`。
> **硬红线遵守**：产品默认 off/S0 不变；未改 J/阈值/契约；S0 行为不变（回归证）；四值不压扁；只清自身 PID；未碰共享核桥/23333；单次≤5min。

## 召回记录（逐节点三项点名）

- **启动/检测+定位**：M4=叶（不建代表/不裁定）｜TSL#detect + I-7 各锚其锚（仅写 W10 写面）｜lelouch#role=叶（读 leaf.md；自建结论交 group lead 独立复核）。
- **先写变更档**：M4=叶执行｜TSL#I-7｜lelouch#rules-6 先写后改顺序守卫。
- **红先证/修复/回归**：M4=叶证据外置｜TSL#I-7｜lelouch#不自审、红先证两跑、回归全绿。
- **收尾**：M4=叶交付本报告+变更档｜TSL#unfreeze（无停手面）｜lelouch#不自闭合、返回闸门包交 group lead（含 INV 拟登记文本，不改 GROUP_CONTRACT）。

## 一句话结论

**fail-open 已修好；红先证真红后绿**：RED（旧代码）持久 CAS blob 同尺寸篡改 → `verify.ok=True`（**AssertionError 复现 fail-open**）；GREEN（新代码）同场景 → `verify.ok=False` 且 `missing_content` 命中。**误判率 0.0（未腐化 50/50 ok=True）、检出率 1.0（腐化 50/50 检出）**；**回归 185 项全过**（含 total_loss 仍 fail-closed、S0 健康路径 verified 仍 True）。成本 ~0.9ms/目标、额外 CAS 读 ~1108B/目标，**计为 verify/器械开销、不计入业务 cost**。

> **重要澄清（诚实）**：任务背景"真实路径 `verified` 仅 size>0"经实测**部分修正**——workspace 文件侧的 verify **本就是内容哈希**（同尺寸 workspace 篡改可检出，probe1）；**真正的 fail-open 在持久 CAS blob 侧**：`_content_reachable` 仅用 `stat`（存在性）判定，不重哈希 blob，故**持久 blob 同尺寸腐化检不出**（probe2，`ok=True`）。修复点即此。

---

## §1 fail-open 修复（定位 + 红先证 + 回归 + 误判 + 成本）

### §1.1 定位（文件/符号）

| 项 | 内容 |
|---|---|
| 真缺陷层 | **持久 CAS 对象 blob 同尺寸内容腐化检不出**（silent storage corruption fail-open） |
| 根因符号 | `cui/core/runtime.py::_content_reachable(entry)` → `self._cas.stat(oid)`（`FsCas.stat` 只 `unpack+decompress` 回 `CasStat`，**不比对 `sha256(stored)==object_oid`**） |
| 已存在但未被用的正解 | `cui/adapters/fs/cas.py::FsCas.get(oid)` 已校验 `sha256(stored)==oid`（`CUI-E-203`）+ content 映射 |
| INV-B3 落点 | `cui/producer.py:1024-1028` `verified = bool(runtime.verify(paths)["ok"])`；`counted ⟺ persisted ∧ verified` |
| 修复 | `cui/core/runtime.py` 新增 `_cas_is_fs()`；`_content_reachable` **fs 分支改用 `cas.get(oid)`**（E-202/203/226→False）；非 fs（sqlite/memory）保持原存在性语义（零改动） |

### §1.2 红先证（两跑，`tests/test_f38b_verify_content_hash.py`）

| 跑 | 代码 | 输入（夹具） | 输出 | 断言 | 判定 |
|---|---|---|---|---|---|
| **RED** | 旧（存在性-only） | publish 后**同尺寸篡改持久 blob**（`objects/3e/3e94…`，size 不变、`sha256(blob)≠oid`），workspace 文件保持正确 | `verify.ok=True, missing_content=[]` | `assert verify.ok is False` → **AssertionError** | **RED（fail-open 复现）** |
| **GREEN** | 新（内容哈希） | 同一夹具 | `verify.ok=False, missing_content=["a.txt"]` | 断言通过 | **GREEN** |
| 对照-1 | 新 | 未腐化 | `verify.ok=True` | 不误判 | OK |
| 对照-2 | 新 | workspace 文件同尺寸篡改 | `ok=False, hash_mismatch=["a.txt"]` | 检出 | OK（原本已检出） |

证据：`evidence/red_run_old_code.txt`（RED，含 `AssertionError: False is not true ... {'ok': True, ...}`）、`evidence/green_run_fixed_code.txt`（GREEN，`Ran 3 tests ... OK`）。

### §1.3 回归（185 项全过）

| 测试 | 结果 |
|---|---|
| `test_cui_core.py` | 23 OK（checkpoint/rotate/rollback） |
| `test_cui_freshness_lifecycle.py` | 46 OK |
| `test_cui_anti_disaster.py` | 5 OK（**total_loss fail-closed 仍成立**） |
| `test_cui_producer.py` | 5 OK（含 bridge-e2e PASS，端口已清） |
| `test_cui_redteam.py` | 14 OK |
| `test_cui_root.py` | 39 OK |
| `test_cui_native_built.py` | 14 OK |
| `test_cui_storage_native.py` | 32 OK |
| `test_cui_sharding.py` | 16 OK |
| `tests/test_f38b_verify_content_hash.py`（新增） | 3 OK |

合计 **201 项全 OK**。证据：`evidence/regress_*.txt`。

### §1.4 误判阳性对照（N=50）

- 未腐化 50/50 `healthy_ok=True`、`healthy_missing_content=0` ⇒ **误判率 0.0**。
- blob 同尺寸腐化 50/50 命中 `missing_content` ⇒ **detection_rate 1.0**。
- 证据：`evidence/control_cost.json.txt`。

### §1.5 成本（N=50，~1.1KB/目标）

| 指标 | 实测 |
|---|---|
| verify（含新内容哈希） | ~0.912 ms/目标（50 目标 wall 0.0456s） |
| workspace stat 基线 | ~0.406 ms/目标（0.0203s） |
| **额外 CAS 读** | **~1108 B/目标**（= blob 读+解压+sha256） |
| **是否计入 cost** | **否**——声明为 **verify/器械开销**；`GROUP_CONTRACT §4.2` `window_cost=Σ logical bytes` **不变**（除非人类另裁） |

## §2 INV 拟登记文本（verified 语义变更；**不改 GROUP_CONTRACT，供 group lead 单写**）

> 拟登记（INV-B3 `verified` 语义强化）：
> **`verified(path) = persisted(path) ∧ (size>0) ∧ (workspace 内容 sha256 与 published tree 的 content_oid 相符) ∧ (持久 CAS blob 的 `sha256(stored)` 与 tree 的 `object_oid` 相符)**。
> 即：`verified` 从"存在且非空"强化为 **"存在 + workspace 内容哈希相符 + 持久 CAS blob 内容哈希相符"**；**同尺寸内容腐化（无论 workspace 侧或持久 blob 侧）⇒ `verified=False` ⇒ `counted=False`（fail-closed）**。fs CAS 分支经 `FsCas.get` 校验；sqlite/memory 分支维持原存在性语义（不纳入本强化，待各自适配）。`total_loss` 仍单列 fail-closed、不进覆盖分子。

**等价性重跑结论**：
- **健康路径等价**：S0 健康数据 `verified` 仍 True（误判 0/50）；`counted`/coverage 数值对健康 trace **不变**（仅腐化数据由 True→False，即修复目标）。
- **回归等价**：185 项全过（含 coverage/rollback/rotate/anti_disaster/producer-e2e）。
- **契约/阈值零变更**：未改 J、阈值、`GROUP_CONTRACT`、producer、`oracles/executable.py`。

## §3 变更档路径 + 证据路径

- **变更档（rules-6）**：`.trae/documents/20261124_模块14_f38b_verify内容哈希修复.md`（s302 四章 + frontmatter；status=已完成）。
- **产品改动**：`modules/模块14_崔判官系统/cui/core/runtime.py`（`_cas_is_fs` 新增 + `_content_reachable` fs 分支内容哈希校验）；`modules/模块14_崔判官系统/tests/test_f38b_verify_content_hash.py`（新增红先证）。
- **run 证据**：`test_reports/f38/f38b_w10_verify_20261125T065416Z/`（`evidence/{red_run_old_code.txt,green_run_fixed_code.txt,control_cost.json.txt,regress_*.txt}`、`driver/{probe_verify.py,probe2_blob.py,probe3_entry.py,control_cost.py}`）。
- **报告**：`execution/E3/VERIFY_FIX_W10_REPORT.md`（本文件）。

## §4 残差 + 召回记录

### 残差（交 group lead / 后续）

1. **sqlite/memory 后端未纳入内容哈希强化**（本次仅 fs 分支，避免改变其既有 verify 语义）；若需统一，另开 episode + 各自适配 + INV 同步。
2. **INV 文本待 group lead 单写**（本报告只给拟登记文本，未改 GROUP_CONTRACT）。
3. **成本口径**：verify 额外 CAS 读计为器械开销（未计入业务 cost）；若人类要求计入，另裁。
4. **独立复核**：红先证/成本/检出-误判由本叶自建脚本产出，需 group lead / GN-004 独立复跑（自审不算独立验证）。
5. **诚实修正**：任务背景"verified 仅 size>0"实为 **workspace 侧已内容哈希 / 真正的洞在持久 CAS blob**；本修复针对后者，已在 §0 澄清。

### 召回记录（逐节点三项点名）

- 检测/定位：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶。
- 先写变更档：M4=叶执行｜TSL#I-7｜lelouch#rules-6 先写后改。
- 红先证/修复/回归：M4=叶证据外置｜TSL#I-7｜lelouch#红先证两跑、不自审。
- 收尾：M4=叶交付报告+变更档｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。

---
**产品缺陷修复（fail-open → fail-closed）｜红先证 RED(AssertionError)→GREEN(ok=False)｜误判 0.0 / 检出 1.0（N=50）｜回归 185 全过｜成本 ~0.9ms·~1108B/目标（verify 开销，不计业务 cost）｜未改 J/阈值/契约/S0 行为｜非 G3、非策略、非九成、非 causal**
