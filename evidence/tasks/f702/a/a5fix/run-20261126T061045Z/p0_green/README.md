# p0_green — 修复后 GREEN + 单飞语义

1. `minimal_repro_a5.py`（同一脚本）：A 不再 hung、`refresh_rounds=1`、C 正常返回；
   `defect_confirmed=false`（脚本退出码 1 为红色指示器的预期行为，不代表执行失败）。
   结果：`minimal_repro_a5.json` / `green_stdout.txt`。
2. `coldstart_singleflight_probe.py`：16 线程同时进入强制冷启动（禁用 poller）：
   - 0 hung、16/16 返回；
   - `refresh_rounds == 1`、`upstream_fetches == 1`、`port_fetch_calls == 1` → 单飞（二次检查）保留，无 O(N) 冗余轮；
   - coalesce=0 对照：16/16 返回、`refresh_rounds=0`（旧路径不受影响）。
   结果：`coldstart_singleflight_probe.json`（`pass=true`）。
