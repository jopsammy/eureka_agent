# 崔判官系统（cui-panguan-system）· 北极星深化总报告

> **归属**：GL-CUI-NS（North Star group lead）
> **性质**：设计研究，**不构成闭合**；结论供主线程汇总与人类裁决。
> **写面**：仅 `test_reports/investigation/cui_panguan_northstar_20261102/`。未改 `opencode/` 基线、未写 `.trae/documents/`、未改任何锚点、未碰 `public/**`/`.trae/rules`/根 `AGENTS.md`/共享核 4096/桥 8770/共享影子仓，未 kill 进程。
> **证据等级**：`[实证]` 本机直接观测/实测｜`[源码]` 源码读取｜`[推断]` 由证据推理｜`[设计]` 设计论证｜`[不可判定]` 证据不足。
> **最高约束**：人类九条裁决（`20261102_模块0_崔判官系统裁决与北极星方向.md`）。DJCT 已定案，本报告只深化、不推翻。

---

## 〇、北极星一句话 + 关键数字

> **崔判官系统 = 事件流 WAL 驱动的后台「写账本 + 内容寻址 + 持久树 + 稀疏保留」服务：捕获连续、checkpoint 按风险稀疏发布、存储用 RTO 换空间、恢复只逆推受影响路径、投机只调密度/预取/缓存而永不改正确性。**

| 指标 | 北极星值 | 等级 |
|---|---|---|
| checkpoint 发布（Δ=0 / Δ≤10 / Δ=100，70k） | 6.4 / 18.6–37.9 / 253.7 ms | [实证] |
| checkpoint 随 F 增长？ | **不增长**（2k vs 70k Δ≤10 差 ≤2.8ms） | [实证] |
| 单路径 RTO（K=7 热 / 温 / 冷） | 3.7–4.1ms / ~11ms / ~185ms | [实证]/[推断] |
| 整断面 RTO（Δ=100，K=7） | 116ms（16 线程）/ 426ms（串行） | [实证] |
| SA_extra（N=90，70k，压后） | **~0.85%**（区间 0.4–1.5%，见 §十二 C-12） | [推断] |
| 工具写捕获保真 | 99.97%；edit 自带逆 diff 100%（p50 987B）；write 无 diff 0/156 | [实证] |
| bash/外部写 | 真写 4.4–6.4%；覆盖上界 88.5–91.8% → 永远标 `partial` | [实证] |
| 推荐工作点 | **P5：60s 发射 / N=90d / K=7 / zstd-9 / 热温冷三层 / 单机 EC off** | [设计] |
| 投机结论 | 只有「灾前点 + 压缩预测」默认开；热备/逆补丁预计算/GC 提前回收**永久关或单向** | [实证+设计] |
| 总子代理 | 4 中层 + 14 叶 + R1 = 19（峰值并发 ≤2/lead，未超资源门） | [实证] |

---

## 一、拓扑复核与委派台账（rules-7 §十一）

### 1.1 为什么是「1 组 lead + 4 中层 + 14 叶 + 1 红队」

本任务的三组开放问题（投机 / 时间换空间 / 信息论）与架构、语义、红队**互相消费**：M2 的成本模型是 M3 净收益判据的输入；M1 的阈值必须与 M2 的 Pareto 咬合；M4 的接口必须承载 M1 的三值语义与 M3 的投机旋钮；R1 必须攻击前三者的接缝。因此**不按"问题"切平叶，而按"证据面 + 消费关系"分层**，由中层持有组级契约、跨叶裁决与收口。

### 1.2 台账（全部 `task_id` 逐字，由各拉起方从 `task` 工具结果捕获）

| 层 | 角色 | `task_id`（逐字） | 组级产物 / 第二落点 | 状态 |
|---|---|---|---|---|
| 根 | 主线程 | —（非本层） | 本报告上级 | — |
| **GL** | 本线程 | —（非 subagent） | `REPORT.md` / `M0_contract.md` | 收口中 |
| **M1** | 语义与损失模型 lead | `ses_e6356a510ffeNyeZgW1OZkjgji` | `M1_semantics.md` | 已回收（非闭合） |
| M1-a | 灾难↔粒度↔密度↔保留 | `ses_e635570f3ffe5AS6x3euBaoaU4` | `M1_a.md` | 已回收 |
| M1-b | RPO/RTO/SA 阈值 + 损失模型 | `ses_e63555783ffene9T69uYXna4g4` | `M1_b.md` | 已回收 |
| M1-c | 止损→治理信号 + 人机差异 | `ses_e6350f960ffe1L7tbLEUGlViSr` | `M1_c.md` | 已回收 |
| **M2** | 存储与算法 lead | `ses_e63796a64ffeLM5YsZnbcyvnvP` | `M2_storage.md` | 已回收（非闭合） |
| M2-a | 稀疏保留/分层/冷压缩/EC | `ses_e6378a128ffeLC6V8DFAoXu5EM` | `M2_a.md` | 已回收 |
| M2-b | 去重/Bloom/指纹/数论/图闭包 | `ses_e636af5baffeC6lhuwDPixCQVm` | `M2_b.md` | 已回收 |
| M2-c | 信息论下界/checkpoint 价值/550k | `ses_e636ada06ffeexyTrcVZmG8ZLZ` | `M2_c.md` | 已回收 |
| M2-d | delta 链/基线/并行重放 RTO | `ses_e63788c3effeGm49RZQD8fK63b` | `M2_d.md` | 已回收 |
| **M3** | 投机机制 lead | `ses_e63568952ffef5j5NHTbOOQzJ6` | `M3_speculation.md` | 已回收（非闭合） |
| M3-a | 投机全谱/触发/净收益/矩阵 | `ses_e6354307affeLHS6XNxP5bDC6O` | `M3_a.md` | 已回收 |
| M3-b | 最优停止/更新/排队 | `ses_e63540a1effeJ01s6AXEI10hBG` | `M3_b.md` | 已回收 |
| M3-c | 失败模式/fail-safe/正确性隔离 | `ses_e6347ca73ffewqgs7Ju1RXk66f` | `M3_c.md` | 已回收 |
| **M4** | 架构与治理 lead | `ses_e63794db8ffeaCYNsSBM5RtoWq` | `M4_architecture.md` | 已回收（非闭合） |
| M4-a | 组件图/五 API/错误码/崩溃 | `ses_e6376dc4cffeCO3qGD0cRfl4qs` | `M4_a.md` | 已回收 |
| M4-b | Madoka/五点/f28/配置 | `ses_e6376bde4ffeAdIlAtLsDXLy3Z` | `M4_b.md` | 已回收 |
| M4-c | 集群/共享 CAS/分布式 GC/分区 | `ses_e63733d93ffeqeFrrtzUidIWO5` | `M4_c.md` | 已回收 |
| M4-d | dev/产品/施工顺序/验收 | `ses_e63732570ffeZe387NaPZbVfRt` | `M4_d.md` | 已回收 |
| **R1** | 红队 | `ses_e633a2395ffecH9FdBeOSZTI5i` | `R1_redteam.md` | 已回收（非闭合） |

> 未捕获者：无。全部 19 个 `task_id` 均由拉起方在 `task` 工具返回中看到并逐字上交；本 lead 未猜任何 ID。
> 资源自检：spawn 前 `FreePhysicalMemory` 全程 ≥7.4GB（硬门 6GB）；每 lead 同时最多 2 叶在飞；单轮实测 max 60.2s（≤300s）；无窗；未 kill 进程。

---

## 二、北极星架构（组件图 / 接口 / 生命周期）

### 2.1 组件图

```
┌─────────────────────────────────────────────────────────────┐
│ opencode 核 / 会话流（dev 5 进程 / 产品单实例多会话）          │
│  durable events: tool.called / success|failed / bash.*       │
│  checkpoint(seq, boundary) ──只发请求，不 await 全树──────────┐│
└─────────────────────────────────────────────────────────────┘│
                         │ SSE /v1 event (双适配 v1/v2)          │
                         ▼                                      │
┌─────────────────────────────────────────────────────────────┐│
│ 崔判官 sidecar（Madoka 机械化子部分；与三族平级，不裁决）        │◄┘
│ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐    │
│ │ Ingest   │ │ Watcher  │ │ Checkpoint│ │ Rollback      │    │
│ │ intent+  │ │ 只作触发器 │ │ 发布 root │ │ 守卫式逐路径   │    │
│ │ settle   │ │ + 脏集    │ │ O(1)      │ │ cur==after    │    │
│ └────┬─────┘ └────┬─────┘ └────┬─────┘ └──────┬───────┘    │
│      ▼            ▼            ▼              ▼            │
│ ┌────────────────────────────────────────────────────────┐ │
│ │ BlobStore(CAS SHA-256) / TreeStore(持久 16 叉 radix)   │ │
│ │ Journal(JSONL+CRC, 单写者 group fsync) / Registry      │ │
│ └────────────────────────────────────────────────────────┘ │
│ ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌───────────┐ │
│ │ Retention  │ │ Tiering    │ │ Verify     │ │ GC         │ │
│ │ N=7/30/90  │ │ 热温冷+zstd │ │ 周期+按需   │ │ mark/sweep │ │
│ └────────────┘ └────────────┘ └────────────┘ └───────────┘ │
└─────────────────────────────────────────────────────────────┘
        │ 只读核对（hash/stat），不承担"发现"
        ▼
   文件系统 / 对象存储（共享 CAS，跨实例）
```

### 2.2 五个 API（完整签名见 `M4_a.md`；此处为契约要点）

| API | 签名要点 | 幂等键 | 关键错误码 |
|---|---|---|---|
| `checkpoint` | `{session,seq,boundary,policy,onDeadline,deadlineMs,expectedRoot?}` → `{cpID,root,jseqLo/Hi,qEvent/qWrite/qEffect,confidence,uncertain[],openIntents[],warnings[]}` | `callID→cpID` | `E_DEADLINE_EXCEEDED` / `E_STALE_ROOT` / `E_PARTIAL` |
| `rollback` | `{session,direction,CPSelector,mode,paths?,expectedRoot?,onConflict,actor,reason}` → `{opID,reverted[],skipped[],conflicts[],opRecordOid}` | `callID→opID` | `E_CONFLICT` / `E_ROLLBACK_REQUIRES_HUMAN` / `E_HALF_WRITE` |
| `verify` | `{scope,mode,cpID?,paths?,deep,includeOrphans,deadlineMs}` → `{checked,mismatches[],orphans[],missing[],truncated}` | `callID` | `E_BLOB_MISSING` / `E_JOURNAL_CORRUPT` |
| `gc` | `{scope,mode,retention,graceSec,quorum?,leaseID?,maxDurationMs}` → `{generation,marked,sweptBlobs/Nodes,freedBytes}` | `callID`+generation | `E_QUORUM_UNAVAILABLE` / `E_LEASE_HELD` / `E_GC_GENERATION_STALE` |
| `status` | `{session?,includeStats,includeCluster}` → `{service,session?,store?,cluster?,degradedReasons[]}` | 只读 | `E_NOT_ATTACHED` / `E_SERVICE_STOPPED` |

**错误码全集（24 条）**：`E_INVALID_ARG / E_PATH_ESCAPE / E_VERSION_MISMATCH / E_ROLLBACK_REQUIRES_HUMAN / E_UNKNOWN_SESSION / E_CP_NOT_FOUND / E_NOT_ATTACHED / E_SERVICE_STOPPED / E_STALE_ROOT / E_STALE_ATTACH / E_WRITER_FENCED / E_CONFLICT / E_IDEMPOTENCY_KEY_REUSED / E_LEASE_HELD / E_GC_GENERATION_STALE / E_PARTIAL / E_DEADLINE_EXCEEDED / E_READ_ONLY / E_UNDECIDABLE / E_QUORUM_UNAVAILABLE / E_LEASE_EXPIRED / E_BLOB_MISSING / E_JOURNAL_CORRUPT / E_INTERNAL`（R1 追加建议：`E_STORE_FULL / E_HALF_WRITE / E_PIN_LOST / E_ROLLBACK_UNAVAILABLE`）。

**语义**：`partial` = **成功但覆盖不全**（结构化，不是故障；HTTP 必须 `complete=false`，不得被 U0/f28 当 200 成功）；`undecidable` 不冒充成功；`complete` 只承诺「逻辑写集完整 + 效应已核对」，**不承诺物理无撕裂**（由 `hash(disk)==after` 给证据）。

**提交序（唯一提交点）**：`put_blob(after)` → journal fsync → registry prepared → **ROOT 原子替换（+目录 fsync）**。推论：崩溃只留孤儿（可 GC），不留悬空引用。

### 2.3 生命周期 / 崩溃恢复 / 幂等 / 审计

- **生命周期**：`Created → Attached(session/workspace) → Running → Degraded(partition/store_full/writer_fenced) → Draining → Stopped`。
- **recover()**：取最后 CRC 通过且 root 存在的 checkpoint → 扫 journal 尾 → 重放 → 用 `hash(disk)==before/after` 归位悬挂 intent → 不确定集进 `verify` 队列。**R1 P0 修正**：有效 journal 尾不得随坏尾截断（见 §十一）。
- **幂等**：写幂等键 `callID`；回滚 `cap.revert:<sid>:<target>`；GC `generation`；重复请求返回同一 `cpID/opID`。
- **审计**：append-only `AuditRecord` 28 字段（含 `opID/cpID/writer/epoch/信号/冲突/人类裁决引用`）；回滚本身也是记录，不允许「消失式回滚」。

### 2.4 Madoka 集成与五点

- 服务注册 `service_id=cui-panguan`，优先 **sidecar**（进程独立，核崩溃后仍能落完已收事件；dev 5 进程共享一个 sidecar）。
- **五点 = checkpoint 边界，不是捕获开关**：`geass.start/end`、`homura.start/end`、`gn004.start` 各只入队 `checkpoint(seq,boundary,anchorRef)`，**不 await**。执行体插入点已由 M4-b 定位到源码行（Geass `:2082/:1110/:2167`、Homura `:2099/:984/:845/:919/:632/:2167`、GN-004 `:2113/:1245`）。
- **与 f28**：`revert(messageID)` → `rollback(back,target=messageID,mode=paths)`；`unrevert` → `rollback(forward,target=pre-revert cp)`；冲突显性化（200+`conflicts[]`+`partial` 或 409 `E_CONFLICT`）。**重要更正**：f28 实际消费 **v1**（`handlers/session.ts:12,81` → `session/revert.ts`），不是 v2。**不得回落 v1 全树 checkout**（会抹他人），服务不可用时应 `E_ROLLBACK_UNAVAILABLE` 或只读。

---

## 三、Q4 投机机制（结论 + 证据等级 + 量化）

### 3.1 一句话结论

> **本系统的投机只有一种能赚钱的形态：用「毫秒级、可丢弃的预测」买「不可逆灾难」的保险，而不是买速度。** 恢复已足够快（热 3.7–4.1ms），凡只能省毫秒的投机数学上永不回本。**投机只能调 checkpoint 密度 / 预取 / 缓存；不得改变正确性；错误预测必须退化为基线，不得漏写或假 `complete`。**

### 3.2 合法形态与净收益判据（统一不等式）

```
NB > 0  ⟺  p·ΔL·v > C_spec + (1−p)·C_waste + ΔSA·c_s          (N1)
p*     =  (C_spec + C_waste + ΔSA·c_s) / (ΔL·v + C_waste)      (N2)
```

| 形态 | 触发信号 | 成本 | 收益 | p* / 判据 | 档 |
|---|---|---|---|---|---|
| **S1 灾前投机快照** | T1 危险 bash 词法 / 风险 `r≥0.6` / 保护路径写 | 18.6ms（Δ≤10） | RPO→0（灾前点） | **p\*=3.1e-4**（ΔL=60s）⇒ 毁 10s 工作的概率 >0.19% 就赚 | **默认开** |
| **S2 空间投机（pre-image 预取）** | 上一步写集 / 命令 / 目录前缀 | stat 0.047ms/路径；冷读 0.191ms | 省 2.6ms（热）–185ms（冷）/路径 | 前台 **p\*=0.735**；后台 **0.073**；冷层 **0.0103** | 条件开：**后台/冷层开，本地前台关** |
| **S3a Bloom 负缓存** | 写前 `has(oid)` | Q+A≈7.26µs；FP 0.93% | 省一次 blob 写 | 门槛 7.33µs：本地 stat-hit **−1.39µs**；远程 **+488µs** | 条件开（**远程/共享 CAS**） |
| **S3b 压缩率预测** | 采样前 4KB 估 ratio | 0.139ms/样本 | 免全量 CPU / 免 <512B 膨胀 | 4KB 永不；64KB **6.26%**；1MB **0.391%** | **默认开（≥64KB）** |
| **S3c 逆补丁预计算** | 写发生时 | 8.9µs/次 | 回滚省一次逆应用 | P(restore)=2.4e-5 ⇒ **永不回本** | **默认关**（edit 自带 durable diff） |
| **S4 执行投机（热备/预物化）** | 最近安全点 | 225ms/次 | 省 3.8ms（热）/185ms（冷） | **p\*=59.2 > 1** ⇒ 数学上不可能回本 | **默认关**（裁决 6） |
| **S5 GC 投机** | CMS 热度 / 再引用 | full mark O(nodes) | 省一次重传/mark | 延后 30d/1MB ⇒ **p\*=0.15%** | 条件开（**只准延后，禁提前回收**） |
| **S6 分支投机（shadow）** | T1 + 风险集 ≤64MB | copy ≈128ms@500MB/s | 秒回风险集（含未跟踪路径） | ≤64MB ⇒ **p\*≈0.13%**；超限降级 S1 | 条件开 |
| S7–S9 预热类 | watcher / 已请求 / 新会话 | 0.047ms/路径；8MB≈16ms | 压静默窗 / 冷→热 | cap 128 路径 / 仅已请求 / 同 repo 8MB（p\*=8%） | 条件开 |

**预算律（防投机自身变成故障）**：单次预取 ≤8MB；单次影子 ≤64MB；并发投机总量 ≤1% 工作集（70k≈22MB）；打点风暴护栏 = 2s 合并窗 + `Δ==0` 跳过 + ≤12 次/min；超限即**降级（不阻塞）**，并结构化可见（`warnings=[no_prepoint]` + L2）。

### 3.3 正确性隔离（结构性 + 运行时双保险）

六不变量（`M3_c.md`）：
- **I-S1 可丢弃**：投机产物可整块丢弃，无副作用。
- **I-S2 基线不读投机状态**（B 不读 θ）。
- **I-S3 `conf_Σ ≡ conf_B`（恒等）**：置信度只由三 watermark 决定，投机不得抬高。
- **I-S4 提交唯一**：blob→journal fsync→root CAS。
- **I-S5 GC 单向**：投机只准 `delay(oid)`，sweep 仍由确定性 mark 补集驱动。
- **I-S6 未命中退化**：未命中 ⇒ `partial`，不默认已覆盖。

**结构性保障**：投机层**没有** `promote / set_conf / advance_watermark / sweep` 方法（不是禁止，是方法不存在）。**运行时保障**：conf 函数只接受三 watermark；`cp.conf_source=watermark`。**TOCTOU 唯一阻断点**：消费时重算 `H(bytes)==rec.before`（speculate 入口 + rollback 消费点双点），oid 只当索引不当证据。对抗实证：260 种子 × 12 策略 = **3,120 跑，失败 0**；RED 4/4 AssertionError；**允许 Σ 推 watermark 时 77/87 样本 conf 被抬高** ⇒ 证明 I-S3 非平凡。

### 3.4 何时打点：数学形式（最优停止/更新/排队）

| 模型 | 假设 | 闭式 |
|---|---|---|
| **M-A Young/Daly** | Poisson 灾难、轻尾、损失≈T/2 | `T* = sqrt(2·c_cp·M/v)`；`J(T)=λvT/2 + c/T` |
| **M-B 更新 + 重尾** | 灾难=一次工作爆发 `W~Pareto(x_m,α)` | `E[min(W,T)] = x_m[α−(x_m/T)^{α−1}]/(α−1)`；`T* = [c/(λ·v·x_m^α)]^{1/(2−α)}` |
| **M-C 排队 M/D/1** | 打点到达率 `λ_cp`、服务 `c_service` | `λ_cp < 1/c_service`（Δ=100 ⇒ 3.941/s） |

数值（`c_cp=18.6ms, v=1`，闭式≡数值，rel≤1.4e-8）：`M=1h→11.572s`；`M=41.20min→9.589s`；`M=1d→56.693s`；`M=30d→310.5s`。
- **与 M2 N5（T*=9.59s）对齐**：9.589s ⇔ `M=41.20min`；N5 是 Young 曲线上的正确点，但隐含"灾难每 41 分钟一次"。
- **校正**：真实灾率远低（回滚:快照=0.0024%）⇒ `M≈1d` ⇒ T*≈56.7s ⇒ **60s 网格**。两网格临界 MTBF ∈ **[95.3s, 4.30h]**；真实 MTBF ≫4.3h 时 60s 严格优于 9.59s。
- **发射密度 ≠ 留存密度**：打点成本可忽略（毫秒级），SA 由留存策略独立调节；**60s 发射 + 近窗 2–3h 全密 + 远端对数稀释**。这是 M2「近 1 天全密」口径的必要修正（见 §十二 C-12）。
- **一次性灾前点**：`p_risk* = c_cp/(ΔL·v)`；ΔL=60s ⇒ 3.1e-4。**不需要复杂预测器，预测器只用于多风险源排序。**

### 3.5 高风险 bash 触发清单（只触发打点，绝不阻断；误报代价 18.6ms）

1 `rm -rf` / `Remove-Item -Recurse` / `del /s`｜2 `git reset --hard` / `clean -fdx` / `checkout -- .`｜3 截断覆盖 `> file` / `Set-Content` / `Out-File`(非 Append)｜4 `prettier --write` / `eslint --fix` / `ruff --fix` / `cargo fmt`｜5 `robocopy /MIR` / `rsync --delete` / `Copy-Item -Force`｜6 `tar -x` / `unzip -o` / `Expand-Archive -Force`｜7 `sqlite3 … DROP/DELETE` / `dd of=` / `truncate -s 0`｜8 `git filter-branch` / `bfg` / `fast-import` / `reflog expire`｜9 `chmod -R` / `chown -R` / `icacls /T`｜10 循环内写删 / `find -exec rm` / `xargs rm`。
T1 目标 precision ≥0.85 / recall 0.45–0.65；T2（仅预测受影响集）= 包管理、构建生成、`node -e`/`eval`、容器/下载即写。**硬约束（R1）**：T1 命中时 `risk.pre` 必须**同步 ack（≤20ms）后才 spawn**；拿不到 ack ⇒ `undecidable-stop`，不得静默。

---

## 四、Q6 时间换空间（Pareto 前沿 + 稀疏保留 + 550k）

### 4.1 Pareto 前沿（70k；≥5 工作点）

| # | checkpoint | 保留视界 | K | 压缩/分层 | RPO | RTO/路径（热→冷） | SA_extra | 判定 |
|---|---:|---:|---:|---|---:|---:|---:|---|
| P1 | ~1 step (~1s) | 90d 全密 | 无 | 无/热 | ~1s | 0.19ms | 15.88%（实为 1h 网格标签；真 1s ≈71,368%） | 极保护，**SA 出界** |
| P2 | 10s | 90d 全密 | 7 | zstd-3/热 | 10s | 3.7ms | ~4.8% [推断] | SA 出界 |
| P3 | 10s | 7d | 7 | zstd-3/热 | 10s | 3.7ms | ~0.43% [推断] | 视界不足 |
| P4 | 60s | 30d | 7 | zstd-9/三层 | 60s | 3.7→11→185ms | ~0.70% [推断] | 视界 30d |
| **P5** | **60s** | **90d** | **7** | **zstd-9/三层** | **60s** | **3.7→11→185ms** | **~0.85% [推断]** | **推荐北极星** |
| P6 | 5min | 90d | 90 | zstd-19/冷 | 5min | 30.8→~1.5s | ~0.75% [推断] | **被 P5 双轴支配**（损失 4.75×、整断面 ~1.5s 违 SLO） |

> 前沿 = **P1…P5**；P6 严格被支配。P1 的 15.88% 是 1h 网格标签，真 1s 全密 90d = **71,368% SA（≈713.7×W，550k ≈12.5TB）**——因此"秒级闪回不必要"有**定量**依据。

### 4.2 推荐 P5 的理由

1. **磁盘爆炸是核心假设**（裁决 6/8）：P5 把 90d、70k 历史压到 ~0.85%（≈18.9MB / 2.228GB），相对全密全 blob 的 15.88% 降 **~95%**；550k 也仅 ~1%。
2. **抗灾不需要秒级**：RPO 60s、单路径 3.7ms、整断面 116–426ms——对"大灾难止损"足够；再密只买到 <1h/+1% 的边际（12h→1h 要 +18.2% 磁盘只换 5.5h = 0.30h/+1%）。
3. **O(Δ) 可扩 550k**：checkpoint/RTO 平坦（2k vs 70k [实证] + 550k [推断]）；唯一规模风险是 cold-build（~7.6GB RSS）。
4. **EC 单机不划算、精确去重不是主杠杆**：见 4.5/4.6。

### 4.3 稀疏保留 N=7/30/90（磁盘放大 / RTO）

| N | 保留断面 | 最坏粒度 | SA_extra 未压 | SA_extra 压后 | 单路径 RTO（K=7） | 550k SA_extra（保守） |
|---:|---:|---|---:|---:|---:|---:|
| 7 | 91 | 4h | **0.821%** [实证] | ~0.43% [推断] | ~3.7–4.1ms [实证] | 1.008% [推断] |
| 30 | 142 | 16h | **1.327%** [实证] | ~0.70% [推断] | ~3.7–4.1ms | 1.013% [推断] |
| 90 | 178 | 2.67d | **1.622%** [实证] | ~0.85% [推断] | ~3.7–4.1ms | 1.016% [推断] |

- delta 链 RTO 实测：`RTO_ms ≈ 4.05 + 0.2988·D`（R²=0.9995）；D=200 单路径 63.6ms；K=7 最坏 6 步 ~3.7–4.1ms；K=30 ~13.5ms；K=90 ~30.8ms。整断面 Δ=100、K=7 = 426ms 串行 / 116ms@16 线程（Amdahl p≈0.80）。
- **惰性物化**（只回滚受影响路径）比全树物化快 **3786×** [实证]。
- 元数据双锚：14.83KB/变更（70k 反解）vs 3.27KB（2k/深度 10 实测），低锚下 SA_extra = 0.434/0.695/0.859%。

### 4.4 550k 两档（全部 [推断]，未直接实测）

| 指标 | 70k 实测 | 550k 外推 | 假设 |
|---|---:|---:|---|
| checkpoint Δ≤10 / Δ=100 | 18.6–37.9 / 253.7ms | 19–45 / 260–450ms | O(Δ) 平坦 |
| 单路径 RTO（K=7） | 3.7–4.1ms | 3.8–20ms | patch 数不变 |
| SA_extra（N=90） | 0.85%（压后） | ~1.0%（保守） | 变更吞吐随 F 等比、分母 ×7.86 |
| cold build | 191.4s / RSS 965MB | **~1504s（25min）/ ~7.6GB RSS** | 线性 ×7.86；**>5min 不可跑** |
| DB / 节点 | 313MB / 1.86M | ~2.46GB / ~14.6M | 线性 |

> **550k 的稳态是平的，线性放大的是 cold-build/节点/DB/内存——北极星的规模风险不在稳态，在首次 bootstrap。** 550k 未直接实测（纪律），不得当 [实证]。

### 4.5 压缩 / 分层 / 纠删码

| 项 | 结果 | 判定 |
|---|---|---|
| zstd-3 | 3.08×，压 106MB/s，解 462MB/s | 热/温默认 |
| zstd-9 | **3.30×**，压 29.5MB/s，解 365MB/s | **冷层推荐** |
| zstd-19 | 3.46×，压 2.31MB/s | 归档（写一次） |
| lzma-6 | 3.46×（变更流 5.43×），压 1.73MB/s，解 38MB/s | 归档（慢） |
| <512B | 330B 用 lzma **膨胀到 0.94×** | **不压** |
| 三层（0–7d 热 / 7–30d 温 / 30–90d 冷） | 成本 **0.63（−37%）**；RTO 温 3× / 冷 50× | 推荐 |
| EC 4+2 / 8+2 / 10+4 | 放大 1.50 / **1.25** / 1.40；解码 52.8 / 26.3 / 21.5MB/s | **单机 SSD 不划算**（只防 bit-rot 不防盘损，+25–50% 存储 +20–50× CPU）；仅跨设备/AZ 或冷归档启用 |

### 4.6 重估：「秒级闪回不必要」后可砍/可冷化什么

- **可砍**：秒级连续断面（71,368% SA）；每点全量 manifest（改持久树增量）；全节点常驻内存（改 LRU 64–256MB）；同步 barrier（改 deadline + `partial`）；全树 verify 在关键路径（改后台周期 + 按需）。
- **可冷化**：30d 以上 blob（zstd-9 冷层）；恢复索引/页缓存（惰性物化）；审计/事件正文（只留引用 + 摘要）。
- **不可砍**：三 watermark、守卫式回滚、I1/I2 提交序、root 原子发布、工具写 intent、半写/同尺寸哈希核对。

---

## 五、Q8 信息论 / 数学 / 数论（非 IT 直觉，≥3）

| # | 直觉 | 可验证界 / 实测 | 550k / 集群判定 |
|---|---|---|---|
| **N1** | **压缩天花板由「上下文长度」决定，不由字节频率决定** | order-0 天花板 1.25×、order-1 1.87×；实测 lzma **5.43×**；语料 64KB→1MB 比值 **+59%** | 语料更大 ⇒ 比值不降；共享 CAS 语料更大，压缩比不降 [推断] |
| **N2** | **保留是率失真：省空间与丢时间严格成反比，边际必然塌缩** | `R(%)·D_exp(h) ≈ 9.9`（15 点 ∈[9.9,10.6]）；R 3.3%→5.0% 起 **<1h/+1%**；12h→1h 要 +18.2% 磁盘只换 5.5h | R、D 是比率，与 F 无关 ⇒ **550k 同一前沿** |
| **N3** | **指纹长度由「对抗性生日」决定，不由规模决定** | 550k：256-bit 1.31e-66 / 128-bit 4.44e-28（都安全）；但 128-bit **对抗生日 2⁶⁴**（ASIC 18ms–18s），256-bit 2¹²⁸ 不可行 | **550k/集群都必须 256-bit**（agent 可选择写入内容） |
| **N4** | **保留密度应匹配「恢复请求的年龄先验」，不是统一密度** | 同 R=0.826%：近因先验 log thinning D=0.58h vs uniform 12h（好 20×） | 按实例/会话先验配置 `Retention.density` |
| **N5** | **重尾下最优打点由「工作爆发尺度」决定，磁盘不是约束** | `T*=9.59s`（M=41.2min）；真实 M≈1d ⇒ T*≈56.7s；T=1h 时丢失成本/固定开销 ≈1.4×10⁵ | 与 F 无关（每路径）⇒ 550k 同量级 [推断] |
| N6 | **去重不是「写内容重复」，是「共享基线」** | 精确 write 去重 **0/127**；CDC net **4.85%**；跨实例 50/75% 是**共享基线设计** | 550k 仍成立；集群收益来自共享 CAS，不是重复写 |

### 5.1 指纹 / 数论界（550k）

| 位数 | 生日碰撞 @550k | Schwartz-Zippel 并集（1MB, 550k 次） | 判定 |
|---|---:|---:|---|
| 64-bit | 8.20e-9 | 3.13e-8 | 非对抗勉强；**不可作 OID** |
| 128-bit | 4.44e-28 | 1.70e-27 | 非对抗安全；**对抗不安全**（2⁶⁴ 生日可算） |
| **256-bit** | **1.31e-66** | **4.98e-66** | **推荐 OID（SHA-256）** |

| 结构 | 550k 实测/闭式 | 判定 |
|---|---|---|
| Rabin rho9 512–8K | 边界稳定 **95.4%**、chunk 复用 **79.0%** | 源文件推荐；64-bit 只做边界 |
| gear rho9 | 86.3% / 73.9% | 次选 |
| cas_store 默认 4–64K | 22.5%/31.9% | **不适配小文件** |
| CRT 6×52 | 重构 100%、1 擦除 100%、空间 +21.9% | 仅分片校验，不压缩 |
| Merkle binary | 深 20 / proof **640B** / verify 22µs | **proof 最优** |
| Merkle fanout16 | 深 5 / proof **2,171B**（闭式 2,400B）/ verify 11.4µs | 验证快但 proof ×3.4 |

> **跨叶裁决 C-1**：radix16 proof = (16−1)×32×5 = **2,400B**（实测 2,171B），不是 160B；**proof 优先 binary，验证 CPU 优先才 fanout16**。

### 5.2 图论与编码

- **回滚不需要依赖闭包**：journal 已给精确 `{path,before,after}` 写集；TS import 图反向闭包 1 种子均值 7.0%、20 种子 34.9%（max 51.4%）⇒ 用闭包会把回滚面放大 7–35%，且不能替代写集。图闭包只服务构建/测试失效传播。
- **去重二部图下界**：4,199 文件 / 36,521 唯一 chunk / 下界 40.1MB（gross 8.84%）；索引后 net 4.85% —— **下界必须同时报索引成本**。
- **纠删码**：+1/r 存储换 r 片容错；本场景无丢包信道，单机收益有限；喷泉码未实测 [不可判定]。

---

## 六、抗灾 / 止损语义（裁决 5 的工程化）

### 6.1 灾难分类 → 恢复粒度 → checkpoint 密度 → 保留

| # | 灾难类 / 触发 | 粒度 | 密度 | 保留 | RPO / RTO | 置信度 |
|---|---|---|---|---|---|---|
| DC1 | **批量误删**（`rm -rf`/错误 glob） | G1 前缀∩消失集 | D3 + 强制灾前点 | R2（保护路径 R3） | 删除集≈0；100 路径 116–426ms，10k≈11.7s [推断] | partial-accept |
| DC2 | **大范围错改**（重构/格式化风暴） | G2（实现为 G1） | D2；r≥0.6→D3 | R2 | ≤60s；Δ100≤500ms，1k≈1.2s [推断] | partial-accept |
| DC3 | **单文件损坏**（半写/编码错） | G0 | D1（与密度弱相关） | R2 | 0（journal after 精确）/ ≤5ms | complete-required |
| DC4 | **失控脚本**（bash 循环写） | G1 + 灾前点 | D3；r≥0.8→D4 | R2 | ≈0–30s / ≤500ms；10k≈12s [推断] | partial-accept；灾前点缺失→undecidable-stop |
| DC5 | **模型跑偏**（连续错误编辑） | G2 已接受断面 | D2 | R1 | 1 submission（≤300s）/ ≤500ms | partial-accept |
| DC6 | **仓库级污染**（产物/依赖/参考仓） | **G3 排除（不回滚）** | D0 | R0+R1 | 不适用 / 隔离≤5s | partial-accept；保护路径→undecidable-stop |
| DC7 | **集群/跨实例**（分区/脑裂） | G2/G3 分治，双 root 全留 | D2+barrier | R2/R3 | 本地≤60s / 跨实例≤300s [推断] | undecidable-stop |
| DC8 | **存储介质损坏**（bit-rot/盘损） | G0/G2 + EC/副本 | D1（正交） | R3/R4+冷归档 | EC≤2 片→0；单 blob≤50ms | undecidable-stop |

**三条定律**：① 错误集合可枚举 → G0/G1；不可枚举（"哪些文件错"是价值判断）→ G2；本不该进快照 → G3。② 密度只决定 RPO（最近安全点 age），不决定可恢复内容（内容由 journal 保真承担）。③ 安全点与灾前点永不稀释；周期点 log base=2 稀释。

### 6.2 RPO / RTO 北极星阈值

| 指标 | 灾难恢复级 | 日常撤销级 | 依据 |
|---|---:|---:|---|
| RPO 典型 / 最坏 | **60s / 300s（常态最坏 120s）** | 0（目标态指定）/ ≤1 断面 | P5；[设计] |
| 单路径 RTO 热/温/冷 | **≤5 / ≤20 / ≤250ms** | ≤20/20/250ms | 实测 3.7–4.1ms；×3/×50 [推断] |
| 整断面 Δ=100 | **≤500ms** | ≤1s | 426ms 串行 / 116ms 并行 [实证] |
| SA_extra / overhead | **≤1% / ≤0.05% 单核** | 同左 | P5 0.85%；60s 档 0.011% |
| 秒级连续断面 | **不做** | 不做 | 真 1s 全密 90d = 71,368% SA |

**60s 的正当性**：SA≤1% 反推 `SA(T)%=0.595+15.285/T ⇒ T≥37.76s`，60s 为最小标准档。无约束 $ 最优 7.8–9.4s——**不能证明 60s 纯经济最优**，其正当性是「容量约束 + 标准档取整」[设计]。**550k 两处零余量**（SA≈1.0%、热 RTO 上界 20ms）→ 不得声称满足，须实测。

### 6.3 止损 → 治理信号（EC-6 L2 / 三维谓词 / partial）

**三维谓词（相对 Q_eff）**：`q_event` 倒 → `undecidable`（硬前提）；`q_write`/`q_effect` 倒 → `partial`；全立 → `complete`。

| 场景 | 层级 | 载体 | 阻塞 | 幂等键 |
|---|---|---|---|---|
| cp `partial`（q_effect / q_write） | **L2** | `notify("L2", content, session_id)` + `cp.partial` | 否 | `cp.partial:<cpID>` |
| cp `undecidable` / 无安全点 | **L3** | `ask_user(Ec7Question)` 或闸门包 | **是** | `cp.undecidable:<sid>:<seq>` |
| rollback 实际执行 | **L3** | 人类/治理授权（单次 capability）→ `rollback` | 执行前授权 | `cap.revert:<sid>:<target>` |
| 破坏性工具前置 | **L3** | `ask_user(permission_ask)` / 核 ask | 是 | `request_id` |
| f28 用户 revert | 手势即授权 | `rollback` 返回 `conflicts[]` + UI | 否 | `cap.revert:<sid>:<messageID>` |
| 分区下 rollback | **L3** | 闸门包 / `ask_user` | 是 | `cpID+expectedRoot` |

**关键对齐**：L3 阻塞**只能**由 `ask_user`/闸门包承载（`notify("L3")` 只是非阻塞通知）；`ask_user` 强制 `submission_id`；超时 ≠ 批准；L2 内容必须自足（路径+原因+建议压进字符串）。`partial` 必须结构化进入治理（⚠️ 不得静默），`uncertain` 路径进入"禁 exact 回滚集"，连续 ≥3 次 partial 强制 verify。回滚守恒：`|targets| == |reverted|+|skipped|+|conflicts|`，不成立即判静默丢路径。

### 6.4 人类回滚 vs 机器回滚

| 维度 | 人类回滚 | 机器回滚（抗灾止损） |
|---|---|---|
| 目的 | 试验性代码、追责、误操作纠正 | 大灾难止损、恢复到可继续工作 |
| 粒度 | 消息/单步/单文件 | 路径集/断面 |
| 可接受性 | 可容忍秒级、可交互 | 容忍分钟级 RTO；**不接受静默丢写** |
| 触发 | 人类手势（f28） | 治理闸门包 + 人类确认（L3） |
| RPO | 0（相对指定目标态） | 60s 典型 / 300s 最坏 |

**据此明确不做**：任意时刻时间旅行；秒级连续断面；自动静默回滚；跨会话全局覆盖（抹他人）；行级撤销；恢复 bash 未记录的外部写。**代价**：远端粒度 ≈2.67d、cold-build 191s（Python）/0.75–0.86s（git full-tree）、首 cp 必 partial（attach_gap）。

### 6.5 风险自适应密度

```
r = clamp01( 0.20·T(tool) + 0.30·S(path) + 0.25·B(cmd) + 0.15·log10(1+Δfiles)·0.25 + 0.10·C(cluster) )
```

| 档 | r | 密度 | 灾前点/动作 |
|---|---|---|---|
| R0 | [0,0.20) | D0/D1 | 无 |
| R1 | [0.20,0.40) | D1/D2 | >60s 补点 |
| R2 | [0.40,0.60) | D2 | 轻量灾前点 |
| R3 | [0.60,0.80) | D3 | 强制灾前点 + Δ≥20 补点 + 路径集记录 |
| R4 | [0.80,1.0] | D3/D4 短窗 | quiesce + verify + 可 L3 前置闸门 |

---

## 七、集群化

| 难点 | 方案 | 证据 |
|---|---|---|
| **共享 CAS** | 全局 `blobs\|nodes/<oid[0:2]>/<oid>` **write-once**；FS `tmp→fsync→rename(+dir fsync)`；对象存储 `If-None-Match:*`；node 不入共享 sqlite；损坏 quarantine | [设计] |
| **分布式 GC** | 根集 = 保留 cp roots ∪ journal 尾 ∪ open intents ∪ 租约 pins ∪ in-flight rollback ∪ 脑裂双方；mark→持久化 digest→sweep；两代观察 + grace；**gc 租约 + 全成员 ack**；少数派硬停 | [设计] |
| **跨实例安全点** | 每 worktree 自己 root；跨实例 barrier 复合：`checkpoint` 返回 `missing[]`，未达 deadline 标 `partial` | [设计] |
| **多写者** | 单写者 journal + **epoch fencing**；旧 writer `E_WRITER_FENCED` 即停；**Record 增 `epoch+prevJseq`**（R1 P0）；root 版本 CAS + rebase；跨进程 per-path 锁或 `before`-CAS | [设计]；多写者实测 [不可判定] |
| **网络分区** | `checkpoint/verify/status` = **AP**（本地 + `partition=minority`）；`rollback` = **CP**（`E_STALE_ROOT`）；`gc` = **CP**（`E_QUORUM_UNAVAILABLE`/`E_DIVERGENCE`）；**双 root 全保留**，heal 按 parents 求共同祖先，**绝不自动覆盖** | [设计] |

> **R1 P0**：dev 5 进程同 worktree 是真实场景，当前 `Record` 无 epoch/prevJseq、fencing 是 check-then-act ⇒ 有丢写/抹他人风险。施工 S4 必须以记录级 epoch + OS per-path 锁 + lease 不确定即只读 来闭合。

---

## 八、dev vs 产品

| 维度 | 本工程 dev | 产品 eureka | 影响 |
|---|---|---|---|
| git 历史 | **无 commit**（`seed()` 恒失效） | 真实仓，有 HEAD/index | 产品可从 git seed bootstrap；dev 不能 |
| 真实 F | **42,847 / 8,224 目录 / 2.28GB** | 10²–10⁵（视用户仓） | 决定 bootstrap 与 scope |
| scope 收窄 | ≈13,016（排产物）/ 8,542（再排参考仓+docs）/ ~1.1–1.7k（仅代码治理面） | 按 `.gitignore` | 直接决定 bootstrap 与逐路径成本 |
| 实例拓扑 | **5 进程同 worktree** | 单实例多会话 | dev 需跨进程 sidecar/journal；产品单写者 |
| 事件通道 | **v1**（`message.part.updated.1`） | 可升级 v2 | 必须双适配 |
| 回滚消费者 | 现在无（f28 未接线） | **f28 在建** | 产品不能"默认关" |
| 写保真 | edit 带 diff；write 不带；apply_patch 0 条 | 同构（v2 有 apply_patch） | write 缺口共性 |

**可搬**：O(Δ)、watermark、守卫式回滚、CAS/树、watcher 延迟/静默性。**不可搬**：绝对毫秒数、bootstrap 191s、"产品默认关快照"（与 f28 冲突）、"5 点频率"、72k 未跟踪口径。

---

## 九、施工顺序（北极星，不是 MVP；8 步，每步可机判）

| 步 | 内容 | 可机判验收 | 回退 |
|---|---|---|---|
| **S1** | 单实例 sidecar + 五 API + 开关单点化 + v1/v2 Adapter | 契约全绿；70k Δ0≤10ms / Δ≤10≤40ms / Δ100≤300ms；6 类崩溃注入 `missing=0`；冲突不覆盖红先证 | `snapshot.enabled=false` |
| **S2** | 治理五点 + f28（v1 引擎替换） | 单 submission 恰 5 boundary / 5 `cp.published`；cp 失败不阻塞；revert 同 opID；冲突 200+conflicts / 409；unrevert=forward | 移除调用点，回落只读（**不回落 v1 全树**） |
| **S3** | 稀疏保留 N=7/30/90 + 本地 GC | 10 代 GC 保留 cp 全可达；dry_run 集==实扫集；SA ≤0.10（N=50）/≤0.03（N=200）**且 keep-set 实测 ≤1%** | 关 GC 调度 |
| **S4** | 共享 CAS + 多实例（epoch/prevJseq + per-path 锁） | 同内容 1 份；第二 writer `E_LEASE_HELD`/`E_WRITER_FENCED`；5 写者 journal CRC 全绿；同路径冲突不覆盖 | `cluster.enabled=false` |
| **S5** | 分布式 GC + 分区 | 少数派 `E_QUORUM_UNAVAILABLE` 且删除=0；quorum GC 可达集不变；mid-sweep 同代幂等 | 关集群 GC |
| **S6** | 红队回归（R1 A1–A10） | 五类攻击 fail-safe；无静默 complete；每案 RED+GREEN | 冻结发布 |
| **S7** | 周期校验 + 冷压缩/EC + 550k 外推 | 全量 verify 时 cp p95 劣化≤10%；压缩/EC 回读哈希一致；550k 标不可判定或豁免实测 | 关压缩/EC |
| **S8** | 产品打包 + 升级/回退演练 | 随包启停 + `/healthz` 200；升级双读+备份还原；停机后 f28 返回 `E_ROLLBACK_UNAVAILABLE`（可用只读） | 卸载新 sidecar |

---

## 十、红队（R1）：攻击矩阵与 Top 5 缺口

| # | 攻击向量 → 失败形态 | 严重度 |
|---|---|---|
| A1 | 灾前点/受影响集预测错 → RPO 落空、降级静默 | S1 |
| A2 | watcher 无告警漏事件 → 假 complete、回滚漏路径 | S1 |
| A3 | 半写/同尺寸位翻 → verify 漏判、回滚误当他人修改 | **S0** |
| A4 | 崩溃在 root 提交前（有效 WAL 尾）→ 恢复截断、静默丢写/假发布 | **S0** |
| A5 | dev 5 进程同 worktree（无 epoch/prevJseq）→ 丢写/抹他人/脑裂 | **S0** |
| A6 | 恶意 bash（脚本/别名/node -e）→ 灾前点来不及；store 在 worktree 内被一并删除 | **S0** |
| A7 | 投机污染（Bloom 假阳性、压缩不校验、predictedSet 进回滚）→ 丢 blob/假 complete | S1 |
| A8 | GC（HEAD-only mark、mark 后新引用、无 read-pin）→ 可达 blob 被删 | **S0** |
| A9 | 保留/发射口径矛盾 + 无磁盘闸 → SA 低估、盘满无 fail-closed | S1 |
| A10 | actor 自报、partial 当成功、f28 回落 v1 → 未授权回滚/抹他人 | **S0** |

**Top 5 最危险缺口 + fail-safe**：
1. **A4 恢复截断有效 WAL 尾** → 有效尾保留为 `pending_tail`；先发布 recovery root 再截断；只截 CRC 坏尾；失败则只读。
2. **A5 多写者无记录级 epoch/prevJseq** → 每记录带 `epoch+prevJseq`；恢复拒 stale/断链；OS per-path 锁或 `before`-CAS；lease 不确定即只读。
3. **A2+A3 假 complete** → `complete` 前对 cp 触及路径深度哈希/Proof；`unexplained_writes`/心跳缺口强制 `partial`/`undecidable`；异步 verify 只能降级。
4. **A6 bash 灾前点无屏障 + store 在 worktree 内** → T1 同步 ack 再 spawn；store 移出 scope 且只读/独立卷；事件率/磁盘触发 quiesce。
5. **A9 发射/留存口径矛盾 + 无磁盘闸** → keep-set 显式计数并重算 SA；90% 停新 cp；`E_STORE_FULL`；intent TTL。

**实测（本 lead 亲跑复算，非采信自述）**：`_bench/red/redteam_cases.py` → 5/5 案 **RED 全部 AssertionError、GREEN 全部通过**，信号逐字命中（`third-party write was overwritten` / `same-size corruption went undetected` / `speculation lifted confidence` / `reachable blob was swept` / `recovery synthesized a published checkpoint`），观测规模非零（C2 10006/4000；C4 5 blobs/4 marked；C5 1 reg/1 pending）。**边界**：这是 [实证-合成] 判据模型验证，不是产品运行期证据。

---

## 十一、跨层裁决与更正（汇总；含本 lead 独立复核）

| # | 对象 | 原口径 | 裁决/更正 | 等级 |
|---|---|---|---|---|
| **C-1** | Merkle radix16 proof | M2-c：160B | **2,400B 闭式 / 2,171B 实测**；proof 优先 binary 640B | [实证] |
| **C-2** | L-CORE「放大 0.064/0.016」 | 当 SA | 分母是 100 版全量；按 SA 重算 = **6.44/1.61**；口径不可混用 | [实证算术] |
| **C-3** | RTO 3.58ms | 当 delta 链 RTO | 那是单版本 restore；delta 链 RTO = O(Δ×重放深度)，D=200 单路径 63.6ms，整断面 8.03s 串行 | [实证] |
| **C-4** | 「CDC 省 89%」 | 通用 | 仅 200KB+1 行编辑；2–65KB 源文件整文件重写 chunk 复用 **3.50%** | [实证] |
| **C-5** | 「精确去重省很多」 | CAS 直觉 | tool write **0/127**；工作集整文件 0.0653%；CDC net 4.85%；跨实例 50/75% 是共享基线设计 | [实证]/[设计] |
| **C-6** | 「近密远疏一定最优」 | 设计选择 | 只在近因先验下最优；应可配置 `Retention.density` | [实证-模型] |
| **C-7** | 「checkpoint 越密越费磁盘」 | 直觉 | delta+CAS 下总存储与**发射**节奏无关；节奏只影响 RPO 与固定开销 | [推断] |
| **C-8** | 「256-bit 为了 550k 不碰撞」 | 常见误读 | 550k 下 128-bit 也够；256-bit 的必要性来自**对抗生日** | [实证-算术] |
| **C-9** | 「EC 提升可靠性」 | 编码直觉 | 单机 SSD 只防 bit-rot 不防盘损，+25–50% 存储 +20–50× CPU；单机不做 | [设计] |
| **C-10** | 「高 fanout 更优」 | 深度低=好 | fanout16 proof 2,171B vs binary 640B（×3.4）；proof 优先 binary | [实证] |
| **C-11** | 550k = 70k 线性放大 | 直观外推 | checkpoint/RTO/diff **O(Δ) 平坦**；线性放大的只有 cold-build/节点/DB/内存 | [推断] |
| **C-12** | **发射密度 vs 留存密度**（本 lead 裁决） | M2 以 C=24/天 建 SA 模型；M3/R1 指出 60s 发射 | **必须解耦**：60s 发射 + 热窗 2–3h 全密 + 远端 log 稀释。近窗 3h 全密仅增 ~0.1%（144 cp × 14.83KB ≈ 2.1MB / 2.228GB）；**SA 由 keep-set 决定，不由发射率决定**。R1 的 8.6× 是"未解耦上界"，不采信为终值；但**施工 S3 必须用真实 keep-set 计数验证 ≤1%**，中间版本必须 GC | [实证算术]+[设计] |
| **C-13** | **写率锚**（本 lead 独立实测，新增） | 基线无"写率/日" | `opencode.db` 29 个有写日：write+edit = **31,263 次 / 54.69MB new bytes** ⇒ **1,078 次/天、1.89MB/天、1.75KB/次、9,101 个不同路径**。90d 原始写字节 169.7MB = **7.62% W**；zstd-3.3× = **2.31% W**（无中间版本 GC 的硬上界）。⇒ SA 的合理区间 **0.4–1.5%**（含中间版本 GC 后），**≤1% 有真实风险，必须实测** | [实证] |
| **C-14** | **日志可裁剪到"净变更"**（本 lead 推论） | 曾担心 journal 保留全部写 | 持久树 root 直接引用最终版本；保留断面之间**中间版本可 GC**，SA 对应"保留粒度的净变更"而非全部写。这正是 P5 的核心杠杆，也是 C-13 上界可被压到 0.4–1.5% 的原因 | [推断] |

---

## 十二、风险、人类裁决点与未判定

### 12.1 风险（按"静默数据丢失 / 假 complete / 磁盘爆炸"排序）

| 风险 | 等级 | 缓解 |
|---|---|---|
| 恢复截断有效 WAL 尾 | **S0** | `pending_tail` + 先发布 recovery root；只截坏尾 |
| dev 5 进程多写者无 epoch/prevJseq | **S0** | 记录级 epoch + per-path 锁 + fence 即停 + lease 不确定只读 |
| watcher 静默丢 + 同尺寸损坏 → 假 complete | **S0** | complete 前深度哈希/Proof；异步 verify 只降级；`half-write` 单列 |
| bash 灾前点无屏障 / store 在 worktree 内 | **S0** | T1 同步 ack；store 移出 scope 只读；quiesce |
| GC 误删可达 blob | **S0** | 根集含第二父/intent/lease；read-pin；两代 grace；少数派禁 GC |
| SA 低估 / 盘满无 fail-closed | **S1** | keep-set 实测；90% 停新 cp；`E_STORE_FULL`；intent TTL |
| 投机污染正确性 | **S1** | I-S1..I-S6；结构性无 promote 方法；TOCTOU 双哈希 |
| 事件通道 v1/v2 漂移 | 高 | 双适配层；DB 为真值，SSE 为加速 |
| 改 `opencode/` 基线（A-lite） | 中 | 最小面（1–5 行）+ 独立支线 + GN-004 + 回滚补丁 |

### 12.2 必须人类裁决的点（≤6）

1. **投机定位**：接受「投机只买灾难保险、S4 热备永久关、不追求秒级 RTO」？（若要求秒级，S4 成本模型须整体重算）
2. **保留视界**：N=90（SA ~0.85–1.5%，90d 审计/恢复深度）还是 N=30（SA ~0.70%，更省）？
3. **SA 口径与预算**：接受「SA≤1% + keep-set 实测校准」，还是收紧到 ≤0.8%（更密保留/更多 GC）？550k 零余量如何处置（接受名义阈值待实测 vs 放宽）？
4. **T1 同步屏障**：接受高风险 bash 的 `risk.pre` 同步 ack（≤20ms），与「调用解耦 / overhead≈0」冲突——二者不能同时满分。
5. **回滚授权载体**：是否把 rollback 升级为 U6/人类手势签发的**不可伪造单次 capability**，并接受服务不可用时**禁用 revert**（涉及 f28/U6 跨支线契约）？
6. **550k / 掉电实测豁免**：是否授权 >5min 单轮做 550k cold-build（~25min、7.6GB RSS）与真实掉电注入？否则这两项永久 [不可判定]。

### 12.3 未判定 Top 5

1. **550k 直接实测**：cold-build ~1504s / RSS ~7.6GB（>5min 纪律）；checkpoint/SA/RTO 全为 [推断]。
2. **真实灾后冷缓存 RTO**：所有 RTO 在热页缓存下测得；冷缓存叠加未知。
3. **watcher 真实静默丢率**：B16 只给"≤50k 路径/2.2k/s 无 error"，但**无溢出告警**；长时高频外部写下的丢率 [不可判定]。
4. **dev 5 进程真实并发 / 多写者协议**：仅设计论证，未实现未测。
5. **真实掉电下 root/目录项持久性**（Windows/NFS/SMB rename 语义）与 **bash 写内容/成败**（事件流 0% 可知）。

---

## 十三、GN-004 独立审查状态（如实登记，不伪装通过）

| 尝试 | 层 | submission_id | 结果 |
|---|---|---|---|
| 1 | M2 | `M2-NS-20261102-GN004-01/02` | `execution_failed`（未取得 GN-004 子会话结论文本；child `ses_e6358a677…`/`ses_e63580daf…`） |
| 2 | M1 | `M1-NS-20261102-GN004-01` | `execution_failed`（child `ses_e634cc9c5…`） |
| 3 | M3 | `M3-NS-20261102-GN004-01/02` | `execution_failed`（child `ses_e633b3b2c…`/`ses_e633b0f32…`） |
| 4 | 本 lead | `GL-CUI-NS-20261102-GN004-01` | `execution_failed`（dispatch child `ses_e63313328ffeKqGsR9JWly6bWc`）；结论 = **当前不可判定**；免裁决通路自动批准 + 留痕成功（decision `5fb21174721e4c0fa78c2f1473ea4938`） |

> **状态 = 当前不可判定**（治理机制不可用，非内容判定）。按 rules-0 §四-8 降级纪律：转交主线程/人类在合适时机补审或人工替代；**不得视为已通过**。
> **人工 checklist（仅自检，不等同独立审查）**：所有关键数字带等级与来源 ✓；`[推断]/[设计]/[不可判定]` 未写成 `[实证]` ✓；Pareto ≥5 工作点 ✓；N=7/30/90 SA/RTO 落表 ✓；Q8 非 IT 直觉 ≥3 ✓；灾难分类 8 类 ✓；五 API + 错误码 ✓；集群三难点 ✓；施工 8 步可机判 ✓；红队 ≥8 场景 + 5 实测 ✓；全部 19 个 task_id 逐字回填 ✓；未宣称闭合、未调用 question ✓。

---

## 十四、证据索引

| 类别 | 路径 |
|---|---|
| 组级契约 | `M0_contract.md` |
| 语义 | `M1_semantics.md` + `M1_a.md` / `M1_b.md` / `M1_c.md` |
| 存储/算法 | `M2_storage.md` + `M2_a..d.md` + `raw/{ret,dedup,info,rto}/` |
| 投机 | `M3_speculation.md` + `M3_a..c.md` + `_bench/spec_*.py` + `raw/spec/` |
| 架构 | `M4_architecture.md` + `M4_a..d.md` |
| 红队 | `R1_redteam.md` + `_bench/red/redteam_cases.py` + `raw/red/` |
| 本 lead 独立复核 | `_bench/gl_sa_crosscheck.py`（写率→SA 交叉核） |
| 上级基线 | `../snapshot_algo_20261102/{REPORT.md,L-CORE.md,L-GIT.md,L-EVENT.md,L-WATCH.md}` |
| 人类裁决 | `.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` |
| 总基线 | `.trae/documents/20261102_模块0_调研总基线_快照与回滚.md` |
| DJCT 专章 | `.trae/documents/20261102_模块0_快照单次算法方案.md` |

---

## 十五、给主线程 / 人类的收束

> **一句话**：崔判官系统的北极星 = **捕获连续、发布稀疏、存储用 RTO 换空间、恢复只逆推受影响路径、投机只买灾难保险**。
> **推荐**：P5（60s / N=90 / K=7 / zstd-9 / 三层 / 单机 EC off），SA ~0.4–1.5%（须 keep-set 实测），单路径 RTO 3.7–4.1ms，整断面 116–426ms。
> **投机**：只有 S1 灾前点（p*=3.1e-4）与 S3b 压缩预测（≥64KB）默认开；S4 热备永久关；S5 只准延后；S3c 永不回本。
> **最危险 5 缺口**：恢复截断有效 WAL 尾、多写者无 epoch、假 complete、bash 灾前点无屏障、SA/盘满失控——施工 S1/S3/S4/S6 必须以 R1 同一断言做产品级红先证。
> **不宣称闭合**：本报告是设计研究；§12.2 六点待人类裁决，§12.3 五项未判定。
