# anyaforger-full-wiring · 内核分支 group pack（K1a / K1b / K2）

> 角色：内核分支 group lead（中层，子代理承载）。本包 = 组级契约/基线/调度/验收记录；不宣称整体闭合（最终验收归上级/V1/人类）。
> 强制召回：`G0-zero-mask-meta-discipline-ritual`（Zero / lelouch 别名）；每个节点显式召回并继续向下传递。
> 冻结基线：`.eureka/.anchors/specs/anyaforger-full-wiring/{spec,topology,tasks,checklist}.md`（2026-12-15 固定）；M1 = `test_reports/anyaforger_full_wiring/M1/REPORT.md`；P0 契约已落盘（见下）。

## 一、组级冻结口径（所有叶共享）

### 1. 公开契约（只读消费；禁止改 `public/**`）
- `public/interface_stub/anyaforger_api.pyi` @1.0.0：`AnyAForgerProvider` / `create_provider` / `build_envelope` / `canonical_axes` / `decide` / `get_thresholds` / `map_transport_health` / `get_child_state` / `subscribe_child_state` / `await_child_outcome`；不 import 模块17 私有实现。
- `public/schema/module17/state_envelope.schema.json` @1.0.0：18 字段 canonical envelope；`terminal_resumable` 三态（interrupted 可 true/false/null；其余 null）；`liveness` 仅 running 非空；`suspend_kind` 仅 suspended 非空。
- `public/schema/terminal/session_state_view.schema.json` @1.4.0：optional `axes`（canonical 四轴 + transport + terminal_resumable + observer/coverage/progress/isolation/generation/last_action/reason_code/terminal；`transport_health` optional），顶层 6 optional 轴键保留；`run_id` pattern `^rs[0-9]+$(?!\n)`；tri-state `terminal_resumable`。
- `public/schema/session/session_lifecycle.schema.json` @2.0.0：四轴枚举；`session.status` busy→running / idle→starting；`session.terminal` 必带 interrupted 的 `resumable` bool（新事件）；run 维终态/旧 run 隔离。
- `public/schema/session/rm_session_columns.schema.json` @1.2.0：`run_id` 整数计数 + optional `run_start_seq`（DDL NOT NULL DEFAULT 0；payload 省略按 0 解释）；`terminal_resumable` 0/1/NULL（legacy NULL 不可判定，新投影显式 0|1）；`terminal_locked` 0/1。
- `public/schema/session/rm_terminal_columns.schema.json` @2.0.0：实际 7 列（`session_id/run_id/reason/terminal_seq/terminal_event_id/interrupt_id/final_message_id`），唯一键 (session_id, run_id)；不含 `resumable/error_code/fencing_token`（事实源归载荷/rm_session/信封）。
- `public/schema/session/rm_terminal_quarantine_columns.schema.json` @1.0.0：6 列（`session_id/terminal_event_id/reason/run_id_raw/observed_at_ms/detail`）。
- `public/schema/prokaryon/event_envelope.schema.json` @1.4.0：`session.status` 加入 type.enum；`session_terminal_data` 含 optional `run_id` / `resumable` / `run_opener_seq`；`x-run-start-seq-mapping`（payload `run_opener_seq` ↔ 账本 `event_run_terminal.run_start_seq` ↔ `rm_session.run_start_seq` ↔ 核帧 `run_id=rs<run_start_seq>`）。

### 2. M1 公开入口（不 import 私有实现）
```python
import os, sys
_M17 = os.path.join("<repo_root>", "modules", "模块17_anyaforger-system")
if _M17 not in sys.path: sys.path.insert(0, _M17)
from anyaforger_public import create_provider, AnyAForgerProvider
# 等价: from state_envelope import create_provider
provider = create_provider({"transport_health_view": None, "transport_channel": None, "kernel_client": None})
```
- 公开工厂/函数：`build_envelope(frame, ...)`、`canonical_axes(env)`、`provider.decide(envelope=..., evidence=..., now_ms=..., exemptions=...)`、`get_thresholds()`、`provider.thresholds()` / `threshold_version()` / `policy_version()`。
- 阈值单源：`anyaforger-thresholds/1`（9 键 ThresholdSet：`lease_ttl_ms=30000`、`lease_defer_max_s=120.0`、`safety_progress_timeout_s=300.0`、`safety_run_wall_clock_s=7200.0`、`safety_rss_limit_mb=4096`、`safety_avail_floor_mb=1024`、`safety_check_interval_s=5.0`、`comm_sample_ttl_ms=5000`）。
- `decide` 语义摘要（详见 `modules/模块17_anyaforger-system/state_envelope.py` docstring）：lease_expired→fence（非死亡）；independent_death_evidence→reclaim（terminal=true）；interrupted+resumable=true→allow_resume；interrupted+resumable=false→no_op；interrupted+null→escalate；suspended→wait；stalled/V1/V2（observer healthy+coverage complete）→mark_interrupted(resumable=true)；V3→mark_interrupted(proposed failed)；observer unknown/stalled/coverage incomplete→escalate；豁免命中→wait；无触发→observe。
- 模块17 边界：核侧只能经公开入口/port 注入；不得 import `state_envelope` 私有实现（`anyaforger_public` / `create_provider` / 公开函数可）。生产调用点须有 file:line 证据与测试；模块17 不反依赖核内部。

### 3. 写面与禁区（硬）
- **K1a 写面**：`modules/模块i_EurekaProkaryon/session/execution.py`（仅状态帧/轴生成相关区段，**不碰 lease/reclaim/safety 区段**——留给 K2）、`session/router.py`、`session/http_api.py`、`session/state_axes_shadow.py`、`session/activation.py`、相关 `session/test_*`（含 `test_state_idempotency_redteam.py` 等，K1a 可改 `session/test_*`；若需改 `modules/模块0_核适配层/test_state_idempotency_redteam.py` 仅限被任务点名的 880-896 锁死旧缺轴断言区段？——**禁止**：模块0 文件不在 K1a 写面；如测试在模块0 下，K1a 仅报告给 lead，由 lead 转 G1/主线程；K1a 可新增/修改 `session/test_*` 自己的测试，不改 `modules/模块0_核适配层/**`）。
  - 任务显式特批：可改 `modules/模块0_核适配层/test_state_idempotency_redteam.py` 中锁死旧缺轴断言区段（约 880-896 及紧邻相关断言）；其余模块0 文件禁改，改后须在报告留该文件 hash 前后与 diff 摘要。
  - 变更档：`.trae/documents/20261215_模块i_K1a内核状态读面四轴.md`（先写再改）。
  - 禁改：`readmodel/**`、`event/**`、`public/**`、`cherry-studio-v1.9/**`、`.eureka/**`、`.opencode/**`、`.trae/rules/**`、根 `AGENTS.md`、活栈。
- **K1b 写面**：`modules/模块i_EurekaProkaryon/readmodel/projector.py`、`readmodel/query.py`、`event/rewind.py`、`event/store.py`（如需）+ `readmodel/test_*`/`event/test_*` 及迁移/契约测试。变更档：`.trae/documents/20261215_模块i_K1b读模型投影契约对齐.md`。
  - 禁改：`session/execution.py`、`session/router.py`、`session/http_api.py`、`session/state_axes_shadow.py`、`session/activation.py`（K1a 写面）、`public/**` 等同上。
- **K2 写面（K1a 完成后串行）**：`session/execution.py`（lease/reclaim/V1/V2/V3/读面只观察区段）、`session/config.py`、`session/builtin_tools.py` + 对应 `session/test_*`。变更档：`.trae/documents/20261215_模块i_K2执行器策略统一与父接口.md`。
- 全部叶：先写变更档（rules-6 四章 + 元数据）再改码；只改自己写面；不改 `public/`、cherry、`.eureka/.anchors`、活栈；测试用隔离临时 DB / pytest；可运行 `python -m pytest ...`（经 Python 规范）；不得按名杀进程/动共享核桥。
- 红先证：新增/修改判据必须两跑（RED 反事实先失败 + GREEN 通过），记录在 `test_reports/anyaforger_full_wiring/kernel/<leaf>/red_before_green/`；子叶最终报告落 `test_reports/anyaforger_full_wiring/kernel/<leaf>/REPORT.md`，不改主线程台账；task_id 由 lead 回填。

## 二、七项委派契约（逐叶）

### K1a
```yaml
角色: 叶（内核状态读面/emit 叶）
边界: 写 session/execution.py 仅状态帧/轴生成区段（不碰 lease/reclaim/safety 区段，留给 K2）；session/router.py、http_api.py、state_axes_shadow.py、activation.py、session/test_*；不写 readmodel/event/module0/public/cherry
交付物: 代码改动 + session/test_* 新/改测试 + 变更档 + kernel/K1a/REPORT.md（含 file:line、红先证日志、测试输出、残差）
消费者: K1b（字段/语义接口）、K2（同文件后续区段）、G1（/state 活体帧形状）、V1（独立复算）
验收: (1) live 与 durable `/state` 同形，含 liveness/suspend_kind/run_id/terminal_resumable；(2) `_sync`/`_apply_view_to_meta`/`frame`/`list_row`/`state()` 活体/durable/fallback 一致；(3) `terminal_resumable` 三态 legacy null 保真（不压 false）；(4) `run_id` 跨层语义单源说明+映射（frame `rs<seq>` vs readmodel 整数/run_start_seq）在代码注释/文档/测试；(5) 核侧消费 module17 公开契约（轻量 adapter/测试证生产调用点，不 import 私有实现）；(6) 更新锁死旧缺轴测试断言并补 live/durable 同形红先证测试；(7) `/session/status` 活体不依赖 readmodel 也有轴或明确一致策略；(8) `state_axes_shadow` 退役/改兼容投影，canonical=四轴，shadow 三轴不再并列判死；(9) `activation.py` pin 1.3.0→1.4.0；(10) pytest 目标套件绿 + 红先证两跑
失败回退: 该叶写前文件快照（变更档记录）；不得污染 K1b/K2；发现契约/锚点缺口返回 lead 闸门包，不越级裁决
拓扑依赖: P0 schema + M1 API 就绪；与 K1b 并行（写面不相交）；K2 严格在其后串行（共享 execution.py）
成本窗口: 隔离 pytest；单次执行 ≤5min；不启活栈；报告 return 给 lead
```

### K1b
```yaml
角色: 叶（读模型/事件投影叶）
边界: 写 readmodel/projector.py、readmodel/query.py、event/rewind.py、event/store.py（如需）+ readmodel/test_*、event/test_*、迁移/契约测试；不写 session/execution.py/router/http_api/state_axes_shadow/activation（K1a 写面）、public/cherry
交付物: 代码改动 + 契约/对拍/红先证测试 + 变更档 + kernel/K1b/REPORT.md
消费者: K1a（字段定义）、K2（读面/事件事实）、G1（/api 列表/状态读模型）、V1
验收: (1) 四轴 reducer/投影与 1.4.0/1.2.0/2.0.0/1.0.0/1.4.0 新契约对齐；(2) `rm_session.run_start_seq` 落库/读取/迁移；(3) `rm_terminal` 实际 7 列 + `rm_terminal_quarantine` 6 列契约测试（DDL/INSERT 逐列一致，旧契约 required resumable/error_code/fencing_token 不再要求持久化列）；(4) `terminal_resumable` legacy null 不压扁（projector 缺 resumable→NULL/0 语义核对修正：按 canonical 新 interrupted 必须 bool，legacy 允许 NULL/不可判定；与现有测试协调）；(5) `event_envelope` session.status/resumable/run_opener_seq 消费/契约测试；(6) rewind 与 projector 四轴语义同源/对拍测试；(7) 契约测试红先证两跑 + 既有回归不新增失败
失败回退: 该叶写前快照；发现契约缺口返回 lead 闸门包；不触碰 K1a 文件
拓扑依赖: P0 schema + M1 语义；与 K1a 并行；K1a 字段契约以 schema 为准
成本窗口: 隔离临时 DB pytest；单次 ≤5min；不启活栈
```

### K2（K1a 完成后启动）
```yaml
角色: 叶（执行器 policy/父接口叶）
边界: 写 session/execution.py（lease/reclaim/V1/V2/V3/读面只观察区段，K1a 之后串行）、session/config.py、session/builtin_tools.py + session/test_*；不写 K1a/K1b 已改动区段以外的他人文件
交付物: 代码改动 + 策略/读面/父接口测试 + 变更档 + kernel/K2/REPORT.md
消费者: V1（FC2/FC3/FC4）、G2/C1（阈值/决策口径）、主线程
验收: (1) reclaim/V1/V2/V3/lease 判死处置经 module17 `provider.decide`/政策（unknown/slow/无独立证据不杀；lease_expired=fencing 非死亡；V1/V2→interrupted(resumable=true)；P3 `enqueue_resume` 自动续跑测试）；(2) `list_sessions`/`list_sessions_start` 读面默认不 reclaim（读只观察；显式维护路径才回收）；(3) 阈值从 module17 `get_thresholds`/`threshold_version` 单源（不就地漂移）；(4) 修 stale 自愈 docstring 与实际行为矛盾、defer/reclaim 注释矛盾；(5) 父接口 `builtin_tools.py` task_status/await_child_terminal 消费 module17 `StateEnvelope`/`await_child_outcome`，注入 `KernelClientPort` 生产调用点；(6) 红先证测试 + 回归
失败回退: 该叶写前快照；K1a 状态帧区段不得回退/覆盖；发现契约缺口返回 lead 闸门包
拓扑依赖: 严格依赖 K1a 完成 + M1 policy；K1b 可并行
成本窗口: 隔离临时 DB pytest；单次 ≤5min；不启活栈；不杀进程
```

## 三、子叶 task_id 台账（lead 捕获逐字回填）

| 叶 | subagent_type | actual task_id | 状态 |
|---|---|---|---|
| K1a | general | `ses_d863d13f0ffe04G7YJzaBCqykN` | 已闭合（叶级通道 A；lead 复核通过） |
| K1b | general | `ses_d863ccadfffevAXrwL2mYOrCNW` | 已闭合（叶级通道 A；lead 复核通过） |
| K2 | general | `ses_d8623ac9bffeordf5Nal6cnRj5` | 已闭合（叶级通道 A；lead 复核通过） |

> 第二落点：本文件 + 各叶 `report`；主线程台账 `test_reports/anyaforger_full_wiring/TASK_LEDGER.md` 由上级维护。

## 四、写面 hash 前后（逐文件）

### 4.1 生产文件（sha256，前 → 后；K1a/K2 共改 execution.py 分两阶段）

| 文件 | 叶 | sha256 前 | sha256 后（lead 复核时实际值） |
|---|---|---|---|
| `session/execution.py` | K1a→K2 | `281c345f38044c8763daa9f96f360dce06738e20ab9ca1823dad28abaf62cb06` | K1a 后 `ffac4ec5…` → K2/当前 `d821922f1ede9c5bbf50e40dae1c749e992612baf87bd68d09ccfa108e4127d5` |
| `session/router.py` | K1a | `e69cbe0214e9d16e672a68086d623ddb2cba6198f8a8752b93833b16b019f1aa` | K1a 报告 `0ae2e288…`；**当前 `99de67c8311de846111e79f5d7d85b5903748fbfbf6c06805f3a3e77edcc081f`（叶后并发漂移，见 §六）** |
| `session/http_api.py` | K1a | `4dfc7bf16fb850730d89acbbc89ec053edda77bbebcd972216a523433f6f1cb1` | K1a 报告 `2fe6c70f…`；**当前 `e8bf00cf5963297bcf0783bda609677eceaa4ead7498d6ca87f031d941f0eb40`（叶后并发漂移，见 §六）** |
| `session/state_axes_shadow.py` | K1a | `340a9f2e270840f1cd7498ed6fc92004567a877f5662f4cfde39c7b5ed251f2e` | `cc2dd916988af435de4ac52ee8744f15e219ac9878d59b8afe0dc3087c96ae44` |
| `session/activation.py` | K1a | `923721bdc3edf5fba1e464120615b7ded593062b7f9a9f87ea2c179cbc272b2c` | `832c9e03767fb3316e19da56212bf7f6c05bd4e1493538d7ab170c23cc98deca` |
| `session/config.py` | K2 | `04229a175c81c66ffb18079f6a8bae679bf75886f26bfe798801c909a69942b8` | `2eaf14c93caeaff3b4178d0130063937c090a35eb7f1c432cea665f75fe0bca6` |
| `session/builtin_tools.py` | K2 | `4bb9ec12de0166435e604d517f262cf5c8b196cd09be4c4dfbc9881b4861dbb2` | `77565970aa1b550599aeda32b674e2f6136b6c04a12ffcc918220894c9cf2e69` |
| `readmodel/projector.py` | K1b | `05bbdf3fb59d89bd85f62bc76e7727f99a87e8a80e3793c6a171f8b320f95ec6` | `a55e08a6733e768a3eae7023af6ea044b46df9b7691a13c249ceefceadd66a71` |
| `readmodel/query.py` | K1b | `142ca7a629aeb55d07198378ff2a43564a668f37ff2552dd2a76de498d9a2d7c` | `76bce7a1840eb2f453a0be9f033c3f21acd292f83cbdd0f6751c3e48a0d515fc` |
| `event/rewind.py` | K1b | `5a517e43e71ca7faabcfe63f1cd0652e494f0396173e9fc02bebb9c028fab26e` | `0e8648833139283b6670ec06b8419d8ae6f131bba5455d9d3001941d3cc3becf` |
| `event/store.py` | K1b | `ff499a1784cfcd3af1b8d88392fe0ce5ba3851d1b598509b2782b104d99d1441` | `89cdcf0dcc45323973badcbf13c0a97278d4d4212f37df9390634e62a8ec8d4c` |
| `modules/模块0_核适配层/test_state_idempotency_redteam.py`（K1a 特批区段） | K1a | `ebfbc5f0e0e1d5c3d567e6f6c8b4065c25cd523c32025379f411b59b1aa1deb4` | `6eb13d38cda3111d0aeb31797a554ddd8445d22570e9b8c18c9c06ff187e077b` |

### 4.2 新增/更新测试与变更档（sha256）

| 文件 | 叶 | 说明 / hash |
|---|---|---|
| `session/test_k1a_state_read_four_axes.py` | K1a | 新增（7 判据）`719f81208ca88eeff41a22ea5b7c092c453d044f39431e9182866e41b05f61fd` |
| `session/test_state_axes_shadow.py` | K1a | 更新断言 `81aa300a5c23974ba75389fa1994012dff1e1bc2a2c2893abce2f1f7c2fbce87` |
| `session/test_activation_handshake.py` | K1a | pin 断言 `5c3b4d180c76c8741f84c62231a5b7697a66cd8e3ecbcaf7cfaa6e1ed2c44598` |
| `readmodel/test_k1b_contract_alignment.py` | K1b | 新增 `8b244e0badc0a1a44da5cc62f36a5cf357f2b186eb77a5a7c765f9f17cab1176` |
| `event/test_k1b_envelope_contract.py` | K1b | 新增 `d5515f26e0ead6ecb4266c74abbcb79a4346ef635663302c2c046a78acbecb4a` |
| `session/test_k2_policy_unification.py` | K2 | 新增（17 判据）`f4bd5dcd9140a698b48531caa4627556fc33dd3204d15031d314e3ebcf81a8fd` |
| K2 既有测试更新 | K2 | 详见 `kernel/K2/REPORT.md §二`（edge_scenarios/four_axes_events/orphan_reconcile/r15_e12/phase0/f702_yellow/f701a_lease_heartbeat/leafK/run_revival；写前未采集 hash） |
| `.trae/documents/20261215_模块i_K1a内核状态读面四轴.md` | K1a | `85afacfcaf10bb7dbf9b7195dd50d2716b91eba0c3b2306bf28a2691b3ead46b` |
| `.trae/documents/20261215_模块i_K1b读模型投影契约对齐.md` | K1b | `2cc37aabf564f59458f31c9428c2b7076bfda9390e464a69e80bc2f7651262ef` |
| `.trae/documents/20261215_模块i_K2执行器策略统一与父接口.md` | K2 | `e7dddabb11bc9bb46a1902be86acd853de199b476ba8eb2d4259c3466f78dfed` |

## 五、逐点三值状态与证据

| 点 | 三值 | 证据路径 | 残差/未闭合（显式） |
|---|---|---|---|
| K1a | **已闭合（叶级通道 A + lead 抽查复跑；不宣称全局闭合）** | `kernel/K1a/REPORT.md`；`kernel/K1a/red_before_green/{RED_pre_impl,GREEN_post_impl}.log`；`session/test_k1a_state_read_four_axes.py`；变更档 | ① bare `SessionMeta` 无可派生 canonical lifecycle 时不产 `axes`（不伪造；若 V1 要求必产需定口径）；② fallback `run_start_seq=0` 按现行事实，精确取当前 run 起点需扩事件读取；③ legacy `state_axes_shadow.compute_axes` 仅保留离线兼容投影，彻底删除待协调；④ 叶后 `router.py`/`http_api.py` 存在他方并发编辑（当前 hash 与叶报告不同，复跑仍绿；交主线程/V1 核对）；⑤ 通道 B 隔离活测未做（归 V1） |
| K1b | **已闭合（叶级通道 A + lead 抽查复跑；不宣称全局闭合）** | `kernel/K1b/REPORT.md`；`kernel/K1b/red_before_green/{RED_pre_fix,GREEN_post_fix,GREEN_post_fix_full_readmodel_event}.log`；`readmodel/test_k1b_contract_alignment.py`；`event/test_k1b_envelope_contract.py`；变更档 | ① `event/port.py::LocalEventStorePort.terminal` 与 `event/gateway.py::_op_terminal` 尚未转发 `run_opener_seq` 到 `EventStore.terminal`（不在 K1b 写面；store 已支持并测，schema 允许缺失回算）——**转主线程/K2 后续或 V1 登记**；② `event_envelope` 文字「legacy 缺 run_id 按 run=0」与既有 B′ 读模型「缺失归当前 run」口径不一致（未改 `public/**`，需 s0601/人类统一）；③ 通道 B 未做（归 V1） |
| K2 | **已闭合（叶级通道 A + lead 抽查复跑；不宣称全局闭合）** | `kernel/K2/REPORT.md`；`kernel/K2/red_before_green/{BASELINE_pre,RED_pre_impl,GREEN_k2_only,GREEN_post_impl,REG_batch1,REG_batch2,REG_batch3}.log`；`session/test_k2_policy_unification.py`；变更档 | ① `lease_expired` 无独立死亡证据改为 `fence`（不写终态）；需要可续回收的调用方须显式传 `death_evidence`（`{"independent": true, ...}`）或依赖启动孤儿对账；② V3 env 阈值低于 module17 默认且实测介于两者之间时 policy 不杀（fail-safe）；③ `await_child_outcome` 采用每轮单帧 `timeout_ms=0` 消费 + 既有循环，整段阻塞形态需另立契约；④ K1a loader `repo_root` 上溯 3→4 层最小修正已由 K2 完成并复验 K1a 7 passed；⑤ `test_run_revival.py` 旧 `/session/status` 精确形状断言按 K1a add-only 轴更新（归 K1a 联动登记）；⑥ 通道 B 未做（归 V1） |

### 组级接口摘要（消费者 = 主线程 / V1 / G1）

- **module17 生产消费（仅公开入口 `anyaforger_public`，不 import 私有实现）**：`execution.py:46-108`（`create_provider` / `build_envelope` / `canonical_axes` / `provider.decide`；`frame`/`list_row` 产 `axes`）；`config.py:99-131,189-221`（阈值单源 `get_thresholds` / `threshold_version` / `threshold_source`）；`builtin_tools.py:110-185`（`_ServiceKernelClientPort` + `get_child_state` / `await_child_outcome`）。
- **读面形状**：`SessionMeta.frame()` / `_sync` / `_apply_view_to_meta` / `list_row()` / `state()` 活体/durable/fallback 统一输出 `lifecycle/liveness/suspend_kind/terminal_resumable/resumable/run_start_seq/run_id` + canonical `axes`；`run_id=rs<run_start_seq>`；`terminal_resumable` tri-state（legacy null 保真）；`/session/status` 活体不依赖 readmodel 也有轴；`state_axes_shadow` 退役 additive 输出，canonical=四轴；`activation.py` pin 1.4.0。
- **读模型/事件**：`rm_session.run_start_seq` DDL/读取/迁移；`rm_terminal` 7 列与 `rm_terminal_quarantine` 6 列契约测试；`terminal_resumable` legacy null 不压扁；`rewind`↔`projector` 四轴/run_start_seq/resumable 对拍；`event/store.py` `session.status` 与 terminal optional 字段校验 + `run_opener_seq` 落账。
- **执行器/父接口**：reclaim/V1/V2/V3/lease 经 `provider.decide`；`lease_expired=fence` 非死亡，仅独立死亡证据 `reclaim`；V1/V2→`interrupted(resumable=true)` + `enqueue_resume` 自动续跑；V3→policy proposed failed；`list_sessions`/`list_sessions_start` 默认只观察（`EUREKA_RECLAIM_ON_READ=1` 回退/显式维护才回收）；父接口 `task_status`/`await_child_terminal` 消费 `StateEnvelope`/`await_child_outcome` 且 null 保真。

## 六、验收复核记录（lead 独立复跑/抽查，不采信自述）

1. **Lead 复跑（当前工作区）**：
   - `python -m pytest <K1a/K2/K1b 新测试 + 模块0 redteam + 关键回归 17 文件> -q` → `203 passed, 10 warnings in 9.53s`（覆盖 `test_k1a_state_read_four_axes.py`、`test_k2_policy_unification.py`、`readmodel/test_k1b_contract_alignment.py`、`event/test_k1b_envelope_contract.py`、`modules/模块0_核适配层/test_state_idempotency_redteam.py`、`test_mod17_leaf1_api_four_axes.py`、`test_mod17_leaf4_schema_contract.py`、`test_mod17_resume_p3.py`、`test_mod17_four_axes_events.py`、`test_anyaforger_lease_stall_robustness.py`、`test_r15_e12_lease_reclaim.py`、`test_phase0_reclaim_lock_decoupling.py`、`test_state_axes_shadow.py`、`test_activation_handshake.py`、`readmodel/test_mod17_axes_reducer.py`、`event/test_leafA_rewind_axes.py`）。
   - `python -m pytest modules/模块17_anyaforger-system -q` → `49 passed, 2 warnings in 0.38s`。
   - `python -m pytest modules/模块i_EurekaProkaryon/readmodel modules/模块i_EurekaProkaryon/event -q` → `250 passed, 2 warnings in 42.79s`。
2. **红先证日志核验（tail 实读）**：K1a RED `8 failed in 1.12s` / GREEN `324 passed`；K1b RED `34 failed, 6 passed` / GREEN `40 passed` / 全量 `250 passed`；K2 RED `14 failed, 2 passed` / GREEN K2 `17 passed` / 综合 `209 passed, 1 skipped`。
3. **hash 抽查**：`execution.py`/`config.py`/`builtin_tools.py`/`state_axes_shadow.py`/`activation.py`/`projector.py`/`query.py`/`rewind.py`/`store.py`/模块0 redteam 测试当前值均与各叶报告写后值一致；`router.py`/`http_api.py` 当前值与 K1a 报告写后值不同（文件 mtime `22:01:04` / `21:50:49`，晚于 K1a/K2；非 K1a/K1b/K2 本轮写面声明），已在本节记录为并发漂移；复跑上述 K1a/K2/回归仍全绿，未回退。
4. **变更档收尾核验**：三份变更档 frontmatter（timestamp/issue_id/status/related_files/affected_modules）+ 四章 + 最终结果均在；status=`已完成`。
5. **写面边界抽查**：`public/` 契约 mtime 为 `20:15–20:20`（P0 落盘，早于内核 20:50+ 开工）；冻结锚点 `19:41:01`；三叶报告声明未写 cherry/`.eureka/.anchors`/rules/活栈，mtime 抽查无异常证据。注：本仓 git 无 tracked baseline（整树 untracked），写面无法用 git diff 独立复算；本记录以 mtime + 报告 + 复跑为限。
6. **结论**：K1a/K1b/K2 三个工作包叶级通道 A 证据齐、lead 独立复跑通过；组级不宣称全局闭合。交上级/V1：并跑通道 B 隔离活测、确认 `router/http_api` 并发漂移归属、处置 K1b `run_opener_seq` 透传残差与租约 `death_evidence` 调用方口径。

## 七、变更区（append-only）
- 2026-12-15：建立组级 pack；冻结基线/写面/契约；K1a/K1b 并行派发，K2 串行在 K1a 后。
- 2026-12-15：K1a/K1b/K2 叶报告完成；lead 独立复跑（203/49/250 passed）与日志/hash/变更档抽查完成；更新逐点三值、残差、写面 hash 与验收记录。
