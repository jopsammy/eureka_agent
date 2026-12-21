# M4 协同锚点（F701 E0 / run_0 / treatment_fixed）

- 时间：2026-11-10T17:38+08:00
- 支线：F701（S5 内特殊支线）· Campaign 1 · E0-TREAT(fixed)
- 实例归属：本实例由 `arms/arm_env.start_treatment` 拉起（隔离 gateway + exec + N shard 子进程），
  offset=50（vite 5223 / cdp 9383 / api 23383 段）；所有端口与 PID 由本实例启动记录 + `/healthz` 提供。
- 注入对象：**仅** `/healthz.pool.shards[]` 中属于本实例的 **1 个 shard PID**。
- 排除（硬）：共享核 4096、共享桥 8770、人类 Cherry 23333、任何不在本实例 `/healthz` 清单内的 PID。
- 注入方式：`terminate`（非 hard kill），仅按 PID 精确注入；不按进程名匹配、不做跨支线清场。
- 预期：被 kill 分片上的 session **fail-closed**（409/503 + 明确错误码）；其余分片 session 不受影响；
  `seq` 无空洞；`session.terminal` 仍恰好一次；支持重新放置。
- 清理：本案结束由 `arm_env.stop` 精确终止本实例全部 PID，并断言端口释放、`alive_after=[]`。
- 授权：E0 预注册 `stop_conditions` + `metrics_contract@0 §M4`；人类已批准 E0 执行（2026-11-10）。
