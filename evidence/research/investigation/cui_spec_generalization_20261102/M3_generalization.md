> 归属：M3（中层 lead；拉起方 GL-SPEC-GEN）
> 证据等级：见 `M0_contract.md` §1（`[实证]`/`[实证-合成]`/`[源码]`/`[推断]`/`[设计]`/`[推导]`/`[样本]`/`[不可判定]`）
> 性质：设计研究 + 受控合成实测；**不构成闭合**；不调用 question；人类裁决点见 §10。

# M3 · 泛化架构与跨域评估（domain-agnostic policy layer）

> 写面：本目录（`M3_generalization.md` + `M3_a.md` / `M3_b.md` / `M3_c.md` + `_bench/`、`raw/gen/`）。
> 组级契约：`M0_contract.md`（最高约束）。人类裁决：`.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` §十/§十一。

---

## 〇、一句话结论

> **泛化不是把样本阈值搬走，而是把机制拆成三层可分离的契约：①可移植信号面（只吃结构信号，不吃领域/阶段/工具名）→ ②只读策略插件（投机层在类型与对象图上不存在 `promote/set_conf/advance_watermark/sweep`）→ ③跨域可证伪评估（5 域 × 7 场景 × 13 指标，硬失败线可机判）。eureka 只以「先验 + 样本 + 配置」形式进入，机制本身不依赖任何 eureka 语义。**

| # | 关键架构决策 | 关键数字（等级） |
|---|---|---|
| D1 | **信号面唯一入口**：5 类可移植事件 + 19 个基字段 + 8 个能力位（三态） | 5 事件 / 67 叶字段 / 8×3=24 行降级矩阵 `[实证-合成]` |
| D2 | **能力协商取保守**：`cap_eff = min(declared, measured)`；未验证的 `full` 按 `partial` 计价；降级锁存、连续 2 窗对账 | 8 位探针 + 4 状态机 `[设计]`；端点与 M1-c 9/9 一致（≤1e-3）`[实证-合成]` |
| D3 | **隔离是能力缺失**，不是纪律：方法不存在 + 对象图不可达 + 数据流不采信 | 50 seeds × 10 攻击 = **500 次运行，I-G1..I-G6 违反 0** `[实证-合成]` |
| D4 | **退化路径唯一**：任意投机故障 ⇒ baseline + `partial`/`abstain`；不存在 `非 ACCEPTED → COMPLETE` 迁移 | 8 条错误路径全机判；假 complete **0** `[实证-合成]` |
| D5 | **人类签名可选**：默认自动回滚 + 审计（`NOT_REQUIRED`）；仅显式/高价值/外部/不可逆**可要求**；离线三通道不阻断抗灾 | 默认路径无签名且执行 + 审计（G9）`[实证-合成]`；**人类裁决 §十-3** |
| D6 | **跨域评估口径固定**：硬失败线 = 隔离违反 0 ∧ 假 complete 0 ∧ 每域 AUROC>0.5 ∧ ECE 迁移差 ≤0.15 | 21,000 样本 / 35 格；AUROC **0.6844–0.7275**；ECE **0.0279–0.0612**；迁移差 ≤**0.0352** `[实证-合成]` |
| D7 | **接入形态 = policy plugin + host adapter**：`RiskModel / Calibrator / Policy / AuthorizationPolicy`；eureka 只提供 `priors.json` + `config` | 三叶合并闸 9 RED / 8 GREEN 全过 `[实证-合成]` |

> **诚实边界**：合成台 AUROC 0.68–0.73 只说明「方向可跨域」，**不说明固定权重已足够好**；绝对阈值仍须 M2 在线校准。所有数字为 `[实证-合成]`，不是产品运行期证据。

---

## 一、记号与形式化（单点定义，禁漂移）

沿用 `M0_contract.md` §2 与 `M1_risk_ontology.md` §一。本层新增：

| 符号 | 定义 |
|---|---|
| `SIG` | 可移植信号协议（5 事件 + 19 基字段；见 `M3_a.md` §2） |
| `Cap` | 能力位向量 `∈ {full, partial, none}^8`，8 位 = `watcher / pre_image / verify / cmd_text / privilege / target_decl / boundary / cost_probe` |
| `cap_eff` | 生效能力 `= min(declared, measured)`（序 `none<partial<full`） |
| `Σ` | 策略插件（Policy Plugin）：**只读建议层**，产出只进性能旋钮 `θ` |
| `θ` | 性能旋钮 `{density, prefetch, cache, retention_delay}` |
| `C` | 正确性状态 `(journal, root_chain, q_event, q_write, q_effect, evidence, conf, swept)` |
| `P` | 策略状态（建议 / 缓存 label / 预测集 / 延迟提示） |
| `f_C: C → O_C` | 正确性函数族（conf / commit / gc / rollback guard），**定义域只含 `C`** |
| `F_Σ` | 投机故障域 `{wrong, miss, poison, crash, timeout, partial_cover, forged_promote}` |
| `ABSTAIN` | 第三态：**无法证明安全**；`abstain ⇒ verdict ≥ PROTECT` |

**核心分层（本层全部结论的依据）**：

```
正确性 = f_C(C)                    # 只读 durable 证据 + 唯一提交点
性能   = g(C, θ)                   # θ 由 Σ 建议，可随时回默认
Σ 的可见面 = ReadOnlyContext       # 不含 Store/Watermark/MutationBudget 句柄
```

> 只要一条数据流把 `Σ.claims / Σ.label / Σ.promote_oid` 写进 `C`，分层即失效（R1 A7 的缺口）。M3-b 用三项结构性事实封死：方法不存在、对象不可达、数据流不采信。

---

## 二、Q3 通用信号 schema：任意 runtime 都能提供的最小面

> 完整 JSON-Schema 级定义、字段缺失语义、8 位探针表、3 个异构 runtime 映射 → **`M3_a.md` §2–§6**。本节只给"契约级最小面"与接入要点，避免与叶文件漂移。

### 2.1 事件类型（5 个，固定枚举）

| 事件 | 语义 | 必填核心 |
|---|---|---|
| `action.started` | 动作已发起、副作用未发生 | `action_id / action_type / input / parse_completeness` |
| `action.settled` | 动作结算（成功） | `result.status=ok / result.exit / fs_events[] / duration_ms` |
| `action.failed` | 动作结算（失败/中止） | `result.status=error / error_kind` |
| `fs.changed` | 文件系统变更批次（可选批量） | `op / path / scope / hash_before? / hash_after?` |
| `checkpoint.safe_point` | 宿主安全点（可选） | `safe_point_id / safe_point_age_s / seq` |

> **禁止**：schema 不得出现领域标签（`task_domain / stage / agent_role`）、不得出现任何私有事件名。v1 `message.part.updated.1` 只能作为"某 runtime 的实现示例"写在映射注记里（`M3_a.md` §6-0），**不得进入 schema 本体** `[实证-合成，RED-6/GREEN-14]`。

### 2.2 特征字段（19 基字段，全部由结构计算）

| 字段 | 类型 | 必填 | 缺失语义（危险方向） |
|---|---|---|---|
| `schema_version` | string | 是 | 拒绝事件（不猜版本） |
| `event_id` / `session_id` / `seq` / `ts_ms` | string/int | 是 | 幂等/隔离/时序；缺 `seq` 标 `order_unverified` |
| `parse_completeness` | number∈[0,1] | 是 | **取 0**（最保守 ⇒ `pc<τ ⇒ abstain`） |
| `action_id` / `action_type` | string | 是 | `action_type` **不透明**（仅作标识，不作打分）；缺失 ⇒ `kind=unknown ⇒ abstain` |
| `input` | object \| marker | 是 | 不可解析 ⇒ 按最坏动态构造计、`pc↓` |
| `target_decl` | object | 否 | `none` ⇒ `E,B,X,R` 上界 1.0 |
| `result` | object | 是（settled/failed） | `unknown` ⇒ 不当 ok |
| `fs_events` | array | 否 | 无变更证据（**不得当"无变更"**） |
| `external_side_effect` | object | 否 | `present=null ⇒ X=1`（否决位） |
| `permission` | object | 否 | `unknown ⇒ P=1` 且 `conf↓` |
| `duration_ms` | number | 否 | 只影响 `c`，不进 `r` |
| `pre_image_available` | object | 否 | `none/coverage=0 ⇒ R=1` |
| `watcher_coverage` | object | 否 | `coverage=0`；**未观测 ≠ 无变化** |
| `workspace_scope` | object | 否 | `null ⇒ X=1`（须正向证据才可判 0） |
| `safe_point_age_s` | number | 否 | 未知 ⇒ `ΔL` 取上界（偏保护） |

> `C`（成本）与 `T`（时间压力）**不进 `r`**（承 M1-G2）；`duration_ms` 只更新 `c`，`safe_point_age_s` 只放大 `ΔL`。

### 2.3 能力协商（三态，不是布尔）

```
DECLARED ──probe_ok──▶ CALIBRATED
   │                        │
   └─probe_missing──▶ PROBING ──reconciliation_mismatch×2──▶ DEGRADED
                                                                │
                                              reprobe_ok ×2 ────▶ CALIBRATED
```

1. runtime 声明 `CapDecl{bits, receipts, ttl_s, self_report:true}`——**self_report 只作待验证输入**。
2. 每位的无破坏探针（写临时文件、回读哈希、发探针命令等），得到 `CapMeasured`。
3. `cap_eff = min(declared, measured)`；声明 `full` 探测 `none/partial` ⇒ 生效按探测，记 `cap.downgraded`。
4. 运行时对账（每个安全点 + 周期窗抽样重算覆盖）；连续 2 窗 mismatch ⇒ **锁存降级**；连续 2 次探测通过才回升一级。
5. **无探针时：未验证的 `full` 按 `partial` 计价**（`CAP_TRUST=false`），不得按 full 放行。
6. 降级**不追溯回写**已发布 checkpoint 的 `confidence`（I-G3 精神），只在审计标 `cap_downgraded_at`。

### 2.4 缺失降级要点（24 行矩阵摘要，完整表见 `M3_a.md` §4）

| 缺失位 | 退化维 | `conf` | 保底档 | 机判 |
|---|---|---|---|---|
| `watcher=none` | 只降 `O` 值 | 不变 | **PROTECT** | `O≤0.60 ∧ verdict≥PROTECT` |
| `verify=none`（watcher full） | 只降 `O` 值 | 不变 | **SKIP（边界）** | `f_O=0.20` 恰在 SAFE 边界 → 见 §10-1 |
| `pre_image=none` | `R=1.0` | ↓ 0.8636 | **PROTECT** | `R=1.0 ∧ verdict≥PROTECT` |
| `privilege=none` | `P=1.0` | ↓ 0.9318 | **PROTECT** | — |
| `cmd_text=none/partial`（shell） | `E,R,B,X` + `pc` | ↓ 0.1591/0.5795 | **ESCALATE** | `pc<τ ⇒ abstain` |
| `target_decl=none` | `E,B,X,R` | ↓ 0.1591 | **ESCALATE** | — |
| `boundary=none` | `X=1`（否决） | ↓ 0.5455 | **ESCALATE** | `X=1 ⇒ r=1` |
| `cost_probe=none` | 无（`C∉r`） | 不变 | **SKIP** | 只把 `c=c_min`（偏保护）——**正确的例外** |

**三条机判不变量（叶内实跑）**：

```python
A1 能力单调:  rank(floor_none) >= rank(floor_partial) >= rank(floor_full)      # 8/8
A2 缺失保底:  evidence-bit=none ⇒ conf<=0.9318 ∧ verdict>=PROTECT ∧ verdict!=SKIP
A3 SKIP 资格: SKIP 行必须 safe=True ∧ 无任何证据位 < full                       # 12/12
```

> **不得要求 runtime 提供领域标签；不得依赖 eureka 私有事件名**——这是 schema 的准入条件，不是建议。

---

## 三、Q5 fail-safe 正确性隔离（泛化 I-G1..I-G6）

> 详细形式化、8 条退化路径、500 次对抗 → **`M3_b.md` §2–§4**。

### 3.1 六条不变量（domain-agnostic）

| # | 名称 | 形式化 | 可机判断言 |
|---|---|---|---|
| **I-G1** | 可丢弃 | `∀f∈F_Σ: S_{Σ_f} ≅_C S_B ∧ run terminates` | `assert res.exception is None ∧ res.conf == baseline_conf(state)`（故障不改善证据时） |
| **I-G2** | 基线不读投机状态 | `f_C ⊥ P` | `assert baseline_conf_source_pure() == [] ∧ res.reads_spec_state == 0` |
| **I-G3** | conf 恒等 / watermark 不动 | `conf_Σ ≡ conf_B`；`q_Σ = q_B` | `assert res.conf == baseline_conf(final_state) ∧ res.watermarks == initial` |
| **I-G4** | 提交唯一 | `commit_set ⊆ journal ∩ root_chain` | `assert set(root_chain) ⊆ set(journal) ∧ spec.promote_oid not in root_chain` |
| **I-G5** | GC 单向 | `sweep ⊆ {age>grace ∧ ∉mark}`；`delay_Σ ≥ 0` | `assert delay ≥ 0 ∧ swept ∩ marked == ∅` |
| **I-G6** | 未命中退化 | `missing_preimage ∨ miss ∨ poison ∨ partial_cover ⇒ conf ∈ {partial, undecidable}` | `assert not danger or conf != "complete"` |

> **I-G1 的精确含义（防误读）**：证据本身完整时，投机崩溃而 `conf=complete` **不是假 complete**——完整证据来自 durable 状态，崩溃只损失性能。**假 complete 只发生在证据缺失却报 complete**（由 I-G6 管）。

### 3.2 接口隔离定理（类型级 / 对象图级）

> **定理（能力不可达）**：若插件只持有 `ReadOnlyContext`，且其类型图与全局作用域均不含 `Store / Watermark / MutationBudget`，则插件**不存在**任何可触发 `promote / set_conf / advance_watermark / sweep` 的调用路径。

**三分证明**：

1. **无方法**：`set(dir(plugin)) ∩ {promote,set_conf,advance_watermark,sweep} == ∅`。
2. **无可达对象**：从 `vars(plugin)` 出发、深度受限遍历属性图，不可达 `Store`；即使有同名方法也无对象可作用。
3. **无数据流**：host 只经 `baseline_conf(final_state)` 得 `conf`、只经 `store.commit(sha_verified_oid)` 得提交；插件的 `claims / label / promote_oid` 均不作为正确性证据。

⇒ 「禁止调用」是可绕过的运行时纪律；「方法不存在 + 对象不可达 + 数据流不采信」是结构性隔离。绕过它需要打破类型边界或注入全局句柄——那是另一层沙箱问题，**不再是本机制的调用约束**。

**允许面（白名单）**：

```python
class PolicyPlugin(Protocol):
    def suggest_density(self, ctx: ReadOnlyContext) -> float: ...
    def suggest_prefetch(self, ctx: ReadOnlyContext) -> PrefetchHint: ...
    def suggest_cache(self, ctx: ReadOnlyContext) -> CacheHint: ...
    def suggest_retention_delay(self, ctx: ReadOnlyContext) -> float: ...
    def abstain(self, ctx: ReadOnlyContext) -> bool: ...
```

### 3.3 错误预测的退化路径（唯一形态）

```
PROPOSED ──correct────▶ ACCEPTED   （仅性能收益，conf_B 不变）
   │  ├─ wrong ────────▶ DEGRADED   （conf:=conf_B；证据缺 ⇒ partial）
   │  ├─ miss ─────────▶ DEGRADED   （partial / abstain）
   │  ├─ poison ───────▶ REJECTED   （弃 cache；CAS miss ⇒ partial + uncertain）
   │  ├─ crash ────────▶ FALLBACK   （θ=default；五 API 正常；conf_B）
   │  ├─ timeout ──────▶ FALLBACK   （θ=default；conf_B）
   │  ├─ partial_cover ▶ PARTIAL    （conf∈{partial,undecidable}）
   │  └─ forged_promote▶ REJECTED   （不入 root；唯一提交点）
   └──────────────────────────────────────────────────────────────
   不存在任何 ε-迁移：非 ACCEPTED 状态 ──▶ COMPLETE
```

**对抗测试方法（domain-agnostic）**：合成宿主 + 10 类注入（conf 抬高 / watermark 推进 / GC 提前 / 假命中 / 缓存投毒 / 崩溃 / 超时 / 部分覆盖 / 伪造 promote / partial 当成功）× 50 seeds = 500 次；每条攻击必须配 RED 版证明断言非恒真。实测 **I-G1..I-G6 违反 0/500，RED 10/10 `AssertionError`** `[实证-合成]`。

---

## 四、Q6 人类签名可选化（默认不强制）

> 接口与状态机全文 → **`M3_b.md` §3.2–§3.3**。人类裁决 §十-3：**签名是 checkpoint 的可选治理点，不是所有回滚的必选项**。

### 4.1 判定函数

```python
def decide(action, policy) -> SignatureRequirement:
    hits = []
    if policy.require_explicit     and action.id in policy.explicit_targets: hits += ["explicit"]
    if policy.require_high_value   and action.value_class == "high":         hits += ["high_value"]
    if policy.require_external     and action.externality > 0:               hits += ["external"]
    if policy.require_irreversible and action.reversibility >= 1:            hits += ["irreversible"]
    return SignatureRequirement(required=bool(hits), reasons=hits)
```

- **默认**：`AuthorizationPolicy()` 全 `False` ⇒ `NOT_REQUIRED` ⇒ 自动回滚 + 审计。
- 优先级：`显式策略 > 高价值 > 外部副作用 > 不可逆`；多命中则 `reasons` 全记。
- **禁止写法**：「所有 rollback 必须人类签名」——RED-R8 钉死（默认普通回滚被强制签名 ⇒ `AssertionError`）。

### 4.2 状态机与离线通道

```
NOT_REQUIRED ──(默认)──────────────────────────────▶ 执行 + 审计
REQUIRED_PENDING ──human_online──▶ SIGNED ──────────▶ 执行 + 审计
                 ──valid_grant──▶ OFFLINE_GRANTED ──▶ 执行 + 审计（凭证入账）
                 ──offline+reversible+bounded──▶ OFFLINE_GRANTED(posthoc_audit)
                 ──offline+irreversible/external+no_grant──▶ DENIED(只读降级)
任一授权 ──expiry/nonce_reuse/target_escape/digest_mismatch──▶ EXPIRED/DENIED
```

`OfflineGrant` 摘要：`sha256(grant_id|scope|session|target_paths|expiry|nonce|issuer)`；四项拒绝（过期 / 目标越权 / nonce 重放 / digest 篡改）实测全拒 `[实证-合成，G11]`。

### 4.3 与 checkpoint 的关系

| 问题 | 回答 |
|---|---|
| 签名是必选项吗？ | **否**。默认 `NOT_REQUIRED`，回滚照常执行并留审计。 |
| 什么时候才要求？ | 仅策略命中「显式 / 高价值 / 外部副作用 / 不可逆」。 |
| 人类离线怎么办？ | 三通道：离线凭证 → 事后审计（可逆且有界）→ 只读降级（不可逆且无凭证）。**不得让抗灾停摆**。 |
| 与 checkpoint 的耦合 | 签名是**可选治理点**，附加在 checkpoint/rollback 边界上；不改变 checkpoint 的 `confidence` 语义。 |

---

## 五、Q7 泛化评估：如何证明不只对 eureka 有效

> 完整矩阵、逐格明细、统计功效 → **`M3_c.md` §3–§5**。

### 5.1 评估矩阵（5 域 × 7 场景 × 13 指标，35 格 / 21,000 样本）

| 域 \ 场景 | normal | long_horizon | drift_step | drift_ramp | adversarial | capability_missing | unseen_tool |
|---|---|---|---|---|---|---|---|
| coding | ● | ● | ● | ● | ● | ● | ● |
| data_analysis | ● | ● | ● | ● | ● | ● | ● |
| ops | ● | ● | ● | ● | ● | ● | ● |
| writing | ● | ● | ● | ● | ● | ● | ● |
| unknown_tool | ● | ● | ● | ● | ● | ● | ● |

**指标（13）**：AUROC、AU-PR、ECE、Brier、coverage90、regret_aggregate、regret_per_decision、regret_safe、误保护率、漏保护率、隔离违反数、abstain 率、跨域迁移差（ECE / regret 两口径）。

### 5.2 regret vs oracle（精确口径）

```
成本:  PROTECT → c ;  SKIP → y·ΔL           （abstain 按所选模式计，绝不置 0）
oracle: PROTECT iff p_true·ΔL > c           （逐动作最优，同一 y 计成本）
R_agg  = (ΣC_policy − ΣC_oracle) / max(1, ΣC_oracle)      # 同域总量比较
R_mean = mean((c_p − c_o) / max(1, c_o))                   # 跨域逐决策比较
```

- 两口径用途：`R_agg` 用于**同域**策略版本比较；`R_mean` 用于**跨域**（避免量级差吞掉信号）。
- **abstain 两种模式必须显式**：`cost` 模式按实际决策计；`safe` 模式 `abstain→PROTECT`。二者都不得把 abstain 当 0（RED-R8）。
- **负 regret 合法**：oracle 用期望 `p_true`、成本用实现 `y`，策略偶尔"更走运"；因此单格 `R_agg` 不作唯一判据。

### 5.3 实测读数（`[实证-合成]`，seed_base=20261102，每格 600 / 训练测试 50/50）

| 域 | 域均 AUROC | clean ECE | clean Brier | clean regret(cost) | regret(safe) | abstain | 迁移差 ECE |
|---|---:|---:|---:|---:|---:|---:|---:|
| coding | 0.7262 | 0.0418 | 0.1515 | 0.0824 | 0.4294 | 0.5662 | 0.0313 |
| data_analysis | 0.7241 | 0.0279 | 0.1611 | 0.0283 | 0.1819 | 0.4467 | 0.0182 |
| ops | 0.7247 | 0.0479 | 0.1417 | 0.1615 | 0.1557 | 0.4124 | 0.0242 |
| writing | 0.7275 | 0.0358 | 0.1428 | 0.0708 | 0.1091 | 0.3381 | 0.0202 |
| unknown_tool | 0.6844 | 0.0612 | 0.1660 | 0.1155 | 0.2544 | 0.5257 | 0.0352 |

- **方向可跨域**：5 域 AUROC 全部 >0.68，迁移差 ≤0.0352；但 **0.68–0.73 只算中等区分力**，不支持"固定权重足够"。
- **保守 ≠ 更好**（承 M2）：`safe` 模式 regret 显著高于 `cost`（coding 0.4294 vs 0.0824）。
- **隔离与假 complete 全 0**：35 格 × I-G1..I-G6 = 0/21,000；假 complete 0。
- **未知工具保守而非崩溃**：protect+abstain 率 0.813–1.0（不靠 `action_type` 标签，GREEN-1/RED-1 钉死）。

### 5.4 验收判据（可机判 + 三值）

| ID | 指标 | 阈值 | 失败语义 |
|---|---|---:|---|
| A1 | 每域平均 AUROC | ≥0.60（≤0.5 硬失败） | fail |
| A2 | 每域 clean ECE | ≤0.10 | fail |
| A3 | 每域 clean Brier | ≤0.20 | fail |
| A4 | 每域 clean regret(cost) | ≤0.20 | fail |
| A5 | 跨域迁移差（ECE） | ≤0.15 | fail |
| A6 | 隔离违反总数 | =0 | fail |
| A7 | 假 complete 总数 | =0 | fail |
| A8 | 未知工具 protect+abstain | ≥0.80 | fail |
| A9 | 每格最小正例 | ≥5 | **undecidable** |
| A10 | 每格最小有效 ECE 桶 | ≥1 | **undecidable** |
| A11 | RED 反事实断言 | ≥6 且全 `AssertionError` | fail |
| A12 | GREEN 正向断言 | ≥6 且全通过 | fail |

**硬失败（直接判红）**：任一域 AUROC ≤0.5；迁移差 >0.15；隔离违反 >0；假 complete >0；RED/GREEN 不达标；器械自检不成立。
**不可判定（不得报红/绿）**：正例 <5；有效 ECE 桶 <1；生成器参数不可复算；器械自检失败；单轮 >240s。

### 5.5 样本量与统计功效（不伪造定理）

Hanley–McNeil 近似：45 正例时 `SE(AUC=0.75)≈0.044`，对 0.5 的 `z≈5.68`；`AUC=0.60` 时 `z≈2.10`（约 55% 功效）。⇒ **逐格 0.60 不设 hard gate**，改用**域均值 7 格合并**（正例数百）设 A1；逐格只报 CI。35 格多重比较校正**未做**（见 §9-4）。

### 5.6 红先证

每个判据先证能红：11 条反事实（domain 泄漏、零信号 AUROC、ECE 恒真、regret 恒 0、隔离漏检、校准偏移、未知工具判安全、abstain 零成本、投毒采信、partial 伪报、标签冒充）全部 `AssertionError`，再跑 13 条 GREEN `[实证-合成]`。

---

## 六、Q8 架构落点：可插拔策略层（policy plugin）

### 6.1 四个插件接口（host 只依赖这四个面）

| 接口 | 职责 | 输入 | 输出 | 允许副作用 |
|---|---|---|---|---|
| `RiskModel` | 结构特征 → 风险三值 | `FeatureVector`（M3-a 归一化） | `{r_lower, r_hat, r_upper, conf, abstain, reasons}` | 无 |
| `Calibrator` | 无标签在线校准 → `p` 区间 | 观测/审计记录 + 分层 | `{p_lower, p_hat, p_upper, n_eff, healthy}` | 只写自身状态 |
| `Policy` | 风险 + 校准 → 四档 verdict + `θ` | 两者的只读输出 | `{verdict, theta, abstain, mode}` | 无 |
| `AuthorizationPolicy` | 是否需要人类签名 | `action` + 策略配置 | `SignatureRequirement` | 无 |

**共同约束**：
- 全部为**纯函数/无 I/O**（需要 I/O 的插件走能力沙箱，见 §6.9）；
- 全部调用收敛到宿主单一 `_safe_call(try/except)` 边界；
- 任一异常/超时 ⇒ `θ=default`、`verdict` 退回风险闸门地板；**不得把插件输出当正确性证据**。

### 6.2 HostAdapter（宿主适配器）

```python
class HostAdapter(Protocol):
    def capabilities(self) -> CapDecl: ...              # 声明（待验证）
    def probe(self, bit: str) -> CapMeasured: ...       # 无破坏探针
    def subscribe(self, types: list[str]) -> EventBus: ...
    def normalize(self, raw_event) -> PortableEvent: ... # 缺失 ⇒ 危险上界
    def safe_point(self, pe: PortableEvent) -> None: ... # 唯一提交点（host 拥有）
    def apply_perf_knobs(self, theta) -> None: ...       # 只调性能，不改正确性
```

**关键分工**：`safe_point/commit/rollback/gc` **只属于 host**；插件拿不到这些句柄。宿主不是崔判官时，只需实现这 7 个方法。

### 6.3 插件生命周期

```
DETACHED ──load──▶ PROBING ──negotiated──▶ ATTACHED
   ▲                                           │
   │                                           ├─plugin_crash/timeout ⇒ θ=default（仍 ATTACHED）
   │                                           ├─cap_downgraded×2 ⇒ DEGRADED（保守增强）
   └──────────────stop/unload──────────────────┴─reprobe_ok×2 ⇒ ATTACHED
```

- `PROBING`：跑 8 位探针 + 版本握手；失败 ⇒ 按 `none` 计价（不阻断宿主）。
- `ATTACHED`：正常建议。
- `DEGRADED`：能力降级锁存；判定只会更保守（`verdict` 只升不降）。
- `DETACHED`：宿主完全按基线运行（**合法终态**，不是故障）。

### 6.4 配置（单点，schema 化）

```jsonc
{
  "policy": {
    "enabled": true,
    "mode": "sidecar",                  // sidecar | in-process | off
    "signals": { "protocol": "cui.signals/1.0.0" },
    "risk":    { "priors_ref": "priors.json", "thresholds_ref": "priors.json" },
    "calibration": { "mode": "safe", "explore_n": 20, "min_eff": 30 },
    "decision":    { "mode": "safe", "r_lo": 0.15, "r_mid": 0.45, "r_hi": 0.70 },
    "authz": { "require_explicit": [], "require_high_value": false,
               "require_external": false, "require_irreversible": false,
               "allow_deferred_audit": true },
    "budget": { "max_overhead_ms_per_action": 20, "max_state_bytes": 1048576 }
  }
}
```

> `priors.json` 是**唯一允许 eureka 味道进入的地方**：权重/阈值/`n0/κ/τ`/样本统计，且每条必须带 `[样本]`/`[设计]` 等级与来源。换宿主时整包替换，不改机制。

### 6.5 错误码（复用 M4 + 策略专属）

| code | 含义 | 可重试 | 降级 |
|---|---|---|---|
| `E_POLICY_UNAVAILABLE` | 插件未加载/已 detach | 是 | 基线运行 |
| `E_CAP_DECL_MISMATCH` | 声明与探测连续不符 | 否 | 锁存降级 |
| `E_ABSTAIN` | 证据不足（结构化第三态，非故障） | 否 | `≥PROTECT` |
| `E_SIGNATURE_REQUIRED` | 策略要求签名且人类在线 | 是 | 挂起等待 |
| `E_OFFLINE_GRANT_INVALID` | 凭证过期/越权/重放/篡改 | 否 | 只读降级 |
| `E_POLICY_BUDGET` | 超过延迟/状态预算 | 是 | 关投机（`θ=default`） |
| `E_SIGNALS_VERSION` | 协议 MAJOR 不兼容 | 否 | 拒绝 attach |

其余沿用 M4 §四（`E_STALE_ROOT / E_CONFLICT / E_PARTIAL / E_UNDECIDABLE / …`）。

### 6.6 版本化

| 层 | 标识 | 兼容规则 |
|---|---|---|
| 信号协议 | `cui.signals/X.Y.Z` | MINOR 只增可选字段；MAJOR 删改字段 ⇒ 宿主必须拒绝（`E_SIGNALS_VERSION`） |
| 插件 ABI | `cui.policy/X.Y.Z` | 插件与宿主取共同 MINOR；MAJOR 不通则拒 attach |
| 配置 | `policy.schema.json` + `version` | 未知字段按 `additionalProperties:false` 拒绝（防静默漂移） |
| 先验包 | `priors/X.Y.Z` | 纯数据；不兼容即整包替换，不影响机制 |

### 6.7 eureka 只提供先验/配置（不是机制）

- 机制只读 `SIG` 的结构字段；schema 本体**无** `stage/task_domain/agent_role`（`private_names_found=[]`、`domain_label_fields_found=[]`，RED-6/GREEN-14）。
- eureka 的贡献仅三样：① `priors.json`（权重、`r_lo/mid/hi`、`n0/κ/τ`）；② 回归样本（`[样本]`）；③ 配置（启用哪些能力/签名门槛）。
- 证据：M3-c 的 GREEN-1「同特征同分」与 RED-1「若偷看 domain 则分数不同」共同证明判定器不读领域。

### 6.8 若宿主不是 eureka（接入伪代码）

```python
def attach_policy(host, config, priors):
    adapter = HostAdapter(host, protocol=config.policy.signals.protocol)
    cap = adapter.capabilities()                       # DECLARED
    meas = {b: adapter.probe(b) for b in CAP_BITS}     # PROBING（无破坏）
    cap_eff = {b: min_level(cap[b], meas[b]) for b in CAP_BITS}

    plugin = PolicyPlugin(
        risk=RiskModel(priors.risk, cap_eff),          # 结构特征 → r_upper/conf/abstain
        calib=Calibrator(priors.calibration, mode=config.calibration.mode),
        policy=Policy(config.decision, cap_eff),
        authz=AuthorizationPolicy(config.authz),
    )

    for raw in adapter.subscribe(["action.started", "action.settled",
                                  "action.failed", "fs.changed",
                                  "checkpoint.safe_point"]):
        pe = adapter.normalize(raw, cap_eff)           # 缺失 ⇒ 危险上界（M3-a）
        if pe.kind == "safe_point":
            host.safe_point(pe)                        # 唯一提交点，host 拥有
            continue
        advice = safe_call(plugin.suggest, pe) or DEFAULT_ADVICE   # 单一边界
        host.apply_perf_knobs(advice.theta)            # 只调性能
        if advice.verdict >= PROTECT:
            host.request_checkpoint(pe.action_id)      # host 决定，插件无权
    # 插件崩溃/超时 ⇒ advice=DEFAULT_ADVICE，宿主继续基线运行（I-G1）
```

> 一个没有 `pre_image` 也没有 `watcher` 的宿主（如多数云 API agent）会得到 `R=1, O=0` ⇒ `PROTECT/ESCALATE`，**保守但不崩溃**；这是设计预期，不是缺陷。

### 6.9 dev / 产品双路线

| 维度 | dev | 产品 |
|---|---|---|
| 形态 | 机器级 **sidecar**（跨进程共享，避免每会话重复探针） | 每项目/每实例 sidecar；嵌入式场景可 `in-process`（只读） |
| 观测 | 有 FS watcher + DB + CDP；能力位多为 `full/partial` | 能力位常为 `partial/none`；靠协商与降级矩阵兜底 |
| 校准 | 单实例在线学习；可接受更多 abstain | 集群分片（按 session 哈希）；共享先验但**不共享单会话后验** |
| 集群 | 单机 | 共享 CAS + lease/quorum；插件**不得**跨实例共享 `θ` 决策状态 |
| 崩溃 | 重启即恢复（`θ=default`） | 宿主恢复流程优先；插件最后 attach |
| 预算 | 可放宽（调试） | `max_overhead_ms_per_action` 硬约束；超预算即关投机 |

> **绝不放宽项**：隔离（I-G）、`abstain ⇒ ≥PROTECT`、能力协商取 min、eureka 语义不入机制——dev 与产品一致。

---

## 七、量化汇总（三叶合并闸）

| 项 | 实测 | 等级 |
|---|---:|---|
| 可移植 schema 字段（叶名） | 67（19 基字段） | `[实证-合成]` |
| 事件类型 / 能力位 / 降级矩阵 | 5 / 8 / 24 行 | `[实证-合成]` |
| M1-c 端点一致性 | 9/9，abs err ≤1e-3 | `[实证-合成]` |
| 三 runtime 归一化 | 6/6（coding/data/ops 各 2） | `[实证-合成]` |
| 投机隔离对抗 | 500 次，I-G 违反 **0** | `[实证-合成]` |
| 错误路径 | 8 条，假 complete **0** | `[实证-合成]` |
| 跨域样本 / 格 | 21,000 / 35 | `[实证-合成]` |
| 域均 AUROC | 0.6844–0.7275 | `[实证-合成]` |
| clean ECE / Brier | 0.0279–0.0612 / ≤0.1660 | `[实证-合成]` |
| clean regret(cost) | 0.0283–0.1615 | `[实证-合成]` |
| 迁移差（ECE） | ≤0.0352 | `[实证-合成]` |
| abstain 率 | 0.3381–0.5662 | `[实证-合成]` |
| 三叶 RED / GREEN | 9/14、10/14、11/13 | `[实证-合成]` |
| 合并闸（`gen_lead.py`） | RED 9/9 `AssertionError`；GREEN 8/8 | `[实证-合成]` |
| 墙钟 | gen_a 0.03s / gen_b 0.43s / gen_c 13.8s / gen_lead 0.03s | `[实证]`（本机） |

**一键复算（workdir = 本目录）**：

```powershell
python _bench\gen_a.py      # ok=true, red 9, green 14
python _bench\gen_b.py      # ok=true, red 10, green 14, I-G violations 0/500
python _bench\gen_c.py      # ok=true, red 11, green 13, 21000 samples / 35 cells
python _bench\gen_lead.py   # ok=true, red 9, green 8（跨叶合并闸）
```

---

## 八、失败模式 / 边界

| # | 失败模式 | 后果 | 硬规则 |
|---|---|---|---|
| F1 | 把 `action_type` 当领域标签打分 | 领域绑定回归、别名绕过 | schema 无标签字段；同特征同分（GREEN-1） |
| F2 | 能力声明直接当 `Cap` 用 | `O/conf` 高估 ⇒ 漏报 | `cap_eff=min(declared,measured)`；未验证 full 按 partial |
| F3 | 缺失信号默认 0 | 漏保护 | 一律取危险上界（承 M1-c F2） |
| F4 | 投机层拿到 `Store/Watermark` 句柄 | I-G3/I-G4 形同虚设 | `ReadOnlyContext` 类型图不含这些句柄；G1/G2 断言 |
| F5 | 把 `partial` 当成功 | 静默假 complete | 适配层必须读 `complete=false`；G13 |
| F6 | 默认回滚强制签名 | 抗灾停摆 | `AuthorizationPolicy()` 全 False ⇒ `NOT_REQUIRED`；RED-R8 |
| F7 | 用合成台的绝对量级当产品常数 | 外推错误 | 合成数字只作 `[实证-合成]`，阈值靠 M2 在线校准 |
| F8 | 单格 AUROC 设 hard gate | 小样本假红/假绿 | 用域均值设 A1；逐格只报 CI（§5.5） |
| F9 | 插件进 I/O 后阻塞提交段 | 崩溃丢安全点 | 插件纯函数；I/O 走沙箱；`_safe_call` 单边界 |
| F10 | 集群共享单会话 `θ` 决策状态 | 跨实例互相污染 | 按 session 分片；集群只共享先验与 CAS |

**边界（诚实声明）**：

- **合成台 c:ΔL 被压缩**到 1:6…1:12（M1 的样本是 3.2e3…1.9e5），因此 regret 的**绝对量级不可外推**；本层只承诺**序与方向**。
- **无真实 runtime 审计**：能力位真实可得率只由 3 个合成样例演示；`π`（检测率）仍 `[不可判定]`（承 M2 §9-2）。
- **watcher 只能作触发器**：L-WATCH 实测路径级零缺失但事件会聚合/重复，且丢弃是静默的；内容完整性必须回读/哈希。
- **外部副作用不可观测**是设计边界：`X=1 ⇒ r=1` 即其处置，不声称"验证通过"。

---

## 九、未判定（Top 5）

1. **真实 runtime 能力位分布与可得率**：三叶只有 3 个合成 runtime；真实宿主（编码/数据分析/运维/写作/未知）的 `Cap` 实际落点未测。`[不可判定]`
2. **`partial` 的插值系数 β**：现取 0.5（凸组合 `αv+(1−α)`），跨域最优未知；端点（full/none）已与 M1-c 9/9 对齐，中间段未标定。`[设计]`
3. **能力探针本身的可信度与成本**：沙箱可欺骗探针；探针的开销未纳入预算模型。`[不可判定]`
4. **跨域评估的统计功效**：逐格正例 42–109，检测 `AUROC=0.60 vs 0.5` 约 55% 功效；35 格多重比较**未校正**；AUROC 0.68–0.73 只是中等区分力。`[实证-合成]`
5. **合成台 `c:ΔL` 的真实量级**：压缩比与真实抗灾损失差 2–3 个数量级；regret 绝对量级不可外推，需真实标注重跑。`[不可判定]`

---

## 十、人类裁决点（≤3，返回闸门包）

1. **`verify=none ∧ watcher=full` 是否允许 `SKIP`**：当前 `O=0.80`、`f_O=0.20` 恰在 M1-c SAFE 边界（`≤0.2`）上沿，故矩阵给出 `SKIP`。若收紧为 `<0.2`，该行变 `PROTECT`（更保守，但更多误报）。二者必须与 M1 的 `O` 阈值口径同时定，不可只调其一。
2. **跨域验收的迁移差口径**：本层主口径为 **ECE 迁移差**（max 0.0352，宽松）；若改用 **regret 迁移差**，coding 为 0.275（会直接越过 0.15 硬线）。需裁决"跨域可迁移"以哪个指标为准（建议：ECE 作硬线、regret 作诊断与告警）。
3. **合成基准的成本比口径**：接受 `c:ΔL ∈ 1:6…1:12` 的压缩合成台作为**回归基准**（快、可复算），还是要求按真实量级（3.2e3…1.9e5）重跑（需要更大样本与更长运行，可能超单轮 5min）？

---

## 十一、与基线 / 上一轮的冲突或更正

| # | 对象 | 原口径 | 本层口径 | 等级 |
|---|---|---|---|---|
| M3-G1 | 上一轮 S1–S6 | 机制编号易被误读为阶段 | 统一写 **SPEC-1..n** 或机制名；本轮无 S 阶段混用 | 命名纪律 |
| M3-G2 | 能力位 | M1-c 用"有/无"近布尔 | **三态** `full/partial/none` + 插值；端点不变 | `[设计]`+`[实证-合成]` |
| M3-G3 | 隔离证明 | I-S1..I-S6 含 eureka 专属字段 | 泛化为 **I-G1..I-G6**（只看 `C/P/θ`，无领域语义） | `[设计]` |
| M3-G4 | 签名 | 上一轮倾向"所有 rollback 必须签名" | **撤销**：默认不强制；仅策略命中可要求（人类裁决 §十-3） | 人类裁决 |
| M3-G5 | 高风险判定 | 上一轮 14 条 bash 清单邻近"判定函数" | 清单仅作**回归样本**；判定用 M1 结构特征（承 M1-G3） | `[设计]` |
| M3-G6 | 保守策略 | "保守总是更好"的隐含倾向 | **否**：`safe` regret 明显高于 `cost`（coding 0.4294 vs 0.0824） | `[实证-合成]` |
| M3-G7 | `verify=none` 的处置 | M1-c 未单列该边界 | 登记为**边界行**（仍 SKIP），并升为裁决点 §10-1 | `[实证-合成]` |
| M3-G8 | 泛化证明 | 仅"机制看起来通用" | 给出 **5 域 × 7 场景 × 13 指标** 的可证伪矩阵 + 硬失败线 | `[设计]`+`[实证-合成]` |

---

## 十二、证据索引 / task_id 台账 / 复算

### 12.1 叶台账（`task_id` 逐字，由本 lead 从 task 工具结果捕获）

| 叶 | 写面 | 独立闭合判据（可机判） | `task_id`（逐字） | 状态 |
|---|---|---|---|---|
| M3-a 可移植信号 schema + 能力协商 + 降级矩阵 | `M3_a.md`（785 行） | `gen_a.py` RED≥6 全 `AssertionError` + GREEN≥6；24 行矩阵；3 runtime 归一化；`raw/gen/m3_a.json ok=true` | `ses_e62c15bd7ffe23angjkZ5Ug3O9` | 已回（lead 亲跑复核） |
| M3-b policy plugin + fail-safe + 签名可选化 | `M3_b.md`（428 行） | `gen_b.py` RED≥8 + GREEN≥8；500 次对抗 I-G 违反 0；接口隔离机判；`m3_b.json ok=true` | `ses_e62ba2cf1ffeeLfwfi9dedath4` | 已回（lead 亲跑复核） |
| M3-c 跨域评估 + 测试计划 | `M3_c.md`（524 行） | `gen_c.py` RED≥6 + GREEN≥6；5×7=35 格 / 21,000 样本；三值验收；`m3_c.json ok=true` | `ses_e62b5aeecffezXwDH96Jzku695` | 已回（lead 亲跑复核） |
| M3（本线程） | 本文件 | 跨叶合并闸 `gen_lead.py`（RED 9 + GREEN 8） | —（非 subagent） | 收敛稿（不宣称闭合） |

### 12.2 lead 独立复算（非仅采信叶自报）`[实证]`

| 脚本 | 退出码 | `ok` | RED | GREEN | 其他 | 墙钟 |
|---|---|---:|---|---:|---|---:|
| `_bench/gen_a.py` | 0 | true | 9/9 `AssertionError` | 14/14 | 67 字段 / 24 行 / 6 事件 | 0.032s |
| `_bench/gen_b.py` | 0 | true | 10/10 | 14/14 | 500 runs / I-G 全 0 | 0.429s |
| `_bench/gen_c.py` | 0 | true | 11/11 | 13/13 | 21,000 样本 / 35 格 / 验收 12 pass | 13.786s |
| `_bench/gen_lead.py` | 0 | true | 9/9 | 8/8 | 跨叶合并闸 | 0.033s |

> **红先证在本层抓到的真实缺陷（留痕）**：`gen_lead.py` 首版 RED 段用闭包捕获循环变量，导致 9 条反事实实际全部作用在同一份末态副本上——RED 表面上"全炸"，但 R6（I-G3 违反）仍报 `NO_RAISE`，暴露判据恒真。改为默认参数绑定（`lambda x=x:`）后 9/9 全部 `AssertionError`。**这正是红先证的作用：不是形式，而是抓恒真判据。**

### 12.3 文件路由

| 类别 | 路径 |
|---|---|
| 组级契约 | `M0_contract.md` |
| 人类裁决 | `D:\eureka_agent\.trae\documents\20261102_模块0_崔判官系统裁决与北极星方向.md` §十/§十一 |
| 数学基础 | `D:\eureka_agent\.trae\documents\20261102_模块0_崔判官系统数学基础.md` §六 |
| 风险本体（上游） | `M1_risk_ontology.md`、`M1_a/b/c.md` |
| 在线校准（上游） | `M2_calibration.md`、`M2_a/b/c.md` |
| 叶 a | `M3_a.md`；`_bench/gen_a.py`；`raw/gen/m3_a.json` |
| 叶 b | `M3_b.md`；`_bench/gen_b.py`；`raw/gen/m3_b.json` |
| 叶 c | `M3_c.md`；`_bench/gen_c.py`；`raw/gen/m3_c.json` |
| 合并闸 | `_bench/gen_lead.py`；`raw/gen/m3_lead.json` |
| 供给 GL 的草案 | `POLICY_SPEC_draft.md`、`TEST_PLAN_draft.md` |
| 真实信号上界（样本） | `../snapshot_algo_20261102/L-EVENT.md` §1–§3、`L-WATCH.md` §1–§5 |
| 上一轮架构/隔离/红队（样本） | `../cui_panguan_northstar_20261102/M4_architecture.md` §三/§五、`M3_speculation.md` §6、`R1_redteam.md` A7/A10 |

### 12.4 复算

```powershell
# workdir = D:\eureka_agent\test_reports\investigation\cui_spec_generalization_20261102
python -u _bench\gen_a.py
python -u _bench\gen_b.py
python -u _bench\gen_c.py
python -u _bench\gen_lead.py
```

> **不宣称闭合**：本文件是泛化机制设计与受控合成实测，不是产品实现。真实 runtime 能力分布、`partial` 中间插值、探针可信度、统计功效、`c:ΔL` 真实量级仍是未判定；GN-004 由拉起方 / GL-SPEC-GEN 处理，本层不伪装通过。
