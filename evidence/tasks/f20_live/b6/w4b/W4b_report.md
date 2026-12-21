---
timestamp: "2026-10-10 02:10:00"
issue_id: "模块0-20261010-03"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/delegationAbort.ts"
  - "d:/eureka_agent/test_reports/f20_live/b6/w4b/w4b_sse_watch.py"
  - "d:/eureka_agent/test_reports/f20_live/b6/w4b/w4b_idle_probe.py"
  - "d:/eureka_agent/test_reports/f20_live/b6/w4b/w4b_busypoll.py"
  - "d:/eureka_agent/test_reports/f20_live/b6/w4b/w4b_d2_matched.py"
affected_modules: ["模块0", "模块8"]
---

# F20 W4b 诊断报告 —— ④ O11(i) / ⑤ matched≥2 / 环境漂移

> 支线：F20 · W4b 诊断。显式调用 `popper-sword-coding`（观测层先于判定层 · 器械自检 · 红先证）。
> 上承：`W4_report.md` §7 残余 1~3 + F20 note §7.28。

## 结论先行（TL;DR）

1. **D1 ④ O11(i) = 「mirror 被消费**（tap 收 `session.status` 事件）**+ ready + 走快路径」但无收益**——**新定因**：child subagent 的 abort **不产生被消费的 `session.status{idle}` 事件**（主进程插桩实证：消费到的 `evt` **全部 `busy`**，零 idle）；mirror 的 busy 集**只能靠 seed（coalesced HTTP `/session/status`）刷新**才能去掉已中止子 ⇒ **证据通道 HTTP 未被消除、仅被搬移** ⇒ ④b-2 不在 mirror 覆盖段，**④ 无净收益**。④b-2 由「核 abort→busy 表移除子」的传播延迟主导（run3：子会话 rel **+1.54s** 才离表）。
2. **D2 ⑤ matched≥2 = live 当前不可判定**：标准 2-child 停止场景**每子每回合恰 1 块（matched=1）**；合成同子第 2 块（注入）下 batch vs serial 同子两块翻转间隔 **0.342s vs 0.373s（Δ0.03s，噪声内）**，且二块恒处**不同 store event**（0.34s 相隔）⇒ 疑非经同一 `handleSubagentTerminal`。**附带发现（潜在 ⑤ 杠杆，未在 W2/W3 覆盖）**：`delegationAbort.ts:193-210` 兜底路径存在与 W3 同型的**逐块 `await persistDelegationBlockFields` 串行化**。
3. **D3 环境漂移 = 冷启动/冷缓存主导**：重启后冷态 t_conv **2.23/2.64/2.81s**；暖机（背靠背）回落 **1.82/1.65s**（<2s，≈W0 1.96）⇒ **漂移非停止链代码**；**W4 的 G1 绝对红疑为冷态伪影**；⑤（product_flip/block_interval）稳定 ~0.3-0.4 非漂移源 ⇒ **停止链相对量须同窗 A/B 判，绝对基线随环境浮动**。
4. 器械自检 + 红先证全成立（见 §4）。产物 SHA256 见 §6。

---

## 1. D1 —— ④ O11(i) 为何无收益

### 1.1 方法（popper-sword：观测层先于判定层）

- **通道 B 非侵入观测**：桥 `/api/event` 被动观测器（`w4b_sse_watch.py`，epoch-ms）+ busy 表轮询器（`w4b_busypoll.py`）与真实停止场景（`w6_p1p2_b63L.py`）**同窗**运行。
- **受控对照**：`w4b_idle_probe.py`——建会话 → 令 busy → 桥 `/api/session/:id/interrupt`（= 核 abort）→ 观测 idle。
- **主进程插桩（F20 写面，log-only）**：`EurekaAgentService.ts` 加 `F20-MIRROR-DIAG {seed|evt|probe}` 诊断行（mirror 首次具备可观测性）。

### 1.2 实证（主进程插桩，run3 = `w6L_20261010_015736`）

| 观测项 | 结果 |
|---|---|
| **tap 是否消费 `session.status`** | ✅ 消费到多条 `evt`（parent + children） |
| **消费到的 status 分布** | **全部 `busy`（`busy:true`）；ZERO `idle`** |
| **mirror 是否 ready** | ✅（多次 `seed` n=2/n=4 基线） |
| **probe 是否走快路径** | ✅ `branch:'fast'`，`result:false`（idle）@ rel **+2.0s** |
| **busy 表何时移除子** | seed `n:0, busy:[]` @ rel **+1.45s**（= 核表空） |

**SSE 观测（run3，779 行）**：`session.status` × 6，**全 `busy`，零 `idle`**。
**busy 表（run3）**：rel +1.54s 起 `all=[]`（子全部离表）。
**对照（受控最小实验）**：**root 会话**直接 abort ⇒ `session.status{idle}` @ **+0.56s 必发**（核原生 `SessionRunState.cancel → status.set(idle)` 触发）。**差异在 child subagent**。

### 1.3 新定因

mirror 的设计前提（W2 §残余-② 列「abort 场景 `session.status{idle}` **必达 cherry**（静态强支持、live 未验）」）**被 live 证伪**：child subagent 的 abort **不产生被消费的 idle 事件**。

- mirror 的 `absent ⇒ idle` 判定**只能靠 seed（coalesced HTTP）刷新快照**才能反映 abort 后的核表（seed `n:0` @ +1.45s）；
- ⇒ 快路径虽被采用，但**去掉的 HTTP 又在 seed 处出现** ⇒ **证据通道 HTTP 未消除、仅搬移** ⇒ ④ 无净收益；
- ⇒ **④b-2 由「核 abort→busy 表移除子」的传播延迟主导**（rel +1.45~1.54s），非 cherry 侧 coalesced HTTP 轮次 ⇒ **O11(i) 源替换不覆盖该段**。

> 【处置】按任务「mirror 被消费但 ④ 无收益 ⇒ ④b-2 不在 mirror 覆盖段，给出新定因」分支：**本件不给代码修复**（无 F20 侧事件源可补；mirror 行为正确、非有害）。**呈人类可选**：`EUREKA_STOP_BUSY_PUSH` 保持默认（中性）或置 off（回退 coalesced，语义等价）。

---

## 2. D2 —— ⑤ matched≥2 场景

### 2.1 标准场景 matched=1

`w4b_d2_matched.py` `byChild`：2 子各 **1 块**（`n_block_term_flips=2`，跨 run 一致）⇒ 标准停止场景**无同子多块**。

### 2.2 合成 matched≥2（注入同子第 2 块）

| 臂 | t_conv | 同子两块终态翻转事件（pnow） | 间隔 span |
|---|---|---|---|
| **batch**（默认） | 3.065s | 儿A 真块 @32270 / 儿A dup @32612 | **0.342s** |
| **serial**（`__f20_term_serial=true`） | 2.122s | 儿A 真块 @31800 / 儿A dup @32173 | **0.373s** |

- **Δ(batch−serial) = 0.03s（噪声内）⇒ 无显著端到端差**。
- **关键**：dup 块在**两臂均处独立 store event**（真块后 ~0.34s）⇒ **未经同一 `handleSubagentTerminal` 受理**（否则 batch 应同 tick ⇒ span≈0）。疑由**兜底路径**逐块写入。

### 2.3 附带发现（潜在 ⑤ 杠杆）

`delegationAbort.ts:193-210`（C1-2 兜底 writeAbortTerminal）**逐块 `updateOneBlock` + `await persistDelegationBlockFields`**——**与 W3 修复前的 `subagentTerminal.ts` 同型串行化**。若 live 停止的块翻转由该兜底路径驱动（或与之共享），则 **W3 仅改 C2 帧 handler 不足以消除 ⑤ 串行**——与 W4「⑤ ≈ −0.05s」一致。**登记为重开协调点候选（F20 自有资产）**。

### 2.4 判定

**matched≥2 的 live 真实收益 = 当前不可判定**（合成构造未能隔离 W3 loop 串行化；自然同子多块——F19 R2 登记的 e6c「跨 message/topic 重复呈现」形态——在单次 ≤5min 预算内不可稳定构造）。W3 batch 的**结构性**收益已由通道 A（`subagentTerminal.serialization` 单元：batch dispatch=2 vs serial dispatch=1）承载。

---

## 3. D3 —— 环境漂移特征化

| 时点 / 状态 | t_conv（校准口径） | 备注 |
|---|---|---|
| W0（23:47，**长跑温态**·旧码） | p50 **1.962** | 历史基线 |
| 重启后**冷态**（00:55 / 00:58 / 01:57） | **2.806 / 2.233 / 2.642** | 每重启后首批 |
| **暖机**（02:00 / 02:01，背靠背） | **1.821 / 1.646** | 收敛 ≈W0 |

- ⑤（`product_flip_from_c2` / `block_interval_s`）**稳定 ~0.3-0.4s，与冷/暖无关** ⇒ **非漂移源**。
- ⇒ **drift 成分 = 冷启动/冷缓存**（重启后内核/桥连接池 + provider/LLM 缓存冷态）主导 front 段膨胀；**非停止链代码增长**。
- ⇒ **判据纪律**：停止链相对量（新码 vs 回退）**须同窗同温 A/B**；绝对基线随环境浮动。**W4 的 G1 绝对红（p50 2.83）疑为重启后冷态伪影**——暖态 t_conv 已落 **<2s**。

---

## 4. 器械自检（观测动作发生性）+ 红先证

| 项 | 证据 |
|---|---|
| 主进程插桩观测发生 | `F20-MIRROR-DIAG` `evt`/`seed`/`probe` 行在场（26+ 行 @ run3） |
| SSE 观测发生 | watcher `_connected` + 779 event（run3）/ 508（run1） |
| busy 表观测发生 | busypoll 记录 rel −48.7~+1.5 子表成员变化 |
| 注入器械自检 | `inject.count_after=2`（matched≥2 确实成立） |
| 窗口/进程 I7 | b63L `i7_process` PASS（renderer/cdp/core/bridge owner + health 200） |
| 判据非恒真（红先证） | D2 span 两臂均 >0（非恒零）；D1 idle 判据在 root 对照**能红**（+0.56s 命中）而 child 场景**为红（零 idle）** |

**器械假红排查**：run1/run2 的 SSE watcher 事件数不一致（508 vs 160）——已用**主进程插桩**为权威证据源交叉对齐（插桩独立于 watcher，结论一致：零 idle），排除 watcher 采样缺陷导致的假红。

---

## 5. 未闭合 / 残余（显式）

1. **D2 live matched≥2 当前不可判定**（合成不可靠；自然形态待专门构造——重开/嵌套视图）。
2. **⑤ 兜底路径 `delegationAbort.ts:193-210` 串行化未修**（潜在杠杆，属 F20 自有资产；是否与 C2 帧路径叠加驱动 live 翻转待证）。
3. **主进程插桩保留**（`F20-MIRROR-DIAG`，log-only，SHA 见 §6）——**保留为 mirror 永久可观测性**（mirror 此前零日志）；如需降噪（info→debug）须一次受控重启。
4. **`w6_p1p2_b63L.py` 的 `c2_frames_eq_children=False`**：重启后 dev stdout 落点变化致 `parse_frames` 读空（**探针资产缺陷，非产品**）；D1/D3 结论不依赖该帧解析（用 watcher + 插桩）。
5. **环境共享面事件**：本批因改产品代码（主进程）执行 **1 次受控单栈重启**（核 4096 + 桥 8770 随之复位；执行时无活跃他路 offset 实例）；末态 = 默认（新码含插桩）env，五口全 up。

---

## 6. 产物 + SHA256

| 产物 | 路径 | SHA256 |
|---|---|---|
| 主进程（含插桩，改后） | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | `5A6206F68E775D22DD9A59887863F8220874BA859A89736DAC84E19ACF7E3816` |
| 主进程（改前快照） | `b6/w4b/EurekaAgentService.ts.presnap` | `63B8BB369F28EF33EE72329A40DDE3B3AC3CA56B8B4C16BAA9449BA5EC38E5D9` |
| SSE 观测器 | `b6/w4b/w4b_sse_watch.py` | `7DE8DA653F1C83B4EC67AA5894C0748EBC9150D8A3E67ADB3C43C48E2183726A` |
| idle 受控对照 | `b6/w4b/w4b_idle_probe.py` | `212B0313C8B0734D3F3351567C6984F20BE27DC52F89B0C27DB94A83188C8F12` |
| busy 表轮询器 | `b6/w4b/w4b_busypoll.py` | `BBCF203A7CFA54DAEBDFE5EAAC823FEEB8354806FCB40E09F4062C4D3587BCAF` |
| D2 matched≥2 探针 | `b6/w4b/w4b_d2_matched.py` | `AD2EFD9F3EB46BA1AC149C860B2C0D6B38499A25919F55B219A0BBCDD1099922` |
| SSE 证据 run3 | `b6/w4b/w4b_sse_run3.jsonl` | `AA41E60A009B2AA5E67FCF94F3B407DE78D951FDAC1C1F225B0FEFC268C8D017` |
| busy 证据 run3 | `b6/w4b/w4b_busypoll_run3.jsonl` | `149B872129E6F7ACBA4E715F4969B97249878B3C062219F924288024C4D8D1A1` |
| D2 batch 轮 | `wave/w4b_d2_batch_20261010_020234.json` | `63B705DCD489CB25FE495CFF80CAC4653836EC215865FF03F9FB1F5680BBD9D3` |
| D2 serial 轮 | `wave/w4b_d2_serial_20261010_020320.json` | `A7449AA19AC3B84F19BCB9A3A59BE327AB40EFA72CC90F3DE0EADB9D5C98EA7B` |
| 主进程诊断日志 | `test_reports/w4b_startdev2.log`（`F20-MIRROR-DIAG`） | — |

**tsgo**：`typecheck:node` EXIT 0（含插桩）。

---

## 7. 三段交接

- **(1) 工程过程**：读 note §7.27/§7.28 + W4 报告 + W2/W3 变更档 → 静态勘察（mirror/GES/桥/核 abort 链）→ 通道 B 观测（run1/run2）+ 受控对照 → 主进程插桩 + 受控单栈重启 → run3（插桩权威证据）→ D2 合成 matched≥2（batch/serial）→ D3 暖机复跑 → tsgo → 报告。
- **(2) 交接状态**：**D1 = 已闭合**（新定因，无代码修复）；**D2 = 未闭合（live 当前不可判定）**+ 附带发现登记；**D3 = 已闭合**（冷启动主导判定）。
- **(3) 最终结果**：本报告 + §6 产物；主进程插桩保留（SHA 见上）；环境末态五口全 up。
