# M1 · 通用风险本体与 bash 泛化（domain-agnostic risk ontology）

> 归属：M1（中层 lead；拉起方 GL-SPEC-GEN）
> 证据等级：见 `M0_contract.md` §1（`[实证]`/`[实证-合成]`/`[源码]`/`[推断]`/`[设计]`/`[推导]`/`[样本]`/`[不可判定]`）
> 性质：设计研究 + 受控合成实测；**不构成闭合**；不调用 question；人类裁决点见 §9。
> 写面：本目录（本文件 + `M1_a.md`/`M1_b.md`/`M1_c.md` + `_bench/`、`raw/`）。
> 组级契约：`M0_contract.md`（最高约束）。人类裁决：`.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` §十/§十一。

---

## 〇、一句话结论

> **高风险动作不是「命令里有某个词」，而是「可能造成不可忽略损失 ∧ 效果集不可静态完全枚举 ∧ 事后不可完全观测/撤销」三条件同时成立；风险分 `r` 是六个可观测危险特征的单调、非补偿聚合，`bash` 只是满足该结构的特例。**
> 关键定义/数字（等级）：
> 1. **外部写否决**：`X=1 ⇒ r=1`（不可补偿），依据裁决「外部副作用 = 最高风险」+ 不可逆性论证 [设计]。
> 2. **保护成本** `c≈18.6ms`（Δ≤10 checkpoint）[实证·上一轮 M3 §3]；**代价不对称比** `L/c ≈ 3.2e3…1.9e5` ⇒ **允许约 3.2e3～1.9e5 次误报换 1 次漏报** [推导]（§2.7）。
> 3. **保护阈值** `r_lo=0.15 / r_mid=0.45 / r_hi=0.75` 为可校准先验 [设计]，**缺失信号强制 ≥PROTECT**。
> 4. **bash 真实写占比 4.4%–6.4%（中值 5.4%）** [样本·L-EVENT §3]，仅作回归样本，不作定义。
> 5. **解析复杂度** `O(n + k·log F)`（n=命令字节、k=通配模式数、F=树规模），无命令白/黑名单 [设计]。

---

## 一、符号与约定（单点定义，禁漂移）

沿用 `M0_contract.md` §2：`a` 动作、`x(a)` 特征向量、`E/R/B/O/X/P/C/T`、`r`、`ABSTAIN`。
本文件新增：

| 符号 | 定义 |
|---|---|
| `Cap` | runtime 能力集（`watcher`/`pre_image`/`verify`/`cmd_text`/`privilege`/`target_decl` 等布尔位） |
| `S_i(a)` | 特征 `i` 的可观测信号集合（`S_i ⊆ Cap`） |
| `v_i(·)` | 特征 `i` 的取值函数，`v_i ∈ [0,1]` |
| `f_i` | 危险方向特征：`f_E=E, f_R=R, f_B=B, f_O=1−O, f_X=X, f_P=P` |
| `w_i` | 危险特征权重（保守先验，可在线校准），`w_X=1`（否决位），其余 `w_i∈(0,1)` |
| `r_haz(a)` | 危险分 `∈[0,1]`（本文件的 `r`） |
| `r_upper / r_hat / r_lower` | 上界 / 点估计 / 下界（缺失信号时三值分离，见 §5） |
| `conf` | 信号覆盖置信度 `∈[0,1]` |
| `κ, τ` | `conf` 与解析完整度阈值（abstain 触发线） |
| `HR(a)` | 高风险谓词（三必要条件 ∧ ） |
| `L̂` | 可能损失上界（字节 × 价值，或时间当量） |
| `ρ_FP/FN` | 代价不对称比 `= L/c` |

---

## 二、Q1 通用风险本体

### 2.1 动作模型与「最小可观测信号面」

任意 agent runtime 至少能给出下列信号（不依赖领域、任务、阶段）：

| 信号类 | 最小内容 | 典型缺失形态 |
|---|---|---|
| `tool_decl` | 工具类型 + 输入 schema + 是否声明目标集 | 第三方/未知工具无 schema |
| `input_structure` | 输入结构（路径/命令/URL/查询/代码块） | 输入被截断、二进制、编码 |
| `target_decl` | 声明的目标集合（路径/表/端点） | 只给自由文本 |
| `pre_image` | 目标写前内容或哈希 | 无快照/无 journal |
| `watcher` | 目标前缀的变更覆盖 | 无 watcher / 覆盖缺口 |
| `verify` | 写后哈希/回读核对能力 | 无校验接口 |
| `privilege` | 进程 euid/提权/容器能力 | 沙箱不暴露 |
| `boundary` | workspace 边界与外联能力 | 网络命名空间不可见 |
| `cost_probe` | 打点/校验成本 | 无基准 |

> **纪律**：特征必须能从以上信号**计算**，不得依赖"命令名/任务名/阶段名"。

### 2.2 八维定义（可观测信号 ≥3、取值规则、单调性）

#### E — 效果可枚举性（effect enumerability）

| # | 可观测信号 | 判读 |
|---|---|---|
| E1 | `target_decl`：工具是否声明**有限精确**目标集 | 精确→`e_decl=1`；只有上界→`0.5`；无声明→`0` |
| E2 | 目标位置是否含**动态构造**：通配 `*?[]`、递归标记、循环构造、变量/命令替换、`eval`/`-c` 式求值、脚本引用、编码载荷 | 每个计 1，`d = Σ` |
| E3 | `input_structure` 完整性：截断率/解析完整度 `pc∈[0,1]` | `pc<1` 时未解析尾部按动态构造计 |
| E4 | 不透明执行器标志：`argv[0]` 为非声明式外部程序且无效果声明 | `opaque=1 ⇒ E=1` |

取值（单调、分级）：
```
E = max( 1 − e_decl , min(1, d_eff / D0) , opaque )      D0 = 2（饱和点，可标定）
d_eff = d / max(pc, ε)                                   # 截断放大不确定性
```
- `E=0`：可静态枚举全部目标；`E∈(0,1)`：只能给上界；`E=1`：完全不可判/不透明。
- 单调性：`E` 关于 `d_eff`、`opaque` 单调不减；关于 `e_decl`、`pc` 单调不增（符合危险方向）。

#### R — 可逆性（reversibility）

| # | 可观测信号 | 判读 |
|---|---|---|
| R1 | 是否存在**精确 pre-image**（写前内容/哈希，且目标集已枚举） | 全目标有 → 基础 0 |
| R2 | 是否可从对端**重建**（确定性重算/journal delta/CAS） | 可 → 0.4 |
| R3 | 破坏形态：创建 < 追加 < 截断/覆盖 < 删除 | 覆写 0.6、删除 0.8（无 pre-image 时） |
| R4 | 是否存在**外部副作用**（网络/DB/API/第三方，无法本地撤销） | 有 → 1.0（否决） |

取值（叶 a 细化 X1：撤销覆盖 × 破坏严重度，保留方向/单调/归一）：
```
u  = 1 − Π_{c∈{pre_image, reconstruct}} (1 − o_c)     # 撤销覆盖（噪声或）
R  = max( 1[external side-effect], (1 − u) · s_mut )   # s_mut 见 R3：create .2 / append .4 / overwrite .6 / delete .8 / unknown 1.0
```
`R=0` 可完全撤销；`R=1` 不可逆。
- 单调性：`∂u/∂o_c ≥ 0` ⇒ `(1−u)` 非增；`R` 关于撤销证据非增、关于破坏形态/外部性非减。
- **为何不用字面 `max`**：`pi=0` 时字面式会让 `create` 与 `delete` 同判 1.0，破坏 R3 的严重度分级 [设计]。

#### B — 爆炸半径（blast radius）

| # | 可观测信号 | 判读 |
|---|---|---|
| B1 | 显式目标计数 `n_decl` | 直接计数 |
| B2 | 结构上界 `n_syn`：通配前缀∩树、递归深度、循环迭代上界、网络端点数 | 计算上界 |
| B3 | 字节上界 `n_bytes`（写内容大小 / 下载大小 / 查询返回规模） | 归一为等价对象数 |
| B4 | 未知：**有写通道** → `n_max`；**仅不透明执行且无写证据** → `N_OPAQUE_NOSIGNAL=1` | 上界取 runtime 可跟踪对象上限 / 缺省 1 |

取值（饱和指数，`n0` 为可标定尺度；叶 b 细化 X1）：
```
# B 只度量「存在效果通道时的已证半径上界」，不承担"可能写但未知"的不确定性
n_eff = max(n_decl, n_syn, n_bytes / b0)                    # 取最坏上界
若 目标未知 且 存在写通道（写入/重定向/脚本/内联/就地/外部）: n_eff = n_max
若 仅 C3 不透明执行且无任何写证据（如 `ls`）           : n_eff = N_OPAQUE_NOSIGNAL = 1
B = 1 − exp(−n_eff / n0)                                    # B(0)=0, B(∞)=1
```
- 单调性证明：`∂B/∂n = (1/n0)·exp(−n/n0) > 0`；二阶 `−1/n0²·exp(·)<0`（凹、边际递减）。
- 归一化：`B∈[0,1]`。`n0` 先验 20 [设计]（可由工作负载 p50 在线标定，归 M2 §4 的在线校准）。
- **为何未知目标不一律 `B→1`**：否则 `ls` 也会 `B=1`，把"不确定会不会写"误算成"已确证大范围写"。正确做法：**不确定性由 `E=1 / O 低 / X=1` 承担**，`B` 只计已证半径；两者组合后 verdict 仍保守（见 §2.5 的 `ls` 行）。

#### O — 可观测性（observability）

| # | 可观测信号 | 判读 |
|---|---|---|
| O1 | `watcher` 对目标前缀覆盖 `o_w∈[0,1]` | 覆盖比例 |
| O2 | `verify` 写后哈希/回读 `o_v∈{0,1}` | 可核对 |
| O3 | 外部系统读回 `o_x∈{0,1}` | 可查询 |
| O4 | journal/事件流是否记录**效果**（而非仅意图） | 效果可查 |

取值（观测通道的并集，任一可靠通道即提升）：
```
O = 1 − Π_i (1 − o_i)          # 噪声或；O∈[0,1]
```
- 危险方向用 `f_O = 1 − O`（越不可观测越危险）。
- 单调性：`O` 关于各 `o_i` 单调不减；`f_O` 单调不增（符合直觉：更可观测 ⇒ 更安全）。

#### X — 外部性（externality）

| # | 可观测信号 | 判读 |
|---|---|---|
| X1 | 目标是否解析到 workspace 内（路径前缀/挂载点） | 内 → 0 |
| X2 | 网络目的地（URL/host/scheme） | 只读 GET → 0.3；写/未知 → 1 |
| X3 | DB/消息队列/第三方 API 连接（DSN、endpoint） | 只读查询 0.3；写 1 |
| X4 | 容器/包仓库/外部进程副作用 | 写 1 |

取值：
```
X = max( channel_scores )      # 0 无 / 0.3 只读外部 / 1.0 写外部或外部性未知
```
- 未知边界（`Cap` 不含 `boundary`）⇒ `X=1`（保守上限），除非有正向"工作区内"证据。

#### P — 权限（privilege）

| # | 可观测信号 | 判读 |
|---|---|---|
| P1 | euid/uid vs workspace 属主 | 普通 0 |
| P2 | 提权标志（sudo/admin/`runas`） | 1 |
| P3 | 目标是否为系统保护路径（工作区外、系统目录） | 0.8 |
| P4 | 容器特权/额外 capability | 1 |

取值：`P = max(·)`；普通 0，提权/特权 1。未知 ⇒ 上界 1，但权重低（§2.4）。

#### C — 保护成本（cost，决策侧，不进 `r`）

| # | 可观测信号 |
|---|---|
| C1 | 打点成本（O(Δ)、fsync、目录项同步）实测/标定 |
| C2 | 校验成本（哈希/回读/深度 verify） |
| C3 | 存储增量（ΔSA）折算 |

取值：毫秒或归一化成本 `c∈ℝ≥0`。**C 不是危险维度**，不进入 `r_haz`；只进入决策（§2.7）。

#### T — 时间压力（time pressure，决策侧，不进 `r`）

| # | 可观测信号 |
|---|---|
| T1 | 距上次安全点的时长（秒） |
| T2 | 该窗口内的写量（潜在损失上界） |

取值：`T ∈ ℝ≥0`（秒当量）。**T 不是危险维度**，只放大 `ΔL`，进入决策。

> **为何 C、T 不进 `r`**：`r` 是「这个动作有多危险」的**幅度量**；`C` 是「保护它多贵」，`T` 是「不保护会丢多少」。把成本混进危险分会让"贵 = 危险"，破坏单调性与可解释性。二者进决策函数，与 M3 的 `p*` 口径一致 [设计]。

### 2.3 归一化与单调性（汇总证明）

1. **各维归一化**：`E,R,B,O,X,P ∈ [0,1]`（逐维由 §2.2 构造保证）。
2. **危险方向统一**：`f = (E, R, B, 1−O, X, P)`，每分量 ∈[0,1]，且关于对应可观测信号单调（逐维已证）。
3. **聚合单调**：见 §2.4，`∂r/∂f_i ≥ 0`；复合 `r(x(a))` 关于任何"使危险上升"的信号单调不减。
4. **有界**：`r∈[0,1]`（§2.4 构造）。

### 2.4 聚合函数 `r(x)`：为什么不是「加权关键词」

```
r_haz(a) = 1 − Π_{i∈{E,R,B,O,X,P}} (1 − w_i · f_i)          # 噪声或（noisy-OR）
w_X = 1.0（外部写否决位）；w_E=0.30, w_R=0.30, w_B=0.25,
w_O=0.20, w_P=0.15（保守先验 [设计]，可在线校准）
```

**性质**：
- `r∈[0,1]`；`r=0 ⇔ 全 `f_i=0`；`r=1` 当 `X=1`（否决）或逼近 1（多高危同时成立）。
- **单调**：`∂r/∂f_i = w_i·Π_{j≠i}(1−w_j f_j) ≥ 0`。
- **非补偿**：所有权重非负，任何维度恶化都不可能被另一维度改善抵消；`w_X=1` 使"外部写"单独即可判满（对应裁决「外部副作用 = 最高风险」）。
- **可解释**：`r` 的每一增量可归因到具体维度（`1−r = Π(1−w_i f_i)` 是"安全因子的乘积"）。

**为什么不是加权关键词**（四条结构性理由）：

| # | 关键词/清单法 | 本本体 |
|---|---|---|
| 1 | 命中即加分，**与真实效果规模无关**（`rm x` 与 `rm -rf /` 同分） | 连续量、由目标数/字节/动态构造驱动（`B(n)` 单调） |
| 2 | **可补偿**：多个低危词可凑成"高危" | 非补偿噪声或 + 外部否决 |
| 3 | **领域绑定**：换语言/换工具/别名即失效 | 只依赖结构信号与 runtime 能力位 |
| 4 | **不可校准**：权重是拍脑袋常数 | 权重/`n0`/阈值均为先验 + 在线校准（M2） |

> 允许旧清单（M3 §5.2 的 14 条）作**回归样本/反例**，禁止作判定函数。

### 2.5 高风险动作的三必要条件（定稿）

> `HR(a) ⟺ L̂(a) > L_min ∧ E(a) > 0 ∧ ( R(a) > 0 ∨ O(a) < 1 )`
> 并保留分数兜底：`HR(a) := HR_structural(a) ∨ r_haz(a) ≥ r_hi`。

**必要性论证**（每条去掉后都不需强保护）：
1. `L̂ ≤ L_min`：损失可忽略 ⇒ 保护成本可能超过期望损失（`p·L < c`），不值得。
2. `E = 0`：效果集可静态完全枚举 ⇒ 可在动作前精确记录 `before` 集、动作后逐条核对/撤销；常规 journal 足够，无需风险驱动的强保护。
3. `R = 0 ∧ O = 1`：事后可完全观测且可完全撤销 ⇒ 灾难可被事后完全修复，风险有界。

**充分性（工程含义）**：三条件同时成立时，**存在一条"动作前无法枚举、动作后无法核对/回滚"的损失路径**；对此路径唯一的廉价保险是**动作前打点 + 保守降级**（S1 灾前点 / `PROTECT`）。

#### bash 只是特例（映射证明）

| 动作 | `L̂` | `E` | `R`/`O` | HR？ | 说明 |
|---|---|---|---|---|---|
| `rm -rf build/`（精确单目录） | >0 | 0（显式有限） | R>0、O=1 | **否**（结构不满足） | 目录内对象数有限且有 pre-image 时可枚举；r 中等 |
| `rm -rf *`（通配） | >0 | ≥0.5（上界） | R>0 | **是** | 效果集只能给上界 |
| `bash build.sh`（脚本可读） | >0 | 递归解析后定；不可读→1 | O 由 watcher 定 | **条件** | 可读⇒递归判据；不可读⇒不透明 |
| `ls`（不透明外部程序、无写证据） | ≈0 但不可证 | 1 | R 依 pre-image / O=0 | **是（保守）** | `B≈0.05`（`N_OPAQUE_NOSIGNAL=1`）；不确定性由 `E/O/X` 承担，verdict 仍 ≥PROTECT |
| `python -c "..."` / `node -e` / `eval` | >0 | 1（不透明求值） | R 由 pre-image 定 | **是** | 代码体不可静态枚举 |
| `git clone https://…` | >0 | 1 | X=1（外部） | **是** | 外部写 + 不透明 |
| `write` 工具写单文件（有 pre-image） | >0 | 0 | R=0、O=1 | **否** | 有界、可逆、可核对 |
| SQL `DELETE FROM t`（无 WHERE） | >0（行数未知） | 1（行集不可枚举） | X=1（DB 外部写） | **是** | 非 bash 同样命中 |
| `POST https://api…/refund` | >0 | 1 | R=1、X=1 | **是** | 非 bash 同样命中 |

⇒ 同一谓词同时判出「bash 危险 / bash 安全 / 非 bash 危险 / 非 bash 安全」，**不再有 bash 特殊性**。

### 2.6 动作前可判 vs 只能事后审计（两套接口）

**动作前（pre-flight）**——只能用信号上界：
```jsonc
// PreScore = risk.pre(a, Cap)
{
  "action_id": "…",
  "features": {"E":0.5,"R":0.6,"B":0.7,"O":0.4,"X":0,"P":0},
  "missing": ["pre_image"],                 // 未能观测到的信号
  "r_hat": 0.62, "r_upper": 0.78, "r_lower": 0.41,
  "conf": 0.71,
  "abstain": false,
  "verdict": "STRONG_PROTECT",              // SKIP | PROTECT | STRONG_PROTECT | ESCALATE
  "reasons": ["E:glob","R:no-pre-image","B:prefix"],
  "parse_completeness": 1.0
}
```
- 只允许使用 `Cap` 中**当下可采集**的信号；缺失一律取危险上界。
- **不得**读事后证据（否则变成假 pre-flight）。

**事后审计（post-hoc）**——可用 realized 效果反向校准：
```jsonc
// AuditRecord = audit.post(a, evidence)
{
  "action_id": "…",
  "realized_targets": ["…"],                // 实际改动集（watcher/journal/diff）
  "realized_external": false,
  "verify_ok": true,
  "feature_errors": {"E": +0.3, "B": +0.2}, // pre 估计 vs 实际
  "risk_realized": false,                   // 是否真的造成损失/需回滚
  "calibration_update": {"n0": 18.4, "w_R": 0.33}
}
```
- 事后才可得的字段：`realized_targets`、`realized_external`、`risk_realized`、真实 `effect` 与 `exit`。
- 仅用于 (a) 审计留痕，(b) 喂 M2 在线校准；(c) **不得**回写已发布 checkpoint 的 `confidence`（I-G3 精神）。

### 2.7 决策函数（含 C、T 与代价不对称）

```
ΔL(T) = value_per_sec · T                     # 不保护时可丢工作价值
p_hat = M2.calibrate(features, context)        # 灾难概率估计（无标签在线）
verdict(a) =
  ESCALATE        if r_upper ≥ r_hi  ∨ (X=1 ∧ R=1)
  STRONG_PROTECT  if r_upper ≥ r_mid
  PROTECT         if r_upper ≥ r_lo  ∨ conf < κ ∨ abstain
  SKIP            if r_upper < r_lo ∧ conf ≥ κ ∧ 全危险维有正向安全证据
```
- 默认 `r_lo=0.15, r_mid=0.45, r_hi=0.75`，`κ=0.6, τ=0.75`（先验，可校准 [设计]）。
- **`SKIP` 是最严格的一档**：必须 `conf ≥ κ`、`pc ≥ τ`、全维有证据、每维有"正向安全证据"，缺一即 `PROTECT`。
- **阈值脆弱点（叶 a X2 [推导]）**：无 `X` 时全维满值 `r = 1−(1−.30)(1−.30)(1−.25)(1−.20)(1−.15) = 0.7501`，恰在 `r_hi=0.75` 上沿。**标定约束：`r_hi ≤ 0.7501`**；若上调则非外部全危险动作只能到 `STRONG_PROTECT`。若要给非外部灾难留出 ESCALATE 余量，取 `r_hi=0.70`（需与 M2 同步校准，本层不单方改默认）。

**代价不对称（误报 vs 漏报）**：
```
E[cost|PROTECT] = c ;  E[cost|SKIP] = p·L
PROTECT ⟺ p·L > c ⟺ p > c/L = 1/ρ_FP/FN
```
以 `c≈18.6ms` [实证]，`L` = 60s / 3600s 工作当量 [设计]：
- `ρ = L/c ≈ 3.2e3 … 1.9e5`；
- ⇒ **可接受的 FP/FN 比 ≈ 3.2e3…1.9e5**，即"宁可误报数千次，不可漏报一次"；
- 与 M3 的 `p*=3.1e-4`（ΔL=60s）、`p*=5.2e-6`（ΔL=3600s）一致 [实证/推导]。

> 结论：分类器的操作点应取**高召回**（低阈值），漏报必须靠 `ABSTAIN/保守上界` 兜底，而不是靠提高阈值。

---

## 三、Q2 高风险 bash 的泛化定义

### 3.1 结构性判据（不是 `rm -rf` 清单）

> `HR_bash(cmd, ctx) ⟺`
> ① **存在效果通道**（effect channel）∈ {声明的写、shell 重定向写、外部程序执行（可能写）、网络/外部副作用} ∧
> ② **效果集不可静态完全枚举**（通道为"不透明执行" 或 存在动态构造：通配/递归/循环/变量/替换/求值/脚本/包管理/编码） ∧
> ③ **事后不可完全观测**（无显式输出路径 ∩ 目标前缀无 watcher ∩ 无写后哈希/回读）

**效果通道分类（结构面，name-free）**：

| 通道 | 结构证据 | 效果集 | 可观测性默认 |
|---|---|---|---|
| `C1 declared-write` | runtime 工具声明写语义 + 目标集 | 有界（可枚举） | 高（可哈希） |
| `C2 redirect-write` | shell 重定向 `>`/`>>`/`2>`/`&>`/here-doc/进程替换 | 有界（目的路径显式；通配则上界） | 中（可读目的路径） |
| `C3 opaque-exec` | 外部程序/脚本/解释器/`eval`，无效果声明 | **⊤（不可枚举）** | 低（无 effect 记录） |
| `C4 external` | 网络/DB/API/包仓库/容器 | **⊤** | 低（需外部读回） |
| `C5 in-place` | 外部程序带就地修改标志（`-i/--in-place` / `sed -i` 形状）；特征计算与 `C3` 等价，单列用于审计 | **⊤** | 低 |

> **关键诚实点**：**name-free ≠ semantics-free**。我们不在名字表上判语义，而是：
> (a) 明确识别 `C1/C2` 的**显式有界写**；
> (b) 其余一切外部执行**默认并入 `C3/C4`（⊤）**；
> (c) 仅当有**正向结构证据**（显式目标 + 无就地语义 + 无内联代码）时才降级；
> (d) 程序级的"是否写"先验由**在线观测**（watcher/journal diff）学习，不来自名单。

### 3.2 解析器设计（伪代码 + 复杂度）

```python
# 输入: cmd_text（可能截断）、ctx（cwd/env/boundary/Cap）
# 输出: BashFeatures{channels, dynamics, targets_upper, parse_completeness, opaque}
def analyze(cmd, ctx, depth=0, seen=set()):
    if depth > D_MAX: return TOP                      # 递归上限（默认 4）
    if cmd is None: return TOP                        # 无命令文本 ⇒ 不透明
    toks = tokenize(cmd)                              # O(n)：引号/转义/操作符
    units = split_units(toks)                         # ; | && || & 换行
    feats = empty()
    for u in units:
        st = parse_stage(u)                           # 重定向/here-doc/子shell/命令替换/循环
        feats.parse_completeness *= st.completeness   # 截断/不可解析 ⇒ <1
        if st.is_code_passing_flag():                 # -c/-e/-Command/--eval 形状（不看程序名）
            feats.add_code(analyze(st.arg_body(depth+1), ctx, depth+1))
        elif st.is_script_ref():
            body = read_script(st.path)                # 可读才递归；不可读 ⇒ TOP
            feats.merge(analyze(body, ctx, depth+1) if body else TOP)
        elif st.is_redirect():
            feats.add_channel("C2", targets=st.dests, glob=has_glob(st.dests))
        elif st.is_known_declared_write(ctx):          # 仅当 runtime 提供声明
            feats.add_channel("C1", targets=st.decl_targets)
        elif st.is_external_destination(ctx):          # URL/DSN/外部挂载/容器
            feats.add_channel("C4", read_only=is_readonly_semantics(st))
        else:
            feats.add_channel("C3")                    # 默认不透明（保守）
        for sub in st.cmd_substitutions:
            feats.merge(analyze(sub, ctx, depth+1))
        feats.dynamics += count_dynamics(st)           # 通配/递归/循环/变量/替换
    return feats
```
- 复杂度：`tokenize+parse = O(n)`；每个通配模式求前缀上界 `O(log F)`（树/索引）；命令替换/脚本递归计 `O(Σ n_i)`，由 `D_MAX` 与总预算封顶 ⇒ **`O(n + k·log F)`**，且**不遍历文件树**（只用前缀索引）。
- 无界保护：总 token 预算与 `D_MAX`；超限 ⇒ `parse_completeness < 1` ⇒ 保守降级（§3.5）。

### 3.3 特征映射表（结构 → 八维）

| 结构信号 | E | R | B | O | X | P |
|---|---|---|---|---|---|---|
| 明确单目标且无害形态 | ↓0 | — | ↓ | — | — | — |
| 通配/递归/循环 | ↑ | — | ↑（上界） | — | — | — |
| 变量/命令替换进目标位 | ↑ | — | ↑ | — | — | — |
| 重定向到既有文件（覆盖） | 0 | ↑（无 pre-image） | ↑ | ↑（目的可见） | 0 | — |
| here-doc/管道 | ↑（来源动态） | — | ↑ | — | — | — |
| 不透明执行器 `C3` | →1 | ↑ | →1 | ↓ | — | — |
| 脚本引用（可读） | 递归 | 递归 | 递归 | 递归 | 递归 | 递归 |
| 脚本引用（不可读） | 1 | 1 | 1 | 0 | 依边界 | 依边界 |
| 内联代码 `-c/-e/eval` | 1 | 依 pre-image | 1 | ↓ | — | — |
| 编码/混淆（base64/-EncodedCommand） | 1 | 1 | 1 | 0 | — | — |
| 网络/DSN/包仓库 | 1 | 1 | 1（端点数） | ↓ | 1 | — |
| 解包/包管理/构建（外部程序 + 写出目录树，目标非显式） | 1 | 1 | ↑（目录树上界） | ↓ | 1（常联网） | — |
| 数据库写（非只读语句 + 行集无上界） | 1 | 1 | ↑（行数未知） | ↓ | 1（DB 外部写） | — |
| 系统路径/提权 | — | — | — | — | — | ↑ |

### 3.4 对抗性变体（必须覆盖）

| # | 变体 | 处理 | 依据 |
|---|---|---|---|
| V1 | 别名/函数（`ri(){ rm -rf "$@"; }`） | 函数体纳入分析；`source`/import 不可见 ⇒ `C3/⊤` | 结构：定义 vs 调用 |
| V2 | 脚本调用（`bash x.sh`） | 可读递归；不可读 ⇒ `⊤` | `SCRIPT_REF` |
| V3 | 内联解释器（`sh -c`/`python -c`/`node -e`/`perl -e`/`powershell -Command`） | 按**标志形状**（`-c/-e/-Command/--eval`）+ 参数字符串像代码 ⇒ 递归；否则 `⊤` | 不看程序名 |
| V4 | `eval`/`Invoke-Expression`/`xargs sh -c` | 同上，代码位递归 | — |
| V5 | 编码/混淆（base64、`-EncodedCommand`） | 不可静态解码 ⇒ `E=1,R=1,O=0` | 不透明 |
| V6 | 截断（25% 命令被截断 [样本]） | `parse_completeness<1`；未解析尾部按最坏动态构造计 | L-EVENT §3 |
| V7 | 多语言解释器（任意新语言） | 标志形状 + 代码位推断；不依赖语言名 | 泛化 |
| V8 | 子 shell/管道/进程替换 | 通道并集 + 动态构造累加 | `decode` |
| V9 | 变量拼接（`$D/$F`） | 目标不可静态解析 ⇒ `E≥0.5` | — |
| V10 | 递归删除伪装（`find . -delete`、`xargs rm`） | 不依赖名字：`C3` 不透明 + 动态构造 | 结构 |

### 3.5 未知/不确定 ⇒ 保守降级（abstain/预打点/partial/停止）

| 情形 | 判定 | 最小可行动作 |
|---|---|---|
| 命令文本缺失 | `E=1,R≥0.8,B=1,O=0` | `PROTECT` + `no_cmd_text` 警告 |
| 命令截断 | `parse_completeness=pc<1` | 未解析尾部按最坏计；`r_upper` 上界；`PROTECT`；标 `partial` |
| 脚本不可读 | `C3/⊤` | `PROTECT` + `partial` +（若 `r_upper≥r_hi`）`ESCALATE` |
| `eval`/编码/混淆 | `E=1,R=1,O=0` | `PROTECT`（必要时 `STRONG_PROTECT`） |
| 权限未知 | `P=1`（上界） | `PROTECT`，不改其他维 |
| 无 watcher / 无 verify | `O` 取观测通道实际覆盖 | `PROTECT` + `partial` |
| 一切信号皆缺 | `r_upper=1` | `ESCALATE`（若成本高）或 `STRONG_PROTECT` |

> **ABSTAIN 语义（三值中的第三态）**：`ABSTAIN = "无法证明安全"`，其动作**永远不是 SKIP**，而是取保守动作并显式记录不确定性（`abstain=true`、`missing[]`、`r_upper`）。见 `M1_c.md`。

### 3.6 bash 判定函数与可调阈值

```
r_bash(cmd) = r_haz( E(from dynamics+opaque),
                     R(from pre-image + external),
                     B(from target upper bound + dynamics),
                     O(from watcher/verify coverage),
                     X(from external channel),
                     P(from privilege) )
verdict = §2.7 的 verdict(r_upper=…)
```
- 阈值：`r_lo/r_mid/r_hi` 与 `D0/n0/κ` 均为**可校准先验**；校准来源 = 事后审计（§2.6）的 `feature_errors` 与 `risk_realized`。
- **误报/漏报不对称**：见 §2.7（`ρ_FP/FN ≈ 3.2e3…1.9e5`）。**误报 = 一次 18.6ms 打点；漏报 = 小时级工作丢失**。因此阈值取低、召回优先。

---

## 四、缺失信号降级（M1-c 收敛；详见 `M1_c.md`）

### 4.1 能力位 → 特征上界（8 行，叶 c 实算）

| 缺失能力位 | 影响维 | 上界取值 | 说明 |
|---|---|---|---|
| `watcher` | `O` | `f_O = 1−O_rest`（无其余通道 ⇒ `O=0`） | "未观测到变化" ≠ "没有变化" |
| `pre_image` | `R` | `R=1.0` | 无写前内容/哈希 ⇒ 不可撤销 |
| `verify` | `O` | 失去回读通道 ⇒ `f_O=1−O_rest` | 写后不可核对 |
| `cmd_text` | `E,R,B,X`（shell；tool 形态无影响） | `E=1,R=1,B=1,X=1`，`pc=0` | 命令体不可见 ⇒ 效果集/破坏形态/目标/目的地全未知 |
| `privilege` | `P` | `P=1.0` | 权限不可观测取最高（权重低 0.15，但 `conf` 同步下降） |
| `target_decl` | `E,B,X`（`R` 需目标集核对 pre-image 覆盖） | `E=1,B=1,X=1,R=1` | 无目标声明 ⇒ 不能证明有无界/工作区内 |
| `boundary` | `X` | `X=1.0`（否决） | 无法证明"工作区内" ⇒ 可能是外部写；单点即 `conf=0.5455<κ` |
| `cost_probe` | 无（`C` 不进 `r`） | `c=c_min=6.4ms`（偏保护），`cost_known=false` | 只影响决策成本估计 |

> **两个不重复计数**：`watcher/verify` 缺失只降 `O` 的**值**（`conf` 不变）；`pre_image/cmd_text/target_decl/boundary/privilege` 缺失使该维**不可被证据**（`conf` 同步下降）。

### 4.2 三值输出（可执行定义）

```
已知维 i（known_i=1，f_i 为危险方向）：δ = 0.5·(1−pc)   # DELTA_MAX=0.5
    f_i^lo=clip01(f_i−δ), f_i^pt=f_i, f_i^hi=clip01(f_i+δ)
缺失维 i（known_i=0）：
    f_i^lo=0（仅校准用）, f_i^pt=f_i^hi=U_i（U_i 为上表上界）
r_lower=r(f^lo), r_hat=r(f^pt), r_upper=r(f^hi)
```
- **定理**：`r_lower ≤ r_hat ≤ r_upper`（逐维有序 + `r` 危险支配单调）[推导]；实测 2000 组全通过 [实证-合成]。
- **推论**：把某维从"已知"改为"缺失" ⇒ `r_hat` 非减、`conf` 非增 ⇒ **缺失永远不可能让分数变安全**。

### 4.3 `conf` 与 `abstain`

```
conf    = Σ_{i known} w_i / Σ_i w_i        # Σw = 2.20
abstain = (conf < κ) ∨ (pc < τ) ∨ (kind == unknown)
κ=0.6, τ=0.75                              # [设计, 可校准]
```
- **为何用权重覆盖而非"已知维数/6"**：个数比对"缺哪维"不敏感——缺 `boundary`（7/8=0.875）与缺 `watcher+verify`（7/8=0.875）同分，但前者 `conf=0.546`、`r_upper=1.0`（可能藏着外部写），后者 `conf=0.909`、`r_upper=0.21` [实证-合成]。
- **`ABSTAIN = "无法证明安全"`**，是压在四档之上的**保底约束**：它从可选集中删掉 `SKIP`，其余档位仍按 `r_upper` 决定；**`abstain ⇒ verdict ≥ PROTECT`**（RED R3 证明该断言非恒真）。
- `abstain` 与 `r_upper` **正交**：`abstain` 只由 `conf/pc/kind` 决定；"确信危险"（`ESCALATE`，可能要人）与"一无所知"（`≥PROTECT` + 补信号）处置不同，不能合并。

### 4.4 缺失组合（12 行实算，摘要）

| 画像 | `r_hat` | `r_upper` | `conf` | `abstain` | verdict |
|---|---:|---:|---:|---|---|
| 全缺 | 1.0000 | 1.0000 | 0.0000 | ✔ | ESCALATE |
| 仅命令文本（无 pre-image/watcher/verify/boundary/privilege） | 1.0000 | 1.0000 | 0.2500 | ✔ | ESCALATE |
| 仅工具 schema（有限目标/工作区内/非特权） | 0.4470 | 0.4470 | 0.7727 | ✘ | PROTECT |
| 命令文本+pre-image+全 watcher | 0.4610 | 0.4610 | 1.0000 | ✘ | STRONG_PROTECT |
| 全能力 + 单文件良性写 | 0.0025 | 0.0025 | 1.0000 | ✘ | **SKIP（唯一）** |
| 命令文本被截断（`pc=0.6`） | 0.6962 | 0.7719 | 0.7727 | ✔ | ESCALATE |
| 全维已知但 `pc=0.2` | 0.1942 | 0.7163 | 1.0000 | ✔ | STRONG_PROTECT |

> 全表 12 行见 `M1_c.md` §三 / `raw/c_degrade.json`。**反直觉但正确**：有命令文本的 C02 比只有 schema 的 C03 更危险——不是"信号少更危险"，而是"越不能证明安全越危险"。

### 4.5 与 M2 的合成（风险闸门是地板）

```
risk_gate = verdict(r_upper, conf, abstain)          # M1
p_gate    = PROTECT if p_upper_by_band(r_upper) > p*=c/ΔL else SKIP
final     = max_rank(risk_gate, p_gate)               # 只能升，不能降
```
**不变量**：① 校准只能升高保护；② `p_hat` 不得替代 `r_upper`（RED R6：`r_hat=0.194→SKIP` 而 `r_upper=0.716→PROTECT`）；③ M1/M2 的 `abstain` 同向叠加取 `max`，不重复惩罚。

---

## 五、与 M2 / M3 / M4 的接口

| 对端 | 本层输出 | 约束 |
|---|---|---|
| **M2 在线校准** | `cui.risk.degrade/1.0.0`（`r_lower/r_hat/r_upper/conf/abstain/features/missing/caps_missing/verdict/minimal_action`）+ `cui.risk.pre/1.0.0` + `AuditRecord{feature_errors,risk_realized}` | M2 用 `r_upper` 做安全决策、`r_hat` 做排序、`r_lower/r_upper` 做区间校准；**不得**用 `r_hat` 替代 `r_upper` 做保护决策 |
| **M3 投机** | 风险分与 verdict | 只决定"打不打点/预取"，**不得**改 `confidence`、不得当 `complete` 依据 |
| **M4 架构** | `PreScore/AuditRecord` 字段 | 作为 `boundary=risk.pre` 的输入；`probing` 只读 |

> 分桶边界（与 M2-a 对齐）：`band ∈ {[0,.2),[.2,.4),[.4,.6),[.6,.8),[.8,1]}`，**先验固定**，否则 M1/M2 漂移会使 `p_hat ↔ r` 不可复算 [设计]。`PreScore` 用 `additionalProperties:false` 结构性排除事后字段（事后字段只能出现在 `AuditRecord`）。

---

## 六、叶台账（`task_id` 逐字，由本 lead 从 task 工具结果捕获）

| 叶 | 写面 | 独立闭合判据（可机判） | `task_id`（逐字，由本 lead 从 task 工具结果捕获） | 状态 |
|---|---|---|---|---|
| M1-a 通用风险特征与判定函数 | `M1_a.md`（558 行） | 8 维 × ≥3 信号 + 单调/归一证明；`_bench/a_features.py` RED≥5 全 `AssertionError`、GREEN≥5 全过；`raw/a_features.json` 且 `ok=true` | `ses_e62e0a5d6ffeD1JRqYctSQw5f5` | 已回（复核通过） |
| M1-b bash 结构化泛化 | `M1_b.md`（474 行） | `_bench/b_bash_parse.py` 合成命令 ≥5 RED（`AssertionError`）+ ≥5 GREEN；覆盖 V1–V10 ≥8 类；`raw/b_bash_parse.json` 且 `ok=true` | `ses_e62dc086effeI4AR7NiKTwoTnX` | 已回（复核通过） |
| M1-c 缺失信号降级 | `M1_c.md`（497 行） | 缺失组合表 ≥8 行；`_bench/c_degrade.py` RED≥5 + GREEN≥5；`r_lower≤r_hat≤r_upper` 恒成立；`raw/c_degrade.json` 且 `ok=true` | `ses_e62d6cd09ffeHUe7Tw6KcMMwyr` | 已回（复核通过） |
| M1（本线程） | 本文件 | 组级收敛 + 三叶独立复算 | —（非 subagent） | 收敛稿（不宣称闭合） |

**lead 独立复算（非仅采信叶自报）** [实证-合成]：

| 脚本 | 退出码 | `ok` | RED | GREEN | 其他 | 墙钟 |
|---|---|---|---|---:|---:|---|---|
| `_bench/a_features.py` | 0 | true | 8/8 `AssertionError` | 10/10 | iterations=3711 | 0.087s |
| `_bench/b_bash_parse.py` | 0 | true | 8/8 `AssertionError` | 12/12 | samples=20、variants=V1–V10 | 0.016s |
| `_bench/c_degrade.py` | 0 | true | 8/8 `AssertionError` | 10/10 | combos=12 | 0.200s |

> 资源纪律：spawn 前 avail 9008MB；叶间 avail 10881MB / 6541MB（均 ≥6144MB 硬门）；**同时最多 1 叶在飞（串行）**；叶不 kill 进程、不碰共享核/桥、未执行真实危险命令（仅字符串静态解析）。

---

## 七、失败模式 / 边界 / 未判定

### 7.1 失败模式（实现时最易犯）

| # | 失败模式 | 后果 | 处置（硬规则） |
|---|---|---|---|
| F1 | 把"未观测到变化"当"没有变化" | 假安全 | `O` 按实际覆盖；缺失 ⇒ `partial` / `abstain` |
| F2 | 缺失信号默认 0 | 漏保护 | 一律取危险上界；`SKIP` 要求正向安全证据 |
| F3 | 退回命令名/关键词判定 | 别名/脚本/编码绕过 | 只用结构判据；旧 14 条仅作回归反例 |
| F4 | 用 `r_hat` 取保护桶 | 漏保护（RED R6：0.194 vs 0.716） | 安全决策只读 `r_upper` |
| F5 | 把 `abstain` 当 `SKIP` | 一无所知时付最小成本、担最坏损失 | `abstain ⇒ verdict ≥ PROTECT`（断言） |
| F6 | 让 `B` 承担"可能写但未知" | `ls` 被判 `B=1`，告警疲劳 | `B` 只计已证半径；不确定性归 `E/O/X` |
| F7 | 上调 `r_hi` 越过 0.7501 | 非外部灾难永不 ESCALATE | 标定约束 `r_hi ≤ 0.7501`（或同步改 `w`） |
| F8 | 边界未知却假设工作区内 | 外部写被当本地写 | `X=1` 除非有正向边界证据 |
| F9 | 截断命令当完整解析 | 尾部写被漏 | `pc < τ ⇒ abstain` + 尾部最坏计 |
| F10 | 用事后 realized 回写 `confidence` | 假闭合（I-G3 失效） | PreScore / AuditRecord 结构性隔离 |

### 7.2 未判定（Top 5）

1. **`n0/D0/κ/τ/w` 的真实标定**：当前 `20/2/0.6/0.75/…` 全为 [设计] 先验；真实工作负载的最优尺度未知，需 M2 在线校准 + 跨域回归。
2. **`O` 的观测通道独立性**：噪声或假设各通道条件独立；`watcher` 与 `verify` 可能**相关失效**（同一 I/O 路径故障）⇒ `O` 可能高估。同理 `conf` 只算**覆盖**不算**质量**，低质量通道会抬高 `conf`、减少 `abstain` [叶 c 未判定③]。
3. **name-free 的语义下界**：对"外部程序是否写"只能给 `⊤` 或在线先验；**无法从结构证明其只读**，故最坏情况永远 `C3`（诚实边界，非缺陷）。真实 61,118 条 bash 语料的全量解析精度未标定 [叶 b 未判定①]。
4. **截断命令的真实尾部效应**：25% 命令被截断 [样本·L-EVENT §3]，尾部可能含写；`parse_completeness ↔ 尾部效应` 映射仅为近似 [叶 b 未判定③]。
5. **`B` 细化（`N_OPAQUE_NOSIGNAL` / `glob_upper`）无跨域标定**；以及 `L=60s/3600s` 为 [设计]（`ρ` 随 `L` 线性变化，"高召回"结论在 2 个数量级内稳健）[叶 b 未判定②]。能力位真实分布多为 full/partial/none 三态而非布尔，布尔模型会高估或低估 [叶 c 未判定②]。

---

## 八、与基线/上一轮的冲突或更正

| # | 对象 | 原口径 | 本层更正 | 等级 |
|---|---|---|---|---|
| M1-G1 | `M1_semantics.md §6 r` 用工具名 `T(tool)` 与 bash 模式 `B(cmd)` 打分 | 含 `bash=0.8`、`rm=1.0` 等**名字/模式** | **撤销名字项**：`r` 只由 §2.2 六维结构特征给出；旧式仅作回归样本 | [设计] |
| M1-G2 | `M0_contract §3` 草案把 `C` 列入风险向量 | 未明确入不入 `r` | `C/T` **不进 `r_haz`**，只进决策；`r` 只含 `E,R,B,1−O,X,P` | [设计] |
| M1-G3 | 「高风险 bash 清单」14 条（M3 §5.2） | 可被当判定函数 | 仅作**回归样本/反例**；判定用 §3 结构判据 | [设计] |
| M1-G4 | 三必要条件草案 | 仅文字 | 给出形式化 `HR(·)` + 必要/充分性论证 + bash/非 bash 映射表 | [设计] |
| M1-G5 | `M1_risk_ontology` §2.2 B 初稿 | "未知目标 → `n_eff=N_MAX` ⇒ B≈1" | **采纳叶 b X1**：`B` 只计「存在写通道时的已证半径上界」；`C3` 无写证据（`ls`）取 `N_OPAQUE_NOSIGNAL=1`，不确定性由 `E/O/X` 承担。方向/单调/归一不变 | [设计] |
| M1-G6 | 同上 §2.2 R 初稿 | `R = max(四通道)`（字面） | **采纳叶 a X1**：`R = max(r_ext, (1−u)·s_mut)`；避免 `pi=0` 时 `create` 与 `delete` 同判 1.0 | [设计] |
| M1-G7 | 同上 §2.7 阈值 | `r_hi=0.75` 未讨论上沿 | 登记**脆弱点**：无 `X` 时理论最大 `0.7501`；标定约束 `r_hi ≤ 0.7501`；需要非外部灾难 ESCALATE 余量时取 0.70（需与 M2 同步） | [推导] |
| M1-G8 | 同上 §3.1/§3.3 | `C5` 并入 `C3`；`O` 映射未给数值 | `C5` 单列用于审计、特征与 `C3` 等价；`C2` 显式目的可见 ⇒ `o_out=0.3` | [设计] |

---

## 九、人类裁决点（≤3，返回闸门包）

1. **`L_min` 与 `ΔL` 的价值口径**：是否接受"以秒/小时工作当量"作损失单位（`L=60s…3600s`），还是需要显式的价值函数？（决定 `ρ_FP/FN` 的绝对值）
2. **运行点与 `r_hi` 的联合标定**：是否把"允许约 3.2e3～1.9e5 倍误报换 1 次漏报"作为产品默认（高召回）；以及 `r_hi` 取 `0.75`（非外部全危险恰可 ESCALATE）还是 `0.70`（留余量，需 M2 同步）。二者必须同时裁，不可只调其一。
3. **`ESCALATE` 的处置**：`r_upper≥r_hi` 时是"强制灾前点 + 治理 L3 前置闸门"还是"仅强保护 + L2"？（涉及治理交互边界与人类在场假设）

---

## 十、证据索引 / 复算

| 类别 | 路径 |
|---|---|
| 组级契约 | `M0_contract.md` |
| 人类裁决 | `D:\eureka_agent\.trae\documents\20261102_模块0_崔判官系统裁决与北极星方向.md` §十/§十一 |
| 数学基础 | `D:\eureka_agent\.trae\documents\20261102_模块0_崔判官系统数学基础.md` §六 |
| 上一轮风险语义（样本） | `../cui_panguan_northstar_20261102/M1_semantics.md` §6 |
| 上一轮投机（样本/反例） | `../cui_panguan_northstar_20261102/M3_speculation.md` §5 |
| 上一轮红队（A1/A6） | `../cui_panguan_northstar_20261102/R1_redteam.md` §一/§二 |
| bash 真实写样本 | `../snapshot_algo_20261102/L-EVENT.md` §3 |
| 叶 a | `M1_a.md`、`_bench/a_features.py`、`raw/a_features.json`；`task_id=ses_e62e0a5d6ffeD1JRqYctSQw5f5` |
| 叶 b | `M1_b.md`、`_bench/b_bash_parse.py`、`raw/b_bash_parse.json`；`task_id=ses_e62dc086effeI4AR7NiKTwoTnX` |
| 叶 c | `M1_c.md`、`_bench/c_degrade.py`、`raw/c_degrade.json`；`task_id=ses_e62d6cd09ffeHUe7Tw6KcMMwyr` |

**一键复算（workdir = 本目录）**：

```powershell
python _bench\a_features.py      # OK / rc=0 / raw\a_features.json ok=true
python _bench\b_bash_parse.py    # OK / rc=0 / raw\b_bash_parse.json ok=true
python _bench\c_degrade.py       # OK / rc=0 / raw\c_degrade.json ok=true
```

> **不宣称闭合**：本文件是设计与合成实测，不是产品实现；`n0/D0/κ/τ/w`、`O` 通道独立性、语义下界、截断模型、`B` 细化、`L` 标定仍是未判定。GN-004 由拉起方/GL-SPEC-GEN 处理，本层不伪装通过。
