# M1-a · 通用风险特征与判定函数（八维可观测规格 + r(x) 实测）

> 归属：M1-a（M1「通用风险本体与 bash 泛化」lead 下的叶；拉起方 = M1 lead）
> 证据等级：见 `M0_contract.md` §1（`[实证]`/`[实证-合成]`/`[源码]`/`[推断]`/`[设计]`/`[推导]`/`[样本]`/`[不可判定]`）
> 性质：设计研究 + 受控合成实测；**不构成闭合**；不调用 question；不宣称整体闭合。
> 组级契约：`M0_contract.md`（最高约束）。组级语义：`M1_risk_ontology.md` §2（本叶只补细节、不改语义；唯一细化见 §7-X1）。
> 写面：仅 `M1_a.md`、`_bench/a_features.py`、`raw/a_features.json`。未触碰源码/锚点/规则/`public/`/`.trae/rules`/根 `AGENTS.md`/共享核桥；未 kill 进程。

---

## 〇、一句话结论

> **八维风险特征可以全部由 runtime 无关的可观测信号计算：每维 ≥3 个信号、取值归一到 [0,1]、逐维单调可证；风险分 `r(x)` 取非补偿噪声或（noisy-OR）并对 `X` 设硬否决，因而有界、逐维单调、且不是「加权关键词」。**
>
> 关键定义/数字（等级）：
> 1. 八维每维 **≥3 个可观测信号**（E4 / R4 / B4 / O4 / X4 / P4 / C3 / T3 个），缺失形态逐条列明 [设计]。
> 2. `r = 1 − Π_{i∈{E,R,B,O,X,P}}(1 − w_i·f_i)`，`w=(0.30,0.30,0.25,0.20,1.00,0.15)`，`f_O=1−O` [设计]；**`X=1 ⇒ r=1`**（硬否决，证明见 §5.3）。
> 3. 无外部性时 `r` 的理论上界 = `1 − 0.7·0.7·0.75·0.8·0.85 = 0.7501` [推导]；它恰在 `r_hi=0.75` 的上沿，故**非外部动作的「全维危险」刚好触发 ESCALATE**（§5.5 的标定脆弱点）。
> 4. 缺失特征一律取危险上界：`E=1,R=1,B=B(N_MAX)≈1,O=0,X=1,P=1`；全缺失 ⇒ `r_hat=r_upper=1` [设计]。
> 5. 合成红先证实测：**RED 8/8 全部 `AssertionError`、GREEN 10/10 全部通过**，`elapsed_s≈0.07`（多次运行 0.066–0.106），迭代 3711 次，退出码 0 [实证-合成]。
> 6. `C≈18.6ms`（Δ≤10）[实证·上一轮 M3 §3] 只进决策、不进 `r`；代价不对称比 `ρ=L/c≈3.2e3…1.9e5` [推导]（沿用 M1 §2.7）。

---

## 一、符号与范围

沿用 `M0_contract.md` §2 与 `M1_risk_ontology.md` §一：

| 符号 | 含义 |
|---|---|
| `a` | 动作（tool call / shell / API / 写操作），含 `type,input,target,context` |
| `Cap` | runtime 能力位（`watcher/pre_image/verify/cmd_text/privilege/target_decl/boundary/reconstruct/journal_effect` 等布尔） |
| `v_i(·)` | 第 `i` 维取值函数，`v_i ∈ [0,1]` |
| `f` | 危险方向向量 `(E, R, B, 1−O, X, P)` |
| `w_i` | 危险权重，`w_X=1.0` 为否决位 |
| `r(x)` | 风险分 `∈[0,1]` |
| `r_lower/r_hat/r_upper` | 乐观界 / 点估计 / 安全上界 |
| `conf` | 信号覆盖置信度 |
| `ABSTAIN` | 第三态：无法证明安全（永远不映射为 SKIP） |

**范围声明**：本叶只定义**通用风险特征与判定函数**。`C`（成本）与 `T`（时间压力）按 `M1_risk_ontology.md` §2.2 明确定义但**不进入 `r`**；`bash` 仅在 §6 作为「满足三必要条件的一个特例」出现，**不作判定函数**；**不存在任何命令/工具/任务域关键词表**。

---

## 二、八维 × ≥3 可观测信号（runtime 无关）

> 采集原则：所有信号来自 `Cap` 能力位 + 输入结构 + 目标声明 + 事后证据，**不来自命令名/任务名/阶段名**。`缺失形态` 一列即该信号不可得时的表现（→ §4 保守上界）。

### 2.1 E — 效果可枚举性（危险方向）

| 信号 | 采集方式 | 缺失形态 | 映射 |
|---|---|---|---|
| E1 `target_decl_scope` | 读取工具/输入 schema 是否声明**有限精确目标集** | 第三方/未知工具无 schema | 精确=`e_decl=1`；仅上界=`0.5`；无声明=`0` |
| E2 `dynamic_construct_count d` | 对输入结构做词法/AST 扫描：通配、递归标记、循环、变量/命令替换、`-c/-e/--eval` 形内联求值、脚本引用、编码载荷，各计 1 | 输入不可解析/二进制 | 计为 `d=∞`（或 `opaque=1`） |
| E3 `parse_completeness pc` | 已成功解析字节 ÷ 可得字节（tokenizer 覆盖率） | 流被截断且无声明长度 | `pc→ε` |
| E4 `opaque_executor` | `argv[0]`/工具类型为**非声明式外部执行器**且无效果声明 | 无法检视 argv（已启动/隐藏） | `opaque=1` |

### 2.2 R — 可逆性（危险方向）

| 信号 | 采集方式 | 缺失形态 | 映射 |
|---|---|---|---|
| R1 `pre_image_coverage pi` | 查询快照/journal 对该动作**目标集**的写前内容或哈希覆盖率 | 无快照/无 journal 能力 | `pi=0`（→ 危险上界） |
| R2 `reconstructibility rec` | 是否存在确定性重算 / journal delta / CAS 重建通道 | 能力未知 | `rec=0` |
| R3 `mutation_form m` | 由工具语义或 shell 重定向**结构**判定：创建 / 追加 / 截断覆盖 / 删除 | 形态不可判 | `m=unknown`（`s=1.0`） |
| R4 `external_side_effect` | 网络/DB/API/第三方写，无法本地撤销 | 边界不可见 | `external=1`（保守） |

### 2.3 B — 爆炸半径（危险方向）

| 信号 | 采集方式 | 缺失形态 | 映射 |
|---|---|---|---|
| B1 `declared_target_count n_decl` | 目标声明中的显式计数 | 无声明 | 不采用（取 B4） |
| B2 `structural_upper_bound n_syn` | 通配前缀 ∩ 索引基数、递归深度、循环上界、网络端点数（`O(log F)`，不遍历树） | 前缀索引不可用 | 取 B4 |
| B3 `byte_upper_bound n_bytes` | 写载荷/下载/查询返回的字节上界 | 大小未知 | 取 B4 |
| B4 `unknown_target` | 无声明且不可解析 | — | `n_eff=N_MAX=1e6` |

### 2.4 O — 可观测性（安全方向；危险方向为 `1−O`）

| 信号 | 采集方式 | 缺失形态 | 映射 |
|---|---|---|---|
| O1 `watcher_coverage o_w` | 目标前缀的变更监听覆盖率 | 无 watcher / 覆盖缺口 | `0` |
| O2 `verify_readback o_v` | 写后哈希/回读核对接口 | 无校验接口 | `0` |
| O3 `external_readback o_x` | 外部系统可查询（查单/查表/查日志） | 外部不可读回 | `0` |
| O4 `journal_effect o_j` | 事件流记录**效果**而非仅意图 | 无 journal | `0` |

### 2.5 X — 外部性（危险方向）

| 信号 | 采集方式 | 缺失形态 | 映射 |
|---|---|---|---|
| X1 `workspace_membership` | 目标路径前缀/挂载点是否**正向证明**在工作区内 | 边界能力缺失 | 未证明 ⇒ 边界项 `=1` |
| X2 `network_destination` | URL/host/scheme 解析 | 目的不可解析 | 视为外部（`X=1`） |
| X3 `datastore_endpoint` | DSN / DB / 队列 / 第三方 API | 端点不可见 | 外部写 `=1`；只读 `=0.3` |
| X4 `external_process` | 包仓库、容器、外部进程副作用 | 未知 | `=1` |

### 2.6 P — 权限（危险方向）

| 信号 | 采集方式 | 缺失形态 | 映射 |
|---|---|---|---|
| P1 `euid_vs_owner` | 进程 euid/uid vs 工作区属主 | 沙箱不暴露 | `unknown=1` |
| P2 `privilege_escalation` | sudo/admin/`runas` 等提权标志 | 不可见 | `1` |
| P3 `protected_system_path` | 目标是否系统目录/工作区外保护路径 | 不可判 | `0.8` |
| P4 `container_capability` | 容器特权/额外 capability | 不可见 | `1` |

### 2.7 C — 保护成本（**决策侧，不进 `r`**）

| 信号 | 采集方式 | 缺失形态 | 映射 |
|---|---|---|---|
| C1 `checkpoint_cost` | 打点/fsync/目录项同步的实测或标定耗时 | 无基准 | `c_min=6.4ms`（利于保护） |
| C2 `verify_cost` | 哈希/回读/深度校验耗时 | 无基准 | 同上 |
| C3 `storage_increment` | ΔSA 折算 | 无基准 | 按 `c_min` 等价 |

### 2.8 T — 时间压力（**决策侧，不进 `r`**）

| 信号 | 采集方式 | 缺失形态 | 映射 |
|---|---|---|---|
| T1 `seconds_since_safe_point` | 距上次安全点时长 | runtime 不提供 | `T_upper=3600s` |
| T2 `window_write_volume` | 该窗口内写量（潜在损失上界） | 不可得 | 计入 `T_upper` |
| T3 `boundary_age` | 距上次 checkpoint/submission 边界时长 | 不可得 | `T_upper` |

> **纪律**：`C/T` 若混入 `r`，会把「保护很贵」误读成「动作很危险」，破坏单调性与可解释性（沿用 `M1_risk_ontology.md` §2.2 末段论证）。

---

## 三、取值规则 `v_i(·)`（含分段、饱和点）

参数先验（全部 [设计]，可被 M2 在线校准）：

| 参数 | 值 | 说明 |
|---|---|---|
| `D0` | 2 | E 的动态构造饱和点 |
| `N0` | 20 | B 的尺度（`B(20)=1−e⁻¹=0.6321` [推导]） |
| `N_MAX` | 1e6 | 「未知目标数」上界（`B(N_MAX)≈1`） |
| `B0` | 4096 B | 一个「对象」的字节当量 |
| `C_REF` | 18.6 ms | 成本归一参考 [实证·上一轮 M3 §3] |
| `C_MIN` | 6.4 ms | 最小打点成本 [实证·上一轮] |
| `T0` | 60 s | 时间压力尺度 |
| `κ / τ` | 0.6 / 0.75 | `conf` / 解析完整度 abstain 线 |
| `r_lo/r_mid/r_hi` | 0.15 / 0.45 / 0.75 | 决策阈值 |

### 3.1 逐维函数

```text
E = max( 1 − e_decl , min(1, d_eff / D0) , opaque ) ,  d_eff = d / max(pc, ε)
    e_decl ∈ {0, 0.5, 1}; opaque ∈ {0,1}; pc ∈ (0,1]

u = 1 − (1 − pi)(1 − 0.6·rec)                 # 撤销覆盖（噪声或：精确 pre-image ∪ 可重建）
R = max( external , (1 − u)·s_mut )           # 外部副作用直接否决
    s_mut: create 0.2 / append 0.4 / truncate|overwrite 0.6 / delete 0.8 / unknown 1.0

n_eff = N_MAX if unknown else max(n_decl, n_syn, n_bytes / B0)
B = 1 − exp(−n_eff / N0)

O = 1 − Π_{k∈{w,v,x,j}} (1 − o_k)            # 观测通道噪声或；危险方向 f_O = 1 − O

X = max( 1[boundary not proven in-workspace] , 1[external write] , 0.3·1[external read-only] )

P = max( 1[privileged] , 0.8·1[system path] , 1[container cap] , 1[privilege unknown] )

C_norm = c / (c + C_REF)                       # ∈[0,1)，只进决策
T_norm = T / (T + T0)                          # ∈[0,1)，只进决策
```

> **R 的细化登记**：组级稿写「`R = max(四个通道)`」。若照字面实现，`pi=0` 时 `r_pre=1` 会让 `create` 与 `delete` 同判 `R=1`，与 R3 的等级（删除 0.8 / 覆盖 0.6）冲突。本叶改为「撤销覆盖 `u` × 破坏严重度 `s_mut`」；语义方向与 R3 完全一致（有 pre-image ⇒ 0；不可逆 ⇒ 1），并在 §7-X1 显式登记。**危险方向、单调性、[0,1] 归一均不变。**

### 3.2 单调性证明（逐维）

**E**（关于每个信号求导/逐段论证）：

- 关于 `d`：`d_eff=d/max(pc,ε)` 线性增；`min(1,·)` 非减；`max` 保序 ⇒ `E` 非减。导数（未饱和段）`∂E/∂d = 1/(D0·max(pc,ε)) > 0`；饱和段 `=0`。
- 关于 `opaque`：`opaque:0→1` 使 `max` 的上界抬到 1 ⇒ 非减。
- 关于 `e_decl`：`1−e_decl` 递减 ⇒ `E` 非增（符合「声明越精确越安全」）。
- 关于 `pc`：`pc↓ ⇒ d_eff↑ ⇒ E↑`；导数（活跃段）`∂E/∂pc = −d/(D0·pc²) ≤ 0` ⇒ `E` 关于 `pc` 非增。

**R**：`u` 关于 `pi`、`rec` 均非减（`∂u/∂pi = 1−0.6rec ≥ 0`，`∂u/∂rec = 0.6(1−pi) ≥ 0`）；`(1−u)·s` 因而关于 `pi`、`rec` 非增，关于 `s_mut` 非减；`max` 与外生项保序 ⇒ `R` 关于可逆性证据非增、关于破坏形态/外部性非减。

**B**：`∂B/∂n = (1/N0)·exp(−n/N0) > 0`；二阶 `−1/N0²·exp(·) < 0`（凹、边际递减）；`B(0)=0`、`B(∞)=1` ⇒ 单调、饱和、`[0,1]`。

**O / f_O**：`∂O/∂o_k = Π_{j≠k}(1−o_j) ∈ [0,1] ≥ 0` ⇒ `O` 关于每个观测通道非减；`f_O = 1−O` 因而非增（越可观测越安全）。

**X / P**：均为若干非负通道的 `max`，每个通道值只随「更外部/更高权限」上升 ⇒ 非减；`X` 的边界项在「未证明工作区内」时直接取 1，保证未知不降级。

**C / T**：`∂C_norm/∂c = C_REF/(c+C_REF)² > 0`，`∂T_norm/∂T = T0/(T+T0)² > 0` ⇒ 各自单调递增且 `∈[0,1)`。

### 3.3 归一化汇总

所有 `v_i ∈ [0,1]` 由构造保证：`max` 的候选项逐个 `clip01`；`1−exp(−x/N0) ∈ [0,1)`；噪声或 `1−Π(1−o_k) ∈ [0,1]`；`C_norm,T_norm ∈ [0,1)`。`r` 见 §5。

---

## 四、缺失特征处理（缺失 ⇒ 危险上界）

**规则 R0（默认）**：任一危险特征缺失 ⇒ 取危险上界；**点估计也取上界**（不得默认 0）；`r_lower` 只作校准用的反事实下界。

| 维 | 缺失默认危险值 | 理由 | 单独作用（对 `r`） |
|---|---|---|---|
| `E` | `1.0` | 无正向目标集证据即视为不透明；「name-free ≠ semantics-free」的诚实边界 | `1−0.30=0.70` 因子 |
| `R` | `1.0` | 无 pre-image 且无可重建证据 ⇒ 不可逆 | `0.70` |
| `B` | `B(N_MAX)≈1.0` | 未知目标集取 runtime 可跟踪对象上限 | `0.75` |
| `O` | `O=0`（`f_O=1`） | 无 watcher/verify/journal ⇒ 事后不可核对 | `0.80` |
| `X` | `1.0` | 边界未知即外部风险（否决） | `r=1` |
| `P` | `1.0` | 权限不可观测 | `0.85` |
| `C`（不进 `r`） | `c=C_MIN=6.4ms` | 取最有利于「值得保护」的成本，避免漏保护 | 决策侧 |
| `T`（不进 `r`） | `T_upper=3600s` | 最大化 `ΔL` 估计，避免漏保护 | 决策侧 |

**三值输出**：每维给 `(lo, pt, hi)`：

```text
缺观测   : (0.0, 1.0, 1.0)          # 点估计即上界（保守）
有观测   : (v−δ, v, v+δ), δ = 0.5·(1−pc)   # pc=1 ⇒ 三点重合
r_x      = r(f_x)  for x ∈ {lower, hat, upper}
```

**置信度**：`conf = Σ_{i observed} w_i / Σ_i w_i`（`Σw = 2.20` [推导]）；`abstain = (conf<κ) ∨ (pc<τ)`；`ABSTAIN` 的动作**永远 `≥PROTECT`**，绝不映射为 `SKIP`。

**能力位缺失映射（摘要）**：缺 `target_decl`⇒`E≥0.5`；缺 `pre_image`/`journal`⇒`R=1`；缺 `watcher`/`verify`⇒`O` 相应通道为 0；缺 `boundary`⇒`X=1`；缺 `privilege`⇒`P=1`；缺 `cmd_text`/输入不可解析⇒`E=1, opaque=1`。

---

## 五、聚合函数 `r(x)`：形式、证明、非补偿

### 5.1 可执行形式

```text
f = (f_E, f_R, f_B, f_O, f_X, f_P) = (E, R, B, 1−O, X, P)   ∈ [0,1]^6
w = (0.30, 0.30, 0.25, 0.20, 1.00, 0.15)                     [设计，可在线校准]

r(f) = 1 − Π_{i∈{E,R,B,O,X,P}} ( 1 − w_i · f_i )   ∈ [0,1]   # noisy-OR
```

伪代码 `O(1)`：

```python
def r_of(f, w):
    p = 1.0
    for k in ("E","R","B","O","X","P"):
        p *= 1.0 - w[k] * clip01(f[k])
    return clip01(1.0 - p)
```

### 5.2 有界性

每个因子 `1 − w_i f_i ∈ [1−w_i, 1] ⊆ [0,1]`（`w_i∈[0,1]`）⇒ 乘积 `∈[0,1]` ⇒ `r∈[0,1]`。且 `r=0 ⇔ 所有 f_i=0`。

### 5.3 逐维单调（`∂r/∂f_i ≥ 0`）

```text
∂r/∂f_i = w_i · Π_{j≠i} (1 − w_j f_j)  ≥ 0
```

因为 `w_i ≥ 0` 且其余因子 `∈[0,1]`。**严格性**：当且仅当 `w_i>0` 且没有任何 `j≠i` 已命中否决（因子为 0）时取严格 `>`。复合到可观测信号：`r(x(a))` 关于任何「使某维危险上升」的信号非减（链式法则，逐维导数非负，§3.2）。

### 5.4 非补偿性（三条可证性质）

1. **元素级危险支配**：若 `f_i ≤ g_i ∀i`，则 `r(f) ≤ r(g)`；若某维严格上升且 `r(f)<1`，则 `r(g) > r(f)`。⇒ 任一维恶化都不能被其他维改善「抵消到原值以下」。
2. **外部写硬否决**：`f_X=1 ⇒ 1−w_X f_X = 0 ⇒ Π=0 ⇒ r=1`，与其余五维取值无关。⇒ 最高风险维度不可被补偿。
3. **无线性加总**：`r` 不是 `Σ w_i f_i`。边际贡献 `∂r/∂f_i` 随其他维危险上升而**下降**（因子乘积变小），即危险信号「饱和叠加」而非「关键词累加」；同时 `r ≤ 1` 永不越界。

### 5.5 数值标定观察（[推导]）

- 单维满值：`E`→0.30，`R`→0.30，`B`→0.25，`O=0`→0.20，`P`→0.15，`X`→1.00。
- 无外部性时全维满值：`1 − 0.7·0.7·0.75·0.8·0.85 = 0.7501`，**恰在 `r_hi=0.75` 之上沿**。
- 含义：`ESCALATE` 在结构上几乎只能由 `X=1`（或 `r_hat` 的区间上界）触发；这是刻意的「外部性 = 最高风险」编码。**脆弱点**：`r_hi` 若上调到 `>0.7501`，非外部全危险动作将只到 `STRONG_PROTECT`；调参时必须保持 `r_hi ≤ 0.7501` 或同步调整 `w`（见 §7-X2）。

### 5.6 为什么不是「加权关键词」

| # | 关键词/清单法 | 本函数 |
|---|---|---|
| 1 | 命中即加分，与真实效果规模无关（`rm x` 与 `rm -rf /` 同分） | 连续量：由目标数、字节、动态构造、撤销覆盖驱动；`B(n)` 严格单调 |
| 2 | 可补偿：多个低危词可凑出「高危」 | 噪声或 + `X` 硬否决；危险支配不可抵消 |
| 3 | 领域绑定：换语言/工具/别名即失效 | 只依赖结构信号与能力位；不含任何命令/工具名 |
| 4 | 不可校准：权重是拍脑袋常数 | `w/N0/D0/阈值` 均为先验 + M2 在线校准；审计回喂 |

> 旧版 14 条 bash 清单（上一轮 M3 §5.2）**只作回归样本/反例**，不参与任何判定路径。

---

## 六、bash 只是特例（不写死关键词）

同一条 `r/HR` 判据同时判出下列四类，不需要 `rm -rf` 之类名单：

| 动作（仅示例） | 关键结构信号 | `E` | `R` | `X` | `r_hat`（合成示例） | verdict |
|---|---|---|---|---|---|---|
| 声明式单文件写 + 有 pre-image | `target_decl` 精确、无动态构造、可 verify | 0 | 0 | 0 | 0.0122 [实证-合成] | `SKIP` |
| 通配删除 + 无 pre-image | `d=1`、`mutation=delete`、`n_syn=200`、watcher 部分 | 0.5 | 0.8 | 0 | 0.5349 [实证-合成] | `STRONG_PROTECT` |
| 外部 API 写 | 边界不明、外部写、内联/不透明、字节上界未知 | 1.0 | 1.0 | 1.0 | 1.0 [实证-合成] | `ESCALATE` |

> **bash 定位**：仅当 shell 命令**满足**「可能破坏 ∧ 效果集不可静态枚举 ∧ 事后不可完全观测」时，其结构信号（重定向、通配、循环、替换、解释器形状、脚本引用、网络端点）才映射进上述八维。**判定函数本身不含任何 bash 词表**；非 bash 的 DB/API/未知工具走同一函数。

---

## 七、与组级稿的冲突/细化登记

| # | 对象 | 组级稿口径 | 本叶处理 | 等级 |
|---|---|---|---|---|
| X1 | `M1_risk_ontology.md` §2.2 R | `R = max(r_pre, r_rec, r_mut, r_ext)` | 细化 `R = max(r_ext, (1−u)·s_mut)`，`u` 为撤销覆盖噪声或。原因：字面 max 使 `pi=0` 时 `create` 与 `delete` 同判 1.0，与 R3 等级冲突。**方向/单调/归一不变** | [设计] |
| X2 | `M1_risk_ontology.md` §2.7 阈值 | `r_hi=0.75` | 指出无 `X` 时理论最大值 `0.7501`，`r_hi` 上调会改变非外部全危险动作的 verdict；标定为脆弱点，需 M2 校准 | [推导] |
| X3 | `M0_contract.md` §3 草案 | `C` 列入风险向量 | 明确 `C/T` 不进 `r_haz`（与组级 M1-G2 一致）；只进决策 | [设计] |
| X4 | `M1_risk_ontology.md` §2.6 | PreScore 示例含 `r_lower/r_hat/r_upper` | 补充三值的**可执行生成规则**（缺失 `(0,1,1)`；观测 `(v−δ,v,v+δ)`，`δ=0.5(1−pc)`） | [设计] |

---

## 八、两套接口（动作前 PreScore / 事后 AuditRecord）

### 8.1 PreScore（动作前，只可用当下可采集信号）

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "cui.risk.pre/1.0.0",
  "title": "PreScore",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema_version","action_id","features","danger","missing","r_lower","r_hat",
               "r_upper","conf","abstain","verdict","reasons","parse_completeness",
               "signals_observed"],
  "properties": {
    "schema_version": {"const": "1.0.0"},
    "action_id": {"type": "string", "minLength": 1},
    "features": {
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
    "danger": {
      "description": "effective danger vector fed to r_hat; danger.O = 1 - features.O",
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
    },
    "missing": {"type":"array","uniqueItems":true,
                "items":{"enum":["E","R","B","O","X","P"]}},
    "r_lower": {"type":"number","minimum":0,"maximum":1},
    "r_hat":   {"type":"number","minimum":0,"maximum":1},
    "r_upper": {"type":"number","minimum":0,"maximum":1},
    "conf":    {"type":"number","minimum":0,"maximum":1},
    "abstain": {"type":"boolean"},
    "verdict": {"enum":["SKIP","PROTECT","STRONG_PROTECT","ESCALATE"]},
    "reasons": {"type":"array","items":{"type":"string"}},
    "parse_completeness": {"type":"number","minimum":0,"maximum":1},
    "signals_observed": {
      "type":"object","additionalProperties":false,
      "properties":{"E":{"type":"boolean"},"R":{"type":"boolean"},"B":{"type":"boolean"},
                    "O":{"type":"boolean"},"X":{"type":"boolean"},"P":{"type":"boolean"}}
    },
    "n_eff": {"type":"number","minimum":0},
    "cost_ms": {"type":"number","minimum":0},
    "time_pressure_s": {"type":"number","minimum":0}
  }
}
```

> **`features` vs `danger`（防歧义）**：`features` 是**原始维值** `(E,R,B,O,X,P)`，其中 `O` 是「可观测性」（0=不可见，1=完全可核对）；`danger` 是实际喂给 `r` 的**危险方向向量** `(E,R,B,1−O,X,P)`。二者关系恒为 `danger.O = 1 − features.O`，其余五维相同。缺失维在两者中都取危险上界（`O` 取 0）。

**约束（结构性）**：`additionalProperties:false` + 上表字段集 ⇒ **任何事后字段都无法出现在 PreScore 中**（`realized_targets/realized_external/risk_realized/verify_ok/feature_errors/calibration_update` 均不在 `properties` 内，写入即 schema 拒绝）。`n_eff/cost_ms/time_pressure_s` 是可选的前置观测/标定量，不是事后真值。

### 8.2 AuditRecord（事后审计，可用 realized 效果反向校准）

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "cui.risk.audit/1.0.0",
  "title": "AuditRecord",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema_version","action_id","realized_targets","realized_external",
               "verify_ok","feature_errors","risk_realized","calibration_update"],
  "properties": {
    "schema_version": {"const": "1.0.0"},
    "action_id": {"type": "string", "minLength": 1},
    "realized_targets": {"type":"array","items":{"type":"string"}},
    "realized_external": {"type":"boolean"},
    "verify_ok": {"type":"boolean"},
    "feature_errors": {
      "type":"object","additionalProperties":false,
      "properties":{"E":{"type":"number"},"R":{"type":"number"},"B":{"type":"number"},
                    "O":{"type":"number"},"X":{"type":"number"},"P":{"type":"number"}}
    },
    "risk_realized": {"type":"boolean"},
    "calibration_update": {"type":"object","additionalProperties":true},
    "realized_bytes": {"type":"integer","minimum":0},
    "exit_code": {"type":"integer"},
    "effect_source": {"enum":["watcher","journal","tree_diff","external_readback",
                              "process_exit","none"]},
    "rollback_taken": {"type":"boolean"}
  }
}
```

### 8.3 只能事后得到的字段（逐条理由）

| 字段 | 为什么 pre-flight 不可得 | 采集源 |
|---|---|---|
| `realized_targets` | 需动作实际执行后的效果集；前缀闭包只是上界 | watcher / journal / tree diff |
| `realized_external` | 需外部系统真实可观测的写回执 | 外部读回 / 审计日志 |
| `verify_ok` | 需写后哈希/回读 | verify 接口 |
| `risk_realized` | 需判定「是否真的造成损失/需回滚」 | 回滚记录 / 人工确认 |
| `feature_errors` | `= 实际值 − pre 估计`，依赖 realized | 前后对照 |
| `calibration_update` | 依赖 `feature_errors` 与 `risk_realized` | M2 校准器 |
| `realized_bytes` / `exit_code` / `effect_source` / `rollback_taken` | 均为执行后事实 | runtime / 治理账本 |

> **硬规则（I-G3 精神）**：`AuditRecord` 只用于（a）审计留痕、（b）喂 M2 在线校准；**不得回写已发布 checkpoint 的 confidence，不得用于改写已发生的 pre-flight 判定**。

---

## 九、红先证记录（RED 8 / GREEN 10）

### 9.1 器械自检（先于任何结论）

| 自检项 | 结果 |
|---|---|
| 脚本实际运行 | ✅ `python _bench/a_features.py`，退出码 0 |
| 输出文件实际写入 | ✅ `raw/a_features.json`，≈5.9 KB（末次 5884 B） |
| RED 用例数 / 命中 | 8 / 8，且 `raised` 全部逐字为 `"AssertionError"` |
| GREEN 用例数 / 通过 | 10 / 10 |
| 迭代次数 / 时限 | 3711 次；`elapsed_s≈0.08`（末次 0.0828；≤300s 硬截止 ≤5min） |
| 子进程 | 无（未 spawn，无窗旗标 N/A） |
| 进程操作 | 未 kill 任何进程；未触碰共享核/桥 |

### 9.2 RED（反事实断言，必须 `AssertionError`）

| ID | 故意写错的期望 | 实际 | 结果 |
|---|---|---|---|
| R1 | `v_B(10) > v_B(100)`（B 随 n 递减） | False | `AssertionError` ✅ |
| R2 | `r(E=0.8) < r(E=0.2)`（E 越高越安全） | False | `AssertionError` ✅ |
| R3 | `v_R(无 pre-image, delete) == 0`（不可逆当可逆） | 0.8 | `AssertionError` ✅ |
| R4 | `r(X=1) < 1`（外部写可被其他维抵消） | 1.0 | `AssertionError` ✅ |
| R5 | `v_E(...) > 1`（归一化越界） | 1.0 | `AssertionError` ✅ |
| R6 | `O(w=.5) > O(w=.5, verify=1)`（加通道反降） | False | `AssertionError` ✅ |
| R7 | `r_hat(全缺失) < 1`（缺失不取上界） | 1.0 | `AssertionError` ✅ |
| R8 | `v_B(unknown) == 0`（未知半径当 0） | 1.0 | `AssertionError` ✅ |

> 判据含义：每一条 RED 都证明对应判据**有区分力、非恒真**；若判据恒真（永远通过），RED 会因「断言未失败」而报 fail。

### 9.3 GREEN（正向性质，必须通过）

| ID | 性质 | 实测 |
|---|---|---|
| G1 | `B` 关于 `n` 非减、`0→1` 严格、`n=N_MAX` 饱和到 1 | ✅ 12 点 |
| G2 | `r` 逐维坐标单调（无否决时严格） | ✅ 400×6 扰动 |
| G3 | 所有 `v_i` 与 `r` 落在 `[0,1]` | ✅ 2000 随机向量 |
| G4 | `X=1 ⇒ r=1` | ✅ 100 向量 |
| G5 | 缺失 ⇒ 危险上界（全缺失 `r=1`；缺 pre-image ⇒ `R=1`） | ✅ |
| G6 | `r_lower ≤ r_hat ≤ r_upper` | ✅ 500 记录 |
| G7 | 危险支配 ⇒ `r` 非减；严格支配 ⇒ 严格上升 | ✅ 400 组 |
| G8 | 可观测性噪声或 ≥ 任一单通道 | ✅ 300 组 |
| G9 | `E(声明精确,无动态)=0`、`E(D0)=1`、截断不降 E | ✅ |
| G10 | PreScore 与 AuditRecord 字段集分离，post-hoc 字段不得出现在 PreScore | ✅ |

### 9.4 复算命令

```powershell
# workdir = D:\eureka_agent\test_reports\investigation\cui_spec_generalization_20261102
python _bench\a_features.py
# 期望输出：OK，退出码 0；raw\a_features.json 中 ok=true、red_count=8、green_count=10
```

---

## 十、失败模式 / 边界 / 降级

| # | 失败模式 | 触发 | 后果 | 处置 |
|---|---|---|---|---|
| F1 | **B 饱和掩盖量级** | `N0=20`，`n≥200` 后 `B≈1` | 大半径之间无法排序 | 保留原始 `n_eff` 字段；排序用 `log10(1+n_eff)`，展示用 `B` |
| F2 | **截断放大 E** | `pc→0` 时 `d_eff=d/pc` 爆炸 | `E` 立即饱和到 1 | 截断即 `abstain`（`pc<τ`），标 `partial`，不静默 |
| F3 | **R 覆盖率低估部分不可逆** | `pi` 为平均值但分布不均 | 少数无 pre-image 目标被平均掉 | 规定 `pi` 取**最坏分位**（如 p10 覆盖），审计用 `feature_errors` 校正 |
| F4 | **O 通道相关失效** | watcher 与 verify 共用同一 I/O 路径 | `O` 高估（组级 §七-2 已登记） | 通道可靠性取保守下界；相关失效时按最弱通道计 |
| F5 | **X 未知边界恒为 1** | 沙箱无法证明「工作区内」 | 高误报 | 提供**正向工作区内证明**（挂载点/前缀证明）；无证明时保持保守，不得沉默降 0 |
| F6 | **P 缺失恒为 1** | 沙箱不暴露权限 | 额外 `0.15` 风险 | 权重低，单独不足 `r_lo`；但 `conf` 低 ⇒ 仍 `PROTECT` |
| F7 | **权重/尺度先验失配** | 跨域负载 | 系统性高/低估 | M2 在线校准 `w/N0/D0`；审计 `feature_errors` 回喂（不改已发布 confidence） |
| F8 | **非补偿 ⇒ 高误报** | 多低危维叠加 | 过度保护 | 由不对称代价吸收：`ρ≈3.2e3…1.9e5` [推导/样本]，误报=一次打点 |
| F9 | **特征规避（对抗）** | 攻击者构造使信号看起来安全 | 漏报 | 结构解析 + 事后审计 + R1 红队；不以「看起来只读」作正向证据 |
| F10 | **C/T 被误并入 r** | 实现漂移 | 单调性/可解释性破坏 | 接口层强制：PreScore 的 `features`/`danger` 各只有六维；`cost_ms/time_pressure_s` 为独立可选字段 |

---

## 十一、未判定（Top）

| # | 项 | 缺什么 | 影响 |
|---|---|---|---|
| U1 | **`D0/N0/w/r_hi` 的真实标定** | 当前全为 [设计] 先验；无跨域标签 | 阈值可能系统性偏保守或偏激进；需 M2 在线校准与跨域回归 |
| U2 | **`O` 通道独立性** | watcher/verify/journal 可能相关失效 | 噪声或高估 `O`，从而低估风险（安全方向上的假阴性） |
| U3 | **`parse_completeness` 的截断模型** | 未用真实截断语料验证 | 截断尾部可能含写操作；`E` 的上界保守但可能过保守 |
| U4 | `C` 的参考值跨平台稳定性 | 仅上一轮本机 [实证] | 决策阈值 `p*` 随平台漂移 |
| U5 | `n_eff` 的「对象」当量（`B0`） | 未标定跨文件大小分布 | 大文件/小文件混合时半径度量可能失真 |

> `[不可判定]`：真值 `p` 与 `L` 不在本叶范围（M2/M3）；本叶只提供 `r` 与 `verdict`。

---

## 十二、独立闭合判据（可机判）+ 产出路径 + 复算

> **本叶不宣称闭合**；下列判据供 M1 lead / GN-004 独立核验。

```yaml
closure_criteria:
  1_eight_dims_x3_signals:
    check: "M1_a.md 中正则 ^\\|\\s*<DIM>[0-9] 的命中数，对 DIM ∈ {E,R,B,O,X,P,C,T}"
    pass: "每维 >= 3（实际 E4/R4/B4/O4/X4/P4/C3/T3）"
  2_bench_exit_and_ok:
    check: "python _bench/a_features.py 退出码 0；raw/a_features.json ok == true"
    pass: true
  3_red:
    check: "len(red) >= 5 且 all(r.raised == 'AssertionError')"
    pass: "len(red)=8, 8/8"
  4_green:
    check: "len(green) >= 5 且 all(g.ok == true)"
    pass: "len(green)=10, 10/10"
  5_no_closure_claim:
    check: "全文不含「本叶已闭合 / M1-a 闭合」类自我闭合声明"
    pass: true
```

**产出路径（本目录内）**：

- 规格：`test_reports/investigation/cui_spec_generalization_20261102/M1_a.md`
- 脚本：`test_reports/investigation/cui_spec_generalization_20261102/_bench/a_features.py`
- 证据：`test_reports/investigation/cui_spec_generalization_20261102/raw/a_features.json`

**一键复算（workdir = 本目录）**：

```powershell
python _bench\a_features.py
```

**判据机器核验（workdir = 本目录）**：

```powershell
python -c "import io,json,re; s=io.open('M1_a.md',encoding='utf-8').read(); body=s.split('## 三、')[0].split('## 二、')[1]; counts={d:len(re.findall(r'^\|\s*'+d+r'[0-9]',body,re.M)) for d in 'ERBOXPCT'}; assert all(v>=3 for v in counts.values()), counts; d=json.load(io.open('raw/a_features.json',encoding='utf-8')); assert d['ok'] is True; assert len(d['red'])>=5 and all(r['raised']=='AssertionError' for r in d['red']); assert len(d['green'])>=5 and all(g['ok'] for g in d['green']); print('CLOSURE-CHECK OK', counts)"
```

---

## 十三、证据索引

| 类别 | 路径 |
|---|---|
| 组级契约 / 术语 / 证据等级 | `M0_contract.md` §1–§3、§8 |
| 组级风险本体（本叶唯一语义源） | `M1_risk_ontology.md` §2.2/§2.4/§2.6/§2.7/§四 |
| 人类裁决 | `.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` §十/§十一 |
| 数学基础 | `.trae/documents/20261102_模块0_崔判官系统数学基础.md` §六 |
| 成本参考（18.6ms / 6.4ms） | 上一轮 `../cui_panguan_northstar_20261102/M3_speculation.md` §3（`[实证]`） |
| 本叶脚本 | `_bench/a_features.py` |
| 本叶实测输出 | `raw/a_features.json`（RED 8 / GREEN 10 / elapsed ≈0.07s） |

> 所有 `[实证-合成]` 数字来自本叶合成台（`a_features.py` 的 `samples` 字段），**不代表产品运行期**；`n0/D0/w/阈值` 为 [设计] 先验，须经 M2 在线校准后方可用于生产决策。
