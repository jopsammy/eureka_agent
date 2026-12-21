# f38-b · W12-A · 窗口语义严格化（每 turn 一窗，含读-only turn）

> **执行叶**：f38-b W12-A（叶；G0 点名锚定 #1「上级指定角色=叶」）。**证据类别**：通道A采集/修复（非MDLT正式证据）；`source=live-optin`。
> **run 根**：`test_reports/f38/f38b_w12_prodfix_20261125T080745Z/`　私端口 kernel 24814 / bridge 24815；真 provider deepseek-flash。
> **结论**：**修好** —— **每个 turn 边界（idle/terminal）都推进一窗，含读-only / 全拒绝 turn**；异构 `[写turn, 读-only turn, 写turn]`：**RED（W11 旧副本）压缩 {1,2}**、**GREEN（新）写 turn 落窗 1 与 3（窗2 无检查点 ⇒ A=0）**；S0 亦每 turn 一窗（old {1,2} / new {1,3}）；单测 PASS；死变量已处置；变更档已修正。

## 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7（人类免协同，硬红线保留）｜lelouch#role=叶（上级指定）。
- 写档/改码（producer 最小面）：M4=叶执行不越界｜TSL#I-7 只写授权面（cui/producer.py + tests + 变更档追加 + W12 证据）｜lelouch#gated 最小改+code-level deadlines。
- 异构红先证/回归/S0：M4=叶交付｜TSL#I-7｜lelouch#自建结论交 group lead 独立复核（不自审）。
- 收尾/closeout：M4=叶产物=本报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。

## 一句话状态

每 turn 一窗（含读-only turn）**成立**；异构 `[写,读-only,写]` **RED 压缩 {1,2} / GREEN {1,3}(窗2 A=0)** 两跑成立；S0 每 turn 一窗（old{1,2}/new{1,3}）；单测 PASS；S0 写-only 无漂移（窗1 发布一致、前缀/arm/idle/prop 不变；差异仅读-only 窗插入）。产品默认 off/S0；不动 prokaryon/opencode。

---

## §1 A 异构红先证两跑（RED 旧 W11 / GREEN 新 W12，同一真实回放）

**输入（真实）**：真核+真 provider 驱动 1 会话 × 3 turn = **[写6, 读-only6, 写6]**；采集真实 prokaryon 回放 **96 帧**（turn1 累计写 10、turn2 **0 新写 / 6 read**、turn3 累计写 22）。**同一回放**分别喂「W11 旧副本 `oldpkg/producer_old.py`」与「W12 新 `cui/producer.py`」。

| 跑 | 代码 | 臂 | 断言（写 turn 应落窗 1 与 3；窗2=读-only 无检查点 A=0） | 实测 | 结果 |
|---|---|---|---|---|---|
| **RED** | W11 旧副本（实跑） | S2 k=1 | `window_index` 应先 1 再 3 | **{1,2}**（turn3 误落窗2，3 缺失） | **RED_true=True（压缩）** |
| **GREEN** | W12 新 | S2 k=1 | 1 与 3 均现，窗2 检查点=0 | **{1,3}**；窗2 检查点 **0**（A=0） | **GREEN_true=True** |
| S0（旧） | W11 | S0 | 每 turn 一窗 | turn 窗 **{1,2}**（读-only turn2 被压缩掉） | — |
| S0（新） | W12 | S0 | 每 turn 一窗（含读-only） | turn 窗 **{1,3}**（turn3 落窗3，窗2 读-only 计为窗） | PASS |

> **读-only 窗 coverage A=0**：GREEN 窗2 无任何 checkpoint（`checkpoints_per_window[2]=0`）⇒ 该窗无可信安全点；后续写 turn 落窗3（`d_w` 到窗1安全点 = 2，而非 RED 的 1）⇒ **不虚高**。

## §2 改动（file:line）+ 死变量处置

`modules/模块14_崔判官系统/cui/producer.py`（producer sha256 `12c264b85f8f8fe3f75c2531b3122be44d691e8c46ae9f1c2c8c70de3c500a8e`）：
- `:327` `turn_had_activity: bool`（**正确使用**：任一 tool 事件置 True）。
- `:564` `_observe_tool` 置 `buf.turn_had_activity = True`（write / read / bash 均计）。 
- `:866-867` `_finalize` turn 边界：`if buf.turn_had_activity: buf.turn_counter += 1; buf.turn_had_activity=False`（**每个 turn 边界推进一窗；不依赖 turn_step_emitted；多余 idle 帧不二次推进；零活动窗不推进**）。
- `:908` turn 关闭用 `turn = int(buf.turn_counter)`（已推进后的关闭号）；step 仍 `turn=int(buf.turn_counter)`（enclosing，driver 归一 +1），**step 不推进/不阻断 turn**。
- **删除 `turn_step_emitted`**（`Select-String` 计数=0）；移除死 `had_activity` 局部；W11 空窗 skip 分支里的 turn 推进逻辑已移出（改为边界统一推进）。
- 未改：S0 发布路径语义、step 前缀、`propensity/counted/verified/coverage`、schema。

## §3 回归 + S0 无漂移（判据）

- **既有单测**：`python modules/模块14_崔判官系统/tests/test_cui_producer.py` → **`{"verdict":"PASS","failures":[]}`**（T1–T6 + E2E；尾部 UnicodeDecodeError 为子进程 stdout 读线程噪声，verdict 已 PASS）。
- **S0 无漂移判据**：① trigger 前缀仍 `turn:`；② `arm_id=S0 / decision_rule=idle / propensity=null`（新 S0 读回 `[["S0"],["idle"],[]]`）；③ **写-only 序列 old==new**：同一回放窗1 发布（turn:1）内容一致；差异**仅**在"读-only turn 使随后写 turn 从窗2 变为窗3"——这正是本修复目标，非漂移；④ 默认 `validate_config()={arm:S0,enabled:false}`；⑤ 单测 PASS（S0 发布/撤销语义未变）。
  - 说明：`w12_nodrift.py` 复用 W11-A 回放做写-only old==new 时两侧均 0 发布（W11-A 磁盘 after 已不在/聚合口径不符）⇒ 该次为**不可判定（空对空）**，不作证据；以单测 + 本节 §1 S0 异构结果为准，不粉饰。

## §4 变更档追加 + 证据

- 变更档：`.trae/documents/20261124_模块14_f38b多窗turn核算修复.md`（追加「W12 窗口语义严格化 + 死变量处置 + 修正理由」）。
- 证据：`test_reports/f38/f38b_w12_prodfix_20261125T080745Z/`
  - `capture/replay.jsonl`（真实 [写,读-only,写] 96 帧）+ `capture/meta.json`（写 10/±0/12，读 0/6/12）
  - `redgreen_w12.json`（RED/GREEN/S0 详表）
  - `oldpkg/`（W11 旧副本 RED 基线）、`logs/`、`driver/{w12_capture.py,w12_analyze.py,w12_nodrift.py}`
- 清理：kernel 树(25116,8784,2744,20584)、bridge 树(7788,300,7352,3356) 精确 kill；**24814/24815 FREE**；23333 pid10524 未动。

## §5 残差 + 召回

- **读-only turn 无 `turn:` checkpoint**：该窗无写 ⇒ 无 checkpoint（A=0）；仅窗序（window_index）推进，不产 `turn:` 收据。若需"每 turn 一条 turn: 记录"，须允许空 payload 的 turn 边界记录（超出本最小改范围，建议另议）。
- **零活动 turn**（无任何 tool）：不推进（避免空跑误增窗）；本工程 turn 均 ≥1 tool，影响有限。
- **独立复核**：RED/GREEN/S0 由本叶脚本产出，需 group lead / GN-004 独立复跑（自审不算独立验证）。
- **召回**：见文首逐节点三项点名（M4 / TSL / lelouch）。

---
**通道A采集/修复（非MDLT正式证据）｜source=live-optin｜真实核+真provider(deepseek-flash)｜异构RED {1,2}/GREEN {1,3}(窗2 A=0)；S0 每turn一窗；单测PASS；死变量删除｜非 G3/策略/九成/causal**
