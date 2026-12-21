# f34 T3-4 补证：同一类逐层 live 样本经 Cherry 主进程 main-action 产出归因 record

> 人类 2026-11-03 选择 **B：要求同一 live 样本也产出归因 record**。
> 本叶承接 `test_reports/f34/w1/t3_live_layered_20261103/`（该样本走 kernel-direct
> `--no-main-action`，无 Cherry 主进程 main-action server ⇒ 不产生 M13
> `terminalAttribution` record，T3-4 evaluable=false）。
> 本轮用**同一类逐层样本**（target + layer1 至少 2 个后代同时挂起），但经
> **Cherry dev 实例 + main-action server** 路径终止，产出真实 record 并判定 T3-4。

## 1. 结论（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| **T3-4（本样本）** | **已闭合** | target 与两个后代共 3 条 `terminalAttribution.record` = `guard/failed/arbitrated`、`mismatch=false`、`terminatedBy=cherry_main_action`、`terminationPath=main_action`；record frameId 与 guard 账本 `cancelReason.terminal` / `result.terminal` / 核 DB part `cancelReason.terminal` 完全同帧 |
| **T3-1（同一样本）** | **已闭合** | strict：required_layers=[0,1]，layer0 evidence_total=3、layer1 evidence_total=6（`terminated_sessions=2`）；`missing_layers=[]` / `under_min_layers=[]` |
| **T3-2（同一样本）** | **已闭合** | notifications=3、delivered=3/3、fallback=0、parent_message_calls=0、parent_delta=0、root_delta=0 |
| 器械自检 | **通过** | 14/14 全 true（见 §5） |
| 红先证 | **通过** | 11 组两跑：RED 全部 `AssertionError`、GREEN 全部通过 |
| C-f34-3 / f34 总闭合 | **不由本叶判定** | 本叶只提交 T3-4 + 同一样本 T3-1/T3-2 证据 |

**同一样本同时满足 T3-1 / T3-2 / T3-4**（不是拼接样本）。

## 2. 实例与路径（offset 26）

| 项 | 值 |
|---|---|
| dev 实例 | `EUREKA_SPECTRUM_OFFSET=26`，`python start_dev.py --no-kill` |
| 端口 | vite **5199** / cdp **9359** / api **23359** |
| API/main-action owner | **25368**（`f34e_main_action.json` 记录 `baseUrl=http://127.0.0.1:3344`、同一 pid） |
| 共享核 4096 | owner **30864**，`/api/health` 200；**未重启/未停机** |
| 共享桥 8770 | owner **25880**，`/healthz` 200；**未重启/未停机** |
| 人类 Cherry 23333 | owner **3620**；未触碰 |
| Cherry agents.db | `test_reports/instances/dev-26/userData/Data/agents.db`（映射源） |

样本构造沿用 pinned 现场脚本 `test_reports/f34/w1_live/guard_map_20261103/guard_case.py`
（UI 注入 + CDP 观测 + guard 驱动），**只改测试提示词与实例环境**；**未改任何产品代码**。
guard 参数：`--window-ms 8000 --root-mode never --no-repacing --agents-db <dev-26 db>
--no-agents-db-auto`，**未带 `--no-main-action`**（主进程 action server 启用），
`--guard-stage after_target`（先形成 depth2 + 2 挂起后代，再起 guard）。

## 3. 样本与终止链

真实 task 链：`root → A → B(target) → C1,C2`；B 与 C1/C2 都以
`python -c "import time; time.sleep(300)"` 挂起；观测时 target 与两个后代均为 `running`。

| 角色 | kernel id | DOM id | depth | silenceMs | 终止 record frameId |
|---|---|---|---|---|---|
| C1 | `ses_e60b1c8dfffeyxfWNY1ELxuPHC` | `session_1793674065721_d10qwa22o` | 3 | 9261 | `trm_5f34e3e6-01c5-49b0-8e58-9b465831d0e5` |
| C2 | `ses_e60b1cab7ffe2jgAi4oFp62GXW` | `session_1793674065274_0mzqlgi9c` | 3 | 13178 | `trm_b9ee40a9-ee5d-481d-a177-6f17b212f12a` |
| **B（target）** | `ses_e60b1d148ffei3dln200zFIZbK` | `session_1793674063582_3kujdtkg7` | 2 | 12160 | `trm_0f9dddbb-082a-44f4-9ade-4cbabfcd3348` |

终止顺序 = **最深优先** C1(depth3) → C2(depth3) → B(depth2)（与 kernel-direct 样本同形）。

## 4. T3-4 record（关键字段）

target record（`T3R/guard/events.jsonl` 的 `arbitration#status=terminated#result.terminalAttribution`）：

```json
{
  "source": "guard_projection",
  "record": {
    "frameId": "trm_0f9dddbb-082a-44f4-9ade-4cbabfcd3348",
    "actor": "guard",
    "state": "failed",
    "cause": "arbitrated"
  },
  "mismatch": false
}
```

四路同帧一致性（target）：

1. `result.terminalAttribution.record.frameId`
2. `result.terminal.frameId`
3. `cancelReason.terminal.frameId`
4. 核 DB `part.state.metadata.cancelReason.terminal.frameId`（`kernel_target_part_record.json`）

四条均 = `trm_0f9dddbb-082a-44f4-9ade-4cbabfcd3348`；
`mainActionResult.record`（主进程 HTTP 回执）携带 `targetSessionId=session_…` /
`parentSessionId=session_…` / `idempotencyKey=f34e:ses_…:…` / `evidence=[action_receipt(main), idle_confirm(kernel)]`。
**与 guard 账本终止者一致**：record 的 `actor/state/cause` 与
`arbitration` 行 ``cancelReason.terminal`` 的 `actor/state/cause` 逐字段相等。

三条 terminated 全部满足：`closed_set=true`、`mismatch=false`、`frame_consistent=true`、
`record_matches_guard_ledger=true`、`mappedSessionId` 均为 `session_*`。

## 5. 器械自检（观测动作确实发生）

`red_first_record.py` 的 `self_checks`（14/14 全 true）：

- artifact 可加载且 `status=observed`
- 3 条 terminated 会话均在核 DB `session` 表（target + 两个后代）
- target record frameId 可在核 DB part 中检索到
- guard pid（31364）= 账本事件 pid = 心跳 pid
- 3 条 `main_action_ok` 投影（每 terminated 会话一条）
- 映射生效：`main_action_attempt.mappedSessionId` 全为 `session_*`
- 注入 readback=true（8/8 CDP 自检）
- DOM 重观测命中 target 节点（depth=2）且两个后代 `failed/terminated=true`
- guard 账本 3 条 terminated；3 条 `parent_notification.delivered=true`

## 6. 红先证（两跑制）

`red_first_record.py`：每组先跑 RED（反事实断言，**期望 `AssertionError`**）再跑 GREEN
（正向断言，必须通过）。

| # | 判据 | RED（反事实） | GREEN |
|---|---|---|---|
| 1 | T3-4 record 闭集 | 断言闭集为假 → `AssertionError` | 闭集为真 → pass |
| 2 | T3-4 `mismatch=false` | 断言 mismatch 全 false 为假 → `AssertionError` | pass |
| 3 | T3-4 frame 与 guard 账本一致 | 断言不一致 → `AssertionError` | pass |
| 4 | T3-4 record 与 guard 账本逐字段一致 | 断言不一致 → `AssertionError` | pass |
| 5 | T3-4 路径 = main_action（非 kernel-direct） | 断言为 kernel-direct → `AssertionError` | pass |
| 6 | 样本前置：depth≥2 且 ≥2 后代 | 断言不满足 → `AssertionError` | pass |
| 7 | T3-1 strict ok | 断言 ok=false → `AssertionError` | pass |
| 8 | layer0 evidence ≥2 | 断言 <2 → `AssertionError` | pass |
| 9 | layer1 terminated ≥2 | 断言 <2 → `AssertionError` | pass |
| 10 | T3-2 ok | 断言 ok=false → `AssertionError` | pass |
| 11 | projection 面计数 = terminated 数 | 断言不等 → `AssertionError` | pass |

结果：`proofs_ok=true`、`selfcheck_ok=true`、`verdict_T3_4=已闭合`。

## 7. 独立复算

```powershell
$D = "D:\eureka_agent\test_reports\f34\w1\t3_record_20261103"

# 1) 复用既有严格口径复算器（其输入正是 guard_case result.json）
python D:\eureka_agent\test_reports\f34\w1\t3_strict_20261103\analyze_t3_strict.py `
  --artifact "$D\T3R\result.json" --json-out "$D\live_record_strict.json" --md-out "$D\live_record_table.md"

# 2) record 提取 + 内联核 DB / 账本一致性
python "$D\extract_record_evidence.py"

# 3) 器械自检 + 红先证两跑
python "$D\red_first_record.py"

# 4) 核 DB target part 的 M13 record 原文
python "$D\kernel_part_record_probe.py"

# 5) 运行后 DOM 复观测（只读，连本实例 CDP 9359）
python "$D\reobserve_dom.py"
```

## 8. 文件清单

| 文件 | 作用 |
|---|---|
| `conductor_record_layered.py` | 现场样本构造（pinned `guard_case.py` 包装；main-action 启用） |
| `launch_dev26.py` / `wait_dev26.py` / `snapshot_env.py` | offset 26 dev 拉起 / 就绪轮询 / 资源与端口快照 |
| `T3R/result.json` + `T3R/guard/**` | 本样本 artifact、guard 账本、心跳、pid |
| `terminalAttribution_records.json` | 3 条记录 + 四路同帧 + 核 DB/映射/通知一致性（证据包） |
| `kernel_target_part_record.json` | 核 DB 中 target part 的 `cancelReason.terminal` 原文 |
| `live_record_strict.json` / `live_record_table.md` | 独立复算（T3-1/T3-2/T3-4） |
| `red_first_record.py` / `red_first_record.json` / `red_first_record.log` | 器械自检 + 11 组红先证 |
| `dom_reobserve.json` / `reobserve_dom.py` | 运行后 DOM 复观测（target 节点命中） |
| `three_valued.json` | 三值汇总 |
| `run_conductor_record.log` / `dev26_launcher_stdout.log` / `start_dev_dev-26.log` | 时间线与启动日志 |
| `cleanup_dev26.py` / `cleanup.json` | 精确 PID 清理证据 |

## 9. 诚实边界与观察项

1. **未改产品代码 / cherry / `public/` / git**；未重启共享核 4096、未停共享桥 8770、未碰人类 Cherry 23333。
2. **T5 DOM 观察项（非 T3-4 判据）**：终止窗口内 target B 的 DOM 节点仍显示
   `state=running / terminated=false`；两个后代为 `failed/terminated=true`。
   本轮如实登记（`criteria.T5_dom_terminated.ok=false` + `dom_reobserve.json`），
   **不据此改判 T3-4**（T3-4 判定依据是 M13 record 与 guard 账本/核 DB 的同帧一致性）。
   该现象属渲染层节点状态投影观察，留给 f27/f34 后续裁定。
3. `mappedSessionId` 走 dev-26 `agents.db` 映射（kernel `ses_*` → Cherry `session_*`）；
   未使用 `--no-agents-db-auto` 的自动发现，显式 `--agents-db` 单源。
4. 样本新建会话留在共享核 DB（与既有 live 样本一致，不删除）；仅只读复算。
5. 单次样本墙钟 **83.9s**（<5min）；资源最低 avail **10735MB**（>6144，无停手）。
6. **元数据笔误（P2，2026-11-03 复审登记）**：`terminalAttribution_records.json` 顶层 `devOffset=24`，但同文件 `cdp="9359"`、`cherryDb` 指向 `dev-26`、`three_valued.json.dev_instance.offset=26`；**实际实例 = offset 26**，`devOffset` 按笔误读，不改判据。
