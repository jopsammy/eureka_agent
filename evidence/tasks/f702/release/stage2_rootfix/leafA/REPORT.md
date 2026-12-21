# BP-1（P0）prokaryon 核读面回落持久层 —— 叶 A 报告

- 任务：F702 S2 root-fix · leaf A
- 边界遵守：只改 `modules/模块i_EurekaProkaryon/session/router.py` + 新增 `session/test_f702_rootfix_durable_read.py`
- 改前备份：`C:\Users\jopsa\AppData\Local\Temp\opencode\stage2\leafA\router.py.f702bak`（已生成，未回写仓库）
- 未起 dev 栈 / 未触碰共享核 / 桥 / live 实例；未打印或落盘任何密钥

## 一、改动文件:行 + 一句话

### `modules/模块i_EurekaProkaryon/session/router.py`

| 位置 | 改动（一句话） |
|---|---|
| `:1097-1106` `state()` | meta 缺失（核重启 / shard 淘汰）时回落 `_durable_state_frame`；**不调 `_recover`**（读路径不写终态）；`EUREKA_ROUTER_READMODEL=0` 保持旧 `_meta_of` 路径。 |
| `:1243-1257` `_durable_created_event()`（新增） | 以 `port.fetch_events(session_id, after_seq=-1, limit=1)` 判首事件是否 `session.created`（账本为权威；异常按“不存在”返回 None，不反噬）。 |
| `:1258-1259` `_durable_created()`（新增） | 上述判定布尔化（任务约定 helper）。 |
| `:1261-1305` `_meta_for_read()`（新增） | 读路径 meta：内存（含 `discover_shard_sessions()`）优先；缺失时按账本 `session.created` + `readmodel_state` 合成**只读** `SessionMeta`（`shard_id=""` / `recovered_from="durable"`）；无 durable 事实 → None。 |
| `:1307-1386` `_durable_state_frame()`（新增） | 优先 `readmodel_state()` 映射为与 `SessionMeta.frame()` 同形 dict（17 键）；rm_* 无列字段显式 null（`fencing_token=1`、executor/active_message/terminal_txn 等）；readmodel 不可用则按账本事件构造最小 frame；无 durable 事实 → 抛 `EUREKA_SESSION_NOT_FOUND`（保持 404）。title/parentID/metadata 由出生事实补齐。**不写终态**。 |
| `:1389-1405` `messages()` | meta 缺失不再直接 404：无 durable 事实才 404；有则直接 `_replay_messages`（readmodel 优先 / 原始重放兜底）。meta 存在路径逐字不变（shard 优先，404 → replay）。 |
| `:1513-1524` `list_sessions()` | 保留签名/参数校验/`discover_shard_sessions()`；新增先调既有 `_readmodel_list_sessions(cursor, limit, state_filter, 0)`（全量 durable），非 None 直接返回；None（readmodel 关闭/不可用）才走原内存路径（逐字保留）。`list_sessions_start` 未改。 |

### `modules/模块i_EurekaProkaryon/session/test_f702_rootfix_durable_read.py`（新增，5 例）

真 sqlite `rm_*`（`ReadModelProjector.apply_many` 投 `session.created` + `message.user`）+ 清空 `svc._meta` + `_readmodel_catch_up` 定格：

1. `list_sessions` 内存清空后仍从 `rm_*` 列 durable 会话，created DESC 排序 + 两页无重叠/无空洞；
2. `state(unknown)` 仍 404（`EUREKA_SESSION_NOT_FOUND` / status 404）；
3. `state(durable_only)` 返回 frame（17 键齐全、title 来自出生事实），且 `request_terminal` 零调用（不写终态）、不重建内存 meta；
4. `messages(durable_only)` 返回历史（nonce 文本可见）；`messages(unknown)` 仍 404；
5. `EUREKA_ROUTER_READMODEL=0`：list/state/messages 回旧内存路径（durable 不参与）。

## 二、红先证

### RED（实现前，仅 4 例测试文件）

命令：

```
$env:PYTHONUTF8=1; python -m pytest "D:\eureka_agent\modules\模块i_EurekaProkaryon\session\test_f702_rootfix_durable_read.py" -q
```

输出（片段）：

```
F.FF                                                                     [100%]
...
>           assert len(page1["sessions"]) == 2, page1
E           AssertionError: {'next_cursor': None, 'sessions': []}
E           assert 0 == 2
FAILED ...::test_list_sessions_lists_durable_after_meta_cleared
...
modules\模块i_EurekaProkaryon\session\router.py:1098: in state
    meta = self._meta_of(session_id)
>           raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
FAILED ...::test_state_durable_only_returns_frame_without_terminal_write
FAILED ...::test_messages_durable_only_and_unknown_404
3 failed, 1 passed in 0.82s
```

（第 4 例 `test_state_unknown_still_404` 修复前即绿——404 语义本就存在；RED 靶点为 list / state-durable / messages-durable。）

### GREEN（实现后，最终 5 例）

```
$env:PYTHONUTF8=1; python -m pytest "D:\eureka_agent\modules\模块i_EurekaProkaryon\session\test_f702_rootfix_durable_read.py" -q
.....                                                                    [100%]
5 passed in 0.45s
```

> 过程中修正一例自造断言偏差：`seq=0` 曾因 `int(view.get("seq") or -1)` 被压成 `-1`，已改为显式 `isinstance(int)` 判定（GREEN 前）；另 readmodel 臂 title 原为 None，已改为从账本出生事实补齐（rm_session 无 title 列）。

## 三、回归

| 文件 | 结果 |
|---|---|
| `session/test_r3_list_start_wiring.py`（指定回归） | `19 passed in 3.14s` |
| `session/test_f702_yellow_kernel_semantics.py` + `test_router_lease_healthz.py` + `test_terminal_route.py` + `test_tx4_scope_wire.py` | `24 passed in 5.46s` |
| `session/test_tx7_consumer_contract.py` + `test_compat_opencode.py` | `20 passed in 0.96s` |

## 四、实际观察：`_meta` 清空后 `/session` 行为

- 修复前（RED）：`list_sessions` 返回 `{"sessions": [], "next_cursor": None}`——durable 会话在重启/淘汰后完全不可见；`state` / `messages` 对 durable-only 会话直接 `EUREKA_SESSION_NOT_FOUND`（404）。
- 修复后（GREEN）：同一条件下 `list_sessions` 从 `rm_*` 列出全部 durable 会话（created DESC / 分页正确），`state` 返回 idle/busy/terminal 正确 frame（title/parentID 来自 `session.created`），`messages` 经 readmodel 返回历史文本；读路径不写终态、不回填内存 meta。
- 未测真实例（按任务边界由中层统一验收）；本结论来自真 sqlite `rm_*` + 真实 `ReadModelQuery` 接线层。

## 五、未闭合 / 风险

1. **`catch_up()` 成本**：plain `/session` 现每轮（50ms 节流）触发 readmodel `catch_up()` 遍历账本；大账本下首屏延迟上升（增量水位优化留后续，变更档已登记残差）。
2. **state frame 字段来源**：`fencing_token` 固定 1、`executor_shard_id/pid`、`active_message_id`、`terminal_transaction_id`、`terminal_accepted_at`、`run_start_seq` 在读模型/durable 读路径均无投影列 → 显式 null/默认值（不臆造）。若消费方依赖 lease 面字段，需后续把 lease 只读面注入 readmodel（当前不在本叶范围）。
3. **durable-only 的 messages 顺序/形状**：走 readmodel `list_messages` 时分页游标为 `int seq`（与旧原始重放字符串 `next_cursor` 不同形），且 part 形状为 rm_part 投影（与 `_replay_messages` 原始重放节点形状略异）——既有 `_replay_messages` 本就是 readmodel 优先，本次仅把该已有行为扩到 meta 缺失分支，未新增形状差异。
4. **`list_sessions` 行字段**：readmodel 行经 `_readmodel_list_sessions` 只用内存行补齐 title/parentID/metadata/run_start_seq；durable-only 会话无内存行 → 这些键缺失（既有 `list_sessions_start` 同样行为）。若 GUI 首屏依赖 title，需后续在读模型查询补列或由 ledger 出生事实补齐（未在本叶扩面）。
5. **读路径边界**：`_meta_for_read` 为只读合成，`shard_id=""`；state/messages 显式识别 `recovered_from=="durable"` 走 durable 支路，避免 `_shard_dead` → `_recover` 的写终态副作用。`list_sessions` 不做此类合成（纯查询）。
6. **环境开关**：`EUREKA_ROUTER_READMODEL=0` 时三条读路径均回旧内存语义（含 durable-only 404），已由第 5 例钉死。
7. **未做**：`execution.py` shard 侧 `list_sessions`（:2383）仍只列内存——本叶按边界未改；north-star 的 shard 侧枚举缺口仍由后续面（中层排期）承接。
