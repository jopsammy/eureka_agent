# f37 · Homura-s-gun · H-08（星座折叠：聚类 / 有界格 fold / delta-epoch / hot-cold / 关键簇）

> **叶**：H-08（W4，单叶，`core/fold*` 唯一 owner）· **性质**：叶级单写面证据。
> **不宣称**：W4 闭合、F37 闭合；**未提交 git**；未接入 signal_api/views/ui；未跑 live；未写 `.anchors` / `public/` / 共享核桥 / `b7`；未改 `core/api.py` / `INTERFACES.md` / `core/scopes.yaml` / H-07 文件。
> **状态**：叶级自测 **PASS**（`evidence.json.status=PASS`，131/131 checks，failures=0）；G-HSG-W4 复审 P1-1/P2-2/P2-4 已在本 `task_id` 续接修复；GN-004 / 人类复核未发生。
> **运行**：`python test_reports/f37/hsg/h08/tools/run_h08.py`（本地、无网络、无 LLM、无子进程、无可见窗；内部 deadline 110s，实际 ≈8.5s）。
> **只读依赖**：`core/api.py`、`core/INTERFACES.md`（W4 addendum）、`core/scopes.yaml`（H-04，读取 `cluster_key` 块与 scope 注册表）、`core/state_vector.py` / `core/merkle.py` / `core/scope_order.py` / `core/commitment.py` / `core/snapshot.py`（H-07a，复用不修改）。

---

## 〇、三段交接

### (1) 工程过程

1. 读 spec §4.3 / §7.1 / §7.2 / §7.3 / §11 C-HSG-8、tasks H-08 与 §12.5 H-07 遗留 P2、checklist A-C7-01/02 与 C-HSG-8、`core/api.py` 与 `INTERFACES.md` W4 addendum。
2. 只读核对 H-07a `state_vector.py`（`from_leaves` / `join` / `replay_state` / `active_leaves`）、`merkle.py`（`MerkleDAG` / `merkle_root`）、`snapshot.py`（根/水位兼容口径）与 H-04 `scopes.yaml` 的 `cluster_key` 块。
3. 只写 `core/fold.py`、`core/fold_epoch.py`；证据只写 `test_reports/f37/hsg/h08/**`。
4. 跑 131 项机判（聚类/有界格/authority 门/关键簇/预算/delta-epoch/hot 口径/root 单源/60 组 fold==replay/15 案红先证/性能/器械自检），落盘证据。

### (2) 交接状态

- 叶级实现与自测：**完成（PASS）**；G-HSG-W4 复审 P1-1/P2-2/P2-4 已同 `task_id` 续接修复（见 §十二）。
- 未闭合：GN-004 独立审查、H-09 信号层接入、W4 汇总、F37 收口均未执行。
- 下一接续：H-09 以 `fold_constellation` / `ConstellationFolder` / `ConstellationCard` 为输入，补 `meaning + action` 与 push/pull；必须读 `card.status`/`cluster.critical`，不得仅凭 `V/S` 判 OK；不得在 H-09 重算 fold 或另立根。

### (3) 最终结果

- 实现：`core/fold.py`（纯折叠：聚类/关键簇/预算卡/根引用）+ `core/fold_epoch.py`（增量 epoch + since-last-ack delta）。
- 证据：`evidence.json` / `fold_replay.json`（60/60）/ `red_first.json`（15/15）/ `selfcheck.json` / `perf.json` / `fixtures/**` / `summary.json`。
- 结论：叶级 PASS；**不等于 W4/F37 闭合**。

---

## 一、实现文件与 API

| 文件（唯一写面） | 实现 | 入口 |
|---|---|---|
| `core/fold.py` | `scope × claim_type` 聚类；H-07a 有界格 fold；关键簇谓词；预算卡；根/证明引用 | `load_cluster_format` / `scope_known` / `select_leaves` / `project_cluster` / `fold_constellation` / `diff_fingerprints` / `build_card` / `render_card` |
| `core/fold_epoch.py` | epoch 增量 fold（只重算变化簇）；since-last-ack delta；ack 基线 | `ConstellationFolder.update/ack/delta_since_ack/snapshot/stats`；`fold_incremental` |

类型（均在 fold 侧，未改 `core/api.py`）：

* `ClusterFormat`（`template/separator/source`，来自 H-04 `cluster_key` 块）；
* `Selection`（活跃叶子集 + excluded/inactive/duplicates 计数）；
* `Cluster`（key/scope/claim_type/members/state/critical/critical_reasons/`scope_known`/`authority_ok`/`authority_kinds`/quarantined/status_counts；`nominal = not critical`）；
* `Constellation`（全簇 + 全局 state + root + proof_ref）；
* `ClusterDelta` / `ClusterCard` / `ConstellationCard`（O(1) 卡：shown + omitted + note + `status`/`nominal` + root/proof_ref）；
* `FolderStats`（增量证据：recomputed/reused/delta 计数）。

错误：`FoldError`（坏输入 / 冲突重复身份 / 预算非法 / 根自检不一致，fail-closed）。

---

## 二、语义要点

### 2.1 聚类：簇集合由实际键全集推导

* `cluster_key` 从 H-04 `core/scopes.yaml` 的 `cluster_key` 块读取：`format={scope}::{claim_type}`、`separator="::"`（**不复制、不写死**）；注册表不可读时降级为同一 spec 默认并记录 `source`。
* 簇集合 = `{derive(leaf) for leaf in active_leaves}`；**不存在 5–8 的写死簇数**。证据：11 个实际键 → 11 簇；14 个注册 scope × 6 claim_type 的键全集可推导。
* 空集 → 0 簇、`state=unknown`、卡 `当前无簇`，不崩；`include_root=True` 时根 = H-07a `EMPTY_ROOT`。
* 未知 scope / 未注册 claim_type **不崩、不丢**：仍成簇，`unknown_scope=True` 且进入关键簇（`scope:unregistered` / `claim_type:unregistered`），不被静默隐藏。
* 重复身份：内容相同 → 幂等去重；内容不同 → `FoldError`（fail-closed）。

### 2.2 有界格 fold：只复用 H-07a

* 每簇 `(I,V,C,S)` 由 `core.state_vector.StateVectorFolder.from_leaves`（H-07a）计算；本叶**没有 `join` 实现**（AST 扫描 `fold.py` 中 `def join` = 0；`_FOLDER` 是 `StateVectorFolder` 实例）。
* 输入是**活跃叶子集**（W4 addendum P2-7）：本叶 `select_leaves` 只剔除 I5 排除（`origin=b7`/自指）与 `superseded/retracted/archived` 旧世代；quarantined **保留可见**（不贡献 `valid`，并被标关键），不把全量 DAG 历史叶集传入。
* 结合/交换/幂等由 H-07a harness 与本次 6 向量穷举（6³ / 6² / 6）复核。
* 簇内 I6 唯一性由 H-07a `from_leaves` 应用；簇键 = `(scope, claim_type)`，与 I6 键的 scope+claim_type 维度一致。
* **口径提示（给 H-09）**：全局 `constellation.state` 由一次 `from_leaves(全部活跃叶)` 得出；**不要**用「各簇 state 再 join」代替它——`S=conflict(k)` 的 k 是跨簇求和，join 取 max 会少计。卡上不变量：逐簇 state 是单源，全局 state 也是单源（H-07a）。
* **I3 authority 门（P1-1）**：H-07a 的 `(I,V,C,S)` 是 claim 级投影（按 `asserted_status` 映射），**不是** authority 门；本叶不复制/不改写 join，而在 fold 层新增 `authority_ok` 与 `authority:insufficient` 关键理由——`closure/evidence` 的 `authority.kind ∉ {human, gn004}`（none/system_auto/rule_engine/缺失）时簇必为 critical，卡 `status=attention`，**不会落 nominal/OK**。正反证据见 §2.5。

### 2.3 delta / epoch：since last ack

* `ConstellationFolder.update(leaves, seq)`：维护 `cluster_key → {identity → fingerprint}`；只对指纹变化的簇重算（`recomputed_clusters`），其余复用缓存（`reused_clusters`）。
* epoch 单调递增（fold 状态，不是输入）；delta 基线 = **最后一次 `ack()`**；首次 update（未 ack）把所有簇视为新增 —— 对应会话开始 push。
* `ack()` 后未变化的簇全部转冷（只计数）；跨多次 update 的变更在下次 ack 前**累积**（证据：B changed + C removed 同时出现在 delta）。
* 冷簇只计数：卡只详述关键簇 + 热簇，其余进入 `omitted` 与 `还有 K 个簇未展开`。
* 确定性：纯折叠与卡内容同输入同输出（叶子顺序打乱后卡逐字节一致）；epoch 计数器是唯一变化的有状态量（测试比较时排除 epoch）。

### 2.4 关键簇与预算

关键簇谓词（确定性、可从 claim_type/status/关键标记推导）：

1. `claim_type=closure` 且仍阻断闭合（非 `S=settled` 且 `V=valid`）；`claim_type=counter`（反证/安全面）；
2. `claim_type ∈ {closure, evidence}` 且 `authority.kind ∉ {human, gn004}`（none / system_auto / rule_engine / 缺失）→ `authority:insufficient`（I3）；
3. 未注册 `claim_type` / 未注册 `scope`（不可信声明必须可见）；registry 不可读（`scope_known=None`）→ `scope:registry_unavailable`（P2-2，不 fail-open）；
4. claim 显式关键标记 `critical` / `irreversible` / `safety` / `key`；
5. `status=quarantined`（I8 隔离可见）、`I=tampered`、`V=invalid`、`S=conflict`。

预算规则：`budget` 为详述行总预算；**关键簇先全部展示，永不被预算截断**；剩余额度给热簇（按严重度，再按 key 定序）；`omitted > 0` 时必写 `还有 K 个簇未展开`；关键簇本身超预算时 `truncation=critical_over_budget`（即使 K=0 也不谎称“没超预算”）。卡规模与总簇数无关（上界 `O(critical + budget)`）：29 簇实测 7 行，1200 叶折叠的卡仍受同一上界约束。

**卡状态（P1-1）**：`ConstellationCard.status ∈ {attention, nominal}`；只要存在任何关键簇即 `attention`（`nominal=false`），渲染尾行恒为 `status=attention | …`，不产生 `OK`/nominal 可被误读为通过。`Cluster.authority_ok=false` 的簇在渲染行追加 `authority=insufficient`。

**hot 口径（P2-4，单一定义）**：簇 **hot ⇔ 自上次 ack 以来有 delta**（关键簇同样适用）；`hot_count` 与每个 `ClusterCard.hot` 使用同一谓词，恒有 `hot_count + cold_count == total_clusters`。关键簇无论 hot/cold 都展示；预算剩余只用于非关键热簇。

### 2.5 authority 正反结果（P1-1 证据）

| claim | authority.kind | H-07a state（未改 join） | critical | authority_ok | 卡 |
|---|---|---|---|---|---|
| f34::closure | `none` | `I=intact V=valid C=complete S=settled` | ✅ `authority:insufficient` | false | attention |
| f27::evidence | `system_auto` | `I=intact V=valid C=complete S=settled` | ✅ `authority:insufficient` | false | attention |
| s5::closure | `rule_engine` | `I=intact V=valid C=complete S=settled` | ✅ `authority:insufficient` | false | attention |
| f37/homura-s-gun::closure | `human` | `I=intact V=valid C=complete S=settled` | ❌ 非关键 | true | nominal |
| f37/b7::evidence | `gn004` | `I=intact V=valid C=complete S=settled` | ❌ 非关键 | true | nominal |

> 三行 insufficient 的 `(I,V,C,S)` 仍是 H-07a 的 claim 级投影（`state_from_h07a=true`，本叶不复制 join），但 fold 的 authority 门与卡状态保证其**不可能落 nominal/OK**；human/gn004 则保持正常 nominal。registry 不可读（不存在的 registry 路径）：5/5 簇 critical 且含 `scope:registry_unavailable`，卡 `attention`，`scope_known=None` 不静默。

### 2.6 根 / 证明引用（单源）

* `include_root=True` 时用 H-07a `MerkleDAG.add_leaf` 按 `(anchor_id, generation)` 规范序建根，并自检 `== core.merkle.merkle_root(同序)`（同源自检，不是第二算法）。
* 卡只带 `root` + `proof_ref`（`kind=anchor-root`、`source=core.merkle.MerkleDAG`、leaf payload 为 spec §5.2 四元组、ordering、size）；簇细节仍由 pull 获取。
* 证据：卡根与 H-07a `MerkleDAG.root`、`merkle_root`、以及 H-07a `Snapshot`（`serialize/deserialize` 根校验）三处一致；本地臆造算法（拼接 content_hash 再 sha256）得到不同根 → 红先证可检出双源。

---

## 三、簇数推导与 60 组 fold == replay

### 3.1 簇数

| 项 | 值 |
|---|---|
| 注册 scope 数（H-04） | 14 |
| 键公式 | `{scope}::{claim_type}`（`::` 从注册表读取） |
| 11 个实际键 fixture | 推导簇数 **11**（不是 5–8） |
| 空集 | 0 簇（不崩） |
| 未知 scope / 空 claim_type | 各 1 簇，标 critical（不丢） |

### 3.2 差分 60 组（`fold_replay.json`）

每组随机 4–18 个叶子（seed 12000–12059），覆盖：I5 排除、旧世代、quarantined、I6 冲突、未知 scope、未注册 claim_type、关键标记。三条路径逐组比较：

1. **全量 fold**：`fold_constellation(universe, include_root=True)`；
2. **增量 fold**：`ConstellationFolder` 分 4 批（乱序切片、累积喂入），末态 `snapshot()`；
3. **独立 replay**：对每簇成员调用 H-07a `replay_state`（直线扫描实现），不经 `from_leaves`。

| 指标 | 值 |
|---|---|
| 组数 | **60** |
| 三路逐组相等（簇键 / 成员数 / `(I,V,C,S)`） | **60 / 60**（`all_equal=true`） |
| 全局 state 与 H-07a `replay_state` 相等 | 60 / 60 |
| 根与 H-07a `MerkleDAG` / `merkle_root` 相等 | 60 / 60 |
| 关键簇在卡中保留 | 60 / 60 |
| 省略句 `还有 K 个` 正确 | 60 / 60 |
| hot 口径（`hot+cold==total` 且卡项 hot 与 delta 一致） | 60 / 60 |
| 卡状态与关键簇一致（attention/nominal） | 60 / 60 |
| 覆盖触发组数 | 关键簇 60 / 排除 52 / 旧世代 42 / 隔离 23 / I6 冲突 37 / 未知 scope 32 / authority 不足 15 / 预算省略 47 |

---

## 四、关键簇保留 / 超预算“还有 K”证据

fixture：29 簇 = 6 关键簇 + 24 非关键簇 − 1 合并（`f37::craft` 同时命中 safety 标记）。

* `budget=8`：`shown_count=6`（全部关键）、`omitted=23`、`truncation=budget`、`note="还有 23 个簇未展开"`。
* `budget=2`：`shown_count=6`（关键簇超预算仍全保留）、`omitted=23`、`truncation=critical_over_budget`、`note="还有 23 个簇未展开"`。
* `budget=0`：`shown_count=6`（同上）、`omitted=23`、`truncation=critical_over_budget`。
* 仅 6 个关键簇 + `budget=2`：`shown=6`、`omitted=0`、`truncation=critical_over_budget`、`note="全部簇已展开"`（不谎称未超预算）。
* 卡行数上界：`line_count <= max(budget, critical_count) + 1`（实测 7 行）。

渲染样例（`budget=8`，节选）：

```text
f27::craft | anchors=2 I=intact V=valid C=complete S=settled | critical | quarantined=1
f34::craft | anchors=1 I=tampered V=valid C=complete S=unknown | critical
f37/b7::counter | anchors=1 I=intact V=valid C=complete S=settled | critical
f37/homura-s-gun::closure | anchors=1 I=intact V=suspect(1) C=complete S=open(1) | critical
f37::craft | anchors=1 I=intact V=valid C=complete S=settled | critical
s5::custom | anchors=1 I=intact V=invalid(1) C=complete S=open(1) | critical
status=attention | 还有 23 个簇未展开
```

> `meaning + action` 属 H-09 信号层（spec §7.3 / C-HSG-9）；本叶只提供结构事实（state / critical_reasons / delta / root），不猜语义。

---

## 五、delta / epoch 证据

| 步骤 | 结果 |
|---|---|
| 首次 update（未 ack） | 3 簇全 hot（`hot=3, cold=0`） |
| ack 后同叶集再 update | `hot=0, cold=3, delta=0`（冷簇只计数） |
| 新增 1 叶到 B 簇 | delta 仅 `{f37/b7::evidence}`；`recomputed_clusters=1, reused_clusters=2` |
| 删除 C 簇 | delta 同时含 `B=changed` 与 `C=removed`（since last ack 累积） |
| ack 后再 update | delta=0、hot=0（基线重置） |
| 两个全新 folder 同序列 | `stats` 完全相同；最终卡（含 epoch）逐字段相同 |
| 同 folder 连续两次同输入 | 卡内容相同（仅 epoch 计数不同） |
| hot 口径（P2-4） | 首轮 5/5 hot、ack 后 0/5 hot、变更后 1/5 hot；每卡恒有 `hot_count + cold_count == total_clusters`，卡项 `hot` 与 delta 集合一致 |

---

## 六、红先证（两跑制，15 案全绿）

`red_first.json`：每案 RED 期望 `AssertionError` 且实际观察到；GREEN 正向断言通过。

| # | case | RED（反事实断言 → 观察） | GREEN |
|---|---|---|---|
| 1 | critical_retention | 静默丢关键簇 → AssertionError | 关键簇全在 |
| 2 | critical_over_budget | `shown <= budget`（关键超预算时）→ AssertionError | 关键簇全保留 + 标记 |
| 3 | silent_truncation_note | 省略但 note 无“还有” → AssertionError | `还有 K 个` 且 K 守恒 |
| 4 | hardcoded_cluster_count | `total_clusters == 5` → AssertionError | 11 = 实际键全集 |
| 5 | join_idempotent | `join(x,x) != x` → AssertionError | `join(x,x) == x` |
| 6 | join_commutative | `join(x,y) != join(y,x)` → AssertionError | 交换律成立 |
| 7 | join_associative | 结合律反例 → AssertionError | 结合律成立 |
| 8 | delta_missing_cluster | 变化簇不在 delta → AssertionError | 变化簇在 delta |
| 9 | delta_cold_after_ack | ack 后仍有 delta → AssertionError | delta 清空 |
| 10 | root_dual_source | 卡根 == 本地臆造根 → AssertionError | 卡根 == H-07a 根 |
| 11 | unknown_scope_dropped | 未知 scope 簇不存在 → AssertionError | 保留且标关键 |
'| 12 | empty_set_fabricated | 空集簇数 > 0 → AssertionError | 0 簇 |
| 13 | authority_gate | authority-insufficient 的 closure/evidence 未被标关键 → AssertionError | 必为 critical + `authority:insufficient` + 卡 attention |
| 14 | registry_unavailable_not_silent | registry 不可读却落 nominal → AssertionError | 全簇 `scope:registry_unavailable` + 卡 attention |
| 15 | hot_count_consistency | `hot_count + cold_count != total` → AssertionError | 单一口径 + 卡项 hot 与 delta 一致 |'

> 结论：上述判据均具区分力（RED 侧确实失败），非恒真判据。

---

## 七、性能与护栏（负载敏感）

| 项 | 实测 |
|---|---|
| fold 1200 叶（无 root） | **0.138 s** |
| fold 200 叶 + H-07a 根 | **0.349 s** |
| 卡构建 | **0.0001 s** |
| 20 次增量 update（120 叶 + root，每次 +1 叶） | **2.42 s**；最后一步 `recomputed=1, reused=48` |
| 可用内存 | 13,118 MB（≥6144 门） |
| 单测总墙钟 | 8.5 s（< 5min；内部 deadline 110s，`within_deadline=true`） |

护栏：所有循环有界；无 `sleep` 长循环；无共享写；无子进程/可见窗；单命令内完成。
**如实说明（风险/后续）**：`include_root=True` 的成本由 H-07a `MerkleDAG.add_leaf` 的“每次追加重算根”决定（随叶数增长更陡）。本叶按 P2-6 不替换/不优化该根算法（H-07a owner），因此性能证据分两档（1200 叶无 root、200 叶 + root）。真实 legacy 规模为 86 锚点，不受影响；大规规模场景若需 root 性能，应由 H-07a 或 GL-0 裁决后再改。

---

## 八、W4 P2-6 / P2-7 与复审 P1-1/P2-2/P2-4 口径遵守

| 口径 | 遵守方式 | 证据 |
|---|---|---|
| **P2-6 根单一来源** | 只用 `core.merkle.MerkleDAG`（+ `merkle_root` 同源自检）建根；`proof_ref.source=core.merkle.MerkleDAG`；无第二根算法；卡只带根 + 引用 | root 测试 6 项；snapshot 兼容；红先证 root_dual_source |
| **P2-7 `from_leaves` 输入** | `select_leaves` 先剔除 I5 排除与旧世代（`superseded/retracted/archived`），只把**活跃叶子集**传给 `from_leaves`；不传已折叠状态、不传全量 DAG 历史 | `select_leaves` 证据 + 60 组 fold==replay（含旧世代/排除/隔离） |
| **P1-1 authority 门（I3/I8）** | `authority_ok` + `authority:insufficient` 关键理由；`closure/evidence` 的 none/system_auto/rule_engine 一律 critical；卡 `status=attention`，不落 nominal/OK；**不复制 H-07 join** | §2.5 正反表；authority_scope 机判；红先证 authority_gate |
| **P2-2 registry 不可读** | `scope_known=None` → `scope:registry_unavailable` 关键理由（全簇 critical），不 fail-open 丢弃 | registry_unavailable 机判 4 项；红先证 registry_unavailable_not_silent |
| **P2-4 hot 单一口径** | hot ⇔ since-last-ack delta；`hot_count` 与卡项 `hot` 同谓词，`hot+cold==total` | hot 机判 8 项；60 组 fold==replay 的 hot_ok；红先证 hot_count_consistency |
| **不写契约/注册表** | 未改 `core/api.py` / `INTERFACES.md` / `core/scopes.yaml` / H-07 文件 | 写面仅 `core/fold*` + `test_reports/f37/hsg/h08/**` |
| **不碰共享面/live** | 未写 `public/` / `.anchors` / `signal_api` / `views` / `ui`；未起进程；未跑 live | 本报告头与 LEDGER |

---

## 九、器械自检（观测动作确实发生）

`selfcheck.json`：`ok=true`。关键观测：

* `core/fold.py` / `core/fold_epoch.py` 实际存在且被导入；`core.merkle` / `core.state_vector` 导入路径为 H-07a 源文件。
* H-04 注册表 `cluster_key` 块与 `::` 分隔符被实际读取（同时独立读原文件比对）。
* 簇数 > 0、成员数求和 == 输入活跃叶数、卡至少 1 行、根为合法 `sha256:` 摘要、关键簇 reasons 非空。
* 增量路径实际发生：`recomputed_clusters == 1` 且 `reused_clusters >= 1`。
* authority 门实际发生：insufficient 卡 `status=attention`、human/gn004 卡 `status=nominal`；registry 不可读时卡 `attention`；`hot+cold==total`。
* 证据文件（`fold_replay.json` / `red_first.json`）确实存在；fixtures 7 份存在。

---

## 十、边界与未闭合项

1. **H-09 未接入**：`meaning/action`、push 四类边界、五视图 API 未实现（属 H-09）。
2. **GN-004 / 人类未审**：本叶只到叶级自测 PASS，W4/F37 未闭合。
3. **根性能**：见 §七 —— H-07a 根算法未优化（不在本叶权限内）。
4. **`S=conflict(k)` 全局口径**：卡/constellation 的全局 state 由 H-07a 单遍计算；H-09 不得用簇 state 再 join 代替（§2.2）。
5. **未知 scope/claim_type 的处置**：本叶保留并标关键；L-02 的拒绝语义仍属 H-02 校验层（两者不冲突：校验器拒绝写入，折叠层不隐藏已存在数据）。
6. **authority 门的层级**：`(I,V,C,S)` 仍是 H-07a 的 claim 级投影（不在本叶改写 join）；I3 的“不得落 OK”由 fold 的 critical/`status`/`nominal` 执行。H-09 若自行渲染状态，必须读 `card.status`/`cluster.critical`，不得只看 `V/S` 判 OK。
7. **registry 不可读的处置**：全簇 critical（`scope:registry_unavailable`）属于安全侧降级；是否允许在此状态下继续 push 由 H-09/人类决定（本叶只保证不静默）。
8. **未做**：未改 spec/tasks/checklist；未写 `public/`；未迁移 legacy；未跑通道 B（MDLT，属 H-11）；未提交 git。

---

## 十一、复跑与证据清单

```powershell
python test_reports/f37/hsg/h08/tools/run_h08.py
```

| 文件 | 内容 |
|---|---|
| `evidence.json` | 131 checks 全量明细 + sections |
| `fold_replay.json` | 60 组三路 fold==replay 逐组记录（含 authority/hot/status 判定） |
| `red_first.json` | 15 案 RED/GREEN 两跑 |
| `selfcheck.json` | 器械自检观测 |
| `perf.json` | 性能（负载敏感标注）+ 内存门 |
| `summary.json` | 叶级摘要 |
| `fixtures/*.json` | 确定性叶子 fixture（11 簇 / 未知 scope / 关键预算 / delta 序列 / 注册表键口径 / authority 正反） |

---

## 十二、G-HSG-W4 复审 P1-1/P2-2/P2-4 修复（同 `task_id` 续接）

| 项 | 修复前 | 修复后 |
|---|---|---|
| **P1-1 authority 门** | `closure/evidence` 的 `authority.kind=none/system_auto` 仍按 asserted_status 得 `V=valid/S=settled`，关键谓词无 authority 门 → 可落 OK | `_authority_ok` + `authority:insufficient`；insufficient 簇 critical、卡 `attention`、渲染行标 `authority=insufficient`；human/gn004 保持 nominal；H-07a 向量不变（不复制 join） |
| **P2-2 registry 不可读** | `scope_known=None` 被视为 known → 未知 scope 信号被 fail-open | `scope_known=None` → `scope:registry_unavailable` 关键理由（全簇 critical）、卡 `attention`；`Cluster.scope_known` 显式暴露 None |
| **P2-4 hot 口径** | `hot_count` 计入关键簇、卡项 `hot` 与之可能被读成两套 | 统一 hot ⇔ since-last-ack delta；`hot_count`/卡项同谓词；`hot+cold==total` 纳入每卡与 60 组断言 |
| 红先证 | 12 案 | **15 案**（+authority_gate / registry_unavailable_not_silent / hot_count_consistency） |
| 机判 | 103 | **131（全绿）** |
| fold==replay | 60/60 | **60/60**（新增 hot/status 判定；authority 覆盖 15 组） |

> 续接方式：按上级指令使用**同一 `task_id` 续接**（本叶不可见真实 ID，`LEDGER.md` 如实标注）；未新建“回忆上一轮”会话。写面仅 `core/fold.py` / `core/fold_epoch.py` 与 `test_reports/f37/hsg/h08/**`；未改 H-07/api/scopes/H-09。





