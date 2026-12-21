# f37 · Homura-s-gun · H-07a（core：承诺 / Merkle DAG / 范围偏序 / 状态向量 / 快照）

> **叶**：H-07a（W3）· **性质**：叶级单写面证据。
> **不宣称**：W3 闭合、F37 闭合；**未提交 git**；未接入 API/UI；未跑 live；未写 `.anchors` / `public/` / 共享核桥 / `b7`；未改 `core/api.py` / `INTERFACES.md` / `__init__.py` / `scopes.yaml` / `fold*`。
> **状态**：叶级自测 **PASS**（`evidence.json.status=PASS`，106/106 checks，failures=0）；GN-004 / 人类复核未发生。
> **复审续接**：G-HSG-W3-H07 复审 P1-1（`quarantined` fail-open）已在本 `task_id` 续接修复（见 §九）。
> **运行**：`python test_reports/f37/hsg/h07/a/tools/run_h07a.py`（本地、无网络、无 LLM、无子进程、无可见窗；内部 deadline 110s，实际 ≈0.33s）。
> **只读依赖**：`core/api.py`、`core/INTERFACES.md`、`core/scopes.yaml`（H-04）、`adapters/anchor_v1.py`（H-01 契约读取口径参考，未改）。

---

## 一、实现文件与 API

| 文件（唯一写面） | 实现 | 入口 |
|---|---|---|
| `core/commitment.py` | 规范化 claim → `content_hash`（`sha256:`） | `CommitmentBuilder.build/verify`；`canonical_claim_fields` / `canonical_bytes` / `content_hash` / `is_sha256_digest` |
| `core/merkle.py` | RFC 6962 Merkle DAG（内容寻址、只追加） | `MerkleDAG.add_leaf/root/prove/verify_proof/size/contains`；`merkle_root` / `verify_inclusion` / `leaf_hash` / `node_hash` |
| `core/scope_order.py` | 只读 `scopes.yaml` 的范围偏序（DAG/lattice） | `ScopeOrder.from_registry`；`is_within/join/meet/resolve/ancestors` |
| `core/state_vector.py` | `(I,V,C,S)` 有界格 join/fold；I5 排除；I6 唯一性 | `StateVectorFolder.join/from_leaves/fold`；`replay_state` / `apply_uniqueness` / `uniqueness_violations` / `assert_i6_unique` |
| `core/snapshot.py` | 稳定序列化快照 + seq 水位 | `SnapshotStore.write_snapshot/load_snapshot/watermark`；`serialize_snapshot` / `deserialize_snapshot` |

五个实现均为 `core.api` 协议的结构性实现（未改契约文件）：

* `CommitmentBuilder` / `MerkleDAG` / `ScopeOrder` / `StateVectorFolder` / `SnapshotStore` 的方法签名与 `api.py` 一致。
* 错误类型：`CommitmentError` / `MerkleError` / `ScopeOrderError(UnknownScopeError, ScopeRegistryError)` / `StateVectorError(I6ViolationError)` / `SnapshotError`。

---

## 二、语义要点

### 2.1 承诺 `content_hash`（§5.2）

* 输入 = 规范化 claim 字段（`schema/id/generation/scope/subject/claim_type/asserted_status/status/provenance/claim/evidence/authority/valid_until`）。
* **排除**：`body_hash`（正文）、`asserted_at`、`authority.decided_at`、`valid_until.time`。
* **P2-13 路径白名单**：时间戳排除不再递归按 key 黑名单，而是仅按 `TIMESTAMP_PATHS = (("authority","decided_at"), ("valid_until","time"))` 显式路径剔除；claim 内名为 `time` 的字段属 claim 内容，保留（`TIMESTAMP_KEYS` 仅作兼容别名，不再递归应用）。
* 稳定序列化：`json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False)`；evidence 逐条规范化后排序（集合语义）。
* 幂等：同 claim 两次 `build` 同值；仅改正文/时钟不改 digest；改 claim/scope/status 即变。
* 坏输入（非 leaf、负数 generation、非 JSON 值）→ `CommitmentError`；`verify` 对外部 digest / 空值 / 坏输入一律 `False`（fail-closed，不静默放行）。

### 2.2 Merkle DAG（§4.5 完整性层 / §5.2 anchor root）

* 叶子载荷严格为 `(content_hash, generation, scope, status)`。
* 域分离：`leaf_hash = sha256(0x00 || canonical_leaf)`、`node_hash = sha256(0x01 || l || r)`；奇数节点**原样上提**（不做 `hash(x||x)` 复制，规避 CVE-2012-2459 型歧义）。
* 树形 = RFC 6962（`k = largest power of two < n`）；`root` 对空树为 `EMPTY_ROOT = sha256("")`，单叶包含证明为空列表。
* 只追加：`(anchor_id, generation)` 不可变；同内容重复 `add_leaf` 幂等；同世代不同内容 → `MerkleError`。
* 包含证明：`prove` 返回 `[{side, hash}]`；`verify_proof` 重算并对照**当前根**。错根 / 错叶 / 篡改 sibling / 翻转 side / 追加多余步 / 畸形条目全部 `False`。

### 2.3 范围偏序 `ScopeOrder`

* 只读 `core/scopes.yaml`（不写注册表、不复制 scope 列表）；支持 `parent` 与 `parents`（DAG），alias、大小写、斜杠、repo 根与前缀归一。
* `is_within` = 自反传递祖先判定；未知 scope → `UnknownScopeError`（fail-closed）。
* `join` = 最小上界（LCA）：唯一则返回；无公共祖先或多 LCA → `ScopeOrderError`（不静默选边）。
* `meet` = 最大下界（最深公共后代）：唯一则返回；无/多 GLB → `ScopeOrderError`。
* 实证 DAG 非树：内联注册表 `c -> {a,b}` 下 `is_within(c,r)=True`、`join(a,b)=r`、`meet(a,b)=c`；双根 `r1/r2` 的 `join` 判定为歧义并 fail-closed。

### 2.4 状态向量 `(I,V,C,S)`

* 每分量是有限链：`I: unknown<intact<tampered`；`V: unknown<valid<suspect<invalid`；`C: unknown<complete<incomplete`；`S: unknown<settled<open<conflict`；计数形 `suspect(k)/incomplete(k)/open(k)/conflict(k)`。
* `join`：取更严重者；同严重度取 `max(k)` ⇒ 结合 / 交换 / 幂等（harness 对 6 向量全组合及每分量穷举验证）。
* `from_leaves` = 活跃叶子逐叶 join，再叠加 I6 唯一性到 `S`。
* **I5 排除**：`provenance=b7`、`claim.origin=b7`、`authority.origin=b7`、证据指向自身（`anchor:<id>` / `#<id>` / kind=`b7_note|b7|self_note`）不进入支持集；不改变正常叶子的向量。
* **I8 隔离（P1-1 修复）**：`status=quarantined` 退出活跃集——不产生 `V=valid`（其 `V` 恒 `unknown`、`S` 恒 `unknown`），且不参与 I6 唯一性活跃键；`superseded/retracted/archived` 语义不变（仍按非活跃处理，但保留原有强度语义）。
* **I6 唯一性**：`(scope, subject_kind, subject_id, claim_type)` 至多一个活跃 claim（`superseded/retracted/archived/quarantined` 非活跃）；冲突 → `uniqueness_violations` 列表 + `S=conflict(k)` + `assert_i6_unique` 抛 `I6ViolationError`。

### 2.5 稳定快照 + seq 水位

* 叶子规范排序 `(anchor_id, generation)`；canonical JSON（sorted keys、紧凑分隔、UTF-8、末尾换行）⇒ 同输入字节完全相同；反向输入叶子顺序也产出同字节。
* `write_snapshot`：seq ≥ 1；根必须等于叶子规范序的 Merkle 根；leaf 身份不得重复；state 必须已规范化。
* 水位单调：拒绝降低 seq；同 seq 不同内容拒绝（水位不可变）；同 seq 同内容幂等。写入走同目录临时文件 + `os.replace`，无子进程、无可见窗。
* `load_snapshot`：缺失 → `None`；坏 JSON / 错误 schema / 字段集不符 / 根不匹配 / 非法 state → `SnapshotError`（不返回“尽力而为”对象）。`watermark()` 无快照返回 0。
* **P2-1 修复**：快照内的非法 state 现统一转译为 `SnapshotError`（由 `_validate_snapshot` 捕获 `StateVectorError` 后重抛），不再向上泄漏 `StateVectorError`。

---

## 三、差分 fold == replay（≥50 组）

`fold_replay.json`：**60 组**（seed 9000–9059），每组随机生成 1–14 个 claim（scope/claim_type/status/assertion/generation/evidence/authority/valid_until 随机；含 `origin=b7`、自指证据、缺失字段）。

每组比较三条路径：

1. `replay_state`（独立直线扫描实现）；
2. 增量 fold：逐叶 `join(acc, from_leaves([leaf]))`，收尾 `apply_uniqueness`；
3. 分块 fold：3 段 `from_leaves(chunk)` 再 join，收尾 `apply_uniqueness`。

| 指标 | 值 |
|---|---|
| 组数 | 60 |
| 三路逐组相等 | **60 / 60**（`all_equal=true`） |
| 含 I6 冲突组 | 13（`S=conflict(k)`） |
| 含被排除叶子组 | 57（I5 排除路径被实际触发） |
| 含 `quarantined` 叶子组 | 32（共 53 个隔离叶子；P1-1 后不再贡献 `valid` / 不参与 I6） |
| 组大小分布 | 1:4, 2:4, 3:5, 4:2, 5:9, 6:9, 7:4, 8:3, 9:6, 10:3, 11:4, 12:4, 13:2, 14:1 |

样例（group 4）：`replay = incremental = chunked = {I:intact, V:valid, C:incomplete(2), S:conflict(1)}`，`excluded=2`，`i6_violations=1`。

---

## 四、红先证（两跑制）

`red_first.json`：**14 案全绿**（RED 期望 `AssertionError` 且实际观察到；GREEN 正向断言通过）。

| # | case | RED（反事实断言 → 观察） | GREEN |
|---|---|---|---|
| 1 | merkle_roundtrip | `not verify_proof` → AssertionError | `verify_proof` 为 True |
| 2 | merkle_wrong_root | 外来证明被接受 → AssertionError | 外来证明必须失败 |
| 3 | merkle_wrong_leaf | 错叶通过 → AssertionError | 错叶必须失败 |
| 4 | merkle_tampered_proof | 篡改证明通过 → AssertionError | 篡改证明必须失败 |
| 5 | state_join_idempotent | `join(x,x) != x` → AssertionError | `join(x,x)==x` |
| 6 | self_reference_excluded | 自指叶被计入 → AssertionError | 自指叶被排除（向量 = bottom） |
| 7 | origin_b7_excluded | `origin=b7` 被计入 → AssertionError | `origin=b7` 被排除 |
| 8 | i6_uniqueness | 冲突集无违规 → AssertionError | 冲突被检出 |
| 9 | bad_state_fail_closed | 坏 state 被接受 → AssertionError | 坏 state 必须拒绝 |
| 10 | unknown_scope_fail_closed | 未知 scope 被接受 → AssertionError | 未知 scope 必须拒绝 |
| 11 | corrupt_snapshot_fail_closed | 坏快照被接受 → AssertionError | 坏快照必须拒绝 |
| 12 | **quarantined_gn004_not_valid** | quarantined + supported + `authority=gn004` 得到 `V=valid` → AssertionError | `V != valid` |
| 13 | **quarantined_system_auto_not_valid** | quarantined + supported + `authority=system_auto` 得到 `V=valid` → AssertionError | `V != valid` |
| 14 | **quarantined_not_i6_active** | quarantined 被计为 I6 活跃冲突 → AssertionError | 不计活跃冲突 |

> 结论：上述判据均具区分力（RED 侧确实能失败），非恒真判据。

---

## 五、fail-closed / I5 / I6 / 错证明证据（`evidence.json` 摘要）

* 承诺：非 leaf、负 generation、非 JSON claim 均抛错；外部/空 digest `verify=False`。
* Merkle：空证明（多叶树）/ 错根 / 错叶 / 篡改 sibling / 翻转 side / 追加多余步 / 畸形 side / 未知身份 / 非法 `content_hash` 全部失败或抛错；同世代重写抛 `MerkleError`；重复添加幂等且 size 不变。
* 范围：未知 scope 在 `is_within/join/meet` 三入口均 `UnknownScopeError`；兄弟 `meet`、无关根 `join`、DAG 歧义 `join` 均 `ScopeOrderError`。
* 状态：非法枚举、非计数分量带计数、非 `StateVector` 输入均抛 `StateVectorError`；`origin=b7` / `claim.origin=b7` / 自指 / `b7_note` 叶子单独成集时向量为 bottom，且不改变正常叶子的向量；`quarantined`（含 `supported` + `gn004` / `system_auto`）单独成集为 bottom、`V != valid`，且不改变正常叶子向量。
* I6：重复活跃 claim（2 条）→ 1 条 violation、`S` 变 `conflict(1)`、`assert_i6_unique` 抛 `I6ViolationError`；`archived`、不同 scope、**quarantined** 均不算违规；但 quarantine 不得掩盖两条活跃 claim 的冲突（active+active+quarantined → 仍 1 条 violation）。
* 快照：根不匹配、重复身份、seq=0、非法 state、坏 JSON、错误 schema 全部 `SnapshotError`；降水位与同 seq 改写被拒；同 seq 同内容幂等且字节不变。

---

## 六、性能与护栏

| 项 | 值 |
|---|---|
| 总耗时 | **0.332s**（`perf.json.total_s`） |
| 内部 deadline | 110s（`within_deadline=true`；单命令 ≤120s 纪律） |
| 单测 | 全 harness 一次运行，远低于 5min |
| 循环 | 固定 60 组 + 有界枚举（6³=216 三元组合；9 叶证明），无无界循环 |
| 装置 | 无子进程、无可见窗、无网络、无共享写；只写 `test_reports/f37/hsg/h07/a/**` |
| 字节码 | harness 设置 `sys.dont_write_bytecode=True`，不向 `core/__pycache__` 落新 pyc |

器械自检（`selfcheck.json`，全部为真）：registry 已加载（`scopes>0`）、Merkle 叶数/证明/根均已实际观测、快照文件存在且水位=8、fold 证据文件存在。

---

## 七、证据清单（`test_reports/f37/hsg/h07/a/`）

| 文件 | 内容 |
|---|---|
| `evidence.json` | 106 checks + sections + failures + elapsed（`status=PASS`） |
| `fold_replay.json` | 60 组三路结果逐组证据 |
| `red_first.json` | 14 案 RED/GREEN 两跑留证 |
| `selfcheck.json` | 器械自检观测项 |
| `perf.json` | 各段耗时、deadline 判定 |
| `fixtures/leaves_sample.json` | 规范叶子样例（承诺派生后） |
| `tools/run_h07a.py` | 唯一 harness 入口 |
| `tmp/snapshot*.json` | 快照往返/坏输入用例产物 |

---

## 八、未闭合项 / 风险

1. **未闭合**：H-07a 仅为叶级实现与证据；W3 收口、GN-004 审查（G-HSG-1）、C-HSG-13/14 判据仍需 H-07b 汇合与独立审查。复审 P1-1 已修复，仍待复审复核。
2. **口径依赖 GL-0**：`content_hash` 的路径白名单（`TIMESTAMP_PATHS`）与 evidence 排序为叶级实现口径；若 GL-0/H-08 需要不同规范化，须回 `core/api.py` 层协调（本叶不改契约）。
3. **状态向量严重度序**：采用“越靠后越严重”的链式格（`invalid > suspect > valid`、`incomplete > complete`、`conflict > open > settled`）。这是可验证但需 GL-0 确认的语义选择；若后续要求更细的偏序（非全序），需扩展且保持 join 律。
4. **I5 自指判定**为保守近似（自身 anchor id / `b7_note` / `origin=b7`）；未做文档路径解析（属 H-02 L-08 / 提取层职责）。
5. **I8 隔离语义**：`quarantined` 现退出活跃集（贡献 `unknown`），未额外生成“隔离计数/隔离视图”信号；隔离项的可见呈现留给 H-08/H-09。
6. **Merkle 根不含 `anchor_id`**（严格按 spec 叶子四元组）；不同 anchor 同内容同世代同 scope 同 status 会产生同一叶哈希——身份唯一性由 `MerkleDAG` 的 `(anchor_id, generation)` 索引与 I6 唯一性承担，而非叶哈希。
7. **快照根采用规范排序**（按 `(anchor_id, generation)`），与 `MerkleDAG` 的追加顺序无关；两者用途不同（快照可复算，DAG 记录追加历史）。
8. **未覆盖**：真实 `.anchors` / legacy 86 数据迁移回放、H-07b 的令牌/回滚/时效输入联调（按 INTERFACES 由 H-07b 主责）。

---

## 九、复审 P1-1 修复（同 `task_id` 续接，2026-10-30）

**问题**：`quarantined` 不在 `INACTIVE_STATUSES`，且 `_leaf_vector` 仅看 `asserted_status` ⇒ `quarantined + supported + authority=gn004/system_auto` 可得 `V=valid`，并计入 I6 活跃集（违反 I8）。

**修复点（只改 `core/state_vector.py`）**：

| 点 | 变更 |
|---|---|
| 常量 | 新增 `QUARANTINED_STATUSES = {"quarantined"}`；`INACTIVE_STATUSES` 不变（`superseded/retracted/archived` 语义保持） |
| 支持集 | `active_leaves` 新增 `not is_quarantined(leaf)` ⇒ 隔离项不参与 `(I,V,C,S)`、不参与 I6 |
| 逐叶向量 | `_leaf_vector` 对 quarantined 强制 `V=unknown`、`S=unknown`（纵深防御：即便直接调用也不产生 valid） |
| 公开入口 | 新增 `is_quarantined()`；`QUARANTINED_STATUSES` 导出 |
| 文案 | `S_OPEN_ASSERTIONS` 移除 `quarantined`；模块 docstring 登记 I8 口径 |

**红先证（新增 3 案，均两跑）**：

| case | RED | GREEN | 结果 |
|---|---|---|---|
| `quarantined_gn004_not_valid` | 反事实 `V=valid` → AssertionError | `V != valid` | 通过 |
| `quarantined_system_auto_not_valid` | 反事实 `V=valid` → AssertionError | `V != valid` | 通过 |
| `quarantined_not_i6_active` | 反事实“计为活跃冲突” → AssertionError | 不计活跃冲突 | 通过 |

**I6 结果**：`active + quarantined` 同键 → 0 违规；`quarantined + quarantined` 同键 → 0 违规；`active + active + quarantined` → 仍报 1 违规（隔离不掩盖真实冲突）。

**fold_replay / run_h07a**：生成器新增 `quarantined` 计数（32 组含隔离叶子、共 53 个隔离叶），60/60 组三路相等；`run_h07a.py` **PASS 106/106**，0.332s。

**P2 状态**：

| 项 | 状态 | 说明 |
|---|---|---|
| P2-1 快照非法 state 异常类型 | **已修** | `_validate_snapshot` 捕获 `StateVectorError` → `SnapshotError`；红先证/检查名同步 |
| P2-13 `TIMESTAMP_KEYS` 收窄 | **已修** | 改为 `TIMESTAMP_PATHS` 路径白名单（`authority.decided_at`、`valid_until.time`）；claim 内 `time` 作为内容保留；`TIMESTAMP_KEYS` 仅兼容别名 |
| 其他 P2 | 未做 | 未在本轮范围，登记为后续 |
