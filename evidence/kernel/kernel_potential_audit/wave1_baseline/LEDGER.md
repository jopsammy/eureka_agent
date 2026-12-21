# Wave1 dispatch ledger

| 角色 | subagent_type | description | actual_agent_id (task_id) | 第二落点 | 状态 |
|---|---|---|---|---|---|
| 中层（group lead） | — | 核潜力审计第1波 · 基线采样 | 主线程（非 subagent） | 本目录 | 组级收口 |
| 旧核采样叶 | general | 旧核基线采样 | `ses_e11d1a0bdffe0z6OeMlxdJw3GZ` | `raw/*_old.jsonl` + `raw/_adapter/*_old/` | 已完成（B8 分片 11+10） |
| 新核采样叶 | general | 新核基线采样 | `ses_e11d177adffeVUK95sm2WPqHsw` | `raw/*_new.jsonl` + `raw/_adapter/*_new/` | 已完成（B3/B8/B9 受事件面缺陷影响，由中层补采） |

> 注：新核初轮 B3 TIMEOUT、B8/B9 不足；中层在修复共享脚本路径/心跳后，重置新核 truth.db，以 `run_battery.py`（经 F40 adapter）补采 B1/B2/B5/B6/B7/B3/B4/B8/B9。最终新核数据落在干净实例 PID 40252。
