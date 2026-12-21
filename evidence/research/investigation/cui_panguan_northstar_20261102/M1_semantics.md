# M1 · 抗灾/止损语义与损失模型（v1 收敛稿）

> 归属：M1
> 证据等级约定：[实证] / [源码] / [推断] / [设计] / [不可判定]
> 性质：设计研究，不构成闭合
> 状态：v1 收敛稿（三叶 M1-a/b/c 已回收并复核；仍不宣称闭合）
> 上级：GL-CUI-NS。本层不调用 question；人类裁决点返回闸门包。
> 输入：`M0_contract.md`、人类裁决 `20261102_模块0_崔判官系统裁决与北极星方向.md`、`M2_storage.md`、`M4_architecture.md`、`snapshot_algo_20261102/REPORT.md §2/§4/§6`、治理信号现状（模块1/2/6 + f28）。
> 叶产物：`M1_a.md`（灾难映射）、`M1_b.md`（阈值/损失模型）、`M1_c.md`（治理信号）。

---

## 〇、一句话结论（收敛）

> **崔判官系统的止损承诺 = 「最近安全点 + 灾前点 + 最近已接受断面」三点回退 + 路径集级精确恢复；不是「任意时刻时间旅行」。**
> 北极星阈值（灾难恢复级）：**RPO 典型 60s / 常态最坏 120s / 止损最坏 300s；单路径 RTO 热 ≤5ms、温 ≤20ms、冷 ≤250ms；整断面（Δ=100）≤500ms；SA_extra ≤1%；overhead ≤0.05% 单核（60s 档实测算术 0.011%）**。
> 与 M2 **P5（60s / N=90 / K=7 / zstd-9 / 三层）** 逐项咬合；**拒绝 P1 秒级**（真 1s 全密 90d = 71,368% SA ≈ 713.7×W，550k ≈12.5TB；M2 的 15.88% 是 1h 网格标签，不是真 1s）；**P6 被 P5 双轴支配**（损失 4.75×，且 K=90 热 RTO 30.8ms / 整断面 ~1.5s 违反 SLO）。
> **60s 不是纯经济最优**（无约束 $ 最优 7.8–9.4s）；它的正当性 = **SA≤1% 容量约束反推 T≥37.8s + 标准档取整**，即「用回滚时间换磁盘」的定量形态（[设计] + [推断]）。

---

## 一、组级术语（单点定义，叶不得漂移）

> 引用 `M0_contract §2` 的 F/D/Δ/CAS/manifest/root/journal/jseq/checkpoint/RPO/RTO/SA/overhead/五点/灾前点/近密远疏。以下为 M1 新增工作定义。

| 符号 | 定义 |
|---|---|
| **灾难类 DC** | 一次可被识别、需要回退或隔离的事件类型；见 §二 |
| **恢复粒度 G** | `G0` 文件级（单 path）｜`G1` 路径集级（≤Δ 条精确路径 + 目录前缀）｜`G2` 断面级（回到某 checkpoint 的 root；实现恒为 G1 的 `tree.diff` 路径集）｜`G3` 作用域级（scope 排除/隔离，**不回滚**） |
| **checkpoint 密度 D** | `D0` 仅治理五点｜`D1` 五点 + 周期 300s｜`D2` 五点 + 周期 60s + Δ>0 补点｜`D3` D2 + 强制灾前点 + 周期 30s + Δ≥20 补点｜`D4` 每编辑步（≈1s，仅极端风险短窗） |
| **保留策略 R** | `R0` 不入快照（scope 排除）｜`R1` 仅最近安全点 + 灾前点｜`R2` 近密远疏 N=7d（log base=2）｜`R3` N=30d｜`R4` N=90d（M2 P5） |
| **置信度需求 C_req** | `complete-required`（必须 complete 才可静默继续）｜`partial-accept`（partial 可继续但必须 L2）｜`undecidable-stop`（必须 L3 闸门） |
| **止损可用性 A** | `guaranteed`（可证明安全点）｜`best-effort`（有安全点但覆盖不完整，依赖 watcher/校验）｜`absent`（无可回退点） |
| **止损幅度** | 以 RPO 度量：最近安全点到灾难点的写量（时间当量） |
| **灾难恢复级 / 日常撤销级** | 前者 = 大灾难止损（容忍分钟级 RTO）；后者 = 人/agent 主动撤销单步/单消息（交互级，容忍秒级） |
| **安全点** | `confidence∈{complete,partial}` 且 root 可达的 checkpoint；`undecidable` 不算 |
| **灾前点** | 高风险操作**发生前**发布的 checkpoint（风险评分的函数，见 §七） |
| **Q_claim / Q_eff** | 请求的 boundary seq / 实际发布的 `jseqHi`；`Q_eff < Q_claim` 单列为 `coverageShortfall`，不进三维谓词真值表 |

---

## 二、灾难分类 → 恢复粒度 → checkpoint 密度 → 保留策略（M1-a 收敛）

> **粒度选择律**：错误集合可枚举（删除集/单写集）→ G0/G1；不可枚举（错改/跑偏，"哪些文件错"是价值判断）→ G2；本不该进快照（产物/依赖/参考仓）→ G3。
> **密度律**：密度只决定 RPO（最近安全点 age），不决定可恢复内容（内容由 journal 保真承担）。
> **保留律**：安全点与灾前点永不稀释；周期点 log base=2 稀释；R2 的远端粒度是 4h（7d 处），不是 60s。

| # | 灾难类 / 触发 | 检测信号（可机判） | 粒度 | 密度 | 保留 | RPO / RTO | C_req | A + 等级 |
|---|---|---|---|---|---|---|---|---|
| **DC1 批量误删** `rm -rf`/错误 glob | bash 词法 `rm`+`-r/-f` **或** watcher 同 2s 窗 delete ≥20 且 ≥80% 同目录前缀（≥200/2s 高置信）**或** 未声明删除差集 ≠∅ | **G1**（前缀闭包 ∩ 树 ∩ 盘上不存在 ∪ 精确删除集） | **D3**（灾前点在 bash intent 后、执行前强制；周期 30s） | **R2**（保护路径升 R3） | RPO 删除集 ≈0（灾前点，残余 ≤150ms）+ 其他 ≤30s/最坏 60s；RTO 100 路径 116–426ms [实证]，1k≈1.17s、10k≈11.7s [推断] | partial-accept；疑 watcher 丢 ⇒ undecidable-stop | best-effort [实证 B16/B19 + 设计] |
| **DC2 大范围错改** 重构/格式化风暴 | 60s 窗 Δ≥50 且 top-level 目录 ≥5；或 Δ≥3× 会话 p99；或 `unmatched_write_ratio≥0.5` 且 dirty≥50 | **G2**（最近已接受 submission root；实现为 G1 路径集） | **D2** 默认；重构起点 `risk.pre` → D3（r≥0.60） | **R2** | RPO ≤60s（有灾前点 ≤150ms）；RTO Δ=100 ≤500ms [实证]，1k≈1.2s [推断] | partial-accept | best-effort [实证 B19/B23 + 推断阈值] |
| **DC3 单文件损坏** 半写/编码错 | `verify(scope=paths)` 得 `disk!=after`；或 `E_CONFLICT half-write`；或 size/mtime 偏离 | **G0** | **D1**（300s；G0 内容来自 journal `after`，密度只影响安全点 age） | **R2** | RPO **0**（逻辑写集精确）；RTO ≤5ms（3.58ms [实证]） | complete-required（修复前 hash 核对） | guaranteed（工具写）/ best-effort（bash） |
| **DC4 失控脚本** bash 循环写 | watcher ≥500 事件/s ×10s（能力 2.2k/s 的 23%）；或同前缀 ≥100 写/10s；或后代 PID 树 CPU ≥80% ×10s（禁按进程名） | **G1 + 灾前点** | **D3**；r≥0.80 或命中保护路径 → **D4** 短窗 | **R2** | RPO 前缀 ≈0–30s；RTO 100 路径 ≤500ms [实证]，10k≈12s [推断] + quiesce 150ms | partial-accept；灾前点缺失 ⇒ undecidable-stop | best-effort [实证 B16/B18/B19] |
| **DC5 模型跑偏** 连续错误编辑 | 连续 ≥3 次 submission 被拒/回退；或 10 submission 中 ≥2 次 rollback；或同 path 单 submission edit ≥5 且无验收 | **G2**（最近已接受断面 = 五点边界） | **D2** | **R1**（复盘升 R2） | RPO = 1 个 submission（上界 300s [推断]）；RTO ≤500ms [实证] | partial-accept | guaranteed（工具写）/ best-effort（bash） |
| **DC6 仓库级污染** 产物/依赖/参考仓 | 命中 `scope.exclude[]`；或排除面新增 ≥1,000/checkpoint；或字节增长 >5%·W/24h；保护路径被 bash 非声明写 ⇒ 告警 | **G3**（scope 排除/隔离，**不回滚**） | **D0**（排除面）；in-scope 维持 D1 | **R0 + R1**（排除声明快照） | RPO **不适用**；RTO 隔离 ≤5s [设计] | partial-accept；保护路径被 bash 写 ⇒ undecidable-stop | **absent**（明确不承诺回滚）[实证 B20/B21 + 设计] |
| **DC7 集群/跨实例** 分区/脑裂/共享 CAS | `partition=minority`；`E_STALE_ROOT` ≥3/60s；barrier `missing[]≠∅`；`cluster.divergence`；GC `E_QUORUM_UNAVAILABLE` | **G2/G3 分治**（每 worktree 自己 root；分歧侧 G3 隔离，双 root 全留） | **D2 + 复合 barrier**；分歧期 D3 | **R2/R3**（双 root 全留） | RPO 本地 ≤60s；跨实例 ≤300s [推断]；RTO 本地 ≤5s；分歧 = 人工裁决 [设计] | undecidable-stop | best-effort [源码 M4_c + 设计] |
| **DC8 存储介质损坏** bit-rot/盘损/blob 丢 | `verify(scope=store)` 得 missing-blob/bad-node/journal-crc；`E_BLOB_MISSING`；EC decode 失败；scrub >0 | **G0 / G2** | **D1**（与密度正交；杠杆 = scrub + 副本/EC + R4） | **R3/R4** + 冷归档；EC 8+2 仅跨设备/AZ | RPO 0（≤2 片失败，EC 8+2 [实证]）；全损 blob 历史不可恢复 [不可判定]；RTO 单 blob ≤50ms [实证+推断] | undecidable-stop | best-effort；单机无副本 = absent（诚实边界） |

### 2.1 批量误删的路径集回退算法（M1-a 核心）

```
candidates = D_ev ∪ { p | p ∈ tree(cp_before) ∧ p 落在任一前缀 P* 下 }
for p in candidates:
    cur = hash_file(p) if exists else ABSENT
    tgt = tree(cp_before)[p]
    if cur == ABSENT:  restore_set += p    # 唯一写入条件
    elif cur == tgt:   skipped     += p    # 幂等
    else:              conflicts   += p    # 他人新写，不覆盖
```

五条硬规则：① 写入条件只有 `cur==ABSENT`（与 M4 rollback 的 `cur==after` 守卫互为转置）；② 前缀闭包只用于补漏，不能单独作恢复面（∩ 树 ∩ 盘上不存在）；③ 按深度升序建目录、同路径按 jseq 逆序；删除前 fenced writer + quiesce 150ms；④ 单批预算 5s → `N_cap = 5000×3.16/3.7 ≈ 4,270` → 取 **4,000 路径/批**，超出分批并需人类确认（L3）；⑤ 不做全树 walk。

### 2.2 关键澄清

- **G0 与密度弱相关**：单文件恢复输入是 journal 该 path 最后一条 `{before, after, patch}`，与 checkpoint 密度无关；D1 只为 journal 尾损坏留余量。
- **G2 实现恒为 G1**：断面恢复不是全树覆盖，而是 `tree.diff(cur,target)` 的路径集逐路径守卫写回（惰性物化 3786× [实证]）。
- **DC6 明确不做回滚**：排除面占 F 的 70–96%（42,847→13,016→8,542→1.1–1.7k，[实证] B20/B21）；代价 = 排除面无 PITR、无去重收益、审计只到路径名。

---

## 三、RPO / RTO / SA / overhead 北极星阈值（M1-b 收敛）

### 3.1 两档阈值表

| # | 指标 | 灾难恢复级（北极星） | 日常撤销级（f28/人） | 依据（等级） |
|---|---|---:|---:|---|
| T1 | RPO 典型 | **60s** | **0**（目标态由用户指定） | M2 P5 [实证/设计] |
| T2 | RPO 最坏 | **300s**（常态最坏 120s = 2 间隔） | ≤1 个已接受断面（典型 ≤30s） | [推断]/[设计] |
| T3 | RTO 单路径（热） | **≤5ms** | **≤20ms** | 实测 3.7–4.1ms [实证]；日常 5× 余量 [设计] |
| T4 | RTO 单路径（温） | **≤20ms** | ≤20ms | ×3 ≈11ms [推断] |
| T5 | RTO 单路径（冷） | **≤250ms** | ≤250ms | ×50 ≈185ms [推断] |
| T6 | RTO 整断面 Δ=100 | **≤500ms** | **≤1s**（整次 revert） | 426ms 串行 / 116ms 并行 [实证] |
| T7 | RTO 单文件读取 | ≤5ms | ≤5ms | 3.58ms [实证] |
| T8 | SA_extra | **≤1%**（70k/550k） | ≤1%（共用存储栈） | P5 0.85% / ~1.0% [推断] |
| T9 | overhead | **≤0.05% 单核**（60s 档实测算 0.011%；1s 档 0.66%） | 同左 | [实证-算术] |
| T10 | 秒级连续断面 | **不做** | 不做 | 真 1s 全密 90d = 71,368% SA |
| T11 | 保留视界 | 90d；远端粒度 2.67d | 同一视界（显式目标态不受限） | [实证]/[推断] |
| T12 | 可恢复点集合 | 3 类锚点（安全点/灾前点/已接受断面）+ N=90 近密远疏历史 | 1 个用户指定断面（须存在且可验证） | [设计] |
| T13 | 期望丢失工作 | 30s（均匀到达 T/2） | 0（相对目标态） | [推断] |
| T14 | 置信度要求 | complete/partial；undecidable 不算 | 同左 + conflicts 必须显式 | [设计] |

### 3.2 与 M2 P5 的咬合

| 阈值 | P5 供给 | 满足？ | 余量 |
|---|---|---:|---|
| RPO 60s | 60s + Δ>0 补点 | ✅ | 0（按定义） |
| RPO 最坏 300s | 常态 120s；长 bash 靠灾前点/补点 | ✅ | 180s |
| 单路径热 ≤5ms | 70k 3.7–4.1ms；550k 3.8–20ms [推断] | ✅（70k）/ ⚠️（550k） | 70k +22%；550k 上界 20ms 超阈值 |
| 温/冷 ≤20/250ms | ×3 ≈11ms；×50 ≈185ms | ✅ | 9ms / 65ms |
| 整断面 ≤500ms | 426ms 串行 / 116ms 并行 | ✅ | 74ms（串行口径） |
| SA ≤1% | 0.85%（70k）/ ~1.0%（550k） | ✅ / ⚠️ | 15% / ≈0（550k 边界） |
| overhead | 后台；Δ=0 6.39ms | ✅ | 60s 档 0.011% |
| 秒级连续断面 | 不做 | ✅ | — |

**三个关键结论**：
1. P5 是唯一同时满足 RPO/RTO/SA/overhead 的工作点（P1 违反 SA；P2 违反 SA；P3 视界不足；P4 视界 30d 不满足 N=90；P6 违反 RTO）。
2. **550k 有两处零余量**：SA≈1.0% 与单路径热 RTO 上界 20ms → 不得声称满足，必须标 [推断]/[不可判定] 并安排实测。
3. **阈值 ↔ 参数一一对应**：60s ← SA 预算边界；≤5ms ← K=7；≤500ms ← K=7 + 并行；≤1% ← N=90 + zstd-9；≈0 ← 后台 O(1) 发布。

### 3.3 「秒级闪回不必要」的阈值化

1. 人类工作窗口 = 分钟级 → RPO 60s 期望丢 30s，远低于一次手动修复的启动成本。
2. 灾后目标 = 回到可继续工作的断面 → 整断面 ≤500ms 已快于人类决策时间。
3. SA≤1% 反推：拟合 `SA(T)% = 0.595 + 15.285/T` ⇒ `T ≥ 37.76s`；60s 是 ≥37.76s 的最小标准档（30s 时 SA=1.105% 越界）。
4. 真 1s 全密 90d = 7.776M 点 × α ≈ **713.7×W（71,368%）**；60→1 的边际仅 **0.00109 h/+1% 磁盘**。
5. 明确拒绝的是「保留每一个秒级断面」与「任意时刻时间旅行」；**不拒绝**「秒级发布 checkpoint（不保留）」。

### 3.4 损失量化模型（闭式 + 数值）

```
E[Loss](T) = λ · [ w · (T / 7200) + c_r · (RTO_s / 3600) ]
           + (c_s / 30) · W · (SA(T) / 100)
           + c_cpu · (86400 / T) · t_cp
SA(T)% = 0.595 + 15.285 / T
```

基准参数（均为模型参数，非事实）：λ=0.1 次/天 [推断]、w=$10/工作小时 [设计]、c_r=$30/h [设计]、c_s=$0.05/GB·月 [设计]、W=2.228GB（70k）[实证]、RTO_s=0.426s [实证]、t_cp=0.00656s [实证-算术]、c_cpu=$0.05/CPU·h [设计]。

| T | 丢失工作 | 存储 | 固定开销 | **总损失/天** |
|---:|---:|---:|---:|---:|
| 1s（SA 超预算，仅对照） | $0.000494 | $0.000590 | $0.007872 | **$0.008956** |
| 10s | $0.001744 | $0.000079 | $0.000787 | **$0.002610** |
| **60s** | $0.008688 | $0.000032 | $0.000131 | **$0.008851** |
| 120s | $0.016667 | $0.000055 | $0.000066 | **$0.017114** |
| 300s | $0.042022 | $0.000024 | $0.000026 | **$0.042072** |

- 无约束 $ 最优 `T* = sqrt((b+d)/a)`：70k **7.80s**、550k **9.42s**。
- SA≤1% 约束把 T* 推到 **≥37.76s**（≤0.9% 时 ≥50.16s）→ 取标准档 **60s**。
- 60s vs 300s 总损失 **4.75×**；P6 的 K=90 还把热 RTO 推到 30.8ms、整断面 ~1.5s → SLO-infeasible。
- 灵敏度：SA≤1% 下 60s 在 70k 网格 **70/72（97.2%）**、550k **48/54（88.9%）** 场景最优；偏离仅在「w=$1/h 且 c_s≥$1/GB·月」角落；**任何参数下都不推荐 1s**（除非放弃 SA 预算且 c_s 极低，此时至多打平）。
- **诚实边界**：本模型不能证明「60s 是纯经济全局最优」；60s 的正当性 = SA≤1% 容量约束 + 标准档取整（[设计]）。

---

## 四、止损语义 → 治理信号（M1-c 收敛）

### 4.1 三维谓词（相对 `Q_eff` 求值）

| 谓词 | 精确含义 | 失败时 | 失败形态 |
|---|---|---|---|
| `q_event` | 事件流在 Q_eff 处证据链完整：ingested_seq ≥ Q_eff、seq 连续、journal CRC 通过、已 fsync | **undecidable**（硬前提倒） | journal_crc / stream_gap / db_unreadable |
| `q_write` | 所有 seq ≤ Q_eff 的工具写已结算（openIntents=∅ 或已按 before/after 归位） | **partial** | open_intent（qWrite=min(openSeq)−1） |
| `q_effect` | 所有 seq ≤ Q_eff 的 effect-unknown 调用已外部核对（bash/外部写） | **partial** | unknown_effect / watcher_gap / attach_gap |

**`complete` 的准确承诺**：① 逻辑层不漏写（intent 副作用前 durable）；② 效应层已核对到当前盘面哈希可复算；③ **物理层不承诺**（原地写被 kill 可留干净前缀；撕裂由 `hash(disk)==after` 给证据）。`complete` ≠ 磁盘无撕裂。

### 4.2 真值表（8 组合全覆盖）

| # | E | W | F | confidence | 唯一根因 | agent 下一动作 | 层级 |
|---|---|---|---|---|---|---|---|
| 1 | 1 | 1 | 1 | **complete** | 证据链完整 + 写集闭合 + 效应已核对 | 正常继续 | L1 |
| 2 | 1 | 1 | 0 | **partial** | 效应未核对（bash 为主） | 继续；该路径集**禁止 exact 回滚**；下个 cp 前 verify | **L2** |
| 3 | 1 | 0 | 1 | **partial** | 悬挂 intent | 继续；该路径标未结算；回滚前 hash 归位 | **L2** |
| 4 | 1 | 0 | 0 | **partial** | 悬挂 intent + 效应未核对 | 先 verify(uncertain∪openIntents) 再 checkpoint | **L2** |
| 5–8 | 0 | * | * | **undecidable** | 事件链断裂 | 停止写路径，返回闸门包 / ask_user | **L3** |

正交维度（不进真值表但改路由）：`coverageShortfall`（Q_eff<Q_claim → 至少 L2 + warnings=[deadline]）；`attachGap`（首 cp 强制 partial）；`partition`（checkpoint 可发但带标记；rollback 遇 E_STALE_ROOT → L3）；物理撕裂（不回改已发布 cp 的 confidence；触发 verify.mismatch + 下一 cp 该路径 partial）。

### 4.3 EC-6 L2 vs EC-7 L3 分界（原则）

```
L3 ⟺ ① 证据链不可判（undecidable）② 将发生不可逆工作区写入（rollback 实际执行）
     ③ 无可回退安全点 ④ 越权/破坏性写面需授权 ⑤ 冲突需人类取舍
L2 ⟺ 有风险但可继续 + 可在后续证据中收敛 + 不需要人类现在取舍
L1 ⟺ 常规进度，仅落账
```

| 场景 | 层级 | 载体（严格用现状 U6） | 阻塞 | 可继续 | 幂等键 |
|---|---|---|---|---|---|
| cp partial（q_effect / q_write） | **L2** | `notify("L2", content, session_id)` + `cp.partial` | 否 | 是（禁对 uncertain exact 回滚） | `cp.partial:<cpID>` |
| cp undecidable / 安全点缺失 | **L3** | `ask_user(Ec7Question)` 或闸门包 | **是** | 否 | `cp.undecidable:<sid>:<seq>` |
| coverage 不足（strict 超时） | **L2** | `notify("L2")` + `warnings=[deadline]` | 否 | 是（回滚面限 Q_eff） | `cp.coverage:<cpID>` |
| rollback 实际执行 | **L3** | 人类/治理授权 → `rollback`；`actor=service` → `E_ROLLBACK_REQUIRES_HUMAN` | 执行前授权 | 授权后 | `cap.revert:<sid>:<target>` |
| 破坏性工具前置（rm -rf / 保护路径） | **L3** | `ask_user`（`permission_ask`，`request_id="per_"`）或核 ask | **是** | deny 后可换策略 | `request_id` |
| f28 用户 revert | 手势即授权 | `rollback` 响应 `conflicts[]` + UI 呈现 | 否 | 是 | `cap.revert:<sid>:<messageID>` |
| 集群分区 checkpoint | **L2** | `notify("L2")`（带 partition） | 否 | 是（仅本地 root） | `cp.partition:<cpID>:<inst>` |
| 分区下 rollback（E_STALE_ROOT） | **L3** | 闸门包 / `ask_user`（保留本侧/取他侧/人工合并） | **是** | 否 | `cpID+expectedRoot` |
| verify mismatch（可修 / blob 缺失） | L2 / **L3** | `notify` / `ask_user` | 否 / **是** | 是 / 否 | `verify.mismatch:*` |
| GC 拒（quorum/lease） | L2 运维 | `notify` / `governance_status` | 否 | 是（只是不回收） | `generation` |
| 信号风暴（同源 >3/60s） | L1 聚合 | UI 1 条汇总 + U1 逐条落账 | 否 | 是 | `storm:<sid>:<window>` |

**对齐要点**：① **L3 阻塞只能由 `ask_user` 承载**——`notify("L3")` 仅产非阻塞 notification，不能当闸门；② `ask_user` 强制 `submission_id`，非 submission 的 L3（运维 verify / 集群分歧）走闸门包或 `permission_ask`，不得伪造；③ 超时 ≠ 批准（`deferred` 按未裁决处理）；④ L2 内容必须自足（`notification.payload` 只有 `content`，路径+原因+建议全压进字符串）。

### 4.4 `{confidence, uncertain[], conflicts[]}` → agent 可行动反馈

| checkpoint 返回 | agent 动作 |
|---|---|
| `complete` | 正常继续；无需额外信号 |
| `partial`（q_effect） | 继续编辑；`uncertain` 路入「禁 exact 回滚集」；下个 boundary 前 `verify(paths)`；L2 必须含「哪些路径不确定 + 原因 + 建议动作」 |
| `partial`（q_write） | 继续；openIntents 标未结算；回滚前按 `hash==before/after` 归位，禁计为已写 |
| `undecidable` | 停止写路径；返回闸门包/`ask_user`（选项：重试 / 降级 best-effort 继续 / 停止） |
| 同会话连续 ≥3 次 partial | 一条 L2 汇总 + 强制 verify |
| `conflicts[]` | 逐字段呈现 `{path, expected, observed, reason}`；**禁止静默跳过**；回滚路径守恒 `|targets|==|reverted|+|skipped|+|conflicts|`，不成立即判静默丢路径 |

### 4.5 回滚作为 L3 不可逆动作

- **触发**：人类显式请求 / f28 用户手势 / 治理闸门包批准 / 灾难确认（DC1/DC4 且人类确认）。
- **非触发**：agent 自主、checkpoint 内部自动、GC 后自动、M3 投机。
- **审计**：复用 M4 `AuditRecord` 28 字段 + 新增 `disasterClass/triggerSignal/triggerEvidenceRef/candidateCps/chosenCp/coverageShortfall/recoverySource/humanDecisionRef/signalId/reverseOpRef`（add-only，待 M4-a 确认）；不允许「消失式回滚」。
- **升级**：partial → 不续跑同 opID；conflicts → L3 逐条；E_STALE_ROOT → L3；blob 缺失 → L3；started 无 completed → 不自动重试。

### 4.6 信号字段与路由（关键）

| 字段 | 类型 | 必填 | 来源 | 路由 |
|---|---|---|---|---|
| `cpID` | string | 是 | checkpoint | U1 `checkpoint_ref`；U2 投影键 |
| `confidence` | enum | 是 | checkpoint/rollback | **分流唯一判据** |
| `uncertain[]` | Path[] | partial 必填 | checkpoint | L2 content / `cp.partial` |
| `openIntents[]` | callID[] | partial 必填 | checkpoint | L2 content |
| `qEvent/qWrite/qEffect` | watermark | 是 | checkpoint | status / 审计 |
| `warnings[]` | string[] | 否 | checkpoint/rollback | L2 / coverageShortfall |
| `auditSeq` | u64 | 是 | 服务 | U1 / 审计 |
| `opID` | string | rollback 是 | rollback | 审计 / 幂等 |
| `conflicts[]` | object[] | rollback 是 | rollback | UI / L3 |
| `signal_id` | string | 是 | U6 入口 | U6 去重主键（现状进程内 1024，跨重启丢失，需改） |

---

## 五、人类回滚 vs 机器回滚

| 维度 | 人类回滚 | 机器回滚（抗灾止损） |
|---|---|---|
| 目的 | 试验性代码、追溯责任、误操作纠正 | 大灾难止损、恢复到可继续工作 |
| 粒度 | 消息/单步/单文件为主 | 路径集/断面为主 |
| 可接受性 | 可容忍秒级、可交互选择；冲突可逐条看 | 容忍分钟级 RTO；**不接受静默丢写** |
| 触发 | 人类手势（f28） | 治理闸门包 + 人类确认（L3） |
| 审计 | 必须可追溯 | 必须可追溯 **+ 灾难证据** |
| RPO 语义 | 0（相对用户指定目标态） | 60s 典型 / 300s 最坏 |

**据此明确不做**：任意时刻时间旅行；秒级连续断面；自动静默回滚；跨会话全局覆盖（抹他人）；行级撤销；恢复 bash 未记录的外部写（4.4–6.4% 真写）。代价：远端粒度 ≈2.67d、bootstrap 191.4s（Python）/0.75–0.86s（git full-tree）、首 cp 必 partial（attach_gap）。

---

## 六、风险自适应 checkpoint 密度（M1 定语义；M3 定机制）

```
r = clamp01( 0.20·T(tool) + 0.30·S(path) + 0.25·B(cmd) + 0.15·D(Δ) + 0.10·C(cluster) )
```

| 分量 | 输入 | 取值（初稿） |
|---|---|---|
| T(tool) | 工具类型 | read=0；edit/write=0.5；apply_patch=0.6；多文件写=0.7；bash=0.8 |
| S(path) | 路径敏感度 | 普通=0；`public/**`/`.trae/rules/**`/`AGENTS.md`/`.eureka/**`=1.0；配置=0.6；产物/依赖=0（G3） |
| B(cmd) | bash 危险模式 | 无=0；`rm`/`mv`/`chmod`/`dd`/`> file`/循环写=1.0；`npm install`=0.7 |
| D(Δ) | 编辑规模 | `log10(1+Δfiles)·0.25`，clamp 0–1 |
| C(cluster) | 集群写面 | 单实例=0；跨实例/共享 CAS=0.6；GC/租约=1.0 |

| 档 | r 区间 | 密度 | 灾前点/投机 | 说明 |
|---|---|---|---|---|
| R0 低 | [0, 0.20) | D0/D1 | 无 | 只读/小编辑，五点足够 |
| R1 中低 | [0.20, 0.40) | D1/D2 | 距上次 >60s 补点 | 常规 edit/write |
| R2 中 | [0.40, 0.60) | D2 | 灾前点（轻量） | 配置/中等 bash |
| R3 高 | [0.60, 0.80) | D3 | 灾前点强制 + Δ≥20 补点 + 路径集记录 | 敏感路径/大范围改 |
| R4 极高 | [0.80, 1.0] | D3/D4（短窗） | 灾前点 + quiesce + verify + 可 L3 前置闸门 | rm -rf / 保护路径 / 集群 GC |

> **语义归属**：M1 只定义「风险 → 密度/灾前点/置信度要求」；打分实现、预测器、投机预取与最优停止归 M3。**投机不得改变正确性**，预测结果不得当 complete 依据。

---

## 七、组级裁决与跨叶约束

1. **RTO 口径以 M2-d 实测为准**（每路径 open+read 占 70–86%）；禁止用 3.58ms 单文件 restore 冒充 delta 链/整断面 RTO。
2. **不做秒级连续断面**：真 1s = 71,368% SA；P1 的 15.88% 是 1h 网格标签，不得复用于 1s 成本。
3. **partial 不得静默**：checkpoint partial 必须发 `cp.partial` + EC-6 L2；rollback conflicts 必须呈现。
4. **回滚只能 L3**：服务不在 checkpoint 内自动 rollback；agent 不得自主回滚。
5. **scope 排除优先于回滚**：DC6 走 G3，明确不承诺回滚。
6. **与 M2 咬合**：N=90 / K=7 / zstd-9 / 三层；RPO 60s；SA ≤1%；550k 零余量须实测。
7. **与 M3 咬合**：M1 定义风险语义与档位；M3 定义机制；投机 fail-safe。
8. **与 M4 咬合**：五 API + `E_PARTIAL/E_UNDECIDABLE/E_CONFLICT/E_ROLLBACK_REQUIRES_HUMAN`；五点为 checkpoint 边界；回滚审计 add-only。
9. **与 f28 咬合**：revert=rollback(back, paths)；unrevert=forward；冲突显性化；日常撤销级阈值更严但不要求秒级断面。
10. **本层不调用 question**；人类裁决点返回闸门包。

---

## 八、叶台账（task_id 逐字，由本 lead 从 task 工具结果捕获）

| 叶 | 写面 | 独立闭合判据（机判） | task_id（逐字） | 状态 |
|---|---|---|---|---|
| M1-a | `M1_a.md` | 映射表 8 行 × 8 字段；红先证 3/3（RED AssertionError + GREEN） | `ses_e635570f3ffe5AS6x3euBaoaU4` | 已回收（设计研究，非闭合） |
| M1-b | `M1_b.md` | 14 行阈值表；P5 逐项咬合；损失模型+数值；红先证 7/7 | `ses_e63555783ffene9T69uYXna4g4` | 已回收（设计研究，非闭合） |
| M1-c | `M1_c.md` | 真值表 8/8；场景表 14 行；字段 43；红先证 3/3 | `ses_e6350f960ffe1L7tbLEUGlViSr` | 已回收（设计研究，非闭合） |
| M1（本线程） | `M1_semantics.md` | 三叶复核 + 组级收敛 | —（非 subagent） | 收敛稿 |

> 并发遵守：同 lead 在飞 ≤2；Free 9.3GB（≥6GB 硬门）；叶以设计推导为主，无重基准；未 kill 进程。

---

## 九、未判定（Top 5）

1. **真实灾后冷缓存 RTO**：所有 RTO 为热页缓存实测；×50 为 [推断]。冷层整断面是否 ≤1s / 日常撤销级 ≤1s 未知 → [不可判定]。
2. **灾难频率 λ 的真实锚**：B24 只给「同文件、两天内」的形态，不给频率；0.1/天 是假设。灵敏度显示只在「w=$1/h 且 c_s 极高」角落改变选择。
3. **P1 的 SA 口径**：15.88% 对应「1h 全保留（2160 点）」还是「1s 全密」未在 M2 闭合；真 1s = 71,368% 是按 α 外推 [实证-算术]，非实测。
4. **550k 的 P5 零余量**：SA≈1.0%、单路径热 RTO 上界 20ms；未直接实测，不能声称满足。
5. **bash effect 覆盖率下界 / 集群 barrier 语义**：B19 只到上界 88.5–91.8%；DC7 跨实例 RPO ≤300s 依赖 M4 未定的 barrier deadline。

---

## 十、失败模式 / 边界

| # | 失败模式 | 处置 |
|---|---|---|
| F1 | 把 partial 当 complete（假闭合） | 结构化 partial + L2；U1 全量落账 + status 可查；禁止静默 |
| F2 | 把 undecidable 当 0 覆盖 | 三值状态；L3 闸门；反向核对 |
| F3 | 回滚抹掉他人写 | 守卫式 `cur==after`（恢复 before）/ `cur==ABSENT`（误删恢复）才写，否则 conflict |
| F4 | 秒级闪回诱惑 / P1 数字误用 | 用真 1s 71,368% 与 SA≤1% 否决；P1 标签标注口径 |
| F5 | scope 外写被当灾难回滚 | G3 隔离，不承诺回滚 |
| F6 | 灾前点缺失 | D3 强制；风险评分兜底；缺失 ⇒ undecidable-stop |
| F7 | 远端 2.67d 被误当任意时刻 | 文档/接口显式声明「不做时间旅行」 |
| F8 | RTO 口径混用 | 单路径用 K 界，整断面用 Δ×路径/并行；禁止混用 |
| F9 | watcher 静默丢 | 周期全量 stat（70k≈3.3s）+ 不确定窗口 partial；不以「检测到溢出再重扫」 |
| F10 | L3 用 `notify` 冒充阻塞 | L3 阻塞只走 `ask_user`/闸门包；`notify("L3")` 非阻塞 |

---

## 十一、与基线冲突 / 更正（M1 范围）

| # | 对象 | 原口径 | 更正 | 等级 |
|---|---|---|---|---|
| C-M1-1 | M2 P1「~1s / SA 15.88%」 | 当 1s 全密 SA | 15.88% 是 1h 网格标签；真 1s 全密 90d = 71,368%（≈713.7×W）。拒绝 P1 的结论不变且更强；P1 数字不得复用于 1s 成本 | [实证-算术]/[不可判定]（原标签） |
| C-M1-2 | RPO 最坏 | M2 120s vs M1 300s | 分层：常态最坏 120s；止损最坏 300s | [设计] |
| C-M1-3 | P6 判定 | M2「被 P5 支配」 | 补强：K=90 使热 RTO 30.8ms、整断面 ~1.5s，违反 M2 自身 SLO ⇒ SLO-infeasible | [实证]/[推断] |
| C-M1-4 | R·D≈9.9 | 当通用前沿 | 只在均匀年龄先验下成立；P5 近因先验 R·D≈30，不可当通用常数 | [实证-模型] |
| C-M1-5 | checkpoint T* | M2-c 9.59s | 无约束 $ 最优 7.8–9.4s；SA≤1% 约束推到 37.8s→取 60s；目标函数不同 | [推断] |
| C-M1-6 | overhead ≈0 | 定性 | 量化：60s 档 0.011% 单核；1s 档 0.66% | [实证-算术] |
| C-M1-7 | 550k P5 满足性 | M2「SA~1.0/RTO 3.8–20ms」 | 对 ≤1%/≤5ms 是零余量；不得写「满足」，应写「待实测」 | [推断] |
| C-M1-8 | G0 与密度 | 组级稿易读成「密度决定单文件可恢复性」 | G0 内容由 journal `after` 决定；密度只影响安全点 age 与尾损坏余量 | [设计] |

---

## 十二、GN-004 独立审查状态

> （本层为子代理，按规则可在自身委派范围内自行发起并闭环 GN-004；若机制不可用则转交 GL-CUI-NS，不伪装通过。）

| 尝试 | 方式 | 结果 | 备注 |
|---|---|---|---|
| 1 | `governance_submit` submission_type=GN-004, `skip_human_review=true`, submission_id=`M1-NS-20261102-GN004-01` | `execution_failed`（2026-11-02T22:39:18+08:00） | dispatch child `ses_e634cc9c5ffe2ZVCWHkbMKqboo`；错误 = **未取得 GN-004 子会话结论文本**；结论 = `当前不可判定`（治理机制不可用，非内容判定） |

> **状态 = 当前不可判定**（与 M2 同类机制故障）。按 rules-0 §四-8 降级纪律：本层为子代理，**转交 GL-CUI-NS** 在合适时机对本产出执行 GN-004 或人工替代审查；**不得视为已通过**。

**人工 checklist 替代（仅自检，不等同独立审查）**：
- [x] 每个关键数字有等级与来源（§二/§三/§四 + 三叶）
- [x] [推断]/[设计]/[不可判定] 未被写成 [实证]（550k、P1 真 1s、冷缓存、λ 均已标注）
- [x] 灾难分类 ≥8 类（DC1–DC8），每类 8 字段
- [x] RPO/RTO 两档阈值有数字+依据，未只写「按需自适应」
- [x] 与 P5 逐项咬合；P1/P6 拒绝理由
- [x] 损失模型有闭式 + 数值示例 + 灵敏度
- [x] 三谓词真值表 8/8；L2/L3 场景表 ≥7；信号字段/路由
- [x] 人机回滚差异 + 不做能力清单
- [x] 风险评分函数 + 5 档位
- [x] 三叶 task_id 逐字回填
- [x] 未宣称闭合；未判定 Top5 显式
- [ ] 独立第三方复核（GN-004 机制状态见上）

---

## 十三、索引

- 组级契约：`M0_contract.md`
- 人类裁决：`D:\eureka_agent\.trae\documents\20261102_模块0_崔判官系统裁决与北极星方向.md`
- 存储/算法：`M2_storage.md`、`M2_a..d.md`
- 架构/治理：`M4_architecture.md`、`M4_a..d.md`
- 单次算法：`D:\eureka_agent\test_reports\investigation\snapshot_algo_20261102\REPORT.md`
- 治理信号：`modules/模块6_人机信号网关/u6_human_signal_gateway.py`、`public/schema/stage_seam_contract.schema.json`、`modules/模块2_状态投影引擎/u2_*`、`modules/模块1_治理事件日志/`、`.trae/specs/f28-capability-fusion/`
- 叶：`M1_a.md`、`M1_b.md`、`M1_c.md`

---

> **不宣称闭合**：本文件是设计研究，不是实施。阈值、损失模型、信号语义均已给出数字与依据，但冷缓存 RTO、λ、P1 口径、550k 余量、bash 下界仍是未判定；GN-004 状态见 §十二。**人类裁决点（≤3）见返回闸门包。**
