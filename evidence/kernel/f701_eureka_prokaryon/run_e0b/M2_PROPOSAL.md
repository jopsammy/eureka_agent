# M2 口径修正提案（**只提案，不应用**）

> 依据：E0（尾流窗）vs E0b（closed-loop）实测。**本提案不改任何现有判据、不重判 E0**；应用需人类裁决（属契约变更 → V2/s0601）。

## P1 窗口位置（核心）
- **现状**：`inject_sessions()` 先注入 N 个会话，**注入完成后**才开 5s 稳态窗 → 测的是「尾流 churn」，A0 单次 run 后静默 ⇒ 天然低。
- **提案**：改为 **closed-loop**（worker 持续 create→prompt→等完成→下一轮），稳态窗内持续有在途工作；或至少「注入与采样重叠」。
- **证据**：window_share 从 7.1%/1.6% → 44–85%；E0b 下 A0 与 baseline 都 >0 完成。

## P2 吞吐定义
- **现状**：`events/s`（事件更多 = 更高）→ 奖励 churn。
- **提案**：主标量 = **`completed_sessions_per_s`（或 completed_turns_per_s）**；`events/s` 降为辅助，且同时报 **`effective_events/s`**（diaglib 规则）。
- **证据**：baseline 855 事件中 393 为 churn（46%）；A0 500 中 200 为 churn（40%）。

## P3 归一化（必须同时报）
- 每会话 / 每 turn / 每**有效事件** / 完成会话每秒 / 队列峰值 / `window_share`。
- **证据**：E0 的 12.9× 在整轮分母下只有 1.28×（`run_0/diag/normalization.json`）。

## P4 规模口径
- `N_declared=100` 在 baseline 上**不可测**（fake N=100 completed=0、queue=100；N=50 也 0）。
- **提案**：M2 判定规模改为「**两臂都可承载的 N**」（本轮 N=20），并把 N=100 单列为「容量上界探针」（BLOCKED 即记基线容量不足，不得当绿）。
- **证据**：`verdict.json.n100`。

## P5 器械配套
- poll 频率随 N 调整（N=100 → ≥100ms），adapter 加 `/session/status` 短缓存（≤50ms），避免连接拒绝；
- baseline 完成判定 = 「观测到 busy → 回到非 busy」（不要求 messages≥2）。
- **证据**：本轮 D-T2-5/D-T2-6（见 checklist §二十三）。

## 不做的部分
- 不修改 `probe_m2.py`/`probe_lib.py`/`redfirst.py`/manifest/verdict；
- 不在本轮应用；不改 E0 结论。
