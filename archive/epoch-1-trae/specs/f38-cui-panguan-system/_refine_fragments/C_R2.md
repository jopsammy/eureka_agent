# C · R2 集成修复 · 严格 Patch 清单（S-R1 / S-R2 / S-R3）

> **用途**：F38 R2 集成修复；本文件只给 patch，由 D/B/GL 合并到 `tasks` / `12` / `06` / `checklist`。**不直接改**这些文件。
> **依据**：`22_专项复审_R2汇总.md §四`（S-R1 / S-R2 / S-R3 / N-R2）；`18A_意图与FC27修复方案.md §5.2` 六条 V1 抗灾门。
> **直接改动**：`18_意图漂移与过度建设审查.md` 已按 N-R2 恢复原 §四 表 + 新增 `### 4.5 修订`（不在本 fragment 内重复 patch）。
> **三值**：FC27 = `未闭合`；WP14/T7.14 = 未开始；RTO/SA = `[未实测]`。**不宣称闭合 / HARD=0**；不代 GN-004 R4；不代人类 `[V]`。
> **纪律**：不调用 `question`；不 kill；不重启共享核 4096 / 桥 8770；单次 ≤5min；无可见窗。

---

## 〇、Patch 索引

| patch_id | 目标文件 | 节/锚 | 处理 | 对应 |
|---|---|---|---|---|
| P-R2-01 | `tasks.md` | §9.1 T7.14 | 依赖收敛为 `T7.1/T7.3/T7.5` | S-R1 |
| P-R2-02 | `tasks.md` | §9.1 T7.14 后 | 必需项依赖单列表 | S-R1 |
| P-R2-03 | `tasks.md` | §9.2 P7-ANTI | 保留“不依赖 WP10/11/12”，补 T7.6/T7.7 非必需 | S-R1 |
| P-R2-04 | `12_统一底座_运行时与适配器.md` | §3.3 SettingsView | 增 `retention_policy{...}` | S-R2 |
| P-R2-05 | `12_统一底座_运行时与适配器.md` | §3.3 SettingsPort 说明 | 声明适配器默认注入 / 只读暴露 | S-R2 |
| P-R2-06 | `06_工程规格.md` | §U.3 retention/policy 行 | P5/risk 标为适配器/SettingsPort 注入，非 core 职责 | S-R2 |
| P-R2-07 | `06_工程规格.md` | §U.3 表后 | 写明 eurekaagent/opencode 默认注入口径 | S-R2 |
| P-R2-08 | `checklist.md` | §10.4 标题 | 追加 CP4/CP5 | S-R3 |
| P-R2-09 | `checklist.md` | §10.4 表 | 新增 CP5「V1 抗灾门」六条 | S-R3 |
| P-R2-10 | `checklist.md` | §10.4 CP5 后 | 与 `18A §5.2` 六条逐条对应 | S-R3 |
| P-R2-11 | `checklist.md` | §10.8 交接状态 | CP4 → CP4/CP5 | S-R3 |

**Patch 数 = 11。**

---

## 一、S-R1：`tasks §9.1 T7.14` 依赖收敛

### P-R2-01 · `tasks.md` · §9.1 T7.14

- **旧片段（引文）**：

```markdown
- [ ] **T7.14 WP14 抗灾不变量**（RTO/SA/稀疏恢复/事件保真/五时点灾难可达性 + `A-ANTI-01..05` + `B-ANTI-01..05` + `19` 预注册对齐 + `20` 红队）　依赖 T7.3/T7.5/T7.6/T7.7　`[P]` P7-ANTI　判据 FC27　回退：该案 `UNDECIDABLE`
```

- **新片段（完整可粘贴）**：

```markdown
- [ ] **T7.14 WP14 抗灾不变量**（RTO/SA/稀疏恢复/事件保真/五时点灾难可达性 + `A-ANTI-01..05` + `B-ANTI-01..05` + `19` 预注册对齐 + `20` 红队）　依赖 **T7.1/T7.3/T7.5**　`[P]` P7-ANTI　判据 FC27　回退：该案 `UNDECIDABLE`
```

- **理由**：T7.6（eurekaagent）/T7.7（纯 Python native）不属于 V1 最小安全网前置；把抗灾门重新挂回平台后置，违反 V1 重心。
- **oracle**：`Select-String -LiteralPath tasks.md -Pattern 'T7.14.*依赖 \*\*T7\.1/T7\.3/T7\.5\*\*'` 命中 1；`T7.14.*T7\.6/T7\.7` 不再命中。

---

### P-R2-02 · `tasks.md` · §9.1 T7.14 后（必需项单列）

- **旧片段（引文）**：

```markdown
- [ ] **T7.14 WP14 抗灾不变量**（RTO/SA/稀疏恢复/事件保真/五时点灾难可达性 + `A-ANTI-01..05` + `B-ANTI-01..05` + `19` 预注册对齐 + `20` 红队）　依赖 **T7.1/T7.3/T7.5**　`[P]` P7-ANTI　判据 FC27　回退：该案 `UNDECIDABLE`
```

- **新片段（完整可粘贴）**：

```markdown
- [ ] **T7.14 WP14 抗灾不变量**（RTO/SA/稀疏恢复/事件保真/五时点灾难可达性 + `A-ANTI-01..05` + `B-ANTI-01..05` + `19` 预注册对齐 + `20` 红队）　依赖 **T7.1/T7.3/T7.5**　`[P]` P7-ANTI　判据 FC27　回退：该案 `UNDECIDABLE`

> **T7.14 必需项单列（只依赖 V1 最小安全网，不依赖 Rust/IDE/开源/eurekaagent）**：

| FC27 子项 | 必需依赖 | 说明 |
|---|---|---|
| **A RTO** | T7.1（core checkpoint/rollback 签名）+ T7.3（root/CAS/ROOT）+ T7.5（opencode 事件源/scope） | 单路径 `rto_k=7` 与 Δ=100 全断面恢复；**不需要 T7.6/T7.7/T7.8/T7.9/T7.10/T7.11** |
| **B SA** | T7.1 + T7.3 + T7.5 | 最终 root 净变更 + `R(D)` 复算；**不需要 native** |
| **C 稀疏恢复** | T7.1 + T7.3 + T7.5 | 目标/邻域/排除面 MD5；**不需要 eurekaagent** |
| **D 事件保真** | T7.1 + T7.5（T7.3 供崩溃后 checkpoint） | 工具写可重建 + bash 恒 partial |
| **E 五时点/coverage 灾难可达性** | T7.1 + T7.3 + T7.5 | opencode 适配器把宿主边界映射为不透明 `trigger_id`；eurekaagent 随产品排期，不作 V1 前置 |

> **非必需但可并行**：T7.6（eurekaagent）、T7.7/T7.8（native）、T7.9（IDE）、T7.10（OSS）、T7.11（迁移）。它们失败不得阻塞 T7.14 的 V1 抗灾证据；反之 T7.14 不得被它们无限期后置。
```

- **理由**：逐项说明依赖，消除 S-R1 的“T7.6/T7.7 把抗灾门后置”矛盾。
- **oracle**：`Select-String tasks.md -Pattern 'T7.14 必需项单列'` 命中 1；“A RTO/B SA/C 稀疏恢复/D 事件保真/E 五时点”五行齐。

---

### P-R2-03 · `tasks.md` · §9.2 P7-ANTI

- **旧片段（引文）**：

```markdown
| **P7-ANTI** | T7.14 写 `evidence/cui_anti_disaster/**` + 19/20 对齐；与 P7-CORE/P7-ROOT/P7-ADP 目录不相交；RTO/SA 装置单次 ≤5min；550k 需受控窗口授权；不依赖 WP10/11/12 |
```

- **新片段（完整可粘贴）**：

```markdown
| **P7-ANTI** | T7.14 写 `evidence/cui_anti_disaster/**` + 19/20 对齐；与 P7-CORE/P7-ROOT/P7-ADP 目录不相交；RTO/SA 装置单次 ≤5min；550k 需受控窗口授权；**不依赖 WP10/11/12**；**T7.6/T7.7 非必需**（eurekaagent/native 不得阻塞 V1 抗灾门） |
```

- **理由**：保留原“不依赖 WP10/11/12”，并显式排除 T7.6/T7.7。
- **oracle**：`Select-String tasks.md -Pattern '不依赖 WP10/11/12'` 仍命中；同段含 `T7.6/T7.7 非必需`。

---

## 二、S-R2：SettingsView `retention_policy` + 06 §U.3 P5/risk 非 core

### P-R2-04 · `12_统一底座_运行时与适配器.md` · §3.3 SettingsView

- **旧片段（引文）**：

```markdown
`SettingsView` 字段与 `06 §B.5.3` 一致：`schema_version`、`rpo_preset`、`D_hours`（派生）、`theta`（唯一持久化面，恰好 `{density, explore_budget, risk_gain}`）、`five_timepoints`（只读）、`coverage_display`、`clamp_log`、`updated_ts`。内部标记（`density_clamped`/`speculative_checkpoints`）只进 `clamp_log`/`diagnostics`，不进 `theta`。
```

- **新片段（完整可粘贴）**：

```markdown
`SettingsView` 字段与 `06 §B.5.3` 一致：`schema_version`、`rpo_preset`、`D_hours`（派生）、`theta`（唯一持久化面，恰好 `{density, explore_budget, risk_gain}`）、`five_timepoints`（只读）、`coverage_display`、`clamp_log`、`updated_ts`，并新增**只读** **`retention_policy`**（`{emission_interval_s: int, horizon_days: int, keep_last_n_roots: int, keep_versions_per_path: int, compression_codec: str}`）。`retention_policy` 由适配器默认注入（eurekaagent 默认 P5：`60s/90d/90/7/zstd-9`；opencode 默认按宿主/配置），`SettingsPort` 只读暴露；**不写入 `theta`，不由 core 硬编码**。内部标记（`density_clamped`/`speculative_checkpoints`）只进 `clamp_log`/`diagnostics`，不进 `theta`。
```

- **理由**：`SettingsView` 承载 P5 参数，避免“P5 已下移”只停留在声明层；同时保持 `theta` 唯一持久化面。
- **oracle**：`Select-String 12 -Pattern 'retention_policy'` 命中；`Select-String 12 -Pattern 'keep_last_n_roots|keep_versions_per_path|compression_codec'` 命中。

---

### P-R2-05 · `12_统一底座_运行时与适配器.md` · §3.3 SettingsPort 说明

- **旧片段（引文）**：

```markdown
错误：`CUI-E-100/108/110/407`。  
```

- **新片段（完整可粘贴）**：

```markdown
错误：`CUI-E-100/108/110/407`。  
**注入口径**：P5/risk 等 eureka 产品策略**不进入 `cui.core` 默认值**；由 `adapters.eurekaagent` 默认注入、`adapters.opencode` 按宿主/配置注入，`SettingsPort`/`SettingsView` 只读暴露；`cui.core` 只接收参数化输入（`retention_policy` / `RiskPolicyParams`），不解释产品语义。
```

- **理由**：在 SettingsPort 旁明确“注入而非 core 职责”，与 06 §U.3 双向对齐。
- **oracle**：该段含 `不进入 \`cui.core\` 默认值` 与 `retention_policy`。

---

### P-R2-06 · `06_工程规格.md` · §U.3 retention/policy 行

- **旧片段（引文）**：

```markdown
| `cui.core.retention` | keep-set/P5/SA/两阶段 GC/lease/quorum | 不删未确认、不改 checkpoint、不写工作区 | `idle→planning→marking→tombstoning→grace_wait→sweeping→done/deferred/aborted` | 208/508/901 |
| `cui.core.policy` | θ/IG7/clamp/risk/R(D)/σ/scope/设置校验 | 不读宿主、不直接持久化、不减强制点 | settings `default→updated/clamped/rejected`；risk 纯 | 100/110/402/405/407 |
```

- **新片段（完整可粘贴）**：

```markdown
| `cui.core.retention` | keep-set/SA/两阶段 GC/lease/quorum；**P5 保留策略由适配器默认 / `SettingsPort.retention_policy` 注入** | 不删未确认、不改 checkpoint、不写工作区；**不硬编码 60s/90d/K=7；不解释 P5** | `idle→planning→marking→tombstoning→grace_wait→sweeping→done/deferred/aborted` | 208/508/901 |
| `cui.core.policy` | θ/IG7/clamp/scope/设置校验；**risk 权重/`r_hi`/`R(D)`/σ 仅作为参数化输入** | 不读宿主、不直接持久化、不减强制点；**不硬编码 eureka 产品策略/risk 权重** | settings `default→updated/clamped/rejected`；risk 纯 | 100/110/402/405/407 |
```

- **理由**：S-R2 的核心矛盾是“06 §U.3 仍把 P5/risk 列为 core 职责”；此行修正为“注入/参数化”。
- **oracle**：`Select-String 06 -Pattern 'P5 保留策略由适配器默认'` 命中；`Select-String 06 -Pattern 'risk 权重.*参数化输入'` 命中；`cui.core.retention.*keep-set/P5/SA` 不再命中。

---

### P-R2-07 · `06_工程规格.md` · §U.3 表后注入口径

- **旧片段（引文）**：

```markdown
| `cui.core.policy` | θ/IG7/clamp/scope/设置校验；**risk 权重/`r_hi`/`R(D)`/σ 仅作为参数化输入** | 不读宿主、不直接持久化、不减强制点；**不硬编码 eureka 产品策略/risk 权重** | settings `default→updated/clamped/rejected`；risk 纯 | 100/110/402/405/407 |
```

- **新片段（完整可粘贴）**：

```markdown
| `cui.core.policy` | θ/IG7/clamp/scope/设置校验；**risk 权重/`r_hi`/`R(D)`/σ 仅作为参数化输入** | 不读宿主、不直接持久化、不减强制点；**不硬编码 eureka 产品策略/risk 权重** | settings `default→updated/clamped/rejected`；risk 纯 | 100/110/402/405/407 |

> **P5/risk 注入口径（2026-11-04 R2）**：eurekaagent 适配器默认注入 P5（`emission_interval_s=60` / `horizon_days=90` / `keep_last_n_roots=90` / `keep_versions_per_path=7` / `compression_codec="zstd-9"`）；opencode 适配器默认按宿主/配置注入；`SettingsPort` 只读暴露 `retention_policy`；**`cui.core` 不硬编码，不把 P5/risk 当 core 职责**。`retention_policy` 字段与 `12 §3.3 SettingsView` 一致；`06 §B.5.3` 由 GL 同步登记（若未同步，以 `12 §3.3` + 本节为准）。
```

- **理由**：显式写出 adapter 默认注入值，消除“只声明下移、无落点”的过度声明；并登记 `06 §B.5.3` 的同步缺口。
- **oracle**：`Select-String 06 -Pattern 'P5/risk 注入口径'` 命中；同段含 `keep_last_n_roots=90`、`keep_versions_per_path=7`、`retention_policy`。

---

## 三、S-R3：`checklist §10` 新增 CP5「V1 抗灾门」

### P-R2-08 · `checklist.md` · §10.4 标题

- **旧片段（引文）**：

```markdown
### 10.4 检查点（追加 CP4）
```

- **新片段（完整可粘贴）**：

```markdown
### 10.4 检查点（追加 CP4/CP5）
```

- **理由**：标题反映新增 CP5。
- **oracle**：`Select-String checklist.md -Pattern '10.4 检查点（追加 CP4/CP5）'` 命中。

---

### P-R2-09 · `checklist.md` · §10.4 CP4 行后新增 CP5

- **旧片段（引文）**：

```markdown
| **CP4** 统一底座就绪 | FC19–FC29 落点齐；WP7–WP14 双向覆盖无漏无余；旧 FC 吸收标签齐；通道 A/B/`RT-U` 设计齐；`15_GN004_READINESS.md` 输入清单齐；T1'/R3 已过、**R4 未执行** | **未闭合** |
```

- **新片段（完整可粘贴）**：

```markdown
| **CP4** 统一底座就绪 | FC19–FC29 落点齐；WP7–WP14 双向覆盖无漏无余；旧 FC 吸收标签齐；通道 A/B/`RT-U` 设计齐；`15_GN004_READINESS.md` 输入清单齐；T1'/R3 已过、**R4 未执行** | **未闭合** |
| **CP5** V1 抗灾门 | ① **FC27-A..E 五项证据全证**（RTO/SA/稀疏恢复/事件保真/五时点 coverage；任一项 `undecidable` 或 `[未实测]` ⇒ 未达成）；② **FC19–FC26 机制证据齐**（**前提，不替代**；不得以机制全绿替代抗灾）；③ **`19` 预注册可复算**（假设/指标/阈值/样本量/null/对照/红先证/停止规则/时间戳）；④ **`20` 可执行**（YAML 已落盘 + runner 已注册；**不得以 `planned_not_in_runner` 替代**；B 案未接 live 执行时返回 `UNDECIDABLE`）；⑤ **GN-004 R4 无 HARD**（独立拉起；CP5 不代裁决）；⑥ **人类 `[V]`** | **未闭合** |
```

- **理由**：把 `18A §5.2` 的 V1 抗灾门写入权威 checklist；六条合取，缺一不可。
- **oracle**：`Select-String checklist.md -Pattern 'CP5.*V1 抗灾门'` 命中；CP5 行含 `FC27-A..E`、`19`、`20`、`GN-004 R4`、`人类 \`[V]\``。

---

### P-R2-10 · `checklist.md` · §10.4 CP5 后对应说明

- **旧片段（引文）**：

```markdown
| **CP5** V1 抗灾门 | ① **FC27-A..E 五项证据全证**（RTO/SA/稀疏恢复/事件保真/五时点 coverage；任一项 `undecidable` 或 `[未实测]` ⇒ 未达成）；② **FC19–FC26 机制证据齐**（**前提，不替代**；不得以机制全绿替代抗灾）；③ **`19` 预注册可复算**（假设/指标/阈值/样本量/null/对照/红先证/停止规则/时间戳）；④ **`20` 可执行**（YAML 已落盘 + runner 已注册；**不得以 `planned_not_in_runner` 替代**；B 案未接 live 执行时返回 `UNDECIDABLE`）；⑤ **GN-004 R4 无 HARD**（独立拉起；CP5 不代裁决）；⑥ **人类 `[V]`** | **未闭合** |
```

- **新片段（完整可粘贴）**：

```markdown
| **CP5** V1 抗灾门 | ① **FC27-A..E 五项证据全证**（RTO/SA/稀疏恢复/事件保真/五时点 coverage；任一项 `undecidable` 或 `[未实测]` ⇒ 未达成）；② **FC19–FC26 机制证据齐**（**前提，不替代**；不得以机制全绿替代抗灾）；③ **`19` 预注册可复算**（假设/指标/阈值/样本量/null/对照/红先证/停止规则/时间戳）；④ **`20` 可执行**（YAML 已落盘 + runner 已注册；**不得以 `planned_not_in_runner` 替代**；B 案未接 live 执行时返回 `UNDECIDABLE`）；⑤ **GN-004 R4 无 HARD**（独立拉起；CP5 不代裁决）；⑥ **人类 `[V]`** | **未闭合** |

> **CP5 ↔ `18A §5.2` 逐条对应**：CP5①↔18A-1（FC27-A..E 五项）；CP5②↔18A-2（FC19–FC26 前提）；CP5③↔18A-3（`19` 可复算）；CP5④↔18A-4（`20` 可执行；R2 收紧为“YAML 已落盘 + runner 已注册”，不接受仅 `planned_not_in_runner`）；CP5⑤↔18A-5（GN-004 无 HARD；R2 明确为 **R4**）；CP5⑥↔18A-6（人类 `[V]`）。
> **三值**：CP5 = `未闭合`；**不得以 FC19–FC26 全绿替代 CP5**；不得以 `FC19–FC26` 机制正确宣称 CUI 抗灾达成。
```

- **理由**：建立与 18A §5.2 的可复算一一对应；固定三值。
- **oracle**：`Select-String checklist.md -Pattern 'CP5 ↔ `18A §5.2` 逐条对应'` 命中；六对映射齐；`CP5 = \`未闭合\`` 命中。

---

### P-R2-11 · `checklist.md` · §10.8 交接状态

- **旧片段（引文）**：

```markdown
- **(2) 交接状态**：**FC19–FC29 三值全部 `未闭合`；WP7–WP14 `未闭合`；CP4 `未闭合`；GN-004 T1'/R3 已过、**R4 未执行**；V1.1 待人类裁决** · 三值 = **未闭合**。
- **(3) 最终结果**：新增 FC19–FC29 → WP7–WP14 映射 + 双向覆盖 + CP4 + 双通道 + 证据落点；未闭合项 = **实现未开始、R4 未执行、迁移未实施**；接续入口 = `15_GN004_READINESS.md` → `topology §十七` → `tasks §九 T7.1`。
```

- **新片段（完整可粘贴）**：

```markdown
- **(2) 交接状态**：**FC19–FC29 三值全部 `未闭合`；WP7–WP14 `未闭合`；CP4/CP5 `未闭合`；GN-004 T1'/R3 已过、**R4 未执行**；V1.1 待人类裁决** · 三值 = **未闭合**。
- **(3) 最终结果**：新增 FC19–FC29 → WP7–WP14 映射 + 双向覆盖 + CP4/CP5 + 双通道 + 证据落点；未闭合项 = **实现未开始、R4 未执行、迁移未实施、FC27 五项未实测**；接续入口 = `15_GN004_READINESS.md` → `topology §十七` → `tasks §九 T7.1 / T7.14`。
```

- **理由**：交接状态同步 CP5；不宣称闭合。
- **oracle**：`Select-String checklist.md -Pattern 'CP4/CP5'` 命中 ≥2；`grep 'FC27 五项未实测'` 命中。

---

## 四、与 `18A §5.2` 的六条对应（供 GL 核对）

| `18A §5.2` | 内容 | CP5 |
|---|---|---|
| 1 | FC27-A..E 五项证据 `pass` | CP5① |
| 2 | FC19–FC26 机制证据齐（前提，不替代） | CP5② |
| 3 | `19` 预注册可复算 | CP5③ |
| 4 | `20` 可执行（A-ANTI/B-ANTI 入 runner；红先证/自检） | CP5④（R2 收紧：YAML + runner 注册） |
| 5 | GN-004 复审无 HARD | CP5⑤（R2 明确 R4） |
| 6 | 人类 `[V]` | CP5⑥ |

> 说明：本 fragment **不改 18A**；CP5 以更严格的 R2 口径落实 18A 第 4/5 条（`planned_not_in_runner` 不再可替代；GN-004 明确 R4）。若 GL 要同步 18A 措辞，按本表回填即可，不影响 CP5 的六条合取。

---

## 五、未判定项 / 边界

| # | 项 | 状态 | 处置 |
|---|---|---|---|
| U-R2-1 | `06 §B.5.3` 尚未含 `retention_policy` | 未同步 | GL 按 `12 §3.3` + `06 §U.3` 同步；未同步前以 `12 §3.3` 为准 |
| U-R2-2 | `retention_policy` 默认值的 opencode 侧 | 未定 | opencode adapter 按宿主/配置注入；不在本 patch 冻结 |
| U-R2-3 | `20` YAML/runner 注册 | 未执行（H-R1 由其他叶处理） | CP5④ 要求执行后才可闭合；当前 CP5 = `未闭合` |
| U-R2-4 | `19` 可复算 | 未验证 | CP5③ 要求；本 fragment 不代跑 |
| U-R2-5 | FC27 RTO/SA/稀疏/事件/五时点 | `[未实测]` | T7.14 执行期补；不得以本 patch 宣称闭合 |
| U-R2-6 | GN-004 R4 | 未执行 | CP5⑤ = 未满足；本文件不代裁决 |
| U-R2-7 | 人类 `[V]` | 未执行 | CP5⑥ = 未满足 |

> **声明**：本 fragment 只给 patch 与 oracle；**未改 `tasks`/`12`/`06`/`checklist` 本体**；**未跑产品测试/benchmark**；**FC27 = 未闭合；RTO/SA = `[未实测]`**；**不宣称闭合 / HARD=0**；不代 GN-004 R4；不代人类 `[V]`。
