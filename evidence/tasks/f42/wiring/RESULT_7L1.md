# f42 · 7L-1 · 8770 桥换装 + 烟测 结果

> 叶：f42 支线 7L-1（桥换装 + 烟测）。角色：叶（末级执行，闭合"8770 加载 7G-2 补丁并可用"）。
> 2026-11-27 23:08 通告 → 23:10:03 停 → 23:10:19 恢复 → 23:11 三端点 + TUI 烟测。
> 全程未改产品代码、未改账本、未打印密钥、未按名清场。

---

## 一、判定（四值）

| 项 | 四值 | 依据 |
|---|---|---|
| 受控停机（自有机制） | **PASS** | `stop_flow` 精确杀 guard 15120 + bridge 36344；8770 于 23:10:05 释放 |
| 起新 + `/healthz` 就绪 | **PASS** | `launch_detached`（新 guard 40164）；`/healthz` 200（新 bridge 31656） |
| `/healthz.governance` | **PASS** | `status=ok / degraded=false`（键存在 = 新代码生效） |
| `GET /api/session` | **PASS** | 200，`data.sessions` 数组 6 条，**与核 `/session` 6 条一致** |
| `GET /api/session/active` | **PASS** | 200，`{session_ids: [], source: "kernel", stale: false}` |
| `GET /api/capability/semantics` | **PASS** | 200，`schemaVersion 1.0.0 / semanticVersion 1.1.0 / count 12` |
| TUI `/sessions` | **PASS** | header `会话列表[桥+本地索引]`，行 1–6 均 `eureka`，无 `桥拉取失败` |
| TUI `/models` | **PASS** | header `模型目录（试用期静态…）`，行 `deepseek-flash  试用期静态` |
| TUI 关闭 | **PASS** | 按自身 PID 42044 关闭，`alive_after=false` |

**总判定：PASS**（8/8；两处**与任务文字口径的偏差**见 §五，均为可解释的观测差异，非产品红）。

---

## 二、停机 / 恢复与 pid 变迁

| 时刻（+08:00） | 事件 | pid |
|---|---|---|
| 2026-11-27 18:00:10 | （换装前）旧桥绑定 | bridge **36344** / guard **15120** |
| 23:10:03 | `stop_flow` 精确停旧 guard，随即停旧 bridge | 15120 ✝ / 36344 ✝ |
| 23:10:05 | 8770 端口释放（`connect` 失败，1697ms） | — |
| 23:10:05 | `launch_detached(port=8770, wait_ready_s=5)` → 新 guard | guard **40164** |
| 23:10:17 | 新 bridge 绑定（`startedAt`） | bridge **31656** |
| 23:10:19 | `/healthz` 200（`kernelChannel=up`，kernel `23336`） | — |
| 23:10:19 ~ 23:11 | 三端点 200 + TUI `/sessions` `/models` | TUI 15496 / 42044（均按 PID 关闭） |

- **实测不可用窗口 ≈ 16s**（23:10:03 → 23:10:19），**超出通告的 3–8s 估计**（偏差登记见 §五-1）。
- 核 `23336` 全程未动；guard 仅本实例自身 PID。

## 三、`healthz.governance` 原文（截断 300 字）

```json
{"status": "ok", "degraded": false, "reason": "", "repairs": 0, "repairKinds": {}, "eventsPath": "D:\\eureka_agent\\modules\\模块3_控制面闸门\\data\\submission_events.jsonl", "repairLogPath": "D:\\eureka_agent\\modules\\模块3_控制面闸门\\data\\submission_repairs.jsonl", "ledgerSha256": "9b2dc26920350cdd29ad71286c
```

（`ledgerSha256` 前缀 `9b2dc26...` 为**换装前 18:00–23:10 期间追加事件后的现行账本**；`submissions`/`checkedAtMs` 见 `post_healthz.json` 全文。）

## 四、端点与 TUI 证据

| 断言 | 实测 |
|---|---|
| `/api/session` `data.sessions` 数组 | 是（6 条；`source` 见 `pre/post` JSON） |
| 与核会话数一致 | 桥 6 == 核 `/session` 6 ✅ |
| `/api/session/active` | 200，空活动集（无在跑会话）✅ |
| `/api/capability/semantics` | 200，`count=12` ✅ |
| TUI `/sessions` 列表 | 行号 `[1,2,3,4,5,6]`，全部 `eureka`；无错误横幅 ✅ |
| TUI `/models` 静态表 | `deepseek-flash  试用期静态`（与 `STATIC_MODELS[0]` 一致）✅ |

证据目录：

- `test_reports/f42/wiring/evidence/bridge_restart_7l1_20261127_231003/`：`pre_healthz.json`、`post_healthz.json`、`endpoints.json`、`result.json`
- `test_reports/f42/wiring/evidence/tui_smoke_7l1_20261127_231102/`：**首跑**（探针缺陷，见 §五-3）
- `test_reports/f42/wiring/evidence/tui_smoke_7l1_20261127_231126/`：**判据修正后**（终判 PASS，`frame_sessions.txt` / `frame_models.txt` / `result.json`）

## 五、异常 / 偏差（全部登记，不掩盖）

1. **恢复窗口 16s > 通告估计 3–8s**：主因是 guard `spawn_initial` 后新桥冷启动（重模块导入 + 2.64MB 账本 tolerant 加载 + prewarm 就绪闸门 ≤1.8s）。不影响判定（PASS），但**通告估计偏乐观**，下次通告应写「5–20s」。
2. **`repairs=0` ≠ 任务文字 `repairs≈1`**：真账本已于 17:58 由 7G-1 手工删除重复行 L4279，**新代码 tolerant 加载无可折叠项**，故 0；`repairs=1` 的证据在 7G-2 对"修复前副本"的折叠（`evidence/ledger_robustness/healthz_probe.json`，`duplicate_sequence=1`）。**"键存在 + status=ok + degraded=false" 成立 = 新代码已加载**；0 为正确值，非失败。
3. **TUI 首跑 FAIL 是探针缺陷**：首版行断言用 `^\s*1\.\s`，但 ConPTY 输出在行首带框线字符（`││▸  1. eureka`），`\s` 不匹配框线 → false-negative。修正为"提取行号集合 `{1..6}` 且首行为 1"后 PASS；**两次运行证据均留档**，不覆盖首跑。
4. **`/api/session` 6 条 ≠ 任务文字 13 条**：会话集是**动态**的（18:06 快照 13 条，此后核侧清理到 6 条）。判据改为"数组非空且与核一致"，桥 6 == 核 6 成立；硬写 13 会把"会话生命周期"误判成产品红。

## 六、脚本纪律（承重）

- `_restart_bridge_7l1.py`：inner `Deadline(100s, iterations_cap=2000)` + `run_with_wall(120s)` → exit 124；所有轮询有迭代上限；打印 `pid=4208`；实测 `wall_ms=16702`。失败不自动重试同法。
- `_tui_smoke_7l1.py`：inner `Deadline(60s)` + hard 90s；TUI 在 `finally` 按自身 PID terminate→kill；实测 `wall_ms=11961`。
- 两者均无可见窗（`u0`/`taskkill` 用 `_NO_WINDOW` / winpty 无 UI）。

## 七、复算入口

```
cd D:\eureka_agent
python -X utf8 test_reports\f42\wiring\_restart_bridge_7l1.py     # 会再次重启（>5min 不涉及；单案 120s 墙）
python -X utf8 test_reports\f42\wiring\_tui_smoke_7l1.py          # 只读 8770
```

> 注意：重启脚本可重入，但会再次造成 ~16s 共享断连——复算前按 §二 重新通告。
