# E2b · N-scale 作图口径（round 2 更新）

- **fig2 / fig8 取消跨 N 连线**：点仅作容量点，不作扩展性曲线。
- **fig2 整体标 SUPERSEDED_WINDOW_MISMATCH**（水印）：首轮 `e2b/scale/**` 各臂/各案 steady 窗不同（5s / 30–60s / 20–30s），保留仅作历史对照。
- **fig8 重绘为真实 shard 数据**：x=N（50/100），双轴 = A0 cps（左，log）+ 真实 `n_shards`（右）；x 轴标注 `covers_n`、shards、capacity。数据源 `metrics.N_SCALE_LFL` / `e2b/scale_lfl/**`。
- **fig9 新增**：只画本轮 like-for-like（`e2b/scale_lfl/**`），W1/W2 fixed vs baseline cps，标 `baseline_collapsed` / `baseline_floor` 与同 N 比值；旧 `e2b/scale/**` 排除。
- 本轮 8 格参数全同（45 s steady / 1 s warmup / 8 s drain / 200 ms poll / 3000 max-api-calls），同 N 对可比；但 baseline 全部崩塌（cps < 1.0），比值仅作下界，不称扩展性。
- fig1 的 W1 双轴（cps 主 + effective 副）保留；fig4 同。
