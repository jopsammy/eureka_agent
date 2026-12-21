---
timestamp: "2026-10-10 00:50:00"
issue_id: "模块0-20261010-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts"
  - "d:/eureka_agent/test_reports/f20_live/wave/w6_p1p2_b63L.py"
  - "d:/eureka_agent/test_reports/f20_live/wave/w6_p1p2_b63L_w4rb.py"
  - "d:/eureka_agent/test_reports/f20_live/b6/w4/w4_aggregate.py"
affected_modules: ["模块0", "模块8"]
---

# F20 W4 —— 联合复验 + G1 终判（装载 W0~W3 修复 → 校准探针多轮取量）

> **支线**：F20（停止语义与子代理工具面）· 波次 W4。
> **权威依据**：F20 note §7.13（表 A/B）+ §7.27（W0~W3 结果）；协同锚点 `20261009_模块0_F20停止链性能_跨支线协同.md` §5（判据）/§11.5（立项裁定）。
> **显式调用**：`.opencode/skills/popper-sword-coding/SKILL.md`（红先证两跑 + 消融 + 器械自检；观测层先于判定层）。
> **纪律**：只读产品代码（仅用开关 env）；不改他线资产；§4.16 单栈 / mem≥6144MB / ≤5min/次 / 收尾按 PID 精确。

---

## 结论先行（TL;DR）

1. **装载成功**：受控重启后主进程 bundle 含 W1/W2 新码（`stopPrecheckCycle` / `EUREKA_STOP_BUSY_PUSH` / `kernelBusyMirror` / `probeKernelBusyNearRealTime`），五口 + 核 4096 + 桥 8770 全 up；渲染层 W3 由 vite 源直供（`isTerminalFrameSerial` 在场）。
2. **G1 = 红**（绝对口径）：新码校准 t_conv **p50 = 2.832s / p95 = 2.951s**（n=6，2-child 主场景）≫ 2s；3-child 治理场景（b63k2）MB-2 = **3.88s**。
3. **W1/W2/W3 净收益未检出**：**回退态对照（W1/W2 off + W3 serial）与 新码 统计不可分**——回退 p50 = 2.673s（n=5）vs 新码 2.832s；mean 2.70 ≈ 2.73。⇒ 本批**未闭合 G1 目标**。
4. **重大混杂因子（诚实登记）**：**环境漂移**——同口径 `front`（click→C2 帧）在 W0 会话（本日 23:34-23:55，旧码）中位 ~1.41s，重启后（新码与回退态**同高**）~2.1-2.3s（**+0.7~0.9s**）。回退态 ≈ 旧码却复现不了 W0 基线 ⇒ 漂移**非本批代码所致**（核/桥重启或机器负载）。
5. **⇒ G1 呈报**：绝对判红；但 W0 基线在当前环境不可复现，**「本批是否达成 G1」当前不可判定** ⇒ 呈人类裁决（环境成因 vs 优化不足）。

---

## 0. 装载面（W0~W3 各修复 + 开关）

| 波次 | 段 | 文件 | 开关（默认=新码） | 回退值 |
|------|----|------|------------------|--------|
| W1 | ② preflight O1 去重扩围 | `EurekaAgentService.ts`（主进程） | `EUREKA_STOP_PRECHECK_DEDUP_MS`=8000 | `off` |
| W2 | ④ confirm O11(i) busy mirror | `EurekaAgentService.ts`（主进程） | `EUREKA_STOP_BUSY_PUSH`（默认开） | `off` |
| W3 | ⑤ render 受理串行化 | `subagentTerminal.ts`（渲染） | 默认=批量 dispatch | `EUREKA_TERMINAL_FRAME_SERIAL=on` |

**源码 SHA256（装载前核验，与各变更档「改后值」一致）**：
- `EurekaAgentService.ts` = `63B8BB369F28EF33EE72329A40DDE3B3AC3CA56B8B4C16BAA9449BA5EC38E5D9`
- `subagentTerminal.ts` = `399E460C399D23EA5A5BCD96DE82CE586342D430DEE30064ED9286AE0EC14018`

**开关读取位置核实**：W1/W2 为 `const`（主进程模块加载时读 env ⇒ 切换需重启主进程）；W3 `isTerminalFrameSerial()` 每帧求值，但渲染层 contextIsolation **无 `process.env`** ⇒ 只能用 `globalThis.__f20_term_serial`（in-page 注入，page 重载即失）。

---

## 1. 受控重启装载

- **门闩**（`f20_env_rebuild.py --check`）：f21 静默 True / f17 静默 True / 4096 属 baseline 域（可重载）。
- **清场**：本栈自登记 PID 树（20 目标，含核 11508 + 桥 25668）**逐 PID 精确** `taskkill /F /PID`（禁树杀/禁按名）。
- **重启**：`start_dev --no-kill`（env `EUREKA_API_PORT=23334`）；`ensure_kernel` 两步遇 CDP 空页 target 超时（已知坑）⇒ **手动恢复** `pw_prewarm` + `f20_kernel_up.py`（`window.api.kernel.ensureReady()`）。
- **装载验证**：
  - 五口：vite 5173 / CDP 9333 / api 23334 / 核 4096 / 桥 8770 全 LISTENING。
  - 桥→核：`/api/session/status` 200、`/api/event` 200、`/healthz` 200；核 `/api/health` 200。
  - **主进程 bundle 新码核证**：`out/main/index.js` mtime = 2026-10-10 00:13:42（重启重建），含 `stopPrecheckCycle` / `EUREKA_STOP_BUSY_PUSH` / `kernelBusyMirror` / `probeKernelBusyNearRealTime` / `startStopBusyMirror`（旧 bundle 均缺）。
- **共享面登记（§4.15）**：本批**三次**重启 dev-default 栈——① = 新码（默认 env）；② = 回退态 env；③ = **恢复默认（新码）env**（收尾，见下）。**每次核 4096 + 桥 8770 随之复位**（核/桥为全机共享面）。执行前核/桥属本栈树（非他路 attach）；**执行时无任何 offset 实例监听（无活跃他路）**，故无实际互阻；按纪律显式登记为共享面事件。
- **收尾最终态（clean hand-off）**：dev-default 栈 = **默认（新码）env** 运行——`psutil` 直读主进程 env：`EUREKA_STOP_PRECHECK_DEDUP_MS`/`EUREKA_STOP_BUSY_PUSH`/`EUREKA_TERMINAL_FRAME_SERIAL` 均 **None（缺省）** ⇒ W1 dedup=8000、W2 push=on、W3 batch。五口（5173/9333/23334/4096/8770）LISTENING；核 `/api/health` 200、桥 `/healthz` 200、桥→核 `/api/session/status` 200；主进程 bundle `out/main/index.js` mtime 2026-10-10 00:47:28 含 W1/W2 新码。**（第 ③ 次重启首跑因未带 `EUREKA_API_PORT=23334` 撞生产 Cherry 23333 而 `--no-kill` 退出，随即带该 env 重跑成功。）**
- **回退态 env（第二次重启，`psutil` 直读主进程 env 实证）**：`EUREKA_STOP_PRECHECK_DEDUP_MS=off`、`EUREKA_STOP_BUSY_PUSH=off`、`EUREKA_TERMINAL_FRAME_SERIAL=on`、`EUREKA_API_PORT=23334`、`EUREKA_SPECTRUM_OFFSET=0`。⇒ **回退态开关确实生效**（消除"新码=回退态"的伪对照疑虑）。

---

## 2. A/B 测量（校准探针 `w6_p1p2_b63L.py`，t_conv = 点击→DOM 实际翻转）

- **主场景**：2 个 background task 子（复用 b63k2 场景 harness）；每轮整页 reload 隔离（防跨轮 watcher 泄漏）。
- **新码态（默认开关）**：n=6 干净轮（`selfcheck.all_ok=True` 6/6）。

| 组 | n | t_conv 样本（s） | p50 | p95 | mean |
|----|---|------------------|-----|-----|------|
| **新码（W1/W2/W3 默认）** | 6 | 2.053 / 2.8207 / 2.8286 / 2.8352 / 2.8462 / 2.9864 | **2.8319** | **2.9514** | 2.7284 |
| **回退态（W1/W2 off + W3 serial）** | 5 | 2.3718 / 2.6408 / 2.673 / 2.8816 / 2.9236 | **2.673** | 2.9152 | 2.6982 |
| **W0 旧码基线**（本日 23:47-23:55，历史） | 6 | — | 1.962 | 2.313 | — |

**判读**：
- 新码 p50 2.83s / p95 2.95s **双双 > 2s** ⇒ **G1 红**。
- 新码与回退态 **p50 差 0.16s、mean 差 0.03s ⇒ 统计不可分**（逐轮方差 1.5s+）⇒ **W1/W2/W3 对本场景 t_conv 无可检出的净改善**。
- W0 基线（1.96s）在当前环境**不可复现**；回退态（≈旧码）也仅 2.67s。见 §5 混杂因子。

**回退态为"旧码等价"**（三方证据）：① 变更档声明 off 路径逐字节回退（W2）/ 各跑预检（W1）/ 字节语义等价（W3-serial）；② 主进程 env 直读确证 off（上文）；③ 回退态 front（2.07）与新码（2.27）同量级、却均高于 W0（1.41）。

---

## 3. G1 终判 + MB-1~6 + G2/G3/G4

### 3.1 G1（主判据）= **红**（绝对）；**呈报**（含混杂）

**P1' v3 口径**：MB-2 = t_conv ≤2s（双计数器 running==0 ∧ stopping 撤场 ∧ 块全终态），停留下限 5s。

| 场景 | MB-2 t_conv | 停留下限 | 判定 |
|------|-------------|---------|------|
| 2-child（`w6L` 新码） | p50 **2.832s** / p95 2.951s | ok | **红**（>2s） |
| 3-child+gov（`b63k2`） | **3.88s** | ok（stall 1.588s） | **红**（>3s） |

### 3.2 MB-1~6 + G2/G3/G4

| 判据 | 定义 | 结果 | 证据 |
|------|------|------|------|
| **MB-1** | 半终止态上屏 ≤300ms | 2-child：**5/6 达标**（0.044/0.167/0.169/0.176/0.182/**0.319**）；3-child：**319.8ms 未达**（临界） | `w6L` marks / b63k2 G1.mb1 |
| **MB-2** | t_conv ≤2s | **红**（2.832 / 3.88s） | §2 / b63k2 |
| **MB-3** | 帧数 ≥ 子数 | **绿**（2-child：帧==子==2；3-child：frames=251） | `c2_frames` / b63k2 MB3=True |
| **MB-4** | 三面一致（主视图/子视图/核端） | **绿**（3-child b63k2 MB4=True） | b63k2 round.verdicts.MB4 |
| **MB-5** | 三相位稳定（3 轮不同点击相位） | **当前不可判定**（W4 全判据探针仅跑 1 轮；3 相位需 ≥3 轮，超单次 ≤5min 预算） | — |
| **MB-6** | 终态后 30s 零回退 | **绿**（3-child b63k2 MB6=True） | b63k2 round.verdicts.MB6 |
| **G2** | 核端全子会话 idle | **绿**（kernel busy set = ∅；b63k2 kernel_all_idle=True, main_idle=True） | `/session/status` |
| **G3** | 事务/协调器全 failed(human_aborted) | **绿**（b63k2 lifecycle=True, cascade=True；pred 三角色 writing→failed） | ledger `f20b63b-gov-*` |
| **G4 = P2'** | 主/子视图同终态 + 双面上屏 | **绿**（= MB-4 三面一致 True） | b63k2 |

> **MB-5 不可判定原因**：W4 主口径 = 2-child 校准探针（单轮/次）；全判据探针 `b63k2` 单次调用受 §4.16 v32「≤5min」约束，仅跑 1 轮（3-child+gov ~122s/轮）。三相位稳定须 3 轮，未跑。**非产品缺陷**，为 W4 取样预算边界。

---

## 4. 红先证（I8）+ 器械自检（I7）

**器械自检（观测动作发生性，全轮成立）**：

| 项 | 结果 |
|----|------|
| watcher `evals>0` ∧ 点击前 `pre.conv=False` ∧ 含 `conv=true` 标记 | 新码 6/6 ∧ 回退 5/5 True |
| C2 帧数 == 场景子数（`c2_frames_eq_children`） | 全轮 True |
| `click_hit` ∧ `click_found`（点击落在暂停钮） | 全轮 True |
| reload 隔离（`timeOrigin` 改变） | 全轮 True |
| 进程类 I7（renderer/cdp/core/bridge owner + healthz + core health） | 全轮 True |

**红先证两跑制 I8（判据非恒真）= 5/5 有效**（证据 `w4_aggregate_out.json.i8`）：

| 判据 | RED（反事实期望 AssertionError） | GREEN | 有效 |
|------|----------------------------------|-------|------|
| `W4-G1-MB2-discriminating` | 「所有新码轮 cal≤2.0」→ 真实抛错 | 全轮 cal>0 过 | ✅ |
| `W4-instrument-selfcheck` | 「自检失败」→ 抛错 | 自检全过 | ✅ |
| `W4-reload-timeOrigin-changed` | 「timeOrigin 未变」→ 抛错 | 全轮变 | ✅ |
| `W4-new-vs-rollback-shift` | 「新码 p50 < 回退 p50 − 0.5」→ 抛错（未达） | 二者均 ∈(2,4) | ✅ |
| `W4-seg5-product-nontrivial` | 「⑤ 全<0.1s」→ 抛错 | ⑤ 均>0 | ✅ |

> 另：`b63k2` 内置 I8（MB1/MB2/C13/stall/excl/MB3）RED 侧全过（判据有区分力），GREEN 侧因单一有效轮次（1<3）按不可判收口——与本批结论一致。

---

## 5. ②/④/⑤ 分段回填（对照 W1/W2/W3 预期）+ 混杂因子

**方法**：b63L 直接给 ⑤（`product_flip_from_c2` = C2 帧→DOM 收敛）；② 以 dev 日志「`F20 C1-3 stop short-circuit`」首现时间近似（click→首个短路 ≈ ①+②）；④ 由 front 总段扣除近似。**精细 ②/④ 切分须 b63k3 插桩探针（W4 未跑）⇒ 该切分当前不可判定**。

| 段 | 预期（W1/W2/W3） | 新码实测 | 回退态实测 | 判读 |
|----|------------------|---------|-----------|------|
| ② preflight（≈click→首短路） | O1 −0.2~−0.4s | 中位 **~0.60s** | 中位 **~0.81s** | **≈ −0.21s（落在预期下界）**，但 n 小/为近似口径，**弱信号** |
| ④ confirm（≈front−①②③） | O11(i) 0.731→~0.08-0.25s | front p50 **2.27s** | front p50 **2.07s** | **未见改善**（新码 front 反略高 0.2s，噪声内）；与 W2 残余「abort 场景 `session.status{idle}` 必达 cherry live 未验」一致——疑 mirror 回退 coalesced |
| ⑤ render（直接可测） | 0.55→~0.05s | p50 **0.604s** | p50 **0.651s** | **≈ −0.05s（小）**；2-child 场景每 handler `matched=1` ⇒ loop 内 await 不在临界路径（W3 变更档 §遗留-2 自陈「2 子场景为下界效应」） |

**混杂因子（关键·诚实登记）**：

| 项 | W0 会话（23:34-23:55，旧码） | 本批（00:17+，重启后） |
|----|------------------------------|------------------------|
| front（click→C2 帧）p50 | **~1.41s** | **新码 2.27s / 回退 2.07s** |
| 总 t_conv p50 | 1.962s | 2.83s / 2.67s |
| 核 / 桥 | 旧进程（长跑） | **新进程（本批重启）** |
| 桥 `/api/session/status` RTT | — | ~135-252ms/req（已知 F21 桥固定开销） |

⇒ **front 段 +0.7~0.9s 且新码≈回退态** ⇒ 漂移**非本批 W1/W2/W3 所致**（回退态≈旧码亦复现不了 W0 基线）。可能成因：核/桥重启（连接池/缓存冷）、机器背景负载（free 7173MB vs 会话初 8507MB）、模型服务端波动。**故对 W0 基线的绝对比较不可靠**。

---

## 6. 产物清单 + SHA256

| 产物 | 路径 | SHA256 |
|------|------|--------|
| 校准探针（主口径，未改） | `wave/w6_p1p2_b63L.py` | `3EEBDD6F41E6D73A0FDA4BF213B928BCA5587780621B8038B01EA46BFCAE6585` |
| **回退态探针（新增，注入 `__f20_term_serial=true`）** | `wave/w6_p1p2_b63L_w4rb.py` | `2B85A1840076618F8B98448E07722965155DE4FBBAED65541D9E8C6AB6F81DF7` |
| 全判据探针（复用） | `wave/w6_p1p2_b63k2.py` | `D2EBC2D81AF8E3C5E1F6283176F58D0E2A035609870224CF54EFA8DDEF80DC72` |
| 聚合 + 红先证脚本 | `b6/w4/w4_aggregate.py` | `1B46EC715728A068F54A039A1048CC9EDDDDC679F0ECBB90A40F6C027A3049DC` |
| 聚合证据 | `b6/w4/w4_aggregate_out.json` | `1C131FD7712606C17C1BC5EF4AD9D460F2ED425622AF7F53918FCC5341B8B6BF` |
| 新码干净轮 ×6 | `wave/w6L_20261010_{001724,001822,001921,002016,002114,002243}.json` | `25C8C02B…FCD109` / `B2B09840…4B9BA4` / `F1E1BE77…E631BE` / `4E54078C…97DA26` / `87ADC62A…DDDD23F` / `FD909024…0254E9D` |
| 回退态轮 ×5 | `wave/w6Lrb_20261010_{002906,003011,003113,003619,003710}.json` | `DBE886D4…3CB6C8` / `F6BB16C9…DC3A41` / `6D03A6FB…D4BB1816` / `08BAC197…1C88BA` / `088F9F47…2CEAEC` |
| 全判据单轮 | `wave/b63k2_r1_20261010_003929.json` | `BBB7F420443DEC9ADAC7202C4142D4BE53822DD0AC2D7B578D44EEFD9F79022D` |
| 重启报告 | `env/rebuild_report.json`（两次覆盖，末次=回退态重启） | — |
| 本报告 | `b6/w4/W4_report.md` | （本文件） |

> 附：W3 自身 live A/B 两轮（`w6L_20261010_000504.json` batch / `000702.json` serial），本批沿用其 batch 侧数据。

---

## 7. 残余 / 未闭合项（显式，不沉默）

1. **G1 绝对判红 + 相对不可判定**：W0 基线不可复现（§5 混杂）⇒ 「本批是否达成 G1」须人类裁决（环境成因 vs 优化不足）。**本批未闭合 G1 目标**。
2. **W2 O11(i) 实时收益未证实**：abort 场景 `session.status{idle}` 是否必达 cherry（W2 变更档 §残余-② 的 live 未验项）**本批仍未直接取证**；本批 ④ front 未见改善，**疑 mirror 回退 coalesced**（需专项探针观测 mirror `ready`/`age` 状态才能定论）。
3. **精细 ②/④ 切分未测**：b63L 只给 front 总段 + ⑤；② 用日志短路锚近似。精确切分须 b63k3 插桩探针。
4. **MB-5（三相位）未判**：全判据探针仅 1 轮（<3），单次 ≤5min 预算约束。
5. **W3 O3 不可做**（W1 变更档结论）：腿②③合并须桥侧新增端点（F21 面），本批未动。
6. **联合复验的 F17 侧未共载**：本批为 F20 单侧取量；note §7.19 P3「F20 探针 + F17 B3-P3 同窗共载」中 F17 侧本批未执行（无 F17 活动；任务步骤聚焦 F20 取量 + G1）。
7. **共享面重启登记**：本批三次重启 dev-default 栈连带核/桥复位（§4.15 共享面事件；执行时无活跃他路）。**最终态 = 默认（新码）env**（§1 尾）——他路后续需共享核/桥请按协同纪律确认新的 attach 状态。
8. **在线消融（b63L `--ablate-ms`）**：W0 已证 IDB 拦截无效（`calls=0`）⇒ 未在本批重试；替代消融由 W3-serial in-page 注入承载（本批已用）。

---

## 8. verdict

- **装载**：✅ 五口 + 核/桥 up + 主进程新码核证 + 回退态 env 直读确证。
- **G1**：❌ **红**（新码 t_conv p50 2.832 / p95 2.951，n=6；3-child 3.88s）。**呈报**——混杂因子（环境漂移 +0.8s，W0 基线不可复现）使「本批达成度」当前不可判定。
- **W1/W2/W3 净收益**：**未检出**（回退态对照统计不可分）。
- **MB-3/4/6 + G2/G3/G4**：绿；**MB-1**：≥5/6 达标（临界 1 轮 319.8ms）；**MB-2**：红；**MB-5**：不可判定（1/3 轮）。
- **器械自检 + 红先证**：全成立（I7 全轮 True；I8 5/5 有效）。
