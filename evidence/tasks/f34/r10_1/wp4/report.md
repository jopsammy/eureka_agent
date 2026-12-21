# R10.1 · WP4（Q5 内存 + 100 subagent）报告

> 执行者：WP4 叶（general）｜组 lead：S5 权威代表（上游）｜写面：`test_reports/f34/r10_1/wp4/**`（未碰产品/核/public/根 AGENTS）
> 依据：`R10_1_RESEARCH_PLAN.md` §5 Q5 / §7 / §8 / C1 / C4；输入 `evidence/env_snapshot.json`、`evidence/derived_models.json`、核 DB（只读）
> 标记约定：`[实测]` 来自本轮/既有实测；`[推断]` 有明确依据但未直接测量；`[UNMEASURED]` 未测。

---

## 0. 器械自检（观测确实发生）

`env_snapshot.json.self_check` 显示 **`process_rows_observed == 11`**、**`kernel_pid_present == true`**，另有 `port_4096_owner_is_kernel == true`、`db_counts_positive == true` —— 本轮引用的进程/端口/DB 数字来自一次真实观测，不是纸面推算。WP4 脚本自身另运行 `--red`（反事实断言必须抛 `AssertionError`，已捕获）与 green（自检 8/8 通过），并经 F40 适配器 `PASS`（见 §10）。

---

## 1. 「0.9GB/subagent」纠偏（核心交付）

### 1.1 结论

**`0.9GB` 不是 in-process 核会话的边际常驻，而是一个独立 OS 进程（agent runtime）的量级。** 二者被混为一谈，导致 100-subagent 内存被高估约 **2 个数量级**（按 20MB 规划值 45×；按 central 上界 366×；按 central 下界可到数千倍）。

| 架构 | 0.9GB 的单位 | 本轮证据 | 判定 |
|---|---|---|---|
| A. process-per-agent（每 subagent 一个 OS 进程） | 一个**进程** | 3 个 `opencode` 进程 `[实测]`：WS **923.2 / 1063.9 / 1456.4 MB**，Private **1312.0 / 2078.6 / 2609.2 MB** | 0.9–1.5GB(WS) / 1.3–2.6GB(commit) 是**进程**脚印，且可能还含多会话 |
| B. in-process session（共享核，task 工具） | 一个**会话** | `[UNMEASURED]`；全局约束见 1.2 | 远低于 0.9GB；区间见 §3 |
| C. UI 侧每节点投影 | 一个**视图节点** | DOM 成本在本轮 2–5 节点量级不构成主因 | 与 0.9GB 无关 |

架构事实：本工程 **`opencode serve` 是唯一核启动方式**，subagent 是同一核进程内的 session（AGENTS §4.4；`task` 工具的 `general`/`GN-004` 不是独立进程）。因此默认架构是 B，**0.9GB 在 B 下不可能成立**。

### 1.2 可复算依据（全部可用 §10 命令复跑）

1. 核 Private 实测 **971.6 MB**，DB 内 **7634** 个 session `[实测]`。
   - 即使把**全部**核私有内存都算成会话状态，平均上限也只有 `971.6 / 7634 = 0.1273 MB/session` `[实测÷推导]`。
   - 注意口径：多数 session 是冷数据、不常驻，所以 0.127MB 是**全局平均上限**，不是热会话边际；它足以否定「in-process 每会话 0.9GB」。
2. `0.9GB × 8 = 7.37 GB`，是核 Private 的 **7.6 倍** → 共享核连 8 个 0.9GB 会话都放不下，与「核只有 0.97GB 且一直在跑」矛盾。
3. `0.9GB × 100 = 90 GB`，是核 Private 的 **94.9 倍**；而三进程模型下 100 个子代理需 **128.1–254.8 GB** `[推断]`（按进程 Private 1.3–2.6GB × 100）。16G 的 usable 约 14.3GB 除以中位 Private 2.08GB ≈ 6.9，**再扣核/UI 后更少**——远达不到 100。
4. 0.9GB 与「一个独立 `opencode` 进程」的实测区间重合（923–1456MB WS）；与「一个 in-process session」的推导区间（0.07–2.46MB，见 §3）相差 **366–12,700 倍**。
5. 辅助证据（不作为独立证明）：`max_children_per_parent = 72` `[实测]`。**假设** 72 个子会话同时常驻且各 0.9GB，则需 64.8GB，远超核 0.97GB；但该计数是历史行数、非并发数，因此只作旁证。

### 1.3 诚实限定

- 3 个 `opencode` 进程仅凭进程名**不能证明**是 subagent 宿主（也可能是其它支线的 serve 实例），也可能各自承载多会话；所以「0.9–1.5GB」只是一个**偏上限的进程脚印**，不是 per-subagent 常数。
- 纠偏的强度：**架构级量级矛盾成立（INFERRED-STRONG）**；in-process 精确边际仍 **UNMEASURED**，必须 R11 补测（§3.3）。

---

## 2. 公式评估与修正

原式：

```
N_self×2.6G + 1.0G核 + 0.06G桥 + H_hot×per_subagent + 1.0G余量 + 20%
```

| 项 | 评估 | 依据 / 修正 |
|---|---|---|
| `N_self×2.6G` | **口径含混、仅 dev 成立** | 2.6G 是 dev 栈估算（含 electron-vite node ~1.4G）。实测 Cherry 树 commit **1107.3MB**、WS **367.3MB**。2.6G 分别是它们的 **2.35× / 7.1×**。生产 UI 不应按 2.6G 计；dev 模式才需加 vite 进程。 |
| `1.0G核` | **仅 Private 口径成立** | 实测 Private **971.6MB**（≈1.0G，吻合）；WS **321.9MB**（1.0G 高估 3.1×）。 |
| `0.06G桥` | **Private 口径基本成立** | 实测 Private **76.5MB**（=0.075G，略高于 0.06G）；WS **5.4MB**（0.06G 高估 11×）。建议记 0.08G(Private)。 |
| `H_hot×per_subagent` | **按原写法无效（最关键错误）** | `per_subagent` 在 in-process 架构下应为 `m_session`（§3），不是 0.9GB。仅此一项就把可行性判断放大约 **366–12,700 倍**。 |
| `+1.0G余量 +20%` | **保守但重复计** | 固定 1.0G 已覆盖稳态漂移；再对固定基座乘 20% 等于重复预留。建议：20% 只乘会话相关项，或保留双计并承认 ~20% 过预算。 |
| 缺 `W_agent×m_agent` | **缺项** | 只有采用 process-per-agent 隔离层时才需要；100 目标必须不用进程模型。 |
| 缺 GPU/DB cache/SSE buffer | **已隐式覆盖** | GPU 在 Cherry 进程树内；DB page cache / SSE 在核进程内；不得再单列重复计。 |
| 最大方法学风险 | **WS 与 Private 混用** | 两个基座差 3.1×（核）/3.0×（UI）；混用会让结论无意义。必须在同一基座上做加总。 |

### 2.1 修正版公式（commit 基座；推荐用于 OOM）

```
C_usable = C_total − OS_FLOOR(2048MB)                     [推断]
C_fixed  = C_kernel + C_bridge   （共享一次计）            [实测]
PI_i     = (C_ui + H_hot,i × m_session) × 1.20            （单实例 4G 上限作用在 PI_i）
C_need   = Σ PI_i + C_fixed × 1.20 + HEADROOM(1024MB)
准入:  H_hot,i ≤ min( 4G/1.20 − C_ui,
                      (0.85·C_usable − HEADROOM − C_fixed·1.20)/(n_ui·1.20) − C_ui ) / m_session
```

- WS 版形状相同，但**只用于可用内存判断，不用于 OOM**。
- 实测基座：`C_ui=1107.3`、`C_kernel=971.6`、`C_bridge=76.5`（MB, commit）；固定开销 `(971.6+76.5)×1.2+1024 = 2281.7MB`。
- 20% 与 headroom 的口径已在 2.1 固定；报告所有表都用此式，可逐行复算。

---

## 3. `m_session`：UNMEASURED + 区间估计

### 3.1 状态

**`m_session = UNMEASURED`。本轮没有创建会话、没有起隔离核，不做伪造。**

### 3.2 区间估计（`[推断]`，可复算）

从核 DB 只读统计每个 session 的**序列化载荷**（`message.data + part.data` 的 `length`）：

| 指标 | 值 `[实测]` |
|---|---|
| 有载荷 session | 7063 / 7634 |
| 载荷总量 | 126.95 MB |
| 均值 | 18.4 KB |
| p50 / p90 / p95 / p99 | 3.1 / 24.2 / 65.5 / 314.9 KB |
| max | 4656.9 KB (4.55 MB) |

内存膨胀系数取 **3–8×**（JSON 解析对象、JS 字符串 UTF-16、事件/缓冲副本）`[推断]`：

- **典型热会话区间：0.071 – 2.46 MB**（p90×3 ～ p99×8）
- **重尾会话：≈36.4 MB**（max×8；长上下文/大工具输出的上界）
- 规划值建议取 **20 MB/热会话**（覆盖绝大多数、给重尾留余量）

不确定度：DB 载荷是**冷数据**，不等于常驻；3–8× 膨胀系数未标定；热会话的上下文装配/流式缓冲可能额外增加。**区间本身可能偏 2–4 倍**——但即使取 4× 上界，仍与 0.9GB 相差 **90 倍以上**，纠偏结论不受影响。

### 3.3 R11 测量方案（隔离核 + synthetic sessions）

| 项 | 内容 |
|---|---|
| 前置 | `avail≥6144MB`；独立 data dir + offset 端口（登记 `OFFSET_REGISTRY`）；器械自检（PID/端口 owner、DB count>0）；**人类批准**（起隔离核 = 重实例；不得重启共享核/桥） |
| S0 | 起隔离核，idle 30s，3 次采样 commit/WS 基线 |
| S1 | 用核 HTTP API 创建 N 个**同内容** synthetic session（目标 10 消息 × 2KB）；若 API 不能直接 append 合成 part，则把合成行**回放进隔离 DB 后再启动**（R11 决策，不碰共享 DB） |
| S2 | N = 0/1/10/50/100（预算允许加 200），同内容，3 reps，取 p50/p95 |
| S3 | `m_session = (commit_N − commit_0)/N`，commit 与 WS **分开报** |
| S4 | 红先证：反事实断言（`m<0` 或 `=0.9GB`）必须抛错；green 断言 `0<m`；两跑同时成立才判有效 |
| S5 | 只按自己记录的隔离核 PID 树清理；`finally` 清理；不按名/端口模糊杀 |
| 墙 | case ≤120s、whole ≤300s、step ≤30s、stall ≤30s；经 `test_entry_adapter.py`；>5min 需人类逐轮授权 |
| 回退 | API 无法合成且隔离核被拒 ⇒ `BLOCKED`，保留区间，**不得拿猜测冒充测量** |

---

## 4. H_hot 取值建议

依据修正公式（§2.1）与 `m_session` 规划值 20MB：

| 机器 | 默认 H_hot | 突发 | 4G 上限天花板 | 整机 FITS 天花板 | 说明 |
|---|---|---|---|---|---|
| 8G（1 UI） | **32** | **64**（仅当实测 m≤20MB） | 115 @20MB；63 @重尾36.4MB | **67** @20MB；**36** @重尾 | 默认 32 即使重尾也 FITS（32×36.4→5008MB/81%）；突发 64 在重尾下会 NO |
| 16G（2 UI） | **64 总（32/实例）** | **128 总** | 115/实例 @20MB；63/实例 @重尾 | 2×100 @20MB = 9739MB（FITS） | 3–4 个薄实例也可行（见 §5） |

> 默认值不是内存极限，而是给**事件面/CPU（未测）**、重尾会话、UI 交互留余量。内存天花板只用于准入硬上限，不作为默认目标。

---

## 5. 8G / 16G 判定表（含 4G/实例方案）

### 5.1 判定口径

`C_need` 按 §2.1；`usable = total − 2048MB`（OS floor，`[推断]`）；FITS ≤85% usable、TIGHT ≤100%、NO >100%。单元格 = `C_need / 判定`。

### 5.2 4G/实例上限怎么做

- **上限作用在 `PI_i = (C_ui + H_hot×m_session)×1.20`**（UI 侧实例 commit），共享核/桥在机器级只计一次。
- 4G 下会话预算 = `4096/1.20 − 1107.3 = 2306MB` → 20MB/会话时可容 **115** 热会话；重尾 36.4MB 时可容 **63**。
- **执行手段（由强到弱）**：
  1. **准入预算**（主手段）：spawn/激活前先算 `PI_i`，超 4096 直接拒绝，不发流；
  2. **20% 余量**已内建；
  3. **水位节流**：70% 告警 / 85% 暂停准入+hot→warm 降级 / 92% 硬停（§6）；
  4. V8 `--max-old-space-size` 只能限 renderer 堆，**不能限 GPU/native 总量**，只作辅助；
  5. **绝不杀用户会话**来满足上限——只拒绝新 spawn、降级后台投影。
- 8G：`shared 1.05G + 1 UI×4G = 5.05G < 6.14G usable`，留 ~1.1G；**2 个 UI 仅在每实例 ≤8 热时 TIGHT**（约 87%），不适合 100-subagent。
- 16G：`shared 1.05G + 2 UI×4G = 9.05G < 14.34G`；3 个薄 UI（32 热/实例）需 8.57G（FITS）；4 个（32 热）需 10.67G（FITS），但 4×64 热为 TIGHT。推荐 **2 个人工 UI**；另有测试需求时加 1–2 个薄/headless 实例（合计不超过 3–4 个）。

### 5.3 关键判定行（8G/16G，n_ui=1/2）

| 机器 | n_ui | H_hot/实例 | m=20MB | m=50MB |
|---|---|---|---|---|
| 8G | 1 | 32 | **4378 / FITS** | 5530 / TIGHT |
| 8G | 1 | 64 | **5146 / FITS** | 7450 / NO |
| 8G | 1 | 100 | 6010 / TIGHT | 9610 / NO |
| 8G | 2 | 8 | 5323 / TIGHT | 5899 / TIGHT |
| 8G | 2 | 16 | 5707 / TIGHT | 6859 / NO |
| 16G | 2 | 32 | **6475 / FITS** | 8779 / FITS |
| 16G | 2 | 64 | 8011 / FITS | 12619 / TIGHT |
| 16G | 2 | 100 | 9739 / FITS | 16939 / NO |
| 16G | 3 | 32 | 8572 / FITS | 12028 / FITS |
| 16G | 4 | 32 | 10669 / FITS | 15277 / NO |
| 16G | 4 | 64 | 13741 / TIGHT | 22957 / NO |

完整 **360 行**见 `evidence/wp4_memory_model.json.judgment_table`（8G/16G/32G实测 × n_ui 1–4 × H_hot 8–100 × m 2–100MB）；`evidence/judgment_matrix.md` 是 n_ui=1/2 的可读摘要（30 行）。

> 注意：表中的 `m=20MB` 是**规划值**；`m=2.46MB`（central 上界）时 8G 单实例可容纳 ~100 热且仍 FITS。真实值必须由 §3.3 测量后重算。

---

## 6. OOM 护栏

| 水位（commit） | 动作 |
|---|---|
| **70%** | 记录 + EC-6 L2 通知；开始统计 top 会话 |
| **85%** | **暂停准入**（不再 spawn/激活）；hot→warm 降级（LRU）；丢弃 cold 缓存；暂停后台投影 |
| **92%** | **硬停**：拒绝新 spawn、停非必要流式投影、向人类发 EC-7 L3；**保持当前视图存活**，不杀会话 |

> 水位基座 = 「单实例 4G cap」与「机器 usable（total−2G）」**先到者**；两者分别监控，不得只算其一。

- 采样：5s 单次采样（短周期、无长循环），同时读进程 commit/WS 与 OS avail；不得只看 avail。
- 机器级门沿用 AGENTS §4.15：`avail ≥6144MB` 才 spawn；测试装置单进程 RSS >1GB 停手。
- DB：1.24GB；WAL checkpoint + 有界 page cache，**不得整库常驻**。
- 降级优先序：cold 快照 → warm 事件缓存 → hot 订阅 → 新 spawn。**反序不可**（先杀 hot 会造成用户可见中断）。
- 故障域：单共享核 OOM = 全部实例受影响；因此准入上限与配额必须由**机器级控制器**执行，不能各实例自算。

---

## 7. 100 subagent 可行架构

### 7.1 结论

**100 resident 可行；100 同时流式在 16G + 实测 `m_session≤20MB` 下内存可行（9739MB，68% usable），但 CPU/事件面未测，不能据此宣称稳定；8G 建议 resident 100 + hot 32–64。1000 不在本轮。**

### 7.2 三面设计

| 面 | 设计 | 证据/口径 |
|---|---|---|
| 数据面 | **单共享核**，subagent = in-process session；**禁止 process-per-agent**（100×1.3–2.6GB = 128–255GB `[推断]`） | 实测进程范围 + §1 |
| 控制面 | 机器级**准入控制器**：全局 `H_max`、每父配额 `ceil(H_max/4)`、队列深度 `≤2×H_max`、排队超时、公平轮转（跨父/跨实例） | `[推断]` 设计，需 R11 实现 |
| 事件面 | 桥**单上游订阅**；服务端按 hot 集合过滤；renderer 只收 **rAF 合并帧（≤60/s）**，不按事件渲染 | `[推断]`；R10 已证 P4 mirror 唤醒有效 |

### 7.3 薄投影 + LOD

| 层 | 内容 | 规模 |
|---|---|---|
| **L0 聚合** | 全部 100 节点压成 1–8 个聚合块（状态计数/阶段） | 常驻 |
| **L1 分组** | 集群/层级分组 | 折叠默认 |
| **L2 节点** | 仅**可见切片**渲染单节点 | DOM 上限 **160** |
| **L3 详情** | 当前选中 1 个节点的事件列表 | 单节点 |

薄投影 = 只维护 `parent→children` 聚合视图模型（计数/阶段/最后事件 ts），**不为每个 subagent 建完整组件树**；节点详情按需 hydrate。

### 7.4 hot / warm / cold

| 层 | 状态 | 内存 | 事件 |
|---|---|---|---|
| **hot** | 流式中/最近活跃；订阅 | `H_hot × m_session` | 实时（合并后） |
| **warm** | 最近活跃但未订阅；元数据 + 最近 N=20 事件 | ~0.5–2MB/个 `[推断]` | 周期性摘要 |
| **cold** | 仅 DB 行；按需 hydrate | 0（DB 已存 7634 会话/1.24GB） | 无 |

降级：按最后事件 LRU；85% 水位批量 hot→warm；重新选中节点时 warm/cold→hot（需准入通过）。

### 7.5 规模与事件率模型（synthetic/replay，不跑 live）

- 假设每活跃 subagent **2–10 事件/s** `[推断]` → 100 active = **200–1000 事件/s**；renderer 合并后仍 **≤60 次视图更新/s**。
- 队列：有界 **2 帧**；溢出时降级为「聚合失效」（只更新计数），不逐节点补帧。
- 内存：8G 默认 32 hot ≈ 640MB + 68 warm ≈ 68MB；16G 100 hot@20MB = 2GB；100 × 重尾 36.4MB = 3.64GB（16G 可容、8G 不可）。
- **CPU/事件处理成本未测** `[UNMEASURED]`，因此 H_hot 默认值保留余量，不按内存极限设。

| active subagents | 事件/s（2–10/个）`[推断]` | renderer 更新/s（合并） | 队列上限 | hot 内存 @20MB `[推断]` |
|---|---|---|---|---|
| 8 | 16–80 | ≤60 | 2 帧 | 160 MB |
| 32 | 64–320 | ≤60 | 2 帧 | 640 MB |
| 64 | 128–640 | ≤60 | 2 帧 | 1280 MB |
| 100 | 200–1000 | ≤60 | 2 帧 | 2000 MB |

> 这些是**离线模型值**，不是 live 结果；R11 用 replay 校准事件率与队列深度前，不得据此宣称 100 live 达标。

### 7.6 验证计划（R11）

1. **synthetic/replay**：把 100 路会话事件流回放进投影层，测 commit 增长、队列深度、帧预算、丢弃率；
2. **红先证**：故意让 101 路超准入 → 必须拒绝且不泄漏内存；器械自检（事件计数>0、DOM 锚点>0）；
3. **真 100 live**：仅在人类批准 + 资源计划（16G+、avail≥8G）下执行；否则标 `BLOCKED`。

---

## 8. 诚实边界（可定 / 必须 R11 补）

**本轮可定（证据充分）**
- 0.9GB 不是 in-process 会话边际：量级矛盾成立（§1）。
- 原公式存在基座混用与 `per_subagent` 单位错误；修正式与实测基座自洽（§2）。
- 8G/16G 的数量级判定：8G 单 UI + 32–64 hot；16G 双 UI + 32–64/实例（§5）。
- 100 subagent 必须走 in-process + 薄投影 + hot/warm/cold + 准入；进程模型不可行（§7）。

**当前不可判定（不得写成绿/红）**
- `m_session` 精确值（`UNMEASURED`；区间为推断）。
- CPU/事件处理吞吐、桥单上游在多路下的实际队列与公平性。
- 4G 上限的执行效力（需实现后 live 验证）。
- `OS_FLOOR=2048MB` 与生产 UI 基座（本轮 UI 为 dev 构建；生产可能更低）。
- 100 同时流式的真实稳定性（需 live 批准）。

**口径红线**
- 不得把 `[推断]` 写成 `[实测]`；不得把 `TIGHT/NO` 写成 `FITS`；不得在 `m_session` 未测时宣称「100 hot 一定成立」。

---

## 9. 结论摘要（给 R11）

1. **0.9GB 是进程脚印，不是会话边际**；in-process 会话按 central 区间 0.07–2.46MB 估，100 个约 **7–246MB**；即使按保守规划值 20MB，也只约 **2GB**（不是 90GB）。
2. **原公式不能直接用**：`2.6G/实例` 只适用于 dev；`1.0G核/0.06G桥` 是 Private 口径；`per_subagent` 必须换成 `m_session`；20% 与 1G 余量重复。
3. **8G**：1 个 UI 实例 + 共享核；H_hot 默认 32、突发 64（m≤20MB）；4G/实例可行。**16G**：2 个 UI 实例（32/实例）或 3–4 个薄实例；100 hot@20MB = 9.7GB（FITS）。
4. **100 subagent**：单核 in-process + 薄投影/LOD + hot/warm/cold + 机器级准入 + rAF 合并；进程模型不可行，1000 不做。
5. **必须 R11 补测**：`m_session`（隔离核 + synthetic，F40 + 红先证）、事件面 CPU、4G 上限执行效力、生产 UI 基座。

---

## 10. 复算命令 / 证据

```powershell
# green（写 evidence/wp4_memory_model.json + judgment_matrix.md）
python test_reports/f34/r10_1/wp4/scripts/wp4_memory_analysis.py

# red-first（必须 AssertionError，退出码 1）
python test_reports/f34/r10_1/wp4/scripts/wp4_memory_analysis.py --red

# F40 唯一入口（每案 ≤120s / 整轮 ≤120s）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f34/r10_1/wp4/scripts/wp4_memory_analysis.py `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f34/r10_1/wp4/evidence/f40_adapter
```

- 实测与推断分离：JSON 每节带 `evidence` 字段；表格中 `[实测]/[推断]` 已标注。
- **元纪律（leaf）**：本报告与判定表是 WP4 自建指标；已做**不同实现的算术交叉核对**（`evidence/crosscheck_powershell.txt`，PowerShell vs Python，3 行判定 + 94.9× 逐字一致），但这**不等于独立盲审**。独立盲复算请求交给组 lead / GN-004（独立实现重算、不预告知结论）；未获独立复核前，本报告等级 = **WP4 自证 + 可复算**，不越级宣称治理层闭合。
- 未改产品代码 / 核 / `public/` / 根 AGENTS；未起实例、未重启核桥、未做 live。
- 器械自检引用：`env_snapshot.json.self_check.process_rows_observed == 11`、`kernel_pid_present == true`。

证据索引见 `evidence_index.md`。
