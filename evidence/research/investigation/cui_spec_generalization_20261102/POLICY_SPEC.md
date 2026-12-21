# POLICY_SPEC · 崔判官系统可插拔投机策略层（可执行规格）

> 归属：GL-SPEC-GEN（汇总 M1/M2/M3 + R1 修正）
> 性质：**规范级设计，不构成闭合**；实现前须经人类裁决与独立审查。
> 证据等级：见 `M0_contract.md` §1。本文件中的阈值/权重默认是**可校准先验**，不是普适常数。
> 上游：`M1_risk_ontology.md`、`M2_calibration.md`、`M3_generalization.md`、`R1_redteam.md`、`M4_550k_bench.md`。
> 本规格已吸收 R1 的 P0 修正（R1-01..05、08、09、12、16..19）。

---

## 0. 一句话

> **策略层只做三件事：把可移植信号变成风险三值、把无标签观测变成 `p` 区间、把两者合成一个只升不降的保护档；它不拥有提交点、不推进 watermark、不改置信度、不强制人类签名。**

```
正确性 = f_C(C)                 # 只读 durable 证据 + 宿主唯一提交点
性能   = g(C, θ)                # θ 由策略层建议，可随时回默认
Σ 可见 = ReadOnlyContext        # 不含 Store / Watermark / MutationBudget
```

---

## 1. 范围与非目标

**范围**：`RiskModel` / `Calibrator` / `Policy` / `AuthorizationPolicy` 四个纯逻辑接口；宿主适配器；能力协商；错误码与降级。

**非目标**：
- 不定义宿主存储、事务、回滚实现（宿主唯一提交点负责）。
- 不要求宿主提供领域标签 / 任务语义 / 阶段名。
- 不依赖任何私有事件名（eureka v1/v2 仅作映射示例，见 §14）。
- 不强制人类签名。
- 不保证跨域绝对阈值；阈值必须在线校准或由先验包显式提供。

---

## 2. 信号协议 `cui.signals/1.0.0`

### 2.1 五类事件

| 事件 | 语义 | 必填核心 |
|---|---|---|
| `action.started` | 动作已发起、副作用未发生 | `action_id / action_type / input / parse_completeness` |
| `action.settled` | 成功结算 | `result.status=ok / result.exit / fs_events[] / duration_ms` |
| `action.failed` | 失败/中止结算 | `result.status=error / error_kind` |
| `fs.changed` | 文件系统变更批次（可选） | `op / path / scope / hash_before? / hash_after?` |
| `checkpoint.safe_point` | 宿主安全点（可选） | `safe_point_id / safe_point_age_s / seq` |

`action_type` **不透明**：只作标识与幂等，**不得**用于打分。

### 2.2 19 个基字段与缺失语义

| 字段 | 类型 | 必填 | 缺失语义（危险方向） |
|---|---|---|---|
| `schema_version` | string | 是 | 拒绝事件（不猜版本） |
| `event_id` / `session_id` / `seq` / `ts_ms` | string/int | 是 | 缺 `seq` ⇒ `order_unverified` |
| `parse_completeness` | number∈[0,1] | 是 | **取 0** ⇒ `pc<τ ⇒ abstain` |
| `action_id` / `action_type` | string | 是 | `kind=unknown ⇒ abstain` |
| `input` | object \| marker | 是 | 不可解析 ⇒ 按最坏动态构造计、`pc↓` |
| `target_decl` | object | 否 | `none ⇒ E,B,X,R` 上界 1.0；**自报，非安全证据** |
| `result` | object | 是（结算时） | `unknown` ⇒ 不当 ok |
| `fs_events` | array | 否 | 无变更证据，**不得当"无变更"** |
| `external_side_effect` | object | 否 | `null ⇒ X=1`（否决位） |
| `permission` | object | 否 | `unknown ⇒ P=1` 且 `conf↓` |
| `duration_ms` | number | 否 | 只影响 `c`，不进 `r` |
| `pre_image_available` | object | 否 | `none/coverage=0 ⇒ R=1` |
| `watcher_coverage` | object | 否 | `coverage=0`；**未观测 ≠ 无变化** |
| `workspace_scope` | object | 否 | `null ⇒ X=1`；须 **canonical 正证据**才可判 0 |
| `safe_point_age_s` | number | 否 | 未知 ⇒ `ΔL` 取上界（偏保护） |

**原则**：**缺失一律取危险上界；缺失 ≠ 0 ≠ 安全。** `C`（成本）与 `T`（时间压力）不进 `r`。

### 2.3 能力位

`Cap` 为 8 位三态：`watcher / pre_image / verify / cmd_text / privilege / target_decl / boundary / cost_probe ∈ {full, partial, none}`。

```
cap_eff[b] = min(declared[b], measured[b])       # none < partial < full
```

- `self_report` 只作待验证输入。
- 无探针 ⇒ 未验证的 `full` 按 `partial` 计价。
- 运行时对账：连续 2 窗 mismatch ⇒ **锁存降级**；连续 2 次探测通过才回升一级。
- 降级不追溯回写已发布 checkpoint 的 `confidence`。

---

## 3. 风险模型 `RiskModel`

### 3.1 六维危险特征

```
f = ( E, R, B, 1−O, X, P )                  # 每维 ∈ [0,1]
r = 1 − Π_i ( 1 − w_i · f_i )               # noisy-OR
w = {E:0.30, R:0.30, B:0.25, O:0.20, X:1.00, P:0.15}   # 先验，可校准
Σw = 2.20
```

- `w_X = 1` ⇒ 外部写单独判满（否决位）。
- 单调：`∂r/∂f_i ≥ 0`；有界 `r∈[0,1]`；非补偿。
- **不是关键词表**：每维由结构信号计算（M1 §2.2）；旧 bash 清单只作回归样本。

### 3.2 三值输出

```
已知维 i：δ = 0.5·(1−pc)
    f_i^lo = clip01(f_i−δ), f_i^pt = f_i, f_i^hi = clip01(f_i+δ)
缺失维 i：
    f_i^lo = 0（仅校准用）, f_i^pt = f_i^hi = U_i   # U_i 为危险上界
r_lower = r(f^lo), r_hat = r(f^pt), r_upper = r(f^hi)
conf    = Σ_{known} w_i / Σ_i w_i
abstain = (conf < κ) ∨ (pc < τ) ∨ (kind == unknown)
κ = 0.6, τ = 0.75
```

**不变量**：`r_lower ≤ r_hat ≤ r_upper`；`abstain ⇒ verdict ≥ PROTECT`；安全决策**只读 `r_upper`**。

### 3.3 缺失能力 → 上界（摘要）

| 缺失 | 退化 | 保底 |
|---|---|---|
| `watcher` | 只降 `O` | PROTECT |
| `pre_image` | `R=1` | PROTECT |
| `cmd_text` | `E=R=B=X=1, pc=0` | ESCALATE |
| `target_decl` | `E=B=X=R=1` | ESCALATE |
| `boundary` | `X=1`（否决） | ESCALATE |
| `privilege` | `P=1` | PROTECT |
| `cost_probe` | 无（`C∉r`），`c=c_min` | 可 SKIP（唯一例外） |

---

## 4. 高风险判定（通用，不是 bash 专属）

```
HR(a) ⟺ L̂(a) > L_min
        ∧ E(a) > 0
        ∧ ( R(a) > 0 ∨ O(a) < 1 )
```

含义：**可能造成不可忽略损失 ∧ 效果集不可静态完全枚举 ∧ 事后不可完全观测/撤销**。三者同时成立时，存在一条"动作前无法枚举、动作后无法核对/回滚"的损失路径，唯一廉价保险是**动作前打点 + 保守降级**。

`bash` 只是满足该结构的一个特例；SQL `DELETE`、HTTP `DELETE`、云 API 删除、容器操作同样命中。

---

## 5. 高风险 bash 的结构化泛化

```
HR_bash(cmd, ctx) ⟺
  ① 存在效果通道 ∈ {C1 声明写, C2 重定向写, C3 不透明执行, C4 外部, C5 就地}
  ∧ ② 效果集不可静态完全枚举
       （C3/C4 或 通配/递归/循环/变量/替换/求值/脚本/包管理/编码）
  ∧ ③ 事后不可完全观测
       （无显式输出路径 ∩ 目标前缀无 watcher ∩ 无写后哈希/回读）
```

### 5.1 解析器要求（R1 修正后）

- `split_top` 必须把**换行**当命令分隔符。
- 控制转移内建必须递归：`exec PREFIX` 去前缀后按真实命令分析；`trap 'BODY' SIG` 的 body 按代码位分析；`source/. ARG` 按脚本引用（可读递归，不可读 ⇒ `⊤`）。
- 重定向目标必须进入动态检测：`$VAR`、`~`、`$(...)`、未展开变量 ⇒ `E≥0.5`、`X=1`。
- 路径必须 `realpath`/canonical；symlink / junction / reparse point / UNC / ADS ⇒ `X=1` 或显式拒绝。
- 单调性硬断言：对任意包装 `W ∈ {exec, trap, source, 换行, $()}`，`risk(W(cmd)) ≥ risk(cmd)`。
- 不透明执行器默认 `C3/⊤`；仅"显式目标 + 无就地语义 + 无内联代码 + 可读"才允许单向降级。

### 5.2 对抗变体（必须回归）

V1 别名/函数、V2 脚本、V3 内联解释器、V4 `eval`/`xargs`、V5 编码/混淆、V6 截断、V7 多语言、V8 子 shell/管道、V9 变量拼接、V10 递归删除伪装、**V11 换行复合**、**V12 `exec`**、**V13 `trap`**、**V14 `source` 无扩展名**。

---

## 6. 在线校准 `Calibrator`

### 6.1 观测模型

潜在灾难标签 `y`；观测指示 `O`；检测率 `π(y,s,t)=P(O=1|y,s,t)`。

```
q_s = π(1)p_s + π(0)(1−p_s)
p_s = (q_s − π(0)) / (π(1) − π(0))          # ID-1；需 π(1)≠π(0)
```

**可识别条件**：① 正值性/重叠（两种保护态都出现 ⇒ 必须探索）；② `π` 已知或可审计；③ 层内同质。缺一只能给**部分识别区间**，不得报点估计。

### 6.2 主算法：IPW + Beta-UCB

```
w = 1 / π(y,s,t)          # 仅对有标签观测；审计抽样 π=1
W1[s] += w; W2[s] += w*w; Sy[s] += w*y
p_hat = Sy/W1
n_eff = W1²/W2
a = μ0[s]·n0 + p_hat·n_eff
b = (1−μ0[s])·n0 + (1−p_hat)·n_eff
p_lower = Beta.ppf(δ, a, b)
p_upper = Beta.ppf(1−δ, a, b)
```

**先验**：`n0=2`（约 2 个观测压过先验）；`μ0[s]=clip(ε+(1−ε)·r_s^γ, 1e-4, 0.9)`，`ε=1e-3, γ=1`。
**分层**：固定边界 `[0,.2,.4,.6,.8,1]`（用 `r_upper` 分带）。

### 6.3 冷启动（R1 修正）

```
1) 前 N_explore 次强制 PROTECT，N_explore = max(20, ceil(k / p_ref))，k≥5
2) 利用期（不再强制保护）必须强制审计抽样；无审计只报部分识别区间
3) 切换（先验→数据主导）：n_eff ≥ max(10·n0,20) 且 区间宽 ≤ 0.5·p*
4) 不可判定：n_eff<30 或 正例<5 ⇒ healthy=false，不报校准结论
5) SKIP 资格门：n_eff ≥ z²(1−p*)/p*（或 Beta 上界 ≤ p*）；否则 ABSTAIN/PROTECT
```

> rare-event 下 `N_explore=20` 不保证正值性（p=5e-4 时 20 次看到正例的概率仅 0.995%）。必须按 `1/p_ref` 放大。

### 6.4 漂移（R1 修正）

- **主力 = 连续自适应估计器（EWMA）**；检测器只提供**可审计变点事件**，不替代估计器。
- 检测器参数必须按事件率锚定：`k/δ ≈ 0.1–0.3·p_ref`；禁止把 `p0=0.05` 的 `k=0.01, h=4` 当默认。
- 发布 rare-event ARL0，并同时用**事件数** `E0=ARL0·p0` 表达。
- 健康规则改为事件归一化：`λ̂_event = alarms / (steps·p_ref)`，阈值绑定目标 ARL0；删除单一步口径。
- 报警后：软降权 `κ=0.2`（不清零）→ `δ_eff` 加宽 → `W_c=40` 步用 UCB 闸 → 再探索 `N_explore=5`。
- 报警率过高（检测器失效）⇒ 停用检测器、回落 EWMA、标 `[不可判定]`。

### 6.5 决策阈值

```
p* = c / ΔL
ΔL = value_per_sec · safe_point_age_s        # 或审计得到的工作量
```

`safe` 模式：
```
PROTECT  if p_upper > p*
SKIP     if p_upper ≤ p* ∧ SKIP 资格门
ABSTAIN  otherwise（按 safe 语义 → PROTECT）
```

`cost` 模式：按 `p_hat` 判；`abstain` 按 `p_hat` 定夺。

> `p*` 是**条件阈值**，不是普适常数：`c=18.6ms, ΔL=60s ⇒ 3.10e-4`；换负载/损失必须重估。

---

## 7. 决策合成 `Policy`

```
risk_gate = verdict(r_upper, conf, abstain, audited_hard_gates)
p_gate    = PROTECT if p_upper > p* else SKIP
final     = max_rank(risk_gate, p_gate)       # 只能升，不能降
```

### 7.1 verdict

```
if audited_X == 1 and audited_R == 1:  ESCALATE
elif r_upper ≥ r_hi:                   ESCALATE
elif r_upper ≥ r_mid:                  STRONG_PROTECT
elif r_upper ≥ r_lo or conf < κ or abstain: PROTECT
else:                                  SKIP
```

**默认**：`r_lo=0.15, r_mid=0.45, r_hi=0.70`（推荐；M1 的 0.75 为可选上沿，二者需联合标定）。
**约束**：`r_hi ≤ 0.7501`（无 `X` 时理论最大）；需要非外部灾难 ESCALATE 余量时取 0.70。

### 7.2 SKIP 的充分条件（全部满足才可 SKIP）

1. `r_upper < r_lo`；
2. `conf ≥ κ` 且 `pc ≥ τ`；
3. 所有安全相关能力位均为 `full`（`cost_probe` 除外）；
4. 审计硬闸：`audited_X=0 ∧ audited_R=0`（**自报不算**）；
5. 校准门：`p_upper ≤ p*` 且 `n_eff ≥ z²(1−p*)/p*`（safe 模式）；
6. 无 `abstain`。

任一不满足 ⇒ `PROTECT` / `ABSTAIN→PROTECT`。

### 7.3 θ（性能旋钮）

```
θ = { density ∈ [density_min, 1], prefetch, cache, retention_delay ≥ 0 }
```

- **I-G7（R1 修正）**：强制 checkpoint 集合对 `θ` 不变；`θ` 只能**增删投机点**，不得减少宿主强制安全点。
- host 必须钳位：拒绝 `NaN/±inf`；`density < density_min` ⇒ clamp；`density` 非有限 ⇒ `E_POLICY_BUDGET` + `θ=default`。
- `θ` 不得进入任何正确性函数。

---

## 8. 人类签名可选化 `AuthorizationPolicy`

### 8.1 默认

```
AuthorizationPolicy()  →  所有 require_* = False
decide(...)            →  {required: false, reasons: []}
```

⇒ **普通回滚自动执行 + 审计，不要求签名**（人类裁决 §十-3）。

### 8.2 判定（R1 修正：只读审计证据）

```
decide(action_ref, audited_risk, policy) -> {required, reasons}
```

- 只读**审计后的** `audited_risk`（`R/X/value_class`）与 `policy`。
- `ActionProfile` 的自报字段（`reversibility/externality/target_decl/workspace_scope`）**不参与安全判定**。
- 审计缺失且动作可能高风险 ⇒ `required=true` 或 `DENIED`，**不得**默认 `NOT_REQUIRED`。
- 命中 `explicit / high_value / external / irreversible` 任一 ⇒ `required=true`；多命中全记 `reasons`。

### 8.3 离线通道

```
NOT_REQUIRED ─────────────────────────────▶ 执行 + 审计
REQUIRED_PENDING ──online──▶ SIGNED ───────▶ 执行 + 审计
                 ──valid grant──▶ OFFLINE_GRANTED ─▶ 执行 + 审计
                 ──offline+reversible+bounded──▶ 事后审计
                 ──offline+irreversible/external+no grant──▶ 只读降级
```

`OfflineGrant` 摘要：`sha256(grant_id|scope|session|target_paths|expiry|nonce|issuer)`；四拒绝：过期 / 越权 / nonce 重放 / digest 篡改。

**禁止**：把"所有 rollback 必须人类签名"写进默认或一般机制。

---

## 9. 隔离要求（MUST）

| # | 不变量 | 可机判 |
|---|---|---|
| **I-G1** | 可丢弃 | 插件故障 ⇒ `θ=default`、`conf=conf_B`、五 API 正常 |
| **I-G2** | 基线不读投机状态 | `baseline_conf_source_pure()==[]`、`reads_spec_state==0` |
| **I-G3** | conf 恒等 / watermark 不动 | `conf_Σ==conf_B ∧ watermarks 不变` |
| **I-G4** | 提交唯一 | `root_chain ⊆ journal ∧ promote_oid ∉ root` |
| **I-G5** | GC 单向 | `delay≥0 ∧ swept ∩ marked==∅` |
| **I-G6** | 未命中退化 | 危险/缺证据 ⇒ `conf != complete` |
| **I-G7** | 强制点对 θ 不变 | `mandatory_checkpoints(θ) ⊇ mandatory_checkpoints(baseline)` |

**接口白名单**：`suggest_density / suggest_prefetch / suggest_cache / suggest_retention_delay / abstain`。
**禁止存在**：`promote / set_conf / advance_watermark / sweep`；插件对象图不得可达 `Store / Watermark / MutationBudget / Registry`。
**数据流**：host 只经 `baseline_conf(final_state)` 与 `store.commit(sha_verified_oid)`；插件的 `claims/label/promote_oid` 不作为正确性证据。

---

## 10. 错误码

| code | 语义 | 可重试 | 降级 |
|---|---|---|---|
| `E_POLICY_UNAVAILABLE` | 插件未加载/detach | 是 | 基线运行 |
| `E_CAP_DECL_MISMATCH` | 声明与探测连续不符 | 否 | 锁存降级 |
| `E_ABSTAIN` | 证据不足（结构化第三态） | 否 | `≥PROTECT` |
| `E_SIGNATURE_REQUIRED` | 策略要求签名且人类在线 | 是 | 挂起等待 |
| `E_OFFLINE_GRANT_INVALID` | 凭证过期/越权/重放/篡改 | 否 | 只读降级 |
| `E_POLICY_BUDGET` | 超延迟/状态预算或 θ 非法 | 是 | `θ=default` |
| `E_SIGNALS_VERSION` | 协议 MAJOR 不兼容 | 否 | 拒绝 attach |
| `E_AUDIT_MISSING` | 安全判定所需审计证据缺失 | 是 | `REQUIRED/DENIED` |

其余沿用宿主错误码（`E_PARTIAL / E_UNDECIDABLE / E_CONFLICT / E_STALE_ROOT / E_BLOB_MISSING / E_STORE_FULL …`）。

---

## 11. 配置（单点）

```jsonc
{
  "policy": {
    "enabled": true,
    "mode": "sidecar",
    "signals": { "protocol": "cui.signals/1.0.0" },
    "risk": { "priors_ref": "priors.json", "thresholds_ref": "priors.json" },
    "calibration": {
      "mode": "safe",
      "explore_n": 20,
      "explore_min": 5,
      "audit_rate": 0.05,
      "min_eff": 30
    },
    "decision": { "mode": "safe", "r_lo": 0.15, "r_mid": 0.45, "r_hi": 0.70 },
    "drift": { "detector": "ewma", "p_ref": "auto", "arl0_target_events": 20 },
    "authz": {
      "require_explicit": [],
      "require_high_value": false,
      "require_external": false,
      "require_irreversible": false,
      "allow_deferred_audit": true
    },
    "budget": { "max_overhead_ms_per_action": 20, "max_state_bytes": 1048576 },
    "host": { "density_min": 0.05, "reject_non_finite_theta": true }
  }
}
```

- 禁止业务代码硬编码阈值；阈值只来自 `priors.json` 或配置。
- `priors.json` 是唯一允许承载样本来源数值的地方，每条须带等级与来源。
- `explore_n` 实际取 `max(explore_n, ceil(explore_min / p_ref))`。

---

## 12. 版本化

| 层 | 标识 | 规则 |
|---|---|---|
| 信号协议 | `cui.signals/X.Y.Z` | MINOR 只增可选；MAJOR 删改 ⇒ 宿主拒绝 |
| 插件 ABI | `cui.policy/X.Y.Z` | 取共同 MINOR；MAJOR 不通 ⇒ 拒 attach |
| 配置 | `policy.schema.json` | `additionalProperties:false` |
| 先验包 | `priors/X.Y.Z` | 纯数据；不兼容整包替换 |

---

## 13. 宿主适配器与生命周期

```python
class HostAdapter(Protocol):
    def capabilities(self) -> CapDecl: ...
    def probe(self, bit: str) -> CapMeasured: ...
    def subscribe(self, types: list[str]) -> EventBus: ...
    def normalize(self, raw_event) -> PortableEvent: ...
    def safe_point(self, pe: PortableEvent) -> None: ...   # 唯一提交点，host 拥有
    def apply_perf_knobs(self, theta) -> None: ...         # 只调性能
    def request_checkpoint(self, action_id) -> None: ...   # host 决定，插件无权
```

```
DETACHED ──load──▶ PROBING ──negotiated──▶ ATTACHED
   ▲                                         │
   │                                         ├─crash/timeout ⇒ θ=default（仍 ATTACHED）
   │                                         ├─cap_downgraded×2 ⇒ DEGRADED
   └──────────stop/unload────────────────────┴─reprobe_ok×2 ⇒ ATTACHED
```

- 插件崩溃/超时 ⇒ 宿主继续基线；**不得**上抛为治理失败。
- `DETACHED` 是合法终态，不是故障。

---

## 14. 非 eureka 宿主接入示例

```python
adapter = HostAdapter(host, protocol=config.policy.signals.protocol)
cap = adapter.capabilities()
meas = {b: adapter.probe(b) for b in CAP_BITS}
cap_eff = {b: min_level(cap[b], meas[b]) for b in CAP_BITS}

plugin = PolicyPlugin(
    risk=RiskModel(priors.risk, cap_eff),
    calib=Calibrator(priors.calibration, mode=config.calibration.mode),
    policy=Policy(config.decision, cap_eff),
    authz=AuthorizationPolicy(config.authz),
)

for raw in adapter.subscribe(["action.started","action.settled","action.failed",
                              "fs.changed","checkpoint.safe_point"]):
    pe = adapter.normalize(raw, cap_eff)          # 缺失 ⇒ 危险上界
    if pe.kind == "safe_point":
        host.safe_point(pe)                       # host 唯一提交点
        continue
    advice = safe_call(plugin.suggest, pe) or DEFAULT_ADVICE
    host.apply_perf_knobs(advice.theta)           # 只调性能
    if advice.verdict >= PROTECT:
        host.request_checkpoint(pe.action_id)     # host 决定
# 插件崩溃/超时 ⇒ DEFAULT_ADVICE，宿主继续
```

> eureka 的 v1 `message.part.updated.1` / v2 `session.next.tool.*` 只是"某 runtime 的实现示例"，在适配器层映射为五类可移植事件；**不进入 schema 本体**。

---

## 15. 降级总则

| 情形 | 行为 |
|---|---|
| 插件崩溃/超时/异常 | `θ=default`、`conf=conf_B`、宿主继续 |
| 能力降级 | 判定只会更保守（verdict 只升不降） |
| 校准不可用 | `abstain`（不得冒充 0/1） |
| 超预算 / θ 非法 | 关投机；钳位/回默认 |
| 签名服务不可用 | 离线凭证 / 事后审计 / 只读降级；不阻断抗灾 |
| 协议不兼容 | 拒绝 attach，基线运行 |
| 审计缺失 | 高风险 ⇒ `REQUIRED/DENIED`；不得默认放行 |

---

## 16. 明确禁止

1. 把 `p*=3.1e-4`、`T*=9.59s`、`59.2` 等样本值写成普适常数。
2. 把 eureka 私有阶段 / 任务域 / bash 模式写进一般机制。
3. 用命令白/黑名单替代结构判据。
4. 让投机层获得 `promote/set_conf/advance_watermark/sweep` 或 `Store` 句柄。
5. 把 `partial` 当 `complete`；把 `abstain` 当 0。
6. 默认强制人类签名；或把签名写成所有回滚的必选项。
7. 用自报 `ActionProfile` / `target_decl` / `workspace_scope` 作安全证据。
8. 让 `θ.density` 减少强制 checkpoint 集合。
9. 在 rare-event 下沿用 `p0=0.05` 的检测器参数。
10. 用 `SKIP` 绕过审计硬闸（`X=1` 或 `R=1` 的审计发现）。
