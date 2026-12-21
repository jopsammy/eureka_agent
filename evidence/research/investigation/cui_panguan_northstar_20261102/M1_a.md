# M1-a · 灾难分类 → 恢复粒度 → checkpoint 密度 → 保留策略（映射写实）

> 归属：M1-a
> 证据等级约定：[实证]/[源码]/[推断]/[设计]/[不可判定]
> 性质：设计研究，不构成闭合
> 上级：M1（语义与损失模型）→ GL-CUI-NS。本叶不实现、不改源码、不调用 question、不宣称闭合。
> 输入：`M0_contract.md`、`M1_semantics.md`（术语/粒度/密度/保留/置信度定义唯一来源，本叶不漂移）、人类裁决 `20261102_模块0_崔判官系统裁决与北极星方向.md` §4.3/§4.4、`M2_storage.md`、`M4_architecture.md` §3/§4/§7/§15.4、`snapshot_algo_20261102/REPORT.md` §2/§4/§6。

---

## 〇、一句话结论

> **「粒度由『错误集合能否机判』决定，密度由『最近安全点多近』决定，保留由『时间视界』决定」——三者不是独立旋钮，而是一条链：证据类型 → 粒度 → 需要的安全点 → 密度 → 视界 → 保留。**
> 关键数字：RPO 典型 **60s / 最坏 300s**；单路径 RTO **3.7–4.1ms**（热，K=7）；整断面 Δ=100 **116–426ms**；>100 路径按 `n×3.7/3.16 ms` 外推（1k≈1.17s、10k≈11.7s，[推断]）；灾前点发布成本 **6.39ms（Δ=0）** ⇒ 强制灾前点在本工程是"可负担的默认值"。

---

## ① 结论（分层）

| # | 结论 | 等级 |
|---|---|---|
| K1 | **粒度选择律**：错误集合可枚举（删除集、单写集）→ G0/G1；不可枚举（错改/跑偏，"哪些文件错"是价值判断）→ G2；**本不该进快照**（产物/依赖/参考仓）→ G3。 | [设计] |
| K2 | **G2 的实现恒为 G1**：断面级恢复在稀疏机制里不是"全树覆盖"，而是 `tree.diff(cur, target)` 得到的路径集逐路径守卫式写回（惰性物化 3786× 加速 [实证] M2 §4.2）。差别只在**路径集由谁给出**：灾难证据 vs 树差。 | [设计] + [实证] |
| K3 | **密度只决定 RPO，不决定可恢复内容**：工具写的 before/after 由 journal 保真承担（intent 99.97%、edit diff 100%、write content 100% [实证] B11–B13）。密度低 ⇒ 最近安全点老 ⇒ RPO 大；不会让已记账的写消失。**唯一例外 = G0 的"最近安全点"语义**（见 §③.2）。 | [实证] + [设计] |
| K4 | **灾前点永不稀释且必须打在"dispatch 前"**：`risk.pre` 在工具 intent durable 之后、副作用之前发布；watcher 检测只能事后成立（quiesce 150ms [实证] B17）。误报/漏报不对称（误报=一次确认，漏报=丢数据）⇒ 检测阈值取保守侧。 | [实证] + [设计] |
| K5 | **DC6 明确不做回滚**：仓库级污染走 G3（scope 声明 + 隔离），代价是"排除面内无 PITR、无去重收益、审计只到路径名"（§③.5 逐条列出）。 | [实证] B20/B21 + [设计] |
| K6 | **止损可用性分两层**：工具写面 `guaranteed`（可证明的 before/after），bash/外部写面 `best-effort`（B19 覆盖上界 88.5–91.8%，自包含内容仅 ≈25%）。**不得把 best-effort 写成 guaranteed**。 | [实证] B18/B19 |
| K7 | **DC7/DC8 的恢复源不在 checkpoint 密度里**：DC7 靠"各 worktree 独立 root + 双 root 全保留 + 共享 CAS"，DC8 靠"其他实例副本 / EC / 冷归档"。加密 checkpoint 不解决介质损坏。 | [源码] M4_c §3.3 + [实证] M2 §6.3 |

---

## ② 证据 / 推导（带等级）

### 2.1 依赖事实（只引用，不自造）

| 事实 | 数值 | 等级/来源 |
|---|---|---|
| checkpoint 发布（Δ=0/1/3/10/100） | 6.39 / 18.56 / 21.63 / 37.86 / 253.74 ms | [实证] B1 |
| 2k vs 70k（Δ≤10） | 差 ≤2.8ms ⇒ 不随 F | [实证] B2 |
| 单路径 RTO（K=7，最坏 6 步） | 3.7–4.1 ms 热；~11ms 温；~185ms 冷 | [实证] M2-d + [推断] 分层×3/×50 |
| 整断面 RTO（Δ=100，K=7） | 串行 426ms / 16 线程 116ms；加速比上限 3.16× | [实证] M2-d |
| 单文件 restore 200KB | 3.58 ms | [实证] B4 |
| watcher 延迟 / 静默窗 | p50 56–60ms、p95 61–65ms / 150ms | [实证] B15/B17 |
| watcher 突发能力 | ≈2.2k 事件/s，路径级 0 缺失，**无溢出告警** | [实证] B16 |
| 写稀疏性 | 仅 1.09% 步产生文件差异 | [实证] B23 |
| bash 真写比例 | 4.4%–6.4%（中值 5.4%） | [实证] B18 |
| 事件流写效果覆盖上界 | 88.5%–91.8%；自包含内容 ≈25% | [实证] B19 |
| dev F（全量 / 排产物 / 再排参考仓+docs / 仅代码治理面） | 42,847 / ≈13,016 / ≈8,542 / ≈1.1–1.7k | [实证] B20/B21 |
| EC 8+2 单分片重建 | 解码 23.9ms/512KB，存储 +25% | [实证] M2 §6.3 |
| 保留曲线（R2/R3/R4） | N=7/30/90 → 91/142/178 断面，最坏粒度 4h/16h/2.67d | [实证] M2 §4.1 |
| 全量 stat 校验 70k | ≈3.3s（0.047ms/路径） | [推断] 由 stat 单价外推 |
| cold build 70k | 191.4s | [实证] B6 |

### 2.2 四条决策规则的推导

**R1（粒度律）**：恢复粒度的上界 = 能被**独立确认**的错误集合大小。
- 删除：目标是"消失"——可对树做集合差，`{p ∈ tree(cp_before) ∧ ¬exists(p)}` 是**可判定**的 ⇒ G1 可行。
- 错改：目标"应该是原样"——但"哪些文件被错改"需要知道意图 ⇒ 不可判定 ⇒ 只能以"已接受断面"为界 ⇒ G2。
- 单文件损坏：目标 = 该 path 的最后一条 journal `after`，精确 ⇒ G0。
- 产物/依赖：无信息价值 ⇒ 不属于恢复对象 ⇒ G3。
[设计]；输入事实 B11–B13、B19。

**R2（密度律）**：`RPO = now − age(最近安全点)`。安全点密度 D0–D4 的差别只在 age：
- D0 只有五点 ⇒ age 无上界（一个长 submission 内可能数分钟）；D1 300s；D2 60s；D3 30s；D4 ≈1s。
- 内容精确性由 journal 恒定提供，与 D 无关（B11–B13）。
⇒ 密度是为"最近安全点"付钱，不是为"内容"付钱。这也解释了 M2 C-7「checkpoint 越密不越费磁盘」：delta+CAS 下总存储与节奏无关，节奏只影响固定开销 ∝1/T 与 RPO。
[设计] + [实证] B1/B11。

**R3（灾前点律）**：灾前点的价值 = 把 `RPO` 从"D 的周期"压到"ingest 残差（≤150ms 静默窗 + O(Δ) 摄取）"。成本 = 6.39ms（Δ=0）[实证] B1 ⇒ 对 R3/R4 风险档（rm/循环写/敏感路径）无条件划算；对 R0/R1 档则是纯税（因为这类操作几乎不产生需要回退的状态，B23 1.09%）。
⇒ 灾前点应**随风险分档**，而不是"凡 bash 必打"。

**R4（保留律）**：安全点与灾前点**永不稀释**（M2 `Retention.plan`：`keepPreRisk`）；周期点做 `log base=2` 稀释。
⇒ R2/R3/R4 的差别是**远端可回溯的年龄**，不是"最近能否恢复"。**注意口径**：R2 的远端粒度是 4h（7d 处），不是 60s——60s 只对"当下最近安全点"成立。晚发现的批量误删（3 天后才察觉）最多恢复到小时级精度，这是**已接受的代价**（M1_semantics §3.3-4）。

---

## ③ 映射表（DC1–DC8 × 8 字段）

> 字段定义严格取 `M1_semantics §一`：G0/G1/G2/G3、D0–D4、R0–R4、C_req、A。每格非空（"不适用"也须写明理由）。

| # | ①灾难类与典型触发 | ②检测信号（可机判） | ③粒度 | ④密度（含触发条件） | ⑤保留 | ⑥RPO / RTO | ⑦C_req | ⑧A + 证据等级 |
|---|---|---|---|---|---|---|---|---|
| **DC1** | 批量误删：`rm -rf`、错误 glob、`find -delete`、脚本清理越界 | 见 §③.1-a：bash 词法 `rm`+`-r/-f/--recursive/--force` **或** watcher 同 2s 窗 delete ≥20 且 ≥80% 共享同一目录前缀（≥200/2s 直接高置信）**或** 未被 tool intent 声明的删除差集 ≠ ∅ | **G1**（目录前缀闭包 ∩ 盘上不存在 ∪ 精确删除集） | **D3**：`risk.pre` 在 bash intent 后、执行前强制；周期 30s；Δ≥20 补点 | **R2**（敏感前缀 `public/`、`.trae/rules/`、`AGENTS.md`、`.eureka/**` 升 R3） | RPO 删除集 ≈0（灾前点，残余 ≤150ms ingest 窗）+ 其他工作 ≤30s/最坏 60s；RTO ≤100 路径 116–426ms [实证]、1k ≈1.17s、10k ≈11.7s [推断] | `partial-accept`；若 watcher 疑丢（无告警）⇒ 该窗口 `undecidable-stop` | `best-effort`（树内路径 guaranteed 可校验，未入树/未入 scope = absent）[实证 B16/B19 + 设计] |
| **DC2** | 大范围错改：错误重构、格式化风暴、批量 codemod、formatter 外部写 | 60s 窗 Δ≥50 文件且 top-level 目录 ≥5；或 Δ ≥3× 会话 p99（冷启动用绝对阈值）；或 `unmatched_write_ratio = 1 − (有 tool intent 的写数 ÷ dirty 数)` ≥0.5 且 dirty ≥50 | **G2**（最近已接受 submission 的 root；实现为 `diff(cur,target)` 路径集 = G1 机制） | **D2** 默认；重构起点 `risk.pre` 强制 → **D3**（r≥0.60）；纯格式化（B(cmd)=0.7）仍 D2 | **R2** | RPO ≤60s（有灾前点则 ≤150ms）；RTO Δ=100 ≤500ms [实证]、1k ≈1.2s、5k ≈6.5s [推断] | `partial-accept`（外部写效应未知，禁止静默 complete） | `best-effort` [实证 B19/B23 + 推断阈值] |
| **DC3** | 单文件损坏：半写（kill 中途）、编码错误、外部编辑器写坏 | `verify(scope=paths)` 得 `disk!=after`；或读时 `E_CONFLICT half-write`；或 size 偏离 >0 且 mtime ≠ 该 path 最后 journal 记录 ts 的 ±1s | **G0**（单 path） | **D1**（300s）；**说明**：G0 的可恢复性来自 journal 的精确 `after`，密度只影响"最近安全点"的 age，不决定内容（见 §③.2） | **R2**（静默损坏可能数天后才发现，需要时间视界；R1 不足） | RPO **0**（逻辑写集精确；内容 = 最后一条 `after`）；RTO **≤5ms**（3.58ms/200KB [实证] B4；K=7 3.7–4.1ms）；冷层 185ms [推断] | `complete-required`（修复前必须 hash 核对通过） | `guaranteed`（工具写路径，B11–B13）/ `best-effort`（bash 写路径）[实证] |
| **DC4** | 失控脚本：bash 循环写、递归 sed/awk、误开 watch 编译 | watcher ≥500 事件/s 持续 ≥10s（B16 能力 2.2k/s 的 20%）；或同一目录前缀 ≥100 次写/10s；或该工具**后代 PID 树** CPU ≥80% 持续 10s（禁进程名匹配，§4.15 门禁禁令） | **G1 + 灾前点**（受影响前缀闭包） | **D3**（灾前点强制 + 30s）；r≥0.80 或写面命中保护路径 → **D4** 短窗 | **R2** | RPO 受影响前缀 ≈0–30s；RTO ≤100 路径 ≤500ms [实证]、1k ≈1.2s、10k ≈12s [推断] + quiesce 150ms | `partial-accept`（覆盖）；**灾前点缺失 ⇒ `undecidable-stop`**（止损决策所需安全点不存在） | `best-effort` [实证 B16/B18/B19] |
| **DC5** | 模型跑偏：连续错误编辑、同路径反复改、自我"修复"震荡 | 连续 ≥3 次 submission 被拒/回退；或最近 10 个 submission 中 ≥2 次 rollback；或同一 path 在同一 submission 内被 edit ≥5 次且无一次通过验收 | **G2**（最近**已接受**断面；= 治理五点边界） | **D2**（安全边界由"已接受 submission"给出，密度只作兜底） | **R1**（只回最近安全点 + 灾前点即够）；事后复盘升 R2 | RPO = **1 个 submission**（上界取 300s [推断]）；RTO Δ≤100 ≤500ms [实证] | `partial-accept` | `guaranteed`（工具写）/ `best-effort`（bash 写）[实证 B11] |
| **DC6** | 仓库级污染：node_modules/dist/.git/test_reports/参考三仓/sandbox/`.eureka-self-iteration` 被写 | 写入 path 命中 `scope.exclude[]`；或排除面新增文件 ≥1,000/checkpoint；或排除面字节增长 >5%·W/24h。**特殊**：保护路径（`public/`、`.trae/rules/`、`AGENTS.md`、`.eureka/rules/`）被 bash 或非声明工具写 ⇒ 保护路径告警（与 DC1 共用词法检测） | **G3**（scope 排除 / 忽略 / 隔离，**不回滚**） | **D0**（排除面不入快照）；in-scope 侧维持 **D1** | **R0**（排除面不进 CAS）+ **R1**（保留"排除声明快照"，含 exclude 列表哈希，可审计） | RPO **N/A-不适用**（不承诺回退）；RTO = 隔离 **≤5s**（写配置 + ignore 规则 + 停捕获 + 发 scope 事件）[设计] | `partial-accept`（声明式排除是边界，不是覆盖缺口）；保护路径被 bash 写 ⇒ `undecidable-stop` | `absent`（明确不承诺回滚）[实证 B20/B21 规模 + 设计] |
| **DC7** | 集群 / 跨实例灾难：分区、脑裂、共享 CAS 不可达、GC 租约争用 | `partition=minority`；`E_STALE_ROOT` ≥3 次/60s；barrier `strict` 的 `missing[]≠∅`；`cluster.divergence`（同 `(worktreeID,version)` 两 digest / 同 epoch 两 holder / 两 root 互不为祖先）；GC `E_QUORUM_UNAVAILABLE` | **G2/G3 分治**：每个 worktree 用自己 root 的 **G2**；分歧一侧 **G3 隔离**（双 root 全保留，禁止自动 LWW） | **D2 + 复合 barrier**（submission 边界）；成员变更/分歧期 **D3** | **R2/R3**；分歧双 root **全保留不删**（M4_c §3.3-1） | RPO 本地 ≤60s；跨实例 barrier ≤**300s** [推断]（M4_c 未定 deadline）；RTO 本地 ≤5s（heal+选 root）；跨实例分歧 = 人工裁决（分钟级，无硬上界）[设计] | `undecidable-stop` | `best-effort` [源码 M4_c §3.2/§3.3 + 设计] |
| **DC8** | 存储介质损坏：bit-rot、盘损、blob 丢失、节点坏、journal CRC 坏 | `verify(scope=store)` 得 `missing-blob`/`bad-node`/`journal-crc`；`E_BLOB_MISSING`；EC decode 失败；scrub 周期发现率 >0 | **G0**（单 blob → 单 path）/ **G2**（同代多 blob 丢失，取共同祖先 root） | **D1**（密度无关：损坏与断面密度正交）；真正杠杆 = scrub 周期 + 副本/EC + R4 | **R3/R4** + 冷归档（zstd-19）；EC 8+2 仅跨设备/跨 AZ | RPO = **0**（≤m 片失败，EC 8+2 容忍 2 片 [实证] M2）；单机无副本全损 ⇒ 该 blob 历史**不可恢复**（[不可判定]）；RTO 单 blob ≤**50ms**（23.9ms decode + ~4ms restore）；冷归档 rehydrate 分钟级 [推断] | `undecidable-stop` | `best-effort`；单机 SSD 无副本时 = `absent`（诚实边界，M2 C-9）[实证 + 不可判定] |

### ③.1 检测信号阈值：标定依据与置信度分档

| 类 | 阈值 | 依据 | 等级 |
|---|---|---|---|
| DC1 | 20 文件/2s + 80% 同前缀 | Δ 实测带宽 = 0/1/3/10/100（B1），故 20/2s 已接近 Δ=100 带；B23 仅 1.09% 步产生差异 ⇒ 正常稀疏。**正常删除分布未标定** | [推断] |
| DC1 | ≥200/2s 高置信 | 200 = 2×Δ 实测上界带，且远超单步典型值 | [推断] |
| DC2 | Δ≥50/60s 且 ≥5 top-level 目录 | Δ=100 是实测上界（253.7ms）；50 文件跨 5 目录 = 跨模块 fanout | [推断] |
| DC4 | 500 事件/s ×10s | B16 能力 2.2k/s ⇒ 500 是 23% 占用，仍未逼近噪声上限；正常写入远低于此 | [推断]（能力上限 [实证]） |
| DC5 | 3 连拒 / 2 回滚/10 submission | **无基线**（submission 窗口与拒绝率未统计）⇒ 最弱的一档，须 M1-b/R1 标定 | [推断] |
| DC6 | 排除面 +1,000 文件 / +5%·W·24h | 排除面占 F 的主体（42,847 → 13,016 即 70% 在排除面，B20/B21） | [实证规模] |
| DC7 | `E_STALE_ROOT` ≥3/60s | 正常并发写不应产生 stale-root（单写者 + 校验），重复出现即分区/多写者征兆 | [设计] |
| DC8 | 任意 1 次 verify mismatch | 哈希不等即事实，无需阈值 | [实证] |

> 误报/漏报**不对称**：误报 = 一次确认成本（人类/闸门 1 次）；漏报 = 数据丢失且不可重建。故阈值一律取**保守侧（低阈值）**，并把"高置信/低置信"作为置信度分档传给治理层，而不是靠单一硬阈值自动执行动作。

### ③.2 G0 与密度的关系（澄清，防误读）

`M1_semantics §二` 给 DC3 密度 `D1/D2`，容易被读成"密度决定单文件能否恢复"。**不正确**：
- 单文件恢复的输入是 journal 中该 path 的最后一条 `{before, after, patch}`，与 checkpoint 密度无关（B11–B13：intent 99.97%、edit diff 100%、write content 100%）。
- 密度影响的是：① 该 path 在**较早时点**的可恢复性（历史版本）；② 安全点 age → 若 journal 尾部损坏，最近安全点越新，可截断的尾部越短（REPORT §4.8 崩溃点）。
- 故 DC3 的 D1 是"给 journal 尾损坏留余量"，不是"内容需要频繁打点"。**这是本叶对组级稿的补注，不是改写。**

### ③.3 必须回答 A：批量误删的路径集回退算法

**目标**：把"目录前缀"（结构性、可能漏）与"精确删除集"（证据性、可能不全）合并成**恰好等于实际消失集合**的恢复面，并保证不覆盖他人新写。

```
输入：cp_before（灾前点）、P*（目录前缀集，来自 risky bash 词法/检测）、
      D_ev（精确删除集，来自 watcher delete 事件 ∪ bash 词法列出的路径）
输出：restore_set / conflicts / skipped（三分类，互斥且穷尽）

candidates = D_ev ∪ { p | p ∈ tree(cp_before) ∧ p 落在任一 P* 下 }        # 合并：证据 ∪ 前缀闭包
for p in candidates:
    cur = hash_file(p) if exists(p) else ABSENT
    tgt = tree(cp_before)[p]                                              # 目标态 = 灾前内容
    if cur == ABSENT:            restore_set += p    # ① 确实消失 → 恢复（唯一写入条件）
    elif cur == tgt:             skipped     += p    # ② 已在目标态 → 幂等跳过
    else:                        conflicts   += p    # ③ 他人新写 → 不覆盖，报告
```

五条硬规则：

1. **写入条件只有 `cur == ABSENT`**。这是与 M4 `rollback` 守卫（`cur == after`）的**转置**：误删恢复的目标态是 `before`，观测效应是"消失"，故守卫条件变为"必须仍然消失"。任何存在的文件——包括内容恰好等于 `before` 的文件——都不写（后者只 skip，避免改 mtime/权限）。
2. **前缀闭包只用于"补漏"，不能单独作为恢复面**：闭包 ∩ 树 ∩ 盘上不存在，三者同时成立。单独用闭包会把 build 产物、scope 排除面一起算进来（恢复面爆炸 + 误覆盖）。
3. **顺序**：按 path 深度升序创建目录（父先于子），按 `jseq` **逆序**处理同路径多写（与 REPORT §4.5 一致）。删除目录时先 fenced writer + `quiesce(150ms)`，否则还在写的进程会立刻把文件重建（产生假 conflict 洪泛）。
4. **规模上限（推导出的数字）**：单批恢复预算 5s [设计]，`n_max = 5000ms × 3.16 / 3.7ms ≈ 4,270` → **取 N_cap = 4,000 路径/批**；超过则分批（10k ≈ 3 批 ≈ 11.7s 总）并要求人类确认（回滚本身是 L3）。不设"整盘覆盖"路径。
5. **不做全树 walk**：`tree.diff(cp_before, cur_root)` 按 node-id 剪枝（B3：Δ=1/10/100 → 0.54/1.02/8.35ms），代价 O(|前缀子树|)，不是 O(F)。

### ③.4 必须回答 B：灾前点与密度的交互（何时强制 / 何时可降级）

| 风险档（M1_semantics §6.2） | 灾前点模式 | 说明 |
|---|---|---|
| r ∈ [0, 0.20) | **不打** | 只读/小编辑；B23 稀疏性使其几乎无回退价值 |
| r ∈ [0.20, 0.40) | **可降级为「发布式灾前点」**：只 `publish` 当前可达 root，不强制等待摄取追平；超 250ms 即标 `partial` 继续 | 避免把 O(Δ) 摄取积压压进工具路径（违反 overhead≈0） |
| r ∈ [0.40, 0.60) | **尽力灾前点**（同上降级权，但必须记录 `pre_risk_mode=best_effort`） | 中等 bash/配置写 |
| r ≥ 0.60（R3/R4） | **严格灾前点必打**（`strict`：等 `applied_seq ≥ seq`，deadline 250ms；超时 → `partial` **且** `pre_risk_missing=partial`） | 敏感路径 / rm / 循环写 / 集群 GC |
| 无条件强制（与 r 无关） | ① 目标命中保护路径（`public/`、`.trae/rules/`、`AGENTS.md`、`.eureka/rules/`）；② `B(cmd)=1.0`（rm/mv/dd/`> file`/循环写）**且** 目标目录已存在 ≥1,000 文件；③ 跨实例 barrier 的 `risk.pre`（M4_c：strict，宁可失败） | 这类操作的回退价值与 r 无关——它们本身就是灾难候选 |

**DC1/DC4 的强制边界**：
- **DC1 强制**：`B(cmd)=1.0` 且删除面非 scope 排除面（排除面走 DC6/G3，不需要灾前点）。
- **DC4 强制**：循环写/递归工具命中 ≥1 个 in-scope 目录，或 500 事件/s 已持续 ≥10s（此时灾前点已经在"首次超阈"时刻补打，接受 first-10s 的损失）。
- **可降级**：同一会话内同类风险已连续 k 次（建议 k=5）且**零回退**、且该命令的前 k 次实际 Δ=0 ⇒ 降为发布式。**滞回归（k 的取值与衰减）属 M3 机制，本叶只定"允许降级"的语义与判据，不定预测实现。**
- **缺失处理**：若灾前点因 attach gap 未打成（M4 §5.1），必须置 `pre_risk_missing=true`，该 cp 置信度降为 `partial`，且 DC1/DC4 的止损承诺从"RPO≈0"退化为"D 周期 RPO"——**不得无声假装打过**。

### ③.5 必须回答 C：DC6 为什么是 G3（scope 排除）而不是回滚

**四条理由**：
1. **无信息价值**：node_modules/dist 由 lockfile 与构建再生；恢复它们买回的是"可重算的状态"（率失真里 R 花在最没用的 D 上）。
2. **规模代价实证**：F 42,847 → 13,016（排产物）→ 8,542（再排参考仓+docs）→ ≈1.1–1.7k（仅代码治理面）——即排除面占 **70%–96%** 的文件面（B20/B21 [实证]）。把它纳入快照 = checkpoint/verify/SA 全面放大数倍至 25×。
3. **回滚会与外部工具打架**：包管理器/构建器非幂等；树回滚后守卫 `cur != after` 会大面积 conflict（工具自己也改了同一目录），结果是"回滚报告一堆冲突但什么也没修好"——比不承诺更糟。
4. **问题性质不同**：污染是"**生成物边界**"问题，不是"内容写错"问题。正确手段是 manifest 层的排除声明（可审计、可复核），不是内容层的时间旅行。

**代价（明确"不做"）**：
- (a) **不做**排除面内的 PITR / 时间旅行（明确不承诺，写入合同）；
- (b) **不做**排除面内的去重收益（这些 blob 不进 CAS ⇒ 无跨实例共享去重的 50%/75% 设计收益，M2 §7.1）；
- (c) **不因"已排除"推定安全**：排除面内的工具若误写 **in-scope** 文件，仍只有 watcher 级 best-effort 覆盖，必须标 `partial`；
- (d) **审计只到路径名**：能证明"排除集变化的路径名与字节量"，不能证明其内容；
- (e) **需要维护成本**：exclude 列表会漂移，必须随 cp 一起快照"排除声明哈希"，并周期对账（否则"已排除"会变成静默缺口）。

### ③.6 必须回答 D：DC7 / DC8 的恢复源与 RTO 量级

| 灾难 | 恢复源（按优先级） | RTO 量级 | RPO |
|---|---|---|---|
| DC7·本地分区 | ① 本地 root + journal（AP 本地可发布，标 `partition=minority`） | **≤5s**（heal + 选 root + 重放尾）[设计] | ≤60s |
| DC7·跨实例 | ② `CompositeCP.members[].root`（各 worktree 独立，不合并树）；③ 共享 CAS 的 write-once blob（跨实例天然共享）；④ 冷归档 | 复合 cp 重放 = 成员数 × 本地恢复；分歧需人工裁决 ⇒ **分钟级，无硬上界** [推断] | ≤300s（barrier deadline）[推断] |
| DC7·脑裂 | **双 root 全保留**，按 `parents[]` 求共同祖先；**绝不自动 LWW**（M4_c §3.3） | 裁决 + 重放（人工介入） | 不适用（不丢，只是暂时不可判定） |
| DC8·单 blob 坏 | ① 本地 CRC 通过的其他副本 → ② 其他实例共享 CAS 的同一 oid → ③ EC 8+2 解码 → ④ 冷归档 | **≤50ms**（23.9ms/512KB 解码 + ~4ms restore）[实证+推断] | 0（≤m 片） |
| DC8·盘级全损 | ③ 其他实例 / 冷归档 → ④ 重新 bootstrap（git seed 5–10s native @70k；191s Python） | **分钟级**（含 O(F) 重建）[推断] | 上次成功副本的 age（取决于复制频率）[不可判定] |
| DC8·单机无副本 | 无（`absent`） | 不承诺 | 该 blob 历史丢失（**诚实边界**） |

> 关键判断：**checkpoint 加密/加密度对 DC8 完全无用**。DC8 的杠杆是"副本数 / EC / 归档深度 / scrub 频率"，分别对应 R3/R4 与 M2 §6。M2 已裁"单机 SSD 不做 EC"（C-9）⇒ **单机部署下 DC8 的止损可用性必须写成 `absent`**，不得用"我们有快照"安慰。

---

## ④ 失败模式（含"失败的失败"）

| # | 失败模式 | 触发条件 | 后果 | 处置 / 检测自身 |
|---|---|---|---|---|
| F1 | **检测误报** | 合法清理（`npm run clean`、测试 teardown）触发 DC1 阈值 | 无谓 L3 确认 / 误回滚 | 双条件（删除意图 **且** 无对应 tool intent）才升置信；回滚本身 L3 ⇒ 误报只损失一次确认 |
| F2 | **检测漏报（最危险）** | watcher 静默丢事件（B16 **无溢出告警**）+ bash 外部写 | 恢复面缺失，且**看起来像 complete** | 周期全量 stat 校验（70k≈3.3s 后台）+ 不确定窗口标 `partial` 直至校验通过；**不能"检测到溢出后重扫"**（溢出不可见） |
| F3 | **恢复面过大** | 前缀闭包单独使用 / 未与"盘上不存在"求交 | RTO 爆炸、误覆盖他人写 | 三重交集（闭包 ∩ tree ∩ absent）+ `N_cap=4,000` + 分批 |
| F4 | **partial 误判（两个方向）** | 把 bash 未知效应当 complete；或把 partial 当故障而过度回滚 | 前者假闭合，后者自伤 | 三值结构化 + EC-6 L2；**partial 永不触发自动回滚**（回滚只能 L3） |
| F5 | **灾前点缺失（假安全点）** | attach gap、服务重启、deadline 超时 | 声称 RPO≈0 实际是 D 周期 | `pre_risk_missing` 显式字段 + 置信度降级 + status 暴露 |
| F6 | **冲突洪泛** | 多 agent 同仓 + 大前缀恢复 | 恢复失败率 100%，用户失去信任 | 先 fence writer + quiesce；conflict 比例 >5% 立即 abort 并转人工（不硬推） |
| F7 | **恢复中的再灾难** | 恢复过程本身写坏 / 被中断 | 二次损失，且回滚记录不完整 | 恢复操作本身 append `Record(op=rollback)`，可再回滚；分批提交（每批落一次 cp） |
| F8 | **GC 与恢复竞争** | DC8 修复期 GC 把"待恢复的孤儿 blob"扫掉 | 数据不可恢复 | 恢复中的 oid 进根集 pin（M4_c G-4）；GC 见 divergence/repair 标志即停 |
| F9 | **保留视界误读** | 以为"可恢复到任意时刻"（远端粒度 4h–2.67d） | 期望落空 → 人类不信任 | 合同显式写"三点承诺"（最近安全点 / 灾前点 / 最近已接受断面）+ 近密远疏曲线 |

---

## ⑤ 未判定（Top）

| # | 项 | 缺什么 | 影响 |
|---|---|---|---|
| U1 | **真实灾后冷缓存 RTO** | 所有 RTO 均在热页缓存测得（M2 §10-2） | DC2/DC4 大集合 RTO 可能放大 3–50×（温/冷层倍数） |
| U2 | **bash 写的 effect 覆盖率下界** | B19 只给上界 88.5–91.8%，下界"不可判定" | DC1/DC4 的 best-effort 实际止损幅度无法定量 |
| U3 | **灾难频率 λ_d** | B24 仅"同文件、两天内"弱证据 | D3/D4 的成本-收益无法定量（无法论证 30s 优于 60s 的期望收益） |
| U4 | **正常删除分布 / submission 窗口 / 拒绝率** | DC1 与 DC5 的阈值无基线 | DC5 阈值（3 连拒）纯推断，可能过敏感或过钝 |
| U5 | **集群 barrier deadline 与跨实例 RPO 语义** | M4_c 仅给两阶段协议，未定 deadline | DC7 的 RPO ≤300s 是推断 |
| U6 | **EC 在真实盘损下的行为** | M2 只测编解码，未做盘损注入 | DC8 `best-effort` 等级可能需降为 `absent` |
| U7 | **watcher 在 >2.2k/s 或网络盘下的静默丢失率** | 本机物理达不到该速率（B16） | DC4 高速脚本的漏报概率未知 |

---

## ⑥ 与基线 / 组级稿的冲突或需澄清点

| # | 对象 | 现状 | 本叶处理 |
|---|---|---|---|
| X1 | `M1_semantics §二` DC3 密度 `D1/D2` | 暗示"密度影响单文件可恢复性" | **澄清**：G0 由 journal `after` 决定；密度只影响安全点 age 与 journal 尾损坏余量（§③.2）。不改组级定义，加补注 |
| X2 | `M1_semantics §二` DC6 保留 `R0/R1` | 两个值并列，语义含糊 | **明确**：R0 = 排除面不进 CAS；R1 = 保留"排除声明快照"（含 exclude 哈希）。二者不是二选一，是两件事 |
| X3 | `M4_c §3.2` barrier `strict` 用于 `risk.pre` | strict = 宁可失败 | **需澄清**：strict 应只约束"复合安全点发布"，**不得阻塞工具执行**（入队即返回）；否则与 overhead≈0 冲突。若是"单实例 risk.pre"，允许发布式降级（§③.4） |
| X4 | `M2 §0.1` SLO「整断面 Δ=100 ≤500ms」 | 只对 Δ≤100 有实测 | 本叶 >100 路径 RTO 全标 **[推断]** 且**不纳入 SLO**；N_cap 由 5s 预算推导（4,000） |
| X5 | `M1_semantics §二` DC7 RPO「≤300s（跨实例 barrier）」 | 与 M4_c「barrier deadline 未定」并存 | 保留 ≤300s 但标 **[推断]**；若 M4 最终定 deadline=T，则 DC7 RPO = T + 成员本地 RPO |
| X6 | `M0 B24`「灾难真实形态 = 同文件、两天内」 | 与 DC1/DC2 的"大范围"场景规模不符 | 说明 DC1/DC2 是**设计覆盖**而非观察到的高频形态；λ_d 权重应偏低（→ 支持 D2/D3 而非 D4 为默认） |
| X7 | `M1_semantics §六` 风险评分权重 | 初稿权重和为 1.0，但 DC2 的"外部批量写"无对应分量 | **建议**：B(cmd) 需覆盖"formatter/build 工具"（0.7），并由 `unmatched_write_ratio` 补一个观测分量（属 M3 机制，本叶只指出缺口） |

---

## ⑦ 索引

- 组级契约：`test_reports/investigation/cui_panguan_northstar_20261102/M0_contract.md`
- 组级术语/粒度/密度/保留/置信度：同目录 `M1_semantics.md`（本叶唯一术语源）
- 存储/算法/EC/保留曲线：同目录 `M2_storage.md` §4/§6；`M2_a.md`、`M2_d.md`
- 架构/错误码/集群：同目录 `M4_architecture.md` §3/§4/§7/§15.4；`M4_c.md` §3
- 单次算法（守卫式回滚/崩溃点/三 watermark/bash 缺口）：`../snapshot_algo_20261102/REPORT.md` §4.5/§4.8/§6.1/§6.3
- 人类裁决：`.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` §4.3/§4.4
- 本叶红先证脚本（工作区外，单次 0.02s）：`C:\Users\jopsa\AppData\Local\Temp\opencode\m1a_redfirst.py`

---

## 独立闭合判据（可机判）

```yaml
closure_criteria:
  1_mapping_rows:
    check: "统计 §③ 主表中 `<DC1..DC8>` 行数"
    pass: "rows >= 8"                     # 实际 = 8
  2_fields_per_row:
    check: "每行取 8 个字段列；判定 cell.strip() not in {'', '—', 'TBD', '待定', 'N/A'}"
    pass: "8/8 行均 8 字段非空"            # 'N/A-不适用' 属合法非空（DC6 已写明理由）
  3_red_first:
    check: "RED 断言捕获 AssertionError == 用例数，且 GREEN 断言全通过"
    pass: "red_hits == cases == 3 且 green_passes == 3"
  4_no_closure_claim:
    check: "全文检索自我闭合声明正则 `(本叶|M1-a)\\s*(已)?闭合` 的命中数"
    pass: "hits == 0"
  5_evidence_grades:
    check: "每个数字后紧邻证据等级标记 [实证]/[源码]/[推断]/[设计]/[不可判定]"
    pass: true
```

---

## 红先证记录（2 条以上；本叶实跑 3 条）

> 器械自检（先于任何结论）：临时根目录存在 ✔；实际写入文件 4 个 ✔；用例数 3 ✔；RED 命中 3 ✔；GREEN 通过 3 ✔；`elapsed_s=0.02`（≤5min）✔；无窗（无 GUI 依赖）✔；未 kill 任何进程 ✔。
> 复算方法：`python C:\Users\jopsa\AppData\Local\Temp\opencode\m1a_redfirst.py`，期望输出 `red_hits=3, green_passes=3`。

### RF-1 · 误删恢复守卫（DC1）

- 场景：`cp_before` 有 `a.txt='v1'`；该文件已被删除；另一 actor 写入 `a.txt='v2'`。
- **RED（反事实断言，必须 AssertionError）**：
  `guarded_restore_deleted(p, h('v1'), 'v1')` 之后断言 `read(p) == 'v1'`（"守卫式恢复仍会覆盖"——错的期望）。
  实跑：`AssertionError` ✔（说明守卫有区分力，不是恒真）。
- **GREEN（正向）**：`r == 'conflict'` 且 `read(p) == 'v2'`。实跑：pass ✔。
- 判据含义：DC1 的写入条件只能是 `cur == ABSENT`；"存在于盘上"一律 conflict/skip。

### RF-2 · 前缀闭包 ∩ 消失集（DC1 路径集合并）

- 场景：树内 `a.txt`(删)、`sub/b.txt`(删，未被 watcher 捕获)、`sub/c.txt`(被他人改写)、`keep.txt`/`sub/d.txt`(未动)。
- **RED**：断言 `compute_restore_set(...)['restore']` 含 `proj/sub/c.txt`（"他人新写也被算进恢复集"——错的期望）。
  实跑：`AssertionError` ✔。
- **GREEN**：`restore == ['proj/a.txt','proj/sub/b.txt']`（漏掉的 `b.txt` 由前缀闭包兜住）且 `conflicts == ['proj/sub/c.txt']` 且 `skipped == ['proj/keep.txt','proj/sub/d.txt']`。实跑：pass ✔。

### RF-3 · RTO 外推模型非恒真

- 模型：`rto_ms(n) = n × 3.7 / 3.16`（3.7ms 单路径 K=7 [实证]；3.16× 并行上限 [实证]）。
- **RED**：断言 `rto_ms(10000) <= 500`（"1 万路径仍 ≤500ms"——错的期望）。实跑：`AssertionError` ✔。
- **GREEN**：`rto_ms(10000) > 500` 且 `rto_ms(100) <= 500` 且 `|rto_ms(100) − 116| ≤ 40`（与 M2 实测 116ms 对齐）。
  实跑：pass ✔（模型给 117.1ms vs 实测 116ms）。
- 产出数字：100 → 117.1ms；1,000 → 1,170.9ms；10,000 → 11,708.9ms。
