---
timestamp: "2026-10-10 02:25:00"
issue_id: "模块0-20261010-04"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/f20_live/b6/w4c/w4c_census.py"
  - "d:/eureka_agent/test_reports/f20_live/b6/w4c/w4c_probe_abort.py"
  - "d:/eureka_agent/test_reports/f20_live/b6/w4c/w4c_probe_delay.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_kernel_adapter.py"
affected_modules: ["模块0", "模块8"]
---

# F20 W4c 定向补救④ —— 核事件普查：子「离开 busy」是否为可订阅信号

> 支线：F20 · W4c 定向补救④。显式调用 `popper-sword-coding`（观测层先于判定层 · 器械自检 · 红先证）。
> 上承：`w4b/W4b_report.md` §1（D1 定因「子 abort 不发 idle」）+ F20 note §7.29/§7.30。

## 结论先行（TL;DR）

1. **④ 的 W4b 定因（「子会话 abort 不发 `session.status{idle}`」）被证伪。** 直连核 `:4096/event` 普查（2 次 child 场景 + 2 次 root 对照）实证：**子会话 abort 级联时，核**在「离开 busy 表」时刻**准时发射 `session.status{idle}` + `session.idle`**（与 root 行为一致）。**存在可订阅的「子离开 busy」信号。**
2. **真正的瓶颈 = 桥→GES→mirror 的端到端投递时延**（非核、非 F20 mirror 逻辑）。cherry mirror 插桩日志（`F20-MIRROR-DIAG evt`）实证：**mirror 确实消费到子会话 idle 事件，但典型滞后 +11.5 ~ +13.8s**（同一 run 内 busy 事件滞后仅 −3.5~+0.5s）。原因 = 桥 SSE 透传在 **delta 洪峰下把终态帧排在 delta 积压之后**（`_DroppingQueue` + 共享 event loop），终态投递被拖到窗口之外。⇒ O11(i)「源替换」在此时延下无法产生收益（coalesced HTTP seed ~0.7s 反而更快）。
3. **判定 = 非 F20 写面缺口**：mirror 已正确消费该信号（无需扩展消费源）；缺口在**桥（U0 核适配层）事件投递面** ⇒ **属 F21/核适配层域，登记为跨支线协同候选，不自行改他线。** 本件**无 F20 产品代码改动**（改动产品代码为零改动，故无变更档/开关）。
4. 器械自检 + 红先证全成立（§4）；产物 SHA256 见 §6。

---

## 1. 事件普查（核心）

### 1.1 方法（popper-sword：观测层先于判定层）

- **观测面**：**直连核 `GET :4096/event` 原始 SSE**（绕桥 coalesce / 过滤）+ **核 `/session/status` busy 表轮询**（150ms）；另**并行**接桥 `:8770/api/event` 对照（`w4c_census.py`，epoch-ms + 双流 src 标注）。
- **场景驱动**：经桥 create / prompt / interrupt（复用真实路径）；观测**直连核**排除桥变量。
- **场景**：child = 父会话用 task 工具拉起 `subagent_type='eureka', background=true` 的子代理（子跑 `sleep 240`）→ 等父+子 busy → abort 父；root = 单会话直接 `sleep 240` → abort 自身（**正对照**）。
- **核事件命名注意**：核 `/event` 为 V1 命名（`message.part.delta` / `message.part.updated` / `message.updated` / `session.status` / `session.idle`）；桥将其**语义映射**为 `session.next.*`（`u0_kernel_adapter._map_v1_event`）。`session.status`/`session.idle` 桥侧**不改名**。

### 1.2 判据红线（子离开 busy 信号能否红）

| 判据 | 定义 | 结果 |
|---|---|---|
| **正对照（能红）** | root 会话 abort ⇒ 必发 `session.status{idle}`+`session.idle`，且与 busy 表移除同刻 | ✅ 命中（`w4c_root_20261010_021011`：idle @ rel+9.49，busy 表空 @ rel+9.49，**0.00s 对齐**） |
| **目标（child）** | 子离开 busy 时刻前后是否有可订阅事件 | ✅ 命中（`session.status{idle}`+`session.idle` 准时到达） |

⇒ 判据**非恒真**（root 命中证明器械有区分力），child 场景**非零命中**。

### 1.3 child 场景实证（`w4c_child_20261010_021047`，2 子）

**核事件直方图（全事件类型，直连核）**：

| 事件类型 | 计数 |
|---|---|
| message.part.delta | 799 |
| message.part.updated | 33 |
| message.updated | 18 |
| **session.status** | **15**（含 idle） |
| session.updated | 12 |
| **session.idle** | **6** |
| session.diff | 5 |
| session.created | 3 |
| session.error | 2 |
| server.connected / server.heartbeat | 1 / 1 |

**时序对齐（rel = 观测起点；click/abort 于 rel≈9.9s）**：

```
kernel session.status/idle:
  rel+9.93  parent   ses_ede23a4a6  status=idle   ← abort 生效
  rel+9.93  parent                  session.idle
  rel+11.78 child   ses_ede239621   status=idle   ← 子离开 busy
  rel+11.78 child   ses_ede239621   session.idle
  rel+11.78 child   ses_ede2393ab   status=idle
  rel+11.78 child   ses_ede2393ab   session.idle
busy 表（核 /session/status）:
  rel+8.83  [parent, child1, child2]
  rel+10.04 [child1, child2]        ← parent 离表（与 parent idle 差 0.11s）
  rel+11.78 []                      ← 子离表（与 child idle **同刻 0.00s**）
```

**⇒ 结论：子会话「离开 busy 表」时刻，核**准时发射** `session.status{idle}` + `session.idle`（两者同时发，见核源码 `session/status.ts:39-48`）。**存在可订阅信号。**

### 1.4 桥 vs 核 对照（同 run 双流，`w4c_child_20261010_021128` + root 双跑）

| 流 | `session.status` 计数 | idle | 说明 |
|---|---|---|---|
| **核直连** | 15（8 busy + 6 idle + 1 dup busy） | ✅ 6 | 准时 |
| **桥 `:8770/api/event`** | 8（全 busy） | ❌ 窗口内 0 | idle 未在观测窗内到达 |

**LLM-free 定点对照（`w4c_probe_abort.py`）**：对「从未 prompt 的会话」abort（`SessionRunState.cancel` 无 runner 分支 ⇒ 直接 `status.set(idle)`）——**桥 0.2s 内即转发 idle**（2 条 `session.status{idle}`）。⇒ 桥**并非丢弃** idle；**仅在有 delta 洪峰时把终态帧投递推迟**（积压）。

### 1.5 端到端时延实证（cherry mirror 插桩，决定性）

对当前 dev 主进程（含 W4b 保留的 `F20-MIRROR-DIAG` 插桩）日志解析：

| 观测 | kernel idle 时刻 | mirror 消费 idle 时刻 | 滞后 |
|---|---|---|---|
| child `J0coj80F` | 02:11:38.968 | 02:11:50.491 | **+11.52s** |
| child `EekKVBeB` | 02:11:38.968 | 02:11:50.550 | **+11.58s** |
| parent `th0E4kem` | 02:11:39.104 | 02:11:52.461 | **+13.36s** |
| （同 run 的 busy 事件） | — | — | −3.5 ~ +0.5s（及时） |

**⇒ cherry mirror 确实消费到子会话 idle（W4b「零 idle」为该 run 特有，非普遍）：busy 及时、idle 被 delta 积压拖后 ~11–14s，远超停止确认窗（`STOP_CONFIRM` 50ms×40=2000ms / mirror `MAX_AGE=1200ms`）⇒ mirror 用不上 push，回退 coalesced seed（~0.7s，反而更快）。**

---

## 2. 修复方案（F20 写面处置）

- **方案 = 无 F20 产品代码改动**。理由：mirror 的消费源 `applyKernelBusyMirrorEvent` **已正确消费 `session.status`（busy/idle 皆认）**；核**已发射**子 idle；缺口在**桥→GES→mirror 的投递时延**（`modules/模块0_核适配层/`，U0 共享核适配面）。在 F20 侧改 mirror 无从增益（信号已到、只是太晚；提高 `MAX_AGE` 也无助——push 比 seed 更慢）。
- **替代方案（否决）**：① 让 mirror 改认 `session.idle`——等价（核二者同发，桥同映射）；② F20 侧自行轮询核——即 coalesced 现状，非法新写面且无增益。
- **风险**：无（零改动）。
- **跨支线处置**：桥事件投递时延属**共享核适配面**（§4.15 共享面）⇒ 登记**「须唤起 F21/核适配层协同」候选**，由主线程走 `cross-branch-coordination`；本件不自行改他线。

---

## 3. 实现步骤

- [x] 静态勘察：核 `session/status.ts`（`set(idle)` 双发 Status+Idle、删表项）、`run-state.ts`（`cancel`/`onIdle`）、`processor.ts`（`halt`→`set(idle)`）、`tool/task.ts`（`ops.cancel(child)`）、桥 `_map_v1_event`/`_DroppingQueue`。
- [x] 观测器械：`w4c_census.py`（核+桥双流 + busy 轮询）；`w4c_probe_abort.py`（LLM-free 定点）；`w4c_probe_delay.py`（raw socket 时延）。
- [x] 正对照（root）+ 目标（child）×2 跑；桥/核对照；mirror 插桩日志时延解析。
- [x] 收尾：abort 残留会话；确认核 busy 表空；无残留进程。

---

## 4. 预期效果 / 验证方式

- **验证方式**：核直连 SSE 与 busy 表**同刻对齐**（0.00–0.11s）；mirror 插桩 `t` 字段与核 idle epoch 之差（+11.5~+13.8s）；LLM-free 对照桥 0.2s 转发。
- **回滚方案**：无代码改动，无需回滚。

---

## 5. 器械自检（观测动作发生性）+ 红先证

| 项 | 证据 |
|---|---|
| 核 SSE 建连发生 | `_sse_connected`（kernel）在场；`GET :4096/event` 200 + `server.connected` |
| 桥 SSE 建连发生 | `_sse_connected`（bridge）在场 |
| busy 表观测发生 | 轮询计数 >0；记录 rel 全表变化（`w4c_*_*.summary.json` `n_busy_polls`） |
| 会话/子代理命中 | `children_all`/`busy_kids` 非空（子代理确被拉起，`sleep 240` 不中途完成） |
| mirror 插桩观测发生 | `F20-MIRROR-DIAG evt` 260 条（tail），含 child sid idle |
| **红先证（判据非恒真）** | root 正对照 idle 命中（@+9.49 与 busy 同刻）；child 命中；桥无 delta 时命中、有 delta 时滞后 ⇒ 判据有区分力 |
| **器械假红排查** | 桥「无 idle」纯因**投递滞后**（非丢弃）——由 LLM-free 对照（桥 0.2s 转发）+ mirror 日志（最终消费到）双重排除 |

---

## 6. 产物 + SHA256

| 产物 | 路径 | SHA256 |
|---|---|---|
| 普查探针（核+桥双流） | `b6/w4c/w4c_census.py` | `595915C50836FABD87EDE72A88D4A168F2857E1DB6A20D9F4600D7EA1E768C0F` |
| LLM-free 定点对照 | `b6/w4c/w4c_probe_abort.py` | `876B8CD7FF087AB20F366335C166ED036656CACD5A3716963A2E595280B5F1E1` |
| 时延 raw socket 探针 | `b6/w4c/w4c_probe_delay.py` | `90C9BD0CD131726BFFF441823FD7C61ED19ACC79C24BF83161FAB4F8C3951CB8` |
| child run1 证据（2 子，核+busy） | `b6/w4c/w4c_child_20261010_021047.jsonl` | `08876BF45A63321B2E846EF4EE8F067C7D13250A997EB1F45D3B0BA4229F3171` |
| child run2 证据（核+桥双流） | `b6/w4c/w4c_child_20261010_021128.jsonl` | `FC3923E7B2A5EF4B2FDB87E777BB2237BA742A06B0D8D21303EA7A1A26585605` |
| root 正对照 run1（核） | `b6/w4c/w4c_root_20261010_021011.jsonl` | `D05DCDE835D493D7B7F202781762EBC51042C7B126115EDD62136E773D47B0A4` |
| root 正对照 run2（核+桥） | `b6/w4c/w4c_root_20261010_021234.jsonl` | `3F731301C51A916355CF4E23928A0292F7E02B035DECA0CBFE47F958493EDD62` |
| mirror 日志时延解析 | `b6/w4c/_scan_lag.py` | `AF5A7F34C55D9AC4E78530DB5EFCDEA0C1708406C996483EE501C23A7ED5919F` |

**tsgo**：本件无产品代码改动，未触发 typecheck。

---

## 7. 未闭合 / 残余

1. **桥终态帧投递时延根因未定到代码行**（`_DroppingQueue` 终态排在 delta 之后、或共享 event loop 饱和、或 GES 侧缓冲）——**属桥/U0（F21 域）**；本件只到「现象 + 时延量级」层，交 F21/核适配层协同定位。
2. **W4b run3 「busy 表空而流继续」异常未在 W4c 复现**（W4c 各跑 busy 与核 idle 均对齐）——疑 run3 探针/桥瞬时态；不影响本件结论。
3. **mirror 插桩保留**（`F20-MIRROR-DIAG` info，W4b 遗留）待收口降级。
4. 场景子代理为 `subagent_type='eureka', background=true`；非 background / 前台 task 路径未单独普查（本件核 idle 机制同源，风险低，登记为残余）。

## 8. 三段交接

- **(1) 工程过程**：读 W4b 报告 + F20 note §7.29/§7.30 → 静态勘察核 status/run-state/processor/task + 桥 adapter → 建核+桥双流普查器械 → root 正对照 ×2 + child 目标 ×2 → LLM-free 定点对照 → 时延 raw socket 探针 → mirror 插桩日志时延解析 → 收尾。
- **(2) 交接状态**：**事件普查 = 已闭合**（子 idle 存在，准时；W4b 前提证伪）；**投递时延定位 = 已闭合（量级）**；**根因代码行 = 未闭合（属 F21/U0，登记协同候选）**。
- **(3) 最终结果**：本报告 + §6 产物；无 F20 产品代码改动；核 busy 表已清空，无残留进程。
