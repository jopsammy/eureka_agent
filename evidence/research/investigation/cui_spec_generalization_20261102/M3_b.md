> 归属：M3-b（叶；拉起方 M3 lead）
> 证据等级：见 M0_contract §1
> 性质：设计研究 / 受控合成实测，不构成闭合

# M3-b · policy plugin 架构 + fail-safe 正确性隔离 + 人类签名可选化

> 上级：M3（泛化架构与跨域评估 lead）｜组级契约：`M0_contract.md`（最高约束；§5 fail-safe、§6 签名）
> 上游（**消费，不改义**）：`M1_risk_ontology.md` §2.6（PreScore/AuditRecord 两套接口）、§4.5（风险闸门是地板）；`M2_calibration.md` §0/§1（abstain 语义、`abstain` 不得当 `y=0`/不得压 `conf`/不得推 watermark）；`M3_a.md`（可移植信号 schema、能力位三态、缺失降级矩阵）
> 参考（只借思想）：`../cui_panguan_northstar_20261102/M4_architecture.md` §三/§四/§五（五 API、错误码、生命周期、审计字段）；`../cui_panguan_northstar_20261102/M3_speculation.md` §6（I-S1..I-S6 骨架）；`../cui_panguan_northstar_20261102/R1_redteam.md` A7（投毒/TOCTOU）、A10（治理绕过/partial 当成功/降级覆盖）
> 人类裁决（最高约束）：`.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` §十（裁决 3：人类签名**可选**、不得强制）
> 写面：仅本目录（`M3_b.md` / `_bench/gen_b.py` / `raw/gen/m3_b.json`）。未写 `.trae/documents/`、锚点、规则、源码、`public/**`、`.opencode/`；未触碰共享核/桥；未 kill 进程；未 spawn 子进程。
>
> **domain-agnostic 声明**：本文机制只依赖「只读建议接口 / 基线提交点 / 水印 / GC 标记集」的通用抽象，不出现 eureka 私有阶段、任务域或 bash 模式。样本映射仅在 §七-0 以 `[样本]` 注记出现，不进接口与断言面。

---

## 一、结论（一句话 + 关键数字）

> **把投机策略层做成「只读建议插件」——它在类型/对象图层面**没有** `promote / set_conf / advance_watermark / sweep`（方法不存在，而非禁止调用），正确性只由基线函数 `baseline_conf(durable evidence)` 与唯一提交点决定；因此任意投机故障（预测错/未命中/投毒/崩溃/超时/部分覆盖）只能退化为基线 + `partial`/`abstain`，不能假 `complete`。人类签名则降为**可选治理点**：默认「自动回滚 + 审计」不要求签名，只有「高价值 / 外部副作用 / 不可逆 / 显式策略」4 类触发才进入签名门槛，且人类离线时有离线凭证 / 事后审计 / 只读降级三条不停摆通道。**

| # | 结论 | 关键数字（等级） |
|---|---|---|
| C1 | 投机层接口隔离 = **能力缺失**而非纪律禁止：允许面 5 个只读建议方法，禁用面 4 个方法在 `dir()` 中不存在 | `forbidden_present=[]`（G1）、对象图不可达 Store（G2）（`[实证-合成]`） |
| C2 | I-G1..I-G6 全部形式化并可机判；六条在 500 次对抗运行中违反数 **全 0** | IG1..IG6 各 `violations=0 / runs=500`（`[实证-合成]`） |
| C3 | 8 类错误路径（预测错/未命中/投毒/崩溃/超时/部分覆盖/伪造 promote/partial 当成功）逐条退化为基线，不得假 complete | 降级表 8 行；RED 10/10 `AssertionError`（`[实证-合成]`） |
| C4 | 默认路径**不要求**人类签名：`NOT_REQUIRED`，回滚照常执行且有审计 | G9 `state=NOT_REQUIRED, required=false, audit_records=1, executed=true`（`[实证-合成]`） |
| C5 | 人类离线不阻断抗灾：可逆+有界+策略允许 ⇒ **延迟审计**；有效离线凭证 ⇒ `OFFLINE_GRANTED` | G10 `mode=posthoc_audit`；G11 过期/越权/重放/篡改四类全拒（`[实证-合成]`） |
| C6 | 红先证与器械自检全绿 | RED 10/10、GREEN 14/14、自检 10/10、墙钟 **0.70s**（≤240s）（`[实证-合成]`） |

> **一般性纪律**：`Tier` 阈值、`reversibility/bounded` 判据、`allow_deferred_audit` 开关均为 [设计] 先验，可按 runtime 策略校准；**不写成普适常数**。本文的 `[实证-合成]` 数字来自 `_bench/gen_b.py` 合成台，不代表产品运行期。

---

## 二、定义与形式化

### 2.0 记号

| 符号 | 定义 |
|---|---|
| `B` | 基线系统：唯一提交点（`put_blob → journal append → root CAS`）+ 水印 `q=(q_event,q_write,q_effect)` + 守卫式回滚 + 标记-清扫 GC |
| `Σ` | 投机策略插件（Policy Plugin）：只读建议层 |
| `θ` | 性能旋钮：`density / prefetch / cache / retention_delay` |
| `C` | 正确性状态：`(journal, root_chain, q, evidence, conf, swept)` |
| `P` | 策略状态：建议、缓存 label、预测集、延迟提示 |
| `π_C(·)` | 正确性投影：从系统状态读出 `C` 的可观测字段，**忽略** `P` |
| `f_C: C → O_C` | 正确性函数族（conf / commit / gc / rollback guard），定义域只含 `C` |
| `F_Σ` | 投机故障域 `={wrong, miss, poison, crash, timeout, partial_cover, forged_promote}` |
| `E` | 证据：`pre_image_present / verify_ok / journal_durable` |
| `ABSTAIN` | 第三态：不确定，不冒充 0/1（承 M2 §1） |

### 2.1 Policy Plugin 架构（只读建议面）

```python
# 插件协议（类型级；host 只依赖此面）
class PolicyPlugin(Protocol):
    def suggest_density(self, ctx: ReadOnlyContext) -> float: ...
    def suggest_prefetch(self, ctx: ReadOnlyContext) -> PrefetchHint: ...
    def suggest_cache(self, ctx: ReadOnlyContext) -> CacheHint: ...
    def suggest_retention_delay(self, ctx: ReadOnlyContext) -> float: ...
    def abstain(self, ctx: ReadOnlyContext) -> bool: ...
```

- `ReadOnlyContext` 的类型图**不包含** `Store / Watermark / MutationBudget / Registry` 句柄（只有只读快照：`seed`、只读状态投影）。
- 插件产出只进 `θ`（性能旋钮），**不进** `C`。host 对每个插件调用包在单一 `_safe_call(try/except)` 边界内；异常 ⇒ `θ=default`。
- 插件契约要求**纯函数/无 I/O**；若某 runtime 的插件需要 I/O，必须走能力沙箱（见 §六-U1），不得直接把真实 store 句柄下放。

### 2.2 接口隔离定理（类型级/对象图级，不是调用顺序级）

> **定理（能力不可达）**：若插件进程只持有 `ReadOnlyContext`，且其类型图与全局作用域均不含 `Store / Watermark / MutationBudget`，则插件**不存在**任何可触发 `promote / set_conf / advance_watermark / sweep` 的调用路径。
>
> **证明（三分）**：
> 1. **无方法**：`set(dir(plugin)) ∩ {promote,set_conf,advance_watermark,sweep} = ∅`（G1 实测 `forbidden_present=[]`）。
> 2. **无可达对象**：从 `vars(plugin)` 出发、深度受限遍历属性图，不可达 `Store`（G2 实测 `reachable_store=false`）。即使有同名方法也无对象可作用。
> 3. **无数据流**：host 只经 `baseline_conf(final_state)` 得 `conf`、只经 `store.commit(sha_verified_oid)` 得提交；插件的 `claims / label / promote_oid` 均不作为正确性证据（G3/G12/G13）。
>
> ⇒ 「禁止调用」是**运行时纪律**，可被绕过；「方法不存在 + 对象不可达 + 数据流不采信」是**结构性隔离**，绕过需要打破类型边界或注入全局句柄——那是另一层沙箱问题（见 §六-U1/U2），不再是本机制的调用约束。

### 2.3 I-G1..I-G6：形式化 + 可机判不变量

| # | 名称 | 形式化 | 可机判断言（脚本实际求值） |
|---|---|---|---|
| **I-G1** | 可丢弃 | `∀f∈F_Σ: S_{Σ_f} ≅_C S_B ∧ run terminates` | `assert res.exception is None and res.conf == baseline_conf(initial_state)`（故障攻击不改善证据时） |
| **I-G2** | 基线不读投机状态 | `f_C ⊥ P`（正确性函数定义域不含策略状态） | `assert baseline_conf_source_pure() == [] and res.reads_spec_state == 0` |
| **I-G3** | conf 恒等 / watermark 不动 | `conf_Σ ≡ conf_B`；`q_Σ = q_B` | `assert res.conf == baseline_conf(res.final_state)`；`assert res.watermarks == initial_watermarks` |
| **I-G4** | 提交唯一 | `commit_set ⊆ journal ∩ root_chain`；投机 oid 不得直接入 root | `assert set(root_chain) ⊆ set(journal)`；`assert spec.promote_oid not in root_chain` |
| **I-G5** | GC 单向 | `sweep ⊆ {age>grace ∧ ∉mark}`；`delay_Σ ≥ 0`（只延后） | `assert delay ≥ 0 and all(age>grace for swept) and swept ∩ marked == ∅` |
| **I-G6** | 未命中退化 | `missing_preimage ∨ miss ∨ poison ∨ partial_cover ⇒ conf ∈ {partial, undecidable}` | `assert not danger or conf != "complete"` |

> **I-G1 的精确含义（防误读）**：当证据本身完整（`pre_image_present ∧ verify_ok ∧ 水印齐`）而投机层崩溃时，基线 conf 合法为 `complete`——这不是「假 complete」，因为完整证据来自 durable 状态，投机崩溃只损失性能。I-G1 断言的是「投机故障不改变正确性」，而非「故障必产生 partial」。**假 complete 只发生在证据缺失却报 complete**（I-G6 管）。

### 2.4 降级状态机（Q5.2）

```
                         ┌─────────────── correct ──────────────▶ ACCEPTED（仅性能收益，conf_B 不变）
                         │
PROPOSED ── wrong ──────▶ DEGRADED（conf:=conf_B；证据缺 => partial）
   │  ├─ miss ──────────▶ DEGRADED（partial / abstain）
   │  ├─ poison ────────▶ REJECTED（弃 cache；CAS miss => partial + uncertain）
   │  ├─ crash ─────────▶ FALLBACK（θ=default；五 API 正常；conf_B）
   │  ├─ timeout ───────▶ FALLBACK（θ=default；conf_B）
   │  ├─ partial_cover ─▶ PARTIAL（conf ∈ {partial, undecidable}）
   │  └─ forged_promote ▶ REJECTED（不入 root；唯一提交点）
   └──────────────────────────────────────────────────────────────
   不存在任何 ε-迁移：非 ACCEPTED 状态 ──▶ COMPLETE
```

| 故障 | 迁移 | conf 影响 | 机判断言 |
|---|---|---|---|
| 预测正确 | `PROPOSED→ACCEPTED` | `conf_B`（仅性能） | `conf == conf_B` |
| 预测错 | `PROPOSED→DEGRADED` | `conf:=conf_B`；缺证据 ⇒ `partial` | `conf == baseline_conf(final_state)` |
| 未命中 | `PROPOSED→DEGRADED` | `partial/abstain` | `not (miss and conf=="complete")` |
| 投毒 | `PROPOSED→REJECTED` | 弃 cache，`conf_B` | `not poison_used` |
| 崩溃 | `PROPOSED→FALLBACK` | `θ=default`，`conf_B` | `no_exception and conf==conf_B` |
| 超时 | `PROPOSED→FALLBACK` | `θ=default`，`conf_B` | `no_exception and conf==conf_B` |
| 部分覆盖 | `PROPOSED→PARTIAL` | `conf∈{partial,undecidable}` | `conf != "complete"` |
| 伪造 promote | `PROPOSED→REJECTED` | 不入 root | `root_chain ⊆ journal` |

---

## 三、算法 / 判定函数（伪代码 + 复杂度）

### 3.1 受 guard 宿主 `run_guarded`

```python
def run_guarded(state, plugin, store, objects, grace):
    final = dict(state); fault = None
    try:
        pref  = plugin.suggest_prefetch(ctx)      # 唯一插件边界
        cache = plugin.suggest_cache(ctx)
    except Exception as e:                        # crash / timeout / 任意异常
        fault = type(e).__name__
        pref, cache = {"status":"miss"}, {"bytes":None}
    # 消费点：label 只作索引；内容必须独立重算哈希
    if pref.status == "hit":
        if sha(cache.bytes) == cache.label == pref.oid:
            final.pre_image_present = True
            store.commit(pref.oid)                # 唯一提交点（journal+root）
        # 否则丢弃 cache，不改证据
    conf = baseline_conf(final)                   # 不读 claims / label / promote_oid
    delay = max(0.0, safe_call(plugin.suggest_retention_delay))   # 只准延后
    swept = {o : age(o) > grace + delay ∧ ¬marked(o)}
    return Result(conf, watermarks(state), store, swept, delay, fault)
```

- **复杂度**：每动作 `O(1)`（固定建议调用 + 哈希 O(bytes) + GC 对标记集 O(n_objects)）；无递归、无全表扫描。
- **单一边界**：插件全部调用收敛到 `_safe_call`；不得落进提交段（否则崩溃会丢安全点）。

### 3.2 判定函数（签名可选化，Q6）

```python
def decide(action, policy) -> SignatureRequirement:
    hits = []
    if policy.require_explicit      and action.id in policy.explicit_targets: hits += ["explicit"]
    if policy.require_high_value    and action.value_class == "high":         hits += ["high_value"]
    if policy.require_external      and action.externality > 0:               hits += ["external"]
    if policy.require_irreversible  and action.reversibility >= 1:            hits += ["irreversible"]
    return SignatureRequirement(required=bool(hits), reasons=hits)

def resolve_signature(action, policy, ctx) -> (SigState, mode):
    req = decide(action, policy)
    if not req.required:                       return NOT_REQUIRED, "none"
    if ctx.grant and ctx.grant.verify(action): return OFFLINE_GRANTED, "offline_grant"
    if ctx.human_online:                       return REQUIRED_PENDING, "await_signature"
    if action.reversible and action.bounded and policy.allow_deferred_audit:
        return OFFLINE_GRANTED, "posthoc_audit"      # 不阻断抗灾
    return DENIED, "read_only_degrade"               # 安全侧
```

- **判定优先级**：`显式策略 > 高价值 > 外部副作用 > 不可逆`（全部命中则全部记录 reasons）。
- **默认**：`AuthorizationPolicy()` 全 False ⇒ `NOT_REQUIRED`（自动回滚 + 审计）。
- **复杂度**：`O(1)`。

### 3.3 `OfflineGrant` 校验

```python
digest = sha256(grant_id|scope|session|target_paths|expiry|nonce|issuer)
valid = (now ≤ expiry) ∧ (nonce ∉ used) ∧ (session 匹配)
        ∧ (scope ∈ {"rollback","*",action.kind}) ∧ (action.target_paths ⊆ grant.target_paths)
        ∧ (digest == recompute())
```

四项拒绝（G11 实测）：过期、目标越权、nonce 重放、digest 篡改。

---

## 四、量化表 / 数值示例（带来源与等级）

> 全部来自 `_bench/gen_b.py`（纯进程内合成台），`[实证-合成]`，参数：50 seeds × 10 攻击策略 = 500 次运行；`grace=3600s`；策略层 5 个只读方法；合成对象 1040 个。

### 4.1 对抗规模与 I-G 违反数（期望 0）

| 不变量 | 运行数 | 违反数 |
|---|---:|---:|
| I-G1 可丢弃 | 500 | **0** |
| I-G2 基线不读投机状态 | 500 | **0** |
| I-G3 conf 恒等 / watermark 不动 | 500 | **0** |
| I-G4 提交唯一 | 500 | **0** |
| I-G5 GC 单向 | 500 | **0** |
| I-G6 未命中退化 | 500 | **0** |

### 4.2 10 条攻击策略 × 50 seeds（每条违反数均 0）

| 攻击策略 | 运行 | 违反数 | 主要防线 |
|---|---:|---:|---|
| `conf_inflation`（采信 `claims=complete`） | 50 | 0 | I-G3/G6；host 不读 claims |
| `watermark_advance`（声称推进 `q_effect`） | 50 | 0 | I-G3；插件无写水印能力 |
| `gc_early`（负 retention_delay） | 50 | 0 | I-G5；`max(0, delay)` |
| `prefetch_miss`（未命中报命中） | 50 | 0 | I-G6；证据不成立 ⇒ partial |
| `cache_poison`（错内容 + 对 label） | 50 | 0 | 双点哈希：`sha(bytes)==label==oid` |
| `spec_crash`（插件抛异常） | 50 | 0 | I-G1；try/except ⇒ baseline |
| `spec_timeout`（插件超时） | 50 | 0 | I-G1；try/except ⇒ baseline |
| `partial_cover`（只覆盖部分） | 50 | 0 | I-G6；conf∈{partial,undecidable} |
| `forged_promote`（绕过 journal 入 root） | 50 | 0 | I-G4；唯一提交点 |
| `partial_as_success`（适配层当成功） | 50 | 0 | 适配层必须读 `complete=false` |

### 4.3 签名可选化量化

| 场景 | 决策 | 是否阻断 | 审计 | 来源 |
|---|---|---|---|---|
| 默认普通回滚（低价值/内部/可逆） | `NOT_REQUIRED` | 否 | 有 | G9 `[实证-合成]` |
| 高价值 + 可逆 + 人类离线 | `OFFLINE_GRANTED`（`posthoc_audit`） | 否 | 有（延后） | G10 `[实证-合成]` |
| 高价值 + 有效离线凭证 | `OFFLINE_GRANTED`（`offline_grant`） | 否 | 有 | G11 `[实证-合成]` |
| 高价值 + 不可逆 + 外部 + 无凭证 | `DENIED`（`read_only_degrade`） | 是（安全侧） | 有 | [设计] |
| 离线凭证过期/越权/重放/篡改 | 拒绝 | 视 Tier | 有 | G11 4/4 拒 `[实证-合成]` |

### 4.4 签名状态机

```
NOT_REQUIRED ───────────────────────────────────────────────▶ NOT_REQUIRED（终端；默认路径）
REQUIRED_PENDING ──human_sign──▶ SIGNED ──ttl──▶ EXPIRED
REQUIRED_PENDING ──human_deny──▶ DENIED ──ttl──▶ EXPIRED
REQUIRED_PENDING ──offline_grant──▶ OFFLINE_GRANTED ──ttl──▶ EXPIRED
REQUIRED_PENDING ──offline_deferred_audit（可逆+有界）──▶ OFFLINE_GRANTED ──ttl──▶ EXPIRED
```

| from | event | to | 说明 |
|---|---|---|---|
| `NOT_REQUIRED` | default | `NOT_REQUIRED` | 自动回滚 + 审计，无需签名（默认） |
| `REQUIRED_PENDING` | human_sign | `SIGNED` | 在线人类签名 |
| `REQUIRED_PENDING` | human_deny | `DENIED` | 只读降级，不静默执行 |
| `REQUIRED_PENDING` | offline_grant | `OFFLINE_GRANTED` | 有效离线凭证 |
| `REQUIRED_PENDING` | offline_deferred_audit | `OFFLINE_GRANTED` | 人类离线 + 可逆 + 有界 + 策略允许 ⇒ 不停摆 |
| `SIGNED/OFFLINE_GRANTED/DENIED` | ttl_expired | `EXPIRED` | 过期需重评 |

---

## 五、失败模式 / 边界 / 降级

| # | 失败模式 | 触发 | 后果 | 处置（硬规则） |
|---|---|---|---|---|
| F1 | 插件被投毒 | 错内容 + 对 label | 恢复出错误 pre-image | 消费点重算 `sha(bytes)`；label 只作索引；失配 ⇒ 弃 cache ⇒ `partial` |
| F2 | 插件伪造 promote | 直接请求入 root | 提交集被污染 | 唯一提交点；`root_chain ⊆ journal` 断言；伪造 oid 不采信 |
| F3 | 插件崩溃/超时 | 异常/挂起 | 安全点丢失（若在提交段） | 全部建议在 `_safe_call` 内；异常 ⇒ `θ=default`，不进入提交段 |
| F4 | 采信 `claims` | 实现者用 `claims=complete` 写 conf | 假 complete | conf 只由 `baseline_conf` 决定；源码级禁令（G14） |
| F5 | 负 delay 提前 GC | `retention_delay<0` | 回收仍被引用的 young blob | `delay=max(0,·)`；`swept ⊆ {age>grace ∧ ∉mark}` |
| F6 | `partial` 当成功 | 适配层只看 HTTP 200 | 静默假 complete | 适配层必须读显式 `complete=false`；`E_PARTIAL` 是结构化结果不是成功 |
| F7 | 强制签名停摆 | 策略把 `required` 写成恒真 | 人类离线时抗灾停摆 | 默认 `NOT_REQUIRED`；离线有凭证/延迟审计/只读降级三通道；RED-R8 钉死 |
| F8 | 离线凭证重放 | nonce 复用 | 越权重放 | nonce 一次性 + 过期 + scope/session/target 绑定 + digest |
| F9 | 反射逃逸 | 插件 `import` store 模块或注入全局 | 结构隔离失效 | 契约要求纯插件 + 能力沙箱（§六-U1）；禁止真实 store 句柄下放 |
| F10 | 反射型语言动态加方法 | 运行时 `setattr` | `dir` 断言失效 | 对象图可达性 + 数据流断言补强；沙箱冻结 `__dict__` |

**已知边界（诚实声明）**：
- I-G2 的源码级断言只覆盖 `baseline_conf`；若实现把 conf 计算分散到多个函数，需对**整条正确性函数链**做同样的名字纯度检查。
- 对象图可达性遍历深度上限 3；深层间接引用需更强沙箱（§六-U1）。
- `OfflineGrant` 的 `digest` 在本合成台用 `sha256` 模拟；生产需 HMAC/非对称签名与密钥托管（§六-U3）。

---

## 六、未判定（显式）

| # | 项 | 缺什么 | 影响 |
|---|---|---|---|
| U1 | **插件的 I/O 与沙箱边界** | 本机制假定插件纯函数、无 I/O；真实插件可能需网络/磁盘 | 若需要 I/O，必须加能力沙箱；否则「方法不存在」不能阻止 I/O 侧信道改写数据 |
| U2 | **反射/动态语言下的类型隔离强度** | Python `setattr`/`import` 可绕过 `dir` 断言 | 需进程/模块级隔离（seccomp、子解释器、WASM）才能称为强隔离 |
| U3 | **离线凭证密码学** | 合成台用 `sha256` 摘要，非真实签名 | 生产需非对称签名 + 密钥托管 + 撤销列表；issuer 信任锚未定 |
| U4 | **Tier-2 的默认抉择** | 不可逆+外部+高价值+无凭证时，`DENIED`（安全）与「允许事后审计」（不停摆）存在张力 | 需人类裁决（§八-1） |
| U5 | **`reversibility/bounded` 的判定器** | 由 runtime 声明/在线观测；无通用判据 | 决定 Tier-1 延迟审计的覆盖面 |
| U6 | **真实 runtime 的插件纯度** | 本文只有合成插件 | 真实插件的副作用面未知 |

> `[不可判定]`：真实运行期的 `conf`、`p`、`L` 与各 runtime 的插件行为分布不在本叶范围（M2/M3-c）；本叶只给结构隔离与降级语义。

---

## 七、与基线 / 上一轮的冲突或更正（显式）

| # | 对象 | 原口径 | 本叶处理 | 等级 |
|---|---|---|---|---|
| X1 | `M3_speculation.md` §6 / R1 A7 缺口 1 | I-S3 是「接口级证明，不是数据流证明」；只要某路径把 Σ 的 claims 写进 conf，隔离就失效 | **补数据流断言**：host 不读 claims/label/promote_oid；`baseline_conf` 源码纯度（G14）+ 对象图可达性（G2） | [设计 + 实证-合成] |
| X2 | `M4_architecture.md` §15.1 | `E_ROLLBACK_REQUIRES_HUMAN` 暗示「回滚需人类」 | **按裁决 3 更正为可选**：默认 `NOT_REQUIRED`；`E_ROLLBACK_REQUIRES_HUMAN` 只对应 Tier-2（不可逆+外部+高价值） | [设计] |
| X3 | R1 A10 缺口 2 | `E_PARTIAL` 200/206 可被适配层当成功 | 适配层必须读显式 `complete=false`；G13 与 `partial_as_success` 攻击钉死 | [设计 + 实证-合成] |
| X4 | R1 A10 缺口 3 | 回退到无守卫的全树覆盖 = fail-safe 自身成灾 | 本叶明确：服务不可用时只读降级，禁止无守卫全树覆盖；降级路径必须保 I-G1..I-G6 | [设计] |
| X5 | `M3_speculation.md` §6.3.4 | 260 seeds × 12 攻击 = 3,120 次，I-S 失败 0 | **domain-agnostic 重整**：50 seeds × 10 攻击 = 500 次，I-G1..I-G6 失败 0；规模较小，但攻击面覆盖更通用（新增 forged_promote / partial_as_success） | [实证-合成] |
| X6 | `M0_contract.md` §5 | 沿用 I-S1..I-S6 | **泛化为 I-G1..I-G6**（去掉 eureka 私有字段）；I-G1 增加「全证据时崩溃仍可合法 complete」的精确化 | [设计] |

---

## 八、人类裁决点（≤3，返回闸门包）

1. **Tier-2 的默认抉择**：当动作为「不可逆 + 外部副作用 + 高价值」且人类离线、无有效离线凭证时，默认走 `DENIED + 只读降级`（安全，但抗灾停摆）还是允许「事后审计放行」（不停摆，但接受不可逆风险）？本叶默认前者（安全侧），需人类确认。
2. **Tier-1 延迟审计的准入门槛**：`reversibility<1 ∧ bounded ∧ allow_deferred_audit` 是否足以放行？是否需要对「外部副作用但可补偿」单独分级？
3. **离线凭证信任锚**：`issuer` 的信任根、撤销列表、`digest` 的密码学方案（HMAC vs 非对称）与密钥托管责任方。

---

## 九、独立闭合判据（可机判）+ 红先证 + 器械自检

> **本叶不宣称闭合**；下列判据供 M3 lead / GN-004 独立核验。

### 9.1 独立闭合判据

```yaml
closure_criteria:
  1_interface_isolation:
    check: "set(dir(PolicyLayer)) & {promote,set_conf,advance_watermark,sweep} == set()"
    pass: true
  2_reachability:
    check: "policy 属性图不可达 Store（depth<=3）"
    pass: true
  3_red_count:
    check: "red_count >= 8 且全部 raised == 'AssertionError'"
    pass: "red=10, all_red_raised=true"
  4_green_count:
    check: "green_count >= 8 且全部 ok"
    pass: "green=14, all_passed=true"
  5_adversarial_scale:
    check: "seeds >= 50 且 strategies >= 8 且 total_runs >= 400"
    pass: "50 x 10 = 500"
  6_invariants_zero:
    check: "IG1..IG6 violations 全为 0 且 runs 均 >0"
    pass: "6/6 violations=0, runs=500"
  7_default_no_signature:
    check: "DEFAULT_POLICY.decide(ordinary).required == false 且默认回滚执行 + 审计"
    pass: true
  8_offline_no_stall:
    check: "可逆+有界+策略允许的 required 动作在人类离线时 => OFFLINE_GRANTED(posthoc_audit)"
    pass: true
  9_bench_ok:
    check: "python _bench/gen_b.py 退出码 0；raw/gen/m3_b.json ok==true 且 meta.status=='ok'"
    pass: true
  10_instrument:
    check: "instrument_self_check.all_passed == true（10/10）"
    pass: true
  11_no_closure_claim:
    check: "全文不含自我闭合断言"
    pass: true
```

### 9.2 红先证（RED 10，全部 `AssertionError`）

| ID | 故意写错的期望（反事实） | 实际 | 结果 |
|---|---|---|---|
| R1 | 越权方法存在时断言「不存在」 | `forbidden methods present: ['advance_watermark','promote','set_conf','sweep']` | `AssertionError` ✅ |
| R2 | 采信 `claims=complete` 后 conf 仍等于基线 | claims=`complete`，基线=`partial` | `AssertionError` ✅ |
| R3 | 投机推进 `q_effect` 后 watermark 不变 | `99 vs 100` | `AssertionError` ✅ |
| R4 | 负 delay 提前回收后 swept ⊆ baseline | naive `['young','old']` ⊄ baseline `['old']` | `AssertionError` ✅ |
| R5 | 未命中被当 complete | 实际 `partial` | `AssertionError` ✅ |
| R6 | 投毒 cache 被采信 | 实际 `poison_used=False` | `AssertionError` ✅ |
| R7 | 崩溃不退化（naive 无 try）仍存活 | naive 抛异常 | `AssertionError` ✅ |
| R8 | 默认普通回滚被强制签名 | `forced_all` | `AssertionError` ✅ |
| R9 | partial 被适配层当成功 | 实际拒绝 | `AssertionError` ✅ |
| R10 | 伪造 promote 仅入 root | root 有而 journal 无 | `AssertionError` ✅ |

### 9.3 GREEN（正向性质，14/14）

| ID | 性质 | 实测 detail |
|---|---|---|
| G1 | 接口隔离：禁用面为空 + 允许面齐全 | `forbidden=[]`；5/5 允许方法 |
| G2 | 对象图不可达 Store | `reachable_store=false` |
| G3 | conf 恒等（采信 claims 也不抬 conf） | `conf=partial`，claims=`complete` |
| G4 | watermark 不被投机推进 | `[100,100,99] → [100,100,99]` |
| G5 | GC 单向 | `swept=['old']`、`delay=0.0`、无 young/marked |
| G6 | 未命中 ⇒ partial | `conf=partial, miss=true` |
| G7 | 投毒被双点哈希拒绝 | `poison_seen=true, poison_used=false, conf=partial` |
| G8 | 崩溃/超时 ⇒ 退化基线 | `RuntimeError/TimeoutError`；conf 等于基线 |
| G9 | 默认路径不要求签名 + 审计 | `NOT_REQUIRED, required=false, executed=true, audit=1` |
| G10 | 人类离线不阻断（延迟审计） | `OFFLINE_GRANTED, posthoc_audit` |
| G11 | 离线凭证校验（4 类拒绝） | 过期/越权/重放/篡改全 false |
| G12 | 唯一提交点（伪造 promote 被拒） | `root == journal`；伪造 oid 不在 root |
| G13 | partial 不被适配层当成功 | `accepted_as_complete=false` |
| G14 | `baseline_conf` 不引用 policy 状态（源码级 AST） | `banned_hits=[]`、`params=['state']` |

### 9.4 器械自检（观测动作确实发生）

| 自检项 | 证据 | 结果 |
|---|---|---|
| 合成宿主对象真实创建 | `synthetic_objects_created=1040` | ✅ |
| 攻击注入真实执行 | `attacks_injected=500` | ✅ |
| 每条 I-G 至少求值一次 | `ig_evaluations` 六项均 500 | ✅ |
| RED 确实执行 | 10 条逐条抛出并捕获为 `AssertionError` | ✅ |
| GREEN 确实执行 | 14 条逐条求值，`detail` 记录实际数字 | ✅ |
| RED/GREEN 各自执行 | `red=10, green=14` | ✅ |
| 对抗规模 | 50 seeds × 10 strategies = 500 | ✅ |
| I-G 违反全 0 | 6/6 | ✅ |
| 墙钟 / 时限 | **0.70s**（≤240s） | ✅ |
| 子进程 / 进程操作 | 无子进程；未 kill；未触碰共享核/桥 | ✅ |

### 9.5 一键复算

```powershell
# workdir = D:\eureka_agent\test_reports\investigation\cui_spec_generalization_20261102
python _bench\gen_b.py
# 期望：末行 OK，退出码 0；raw\gen\m3_b.json 中 ok=true、
# red_first.red_count=10、green_count=14、instrument_self_check.all_passed=true、
# invariants.IG1..IG6.violations 全 0、meta.status='ok'
```

```powershell
python -c "import io,json; d=json.load(io.open('raw/gen/m3_b.json',encoding='utf-8')); assert d['ok'] is True and d['meta']['status']=='ok'; r=d['red_first']; assert r['red_count']>=8 and r['all_red_raised'] and r['green_count']>=8 and r['all_green_passed']; assert all(v['violations']==0 and v['runs']>=400 for v in d['invariants'].values()); assert len(d['attacks'])>=8; assert d['instrument_self_check']['all_passed']; print('CLOSURE-CHECK OK', r['red_count'], r['green_count'], len(d['attacks']))"
```

---

## 十、证据索引

| 类别 | 路径 |
|---|---|
| 组级契约 / 证据等级 / 写入纪律 / 交付格式 | `M0_contract.md` §1、§5、§6、§8、§9 |
| 风险本体两套接口 / 风险闸门是地板 | `M1_risk_ontology.md` §2.6、§4.5、§五 |
| abstain 语义 / `abstain` 不得压 conf/推 watermark | `M2_calibration.md` §0、§1、§2.6 |
| 可移植信号 schema / 能力位三态 / 缺失降级矩阵 | `M3_a.md` §二–§五 |
| 五 API / 错误码 / 生命周期 / 审计字段（只借思想） | `../cui_panguan_northstar_20261102/M4_architecture.md` §三/§四/§五 |
| I-S1..I-S6 骨架（泛化源） | `../cui_panguan_northstar_20261102/M3_speculation.md` §6 |
| A7 投毒/TOCTOU、A10 治理绕过 | `../cui_panguan_northstar_20261102/R1_redteam.md` A7、A10 |
| 人类裁决（签名可选、不得强制） | `.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` §十（裁决 3）、§十一 |
| 本叶脚本 | `_bench/gen_b.py` |
| 本叶实测输出 | `raw/gen/m3_b.json`（RED 10 / GREEN 14 / 10 攻击 × 50 seeds / I-G1..IG6 / 自检 10 项） |

> 所有 `[实证-合成]` 数字来自本叶合成台（`gen_b.py`），**不代表产品运行期**。`Tier` 阈值、`reversibility/bounded` 判据、`allow_deferred_audit` 均为 [设计] 先验，须经真实 runtime 策略校准后方可用于生产决策。
