# f38-b · W11-A · producer 多窗 turn 核算修复（续接 W10-B）

> **执行叶**：f38-b W11-A（叶；G0 点名锚定 #1「上级指定角色=叶」）。**证据类别**：通道A采集/修复（非MDLT正式证据）；`source=live-optin`。
> **run 根**：`test_reports/f38/f38b_w11_prodfix_20261125T072632Z/`　私端口 kernel 24814 / bridge 24815。
> **结论**：**修好** —— 同会话 3 turn：**S2(k=1) `window_index` = [1,2,3]**；**S0 出 `turn:1,2,3`**；RED（旧代码副本）恒 1 / GREEN（新）1,2,3 两跑成立；单测 PASS；**S0 无漂移**（旧/新 S0 turn 触发逐字相同）。

## 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7（人类免协同，硬红线保留）｜lelouch#role=叶（上级指定）。
- 写档/改码（producer 最小面）：M4=叶执行不越界｜TSL#I-7 只写授权面（cui/producer.py + tests + 变更档 + W11 证据）｜lelouch#code-level deadlines、gated 最小改。
- 红先证（RED旧副本/GREEN新）+ 回归 + S0 无漂移：M4=叶交付｜TSL#I-7｜lelouch#自建结论交 group lead 独立复核（不自审）。
- 收尾/closeout：M4=叶产物=本报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。

## 一句话状态

修好：S2(k=1) 三 turn `window_index`=[1,2,3]、S0 出 `turn:1,2,3`；RED 旧恒1 / GREEN 新 1,2,3（真两跑）；单测 PASS；S0 无漂移（old==new S0 turn 触发逐字相同）。不动 prokaryon/opencode；产品默认 off/S0。

---

## §1 A 红先证两跑（RED 旧副本 / GREEN 新，同一真实回放）

**输入**：真核+真 provider（deepseek-flash）驱动 **1 会话 × 3 turn**（turn1 写6文件；turn2/3 = read6旧文件+write1新文件=7工具），采集真实 prokaryon 回放 **106 帧**（per-turn 写：6 / 7 / 8）。**同一回放**分别喂「旧代码副本 `oldpkg/producer_old.py`」与「新 `cui/producer.py`」。

| 跑 | 代码 | 臂 | 断言 | 实测 | 结果 |
|---|---|---|---|---|---|
| **RED** | 旧副本（pre-fix，仅把 runtime 工厂指向真 `cui.api`，窗口逻辑=旧） | S2 k=1 | step `window_index` 应为 {1,2,3} | **{1}（恒 1）** → 断言失败 | **RED_true=True** |
| **GREEN** | 新 patched | S2 k=1 | step `window_index` ⊇ {1,2,3} | **{1,2,3}**（per_k） | **GREEN_true=True** |
| S0（新） | 新 | S0 | turn 触发 turn:1,2,3 | `turn:<sid>:1,2,3`，arm S0/idle/null | PASS |
| S0（旧） | 旧副本 | S0 | 参照 | `turn:<sid>:1,2,3`（与新模式逐字相同） | 无漂移 |

> RED 为**旧代码副本实跑**（同真实回放），非"同函数假红"；GREEN 为新代码同回放。证据：`redgreen_report.json`。

## §2 改动（file:line，最小面）

`modules/模块14_崔判官系统/cui/producer.py`：
- `:324` `_SessionBuffer` 增 `turn_had_activity: bool`（本 turn 是否有工具活动）。
- `:327` `_SessionBuffer` 增 `turn_step_emitted: bool`（本 turn 是否已发 step——"被 step 吃空"的精确条件）。
- `:564` `_observe_tool` 首行置 `buf.turn_had_activity = True`。
- `:856` `_finalize` 取 `had_activity = bool(buf.turn_had_activity)`。
- `:873` `_finalize` 空窗 skip 分支：**`if not is_step and buf.turn_step_emitted: buf.turn_counter += 1`**，并重置 `turn_had_activity/turn_step_emitted`（区分真空窗 vs 被 step 吃空）。
- `:965` step 成功路径置 `buf.turn_step_emitted = True`；非空 turn 成功路径（:966 邻域）重置两标志。
不改：S0 发布路径/step 前缀/`propensity`/`counted`/`verified` 语义/schema；不动 prokaryon/opencode。

## §3 回归 + S0 无漂移（具体判据）

- **既有单测**：`python modules/模块14_崔判官系统/tests/test_cui_producer.py` → **`{"verdict":"PASS","failures":[]}`**（T1–T6 + bridge-E2E 全 PASS；尾部 UnicodeDecodeError 为子进程 stdout 读线程解码噪声，verdict 已 PASS）。
- **S0 无漂移判据（全满足）**：
  1. **turn 触发逐字相同**：old S0 与 new S0 对同一真实回放均出 `turn:<sid>:1,2,3`（`redgreen_report`：old_s0_triggers == new_s0_triggers）。
  2. **trigger 前缀不变** `turn:`；**arm_id=S0 / decision_rule=idle / propensity=null**（新 S0 读回 `[["S0"],["idle"],[]]`）。
  3. **写量同阶**：S0 每 turn 逻辑写集字节 [turn1 8362（6写）、turn2 1484、turn3 1582]，与 W8 S0 单写 ~1.3KB 同阶（同真实写）。
  4. **产品默认 off/S0**：`validate_config()` 默认 `{arm:S0,enabled:false}`（未改 J/阈值）。
  ⇒ S0 默认行为无漂移；本次改仅影响"被 step 吃空"的 turn 边界推进（S2/S3）。

## §4 变更档 + 证据

- 变更档：`.trae/documents/20261124_模块14_f38b多窗turn核算修复.md`（rules-6，先写后改）。
- 证据：`test_reports/f38/f38b_w11_prodfix_20261125T072632Z/`
  - `capture/replay.jsonl`（真实 3-turn 回放 106 帧）+ `capture/meta.json`（per-turn 写 6/7/8）
  - `redgreen_report.json`（RED/GREEN/S0 详表）
  - `oldpkg/`（旧代码副本 RED 基线）
  - `logs/`（kernel/bridge）、`driver/{w11_capture.py,w11_analyze.py,w11_data.py}`
- provenance：`producer.py` sha256 **`90c336a342b89dc2f20bf4015da9038ba337e84d089d088e4e99bfb896aee68b`**。
- 器械自检：真实回放 106 帧；核 DB `event` 106 行（run_terminal 3）；producer 发布 step 8（新）/turn 3。
- 清理：kernel 树(19108,6580,13500,15092)、bridge 树(24024,19604,26364,23792) 精确 kill；**24814/24815 FREE**；23333 pid10524 未动。

## §5 残差 + 召回

- **S2k1 vs 大 k**：本修复针对"per_k 吃空 turn"（k=1 覆盖）；**k=8 且每 turn 6 写**时 per_k 不命中 → 无 step 吃空 → turn 正常（旧实现也不 bug）；故 bug 复现需 k 整除/命中写数（k=1/3/6）。已在报告注明，不改 k。
- **真正空 turn**：由 `turn_step_emitted` 精确限定为空窗不推进，避免真空 turn 误增窗。
- **独立复核**：本结论（RED/GREEN/S0）由本叶脚本产出，**需 group lead / GN-004 独立复跑**（自审不算独立验证）。
- **召回**：见文首"召回记录"逐节点三项点名（M4 / TSL / lelouch）。

---
**通道A采集/修复（非MDLT正式证据）｜source=live-optin｜真实核+真provider(deepseek-flash)｜S2k1 window_index=[1,2,3]、S0 turn:1,2,3｜RED恒1/GREEN1,2,3｜S0 无漂移｜非 G3/策略/九成/causal**
