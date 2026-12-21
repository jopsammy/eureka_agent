# f27 · W1-INFRA · r6 live（同帧替换 + 根相位）· offset 24

> 执行者：GL-S5-W1-INFRA / live 合窗验证叶
> 日期：2026-11-03（资源窗口 03:45–03:50；同一 dev 实例，f34 之后）
> 实例：vite 5197 / cdp 9357 / api **23357**；共享核 4096 owner **36228** / 桥 8770 owner **39560**（只 attach，未重启/未停机/未替换）
> 三值口径：`已闭合` / `未闭合` / `当前不可判定`；不放宽判据、未观测不判绿
> 写面：仅 `test_reports/f27/**`（+ `test_reports/f34/**` 本窗证据）；未改产品代码 / cherry / `public/**` / `.eureka/**` / `AGENTS.md` / git

---

## 1. 结论（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| **同帧替换**（ghost 可见 → 替换 commit → 下一 commit ghost=0） | **已闭合（绿，seam 标定）** | seam 800ms 下：ghost 可见 **37** 帧；替换 commit `swapFrame=783`（ghost=1 + 真实节点 `session_1793648976335_cnd123f20` + `data-r9-swap-mode="same-frame"` / `gap-frames=0` / `gap-ms=0`）；下一 commit `ghost=0`；空窗 **0** 帧（<97）；`data-r9-swap-ghost` 全程 **0** |
| 同帧替换（**无 seam** 同提示词） | **未观测到 ghost（观察项）** | 4000 帧内 `ghostCount=0`、`pendingIntents=0`、无 swap 标记；真实子节点直接出现（`session_1793648823794_qm6o7nzdi`） |
| **根相位** `idle → preparing → working → idle` | **未闭合（红）** | 两次纯文本回合均 **无 `preparing`**：turn1（新会话）= `idle→working→idle→working→idle`（idle 88 / working 365 / preparing **0**）；turn2（复用会话）= `idle→working→idle`（idle 143 / working 411 / preparing **0**）；`data-r9-root-phase-evidence=assistantText` 在首个 working 帧即存在 |
| 器械自检 | **OK** | 见 §4；`selfcheck/SELFCHECK.json` `ok=true` |
| 红先证 | **OK** | 9 RED 全部 `AssertionError` + 12 GREEN 全过（`selfcheck/red_first_live.json`） |

---

## 2. 前置（PRECHECK.json）

- CDP 9357 连接成功；页面 `http://127.0.0.1:5197/#/agents`；`navType=navigate`；`visibility=visible`
- 面板 `[data-cluster-panel-root]` 存在且打开；`[data-r9-entry-chip]` 命中；`data-r9-root-phase` 可读
- 输入框（composer）存在；`timeOrigin` 前后稳定（`timeOrigin=1793648247507.7`）
- 资源：phase-pre 9310/9054MB；swap-pre 8957–9061MB；最低 8647MB（≥6144，未停手）
- 单案墙钟：phase turn1 10.3s / turn2 7.9s；swap no-seam 91.4s / seam 91.5s（均 <5min）

---

## 3. 同帧替换（swap）

### 3.1 seam 标定运行（`swap_frames.json` / `swap_frames_raw.json`）

- 提示词：委派 1 个全新 `general` 子代理执行 `ping -n 8 127.0.0.1`；nonce 注入；DOM echo `in_dom=true`
- **测试 seam**：`window.__R9_GHOST_START_HOLD_MS__ = 800`（源码明示「仅测试/标定」；只延后 `subagent-start` 消费，不改产品代码/核行为）。证据标注为 seam 标定。
- 逐帧原始序列（rAF 采样，节选）：

| 采样 idx | t (ms) | ghost | nodes | swapMark | pendingIntents | 真实节点 swap 属性 |
|---|---|---|---|---|---|---|
| 457 | 729486.5 | 1 | 1 | 0 | 1 | — |
| 462 | 729569.6 | 1 | 2（真实子节点出现） | 0 | 1 | 无 swap 标记（hold 期） |
| 491 | 730036.5 | 1 | 2 | 0 | 1 | 无 |
| **492** | **730044.8** | **1** | **2** | **1** | **1** | `same-frame` / gap-frames `0` / gap-ms `0` / swapFrame `783` / swapGhostFrame `783` / swapChild `session_...cnd123f20` |
| **493** | **730069.7** | **1** | **2** | **1** | **1** | 同上（**同一 commit `swapFrame=783` 被 rAF 采样两次**） |
| **494** | **730078.1** | **0** | **2** | **0** | **0** | ghost 撤下 |

- 判据：

| 判据 | 实测 | 三值 |
|---|---|---|
| ghost 可见帧序列 | 37 帧（visible，intentKey `ses_e6230ae6…:ses_e6230a3f0…`） | ✅ |
| 替换帧（ghost=1 且真实节点已在） | commit `swapFrame=783`，2 个 rAF 采样同 commit | ✅ |
| 下一 commit `data-r9-ghost=0` | 730078.1 ghost=0 | ✅ |
| `data-r9-swap-mode` | `same-frame` | ✅ |
| `data-r9-swap-gap-frames` | `0` | ✅ |
| `gap-ms` | `0.0`（≤16.7） | ✅ |
| 无 97 帧空窗 | hole = **0** 帧 | ✅ |
| `data-r9-swap-ghost` | 全程 **0**（第三态已移除） | ✅ |

**透明登记（帧粒度）**：替换 commit 的首个 rAF 采样（492）之后，**下一个 rAF 采样（493）仍是同一 commit `swapFrame=783`**（ghost=1）；`ghost=0` 出现在再下一采样（494）。产品「帧」= commit（`swapFrame` 未递增），故「下一 commit ghost=0」成立；若按 rAF 采样字面要求「492 的下一采样即 0」，则不成立（同一 commit 被采样两次）。本 SUMMARY 同时保留两种口径，不隐藏。

### 3.2 无 seam 运行（`swap_frames_no_seam.json` / `swap_frames_raw_no_seam.json`）

- 同一提示词、同一 dev；**未设置** `__R9_GHOST_START_HOLD_MS__`
- 4000 帧（capped）：`ghostCount=0`、`pendingIntents=0`、`swapMarkCount=0`；真实子节点 `session_1793648823794_qm6o7nzdi` 在 frame 511 直接出现（无 ghost、无 swap 标记）
- **判定**：正常路径下 ghost 窗口为 **0 帧**（本会话/本模型时序），同帧替换的外部可观测性依赖 seam；**不把无 seam 运行判绿**，也不冒充「已观测 ghost→real」。

---

## 4. 根相位（phase）

### 4.1 运行 A：新会话首回合（`phase_sequence_turn1_new_session.json` / `phase_frames_raw_turn1.json`）

- 点击「添加会话」→ idle → 注入纯文本 `请只回复一句话：R6-PHASE-OK <nonce>`（不调用工具）
- 相位计数：`idle=88 / working=365 / preparing=0`
- 转换：`idle → working(evidence=null) → idle → working(evidence=assistantText) → idle`
  - 首个 `working`（evidence=null）出现在注入后约 117ms，随后 216ms 内回 idle；真正回合约 0.9s 后进入 `working(assistantText)`，4.8s 后 idle。

### 4.2 运行 B：复用同一会话第二回合（`phase_sequence.json` / `phase_frames_raw.json`）

- 同一会话（已有上一回合 assistant 文本），注入同款纯文本
- 相位计数：`idle=143 / working=411 / preparing=0`
- 转换：`idle(evidence=assistantText) → working(evidence=assistantText) → idle(evidence=assistantText)`
- 首帧 idle 即带 `assistantText`（上一回合遗留证据）；进入 generating 后**直接 working**，无 preparing。

### 4.3 判定

- 要求：`idle → preparing → working → idle` 完整序列（`data-r9-root-phase` + `data-r9-root-phase-evidence`）
- 实测：**两次纯文本回合均无 `preparing` 帧**；`has_contiguous_idle_preparing_working_idle=false`
- 归因线索（只读代码，不改产品）：`cherry-studio-v1.9/.../ClusterTreeTrigger.tsx:824` 的 `assistantTextEvidence = rootTurn.endedAt !== null` 在**新回合首个 generating commit** 可能仍取到上一回合的 `endedAt`；`rootPhase.ts:refineRootPhase` 只做 `preparing → working` 提升、不回退。于是首 commit 即 `working`，`preparing` 从未渲染。新会话首回合则因 `turnStartAtMs` 尚未落定直接落 `working`（reload 回退分支）。**这是产品相位推进面缺陷候选，本叶只验证不改码。**
- **三值 = 未闭合（红）**。

---

## 5. 器械自检与红先证

### 5.1 器械自检（`selfcheck/SELFCHECK.json`，`ok=true`）

| 项 | 证据 |
|---|---|
| cdp_connected | true |
| anchor_hit | `[data-r9-entry-chip]` + `r9CoreHits>0` |
| panel_open | `[data-cluster-panel-root]` 存在且打开 |
| composer_ready | textarea 存在 |
| injection_readback（phase/swap） | DOM echo `in_dom=true`、textarea 清空 |
| rAF 帧已捕获 | phase 554 帧；swap 4000 帧（capped） |
| ghost 帧已捕获 | 37 帧（seam 运行） |
| 替换已观测 | `replacement_groups` 非空 |
| timeOrigin 稳定 | true（`1793648247507.7`，navType=navigate，无 reload） |
| visibility | visible |

采样健康（`selfcheck/sampling.json`）：phase turn2 P50 8.35ms / P95 16.8ms / max 1016.8ms（回合起始一次长帧）；swap seam P50 8.35ms / P95 16.8ms / max ~991.8ms（同上）。rAF 实际运行，非外部轮询。

### 5.2 红先证（两跑制，`selfcheck/red_first_live.json`）

- RED **9/9** 全部抛 `AssertionError`：gap-frames==1 / ghost 帧==0 / swap-mode==hold / `data-r9-swap-ghost` 存在 / 97 帧空窗 / preparing>0 / 完整序列 / working==0 / 无 swap 标记
- GREEN **12/12** 通过：ghost 可见 / 替换观测 / same-frame / gap-frames=0 / gap-ms≤16.7 / 下一 commit ghost=0 / 空窗<97 / 无第三态 / phase idle+working / assistantText 证据 / phase DOM echo / swap DOM echo
- 红环检测：`phase_preparing_missing_detected=true`、`phase_full_sequence_missing_detected=true`、`swap_no_seam_ghost_zero_detected=true`、`swap_no_seam_no_replacement_detected=true`

---

## 6. 清理与共享面

- 清理统一见 `test_reports/f34/w1_live/guard_map_20261103/cleanup.json`（同一 dev 实例，f34+f27 合窗）
- 三端口 5197/9357/23357 **FREE**；共享核 4096 owner **36228** / 桥 8770 owner **39560** 前后不变；cleanup verdict **PASS**
- 本阶段未触 4096/8770（只读 attach）；未 kill 他线会话

---

## 7. 证据索引

| 文件 | 内容 |
|---|---|
| `PRECHECK.json` | 前置检查 + 页面/timeOrigin/panel/composer |
| `swap_frames.json` / `swap_frames_raw.json` | seam 运行：ghost 37 帧、替换 commit、gap/空窗/第三态 |
| `swap_frames_no_seam.json` / `swap_frames_raw_no_seam.json` | 无 seam 运行（ghost 0 帧，直接真实节点） |
| `phase_sequence.json` / `phase_frames_raw.json` | 复用会话第二回合相位（无 preparing） |
| `phase_sequence_turn1_new_session.json` / `phase_frames_raw_turn1.json` | 新会话首回合相位（无 preparing） |
| `selfcheck/SELFCHECK.json`、`selfcheck/sampling.json`、`selfcheck/red_first_live.json` | 器械自检 / 采样 / 红先证 |
| `screenshots/phase_end.png`、`screenshots/swap_end.png` | 回合结束截图 |
| `probe_r6_live.py`、`analyze_and_selfcheck.py`、`reanalyze_swap.py`、`inspect_dom.py` | 探针与判据脚本（只读） |

---

## 8. 未闭合项（append）

| # | 项 | 三值 |
|---|---|---|
| R6-1 | 根相位 `preparing` | **未闭合（红）**——两次纯文本回合均未出现 preparing |
| R6-2 | 无 seam 时 ghost 可见窗口 = 0 帧 | **观察项**——同帧合同只在 seam 标定下外部可见 |
| R6-3 | 替换 commit 被 rAF 采样两次（下一采样仍 ghost=1） | **观察项**——产品 commit 口径下「下一 commit ghost=0」成立 |
