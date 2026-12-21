# f28 做干净批 · 闸门包（2026-11-04）

> 呈上级 / GN-004 / 人类。**本叶不自宣 f28 闭合、不代人类签收。**

## G-1 共享面事故（需人类知悉）

- 共享核 4096 于 **2026-11-04 01:22:19** 由 kernel guardian `respawn`：pid **17984 → 25096**。
- 证据：`kernel_standalone_events.log` 01:22:03/10/17 三次 `probe_miss`（阈值 3）→ 01:22:19 `respawn` → 01:22:24 `respawn_ok pid=25096`。
- 归因：本叶 01:20:55 经私有桥向共享核发出**真实 eureka 回合**（LLM 回合耗时 > guardian 探针窗口），**未执行任何 kill/restart 命令**；属负载间接触发。
- 现状：guardian 已自愈（lease `ac192f42…`，state=ready）；共享桥 8770 pid 14112 未变；人类 Cherry 23333 未启动。
- **待决**：是否接受「共享核上跑真实长回合」的风险口径；后续大回合是否必须改用私有核 / 先协调 guardian 阈值。

## G-2 本轮达成（可复核）

| 项 | 结果 | 证据 |
|---|---|---|
| C3 compact 200 | 私有桥→共享核，无 body → 200 `{"data": true}` | `channel_b_live.json` |
| C6 fork 去重 | 同 key 两次 → 同一 child；旧桥两 child | `channel_b_live.json` / `private_bridge_red_first.json` |
| C8 回退 | 清单补全 + 沙箱演练 verdict=true | `rollback_manifest.md` / `rollback_drill.json` |
| C8 双通道 | 机制→桥→渲染→核 聚合 | `README.md §三` |
| C8 i18n | f28 自身键序 3→0 | `i18n_order_compare.txt` |
| C7 | public 与 11-03 快照一致；opencode 自 11-01 零修改 | `c7_fingerprint.json` |

## G-3 未闭合 / 待裁

1. **C1**：WP0 正式收口 / 矩阵穷尽机判 / 契约判定冻结 — 待人类 Q1。
2. **C2**：能力语义运行时 + f26→f28 `模块3` 令牌未释放 — 追加批。
3. **C4/C5**：rev.2 残余（C4-e 归 f29；C5 项集合/reload 持久化/f29 对账）。
4. **C7**：无 pre-f28 public 基线；触核仍弱闭合。
5. **渲染层 UI fork 头取证**：dev-26 主进程 `kernel/bridge fetch failed`（`offset:0` + `fetch failed`），未从 UI 捕获请求头；以私有桥实测代偿并登记边界。
6. **`i18n:check`**：f28 自身已清零，剩余 `message.subagent` 键序为他车道（未授权不改）。

## G-4 建议选项（选择题，非开放填空）

| 选项 | 内容 | 代价 |
|---|---|---|
| **A（建议）** | 接受本轮 C3/C6/C8 证据为「可复核达成」；f28 保持未闭合；C1/C2/C4/C5/C7 按 §G-3 追加批/待裁；人类知悉 G-1 事故并确认后续共享核长回合口径 | 低；f28 仍不能签收 |
| B | 要求补渲染层 UI fork 头取证（换可用 dev 实例）后再评估 C6 | 中；需新 dev 窗口，避免共享核长回合 |
| C | 要求先修 `message.subagent` 键序（需他车道授权）再谈 C8 全绿 | 低；跨车道写面 |
| D | 维持 f28 不推进，等待人类 Q1–Q7 总裁 | 0 |
