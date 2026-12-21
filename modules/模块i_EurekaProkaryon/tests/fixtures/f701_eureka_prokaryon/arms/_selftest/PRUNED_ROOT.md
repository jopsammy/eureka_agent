# PRUNED：_selftest 下的 baseline_root（opencode 隔离 XDG 运行目录）

- 时间：2026-11-10；删除 11 个 root / 24197 文件 / 395.8 MB
- 原因：harness 自测的临时运行目录（logs/cache/state/snapshots），非证据
- 保留：各 selftest 的 result/arm.db/arm_state.json/cleanup.json
- 可恢复：重跑 	est_arm_harness.py / un_case.py 同参即可

