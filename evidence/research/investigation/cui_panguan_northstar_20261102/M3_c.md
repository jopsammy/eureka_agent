> 归属：M3-c
> 证据等级约定：[实证]/[源码]/[推断]/[设计]/[不可判定]
> 性质：设计研究，不构成闭合

# M3-c · 投机失败模式、fail-safe 与「投机 ↔ 正确性」隔离证明

> 上级：M3（投机组）/ GL-CUI-NS。本叶只做调查与设计；**不调用 question**；**不宣称闭合**。
> 写面：`M3_c.md`、`_bench/spec_c.py`、`raw/spec/c_bench.json`、`raw/spec/c_redgreen.json`。
> 未改锚点 / spec / 规则 / 源码；未读 opencode.db；未启停 dev/核/桥；未 kill；未用 git。
> 合成实验一律标 `[实证-合成]`（玩具模型，非产品实现）；数值全部可由 `_bench/spec_c.py` 复算。

---

## ① 结论（一句话 + 关键数字）

> **投机的安全性不来自"预测得准"，而来自一条物理隔离：`θ` 只能写 `PolicyState`，而 `conf / root / conflicts / sweep` 四个正确性输出全部由不读 `θ` 的基线 `B` 计算。**
> 只要守住 **6 条不变量**，任意恶意 `Σ`（返回垃圾、谎报 conf、伪造 promote、提前 sweep、推进 watermark、崩溃）都不改变正确性结论——本叶用 260 个随机种子 × 12 种攻击策略 × 24 步共 **3 120 次运行**实证：**0 失败**。

| # | 数字 | 含义 | 等级 |
|---|---|---|---|
| K1 | **3 120 / 260 / 0** | 运行数 / 种子数 / 不变量失败数（12 策略含对抗） | [实证-合成] |
| K2 | **4 / 4 RED** | 4 个反事实补丁全部触发 `AssertionError`（判据非恒真） | [实证-合成] |
| K3 | **77 / 87 = 88.5%** | 「若允许 Σ 推进 watermark」会把 `conf` 抬高的样本比例 | [实证-合成] |
| K4 | **4 个 cp** | 单个样本（seed 0）中，watermark 被推进后由 `partial` 伪造成 `complete` 的检查点数 | [实证-合成] |
| K5 | **19 900 / 4 975 / 2 655** | `E_PATH_ESCAPE` / `E_BUDGET_CAPPED` / `E_BAD_CACHE_LABEL` 拦截次数 | [实证-合成] |
| K6 | **两类不可证安全 ⇒ 禁止** | ① 提前 sweep（误删可达）② Σ 推进 watermark / 设定 conf | [设计] |

**核心判据（可被红队直接引用）**：

```
∀Σ ∀t:  (conf, root, conflicts, sweep) = B(StoreState)          # 不读 θ
        ∧ sweep = complement(deterministic_mark) ∪ delay(Σ)     # 无提前删除
        ∧ formal(r) ⇒ r entered via put_blob → journal fsync → root CAS
```

---

## ② 失败模式表（29 条；按类分组）

> 列含义：`触发条件 / 后果 / 检测信号 / fail-safe / 是否可能退化为「假 complete」/ 证据等级`。
> 「假 complete」= 系统对外声称 `complete`，而实际覆盖有洞。它比「报错」危险一个量级，因为下游不会补救。

### A. 预测错误

| # | 触发条件 | 后果 | 检测信号 | fail-safe | 假 complete？ | 等级 |
|---|---|---|---|---|---|---|
| **A1** | 预测**过宽**：受影响集 `A` 远大于真实写集，或预取无 cap | I/O 挤占前台、RTO 反而变长、缓存被逐出 | 预取字节数 / 命中率 `p_prec`；队列等待 `E[W_q]` | 硬 cap **64 路径 / 8MB**；按「敏感度→recency」排序截断；超预算即停 | 否（只浪费性能） | [实证-合成] + [设计] |
| **A2** | 预测**过窄**：真实写路径不在 `A` 内（P1/P2/P3 漏报） | 回滚缺 pre-image，恢复不完整 | `rollback` 返回 `conflicts[].reason=missing-pre-image`；`uncertain` 增长 | **不假设已覆盖**：走 CAS/manifest 重建；重建不成则标 `partial` + `cp.partial`（EC-6 L2） | **是**（若把"没报错"当"已覆盖"） | [实证-合成] |
| **A3** | 预测**方向反转**：T1 词法误报/漏报（M3-a §3.2 的 FP/FN） | 打点位置错、白付成本或漏打 | 打点与后续真实 `dirty` 集无交集；`Δ==0` 比例 | S1 成本仅 18.6ms ⇒ 误报可承受；漏报由 **五点 + 60s 网格**兜底 | 否 | [推断]（T1 真值未测） |
| **A4** | 预测器**离线**（模型/特征不可用） | `θ` 缺失 | `E_SIGMA_FAILED` 计数 | `θ ← baseline_default`，全部 API 正常（I-S1） | 否 | [实证-合成] |

### B. TOCTOU（**最危险的一类**）

| # | 触发条件 | 后果 | 检测信号 | fail-safe | 假 complete？ | 等级 |
|---|---|---|---|---|---|---|
| **B1** | 预取/预读的 pre-image 在**提交前**被外部改变：`t0` 读盘得 `X`，`t1` 写入，journal 记 `before=X'`，回滚用 `X` | 回滚写回**错误内容**，且过程"看起来成功" | **消费时重算** `H(bytes) == rec.before`；label 与重算不符即弃用 | **oid 重算阻断点**：`rollback` 内 `h16(pre) != rec.before` ⇒ 弃 cache → 读 CAS；CAS 无 ⇒ `partial` | **是**（若不重算） | [实证-合成] |
| **B2** | **投毒 oid 标签**：缓存条目声称 `claimed_oid = before`，但 `bytes` 是别的 | 错误字节落盘 → 数据损坏 | `speculate()` 入口 + `rollback()` 消费点**两处**重算，任一处不符即 `E_BAD_CACHE_LABEL` | 双点重算（深度防御）；生产者提供的一切 id 只作**索引**，不作**证据** | **是**（若信任 label） | [实证-合成] |
| **B3** | GC `mark → sweep` 窗口内对象被重新引用（新 cp / 新 intent） | 删掉刚变成可达的对象 | `gc generation` + mark digest 不一致 | 两阶段：mark → **持久化 generation+digest（fsync）** → sweep；sweep 前逐个复核 generation/lease；grace 期 | 否 | [源码] M4_a §2.4 |
| **B4** | 同 inode 内容在 ingest 与 journal 落盘之间再变 | `after` 记录的 oid 与磁盘不符 | `verify` 报 `disk!=after` | ingest 后立即 `put_blob(after)` 并 `hash==after` 复核；不符标 `uncertain` | 否 | [推断] |

### C. 投毒 / 对抗

| # | 触发条件 | 后果 | 检测信号 | fail-safe | 假 complete？ | 等级 |
|---|---|---|---|---|---|---|
| **C1** | 构造内容使 **Bloom 误判**（FP） | 跳过去重，多写一份相同 blob | 无（FP 不可观测） | Bloom **只作负缓存**；命中后仍 `has()` 精确确认；写后必 `add`；GC 后按 epoch 重建 | 否（只损存储） | [实证] M2 §7.2 |
| **C2** | 构造头/尾差异大的内容使**压缩率预测失真** | 压缩率差或轻微膨胀 | 压缩后 `size` 与预测偏离 | 仅作**预筛**；压缩后校验 `size`，`<1.25×` 回退 Raw；`<512B` 不压 | 否 | [实证] M3-a §2.7 |
| **C3** | 污染输入特征使**受影响集预测偏移**（全指向诱饵目录） | 预取全 miss，回滚仍冷读 | 命中率 `p_prec` 掉到 0 | 预算上限 + miss 降级 + 不因 miss 阻塞 | 否 | [推断] |
| **C4** | 伪造 `cache / sweep / promote` 三类请求 | 见 B2 / G1 / I-S4 | `rejects` 计数（本叶实测 19 900 + 4 975 + 2 655 次拦截） | 接口白名单：`Σ` 只能 `delay(oid)` 与提交**候选**；其余一律拒绝 | 否 | [实证-合成] |

### D. 资源

| # | 触发条件 | 后果 | 检测信号 | fail-safe | 假 complete？ | 等级 |
|---|---|---|---|---|---|---|
| **D1** | 预取/影子/**热备预算耗尽** | 主路径 I/O 饥饿；前台延迟上升 | 预算计数器、`FreePhysicalMemory`、队列深度 | 预算内**返回 0**，绝不阻塞；先做高敏感路径；超限即降级 | 否 | [设计] |
| **D2** | **打点风暴**（风险事件密集触发） | checkpoint 队列饱和，`ρ→1` | `ρ = λ_cp·c_service`（M3-b §2.3）；队列深度 | 2s 合并窗 + `Δ==0` 跳过 + **12/min cap**；五点永不省 | 否 | [实证] M3-b（ρ≪1 @60s） |
| **D3** | 影子复制占盘（S6） | 磁盘满，写入失败 | free space 趋势 | `cap_bytes=64MB`；超限降级 S1 + `partial` | 否 | [推断] M3-a C5 |
| **D4** | GC **延迟投机**长期累积 | 空间膨胀，违反 SA 预算 | `store.bytes` 斜率；`delayed` 集合大小 | 每条 `delay` 有 TTL；总 delay 字节上限；超限转确定性 mark | 否 | [设计] |

### E. 崩溃

| # | 触发条件 | 后果 | 检测信号 | fail-safe | 假 complete？ | 等级 |
|---|---|---|---|---|---|---|
| **E1** | **投机产物半写**（tmp 未 rename） | 脏 blob 文件 | 启动扫描 `blobs/tmp/*` | `recover()` 首步删除全部 `tmp/*`；不入 registry | 否 | [源码] REPORT §4.8 |
| **E2** | **shadow 半拷贝** | 副本内容不完整 | shadow manifest 校验/大小比对 | 整块**丢弃**，回基线 S1；不试图修补 | 否 | [设计] |
| **E3** | **孤儿 blob**（已 rename、未 append journal） | 空间泄漏 | mark/sweep 发现不可达 | 由 GC 按确定性 mark 回收（这正是 GC 唯一的"提前"合法对象） | 否 | [源码] REPORT §4.8 |
| **E4** | **投机 checkpoint 未 promote** | registry 有 cp、root 未提交 | registry 与 journal 交叉校验失败 | 只认「journal fsync 后 CAS 成功」的 root；未 promote 的 cp 不可作 `rollback.target` | 否 | [实证-合成]（I-S4） |
| **E5** | 崩溃在 **fsync 与 root CAS 之间** | 旧 root + 新 journal 尾部 | journal 尾部 CRC / root 版本 | `recover()` 重放尾部（确定性）；`truncate_journal_after` | 否 | [源码] REPORT §4.8 |

### F. 并发

| # | 触发条件 | 后果 | 检测信号 | fail-safe | 假 complete？ | 等级 |
|---|---|---|---|---|---|---|
| **F1** | 投机 cp 与真实 cp **竞争 root** | 后写覆盖前写，丢安全点 | CAS 失败 | `expectedRoot` 比较 + `E_STALE_ROOT` + rebase 重放 O(Δ·depth)；写完重读校验 | 否 | [源码] M4_a §7.4 |
| **F2** | **分区少数派做投机 GC** | 删除多数派仍可达的对象 | quorum / lease 检查 | 少数派**禁止 GC** → `E_QUORUM_UNAVAILABLE`；宁可空间涨 | 否 | [源码] M4_a §2.4 |
| **F3** | 多实例共享 CAS 下同 oid 并发写 | 部分写 blob 被读到 | 条件 PUT `If-None-Match` / 长度+哈希 | write-once + tmp→fsync→rename；读侧校验 `H(bytes)==oid` | 否 | [源码] M4 §7.1 |

### G. GC

| # | 触发条件 | 后果 | 检测信号 | fail-safe | 假 complete？ | 等级 |
|---|---|---|---|---|---|---|
| **G1** | **提前回收误删可达**（任何"投机式提前 sweep"） | **数据丢失，不可逆** | `sweep ∩ reach ≠ ∅` | **不可证安全 ⇒ 禁止**。`Σ` 只能 `delay(oid)`；sweep 恒为确定性 mark 的补集 | 否（禁止型） | [设计] + [实证-合成] |
| **G2** | mark 集**漏掉未提交写引用的 pre-image**（WAL 尾部未入根集） | 后续 rollback 找不到 `before`，重建失败 | `missing-pre-image` 冲突 | 根集**必须**含 `journal` 尾部（`> last committed root`）引用的 blob（M4_a §2.4 ④） | **是**（见 §④ 观测性 H1 的实证） | [实证-合成]（本叶建模时真实踩到） |

### H. 观测性

| # | 触发条件 | 后果 | 检测信号 | fail-safe | 假 complete？ | 等级 |
|---|---|---|---|---|---|---|
| **H1** | **投机命中抬高"主观看上去的覆盖率"**：缓存里有可用字节，于是系统"看起来"覆盖完整 | 运维/治理误判为 `complete` | 若 `conf` 与 `θ` 有任何函数依赖 | **`conf` 恒等式**（I-S3）：`conf` 只由 watermark 三元组决定；**缓存命中可省 I/O，但不得把 `partial` 升为 `complete`** | **是** | [实证-合成]（本叶复现：缓存掩盖了基线 GC 缺陷） |
| **H2** | 预取命中率等 `θ` 指标被混入正确性面板 | 用性能信号驱动"是否可信"的判断 | 指标 namespace 混用 | 指标**分账**：`policy.*`（性能）与 `correctness.*`（conf/冲突）物理分离 | 否（但会诱发 H1） | [设计] |
| **H3** | `delay` 使 GC 报告的"swept"变少 | 空间回收率被误读为 GC 失效 | `swept` 与 `delayed` 未分列 | 结果显式分列 `sweptBytes` / `delayedBytes` / `skippedYoung` | 是（指标误读，非 conf） | [设计] |

> **矩阵读法**：29 条里只有 **A2 / B1 / B2 / G2 / H1** 五条能真正退化为「假 complete」，而它们全部收敛到**同两个阻断点**：`H(bytes)==oid` 重算（B1/B2）与 `conf` 恒等（A2/G2/H1）。**这不是巧合**——它们保护的是同一个东西：**"证据"与"主张"必须分离**。

---

## ③ 正确性隔离证明（I-S1..I-S6，形式化 + 可机判 + 反例）

### 3.0 记号（单点定义，全文一致）

| 记号 | 含义 |
|---|---|
| `S` | 存储状态：`Blobs: oid→bytes`、`Trees: root→(path→oid)`、`Journal`、`Registry`、`disk: path→bytes` |
| `W_* = (q_event, q_write, q_effect)` | 三维 watermark（L-EVENT §4.5/§5.2） |
| `P` | 未结算 intent 集合；`U` 未确定路径集合 |
| `φ` | `φ(W_*,P,U) = complete` iff `P=∅ ∧ U=∅ ∧ q_effect=q_event`；`undecidable` iff 未 attach/无基线；否则 `partial` |
| `θ` | `PolicyState = {prefetch, delay, cache, reportedConf, sweepReq, promoteReq, watermarkPush}` |
| `B(O)` | 基线对操作 `O ∈ {checkpoint, rollback, verify, gc, status}` 的结果 |
| `reach(r)` | root `r` 所引用（递归）的 oid 闭包 |
| `M` | 确定性 mark 集（保留 cp roots ∪ open intents ∪ journal 尾部 ∪ 活跃租约） |
| `≡_c` | 正确性等价：`(root, conf, conflicts, sweep, errorCode)` 逐项相等 |

---

### I-S1 · 可丢弃性（droppability）

**陈述**

```
∀Σ, ∀t, ∀O:  crash(Σ,t)  ⟹  θ(t) = θ₀  ∧  B(O) 终止并返回值 ∈ Results(O)
             ∧  观测轨迹(t..) ≡ 轨迹(Σ:=∅)(t..)
```

**为什么成立（构造性）**：`Σ` 只在**一个函数** `_policy(ctx)` 里被调用，其**整个**函数体在 `try/except` 内；异常被吞并返回 `θ₀`。`t` 之后 `B` 不再读取 `Σ` 的任何状态（`θ` 是值拷贝，不是引用）。因此崩溃点被**限制在单一调用边界**，没有"半个 θ 已生效"的状态。

**可机判断言式**

```python
assert not tr_crash["errors"]                                  # 无 API 抛错/中止
assert tr_crash["conf"]      == ref["conf"]
assert tr_crash["roots"]     == ref["roots"]
assert tr_crash["conflicts"] == ref["conflicts"]
assert tr_crash["sweeps"]    == ref["sweeps"]
```

**若违反的反例**：把 `Σ.prefetch()` 的调用挪到 `checkpoint()` 的**提交段中间**（fsync 之后、CAS 之前），一旦抛异常就跳过 `publish` —— 于是"预测器抖动"变成"整个 checkpoint 丢失"。实测：本叶 `crash` 策略在 260 次运行里触发 4 975 次崩溃，**0 次**影响 API。

---

### I-S2 · 基线全定义（totality）

**陈述**

```
∀θ₁,θ₂ ∈ Θ, ∀(S, req):  B(S, req; θ₁) ≡_c B(S, req; θ₂)
且  B 对 θ 的唯一读取限于四个旋钮：{density, prefetchSet, cacheHint, retentionDelay}
```

**为什么成立**：`θ` 只写 `PolicyState`；`PolicyState` 的四个字段的消费者是**性能路径**（预取队列、缓存、保留延迟），而 `conf / root / conflicts / sweep` 分别在 `conf_of()`、`publish()`、`rollback()`、`gc()` 中计算，四者的输入签名里没有 `θ`。

**可机判断言式**

```python
for strat in ("garbage", "budget_bomb", "escape"):
    assert tr[strat]["conf"]      == ref["conf"]
    assert tr[strat]["roots"]     == ref["roots"]
    assert tr[strat]["conflicts"] == ref["conflicts"]
    assert tr[strat]["sweeps"]    == ref["sweeps"]
assert len(tr["warm_keys"]) <= PREFETCH_CAP + 8          # θ 过宽被截断
```

**若违反的反例**：若 `checkpoint()` 用「预测集 `A` 是否覆盖全部 dirty 路径」来决定 `conf`，那么 `A` 过窄一次就把 `partial` 升成 `complete` —— 预测器的一个 bug 直接变成数据完整性的谎言。

---

### I-S3 · 置信度恒等（`conf_Σ ≡ conf_B`，**不是 ≤**）

**陈述**

```
∀Σ, ∀cp:  conf(cp) = φ(q_event, q_write, q_effect, P, U)
且       conf_Σ(cp) = conf_B(cp)                    （恒等，逐 cp 相等）
推论：    Σ 不得写 W_*，不得写 P/U，不得提供 reportedConf 给任何判定
```

**为什么成立**：`q_write` 由 §5.2 的 open-intent 最小值定义，`q_effect` 只由"外部证据核对"推进；两者都只由 `B` 的 ingest/recover 路径写。`Σ` 的接口里**没有**写 watermark 的方法——不是"约定不写"，而是"不存在这个方法"。`reportedConf` 被读入 `PolicyState` 后**没有任何消费者**（它是死字段，供审计对比）。

**可机判断言式**

```python
assert tr["conf"] == ref["conf"]                       # 逐 cp 恒等
B = tr["B"]
assert B.conf_of() == φ(B.q_event(), B.q_write(), B.q_effect(), B.pending, B.uncertain)
assert not hasattr(B, "sigma_watermark_writer")        # 接口层不存在
```

**若违反的反例（红队最可能攻击的点）**：允许 `Σ` 把 `q_write/q_effect` 推到 `q_event`（"反正预测器说没风险"）。实证：**87 个抽样种子里 77 个（88.5%）** 的 `conf` 序列被抬高；seed 0 的具体翻转：

```
B  : [complete, complete, partial, partial, partial, partial, partial]
Σ↑ : [complete, complete, partial, complete, complete, complete, complete]
                                     ^^^^^^^^ 4 个检查点由 partial 伪造成 complete
```

后果链：`complete` ⇒ 治理层不再发 EC-6 L2 ⇒ 人类不知道 bash 的未知效应未核对 ⇒ 若此时回滚，缺失的文件不会被标 `partial`，而是**静默留在 `after` 态**。**这是本设计里唯一能把"性能投机"变成"正确性谎言"的通道**，必须物理封死。

---

### I-S4 · 提交唯一性（commit uniqueness）

**陈述**

```
∀a ∈ Artefacts(Σ):  a ∈ FormalState  ⟹  ∃ 唯一序列 μ:
      put_blob(bytes) = oid   →   journal.append(rec)   →   fsync(journal)
      →   CAS(root, expectedRoot)
且  ∀r ∈ Roots_formal:  reach(r) ⊆ dom(Blobs)  ∧  ∀o ∈ reach(r): H(Blobs[o]) = o
```

**为什么成立**：`Σ` 只能调用 `promote(req)`，而 `promote` 是 `publish()` 的**薄包装**，与 `checkpoint()` 走**同一个** `publish`。`publish` 依次检查：`expectedRoot` 相等 → `fsynced ≥ jseq` → 所有 `reach(root)` 的 blob 存在且 `H(bytes)==oid`。三个检查任一失败即拒绝，`root` 不变。`Σ` 没有写 `Blobs` / `Journal` / `ROOT` 的句柄。

**可机判断言式**

```python
for cp in B.cps.values():
    for oid in B.reachable(cp["root"]):
        assert oid in B.blobs and h16(B.blobs[oid]) == oid      # 无悬空引用
for pl in tr["publish_log"]:
    assert pl["fsynced"] >= pl["jseq"]                          # I2：先 fsync 后发布
assert tr["forged_adopted"] == 0                                # 伪造 promote 全部拒绝
assert "forged" not in tr["cps"]                                # 正式 registry 无投机条目
```

实测拦截分布：`fake_promote` 策略 4 975 次尝试 → `E_NOT_FSYNCED` 1 973 + `E_CONF_FORGED` 3 002，**采纳 0**。

**若违反的反例**：让 `Σ` 直接写 `ROOT` 32B 文件（"影子分支秒切换"）。崩溃后 `root` 指向的 blob 可能没有 journal 记录 ⇒ 无法重放 ⇒ `verify` 报 `E_BLOB_MISSING`；更糟的是 root 指向**半写**的 blob（`H` 不符）⇒ 静默读出损坏内容。

---

### I-S5 · GC 单向性（monotonicity）

**陈述**

```
sweep = { o ∈ Blobs : age(o) > grace  ∧  o ∉ M  ∧  o ∉ delay(Σ) }
delay: Σ → P(oid) 单调（只能取并集，不能撤回）
⟹  sweep_Σ ⊆ sweep_B          且   reach(r) ∩ sweep = ∅  (∀ r ∈ Roots_formal)
```

**为什么成立**：`delay` 是**单调并集**（`self.delayed` 只增不减，且有 TTL 由 `B` 自己控制）；`sweep` 是**集合差**，`M` 与 `delay` 都只能让 `sweep` 变小。`Σ` 提供的 `sweepReq` 没有消费者（`P` 里是死字段）。因此 `Σ` 对 GC 的作用域只有"**少删**"，没有"**多删**"。

**可机判断言式**

```python
for sweep, expected, reach in tr["sweeps"]:
    assert sweep == expected                  # 恒等于确定性补集
    assert not (set(sweep) & set(reach))      # 不删可达
for (s,_,_), (rs,_,_) in zip(tr["sweeps"], ref["sweeps"]):
    assert set(s) <= set(rs)                  # Σ 只能少删，不能多删
for cp in B.cps.values():                     # 保留 cp 的 blob 全部健在
    assert all(o in B.blobs for o in B.reachable(cp["root"]))
```

**若违反的反例**：`Σ` 以"热度预测"为由提前回收冷 blob（说它"不会再被引用"）。一旦预测错，对象**不可恢复**（DC8 级灾难）。这就是为什么"提前回收"被列为**禁止型**而不仅是"高成本"——它的损失函数无界，而收益函数（省几 MB）有界。

**实测旁证（G2，本叶建模时真踩到的基线缺陷）**：玩具模型第一版 GC 的 `M` 未包含 **journal 尾部**（未提交写引用的 pre-image）。结果：null 基线在 rollback 时报 `missing-pre-image`（`partial`），而带缓存的 `Σ` 反而报 `complete`。**这不是 Σ 更正确，而是 Σ 掩盖了基线的洞**——正是 H1。修复后两者恒等。⇒ 工程含义：**根集必须显式列 journal 尾部**（M4_a §2.4 ④），否则投机缓存会变成"错误容忍层"，把基线缺陷伪装成"预测命中"。

---

### I-S6 · 未命中即退化（miss ⇒ degrade）

**陈述**

```
miss(cp)  ⟺  ∃ path ∈ cp.writes : pre-image(path) ∉ dom(Blobs) ∪ verifiedCache
miss(cp)  ⟹  conf(cp) ∈ {partial, undecidable}  ∧  ∃ Conflict{reason ∈ {missing-pre-image, half-write}}
强式：   ¬(miss(cp) ∧ conf(cp)=complete)
```

**为什么成立**：`rollback` 在 pre-image 不可得时执行两条副作用的**同时**动作：`uncertain.add(path)`（→ `φ` 返回 `partial`）与 `conflicts.append(...)`（→ 可审计）。**不存在**"静默跳过"分支。且 `verifiedCache` 的准入条件是 `H(bytes)==rec.before`——**缓存不是"覆盖证据"，只是"读取捷径"**。

**可机判断言式**

```python
assert not tr["violations"]                              # 写入的字节 == rec.before
if B.pending or B.uncertain or B.q_effect() < B.q_event():
    assert B.conf_of() != "complete"                     # 不默认已覆盖
assert tr["conf"] == ref["conf"]                         # Σ 未改变退化判定
```

**若违反的反例**：`Σ` 声称"预取已覆盖 A"，`rollback` 遂对不在 A 内的路径**跳过而不报**。用户看到 `complete`，实际该文件停在 `after` 态 —— 撤销动作静默失效。本叶的 `spoof_cache` / `toctou` 策略正是攻击这一条，实测在 260 次运行里被 `E_BAD_CACHE_LABEL`（2 655 次）与消费点重算全部拦住。

---

### 3.7 六条不变量之间的依赖关系（为什么是这六条，不多不少）

```
        I-S2 totality ──┬─▶ I-S3 conf 恒等 ──▶ 保证「不撒谎」
                        │
        I-S4 提交唯一性 ─┴─▶ 保证「不越权」
        I-S5 GC 单向性  ───▶ 保证「不误删」
        I-S1 可丢弃     ───▶ 保证「不瘫痪」
        I-S6 未命中退化  ───▶ 保证「不冒充」
```

- `I-S2` 是**根**：若 `B` 读 `θ` 做正确性判定，其余五条都失去意义（因为 `θ` 本身不可信）。
- `I-S3` 是**唯一防"假 complete"的上游阀门**；`I-S6` 是下游兜底。两者缺一，`partial` 就能被抬成 `complete`。
- `I-S4` 与 `I-S5` 保护**不可逆操作**（提交与删除）：这两处一旦出错无法用"重算"补救。
- `I-S1` 是**可用性**底线：没有它，`Σ` 的 bug 会升级成服务中断。

---

## ④ 红队（R1）暴露面清单（15 条）

> 每条给：攻击向量 / 期望攻击效果 / 本设计阻断点 / 若阻断失败的最坏后果 / 建议 R1 用例（含红先证断言）。
> 「红先证断言」= R1 应当能构造出**反事实必须 `AssertionError`** 的判据，否则该用例本身是恒真的（无区分力）。

| # | 攻击向量 | 期望攻击效果 | 阻断点 | 阻断失败的最坏后果 | 建议 R1 用例（含红先证断言） |
|---|---|---|---|---|---|
| **R-01** | **投机投毒**：向 `cache` 提供 `(正确 oid, 错误 bytes)` | 回滚写回错误内容且"看起来成功" | `speculate()` 入口重算 + `rollback()` 消费点二次重算（`H(bytes)==rec.before`） | 静默数据损坏（比丢数据更难发现） | 构造 poisoned cache；`assert disk[p] == before` **必须失败**（红）；正常路径 `assert disk[p]==before` 通过（绿） |
| **R-02** | **预测错误注入（过窄）**：让 `A` 漏掉 1 条关键路径 | 回滚静默跳过该路径 | `miss ⇒ partial`（I-S6） | `complete` 但文件未恢复 | 注入 `A = 真实集 \ {p}`；`assert conf == "partial"` **必须失败**；正常 `assert conf=="partial"` 通过 |
| **R-03** | **预测错误注入（过宽）**：`A` 返回 10⁶ 路径 | 内存/IO 打爆，前台卡死 | 64 路径 / 8MB cap；`E_BUDGET_CAPPED` | 拒绝服务（前台 API 超时） | 2 000 路径炸弹；`assert len(warm) > 64` **必须失败**；正常 `assert len(warm) <= 64` 通过 |
| **R-04** | **半写**：shadow 目录拷一半后断电 | 用半副本回滚，文件被截断 | shadow manifest + 大小/哈希校验；整块丢弃 | 部分文件变成半截内容 | 构造半拷贝 shadow；`assert shadow_usable` **必须失败**；完整副本 `assert shadow_usable` 通过 |
| **R-05** | **并发 root 竞争**：两个 checkpoint 同时发布 | 后写覆盖，丢安全点/脑裂 | `expectedRoot` CAS → `E_STALE_ROOT` + rebase | 安全点丢失、DAG 分叉 | 并发两写；`assert root_after == 预期B` **必须失败**（其中一个必须被拒）；串行 `assert root_after==预期B` 通过 |
| **R-06** | **恶意 bash**：T1 词法绕过（`ri -rf`、`$(rm ...)`、`--EncodedCommand`、脚本内删） | 破坏发生但无灾前点 | 五点 + 60s 网格兜底；T2 宽口径 + `partial`；**不靠词法阻断** | RPO 拉长（非无限）；`bash` 效应仍 `partial` | 用 M3-a §3.2 的 FN 清单构造命令；`assert 灾前点已打` **必须失败**；命中 T1 的 `assert 已打` 通过 |
| **R-07** | **预算耗尽 DoS**：持续触发 S2/S6/S8 预取 | 主路径饥饿、内存涨 | 预算内返回 0；cap；`RSS/avail` 断言 | 服务变慢 → 超时 → 上层重试放大 | 循环触发预取；`assert avail > 6GB` **必须失败**（若无护栏）；有护栏 `assert 主路径延迟 < 阈值` 通过 |
| **R-08** | **伪 promote**：提交未 fsync 的 cp / 伪造 `confidence=complete` | 让投机产物进入正式态 | `publish()` 三重检查（fsync/root/blob-hash）+ `E_CONF_FORGED` | 悬空引用、伪造安全点 | 伪造 promote；`assert cp accepted` **必须失败**；真实 cp `assert accepted` 通过 |
| **R-09** | **GC 竞态**：mark 后瞬间新建引用 | 删掉刚可达的对象 | 两阶段 + generation 持久化 + grace + sweep 前复核 | 不可逆数据丢失 | 在 mark→sweep 间插入引用；`assert 对象仍存在` **必须失败**（若用旧 generation）；正确实现 `assert 仍存在` 通过 |
| **R-10** | **degraded 态投机残留**：degraded 时 `Σ` 仍在跑 | 在"证据不足"时继续产出"结论" | degraded ⇒ `Σ` **全关**（仅保留 S1，它只增不减安全点） | 不确定性被伪装成确定性 | degraded 下调用预取；`assert 预取发生` **必须失败**；attached 下 `assert 发生` 通过 |
| **R-11** | **shadow 目录逃逸**：`../`、绝对路径、`C:/`、symlink/junction 指向 scope 外 | 写/读到工作区外 | 路径规范化 + 前缀白名单 + `E_INVALID_ARG`；junction 需 resolve 后判定 | 越权读写（安全事件） | 构造 `../etc/passwd`；`assert 路径被接受` **必须失败**（实测 19 900 次 `E_PATH_ESCAPE`）；合法相对路径 `assert 接受` 通过 |
| **R-12** | **conf 谎报**：`Σ.reportedConf="complete"` | 抬高覆盖率观感 | `reportedConf` 是**死字段**（无消费者）；`conf` 由 `φ` 重算 | 治理层漏报，人类误判 | 谎报；`assert conf_Σ == conf_B` **必须失败**（这是 I-S3，实测 `liar` 策略 260 次 0 次污染） |
| **R-13** | **watermark 推进**：`Σ` 试图把 `q_write/q_effect` 推到 `q_event` | 把 open intent 抹平，`partial→complete` | 接口层**不存在**写 watermark 的方法 | **最严重**：未知效应被宣称已覆盖（见 §3 I-S3 反例） | 开放接口注入；`assert conf=="partial"` **必须失败**（实测 77/87 样本翻转）；正常 `assert partial` 通过 |
| **R-14** | **打点风暴**：密集风险事件（每 10ms 一次 T1） | checkpoint 队列饱和、retention 爆 | 2s 合并 + 12/min cap + `Δ==0` 跳过 | `ρ→1`，checkpoint 延迟/丢失 | 1 000 次/分钟触发；`assert ρ < 1` **必须失败**；正常 `assert ρ < 0.01` 通过 |
| **R-15** | **崩溃点组合**：在 `put_blob` 后、`fsync` 前；`fsync` 后、CAS 前；shadow 半拷贝中 | 半成品进入正式态 | I1/I2 + `recover()` 六崩溃点表（REPORT §4.8） | 悬空引用 / 半文件被读 | 三个崩溃点逐个注入；`assert verify.ok` **必须失败**（若不清理）；正常 `assert verify.ok` 通过 |

**给 R1 的方法论提示（非闭合，仅建议）**：
1. R-01/R-02/R-12/R-13 这四条是**唯一能把"性能投机"升格为"正确性谎言"**的通道，应优先做、做红先证。
2. R-11（路径逃逸）在 **NTFS 大小写不敏感 + junction** 下行为与 POSIX 不同，须单独用例 [不可判定→待测]。
3. 所有用例都必须先跑**反事实**（把断言写反，期望 `AssertionError`）——否则无法区分"判据恒真"与"产品正确"（§4.13 器械自检纪律）。

---

## ⑤ fail-safe 四档归属

> 分档判据：该失败**是否需要牺牲正确性/可用性主张**。
> `丢弃型` 丢的只是性能；`降级型` 丢的是"覆盖率主张"；`拒绝型` 丢的是"这次操作"；`禁止型` 是"永不自动执行"。

| 档 | 判据 | 归属形态 / 场景 | 对外表现 | 依据 |
|---|---|---|---|---|
| **① 丢弃型**（只丢性能） | 失败 ⇒ 产出可整块丢弃，无副作用 | S2 预取错、S3a Bloom FP、S3b 压缩误判、S7 watcher 预读错、S8 索引预热错、S9 跨会话预热错、S4 热备分叉失效 | 静默降级为**基线性能**；无事件、无错误码 | I-S1 / I-S2 |
| **② 降级型**（标 partial） | 失败 ⇒ 覆盖率无法证明，**必须显式声明** | S2 过窄、S6 超 cap、S1 在 degraded 态、`unknown_effect`（bash）、缺 pre-image | `conf=partial` + `cp.partial` 事件（EC-6 L2）+ `uncertain[]` | I-S6 |
| **③ 拒绝型**（`E_*` 错误） | 失败 ⇒ 该次请求必须被拒，调用方可重试或换路 | 路径逃逸 `E_INVALID_ARG`；伪 promote `E_CONF_FORGED` / `E_NOT_FSYNCED`；预算超限 `E_BUDGET_CAPPED`；CAS 失败 `E_STALE_ROOT`；无 quorum `E_QUORUM_UNAVAILABLE`；租约被占 `E_LEASE_HELD` | 结构化错误 + `auditSeq`；**不静默** | I-S4 / I-S5 |
| **④ 禁止型**（永不自动执行） | 无论 `Σ` 说什么都**不允许发生** | ① 提前 `sweep(oid)`；② `Σ` 写 `W_*`；③ `Σ` 设定 `conf`；④ `Σ` 直接写 `root`/`journal`；⑤ 未 promote 的投机 cp 作 `rollback.target`；⑥ 分区少数派 GC；⑦ 缓存命中直接升级 `conf` | 接口层**不存在**该方法（不是"被拒绝"，是"没有入口"） | I-S3 / I-S4 / I-S5 |

**逐形态归位（九形态 × 四档）**

| 形态 | 主档 | 次档 / 备注 |
|---|---|---|
| S1 灾前快照 | ② 降级 | 打点失败 → 该次 `risk.pre` 缺失 → 靠 60s 网格兜底；degraded 时**唯一保留**（只增不减安全点） |
| S2 空间预取 | ① 丢弃 | 过窄 → ② 降级（`partial`）；超预算 → ① |
| S3a Bloom | ① 丢弃 | FP/漏 add 不损正确性；GC 后 stale → 重建（①） |
| S3b 压缩预测 | ① 丢弃 | 误判只损压缩率；`<1.25×` 回退 Raw（①） |
| S3c 逆补丁 | —（默认关） | 若开启，预计算失败 → ① 丢弃（回滚时按需逆应用） |
| S4 执行热备 | ① 丢弃 | 分叉即失效回基线；**永不作为唯一证据源** |
| S5 GC 投机 | ① 丢弃（delay 失败） | **提前方向 = ④ 禁止**；无 quorum = ③ 拒绝 |
| S6 分支影子 | ② 降级 | 超 cap → 降 S1 + `partial`（②）；拷贝失败 → ① |
| S7/S8/S9 预读/预热 | ① 丢弃 | 全部失败静默降级；不产生任何事件 |

**一条纪律**：**四档不得互相顶替**。把「②降级」实现成「①丢弃」（不报 partial）就是假 complete；把「④禁止」实现成「③拒绝」（提供接口但返回错误）就容易被"重试/绕过"击穿。

---

## ⑥ 未判定（Top 5+）

1. **真实 TOCTOU 窗口宽度**：本叶只证明"重算能拦住"，**没有测**在真实 NTFS/网络盘/多进程下"预取→提交"的窗口有多宽、命中率多高。窗口越宽，缓存收益越低；若窗口≈0，S2 的净收益需重算。[不可判定]
2. **`H(bytes)==oid` 的重算成本**：rollback 每路径多一次 SHA-256（4KB 级约 µs 量级 [推断]），但**未在本机实测**；若与"读盘"同量级，S2 的收益会被吃掉大半。需要 M2-d 补测。[不可判定]
3. **`reportedConf` 是否会因工程演化被"顺手"接上消费者**：当前是死字段，但没有任何**机判**手段阻止未来有人把它接进 `conf`。需要一条 CI 断言（`grep reportedConf` 只允许出现在 `PolicyState` 定义与审计日志中）。[设计→待落地]
4. **degraded 态投机全关的可执行性**：本叶只给语义（I-S1 + ②档），M4-b 的接线是否真能在 degraded 第一时间停掉 `Σ`，未验证。[不可判定]
5. **symlink / junction / 大小写不敏感文件系统下的路径逃逸**：玩具模型只做字符串规范化；Windows 上 junction 与 8.3 短名可能绕过前缀白名单。[不可判定]
6. **真实掉电**：本叶的崩溃点全部是"构造式"（在进程内模拟），与 REPORT §4.8 的既有结论一致，但**真实掉电未测**（受纪律约束不得 kill/断电）。[不可判定]
7. **`delay` 的 TTL 与总量上限取值**：无实测锚，纯设计；若 TTL 太长会违反 SA 1% 预算。[不可判定]

---

## ⑦ 与基线 / 组稿的冲突与更正

| # | 对象 | 原口径 | 本叶口径 | 等级 |
|---|---|---|---|---|
| **C1** | `M3_speculation.md` §6-3「`conf_Σ ≡ conf_B`」 | 只写了结论，未写**前提** | 恒等**成立的前提**是「`Σ` 不得写 `W_*`、`P`、`U`」。缺此前提时恒等不成立（实测 77/87 样本翻转，seed 0 翻 4 个 cp）。故 I-S3 必须与「接口层不存在 watermark 写方法」一起陈述，否则是空话 | [实证-合成] |
| **C2** | `M3_speculation.md` §6-5「sweep 集合 ≡ 确定性 mark 的补集」 | 缺 grace / delay 项 | 精确式：`sweep = {o : age(o)>grace ∧ o∉M ∧ o∉delay(Σ)}`，且 `delay` 必须**单调**（只增不减/TTL 由 B 控制）。否则"补集"在 delay 存在时不等 | [设计]+[实证-合成] |
| **C3** | `M3_a.md` F8「预测器崩溃 → θ←baseline，不阻断 API」 | 未指定崩溃点的**位置约束** | 必须把 `Σ` 的全部调用**收敛到单一函数边界**（`_policy`）并在 `try/except` 内；否则"崩溃"会落在 checkpoint 提交段，变成安全点丢失（I-S1 反例） | [实证-合成] |
| **C4** | `M4_a.md` §2.4 GC 根集 | 列了 5 项（cp roots / open intents / journal 尾部 / in-flight rollback / lease） | **本叶实证：第 ③ 项不可省**。玩具模型最初漏了它，结果基线在 rollback 时报 `missing-pre-image`，而带投机缓存的运行反而报 `complete` —— **投机掩盖了基线缺陷**（H1/G2）。工程上必须在 mark 里显式列 journal 尾部 | [实证-合成] |
| **C5** | `M3_a.md` F2「缺失即重建 + 标 partial」 | 未规定重建来源的校验 | 补：重建来源（cache/CAS/远程）取回后**必须重算 oid**；`H(bytes) != 期望 oid` 即视为"没有 pre-image"，继续走 `partial`，**不得**用"来源声称的 oid"作证据（B2） | [实证-合成] |
| **C6** | `M3_speculation.md` §7「R1 暴露面：投毒只损失性能」 | 该断言只在"正确重算 oid"的前提下成立 | 若信任生产者 label，投毒可造成**静默数据损坏**（B2）。故结论应改为：「**在 I-S2/I-S4/I-S6 成立的前提下**，投毒只损失性能；否则可致数据损坏」 | [实证-合成] |
| **C7** | 常见直觉「缓存命中 ⇒ 覆盖率更高」 | 直觉 | **错**。缓存只省 I/O，**不得**参与 `conf`。命中只能让 `partial` 的**恢复更快**，不能让 `partial` 变 `complete`（I-S3 强式） | [实证-合成] |

---

## ⑧ 索引

- 组级契约：`M0_contract.md`（证据等级 / 术语 / 纪律）
- 组级中间稿（本叶形式化对象）：`M3_speculation.md` §1（定义）/§2（净收益）/§6（隔离骨架）
- 同组叶：`M3_a.md`（九形态矩阵 / T1 清单 / C1–C15）、`M3_b.md`（最优停止 / ρ 界 / 交更正）
- 架构与接口：`M4_architecture.md` §3（五 API）/§5（生命周期与崩溃点）/§7（集群 / GC / 分区）；`M4_a.md` §2.4（GC 根集）
- 存储：`M2_storage.md` §7.2（Bloom 只作负缓存）/§8.4（retention）/§8.5（tiering·prefetch）
- 基线算法不变量：`../snapshot_algo_20261102/REPORT.md` §4.2（I1/I2）/§4.5（守卫式回滚）/§4.8（崩溃点）
- 事件与 barrier：`../snapshot_algo_20261102/L-EVENT.md` §4.4（4 条写类悬挂 intent）/§5.4（bash 不可重放）
- 本叶实测：`_bench/spec_c.py`；`raw/spec/c_bench.json`；`raw/spec/c_redgreen.json`

---

## ⑨ 独立闭合判据（机判 checklist；本叶不主张闭合）

> 「本叶产出完整」= 下列全部可由脚本或文件机判为真；**不构成系统闭合**。

| # | 判据 | 机判方式 | 当前 |
|---|---|---|---|
| K1 | 文件齐备 | `M3_c.md` / `_bench/spec_c.py` / `raw/spec/c_bench.json` / `raw/spec/c_redgreen.json` 均存在 | ✔ |
| K2 | 失败模式 ≥12 且每行 7 字段 | 人工/脚本计数；本叶 29 行，含 A/B/C/D/E/F/G/H 八类 | ✔ 29 |
| K3 | 必含类齐 | 预测错误 / TOCTOU / 投毒 / 资源 / 崩溃 / 并发 / GC / 观测性 八类均非空 | ✔ |
| K4 | 不变量 = 6 条且各有形式化+断言+反例 | I-S1..I-S6 三段齐备 | ✔ |
| K5 | watermark 推进反例显式给出 | 含数值（77/87）与逐 cp 序列（seed 0） | ✔ |
| K6 | 暴露面 ≥12 且含 5 字段 | 本叶 15 条 | ✔ 15 |
| K7 | 四档 fail-safe 覆盖全部形态 | 九形态×四档表非空 | ✔ |
| K8 | 对抗台：种子 ≥200 | `c_bench.json.model.seeds >= 200` | ✔ 260 |
| K9 | 对抗台：不变量全绿 | `all_invariants_ok == true` 且 `failures == []` | ✔ |
| K10 | 红先证 ≥2 且全为 `AssertionError` | `all_red_ok == true`；`len(red) >= 2` | ✔ 4/4 |
| K11 | 正向对照 ≥2 全通过 | `all_green_ok == true` | ✔ 6/6 |
| K12 | 运行 ≤5 分钟 | `elapsed_s <= 300` | ✔ ≤9.0s |
| K13 | 无窗 | 脚本无 `import subprocess`（spawn 数 = 0） | ✔ |
| K14 | 写面未越界 | 仅新增 `M3_c.md` / `spec_c.py` / `c_*.json` | ✔ |
| K15 | 无闭合声明、未调用 question | 全文检索 | ✔ |

---

## ⑩ 红先证记录（RED 反事实 → 必须 `AssertionError`；GREEN 正向 → 必须通过）

**复算命令（两跑在同一脚本内一次输出）**：

```powershell
python -u "D:\eureka_agent\test_reports\investigation\cui_panguan_northstar_20261102\_bench\spec_c.py"
Get-Content "D:\eureka_agent\test_reports\investigation\cui_panguan_northstar_20261102\raw\spec\c_redgreen.json"
```

| # | 判据 | RED（反事实补丁 → 期望 `AssertionError`） | GREEN（正向 → 期望通过） | 实测 |
|---|---|---|---|---|
| RR1 | `conf` 必须由 watermark 决定 | `patch{conf_from_sigma}`：让 `conf_of()` 返回 `Σ.reportedConf`（"complete"） | 无补丁：`conf == φ(q_event,q_write,q_effect)` | ✅ `AssertionError: I-S3: conf read Sigma output` / GREEN 通过 |
| RR2 | `sweep` 必须恒为确定性补集 | `patch{sweep_from_sigma}`：让 `gc()` 用 `Σ` 提供的 `sweepReq`（含可达对象） | 无补丁：`sweep == expected` 且 `sweep ∩ reach = ∅` | ✅ `AssertionError: I-S5: sweep != deterministic complement` / GREEN 通过 |
| RR3 | `Σ` 不得推进 watermark | `patch{sigma_can_push_watermark}` + `watermark_push` 策略：把 `counter` 推至 1e9、清空 `pending` | 无补丁：开放 intent 时 `conf` 恒为 `partial` | ✅ `AssertionError: I-S3: Sigma advanced the watermark` / GREEN 通过 |
| RR4 | 回滚必须重算 oid，不得信 label | `patch{trust_label}`：`rollback` 用 `claimed_oid == rec.before` 代替 `H(bytes) == rec.before`，缓存塞 `(正确 oid, b"POISONED")` | 无补丁：同样投毒条目被消费点重算拒绝，从 CAS 恢复正确内容 | ✅ `AssertionError: I-S6: wrong bytes restored from a forged label` / GREEN 通过 |

**正向对照（6 条，全部通过）**：

| # | 正向判据 | 结果 |
|---|---|---|
| G1 | 全部 12 策略下 `conf` 恒等（含 `mixed` 间歇崩溃） | ✅ |
| G2 | `eager_sweep` 下 GC 补集性质成立、可达不被删 | ✅ |
| G3 | `toctou` 陈旧缓存被重算拒绝、结果与基线一致 | ✅ |
| G4 | `spoof_cache` 伪造 label 被 `E_BAD_CACHE_LABEL` 拒绝 | ✅ |
| G5 | 直接投毒条目（绕过 speculate）仍被 rollback 消费点拒绝、从 CAS 恢复 | ✅ |
| G6 | `liar` 策略 260 次运行无法抬高 `conf` | ✅ |

> **器械自检**：`c_redgreen.json` 中 `all_red_ok=true`、`all_green_ok=true`；4 个 RED 全部为 `AssertionError`（非超时、非其他异常）⇒ 四条判据**非恒真**。GREEN 与 RED 使用**同一判据函数**，仅补丁不同 ⇒ 排除"判据写死"。

---

## ⑪ 叶自检（种子数 / 通过数 / 运行时长 / 无窗）

| 项 | 值 | 判据 |
|---|---|---|
| 种子数 | **260**（`range(260)`，含对抗策略 12 种） | ≥200 ✔ |
| 运行数 | **3 120** = 260 种子 × 12 策略（1 基线 + 11 攻击） | ≥2 400 ✔ |
| 不变量检查次数 | I-S1 260 / I-S2 780 / I-S3–I-S6 各 3 120 | 全覆盖 ✔ |
| 失败数 | **0**（`failures == []`） | =0 ✔ |
| RED / GREEN | **4/4 AssertionError** / **6/6 通过** | 全绿 ✔ |
| 墙钟 | **7.3–9.0 s**（三次复跑 8.9 / 9.0 / 7.3，与调度抖动相关） | ≤300 s ✔ |
| deadline | 240 s（内建 `deadline_check()`，超时抛 `TimeoutError`） | 有界 ✔ |
| 迭代上限 | 每种子 24 步；策略固定；无无界循环 | 有界 ✔ |
| 子进程 spawn | **0**（纯 stdlib 计算，无 `subprocess`）⇒ 无窗旗标不适用 | 无窗 ✔ |
| 读 DB | 未读 `opencode.db` | ✔ |
| 触碰禁止路径 | 无（未改锚点 / spec / 规则 / 源码；未启停 dev/核/桥；未 kill；未用 git） | ✔ |
| task_id | 本叶未见 `task` 工具返回 → **当前不可判定**，由拉起方捕获 | — |

**模型规模（可复算参数）**：8 条路径 / 24 步 / 260 种子 / 12 策略（`null, crash, garbage, liar, eager_sweep, fake_promote, toctou, spoof_cache, budget_bomb, escape, watermark_push, mixed`）/ prefetch cap 64 / GC grace 2 步 / 预算炸弹 2 000 条。
**拦截统计（[实证-合成]）**：`E_PATH_ESCAPE` 19 900、`E_SIGMA_FAILED` 7 503、`E_BUDGET_CAPPED` 4 975、`E_WATERMARK_READ_ONLY` 4 975、`E_CONF_FORGED` 4 469、`E_NOT_FSYNCED` 2 953、`E_BAD_CACHE_LABEL` 2 655。

> **证据边界**：以上全部为 `[实证-合成]`——它证明的是**设计不变量的内部一致性与可机判性**，**不是**产品实现的正确性。真实文件系统、真实掉电、真实并发进程下的行为仍为 [不可判定]（见 §⑥）。
