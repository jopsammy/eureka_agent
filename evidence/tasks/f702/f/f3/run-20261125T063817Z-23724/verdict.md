# F3 · 判定（verdict）— run-20261125T063817Z-23724

> 判据原文：**F3 只作对照，不判缺陷**（`face-checklist.md` FC6-F3；`topology.md §二 F3`）。本文件的三值**只表示「对照数据是否采齐」**，不构成任何产品红/绿结论。

## 一、三值（逐交付项）

| 交付项 | 判据 | 三值 | 证据 |
|---|---|---|---|
| ① prereg（F3-r1）先于采样 | prereg.mtime < 首采样 | **已闭合** | `prereg.json` mtime `14:38:35` < 首个 `send` `14:45:31` |
| ② Madoka 开关取证（live） | ON→OFF 成功 + 复核 + 负证 | **已闭合** | `madoka_toggle_probe.md`（`discover.json` / `token_gate_probe.txt`） |
| ③ 采样（逐样本可复算时间戳） | 每样本有原始帧 + 首字/完成时刻 | **已闭合** | `samples/p1..p6_sse.jsonl`、`probe.json` |
| ④ 对照表 | OFF 基线表 | **已闭合** | `table.md` |
| **F3-r1 对照数据是否采齐** | ①∧②∧③∧④ | **已闭合（已采齐）** | 本目录 |

> **本叶交付判据满足**；面-A `FC6-F3` 的最终「面级闭合」由**面-A leader 吸收裁决**——本叶**不越级宣称面/全局闭合**。

## 二、关键结果（OFF 基线，n=6）

- 文本可见率 = **1.0（6/6）**；首字 p50/p95 = **1111.8 / 1768.4 ms**；完成 p50/p95 同值（短问答一次 flush）。
- 内核 `latency_ms` 936–1802；桥层开销（首字−内核）48.7–111.0 ms；模型 `deepseek-flash`。

## 三、口径限制与残差（诚实边界，不写成 PASS 假绿）

1. **测量层 = 桥 API + SSE**（`/api/event` 的 `part.text` / `session.idle`），**非 live Cherry DOM/CDP**。原因：Madoka OFF 时 UI eureka 路由不可达（能力 7/43），本轮以桥 API 驱动内核采「文本可见/时延」。拓扑 `F3` 原列 SI live Cherry/CDP → **UI-DOM 可见性本轮未采**（记为残差，供面-A leader 决定是否需追加 DOM 侧采样）。
2. **仅 OFF 一侧**；ON 对照不在 F3 本叶范围。
3. **n=6（<21）**：p95 计算值≈max，仅粗基线，不作显著性结论。
4. **装置适配**：计划 bridge 口 8838 实测 `WinError 10013` 不可绑 → 用相邻可绑 8839（`EUREKA_BRIDGE_PORT`）；vite/cdp/api/kernel/hsg 均按 offset 68 邻域且非共享面。
5. **内核看护观察（非采样窗内）**：dev-68 内核 guardian 于采样前 `14:45:21` respawn 一次、采样后 `14:46:31+` 报 `half_dead(event_append_lag)` 再 respawn；**采样窗 `14:45:30–14:46:01` 内无 respawn**，6 样本一致。按污染策略记录，不作产品判定。

## 四、清理与隔离

- `start_dev.py --stop`（offset 68 / full）→ 仅停本实例：`killed=[start_dev child 28508, dev(owned) 13576, hsg(owned) 28096]` + 本实例 kernel/bridge standalone guard stop（rc=0）；`health_after` 全 false；本实例六口 `5241/9401/23401/23402/23404/8839/8847` 释放（实测无 LISTEN）。
- 全局 `madoka_state.json` 未变（`enabled=true, revision=154`）——启闭状态经 env 重定向隔离，未污染共享治理状态。
- 共享面 `4096/23336/8770/23333` 全程未触碰。

## 五、需面-A leader 知悉（非缺陷，属协同观察）

- 清理窗口（≈`14:47:40`）前后观察到**他路若干 python 进程/端口消失**（如 `23334/24814/24815/8779`）与**新 AEP shard / bridge 8772 出现**。本实例 `--stop` 的 `killed` 列表**仅含本实例 PID**，未点名他路 PID；`8772`（他路桥）与 `23333`（human Cherry）完好。**归因未定，非本叶可断言**；本叶未对他路做任何清场动作，按 §4.15 仅记录，交协同方核对。
