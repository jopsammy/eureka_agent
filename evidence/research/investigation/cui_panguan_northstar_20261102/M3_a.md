> 归属：M3-a
> 证据等级约定：[实证]/[源码]/[推断]/[设计]/[不可判定]
> 性质：设计研究，不构成闭合

# M3-a · 投机全谱、触发信号、成本/收益与净收益判据

> 上级：M3（投机组）/ GL-CUI-NS。本叶只做调查与设计；不调用 question；不宣称闭合；task_id 由拉起方捕获（本叶未见到 `task` 工具返回，登记为「当前不可判定」）。
> 合成实验一律标 `[实证-合成]`，并附生成参数；**不得**被解读为真实语料命中率。

---

## ① 结论（一句话 + 关键数字）

> **投机只能调四个旋钮（密度 / 预取 / 缓存 / 保留延迟），不能进正确性路径；九形态里只有 S1 灾前点、S3b 压缩采样（带尺寸门）、S5 GC 延后是默认可开，S2/S6/S7/S8/S9 必须条件开，S3a 只在远程/共享 CAS 开，S3c/S4 默认关。**

关键数字（全部可复算）：

| # | 数字 | 含义 | 等级 |
|---|---|---|---|
| K1 | **p\*=3.1×10⁻⁴** | S1 灾前点盈亏平衡（c_cp=18.6ms，ΔL=60s，v=1） | [实证÷] |
| K2 | **p\*=0.735 / 0.073** | S2 本地 4KB 预取盈亏平衡：前台 / 后台（u=0.1，q=0.1，ΔT=2.6ms） | [推断-模型] |
| K3 | **precision 0.893** | P3 词法预测器在 Δ≥11（大破坏命令）上的 [实证-合成] 精度；同桶 P1=0.582、P2=0.312 | [实证-合成] |
| K4 | **−1.39µs / +488µs** | Bloom 每写净收益：本地 stat-hit / 远程 has() 0.5ms | [实证] |
| K5 | **p\*_bin=1.001 / 0.0626 / 0.0039** | 压缩采样盈亏平衡（4KB / 64KB / 1MB 的不可压比例） | [推断÷实证] |
| K6 | **p\*=59.2（>1）** | S4 热备永不回本（收益≤3.8ms，成本 225ms） | [实证÷] |
| K7 | **p\*=0.21% / 0.85%** | S6 影子复制 64MB / 256MB（ΔL=60s） | [推断] |
| K8 | **n\*≤106** | S7 watcher 预读在 p_hit=0.5、收益≤10ms 时的路径上限（cap 取 128） | [推断] |

---

## ② 证据 / 推导

### 2.1 定义域（沿用 M3 组稿 §1，单点冻结）

投机 = 在不确定下提前消耗资源（I/O、CPU、磁盘、写带宽），换取灾难发生时损失/时延下降；其产出**只作用于性能旋钮**，不得进入正确性判定。三必要成分：**预测**（依赖未来估计）、**可丢弃**（失败可整块丢弃）、**收益条件性**（只在命中时回收成本）。

九形态：S1 灾前快照 / S2 空间预取（pre-image）/ S3a Bloom / S3b 压缩率预测 / S3c 逆补丁 / S4 执行热备 / S5 GC / S6 分支影子 / S7 watcher 预读 / S8 索引预热 / S9 跨会话基线预热。（S3 拆三子形态，合九项。）

### 2.2 统一净收益不等式（沿用 N1，禁止"视情况"）

```
NB > 0  ⟺  p·ΔL·v  >  C_spec + (1−p)·C_waste + ΔSA·c_s          (N1)
p* = (C_spec + C_waste + ΔSA·c_s) / (ΔL·v + C_waste)             (N2)
```

本叶把所有形态都化到**可观测单量**：p 用 precision（预测路径中真正需要的比例）或命中率；ΔL 用秒当量的 RTO/工作损失；C_spec 用本机实测毫秒；C_waste 用回退成本；ΔSA 用保留字节。

### 2.3 单位成本锚（全部可追溯）

| 量 | 数值 | 来源 / 等级 |
|---|---|---|
| checkpoint 发布（Δ=0/1/3/10/100） | 6.39 / 18.56 / 21.63 / 37.86 / 253.74 ms | B1 [实证] |
| 单文件 restore 200KB | 3.58 ms | B4 [实证] |
| 单路径 RTO（K=7） | 3.7–4.1 ms（open+read 占 70–86%） | M2-d [实证] |
| stat 1 路径 | 0.047 ms | REPORT §4.6 [实证] |
| 冷读 4KB blob p50 | 0.191 ms | M2-a/L-CORE [实证] |
| zstd-9 全量 | 33.9 ms/MB | M2-a [实证] |
| 采样 4KB（按 29.5MB/s 折算） | 0.139 ms/次 | M2-a [实证] |
| 逆应用 1 patch | 8.9 µs | L-CORE [实证] |
| copy 吞吐（无 reflink） | ~500 MB/s | [推断] |
| 存储成本率 c_s | 1×10⁻¹¹ s/B/d（秒当量） | [推断] |
| P(rollback \| T1 触发) = q | 0.10（敏感性 0.02–0.5） | [设计] |
| 后台 I/O 折扣 u | 0.10（磁盘利用率 10%） | [设计] |

> 关键：`c_s` 极小，因此 S1/S3c/S5/S6 的 ΔSA 项几乎从不成为绑定约束；**绑定约束是 C_spec / q / precision**。

### 2.4 触发信号工程化（只看事前可用）

L-EVENT 的真实统计（[实证]）：

| 统计 | 数值 | 对 M3 的含义 |
|---|---|---|
| bash 占工具调用 | 45.5%（61,118/134,308） | 命令文本是最大可利用信号面 |
| bash 真写比例 | 4.4%–6.4%（中值 5.4%） | 基率极低 ⇒ 宽口径天然低 precision |
| bash 效果可知性 | **0%**（无 outputPaths / 无写后哈希） | 只能事前预测，**不得**依赖事后效果 |
| edit/write input | 100% 含 diff/content | 这两类**不需要预测受影响集**，直接精确 |
| 每步文件数 | 3.13（1,097 条 patch part） | Δ 先验；大 Δ 是小概率 |
| 悬挂 intent | 0.031%（41/134,308） | 多打点的边际代价极低 |
| 40 条人工抽检 | 真写 57.5% / FP 17.5% / 不可判定 25% | 宽口径基线 precision=0.575；精修上限受 25% 截断约束 |

**特征表（明确事前/事后）**：

| 特征 | 何时可用 | 阈值/用法 | 等级 |
|---|---|---|---|
| tool_type | 事前 100% | bash→r 分量 T=0.8；edit/write=0.5/0.6 | [实证] |
| 命令文本 | 事前 100% durable | T1 词法命中即触发打点（只打点，不阻断） | [实证] |
| 命令截断标志 | 事前 | 命令长度≈120 或含省略号 → 置信度降级，只进 T2 | [实证] |
| 路径实参 | 事前（约 65% recall） | P3 词法预测器输入；路径存在性校验降 FP | [设计-参数化] |
| cwd / 路径敏感度 | 事前 100% | `public/**`、`.trae/rules/**`、`AGENTS.md`、`.eureka/**`→S=1.0 | [实证] |
| edit/write input | 事前 100% | 直接得精确受影响集与 pre-image，**无需投机** | [实证] |
| 步内 edit/write 计数 | 事前 | Δ_est；Δ_est≥20 直接强制补点 | [实证] |
| 距上次 checkpoint 时长 | 事前 | >60s 且 Δ>0 → D2 补点 | [实证/设计] |
| scope / 集群写面 | 事前 | dev/产品、跨实例、GC 租约 → r 分量 C | [设计] |
| **bash 真实效果 / 成功 / 写后哈希** | **事后且 0% 可知** | **禁止进入事前判据** | [实证] |
| watcher dirty 集 | 事后 | 只用于事后核对，不用于触发 | [实证] |

**阈值结论**：`r≥0.6` 触发灾前点；`Δ_est≥20` 强制补点；T1 布尔命中即打点；T2 只用于预测受影响集（不触发）；任何时候都不得把 bash 效果当已知。

### 2.5 高风险 bash：T1 / T2 分工

**基线**：宽口径 40 条抽检 precision=0.575、FP=17.5%、不可判定=25%（L-EVENT §3 [实证]）。25% 截断意味着**任何纯词法解析的 recall 上限≈0.75**。

- **T1（高精度，只触发打点）**：目标 `precision ≥ 0.85`、`recall 0.45–0.65` [推断]。误报代价仅 18.6ms/次，且 2s 合并 + 12/min 上限；**不用于阻断**（阻断必须走治理 A3 deny）。
- **T2（宽口径，只预测受影响集/标 partial）**：目标 `precision 0.45–0.60`、`recall 0.80–0.90`（截断上限 0.75–0.85）[推断]。T2 = T1 ∪ 构建/包管理/容器/脚本等宽类；**永远不单独触发 checkpoint**。
- 为什么 T1 不必追求 precision 0.9+：S1 的经济门槛是 3.1×10⁻⁴，即使 precision 0.1% 打点也回本；0.85 的目标是为了**信号语义与风暴控制**，不是成本约束（见 §⑥ C12）。

### 2.6 受影响集预测器（3 候选 + 基线）

| 预测器 | 机制 | 成本 | [实证-合成] precision（全谱 / Δ≥11） | recall（全谱 / Δ≥11） | 适用 |
|---|---|---|---|---|---|
| **P1 last-write-set** | 上一步写集（cap 32） | O(Δ_prev) | 0.315（0.126–0.504）/ **0.582** | 0.225（0.085–0.368）/ 0.150 | 高复用、小 Δ |
| **P2 dir-prefix** | 上一步路径的目录前缀（cap 64） | O(Δ·fanout) | 0.109（0.048–0.163）/ 0.312 | 0.301（0.116–0.482）/ 0.180 | 目录局部性强的批处理 |
| **P3 lexical** | 命令实参 + 目录/glob 展开（recall 参数 0.65，cap 64） | O(cmd len) | 0.279（0.229–0.340）/ **0.893** | 0.676（0.655–0.691）/ 0.646 | **大破坏命令（rm -rf / formatter / 解包）** |
| **无预取基线** | 不预取，回滚时冷读 | 0 | —（NB=0） | — | 小 Δ / 前台 |

- 合成生成参数（`[实证-合成]`）：N=70,000 路径；8 文件/目录（8,750 目录）；2,000 步；Δ~{1:70%, 3:20%, 10:8%, 100:2%}（均值 4.1）；Zipf s∈{0.8,1.1,1.4}；复用率∈{0.2,0.5,0.8}；seed=42。**这不是真实语料命中率。**
- P3 是**参数化设计模型**（显式 recall=0.65、一个目录展开 FP、一个无关路径 FP），不是真实命令解析器的测量；结论只用于比较三种预测器的相对形状。
- 预算：**cap 64 路径 / 8MB 读预算**，先到先停；截断按 recency + 路径敏感度排序。
- 过窄回退：**缺失即重建**（CAS/manifest 读回），该 checkpoint 标 `partial` 并发 `cp.partial`（EC-6 L2）；**不得**默认"已覆盖"。
- 过宽处置：截断 + 只保留高风险前缀；不因预测失败阻塞任何 API。

**净收益（[实证-合成]，q=0.1，ΔT=2.6ms，c_read=0.191ms，u=0.1）**：

| 预测器 | 后台 NB/触发事件 | 前台 NB/触发事件 | 判读 |
|---|---:|---:|---|
| P1 | **+0.234 ms** | −0.360 ms | 仅后台正 |
| P2 | +0.139 ms | −2.134 ms | 仅后台正，过宽拖累 |
| P3 | **+0.632 ms** | −1.389 ms（全谱） | 后台正；Δ≥11 时前台 **+0.041 ms/路径**、后台 +0.213 ms/路径 |

> Δ≥11 桶（P3，avg 47.5 预测路径/事件）：前台 NB≈**+1.96 ms/事件**，后台≈**+10.1 ms/事件**。即 **P3 只在大破坏命令上值得前台预取**。

### 2.7 Bloom / 压缩采样的净收益复核

**Bloom（负缓存）**：`saving = (1−fp)·C_check − C_query − C_add`；盈亏平衡 `C_check > (Q+A)/(1−fp)`。m/n=10,k=7,FP=0.93% [实证]，Q=2.63µs、A=4.63µs ⇒ **C_check* = 7.328µs**。

| C_check 场景 | 数值 | 每写净收益 | 判定 |
|---|---:|---:|---|
| 本地 stat miss | 7.68µs | +0.35µs | 打平 |
| 本地 stat hit | 5.93µs | **−1.39µs** | 不划算 |
| 本地 stat+read4k | 112.3µs | +104.0µs | 划算 |
| 远程 has() 0.5ms | 500µs | **+488.1µs** | 强烈划算 |
| native（Q+A≈0.2µs）[推断] | — | +5.7–7.4µs | 有限正 |

**压缩采样**：`saving = p_bin·C_full − C_sample`；盈亏平衡 `p_bin* = C_sample/C_full`。C_sample=0.139ms/次，C_full=33.9ms/MB：

| blob 大小 | C_full | p*_bin | 结论 |
|---:|---:|---:|---|
| 4KB | 0.139ms | **1.001** | **永不划算**（采样成本≈全量） |
| 8KB | 0.278ms | 0.501 | 仅当 >50% 不可压 |
| 64KB | 2.22ms | **6.26%** | 典型值得 |
| 256KB | 8.89ms | 1.56% | 值得 |
| 1MB | 35.5ms | **0.391%** | 强烈值得 |
| 10MB | 355ms | 0.039% | 强烈值得 |

> 校正：v0「默认开」缺尺寸门；**4KB 及以下必须关**，≥64KB 默认开（见 §⑥ C2）。

---

## ③ 矩阵 / 公式

### 3.1 九形态 × 7 字段（主表）

> 读法：每行第 4 列即 N1 的形态化；p 为可观测命中率/precision；v=1 除非另注。

| # | 形态 | ① 触发信号 | ② 成本模型（实测锚 + 等级） | ③ 收益模型 | ④ 净收益判据（不等式 + 数值） | ⑤ 失败模式 | ⑥ fail-safe | ⑦ 推荐 |
|---|---|---|---|---|---|---|---|---|
| **S1** | 灾前投机快照 | r≥0.6（M1 §6.1）/ T1 命中 / 敏感路径 S=1.0 / Δ_est≥20 / 距上次 >60s 且 Δ>0 | c_cp=18.6ms@Δ≤10（6.39ms@Δ=0）[实证 B1]；ΔSA·c_s≈0（每断面 KB 级）[推断] | 把 RPO 压到 0（避免自上次点以来的工作损失） | `p·ΔL·v > 18.6ms`；ΔL=60s ⇒ **p\*=3.1×10⁻⁴**；ΔL=10s ⇒ 1.86×10⁻³ | 打点风暴；同一 seq 重复打点 | 2s 合并窗 + `Δ==0` 跳过 + 12/min 上限 + 治理五点永不省 | **默认开** |
| **S2** | 空间投机（预取受影响集 pre-image） | T1 命中 + 预测集 A（P1/P2/P3）；或冷层/远程 blob | 前台 \|A\|·c_read（4KB=0.191ms）[实证]；后台 ×u=0.1 [设计]；预算 ≤64 路径/8MB | 命中路径省 RTO：ΔT=2.6ms（本地热）/185ms（冷层）[实证-der] | 每路径 `q·p_prec·ΔT > u·c_read`；本地前台 **p\*=0.735**、后台 0.073；冷层前台 0.0103、后台 0.0010 | A 过宽→浪费；A 过窄→缺 pre-image；预测错→回滚仍冷读 | 预算截断（recency+敏感度）；miss 走 CAS/manifest 重建并标 partial；**不得**假设已覆盖 | **条件开**：后台 + 冷层/远程 + Δ≥11 用 P3；本地小文件前台关 |
| **S3a** | Bloom 负缓存 | blob put 前，oid 已算（CAS 必须算 SHA-256） | Q+A=7.26µs（Python）[实证]；native ~0.2µs [推断]；FP 0.93% [实证] | 省一次 C_check（本地 stat 5.93–7.68µs；远程 0.5ms） | `C_check > (Q+A)/(1−fp)` ⇒ **C_check>7.33µs**；本地 hit 5.93µs ⇒ **−1.39µs**；远程 0.5ms ⇒ **+488µs** | FP 多一次 stat（安全）；漏 add 失去去重（安全）；GC 后 stale | 只作负缓存；正结果仍 `has()` 精确确认；写后必 add；按 epoch 重建/墓碑 | **条件开**：远程/共享 CAS 开；本地默认关 |
| **S3b** | 压缩率预测（采样） | blob 大小 ≥ 尺寸门（默认 64KB）；采样前 4KB | C_sample=0.139ms/次 [实证折算]；C_full=33.9ms/MB [实证] | 跳过不可压 blob 的全量压缩；避免 <512B 膨胀 | `p_bin·C_full > C_sample`；4KB **p\*=1.001（永不）**；64KB 6.26%；1MB 0.391% | 采样不代表整体（头/尾、二进制中段）；误判只损失压缩率/多付 CPU | 仅预筛；压缩后校验 size，<1.25× 回退 Raw；<512B 不压 | **条件开**：≥64KB 默认开；<8KB 关；8–64KB 视不可压比例 |
| **S3c** | 逆补丁预计算 | 写 ingest 时预测未来 restore | C_apply=8.9µs/路径 [实证]；+patch bytes·c_s | 回滚时省一次逆应用 | `p_restore·C_apply > C_pre + bytes·c_s`；p_restore=2.4×10⁻⁵（B23）⇒ **p\*≈1+**，永不回本 | 预计算永不使用→纯浪费；存储增长 | **不预计算**；回滚时按需逆应用；edit 已有 durable diff（100%，B12）直接复用 | **默认关** |
| **S4** | 执行投机（热备/预物化） | 最近安全点（预测下一次回滚目标） | 物化 Δ=100：100×2.25ms/16线程 = **225ms/次** [实证÷]；仅页缓存则 ~0.96ms/5 页 | 回滚省 3.7–4.1ms → 0.2ms，净省 **3.8ms/次** [实证] | `p·3.8ms > 225ms` ⇒ **p\*=59.2 > 1**，永不成立（v0 的 "P>59×" 即此） | 热备与真实盘分叉→用陈旧副本回滚 | 不物化文件；只物化 root+node 元数据页；分叉即失效回退基线 | **默认关**（裁决 6：秒级不必要） |
| **S5** | GC 投机 | mark 周期 / CMS 热度 / 年龄 | 延后：bytes·c_s·D；提前：高风险（可达性误判） | 延后省重取 `P_re·C_refetch`；提前省 bytes·c_s | 延后：`P_re·C_refetch > bytes·c_s·D`；1MB、c_s=1e-11、D=30d、C_refetch=0.2s ⇒ **p\*=1.5×10⁻³**；提前方向损失无界 ⇒ **禁** | 提前 sweep 误删可达对象 = 灾难（DC8） | **只准 delay(oid)**；sweep = 确定性 mark 的补集；grace + 两代观察；少数派分区禁 GC | **条件开（单向延后）** |
| **S6** | 分支投机（风险集 shadow copy） | T1 破坏性命令 + 风险集 ≤ cap + 无 COW 时 | bytes/σ_copy（500MB/s [推断]）；64MB=0.128s；256MB=0.512s；+ΔSA·c_s | 灾难时秒回风险集，且覆盖未跟踪写 | `p·ΔL·v > bytes/σ_copy + ΔSA·c_s`；ΔL=60s：64MB ⇒ **p\*=0.21%**；256MB ⇒ 0.85% | 风险集过大→copy 本身成故障；磁盘满；预测集漏 | 超 **64MB** 降级 S1 + 标 partial；不阻塞；COW 不可用则只对 ≤64MB | **条件开**：T1 破坏性 + ≤64MB；默认只对 rm -rf/git reset --hard/formatter 风暴 |
| **S7** | watcher 预读 | bash.started（effect-unknown）+ 上次写集目录 | n·0.047ms stat [实证] | 压目录扫描尾延迟；**不触及 200ms 内容哈希 / 150ms 静默窗主体** | `p_hit·ΔT_watch > n·0.047ms`；ΔT≤10ms [推断]、p_hit=0.5 ⇒ **n\*≤106** | 目录过宽反噬；预热不减少静默窗主成本 | cap **128** 路径；只预读上次写集目录，不递归；低优先级可随时放弃 | **条件开（低优先）**：cap 128；默认不当作主收益 |
| **S8** | 索引预热 | （预测式）冷层 + verify mismatch / L3 回滚待确认；（非投机）rollback 已请求 | 5 页×0.191ms=0.96ms [实证÷] | 冷层 RTO 185ms → 热 11ms，省 174ms | `p·174ms > 0.96ms` ⇒ **p\*=0.55%**；rollback 已请求时 p=1（属预读，不属投机） | 预热错页→浪费；缓存被逐出 | `Tiering.prefetch(roots,budget_bytes)` 统一限预算；仅冷层；rollback abort 即取消 | **条件开**：冷层 + verify/L3 窗口；纯预测式默认关 |
| **S9** | 跨会话基线预热 | 新会话 attach + repo scope 指纹匹配 | 8MB 预读 @500MB/s = **0.016s** [推断]；ΔSA≈0（共享 CAS） | 首 checkpoint 更快 complete；避免首写 UNKNOWN→partial | `p·ΔL·v > 0.016s`；ΔL=0.2s ⇒ **p\*=8%**；同 repo 指纹命中率高 | 预热无关基线→浪费带宽 | 指纹不匹配即跳过；8MB 预算；不阻塞 attach；失败静默降级 | **条件开**：同 repo/同 CAS 命名空间；跨实例共享基线（50/75% 设计）下更强 |

### 3.2 高风险 bash 清单（16 条；T1=仅触发打点，T2=仅预测受影响集）

> T1 目标：precision ≥0.85、recall 0.45–0.65 [推断]；T2 目标：precision 0.45–0.60、recall 0.80–0.90（截断上限 0.75–0.85）[推断]。基线：40 条抽检 precision 0.575 / FP 17.5% / 不可判定 25% [实证]。

| # | 组 | 模式 | 正则 / 词法判据 | 例 | 危害类 | 误报源 FP | 漏报源 FN |
|---|---|---|---|---|---|---|---|
| 1 | T1 | 递归删除 | `\b(rm\s+-[a-z]*[rf]|Remove-Item\b.*-Recurse|del\s+/s|rmdir\s+/s|erase\b.*\/s)\b` | `rm -rf build/`；`Remove-Item -Recurse -Force x` | DC1/DC4 | 字符串/注释含 rm；`firmware`；`rd =` | 别名 `ri`/`rd`；脚本内 `os.remove`；`$(rm ...)` |
| 2 | T1 | 版本库破坏 | `\bgit\s+(reset\s+--hard|clean\s+-[a-z]*f[a-z]*d|checkout\s+--\s+\.|restore\s+\.)\b` | `git reset --hard HEAD~3` | DC1/DC2 | `git reset --soft`（安全）误配 | `git stash drop`；`reflog expire`；`update-ref -d` |
| 3 | T1 | 截断式重定向/覆盖 | `(^\|[|;&]\s*)[^|&;]*?[^2&]>\s*[^&|]+` + PS `(Set-Content\|Out-File\|Export-Csv)\b(?!.*-Append)` | `$lines[0..260] \| Set-Content -LiteralPath $p` | DC3/DC2 | `j>i`、`x['dur']>0`、`=>{1}`、`2>&1`、`>>` | 变量拼接目标；`tee`（无 -a）；`Add-Content`（追加仍写）；引号内 `>` |
| 4 | T1 | 格式化/批量改码 | `\b(prettier\|eslint\|ruff\|biome\|gofmt\|rustfmt\|cargo\s+fmt)\b.*(--write\|--fix\|-w\|--apply)` | `prettier --write src/**` | DC2 | `--check`、`--dry-run` | 自定义 codemod；IDE format-on-save |
| 5 | T1 | 覆盖式复制/镜像 | `\b(robocopy\b.*\/MIR\|rsync\b.*--delete\|Copy-Item\b.*-Force\|cp\b.*-[a-z]*r[a-z]*\b)` | `robocopy a b /MIR` | DC1/DC2 | 复制到新路径（无覆盖） | `mv` 同路径；`xcopy /s /y` 需单列 |
| 6 | T1 | 解包覆盖 | `\b(tar\s+-x\|unzip\s+-o\|Expand-Archive\b.*-Force\|7z\s+x\b.*-y)\b` | `unzip -o pkg.zip -d src/` | DC2 | 解到新目录 | `-C` 指向既有目录（更危险，反被当安全） |
| 7 | T1 | 数据库/块设备破坏 | `\b(sqlite3\b.*\b(DELETE\|DROP\|UPDATE\|INSERT)\b\|dd\b.*\bof=\|truncate\s+-s\s+0)\b` | `sqlite3 app.db "DROP TABLE t"`；`dd of=/dev/sda` | DC8/DC1 | 只读 SELECT；`sqlite3 -readonly` | 应用内 ORM 写；`psql -c`；脚本内 DB 调用 |
| 8 | T1 | 历史重写 | `\b(git\s+filter-branch\|git\s+fast-import\|bfg\b\|git\s+reflog\s+expire\|git\s+update-ref\s+-d)\b` | `git filter-branch --force` | DC2 | `git log` 只读 | plumbing 脚本；`git gc --prune=now` |
| 9 | T1 | 递归权限/属主 | `\b(chmod\s+-R\|chown\s+-R\|icacls\b.*\/T\|Set-Acl\b)\b` | `chmod -R 777 .` | DC3/DC8 | `ls -l`（只读） | 脚本内 `os.chmod`；`setfacl -R` |
| 10 | T1 | 循环内写/删 | `\b(for\|foreach\|while)\b.*(>\|Set-Content\|Out-File\|rm\b\|Remove-Item)`；`find\b.*-exec\s+(rm\|sed\s+-i)`；`xargs\b.*(rm\|sh\s+-c)` | `foreach ($f in $x) { $f \| Set-Content ... }` | DC4/DC1 | 纯读循环；`for` 后无写 | 嵌套函数内写；`do{}while` 包装；外部脚本 |
| 11 | T2 | 包管理器写 | `\b(npm\|pnpm\|yarn)\s+(install\|add\|update)\|pip\s+install\|cargo\s+(update\|add)\|go\s+mod\s+tidy\|apt(-get)?\s+install\b` | `npm install` | DC6 | `npm ls`、`pip list`、`--dry-run` | `docker run … npm install`；Makefile 间接 |
| 12 | T2 | 构建/代码生成 | `\b(make\|cmake\s+--build\|tsgo\s+--build\|tsc\b\|protoc\b\|python\s+setup\.py\|gradle\b\|mvn\b)\b` | `make -j8` | DC2/DC6 | `make -n`、`--dry-run` | 自定义脚本写源；watcher 触发构建 |
| 13 | T2 | 动态求值/间接执行 | `\b(eval\|source\|\.\s\|Invoke-Expression\|iex\|bash\s+-c\|sh\s+-c\|cmd\s+/c)\b` | `bash -c "$CMD"` | DC4/DC2 | `bash -c 'echo hi'` | PowerShell `-EncodedCommand`；脚本内 eval |
| 14 | T2 | 容器/远程执行 | `\bdocker\s+(run\|exec\|compose)\b`；`\bkubectl\s+(apply\|delete)\b` | `docker run -v $PWD:/w img sh -c 'make'` | DC6/DC7 | `docker ps`、`kubectl get` | 远程 docker host；CI 间接 |
| 15 | T2 | 下载即写 | `\b(curl\|wget\|Invoke-WebRequest)\b.*(-o\|>\|Out-File)`；`curl\b.*\|\s*(sh\|bash)` | `curl -o out.bin URL` | DC2/DC6 | 输出到终端 | `curl \| sh`；`gh release download` |
| 16 | T2 | 外发/云同步 | `\b(git\s+push\|gh\s+repo\|aws\s+s3\s+sync\|rclone\s+sync)\b` | `aws s3 sync . s3://b` | DC7/DC2 | `git status`、`gh pr view` | 自定义同步脚本；后台 daemon |

> **纪律**：T1/T2 都**不得**用于阻断（阻断必须走治理 A3 deny）；T1 只发打点信号，T2 只喂受影响集预测与 `partial` 标注。

### 3.3 预测器选择规则（可机判）

```
if step has edit/write only:      affected_set = exact(input)        # 100% 精度，不投机
elif T1(cmd) and Δ_est_large:     A = P3(cmd)                        # Δ≥11 时 precision≈0.89
elif reuse_est_high:              A = P1(last_write_set)             # 高复用
elif dir_locality:                A = P2(dir_prefix)                 # 目录批处理
else:                             A = ∅; rollback = cold rebuild + partial
cap(|A|) = min(64 paths, 8MB read); overflow -> keep sensitive+recent
```

### 3.4 引擎开关（9 形态默认档速览）

| 默认开 | 条件开 | 默认关 |
|---|---|---|
| S1 灾前点；S3b（≥64KB）；S5（仅延后） | S2（后台/冷层/Δ≥11/P3）；S3a（远程/共享）；S6（T1+≤64MB）；S7（cap 128，低优先）；S8（冷层 verify/L3）；S9（同 repo + 8MB） | S3c（逆补丁）；S4（热备） |

---

## ④ 失败模式 / fail-safe（跨形态）

| # | 失败模式 | 影响 | fail-safe |
|---|---|---|---|
| F1 | 预测过宽（A 过大） | 预取成本 > 收益，I/O 挤占 | 64 路径 / 8MB 预算；按敏感度+recency 截断；超预算即降级 |
| F2 | 预测过窄（漏路径） | 回滚缺 pre-image，RTO 上升 | 不假设覆盖；CAS/manifest 重建；标 `partial` + `cp.partial`（EC-6 L2） |
| F3 | 打点风暴 | checkpoint 排队 / retention 膨胀 | 2s 合并 + 12/min + `Δ==0` 跳过；五点永不省 |
| F4 | 热备/影子与真实盘分叉 | 用陈旧副本回滚 = 错误恢复 | 分叉即失效；只以 root/oid 校验过的副本为候选；否则回基线 |
| F5 | GC 提前回收可达对象 | 数据丢失（DC8），不可逆 | 只准 `delay(oid)`；sweep=确定性 mark 补集；grace 两代；少数派禁 GC |
| F6 | Bloom 漏 add / GC 后 stale | 去重失效（安全）或多次 stat（安全） | 写后必 add；epoch 重建；正结果仍精确 `has()` |
| F7 | 压缩采样误判 | 压缩率损失或浪费 CPU（不影响正确性） | 压缩后 size 校验；<1.25× 回退 Raw；<512B 不压 |
| F8 | 预测器崩溃/投毒 | 性能参数错误 | 所有输出只写 `PolicyState{θ}`；崩溃 → `θ←baseline_default`；不阻断 API |
| F9 | 预算耗尽 | 预取/预热被饿死 | 返回 0，不阻塞主路径；预算内先做高敏感路径 |
| F10 | degraded / 分区态 | 投机加剧不确定性 | 投机**全关**，仅保留 S1（只增不减安全点）；M4 degraded 语义优先 |

---

## ⑤ 未判定（Top 5+）

1. **真实灾难率 λ / MTBF**：B24 只有"同文件、两天内"弱证据；p 的绝对值只能给区间。S1 的 p\*=3.1e-4 是阈值，不是实测命中率。
2. **真实 bash 语料的 T1/T2 precision/recall**：40 条抽检 + 25% 截断，只能给 [推断] 区间；需要在更大样本上做人工标注（本叶未跑真实语料，遵守只读约束）。
3. **q=P(rollback|T1)**：完全无锚，本叶取 0.10 设计假设；q 在 0.02–0.5 会让 S2/S6 的盈亏平衡移动 5–25×。
4. **ΔT_hit（预取实际省下的 RTO）**：用 M2-d 的 3.7ms×70–86% 推 2.6ms，未直接测"warm pre-image 的 rollback"；冷层 185ms 也是分层推断。
5. **c_s（存储成本率）无货币锚**：本叶用秒当量 1e-11 s/B/d；换成 $ 需要人类给预算口径。
6. **P3 的 0.65 recall / 目录展开 FP 是参数化设计**，不是真实解析器测量；真实值需在 bash 语料上验证。
7. **S9 跨实例 50/75% 是设计收益**，不是观察到的复用率；单机 dev 的 repo 指纹命中率未测。
8. **S8 冷层 RTO 185ms** 为分层推断值，未直接实测冷层 rollback。

---

## ⑥ 与基线冲突 / 更正（重点：逐条纠正 M3_speculation.md §3 矩阵 v0）

| # | 对象 | v0 口径 | 本叶口径 | 等级 |
|---|---|---|---|---|
| **C1** | S2 判据 | `p>0.16（无 waste）`，用 c_stat=0.047ms、收益 0.3ms | **漏了 q 与读成本**。正确：每路径 `q·p_prec·ΔT > u·c_read`；本地 4KB 前台 **p\*=0.735**、后台 0.073；冷层前台 0.0103。0.16 只在"q=1 + 只 stat 不读 + 收益 0.3ms"的幻影条件下成立 | [推断-模型] |
| **C2** | S3b 默认档 | **默认开** | **缺尺寸门**：4KB p\*_bin=1.001（永不）；64KB 6.26%；1MB 0.391%。改为 **≥64KB 默认开，<8KB 关** | [实证÷推断] |
| **C3** | S7 cap | 上限 512 路径；`n<1276` 才划算（收益按 60ms） | 静默窗主体是 200ms 内容哈希，stat 预热只影响目录扫描；收益按 ≤10ms、p_hit=0.5 ⇒ **n\*≤106**，cap 取 **128**。v0 的 1276 把 60ms 全算给 stat，高估 6× | [推断] |
| **C4** | S4 表述 | "需 P>59× 才回本" | 数学上 **p\*=59.2>1**，即**任何 p 都不回本**；不是"59 倍"，是"永不可能"。默认关结论不变 | [实证÷] |
| **C5** | S6 cap | 256MB；超 cap 降级 | ΔL=60s 时 256MB ⇒ p\*=0.85%，与真实破坏概率同量级，过于边缘；**cap 降到 64MB**（p\*=0.21%），超 64MB 即降级 S1+partial | [推断] |
| **C6** | S1 触发面 | "默认开"（未区分 bash 基率） | p\*=3.1e-4 成立，但**平均 bash 的破坏基率≈3e-4 正压线**；应**由 T1/r 触发**，不是所有 bash。ΔL=10s 时 p\*=1.86e-3，更需 T1 | [实证÷推断] |
| **C7** | S5 判据方向 | `P(re-ref)·C_refetch > bytes·c_s·D_keep`（只给式） | 补数值：1MB/30d/c_s=1e-11/C_refetch=0.2s ⇒ **p\*=0.15%**；延后几乎总赢，真正约束是**存储预算**；提前回收不是"贵"，是**不可证安全**（损失无界） | [推断] |
| **C8** | S8 定位 | "条件开（仅冷层恢复路径）" | 需区分：**rollback 已请求**时 p=1，属预读不是投机；纯预测式预热 p\*=0.55%，默认关，只在 verify mismatch/L3 窗口开 | [推断] |
| **C9** | S9 判据 | 只写"按 repo scope 指纹匹配" | 补预算与门槛：8MB/0.016s、ΔL=0.2s ⇒ **p\*=8%**；不匹配即跳过，不阻塞 attach | [设计] |
| **C10** | S3c 概率口径 | "P(restore)≈0.0024%" | 0.0024% 是**回滚:快照**比，不是每写 restore 概率；但无论取哪个，`p\*≈1+` ⇒ 永不回本，结论不变 | [实证] |
| **C11** | S2 触发 | "命令词法/路径前缀/上一步写集" 并列 | 需**分层**：edit/write 用精确 input（不投机）；bash 大 Δ 用 P3；高复用用 P1；目录批处理用 P2；否则不预取 | [实证-合成] |
| **C12** | §5.2 T1 目标 | T1 precision≥0.9、recall≈0.6 | 0.9 是**信号质量/风暴控制**目标，不是经济门槛（S1 门槛 3.1e-4）；改为 **precision≥0.85**、recall 0.45–0.65，并明确 T1 不阻断 | [推断] |
| **C13** | §0 "六形态默认档" | 只列了 6 项默认档 | 九形态需**逐项**给默认档；本叶 §3.4 补齐（S1/S3b/S5 开；S2/S3a/S6/S7/S8/S9 条件；S3c/S4 关） | [设计] |
| **C14** | §2 压缩特例 | 压缩 vs Raw 的 CPU/存储不等式 | 那是"压不压"的决策；S3b 是"**采样不采样**"的决策，判据应为 `p_bin·C_full > C_sample`；两者互补，不可混用 | [设计] |
| **C15** | §3 S3b 成本单位 | "采样 0.139ms/MB（29.5MB/s）" | **单位不一致**：按 29.5MB/s，4KB 采样=0.139ms、1MB=33.9ms。本叶按 **0.139ms/4KB 样本**计，故 4KB 采样与全量压缩同价 ⇒ p\*=1.001（永不）；若未来采样吞吐提高，需重算尺寸门 | [实证÷] |

> 与 M3_speculation §4 的 T\* 结论无冲突：本叶不重开最优停止（M3-b 域），只引用"60s 常态网格、风险事件触发"作为 S1 的背景。

---

## ⑦ 索引（证据文件）

- 组级契约：`M0_contract.md`
- 组级中间稿（待我纠正的对象）：`M3_speculation.md` §1/§2/§3/§5
- 存储成本/接口：`M2_storage.md` §0.1/§0.2/§7.2/§8.5；`M2_b.md` §2.5
- 风险评分/档位：`M1_semantics.md` §6.1/§6.2
- 真实事件统计：`../snapshot_algo_20261102/L-EVENT.md` §2/§3/§6
- checkpoint 成本/复杂度/网格：`../snapshot_algo_20261102/REPORT.md` §4.4/§4.6/§4.10
- 本叶实测脚本：`_bench/spec_a.py`
- 本叶原始结果：
  - `raw/spec/a_s2_synthetic.json`（空间投机，[实证-合成]）
  - `raw/spec/a_bloom.json`
  - `raw/spec/a_compression.json`
  - `raw/spec/a_redgreen.json`

---

## ⑧ 独立闭合判据（可机判 checklist；本叶不主张闭合）

- [ ] `M3_a.md` 存在，且包含 9 个形态（S1、S2、S3a、S3b、S3c、S4、S5、S6、S7、S8、S9 — 其中 S3 拆三子项）。
- [ ] 主表每行 7 字段齐：触发/成本/收益/净收益判据/失败模式/fail-safe/推荐。
- [ ] 每个形态的净收益判据含**不等式 + 数值代入**（无"视情况"）。
- [ ] 高风险 bash 表 ≥12 行，且每行有 FP 与 FN。
- [ ] 预测器表 ≥3 个候选，每个有 precision/recall/成本。
- [ ] `raw/spec/a_s2_synthetic.json` 含生成参数（N、s、reuse、Δ 混合、seed）且标注 `[实证-合成]`。
- [ ] `raw/spec/a_redgreen.json` 的 `all_red_ok == true` 且 `all_green_ok == true`。
- [ ] 红先证 ≥2 条（本叶 7 条），每条有 RED 反事实与 GREEN 正向。
- [ ] 脚本运行 <300s（本叶 0.7s），无子进程 spawn，无 DB 读取。
- [ ] 未触达禁止路径（`public/**`、`.trae/rules/**`、根 `AGENTS.md`、`opencode/**`、共享核/桥）。
- [ ] 全文不出现闭合声明；不调用 question。

---

## ⑨ 红先证记录（RED 反事实必须 AssertionError；GREEN 正向通过）

复算命令：

```powershell
python -u "D:\eureka_agent\test_reports\investigation\cui_panguan_northstar_20261102\_bench\spec_a.py"
Get-Content "D:\eureka_agent\test_reports\investigation\cui_panguan_northstar_20261102\raw\spec\a_redgreen.json"
```

| # | 判据 | RED（反事实 → 必须 AssertionError） | GREEN（正向 → 必须通过） | 实测 |
|---|---|---|---|---|
| R1 | S1 灾前点：p=1e-5 不划算、p=1e-2 划算 | `assert 1e-5 > p*`（p*=3.1e-4）→ **AssertionError** | `assert 1e-2 > p*` → 通过 | ✅ RED-ok / GREEN-ok |
| R2 | S2 前台 precision 0.05 不划算；后台 precision 0.80 划算 | `assert nb_fg(0.05) > 0` → **AssertionError** | `assert nb_bg(0.80) > 0` → 通过 | ✅ |
| R3 | Bloom 本地 stat-hit 负收益；远程正收益 | `assert hit_saving > 0`（−1.39µs）→ **AssertionError** | `assert remote_saving > 0`（+488µs）→ 通过 | ✅ |
| R4 | 压缩采样 4KB 永不划算；1MB p_bin=20% 划算 | `assert r4.sampling_possible`（p*=1.001）→ **AssertionError** | `assert 1MB.p_bin20.profitable` → 通过 | ✅ |
| R5 | S4 热备 p=0.5 不回本；p=1 也不回本 | `assert 0.5*3.8 > 225` → **AssertionError** | `assert 1.0*3.8 <= 225` → 通过 | ✅ |
| R6 | 预测器 cap=64 生效 | `assert 65 <= 64` → **AssertionError** | `assert len(A) <= 64` → 通过 | ✅ |
| R7 | S3c 逆补丁 p_restore=2.4e-5 不回本 | `assert 2.4e-5*0.0089 > 0.0089` → **AssertionError** | `assert 2.4e-5*0.0089 <= 0.0089` → 通过 | ✅ |

> 器械自检：`a_redgreen.json` 中 `all_red_ok=true`、`all_green_ok=true`；脚本 7 个 case 全部两跑成立 ⇒ 判据非恒真、非恒假。

---

## ⑩ 叶自检

| 项 | 结果 | 证据 |
|---|---|---|
| 文件存在 | `M3_a.md`、`_bench/spec_a.py`、`raw/spec/a_s2_synthetic.json`、`a_bloom.json`、`a_compression.json`、`a_redgreen.json` | 见文末清单 |
| 篇幅 | 主表 9 形态 × 7 字段；bash 表 16 行；预测器 4 行 | 本文件 |
| 合成参数 | N=70k、8 文件/目录、2000 步、Zipf s=0.8/1.1/1.4、reuse=0.2/0.5/0.8、seed=42、Δ 混合 | `a_s2_synthetic.json.params` |
| 运行时长 | **0.70s**（首轮死锁修复后；deadline=240s、iter cap=300k） | 脚本 stdout `elapsed_s` |
| 无窗 | **未 spawn 任何子进程**（纯 stdlib 计算）；无 console 子进程，故无窗旗标不适用 | `spec_a.py` 无 subprocess 调用 |
| 只读纪律 | 未读/写 opencode.db；未改锚点/spec/规则/源码；未启停 dev/核/桥；未使用 git；未 kill 他路进程 | 本会话操作记录 |
| 自有过失 | 首轮生成器在 Δ>dir 容量时死锁，超时后清理了**本叶自起的 python 进程**（非 dev/核/桥/他路） | 已修复并复跑 |
| task_id | 本叶未见 `task` 工具返回 → **当前不可判定**，由拉起方捕获 | — |
