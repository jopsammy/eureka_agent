---
timestamp: "2026-10-10 15:20:00"
issue_id: "模块0-20261010-05"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_capacity_params.py"
  - "d:/eureka_agent/test_reports/f20_live/wave/w6_p1p2_b63L.py"
  - "d:/eureka_agent/test_reports/f20_live/b6/w4d/w4d_aggregate.py"
affected_modules: ["模块0", "模块8"]
---

# F20 W4d —— C′ 落地后 ④ 重测（push-on vs coalesced A/B）

> **支线**：F20（停止语义与子代理工具面）· 波次 W4d。
> **任务**：判定 F20 W2/O11(i)（busy mirror push）在桥 **C′ 修复**后**是否恢复净收益**；并回答「C′ 后 ④ 残余是否可感知」（该数据同时供 B′ episode 表态）。
> **权威依据**：F20 note §7.32~§7.36；协同锚点 [20261010_模块0_F20F21_桥终态帧投递时延协同.md](file:///d:/eureka_agent/.trae/documents/20261010_模块0_F20F21_桥终态帧投递时延协同.md) §8.3/§8.4/§8.5/§8.6。
> **显式调用**：`.opencode/skills/popper-sword-coding/SKILL.md`（观测层先于判定层 · 器械自检 · 红先证两跑制 · 变因对照/消融）。
> **纪律**：只读产品代码（仅开关 env）；不改他线资产（**桥只读**，发现问题只登记）；§4.16 单栈 / mem≥6144MB / ≤5min/次；收尾按 PID 精确。

---

## 结论先行（TL;DR）

1. **装载核对 ✅**：cherry 主进程 bundle（`out/main/index.js` 2026-10-10 14:50:59）含 W1/W2 符号（`kernelBusyMirror`×32 / `probeKernelBusyNearRealTime`×3 / `startStopBusyMirror` / `EUREKA_STOP_BUSY_PUSH` / `stopPrecheckCycle`）；桥 healthz 含 **C′ 新增 counters**（`sseWrite*`/`sseClientCheck*`）。
2. **C′ 确已生效（决定性旁证）**：push-on 臂 mirror `F20-MIRROR-DIAG probe` **28/28 走 `branch:'fast'`**、消费到 **124 条 `session.status{idle}` 事件**（vs W4b/W4c 的「零 idle + 滞后 +11.5~13.8s」）；push-off 臂 **19/19 走 `fallback`**（tap 关闭、无 `evt` 日志）。**桥终态/idle 帧投递已近实时** ⇒ O11(i) 的前提**恢复成立**。
3. **push 恢复有效 = 是（机制级确定），但净收益很小**：push-on 相对 push-off 的 **t_conv p50 改善 ≈ 0.13s（1.217 vs 1.347）**、**p95 ≈ 0.19s（1.362 vs 1.550）**、**mean ≈ 0.15s**；front（click→C2）p50 ≈ 0.05s；confirm 环观测代理（首个 pollBusy=false）≈ 0.23s（0.802 vs 1.031）。**均远低于 F21 预估的 0.45~0.65s**（仅约 1/4~1/3）。
4. **④ 残余是否可感知 = 否（不清晰）**：push-on / push-off 差 ≈ 0.05~0.19s（接近/低于交互可感知阈），两臂**均 <2s**；分布高度重叠。⇒ **该数据供 B′ episode 表态：B′（终态帧插队）对本「可感知性」目标价值低**（F20 立场 = 附条件「B′ 仅当 ④ 残余可感知才需要」⇒ 条件不成立）。
5. **C′ 本身是关键收益**：停止链绝对量从 W4（冷 2.83 / 暖 1.65~1.82）降至**双臂 1.2~1.5s**（均 <2s）——但为跨会话比较，归因留「C′ + 暖态」并区分登记。
6. 器械自检 **12/12 全过**；红先证 **I8 4/4 有效**。

---

## 0. 环境事件登记（先于一切）

> ⚠️ **本会话开工时，dev-default 栈（dev + 桥 + 核 + CDP）全线不在运行**——根因 = **2026-10-10 14:24:23 Windows 系统关机事件**（`PowerMonitorService` 日志 `System shutdown event detected`；`start_dev_latest.log` / `w4b_startdev2.log` / `bridge_stderr.log` 尾行均止于 14:24:23）。机器随后重启（本会话起始 14:48）。**原「生产桥 19148（C′）」PID 已随关机消失**。

- **处置**：以 F20 受控单栈脚本 `env/f20_env_rebuild.py` 重建（门闩 f21/f17 静默 + 4096 baseline 域，`kill plan 19 targets` 全为本栈树；`taskkill /F /PID` 逐 PID 精确，**禁树杀/禁按名**）。
- **本批实际桥 PID**（均为**同 C′ 代码**的新进程，非旧 19148）：
  - push-on 臂 = 桥 **6776**；push-off 臂 = 桥 **15644**（受控重启后新起）。
  - 两桥 healthz 均含 C′ counters；push-off 臂末态 counters = `sseWriteBatches=1289 / sseWriteFrames=17073 / sseWriteFailures=0 / sseWriteDrops=0 / sseClientCheckSkipped=16861`（liveness 节流命中 ~99%）。
- **共享面登记（§4.15）**：本批**两次**起 dev-default 栈（① push-on；② push-off）——每次核 4096 / 桥 8770 随之复位。执行时无他路 offset 实例监听（无活跃他路）。按纪律登记为共享面事件 + **系统关机事件**（承 §4.16 崩溃登记惯例）。

---

## 1. 装载核对

| 项 | 证据 | 结果 |
|----|------|------|
| cherry 主进程 bundle 含 W2 | `out/main/index.js` mtime 2026-10-10 14:50:59；`kernelBusyMirror`×32 / `probeKernelBusyNearRealTime`×3 / `startStopBusyMirror`×2 / `EUREKA_STOP_BUSY_PUSH`×1 | ✅ |
| cherry bundle 含 W1 | `stopPrecheckCycle`×9 | ✅ |
| 主进程 mirror 插桩 | `F20-MIRROR-DIAG`×6（log-only，W4b 保留） | ✅ |
| 桥 = C′ | healthz `bridgeCounters` 含 `sseWriteBatches/Frames/Bytes/MaxBatchMs/Failures/Drops` + `sseClientChecks/ClientCheckSkipped/ClientCheckMaxMs` | ✅ |
| 五口 | vite 5173 / cdp 9333 / api 23334 / 核 4096 / 桥 8770 全 LISTENING | ✅ |
| 桥→核链路 | `/healthz` 200、`/api/session/status` 200、`/api/event` 200；核 `/api/health` 200 | ✅ |
| push-off 开关生效（env 直读） | `psutil` 读主进程 env：`EUREKA_STOP_BUSY_PUSH=off`（+ `EUREKA_PRECHECK_DEDUP_MS=None` / `EUREKA_TERMINAL_FRAME_SERIAL=None`） | ✅ |

**重启装载注意（登记）**：新栈首次 `ensureReady` 因 Redux store 未就绪报 `Provider 配置暂时不可读`（核未拉起）；后经 CDP 二次 `window.api.kernel.ensureReady()`（`f20_kernel_up.py`）成功（`providers:0→filtered 2/61`，核 4096 healthy）。属**已知冷启时序**，非缺陷。

---

## 2. ④ A/B 重测（校准探针 `w6_p1p2_b63L.py`，t_conv = 点击→DOM 实际翻转）

- **口径**：W0 校准探针**原文未改**（SHA `3EEBDD6F…`）；主场景 = b63k2 harness 的 2-child（每子每回合恰 1 块，`n_block_term_flips==scenario_children_n`）；每轮整页 reload 隔离（`timeOrigin` 改变 6/6+6/6）。
- **A/B 变因**：唯一变因 = 主进程 env `EUREKA_STOP_BUSY_PUSH`（on=默认 / off=回退 coalesced）。**同窗同温**（push-on 14:54~14:58；push-off 15:00~15:05）。

### 2.1 主量（p50/p95）

| 组 | n | t_conv 样本（s） | t_conv p50 | p95 | mean |
|----|---|------------------|-----------|-----|------|
| **push-on**（默认） | 6 | 1.2406 / 1.1300 / 1.3755 / 1.0283 / 1.3206 / 1.1941 | **1.2173** | **1.3618** | 1.2148 |
| **push-off**（coalesced） | 6 | 1.6006 / 1.2502 / 1.3939 / 1.2498 / 1.2994 / 1.3989 | **1.3466** | **1.5502** | 1.3655 |
| **Δ = off − on**（正 = push 更快） | — | — | **+0.1293** | **+0.1884** | **+0.1507** |

### 2.2 分段回填（新态实测）

| 段 | 口径 | push-on p50 | push-off p50 | Δ（off−on） |
|----|------|------------|-------------|-------------|
| ①+② preflight（代理 = click→首个 `F20 C1-3 stop short-circuit`） | dev 日志锚 | 0.3826 | 0.4000 | +0.017 |
| ①+②+③+④ front（= click→C2 末帧） | watcher | 0.9753 | 1.0249 | **+0.0496** |
| ③+④ confirm（≈ front − ②代理） | 派生 | 0.5927 | 0.6249 | +0.032 |
| ⑤ render（= C2→DOM 收敛） | 探针直接 | 0.2100 | 0.3170 | +0.107* |
| **合计 t_conv** | — | **1.2173** | **1.3466** | **+0.1293** |

> \* ⑤ **本不应受 push 影响**——0.107s 差属 n=6 噪声（两臂 ⑤ 分布重叠：[0.13~0.326] vs [0.107~0.355]）。⇒ **push 的真实净收益应聚焦「③+④ confirm」≈ +0.03~0.05s（front 口径）**；t_conv 的 0.13s 差含 ⑤ 噪声，**取其区间下沿更稳**。

### 2.3 mirror 旁证（决定性 · 机制级）

| 旁证 | push-on | push-off |
|------|---------|----------|
| 主进程 `F20-MIRROR-DIAG probe` 分支 | **fast 28/28（100%）** | **fallback 19/19（100%）** |
| 消费到的 `session.status{idle}` 事件 | **124 条**（~20/轮） | **0**（tap 关闭，无 `evt` 日志） |
| 首个 `pollBusy=false`（≈ confirm 环观测腿）相对点击 | 均值 **0.802s** | 均值 **1.031s**（Δ≈**0.23s**） |

⇒ **push 机制确已恢复**（近实时 idle 消费 + 快路径 100%）；其带来的 confirm 环观测加速 ≈ 0.23s，**传导到端到端 t_conv 后仅剩 ~0.13s**（受 ⑤/渲染等非 push 段稀释）。

---

## 3. 判据 / 结论

### 3.1 `push 是否恢复有效` = **是（机制级），但净收益小**

- **机制级**：确定性证据（28/28 fast + idle 事件消费；对照 19/19 fallback）⇒ **O11(i) 前提「abort 场景 idle 必达 cherry」在 C′ 后成立**。
- **净收益量级**：t_conv p50 **+0.13s** / p95 **+0.19s** / front p50 **+0.05s**（+confirm 环代理 +0.23s）。
- **对照 F21 预估 0.45~0.65s**：**未达**（仅约 1/4~1/3）。**定因**：① 预估基于 pre-C′ 的 ④b-2=0.731s（桥冻结下 coalesced seed ~0.7s）；② **C′ 使 coalesced 回退腿本身也变快**（bridge 响应近实时）⇒ push 与 coalesced 的差距被压缩；③ 停止链主导项（事件投递）**由 C′ 统一修复**，push 只削其边际。

### 3.2 `C′ 后 ④ 残余是否可感知` = **否（不清晰）**（供 B′ episode）

- ④ 残余（push-on vs off 差）= **0.05~0.19s**（t_conv/front），**接近/低于交互可感知阈**；两臂**均 <2s**，分布大幅重叠。
- ⇒ **B′ episode 表态（F20 附条件立场）**：F20 原立场 = 「B′ 是否需要，取决于 C′ 后 ④ 残余是否可感知」。本数据 ⇒ **条件不成立（残余不可清晰感知）⇒ 就「可感知性」目标而言 B′ 价值低**。B′ 若另有**架构/顺序语义**价值，由 F21 按其纪律定（F20 无异议）。

### 3.3 绝对量（跨会话 · 区分登记）

| 口径 | t_conv p50 | 来源 |
|------|-----------|------|
| W4（冷，重启后） | 2.832 | W4 report |
| W4b（暖，背靠背） | 1.65~1.82 | W4b report |
| **W4d（C′ 后暖，双臂）** | **1.22（on）/ 1.35（off）** | 本批 |

⇒ 停止链绝对量**降入 <2s**。**归因**：C′（桥终态帧近实时）+ 暖态（本批两臂均为启动后 ~1~5min 暖机）。**跨会话比较，不作严格因果断言**（同批 W4 已登记环境漂移教训）。

---

## 4. 器械自检（观测动作发生性）+ 红先证（I8）

**器械自检（12 轮全过）**：

| 项 | 结果 |
|----|------|
| watcher `evals>0` ∧ 点击前 `pre.conv=False` ∧ 含 `conv=true` 标记（`selfcheck.all_ok`） | **12/12** |
| C2 帧数 == 场景子数（`c2_frames_eq_children`） | **12/12** |
| `click_hit` ∧ `click_found`（点击落在暂停钮） | **12/12** |
| reload 隔离（`timeOrigin_changed`） | **12/12** |
| 进程类 I7（renderer/cdp/core/bridge owner + healthz + core health） | **12/12** |

**红先证两跑制 I8 = 4/4 有效**（`w4d_aggregate_out.json.i8`）：

| 判据 | RED（反事实期望 AssertionError） | GREEN | 有效 |
|------|----------------------------------|-------|------|
| `W4d-arm-differentiable` | 「两臂 t_conv p50 相等」→ 真实抛错 | 两臂均有样本 | ✅ |
| `W4d-instrument-selfcheck` | 「自检不全过」→ 真实抛错 | 12/12 全过 | ✅ |
| `W4d-mirror-branch-differentiable` | 「两臂 fast 数相等」→ 真实抛错（on 28 / off 0） | push-off 有 fallback ∧ push-on 有 fast | ✅ |
| `W4d-reload-timeOrigin-changed` | 「reload 未变」→ 真实抛错 | 全轮变 | ✅ |

> `W4d-mirror-branch-differentiable` **同时证明开关确实生效**（push-off 无 fast、push-on 无 fallback）⇒ 排除「新码=回退态」伪对照。

---

## 5. 产物 + SHA256

| 产物 | 路径 | SHA256（前 24 位） |
|------|------|--------------------|
| 校准探针（未改） | `wave/w6_p1p2_b63L.py` | `3EEBDD6F41E6D73A0FDA4BF2` |
| 聚合 + 红先证脚本 | `b6/w4d/w4d_aggregate.py` | `C324BEB533E055151FAE0AEE` |
| 聚合证据 | `b6/w4d/w4d_aggregate_out.json` | `A8509F9BF42987C217C89B59` |
| push-on 轮 ×6 | `wave/w6L_20261010_{145415,145503,145542,145619,145656,145742}.json` | `F7968EF26E56622C` / `9E3A4AC24ACFE5FA` / `8ADA9501062AFA53` / `77902CE934864967` / `7491782EAEA83D4C` / `8B98B47371E7BD94` |
| push-off 轮 ×6 | `wave/w6L_20261010_{145957,150034,150108,150146,150259,150417}.json` | `AB711D87F1AF9C83` / `C1543DB37E6638C1` / `0B87897D96966E77` / `29E5EE85910B594B` / `1974F9DE422ABFCD` / `43521ECDBDE5EC35` |
| 重建报告（push-off 末次） | `env/rebuild_report.json` | — |
| 本报告 | `b6/w4d/W4d_report.md` | （本文件·终值见交付消息） |

**tsgo**：本批**零产品代码改动**（仅开关 env），未触发 typecheck。

---

## 6. 未闭合 / 残余（显式）

1. **push 净收益统计力弱**：n=6/6、逐轮方差 ~0.1~0.15s，两臂分布重叠 ⇒ 0.13s 为弱信号（虽方向 + 机制级确定）。
2. **精细 ②/④ 切分仍为近似**（② = dev 日志短路锚；④ = front − ②派生），**未用 b63k3 插桩探针**（同上批口径）。
3. **⑤ 段两臂差 0.107s 属噪声**（非 push 可致），已显式标注；t_conv 差含此噪声。
4. **绝对量跨会话比较**：C′ 收益与暖态未严格分离（无 pre-C′ 同窗对照）——归因留「C′ + 暖态」。
5. **环境事件**：本批前发生 **2026-10-10 14:24:23 Windows 关机**（全栈下线、原桥 19148 消失）；本批以受控单栈重建（两次）。**共享核/桥复位**（§4.15 共享面登记）。
6. **桥只读**：本批未改桥（I-4/I-7）；C′ 由 F21 落地（§8.5），F20 仅复验其 counters。
7. **B′ 表态**：见 §3.2——就「可感知性」目标价值低；架构/顺序语义价值由 F21 定。

---

## 7. 三段交接

- **(1) 工程过程**：读 F20 note §7.32~§7.36 + 协同锚点 §8.3~§8.6 + 探针/wlib → 发现栈因 14:24 关机下线 → 受控单栈重建 + 装载核对（bundle W1/W2 符号 + 桥 C′ counters）→ push-on 6 轮（校准探针）→ 受控重启 `EUREKA_STOP_BUSY_PUSH=off`（env 直读确证）→ push-off 6 轮 → mirror 旁证（fast/fallback + idle 事件）相关性分析 → 分段回填 + 器械自检 + 红先证 → 报告。
- **(2) 交接状态**：**装载核对 = 已闭合**；**④ A/B 重测 = 已闭合**（push 恢复有效·净收益小）；**④ 残余可感知性 = 已闭合（否）**；**B′ 表态数据 = 已闭合**。
- **(3) 最终结果**：本报告 + §5 产物；push-on p50 1.217 / p95 1.362；push-off p50 1.347 / p95 1.550；合并回填协同锚点 §8.7 / F20 note §7.37。零产品代码改动。
