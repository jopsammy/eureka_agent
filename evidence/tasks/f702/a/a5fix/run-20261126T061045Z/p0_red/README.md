# p0_red — 改前 RED 复证

- 脚本：`minimal_repro_a5.py`（原样拷贝自 `test_reports/f702/livebackfill/l2/run-20261126T054829Z/`，未改）。
- 运行：`python minimal_repro_a5.py`（captured_utc `2026-11-26T06:10:50Z`）。
- 结果文件：`minimal_repro_a5.json`；stdout：`red_stdout.txt`。

| 臂 | 条件 | 实测 |
|---|---|---|
| A（确定性） | coalesce=1，禁用 poller 竞争者 → 必走冷启动 | **hung=true，3.006s 未返回，refresh_rounds=0** |
| C（对照） | coalesce=0（旧逐连接路径） | 立即返回，hung=false |
| B（竞态采样） | coalesce=1 正常路径 + 快 fake port ×5 | 5/5 不 hung（poller 抢先，佐证机制级漏检） |

`defect_confirmed=true`，`lock_type=lock`（非重入）。
脚本退出码 1 是**红色指示器预期行为**（它自身断言“缺陷存在”），不是执行失败。
