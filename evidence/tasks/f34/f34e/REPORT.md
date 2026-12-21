# F34-E · eureka 侧无响应看护（外部代码守护 + 主进程动作降级直连）· 最小闭环报告

> 任务：F34-E 实现子代理（W1-β，人类 2026-10-21 裁 C-4「现在做」）
> 依据：`.trae/documents/20261021_模块0_W1β裁决回执与C5统一模型.md` §二（C-5 统一模型）
> 设计基线：`.trae/specs/f34-subagent-hang-guard/ledger/B0_design.md` v7 §二（E/D 分工）、§三（活动白名单 / grace）、§六（根策略）
> 日期：2026-10-21

---

## 一、产出

| 文件 | 说明 |
|---|---|
| `modules/模块0_核适配层/f34_eureka_guard.py` | F34-E 看护实现（`EurekaHangGuard(HangGuard)` + `EurekaConfig` + `BridgePromptClient` + CLI） |
| `modules/模块0_核适配层/test_f34_eureka_guard.py` | 通道 A 集成测试（fake 核 HTTP/SSE + fake U0 桥，不触真实核/dev/桥） |
| `test_reports/f34/f34e/pytest.log` | 最终 pytest 原始日志（含命令与返回码） |
| `test_reports/f34/f34e/red_green.jsonl` | 红先证 / 正向断言两跑制证据（92 行 = 46 组） |
| `test_reports/f34/f34e/selfcheck.jsonl` | 器械自检证据（10 案） |
| `test_reports/f34/f34e/runs/` | 每案独立 lease / sidecar / events / heartbeat / log / pidfile（E-g3 为纯桥解析单测，不建 run 目录） |

**基类改动 = 0**：全部通过子类 override 实现（`ingest_inventory` / `emit` / `terminate_session` / `tick` / `_write_heartbeat` / `_acquire_pidfile` / `_on_kernel_changed`）。`f34_hang_guard.py` 未修改。

---

## 二、实现要点（对齐 C-5 统一模型）

### 2.1 eureka 作用域

`EurekaHangGuard.ingest_inventory()` 先按基类 `_in_scope`（directory / project）过滤，再：

- 根 = `agent == "eureka"` 且无父、或父不在 scoped 集合；
- 保留根 + 全部后代（**后代不按 agent 过滤**，`general` / `GN-004` / `Geass` / `Homura` 等一视同仁）；
- 无 eureka 根 ⇒ 空集；非 eureka 根 / 非本目录的 eureka 会话不纳入；
- 内核端点变更时清空注册表、eureka 根与起搏状态（沿用基类重播种语义）。

### 2.2 父级信号（终止 → 父自动起搏）

- 沿用基类 `_verify_parent_notification`（父 task part `metadata.cancelReason.sessionId`）。
- `deliveredToParent=False` 时，经 U0 桥 `POST /api/session/<parent>/prompt` 投递结构化文本：
  child session id / silenceMs / cancelReason（JSON）/ `已终止，请继续。`；
- 落 `parent_notification_fallback` 事件（`attempted` / `delivered` / `state` / `httpStatus` /
  `fallbackCause` / `cancelReason` / `promptText`）；
- 投递失败如实 `delivered=false`（`http_error` / `transport_error` / `bridge_unavailable`），
  **不伪造成功**；每会话最多一次 fallback（幂等去重）。

### 2.3 根起搏（内注续跑兜底）

- `terminate_session()` 调 `super()`，**确认根终止后**才发续跑提示：
  `执行停滞已恢复，请基于现有上下文继续未完成的工作；不要重复已完成的副作用。`
  经桥 `POST /api/session/<root>/prompt`，带 `agent:"eureka"`。
- 上限 = `max_root_attempts`（默认 42）；失败按 `repacing_retry_ms` 有界重试；
  事件：`root_repacing_attempt` / `root_repacing_result` / `root_repacing_exhausted`
  （耗尽 = `escalate_human`，不静默）。
- 事件显式声明 `mode="inner_note_continuation"`、`perfectReplay=false`、
  `prefixCacheClaim=false` —— **不声称完美重投 / 前缀缓存**。
- 基类 `root_arbitration` 事件中的 `repacing` 字段由子类 `emit` 改写为
  `bridge_prompt_inner_note_continuation`（F34-D 子类行为不变）。

### 2.4 桥口解析 / 隔离

- 只读 `modules/模块0_核适配层/data/logs/bridge_instance.json` 的 `bridgePort`
  （可选 `bridgeHost`）；缺失 / 无效**只 WARN，不猜 8770**（测试 E-g3 固定此判据）。
- HTTP 请求统一 `timeout`（默认 3s，可 `--bridge-timeout`）。
- 默认证据目录 `test_reports/f34/f34e/`；`events.jsonl` / `heartbeat.json` /
  `eureka_guard.pid` / `eureka_guard.log` 与 F34-D 的 `f34d/` 完全分离。
- 单实例 pidfile；不启动/终止任何真实进程；不按进程名清场。

### 2.5 CLI（复用 F34-D 风格）

```powershell
python modules/模块0_核适配层/f34_eureka_guard.py --once --dry-run --window-ms 30000 --tick-ms 1000
python modules/模块0_核适配层/f34_eureka_guard.py --once --window-ms 30000 --root-strict-windows 3 --max-root-attempts 42 --max-iterations 1 --deadline-s 60
python modules/模块0_核适配层/f34_eureka_guard.py --no-repacing --no-parent-fallback   # 只观测/终止
python modules/模块0_核适配层/f34_eureka_guard.py --check-freshness --json
```

复用：`--once` / `--dry-run` / `--window-ms` / `--tick-ms` / `--grace-ms` / `--confirm-ms` /
`--root-strict-windows` / `--max-root-attempts` / `--max-iterations` / `--deadline-s` /
`--scope-directory` / `--scope-project-id` / `--root-session-id` / `--no-stream`。
新增：`--bridge-sidecar` / `--bridge-timeout` / `--bridge-host` / `--eureka-agent` /
`--repacing-retry-ms` / `--no-repacing` / `--no-parent-fallback`。

---

## 三、测试结果

**命令**（最终一次）：

```powershell
python -m pytest modules/模块0_核适配层/test_f34_eureka_guard.py -q
```

**结果**：`10 passed in 14.84s`（returncode 0，见 `pytest.log`）；单案 ≤5min，全套 <15s。

**F34-D 回归**（确认零基类改动）：`python -m pytest modules/模块0_核适配层/test_f34_hang_guard_logic.py modules/模块0_核适配层/test_f34_hang_guard_integration.py -q` → `34 passed in 8.23s`。

| 用例 | 覆盖 | 断言要点 |
|---|---|---|
| E-a | eureka 根 + 子静默 | 子终止；父 task part 收到 `cancelReason`；无需 fallback |
| E-b | 逐层上判 | leaf 先终止 → mid 下一窗口终止 → root 收到 mid 的取消信号 |
| E-c | 一子静默 + 一子正常完成 | 两结果均在父侧可见；完成子不被终止；静默子只终止一次 |
| E-d | 根严格 3 窗 | 根终止 + 桥续跑 prompt 实际投递（fake 桥记录 payload） |
| E-e | 作用域 | 非 eureka 根 / 非本目录 eureka 根均不纳入、不终止 |
| E-f | awaiting_human / 活跃长任务 | 零终止；activity 已观测；awaiting 源已识别 |
| E-g | 父通知失败 | 桥 fallback 投递成功并留痕（child id / silenceMs / cancelReason / 继续提示） |
| E-g2 | fallback 失败 | `delivered=false` + `http_error` + HTTP 500 如实记录，不伪造 |
| E-g3 | 桥 sidecar 缺失 | 仅 WARN、`bridge_unavailable`，输出不含 8770 猜测 |
| E-h | 根起搏失败 | 有界 2 次尝试后 `root_repacing_exhausted`（`escalate_human`） |

**红先证**：46 组两跑制（`red_green.jsonl`：46 RED + 46 GREEN）。其中包含任务要求的两类反事实：

- 「子终止后父未收到信号」→ 反事实断言 `delivered == False` 必须 `AssertionError`（E-a）；
- 「非 eureka / 非本目录被终止」→ 反事实断言 `others == ["ses_other_child"]` 必须 `AssertionError`（E-e）；
- 另含「根未被起搏」「fallback 失败被伪造成成功」「完成子被重复终止」等反事实。

**器械自检**（`selfcheck.jsonl`，10 案）记录：

- fake 核收到 terminate 的 session id 与顺序；
- 父 / 祖父 task part 的 `cancelReason` 原文；
- bridge prompt 的 `sessionId` + payload（含 prompt text / agent）；
- registry 实际键、eureka 根集合、awaiting 源、heartbeat kind；
- 原始父通知交付状态（fallback 前）与 fallback 结果。

---

## 四、未闭合项（如实登记）

1. **真实 MDLT 未跑**：本任务禁止启动真实 dev/核/桥，因此真实 SSE 子代理树、真实 `POST /terminate`、
   真实桥 `POST /prompt` 均未在本轮验证；需后续在新核/P1 部署后按 C-5 测试矩阵 T1/T2/T3/T8
   至少覆盖一条多级链（真实环境）。
2. **主进程优先动作未接**：B0 §二 E 侧为「主进程优先 → 降级直连 abort → 外部代码守护」混合落点。
   本轮交付 = **外部代码守护 + 动作降级直连**腿；cherry 主进程内 `terminateClusterNode` /
   `stopGovernanceChild` 优先路径未在本文件接线（属主进程侧改造）。
3. **awaiting 源未并入 Madoka 投影**：本轮沿用 F34-D 的核 `GET /permission` + `GET /question`；
   E 侧 `_PENDING_ASK` / Madoka 投影并集（B0 §1.1）未接（主进程腿）。
4. **完美重投 / 前缀缓存未实现**：根起搏仅「内注续跑兜底」，事件显式声明
   `perfectReplay=false` / `prefixCacheClaim=false`；首选档（字节一致前缀重投）不在本轮范围。
5. **人类「停止起搏」通道未接**：f27 右下角终止 → 停止起搏的联动未接；当前仅 42 次上限后
   `escalate_human` 事件，需 f27/UI 消费。
6. **fallback prompt 对 busy 父会话的真实语义未验证**：真实核在父会话忙时是排队、拒绝还是
   触发新回合，需真实环境确认；本轮只保证「发出并如实记录回执」。
7. **f27 仲裁事件消费未接**：`subagent.arbitration` / `root_repacing_*` 的 UI 叠加与处置入口
   属 f27 侧（B0 §十二 M2 冻结后）。
8. **终止确认仅用 `/session/status`**：沿用 F34-D N=5s 确认；真实 abort 对悬挂工具/子进程的
   收割（D-U3）仍未验证。

---

## 五、资源与纪律

- 不使用真实核 / dev / 桥；测试全部走 `127.0.0.1` 随机高端口的 fake HTTP/SSE。
- 每 tick 有界（继承 F34-D 队列 / 注册表 / 单 tick 扫描上限）；根起搏有 42 次上限与重试间隔；
  `--max-iterations` / `--deadline-s` 可用；测试套件 <15s。
- 不按进程名杀进程；不触碰 `public/`；不改 `.trae` 锚点（由主线程回写）。
- 单实例 pidfile；证据目录独立。
---

## 附：2026-10-21 真实 MDLT 补跑（主线程）

- 真实 eureka 根 `ses_ea170f619ffe5ZTSkZ9okqyih2` + general 子 `ses_ea170d981ffe20Ju8wEnldOhSo`；子执行 `python -c "import time; time.sleep(300)"`。
- guard 15s 窗口判 hung；子 `/session/status` 确认 idle；子 bash part error + cancelReason；父 task part 收到同一 cancelReason；父模型自动 retry。
- 机判：`live/verify.json` ok=true（6/6 断言）；证据 `live/events.jsonl` + `live/REPORT.md`。
- 本轮 `--no-repacing`；根起搏真实路径仍未跑；主进程优先 C-2-B 通道 A 已实现，真实链待跑。

---

## 2026-10-22 真机动作链补充

- F34-E：真实 child 仲裁 window 8000ms → main action /terminate 成功（main_action_ok）→ 父 task cancelReason → f27 B6 terminated；根/子 id 与完整断言见 6_live/REPORT.md。
- F34-D：真实 child direct-kernel terminate（	erminatedBy=f34d_hang_guard）见 6_live/REPORT.md §3。
- root auto-repacing 真实路径仍不可判定（无合法 root busy 且无 in-flight 样本；fake E-d 覆盖）；T2/T3 真实多级仍不可判定（fake E-c/E-b 覆盖）。
