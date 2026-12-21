# H-07b · 能力令牌 / 回滚纪元 / valid_until 求值 · REPORT

> 叶：f37/homura-s-gun W3 · H-07b（`general`）· 拉起方 GL-0
> 写面：`modules/模块13_Homura-s-gun锚点契约/core/tokens.py`、`core/rollback.py`、`core/valid_until.py`、`test_reports/f37/hsg/h07/b/**`
> **未宣称 H-07b / H-07 / W3 / F37 闭合**；未提交 git；未跑 live；未写 `public/**`、`.anchors/**`、`core/api.py`、`core/INTERFACES.md`、`core/__init__.py`、`core/scopes.yaml`、`core/fold*`、`h07/a`、共享核/桥/b7。
> `actual_agent_id`：**当前不可判定**（本叶执行期间未观察到 `task` 工具返回的 `task_id`；按 rules-7 由拉起方捕获回填）。

---

## 〇、三段交接

### (1) 工程过程

1. 独立读取 f37 四锚（spec §1.3 有序但流动 / §4.3 状态向量 / §4.4 能力令牌·回滚纪元·证据依赖失效 / §5.2 valid_until / §11 C-HSG-13）、tasks H-07、checklist A-C6-03 / A-C6-05 / C-HSG-13。
2. 独立读取 GL-0 契约 `core/api.py`、`core/INTERFACES.md`（只读，未改），只 import `core.api` 的冻结类型；未假设 `h07/a` 任何文件存在。
3. 实现三个模块：`TokenAuthority`（issue/delegate/revoke/check/check_with_evidence/quorum_ok）、`RollbackEngine`（apply_epoch/affected）、`ValidUntilChecker`（evaluate）。
4. 建立 fixtures（令牌 14 案 / 回滚图 1 图 7 epoch / 时效 23 案）与机判编排 `tools/check_h07b.py`。
5. 两跑：GREEN（预期通过）+ RED（反事实断言必须抛 `AssertionError`），共 10 项红先证。
6. 复跑全绿；落盘 tokens/rollback/valid_until/red_first/performance/self_check/summary 证据。

### (2) 交接状态

| 项 | 三值 | 说明 |
|---|---|---|
| H-07b 交付物 | **已就位** | 三模块 + fixtures + 机判证据 + REPORT/LEDGER |
| H-07b 任务闭合 | **未闭合** | 叶不越级宣称闭合；待 GL-0 集成 + GN-004 独立复核 |
| H-07 / W3 / F37 | **未闭合** | 本叶不宣称 |
| C-HSG-13 | **证据具备，待签收** | 能力令牌 / 回滚纪元 / 证据依赖失效均有机械证据 |
| `valid_until` 求值（§5.2） | **证据具备** | seq/time/dependency 单用与组合、fail-closed |
| 与 H-07a 并行 | **无共享写** | 仅 import `core.api`；GL-0 文件前后哈希一致 |

### (3) 最终结果

`summary.json` = **PASS**：tokens 14/14、rollback 8/8、valid_until 24/24、red_first 10/10、integration_h07a PASS（7/7 样本相等）、performance PASS、self_check 21/21。

---

## 一、实现文件与 API

| 文件 | 实现 |
|---|---|
| `core/tokens.py` | `TokenAuthority` + `CapabilityError` |
| `core/rollback.py` | `RollbackEngine` + `RollbackError` + `affected_dependency_index` |
| `core/valid_until.py` | `ValidUntilChecker` + `ValidUntilResult` 返回 |

协议对齐（`core.api`）：

```python
CapabilityEvaluator: issue / delegate / revoke / check / quorum_ok   # 全部实现
RollbackEvaluator:   apply_epoch / affected                         # 全部实现
ValidUntilEvaluator: evaluate(claim, context) -> ValidUntilResult   # 全部实现
```

额外能力（不替换协议）：`check_with_evidence(...)`、`delegate(... scope/evidence_requirement/expiry/quorum)`、`active_tokens()`、`revocation_reason()`、`applied_epochs()`、`watermark()`、`history()`。

---

## 二、能力令牌（A-C6-05 / C-HSG-13）

### 2.1 语义

- **字段**：`actor / capability / scope / evidence_requirement / expiry / delegable / revocable / quorum`（`CapabilityToken` 原样使用）。
- **委托链**：仅 `delegable=True` 可委托；子令继承父令 scope/expiry/quorum，可选仅能**收窄**（capability/scope 子路径、expiry 不后延、evidence 要求不减弱、quorum 不降低）；越权（capability/scope 扩大）→ `CapabilityError`。
- **撤销**：沿委托链**级联**撤销（父撤 → 所有后代 `revoked=True`）；非 `revocable` 拒绝撤销；撤销理由必填。
- **过期**：`check(at)` 在 `at >= expiry` 时拒；`at`/expiry 不可解析 → fail-closed 返回 `False`；`expiry=None` 表示无期限（令牌层，非 `valid_until` 闭合类）。
- **quorum**：按**去重 token_id** 计数；要求 `count >= required` 且 `count >= 每个令牌自身 quorum`；`required < 1`、过期成员、已撤销成员、未知令牌 → `False`。
- **权威排名**：不改 `AUTHORITY_ORDER`（模块导入断言 + 用例逐项断言 `human > gn004 > rule_engine > system_auto`）。

### 2.2 用例结果（`tokens_results.json`，14/14 PASS，70 步）

| 用例 | 覆盖 |
|---|---|
| `issue_and_boundary_checks` | issue / capability·scope·actor 不匹配 / 到期边界（等号算过期）/ 非法 `at` |
| `delegate_chain` | 两级委托链均可 check |
| `revoke_cascade` | 父撤 → 子/孙全失效；撤销理由可查 |
| `revoke_leaf_only` | 只撤叶，兄弟与父不受影响 |
| `non_delegable_rejected` | 不可委托 → `CapabilityError` |
| `capability_escalation_rejected` | `anchor.read` 不得委出 `anchor.write`；可委出子能力 |
| `scope_escalation_rejected` | 窄 scope 不得委出更宽 scope；可委出更深 scope |
| `expiry_extension_rejected` | 子令不得后延父令 expiry |
| `non_revocable_rejected` | 不可撤销令拒绝 revoke |
| `quorum_counts_distinct_valid` | 足额通过；不足 / 重复计数 / `required=0` / 单令自带 quorum 不足 / 过期成员 → 拒 |
| `quorum_rejects_revoked` | 撤销后的 quorum 成员不计入 |
| `evidence_requirement` | `evidence_requirement=file` 时无证据拒、有证据通过 |
| `bad_inputs_fail_closed` | 非法 expiry/quorum、重复 issue、未知令牌、空撤销理由 |
| `authority_ranking_unchanged` | 令牌全生命周期后排名不变 |

---

## 三、回滚纪元（A-C6-03 / C-HSG-13）

### 3.1 语义

- **依赖图反向失效**：以目标 `(anchor_id, target_generation)` 为根，沿 `claim.depends_on` + `evidence.ref/anchor_id/target`（兼容 `anchor:` / `anchor://` / `claim:` 前缀与 `id@gen`）求**反向闭包**；闭包内 claim 全部受影响。
- **受影响 claim → `UNKNOWN`**：`asserted_status="unknown"`、`status="unknown"`。
- **必须新 generation + supersedes**：每个受影响叶子 `generation+1`，并在 `claim.supersedes` 写入 `{anchor_id, generation: 被回滚代数}`、`claim.rollback_epoch=epoch`。
- **只变换当前世代**：同一 `anchor_id` 存在历史世代时，只把**最大 generation** 的当前 claim 推进新世代，旧世代原样保留；目标世代不是当前最大世代 → `stale_target_generation`（fail-closed，禁止回滚已被取代的旧世代）。
- **`content_hash` 单源（H-07a 集成）**：新世代统一调用 `core.commitment.CommitmentBuilder.build(new_leaf)`；本地 `_content_hash` 私有算法已删除，**无双源**；`CommitmentError` → `RollbackError("commitment_failed:…")` fail-closed。
- **权威排名不变**：authority 原样保留，`AUTHORITY_ORDER` 不变。
- **fail-closed**：重复 epoch、乱序 epoch（`<= watermark`）、非法 epoch 号 / 目标 / 代数 / 理由 / 时间、目标不在指定代数 → `RollbackError`。
- **不写账本**：纯内存变换；不打开文件、不写账本。

### 3.2 证据（`rollback_results.json`，8/8 PASS）

图：`A ← B ← C ← E`，`D` 独立。

| 项 | 结果 |
|---|---|
| `affected(A@1)` | `["A", "B", "C", "E"]`（D 不在内） |
| 新 generation | A→2、B→2、C→2、E→3（E 原为 2） |
| supersedes | A/B/C 指向各自 gen1；E 指向 gen2（被回滚者） |
| 状态 | 受影响者 `unknown/unknown`；D 保持 `active`、generation 1、content_hash 不变 |
| content_hash | 受影响者全部变化；且与 `CommitmentBuilder.build` 逐字段相等（见 3.3） |
| duplicate / out-of-order / 非法输入 | 全部按预期 `RollbackError` |
| stale target（目标非当前世代） | `stale_target_generation` 拒绝 |
| 历史世代 | `A` 同时有 gen1/gen2 时，回滚当前 gen2 → gen3；gen1 原样保留且仍 `active` |
| 不写账本 | 临时目录前后均为空；保护面文件前后哈希一致 |

### 3.3 H-07a 联调证据（`integration_h07a.json`）

- 来源：`core.commitment.CommitmentBuilder.build`（`single_source` 字段显式登记）。
- 样本：连续两轮回滚（epoch1 目标 A@1 → epoch2 目标 B@2）产生的 **7 个新世代**（A2 / B2 / B3 / C2 / C3 / E3 / E4）。
- 判据：每样本 `content_hash == builder.build(leaf)` 且 `builder.verify(leaf, content_hash) == True`。
- 结果：**7/7 equal=true、verify=true**；`sample_count=7 ≥ 5`。
- 边界：`rollback.py` 已无本地哈希/JSON/`sha256` 私有双源；`commitment.py` 运行前后哈希一致（`4acf5142…`），未改 H-07a 写面。

---

## 四、`valid_until` 求值（§5.2 / §6 L-05）

### 4.1 语义

- 支持 `seq` / `time` / `dependency` **任一或组合**；组合时**全部成立才算有效**（AND）。
- **seq**：`context.seq <= valid_until.seq` 有效（等号有效），否则 `expired_seq`；缺失/非 int（含 bool）→ fail-closed。
- **time**：`now <= valid_until.time` 有效（等号有效），否则 `expired_time`；不可解析 → `invalid_time`。
- **dependency**：支持 `{ref: hash}` 与 `[{ref, hash}]` 两形；任一 ref 缺上下文 → `dependency_missing_context:<ref>`；哈希不等 → `dependency_hash_mismatch:<ref>`；空依赖 → `empty_dependency`；依赖数 >4096 → `too_many_dependencies`（终止护栏）。
- **闭合类**：`claim_type=closure` 且 `valid_until` 为空 → `permanent_closure_forbidden`；缺失 `valid_until` → `missing_valid_until`。**闭合类不得永久有效**。
- **非法/缺失**：非 mapping、空对象、未知规则键、非法 `now` → 全部 `valid=False`。
- 返回 `ValidUntilResult(valid, reason, evaluated_at)`；`evaluated_at` 回显 `context.now`（无 then 用当前 UTC）。

### 4.2 用例（`valid_until_results.json`，24/24 PASS）

- seq 边界 / 过期 / 缺上下文 / 非整数 / bool 拒绝；
- time 边界 / 过期 / 非法；
- dependency 匹配 / 哈希不符 / 缺上下文 / 缺 ref / list 形 / 空依赖 / 4097 依赖护栏；
- 组合全成立 / 组合一项失败；
- 缺失 / 闭合空 / 闭合缺失 / 非闭合空 / 未知规则 / 非 mapping / 非法 now。

逐案 `reason` 与 `evaluated_at` 均已机判落盘。

---

## 五、红先证（两跑，`red_first.json`，10/10 PASS）

方法：GREEN = 正确预期（必须通过）；RED = 反事实断言（必须抛 `AssertionError`）。每案两跑均留证。

| # | 反事实（RED 必须失败） |
|---|---|
| 1 | quorum 不足仍通过 |
| 2 | 撤销后仍通过 |
| 3 | 过期后仍通过 |
| 4 | 回滚只改排名、generation 不变 |
| 5 | 回滚不写 `supersedes` |
| 6 | 依赖哈希不符仍 `valid=True` |
| 7 | 不可委托令牌仍可委托 |
| 8 | scope 越权仍可委托 |
| 9 | 重复 epoch 被接受 |
| 10 | 闭合类永久有效 |

结果：10 案 GREEN + RED 全部符合预期；`red_error` 保留各反事实失败原因。

---

## 六、性能与终止护栏（`performance.json`，PASS；负载敏感）

| 块 | 规模 | 墙钟 | 阈值 | 结果 |
|---|---|---|---|---|
| tokens | issue 2000 + check 20000 + quorum 2000 | 1449.629 ms | <5000 ms | PASS |
| rollback | 300 叶线性依赖闭包（全部受影响，含 300 次 `CommitmentBuilder.build`） | 126.988 ms | <3000 ms | PASS |
| valid_until | 20000 次组合求值 | 149.292 ms | <3000 ms | PASS |

标注：**负载敏感**（本机墙钟护栏，非产品契约）。终止护栏：回滚闭包按叶数 +1 迭代上限防环；`valid_until` 依赖项上限 4096；三模块无网络、无 LLM、无无界循环。

---

## 七、边界与器械自检（`self_check.json`，21/21 PASS）

- 三模块与 fixtures/harness 均在允许写面内；`write_surface_is_h07_b=true`。
- 实现文件无 `h07/a` 写目标；未假设 H-07a 文件存在（只 import `core.api`）。
- 保护面文件运行前后哈希一致：`api.py 621622e5…`、`INTERFACES.md 115101da…`、`__init__.py bad1da6f…`、`scopes.yaml 07d6f47a…`、`commitment.py 4acf5142…`（H-07a 未被本叶修改）。
- `integration_h07a_single_source=true`（7 样本 ≥5）；`rollback.py` 内无本地 `sha256/json/_content_hash` 双源。
- `AUTHORITY_ORDER` 断言不变；令牌/回滚/时效方法均存在且从预期路径导入。
- fixtures 计数：tokens 14、rollback 8、valid_until 24、red_first 10（均 >0）。
- 未触 `public/`、`.anchors/`、共享核/桥/b7；未跑 live、未弹可见窗、未提交 git。

---

## 八、未闭合项与风险

1. **H-07b 未闭合**：本叶只交付实现与证据；GL-0 集成、GN-004 独立复核、C-HSG-13 最终签收均未发生。
2. **content_hash 已对齐（本轮修复）**：`rollback.py` 新世代统一调用 `core.commitment.CommitmentBuilder.build`，本地 `_content_hash` 已删除；`integration_h07a.json` 7/7 样本逐字段相等 + verify=True → **H-07a 单源，无双源**。`CommitmentError` 统一转 `RollbackError`（fail-closed）。
3. **quorum 语义边界**：`quorum_ok` 按协议只做「去重有效令牌计数 + 各令 quorum 下限」，不校验参与令牌的 capability/scope 是否同一决策域；调用方（决策层）须自行约束同一 capability/scope。未在协议内扩展。
4. **`valid_until.dependency` 键为精确字符串匹配**：不做 `anchor:` 前缀归一（回滚依赖图才归一）；上下文字典键须与声明一致。若后续要统一，属契约口径变更，需 GL-0/人类裁定。
5. **回滚不在账本留事件**：spec 的回滚纪元事件属 L0 写侧（U1），本叶明确不写账本；`RollbackEpoch` 只作为输入变换，未实现事件落账与重放。
6. **H-07a 并行**：本次运行期间 `core/` 下已出现 H-07a 的 `commitment.py`/`merkle.py`/`scope_order.py`/`state_vector.py`/`snapshot.py`；本叶未读写它们，自检只钉 GL-0 四文件。
7. **多世代回滚口径待对齐**：本实现只推进「当前最大 generation」，并以 `stale_target_generation` 拒绝回滚旧世代；若 H-07a 的 leaves 语义或 GN-004 认为应允许历史世代回滚，此处需 GL-0 裁定，勿静默放宽。
