# f37 · Homura-s-gun · H-09（signal_api push/pull + 五视图）

> **叶**：H-09（W4，单叶；写面 = `signal_api/**`、`views/**`、`test_reports/f37/hsg/h09/**`）。
> **不宣称**：W4 闭合、F37 闭合；**未提交 git**；未接 UI/产品运行时；未跑 live；未写 `.anchors` / `public/` / 共享核桥 / `b7`；未改 `core/**`（含 `api.py` / `INTERFACES.md` / `scopes.yaml` / H-07 / H-08 文件）。
> **状态**：叶级自测 **PASS**（`evidence.json.status=PASS`，119/119 checks，failures=0）；G-HSG-W4 P2-1/P2-3/P1-1、r2 P1-2/P1-3 与 r3 守卫收窄已修；GN-004 / 人类复核未发生。
> **运行**：`python test_reports/f37/hsg/h09/tools/run_h09.py`（本地、无网络、无 LLM、无子进程、无可见窗；内部 deadline 110s，实际 ≈2.6s）。
> **只读依赖**：`core/{api,fold,fold_epoch,merkle,scope_order,snapshot,state_vector,tokens,commitment}.py`、`core/scopes.yaml`（H-04）、`core/INTERFACES.md` W4 addendum（P2-4/P2-6/P2-7）。

---

## 〇、三段交接

### (1) 工程过程

1. 读 spec §7.1/§7.3/§8/§11（C-HSG-9/16）、tasks H-09 与 §12.5 H-07 P2、checklist A-C8-01~04 / C-HSG-9/16/19、`core/api.py` + `INTERFACES.md` W4 addendum。
2. 只读核对 H-08 `fold.py` / `fold_epoch.py`（`fold_constellation` / `ConstellationFolder` / `build_card` / `select_leaves` / `scope_order`）与 H-07a/H-07b（`StateVectorFolder.from_leaves`、`MerkleDAG`、`TokenAuthority.check_with_evidence` / `quorum_ok`）。
3. 只写 `signal_api/**`、`views/**`；证据只写 `test_reports/f37/hsg/h09/**`。
4. 跑 119 项机判（push 四边界 / OK / 关键簇保留 / 超预算 / 热簇 meaning-action / 五视图 3 深度 / 权限 evidence + 注册副本域绑定 / authority 门 / 多原因优先级 / registry 不可读模板 / 2520 组合扫描 / 双导入形态 / 16 案红先证 / 器械自检 / 性能与资源门），落盘证据。

### (2) 交接状态

- 叶级实现与自测：**完成（PASS）**。
- 未闭合：GN-004 独立审查、W4 汇总、UI（H-10）、双通道（H-11）、F37 收口（H-12）均未执行。
- 下一接续：H-10 直接消费 `views.registry.build_view` / `ViewGraph.to_dict()`（图就绪：节点/边/状态/证明引用/时间戳/owner/labels）；不得在 UI 重算 fold/root，push 卡由 H-09 `push` 提供。

### (3) 最终结果

- 实现：`signal_api/{push,pull,permissions,templates,service,common}.py` + `views/{model,common,constellation,task,evidence,time,responsibility,registry}.py`。
- 证据：`evidence.json`（119/119）、`push_samples.json`、`pull_samples.json`、`permissions.json`、`authority_gate.json`、`condition_precedence.json`、`combination_scan.json`、`import_modes.json`、`red_first.json`（16/16）、`selfcheck.json`、`perf.json`、`summary.json`、`fixtures/**`。
- 结论：叶级 PASS；**不等于 W4/F37 闭合**。

---

## 一、实现文件与 API

| 层 | 文件 | 主要入口 | 职责 |
|---|---|---|---|
| signal | `signal_api/push.py` | `push(boundary, leaves?, *, constellation, card, delta, budget, at, log)`；`validate_push_card`；`PushLog` | 四类边界 push；OK 行；关键簇保留；超预算“还有 K”；`meaning/action` |
| signal | `signal_api/pull.py` | `anchor_view(kind, scope, depth, *, leaves, constellation, budget, registry, hot_keys, expired_claims, rollback_epochs)` | 五 kind × 0/1/2 depth；kind/depth 失败即 `SignalError` |
| signal | `signal_api/permissions.py` | `SignalPermissions.check` / `quorum_ok_for`；`token_in_domain` | P2-4：evidence 求值 + quorum 域绑定 |
| signal | `signal_api/templates.py` | `describe_cluster`；`cluster_condition` | 模板化 `meaning + action`（非自由散文） |
| signal | `signal_api/service.py` | `SignalService.push_boundary/pull/ack/check/quorum_ok_for` | 以 H-08 `ConstellationFolder` 为单一 fold 状态的门面 |
| views | `views/model.py` | `ProofRef` / `GraphNode` / `GraphEdge` / `ViewGraph` | 图就绪数据模型（claim/evidence/root + 颜色/大小/亮度/脉冲 + labels） |
| views | `views/{constellation,task,evidence,time,responsibility}.py` | `build(...)` | 五视图投影（同一批叶子/同一 H-08 簇的不同投影） |
| views | `views/registry.py` | `build_view(kind, ...)` | kind → 投影；`assert tuple(BUILDERS) == VIEW_KINDS` |
| views | `views/common.py` | `scope_filter` / `plan_clusters` / 词汇 | 共享词表：kind/depth/boundary/legend/coverage/labels/owner |

类型/错误：

* `ViewGraph`：`view/scope/scope_known/depth/nodes/edges/root/omitted/note/legend/budget`；`render_lines()` 每行显式带 `claim=` / `evidence=` / `root=`。
* `PushCard`：`boundary/at/ok/lines/items/total_clusters/total_leaves/state/remaining/note/root/proof_ref/budget/meaning/action/line_count/over_expected/over_reason`。
* `SignalError(ValueError)`：所有非法输入 fail-closed，消息指名允许值。

---

## 二、push（四边界 / OK / 关键簇 / 预算 / meaning-action）

### 2.1 四边界确实发生（A-C8-03）

`SignalService` + `PushLog` 顺序触发四次（`push_samples.json`）：

| 边界 | 行数 | items | remaining | ok |
|---|---|---|---|---|
| `session_start` | 5 | 5 | 0 | false（关键簇） |
| `session_resume` | 5 | 4 | 1 | false（关键簇） |
| `pre_closure` | 6 | 5 | 1 | false（关键簇） |
| `pre_high_risk` | 5 | 4 | 2 | false（关键簇） |

* 日志顺序 == `("session_start","session_resume","pre_closure","pre_high_risk")`，每个边界恰好 1 次。
* 每张卡的 `root` 与 H-07a 根逐次一致（前两张 = 6 叶根；后两张 = 7 叶根）。
* 未知 boundary → `SignalError`。

### 2.2 无热簇（且无关键簇）→ 一行 OK

`cold_only_leaves` → 首次 update（全热）→ `ack()` → 同叶集再 push：`ok=true`、`line_count=1`、`lines[0]` 以 `OK` 开头；卡级 `meaning/action` 非空（“无需动作；继续当前任务。”）。

> 口径说明：**“无热簇”在本实现中按「无可详述的非 OK 项」落地**——关键簇（closure 未闭合 / counter / 安全标记 / 隔离 / 冲突 / 未注册）属于 I8/I10 的**非 OK** 信号，**不允许**被压成 OK；只有「无 hot 且无 critical」才输出单行 OK。

### 2.3 关键簇永不丢 / 超预算“还有 K”

fixture：12 个 `closure` 关键簇，`budget=5`：

* `shown` 仍含 **12/12** 关键簇；`line_count=12`；`over_expected=true`；`over_reason=critical_retention`（>10 行**明说原因**，不静默）。
* fixture：6 关键 + 24 冷簇，`budget=8` → 6 关键全在 + 末尾 `还有 24 个簇未展开`（`remaining=24`，`lines[-1] == note`）。
* 6 关键 + 24 冷簇实测 `line_count=7`。
* `fold` 卡若出现 omitted 但 note 无“还有”→ `SignalError`（fail-closed）。

### 2.4 meaning + action（模板生成，零上下文可读）

* 每条非 OK item 由固定 condition→template 表生成（`integrity_tampered/evidence_invalid/state_conflict/closure_unsettled/counter_signal/unregistered_scope/unregistered_claim_type/quarantined/evidence_incomplete/state_unknown/key_flag/nominal`），占位符仅 `{key}/{claim_type}/{members}/{state}`。
* hot 项追加固定后缀：meaning「（相对上次确认已变化）」、action「确认无误后调用 ack，使该簇转冷。」
* 行文本同时内嵌 `meaning: ... | action: ...`，结构化 payload 亦分列（`items[].meaning/action`）。
* 测试：所有 item 的 `meaning/action` 非空；hot item 全部含 hot 后缀与 `ack`。

### 2.5 热卡行数实测（工程验收期望，非系统约束）

| 场景 | 行数 | 说明 |
|---|---|---|
| OK（无 hot / 无 critical） | **1** | 单行 OK |
| 6 关键 + 24 冷，budget=8 | **7** | 6 关键 + 1 句“还有 24 个” |
| 20 个热簇，budget=8 | **9** | 8 热 + 1 句“还有 14 个”（≤10） |
| 12 个关键簇，budget=5 | **12** | 关键簇保留优先于预算（`critical_retention`，已说明） |
| 120 叶合成 fixture（28 关键簇） | **29** | `over_expected=true` / `over_reason=critical_retention`（已说明；合成数据非典型热卡） |

> 结论：默认预算（8）下典型 hot 卡 ≤9 行；>10 行只发生在关键簇超过 10 个时，且 **`over_expected/over_reason` 明示原因**。

---

## 三、pull（五 kind × 0/1/2 depth；自描述 + 证明引用）

fixture = `leaves_matrix`（5 簇 / 6 锚点：closure 未闭合、evidence 已支持、safety key、I6 冲突、未知 scope 且无证据；authority 混合 human / gn004 / rule_engine）。全部投影共享同一个 H-07a 根。

| kind | d0 | d1 | d2 | 关键观测 |
|---|---|---|---|---|
| constellation | 5 | 11 | 11 | 簇=星团；d≥1 展开 anchor（part_of） |
| task | 5 | 10 | 16 | scope DAG `part_of`（`f37/homura-s-gun→f37`、`f37/b7→f37`）+ `refines` roll-up |
| evidence | 5 | 13 | 13 | anchor→evidence（`evidences`，同 ref 去重）；无证据 → `evidence_missing` + **dashed** |
| time | 5 | 11 | 11 | 全局时间链 `at_time` = anchors−1（6→5） |
| responsibility | 3 | 8 | 14 | 3 个 owner（human/gn004/rule_engine）；I6 冲突簇 `f34::craft` 高亮 |

* **自描述**：`ViewGraph.legend` 解释 color/impact/brightness/pulse/dashed/proof/depth；`render_lines()` 每行带 `claim=` / `evidence=` / `root=`；无空 label/kind。
* **证明引用**：所有节点 `proof.to_dict()` 恰为 `{claim, evidence, root}`；所有节点 `proof.root == graph.root == H-07a 根`（单一来源）。
* **depth 语义**：0=摘要（仅簇/分组）、1=展开（+成员引用）、2=明细（+每锚点证明字段）；node 数随 depth 单调不减。
* **正向 15 次命中**：kind 命中 3/3/3/3/3，depth 命中 5/5/5（`pull_samples.json`）。
* **scope 过滤**：注册 scope 用 H-04 偏序（`f37` → 3 叶，root 与过滤后 H-07a 根一致）；未注册 scope 退化为**精确 scope 匹配**并标记 `scope_known=false`（不猜、不扩面）。
* **空集**：0 节点/0 边、`note=当前无簇`，不伪造。
* **反例（全部 fail-closed）**：未知 kind、`depth ∈ {3,-1,"1",True,1.5,None}`、与叶集不匹配的 constellation、无 H-07a root 的 constellation → `SignalError`。
* **不一次性铺开**：d≥1 的簇/成员展开受 `budget` 约束，超出写“还有 K 个对象未展开”。

---

## 四、权限求值（P2-4）

### 4.1 `check` 必须走 evidence 求值

`SignalPermissions.check` 只调用 **`TokenAuthority.check_with_evidence`**（不暴露 raw `check` 通路）。实测（`permissions.json`）：

| 场景 | 结果 |
|---|---|
| `homura` / `anchor.write` / `f37/homura-s-gun`，`requirement=file`、无 evidence | **False** |
| 同上 + `["doc.md"]` | **True** |
| `gn004` / `anchor.write` / `f37`，`requirement=none` | **True** |
| `homura` / `anchor.write` / `f34`（scope 不覆盖） | **False** |
| `homura` / `anchor.read`（capability 不覆盖） | **False** |
| `lapsed`（过期令牌） | **False** |
| 器械自检 | `calls` 只含 `check_with_evidence` / `quorum_ok_for`，**无 `check`** |

### 4.2 `quorum_ok` 域绑定（拒绝跨 capability/scope 拼凑）

`quorum_ok_for(tokens, capability, scope, required)` 先按 `(capability, scope)` 过滤**已注册且未撤销**的令牌，再调 `TokenAuthority.quorum_ok`：

| 场景 | 域绑定结果 | raw H-07b `quorum_ok` |
|---|---|---|
| 同域两令牌（`f37` + `f37`） | **True** | True |
| 跨 scope 拼凑（`f37` + `f34`） | **False**（filtered 2→1） | True（**开放边界**，即 P2-4 要关掉的） |
| 跨 capability 拼凑（`anchor.write` + `anchor.read`） | **False**（filtered 2→1） | True |
| 令牌 `quorum=2` 但同域仅 1 个 | **False** | — |
| 同上 + 同域第 2 个令牌 | **True** | — |
| 父 scope `f37` 覆盖请求 `f37/homura-s-gun` | **True** | — |

* 过滤记录可审计：每次 `quorum_ok_for` 都记录 `supplied / filtered / filtered_token_ids / result`。
* 本地 `_covers` 与 H-07b 单令牌覆盖**差分一致**（20 组 `token_in_domain == TokenAuthority.check`，按各令牌自身 capability 比较）。
* **H-07b 接口缺口**：**无**。addendum 明文允许 `quorum_ok_for` 包装；`check_with_evidence` 已存在；`core/**` 零改动。

---

## 五、红先证（两跑制，16/16 全绿）

`red_first.json`：每案 RED = **反事实断言必须失败**（实际观察 `AssertionError`），GREEN = 正向断言通过。

| # | case | RED 反事实 | GREEN |
|---|---|---|---|
| 1 | meaning_dropped | 去掉 item `meaning` 的卡被接受 | 必拒绝（`SignalError`） |
| 2 | action_dropped | 去掉 item `action` 的卡被接受 | 必拒绝 |
| 3 | silent_critical_truncation | 静默删掉关键簇的卡被接受 | 必拒绝（并报缺失 critical keys） |
| 4 | silent_remainder_note | `remaining>0` 但 note 无“还有”的卡被接受 | 必拒绝 |
| 5 | fake_ok_with_items | `ok=true` 且带 items 的卡被接受 | 必拒绝 |
| 6 | evidence_ignored | 无 evidence 的 `check` 被当作 True | 实际 False |
| 7 | cross_domain_quorum | 跨 scope 拼凑 quorum 被接受 | 实际 False |
| 8 | forged_token_domain | 同 id 伪造 capability（read→write）的令牌被计入 quorum | 实际 False（naive 副本计数=2，注册副本=1） |
| 9 | authority_insufficient_as_ok | `V=valid/S=settled` 但 authority=none/system_auto/rule_engine 的 push 被当作 OK | 实际 `ok=false` / `status=attention` |
| 10 | multi_reason_push_raises | 多原因（authority + closure 未闭合 / evidence invalid）push 抛 `SignalError` | 实际出卡：`ok=false`/`attention`，condition=authority_insufficient，meaning 含“同时命中关键原因” |
| 11 | registry_unavailable_nominal | registry 不可读的 critical 行落到 nominal 文案（“当前可支持/无需额外动作”） | 实际 `registry_unavailable` 模板：meaning 含“注册表不可读/无法确认管辖归属”，action 含“恢复/隔离” |
| 12 | critical_state_unknown_raises | `critical + state_unknown`（craft/未闭合/critical flag）push 抛 `SignalError`（r3 守卫过宽） | 实际出卡：`ok=false`/`attention`，condition=`state_unknown`，不抛异常 |
| 13 | illegal_kind_accepted | 未知 kind 被接受 | 实际 `SignalError` |
| 14 | illegal_depth_accepted | `depth=7` 被接受 | 实际 `SignalError` |
| 15 | mismatched_constellation_accepted | 叶集不匹配的 constellation 被接受 | 实际 `SignalError` |
| 16 | rootless_constellation_accepted | 无 H-07a root 的 constellation 被接受 | 实际 `SignalError` |

> 判据均具区分力（RED 侧确实失败），非恒真判据；#8/#9 为 G-HSG-W4 新增，#10/#11 为 r2 新增，#12 为 r3 新增。

---

## 六、器械自检（观测动作确实发生）

`selfcheck.json.ok=true`（29 个布尔观测全真）：

* `signal_api/push.py`、`views/registry.py` 实际存在且被导入；15 次 `kind × depth` 均返回 `ViewGraph`，`view/depth` 与请求一致（矩阵已落盘）。
* push 卡 root == H-07a 根；`line_count == len(lines)`；每条非 OK item 有 meaning/action。
* 所有 pull 节点 `proof.root == graph.root == H-07a 根`；proof 键恰为 `{claim,evidence,root}`。
* 四边界日志齐全且各 1 次；权限 `check_with_evidence`、域过滤（supplied 2 → filtered 1）与**注册副本解析**（forged_copies ≥1）均实际发生。
* **authority 门**：insufficient fixture 的 push `status=attention`/`ok=false`/`authority_insufficient=3`，item condition 全为 `authority_insufficient`；多原因 fixture 不抛异常且保留“同时命中关键原因”。
* **registry 不可读**：`scope:registry_unavailable` 使用专用模板（“注册表不可读/恢复/隔离”），无 nominal 文案。
* **r3 守卫**：`critical + state_unknown` 出卡（`ok=false`/`attention`），2520 组合扫描 **0 例外**（`combination_scan.json`）。
* **双导入形态**：`importlib.import_module("模块13_...views.*")` 12 个模块全部加载，且 package 模式与 flat 模式投影同一 root。
* fixture 6 份（含 `authority_gate.json` / `condition_precedence.json`）、`red_first.json` / `permissions.json` / `pull_samples.json` / `authority_gate.json` / `condition_precedence.json` / `import_modes.json` 存在。
* **源码审计**（AST）：`signal_api/**` + `views/**` **无** `hashlib` / `commitment` / `merkle` 导入、**无** `def join`、**无** `sha256(` 计算——即不另立根/不重算状态；六个消费 core 的 views 文件均含 `level=2` 的 `..core` 相对导入。

---

## 七、性能与护栏（负载敏感）

| 项 | 实测 |
|---|---|
| push（预建 120 叶 constellation） | **0.0004 s** |
| 20 次增量边界 push（60→80 叶 + root） | **1.52 s** |
| 15 个视图（预建 constellation） | **0.062 s**；单视图最大 **0.008 s** |
| 冷启动 pull（60 叶 fold + H-07a root） | **0.068 s** |
| 可用内存 | **13,464 MB**（≥6144 门） |
| 单命令墙钟 | **2.6 s**（< 5min；内部 deadline 110s） |

护栏：所有循环有界（pull budget、cluster plan、`MAX_LEAVES_PER_FOLD` 由 H-08 管）；无 `sleep` 长循环；无子进程/可见窗；无共享写；单命令内完成。

---

## 八、W4 addendum 口径遵守（P2-4 / P2-6 / P2-7）

| 口径 | 遵守方式 | 证据 |
|---|---|---|
| **P2-4 evidence** | `check` 只走 `check_with_evidence`；无 raw `check` 通路 | 正/反 evidence 用例 + `calls` 器械自检 |
| **P2-4 quorum 域绑定** | 先按 `(capability, scope)` 过滤有效令牌，再 `quorum_ok`；`quorum_ok_for` 包装 | 跨 scope / 跨 capability 均拒绝；raw 对照证明开放边界存在 |
| **P2-6 root 单一来源** | 卡/视图只透传 `constellation.root`（H-08 内由 `MerkleDAG` 建根）；本层零哈希 | root 等式 + AST 审计（无 merkle/hashlib/commitment 导入） |
| **P2-7 `from_leaves` 输入** | pull 先 `fold.select_leaves` 取活跃叶集；外部 constellation 必须与过滤后叶数一致；不传全量历史/已折叠状态 | 旧世代/排除由 `select_leaves` 处理；mismatch 反例 |
| **不改 core** | `core/**` 零改动（含 `api.py` / `INTERFACES.md` / `scopes.yaml` / H-07 / H-08） | 写面清单 |
| **不接产品/UI/live** | 仅库级 API；无 UI、无运行时接线、无 live、无可见窗 | 报告头与 LEDGER |

---

## 九、未闭合项与风险（如实登记）

1. **GN-004 / 人类未审**：本叶只到叶级自测 PASS；**W4/F37 未闭合**。
2. **未接 UI/产品运行时**（按指令）：H-10 仍须消费本层；UI 五视图/语义缩放未做。
3. **通道 B（MDLT）未跑**：属 H-11；本叶只做通道 A（机判）。
4. **push 边界是库级 API**：四个边界由调用方触发；产品运行时接线不在本叶写面，尚无“真实会话边界自动调用”证据（C-HSG-16 的 live 侧归 H-10/H-11）。
5. **PushLog 仅内存**：作为四边界证据；不持久化、不写共享面。
6. **time 视图的回滚纪元由调用方传入**（H-07b `RollbackEpoch`）；本层不自行发明回滚事件。
7. **过期证据由调用方标记**：`expired_claims` 由 H-07b `valid_until` 求值后传入；本层只画 dashed，不做时效语义裁判（避免猜语义）。
8. **未注册 scope 的 pull 过滤退化为精确匹配**（`scope_known=false`），不扩面、不猜测；是否要拒绝整次 pull 属后续口径。
9. **>10 行场景**：仅关键簇 >10 时出现（含 120 叶合成 fixture 的 28 关键簇 → 29 行）；已用 `over_expected/over_reason` 明示，非静默。典型 hot 卡实测 ≤9 行。
10. **根性能**：沿用 H-07a `MerkleDAG`（P2-6 禁改），大规模带根成本由 H-07a owner 决定；本叶不优化、不替换。
11. **`S=conflict(k)` 全局口径**：pull 的簇 state / 全局根均来自 H-08 单源；未用簇 state 再 join 代替全局 state。
12. **未做**：未改 spec/tasks/checklist；未写 `public/`；未迁移 legacy；未提交 git。

---

## 十、复跑与证据清单

```powershell
python test_reports/f37/hsg/h09/tools/run_h09.py
```

| 文件 | 内容 |
|---|---|
| `evidence.json` | 119 checks 全量明细 + sections + 耗时 |
| `push_samples.json` | 四边界卡、日志、根、status |
| `pull_samples.json` | 五 kind × 3 depth 矩阵、命中数、样例边/冲突/scope/空集 |
| `permissions.json` | check evidence 正反、quorum 域绑定正反、**注册副本解析/伪造计数** |
| `authority_gate.json` | P1-1：authority=none/system_auto/rule_engine → attention / ok=false；human/gn004 控制组 nominal |
| `condition_precedence.json` | P1-2 多原因（authority+state-class）出卡；P1-3 registry_unavailable 专用模板 |
| `combination_scan.json` | r3：2520 组合 push 不抛（6×5×7×6×2），含 critical+state_unknown 特例 |
| `import_modes.json` | P2-3：package（`模块13_...views.*`）与 flat 双模式加载 + 同 root |
| `red_first.json` | 16 案 RED/GREEN 两跑（含 forged_token_domain / authority_insufficient_as_ok / multi_reason_push_raises / registry_unavailable_nominal / critical_state_unknown_raises） |
| `selfcheck.json` | 器械自检（kind/depth 命中、fixture 计数、实际调用、注册副本、多原因/registry 模板、双导入、AST 源码审计） |
| `perf.json` | 性能（负载敏感标注）+ 内存门 + 行数期望 |
| `summary.json` | 叶级摘要 |
| `fixtures/*.json` | `leaves_matrix` / `push_expectations` / `pull_expectations` / `permissions_fixture` / `authority_gate` / `condition_precedence` |

---

## 十一、G-HSG-W4 复审修复（同一 `task_id` 续接；2026-10-30）

### 11.1 P2-1：quorum 域过滤改用注册副本（产品实现）

* **根因**：旧 `quorum_ok_for` 直接对**调用方传入的 token 对象**做 capability/scope 过滤；同 id 伪造副本（registered `anchor.read` → 伪造 `anchor.write`，或 registered `f34` → 伪造 `f37`）会被计入域内，跨域拼凑可过。
* **修复**：`quorum_ok_for` 只把调用对象当 **id**：逐条 `TokenAuthority.get(token_id)` 取注册副本，域过滤（capability/scope）、revoked、expiry 全部读注册副本；未知 id 不计入；伪造副本单独计数（`forged_copies`）并落审计；过滤后的注册副本再交 `quorum_ok`。
* **正/反证据**（`permissions.json`）：
  * 同域注册副本 [writer_f37, writer_f37b] → `true`；父 scope 覆盖 → `true`。
  * 伪造 capability（reader_f37 同 id → write）：naive 副本过滤计数 **2**，注册副本绑定 **false**（filtered=1）。
  * 伪造 scope（writer_f34 同 id → f37）：naive **2**，绑定 **false**（filtered=1）。
  * 未知 id：`unknown_ids=1`、`resolved_from_registry=1`、`filtered=1`、`result=false`。
  * 非权威字段伪造（writer_f37 只改 actor）→ 仍 **true**（`forged_copies=1`，说明权威源是注册副本而非调用对象）。
* **红先证**：`forged_token_domain` 的 RED（“伪造令牌被计入”）失败；GREEN（拒绝）通过。
* **测试索引修正（非产品缺陷）**：unknown 断言原用 `permissions.calls[-1]`，读到后续调用；现改为调用后立即快照 `unknown_call = permissions.calls[-1]`，并逐字段断言 `unknown_ids=1` / `resolved=1` / `filtered=1` / `result=false`。

### 11.2 P2-3：views 导入形态（产品实现）

* **根因**：`views/*` 使用绝对 `from core import ...`，仅扁平 `sys.path=M` 可用；`import_module("模块13_...views.*")` 断裂（`ModuleNotFoundError: core`）。
* **修复**：`views/{common,constellation,task,evidence,time,responsibility}.py` 改为 **相对优先**（`from ..core ...` / `from ..core.api ...`），`except ImportError` 回退扁平 `from core ...`；与 `signal_api/**` 形态一致。
* **证据**（`import_modes.json`）：`importlib.import_module` 加载 **12/12** 个 `views.*` + `signal_api.*` 模块；package 模式与 flat 模式对同一叶子投影出**相同 root / 相同节点数**；AST 审计确认六个消费 core 的 views 文件均含 `level=2` 的 `..core` 导入。

### 11.3 P1-1：authority 门在 push 卡生效（产品实现）

* **根因**：旧 push 仅看 `items`（H-08 关键簇）判 OK；H-08 已把 `authority:insufficient` 纳入 critical，但 push 未读取 `card.status` / `cluster.authority_ok`，且模板无 authority 语义。
* **修复**：
  * `push` 读取 `card.status`（`attention|nominal`）判 OK：**`status != nominal` 一律不得 OK**；OK 行显式带 `status=nominal`；`attention` 却无详述项时 fail-closed（拒绝渲染 OK）。
  * `PushItem.authority_ok` + `PushCard.status` / `authority_insufficient`；行文本追加 `authority=insufficient`。
  * 新增模板 `authority_insufficient`（I3）：meaning 明说“closure/evidence 只接受 human/gn004，当前 none/system_auto/rule_engine 或缺失，即使 valid/settled 也不能 OK”；action 要求补 authority + 新 generation + supersedes + 重跑 validator。
  * `validate_push_card` 增加 `expected_status` 一致性断言与“insufficient authority 但 condition 非 authority_insufficient”拒绝。
* **fixture**（`authority_gate.json`）：
  * insufficient：`f34::closure`（authority=none）、`f27::evidence`（system_auto）、`f30::closure`（rule_engine），三簇 H-07a state 均为 `I=intact V=valid C=complete S=settled`；H-08 `authority_ok=false` + critical + `status=attention`；push `ok=false`、`authority_insufficient=3`、items condition 全为 `authority_insufficient`、行含 `authority=insufficient`。
  * control：human/gn004 两簇 → H-08 `status=nominal`，push 单行 OK。
* **红先证**：`authority_insufficient_as_ok` 的 RED（“V=valid/S=settled 即 OK”）失败；GREEN（`ok=false`/`attention`）通过。

### 11.4 复跑结果

`python test_reports/f37/hsg/h09/tools/run_h09.py` → **PASS**，**119/119 checks**，16/16 红先证，≈3.1s（deadline 110s）。`summary.json` / `evidence.json` / `permissions.json` / `authority_gate.json` / `condition_precedence.json` / `combination_scan.json` / `import_modes.json` / `red_first.json` / `selfcheck.json` 已更新。


### 11.5 P1-2：多原因组合 push 抛 `SignalError`（r2）

* **根因**：`cluster_condition` 旧优先级把 `closure_unsettled` / `evidence_invalid` 放在 `authority:insufficient` 之前；`validate_push_card` 又要求 `authority_ok=False ⇒ condition=authority_insufficient`，两者冲突 → `SignalError`。
* **修复**：`authority:insufficient`（及 `scope:registry_unavailable`）作为 **gate condition 优先**；`describe_cluster` 对多原因追加确定性的“同时命中关键原因：…”（不丢其它 critical fact）；`push.validate_push_card` 增加“critical 簇不得落 nominal/state_unknown”不变量。
* **fixture / 证据**：`f34::closure`（未闭合 + authority=none）与 `f27::evidence`（V=invalid + authority=rule_engine）均**正常出卡**：`card.status=attention`、`push.ok=false`、condition 全为 `authority_insufficient`、meaning 含“同时命中关键原因”；`condition_precedence.json`。
* **红先证**：`multi_reason_push_raises` 的 RED（“push 抛 SignalError”）失败；GREEN（出卡 + reason 保留）通过。

### 11.6 P1-3：`scope:registry_unavailable` 无模板（r2）

* **根因**：`scope:registry_unavailable` 未映射 condition；当 H-07a state 仍为 valid/settled 时落到 `nominal` 模板（“当前可支持/无需额外动作”），与 critical 事实矛盾。
* **修复**：新增 `registry_unavailable` 模板与 condition（优先于状态类原因）：meaning=“注册表不可读，无法确认管辖归属”；action=“恢复 registry 或按隔离处理（UNVERIFIED）”。
* **fixture / 证据**：缺失 registry 路径 → `scope_known=None` + `scope:registry_unavailable`；push `ok=false`/`attention`，两行均 condition=`registry_unavailable`，无“当前可支持/无需额外动作”字样。
* **红先证**：`registry_unavailable_nominal` 的 RED（“落到 nominal 文案”）失败；GREEN（专用模板）通过。


### 11.7 r3 P1：守卫过宽（`critical + state_unknown` 误拒）

* **根因**：`push.validate_push_card` 的守卫写成 `critical and condition in ("nominal", "state_unknown")`；但 `state_unknown` 模板本身可行动（“补充证据/重新求值…”），导致 craft/coverage/custom/evidence 的 `asserted=未闭合` + critical 组合（2520 扫描中 204 例）抛 `SignalError`。
* **修复**：`signal_api/push.py:261` 守卫收窄为 `critical and condition == "nominal"`；`state_unknown`（以及 key_flag 等）保持可出卡。
* **2520 组合扫描**（`combination_scan.json`）：6 claim_type × 5 authority × 7 asserted × 6 status × 2 critical-flag = **2520**；`push` 例外 **0**；condition 分布：authority_insufficient 420 / counter_signal 310 / key_flag 276 / quarantined 238 / evidence_invalid 192 / state_unknown 136 / closure_unsettled 116（其余为无 item 的 cold/nominal 组合，未进入条件计数）。
* **特例**：`craft + authority=human + asserted=未闭合 + status=active + critical flag` → `ok=false`、`status=attention`、condition=`state_unknown`、不抛异常。
* **红先证**：`critical_state_unknown_raises` 的 RED（“push 抛 SignalError”）失败；GREEN（出卡 + state_unknown）通过。
