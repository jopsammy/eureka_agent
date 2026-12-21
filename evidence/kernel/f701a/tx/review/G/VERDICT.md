# F701-a TX · TX-4 纯函数独立复核（叶 G · VERDICT）

> 角色：独立复核叶 G。范围：TX-4 纯函数部分（scope 解析 / digest / cascade 报告 / 越界漏停）。
> 依据：`F701-a-TX/spec.md` §5.2 / §5.3（只读）。不改产品/草案；不宣称闭合；不调用 question。
> 三值：**未闭合**（发现 1 项 HARD 过度约束 + 2 项 SOFT 残余；G1 通过、G4 合规）。

---

## 一、G1 复跑（F40 唯一入口）

脚本：`tx/tx4/run_tx4_scope.py`；case `TX4-REVIEW-G-01`；两次独立运行。

| 轮次 | adapter status | RED | GREEN | pytest rc | facts_digest |
|---|---|---|---|---|---|
| r1 (`evidence/g1_r1`) | **PASS** (2.082s) | **5/5** | **5/5** | **0**（33 passed in 0.89s） | `sha256:8c820a51ef52d42bd2cf5f7967ddcfdaa0f077f1d298c324b42437622bced512` |
| r2 (`evidence/g1_r2`) | **PASS** (2.082s) | **5/5** | **5/5** | **0**（33 passed） | `sha256:8c820a51ef52d42bd2cf5f7967ddcfdaa0f077f1d298c324b42437622bced512` |

- 两次 digest 相同，且与实现者原证据 `tx4/evidence/TX4-SCOPE-01|02` 的 `facts_digest` 相同。
- 全模块回归（独立 runner，经适配器）：case `TX4-REVIEW-G-04-MODFULL` = **PASS**，`337 passed in 47.94s`（实现者称 45.2s；环境差异，非缺陷）。
- 器械自检：脚本内 `garbage_scope_rejected / digest_prefix / digest_deterministic / resolved_nonempty` 均 true。

## 二、G2 独立矩阵（自建 `review/G/probe_g.py`，不复用实现者测试）

fixture/期望/digest 均由复核侧独立构造。每项 RED（故意断言错误结论 → 必须 `AssertionError`）+ GREEN（断言 spec 结论）。
最终证据 `evidence/g2_r1c`、`evidence/g2_r2c`：**RED 8/8，GREEN 7/8**（7/8 中的失败项即下方偏差，不是器械故障），两次 `facts_digest` 相同（`sha256:87e8f27a…beee4a`）。probe sha256 `69d84dd9…392e2e1`。

| # | 项 | 复核结论 | 关键证据 |
|---|---|---|---|
| 1 | `node` 仅目标 | **PASS** | `resolved=["R"]`；带 `root_id`/`ids` → `TX_INVALID_SCOPE` |
| 2 | `subtree` 根+全部后代 | **PASS** | `["A","A1","A1x","A2","B","B1","R"]`；未知根 `TX_NOT_FOUND`；缺 `root_id` → `TX_INVALID_SCOPE`；带 `ids` → 拒；环 → `TX_INVALID_SCOPE` |
| 3 | `set` 显式 ids | **PASS** | `["B","A","A"]→["A","B"]`；未知 `TX_NOT_FOUND`；跨树 `TX_INVALID_SCOPE`；无授权 `TX_PERMISSION_DENIED`；257 拒、256 过 |
| 4 | subtree 上限 | **DEVIATION / 过度约束 / HARD** | 300 后代（应 301 目标）→ 实现抛 `TX_INVALID_SCOPE`。见下 §2.1 |
| 5 | 非法组合 | **PASS** | node+all_in_scope、set+inherit、subtree+all_in_scope+independent、subtree+report_only+policy≠none、on_missing=best_effort 均 `TX_INVALID_SCOPE` |
| 6 | `children_first` 父前置 | **PASS** | 子 pending/failed → `children_first_blocked=["A2","B","B1"]`，父确认抛 **`TX_CASCADE_CHILD_FAILED`**；`independent` 不阻塞；全 confirmed 不阻塞。见 §2.2 |
| 7 | 越界 / 漏停 | **PASS** | 越界 `["Z"]`→`TX_INVALID_SCOPE`；`all_in_scope` 漏停 `["B"]`→`TX_CASCADE_CHILD_FAILED`；failed/missing 已归因不算漏停；`late_targets` 合法；`policy=none` 不判漏停 |

### 2.1 subtree 上限（HARD）

- 实现：`resolve_scope(..., limit=SET_MAX_TARGETS=256)` 对**所有 kind** 生效（`terminal_txn.py:956-961`）。
- spec §5.2：只有 `set` 行写"有上限"；`subtree` 定义 = 根 + `tree_version` 时**全部后代**，其"非法"清单只有跨树/环/根不存在/ids 非法，**无 size 上限**。
- 既有裁决 D1（`test_reports/f701a/tx/contract/V2_PACKAGE.md`、`review/C/REREAD.md`）：**上限只对 `set`**；"subtree 的目标可以合法 >256"。
- 判定：**过度约束（HARD）**——对合法的 >256 后代 subtree 显式拒绝。缓解：fail-closed（不产生越界/漏停，无静默错误）
  **但它会拒绝合法目标集，且实现者测试 `test_scope_resolved_limit_applies_to_subtree` 把该行为锁成期望，后续回归不会暴露**。
- 建议：limit 仅在 `kind=="set"` 时生效；若确要限制 subtree，须经 V2/spec §5.2 显式写入并给阈值依据。

### 2.2 children_first 错误码与残余

- 子未 confirmed（含 pending/failed）时父不得确认 → 抛 `TX_CASCADE_CHILD_FAILED`，与 spec §5.3「父失败 → `failed(cascade_child_failed)`」及 §6.4 错误码表一致。**PASS**。
- 残余（SOFT，`G2-6b`）：`assert_parent_confirmable` 对 `kind=set` 直接 no-op；`set + children_first` 且显式含祖先/后代对时不做屏障（`set_barrier=null`）。`set` 默认 `independent`，属默认路径外，但 spec 未显式禁止。

## 三、G3 digest 独立验证

独立算法：canonical JSON（`sort_keys`/无空白）→ `sha256:<hex>`，字段 `{kind,root_id,ids,tree_version,resolved_targets}`。

| 检验 | 结果 |
|---|---|
| node/subtree/set 与实现 digest 一致 | **均一致**（`node_match/subtree_match/set_match=true`） |
| 键顺序 / 树节点顺序置换 | **稳定**（`stable_node_permutation=true`） |
| `tree_version` 变化 | **变化**（`version_sensitive=true`） |
| 树内容变化（新增后代）但 **version 未变** | **digest 变化**（`target_set_change_detected_without_version_bump=true`）——因 `resolved_targets` 在 digest 内 |
| 与目标集无关的树元数据变化 | digest 不变（正确：目标集未变） |

**判定（G3-4）= 不构成契约缺陷，SOFT 残余**：spec §4.8.3 定义 `scope_digest` 为「**目标集摘要**」，§5.2 仅要求 `tree_version` 记录解析时树版本；digest 不承担 tree 内容哈希。任务假设"树变但 version 未变 → digest 不变"仅在**变化不影响目标集**时成立，此时目标集确实相同，digest 不变是正确的；影响目标集的变化无论 version 是否推进都会被 digest 捕获。残余风险 = **`tree_version` 的登记保真度**（registry 须在结构变化时递增），建议在树注册表契约中钉住；如需 tree 身份指纹，另行版本化。

## 四、G4 写面 / 无副作用

- **本轮改动**：仅 `event/terminal_txn.py`（mtime 2026-11-15 19:45:26）与 `event/test_terminal_txn.py`（19:45:56）。
  `store.py` 17:55、`test_event.py` 17:54 属早前轮次；`gateway.py`（11-11）、`lease.py`（11-10）、`port.py`（11-12）、`outbox.py`（11-12）无本轮改动。
- **无漂移**：当前源码 SHA256 与实现者证据 `fixture.json` 完全一致：`terminal_txn.py = d8942e12…ab22ee9f`，`test_terminal_txn.py = 739a2ce0…ecc2e147`。
- **public/**：`public/schema/terminal` **不存在**（glob 无匹配）；`U0_kernel_adapter.pyi` 仍 `@version 2.0.0`。仓无 `git HEAD`（`rev-parse` 失败、status 全 `??`），故 public 的字节级 diff 不可得——此为**残余不可判定**，仅能给出"无新增/无版本变化"的正面证据。
- **纯函数无 DB 副作用**：`terminal_txn.py` 第 783–1093 行（纯函数段）对 `sqlite|_conn|_lock|self._store|.execute(|_same_writer` 匹配数 **0**；纯离线。
- 复核运行只写 `test_reports/f701a/tx/review/G/**`；未起 dev/核/桥。

## 五、器械纪律与残余

- 器械自检 4/4 true；RED 8/8 证明判据非恒真；GREEN 7/8，唯一失败 = subtree 过度约束（产品偏差，非器械故障）。
- 已登记的**测试缺陷（D-T2/D-T3，非产品红）**：初次 probe 的 `REPO=parents[4]` 路径算错（D-T2）；`irrelevant` fixture 误把 `X` 挂到 `R` 下触发跨树（D-T3）。均已修正，最终有效证据 = `g2_r1c` / `g2_r2c`。
- 残余：① subtree 上限（HARD，见 §2.1）；② `set+children_first` 无屏障（SOFT）；③ `tree_version` 保真（SOFT）；④ 无 git HEAD，public/ 字节级零改动不可证（当前不可判定，非绿）。

## 六、结论

- **三值：未闭合**。G1 PASS；G2 七项中 6 项 PASS、1 项 HARD 偏差；G3 digest 与独立算法一致（无契约缺陷，SOFT 残余）；G4 合规无越界、纯函数无 DB 副作用。
- **最高风险**：`resolve_scope` 把 `set` 的 256 上限套到 `subtree`，拒绝合法的 >256 后代 subtree（HARD）；实现者测试已把该行为锁成期望，回归不会暴露。
- **明确声明**：本复核**未宣称** TX-4 闭合、契约冻结、TX 闭合或 F701-a 闭合；以上仅为独立复核叶 G 的证据与判断，最终闭合/裁决归上级与人类。

---

## 七、定点复核：subtree 256 过度约束（原 §2.1 HARD）复验

> 原文 §一~§六 保留为历史记录；本段为定点复验更新（只核 HARD 修复点）。写面仍只 `review/G/**`（本轮新增 `recheck/`）。

### 7.1 修复对象（独立读码 + 证据核对）

- `resolve_scope(... limit: Optional[int] = None)`：`kind=="set"` 恒受 `SET_MAX_TARGETS=256`（`terminal_txn.py:959`）；`node/subtree` 默认不设上限，仅 `limit is not None` 时额外限制（`:965`）。
- docstring 明写「D1 = set-only」口径（`:915-916`）。
- 新测试：`test_scope_subtree_has_no_default_limit_but_optin_limit_works`（300 子 → 301 targets 通过；`limit=10` 拒）。
- 证据 `tx4/evidence/TX4-SCOPE-03|04`：PASS、RED 5/5、GREEN 5/5、digest 相同；`facts.limit = {set_256_total:256, set_257:TX_INVALID_SCOPE, subtree_no_cap_total:257, subtree_optin_limit:TX_INVALID_SCOPE}`。
- 源码 SHA（当前）：`terminal_txn.py = 9e35c4e2…d4c74b8`，`test_terminal_txn.py = 6c3fe117…789c369`；与 TX4-SCOPE-03 fixture **逐字一致**（无漂移）。

### 7.2 自建探针（不复用实现者测试）

`recheck/probe_recheck.py`（sha256 `cfa255ce…cabef553`），经 F40 适配器两次：
**PASS，RED 5/5，GREEN 5/5**，两次 `facts_digest = sha256:6cc1808c…ec8b051`（相同）。器械自检 4/4 true。

| 检验 | 观测 | 结论 |
|---|---|---|
| subtree 300 子（默认） | `ok=True`，`targets_total=301`（首 `bigroot`，尾 `d0299`） | **不再被拒** |
| subtree + `limit=10` | `TX_INVALID_SCOPE`，details `{targets_total:301, limit:10}` | 显式 limit 生效 |
| subtree + `limit=301` | `ok=True`，301 | 边界正确（不 `>limit`） |
| set 256 | `ok=True`，256 | 通过 |
| set 257（无 limit） | `TX_INVALID_SCOPE`（`ids_count:257`） | 仍严格 256 |
| set 257 + `limit=1000` | `TX_INVALID_SCOPE`（hard cap 不被 caller limit 覆盖） | 仍严格 |
| set 256 + `limit=10` | `TX_INVALID_SCOPE`（取更严者） | 正确 |
| set 输入 257（含 1 重复） | `TX_INVALID_SCOPE`（**去重前**按输入数判） | 仍严格 |
| set 输入 256（含 1 重复） | `ok=True`，255 unique | 去重后正确 |
| node 默认 / `limit=0` / `limit=1` | 默认过；0 拒；1 过 | 单目标，无风险 |

### 7.3 HARD 关闭判据

**关闭**：同一探针中「subtree 300 子 → 301 targets 不再被拒」**且**「set 257 仍拒 / 256 仍过」同时成立 → 原 §2.1 HARD（subtree 误套 256）已消除，且未以牺牲 set 上限为代价。

### 7.4 新偏差 / 残余（不得写成「HARD 已清且无残余」）

- **RECHECK-R1（SOFT，契约残余）**：`subtree` 默认**无上限**是 spec §5.2 / D1 的有意口径；调用方**忘传 `limit=`** 时，大树会得到无界目标集。属**可用性/资源残余**（非正确性缺陷），需在契约/调用约定中明示「需要边界时由调用方显式传 `limit=`」。
- **RECHECK-R2（INFO）**：`node` 无默认上限；它恒解析单目标（`session_id`），无实际风险；显式 `limit=` 仍生效。
- 原 §二 G2-6b（`set+children_first` 无屏障，SOFT）与 §三 G3-4（digest 为目标集摘要，SOFT 残余）**仍成立**，未被本次修复触及。
- 未发现修复引入的**新正确性偏差**：set 上限在去重前/后均严格；subtree 仅在显式 `limit` 下受限；node 单目标无风险。

### 7.5 回归与写面

- 全模块回归（独立 runner，经适配器）：**PASS，337 passed in 45.46s**（实现者称 45.7s；一致）。
- 本轮产品改动仍仅 `event/terminal_txn.py`（19:52:49）与 `event/test_terminal_txn.py`（19:52:54）；`store/gateway/lease/port/outbox` 未动；复核运行后无产品文件再变。
- 纯函数段（`terminal_txn.py` ≥790 行）DB/lock/store 引用匹配数 **0**；`public/` 未写（本段仅静态读，未新增 public 变更）。

### 7.6 定点三值

- **HARD（原 §2.1）：已关闭**。
- **TX-4 整体三值：未闭合**（仍有 RECHECK-R1 SOFT、G2-6b SOFT、G3-4 SOFT；且未走最终治理/GN-004 闭合）。
- **明确声明**：本定点复核**未宣称** TX-4 闭合、契约冻结、TX 闭合或 F701-a 闭合。
