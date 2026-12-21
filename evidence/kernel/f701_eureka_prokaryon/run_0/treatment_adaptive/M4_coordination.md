# M4 协同锚点（F701 E0 / run_0 / treatment_adaptive）
- 时间：2026-11-10T17:40+08:00；支线 F701 · E0-TREAT(adaptive)；offset=50
- 注入对象：仅 `/healthz.pool.shards[]` 中属于本实例的 1 个 shard PID（terminate）
- 排除（硬）：共享核 4096 / 共享桥 8770 / Cherry 23333 / 非本实例 PID
- 预期：受伤分片 fail-closed；其余分片不受影响；seq 无空洞；terminal 恰好一次；可重放置
- 清理：arm_env.stop 精确终止本实例 PID，断言 alive_after=[]、端口释放
