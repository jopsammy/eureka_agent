# f27 · W1-INFRA · r7 live（真无 overlap + 相位单源）· offset 24

> 执行者：GL-S5-W1-INFRA / live 合窗叶
> 日期：2026-11-03（资源窗口 05:06–05:24；同一 dev 实例，f34 之后）
> 实例：vite 5197 / cdp 9357 / api **23357**；共享核 4096 owner **36228** / 桥 8770 owner **39560**（只 attach，未重启/未停机/未替换）
> 三值口径：`已闭合` / `未闭合` / `当前不可判定`；不放宽判据、未观测不判绿
> 写面：仅 `test_reports/f27/**`（+ `test_reports/f34/**` 本窗证据）；未改产品代码 / cherry / `public/**` / `.eureka/**` / `AGENTS.md` / git

---

## 1. 结论（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| **同帧替换（核心：同现帧数=0）** | **已闭合（绿）** | ghost 可见 **3** 帧（`ses_e61e6650…:ses_e61e65825…`）；`ghost=1 & real=1` 的采样帧数 = **0**；`data-r9-swap-ghost` 全程 **0**；下一 rAF `ghost=0` |
| **同帧替换（替换帧 / 边界 / gap-ms）** | **未闭合（红）** | 真实子节点在 ghost 结束后 **4 帧**才出现（空窗 4 帧，>1 帧边界）；**无 `data-r9-swap-mode` 替换标记**，产品 `gap-ms` 属性缺失；gap-ms 由真实 rAF 时间戳复算 = **75.0ms**（非常量） |
| **根相位完整序列** `idle→preparing→working→idle` | **已闭合（绿）** | 工具回合实测完整序列（idle 107 / preparing 272 / working 14）；纯文本回合出现 **preparing**（257/447 帧），但无 working（见 §4.3） |
| **panel / chip 相位单源** | **已闭合（绿）** | 工具回合 393 帧、纯文本 4000 帧逐帧比对，**mismatch=0** |
| 器械自检 | **OK** | `selfcheck/SELFCHECK.json` `ok=true` |
| 红先证 | **OK** | RED 7/7 全部 `AssertionError` + GREEN 12/12 通过（`selfcheck/red_first_live.json`） |

---

## 2. 资源门（AGENTS §4.16）

| 时点 | FreePhysicalMemory (MB) | 判定 |
|---|---|---|
| 本窗最低（swap-pre） | **7256** | ✅ ≥6144 |
| phase 各轮 | 7544–7868 | ✅ |
| swap 各轮 | 7256–8144 | ✅ |
| 是否触发 `<6144` 停手 | **否** | 未停手 |

- 单案墙钟：swap ping 90.4s / fast 90.9s / mid 90.5s；phase 纯文本 60.3s / 长文本 59.8s / 工具回合 8.2s（均 <5min）
- 装置无窗；`node.exe` 经 Python `subprocess`；rAF 采样（非外部轮询）

---

## 3. 同帧替换（swap）

### 3.1 主运行（ping；`swap_frames.json` / `swap_frames_raw.json`）

- 提示词：委派 1 个全新 `general` 子代理执行 `ping -n 8 127.0.0.1`；nonce 注入；DOM echo `in_dom=true`
- 根：`session_1793653837932_6xsyuyzac`；子：`session_1793653843971_nfehvgyl2`
- intent 时间线（产品 `__R9_INTENT_TIMINGS__`，真实时间戳）：`intentAt` → `revealedAt` **+352ms** → `startAt` **+557ms**（start−intent 557ms；reveal−intent 352ms）
- 逐帧关键序列（rAF，节选）：

| 采样 idx | t (ms) | ghost | real child | swapMark | pending | 说明 |
|---|---|---|---|---|---|---|
| 419 | 899335.3 | 0 | — | 0 | 0 | 注入后等待 |
| 420 | 899460.3 | **1** | — | 0 | 1 | ghost 首次可见 |
| 421 | 899668.6 | **1** | — | 0 | 1 | ghost 可见 |
| 422 | 899818.7 | **1** | — | 0 | 1 | ghost 最后可见 |
| 423 | 899835.3 | 0 | — | 0 | 0 | start 帧：ghost 撤下（无真实节点） |
| 424–426 | 899860–899885 | 0 | — | 0 | 0 | **空窗 3 帧** |
| **427** | **899893.7** | 0 | **`session_1793653843971_nfehvgyl2`** | **0** | 0 | 真实子节点首次出现（无 swap 标记） |
| 428 | 899935.3 | **0** | 同 | 0 | 0 | 下一 rAF ghost=0 |

- 判据：

| 判据 | 实测 | 三值 |
|---|---|---|
| ghost 可见帧序列 | **3** 帧（visible） | ✅ |
| **同现帧数**（ghost=1 且 real=1） | **0** | ✅ |
| 替换帧（真实节点出现） | idx 427（ghost=0） | ✅（出现） |
| `data-r9-swap-mode` 替换标记 | **无**（全程 0 个带 swapMode 的节点） | ❌（红） |
| 空窗帧数（ghost 结束→真实出现） | **4** 帧（423–426） | ❌（>1 帧边界；<97） |
| 下一 rAF `ghost=0` | idx 428 ghost=0 | ✅ |
| **gap-ms**（产品属性） | **缺失**（无替换标记） | ❌（红） |
| **gap-ms**（真实时间戳复算） | **75.0ms** = `first_real_child.t(899893.7) − last_ghost.t(899818.7)`；来源 = rAF 采样时间戳 | ✅（非常量） |
| `data-r9-swap-ghost` | 全程 **0** | ✅ |

**判定**：核心「真无 overlap」**已闭合**（同现 0 帧、第三态 0）；但「同帧替换」的替换标记 / gap-ms 属性 / ≤1 帧边界**未达成**（红）。根因候选：start 帧先到（+557ms）时 ghost 被撤下，真实节点由 `useDelegatedSessions` 晚 4 帧到达；`planReplacement` 在 real 出现时 `prevRendered` 已空（ghost 上一 commit 被移除）⇒ 不产生 `marks`，optimistic child 未在 start 同 commit 渲染。**本叶只验证不改码。**

### 3.2 辅助运行（fast / mid；ghost 未观测）

| 运行 | 提示词 | 帧数 | ghost 帧 | 替换标记 | 判定 |
|---|---|---|---|---|---|
| `run_swap_fast/` | 子代理 `echo r7-swap-fast` | 4000（capped） | **0** | 0 | ghost 窗口未观测（子代理完成过快） |
| `run_swap_mid/` | 子代理 `python -c "time.sleep(2)"` | 4000（capped） | **0** | 0 | ghost 窗口未观测（同） |

**透明登记**：只有 ping 运行观测到 ghost；fast/mid 不判绿、不冒充「ghost→real」。三运行均 `data-r9-swap-ghost=0`。

---

## 4. 根相位（phase）

### 4.1 工具回合（主运行；`phase_sequence_tool.json` / `phase_frames_raw_tool.json`）

- 提示词：执行 bash `echo r7-phase-tool-<nonce>` 后汇报（真实工具回合）
- 相位计数：`idle=107 / preparing=272 / working=14`
- 转换：`idle → preparing → working → idle`（**连续完整序列**）
- panel/chip：393 帧逐帧比对，**mismatch=0**；`data-r9-root-phase` 与 `data-r9-entry-phase` 每帧一致

### 4.2 纯文本回合（`phase_sequence.json` / `phase_frames_raw.json`）

- 提示词：只回复一句话（不调用工具、不委派）
- 相位计数：`idle=3743 / preparing=257`；转换 `idle → preparing → idle`
- **`preparing` 已出现**（满足「纯文本回合须出现 preparing」）；无 `working`
- panel/chip：4000 帧逐帧比对，**mismatch=0**

### 4.3 纯文本长回复（`phase_sequence_puretext_long.json`）

- 提示词：约 200 字介绍 GIL（不调用工具、不委派）
- 相位计数：`idle=3553 / preparing=447`；转换 `idle → preparing → idle`；无 `working`；mismatch=0
- **观察**：纯文本回合（两次）只到 `preparing`，`working` 未出现；`working` 仅在工具回合（`rootTurn.toolCount>0` 证据）出现。按任务口径「完整序列」已在工具回合闭合；纯文本的 `preparing` 要求已满足。**不把纯文本缺 working 判为绿，也不据此改判完整序列。**

---

## 5. 器械自检与红先证

### 5.1 器械自检（`selfcheck/SELFCHECK.json`，`ok=true`）

| 项 | 证据 |
|---|---|
| cdp_connected / anchor_hit / panel_open / composer_ready | true |
| injection_readback（swap / phase pure / phase tool） | `in_dom=true`、textarea 清空 |
| rAF 帧已捕获 | swap 4000 / phase pure 4000 / phase tool 393 / long 4000 |
| ghost 帧已捕获 | 3 帧（ping） |
| phase preparing 已捕获 | 纯文本 257 帧 |
| phase 完整序列已捕获 | 工具回合 `idle→preparing→working→idle` |
| panel/chip 已逐帧比对 | 工具 393 / 纯文本 4000 |
| timeOrigin 稳定 | true（`PRECHECK.json`） |

采样健康（`selfcheck/sampling.json`）：swap P50 ~8.3ms / P95 ~16.8ms；phase 同量级；rAF 实际运行。

### 5.2 红先证（两跑制，`selfcheck/red_first_live.json`）

- RED **7/7** 全部抛 `AssertionError`：overlap>0 / ghost 帧==0 / `data-r9-swap-ghost` 存在 / 97 帧空窗 / preparing==0 / 完整序列 false / panel-chip mismatch>0
- GREEN **12/12** 通过：ghost 可见 / 同现 0 / 第三态缺失 / 下一 rAF ghost=0 / gap-ms 真实时间戳复算 / 纯文本 preparing / 工具回合完整序列 / panel-chip 一致（工具+纯文本）/ 注入 readback
- 器械自检 `ok=true`；`red_first_ok=true`
- **产品红另记**（不混入器械红先证）：`replacement_frame_observed=false`、产品 gap-ms 属性缺失、空窗 4 帧 >1 边界。

---

## 6. 证据索引

| 文件 | 内容 |
|---|---|
| `PRECHECK.json` | 前置检查 + 各运行索引 |
| `swap_frames.json` / `swap_frames_raw.json` | ping 运行：ghost 3 帧、同现 0、替换标记缺失、空窗 4、gap-ms 75.0ms |
| `run_swap_fast/`、`run_swap_mid/` | 辅助 swap 运行（ghost 0，未判绿） |
| `phase_sequence.json` / `phase_frames_raw.json` | 纯文本回合（preparing 257，panel/chip 0 mismatch） |
| `phase_sequence_tool.json` / `phase_frames_raw_tool.json` | 工具回合（完整序列，panel/chip 0 mismatch） |
| `phase_sequence_puretext_long.json` | 纯文本长回复（preparing 447，无 working） |
| `selfcheck/SELFCHECK.json`、`sampling.json`、`red_first_live.json` | 器械自检 / 采样 / 红先证 |
| `probe_r7_live.py`、`analyze_r7.py`、`run_*.py` | 探针与判据脚本（只读） |

---

## 7. 未闭合项（append）

| # | 项 | 三值 |
|---|---|---|
| R7-1 | 同帧替换的**替换标记 / gap-ms 属性 / ≤1 帧边界** | **未闭合（红）**——start 先到、real 晚 4 帧；无 `data-r9-swap-mode` |
| R7-2 | 纯文本回合无 `working`（两次） | **观察项**——`working` 仅在工具回合出现；`preparing` 已出现 |
| R7-3 | fast/mid swap 运行 ghost 窗口 = 0 帧 | **观察项**——ghost 可见性依赖 intent→start 时序；不判绿 |

---

## 8. 清理与共享面

- 清理统一见 `test_reports/f34/w1_live/fix_r3_live/cleanup.json`（同一 dev 实例，f34+f27 合窗）
- 按自起 launcher 27332 子树 + 端口 owner 精确 PID 逐一 `terminate`（**未 `/T`、未按名**）；launcher 自退
- 三端口 5197/9357/23357 **FREE**；共享核 4096 owner **36228** / 桥 8770 owner **39560** / 人类 23333 owner **38440** 前后不变；`cleanup.json` verdict = **PASS**
- 本阶段未触 4096/8770（只读 attach）；未 kill 他线会话
