# R15.5f · 组级契约（D_DOM 追平 R13.5；迭代到 D_total p50 < 352.1）

> 角色：**R15.5f 新中层（group lead）**。**不自闭合**；最终验收归上级 / 人类。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`；**先布探针后判定**；红归因锚三件套；探测候选不写成结论。
> 上游：`test_reports/r15_5e/R15_5E_REPORT.md`（F3 未实施，`D_DOM p50 165.65`）、`test_reports/r15_5d/R15_5D_REPORT.md`（F2 后 199.7）、`test_reports/r15_5c/R15_5C_REPORT.md`（D_DOM 是产品路径）。
> 证据根：`test_reports/r15_5f/**`。**R16 未启动**；不跑 E4b / IS；共享面只读；不改 `public/`。

---

## 1. 冻结基线（逐项对照）

### 1.1 基线表（p50）

| 分量 | R13.5 参考 | R15.5e A_clean（n=6，`r15_5e/arms/clean/aggregate.json`） | 差（R15.5e − R13.5） | 目标 |
|---|---:|---:|---:|---|
| `D_total` | **352.1** | **422.65** | **+70.55** | **< 352.1** |
| `A_main` | 118.9 | **125.2**（=103.9/134.0/122.9/165.1/127.5/104.4 的 p50） | +6.3 | 不劣化 |
| `B_render` | 190.6 | **294.2**（342.5/300.6/287.8/509.4/282.9/242.4 的 p50） | +103.6 | 不劣化 |
| `D_commit` | 132.2 | **134.0** | +1.8 | ≤ ~132 |
| `D_DOM` | **36.0** | **165.65** | **+129.65** | 先 ≤100，再逼近 36 |
| `post_idle` | n/a（口径不同） | null（A_clean `EUREKA_F02R9B_INSTRUMENT=0`） | 不可比 | 本任务不作门 |

**口径纪律**：
- R13 恒等式（逐样本，非 p50 相加）：`D_total = A_main + B_render`；`B_render = D_commit + D_DOM + 3.4`（见 `r15_5e` 各 case）。
- 因此 **差值不可加**：`+6.3 + 103.6 = 109.9 ≠ +70.55`（p50 非同分布）。逐项差值只作方向，不作加法证据。
- R13.5 参考值由人类提供（`D_total 352.1 / D_DOM 36.0 / D_commit 132.2 / A_main 118.9 / B_render 190.6`）；注意 `118.9+190.6=309.5` 与 `352.1` 不自洽（参考集口径差异，未在本轮解释）。**本轮只把 `D_total p50 < 352.1` 当硬门，分量对照只作方向与结构判读**（已在 `analysis/pre_marks.md` 标注）。
- **结构结论（可复算）**：`D_DOM / D_total = 165.65/422.65 = 39.2%`；`D_commit / D_total = 31.7%`；`A_main / D_total = 29.6%`。R13.5 的 `D_DOM/D_total = 10.2%`。⇒ **回归集中指向 commit→DOM 段**，不是 A_main / D_commit。

### 1.2 已有证据的静态再读（R15.5e 6/6 valid，零新跑）

`analysis/pre_marks.md`（脚本 `analysis/pre_marks.py`，可复算）：

| case | D_commit | D_DOM | label_layout | commit | vm | t_ui | commit→vm | vm→ui | ui→paint |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| c01 | 148.8 | 190.4 | 127.9 | 148.8 | 155.8 | 339.2 | 7.0 | 183.4 | 159.2 |
| c03 | 125.7 | 169.2 | 121.6 | 125.7 | 132.1 | 294.9 | 6.4 | 162.8 | 453.2 |
| c04 | 124.2 | 162.1 | 119.5 | 124.2 | 129.6 | 286.3 | 5.4 | 156.7 | 385.8 |
| c05 | 203.7 | 239.5 | 196.1 | 203.7 | 213.8 | 443.2 | 10.1 | 229.4 | 376.6 |
| c07 | 142.3 | 137.7 | 125.2 | 142.3 | 147.1 | 280.0 | 4.8 | 132.9 | 124.7 |
| c09 | 109.2 | 130.1 | 105.3 | 109.2 | 113.7 | 239.3 | 4.5 | 125.6 | 330.3 |

（全部相对 `store_post`；`t_ui` 为绝对列减 `store_post`。）

**6/6 结构事实**：
1. 含 `commit` 的 longtask **结束于 `t_ui`**（`ends_at_ui=True`，6/6，误差 ≤2ms）⇒ `t_ui` 是**该任务让出主线程时的观察点**，不是另一个任务的起点。
2. `vm`（passive effect 首次打点）在 `commit + 4.5~10.1ms`。⇒ passive effects 已在该任务内开始 flush。
3. `vm → t_ui = 125.6~229.4ms`（与 `D_DOM` 同量级）⇒ **承重段在 `vm` 之后、该任务结束之前**；`D_commit` 几乎全部是 `label_layout`（105.3~196.1ms，落在 commit 之前）。
4. `t_ui → paint = 124.7~453.2ms`（2 次 rAF 被推迟）⇒ commit 任务之后主线程仍饱和；本任务**不**把 paint 计入 `D_DOM`，但必须作为“是否只挪走测量点”的防假绿检查。

**待判定的两个竞争解释（不得先写结论）**：
- **H-2nd-commit**：`vm` 之后触发的同步/微任务二次 render+commit（例如 layout/passive effect 里的 setState 级联），终态属性写入发生在第二次 commit；`t_ui` = 该任务末。
- **H-same-task-tail**：终态属性在**第一次 commit 的 mutation phase 就已写入**；`vm` 之后是该任务内其余同步工作（其他订阅者 / observer 投递前的队列 / 布局读取）把任务拖到 125ms+；`t_ui` 只是 observer 投递点。

## 2. R15.5f 目标与门槛

| 门 | 判据 |
|---|---|
| G-A 分段 | A_clean（1–2 会话、`EUREKA_F02R9B_INSTRUMENT=0`、`EUREKA_F02_INSTRUMENT=on`）**≥5 valid 样本**；每样本有 `seg` 记录（commit 后逐事件） |
| G-B 归因 | 每样本 `D_DOM` 的 ≥80% 必须落到**具名段**（DOM 写批次 / 读批次 / 派发 / storage / observer 投递 / 第二 commit），带 file:line 或 log/状态证据 |
| G-C 修复 | 只改承重段；**先红后绿**（RED = 反事实断言得 `AssertionError`；GREEN = 正向通过）；同输入 A_clean 复测 |
| G-D 总门 | `D_total p50 < 352.1`；且 **分量不得异常**（`D_DOM` 目标先 ≤100 再逼近 36；`A_main`/`B_render`/`D_commit` 不劣化；`t_ui→paint` 不得变长到掩盖 D_DOM） |
| G-E 证据 | 经 F40 唯一入口；`test_reports/r15_5f/**` 落盘；器械自检（注入命中 / DOM 命中 / 端口 owner / seg 非空） |
| G-R16 | 满足 G-D 才启动 R16（n≥21、全分量、R13 对照、HTML report）；本任务不启动 |

## 3. 写面（s0401 归类）

| 路径 | 状态 |
|---|---|
| `test_reports/r15_5f/**` | **可写**（证据域） |
| `.trae/specs/r15-stop-scope-identity/{tasks.md,checklist.md,note.md}` | **可写**（任务四锚更新；追加式） |
| `test_reports/r15_5f/_harness/**` | **可写**（探针/编排副本；原件 `r15_5e/_harness/**` 只读） |
| `modules/模块12_集群树可视化/src/**` | 仅 `topology.md §4.1` 清单内文件（LabelLayer/Canvas **不在**清单，需人类授权） |
| `cherry-studio-v1.9/**` | 仅 `cherry-write-surface.md` 逐文件列名区段；未列名 = `GATE_REQUIRED` |
| `public/**` | **禁写**（契约变更 → s0601） |
| 产品默认值（如 nplus 默认） | **禁改**（需人类裁决） |
| 共享核 4096 / 23336 / 桥 8770 / Cherry 23333 | **只读 attach，不重启** |

## 4. 装置与资源

| 项 | 值 |
|---|---|
| offset / tag | **66** / `dev-66` |
| 实例端口 | vite **5239** / cdp **9399** / api **23399**（pre-claim 已核 FREE） |
| 专属桥 / 隔离核 | **8776** / **23338**（pre-claim FREE） |
| userData | `instances/dev-66/userData` → junction → `r15_5f/arms/<arm>/userData` |
| kernel-data | `r15_5f/arms/<arm>/kernel-data/**` |
| 臂 | `clean`（sessions=0、F02R9B=0） |
| 每次 spawn 前 | `avail ≥ 6144MB`；串行启动；单重栈 |
| 墙 | 命令 ≤30s（长跑用后台 + 轮询）；单案 ≤120s；单轮 ≤5min；`--cases` 批内 285s 软截止 |
| 清场 | 只按自起 PID 树 `taskkill /PID <pid> /T /F`；桥 `--stop`；核 `--stop`；**禁止按名杀** |

## 5. 拓扑与委派（本轮）

| 节点 | 角色 | 写面 | 依赖 | 并行 |
|---|---|---|---|---|
| M0 基线/契约/预读 | 中层（本文件 + `analysis/pre_marks.*`） | `r15_5f/**` | 只读输入 | — |
| P2-instr | 叶 | `r15_5f/_harness/probe_r155c.py` + 自测脚本 | M0 契约 | ∥ B1 |
| B1 静态路径图 | 叶（只读） | `r15_5f/analysis/post_commit_map.md` | 无 | ∥ P2-instr |
| RUN1 红测（≥5 valid） | 叶 | `r15_5f/arms/clean/**` | P2-instr | 串行（单实例） |
| FIX 修复 | 叶 | 依写面判定 | RUN1 归因 | 串行 |
| RUN2 绿测 | 叶 | `r15_5f/arms/clean_green/**` 或 `cases g*` | FIX | 串行 |

**叶契约七项**（`rules-7-a §八`）+ **G0/波普尔召回块**（逐字）在每个委派 prompt 中给出。

## 6. 止损

1. 连续 **3 轮**不能把 `D_DOM` 压到可解释区间（≤100 或每段有具名证据）→ 停手汇报「卡点 + 证据 + 下一步选项」。
2. 需改 `public/` / 契约 / 产品默认值 / 大改 module12（清单外文件）→ 停手汇报，不自行扩写面。
3. 资源门 `BLOCKED` / 器械自检不成立 / 超墙 → 该批证据不作产品红绿；按四值（PASS/FAIL/BLOCKED/UNDECIDABLE）记账。
4. **不得**用固定 sleep 猜段、不得把 `BLOCKED`/`UNDECIDABLE` 写成 PASS、不得 retry 同号、不得按名杀进程。

## 7. 台账（middle 维护；叶 task_id 由拉起方逐字回填）

| 节点 | subagent_type | task_id | 状态 | 第二落点 |
|---|---|---|---|---|
| P2-instr | `general` | `ses_e10edd645ffe0m07vmSnQXWriO` | 已完成（seg 探针 + RED/GREEN；`selftest_r155f_seg.json` all_ok） | `r15_5f/_harness/**` |
| B1 静态路径图 | `general` | `ses_e10edfff5ffeq5N2KlTUjMZV21` | 已完成（只读候选图；6 项 UNDECIDABLE 已登记） | `r15_5f/analysis/post_commit_map.md` |
| RUN1 红测 | `general` | `ses_e10e88336ffevO38GM053RHGKH` | 已完成（6 valid / 1 invalid；器械 6/6 PASS；`U_unaccounted 96.8–97.7%`） | `r15_5f/arms/clean/**`、`analysis/seg_run1.*`、`RUN1_EVIDENCE.md` |
| FIX | `general` | 待回填（启动后填入真实拉起ID） | 待启动 | 依写面 |
| RUN2 绿测 | `general` | 待回填（启动后填入真实拉起ID） | 待启动 | `r15_5f/arms/**` |
| GN-004 独立观察 | `GN-004` | 待回填（启动后填入真实拉起ID） | 待启动 | `r15_5f/review/gn004.md` |
