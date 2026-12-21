# E14 · FIX_BASELINE_PREFIX_W79 — stock spawn 基线前缀修复（F1-v2 step 打点）

> **性质 / claim 上限**：`model-conditional`，真实产品路径实测。**不宣称**产品可用 / 已闭合。三值口径：已确认 / 未闭合 / 当前不可判定（逐项标注，绝不压扁）。
>
> **召回（逐字）**：`G0-zero-mask-meta-discipline-ritual`（显式调用，中层 ref）＋ `M4-ringofamphoreus`（本支线授权写模块0/14 + `start_dev.py`；涉共享核/桥只读、不重启）＋ `cross-branch-coordination`（TSL：共享面只读；资源不足不杀他路）。
>
> **授权写面**：`start_dev.py`、`modules/模块0_核适配层/**`、`modules/模块14_崔判官系统/**`（本任务召回块显式授权）。未触碰 `public/**` / 冻结物 / `.eureka/**`。
>
> **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（`rc ≠ 结论`；run-scoped 证据）。

---

## §0 交接摘要（三段）

- **(1) 工程过程**：读 `CHANNEL_A_REAL_W77.md` / `DEFAULT_ON_W76.md` / `REDTEAM_V2_W78.md` / `WIRING_F1_W64.md` → 定位 `start_dev._spawn_cui_producer` 未透传 `--baseline-prefix` → 修复并加 env 覆盖 → 编写 W79 真实路径 oracle `w79_stock_path.py` + runner `w79_run_case.py`（stock spawn 跨进程 RED/GREEN、固定点、真实会话、复用 W77 L4）→ 首次真实会话实测**无 step**，实证发现第二道缺口（全局流词汇）→ 补 `producer.normalize_event` 识别 `session.next.tool.called/success` → 三项经 adapter 正式取证全 PASS → 红队 24 案 adapter 全 PASS → 既有单测回归 14 passed。
- **(2) 交接状态**：`未闭合`（修复 + 自检 + 正式 adapter 取证 OK；**人类闭环/产品侧最终验收未做**；三值残余见 §5）。
- **(3) 最终结果**：stock spawn 真实会话产生 `step:<sid>:1`（`arm_id=F1-v2`）；RED（不传 baseline）无 step；固定点不减；红队 24/24 正式 adapter PASS。证据 `test_reports/f38/f38b_w79_fix/20261201T110128Z/`。

---

## §1 根因（两道缺口，缺一不可）

### 缺口 A（任务点名的 P0）：`--baseline-prefix` 未透传

`start_dev._spawn_cui_producer` 未向 producer 传 `--baseline-prefix` ⇒ `CheckpointProducer._baseline_covered(path)=False`。prokaryon 的 `tool.call`/`tool.result` 在工具**执行后**追加 ⇒ `normalize_event` 记 `pre_exec=False` ⇒ 对**新建文件**首次写，before-image 只能来自「启动基线 / 上一窗口 after」；二者皆无 ⇒ `_capture_before` 降级 `pre_image_unavailable:write` ⇒ `before_known=False` ⇒ 该写不计入变更 ⇒ **F1-v2 不产生 step 决策/打点**。

修法：stock spawn 透传 `--baseline-prefix`（与 `u0_cui_producer` 参数对齐；可重复）。默认覆盖 agent 可写区 `sandbox/`（本仓 gitignore `/sandbox/`），`EUREKA_CUI_BASELINE_PREFIXES`（`;`/`,` 分隔、工作区相对路径）可覆盖。

### 缺口 B（实测新发现，补充登记）：全局流词汇未识别

产品栈 stock spawn 的 producer **不带** `--session-id`，订阅桥**全局** `GET /api/event`。实测（`w79_diag_sse.py`）该全局流透传的是 W2-A durable 映射词汇 `session.next.tool.called` / `session.next.tool.success`（**不是** prokaryon 原始 `tool.call`/`tool.result`，也不是 opencode `part.type=="tool"`）。`producer.normalize_event` 未识别该族 ⇒ 即便补了 baseline-prefix，工具事件仍被当 `kind="other"` 丢弃 ⇒ **无 step、且 S0 亦无 turn**。

> 该缺口由 W77 §6-1 的「真实会话无 step」现象在本轮以全局流真实帧复现暴露；W76 的 product-spawn 探针只校验 marker（未断言 step），故此前未被证明。**两道缺口必须同时修复**，stock 路径才成立。

修法：`producer.normalize_event` 增识别 `session.next.tool.called`（→ `status=pending`）/ `session.next.tool.success`（→ `completed`/`error`），语义同 prokaryon：**执行后追加 ⇒ `pre_exec=False`**，before-image 仍由「启动基线 / 上一窗口 after」重建（与缺口 A 修复协同）。纯**增量**：raw `tool.call`/`tool.result` 与 opencode part 分支保持原样，S0 线内回放字节不变（回归见 §4）。

---

## §2 修复 diff 要点（文件 + 行为）

| 文件 | 改动 | 关键行 |
|---|---|---|
| `start_dev.py` | 新增 `CUI_DEFAULT_BASELINE_PREFIXES=('sandbox',)` + `_resolve_cui_baseline_prefixes(env)`（env 优先、`;`/`,` 拆分、归一化）；`_spawn_cui_producer(..., baseline_prefixes=None)`：`None`→解析默认，显式 `[]`→不传（RED 对照），逐项追加 `--baseline-prefix`；拉起点计算 `cui_baseline` 透传并写入 `state.cui.baseline_prefixes` + 日志 | 2059 / 2062-2079 / 2102 / 2134 / 4682 |
| `cui/producer.py` | `normalize_event` 增 `session.next.tool.called`/`.success` 分支（`pre_exec=False`；called→pending，success→completed/error；input/result 取自 payload） | 194-222 |

**未改**：`u0_cui_producer.py` 参数面（已有 `--baseline-prefix`，本任务只接线）；`public/**`；任何测试参数门（adapter 时间墙/资源门默认值未动）。

---

## §3 验证（正式 adapter 唯一入口，stock spawn）

证据根：`test_reports/f38/f38b_w79_fix/20261201T110128Z/`（`adapter_L2/L3/L4.json` + `detail_L2/L3/L4.json` + `redfirst_L2.json` + `rt2/<case>/`）。

### 3.1 通道 A 真实路径（L2/L3/L4，adapter 逐案）

| 层 | 用例 | 四值 | 判读 |
|---|---|---|---|
| **L2.1** stock spawn 跨进程 RED/GREEN | `detail_L2` | **PASS** | RED（`baseline_prefixes=[]`）→ step=**0**；GREEN（stock 默认 `sandbox`）→ step≥1 且 `arm_id=F1-v2`（喂**全局流词汇** `session.next.tool.called/success` + `session.idle`） |
| **L2.2** 固定点不减 | `detail_L2` | **PASS** | S0 turns ⊆ F1-v2 **sparse**(p≈0) turns；F1-v2 **dense** 追加 step 且 `assert_fixed_points_not_reduced(FIVE_TIMEPOINTS, FIVE+steps)`（I-G7）成立 |
| **L3.1** 真实会话 via **stock spawn** | `detail_L3` | **PASS** | 真实 `eureka` 会话 `ses_wggdv34eca6qdbhnc27ecqws` �� `step:ses_wggdv34eca6qdbhnc27ecqws:1`，`arm=[F1-v2]` |
| **L4.1** 磁盘持久化 + 回滚 | `detail_L4` | **PASS** | 真实磁盘 write→point→persist(root/digest)→read→verify→undo（新建文件 pre-image absent 恢复），复用 W77 golden path |

> L3 说明：`w79_stock_path._layer_L3_stock` 用 `start_dev._spawn_cui_producer`（**stock，默认 baseline=sandbox**）拉起 producer 接共享桥全局流，再经 `POST /api/session`+`/prompt` 驱真实模型写 `sandbox/undo_turn_e2e/f38_w79_fix/w79_<sid>.txt`，按 sid 过滤 step 触发。**仅 attach 共享核/桥，未重启**。

### 3.2 红先证（两跑制，判据非恒真）

`redfirst_L2.json` 两条均 `green_ok=True ∧ red_detected=True`：
- `L2.no_step_without_baseline`：GREEN(有 baseline)→有 step；RED(无 baseline)→无 step。
- `L2.fixed_points_not_reduced`：S0 turn 集 ⊆ F1-v2 sparse turn 集（反事实「削减固定点」被检出）。

### 3.3 红队 adapter 复跑（24 案全量正式四值）

逐案经 `rtv2_run_case.py` 由 adapter spawn（`--case A1..H3`）。计数：**PASS 24 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0**。A–H 每组 3 案，逐案 `yang_detected=true ∧ yin_pass=true`（例：A1「伪造 S2(exit=0) 被检出；真实 exit=7 S2 backed」）。资源：执行期 `avail` 自 `7100MB` 起全程 ≥6144 硬门，**未降门、未杀他路、未盲重试**。

### 3.4 回归（不破坏既有线）

`python -m pytest -q tests/test_f38b_w76_default_on.py tests/test_f38b_wiring_s0_regression.py tests/test_f38b_window_semantics.py` → **14 passed**（S0 byte-for-byte 回归、W76 默认臂/固定点、窗口语义均绿）。

---

## §4 代码清单

- `start_dev.py`（改：baseline 解析 + spawn 透传 + 调用点）
- `modules/模块14_崔判官系统/cui/producer.py`（改：global durable 词汇识别）
- `modules/模块14_崔判官系统/tests/w79_stock_path.py`（新增：oracle）
- `modules/模块14_崔判官系统/tests/w79_run_case.py`（新增：adapter runner）
- 本文件 + 证据目录 `test_reports/f38/f38b_w79_fix/20261201T110128Z/`

---

## §5 三值状态 / 残余（不压扁、不宣称闭合）

- **已确认（model-conditional）**：stock spawn 透传 baseline-prefix（默认 `sandbox`，env 可覆盖）；producer 识别全局流 durable 工具词汇；L2 RED/GREEN、固定点不减、L3 真实会话 step（arm=F1-v2）、L4 持久化回滚、红队 24 案正式 adapter 全 PASS、既有单测 14 passed。
- **未闭合**：人类闭环 / 产品侧最终验收；全 electron `start_dev` 实例（本任务未起渲染层实例）；真实**出货稀疏快照**下的 step 密度（L3 用 W77 同款稠密快照确定性装置，非密度结论）。
- **当前不可判定**：默认 `sandbox` 之外的写入区（如 `test_reports/`、源码区）是否被基线覆盖——默认不覆盖，需 `EUREKA_CUI_BASELINE_PREFIXES` 显式指定；跨多会话叠加密度（属评测面）。
- **残余/注意**：① baseline 启动快照会 walk `sandbox/`（本次 ~20k 文件/60MB，producer 启动额外数秒内），生产若写面更大应显式收窄/指定前缀；② 缺口 B 属本轮**补充发现**，已如实登记（非任务原点名范围，但在授权写面内且为使 stock 路径成立所必需）；③ 未重启任何共享核/桥；未起 offset dev 实例；未删除共享面会话（含 L3 真实会话）。④ 本会话为被拉起方，未见自身 `task` 工具返回，**不写 current-note**（G2 归主线程）。
- **拓扑决策（留痕）**：本应作为中层派叶并行，但共享面（共享核/桥）为**串行独占窗口** + `avail` 余量仅 ~0.6–1.0GB（`≥6144` 门内）→ 派 subagent（各 ≈0.9GB）会逼近/击穿资源门；按 `rules-7-b §三-4`「资源紧张减宽度/串行化、不删语义层」**内联收口**，不新建 subagent 会话。

---

## task_id 台账（rules-7-a §四）

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 本会话（W79 中层） | —（直接执行，未起 subagent） | `当前不可判定`（本会话为被拉起方，未见自身 `task` 工具返回的 `ses_…`；由拉起方主线程捕获回填） | 本文件 + 代码 + 测试 + 证据 | 不宣称闭合 |
| 下级 subagent | — | 未拉起（资源门余量不足；见 §5 拓扑决策） | — | N/A |
