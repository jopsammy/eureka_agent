# PRUNED: baseline_root（opencode 隔离 XDG 运行目录）

- 删除时间：2026-11-10
- 文件数：1605；字节：
- 原因：临时运行目录（logs/cache/state/snapshots），非九件证据；保留 arm.db（镜像账本）/arm_state.json/cleanup.json
- 可恢复：重跑该 case（同一 manifest/参数）即可重建
- 共享面：未触碰共享核/桥/Cherry

