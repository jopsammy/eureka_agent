# W50-b 证据目录（修复跑 · event 口径值引擎错配已修）

> 叶 W50-b（续接）交付。**纯离线**（只读 JSONL）；未起实例 / 端口，未碰核 / 桥 / Cherry。

## 三项纪律召回（本节点 = 叶 W50-b 续接）
- **G0-zero-mask-meta-discipline-ritual（lelouch）**：叶，读 `references/leaf.md`；自建指标修复⇒**请求独立盲复算**，不自审闭合。
- **M4-ringofamphoreus（翁法罗斯之环）**：单支线写面；无跨支线修复/共享面；未建权威代表。
- **TSL（cross-branch-coordination）**：共享面（v2/w48/w49、旧证据目录）只读；未起实例/端口/核桥/Cherry。

## 修复内容（before → after）
- **Bug**：`event` 口径对 v 相关策略错用 `SessionValue(const)` 引擎；`spacing` 事件评估未用 arm 的 v 引擎 ⇒ 三档均报 .4966。
- **Fix**（`run_w50b.py`，1 行）：`spacing` 的 event `V_lost` 评估改用 `sv = info["sv"][arm]`（与 value/full/q_weighted 一致）；`spacing` 放置仍按距离（v=1）。`const` 臂下 `V_lost` 精确等于 seq 距离。
- **spacing event(d1) S3·rc·high·k1**：const **.4966→.4966** · bytes **.4966→.2047** · graded **.4966→.2953**（与 group lead 独立复算一致）。
- 未受影响：REPRO `q_weighted`(const) **0.5302**；budget **72/72**；`q_weighted−value_oracle` event 显著为正格数 **0**；`sU`/`sQ`（step 口径）逐位不变。

## task_id
由拉起方（group lead W50 中层）从 `task` 工具返回结果捕获并逐字落盘；叶自身不可见，**不伪造**。

## 产物
`w50b_results.json`（全量）· `SUMMARY.md` · `RED.log` / `GREEN.log` · `value_loss.py` / `run_w50b.py`（复算副本，正本在 `modules/模块14_崔判官系统/bench/f38b/v2/w50/`）。

## 复算
```powershell
cd D:\eureka_agent
$env:PYTHONIOENCODING="utf-8"
python modules\模块14_崔判官系统\bench\f38b\v2\w50\run_w50b.py --out <新目录>
```

## 旧证据（修复前，仅存档）
`test_reports/f38/f38b_w50_b_20261127T090148Z/`：其 event 口径数字（spacing 三档 .4966）失效 = `[当前不可判定]`，以本目录为准。
