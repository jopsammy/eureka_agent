# f37 W3 · 委派台账（第二落点）

> 依据 `tasks.md §十一` + `rules-7 §四/§六`。本文件是 W3 工作流的**第二落点台账**（首落点 =
> `tasks.md`，本批不写四锚）；字段不可删减；`actual agent id` 只填 `task` 工具返回的 `task_id`。

## 1. 本批（P0：W3-00 + W3A-01）

| 字段 | 值 |
|---|---|
| 阶段标签 | `f37-W3-P0`（W3-00 协议冻结 + W3A-01 worker 骨架） |
| subagent_type | `general`（W3 group lead；由主线程拉起） |
| description | W3 P0：B7 协议 v1 冻结 + worker 骨架（不改桥） |
| actual_agent_id | **当前不可判定**——本节点自身的 `task_id` 由拉起方从 `task` 工具结果捕获并逐字登记，子代理不自造、不猜测 |
| source | 拉起方 `task` 工具返回结果（本文件不重复抄录） |
| purpose | 产出 `b7_protocol.py` / `b7_worker.py` + 双端契约测试 + 证据；**不改** `u0_governance_consumer.py` / `u0_http_bridge.py` |
| second_location | 本文件 + `test_reports/f37/w3/protocol.md` + `evidence.json` |
| 状态 | **进行中（P0+P1 面已交付；W3 未闭合、B7 未闭合）** |

## 2. 派叶情况

### 2.1 P0（W3-00 + W3A-01）

| 项 | 值 |
|---|---|
| 是否派叶 | **否**（未派任何 subagent） |
| 派叶 task_id | **无**（未派叶，故无叶 task_id） |
| 理由 | 写面为 2 个新文件 + 2 个测试 + 证据，同 owner 串行落盘；无 ≥2 叶共享的新组级产物或并行装置窗口，按 `rules-7 §十一-1` 不建空壳层 |

### 2.2 P1（W3A 真求值 + W3B 桥宿主）

| 项 | 值 |
|---|---|
| 是否派叶 | **是，1 个**（W3B 桥宿主；本组级 lead 自做 W3A） |
| subagent_type | `general` |
| 叶 actual_agent_id（逐字） | `ses_e7bb7bd94ffex23a1n7KZPx45T` |
| source | `task` 工具返回结果 `<task id="ses_e7bb7bd94ffex23a1n7KZPx45T" ...>` |
| 叶任务包 | W3B-01..07：`b7_kick` / worker 宿主 / outbox 单写提交器 / reconcile 快照 / healthz b7 / 日志轮转 / 静态纪律 |
| 叶写面 | `u0_governance_consumer.py` / `u0_http_bridge.py` / `test_b7_bridge_integration.py` / `test_reports/f37/w3/bridge/**` |
| 叶第二落点 | `test_reports/f37/w3/bridge/{evidence.json,LEDGER.md,red_green.jsonl,selfcheck.jsonl}` |
| 叶状态 | **已完成（W3B-01..07 报告完成；B7 未闭合）** |
| 叶派叶 | 未派（其报告写「未派叶」，无孙级 task_id） |
| lead 自身 task_id | **当前不可判定**（由拉起方从 `task` 工具结果捕获；本文件不臆造） |
| 并发检查 | spawn 前 avail = 7.29 GB ≥ 6144 MB；仅 1 叶 |

## 3. 本批产物与 owner 边界

| 产物 | owner | 状态 |
|---|---|---|
| `modules/模块0_核适配层/b7_protocol.py` | W3A | 已交付（协议 v1 冻结） |
| `modules/模块0_核适配层/b7_worker.py` | W3A | 已交付（P0 骨架；`evaluate` 占位） |
| `modules/模块0_核适配层/test_b7_protocol.py` | W3A | 27 案全绿 |
| `modules/模块0_核适配层/test_b7_worker.py` | W3A | 15 案全绿（含 5 案真求值/outbox/崩溃窗口） |
| `modules/模块0_核适配层/u0_governance_consumer.py` | W3B（叶） | `b7_kick` + ldr/legacy 分支 |
| `modules/模块0_核适配层/u0_http_bridge.py` | W3B（叶） | 宿主 + 提交器 + healthz b7 + reconcile + 日志 |
| `modules/模块0_核适配层/test_b7_bridge_integration.py` | W3B（叶） | 9 案（含 worker→outbox→U1 E2E） |
| `test_reports/f37/w3/**` | W3 | 本目录 + `bridge/**` |

**未触碰**（只读核对）：`u0_governance_consumer.py`、`u0_http_bridge.py`、`u0_bridge_standalone.py`、
U1/U2、`public/**`、`.anchors/**`、f37 四锚、`current-note.md`。

### 2.3 P1.1（W4 r3 发射范围收窄适配，2026-10-29）

| 项 | 值 |
|---|---|
| 触发 | W4 r3：只为 `UNVERIFIED` / `CONTRADICTED` 开 span；`SUPPORTED` / `NO_CLAIM` 不开新 span，已有旧 span 仅解除 |
| 定性 | **产品方向正确，不回退 W4**；仅 W3 旧口径测试期望失配 |
| 产品代码改动 | **无**（未发现 W3 bug） |
| 适配 | ① `test_evaluate_real_pipeline_and_second_trip_zero` 保留 NO_CLAIM fixture、期望 2→1（`annotationsEmitted` 2→1）；② `test_worker_outbox_to_u1_end_to_end` fixture 改 2×`未闭合`，保留 2 行多行单写/幂等；③ 新增 `test_no_claim_and_supported_do_not_open_spans` |
| 证据 | `evidence.json.w4_r3_adaptation`；NO_CLAIM+SUPPORTED → outbox 0；旧 span→NO_CLAIM → 恰 1 条 `B7 依据解除：no_claim`、无 open、DB open=0 |
| 测试 | 3 文件 **54 passed / 16.03 s**（协议 27 + worker 17 + 桥 10）；全 5 文件 148 passed / 43.18 s；邻域 109 + 16 subtests / 7.78 s |
| 状态 | 完成（W3 仍未闭合；B7 未闭合） |

### 2.4 P1.2（孤儿 worker 修复 + 仓内 data 隔离，2026-10-29）

| 项 | 值 |
|---|---|
| 发现 | 桥被强杀/测试退出后，spawn 的 worker 成孤儿（实测 pid `21576`，存活 1568 s），持有 `data/b7/shard.lock` 并持续写 tick/status；另发现模块 `data/b7` 被测试侧写入 |
| 定性 | **W3 产品缺陷**（孤儿进程/仓内污染），非 W4 回退 |
| 修复 | ① `u0_http_bridge._b7_worker_env()` 注入 `EUREKA_B7_PARENT_PID`，worker 逐轮检查父进程存活 → 宿主死亡即自退（`test_worker_exits_when_parent_gone`）；② consumer 增加运行时武装位（`b7_arm_runtime/b7_disarm_runtime`，未武装 `b7_kick` no-op），桥 `_b7_start_runtime` 武装、关停解除；③ 桥集成测试 autouse 隔离 `EUREKA_B7_DIR/EUREKA_B7_LOG_DIR`，kick 用例显式武装 |
| 证据 | `evidence.json.w3_bugfix_p1_1`（孤儿 pid/年龄/已杀/父进程用例/跑后 `data/b7` 不存在） |
| 残留 | 其他既有 bridge 测试若直接 feed 事件，不再产生 tick（未武装）；但 kernel sidecar 等非 B7 运行时文件仍可能由其他测试生成（非本批写面） |

### 2.4b P1.3（A-L5-02 完整性门，2026-10-29）

| 项 | 值 |
|---|---|
| 缺陷 | 账本改 1 字节（JSON 仍合法）后 W1 `validate_manifest()=False`，worker 仍报 `integrity=ok`（证据静默丢失） |
| 修复 | `b7_worker.evaluate()` 求值前 `_integrity_gate()`：关闭/缺侧车 → `off`；侧车存在但 load/validate 失败 → **fail-closed**（`integrity=failed`、`degraded`、不写 outbox/span、`result.json` 清空 + `evidenceTrusted=false`、status degraded）；有效 → `ok` |
| 细节 | 门在 `ReadModel` 之前；按 `(ledger size/mtime_ns, manifest size/mtime_ns)` 缓存校验结论（变化即重验，不缓存旧绿）；只读导入 `u1_ledger_manifest`（AST 静态用例钉死无 U1 账本写面导入） |
| 测试 | 新增 4 案：有效侧车 ok（1 UNVERIFIED/0 supported）、篡改 1 字节 fail-closed、缺侧车 off（照常对账）、`EUREKA_B7_MANIFEST=0` off |
| 证据 | 篡改后 `integrity=failed/state=degraded`、outbox `1→1`、`results={}`、`evidenceTrusted=false`、span `1→1`；缺侧车 `off` |
| 适配 | `test_u0_blackbox.py` healthz 断言改为「旧必需字段子集 + 额外键仅 `b7` 白名单 + `b7` 为 object」（仅测试） |
| 计数 | 指定 3 文件 **50 passed / 24.14 s**；全 5 文件 **159 passed / 51.85 s**；邻域 **107 + 40 subtests / 5.95 s** |
| 状态 | 完成（W3 仍未闭合；B7 未闭合） |

### 2.5 事故自报（2026-10-29，需主线程裁决）

- **动作**：清理泄漏产物时执行了 `Remove-Item -Recurse -Force modules/模块0_核适配层/data`。
- **错误**：该目录同时含先前存在的运行时日志/实例 sidecar（`bridge.log`、`bridge.err.log`、
  `bridge_stderr.log`、`bridge_instance.json`、`kernel_instance.json`、`f34e_main_action.json`、
  `bridge_20260904_r1r5.bak.log`），被一并删除。
- **影响**：运行时诊断/实例 sidecar 丢失；**未触及** U1 账本、锚点、`public/`、f37 四锚、测试证据。
  删除时 8770 关闭、无进程持句柄（删除成功即无 open handle），无 live 栈受影响。
- **恢复**：`.bak.log` 副本存在于 `test_reports/f21/r10/w10_2|w10_5/red_env/.../data/logs/`（817,506 B）；
  其余由下次桥/worker 启动重生成。**是否恢复由主线程裁决。**
- **后续纪律**：只删除明确列为测试产物的路径，不再整目录递归删除运行时目录。

## 4. 续接点（P2 起）

1. **W6 验证**：差分（fold vs full replay）、6 点崩溃注入、故障矩阵、并发、性能、
   1M 语料；W3A 的 pending 去重/截断逻辑需在崩溃注入下复验。
2. **W5 guard 联动**：`EUREKA_B7_GUARD=1` 时桥不 spawn（本批已接线）；guard 的
   stale 阈值用 `b7_protocol.status_is_stale`（mtime）。
3. **A-L8-03 / A-L8-04 / B-B3 / B-B5 / B-B6**：需 SI 私面（24096/28770）或共享
   8770 单窗口；本批未执行。
4. **真实账本首趟收敛**：86 锚点 × 12 行/趟，多趟收敛需在 W6/W7 复验。
5. 续接任一节点须用该节点自身 `task_id`（`rules-7 §八 K5`）；本叶续接用
   `ses_e7bb7bd94ffex23a1n7KZPx45T`。

## 5. 未闭合项

见 `evidence.json.unclosed` 与 `protocol.md §12`。**本批不宣称 W3 闭合、不宣称 B7 闭合。**
