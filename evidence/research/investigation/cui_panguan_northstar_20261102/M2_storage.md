# M2 存储与算法（终稿 · Q6 + Q8 + 550k + 接口草案）

> 归属：M2 / 性质：设计研究，不构成闭合
> 证据等级约定：[实证] / [源码] / [推断] / [设计] / [不可判定]
> 写面：`test_reports/investigation/cui_panguan_northstar_20261102/`（本文件 + `M2_a..d.md` + `raw/` + `_bench/`）
> 上级：GL-CUI-NS。本层不调用 question；遇人类裁决点返回闸门包。
> 一句话：**用「稀疏保留 + 周期基线 + 冷压缩 + 分层」把 SA 压到 ~0.4–0.9%（70k 实测锚 + 550k 推断），代价是 RPO 分钟级、RTO 单路径毫秒级/整断面百毫秒级；EC 单机不划算，精确去重不是主杠杆，去重来自共享基线而非写内容重复。**

---

## §0 结论与推荐（给决策用）

### 0.1 推荐北极星工作点 = **P5**

> **N=90 天保留（近 1 天全密 + 对数稀释 base=2）＋ 每 K=7 个断面一个基线 ＋ zstd-9 冷压缩 ＋
> 热(0–7d)/温(7–30d)/冷(30–90d) 三层 ＋ 单机不做 EC ＋ CDC 仅对大文件按需开启。**

| 维度 | 推荐值 | 依据 |
|---|---|---|
| 保留视界 | 90 天；近端 ≤4h 粒度、30 天处 16h、90 天处 2.67 天 | M2-a 表 1 [实证] |
| RPO（丢多少工作） | 典型 60s（治理五点 + Δ>0 且 >30–60s 补点）；最坏 = 两个 checkpoint 间隔 | REPORT §4.10 [实证/设计] |
| RTO（单路径） | K=7 界：~3.7–4.1ms 热；~11ms 温；~185ms 冷 | M2-d 表 [实证] + 分层 ×3/×50 [推断] |
| RTO（整断面 Δ=100） | K=7：串行 426ms / 16 线程 116ms；K=30：919/349ms | M2-d [实证] |
| SA_extra（70k） | 未压 1.622%；压后 **≈0.85%**（内容 zstd-9 + 元数据 1.5×） | M2-a [实证] + 压缩折算 [推断] |
| SA_extra（550k） | 保守 **≈1.0%**（未压 1.016%；压后 ~0.3–0.6%） | M2-a/M2-c [推断] |
| overhead | ≈0（后台摄取；checkpoint 发布 Δ=0 6.39ms） | L-CORE [实证] |
| 不做 | 秒级连续断面、单机 EC、全量 manifest 每点落盘、全节点常驻内存 | M2-a §③ 表 6 |

**为什么不是更密的 P1/P2**：M2-c 的率失真前沿显示，R 超过 ~3.3–5% 后每 +1% 磁盘买不回 1h 可恢复时间（12h→1h 要 +18.2% 磁盘只换 5.5h = 0.30h/+1%）。人类裁决「秒级闪回不必要」在此有**定量**依据，不是直觉。
**为什么不是更省的 P6**：K=90 把最坏重放推到 89 步（~30.8ms/路径热、~1.5s 冷），而 SA 只比 K=7 低零点几个百分点——**被 P5 支配**。

### 0.2 关键数字速览

| 指标 | 70k | 550k | 等级 |
|---|---:|---:|---|
| checkpoint Δ=0 / Δ≤10 / Δ=100 | 6.39 / 18.6–37.9 / 253.7 ms | 6.4–9 / 19–45 / 260–450 ms | [实证] / [推断] |
| 单路径 RTO（纯 delta，D=200） | 63.6 ms | 64–75 ms | [实证] / [推断] |
| 单路径 RTO（K=7 最坏 6 步） | ~3.7–4.1 ms | ~3.8–20 ms | [实证] / [推断] |
| 整断面 RTO（Δ=100，K=7） | 116–426 ms | ~120–450 ms | [实证] / [推断] |
| SA_extra N=7/30/90（未压） | 0.821 / 1.327 / 1.622 % | 1.008 / 1.013 / 1.016 %（保守） | [实证] / [推断] |
| SA_extra N=7/30/90（压后） | 0.43 / 0.70 / 0.85 % | ~0.3–0.6 % | [推断]（由实测内容/元数据拆分折算） |
| 冷压缩 zstd-9 | 3.30× 文件集；4.73× 变更流 | 不降（语料更大） | [实证] / [推断] |
| 精确去重（tool write） | 0/127 | ~0–0.1% | [实证] / [推断] |
| CDC 净去重（512–8K） | 4.85%（工作集） | ~5% 量级 | [实证] / [推断] |
| checkpoint 最优间隔 T* | 9.59 s（存储侧成本模型） | 同量级 | [推断] |

---

## §1 术语、SA 口径与基线

### 1.1 术语（引用 M0_contract §2，不重定义）

F/D/Δ、CAS、manifest、root、journal、jseq、RPO、RTO、SA、overhead、五点、灾前点、近密远疏 —— 同 M0_contract。

新增本层工作定义：

| 符号 | 定义 |
|---|---|
| **SA_extra** | 保留断面的历史增量字节 / 工作集 W（**不含当前工作集本身**） |
| **SA_total** | (W + 历史增量) / W = 1 + SA_extra |
| **保留视界 N** | 可回滚的最远年龄（天） |
| **保留粒度 g(t)** | 年龄 t 处相邻保留点的最大间隔 |
| **K（基线间隔）** | 每 K 个保留断面存一份完整基线；重放 ≤ K−1 步 |
| **R-D 前沿** | 率 R=SA_extra 与失真 D=回滚间隔的权衡曲线 |

> **口径更正（必读）**：L-CORE B5 的「磁盘放大 0.064（N=50）/0.016（N=200）」分母是**100 版全量之和**，不是工作集。
> 按 M0 的 SA=快照/工作集重算，同一实验 SA_extra = **6.44（N=50）/1.61（N=200）**——该实验 100 版累计写 60MB 而工作集仅 10/40.96MB。**两套口径不可直接比较**（M2-a §⑥ C1；[实证算术]）。

### 1.2 基线（只引用，来源=snapshot_algo_20261102/REPORT.md + L-CORE/L-GIT）

- checkpoint 70k：Δ=0/1/3/10/100 = 6.39 / 18.56 / 21.63 / 37.86 / 253.74 ms [实证]
- 2k vs 70k Δ≤10 差 ≤2.8ms（O(Δ) 平坦）[实证]
- diff Δ=1/10/100 = 0.54/1.02/8.35 ms；restore 200KB = 3.58ms [实证]
- cold build 70k = 191.4s / 1,855,505 节点 / 313MB / RSS 965MB [实证]
- 事件保真：edit diff 3000/3000 非空（p50 987B）；write content 100% 无 diff；bash 真写 4.4–6.4% [实证]
- dev 真实 F=42,847 / 2.28GB；scope 收窄 13,016 / 8,542 / ~1.7k [实证]
- 写尺寸：write p50 3.9KB；edit old p50 183B / new p50 330B [实证]
- 工作集尺寸（M2-a 只读采样 92,982 文件）：均值 31.8KB / p50 428B；W(70k)=2.228GB [实证]

---

## §2 叶拓扑与 task_id 台账

| 叶 | 域 | 关键产出 | task_id（逐字） | 状态 |
|---|---|---|---|---|
| M2-a | 稀疏保留 N=7/30/90 + 分层 + 冷压缩 + 纠删码 | SA/RTO/压缩/EC 六表 | `ses_e6378a128ffeLC6V8DFAoXu5EM` | 已完成（调查） |
| M2-b | 去重 + Bloom/指纹/数论 + 图闭包 | 去重率/Bloom 曲线/数论界/闭包 | `ses_e636af5baffeC6lhuwDPixCQVm` | 已完成（调查） |
| M2-c | 信息论下界 + checkpoint 价值 + 550k 外推 | R-D 前沿/T*/外推表 | `ses_e636ada06ffeexyTrcVZmG8ZLZ` | 已完成（调查） |
| M2-d | delta 链/基线/并行重放 RTO | 链深×K×并行 RTO 表 | `ses_e63788c3effeGm49RZQD8fK63b` | 已完成（调查） |
| M2（本线程） | 拓扑复核 / 跨叶裁决 / 本文件 | 本文件 | —（非 subagent） | 已完成（调查） |

> 并发：同 lead 在飞 ≤2；Free 8.3–8.6GB（≥6GB 硬门）。四叶单轮实测 max 60.2s（≤300s）。
> 叶未自报 task_id（正确）；上表由本 lead 从 task 工具结果逐字抄录。**不宣称闭合**。

---

## §3 Pareto 前沿（Q6 核心）

### 3.1 六工作点（70k；RPO=checkpoint 间隔；RTO=单路径热层；SA_extra=压后）

| # | checkpoint 间隔 | 保留视界 | 基线 K | 压缩/分层 | RPO | RTO/路径（热→冷） | SA_extra | overhead | 判定 |
|---|---:|---:|---:|---|---:|---:|---:|---:|---|
| **P1** | ~1 step (~1s) | 全（90d） | 无 | 无 / 全热 | **~1s** | 0.19ms | **15.88%** | ≈0 | 极保护极端 |
| **P2** | 10s | 全（90d） | 7 | zstd-3 / 热 | 10s | 3.7ms | **~4.8%** [推断] | ≈0 | 全密+压缩 |
| **P3** | 10s | 7d | 7 | zstd-3 / 热 | 10s | 3.7ms | **~0.43%** [推断] | ≈0 | 7d 够用时支配 P2 |
| **P4** | 60s | 30d | 7 | zstd-9 / 三层 | 60s | 3.7→11→185ms | **~0.70%** [推断] | ≈0 | 精简北极星 |
| **P5** | 60s | 90d | 7 | zstd-9 / 三层 | 60s | 3.7→11→185ms | **~0.85%** [推断] | ≈0 | **推荐北极星** |
| P6 | 5min | 90d | 90 | zstd-19 / 冷归档 | 5min | 30.8→~1.5s | ~0.75% [推断] | ≈0 | **被 P5 支配** |

> 说明：P3 与 P2 的 RPO/RTO 相同，P3 SA 更低但视界只有 7 天——**不是严格支配**（视界是收益）。P6 与 P5 视界相同、SA 相近但 RPO/RTO 更差 ⇒ **严格被支配**，不列入前沿。前沿 = **P1…P5 五点**。
> SA 压后数值由 M2-a 实测的「内容/元数据拆分 + zstd-9 3.30× + 元数据 1.5×」折算，标 [推断]；未压值见 §4。

### 3.2 为什么 P5 是北极星（而不是最省或最密）

1. **磁盘爆炸是核心假设**（人类裁决 6/8）：P5 把 90 天 70k 历史压到 ~0.85%（≈18.9MB / 2.228GB），相对全密全 blob 的 15.88% 降 **~95%**；550k 也仅 ~1%。
2. **抗灾不需要秒级**：P5 的 RPO 60s、RTO 单路径 3.7ms、整断面 Δ=100 约 116–426ms——对「大灾难止损」绰绰有余；再密只买到 <1h/+1% 的边际。
3. **O(Δ) 可扩展到 550k**：checkpoint/RTO 平坦（[实证] 2k vs 70k + [推断] 550k），唯一规模风险是 cold-build（~7.6GB RSS），应在 bootstrap 单独设计分片。
4. **EC 单机不划算、去重不是主杠杆**：见 §6/§7，避免为「伪收益」付复杂度。

---

## §4 稀疏保留 N=7/30/90 与 delta 基线（Q6 实测）

### 4.1 保留曲线与 SA（70k，C=24/天，W=2.228GB）

| N | 保留断面 | 最坏回滚粒度 | SA_extra（未压） | SA_total | SA_extra（压后，[推断]） | 变更数 |
|---:|---:|---|---:|---:|---:|---:|
| 7 | 91 | 4h | **0.821%** | 1.0082 | **0.43%** | 745 |
| 30 | 142 | 16h | **1.327%** | 1.0133 | **0.70%** | 1,217 |
| 90 | 178 | 2.67d | **1.622%** | 1.0162 | **0.85%** | 1,471 |
| 全部 | 2160 | 1h | 15.88% | 1.1588 | ~4.8% | 14,834 |

> 保留曲线 = 近 1 天全密；其后每翻倍年龄采样间隔翻倍（base=2）。N=90 vs 全保留：额外存储 −89.8%，代价是远端粒度 2.67 天。
> 元数据双锚：14.83KB/变更（L-CORE 70k 反解）vs 3.27KB/变更（2k/深度10 实测），低锚下 SA_extra = 0.434/0.695/0.859%。本表取高锚（保守）。

### 4.2 delta 链 + 周期基线（RTO 实测）

单路径 RTO 随链深线性：**RTO_ms ≈ 4.05 + 0.2988·D**（R²=0.9995）[实证]；瓶颈是**每 patch 一次小文件 open+read（70–86%）**，不是解压/逆应用。

| D（重放步） | 1 | 7 | 30 | 90 | 200 |
|---|---:|---:|---:|---:|---:|
| 纯 delta RTO（ms） | 3.68 | 6.06 | 13.80 | 31.07 | 63.63 |

| 策略 | 最坏重放步 | 单路径最坏 RTO | 存储相对纯 delta | Δ=100 整断面（串行 / 16 线程） |
|---|---:|---:|---:|---:|
| 纯 delta（无基线） | 2159 | 92.0ms（模型）/ 大 | 1.000× | — |
| **K=7** | 6 | **~3.7–4.1ms** | **1.564×** | **426ms / 116ms** |
| K=30 | 29 | ~13.5ms | 1.132× | 919ms / 349ms |
| K=90 | 89 | ~30.8ms | 1.044× | — |

> 并行加速比（Δ=100，D=200）：T1 9.90s → T4 3.46s（2.86×）→ T16 3.13s（**3.16×**），Amdahl p≈0.80；去 fsync 仅省 ~6% ⇒ fsync 非主瓶颈，**GIL/小文件争用**是并行上限。
> 惰性物化（只回滚受影响路径）比全树物化快 **3786×** [实证]。

### 4.3 550k 外推（[推断]，假设显式）

| 指标 | 70k 实测 | 550k 外推 | 假设 |
|---|---:|---|---|
| SA_extra N=7/30/90 | 0.821/1.327/1.622% | **1.008/1.013/1.016%**（保守） | 变更吞吐随 F 等比；分母 ×7.86 |
| 90 天历史字节（N=90） | 36.1MB | **283.9MB** 未压 / ~52–110MB 压后 | 同比例 |
| checkpoint Δ≤10 | 18.6–37.9ms | 19–45ms | O(Δ) 平坦（2k vs 70k 实证） |
| checkpoint Δ=100 | 253.7ms | 260–450ms | DB 页缓存 + 节点数 ↑ |
| 单路径 RTO D=200 | 63.6ms | 64–75ms | patch 数不变；路径深度 1–17 |
| Δ=100/D=200 串行重放 | 8.03s | 8.0–8.3s | patch 字节与 F 无关 |
| cold build | 191.4s / RSS 965MB | **~1504s（25min）/ ~7.6GB RSS** | 线性 ×7.86；**>5min 不可跑** |
| DB / 节点 | 313MB / 1.86M | ~2.46GB / ~14.6M | 线性 |
| 全树 walk | 3.79s | ~29.8s | 线性 |
| 真实灾后冷缓存 RTO | 未测 | **[不可判定]** | 热页缓存假设失效 |

> **550k 的 checkpoint/RTO 是平的，线性放大的是 cold-build/节点/DB/内存**——北极星的规模风险不在稳态，在首次 bootstrap。550k 未直接实测（纪律），全部标 [推断]，不得当 [实证]。

---

## §5 Q8：非 IT 直觉（5 条，均附可验证界/实测 + 550k/集群判定）

| # | 直觉 | 可验证界 / 实测 | 550k / 集群判定 |
|---|---|---|---|
| **N1** | **压缩天花板由「上下文长度」决定，不由字节频率决定** | order-0 天花板 1.25×、order-1 1.87×；实测 lzma **5.43×**（history_mix）；语料 64KB→1MB 比值 **+59%** | 语料更大 ⇒ 比值不降（[推断]）；集群共享 CAS 语料更大，压缩比不降 |
| **N2** | **保留是率失真：省空间与丢时间严格成反比，边际必然塌缩** | `R(%)·D_exp(h) ≈ 9.9`（15 点 ∈[9.9,10.6]）；R 3.3%→5.0% 起 **<1h/+1%**；12h→1h 要 +18.2% 磁盘只换 5.5h（0.30h/+1%） | R、D 是比率，与 F 无关 ⇒ **550k 同一前沿** |
| **N3** | **保留密度应匹配「恢复请求的年龄先验」，不是统一密度** | 同 R=0.826%：近因先验下 log thinning D=0.58h，uniform=12h（好 20×）；均匀先验下反过来 | 集群按实例/会话先验配置 `Retention.density`（[设计]） |
| **N4** | **指纹长度由对抗性生日决定，不由规模决定** | 550k：256-bit 1.31e-66 / 128-bit 4.44e-28（都安全）；但 128-bit 对抗生日 2⁶⁴（ASIC 18ms–18s），256-bit 2¹²⁸ 不可行 | **550k/集群都必须 256-bit**（agent 可选择写入内容） |
| **N5** | **重尾下最优打点由「工作爆发尺度」决定，磁盘不是约束** | E[min(W,T)] 在 T>xm 后饱和（Pareto α=1.2 → 6h）；T*=9.59s；T=1h 时丢失成本/固定开销 ≈ **1.4×10⁵** | 与 F 无关（每路径）⇒ 550k 同量级（[推断]） |
| N6（附） | **去重不是「写内容重复」，是「共享基线」** | 精确 write 去重 **0/127**；CDC net **4.85%**；跨实例 50/75% 是设计而非写重复 | 550k 仍成立；集群收益来自共享 CAS，不是重复写 |

### 5.1 指纹/数论界（550k）

| 位数 | 生日碰撞 @550k | Schwartz-Zippel 并集（1MB blob, 550k 次） | 判定 |
|---|---:|---:|---|
| 64-bit | 8.20e-9 | **3.13e-8** | 非对抗勉强；**不可作 OID** |
| 128-bit | 4.44e-28 | 1.70e-27 | 非对抗安全；**对抗不安全**（2⁶⁴ 生日可算） |
| 256-bit | 1.31e-66 | 4.98e-66 | **推荐 OID** |

| 结构 | 550k 实测/闭式 | 判定 |
|---|---|---|
| Rabin rho9 512–8K | 边界稳定 **95.4%**、chunk 复用 **79.0%** | 源文件推荐；64-bit 只做边界 |
| gear rho9 | 86.3% / 73.9% | 次选 |
| cas_store 默认 4–64K | 22.5%（gear）/31.9%（Rabin）稳定 | **不适配小文件** |
| CRT 6×52 | 重构 100%、1 擦除 100%、空间 +21.9% | 仅分片校验，不压缩 |
| Merkle binary | 深 20 / proof **640B** / verify 22µs | **proof 最优** |
| Merkle fanout16 | 深 5 / proof **2,171B**（闭式 2,400B）/ verify 11.4µs | 验证快但 proof ×3.4 |
| Merkle fanout256 | 深 3 / proof 24,480B | 不推荐 |

> **跨叶裁决 C-1**：M2-c 的「radix16 proof=160B」只在「每层 1 个哈希」的非标准二叉特例成立；标准哈希型 k-ary Merkle 每层需 k−1 个兄弟哈希 ⇒ **radix16 = (16−1)×32×5 = 2,400B**（M2-b 实测 2,171B 短组）。**采用 M2-b**。radix16 是「更新深度/节点大小」甜点，不是 proof 甜点；proof 优先 binary。

### 5.2 图闭包（Q8-d）

- **回滚不需要依赖闭包**：journal 已给出精确 `{path,before,after}` 写集；TS import 图反向闭包 1 种子均值 7.0%、20 种子 34.9%（max 51.4%）⇒ 用闭包会把回滚面放大 7–35%，且不能替代写集。
- 图闭包只服务**构建/测试失效传播**，且必须用精确反向边（长尾）。
- **去重二部图下界**：4,199 文件 / 36,521 唯一 chunk / 下界 40,105,222B（gross 8.84%）；物理 spool 与下界逐字节相等。**索引后 net 4.85%**——下界必须同时报索引成本。

---

## §6 冷压缩、分层、纠删码（Q6 / Q8-c）

### 6.1 冷压缩（真实文本 2.64MB，9 档实测）

| 档位 | ratio | 压 MB/s | 解 MB/s | 定位 |
|---|---:|---:|---:|---|
| zstd-3 | 3.08× | 106.4 | 462.0 | **默认热/温** |
| zstd-9 | **3.30×** | 29.5 | 365.0 | **冷层推荐** |
| zstd-19 | 3.46× | 2.31 | 415.3 | 归档（写一次） |
| lzma-6 | 3.46× | 1.73 | 38.0 | 归档（慢） |

- **变更流**上更高：zstd-9 4.73× / lzma-6 5.43×（M2-c）——两者不冲突，源不同（文件集 vs 变更流）。
- **<512B 不压**：330B 用 lzma 膨胀到 0.94×；987B 仅 1.31×。
- 二进制/已压缩内容 ratio 会降到 1.2–2×，**不可把 3.3× 外推到二进制**。

### 6.2 分层（0–7d 热 / 7–30d 温 / 30–90d 冷）

| 场景 | 成本指数（热=1） | RTO 倍数 |
|---|---:|---:|
| 全热 | 1.000 | 1× |
| 三层 | **0.63（−37%）** | 温 3× / 冷 50× |
| 目标全冷 | — | 50× |

> 分层不改 SA，只改介质；省 ~37% 成本换温层 3×、冷层 50× 恢复延迟（$ 比例为 [设计]，非本机实测）。

### 6.3 纠删码（GF(256) 系统化 RS）

| 配置 | 存储放大 | 编码 MB/s | 解码 MB/s | 单分片重建 |
|---|---:|---:|---:|---|
| 4+2 | 1.50 | 92.1 | 52.8 | 9.0ms/256KB |
| 8+2 | **1.25** | 89.6 | 26.3 | 23.9ms/512KB |
| 10+4 | 1.40 | 54.1 | 21.5 | 40.6ms/640KB |

**结论：单机 SSD 不划算。** EC 只防 bit-rot 不防盘损，却 +25–50% 存储 + 20–50× 解码 CPU。仅在跨设备/跨 AZ 容错或冷归档 scrub 时启用；优先 8+2。**喷泉码未实测**（[不可判定]）——其无率特性不改变「+1/r 存储」的基本权衡，且本场景无丢包信道，收益有限。

---

## §7 去重 / Bloom / 图（Q8-b；净收益判据）

### 7.1 去重真实量级（关键纠偏）

| 层 | 实测 | 70k 投影 | 550k 投影 | 等级 |
|---|---:|---:|---:|---|
| tool write 精确内容 | **0/127（0%）** | ~0% | ~0–0.1% | [实证]/[推断] |
| edit newString 精确 | **0/467** | ~0% | ~0% | [实证] |
| 工作集整文件精确 | 0.0653%（字节） | 1.45MB | 11.4MB | [实证]/[推断] |
| 工作集 CDC gross（512–8K） | 8.84% | 197MB | 1.55GB | [实证]/[推断] |
| 工作集 CDC **net**（48B/chunk） | **4.85%** | **108MB** | **849MB** | [实证]/[推断] |
| 同路径重写 CDC | 3.50%（p50 0%） | 3.5% | 3.5% | [实证] |
| 1 行编辑（200KB，L-CORE） | 89.07% | 仅大文件+小编辑 | 同条件 | [实证] |
| 跨实例共享 CAS（2/4） | **设计 50%/75%** | — | — | [设计] |

> **不能说「去重省很多」**：精确去重 ≈0；CDC net 4.85% 是工作集级；跨实例 50/75% 是共享基线的设计收益，**不是观察到的写重复率**。CAS 精确去重仍应保留（幂等/省一次写），但不是 SA 主杠杆。

### 7.2 Bloom（负缓存）净收益

```
saving_per_write = (1 − p)·C_check − C_query − C_add
判据：C_check > (C_query + C_add)/(1 − p)
```

| 场景 | 实测/估算 | 净收益/写 | 判定 |
|---|---|---:|---|
| 本地 stat miss（Python） | C_check 7.68µs | +0.35µs | 打平 |
| 本地 stat hit（Python） | 5.93µs | **−1.38µs** | 不划算 |
| 本地 stat+read4k | 112.3µs | +104µs | 划算 |
| 远程 has() RTT 0.5ms | 500µs | +488µs | **强烈划算**（跨实例主战场） |
| native [推断] | ~0.2µs 查询+插入 | +5.7–7.4µs | 有限正收益 |

- 推荐 **m/n=10, k=7**：FP 实测 0.93%（理论 0.82%），550k 内存 **0.66MB**；m/n=8 → 2.07%/0.53MB；m/n=12 → 0.24%/0.79MB。
- **GC 必须按 epoch 重建或墓碑**；写后必 add（漏 add 只失去去重，不破坏正确性）。
- CMS（热点）：w=2719,d=5，ε=0.001N,δ=0.01，54.4KB；12 组配置 0 越界；需配 Space-Saving 枚举 hot set。

---

## §8 存储层接口草案（收敛版；供 M4 接口契约引用）

> [设计]，非实测。语言无关，Rust 风格。**依赖方向**：`retention → tree + journal`，`tree → blobstore`，`tiering → blobstore`，`recovery → tree + blobstore`，`journal` 独立；**禁止反向依赖**。

### 8.1 blobstore（CAS）

```rust
pub trait BlobStore {
    fn put(&self, bytes: &[u8], codec: Codec) -> Result<Oid, StoreError>;       // 幂等
    fn put_batch(&self, items: &[(&[u8], Codec)]) -> Result<Vec<Oid>, StoreError>; // group-commit
    fn get(&self, oid: Oid) -> Result<BlobReader, StoreError>;                  // 惰性读
    fn has(&self, oid: Oid) -> bool;                                            // 供 Bloom 前移
    fn size(&self, oid: Oid) -> Option<u64>;
    fn gc(&self, keep: &dyn Fn(Oid) -> bool) -> GcReport;                        // mark/sweep
}
pub enum Codec {
    Raw,
    Zstd { level: u8, window_log: u8 },          // 冷层 level=9；<512B 不压
    Cdc  { min: u32, max: u32, mask: u8 },        // 源文件 512–8K rho9；大文件 4–64K rho13
    Ec   { k: u8, m: u8 },                        // 可选；单机默认关闭
}
pub struct Oid([u8; 32]); // SHA-256；64-bit 只可用于 chunk 边界，不可作 OID
```

### 8.2 tree（持久 manifest）

```rust
pub trait TreeStore {
    fn root(&self) -> RootId;                                                     // 32B 提交点
    fn apply(&self, base: RootId, delta: &[EntryDelta]) -> Result<RootId, StoreError>; // O(Δ·depth)
    fn get(&self, root: RootId, path: &Path) -> Result<Option<Entry>, StoreError>;
    fn diff(&self, a: RootId, b: RootId) -> Result<Vec<EntryDelta>, StoreError>;   // node-id 剪枝
    fn walk(&self, root: RootId, prefix: &Path, f: &mut dyn FnMut(&Path, &Entry));
    fn prove(&self, root: RootId, path: &Path) -> Result<MerkleProof, StoreError>; // 默认 binary 640B@550k
}
pub struct Entry { pub oid: Oid, pub mode: u32, pub size: u64 }
pub enum EntryDelta { Add(Path, Entry), Modify(Path, Entry), Remove(Path) }
```

### 8.3 journal（WAL）

```rust
pub trait Journal {
    fn append(&self, rec: &Record) -> Result<Jseq, StoreError>;  // 单写者；每行 len+CRC
    fn flush(&self) -> Result<Jseq, StoreError>;                 // group fsync
    fn scan(&self, from: Jseq) -> Result<Box<dyn Iterator<Item = Record>>, StoreError>;
    fn truncate_tail(&self) -> Result<Jseq, StoreError>;         // 崩溃截断
}
pub struct Record { pub jseq: u64, pub ts: i64, pub writer: SessionId, pub path: Path,
                    pub op: Op, pub before: Ref, pub after: Ref, pub patch: Option<Patch>,
                    pub confidence: Conf } // exact|derived|observed|unknown
```

### 8.4 retention（保留 + 周期基线；密度可配置）

```rust
pub trait Retention {
    fn plan(&self, cps: &[Checkpoint], now: i64) -> KeepSet;   // 安全点永不稀释
    fn density(&self, age_secs: i64) -> f64;                   // ρ(t)：对数/指数/均匀按先验
    fn baselines(&self, kept: &KeepSet) -> Vec<CheckpointId>;  // 每 K 个留一个；推荐 K=7
}
pub struct LogThinning { pub near: Duration, pub base: u32, pub horizon_days: u32 }
// N=7/30/90 由 horizon_days 决定；density 必须可配置（近因先验 ≠ 均匀先验）。
pub struct BaselinePolicy { pub k: u32 } // K=7 推荐；K=90 只降 ~0.4% SA 却把 RTO 推到 89 步
```

### 8.5 tiering（介质 + 压缩档位）

```rust
pub trait Tiering {
    fn classify(&self, oid: Oid, age: Duration, refs: u32) -> Tier; // Hot|Warm|Cold
    fn codec(&self, tier: Tier, size: u64) -> Codec;                // 热 zstd-3 / 冷 zstd-9 / <512B Raw
    fn demote(&self, oids: &[Oid], to: Tier) -> Result<(), StoreError>;
    fn promote(&self, oid: Oid) -> Result<(), StoreError>;          // 惰性物化
    fn prefetch(&self, roots: &[RootId], budget_bytes: u64);        // 与 M3 协同
}
pub enum Tier { Hot, Warm, Cold }
```

### 8.6 dedup index（可选；默认不阻塞主路径）

```rust
pub trait DedupIndex {
    fn maybe_has(&self, oid: Oid) -> bool;                  // Bloom: FP 0.93% @ m/n=10
    fn add(&self, oid: Oid);                                // 写后必 add
    fn rebuild_epoch(&self);                                // GC 后重建
}
pub trait Hotness { fn estimate(&self, oid: Oid) -> u64; }  // CMS w=2719,d=5；配 Space-Saving
```

### 8.7 recovery（守卫式 + 并行重放）

```rust
pub trait Recovery {
    fn restore_paths(&self, cp: Checkpoint, paths: &[Path]) -> Result<Vec<Conflict>, StoreError>;
    fn replay(&self, baseline: RootId, records: &[Record], parallelism: usize) -> Result<RootId, StoreError>;
}
// 不变量：cur != after ⇒ conflict（不覆盖他人）；cur == before ⇒ 幂等跳过；
// RTO 由 K 界（≤K−1 步/路径）；整断面 = Δ × 单路径 / 并行度（Amdahl p≈0.80）。
```

---

## §9 失败模式 / 边界

1. **元数据锚不确定**：14.83KB/变更（70k 反解）vs 3.27KB（2k 实测）差 4.5×；SA 的 26–60% 由元数据构成。本层双列给出，真实 70k 小文件元数据未直接实测。
2. **C（checkpoint 节奏）是线性敏感项**：SA_extra ∝ 保留断面数 ∝ C；模型取 24/天，非实测。
3. **RTO 口径差**：M2-a 模型给 0.19–3.79ms/文件（4KB 读 p50 + 8.9µs 逆应用）；M2-d 直接实测给 3.7–30.8ms/路径（每 patch open+read 占 70–86%）。**以 M2-d 为准**，M2-a 视为下界。
4. **整断面 RTO 扇出**：Δ=100、D=200、串行 8.03s；并行只 ~3.16×（GIL/小文件争用）。K=7 是硬需求，不是可选优化。
5. **压缩只对文本成立**：二进制 ratio 1.2–2×；<512B 压缩膨胀。
6. **EC 解码含矩阵求逆**：生产可预计算逆矩阵快 2–3×；本表保守。
7. **去重样本偏置**：127 write 来自 recent 通道，0% 可能被调查产物放大；不能当产品真值。
8. **Bloom Python 原型不代表 native**：本地 stat-hit 负收益；必须按目标语言重测。
9. **550k 未实测**：cold build >5min 纪律；全部 [推断]。
10. **真实掉电 / 冷缓存 RTO / 多实例并发**：未测，[不可判定]。

---

## §10 未判定（Top 5）

1. **550k 直接实测**：cold build ~25min（>5min 纪律），checkpoint/SA/RTO 全为 [推断]；真实内存 ~7.6GB 是否会 OOM 未验证。
2. **真实灾后冷缓存 RTO**：所有 RTO 在热页缓存下测得；冷缓存叠加磁盘延迟量级未知。
3. **70k 小文件真实元数据/变更字节**：14.83KB 与 3.27KB 差 4.5×，SA 绝对值的最大误差源。
4. **生产 checkpoint 节奏 C 与 Δ 分布**：SA 对 C 线性、对 Δ 近似线性；dev 样本不代表产品。
5. **跨实例共享 CAS 的真实收益与 GC/并发侵蚀**：50/75% 是设计算术，未在分布式 CAS 实测。

附加：喷泉码未实测；二进制压缩比未采样；真实掉电 root/目录项持久性未测；多写者并发未测。

---

## §11 与基线的冲突 / 更正（汇总）

| # | 对象 | 原口径 | 更正 | 等级 |
|---|---|---|---|---|
| **C-1** | Merkle radix16 proof | M2-c：160B（1 hash/层） | **标准 k-ary 每层需 k−1 兄弟**：radix16 = 2,400B（实测 2,171B）；binary 640B 才是 proof 最优 | [实证] |
| **C-2** | L-CORE B5「磁盘放大 0.064/0.016」 | 常被当 SA | 分母是 100 版全量；按 SA=快照/工作集重算 = **6.44/1.61**。**口径不可混用** | [实证算术] |
| **C-3** | RTO 3.58ms（L-CORE restore） | 常被当 delta 链 RTO | 那是单版本 restore；delta 链 RTO = **O(Δ×重放深度)**，D=200 单路径 63.6ms，整断面 Δ=100 串行 8.03s | [实证] |
| **C-4** | 「CDC 省 89%」 | L-CORE 200KB+1 行编辑 | 2–65KB 源文件整文件重写 chunk 复用仅 **3.50%**；默认 4–64K 参数不适配小文件 | [实证] |
| **C-5** | 「精确去重省很多」 | CAS 直觉 | 真实 tool write **0/127**；工作集整文件 0.0653%；CDC net 4.85%；跨实例 50/75% 是共享基线设计 | [实证]/[设计] |
| **C-6** | 「近密远疏一定最优」 | M2-a 设计选择 | 只在**近因先验**下最优；均匀先验下 uniform 更优（同 R：log D=1.29h vs uniform 12h，但 log 只覆盖 7d）。应可配置 | [实证-模型] |
| **C-7** | 「checkpoint 越密越费磁盘」 | 直觉 | delta+CAS 下总存储与节奏无关；节奏只影响固定开销（∝1/T）与 RPO。T=1h 时丢失成本是固定开销 ~1.4×10⁵ | [推断] |
| **C-8** | 「256-bit 是为了 550k 不碰撞」 | 常见误读 | 550k 下 128-bit 也够（4e-28）；256-bit 的必要性来自**对抗性生日**（2⁶⁴ 可算 vs 2¹²⁸ 不可算） | [实证-算术] |
| **C-9** | 「EC 提升可靠性」 | 编码理论直觉 | 单机 SSD 只防 bit-rot 不防盘损，+25–50% 存储 + 20–50× 解码 CPU；单机不做 | [设计] |
| **C-10** | 「高 fanout 更优」 | 深度低=更好 | fanout16 深度 5 但 proof 2,171B（binary 640B，×3.4）；**proof 优先 binary，验证 CPU 优先才 fanout16** | [实证] |
| **C-11** | 550k = 70k 线性放大 | 直观外推 | checkpoint/RTO/diff **O(Δ) 平坦**；线性放大的只有 cold build/节点/DB/内存（恰是风险） | [推断] |

---

## §12 红先证与证据索引

### 12.1 红先证汇总（四叶）

| 叶 | 判据数 | 结果 | 备注 |
|---|---:|---|---|
| M2-a | 13 | **13/13** RED(AssertionError)+GREEN | 初版 J9/J10/J13 RED 恒真被自检抓出并重写 |
| M2-b | 15 | **15/15** | RED 均为反事实断言，无恒真 |
| M2-c | 19 | **19/19** | 含熵可重算、R·D 不变量、生日界、T* |
| M2-d | 13 | **13/13** | 含真实 store 内容校验、篡改守卫、段和自检 |

> 器械自检：四叶均报规模/计数/物理写入/命中数 >0；单轮 max 60.2s（≤300s）；Free ≥6GB；无窗；未 kill 进程。

### 12.2 证据文件索引

| 类别 | 路径 |
|---|---|
| 本文件 | `cui_panguan_northstar_20261102/M2_storage.md` |
| M2-a | `M2_a.md` + `raw/ret/{sa_retention,cas_overhead,compress,ec,tiering,red_result}.json` + 6 脚本 |
| M2-b | `M2_b.md` + `raw/dedup/{dedup_events,chunk_granularity,bloom,cms,rabin_cdc,math_bounds,crt,merkle,graph_closure,red_result}.json` + 10 脚本 |
| M2-c | `M2_c.md` + `raw/info/{entropy,rd_checkpoint,fingerprint,extrapolate_550k,red_result}.json` + 5 脚本 |
| M2-d | `M2_d.md` + `raw/rto/{depth,decompose,parallel,parallel_baseline,guard,lazy,lookup,baseline_overhead,red_green,summary}.json` + 6 脚本 |
| 复用原型（只读） | `../snapshot_algo_20261102/raw/core/{cas_store.py,bench_core.py}`；`../snapshot_algo_20261102/raw/event/v1_toolparts_sample.jsonl` |
| 上级契约/基线 | `M0_contract.md`；`../snapshot_algo_20261102/{REPORT.md,L-CORE.md,L-GIT.md,L-EVENT.md}` |

### 12.3 供 M4 直接引用的一页

- **默认存储栈**：CAS(SHA-256) + 持久 16 叉 radix tree + JSONL journal + checkpoint registry + 保留/基线策略 + 三层介质。
- **默认参数**：zstd-9 冷层（<512B 不压）；K=7；N=90；近 1 天全密 + log base=2；热 0–7d / 温 7–30d / 冷 30–90d；单机 EC off；CDC 仅大文件（源文件 512–8K rho9，大文件 4–64K rho13）。
- **接口**：§8 的 7 个 trait；`Retention.density` 与 `BaselinePolicy.k` 必须可配置。
- **SLO**：RPO 60s（典型）；单路径 RTO ≤5ms 热 / ≤20ms 温 / ≤250ms 冷；整断面 Δ=100 RTO ≤500ms；SA_extra ≤1%（70k/550k）；overhead ≈0。
- **禁止**：秒级连续断面、单机 EC、全量 manifest 每点落盘、64-bit OID、闭包式回滚、Bloom 替代精确校验。

---

### 12.4 GN-004 独立审查状态（如实登记，**不伪装通过**）

| 尝试 | submission_id | 结果 | 错误 |
|---|---|---|---|
| 1 | `M2-NS-20261102-GN004-01` | `execution_failed` | 未取得 GN-004 子会话结论文本（dispatch child `ses_e6358a677ffeoUiuJnegJjxWo0`） |
| 2 | `M2-NS-20261102-GN004-02` | `execution_failed` | 同上（dispatch child `ses_e63580dafffeszpxmaMmoQRpoJ`） |

> **状态 = 当前不可判定**（治理机制不可用，非内容判定）。按 rules-0 §四-8 降级纪律：本层为子代理，**转交 GL-CUI-NS** 在合适时机对本产出执行 GN-004 或人工替代审查；不得视为已通过。
>
> **人工 checklist 替代（仅自检，不等同独立审查）**：
>
> - [x] 每个关键数字有等级与来源（本文件 §1/§4/§5/§6/§7 + 四叶证据索引）
> - [x] `[推断]/[设计]/[不可判定]` 未被写成 `[实证]`（550k、压后 SA、T*、跨实例收益均已标注）
> - [x] Pareto ≥5 工作点（P1…P5；P6 标为被支配）
> - [x] N=7/30/90 的 SA/RTO 均已落表（70k 实测锚 + 550k 推断）
> - [x] Q8 非 IT 直觉 ≥3（实列 5 条 N1–N5 + N6）
> - [x] 跨叶冲突已裁决（C-1 Merkle、C-2 SA 口径、C-3 RTO、C-4/C-5 去重、C-6 保留先验、C-7..C-11）
> - [x] 未宣称闭合；§10 未判定 Top5 显式
> - [x] 四叶 task_id 逐字回填（§2）
> - [ ] 独立第三方复核（GN-004 机制故障，**待上级补审**）

> **不宣称闭合**：本文件是调查与设计，不是实施。§10 未判定 5+ 项；跨叶冲突已裁决（C-1…C-11），残余不确定已显式标注。**GN-004 两次机械失败，状态=当前不可判定，已转交 GL-CUI-NS 补审**。
