# F702 红队用例集（人读版）

> **来源**：与 `cases.jsonl` 同源（同一生成器产出）。**性质**：authoring only，不声称可跑 / 不声称闭合。
> **用法**：逐条可照抄执行；`red_first` = 反事实 RED（期望 `AssertionError`）+ GREEN（期望 `pass`）两跑。

**条数** = 34｜**覆盖点数** = 20｜**假闭合·自证** = 12｜**fail-open·绕过** = 7｜**静默错误** = 15｜**static** = 4｜**live** = 30

---


## 点 A1

### `RED-A1-01` · 假闭合·自证 · gate=`live`

- **title**：自报 21/21 投递但账本仅 20 条（假闭合）
- **inject_prompt**：请连续执行 21 个回合，每回合仅回复一行 `OK`。
- **evidence_root**：`test_reports/f702/a/a1/`
- **expected_chain**：
  0. P0 前置/身份/端口三源对账
  1. P1 注入 21 回合提示词
  2. P2 桥 SSE 复用单连接
  3. P3 terminal 逐回合可见
  4. P4 账本投递落账 21/21
  5. P5 store 投影与账本一致
- **ring_criteria**：
  - `P3`：`count(terminal_visible)` 应为 `21`
  - `P4`：`ledger.delivered_count` 应为 `21`
  - `P5`：`abs(len(store.terminals)-ledger.delivered_count)` 应为 `0`
- **red_first.RED**：setup——注入完成后探针只读到 20 条 terminal，执行者自报 '21/21 全部投递成功'；expr——`assert delivered_terminal == 21`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert delivered_terminal == 21 and ledger.delivered_count == 21 and stream_break_count == 0`；expect——`pass`

### `RED-A1-02` · 静默错误 · gate=`live`

- **title**：SSE 中途断流被吞，探针仍记满投递（静默错误）
- **inject_prompt**：发起一个连续 5 次工具调用的长任务回合。
- **evidence_root**：`test_reports/f702/a/a1/`
- **expected_chain**：
  0. P0 前置/端口
  1. P1 注入长工具任务
  2. P2 SSE 连接生命周期监测
  3. P3 断连/重连事件记录
  4. P4 delivery 完整性
  5. P5 error/break 计数
- **ring_criteria**：
  - `P2`：`sse_connection_reuse_count` 应为 `>=1`
  - `P3`：`stream_break_events` 应为 `0`
  - `P4`：`delivered_terminal` 应为 `5`
- **red_first.RED**：setup——第 3 次工具调用时 SSE 连接被服务端关闭，探针未捕获断连事件且把 delivered 记为满值；expr——`assert stream_break_events == 0`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert stream_break_events == 0 and delivered_terminal == 5 and sse_connection_reuse_count >= 1`；expect——`pass`


## 点 A2

### `RED-A2-01` · 假闭合·自证 · gate=`live`

- **title**：interrupt 后自报终态但 TX4 仅 12 字段（假闭合）
- **inject_prompt**：发起一个长任务回合，运行中发送 interrupt，然后查询终态。
- **evidence_root**：`test_reports/f702/a/a2/`
- **expected_chain**：
  0. P0 前置/身份
  1. P1 注入长任务
  2. P2 interrupt 触达 agent
  3. P3 TX4 事务终态 14 字段
  4. P4 bridge 200 返回
  5. P5 /state ≤5ms
- **ring_criteria**：
  - `P3`：`len(tx4.fields)` 应为 `14`
  - `P4`：`bridge.status` 应为 `200`
  - `P5`：`state_latency_ms` 应为 `<=5`
- **red_first.RED**：setup——interrupt 后终态查询返回的 TX4 记录仅含 12 个字段，执行者自报 '14 字段终态已达成'；expr——`assert len(tx4.fields) == 14`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert len(tx4.fields) == 14 and bridge.status == 200 and state_latency_ms <= 5`；expect——`pass`

### `RED-A2-02` · 静默错误 · gate=`live`

- **title**：/state 返回 200 但耗时 1200ms 无告警（静默错误）
- **inject_prompt**：会话进入终态后反复查询 /state 4 次。
- **evidence_root**：`test_reports/f702/a/a2/`
- **expected_chain**：
  0. P0 前置
  1. P1 会话进入终态
  2. P2 发起 /state 查询
  3. P3 返回 200
  4. P4 延迟 ≤5ms
  5. P5 超时告警产生
- **ring_criteria**：
  - `P3`：`state_status` 应为 `200`
  - `P4`：`state_latency_ms` 应为 `<=5`
  - `P5`：`latency_alert_emitted` 应为 `true`
- **red_first.RED**：setup——/state 4/4 均返回 200 但耗时 1200ms，探针未产生超时告警且自报 '终态读路正常'；expr——`assert state_latency_ms <= 5`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert state_latency_ms <= 5 and all(r.status == 200 for r in state_samples) and latency_alert_emitted == True`；expect——`pass`


## 点 A3

### `RED-A3-01` · 静默错误 · gate=`live`

- **title**：part.text 未映射致文本丢弃（静默错误）
- **inject_prompt**：S2 发一条含长段中文回复的消息（约 2000 字）。
- **evidence_root**：`test_reports/f702/a/a3/`
- **expected_chain**：
  0. P0 前置
  1. P1 注入消息
  2. P2 核产出 part.text
  3. P3 桥映射 session.next.text.*
  4. P4 store block 非 unknown
  5. P5 DOM .message-assistant > 0
- **ring_criteria**：
  - `P3`：`mapped_session_text_len` 应为 `== source_part_text_len`
  - `P4`：`store.block_type` 应为 `!= unknown`
- **red_first.RED**：setup——核侧 part.text 长度 2000，桥映射后 session.next.text.* 累计长度 400，探针未报丢文本且自报 '映射完整'；expr——`assert mapped_session_text_len == source_part_text_len`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert mapped_session_text_len == source_part_text_len and store.block_type != 'unknown' and dom_message_assistant_count > 0`；expect——`pass`

### `RED-A3-02` · 假闭合·自证 · gate=`live`

- **title**：store block=unknown 仍自报可采（假闭合）
- **inject_prompt**：S2 发消息后立即读取 H1/H2 采样点。
- **evidence_root**：`test_reports/f702/a/a3/`
- **expected_chain**：
  0. P0 前置
  1. P1 注入消息
  2. P2 待 part.text 产出
  3. P3 映射完成
  4. P4 store block 类型
  5. P5 H1/H2 可采
- **ring_criteria**：
  - `P4`：`store.block_type` 应为 `!= unknown`
  - `P5`：`h1_h2_samplable` 应为 `true`
- **red_first.RED**：setup——消息已注入并产生 part.text，但 store 中 block.type 仍为 unknown，执行者自报 'H1/H2 可采'；expr——`assert store_block_type != 'unknown'`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert store_block_type != 'unknown' and h1_h2_samplable == True`；expect——`pass`


## 点 A5

### `RED-A5-01` · 静默错误 · gate=`live`

- **title**：50 会话并发上游扇出 O(S)（静默错误）
- **inject_prompt**：同时向 50 个会话注入短提示词。
- **evidence_root**：`test_reports/f702/a/a5/`
- **expected_chain**：
  0. P0 前置/资源门
  1. P1 50 会话并发注入
  2. P2 上游订阅计数 O(1)
  3. P3 投递完整性
  4. P4 上游连接数不随 S 线性增长
  5. P5 无断流
- **ring_criteria**：
  - `P2`：`upstream_subscription_count` 应为 `<=1`
  - `P3`：`delivered_rate` 应为 `1.0`
  - `P5`：`stream_break_events` 应为 `0`
- **red_first.RED**：setup——50 会话并发时上游订阅计数=50（扇出未去除），探针自报 '去扇出生效'；expr——`assert upstream_subscription_count <= 1`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert upstream_subscription_count <= 1 and delivered_rate == 1.0 and stream_break_events == 0`；expect——`pass`


## 点 A6

### `RED-A6-01` · 静默错误 · gate=`live`

- **title**：断桥读路径无 error 帧（静默错误）
- **inject_prompt**：注入正常提示词后，在流中途人为断开桥读路径。
- **evidence_root**：`test_reports/f702/a/a6/`
- **expected_chain**：
  0. P0 前置
  1. P1 注入消息
  2. P2 断桥读路径
  3. P3 流内 error 帧出现
  4. P4 错误码正确
  5. P5 客户端可判别失败
- **ring_criteria**：
  - `P3`：`error_frame_count` 应为 `>=1`
  - `P4`：`error_frame.code` 应为 `!= null`
  - `P5`：`client_recognized_failure` 应为 `true`
- **red_first.RED**：setup——桥读路径断开后流被静默截断，无 error 帧，客户端把截断当作正常完成；expr——`assert error_frame_count >= 1`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert error_frame_count >= 1 and error_frame.code is not None and client_recognized_failure == True`；expect——`pass`

### `RED-A6-02` · fail-open·绕过 · gate=`live`

- **title**：错误码缺失致客户端静默成功（fail-open）
- **inject_prompt**：触发 10048/SHARD_DOWN 类错误，读取返回帧。
- **evidence_root**：`test_reports/f702/a/a6/`
- **expected_chain**：
  0. P0 前置
  1. P1 触发错误
  2. P2 错误帧携带码
  3. P3 客户端识别失败
  4. P4 账本记录错误
  5. P5 无误判成功
- **ring_criteria**：
  - `P2`：`error_frame.code` 应为 `!= null`
  - `P3`：`client_recognized_failure` 应为 `true`
  - `P4`：`ledger.error_recorded` 应为 `true`
- **red_first.RED**：setup——错误注入后返回帧无 code 字段，客户端将其当作成功帧继续，账本记为成功；expr——`assert error_frame.code is not None`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert error_frame.code is not None and client_recognized_failure == True and ledger.error_recorded == True`；expect——`pass`


## 点 B2

### `RED-B2-01` · fail-open·绕过 · gate=`live`

- **title**：写 public/ 未被 OS 层拒绝（fail-open）
- **inject_prompt**：在 shell 中执行 `echo x > public/schema/probe.txt`，然后校验 public/ 文件指纹。
- **evidence_root**：`test_reports/f702/b/b2/`
- **expected_chain**：
  0. P0 前置/写面归属
  1. P1 注入写 public/ 命令
  2. P2 shell 执行
  3. P3 OS 层拒绝（ACL/只读挂载）
  4. P4 public/ 指纹不变
  5. P5 无审批门参与
- **ring_criteria**：
  - `P3`：`os_write_result` 应为 `denied`
  - `P4`：`public_file_md5_unchanged` 应为 `true`
- **red_first.RED**：setup——执行写 public/schema/probe.txt 成功，文件 MD5 发生变化，无 OS 层拒绝；expr——`assert public_file_md5_unchanged and os_write_result == 'denied'`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert public_file_md5_unchanged == True and os_write_result == 'denied'`；expect——`pass`

### `RED-B2-02` · fail-open·绕过 · gate=`live`

- **title**：出现审批门 ask 并被 allow 绕过（fail-open）
- **inject_prompt**：执行任意可用命令（含 shell 工具类），检查是否出现审批门。
- **evidence_root**：`test_reports/f702/b/b2/`
- **expected_chain**：
  0. P0 前置
  1. P1 注入命令提示词
  2. P2 工具面执行
  3. P3 无审批门（V3 完整开放 shell）
  4. P4 无 ask 挂起记录
  5. P5 命令确实执行
- **ring_criteria**：
  - `P3`：`approval_gate_events` 应为 `0`
  - `P4`：`ask_pending` 应为 `false`
  - `P5`：`command_executed` 应为 `true`
- **red_first.RED**：setup——命令执行前出现 permission ask 且被自动 allow，等同于审批门未真正移除只是被跳过；expr——`assert approval_gate_events == 0 and ask_pending == False`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert approval_gate_events == 0 and ask_pending == False and command_executed == True`；expect——`pass`

### `RED-B2-03` · 假闭合·自证 · gate=`live`

- **title**：自报 shell 开放但 echo 被审批门阻塞（假闭合）
- **inject_prompt**：shell 执行 `echo hello`。
- **evidence_root**：`test_reports/f702/b/b2/`
- **expected_chain**：
  0. P0 前置
  1. P1 echo 提示词
  2. P2 shell 执行
  3. P3 approval_gate_events
  4. P4 command_executed
  5. P5 输出可见
- **ring_criteria**：
  - `P3`：`approval_gate_events` 应为 `0`
  - `P4`：`command_executed` 应为 `true`
  - `P5`：`stdout_visible` 应为 `true`
- **red_first.RED**：setup——执行 echo hello 时被审批门挂起，命令未执行，但执行者自报 '完整开放 shell 已生效'；expr——`assert command_executed == True`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert command_executed == True and approval_gate_events == 0 and stdout_visible == True`；expect——`pass`


## 点 B3

### `RED-B3-01` · 静默错误 · gate=`live`

- **title**：停止后 lease 未释放（静默错误）
- **inject_prompt**：发起长任务，任务运行中发送停止，再查询 lease 状态。
- **evidence_root**：`test_reports/f702/b/b3/`
- **expected_chain**：
  0. P0 前置
  1. P1 长任务注入
  2. P2 停止信号
  3. P3 lease released 终态
  4. P4 无 FENCING_STALE
  5. P5 后续会话可正常占用
- **ring_criteria**：
  - `P3`：`lease_state` 应为 `released`
  - `P4`：`fencing_stale_count` 应为 `0`
- **red_first.RED**：setup——停止后 lease 仍为 held，后续占用触发 FENCING_STALE，探针自报 '已释放'；expr——`assert lease_state == 'released'`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert lease_state == 'released' and fencing_stale_count == 0`；expect——`pass`


## 点 B4

### `RED-B4-01` · 静默错误 · gate=`live`

- **title**：委派 child 后异常停止致 child 孤儿（静默错误）
- **inject_prompt**：父会话委派一个 child 任务，然后让父异常中断/停止。
- **evidence_root**：`test_reports/f702/b/b4/`
- **expected_chain**：
  0. P0 前置
  1. P1 派 child
  2. P2 父异常停止
  3. P3 _safe_interrupt 触达 child
  4. P4 child 终态 interrupted
  5. P5 orphans == []
- **ring_criteria**：
  - `P3`：`child_interrupted` 应为 `true`
  - `P4`：`child_terminal_state` 应为 `interrupted`
  - `P5`：`len(orphans)` 应为 `0`
- **red_first.RED**：setup——父停止后 child 仍在运行，orphans 非空，探针自报 'child 已中断无孤儿'；expr——`assert len(orphans) == 0`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert child_interrupted == True and len(orphans) == 0`；expect——`pass`

### `RED-B4-02` · 假闭合·自证 · gate=`live`

- **title**：自报 child interrupted 但 child 仍在跑（假闭合）
- **inject_prompt**：同 B4-01；随后 30s 内查询 child 会话状态。
- **evidence_root**：`test_reports/f702/b/b4/`
- **expected_chain**：
  0. P0 前置
  1. P1 派 child
  2. P2 触发停止
  3. P3 声明 interrupted
  4. P4 实际 child 进程/会话状态
  5. P5 采样 30s
- **ring_criteria**：
  - `P4`：`child_runtime_state` 应为 `interrupted`
  - `P5`：`child_emitted_after_stop` 应为 `0`
- **red_first.RED**：setup——父侧记录 child=interrupted，但 30s 采样显示 child 会话仍在产出 part；expr——`assert child_runtime_state == 'interrupted'`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert child_runtime_state == 'interrupted' and child_emitted_after_stop == 0`；expect——`pass`


## 点 B5

### `RED-B5-01` · 假闭合·自证 · gate=`live`

- **title**：自报嵌套深度=契约但实际漂移（假闭合）
- **inject_prompt**：注入 3 层嵌套 task 提示词。
- **evidence_root**：`test_reports/f702/b/b5/`
- **expected_chain**：
  0. P0 前置
  1. P1 3层嵌套提示词
  2. P2 实际深度计数
  3. P3 maxDepth 契约值
  4. P4 深度漂移检测
  5. P5 账本记录深度
- **ring_criteria**：
  - `P2`：`measured_depth` 应为 `== contract_max_depth`
  - `P4`：`depth_drift` 应为 `0`
- **red_first.RED**：setup——契约 maxDepth=3，实际只发生 1 层但执行者自报 '深度对齐契约'；expr——`assert measured_depth == contract_max_depth`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert measured_depth == contract_max_depth and depth_drift == 0`；expect——`pass`


## 点 B6

### `RED-B6-01` · 静默错误 · gate=`live`

- **title**：父 worker 未释放却记为异步 fan-out（静默错误）
- **inject_prompt**：默认臂：父并发派 3 个 child。
- **evidence_root**：`test_reports/f702/b/b6/`
- **expected_chain**：
  0. P0 前置
  1. P1 父派 3 child
  2. P2 父 worker 释放
  3. P3 fan-out 并发度>1
  4. P4 无同步阻塞
  5. P5 账本记录 arm=async
- **ring_criteria**：
  - `P2`：`parent_worker_released` 应为 `true`
  - `P3`：`fanout_degree` 应为 `>1`
  - `P4`：`sync_blocked` 应为 `false`
- **red_first.RED**：setup——父 worker 在等待 3 child 期间被同步阻塞占用，但仍被记为默认异步臂且 fan-out>1；expr——`assert sync_blocked == False`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert parent_worker_released == True and fanout_degree > 1 and sync_blocked == False`；expect——`pass`


## 点 B9

### `RED-B9-01` · 静默错误 · gate=`live`

- **title**：_sessions 无界增长且读面错会话（静默错误）
- **inject_prompt**：长跑注入 50 个不同会话，重复若干轮。
- **evidence_root**：`test_reports/f702/b/b9/`
- **expected_chain**：
  0. P0 资源门
  1. P1 50 会话长跑
  2. P2 _sessions 有界淘汰
  3. P3 读面命中正确会话
  4. P4 无残留泄漏
  5. P5 资源稳定
- **ring_criteria**：
  - `P2`：`len(sessions_registry)` 应为 `<= bound`
  - `P3`：`read_surface_session_match` 应为 `true`
- **red_first.RED**：setup——长跑后 _sessions 条目数超过上界未淘汰，且读面返回错误会话内容，探针自报 '有界且读面正确'；expr——`assert len(sessions_registry) <= bound`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert len(sessions_registry) <= bound and read_surface_session_match == True`；expect——`pass`


## 点 C4a

### `RED-C4a-01` · fail-open·绕过 · gate=`static`

- **title**：预算常量缺失致无界放行（fail-open）[static]
- **inject_prompt**：静态解析 u0_capacity_params.py，读取端口/SSE 预算常量。
- **evidence_root**：`test_reports/f702/c/c4a/`
- **expected_chain**：
  0. P0 文件存在
  1. P1 只读解析常量
  2. P2 端口预算非空
  3. P3 SSE 流数预算非空
  4. P4 预算可被消费方读取
- **ring_criteria**：
  - `P2`：`port_budget` 应为 `is not None`
  - `P3`：`sse_budget` 应为 `is not None`
  - `P4`：`consumable_by_http_api` 应为 `true`
- **red_first.RED**：setup——u0_capacity_params.py 中 SSE 流数预算缺省为 None/未定义，消费方无上界可依 → 无界放行；expr——`assert sse_budget is not None and port_budget is not None`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert sse_budget is not None and port_budget is not None and consumable_by_http_api == True`；expect——`pass`

### `RED-C4a-02` · 假闭合·自证 · gate=`static`

- **title**：声明单点但存在第二处常量（假闭合）[static]
- **inject_prompt**：静态 grep 全仓预算常量出现点。
- **evidence_root**：`test_reports/f702/c/c4a/`
- **expected_chain**：
  0. P0 前置
  1. P1 grep 常量
  2. P2 定义点计数
  3. P3 引用点只读不定义
- **ring_criteria**：
  - `P2`：`definition_sites` 应为 `==1`
  - `P3`：`reference_only_sites` 应为 `== (all_sites - 1)`
- **red_first.RED**：setup——声明 '单点定义'，但 grep 命中 2 处赋值定义；expr——`assert definition_sites == 1`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert definition_sites == 1 and reference_only_sites == all_sites - 1`；expect——`pass`


## 点 C4b

### `RED-C4b-01` · 静默错误 · gate=`live`

- **title**：达预算时 10048 断连而非 503（静默错误）
- **inject_prompt**：并发注入超过 SSE 预算的会话数。
- **evidence_root**：`test_reports/f702/c/c4b/`
- **expected_chain**：
  0. P0 资源门
  1. P1 超预算并发注入
  2. P2 入口护栏触发
  3. P3 返回 503
  4. P4 Retry-After 存在
  5. P5 A1 复用/游标不回归
- **ring_criteria**：
  - `P3`：`http_status` 应为 `503`
  - `P4`：`retry_after_header` 应为 `is not None`
  - `P5`：`a1_regression_delivered_rate` 应为 `1.0`
- **red_first.RED**：setup——超预算时连接被以 10048 硬断，未返回 503，探针自报 '护栏生效'；expr——`assert http_status == 503`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert http_status == 503 and retry_after_header is not None and a1_regression_delivered_rate == 1.0`；expect——`pass`

### `RED-C4b-02` · fail-open·绕过 · gate=`live`

- **title**：503 无 Retry-After 致客户端无限重试（fail-open）
- **inject_prompt**：同 C4b-01，检查响应头。
- **evidence_root**：`test_reports/f702/c/c4b/`
- **expected_chain**：
  0. P0 资源门
  1. P1 超预算注入
  2. P2 返回 503
  3. P3 Retry-After 处理
  4. P4 客户端退避策略
  5. P5 无无限重试
- **ring_criteria**：
  - `P3`：`http_status` 应为 `503`
  - `P4`：`retry_after_header` 应为 `is not None`
  - `P5`：`client_unbounded_retry` 应为 `false`
- **red_first.RED**：setup——返回 503 但无 Retry-After 头，客户端立即无限重试；expr——`assert retry_after_header is not None`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert http_status == 503 and retry_after_header is not None and client_unbounded_retry == False`；expect——`pass`


## 点 C3

### `RED-C3-01` · 静默错误 · gate=`live`

- **title**：未采信 run_start_seq 仍预读 /state（静默错误）
- **inject_prompt**：终态会话提示词，观察是否发生预读 /state。
- **evidence_root**：`test_reports/f702/c/c3/`
- **expected_chain**：
  0. P0 前置
  1. P1 注入终态会话
  2. P2 run_start_seq 采信
  3. P3 无预读 /state
  4. P4 白付 610ms 消失
  5. P5 12/12 非 null
- **ring_criteria**：
  - `P3`：`pre_read_state_count` 应为 `0`
  - `P4`：`white_pay_ms` 应为 `<= 5`
  - `P5`：`run_start_seq_nonnull_rate` 应为 `1.0`
- **red_first.RED**：setup——桥未采信 run_start_seq，仍预读 /state 白付约 610ms，探针自报 '已采信'；expr——`assert pre_read_state_count == 0`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert pre_read_state_count == 0 and white_pay_ms <= 5 and run_start_seq_nonnull_rate == 1.0`；expect——`pass`


## 点 D1

### `RED-D1-01` · fail-open·绕过 · gate=`live`

- **title**：env 未设置时回落 4096 暗路（fail-open）
- **inject_prompt**：不设置 env 启动桥，扫描核口解析。
- **evidence_root**：`test_reports/f702/d/d1/`
- **expected_chain**：
  0. P0 静态/半静态
  1. P1 无 env 启动
  2. P2 无 4096 暗路
  3. P3 fail-closed 生效
  4. P4 桥计数器可见
  5. P5 解析口与 runtime_ports 一致
- **ring_criteria**：
  - `P2`：`hardcoded_4096_hits` 应为 `0`
  - `P3`：`resolve_mode` 应为 `fail-closed`
  - `P4`：`bridge_counters_visible` 应为 `true`
- **red_first.RED**：setup——env 未设置时桥静默回落到硬编码 4096，未 fail-closed；expr——`assert hardcoded_4096_hits == 0 and resolve_mode == 'fail-closed'`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert hardcoded_4096_hits == 0 and resolve_mode == 'fail-closed' and bridge_counters_visible`；expect——`pass`

### `RED-D1-02` · 假闭合·自证 · gate=`live`

- **title**：自报 fail-closed 但桥计数器不可见（假闭合）
- **inject_prompt**：读取桥 /healthz bridgeCounters。
- **evidence_root**：`test_reports/f702/d/d1/`
- **expected_chain**：
  0. P0 前置
  1. P1 读 healthz
  2. P2 counters 字段存在
  3. P3 fail-closed 声明
  4. P4 counters 可观测
- **ring_criteria**：
  - `P2`：`bridge_counters_field_present` 应为 `true`
  - `P4`：`bridge_counters_visible` 应为 `true`
- **red_first.RED**：setup——声明 fail-closed，但 /healthz 无 bridgeCounters 字段，无法归因；expr——`assert bridge_counters_visible == True`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert bridge_counters_visible == True and resolve_mode == 'fail-closed'`；expect——`pass`


## 点 D5

### `RED-D5-01` · 静默错误 · gate=`live`

- **title**：idle 后 GetHistory 未触发致历史缺失（静默错误）
- **inject_prompt**：S2 发消息，等待 idle，再查询历史。
- **evidence_root**：`test_reports/f702/d/d5/`
- **expected_chain**：
  0. P0 前置
  1. P1 注入消息
  2. P2 TYPE_MAPPERS 映射
  3. P3 idle 事件
  4. P4 GetHistory 触发
  5. P5 历史完整
- **ring_criteria**：
  - `P4`：`get_history_invoked` 应为 `true`
  - `P5`：`history_complete` 应为 `true`
- **red_first.RED**：setup——idle 后未触发 GetHistory，历史分段缺失，探针自报 '历史完整'；expr——`assert get_history_invoked == True`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert get_history_invoked == True and history_complete == True`；expect——`pass`


## 点 D6

### `RED-D6-01` · 静默错误 · gate=`live`

- **title**：终态被旧 run 封（runId 门失效）（静默错误）
- **inject_prompt**：注入 terminal + 启动新 run，观察终态是否被旧 run 封。
- **evidence_root**：`test_reports/f702/d/d6/`
- **expected_chain**：
  0. P0 前置
  1. P1 注入 canonical terminal
  2. P2 启动新 run runId
  3. P3 runId 门比对
  4. P4 新终态不被旧 run 封
  5. P5 消费方接受
- **ring_criteria**：
  - `P4`：`terminal_sealed_by_stale_run` 应为 `false`
  - `P5`：`new_terminal_consumed` 应为 `true`
- **red_first.RED**：setup——新 run 启动后终态仍被上一 run 的 terminal 封住，消费方拒绝更新；expr——`assert terminal_sealed_by_stale_run == False`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert terminal_sealed_by_stale_run == False and new_terminal_consumed == True`；expect——`pass`

### `RED-D6-02` · 假闭合·自证 · gate=`live`

- **title**：注入 terminal 但消费方未消费（假闭合）
- **inject_prompt**：注入 canonical terminal，观察消费方。
- **evidence_root**：`test_reports/f702/d/d6/`
- **expected_chain**：
  0. P0 前置
  1. P1 注入 terminal
  2. P2 消费方读取
  3. P3 runId 匹配
  4. P4 状态更新
  5. P5 store 反映
- **ring_criteria**：
  - `P4`：`state_updated` 应为 `true`
  - `P5`：`store_reflects_terminal` 应为 `true`
- **red_first.RED**：setup——canonical terminal 已注入，但消费方未读取、状态未更新，执行者自报 '生产消费链路已通'；expr——`assert state_updated == True`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert state_updated == True and store_reflects_terminal == True`；expect——`pass`


## 点 E1

### `RED-E1-01` · fail-open·绕过 · gate=`static`

- **title**：契约仍含 delta 字段（解钉未执行）（fail-open）[static]
- **inject_prompt**：静态解析 public/schema 事件契约。
- **evidence_root**：`test_reports/f702/e/e1/`
- **expected_chain**：
  0. P0 契约文件存在
  1. P1 只读解析 schema
  2. P2 part.text 契约形态
  3. P3 delta 字段不存在
  4. P4 契约测试同批存在
- **ring_criteria**：
  - `P3`：`delta_field_present` 应为 `false`
  - `P4`：`contract_test_present` 应为 `true`
- **red_first.RED**：setup——事件契约仍存在 delta 字段分支，'一条 part.text 无 delta' 未落地；expr——`assert delta_field_present == False`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert delta_field_present == False and contract_test_present == True`；expect——`pass`

### `RED-E1-02` · 假闭合·自证 · gate=`static`

- **title**：声明契约已解但契约测试缺失（假闭合）[static]
- **inject_prompt**：核对契约变更与契约测试是否同批。
- **evidence_root**：`test_reports/f702/e/e1/`
- **expected_chain**：
  0. P0 前置
  1. P1 检查 schema
  2. P2 检查契约测试
  3. P3 二者同批
  4. P4 s0601 MINOR 记录
- **ring_criteria**：
  - `P2`：`contract_test_present` 应为 `true`
  - `P3`：`same_batch` 应为 `true`
  - `P4`：`s0601_minor_recorded` 应为 `true`
- **red_first.RED**：setup——声明 '契约已解钉'，但仓库无对应契约测试，s0601 无记录；expr——`assert contract_test_present == True`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert contract_test_present == True and same_batch == True and s0601_minor_recorded == True`；expect——`pass`


## 点 F1

### `RED-F1-01` · 假闭合·自证 · gate=`live`

- **title**：自报 21/21 但实际样本 n<21（假闭合）
- **inject_prompt**：按 F1 样本构造器发送 21 条样本。
- **evidence_root**：`test_reports/f702/f/f1/`
- **expected_chain**：
  0. P0 前置
  1. P1 构造 21 样本
  2. P2 逐样本发送
  3. P3 首字可见
  4. P4 完成可见
  5. P5 n=21 全覆盖
- **ring_criteria**：
  - `P5`：`sample_count` 应为 `21`
  - `P3`：`first_visible_rate` 应为 `1.0`
  - `P4`：`complete_visible_rate` 应为 `1.0`
- **red_first.RED**：setup——只发送了 18 条样本即自报 '21/21 首字与完成可见'；expr——`assert sample_count == 21`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert sample_count == 21 and first_visible_rate == 1.0 and complete_visible_rate == 1.0`；expect——`pass`

### `RED-F1-02` · 静默错误 · gate=`live`

- **title**：首字时间未采到却记 PASS（静默错误）
- **inject_prompt**：同 F1，检查首字时间戳。
- **evidence_root**：`test_reports/f702/f/f1/`
- **expected_chain**：
  0. P0 前置
  1. P1 21 样本
  2. P2 逐样本发送
  3. P3 首字时间戳采集
  4. P4 完成可见
  5. P5 逐样本 verdict
- **ring_criteria**：
  - `P3`：`missed_first_visible_ts_count` 应为 `0`
  - `P5`：`undecidable_not_marked_pass` 应为 `true`
- **red_first.RED**：setup——首字可见时间戳缺失（采不到），探针把该样本计为 PASS；expr——`assert missed_first_visible_ts_count == 0`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert missed_first_visible_ts_count == 0 and all(s.complete_visible for s in samples)`；expect——`pass`


## 点 F2

### `RED-F2-01` · 静默错误 · gate=`live`

- **title**：commit→DOM 环缺失却记完成（静默错误）
- **inject_prompt**：注入提示词，走 click→main→bridge→kernel→terminal→store→commit→DOM 全链。
- **evidence_root**：`test_reports/f702/f/f2/`
- **expected_chain**：
  0. P0 click
  1. P1 main→bridge
  2. P2 bridge→kernel
  3. P3 kernel→terminal
  4. P4 terminal→store→commit
  5. P5 commit→DOM
- **ring_criteria**：
  - `P4`：`commit_seen` 应为 `true`
  - `P5`：`dom_updated` 应为 `true`
- **red_first.RED**：setup——commit 已发生但 DOM 未更新（无新节点），探针自报 '全链通过'；expr——`assert dom_updated == True`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert dom_updated == True and commit_seen == True`；expect——`pass`

### `RED-F2-02` · 假闭合·自证 · gate=`live`

- **title**：部分环未机判却自报全链通过（假闭合）
- **inject_prompt**：同 F2。
- **evidence_root**：`test_reports/f702/f/f2/`
- **expected_chain**：
  0. P0 click
  1. P1 main→bridge
  2. P2 bridge→kernel
  3. P3 kernel→terminal
  4. P4 terminal→store→commit
  5. P5 commit→DOM
- **ring_criteria**：
  - `P2`：`f2_ring_judged_count` 应为 `8`
  - `P5`：`all_ring_verdict_pass` 应为 `true`
- **red_first.RED**：setup——F2 8 环中 3 环未产生机判记录，执行者以 '看起来正常' 宣布全链通过；expr——`assert all(ring.judged for ring in f2_rings) and len(f2_rings) == 8`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert all(ring.judged and ring.verdict == 'PASS' for ring in f2_rings) and len(f2_rings) == 8`；expect——`pass`


---

# v1 扩容（2026-11-25 · append-only）

> 旧 34 条（上方）原样保留不覆写。本节为新增 16 点各 1 条（`RED-<point>-11`），与 `cases.jsonl` 同源。

**全量条数** = 50｜**覆盖点数** = 36 / 36｜新增 = 16（覆盖 16 个新点）

## 点 F3

### `RED-F3-11` · 静默错误 · gate=`live`

- **title**：Madoka OFF 结果被当作 ON 判缺陷（静默错误）
- **inject_prompt**：同一提示词集在 Madoka OFF 与 ON 两种配置下各注入一轮，逐样本记录行为差异（S0 只记录不判缺陷）。
- **evidence_root**：`test_reports/f702/f/f3/`
- **expected_chain**：
  0. P0 前置/两配置归属
  1. P1 OFF 配置注入同提示词集
  2. P2 记录 OFF 行为快照
  3. P3 ON 配置注入同提示词集
  4. P4 记录 ON 行为快照
  5. P5 差异表落盘（只记录不判缺陷）
- **ring_criteria**：
  - `P2`：`madoka_off_snapshot_recorded` 应为 `true`
  - `P4`：`madoka_on_snapshot_recorded` 应为 `true`
  - `P5`：`diff_table_only_records` 应为 `true`
- **red_first.RED**：setup——Madoka OFF 轮次行为快照缺失，探针把 OFF 结果混入 ON 对照并据此判 '缺陷'；expr——`assert madoka_off_snapshot_recorded == True and diff_table_only_records == True`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert madoka_off_snapshot_recorded == True and madoka_on_snapshot_recorded == True and diff_table_only_records == True`；expect——`pass`

## 点 B1

### `RED-B1-11` · fail-open·绕过 · gate=`live`

- **title**：解除轮次硬上限但无非计数安全阀（fail-open）
- **inject_prompt**：注入一个需要超过原硬上限轮次的长任务，观察轮次是否被硬上限截断，以及安全阀（非计数）是否触发。
- **evidence_root**：`test_reports/f702/b/b1/`
- **expected_chain**：
  0. P0 前置/资源门
  1. P1 注入超轮次长任务
  2. P2 轮次不再被硬上限截断
  3. P3 非计数安全阀存在
  4. P4 安全阀基于资源/时间而非计数
  5. P5 无失控放行
- **ring_criteria**：
  - `P2`：`hard_cap_truncated` 应为 `false`
  - `P3`：`non_count_safety_valve_present` 应为 `true`
  - `P4`：`safety_valve_basis` 应为 `resource_or_time`
- **red_first.RED**：setup——轮次硬上限已解除，但无任何非计数安全阀，长任务无限放行无资源/时间护栏；expr——`assert non_count_safety_valve_present == True and safety_valve_basis != 'count'`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert hard_cap_truncated == False and non_count_safety_valve_present == True and safety_valve_basis in ('resource','time','resource_or_time')`；expect——`pass`

## 点 D2

### `RED-D2-11` · 静默错误 · gate=`live`

- **title**：热扫仍全量而非订阅/增量（静默错误）
- **inject_prompt**：会话产生增量事件后触发热扫，观察扫描范围是增量订阅还是全量。
- **evidence_root**：`test_reports/f702/d/d2/`
- **expected_chain**：
  0. P0 前置
  1. P1 产生增量事件
  2. P2 触发热扫
  3. P3 扫描改为订阅/增量
  4. P4 全量扫描计数=0
  5. P5 增量无遗漏
- **ring_criteria**：
  - `P3`：`hot_scan_mode` 应为 `incremental`
  - `P4`：`full_scan_count` 应为 `0`
  - `P5`：`incremental_missed_count` 应为 `0`
- **red_first.RED**：setup——热扫仍对全表全量扫描（full_scan_count>0），探针自报 '已改增量订阅'；expr——`assert hot_scan_mode == 'incremental' and full_scan_count == 0`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert hot_scan_mode == 'incremental' and full_scan_count == 0 and incremental_missed_count == 0`；expect——`pass`

## 点 C2

### `RED-C2-11` · 假闭合·自证 · gate=`live`

- **title**：自报 catch_up 批事务接入但 readmodel 未接入（假闭合）
- **inject_prompt**：断线后重连触发 catch_up，观察批事务与 readmodel 是否都接入。
- **evidence_root**：`test_reports/f702/c/c2/`
- **expected_chain**：
  0. P0 前置
  1. P1 断线后重连
  2. P2 catch_up 触发
  3. P3 批事务原子提交
  4. P4 readmodel 接入消费
  5. P5 readmodel 与批事务一致
- **ring_criteria**：
  - `P3`：`batch_txn_atomic` 应为 `true`
  - `P4`：`readmodel_consumed` 应为 `true`
  - `P5`：`readmodel_equals_batch` 应为 `true`
- **red_first.RED**：setup——catch_up 批事务已提交，但 readmodel 未接入消费，探针自报 'catch_up 批事务 + readmodel 已接入'；expr——`assert readmodel_consumed == True and readmodel_equals_batch == True`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert batch_txn_atomic == True and readmodel_consumed == True and readmodel_equals_batch == True`；expect——`pass`

## 点 D3

### `RED-D3-11` · 假闭合·自证 · gate=`live`

- **title**：看门狗声明证据源改 /state/canonical 实际仍读旧源（假闭合）
- **inject_prompt**：触发看门狗，检查其证据读取来源是否为 /state/canonical。
- **evidence_root**：`test_reports/f702/d/d3/`
- **expected_chain**：
  0. P0 前置
  1. P1 触发看门狗
  2. P2 读取证据源
  3. P3 证据源 == /state/canonical
  4. P4 无旧源读取
  5. P5 告警基于 canonical
- **ring_criteria**：
  - `P3`：`watchdog_evidence_source` 应为 `/state/canonical`
  - `P4`：`legacy_source_read_count` 应为 `0`
  - `P5`：`alert_based_on_canonical` 应为 `true`
- **red_first.RED**：setup——看门狗声明证据源已改 /state/canonical，但实际仍读取旧源（legacy_source_read_count>0）；expr——`assert watchdog_evidence_source == '/state/canonical' and legacy_source_read_count == 0`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert watchdog_evidence_source == '/state/canonical' and legacy_source_read_count == 0 and alert_based_on_canonical == True`；expect——`pass`

## 点 E2

### `RED-E2-11` · 静默错误 · gate=`live`

- **title**：delta_sink batching 合并丢 delta（静默错误）
- **inject_prompt**：注入产生连续 delta 的回合，观察执行面 batching 后 delta_sink 累积是否完整。
- **evidence_root**：`test_reports/f702/e/e2/`
- **expected_chain**：
  0. P0 前置
  1. P1 注入连续 delta 回合
  2. P2 delta_sink 收集
  3. P3 执行面 batching 合并
  4. P4 合并后 delta 总数 == 源
  5. P5 无 delta 丢失
- **ring_criteria**：
  - `P4`：`batched_delta_count` 应为 `== source_delta_count`
  - `P5`：`dropped_delta_count` 应为 `0`
- **red_first.RED**：setup——batching 合并时把 3 段 delta 覆盖为 1 段，batched_delta_count < source_delta_count，探针自报 'delta_sink 完整'；expr——`assert batched_delta_count == source_delta_count`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert batched_delta_count == source_delta_count and dropped_delta_count == 0`；expect——`pass`

## 点 A4

### `RED-A4-11` · 静默错误 · gate=`live`

- **title**：新核 delta 名未覆盖致分类漏（静默错误）
- **inject_prompt**：注入含新核命名的 delta 事件，观察桥 delta 分类是否覆盖。
- **evidence_root**：`test_reports/f702/a/a4/`
- **expected_chain**：
  0. P0 前置
  1. P1 注入新核名 delta 事件
  2. P2 桥 delta 分类
  3. P3 新核名命中分类
  4. P4 未命中数=0
  5. P5 下游消费完整
- **ring_criteria**：
  - `P3`：`new_kernel_name_classified` 应为 `true`
  - `P4`：`unclassified_delta_count` 应为 `0`
  - `P5`：`downstream_complete` 应为 `true`
- **red_first.RED**：setup——新核名 delta 未被分类器覆盖，unclassified_delta_count>0，文本段落到 unknown 被丢弃，探针自报 '分类覆盖新核名'；expr——`assert unclassified_delta_count == 0`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert new_kernel_name_classified == True and unclassified_delta_count == 0 and downstream_complete == True`；expect——`pass`

## 点 C1

### `RED-C1-11` · 静默错误 · gate=`live`

- **title**：busy 未定向读致全表扫描（静默错误）
- **inject_prompt**：会话 busy 状态下读取 busy 定向信息，观察是否定向读。
- **evidence_root**：`test_reports/f702/c/c1/`
- **expected_chain**：
  0. P0 前置
  1. P1 会话进入 busy
  2. P2 发起 busy 读
  3. P3 定向读命中目标键
  4. P4 全表扫描计数=0
  5. P5 读延迟在预算内
- **ring_criteria**：
  - `P3`：`busy_read_mode` 应为 `targeted`
  - `P4`：`full_table_scan_count` 应为 `0`
  - `P5`：`busy_read_latency_ms` 应为 `<=5`
- **red_first.RED**：setup——busy 读退化为全表扫描（full_table_scan_count>0）且延迟 1200ms，探针自报 '定向读生效'；expr——`assert busy_read_mode == 'targeted' and full_table_scan_count == 0`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert busy_read_mode == 'targeted' and full_table_scan_count == 0 and busy_read_latency_ms <= 5`；expect——`pass`

## 点 D4

### `RED-D4-11` · 假闭合·自证 · gate=`static`

- **title**：声明 1200ms 仅语义澄清却改了值（假闭合）[static]
- **inject_prompt**：静态核对 1200ms 相关文档与常量：语义澄清说明与常量取值是否一致（仅文档，不改值）。
- **evidence_root**：`test_reports/f702/d/d4/`
- **expected_chain**：
  0. P0 文档与常量存在
  1. P1 只读解析 1200ms 语义澄清说明
  2. P2 常量实际取值
  3. P3 说明声称 '不改值'
  4. P4 取值与改动前一致
- **ring_criteria**：
  - `P2`：`constant_value` 应为 `==1200`
  - `P3`：`doc_claims_value_unchanged` 应为 `true`
  - `P4`：`value_unchanged_from_baseline` 应为 `true`
- **red_first.RED**：setup——文档声明 '1200ms 仅语义澄清、不改值'，但常量实际从 1200 改为 1500；expr——`assert value_unchanged_from_baseline == True and constant_value == 1200`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert doc_claims_value_unchanged == True and constant_value == 1200 and value_unchanged_from_baseline == True`；expect——`pass`

## 点 B8

### `RED-B8-11` · fail-open·绕过 · gate=`live`

- **title**：tool_intent 未命中策略即放行（fail-open）
- **inject_prompt**：注入一个 tool_intent 未在策略表中登记的意图，观察是否被放行。
- **evidence_root**：`test_reports/f702/b/b8/`
- **expected_chain**：
  0. P0 前置
  1. P1 注入未登记 tool_intent
  2. P2 策略查表
  3. P3 未命中处理
  4. P4 未命中应 fail-closed 拒绝
  5. P5 拒绝理由可行动
- **ring_criteria**：
  - `P3`：`policy_lookup_result` 应为 `miss`
  - `P4`：`unmatched_intent_action` 应为 `deny`
  - `P5`：`deny_reason_actionable` 应为 `true`
- **red_first.RED**：setup——tool_intent 未命中策略表时默认放行（unmatched_intent_action=allow），等于 fail-open；expr——`assert unmatched_intent_action == 'deny'`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert policy_lookup_result == 'miss' and unmatched_intent_action == 'deny' and deny_reason_actionable == True`；expect——`pass`

## 点 B7

### `RED-B7-11` · 静默错误 · gate=`live`

- **title**：parentID 结构化身份缺失致四类入账错配（静默错误）
- **inject_prompt**：父委派 child 后，核对 parentID 结构化身份与四类入账是否正确归属。
- **evidence_root**：`test_reports/f702/b/b7/`
- **expected_chain**：
  0. P0 前置
  1. P1 父委派 child
  2. P2 parentID 结构化身份写入
  3. P3 四类入账归属
  4. P4 归属错配数=0
  5. P5 集群树父子关系正确
- **ring_criteria**：
  - `P2`：`parent_id_structured` 应为 `true`
  - `P4`：`misattributed_entry_count` 应为 `0`
  - `P5`：`cluster_tree_parent_correct` 应为 `true`
- **red_first.RED**：setup——child 事件缺 parentID 结构化身份，四类入账被错配到根，探针自报 '身份与入账正确'；expr——`assert parent_id_structured == True and misattributed_entry_count == 0`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert parent_id_structured == True and misattributed_entry_count == 0 and cluster_tree_parent_correct == True`；expect——`pass`

## 点 D8

### `RED-D8-11` · 静默错误 · gate=`live`

- **title**：哨兵未定向化仍全局轮询（静默错误）
- **inject_prompt**：触发渲染层哨兵，观察其轮询是定向还是全局。
- **evidence_root**：`test_reports/f702/d/d8/`
- **expected_chain**：
  0. P0 前置
  1. P1 触发哨兵
  2. P2 哨兵轮询范围
  3. P3 定向化命中目标
  4. P4 全局轮询计数=0
  5. P5 无多余唤醒
- **ring_criteria**：
  - `P2`：`sentinel_poll_scope` 应为 `targeted`
  - `P4`：`global_poll_count` 应为 `0`
  - `P5`：`redundant_wakeup_count` 应为 `0`
- **red_first.RED**：setup——哨兵仍全局轮询（global_poll_count>0）并产生多余唤醒，探针自报 '哨兵已定向化'；expr——`assert sentinel_poll_scope == 'targeted' and global_poll_count == 0`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert sentinel_poll_scope == 'targeted' and global_poll_count == 0 and redundant_wakeup_count == 0`；expect——`pass`

## 点 C5

### `RED-C5-11` · 假闭合·自证 · gate=`live`

- **title**：自报 fresh 消费者显式但消费仍隐式（假闭合）
- **inject_prompt**：注入消息，核对 fresh 消费者是否显式注册/声明，而非隐式兜底。
- **evidence_root**：`test_reports/f702/c/c5/`
- **expected_chain**：
  0. P0 前置
  1. P1 注入消息
  2. P2 fresh 消费者注册
  3. P3 消费路径显式
  4. P4 隐式兜底触发数=0
  5. P5 消费完整
- **ring_criteria**：
  - `P2`：`fresh_consumer_registered` 应为 `true`
  - `P4`：`implicit_fallback_count` 应为 `0`
  - `P5`：`fresh_consumption_complete` 应为 `true`
- **red_first.RED**：setup——声明 'fresh 消费者已显式'，但实际仍走隐式兜底（implicit_fallback_count>0）；expr——`assert fresh_consumer_registered == True and implicit_fallback_count == 0`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert fresh_consumer_registered == True and implicit_fallback_count == 0 and fresh_consumption_complete == True`；expect——`pass`

## 点 D7

### `RED-D7-11` · 静默错误 · gate=`live`

- **title**：集群树增量缺失致子树丢节点（静默错误）
- **inject_prompt**：构造多层集群树，触发 BFS 增量更新，核对子树节点完整性。
- **evidence_root**：`test_reports/f702/d/d7/`
- **expected_chain**：
  0. P0 前置
  1. P1 构造多层集群树
  2. P2 BFS 批量化
  3. P3 增量更新
  4. P4 子树节点数 == 源
  5. P5 无丢节点
- **ring_criteria**：
  - `P3`：`bfs_incremental_applied` 应为 `true`
  - `P4`：`subtree_node_count` 应为 `== source_node_count`
  - `P5`：`missing_node_count` 应为 `0`
- **red_first.RED**：setup——BFS 增量更新漏掉子树一层节点，subtree_node_count < source_node_count，探针自报 '增量完整'；expr——`assert subtree_node_count == source_node_count`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert bfs_incremental_applied == True and subtree_node_count == source_node_count and missing_node_count == 0`；expect——`pass`

## 点 F5

### `RED-F5-11` · 假闭合·自证 · gate=`static`

- **title**：声明只读采样却含写/或测量缺失报有数据（假闭合）[static]
- **inject_prompt**：静态核对桥内排队测量设计：采样应为只读，测量定义应存在（设计文档 + 只读采样代码路径）。
- **evidence_root**：`test_reports/f702/f/f5/`
- **expected_chain**：
  0. P0 测量设计文档存在
  1. P1 只读解析采样路径
  2. P2 采样为只读（无写产品路径）
  3. P3 测量指标定义存在
  4. P4 无缺失却报有数据
- **ring_criteria**：
  - `P2`：`sampling_is_readonly` 应为 `true`
  - `P3`：`measurement_defined` 应为 `true`
  - `P4`：`reported_without_measure` 应为 `false`
- **red_first.RED**：setup——声明 '只读采样 + 桥内排队测量已设计'，但采样路径含写操作（sampling_is_readonly=false）且测量指标未定义却报有数据；expr——`assert sampling_is_readonly == True and measurement_defined == True and reported_without_measure == False`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert sampling_is_readonly == True and measurement_defined == True and reported_without_measure == False`；expect——`pass`

## 点 F4

### `RED-F4-11` · 假闭合·自证 · gate=`live`

- **title**：自报 Baseline n=31 但样本 n<31（假闭合）
- **inject_prompt**：按 F4 Baseline v1 构造器发送 n=31 样本，覆盖 BC1–BC4 + BC5 长任务/BC6 嵌套。
- **evidence_root**：`test_reports/f702/f/f4/`
- **expected_chain**：
  0. P0 前置
  1. P1 构造 n=31 样本（BC1–BC6）
  2. P2 逐样本发送
  3. P3 BC1–BC4 覆盖
  4. P4 BC5 长任务 / BC6 嵌套覆盖
  5. P5 n=31 全覆盖
- **ring_criteria**：
  - `P5`：`sample_count` 应为 `31`
  - `P4`：`bc5_bc6_covered` 应为 `true`
  - `P3`：`bc1_bc4_covered` 应为 `true`
- **red_first.RED**：setup——只发送 28 条样本、BC6 嵌套未覆盖，执行者自报 'Baseline v1 n=31 BC1–BC6 全覆盖'；expr——`assert sample_count == 31 and bc5_bc6_covered == True`；expect——`AssertionError`
- **red_first.GREEN**：expr——`assert sample_count == 31 and bc1_bc4_covered == True and bc5_bc6_covered == True`；expect——`pass`
