# 叶 B2 · 读面与预检（FINDINGS）

> 隶属：深度定位中层 B（能力上限与读面）／波次：wave2_deepdive／角色：叶（只做本叶闭合，不越级宣称闭合）
> 取证时间：2026-11-18 20:26–20:57（本地）
> 隔离实例：旧核 `127.0.0.1:4101`（pid 29988）／新核 `127.0.0.1:23401`（pid 29592 → 重启后 29320）／桥 `127.0.0.1:8781`（pid 26828 → 重启后 26876/宿主 36060）
> 证据根：`test_reports/kernel_potential_audit/wave2_deepdive/capability_read/leaf_b2/`

## 0. 口径与自检

| 项 | 事实 |
|---|---|
| 产品代码改动 | **零**（只读：HTTP 调用 + `import` 真实产品模块做只读测量；未写 `modules/` `opencode/` `public/`） |
| 唯一测试入口 | 全部正式执行经 `test_reports/_harness/test_entry_adapter.py`（**18 次 case 运行：16 PASS / 1 FAIL（假设被反证）/ 1 BLOCKED（外部资源）**，九件证据在 `evidence/adapter/**`） |
| 代码级时间墙 | 单 case ≤120s、整轮 ≤120s、stall ≤30s（本叶实测最长单 case 44.1s，未超墙；1 次外部资源 BLOCKED 见 §5） |
| 器械自检 | 每 case 落 `*.selfcheck.json`：端口 owner/pid 对齐（`new_healthz_pid_ok=true`）、请求计数与返回条数 >0、SSE 帧计数、avail/RSS 读数 |
| 红先证 | 每 case 落 `*.redfirst.json`：RED（反事实断言必须 `AssertionError`）+ GREEN。1 例假设被反证（见 B4-2），如实登记 |
| 第二证据源 | C2 类结论一律以**账本 DB 直读**为准（`evidence/raw/c2_ledger.json`、`wave1_ledger.json`），不以客户端反推 |
| 未完成 | `c2b` 单次因 avail 降到 6011MB 被适配器 `BLOCKED(resource)`（证据：`evidence/adapter/b2-c2b/.../resources.json`）；其后以 `c2_recheck` + `c2_ledger` 覆盖同一问题，结论不受影响 |

## 1. 发现卡（严格字段）

### B2-01 `session/status` 语义归属：新核全表是「能力提升 + 成本错配」，不是语义破坏

| 字段 | 内容 |
|---|---|
| ID | B2-01 |
| 机制 | 新核 `GET /session/status` 用 `list_sessions` 翻页取**全部会话**并逐条给 `{"type":"busy"\|"idle"}`；旧核只返回 busy 键。eureka 侧所有消费点都只做 busy 成员判定，桥已把两种形状归一为「busy id 全集」 |
| 判定类型 | **投影策略** |
| 语义依据 | 消费点全是 busy 谓词/成员判定，无一处把「键存在」当 busy：<br>① `u0_kernel_adapter.py:1792-1818 fetch_session_busy`（`info.get("type") != "idle"`，缺条目→False=静默死亡信号）<br>② `u0_kernel_adapter.py:1821-1843 fetch_busy_session_ids`（同谓词取全集）<br>③ 桥 `u0_http_bridge.py:5237-5252 _handle_session_status` → `fetch_busy_session_ids()`（对外 = busy id 数组，非 dict）<br>④ 桥兜底轮询 `u0_http_bridge.py:1659`（`_b7_run_bounded(fetch_session_busy(sid))`）、`u0_http_bridge.py:6399`<br>⑤ 治理终态观察 `u0_governance_consumer.py:2600,2610`（`fetch_session_busy(child_session_id)`）<br>⑥ hang guard 直连核 `f34_hang_guard.py:563-564,633-635`（`type != idle`）<br>⑦ 主进程门控 `EurekaAgentService.ts:4856` + `gateState.ts:328` + `idePanelWiring.ts:61-62`（`listKernelBusySessionIds`）<br>⑧ 渲染层三查 `kernelTruth.ts:5`、收敛哨兵 `turnConvergenceSentinel.ts:114`（`busyIds.includes(sid)`）、`messageThunk.ts:305-313` |
| 策略依据 | 核侧形状生成点 `session/http_api.py:130-154`（全表 → type 映射）、路由 `/session/status` `http_api.py:447-450`、`session/router.py:1019-1044 list_sessions`（**未传 state_filter**） |
| 代码定位 | `session/http_api.py:136-154`（`rows.extend` 全量、`status[session_id]={"type": ...}`）；`session/router.py:1025`（每次调用先 `discover_shard_sessions()`） |
| 证据 | `evidence/raw/b1.jsonl` + `b1.selfcheck.json`：新核 3 个空闲会话 → 返回 3 条全为 `type=idle`（`b1_new_idle_typed=3`、`b1_new_has_key_type=true`）；旧核同批 → `b1_old_count=0`；**`b1_busy_sets_equal=true`**（新旧 busy 集合逐字相等）；adapter `evidence/adapter/b2-b1/**` |
| 最小复现 | `python test_reports/_harness/test_entry_adapter.py --script ...\evidence\probe\probe_live.py --script-arg --phase --script-arg b1 --script-arg --out --script-arg <out>`（需 4101/23401 在场） |
| 影响 | 语义：**无破坏**（消费方全经桥归一，busy 集合等价）。成本：每次 busy 判定都付全表序列化 + 发现 RPC（见 B2-02）。若将来有消费方直接读核 `/session/status` 并把键当 busy，则语义会静默反转——当前无此消费方 |
| 修复面 | 核侧一行级：`_opencode_session_status` 调 `list_sessions(cursor, 200, "busy")`（该 filter 已存在，`router.py:1022,1028-1029`）；或消费方改用已有 `GET /session?state=busy` |
| 预估收益 | 空载时返回体 4842B → 34B（N=103 实测），网络/序列化近似 O(1)；语义不变 |
| 风险 | 低。若某消费方依赖「表中存在该 session」作为存活证据，加过滤后会退化为「缺条目」（`fetch_session_busy` 的缺条目语义 = 静默死亡，已在该函数注释登记）。改造前须点查该语义依赖 |
| 可信度 | **高**（live 双核对照，各 3 样本 + 3 空闲会话；旧核语义与 wave1 B5 记录一致） |

### B2-02 全量枚举成本斜率：47 B/会话、0.067 ms/会话；定向读 O(1)

| 字段 | 内容 |
|---|---|
| ID | B2-02 |
| 机制 | `/session/status` 成本 = 每存活分片 1 次 `GET /session?limit=200` 发现 RPC（0.5s 节流）+ 全表 JSON 序列化；定向 `GET /session/{id}/state` = 1 次分片 RPC、体积恒定 |
| 判定类型 | **投影策略** |
| 语义依据 | 读面形状决定成本：全量端点返回 `{sid:{type}}` 全表（O(N) 字节），定向端点只返回单会话帧（O(1)） |
| 策略依据 | `router.py:1024-1025`（每次 list 先发现）、`router.py:243-360`（每分片 `GET /session?limit=200`，节流 `EUREKA_ROUTER_DISCOVERY_INTERVAL_S=0.5s`）；`router.py:946-960 state()`（1 次分片 RPC + `meta.frame()`） |
| 代码定位 | `session/router.py:1019-1044`、`session/router.py:243-360`、`session/router.py:946-960`、`session/router.py:160-174 list_row` |
| 证据 | `evidence/raw/b2.jsonl` / `b2.selfcheck.json`（每档 3 样本，样本间隔 0.7s > 发现节流以计入真实成本）<br>真实条数 4 / 13 / 53 / 103（含 b1 遗留 3 条）：<br>全量：**189 / 612 / 2492 / 4842 B**，**1.757 / 2.161 / 3.911 / 8.429 ms**<br>斜率：**47.0 B/会话**、**0.0674 ms/会话**<br>定向 `/session/{id}/state`：**p50 1.739 ms、373-374 B（恒定）**<br>`/session?state=busy`：**34 B（恒定）**、1.649 / 2.703 / 4.930 / 8.974 ms（字节恒定但延迟仍随 N 增长——router 先物化全表再过滤） |
| 最小复现 | `--phase b2`（同上，经 adapter）；原始行含 `op=status_full / state_targeted / session_filter_busy` |
| 影响 | 单会话 busy 判定：N=103 时全量 8.43ms vs 定向 1.74ms（**全量贵 4.85×**）；交叉点 = 全量必需判定的会话数 K：K≈1.0（N=4）/1.24（N=13）/2.25（N=53）/**4.85（N=103）**。即：**只要判定 1 个会话就应走定向**；批量 ≤4 个会话时定向仍更省；K>5 才该用全量。`fetch_session_busy` 目前每次都付全量（B2-03） |
| 修复面 | ① 单会话判定改 `GET /session/{id}/state`；② 桥 `/api/session/status` 若只需 busy，核侧加 `state=busy` 过滤直接省 47B×N；③ 若坚持全量，需把「发现」从每次 list 解耦（当前 0.5s 节流已部分缓解） |
| 预估收益 | N=103：单次 busy 判定 8.43→1.74 ms（−79%）、4842→34 B（−99%） |
| 风险 | 低。定向 `/state` 会触发分片 `/state`（含 lease 判定），语义上比 status 更"重"但仍是 1 RTT；需保证 `state` 的 idle/busy 与 status 谓词同源（两者都来自 shard 帧，`_sync` 同步） |
| 可信度 | **高**（live，3 样本/档，4 档真实条数；斜率以核返回条数为分母） |

### B2-03 `fetch_session_busy` 不是定向端点：全量拉取 + 客户端过滤

| 字段 | 内容 |
|---|---|
| ID | B2-03 |
| 机制 | 名字像"查单个会话是否 busy"，实现是 `GET /session/status`（全量）+ 取 `body[sid]`。核侧**没有**单会话 busy 端点，故每次单会话判定都付全量成本 |
| 判定类型 | **投影策略** |
| 语义依据 | 函数注释自述「查询核 GET /session/status」；返回语义（缺条目=False=静默死亡）依赖全表 |
| 策略依据 | `u0_kernel_adapter.py:1805`（`_request_json("GET","/session/status")`）；同名全集版 `:1832` |
| 代码定位 | `modules/模块0_核适配层/u0_kernel_adapter.py:1792-1818`、`:1821-1843`；调用点 `u0_kernel_adapter.py:1451`、`u0_http_bridge.py:1659`、`u0_http_bridge.py:6399`、`u0_governance_consumer.py:2610` |
| 证据 | 静态（上述 file:line）+ `evidence/raw/b2.jsonl`（全量 vs 定向同轮对照）+ `evidence/raw/b4e.jsonl`（桥 status 单次内核成本） |
| 最小复现 | `--phase b2`；或直接 `GET /session/status` 与 `GET /session/{id}/state` 同轮对比 |
| 影响 | **轮询放大**：渲染层收敛哨兵活跃回合每 5s 一次（`turnConvergenceSentinel.ts:32` 注释）；桥 B7 兜底轮询每 1s 一轮且**每轮 3 个核请求**（实测 bridge.log：`/session/{sid}/message` + `/api/session/{sid}/message`(404) + `/session/status`，见 §3）。会话数增长时这些轮询的单价线性上升 |
| 修复面 | ① 新增/改用单会话定向读；② 收敛哨兵若只需「本会话是否仍 busy」，改 `GET /session/{id}/state`；③ 桥轮询里那次 `GET /api/session/{id}/message` 恒定 404（兼容探测）可消除 |
| 预估收益 | N=103 单次判定 −6.7ms/−4.8KB；1Hz×3 请求的兜底轮询在 N=100 时每秒多付约 14ms 核侧时间（可测量口径见 B2-02） |
| 风险 | 中低：改轮询端点会改动失败语义（status 形状漂移 fail-closed 已有测试钉定 `test_u0.py:735-789`），需保持「缺条目=False」判据 |
| 可信度 | **高**（静态 file:line + live 同轮对照；轮询频率来自桥自身日志时间戳） |

### B2-04 readmodel 未进读路径：契约 §五 要求映射 `rm_*`，实现走「内存 meta + 分片 RPC + 账本重放」

| 字段 | 内容 |
|---|---|
| ID | B2-04 |
| 机制 | `readmodel/` 只有 `cold/replay.py` 与测试引用；`session/` 生产读路径完全不 import 它。三个读端点实际来源：`/session` ← 内存 `_meta`；`/state` ← 分片 RPC（死分片则 `_recover`）；`/message` ← 分片 RPC，失败回退 `_replay_messages`（账本重放） |
| 判定类型 | **投影策略**（"未接"属读面投影的选择；另含契约缺口——`rm_session` 缺 lease 字段使 `/state` 无法单独由读模型承接） |
| 语义依据 | `contracts/readmodel_contract@0.md` §五：`GET /session` / `/session/{id}/state` / `/session/{id}/message` **数据源写的是 `rm_session`/`rm_message`+`rm_part`**；§一「读模型是查询用投影」；§六禁止清单未禁止作为读面。反证：`kernels/.../readmodel/README.md:101-105` 自述 `rm_session` 无 `executor_shard_id`/`fencing_token`（execution_contract §2.4 要求）→ `/state` 必须另取 lease 事实 |
| 策略依据 | 静态 import 扫描：`readmodel` 仅被 `cold/replay.py`、`test_readmodel.py`、`session/test_tx5_replay.py`、`wire/test_wire.py`、`_freeze/**` 引用（11 处，**无生产读路径**） |
| 代码定位 | 未接证明：`session/router.py:1019-1044`（list ← `_meta`）、`:946-960`（state ← `_http` 分片）、`:972-984`+`:986-1016`（message ← 分片 / 账本重放）；契约要求：`contracts/readmodel_contract@0.md` §五 |
| 证据 | ① 静态扫描（命令见 §6）；② 长会话成本实测 `evidence/raw/b3_offline.json`（2000 事件，真实 `EventStore.append` 构造 + 真实产品读函数）：<br>账本扫描 `read_since(limit=5000)`：**23.2–27.3 ms / 2000 条 / 770,600 B**<br>真实 `router._replay_messages(sid,-1,200)`：**29.3–31.1 ms / 2 条消息 / 176,000 B**<br>readmodel `list_messages(limit=50)`：**0.098–0.157 ms / 15,264 B**（首次 0.809ms）<br>readmodel `get_state`：**0.304 ms / 433 B**<br>**首次投影 `catch_up()`：3617.6 ms（≈1.81 ms/事件）**<br>对照：`rebuild_all`（批事务）**241.5 / 304.6 ms**（≈0.12–0.15 ms/事件） |
| 最小复现 | `--script probe_b3_offline.py --script-arg <out.json> --script-arg <tmp.db> --script-arg leafb2b3fixture000000000`（经 adapter） |
| 影响 | 读延迟：同一会话消息读 **~30ms/176KB（重放） vs 0.15ms/15KB（读模型）≈ 200×/12×**。但接入有硬代价：① 增量投影 1.81ms/事件且**逐事件 autocommit**（`projector.py:509-520 apply_many/catch_up` 无批事务），长会话首投影秒级；② 与执行路径共用同一 SQLite 写锁（§六禁止清单只禁写真相面，不禁读模型自身写） |
| 修复面 | ① 若要接入读面：先给 `catch_up` 加批事务（对齐 `rebuild_all` 的 BEGIN/COMMIT），否则 2000 事件 3.6s 会反压执行；② `rm_session` 补 lease 字段（或 `/state` 明确「lease 字段仍走分片」）；③ `readmodel_contract@0 §五` 与实现择一对齐（要么实现接读模型，要么修订契约措辞）——**契约变更须 s0601** |
| 预估收益 | 消息读成立时：30ms→0.15ms、176KB→15KB（但引入 ≤1000ms 滞后预算，T-READ-6 当前未覆盖） |
| 风险 | 高（若直接接入而不同时改批事务与滞后预算，会把 3.6s 级投影成本压到执行路径；且唯一真相源仍须为账本，读模型冲突时须 rebuild） |
| 可信度 | **高**（静态 import 扫描 + 契约原文 + 2000 事件真实产品读函数实测；抢答性：fixture 由真实 `EventStore.append` 写入，读路径全部为产品函数） |

### B2-05 桥 `create` 比核直连慢 ~46–67ms：已排除候选，剩余待归因

| 字段 | 内容 |
|---|---|
| ID | B2-05 |
| 机制 | 同一 `POST /session`：核直连 p50 16.7–19.5ms，经桥 p50 62.7–78.9ms。逐段测量已排除：桥 HTTP 栈+分发、adapter+httpx、HSG 边界推送、状态读路径 |
| 判定类型 | **UNDECIDABLE**（剩余 ~46ms 在桥进程内，外部探针无法再分段） |
| 语义依据 | 逐段实测（同轮对照，`evidence/raw/b4_fresh.jsonl`、`b4e.jsonl`）：<br>桥 400 路径（无核 create 工作）= **3.36 ms** → 桥栈+分发上限<br>桥「同 id 复用」（1 次核 GET）= **3.79 ms** → adapter+1 RTT 增量 ≈0.4ms<br>桥新 id create = **62.67 ms**；核直连新 id = **16.70 ms** → 残差 **45.97 ms**<br>adapter 进程内直接调 `create_session` = **13.41 ms**（同函数、不同进程）<br>桥 `/healthz` = **1.53 ms**；桥 status 比核直连慢 **4.31 ms**（读路径开销量级）<br>桥自身日志：核 `POST /session 201` 于 `.806`，桥响应于 `.849` → **窗口内 43ms**（`logs/bridge-new/bridge.log:1241-1243`） |
| 策略依据 | `u0_http_bridge.py:5217-5235`（handler 仅三步：`create_session` → `note_session_created` → `_send_success`）；`u0_kernel_adapter.py:1181-1214`（无 id 时只 1 次 POST） |
| 代码定位 | `modules/模块0_核适配层/u0_http_bridge.py:5214-5235`、`:2745-2765 touch_unit`、`:5141-5148 _send_success`；`u0_kernel_adapter.py:1159-1214` |
| 证据 | `evidence/raw/b4_fresh.selfcheck.json`（direct 19.489 / bridge 78.906 / healthz 1.530 / status +4.311 / adapter-inproc 13.407）、`b4e.selfcheck.json`（400=3.356、same-id=3.786、new=62.666、direct=16.700、pool 5→6）、`b4b.*`（parentID 消融 6.373ms）、`b4f.*`（subagent-title 消融 **−11.358ms，假设被反证**）、桥日志 `:1241-1243` |
| 最小复现 | `--phase b4 / b4d / b4e`（同轮直连-桥交替 + 400 路径 + 同 id 复用） |
| 影响 | 桥建会话总延迟的 ~58%；wave1 记录的 ≈50ms 差在此复现且**不是**单一 hop（wave1 未拆） |
| 修复面 | 未定。需在桥进程内加分段计时（`_handle_create_session` 各步）或对桥启用 profile；外部可测的候选已排除（桥栈 3.4ms、adapter 0.4ms、HSG、序列化） |
| 预估收益 | 若能消除 ~46ms：桥建会话 62.7→~17ms（对齐直连） |
| 风险 | 归因错误则改错地方（例如误改 HSG）。本叶已用两次消融排除 HSG（parentID 消融无效——`_handle_create_session` 根本不传 `parent_id`，见下；title 消融有效且**反证** HSG 假设），故不建议在 HSG 上动手 |
| 可信度 | **中**（差值 live 可复现 3 次：+59.4/+67.0/+46.0ms；但剩余 hop 未归因 → 结论本身标 UNDECIDABLE，可信度指"差值存在"） |

> **B4-消融方法学更正（本叶发现，供后续复用）**：`parentID` **不能**用来跳过 HSG——`u0_http_bridge.py:5226-5229` 调 `note_session_created(sid, agent=...)` 时**不传 parent_id/title**，`_is_root_session` 永远看不到它们（`u0_hsg_signal.py:229-236`）。有效消融只有 agent∈{homura,geass,gn-004} 或 title 命中 `\(@\S+ subagent\)\s*$`。本叶用 title 消融得到 −11.4ms（即 HSG **不是**残差），假设作废并如实登记（`evidence/raw/b4f.redfirst.json` 的 `red_all=false` 即"反事实未成立"）。

### B2-06 桥读面 `/api/session/{sid}/state` 在**终态会话上 503 + ~600ms**（核直连 200 + 2ms）

| 字段 | 内容 |
|---|---|
| ID | B2-06 |
| 机制 | 内核 `interrupt` 路径写的 `session.terminal` 是**轻量形态**（6 字段：reason/interrupt_id/final_message_id/failed_shard_id/error_code/error_details）；U0 适配层的 native 路径只认 V2 终态视图（缺 14 个字段即 `TX_UNAVAILABLE`）→ 桥 `/state` 返回 503 `EUREKA_NOT_READY`，且要先读/校验终态事件（实测 ~600ms） |
| 判定类型 | **能力缺失**（核→桥读面在终态会话上不可用；根因是两条终止写路形状不齐） |
| 语义依据 | 503 响应原文（本叶 live 抓取，见证据）：`BridgeNativeError / EUREKA_NOT_READY / TX_UNAVAILABLE: terminal event 缺少 V2 必需字段: ['transaction_id','terminal_id','idempotency_key','cause','forced','scope_kind','scope_digest','cascade_policy','cascade_ordering','accepted_at','terminal_at','committed_at','confirmed_at','lease_id']` |
| 策略依据 | 内核写轻量终态：`session/event_port.py:250-257`（data 仅 6 键）← `session/execution.py:1024-1032 _terminate_locked`；U0 要求 V2：`u0_kernel_adapter.py:3026-3045 _TERMINAL_STATE_VIEW_KEYS`/`_TERMINAL_VIEW_KEYS`、`:4397-4410 fetch_session_state` native 判定 + `_tx_validate_state_view`；核另有 V2 事务写路 `session/router.py:716-944 terminate()`（未被 interrupt 使用） |
| 代码定位 | `modules/模块i_EurekaProkaryon/session/event_port.py:242-265`、`session/execution.py:1014-1042`、`session/router.py:716+`（V2 路径对照）；`modules/模块0_核适配层/u0_kernel_adapter.py:4371-4412`、`:3026-3069` |
| 证据 | `evidence/raw/c1b.jsonl`：**terminal 会话经桥 4/4 = 503，566–628ms**；同会话核直连 4/4 = 200，1.47–3.17ms（`state=terminal`, `run_start_seq=0`, 414B）；idle 会话经桥 200/5–7ms。桥日志 `logs/bridge-new/bridge.log`（20:56:16.644 核 200 → 20:56:17.248 桥 503 = **604ms**，连续 4 次）；503 原文另存 `evidence/raw/bridge_state_503_body.txt` |
| 最小复现 | 建会话 → prompt → abort → `GET http://127.0.0.1:8781/api/session/{sid}/state`（503，~600ms）与 `GET http://127.0.0.1:23401/session/{sid}/state`（200，~2ms）对照 |
| 影响 | **终态会话读不到状态**：任何「回合结束后回读状态」的消费面（停止确认 R15-E3 的 fresh 读、UI 终态回读、桥自身 prompt 前预读）在终态会话上都拿 503 且慢 600ms。这正是 C1 预读必然失败的直接原因 |
| 修复面 | 二选一（**契约级，须 s0601／人类裁决**）：<br>① 内核 interrupt 也走 V2 事务终态（与 `terminate` 同形）；<br>② U0 对「轻量 terminal」提供**显式降级投影**（不可判定字段置 null 并标 `source=compat`），而不是整体 `TX_UNAVAILABLE` |
| 预估收益 | 桥终态读：600ms+503 → ~5ms+200；同时消除 C1 的预读失败与 600ms |
| 风险 | ① 选 ① 改内核终态写入路径（影响终止事务/幂等/租约）；② 选 ② 会让"不可判定"字段看起来可用，须严格标注来源，避免 fail-open |
| 可信度 | **高**（live 4/4 + 日志逐条时间戳 + 503 原文 + 两侧代码路径对齐；样本 4，判定方向一致） |

### B2-07 C1 `run_start_seq`：核已具备且 `/state` 已返回，桥却自算并多读一次（终态会话上 600ms 且必失败）

| 字段 | 内容 |
|---|---|
| ID | B2-07 |
| 机制 | 核 `/state` 帧**已含 `run_start_seq`**（int）；桥不消费它，而是 prompt 前额外读 `/state`，用 `last_event_seq/state_seq` 推导，再用本地 registry 覆盖 `/state` 出口字段（失败即 `null`）。该预读在终态会话上因 B2-06 必失败（~600ms） |
| 判定类型 | **投影策略** |
| 语义依据 | 核字段存在且被透传：`session/execution.py:238`（frame）、`:256`（creation_frame）、`:275`（list_row）；`session/router.py:106,141`（meta）、`:338`（发现）、`:406-407`（`_sync` 同步）。live：`GET /session/{id}/state` 返回 `"run_start_seq":0`（414B）。桥不采信：`u0_http_bridge.py:4798-4809 _bp4_state_seq_value`（先取 `last_event_seq`）、`:5289-5303`（send 前预读+登记）、`:6055-6060`（`/state` 出口用 registry 覆盖，null 也覆盖） |
| 策略依据 | 桥注释自述动机：run 作用域必须在 `await send_prompt` **之前**有起点，否则 await 期间到达的新 run 事件会被归到上一 run（`u0_http_bridge.py:5300-5303`）——即预读不是纯冗余，但**取值来源**可改为核的 `run_start_seq`，或让事件面自带 run 起点 |
| 代码定位 | `modules/模块i_EurekaProkaryon/session/execution.py:237-238,255-256,274-275`、`session/router.py:119-120,140-141,405-407`；`modules/模块0_核适配层/u0_http_bridge.py:4738-4809,5289-5303,6055-6060`；`u0_kernel_adapter.py:4371-4412,4798`（compat 归一） |
| 证据 | `evidence/raw/c1.jsonl` + `c1.selfcheck.json`：核 `/state` 12/12 含 `run_start_seq`（值 0）；桥 `/state` 12/12 `run_start_seq=null`；桥 prompt p50 **593.29ms** vs 核直连 prompt p50 **42.02ms**（Δ**+551.3ms**）。`evidence/raw/c1b.selfcheck.json`：idle 桥读 6.82ms → terminal 桥读 **610.41ms**（罚 **+603.6ms**），核直连 2.24/2.62ms。桥日志 4 次 `run_start_seq 捕获失败 … TX_UNAVAILABLE`（`bridge.log:157,183,204,220`） |
| 最小复现 | `--phase c1b`：同一会话，prompt/abort 前后各读 4 次桥 `/state` 与核 `/state` |
| 影响 | ① 桥每次 prompt 多 1 RTT（idle 会话 ~4.5ms，可忽略）；② **终态会话上多 ~600ms 且 run_start_seq 仍为 unknown**（等于白付）；③ 桥 `/state` 的 `run_start_seq` 永远不如核准 |
| 修复面 | ① **最小**：桥 `pre_state` 直接取 `pre_state["run_start_seq"]`（核值），不再依赖 compat 校验 → 但 B2-06 的 503 仍在，需同时修 ①；<br>② **根治**：核 `prompt` 响应 additive 回 `run_start_seq`（`session/execution.py:637-645` 加一字段，`_admit_locked` 内 `int(sess.run_start_seq)`），桥去掉预读；仍需解决 `await send_prompt` 期间的归属 race → 让 `message.user` 事件 data 携带 run 起点（`execution.py:600-608`），事件面自足；<br>③ 契约：`session_state_view` 1.1.0 已含该字段；prompt 响应新增字段属 additive（**s0601 MINOR**） |
| 预估收益 | 桥 prompt：终态会话 593→~45ms（省 ~550ms）；idle 会话省 ~4.5ms；且 `run_start_seq` 由 unknown 变准确 |
| 风险 | 中：②③ 触及 prompt 响应契约（消费方 = 渲染层/主进程）与事件形状；须 s0601 + 契约测试锁定（现有 `test_u0_bridge_run_start_seq.py` 需同步改判据） |
| 可信度 | **高**（live 两侧对照 + 桥日志逐次 WARN + 核帧原文；样本 12+4） |

### B2-08 C2 终止语义：中断路径确实快；「终态不可达」是**投递/观测面**结论，账本上 5/5 有终态

| 字段 | 内容 |
|---|---|
| ID | B2-08 |
| 机制 | 中断后终态**必然落账**（`request_terminal` → `session.terminal` 行），但 per-session live SSE 不一定投递该帧（订阅/投递窗口）。wave1 记录的 32/53、44/53、9/30「no terminal」是**流侧判据**，其账本里 **160/160 个已 prompt 会话都有 terminal 行** |
| 判定类型 | **投影策略**（终态观测/投递策略） |
| 语义依据 | 三源对照（同一批 5 个中断样本）：live SSE 终态 **3/5**（p50 63.44ms）；账本 `session.terminal` **5/5**；`/state=terminal` **5/5**；**账本有但 live 未投递 = 2/5**；live 有但账本无 = **0/5**（无假终态） |
| 策略依据 | wave1 判决口径为流侧（`probe_cell.py:514-531`：只在 14s 窗口内看流帧，未查账本）。§4.14 要求「分叉不得只靠客户端反推，须有第二证据源」——本叶以账本 DB 直读补齐 |
| 代码定位 | 终态落账 `session/execution.py:1024-1042` → `session/event_port.py:242-265`；流投递 `session/router.py:1052-1112 fetch_events/fetch_events_multi`、`http_api.py:472-478 _serve_sse` |
| 证据 | ① `evidence/raw/c2.jsonl`（5 样本 live）+ `c2_ledger.json`（账本直读：`ledger_terminal=5`、`live_terminal=3`、`ledger_but_not_live=2`、`live_but_not_ledger=0`）；② `wave1_ledger.json`（wave1 自身 truth.db 只读副本：`sessions_total=231`、`sessions_prompted=160`、**`prompted_with_terminal=160`**、`prompted_without_terminal=0`、`max_events=64`、`last_type_dist={session.terminal:160, session.created:71}`）；③ wave1 err 日志计数：`EUREKA_SHARD_DOWN=12`、`WinError 10048=36`、`WinError 10053=11`、`Traceback=65`（`wave1_baseline/logs/new-kernel.err.log`） |
| 最小复现 | `--phase c2`（live）+ `probe_c2_ledger.py`（账本直读）；wave1 侧 `probe_wave1_ledger.py <copy of wave1 truth.db>` |
| 影响 | **重大口径更正**：wave1「新核终态到达率低」不能读作「终态机制坏了」。① 账本上终态 100% 落账（160/160）；② 未投递属流/观测面；③ `EUREKA_SHARD_DOWN/10048/10053` 虽真实存在（36/11 次），但**不是终态缺失的成因**（否则账本不会 160/160）。中断快路径本身成立（p50 63ms，wave1 56ms 同量级） |
| 修复面 | ① 观测口径（方法层）：任何"终态不可达"判决必须同时给账本行；② 产品层（若要让 live 投递可靠）：查 per-session durable 流在「订阅晚于事件落账」时的回补/游标语义（`fetch_events` after_seq 默认与 SSE 建连顺序） |
| 预估收益 | 口径更正避免把「观测丢帧」误判成「终止能力缺陷」，也避免按错误方向改终止写路 |
| 风险 | 中：若回补确实是游标 bug，则属真缺陷（本轮 2/5 未投递，样本小，方向明确但比例不可外推） |
| 可信度 | **高**（账本直读为权威第二证据源；wave1 160/160 与 wave2 5/5 两独立实例同向） |

### B2-09 `/api/event?session_id=…&after_seq=-1` 不能当"一次性账本读"（器械假象）

| 字段 | 内容 |
|---|---|
| ID | B2-09 |
| 机制 | 该端点是**长连 SSE 流**（`http_api.py:472-478 _serve_sse`），不是一次性快照。用 `urlopen().read()` 当"读全量事件"会挂到流关闭（实测单次 5.58s），或因流式响应未结束而连接异常（4/5 status=0） |
| 判定类型 | **器械假象** |
| 语义依据 | 端点语义 = SSE（`data:` 帧、`Transfer-Encoding: chunked`）；`_serve_sse` 持续推送直到客户端断开 |
| 策略依据 | `session/http_api.py:472-478`、`router.py:1052-1071` |
| 代码定位 | `modules/模块i_EurekaProkaryon/session/http_api.py:472-478`、`modules/模块i_EurekaProkaryon/session/router.py:1052-1071` |
| 证据 | `evidence/raw/c2_recheck.json`：5 个会话中 4 个 `replay_status=0`（13–16ms 快速失败）、1 个 `status=200, ms=5577` 返回 5 帧。同一 5 会话的账本直读 `c2_ledger.json` = 5/5 有终态 → **若采信 recheck 的 `replay_has_terminal=1/5` 会得出与账本相反的假红** |
| 最小复现 | `probe_c2_recheck.py`（错误用法示范）vs `probe_c2_ledger.py`（正确第二证据源） |
| 影响 | 方法层：审计必须直读账本 DB（或消费 SSE 到明确终止条件），不得把该端点当快照 |
| 修复面 | 文档/探针层（非产品）：对账探针统一用 DB 直读；若需 API 侧快照，应新增带 `limit` 的**一次性**事件读端点（当前无） |
| 预估收益 | 避免"客户端反推"式假红（本叶实际拦下一次：recheck 结果为 1/5，账本为 5/5） |
| 风险 | 低（纯方法层） |
| 可信度 | **高**（同一数据的两种读法并列，账本为准） |

### B2-10 范围边界：分片会话上限 16/片 × 8 片 ≈ 128 root 会话（B2 斜率分析的适用上界）

| 字段 | 内容 |
|---|---|
| ID | B2-10 |
| 机制 | 超过容量后 `POST /session` 返回 409 `EUREKA_SHARD_DOWN / 无空闲执行槽（每分片上限 16，fail-closed）`，`details.wait_ms=5000`；本叶在 N≈128 后实测命中（同轮 direct create 仍 201，故非探针缺陷） |
| 判定类型 | **配置未启用**（容量参数） |
| 语义依据 | 409 原文（`evidence/raw/b4.selfcheck.json` → `b4_adapter_inproc_err`）：`{"code":"EUREKA_SHARD_DOWN","message":"无空闲执行槽（每分片上限 16，fail-closed）","details":{"wait_ms":5000,"eligible":["shard-1","shard-8"..."shard-14"],"capacity_per_shard":16}}` |
| 策略依据 | 容量参数单点（`aep/pool.py` `capacity_per_shard`；本叶只读未见常量位置，标静态待补） |
| 代码定位 | `modules/模块i_EurekaProkaryon/aep/pool.py`（`place()` 容量判定，file:line 未逐行定位 → **标注为待补**） |
| 证据 | `evidence/raw/b4.selfcheck.json`（`b4_adapter_inproc_err`）、`b4e.selfcheck.json`（`pool_before n_current=5 → pool_after=6`，说明自动扩片在进行）、`truth_run1_128sessions.db`（259KB DB 存档） |
| 最小复现 | 循环 `POST /session` 至 128+ 条观察 409 |
| 影响 | B2 斜率只到 N=103；N>128 需先扩片。全量枚举在 N=128 时约 6.0KB/9ms 量级（按斜率外推，**外推值不作实测**） |
| 修复面 | 容量参数（`capacity_per_shard`）与自动扩片策略；非本叶判定范围 |
| 预估收益 | 不适用（范围说明） |
| 风险 | 低 |
| 可信度 | **中**（409 原文实测；`place()` 代码位置与扩片策略未逐行核） |

## 2. 卡片索引

| ID | 主题 | 判定类型 | 可信度 |
|---|---|---|---|
| B2-01 | status 语义归属 | 投影策略 | 高 |
| B2-02 | 枚举斜率/交点 | 投影策略 | 高 |
| B2-03 | `fetch_session_busy` 非定向 | 投影策略 | 高 |
| B2-04 | readmodel 未进读路径 + 长会话成本 | 投影策略 | 高 |
| B2-05 | 桥 create 残差 46ms | UNDECIDABLE | 中 |
| B2-06 | 桥终态读 503 + 600ms | 能力缺失 | 高 |
| B2-07 | C1 run_start_seq 预读 | 投影策略 | 高 |
| B2-08 | C2 终态：账本 100% vs 流 60% | 投影策略 | 高 |
| B2-09 | SSE 端点当快照 = 器械假象 | 器械假象 | 高 |
| B2-10 | 128 会话容量上界 | 配置未启用 | 中 |

## 3. 关键旁证：桥后台轮询（1Hz×3 请求）

`logs/bridge-new/bridge.log` 连续区段（每 ~1.0s 一轮，会话 `ses_dtwusd…`）：

```
20:31:41,461 GET /session/{sid}/message           200
20:31:41,463 GET /api/session/{sid}/message       404   ← 兼容探测恒定 404
20:31:41,473 GET /session/status                  200
20:31:42,491 …（下一轮，间隔 ~1.03s）
```

同段还有 7 条 per-session `/api/event?session_id=…&after_seq=0` 重新订阅。这些后台请求与 B2-05 的桥 create 残差同一窗口，属**未排除的相关候选**（本叶未做开关对照，故 B2-05 仍标 UNDECIDABLE）。

## 4. 通道 A/B 与器械自检映射

| case | 结果 | 关键自检字段 |
|---|---|---|
| `b2-smoke` | PASS | `new_healthz_pid_ok=true`、`new_healthz_shards=1`、old/bridge 均 200 |
| `b2-b1-semantics` | PASS | `b1_new_count=3`、`b1_new_idle_typed=3`、`b1_old_count=0`、`b1_busy_sets_equal=true`；RED 3/3 成立 |
| `b2-enum-slope` | PASS | 真实条数 4/13/53/103；斜率 47.0B / 0.0674ms；定向 1.739ms |
| `b2-c1-runstart` | PASS | 核 `/state` 12/12 有 `run_start_seq`；桥 12/12 `null`；Δprompt +551.3ms |
| `b2-c1b-preflight-cost` | PASS | idle 6.82ms → terminal 610.41ms（+603.6ms）；桥 4/4 503 |
| `b2-b4-hop` / `b4-fresh` / `b4b` / `b4d` / `b4e` / `b4f` | PASS / **FAIL(假设被反证)** | 见 B2-05；`b4f` 的 `red_all=false` = 反事实未成立（HSG 假设作废） |
| `b2-c2-interrupt` | PASS | 5 样本 live 3/5 |
| `b2-b3-offline` | PASS | 2000 事件；scan 23–27ms/770,600B；replay 29–31ms/176,000B；rm 0.10–0.16ms/15,264B；catch_up 3617ms |
| `b2-b3b-rebuild` | PASS | rebuild_all 241.5/304.6ms（批事务） |
| `b2-c2-recheck` | PASS（**结论作废**，见 B2-09） | 4/5 status=0 暴露器械假象 |
| `b2-c2-ledger` | PASS | 账本 5/5 terminal |
| `b2-wave1-ledger` | PASS | wave1 账本 160/160 prompted 有 terminal |
| `b2-c2b-paths` | **BLOCKED(resource)** | `avail_mb_min=6011.4 < 6144`（外部 tsgo 占 5GB）；不得当产品红/绿 |

## 5. 未闭合 / 不可判定（显式列出）

1. **B2-05 剩余 ~46ms**：无桥内分段计时，`UNDECIDABLE`。缺：桥进程内 `_handle_create_session` 各步时间戳，或桥侧 profile。
2. **B2-10**：`place()` 容量判定与自动扩片策略未逐行核，`file:line` 待补。
3. **`c2b`**：因外部资源 BLOCKED 未完成；同一问题已由 `c2` + `c2_ledger` 覆盖，但"按 abort 时机分路径"的细分（0.3s / 1.2s / 2.5s）未取得。
4. **live 未投递 2/5 的根因**（游标/订阅时序/丢帧）：本叶只证"账本有、流没投"，未定位投递层代码路径。
5. 桥建会话残差与本叶观察到的 **1Hz×3 后台轮询** 的因果关系未做开关对照。

## 6. 复跑命令（要点）

```powershell
# 1) 隔离实例（rig.py 为 wave1 字节同源副本，BASE 指向本叶目录 → 独立 DB/日志/bin）
python <leaf_b2>\rig\rig.py start-old --port 4101
python <leaf_b2>\rig\rig.py start-new --port 23401
python <leaf_b2>\rig\rig.py start-bridge-new --port 8781 --kernel-port 23401

# 2) 每个 phase 一律经 F40 唯一入口
python test_reports\_harness\test_entry_adapter.py `
  --script <leaf_b2>\evidence\probe\probe_live.py `
  --script-arg --phase --script-arg b2 `
  --script-arg --out --script-arg <leaf_b2>\evidence\raw\b2 `
  --case-id b2-enum-slope --evidence-dir <leaf_b2>\evidence\adapter\b2-b2 `
  --case-timeout-s 115 --whole-timeout-s 120

# 3) 静态 import 扫描（readmodel 未进读路径）
python -c "import os,re;root=r'modules\模块i_EurekaProkaryon';[print(os.path.join(d,f),m.group(0)) for d,_,fs in os.walk(root) for f in fs if f.endswith('.py') for m in re.finditer(r'^\s*(from|import)\s+.*readmodel.*$', open(os.path.join(d,f),encoding='utf-8').read(), re.M)]"
```

## 7. 交付清单

| 文件 | 说明 |
|---|---|
| `FINDINGS_B2.md` | 本文件 |
| `findings_b2.json` | 机器可读镜像（同字段） |
| `cleanup_b2.json` | 端口/PID 前后对照 + `forbidden_touched=false` |
| `evidence/adapter/**` | 每 case 适配器九件证据（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans） |
| `evidence/raw/**` | 原始采样（`b1/b2/c1/c1b/b4*/c2/c2_ledger/c2_recheck/b3_offline/b3b_rebuild/wave1_ledger`）+ 自检/红先证 + `truth_run1_128sessions.db` + `wave1_db/` |
| `evidence/probe/**` | 探针源码（`probe_live.py`、`probe_b3_offline.py`、`probe_b3b_rebuild.py`、`probe_c2_recheck.py`、`probe_c2_ledger.py`、`probe_wave1_ledger.py`） |
| `logs/**` | 旧核/新核/桥日志（bridge.log 含 B2-06/B2-07 的逐次时间戳） |
