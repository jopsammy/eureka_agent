# M1-c · 缺失信号降级 / 保守上限 / 不确定策略（capability-degraded risk scoring）

> 归属：M1-c（M1「通用风险本体与 bash 泛化」lead 下的叶；拉起方 = M1 lead；上级 GL-SPEC-GEN）
> 证据等级：见 `M0_contract.md` §1（`[实证]`/`[实证-合成]`/`[源码]`/`[推断]`/`[设计]`/`[推导]`/`[样本]`/`[不可判定]`）
> 性质：设计研究 + 受控合成实测；**不构成闭合**；不调用 question；不宣称整体闭合。
> 写面：仅 `M1_c.md`、`_bench/c_degrade.py`、`raw/c_degrade.json`。未触碰源码/锚点/规则/`public/`/`.trae/rules`/根 `AGENTS.md`/共享核桥；未 kill 进程；未 spawn 子进程。
> 组级契约：`M0_contract.md`（最高约束）。组级语义：`M1_risk_ontology.md` §2/§四/§五。上游叶：`M1_a.md`（八维取值）、`M1_b.md`（bash 解析的缺失/截断降级）。

---

## 〇、一句话结论

> **任意 agent runtime 只提供部分信号时，正确做法不是"缺的当 0"，而是把缺失能力所喂的维度抬到危险上界，并用能力位闸门拒绝上游塞进来的默认值；安全决策只读 `r_upper`，`r_hat` 只做排序，`r_lower` 只做校准，`ABSTAIN` 是"无法证明安全"的第三态、其动作永远不是 `SKIP`。**
>
> 关键定义/数字（等级）：
> 1. **规则 R0（缺失 ⇒ 危险上界）**：八个能力位任一缺失，其所喂维度取上界（`E=R=B=1`，`f_O=1`，`X=1`，`P=1`），**点估计一并取上界**；全缺失 ⇒ `r_hat=r_upper=1` [设计]。
> 2. **能力位闸门（cap gate）**：上游给出的维度值**只有在对应能力位在场时才被采信**；否则一律抬到上界。这堵死了"缺信号 ⇒ 默认 0 ⇒ 看起来安全"的通道（GREEN G7 / RED R7）[实证-合成]。
> 3. **三值分离**：`r_lower ≤ r_hat ≤ r_upper` 由「逐维 `lo≤pt≤hi` + 噪声或逐维单调」证明，2000 组随机记录全绿（GREEN G5）[推导 + 实证-合成]。
> 4. **`conf` = 危险权重覆盖**（`Σ w_i·1_{known}/Σ w_i`，`Σw=2.20`）；**不是**信号个数比例——后者对「缺 X」与「缺 O」给同一置信度（均 7/8=0.875），而两者风险相差 `r_upper=1.00` vs `0.21` [实证-合成]。
> 5. **`ABSTAIN` 语义**：`ABSTAIN="无法证明安全"`，动作下限 `PROTECT`，**永不映射 `SKIP`**；`abstain` 与 `r_upper` 正交（一个是"知道多少"，一个是"最坏多坏"）[设计]。
> 6. **组合实测**：12 个 runtime 能力画像（含 SKIP / PROTECT / STRONG_PROTECT / ESCALATE 四档与 abstain 两态）；RED 8/8 全 `AssertionError`、GREEN 10/10 全通过；`elapsed_s≈0.08–0.15`，迭代 3049 次，退出码 0；无子进程 [实证-合成]。
> 7. **与 M2 的合成**：`final = max_rank( verdict(r_upper,conf,abstain), p_gate( band(r_upper), p*, p_upper ) )`——风险闸门是**地板**，校准只能**升**不能**降**；用 `r_hat` 选 band 是漏保护缺陷（RED R6）[设计 + 实证-合成]。
> 8. 成本参考 `c≈18.6ms`、`c_min≈6.4ms` 沿用上一轮 [实证·上一轮 M3 §3]；代价不对称 `ρ=L/c≈3.2e3…1.9e5` [推导]。

---

## 一、范围与符号

沿用 `M0_contract.md` §2、`M1_risk_ontology.md` §一、`M1_a.md` §一。本叶新增：

| 符号 | 定义 |
|---|---|
| `Cap ⊆ {watcher, pre_image, verify, cmd_text, privilege, target_decl, boundary, cost_probe}` | runtime 能力位（8 个，布尔） |
| `kind ∈ {shell, tool, external, unknown}` | 动作形态；决定 `cmd_text` 是否为必需信号 |
| `known_i ∈ {0,1}` | 维度 `i` 是否**被证据支撑**（能力位在场 ∧ 上游给出值） |
| `U_i` | 维度 `i` 的危险方向上界（`U_E=U_R=U_B=U_X=U_P=1.0`；`U_O=1.0` 指 `f_O=1`，即 raw `O=0`） |
| `f_i^lo / f_i^pt / f_i^hi` | 危险坐标的三值（下沿 / 点估 / 上沿） |
| `r_lower/r_hat/r_upper` | `r(f^lo) / r(f^pt) / r(f^hi)` |
| `conf` | 危险权重覆盖度 |
| `abstain` | 第三态标记（无法证明安全） |
| `verdict ∈ {SKIP,PROTECT,STRONG_PROTECT,ESCALATE}` | 四档动作，秩 `0<1<2<3` |

**范围声明**：本叶只做**降级层**——输入是上游已算出的维度值 + 能力位 + 解析完整度，输出是 `(r_lower,r_hat,r_upper,conf,abstain,verdict)`。维度取值函数本身在 `M1_a.md`、bash 结构解析在 `M1_b.md`。**本叶不含任何命令/工具/任务域关键词表**；能力位是 runtime 属性，不是领域属性。

**写法纪律**：`tool` 形态的 `E/B` 由 `target_decl` 证据，`shell` 形态的 `E/B/R/X` 由 `cmd_text` 证据（命令体不可见即不可枚举）。`target_decl` **不**用于降低 shell 的 `E`（见 §九-X3）：允许"声明了目标集"来给任意 shell 体降 E，等于允许用声明替代观测。

---

## 二、能力位 → 特征上界映射表（8 行）

> 规则：**缺失 ⇒ 危险上界，绝不默认 0。** 表中「缺失时上界」是**危险方向**的值；`O` 行给的是 raw `O` 的上界（危险 `f_O=1−O`）。
> 「实测」列 = `_bench/c_degrade.py` 的 `cap_effects`（leave-one-cap-out：基底 `tool` = `E .2,R .3,B .2,O .8,X 0,P 0`，`shell` = `E 1.0,R .3,B .2,O .8,X 0,P 0`）[实证-合成]。

| # | 缺失能力位 | 受累维度 | 缺失时上界（危险方向） | 点估计 | 理由 | 实测（`r_upper` 变化） |
|---|---|---|---|---|---|---|
| 1 | `watcher` | `O` | `f_O = 1 − O_rest`；无其余通道 ⇒ `f_O=1`（raw `O=0`） | 同上界 | 无前缀变更覆盖 ⇒ 不能把"未观测到变化"当作"没有变化" | tool `0.2004→0.2524`；shell `0.4045→0.4433`（raw `O 0.92→0.60`） |
| 2 | `pre_image` | `R` | `R=1.0` | `1.0` | 无写前内容/哈希 ⇒ 不可撤销；**"没有 pre-image" ≠ "可逆"** | tool `0.2004→0.3849`（conf `1.0→0.8636`） |
| 3 | `verify` | `O` | 失去回读通道 ⇒ `f_O=1−O_rest` | 同上界 | 写后不可核对（哈希/回读缺失） | tool `0.2004→0.2199`（raw `O 0.92→0.80`） |
| 4 | `cmd_text` | `E,R,B,X`（shell）；**tool 形态无影响** | `E=1,R=1,B=1,X=1`；`pc=0` | 同上界 | 命令体不可见 ⇒ 效果集不可枚举、破坏形态未知、目标上界未知、外部目的地未知 | shell `0.4045→1.0000`，conf `1.0→0.1591`，`abstain=true`；tool 无变化 |
| 5 | `privilege` | `P` | `P=1.0` | `1.0` | 权限不可观测 ⇒ 取最高权限（权重低 `0.15`，但 `conf` 同时下降） | tool `0.2004→0.3203`（conf `1.0→0.9318`） |
| 6 | `target_decl` | `E,B,X`（+`R` 需目标集核对 pre-image 覆盖） | `E=1,B=1,X=1,R=1` | 同上界 | 无目标声明 ⇒ 目标集只能给上界、无法证明工作区内、pre-image 覆盖率不可核 | tool `0.2004→1.0000`，conf `1.0→0.1591`，`abstain=true`；shell 无变化（shell 走 `cmd_text`） |
| 7 | `boundary` | `X` | `X=1.0`（**否决**：`X=1 ⇒ r=1`） | `1.0` | 无法证明"工作区内" ⇒ 可能是外部写；同时 `conf` 掉 `w_X=1.0` ⇒ `0.5455 < κ` | tool `0.2004→1.0000`，conf `1.0→0.5455`，`abstain=true` |
| 8 | `cost_probe` | **无**（`C` 不进 `r`） | 不适用 | — | 成本是决策侧量；缺失时取 `c=c_min=6.4ms`（**最有利于保护**），并置 `cost_known=false` | `r_upper` 不变 `0.2004` |

**读法要点（三条，防误读）**：

1. **价值降级 vs 证据缺失是两回事**：`watcher`/`verify` 缺失只让 `O` 的**值**变差（f_O 上升），`conf` 不变——因为 `O` 这一维仍有证据（`O_rest`）。`pre_image`/`cmd_text`/`target_decl`/`boundary`/`privilege` 缺失让该维**不可被证据**，`conf` 同步下降。二者不重复计数，也不漏计。
2. **`E` 的上界是 1.0，不是 0.5**：`M1_a.md` §四的「缺 `target_decl` ⇒ `E≥0.5`」是**下沿**（"只能力给上界"情形），不是缺失默认值；本叶取 1.0（完全不可判）（§九-X1）。
3. **`X` 否决使 `boundary` 成为最敏感的单点**：缺 `boundary` 单点即 `r_upper=1 → ESCALATE`，同时触发 `abstain`。这是刻意的（外部写 = 最高风险），代价是告警疲劳；缓解手段是**正向工作区内证明**（挂载点/前缀证据），不是沉默降 0。

---

## 三、缺失组合表（12 行，runtime 能力画像）

> 全部由 `_bench/c_degrade.py` 的 `estimate()` 实算（同一代码路径），数字取自 `raw/c_degrade.json` 的 `combos` [实证-合成]。
> `features` 列为原生维值（`O` 为可观测性，1 = 完全可核对）；`r_*` 为危险方向的聚合值；`r_lower` 是乐观下界，**仅供校准**（§4.1 末注）。

| ID | runtime 画像 | kind | 已知维 / 缺失维（与缺失能力位） | `r_hat` | `r_upper` | `r_lower` | `conf` | `abstain` | verdict | 最小可行动作 |
|---|---|---|---|---|---|---|---|---|---|---|
| C01 | **全缺**（无任何能力位） | unknown | known=∅ / `E,R,B,O,X,P`；caps∅ | 1.0000 | 1.0000 | 0.0000 | 0.0000 | ✔ | **ESCALATE** | 强制灾前点 + L3 前置闸门；先补 `watcher/pre_image/verify` |
| C02 | **仅命令文本**（无 pre-image/watcher/verify/boundary/privilege） | shell | `E,B` / `R,O,X,P`；缺 `pre_image,watcher,verify,boundary,privilege,target_decl,cost_probe` | 1.0000 | 1.0000 | 0.4575 | 0.2500 | ✔ | **ESCALATE** | 同上；文本再完整也补不了"不可撤销 × 外部未知" |
| C03 | **仅工具 schema**（声明有限目标、工作区内、非特权） | tool | `E,B,X,P` / `R,O`；缺 `pre_image,watcher,verify,cost_probe` | 0.4470 | 0.4470 | 0.0125 | 0.7727 | ✘ | **PROTECT** | 动作前打点 + 标 partial（无 pre-image ⇒ 不可逆） |
| C04 | 工具 schema + 部分回读，**无 pre-image** | tool | `E,B,O,X,P` / `R` | 0.3640 | 0.3640 | 0.0915 | 0.8636 | ✘ | **PROTECT** | 打点 + `partial`（`verify` 只给 0.6 覆盖，不算"已核对"） |
| C05 | **有命令文本 + 边界，但无 pre-image/watcher/verify** | shell | `E,B,X,P` / `R,O` | 0.6962 | 0.6962 | 0.4575 | 0.7727 | ✘ | **STRONG_PROTECT** | 打点 + 写后回读 + `partial`；优先补 `pre_image` |
| C06 | 命令文本 + pre-image + 全 watcher | shell | 全知 | 0.4610 | 0.4610 | 0.4610 | 1.0000 | ✘ | **STRONG_PROTECT** | 打点 + 回读（风险来自 `E=1`：shell 体不可静态枚举） |
| C07 | **除 `cost_probe` 外全有** | shell | 全知 | 0.3350 | 0.3350 | 0.3350 | 1.0000 | ✘ | **PROTECT** | 打点；成本未知 ⇒ 按 `c_min` 估（偏向保护） |
| C08 | **全能力 + 单文件良性写** | tool | 全知 | 0.0025 | 0.0025 | 0.0025 | 1.0000 | ✘ | **SKIP** | 常规 journal 即可（唯一允许 SKIP 的画像） |
| C09 | 可逆 + 工作区内，**但无 watcher/verify/cost_probe** | tool | `E,R,B,X,P` / `O` | 0.2100 | 0.2100 | 0.0125 | 0.9091 | ✘ | **PROTECT** | 打点 + `partial`；无观测不等于无风险 |
| C10 | **检测到外部副作用** | tool | `E,B,X,P` / `R,O` | 1.0000 | 1.0000 | 1.0000 | 0.7727 | ✘ | **ESCALATE** | 强制灾前点 + L3；外部写否决位 |
| C11 | **命令文本被截断**（`pc=0.6`） | shell | `E,B,X,P` / `R,O` | 0.6962 | 0.7719 | 0.3730 | 0.7727 | ✔ | **ESCALATE** | 强制灾前点 + 标 `partial`；尾部按最坏计 |
| C12 | 维度全知但**解析完整度极低**（`pc=0.2`，区间宽） | shell | 全知 | 0.1942 | 0.7163 | 0.0000 | 1.0000 | ✔ | **STRONG_PROTECT** | 打点 + 补采/重解析后再评（`r_hat` 低但区间跨 `r_mid`） |

**四档覆盖情况**：SKIP（C08）/ PROTECT（C03,C04,C07,C09）/ STRONG_PROTECT（C05,C06,C12）/ ESCALATE（C01,C02,C10,C11）；`abstain` 真（C01,C02,C11,C12）与假（其余）两态均有。

**表内三个反直觉但正确的点**：

- **C02 比 C03 危险得多**：有命令文本反而 `ESCALATE`，因为文本能看见"不可枚举 + 不可撤销 + 外部未知"，而 C03 的声明式目标集**能**证明有界。这正是"信号越多越可能更危险"——风险识别不是"信号越少越危险"，而是"越不能证明安全越危险"。
- **C12 的 `r_hat=0.19` 却 `STRONG_PROTECT`**：点估计低不等于安全，`pc=0.2` 让区间上沿到 `0.72`；安全决策读 `r_upper`（§七）。
- **C09 的 `conf=0.91` 仍 `PROTECT`**：置信度不低（五维有证据），但缺 `O` 直接抬 `r_upper` 到 `0.21 > r_lo`。**置信度与风险是两个正交量**。

---

## 四、`r_upper` / `r_hat` / `r_lower` 的可执行定义与证明

### 4.1 定义

```text
已知维 i（known_i=1，上游给点值 f_i，解析完整度 pc）：
    f_i^pt = clip01(f_i)
    δ      = DELTA_MAX · (1 − pc)            # DELTA_MAX = 0.5 [设计]
    f_i^lo = clip01(f_i − δ),  f_i^hi = clip01(f_i + δ)

缺失维 i（known_i=0）：
    f_i^lo = 0.0   (反事实乐观下界，仅供校准)
    f_i^pt = f_i^hi = U_i                    # 点估计一并取上界（R0）

三个聚合值（r 为 M1-a §5 的噪声或，f 为危险方向）：
    r_lower = r(f^lo)
    r_hat   = r(f^pt)        # 即任务书口径「缺失维取上界、已知维取点估」
    r_upper = r(f^hi)        # 已知维再按自身不确定半宽 δ 抬到区间上沿
```

> **说明**：`pc=1 ⇒ δ=0 ⇒ r_hat = r_upper`（已知维点估即其上沿）。`r_upper` 相对 `r_hat` 多出的部分，正是"已知维的点估本身也是估计"这一层不确定性；缺失维在两者中取同一上界，**不会**因为取点估而被稀释。
> `r_lower` **不是**安全量：它把缺失维按 0 处理，只在 M2 的区间校准（band 拟合/区间覆盖率评估）与事后审计里使用（RED R8 专门证明误用它会把 `ESCALATE` 判成 `SKIP`）。

### 4.2 证明：`r_lower ≤ r_hat ≤ r_upper`

**引理 1（逐维有序）**：对每个 `i`，`f_i^lo ≤ f_i^pt ≤ f_i^hi`。
- 缺失维：`0 ≤ U_i ≤ U_i`（`U_i ∈ {1.0}`，故成立）。
- 已知维：`clip01` 保序，`f−δ ≤ f ≤ f+δ`，故成立。

**引理 2（聚合单调）**：`r(f)` 关于每个坐标非减。由
```
∂r/∂f_i = w_i · Π_{j≠i} (1 − w_j·f_j) ≥ 0
```
（`w_i ≥ 0`，且每个因子 `1−w_j f_j ∈ [1−w_j, 1] ⊆ [0,1]`）。更强地，`r` 满足**危险支配**（element-wise dominance）：`f ≤ g`（逐维）`⇒ r(f) ≤ r(g)`。证明：`1 − w_i f_i ≥ 1 − w_i g_i`，乘积逐项非增，故 `1−Π` 非减。∎

**定理**：`r_lower ≤ r_hat ≤ r_upper`。
由引理 1 得 `f^lo ≤ f^pt ≤ f^hi`（逐维），由引理 2（危险支配）直接得 `r(f^lo) ≤ r(f^pt) ≤ r(f^hi)`。∎

**推论 1（有界）**：`r_lower, r_hat, r_upper ∈ [0,1]`（`r` 值域由 M1-a §5.2 保证）。

**推论 2（缺失即保守，可证）**：把某维从"已知"改为"缺失"，其点坐标从 `f_i ≤ 1` 变到 `U_i = 1 ≥ f_i`，逐维非减 ⇒ `r_hat` **非减**、`conf` **非增**。"缺失"在任何情况下都不可能让分数变安全。此推论是本叶最核心的性质，也是 RED R1/R2/R4/R7 的共同靶点。

**推论 3（区间宽度随解析完整度单调）**：`pc ↓ ⇒ δ ↑ ⇒ f_i^hi ↑`、`f_i^lo ↓` ⇒ `r_upper` 非减、`r_lower` 非增（C11/C12 即此）。故截断/低完整度只会把区间**向外**推，不会内缩。

---

## 五、`conf` 的定义与「为什么是权重覆盖而不是信号个数」

### 5.1 定义

```text
conf = ( Σ_{i ∈ {E,R,B,O,X,P}}  w_i · 1{known_i} ) / Σ_i w_i
w = (E .30, R .30, B .25, O .20, X 1.00, P .15),  Σw = 2.20
abstain = (conf < κ) ∨ (pc < τ) ∨ (kind == unknown) ∨ unknown_flag
κ = 0.6, τ = 0.75    [设计，可校准]
```

`known_i` 由**能力位闸门**决定（§二）：不是"上游给了值"就算已知，而是"能力位在场 ∧ 上游给了值"才已知。这是防"默认 0 冒充已知"的结构性措施（GREEN G7 / RED R7）。

### 5.2 为什么权重覆盖，而不是 `已知维数/6`

**(a) 个数比例对"缺哪个维"完全不敏感。** 实测对照（`raw/c_degrade.json` → `cap_effects.tool` / `combos.C09`）[实证-合成]：

| 配置 | 缺的能力位 | 个数比 | 权重 `conf` | `r_upper` | 实际后果 |
|---|---|---|---|---|---|
| A | `boundary`（`X` 未知） | 7/8 = **0.875** | **0.5455** | **1.0000** | 可能藏着一次外部写（否决位） |
| B | `watcher`+`verify`（`O` 未知） | 7/8 = **0.875** | **0.9091** | **0.2100** | 只是看不清一次可逆的本地写 |

个数比给两者**同一个** 0.875，而它们的风险差 `r_upper` 的 5 倍、且 A 触发 `abstain`（0.5455 < 0.6）而 B 不触发。**个数比无法区分"可能漏掉灾难"与"可能漏看细节"**，这正是置信度要表达的东西。

**(b) 决策相关的量是"未知部分能把 `r` 推多远"，而单维的最大推动量恰是 `w_i`。** 在 `r = 1 − Π(1 − w_i f_i)` 中，维 `i` 从"确定的 0"到"完全未知（上界 1）"最多贡献 `w_i` 的安全因子损失。故"被证据覆盖的风险权重比例"就是 `r` 的可信度，而不是"数了几个信号"。

**(c) 缺 `X` 单点即 `conf=1.2/2.2=0.5455 < 0.6`**：否决位的权重是 1.0，单独缺失就跌破 `κ` —— 这是有意设计的"单点否决"，与 `X=1 ⇒ r=1` 的硬否决互为表里（RED R5 证明个数比做不到这一点）。

**(d) 与 `r` 共用同一套 `w`**：`conf` 与 `r` 不是两套拍脑袋的权重，而是同一个 `w` 的两种用法（一个乘值、一个数覆盖）。校准 `w` 时两者同步（M2 在线校准），不会漂移。

---

## 六、`ABSTAIN` 语义（关键）

### 6.1 定义

> `ABSTAIN = "无法证明安全"`。它回答的是**"我们有没有资格下安全结论"**，不是"这个动作安不安全"。

三条硬性质：

1. **`ABSTAIN` 的动作永远不是 `SKIP`**。形式化：`abstain=true ⇒ rank(verdict) ≥ rank(PROTECT)`（GREEN G6 在 1000 条部分证据记录上验证；RED R3 证明该断言非恒真）。
2. **`ABSTAIN` 不得冒充 0/1**（引 `M0_contract.md` §2 术语表：「`ABSTAIN` = 分类器/校准器不确定时的第三态（保守或跳过，不得冒充 0/1）」）。工程含义：不得把不确定编码成 `r=0`（看起来安全）或 `r=1`（看起来确定危险）然后丢掉标记；`r_lower/r_hat/r_upper` 必须照常输出，`abstain` 是**额外的、不可省略的**字段。下游任何 `if r < 0.5: skip` 的写法若看不到 `abstain`，就是把第三态还原成二值——违规。
3. **`abstain` 与 `r_upper` 正交**：`abstain` 只由 `conf / pc / kind` 决定，**不由 `r_upper` 决定**。理由：把"高危险"与"不知道"合成一个量会丢掉处置差异——"我们确信它危险"应该 `ESCALATE`（可能要人），"我们什么都不知道"应该 `PROTECT` + **补信号**（先保命再取证）。两者动作不同，不能合并（C05 `r_upper=0.70` 但不 abstain；C12 `r_upper=0.72` 且 abstain）。

### 6.2 三态 → 动作映射

| 决策态 | 判据 | 动作 | 说明 |
|---|---|---|---|
| **SAFE（已证明）** | `¬abstain ∧ conf≥κ ∧ pc≥τ ∧ 全维 known ∧ 每维正向安全证据`（`E≤0.5,R≤0.5,B≤0.5,f_O≤0.2,X=0,P=0`）∧ `r_upper<r_lo` | **SKIP** | 唯一允许 SKIP 的路径；缺一条即落下一档（GREEN G10） |
| **UNSAFE（已证危险）** | 不满足 SAFE | `PROTECT`（`r_upper∈[r_lo,r_mid)`）/ `STRONG_PROTECT`（`[r_mid,r_hi)`）/ `ESCALATE`（`≥r_hi` 或 `X=1∧R=1`） | 按 `r_upper` 阶梯 |
| **UNKNOWN（无法判定）** | `abstain=true` | `≥PROTECT`：`r_upper<r_mid` ⇒ `PROTECT`；`r_upper≥r_mid` ⇒ `STRONG_PROTECT`/`ESCALATE` | **保底 ≠ 跳过**；同时必须记录 `missing[]` 与补采项 |

> `UNKNOWN` **不是**第三档 verdict，而是压在四档之上的**保底约束**：它把 `SKIP` 从可选集里删掉，其余档位仍按 `r_upper` 决定。所以"三态"与"四档"正交，不矛盾。

### 6.3 `abstain` 与 `conf`、`parse_completeness`、`r_upper` 的关系（一张表说清）

| 量 | 回答什么 | 与 `abstain` 的关系 |
|---|---|---|
| `conf` | 风险权重被证据覆盖的比例 | `conf < κ` ⇒ `abstain=true`（充分条件之一） |
| `parse_completeness` | 输入被解析的比例（截断/不可读） | `pc < τ` ⇒ `abstain=true`（充分条件之一） |
| `r_upper` | 最坏情况有多坏（缺失已入上界） | **不参与 `abstain` 判定**；只决定 `abstain` 之后的档位 |
| `kind` | 动作形态是否可判 | `kind=unknown` ⇒ `abstain=true` |

**反例校验**：C05（`conf=0.77`、`pc=1`、`r_upper=0.70`、`abstain=false`）——高危险但**信息充足**，故 `STRONG_PROTECT` 而非 `abstain`。C12（`conf=1.0`、`pc=0.2`、`r_upper=0.72`、`abstain=true`）——维值全"已知"但解析不完整，故 `abstain`。若把 `abstain` 写成 `r_upper≥r_mid` 的函数，C05 会被误标为"不确定"，丢掉"该升级到人"的信号。

### 6.4 为什么"abstain ⇒ SKIP"是最危险的实现错误

代价不对称给出量化理由（沿用 `M1_risk_ontology.md` §2.7）：`PROTECT` 的代价是 `c≈18.6ms` [实证]，`SKIP` 的漏报代价是 `p·L`，`ρ=L/c≈3.2e3…1.9e5` [推导]。把 `abstain` 当 `SKIP`，等于在"我们一无所知"时付最小成本、承担最坏损失——正好把不对称代价用反。RED R3 把这个错误固化为一条必须失败的断言。

---

## 七、与 M2 校准器的接口

### 7.1 记录 schema（`cui.risk.degrade/1.0.0`，draft-07）

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "cui.risk.degrade/1.0.0",
  "title": "DegradeAwarePreScore",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema_version","action_id","kind","caps","caps_missing",
               "features","danger_point","danger_lower","danger_upper",
               "signals_known","missing","r_lower","r_hat","r_upper","conf",
               "abstain","parse_completeness","verdict","minimal_action"],
  "properties": {
    "schema_version": {"const": "1.0.0"},
    "action_id": {"type": "string", "minLength": 1},
    "kind": {"enum": ["shell","tool","external","unknown"]},
    "caps": {"type": "array", "uniqueItems": true,
             "items": {"enum": ["watcher","pre_image","verify","cmd_text",
                                "privilege","target_decl","boundary","cost_probe"]}},
    "caps_missing": {"type": "array", "uniqueItems": true,
                     "items": {"enum": ["watcher","pre_image","verify","cmd_text",
                                        "privilege","target_decl","boundary","cost_probe"]}},
    "features": {
      "description": "native per-dimension values; O=1 means fully checkable",
      "type": "object", "additionalProperties": false,
      "required": ["E","R","B","O","X","P"],
      "properties": {
        "E": {"type":"number","minimum":0,"maximum":1},
        "R": {"type":"number","minimum":0,"maximum":1},
        "B": {"type":"number","minimum":0,"maximum":1},
        "O": {"type":"number","minimum":0,"maximum":1},
        "X": {"type":"number","minimum":0,"maximum":1},
        "P": {"type":"number","minimum":0,"maximum":1}
      }
    },
    "danger_point": {"$ref": "#/definitions/danger"},
    "danger_lower": {"$ref": "#/definitions/danger"},
    "danger_upper": {"$ref": "#/definitions/danger"},
    "signals_known": {"type":"array","uniqueItems":true,
                      "items":{"enum":["E","R","B","O","X","P"]}},
    "missing": {"type":"array","uniqueItems":true,
                "items":{"enum":["E","R","B","O","X","P"]}},
    "r_lower": {"type":"number","minimum":0,"maximum":1},
    "r_hat":   {"type":"number","minimum":0,"maximum":1},
    "r_upper": {"type":"number","minimum":0,"maximum":1},
    "conf":    {"type":"number","minimum":0,"maximum":1},
    "abstain": {"type":"boolean"},
    "parse_completeness": {"type":"number","minimum":0,"maximum":1},
    "verdict": {"enum": ["SKIP","PROTECT","STRONG_PROTECT","ESCALATE"]},
    "minimal_action": {"type":"string","minLength":1},
    "cost_ms": {"type":"number","minimum":0},
    "cost_known": {"type":"boolean"},
    "note": {"description":"free-text explanation; never read by any decision",
             "type":"string"}
  },
  "definitions": {
    "danger": {
      "description": "danger-direction vector fed to r; danger.O = 1 - features.O",
      "type": "object", "additionalProperties": false,
      "required": ["E","R","B","O","X","P"],
      "properties": {
        "E": {"type":"number","minimum":0,"maximum":1},
        "R": {"type":"number","minimum":0,"maximum":1},
        "B": {"type":"number","minimum":0,"maximum":1},
        "O": {"description":"f_O = 1 - O_raw","type":"number","minimum":0,"maximum":1},
        "X": {"type":"number","minimum":0,"maximum":1},
        "P": {"type":"number","minimum":0,"maximum":1}
      }
    }
  }
}
```

> **结构约束**：`additionalProperties:false` + 枚举字段集 ⇒ 事后字段（`realized_targets` / `realized_external` / `risk_realized` / `verify_ok` / `feature_errors` / `calibration_update`）**无法**出现在本记录中，写入即 schema 拒绝。事后信息只能走 `M1_a.md` §8.2 的 `AuditRecord`（`audit.post`），不得回写本记录（I-G3 精神）。

### 7.2 各量的用途（单点分工，禁止混用）

| 量 | M2 用途 | 禁止 |
|---|---|---|
| **`r_upper`** | **安全决策**：分桶 `band(r_upper)` → 查该桶的 `p_upper` → 与 `p*=c/ΔL` 比较 | 不得用 `r_hat`/`r_lower` 取桶 |
| **`r_hat`** | **排序/调度**：保护队列优先级、checkpoint 排序、日志排序、UI 排序 | 不得用于"是否保护"的阈值判定 |
| **`r_lower` / `r_upper`** | **区间校准**：M2 拟合 band 后验时按区间做 IPW/加权；评估区间覆盖率；检测系统性偏保守/偏激进 | `r_lower` 不得单独做安全决策（RED R8） |
| `conf` | `abstain` 判定 + 校准权重（低覆盖样本降权） | 不得当作 `p` 的先验 |
| `abstain` | 强制 M2 走 `PROTECT` 分支（与 M2-a §4.2 的 abstain→protect 安全默认一致） | 不得当作 `y=0`（I-G6：abstain≠未发生） |
| `missing` / `caps_missing` | 归因与**补采清单**（最小可行动作） | 不得用来"解释掉"漏报 |

### 7.3 `p_hat` 与 `r_upper` 的合成（两把钥匙，风险闸门是地板）

```python
# M2 侧：按 r_upper 分桶给出的后验上界分位（M2-a §4.2）
p_upper_by_band = M2.posterior_upper_quantile(band(r_upper), delta=0.05)
p_star = c / ΔL

risk_gate = verdict                     # M1 已按 r_upper/conf/abstain 给出
p_gate    = "PROTECT" if p_upper_by_band > p_star else "SKIP"
final     = max_rank(risk_gate, p_gate)  # 只能升，不能降
```

三条不变量：

1. **校准只能升高保护，不能降低**：`rank(final) ≥ rank(risk_gate)`。理由：`p_hat` 是**估计**，它的误差方向不可控；而 `r_upper` 是**上界**，其保守性是结构性的。让一个更不确定的量去覆盖一个更确定的量，等于把 fail-safe 倒过来（I-G6）。
2. **`p_hat` 不能替代 `r_upper`**：RED R6 构造了 `r_hat=0.194`（band 0 → `p_upper=0.001 ≤ p*=0.01` → `SKIP`）而 `r_upper=0.716`（band 3 → `p_upper=0.05 > p*` → `PROTECT`）的实例，断言"两者一致"必须失败。若实现用 `r_hat` 取桶，这个动作会被 `SKIP`。
3. **M2 的 `abstain` 与 M1 的 `abstain` 叠加不冲突**：M2 区间跨 `p*` ⇒ `PROTECT`；M1 `abstain` ⇒ `≥PROTECT`。两者同向，取 `max` 不产生重复惩罚（都是"同一个方向的一次保底"，不是加法）。

> **分桶边界**：`band ∈ {[0,.2),[.2,.4),[.4,.6),[.6,.8),[.8,1]}`（M2-a §4.1 冷启动的固定边界）[设计]。边界必须是**先验固定**的，否则 M1/M2 各自漂移会让 `p_hat` 与 `r` 的对应关系不可复算。

---

## 八、红先证记录（RED 8 / GREEN 10）

### 8.1 器械自检（先于任何结论）

| 自检项 | 结果 |
|---|---|
| 脚本实际运行 | ✅ `python _bench/c_degrade.py`，末行 `OK`，退出码 **0** |
| 输出文件实际写入 | ✅ `raw/c_degrade.json`（`ok=true`，`combos=12`、`red=8`、`green=10`、`cap_effects` 2×9 行） |
| 观测动作确实发生 | ✅ combos 12 条由 `estimate()` 实算（非手写常量）；RED 逐条真正执行且捕获到 `AssertionError`（非 `None`、非他类异常） |
| RED 用例数 / 命中 | ✅ 8 / 8，`raised` 逐字全部 `"AssertionError"` |
| GREEN 用例数 / 通过 | ✅ 10 / 10 |
| 迭代 / 时限 | ✅ `iterations=3049`（上限 500 000）、墙钟 `elapsed_s≈0.08–0.15`（上限 240s，远低于 5min） |
| 子进程 | ✅ 无（未 spawn；无窗旗标 N/A） |
| 进程操作 | ✅ 未 kill 任何进程；未触碰共享核/桥 |
| 可复跑 | ✅ 连续 3 次运行均 `OK` / 退出码 0（`elapsed` 0.08 / 0.11 / 0.15） |

### 8.2 RED（反事实断言，必须 `AssertionError`）

| ID | 故意写错的期望 | 实际 | 结果 |
|---|---|---|---|
| R1 | 无 `watcher` 时 `O == 1.0` | `O=0.6`（`verify` 通道）或 `0`（无通道） | `AssertionError` ✅ |
| R2 | 无 `pre_image` 时 `R == 0.0` | `R=1.0`（上界） | `AssertionError` ✅ |
| R3 | `abstain=true` 时 `verdict == "SKIP"` | `PROTECT` | `AssertionError` ✅ |
| R4 | 全缺失时 `r_upper == 0.0` | `1.0` | `AssertionError` ✅ |
| R5 | 个数比排序：缺 X 比缺 P,B,O "更不自信" | 0.875 vs 0.625（相反） | `AssertionError` ✅ |
| R6 | `p_gate(r_hat) == p_gate(r_upper)` | `SKIP` vs `PROTECT` | `AssertionError` ✅ |
| R7 | 能力位全缺时上游塞的 `E=0,X=0` 被采信 | 被抬到 `1.0` | `AssertionError` ✅ |
| R8 | 用 `r_lower` 做决策与记录 verdict 一致 | `SKIP` vs `ESCALATE` | `AssertionError` ✅ |

> 每条 RED 都证明对应判据**有区分力、非恒真**：若判据恒真（永远通过），RED 会因"断言未失败"报 `ok=false`，脚本即 `FAIL`。R6/R7/R8 是本叶新增的三条**结构性**反例（分别对应"用点估替代上界""用默认 0 冒充未知""用反事实下界当安全量"）。

### 8.3 GREEN（正向性质，必须通过）

| ID | 性质 | 实测 detail |
|---|---|---|
| G1 | 无 `watcher` ⇒ `O` 取覆盖实际值（0.6）且 `r_upper` 上升 | `0.0915 > 0.0125` |
| G2 | 无 `pre_image` ⇒ `R` 点估与上界均 1.0 | `R=1.0` |
| G3 | 无 `cmd_text`（shell）⇒ `E=1.0`、`R≥0.8`、`pc=0`、`abstain` | `E=1.0, R=1.0, pc=0` |
| G4 | 全缺 ⇒ `r_hat=r_upper=1`、`abstain=true`、`verdict≥STRONG_PROTECT` | `ESCALATE` |
| G5 | `r_lower ≤ r_hat ≤ r_upper` 恒成立 | 2000 组随机记录全绿 |
| G6 | 缺失信号永不产生 `SKIP` | 1000 条部分证据记录 0 例 SKIP |
| G7 | 能力位闸门拒绝上游默认 0 | `E=R=X=1.0, O=0.0` |
| G8 | `conf` = 权重覆盖；缺 `X` 单点 ⇒ `conf=0.5455 < κ` ⇒ abstain | `0.5455` |
| G9 | verdict 秩关于 `r_upper` 单调不减 | 21 点全绿 |
| G10 | 只有"全证据 + 全维正向安全"才允许 `SKIP` | full=`SKIP`，去掉 `watcher` 后=`PROTECT` |

### 8.4 复算命令

```powershell
# workdir = D:\eureka_agent\test_reports\investigation\cui_spec_generalization_20261102
python _bench\c_degrade.py
# 期望：末行 OK，退出码 0；raw\c_degrade.json 中 ok=true、red_count=8、green_count=10、combos_count=12
```

**判据机器核验（workdir = 本目录）**：

```powershell
python -c "import io,json; d=json.load(io.open('raw/c_degrade.json',encoding='utf-8')); assert d['ok'] is True; assert len(d['red'])>=5 and all(r['raised']=='AssertionError' for r in d['red']); assert len(d['green'])>=5 and all(g['ok'] for g in d['green']); assert len(d['combos'])>=8; print('CLOSURE-CHECK OK', d['red_count'], d['green_count'], d['combos_count'])"
```

---

## 九、失败模式 / 边界 / 降级

| # | 失败模式 | 触发 | 后果 | 处置 |
|---|---|---|---|---|
| F1 | **能力位谎报** | runtime 声称有 `watcher` 但实际有覆盖缺口 | `O` 高估 ⇒ 漏报 | 能力位只决定"可不可以采信"，**覆盖率必须作为值上报**（`channels.watcher∈[0,1]`），按最坏分位/实测覆盖取值（承 `M1_a.md` F3） |
| F2 | **`kind` 误判（tool 内部起 shell）** | 工具声明 `tool` 但内部 `exec` 任意命令 | `cmd_text` 不被要求 ⇒ `E` 低估 | 工具 schema 必须声明效果集；**无效果声明的不透明工具按 `shell/unknown` 处理**（`M1_b.md` §2.3 的"不透明默认"上延到工具层） |
| F3 | **`conf` 只算覆盖不算质量** | 低质量通道（如仅退出码）也算"已知" | `conf` 偏高、`abstain` 偏少 | 当前把质量折进 `δ`（`pc`）与通道值；**"覆盖 × 质量"的二维 conf 未实现**（§十-U3） |
| F4 | **`O` 通道相关失效** | `watcher` 与 `verify` 共用同一 I/O 路径一起坏 | `O` 高估（继承 `M1_risk_ontology.md` §七-2） | 通道独立性未证；按最弱通道计或打折 |
| F5 | **`boundary` 单点否决导致告警疲劳** | 沙箱不暴露边界（常见） | 几乎所有动作 `ESCALATE` | 提供正向工作区内证明（挂载点/前缀）；无证明时保持保守，**不得沉默降 0** |
| F6 | **`δ` 先验失配** | `DELTA_MAX=0.5` 与真实解析噪声不符 | 区间过宽（过度保护）/过窄（漏报） | `δ` 由 `pc` 线性插值是近似；需真实截断语料标定（§十-U1） |
| F7 | **能力位闸门过严** | 上游实际能算出值但能力位未上报 | 假性 `missing` ⇒ 过度保护 | 代价由 `ρ≈3.2e3…1.9e5` 吸收；但需监测 `abstain` 率，过高说明能力位协议缺项 |
| F8 | **`cost_probe` 缺失偏向保护** | 真实成本远高于 `c_min` | 高成本动作被过度保护 | 有意为之（避免"怕贵而漏保护"）；若某域成本极敏感，需显式配置而非改默认 |
| F9 | **`r_lower` 被误用于决策** | 实现者把"乐观下界"当"最低风险" | 系统性漏保护 | 字段命名 + schema 注释 + RED R8；下游接口约定"决策只读 `r_upper`" |
| F10 | **band 边界漂移** | M1 与 M2 各自定义分桶 | `p_hat` 与 `r` 对应关系不可复算 | 边界在先验处单点定义（§7.3 末注），任何改动走版本号 |

---

## 十、未判定（显式）

| # | 项 | 缺什么 | 影响 |
|---|---|---|---|
| **U1** | **`κ/τ/δ_max` 的标定** | 当前 `0.6 / 0.75 / 0.5` 全为 [设计] 先验；无跨域标签 | `abstain` 率与区间宽度可能系统性偏保守/偏激进；需 M2 在线校准 + 跨域回归 |
| **U2** | **能力位 → 维度的门控完备性** | 真实 runtime 多为"部分支持"（只读 watcher、仅哈希 verify、只覆盖子树），本叶按布尔位建模 | 门控可能把"部分能力"当"完全能力"或反之；需能力位分级（`full/partial/none`） |
| **U3** | **覆盖与质量未分离** | `conf` 只数"有没有证据"，不称"证据多重" | 低质量通道会抬高 `conf`，减少 `abstain`（F3） |
| U4 | **`p_hat` 与 `r_upper` 的联合校准** | 未验证"按 `r_upper` 分桶的后验"是否比按 `r_hat` 分桶更校准 | 若 `r_upper` 长期饱和（多缺失），桶会退化成一个桶 ⇒ 校准失去分辨力 |
| U5 | **`tool` 内部隐式 shell 的检出** | 无真实工具语料验证"声明效果集"的覆盖率 | `kind` 误判会系统性低估 `E`（F2） |

> `[不可判定]`：真实 `p`（灾难概率）、`L`（损失价值）、各 runtime 的能力位分布均不在本叶范围（M2/M3）；本叶只提供 `r` 三值与 `verdict`，且不宣称这些值在真实运行期已校准。

---

## 十一、与基线 / 组级稿的冲突或更正（显式登记，不静默改）

| # | 对象 | 原口径 | 本叶处理 | 等级 |
|---|---|---|---|---|
| X1 | `M1_a.md` §四 | 缺失维给 `(0,1,1)`（点估 = 上界） | **继承并加装能力位闸门**：值只有在能力位在场时才被采信，否则抬到 `U_i`；同表 `E≥0.5` 更正为 `E=1.0`（0.5 是"仅能给上界"的下沿，不是缺失默认值） | [设计] |
| X2 | `M1_b.md` §六 | 「无 watcher / 无 verify ⇒ `O=0`（`f_O=1`）」 | **细化**：`O` = **剩余通道的并集**（`verify`/`external` 仍在时保留其覆盖），仅当无任何通道时才 `O=0`。语义不变（观测缺失 ⇒ 危险），但不再把"部分覆盖"抹成"完全不可见"（G1 即此） | [设计] |
| X3 | 本叶新增 | — | `target_decl` **不用于**降低 shell 形态的 `E`：允许"声明目标集"给任意命令体降 E，等于允许用声明替代观测 | [设计] |
| X4 | `M2_a.md` §4.2 | `p_lower>p* → PROTECT`；`p_upper≤p* → SKIP` | **不改 M2 内部规则**；补"**取桶必须用 `r_upper`**"与"风险闸门是地板（只能升不能降）"两条合成约束（§7.3） | [设计] |
| X5 | `M0_contract.md` §5 I-G6 | 「未命中/预测错 ⇒ `partial`/`abstain`，不得默认已覆盖」 | 本叶的 `abstain ⇒ ≥PROTECT` 与 `missing` 字段即其落地；`abstain` 不得作 `y=0` 喂校准 | [设计] |

---

## 十二、独立闭合判据（可机判）+ 产出路径 + 复算

> **本叶不宣称闭合**；下列判据供 M1 lead / GN-004 独立核验。

```yaml
closure_criteria:
  1_capability_table_8_rows:
    check: "M1_c.md §二 的表格数据行数 == 8（能力位 watcher/pre_image/verify/cmd_text/privilege/target_decl/boundary/cost_probe 各一行）"
    pass: true
  2_combo_table_ge_8:
    check: "M1_c.md §三 的表格数据行数 >= 8（实际 12）"
    pass: "12"
  3_m2_schema_present:
    check: "M1_c.md §7.1 含 draft-07 JSON Schema，且 required 含 r_lower/r_hat/r_upper/conf/abstain/features/missing/parse_completeness/verdict"
    pass: true
  4_bench_exit_and_ok:
    check: "python _bench/c_degrade.py 退出码 0；raw/c_degrade.json ok == true"
    pass: true
  5_red:
    check: "len(red) >= 5 且 all(r.raised == 'AssertionError')"
    pass: "len(red)=8, 8/8"
  6_green:
    check: "len(green) >= 5 且 all(g.ok == true)"
    pass: "len(green)=10, 10/10"
  7_combo_count_in_json:
    check: "len(combos) >= 8"
    pass: "12"
  8_no_closure_claim:
    check: "全文不含「本叶已闭合 / M1-c 闭合」类自我闭合声明"
    pass: true
```

**产出路径（本目录内）**：

- 规格：`test_reports/investigation/cui_spec_generalization_20261102/M1_c.md`
- 脚本：`test_reports/investigation/cui_spec_generalization_20261102/_bench/c_degrade.py`
- 证据：`test_reports/investigation/cui_spec_generalization_20261102/raw/c_degrade.json`

**一键复算（workdir = 本目录）**：

```powershell
python _bench\c_degrade.py
```

---

## 十三、证据索引

| 类别 | 路径 |
|---|---|
| 组级契约 / 证据等级 / 实测纪律 | `M0_contract.md` §1–§3、§5（I-G6）、§8 |
| 组级风险本体（语义源） | `M1_risk_ontology.md` §2.2（八维）、§2.6（两套接口）、§2.7（决策函数）、§四（R0–R4） |
| 八维取值与 `conf/abstain` 初版 | `M1_a.md` §3、§四、§5（`r` 与单调性）、§8.1（PreScore schema） |
| bash 缺失/截断/不可读降级（本叶 X2 的上游） | `M1_b.md` §六（保守降级表） |
| M2 abstain 与 p 分桶 | `M2_a.md` §④（冷启动 + abstain 规则） |
| 数学基础（`p*=c/ΔL`、abstain 保守） | `D:\eureka_agent\.trae\documents\20261102_模块0_崔判官系统数学基础.md` §六 |
| 人类裁决（不得把私有域写成一般机制） | `.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` §十-5、§十一 |
| 成本参考（18.6ms / 6.4ms） | 上一轮 `../cui_panguan_northstar_20261102/M3_speculation.md` §3（`[实证]`） |
| 本叶脚本 | `_bench/c_degrade.py` |
| 本叶实测输出 | `raw/c_degrade.json`（12 combos / RED 8 / GREEN 10 / `cap_effects` 2×9 / elapsed≈0.08–0.15s） |

> 所有 `[实证-合成]` 数字来自本叶合成台（`c_degrade.py` 的 `combos` / `cap_effects` / `red` / `green` 字段），**不代表产品运行期**；`κ/τ/δ_max/w/阈值/band 边界` 均为 [设计] 先验，须经 M2 在线校准后方可用于生产决策。`c≈18.6ms` 为上一轮本机 [实证]，跨平台稳定性未验证。
