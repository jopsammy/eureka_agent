# K1 隔离复测结果（`/session/status` 扇出修复）

> **隔离实验，非正式 MDLT 证据；叶自测不作全局闭合证据。** group lead 整合复跑 + 主线程独立复核叶复算。

- elapsed: 130.3 s ｜ status: `measured` ｜ deadline_hit: `False`

## 一、环境事实
| 项 | 值 |
|---|---|
| 隔离端口 | 24100 |
| server PID | 10008 |
| shard PIDs (CIM) | [8488, 31340, 35492] |
| 副本 | `D:\eureka_agent\test_reports\instances\incident_eureka_death\k1\db\truth_copy.db` |
| 快照 | sqlite3 read-only backup / integrity=ok / 654.7ms |
| 计数 | rm_session=1101 event=24594 rm_part=10381 rm_message=4449 |
| healthz ready | True（attempts=1, 1082.7ms） |

## 二、先测：耗时占比（修复主导项判定）
- 全量列表翻页：pages=6 rows=1101 total=4814.3ms（每页见下）
- 单会话 `/session/{id}/state` 采样：samples=30 success=30 p50=3367.8ms avg=3540.3ms max=4927.4ms
- **旧扇出估算** = per-state p50(3367.8ms) × rm_session(1101) = **3707947.8ms**（O(全部历史)）
- **结论**：`state()` 逐会话扇出是主导项（3707947.8ms 量级），`list_sessions` 全量翻页仅 4814.3ms（次要）。
- **口径（诚实边界）**：上列旧扇出估算按 **HTTP `/session/{id}/state` 采样**（含 HTTP + 冷面竞争）为**上界**；旧实现 `_opencode_session_status` 实为**进程内** `service.state()` 串行（每会话 durable `fetch_events(limit=5000)`）。V0 基线实测端到端 3/3 超时（>120s 未跑完）与本结论方向一致——主导项是 O(全部历史) 的 `state()` 扇出，而非列表翻页。

### 列表逐页
| page | ms | rows | error |
|---|---|---|---|
| 1 | 823.1 | 200 | — |
| 2 | 762.6 | 200 | — |
| 3 | 726.0 | 200 | — |
| 4 | 697.8 | 200 | — |
| 5 | 812.6 | 200 | — |
| 6 | 988.1 | 101 | — |

## 三、修复后复测 `/session/status`
### 冷启动 S0（health 后即测，事故条件）
| round | timeout_s | ms | HTTP | bytes | timeout | n_total | n_busy | error |
|---|---|---|---|---|---|---|---|---|
| 1 | 30.0 | 788.7 | 200 | 51748 | False | 1101 | 0 | — |
| 2 | 30.0 | 17.5 | 200 | 51748 | False | 1101 | 0 | — |
| 3 | 30.0 | 16.6 | 200 | 51748 | False | 1101 | 0 | — |
| 4 | 30.0 | 15.6 | 200 | 51748 | False | 1101 | 0 | — |
| 5 | 30.0 | 38.6 | 200 | 51748 | False | 1101 | 0 | — |
| 6 | 30.0 | 17.5 | 200 | 51748 | False | 1101 | 0 | — |

统计：samples=6 success=6 timeouts=0 p50=17.5ms p95=601.2ms
判定：**达标（p95=601.2ms < 1000ms）**

### 暖态 S1（列表/采样后）
| round | timeout_s | ms | HTTP | bytes | timeout | n_total | n_busy | error |
|---|---|---|---|---|---|---|---|---|
| 1 | 30.0 | 38.0 | 200 | 51748 | False | 1101 | 0 | — |
| 2 | 30.0 | 36.6 | 200 | 51748 | False | 1101 | 0 | — |
| 3 | 30.0 | 34.3 | 200 | 51748 | False | 1101 | 0 | — |
| 4 | 30.0 | 33.0 | 200 | 51748 | False | 1101 | 0 | — |
| 5 | 30.0 | 112.9 | 200 | 51748 | False | 1101 | 0 | — |
| 6 | 30.0 | 52.7 | 200 | 51748 | False | 1101 | 0 | — |

统计：samples=6 success=6 timeouts=0 p50=37.3ms p95=97.9ms
判定：**达标（p95=97.9ms < 1000ms）**

## 四、判据与结论
- 目标：`/session/status` p95 < 1s。
- 冷 S0 p95=601.2ms ｜ 暖 S1 p95=97.9ms ｜ 总判：**达标（p95=97.9ms < 1000ms）**
- 响应形状不变：n_total 见上表（应≈副本 rm_session=1101）；n_busy=历史会话 idle（预期 0）。

## 五、清理记录
- 端口 24100 清理后仍在监听：`False`
- 清理 PID：
- pid=35492 stopped=True method=Stop-Process -Force
- pid=31340 stopped=True method=Stop-Process -Force
- pid=8488 stopped=True method=Stop-Process -Force
- pid=10008 stopped=True method=Stop-Process -Force

## 六、复算命令
```powershell
& "D:\miniconda3\python.exe" "D:\eureka_agent\test_reports\instances\incident_eureka_death\k1\measure_k1.py"
```
产物：`measure_k1.log` / `server.stdout.log` / `server.stderr.log` / `k1.json` / `RESULT.md`。

## 七、验收自检
- 共享 23336/8770 未被触碰：是（仅隔离端口 24100，仅按本脚本 PID 清理）。
- 进程/端口清零：见第五节；port_still_listening=`False`。
- 数据可复算：见第六节。
- 局限：单实例冷启动首屏；3–6 样本统计功效有限；副本只读快照（写入落副本）；冷面消费者默认回放 24594 事件为生产默认行为。
