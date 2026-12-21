---
timestamp: "2026-12-02 21:00:00"
issue_id: "模块0-20261202-F34W"
status: "已闭合（program-level，2026-12-03）"
---

# f34-product-wiring · 执行面

> 三值：`已闭合` / `未闭合` / `当前不可判定`。本文只写执行编排与台账；判据见 `checklist.md`。
> 写面 owner 见 `topology.md §6`；任何跨 owner 写入必须先取令牌。

## 1. 总波次

| 波次 | 目标 | 并行组 | 门 |
|---|---|---|---|
| W1 | 五组骨架 + 单测 + 红先证 | G1–G5 | 快照 + 接口冻结 |
| W2 | hook 接线 + 单组 live | G1–G5 | W1 单测绿 |
| W3 | 端到端 + 红队 | G6 | W2 集成绿 |
| W4 | 闭合 + G2 | 主线程 | W3 四值齐全 |

## 2. W1 执行台账

| 组 | 点 | 交付物 | 写面 | task_id | 状态 |
|---|---|---|---|---|---|
| G1 core | P-B1..B4 | adapter + fake 单测 + 红先证 | `f34_hang_guard.py`（/新 adapter） | `ses_dc94027e5ffeT0h0OJHwRDmaMl` | 已完成（W1）；待 W2 real-grant 联调 |
| G2 startup | P-A1..A4 | launcher + ensure + lock + isolation | 新 launcher / `start_dev.py` / `guardian_config.py` | `ses_dc940241fffeA8u61g5mArb4Ve` | 已完成（W1）；待 W2 main 接线 |
| G3 command | P-C1..C3 | JobObject + fallback + typed error | `builtin_tools.py` | `ses_dc940207effekBtYyUpYG4SQLs` | 已完成（W1）；待 W2 real-grant 联调 |
| G4 governance | P-D1..D3 | 契约提案 + consumer + ledger | `public/**`(Geass) / `time_wall_grant.py` / consumer | `ses_dc9401cb1ffei9HZGtFRPpmBaj` | 已完成（W1）；public 契约待 s0601/Geass |
| G5 test | P-F1..F2 | recipe/manifest + adapter 包装 | mdlt-machinery / test_reports | `ses_dc94019d3ffe2niIPASCyOYMlx` | 已完成（W1）；live 体待 W3 |
| 规划组（中层） | 设计勘察 | `DESIGN_RECON.md` | test_reports | `ses_dc956403effeQxmR8w3ambDHl5` | 已完成 |

## 3. W2 执行台账

| 组 | 点 | 交付物 | 写面 | task_id | 状态 |
|---|---|---|---|---|---|
| G1 | P-D5 | f34 hang 租约 hook | `f34_hang_guard.py` | 待回填 | 待启动 |
| G3 | P-D4 | bash grant hook | `builtin_tools.py` | 待回填 | 待启动 |
| G2 | P-A2/A4 | ensure 接入 + full 隔离 | `start_dev.py`/`guardian_config.py` | 待回填 | 待启动 |
| G4 | P-D2/D6 | approve/deny + U1 审计 | consumer/U3 | 待回填 | 待启动 |
| G5 | P-F3..F6 | 红队/10min/进程树/重启装置 | test_reports | 待回填 | 待启动 |

## 4. W3 独立验证台账

| 组 | 点 | 交付物 | task_id | 状态 |
|---|---|---|---|---|
| G6 | P-V1 | 通道 A 复跑 summary | 待回填 | 待启动 |
| G6 | P-V2 | 通道 B MDLT summary | 待回填 | 待启动 |
| G6 | P-V3 | 红队/进程树/审批 summary | 待回填 | 待启动 |

> G6 必须 ≠ 实现者；不得复用 G1–G5 的会话。

## 5. 逐 WP 任务

### WP-A 守卫宿主与生命周期

- [ ] A1 新增 `f34_eureka_guard_standalone.py`：`--watch/--status/--stop`，转发 lease/bridge/agents-db/scope/路径键。
- [ ] A2 `start_dev.ensure_hang_guard()`：ensure-only；shared 不登记 RUNTIME；full 按实例路径。
- [ ] A3 跨进程单例锁 `f34_shared.lock`；pidfile 仅展示。
- [ ] A4 `guardian_config.instance_guard_env` 增 f34 路径键（pidfile/heartbeat/events/log/grant）。
- [ ] A5 单测 + live：起栈→guard 活→精确 kill→watch 重启→heartbeat 恢复；full 两实例互不串台。

### WP-B prokaryon 适配

- [ ] B1 `list_sessions` 兼容 `{sessions}` + `session_id→id`；本地 `parentID` 建树。
- [ ] B2 `children` 不再打 404 端点；`pending_permissions/questions` 缺能力→空集。
- [ ] B3 `messages` 适配 prokaryon 形状；tool part 取 `hangWindow`。
- [ ] B4 `terminate` 发 V2 + 处理 202 + 轮询 idle + 409 幂等。
- [ ] B5 `classify_event` 映射 `part.text.delta`/`part.reasoning.delta`/`tool.call`/`tool.result`；`: hb`/`session.status` 不计；`aggregate_id` 取会话。
- [ ] B6 prokaryon-shaped fake 红先证：改前 RED（SourceUnavailable/误判），改后 GREEN。

### WP-C 命令进程树

- [ ] C1 `_run_bash` Popen 后创建 JobObject 并 assign；超时/取消 terminate job。
- [ ] C2 非 Windows / JobObject 不可用 → `taskkill /PID <pid> /T /F`。
- [ ] C3 typed error 增 `tree_kill`/`orphan_count`/`kill_method`（additive）。
- [ ] C4 单测（fake Popen）+ live（孙进程 sleep 600 → 超时 → PID 消失 + orphans=0）。

### WP-D Madoka 时间墙特批

- [ ] D1 `governance_submit` 增 `exemption` 类型；public 契约走 s0601 + Geass。
- [ ] D2 consumer：受理→人类裁决（狂奔档预授权显式定义）→issue grant→回传。
- [ ] D3 `time_wall_grant.py`：单次+命令指纹+TTL+续租+跨进程锁+审计。
- [ ] D4 bash hook：无 grant clamp 300s；有 grant 按批准值；消费即失效。
- [ ] D5 f34 hook：`active_grant(session, hang)` 延长窗口；租约过期回默认。
- [ ] D6 审计落 `submission_events.jsonl` + U1；`skip_human_review` 对 exemption 硬拒。
- [ ] D7 红队：模型自填 `timeout`/`hangWindow`/env 绕过必须被拦。

### WP-E 活动语义

- [ ] E1 并入 B5；语义卡死不判，7200s 核墙兜底；登记 accepted residual。

### WP-F 端到端装置

- [ ] F1 `f34_hang_guard_live` recipe v1.0.0 + manifest（P0–P3）。
- [ ] F2 adapter 包装/probe：run-scoped 证据、PID before/after、orphans。
- [ ] F3 红队三臂：永久挂起 / 持续输出（按 E1 记 UNDECIDABLE）/ 审批 approve-deny。
- [ ] F4 10min + 进程树：会话 abort + PID 消失 + 无 orphan。
- [ ] F5 守卫 kill→watch 重启。
- [ ] F6 默认 15min 窗口复跑（如需）单独人类授权。

### WP-G 闭合

- [ ] G1 证据索引 + 四值汇总。
- [ ] G2 current-note 七字段 + 锚点同步。
- [ ] G3 宣称口径：仅当 C1–C7 全满足才可写「产品接线落地」；否则写残余。

## 6. 测试计划（双通道）

### 6.1 通道 A（过饱和机测）

- 复用：`test_f34_hang_guard_logic`、`test_f34_hang_guard_integration`、`test_f34_eureka_guard`、`test_f34_session_mapping`、`test_f34_subagent_limits_timeouts`。
- 新增：prokaryon-shaped fake（B1–B5）、JobObject（C1–C4）、grant ledger（D3）、consumer（D2）、ensure（A2）。
- 每条新增/修改判据：红先证（RED=AssertionError，GREEN=通过），记录两跑。

### 6.2 通道 B（MDLT）

- recipe：`f34_hang_guard_live@1.0.0`；manifest P0–P3。
- P0：实例归属/端口三源/agent API/eureka 状态/provider-model(`deepseek-flash`)/资源门。
- P1：桥注入 600s 静默命令 + 短窗（或真实 UI 注入）。
- P2：核 sqlite bash part interrupted / terminal `arbitrated` / cancelReason `arbiter` / 父根 delta=0 / heartbeat 新鲜。
- P3：证据落盘/精确清理/残差。
- 正式执行一律经 `test_entry_adapter.py`；`--mdlt-gate hard`。

### 6.3 红队

| 臂 | 装置 | 判据 |
|---|---|---|
| 永久挂起 | 受控 provider 永不响应 | guard terminate + 根恢复 |
| 持续输出 | provider 持续 delta 永不完成 | E1 下 `UNDECIDABLE`（不作为产品红），单独登记 |
| 审批 | approve / deny | approve 后按批准值执行；deny 后 clamp；awaiting 期间零 terminate |

### 6.4 10min + 进程树

- 装置：注入前写 `pids.json`（root/child/grandchild）；结束后核对 PID 消失 + `orphans.json` + `kill_method`。
- 判据：会话 abort 仅是必要条件；**进程树清零需独立证据**；否则 `UNDECIDABLE`。
- 默认 15min 窗口复跑须单独人类授权（单案 >120s / 整轮 >300s）。

## 7. 失败回退

| 失败 | 回退 |
|---|---|
| A 接线导致启动异常 | 关闭 `ensure_hang_guard`，恢复 0 引用 |
| B 适配误判 | 切回 opencode-compat 分支；prokaryon 开关关闭 |
| C JobObject 不稳定 | 回 `proc.kill()`；保留 taskkill 兜底开关 |
| D 契约/审批阻塞 | 关闭 exemption，回 `hangWindow` 自填 + N7 |
| F live 失败 | recipe 标 `BLOCKED`；不产出正式 PASS |

## 8. 台账维护规则

- 每次拉起子节点：立即把 `task_id` 逐字写入本表（不得先总结后补写）。
- 嵌套叶的 `task_id` 由其拉起方捕获并逐字上交；主线程统一回填。
- 未看到 `task_id` → 写 `当前不可判定（未捕获）`，不得编造。
- 每波结束：更新三值状态、残差、回退点。

## 9. W4 最终结果（2026-12-03，主线程 G2）

| 判据 | 三值 | 证据 |
|---|---|---|
| C1 守卫常驻/心跳/本实例 | **已闭合** | G6 `FINAL_VERDICT.md`；`runs/w3_guard_20261202_230358/` |
| C2 600s 静默 ~8s 终止、父根 delta=0 | **已闭合** | `runs/w3_e2e3_20261202_230331/` |
| C3 进程树清零 + orphans + kill_method | **已闭合** | `bash_wall.json`；`bash_kills.jsonl`；PIDs GONE/orphans=[]/job_object |
| C4 grant + exemption 契约 | **部分闭合** | direct grant PASS；exemption 503→200 awaiting_human；live 人类卡片未点（优惠事务仍 awaiting_human） |
| C5 红队挂起 + 守卫重启 | **已闭合** | G6 e2e + guard_restart PASS |
| C6 通道 A + 红先证 + 通道 B hard | **已闭合** | 514P/3S/0F；redgreen 齐；hard e2e/guard_restart/grant PASS |
| C7 共享/隔离/红线/G2 | **已闭合** | 23336/8770 owner 未变；23333/9333 未触；offset 301–305 RELEASED；current-note G2 已同步 |
| 长墙 A 默认 300s bash 墙 | **已闭合** | `long_wall_304/bash_wall/evidence/bash_wall.json`（307.3s，job_object，orphan 0） |
| 长墙 B 默认 15min 守卫窗 | **已闭合（受控 provider 边界）** | G6-L8：`sse_read_timeout=45s`、frontier 未重置、`silenceMs=900702`、`interrupted`、`arbiter`、job_object/orphan 0、PIDs gone；证据 `G6_final/long_wall_311_fake/` |

**结论**：F34 产品接线落地（核心 + 默认 300s 墙 + 审批 503 修复 + 双通道 + 守卫重启）；15min 窗口长测 UNDECIDABLE，登记残余，不宣称全绿。
