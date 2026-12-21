# f27 · CP-V-Design 运行态取证（live）· SUMMARY

> 叶：GL-S5-W1-INFRA / f27「CP-V-Design 运行态 live」
> 日期：2026-11-03 · 实例：offset 24（vite 5197 / cdp 9357 / api **23357**）；共享核 4096 / 桥 8770 **只 attach**
> 通道：B（机械活测 MDLT）· 判据来源：`test_reports/f27/w1/design_gap_close/**` + `CP_V_SAMPLES_V2.json#CPV-S2`

## 一、工程过程（做了什么，按顺序）

1. 前置快照（`PRECHECK.json`）：free 13551MB ≥6144；4096 owner=34132、8770 owner=39560；5197/9357/23357 空闲。
2. offset 24 领用（`OFFSET_REGISTRY.md` append）。**首跑被拒**：start_dev 的 api 候选集 `(23357, 23358)` 中 23358 属 dev-25（offset 25，在用）⇒ `--no-kill` 退出；**未清场、未碰他路**。二次以 `EUREKA_API_PORT=23370` 通过占用门，Cherry 实际绑定 **23357**（`runtime_ports_dev-24.json` 权威）。
3. 起 dev（无窗分离进程，launcher pid 35264），就绪：5197/9357/23357 LISTEN，页面 `#/agents`（title `Eureka Agent`）。
4. 写探针（只读，不改产品）：`probe_cpv_live.py`（页内 rAF 帧采样 + 真实回合驱动）、`live_counterfactual.py`、`analyze.py`。
5. 判据算法**红先证**：`red_first/judge_proofs.json` — 11/11（每条 green 通过 + 反事实 red 抛 `AssertionError`）。
6. **Run 1（plain 回合，真实模型回合）**：`plain_run.json` / `plain_run_frames.json`（1494 帧）。
7. **Run 2（委派回合）**：`s2c15_frames.json` / `s2c15_frames_frames.json`（861 帧）——真实 ghost→real。
8. **live 反事实**：`red_first/live_counterfactual.json` — 10/10 全部 `AssertionError`。
9. **Run 3（辅助重跑）**：发起时共享核已失效 ⇒ 只取「document-wide anchor 计数」状态面，verdict **不采用**（`plain_run_kernel_outage*.json`）。
10. 清理（`cleanup.json`）：按自有 PID 逐一精确停止（未 `/T`、未按名），5197/9357/23357 全 closed；8770 owner 仍 39560。

## 二、交接状态（三值 + seam）

| 案 | 判据 | 三值 | 关键证据 | seam |
|---|---|---|---|---|
| 1 根立方体 preparing 呼吸 | 锚仅在 preparing；`fill-opacity 0.896↔1`；`3.2s ease-in-out infinite`；相位 preparing | **已闭合（绿）** | 1408/1408 preparing 帧命中 `[data-cluster-node][data-cluster-solver="true"] [data-r9-root-breathing="1"]`；非 preparing 帧命中 **0**；computed `kFjMaA 3.2s ease-in-out infinite`；CSSOM 原文 `0%,100%{fill-opacity:0.896} 50%{fill-opacity:1}`；amplitude **0.104 = 0.08×1.30** | 无 |
| 1′「仅根节点」子项 | 非根不得带该锚 | **绿（弱口径）** | document-wide `[data-r9-root-breathing="1"]` 在 preparing 期间恒为 **1**（辅助 run 2041 帧）；**非根共存未行使**（新回合面板清空旧子节点）→ 不冒充「已行使」，离线 `r4b RED-1` 覆盖 | 无 |
| 2 chip 不呼吸 | preparing 期间 `data-cluster-tree-breathing` 不得为 true；无 `animation-pulse` | **已闭合（绿）** | 1408 preparing 帧 attr 恒 `"false"`；`[data-subagent-running]` 命中 **0**；委派回合 preparing 591 帧同样 false | 无 |
| 3 reduced-motion 全停 | `Emulation.setEmulatedMedia reduce` → 根立方体 animation = none | **已闭合（绿）** | 前 `kFjMaA 3.2s infinite`（mediaReduce=false）→ reduce 下 `animationName=none / 0s / 1`（mediaReduce=true）→ 复位后 `kFjMaA`；含**正对照**（防恒真） | 无（CDP 媒询模拟，非产品注入） |
| 4 S2-C15 淡入 | 真实节点前两帧 `getComputedStyle(svg).opacity ≥0.6`（页内 rAF 逐帧） | **已闭合（绿）** | 首帧 `0.6`、次帧 `0.6`（`growth=1`、`anim=gJXDPt`）；后续采样 `0.86→0.906→0.955→0.980→0.987→0.996→0.9999→1.0` 证明动画真在跑 | **无**（自然 ghost→real，ghost 观测 6 帧） |

### 未闭合 / 不可判定项（如实登记）

1. **「锚仅挂根」的非根共存场景**未在 live 出现（面板在新回合清空子节点），仅以 document-wide 计数=1 + 离线 `r4b RED-1` 支撑 → 该子项为**弱口径绿**，不夸大为已行使。
2. **观察（非本案判据，不改判）**：根相位在整个回合内保持 `preparing`（1494 帧内无 `working` 采样），尽管内核侧 assistant 文本已产出（`ses_e6335def1ffe…` 时间线可见 `CPV-RUNTIME-OK …`）。属 CP-V 相位推进面，非本轮四案范围。
3. **观察（非本案判据）**：ghost 于 start 被消费时移除，早于真实节点出现 ~1.24s（S2「同帧替换」面），同上不属本轮四案。

## 三、最终结果（产出物 + 共享面）

### 证据清单（`test_reports/f27/w1/live/`）

| 文件 | 内容 |
|---|---|
| `PRECHECK.json` | 前置快照 + offset 领用两次尝试 + 就绪事实 |
| `root_breathing.json` → 见 `plain_run.json#root_breathing` | 苗：帧数 1408/1494、anchor 命中、computed/CSSOM 原文、振幅 |
| `chip_not_breathing.json` → 见 `plain_run.json#chip_not_breathing` | attr 取值集合 `["false"]`、pulse 命中 0 |
| `reduced_motion.json` → 见 `plain_run.json#reduced_motion` | before/reduced/restored 三段 computed |
| `s2c15_frames.json` | 前两帧 opacity、ramp、ghost 帧、seam=无 |
| `plain_run_frames.json` / `s2c15_frames_frames.json` | 逐帧原始采样（1494 / 861 帧） |
| `selfcheck/SELFCHECK.json`、`selfcheck/sampling.json`、`selfcheck/s2c15_ramp.json` | 器械自检汇总 + 帧间隔分布 + 淡入 ramp |
| `red_first/judge_proofs.json`（11/11）、`red_first/live_counterfactual.json`（10/10） | 红先证两跑 |
| `screenshots/reduced_motion.png`、`screenshots/s2c15_swap.png`、`screenshots/plain_turn_end.png` | 截图 |
| `cleanup.json` | 精确 PID 清理前后 |

### 采样健壮性

| 运行 | 帧数 | dt P50 | dt P95 | dt max |
|---|---|---|---|---|
| plain（run1） | 1494 | 8.3ms | 16.8ms | **1016.8ms**（回合起始一次 commit 卡顿） |
| delegate | 861 | 8.35ms | 16.91ms | **991.8ms**（同上） |

> 判据取「节点可见后的前两个**采样帧**」= 下界（真实显示器前两帧 ≤ 观测两帧）。

### 共享面（重要，另报）

- **共享核 4096 于 00:49:56 之后失效**：`kernel_instance.json` `state=degraded`、pid 34132 不存在；桥 `/healthz` `kernelChannel=down`；app log `00:50:39 shared kernel not ready` / `00:50:59 kernel fetch 502`。
- **本轮未重启 / 未停止 / 未替换** 4096 或 8770；guardian(8348) 仍在。
- **恢复（更正，追加）**：00:57:06 共享核由 **kernel guardian 自愈**（generation 2→3，pid **32628**，`state=ready`，`/api/health` → `{"healthy":true}`）；**非本批任何动作**。桥 8770 owner 39560 全程不变（`cleanup.json#post_recovery`）。
- 失效发生在**三案 + 委派案取证完成之后**；唯一受影响的是辅助重跑（已单列、verdict 不采用）。
- 桥 8770 全程 owner=39560 不变。

### 清理

- 自起 PID（含子进程）逐一精确停止：electron 14920/32612/39740/45048/45200/21044、esbuild 41052、node 29620、conhost 29412/25044、launcher 35264（退出时已不在）。
- 5197/9357/23357 → **closed**；free 6514MB → 10288MB。
- **未触碰** 8770（owner 39560 不变）；**未触碰** 未授权进程。
