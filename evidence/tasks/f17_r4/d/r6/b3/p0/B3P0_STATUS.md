# B3-P0 STATUS —— 主线程占用插桩实锤（F17 R7-B3 批 · 观测先行）

> 2026-10-08 · 主线程（人类 2026-10-08「继续推进 F17 攻坚」指令后执行）
> 性质：**纯测量（零产品码）**；判据 = 因果实锤（非相关推断）；波普尔纪律（红先证 + 器械自检）
> 结论：**H1 成立（绿·实锤）** —— 状态道提交（updateOneBlock → React commit）在**主线程**产生 **longtask（p50 121ms）**，
> 直接**顶掉显示道帧拍**（跨-uob 帧间隙 127ms vs 无-uob 8.1ms，**15.7×**）⇒ 显示更新被拖到 ~148ms。

## 1. 器械（本批新增，test_reports/** 域，零产品码）

| 件 | 作用 |
|---|---|
| `b3_instrument.py` | 在 P4 基座仪器上**纯追加**：`lt`（longtask 全序列）+ `uob3`（每次 updateOneBlock 派发 `[t_pre,t_sync]`）+ 受控实验参数（agent 请求体注入 `thinking:{type:disabled}`，探测级） |
| `b3_run_one.py` / `b3_seq.py` | P4 编排基座（p4_lib/p4_judges/p4_analyze）复用 + 仪器覆盖 + 证据域重定向 b3/p0（不污染 b2/p4） |
| `b3_p0_analyze.py` | 器械自检 + 红先证两跑制 + H1 判据（跨-uob 帧间隙 vs 无-uob；longtask 覆盖） |

## 2. 观测环境（如实登记）

- 实例：offset 口（vite 5175 / cdp 9334 / api 23335 / kernel 4100 / bridge 8772）；env-check raf≈114.7→120/s（**非节流**）；quiescent OK。
- **他路基线实例在场**（shared 5173/9333/8770/23334：electron-vite pid 19996 + electron 14540 + bridge 19800）——非本会话；本实例 offset 隔离共存（§4.15）；守卫对本 run 记录 = 外因（非本会话触碰）。
- **受控实验参数**：`deepseek-flash` 现默认**超长思考**（实测 2000 reasoning / 0 content，finish=length ⇒ 会话空回复）⇒ 探测级 fetch 包装显式注入 `thinking:{type:disabled}`（4/4 轮生效 `thinking_off=4`）。此参数**两臂一致**、不影响「状态提交 busy ↔ 显示间隙」测量；如实登记。
- valid=1/4 轮（r4 reply_len=6430，139 提交，427 可见更新）——**实锤信号决定性强**（139/139 提交均被 longtask 覆盖），样本量对其余判据（分布）有限。

## 3. 因果链（B3P0ON r4，页钟 ms）

| 量 | 值 |
|---|---|
| 状态提交 `uob` 间隔（150ms 节流） | p50 **155.8** / p95 192.6 |
| 提交**同步派发**耗时（uob3） | p50 **4.0** / p95 5.8 / max 17.4 ⇒ 派发本身轻 |
| 提交引发 **longtask**（主线程 busy） | n=142, dur p50 **121.0** / p95 154.9 / max 327.0 |
| **139/139** 提交被 longtask 覆盖 | mean over-uob maxdur = **124.1ms** |
| 跨-uob **rAF 帧间隙** | p50 **127.0** / p95 162.3 |
| 无-uob rAF 帧间隙 | p50 **8.1** / p95 10.4 |
| delta→可见（含 uob） | p50 **148.1** / p95 345.6 |
| delta→可见（无 uob） | p50 **11.9** / p95 40.8 |

**判读**：同步派发轻（4ms）⇒ 重活 = 派发后调度执行的 **React 渲染/提交**（longtask 121ms）；该 longtask 与提交一一对应（139/139），并在帧拍上表现为 127ms 的帧间隙 ⇒ **显示道被状态道提交阻塞**（单主线程物理因果）。显示道本身极健康（无-uob 时 8.1ms≈120Hz）。

## 4. 器械自检 + 红先证（波普尔）

- **器械自检**：raf 在场且有序、uob/uob3/lt/muts/arr 全在场、raf 速率 35.5/s（未节流）⇒ `ok=true`（观测动作确实发生）。
- **红先证两跑制**：RED（反事实「跨-uob 帧间隙 ≤16.7ms」）→ **AssertionError 如实触发**（127.0>16.7）；GREEN（正向「跨-uob ≫ 无-uob」）→ **成立** ⇒ 判据非恒真。`redfirst=PASS`。

## 5. H1 判定

**绿（实锤）**：`ratio = 15.68×`，`occluded_ms = 118.9`，longtask 覆盖 139/139。
⇒ **瓶颈定位收敛**：不是「到达慢」「显示道慢」「桥攒批」，而是**状态道提交的 React 渲染在单主线程上顶掉显示道帧拍**。此为 B3-P1 刀口设计的实锤输入。

## 6. 产物索引

| 件 | 位置 |
|---|---|
| run 原始（含 instrument_dump） | `runs/B3P0ON/run_B3P0ON.json` |
| 分析（selfcheck+H1+metrics） | `_b3p0on_analysis.json` |
| 运行台账 | `B3P0_RUNS_STATUS.md` |
| 编排 stdout | `_b3p0on.out.log` |

## 7. 未闭合 / 待定

- 分布样本量（valid 1/4）：H1 因果已实锤（决定性）；**分布类判据**（p95 分位稳定性）待更多有效轮（模型思考参数稳定性问题）。
- OFF 臂（fastLane=off）未跑：B3-P0 为观测轮，因果由 longtask 实锤；OFF 对照留 B3-P3 受控复验。
- 接续入口 = **B3-P1 刀口设计**（基于「提交 React 渲染 121ms 顶掉显示」）。
- **归因更正（v2，CPU Profiler 活跃窗）**：主因 = **广泛 React 重渲染**（`createElement/jsx` ~8.5% + react-dom dev 仪表 `performance.measure` **32.7%**），**markdown 系仅 0.3%（非主因；更正 st1b v1 单位误读）**；`measure` 疑为 dev 构建仪表（confound，待区分 dev/产品）。详见 `B3P1_DESIGN.md §3ter`。
