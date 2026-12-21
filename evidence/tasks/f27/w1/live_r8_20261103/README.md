# f27 · S5 W1 · r8 live 复测（offset 25 / dev-25 / 2026-11-03）

> 承接：`test_reports/f27/w1/design_gap_close/r8/`（离线 RED→GREEN + r7 帧回放 `hole=0 / coexist=0 / gapFrames=1 / gapMs=8.4`）。
> 本轮只补 **live 机判证据**：不改产品代码、不碰 `public/**` / `.eureka/**` / cherry 本体、不 git 提交。
> 执行者：f27 live 复测叶；环境 `EUREKA_SPECTRUM_OFFSET=25`（vite 5198 / cdp 9358 / api 23358）。

## 0. 三值结论（先给答案）

| # | 判据 | 三值 | 核心证据 |
|---|---|---|---|
| 1 | **同帧**：旧表示（ghost）消失 与 新表示（real child）出现同帧；同现=0；空窗 ≤16.7ms（或帧阈值） | **已闭合** | r4/r5 两跑：`coexist=0`、`hole_frames=0`、`hole_ms=8.3/8.2ms`、`data-r9-swap-mode=same-frame`、`gapFrames=1`（时间差复算，非常量）；MutationObserver 逐 commit：替换 commit **同一批** `removed>0 && added>0`；`empty_commits=0` |
| 2 | **相位单调**：`preparing→…→working` 不倒退、单源 | **已闭合** | t1/t2 两回合均 `idle→preparing→working→idle`；`working` 证据 = `assistantText`；panel `data-r9-root-phase` 与 chip `data-r9-entry-phase` 逐帧 **0 mismatch**（335 / 343 帧）；代码侧 `deriveRootPhase` 仅 1 处调用、panel 不重算 |
| 3 | **reload ⇒ working**（器械自检 `timeOrigin` 变 + `nav_type=reload`） | **未闭合（红）** | 自检通过（`timeOrigin` 变、`navType=reload`、注入在核可检索）；但 reload 后观测到的 `working` 是 **stale 假阳性**：窗口起点在核回合结束之后 **+5401.4ms**，且 reload 会中断在飞回合（2 例工具 `interrupted`）。preparing 未闪（0 帧） |

> 口径注：本轮“同帧”= **ghost（旧表示）→ real child node（新表示）在同一 commit 完成替换**（与 r6/r7/r8 既有判据同源；`design_gap_close/r8` 即此语义）。`hole` 指「既无 ghost 也无 real child」的帧/commit。

## 1. 环境与纪律

| 项 | 值 |
|---|---|
| offset / 端口 | `EUREKA_SPECTRUM_OFFSET=25`；vite **5198** / cdp **9358** / api **23358**（`runtime_ports_dev-25.json`） |
| 启动 | `python start_dev.py --no-kill`（launcher pid 9780，`DEV_START.json`）；dev 读 module12 **src**（alias 指 `src/index.ts`），r8 代码即当前态 |
| 共享面 | 核 4096（owner 30864）、桥 8770（owner 25880）**attach 只读，未重启/未停止**；人类 Cherry 23333（owner 3620）未触 |
| 资源 | 起点 avail **13971MB**（gate 要求 ≥8500）；全程最低 **11288MB**（>6144）；单次 case 8.4–89.5s（<5min） |
| 写面 | 仅 `test_reports/f27/w1/live_r8_20261103/**` + `.trae/specs/s5-finalization/tasks.md` f27 行 + `current-note.md`；**未写产品代码** |
| 器械 | node 经 Python subprocess；子进程 `0x08000000` 无窗；探针只读 DOM + MutationObserver |

环境闸门：`ENV_GATE.json`（checks 全 true）。前置：`PRECHECK_swap/phase/reload.json`（`anchor_hit_gt_0=true`、`composer_ready=true`、CDP 连的是本实例 9358）。

## 2. 同帧（swap）— 已闭合

抓取方式：`tools/probe_live_r8.py --case swap`，注入真实提示词委派 `general` 子代理（`ping -n 8`）。观测器两路：
- **rAF 逐帧**（`window.__r6Probe`，本机 ~120Hz，dt≈8.3ms）；
- **MutationObserver 逐 commit**（`window.__r8CommitProbe`，无 rAF 跳帧盲区）。

| 轮次 | ghost 帧 | 同现帧 | 空窗帧 | 空窗时长 | `same-frame` 标记 | gapFrames | gapMs(产品) | 结论 |
|---|---|---|---|---|---|---|---|---|
| run1 | 7 | 0 | 0 | 33.1ms¹ | ✓ | 1 | 45.4 | 绿（无 commit 日志） |
| r2 | 0 | — | — | — | — | — | — | **不判定**（ghost 未观察²） |
| r3 | 0 | — | — | — | — | — | — | **不判定**（ghost 未观察²） |
| **r4** | 7 | **0** | **0** | **8.3ms** | ✓ | 1 | 59.2 | **绿** |
| **r5** | 5 | **0** | **0** | **8.2ms** | ✓ | 1 | 45.7 | **绿** |

¹ run1 的 33.1ms 是采样盲区（rAF 在提交密集处跳了 3 个 tick），仍 `hole_frames=0`；r4/r5 无此问题。
² 该轮 `intentAt→startAt=75/115ms < GHOST_REVEAL_DELAY_MS(150)`，`revealedAt=null`，`ingestStart` 直接移除 hidden ghost ⇒ DOM 从未出现 ghost（非产品缺陷，见 §6 限制）。

r4 关键帧（完整表 `FRAME_TABLES.md` / `swap_frames_table_r4.csv`）：

```
idx  t(ms)      dt      ghost  real child                       mark  phase
392  404576.7   8.2     1      -                                0     working/working
393  404585.2   8.5     1      -                                0     working/working
394  404593.5   8.3     0      session_1793675961105_hp27izrp9  1     working/working   <- 同帧替换
395  404652.0   58.5    0      同上                              1     working/working
```

逐 commit（`swap_commit_log_r4.json`，同批增删 = 同一 commit）：

```
i    t(ms)      ghost  child                            mark        +added  -removed
17   404442.9   1      -                                -           0       1
18   404544.6   0      session_1793675961105_hp27izrp9  same-frame  10      6        <- 替换 commit 同批
```

判定（两跑均成立，`RED_FIRST.json` 中 13 项/轮，绿 26/26）：
- 同现 = **0**（帧级 + commit 级）；
- 空窗 = **0 帧 / 0 commit**；最后一帧 ghost → 首帧 real = **8.3ms / 8.2ms ≤ 16.7ms**；
- 替换标记 `data-r9-swap-mode="same-frame"`，`gapFrames=1`、`gapMs` 由 frame/`performance.now()` 差复算（非 0 常量）；
- 下一 rAF `ghost=0`；`[data-r9-swap-ghost]` 全程 0。
- **产品 `gapMs`（45.7/59.2ms）语义**：相邻**渲染 commit** 间隔（ghost 持续绘制直到替换 commit），**不是空窗**；空窗以帧/commit 级 `empty=0` 与 `last_ghost→first_real ≤16.7ms` 判定。

**变异证据**（同一次 r4）：replacement commit 的 MutationObserver 批内 `added=10 / removed=6` ⇒ ghost 移除与 real 插入在同一 commit（强于“同帧”，是同一 microtask 批）。

## 3. 相位（phase）— 已闭合

`tools/probe_live_r8.py --case phase` 连跑两个真实回合（t1 新会话 / t2 同会话第二回合，覆盖「第二回合 preparing 被吞」回归）。

| 轮次 | 采样帧 | 序列 | preparing/working 帧 | panel=chip | 证据 |
|---|---|---|---|---|---|
| t1 | 335 | `idle→preparing→working→idle` | 233 / 12 | **0 mismatch** | `working` 时 `data-r9-root-phase-evidence=assistantText` |
| t2 | 343 | `idle→preparing→working→idle` | 235 / 12 | **0 mismatch** | 同上 |

- 单调：无 `working→preparing`；无 `preparing→idle→(preparing|working)` 抖动；`working→idle` 为回合正常结束（`REANALYZE_phase.json` 记录修正后的判据）。
- **单源**：live 逐帧 panel/chip 完全一致（0/678 mismatch）+ 静态：`ClusterTreeTrigger.tsx` 内 `deriveRootPhase(` 仅 **1** 处调用，同一个 `rootPhase` 同时喂 chip（`phase={rootPhase}`）与 panel（`rootPhase={rootPhase}`）；module12 Panel 不重算（`RED_FIRST.json.static_single_source`）。
- 注入可核检索：t1/t2 的 nonce 在核 `/session/{id}/message` 中命中（`kernel_lookup.found=true`）。

## 4. reload ⇒ working — 未闭合（红：working 为 stale 假阳性）

`tools/probe_live_r8.py --case reload`：先等到 `working`（回合真在跑），再 `Page.reload`；用 `Page.addScriptToEvaluateOnNewDocument` 预载 rAF 采样器（reload 后从首帧开始采）。

### 4.1 器械自检（全部通过）

| 项 | 值 |
|---|---|
| `timeOrigin` 变 | `1793676269023.6 → 1793676375544.3`（`reload_case.json`） |
| `nav_type` | **`reload`**（preload sampler `meta.navType`） |
| 采样帧 / 锚点 | 3837 帧；reload 后首个锚点 t=2524.3ms；`final_dom_dump.json` `r9Hits=3` |
| 注入 / 会话 | DOM echo `in_dom=true`；核 `/session/{id}/message` 命中 nonce |
| preparing | reload 后 **0 帧** |

### 4.2 红：`working` 与核运行态不一致

- **post-reload 序列**：`idle→working→idle`；`working` 11 帧 / 983.6ms。
- **核侧对齐**（`reload_kernel_alignment.json`）：

```
nav timeOrigin(epoch)       1793676375544.3
kernel assistant completed  1793676375576      (回合在 reload 边界结束)
working window (epoch)      1793676380977.4 → 1793676381961.0
working 起点晚于回合结束     +5401.4ms
verdict                     working_blip_is_stale
```

- **reload 会中断在飞回合**（4 次试验，`reload_trials_summary.json`）：
  - trial1：`bash` tool `status=error / interrupted=true`，`end` = reload+0.31s；
  - trial3：`task` tool `status=error / interrupted=true`，`end` = reload+0.30s；
  - trial2/4（纯文本）：assistant `completed` 恰好落在 reload 边界（+32ms / +40ms）。

⇒ **「reload 时回合仍在跑」这一前提在本环境不可构造**：reload 中断回合；随后 busy-replay 依据滞后运行态把 `loadingByTopic` 置 true，约 1s 后被历史加载 `finally` 清回 false，形成 **0.9–1.0s 的假 `working`**。因此不能判「reload 后状态正确回 working」为绿；按三值记 **未闭合（红：观测到的 working 不具真实运行态支撑）**。

> 未闭合根因两段：① reload 中断在飞回合（renderer 卸载/请求 owner 中断）→ 无「仍在跑」可回 working；② busy-replay 与 GetHistory finally 的竞态产生 stale working 窗口（与 f34 已知 mirror 滞后同源）。
> 建议（供上级/人类裁定，不在本叶实施）：reload 语义需与「reload 是否应保留回合」一并定义；若保留，则必须由核/main 侧持有回合并在 reload 后恢复 running，否则 `reload⇒working` 的产品语义不可达。

## 5. 红先证（每条判据：反事实 + 正向，两跑）

`tools/redfirst.py` → `RED_FIRST.json`（每判据跑 2 次：GREEN=`assert 事实` 必过；RED=`assert 反面` 必 `AssertionError`）。

| 组 | 判据数 | 红先证成立 | 产品成立 | 产品红 |
|---|---|---|---|---|
| swap（r4+r5，13 项/轮） | 26 | 26 | 26 | 0 |
| phase（t1+t2，7 项/轮） | 14 | 14 | 14 | 0 |
| reload（11 项） | 11 | 9 | 9 | **2** |
| static 单源（3 项） | 3 | 3 | 3 | 0 |
| **合计** | **54** | **52** | **52** | **2** |

产品红 2 项均在 reload：`working_holds_ge_1000ms`（983.6ms，未达 1s 稳定窗）、`working_window_not_stale`（起点晚于回合结束 5401.4ms）。
判据缺陷 = **0**（没有「恒真判据」）。

## 6. 已知限制（如实登记）

1. **ghost 可观测性有前置条件**：`intentAt→startAt` 必须 ≥150ms（`GHOST_REVEAL_DELAY_MS`）。5 次 swap 中 r2/r3 因 75/115ms 且 `revealedAt=null`，DOM 从未出现 ghost ⇒ 该两轮**不判定**（不是产品红）。
2. **rAF 采样存在跳帧盲区**（主线程繁忙时 dt 可达 100–200ms），故引入 MutationObserver 逐 commit 作为第二观测面；`hole_ms` 被判为负载敏感量，以 `hole_frames=0` + `empty_commits=0` 为主判据。
3. **reload 场景受环境行为限制**（§4.2）：CDP `Page.reload` 与真实 Ctrl+R 同属 renderer 卸载，本环境会中断在飞回合。
4. 本轮未做 L5 故障注入与模型行为层（不属本叶范围）。

## 7. 复算入口（全部只读）

```powershell
python test_reports/f27/w1/live_r8_20261103/tools/env_check.py          # 环境闸门
python test_reports/f27/w1/live_r8_20261103/tools/start_dev25.py        # 起 offset-25 dev（attach-only）
python test_reports/f27/w1/live_r8_20261103/tools/probe_live_r8.py --case swap  --tag r6
python test_reports/f27/w1/live_r8_20261103/tools/probe_live_r8.py --case phase
python test_reports/f27/w1/live_r8_20261103/tools/probe_live_r8.py --case reload
python test_reports/f27/w1/live_r8_20261103/tools/finalize.py           # 从原始帧重算三判据
python test_reports/f27/w1/live_r8_20261103/tools/redfirst.py           # 54 判据两跑
python test_reports/f27/w1/live_r8_20261103/tools/make_tables.py        # 逐帧/逐 commit 表
python test_reports/f27/w1/live_r8_20261103/tools/reload_alignment.py   # working 窗口 ↔ 核回合对齐
```

## 8. 文件索引

| 文件 | 内容 |
|---|---|
| `ENV_GATE.json` / `DEV_START.json` | 环境闸门 / 启动与端口事实 |
| `PRECHECK_{swap,phase,reload}.json` | 每 case 器械前置（锚点、composer、CDP 口） |
| `swap_case{,_r2..r5}.json` / `swap_frames_raw*.json` / `swap_commit_log_r*.json` | swap 原始帧与逐 commit 日志、核 nonce 检索、注入回读 |
| `FRAME_TABLES.md` / `swap_frames_table_r4.csv` / `swap_frames_table_r5.csv` / `phase_t*_frames_table.csv` / `reload_frames_table.csv` | **逐帧表 / 逐 commit 表** |
| `phase_t{1,2}.json` / `phase_t{1,2}_analysis_v2.json` / `REANALYZE_phase.json` | 相位两回合 + 修正后判据 |
| `reload_case.json` / `reload_frames_raw.json` / `reload_kernel_alignment.json` / `reload_trials_*` | reload 证据与核对齐、4 次试次核记录 |
| `FINAL_ANALYSIS.json` / `RED_FIRST.json` | 三判据最终重算 / 54 项红先证 |
| `swap_replacement.png` / `swap_end.png` / `phase_t*_end.png` / `final_page.png` / `final_dom_dump.json` | 截图与 DOM dump |
| `tools/**` | 本轮探针与复算脚本（只读产品） |
| `dev25_cleanup.json` | 收尾（精确 PID 停止 + 端口 FREE + 共享 owner 不变） |

## 9. 收尾

见 `dev25_cleanup.json`：按自起 launcher/端口 owner 精确 PID 停止（未 `/T`、未按名），5198/9358/23358 全 FREE；共享核 4096 / 桥 8770 / 人类 Cherry 23333 owner 前后不变。
