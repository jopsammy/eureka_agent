# f38-b W10 · 独立复核报告（独立复核叶 · 只读批判性核对）

> **角色**：独立复核叶（同一会话，独立于执行组）。**不做**实现、修复、裁定、宣称闭合。
> **对象**：`cui/core/runtime.py`（`_content_reachable`/`_cas_is_fs`）、`cui/adapters/fs/cas.py`、`tests/test_f38b_verify_content_hash.py`、`W10-Dp f38b_w10_faults_reverify_20261125T071600Z/`、`W10-B f38b_w10_arms_20261125T070306Z/`、`E3/{ARMS_ACQ_W10_REPORT,FIXTURE_V6_PREREG}.md`、`cui/producer.py`、`driver/w10_step_driver.py`、`GROUP_CONTRACT §4.1/§4.2`、`E2/J_FROZEN.md`。
> **写面**：本文件（唯一）。未改 `.trae/**`/`modules/**`/`public/**`/`current-note.md`；未启实例、未碰共享核/桥、未调用 `question`。
> **claim 上限**：只判 P1/P2 与 6 问；不构成 G3/产品/策略/九成/causal。
> **生成时间（UTC）**：2026-11-25T07:24:02Z

---

## §0 召回记录（每节点点名；未点名=未召回）

> 我是谁：**独立复核叶**（同一会话，上级链指定为叶；不建代表、不主持协商、不裁定、不宣称闭合、不升格中层）。未向下委派。

| 节点 | ① M4-ringofamphoreus | ② TSL=cross-branch-coordination | ③ lelouch（G0） | 产物/证据落点 |
|---|---|---|---|---|
| N1 读入 | 叶：只读+只写自身写面 | 卡4 只读供料叶：I-1 锚点先行；无涉争面 | 叶：判闭合/接口/验收；自算≠独立验证⇒从零复算 | 本文件头+§1 |
| N2 P1 复算 | 只读复算，不自闭合 | 证据带路径 | 跑测试+读 RED/GREEN+核 cas 机制 | §2 |
| N3 P2 复算 | 给判据与三值，不裁 | 逐条判据；回溯处标"不可判定" | 追 window_index 赋值链 | §3 |
| N4 收口 | 交回，不宣称 G2–G7 | I-7 各锚其锚 | 叶：交付物+证据+未闭合+回退 | §4–§6 |

---

## §1 P1 判定：**修复成立**（真实路径 fs 分支已闭环，红先证有效）

**最有说服力证据**：`FsCas.get` 在 `cui/adapters/fs/cas.py:283` 做 `if self._hash.sha256_hex(stored) != hex_key: raise CuiError("CUI-E-203", ...)`，而 `FsCas.stat`（同文件 :294-298）只 `unpack_header+decompress`、**不比对 sha256**；修复后 `_content_reachable` 的 **fs 分支改调 `cas.get(oid)`**（runtime.py:2113-2124）、把 `CUI-E-202/203/226` 映射为不可达 ⇒ `missing_content` ⇒ `verify.ok=False`。故同尺寸 blob 腐化（`sha256(stored)≠oid`）在 fs 真实路径上**必然**检出。Dp 复验：`silent_corruption_fail_closed="all_verified_detected"`，trial `size 1300→1300 / sha_changed=true / real_verify_detected=true / verify_after.ok=false, hash_mismatch=["w1.txt"]`。

**边界（如实）**：`sqlite/memory` 后端分支仍走 `stat` 存在性语义（runtime.py:2125-2147）——这是**按设计保留**（`_cas_is_fs` 只对 FsCas 生效），且**不是真实采集后端**（live 采集 CLI 用 `backend="fs"`）。故 P1 修复对**真实路径（fs）闭环**；非 fs 后端不闭环但非真实采集面。

---

## §2 P1 三问（Q1–Q3）

**Q1｜红先证是否真"能红" — 成立。**
- 我实跑：`python -m unittest test_f38b_verify_content_hash -v` → **Ran 3 tests … OK**（`test_false_positive_control_uncorrupted_ok` / `test_storage_blob_same_size_corruption_detected` / `test_workspace_same_size_corruption_detected` 全 ok）。
- RED 证据 `evidence/red_run_old_code.txt`：旧代码 `FAIL: test_storage_blob_same_size_corruption_detected` at `assertTrue(report.get("ok") is False)` ⇒ 旧代码 `ok=True`（fail-open 复现）；GREEN `evidence/green_run_fixed_code.txt`：`Ran 3 tests … OK`。
- **"旧逻辑副本"核对**：测试内**无 inline legacy 副本**；RED 是**同一测试对旧代码版本**跑出的失败（结构上必然：旧路径 `stat` 只验存在 ⇒ 同尺寸篡改 `ok=True`）。新旧不是同一函数：旧=非 fs `stat` 分支（runtime.py:2125-2147，存在性）；新=fs `get` 分支（:2113，内容哈希）。**不同分支/不同 CAS 方法**，非"两边调同一新函数"假红。
- 局限：RED 依赖**已保存的旧代码运行日志**（旧代码已被覆盖，当前仓不可重跑 RED）；但机制可由 cas.py `stat` vs `get` 独立佐证。**三值：成立（附"RED 不可当前重跑"局限）。**

**Q2｜修复是否真覆盖真实路径 — 真实路径（fs）已闭环。**
- fs 分支 `get(oid)` 校验 `sha256(stored)==oid`；同尺寸腐化 ⇒ E-203 ⇒ False ⇒ missing_content ⇒ verify.ok=False。**必然检出**（结构证明 + Dp 实证）。
- 旁路：① 非 fs 后端（sqlite/memory）仍只 `stat`（存在性，fail-open）——**但非真实采集后端**；② `oid` 缺失时返回 True（runtime.py:2108-2111，fake tree 无 CAS oid）——真实 FS 条目有 oid，不触发；③ `get` 对非 CuiError 异常返回 True（:2123）——防御性，正常腐化走 E-203。**三值：真实路径已闭环（fs）；非 fs 属设计保留、非真实面。**

**Q3｜回归与误判 — 回归抽查成立；总数口径不一致（部分不可完整判定）。**
- 误判/检出对照（`evidence/control_cost.json.txt`）：`n=50`，未腐化 `misjudge_rate=0.0`（50/50 ok=True），腐化 `detection_rate=1.0`（50/50 detected）。**可复算证据存在。**
- 回归抽查：`regress_test_cui_core.py.txt` → `Ran 23 tests … OK`；`regress_test_cui_anti_disaster.py.txt` → `Ran 5 tests … OK`（含 RTO/SA/sparse/event-fidelity/five-timepoint）；Dp `total_loss` = PASS fail-closed。
- 口径瑕疵：变更档写"**85 项全过**"，但其括号列项求和≈**181**，任务口径又称"**201 回归**"——三者不一致；我**未独立全跑 201**，只抽查 core(23)/anti_disaster(5) + 新增 3 + Dp 6 类。**三值：回归成立（抽查）；"201/85"总计数不可独立判定（口径不一）。**

---

## §3 P2 判定：**部分成立**（事实成立；根因与"需改内核"结论不成立/未证实）

### §3.1 事实部分（成立）
- `probe/step_trace.jsonl`：**8 条 step 记录，`window_index` 全 = 1**，`decision_event` 全 `tool_event`，`trigger_id` 全 `step:ses_rxuq…:1..8`（**无任何 `turn:` window-close 记录**）。⇒ "producer 步记录 `window_index` 恒=1"**实测成立**。
- `probe/windows.jsonl` 的 `window_index 1,2,3,4` **不是 producer 字段**，而是 driver `segment_windows`（`driver/w10_step_driver.py:98-111` `cur["window_index"]=len(wins)+1`）对 replay 的**自行切段**；报告 §6 亦正确区分（"step_trace.jsonl 8 条 window_index=1"）。故不能把 windows.jsonl 的 1..4 当作 producer 多窗证据。

### §3.2 根因部分（**不成立/证据不足**）
- **`window_index` 赋值点原文（file:line）**：
  - **step 记录里的 `window_index` 由 driver 投影**：`test_reports/f38/f38b_w10_arms_20261125T070306Z/driver/w10_step_driver.py:166` `"window_index": (turn if isc else (int(turn)+1)) ...`（`turn` 取自 producer publish 的 `p.get("turn")`；`isc=trigger.startswith("turn:")`）。
  - **producer 真正的"窗口序号"载体 = `turn` / `trigger_id`**（producer **不直接写 `window_index` 字段**）：`cui/producer.py:887` step `trigger="step:<sid>:<step_idx>"`、`:888` `turn=turn_counter`（不前进）；`:892-893` turn `turn=turn_counter+1`、`trigger="turn:<sid>:<turn>"`；`:946-949` 成功发布时才 `buf.turn_counter=turn`（turn）或 `buf.step_counter=step_idx`（step）。
  - **塌缩真因（producer 侧）**：`cui/producer.py:848-857` `_finalize` 中 **无论 is_step 与否都执行 `buf.changes = {}`**（:857）；随后 `:860-876` 若 `not changes` 则 **skip（reason=session.idle）并 return None、不前进 `turn_counter`**。S2 `per_k=1` 每个 tool event 都 `_finalize(trigger_kind="step")`（:639/:666）→ 把本窗 changes 提前 flush 空；到 idle 边界时 changes 空 ⇒ turn finalize 被 skip ⇒ `turn_counter` 恒 0 ⇒ 全部 step 记录 `window_index=(turn_counter+1)=1`。
- **"prokaryon 未暴露 per-turn 独立 window 边界" = 不成立（证据反向）**：
  - driver 的 `is_boundary`（`w10_step_driver.py:60-66`）判定条件 = `session.idle` / `session.terminal` / `session.status∈{idle,terminal}`——**与 producer `_normalize` 完全同源**（`cui/producer.py:170-188` 把这三类都映射为 `kind="idle"` → `feed:507-508` `_finalize(trigger_kind="turn")`）。
  - 同一份 `replay`，driver 用该 `is_boundary` 切出 **4 段**（windows.jsonl）⇒ 这些 idle/terminal 边界**确实存在于 prokaryon 发出的帧里**；producer `feed(prod,fr,sid)` 喂的是**同一 fr**（`w10_step_driver.py:153-155`）⇒ producer **收到了**这些边界并调用了 turn finalize，但因 §3.2 的 changes 空被 skip。**边界被暴露、producer 也识别，只是被 step flush 吃掉。**
- **结论"真实路径无法产生多窗口 ⇒ 需改 prokaryon/kernel"未证实**：该探测**只测了 `--arm S2 --k 1`**（`arm_step_summary.arm="S2",k=1`），未测 S0 / 更大 k。按代码：S0（strategy 未激活、无 step publish）在 idle 边界会带着累积 changes 发 `turn:1,2,…` ⇒ **多窗可产**；S2 大 k 亦可能在 idle 保留 changes。故"结构性不可多窗"是**单配置（S2 k=1 的 step-flush）外推**，**非** prokaryon 缺边界。

**三值：部分成立**——"`window_index` 恒=1"（该 S2k1 probe）成立；"根因=prokaryon 缺 per-turn 边界"不成立；"需改内核/BLOCKED 结构性"未证实（更可能是 producer 侧 step-flush）。

---

## §4 Q5｜若需多窗，最小改动面（描述，不改）

> 基于 §3.2：根因在 **producer 侧 step-flush 与 turn-close 互斥**，**不在** prokaryon/opencode。最小改动候选（均在 `modules/`，**不需动 `opencode/`**）：

1. `modules/模块14_崔判官系统/cui/producer.py:857` `buf.changes = {}`（step publish 亦清空）→ **step 发布不得清空"本 turn 累计 changes"**（或为 turn 单独维护累计桶），使 idle 时 turn 有 changes。
2. `cui/producer.py:860-876` `_finalize` turn 分支"changes 空则 skip" → **允许 turn 窗口在已有 step 的同一 turn 仍发 `turn:` 记录**（或把 window 定义为"自上个 turn 起的累计"，与 step 计数解耦）。
3. `cui/producer.py:946-949` `turn_counter` 仅在成功 turn 发布时前进 → **在 idle 边界无论 turn 是否 publish 都推进 turn 计数**（或由独立 turn 边界计数驱动 `window_index`）。
4. （可选）`modules/模块0_核适配层/u0_cui_producer.py` 若要求"每 turn 一次喂入"而非末尾整段 `feed`，可逐 turn feed（当前 driver 是末尾一次 feed，`w10_step_driver.py:154`）。
- **不需动 `opencode/`**；**"改模块i_EurekaProkaryon/桥暴露每 turn idle"（报告方案A）证据不足**（边界已存在，见 §3.2）。
- 验证建议（不改码即可先行）：以 **S0** 或 **S2 大 k** 跑同一 driver，确认能出 `turn:1..T` 多窗（counterfactual）；若 S0 即多窗，则彻底证伪"需改内核"。

---

## §5 Q6｜最重要剩余风险

**执行组可能据【P2 的错误根因】推进"改 prokaryon/kernel 或宣布 `BLOCKED(real_multi_window_not_producible)` 为结构性缺陷"，而实际证据指向 `cui/producer.py` 的 step-flush 把 turn 窗口吃空（仅 S2 k=1 单配置外推），属模块14 内可修。** 若照错误根因去做内核改动或长期 BLOCKED，会：① 误改 `modules/模块i_EurekaProkaryon`（或触碰 `opencode/` 不可改面）而其实不必要；② 把"S2 k=1 的 step-flush 伪影"当成"真实路径不可多窗"从而错误阻断 G3 效应维。**最可能自欺点**：用 driver 自己的 `windows.jsonl`（切出 4 段）来暗示"边界存在"却又宣称"prokaryon 未暴露边界"，同时对"step 发布清空 changes 使 turn 被 skip"这一定位闭口；并从单一 S2 k=1 探测外推为真实路径的结构下限。

---

## §6 三值交接

- **(1) 过程**：N1 读入（runtime/cas/test/Dp/B 报告/FIXTURE_V6/producer/driver）→ N2 实跑新测试(3/3 OK)+读 RED/GREEN+control(0/50,50/50)+核 cas stat/get 机制 → N3 追 `window_index`/`turn` 赋值链（driver:166 / producer:887-888,892-893,857,860-876,946-949）+ 比对 driver `is_boundary` 与 producer `_normalize`/`feed` → N4 成文。
- **(2) 交接状态**：**P1=修复成立**（真实 fs 路径闭环；红先证成立；回归抽查成立；总数口径不一致）；**P2=部分成立**（事实"window_index=1"成立；根因"prokaryon 缺边界"不成立，实为 producer step-flush；"需改内核"未证实）。**本叶不宣称 G2–G7/全局闭合。**
- **(3) 结果**：见 §1–§5。报告唯一写面=本文件。
