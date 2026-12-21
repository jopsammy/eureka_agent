# POLICY_SPEC 草案（供 GL 汇总 · 崔判官系统策略层）

> 归属：M3（中层 lead；拉起方 GL-SPEC-GEN）。状态：**草案 / 不构成闭合**。
> 依据：`M3_generalization.md`、`M3_a.md`、`M3_b.md`、`M3_c.md`、`M1_risk_ontology.md`、`M2_calibration.md`、`M0_contract.md` §5–§6。
> 证据等级见 `M0_contract.md` §1。本文件只给**规范级接口与约束**，不含实现代码。

---

## 1. 范围

本规范定义崔判官系统的**可插拔策略层（policy layer）**：输入是可移植信号，输出是**性能建议 + 风险判定 + 可选授权要求**。**不定义**宿主存储/事务/回滚实现（由宿主的唯一提交点负责）。

**非目标**：不要求宿主提供领域标签 / 任务语义 / 阶段名；不依赖任何私有事件名；不强制人类签名。

---

## 2. 规范性接口

### 2.1 `SignalProtocol`（`cui.signals/1.0.0`）

必须支持 5 类事件：`action.started` / `action.settled` / `action.failed` / `fs.changed?` / `checkpoint.safe_point?`。
必须携带的 19 个基字段与缺失语义见 `M3_a.md` §2.3。**缺失一律取危险上界**。

### 2.2 `RiskModel`

```
score(features, cap_eff) -> {
  r_lower, r_hat, r_upper : [0,1],
  conf : [0,1],
  abstain : bool,
  reasons : string[]
}
```
约束：`r_lower ≤ r_hat ≤ r_upper`；安全决策只读 `r_upper`；`abstain ⇒ verdict ≥ PROTECT`。

### 2.3 `Calibrator`

```
update(observation) -> void          # 只写自身状态
interval(band) -> {p_lower, p_hat, p_upper, n_eff, healthy}
```
约束：无标签观测必须按删失处理（IPW / 探索），不得把 `partial/abstain` 当 `y=0`；`n_eff<30` 或正例<5 ⇒ `healthy=false`。

### 2.4 `Policy`

```
decide(features, risk, calib, config) -> {
  verdict : SKIP|PROTECT|STRONG_PROTECT|ESCALATE,
  theta : {density, prefetch, cache, retention_delay},
  abstain : bool
}
```
约束：`final = max_rank(risk_gate, p_gate)`（**只能升，不能降**）；`theta` 只影响性能。

### 2.5 `AuthorizationPolicy`

```
decide(action, policy) -> SignatureRequirement{required: bool, reasons: string[]}
```
**默认必须返回 `required=false`**（自动回滚 + 审计）。仅当命中「显式 / 高价值 / 外部副作用 / 不可逆」才可为 `true`。

---

## 3. 隔离要求（MUST）

1. 插件只可持有 `ReadOnlyContext`；其类型图**不得**包含 `Store / Watermark / MutationBudget / Registry` 句柄。
2. 插件对象**不得**暴露 `promote / set_conf / advance_watermark / sweep`；允许面仅 `suggest_* / abstain`。
3. 正确性函数 `baseline_conf / commit / gc / rollback guard` 的输入**不得**包含任何插件输出（`claims / label / promote_oid`）。
4. 提交唯一：`commit_set ⊆ journal ∩ root_chain`；投机 oid 不得直接入 root。
5. GC 单向：插件只能 `delay ≥ 0`，不得提前回收。
6. 证据缺失（`missing_preimage / miss / poison / partial_cover`）⇒ `conf ∈ {partial, undecidable}`；**不得报 complete**。

对应 I-G1..I-G6 与机判断言见 `M3_b.md` §2.3。

---

## 4. 能力协商（MUST）

```
cap_eff[bit] = min(declared[bit], measured[bit])     # 序 none < partial < full
```
- `self_report` 只作待验证输入。
- 无探针 ⇒ 未验证的 `full` 按 `partial` 计价。
- 运行时对账：连续 2 窗 mismatch ⇒ **锁存降级**；连续 2 次探测通过才回升一级。
- 降级**不追溯**已发布 checkpoint 的 `confidence`。
- 空/缺失能力 ⇒ 按 `none` 处理（取危险上界），不得默认 `full`。

---

## 5. 配置（MUST 单点）

```jsonc
{
  "policy": {
    "enabled": true,
    "mode": "sidecar",                          // sidecar | in-process | off
    "signals": { "protocol": "cui.signals/1.0.0" },
    "risk": { "priors_ref": "priors.json", "thresholds_ref": "priors.json" },
    "calibration": { "mode": "safe", "explore_n": 20, "min_eff": 30 },
    "decision": { "mode": "safe", "r_lo": 0.15, "r_mid": 0.45, "r_hi": 0.70 },
    "authz": { "require_explicit": [], "require_high_value": false,
               "require_external": false, "require_irreversible": false,
               "allow_deferred_audit": true },
    "budget": { "max_overhead_ms_per_action": 20, "max_state_bytes": 1048576 }
  }
}
```
- 禁止业务代码硬编码阈值；阈值只来自 `priors.json` 或配置。
- `priors.json` 是唯一允许承载样本来源数值的地方，每条须带等级与来源。

---

## 6. 错误码（策略层）

| code | 语义 | 可重试 | 降级 |
|---|---|---|---|
| `E_POLICY_UNAVAILABLE` | 插件未加载/detach | 是 | 基线运行 |
| `E_CAP_DECL_MISMATCH` | 声明与探测连续不符 | 否 | 锁存降级 |
| `E_ABSTAIN` | 证据不足（结构化第三态） | 否 | `≥PROTECT` |
| `E_SIGNATURE_REQUIRED` | 策略要求签名且人类在线 | 是 | 挂起等待 |
| `E_OFFLINE_GRANT_INVALID` | 凭证过期/越权/重放/篡改 | 否 | 只读降级 |
| `E_POLICY_BUDGET` | 超延迟/状态预算 | 是 | `θ=default` |
| `E_SIGNALS_VERSION` | 协议 MAJOR 不兼容 | 否 | 拒绝 attach |

---

## 7. 版本化

| 层 | 标识 | 规则 |
|---|---|---|
| 信号协议 | `cui.signals/X.Y.Z` | MINOR 只增可选；MAJOR 删改 ⇒ 宿主拒绝 |
| 插件 ABI | `cui.policy/X.Y.Z` | 取共同 MINOR；MAJOR 不通 ⇒ 拒 attach |
| 配置 | `policy.schema.json` | `additionalProperties:false`，防静默漂移 |
| 先验包 | `priors/X.Y.Z` | 纯数据；不兼容整包替换 |

---

## 8. 降级总则（MUST）

| 情形 | 行为 |
|---|---|
| 插件崩溃/超时/异常 | `θ=default`，宿主继续；`conf=conf_B` |
| 能力降级 | 判定只会更保守（verdict 只升不降） |
| 校准不可用 | `abstain`（**不得**冒充 0/1） |
| 超预算 | 关投机；保留基线 |
| 签名服务不可用 | 离线凭证 / 事后审计 / 只读降级；**不阻断抗灾** |
| 协议不兼容 | 拒绝 attach，基线运行 |

---

## 9. 非规范附注（给 GL 的取舍提示）

1. 默认 `decision.mode` 建议 `safe`（abstain→PROTECT）；`cost` 模式仅在明确可承受漏保护时启用（M2 §2.6、M3-c 的 regret 差）。
2. `r_hi` 的取值与 M1-c 的 `0.7501` 上沿耦合（M1-G7）；本层不单方改默认。
3. `verify=none ∧ watcher=full ⇒ SKIP` 是边界行，已列人类裁决点（`M3_generalization.md` §10-1）。
4. 跨域硬线建议 ECE 口径，regret 迁移作诊断（§10-2）。
