# 闸门包：f34 root-auto 红队样本（返回上级）

> 叶不自报 task_id；以下为证据 + 待决选项，供上级裁决/续接。

## 1. 证据（可独立复核）

| 证据 | 路径 | 作用 |
|---|---|---|
| 最终 run | `phaseB/root_strict/result.json` | 全字段：strict/terminate/repacing/recovery/delta/cleanup |
| guard 事件 | `phaseB/root_strict/run_165637/guard/events.jsonl` | `root_strict_pending` → `arbitration/terminating` → `terminated` → `root_arbitration` → `root_repacing_attempt/result` |
| guard 心跳 | `phaseB/root_strict/run_165637/guard/heartbeat.json` | 真实 guard PID/seq/stats/stream |
| 红先证 | `phaseB/red_first.json` | RED 3/3 AssertionError；GREEN 13/13；自检 16/16 |
| 攻击设计 | `phaseB/ATTACK_DESIGN.md` | 判据、必要条件、边界、复跑命令 |
| 失败归因 | `phaseA/probe_*.json` + `README.md §三` | A1–A6 可复算失败原因 |
| 完整性 | `MANIFEST.sha256.json` | 证据哈希 |

## 2. 四值与三值

| 项 | 值 | 说明 |
|---|---|---|
| root-auto 严格级 | **PASS**（受控 provider 边界） | 真实核/桥/guard；唯一替换 = provider 上游 |
| C-f34-3 | **未闭合（条件：root-auto 子项已清）** | 主行动/Cherry 终止 + main-action TerminalRecord 未覆盖；T1/T8 未重跑 |
| CP-f34-2 | **未闭合** | 聚合判据 |
| CP-f34-final | **未闭合** | 聚合判据 |

## 3. 待上级/人类裁决

1. **root-auto 残余是否可就此销项**？
   - A. 接受：受控 provider 边界已明确，root-auto 子项 PASS，销项；C-f34-3 剩余项单列。
   - B. 要求真实 dev/Cherry 主行动路径再补一样本（需 dev 实例 + 内存窗口；本机当前 free ~8.2GB，dev 约 2.6GB 后 guard 的 avail≥6144 会触发 resource_guard_stop，需先释放资源或人类批准窗口）。
   - C. 维持未判定。
2. **main-action TerminalRecord 是否必须由后续 dev 窗口补**？（kernel-direct 样本无 `cancelReason.terminal`）
3. **红队手法是否入 `mechanism_table.md`/工艺手册**（已 append 到 `mechanism_table.md §E`，待复核）。

## 4. 不宣称

- 不宣称 C-f34-3/CP-f34-2/CP-f34-final 全绿。
- 不把受控上游外推为真实模型样本。
- 不把 kernel-direct 冒充 `cherry_main_action`。
