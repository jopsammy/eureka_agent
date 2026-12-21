# f37 W5 · 执行台账（group ledger）

> 归属：f37 B7 重构 · W5（可观测 / guard / 日志 / telemetry）group lead。
> 依据：`tasks.md §一/§六/§九`、`rules-7 §八/§十一`、`test_reports/f37/CONTRACT.md §0/§5/§7`。
> **B7 未闭合**；本台账只登记 W5 本批（P0）执行面与证据，不代 W3/W4/W6/W7 闭合。

## 1. 委派与 task_id

| 项 | 值 |
|---|---|
| 本组形态 | W5 group lead（general），主线程直接执行 |
| 派生叶 | **0**（默认不派叶；未触及并发上限 1） |
| `task_id` | 无（未派 subagent，无 ID 可回填；按 tasks.md §十一-5 口径登记） |
| 第二落点 | 本文件 + `test_reports/f37/w5/evidence/w5_p0.json` |
| 上级回填 | `tasks.md §一` W5 行的 `actual agent id` / 状态 **需主线程回填**（f37 四锚不由工作流直改） |

## 2. 任务执行面

| ID | 交付物 | 状态 | 闭合判据 | 证据 |
|---|---|---|---|---|
| W5-01 | `test_reports/f37/w5/healthz.md` + `fixtures/healthz_b7_*.json` | **本批完成（契约冻结）** | 传输/单位/缺省/stale；fixture 双通过/双拒绝；不含 `R-*` 判据 | `test_u0_b7_guard_healthz.py`（18 tests，含桥接线核验） |
| W5-02 | `u0_bridge_standalone.py` B7 看护段 | **本批完成（默认关）** | 只读 status/CPU/队列；只重启 worker；桥 PID 保护；退避/门槛/预算；无窗；parent pid 防孤儿 | `test_u0_b7_guard_logic.py`（28 tests，含真实 PID） |
| W5-03 | `u0_log_rotation.py` | **本批完成** | maxBytes/backupCount；归档不删；B7 独立日志；无窗 | `test_u0_log_rotation.py`（11 tests，含桥 writer 接线） |
| W5-04 | `test_reports/f37/w5/trips.md` + `w3b_requirements.md` | **本批完成（契约/需求单）** | 有界轮转与保留契约可机判；桥接线需求交 W3B | `test_u0_b7_guard_telemetry.py`（11 tests，含协议投影） |
| W5-05 | 本目录证据 | **接线核验完成；live/性能留 P1/P2** | healthz/guard/日志/trips 接线核验 + 红先证 + 自检；W3B 差异项已登记 | `evidence/w5_p0.json` + `evidence/w5_05_wiring.json` |

> W5-05 已核验 W3B 接线（healthz 11 字段/失败态 200、guard 只重启 worker、B7 独立日志、trips 协议同形）；
> **未做** live / B-B3 真 worker 生命周期重启 / healthz p99 / 0 客户端 CPU（需 P1/P2 SI 窗口）。
> W3B 差异项 D1/D2（`startedAt` 宽松、legacy 报 failed）见 `w3b_requirements.md §7`，须主线程路由 W3B。

## 3. 测试与命令

```powershell
python -m pytest modules/模块0_核适配层/test_u0_b7_guard_healthz.py `
  modules/模块0_核适配层/test_u0_b7_guard_logic.py `
  modules/模块0_核适配层/test_u0_b7_guard_telemetry.py `
  modules/模块0_核适配层/test_u0_log_rotation.py `
  modules/模块0_核适配层/test_u0_bridge_standalone.py `
  modules/模块0_核适配层/test_b7_bridge_integration.py -q
```

- 结果（W5-05 核验轮）：**rc=0；91 passed；40 subtests passed；31.23 s**。
- W5 新测单独跑：68 passed / 40 subtests / 3.95 s。
- 资源：未启 dev/共享桥；无长循环；子进程全部 CREATE_NO_WINDOW。

## 4. 写面核对

| 路径 | 动作 | owner 合规 |
|---|---|---|
| `modules/模块0_核适配层/u0_bridge_standalone.py` | 修改（B7 段 + 收尾 + CLI + guard worker 注入 parent pid） | ✅ W5 单写 |
| `modules/模块0_核适配层/u0_log_rotation.py` | 新建 | ✅ W5 单写 |
| `modules/模块0_核适配层/test_u0_b7_guard_*.py` / `test_u0_log_rotation.py` | 新建 + W5-05 扩展 | ✅ W5 测试面 |
| `test_reports/f37/w5/**` | 新建 + W5-05 证据/差异项 | ✅ W5 证据面 |
| `u0_http_bridge.py` / `u0_governance_consumer.py` / `u1/u2` / `public/**` / `.anchors/**` / f37 四锚 | 零改动（桥只读驱动） | ✅ 未触碰 |

## 5. 未闭合项（不宣称闭合）

1. **B7 未闭合**（W5 只完成 P0 + 接线核验）。
2. **W3B 差异项 D1/D2**（`startedAt` 宽松、legacy 报 failed）已登记 `w3b_requirements.md §7`，待主线程路由 W3B；W5 未改桥、未放宽契约。
3. B-B3（真实 worker 生命周期重启）需 P1/P2 SI 窗口；本批以真实 PID 替身验证 guard 控制面。
4. A-L8-03 healthz p99、B-B6/B-B7 0 客户端 CPU 需 SI/共享窗口实测。
5. `tasks.md` 台账/状态回填、`.trae/documents/` 变更档（rules-6）需主线程或后续批次处理。
6. `EUREKA_B7_DIR` / trips 单写者待 W3-0 冻结确认（现实现已与 W5 契约同值）。
