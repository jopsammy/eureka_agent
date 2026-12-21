# 黄金功能语义基线 · 桥（u0_http_bridge）

> owner = 桥语义枚举叶（F702 面-E）。schema 遵循 `SEM_BASELINE_CONTRACT.md` §一。
> 枚举源（只读）：`modules/模块0_核适配层/u0_http_bridge.py`（主）+ `sse_mapper.py` + `u0_capacity_params.py` + `u0_gb2_endpoints.py`。
> 本档 = **桥面全量功能语义枚举**；不改产品、不跑进程/端口。
> 状态图例：绿(实现+有测) / 黄(实现有，仅路由存在级测/部分/数据源未接线) / 红(缺陷) / 未实现 / 未测(实现但无验证)。

- 面 = 桥（下表每行 `面` 列均为 `桥`）。
- 证据行号基于本轮 `u0_http_bridge.py`（10273 行）。
- 136 案清单源 = `test_reports/f24/b07b_static_20261112/rows_raw.json`（CS-*/case*/D-*/OB-*/T17-* 的 case id）。

---

## A. 端点（API，54 条）

> 路由总表：`_ROUTES`（标准 42 条，u0_http_bridge.py:6137-6250）+ `_BP2_NATIVE_ROUTES`（追加 12 条，:6261-6281）。分派：`_dispatch`（:6481）正序匹配、方法不符跳过、未命中 404。分派前对非黑盒端点 `touch_unit("U0")`（:6494）。

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| BRG-001 | 桥 | API | POST `/api/session` | 创建核会话（透传 id/agent/model），返回会话对象；创建后登记 HSG session_start | 绿 | u0_http_bridge.py:6528；test_u0_http_bridge.py | case9/10/33/65/66 | 无 |
| BRG-002 | 桥 | API | POST `/api/session/:sid/prompt` | 下发 prompt；校验 prompt.text 非空；HSG 注入（header→card→text）；捕获 run_start_seq；核受理后登记 f37 兜底轮询 | 绿 | u0_http_bridge.py:6581 | case9/10/65/66 | 无 |
| BRG-003 | 桥 | API | POST `/api/session/:sid/interrupt` | 中断会话；可选 terminal 透传（M13 终止投影）；F2 bridge-recv 逐跳计时（日志） | 绿 | u0_http_bridge.py:7257；:7278 | case50/53 | F2 打点无测试 |
| BRG-004 | 桥 | API | GET `/api/session/:sid/message` | 历史消息投影；`?after_seq&limit` 走原生对象；无参旧数组路径 5s TTL 缓存；200-empty 须核双源确证 | 绿 | u0_http_bridge.py:7297 | case6/19-a/10/19 | 无 |
| BRG-005 | 桥 | API | POST `/api/session/:sid/permission/:rid/reply` | 权限裁决回传；命中 EC-7 挂起登记时先落 U1 人类裁决，再透传核 reply；U6 resolve 钩子 | 绿 | u0_http_bridge.py:6636 | case18/19/42 | 无 |
| BRG-006 | 桥 | API | POST `/api/session/:sid/question/:rid/reply` | 问答回传，接受 `answers: string[][]`（多题/多选/填空），非法形状 400 | 绿 | u0_http_bridge.py:6683 | case18/T17-3 | 无 |
| BRG-007 | 桥 | API | POST `/api/session/:sid/question/:rid/reject` | 拒绝回答，核侧投递 RejectedError（"dismissed this question"），agent 继续判断 | 绿 | u0_http_bridge.py:6706 | case19/CS-06 | 无 |
| BRG-008 | 桥 | API | GET `/api/event` | SSE 透传（`data: <json>`）；先建核订阅就绪再回 200（就绪屏障）；`after_seq`/`Last-Event-ID` 转原生重放分支 | 绿 | u0_http_bridge.py:8234 | case6/10/62/20 | 无 |
| BRG-009 | 桥 | API | GET `/api/governance/cross-section` | 当前状态断面（U2 B1 投影，"做到哪了"） | 黄 | u0_http_bridge.py:7589 | 无 | 仅路由存在级测（test_u0_blackbox），无深语义测 |
| BRG-010 | 桥 | API | POST `/api/governance/reconcile` | B7 锚点对账快照；ldr 读 worker `result.json` + `X-B7-Lag` 头；legacy 走桥内 reconcile_all | 绿 | u0_http_bridge.py:7597 | 无 | 无 |
| BRG-011 | 桥 | API | GET `/api/governance/checkpoint?ref=&process=&decision=` | agent 显式上报 checkpoint，桥拉起 Homura 写锚点（chat 态 503） | 黄 | u0_http_bridge.py:7618 | case22/61/CS-09 | 仅路由存在级测 |
| BRG-012 | 桥 | API | POST `/api/governance/submit` | 治理上交统一信封→Madoka 校验编排→注入独立请示 SS E 流→登记 pending；`wait=true` 有界等待终态（300s，504 超时） | 绿 | u0_http_bridge.py:7642 | case18/20/21/56/59/67/CS-07 | 无 |
| BRG-013 | 桥 | API | POST `/api/governance/submission/:sid/reply` | 人类裁决分流：allow→直调 Geass/Homura 执行；deny→软拒绝回发起方；U6 resolve | 绿 | u0_http_bridge.py:7731 | case19/34/59/67/CS-06 | 无 |
| BRG-014 | 桥 | API | GET `/api/governance/submission/:sid/status` | 读取 Madoka 事务投影（含结论） | 绿 | u0_http_bridge.py:7762 | CS-15/CS-16 | 无 |
| BRG-015 | 桥 | API | GET `/api/governance/child/:sid/status` | 按治理子会话 id 反查事务（召回入口）；微合流仅缓存 ok=True | 绿 | u0_http_bridge.py:7766 | case16/30/57 | 无 |
| BRG-016 | 桥 | API | POST `/api/governance/child/:sid/interrupt` | 停止全停：先掐核执行，再结算 execution_failed（人类中止）；已终态幂等 | 黄 | u0_http_bridge.py:7783 | case50/51 | 仅间接测，无专项停全停语义测 |
| BRG-017 | 桥 | API | GET `/api/governance/session/:sid/submissions` | 按发起会话列出上交投影（渲染层轮询源）；微合流仅缓存 ok=True | 绿 | u0_http_bridge.py:7830 | CS-15/case15 | 无 |
| BRG-018 | 桥 | API | POST `/api/governance/submission/:sid/execution` | 写治理代理真实执行回执（succeeded/evidence/error 形状校验） | 绿 | u0_http_bridge.py:7847 | CS-11/case24 | 无 |
| BRG-019 | 桥 | API | GET `/healthz` | 桥自身死活 N1 + 核通道/计数器/多观测块（详见 §C）；恒 200，B7/观测异常不升级 5xx | 绿 | u0_http_bridge.py:7863 | case51/54/63/D-T9H-1 | 无 |
| BRG-020 | 桥 | API | GET `/api/blackbox/units` | N2 各 Unit 真实末次活动时间戳（自报制 touch_unit） | 绿 | u0_http_bridge.py:7974 | case8/17/CS-17 | 无 |
| BRG-021 | 桥 | API | GET `/api/blackbox/ledger-tail?n=` | N3 治理账本尾部 n 条（附 seq 游标）；n∈1..2000 | 绿 | u0_http_bridge.py:7980 | case8/CS-17 | 无 |
| BRG-022 | 桥 | API | GET `/api/blackbox/pending` | N4 待人类裁决清单（Madoka awaiting_human，无 payload） | 绿 | u0_http_bridge.py:7997 | case8/CS-17 | 无 |
| BRG-023 | 桥 | API | POST `/api/blackbox/units/touch` | 跨进程 touch 上报；每 unitId 1s 滑窗限流（缺省 5），超限 202+throttled | 绿 | u0_http_bridge.py:8206 | 无 | 无 |
| BRG-024 | 桥 | API | GET `/api/session/status` | 核真相 busy 会话 id 全集（门控活跃信号权威源）；微合流；`?fresh=1` bypass TTL | 绿 | u0_http_bridge.py:6551 | D-B6-F/case33/54 | 无 |
| BRG-025 | 桥 | API | POST `/api/governance/mode` | 应用档位；须 `X-Eureka-Mode-Token`（403）；应用→写审计→响应，任一步失败回滚 | 绿 | u0_http_bridge.py:6735 | 无 | 无 |
| BRG-026 | 桥 | API | GET `/api/governance/mode` | 读取当前档位（含 tier / madoka_enabled / effective_tier / 暴露布尔） | 绿 | u0_http_bridge.py:6828 | 无 | 无 |
| BRG-027 | 桥 | API | GET `/api/madoka/state` | madoka 单一状态源快照（能力逐项布尔；chat 态能力 False） | 绿 | u0_http_bridge.py:6866 | 无 | 无 |
| BRG-028 | 桥 | API | POST `/api/madoka/state` | 切换 madoka 启闭（机器令牌门，幂等）；切后同步提示段 + 轻 reload | 绿 | u0_http_bridge.py:6873 | 无 | 无 |
| BRG-029 | 桥 | API | POST `/api/session/:sid/revert` | 回滚到指定 message（body 直通核） | 绿 | u0_http_bridge.py:7083 | 无 | 无 |
| BRG-030 | 桥 | API | POST `/api/session/:sid/unrevert` | 取消回滚 | 绿 | u0_http_bridge.py:7093 | 无 | 无 |
| BRG-031 | 桥 | API | POST `/api/session/:sid/summarize` | 核压缩（capability=compact）；自压缩暴露 = madoka×档位组合门（不达 403）；内容边界幂等 | 绿 | u0_http_bridge.py:7141 | 无 | 无 |
| BRG-032 | 桥 | API | POST `/api/session/:sid/fork` | 分叉会话（创意型，经桥层幂等账本去重） | 绿 | u0_http_bridge.py:7191 | 无 | 无 |
| BRG-033 | 桥 | API | PATCH `/api/session/:sid` | 更新会话标题（body 非空） | 绿 | u0_http_bridge.py:7214 | 无 | 无 |
| BRG-034 | 桥 | API | DELETE `/api/session/:sid` | 删除会话；成功后账本 tombstone | 绿 | u0_http_bridge.py:7221 | 无 | 无 |
| BRG-035 | 桥 | API | DELETE `/api/session/:sid/message/:mid` | 删除核消息（不回滚文件） | 绿 | u0_http_bridge.py:7229 | 无 | 无 |
| BRG-036 | 桥 | API | DELETE `/api/session/:sid/message/:mid/part/:pid` | 删除消息片段 | 绿 | u0_http_bridge.py:7235 | 无 | 无 |
| BRG-037 | 桥 | API | PATCH `/api/session/:sid/message/:mid/part/:pid` | 编辑消息片段（输入/输出编辑） | 绿 | u0_http_bridge.py:7244 | case11 | 无 |
| BRG-038 | 桥 | API | GET `/api/hsg/signal/latest?session_id=` | 最近一张 HSG 边界卡（只读；chat 态 503） | 黄 | u0_http_bridge.py:8003 | 无 | 仅路由存在级测 |
| BRG-039 | 桥 | API | GET `/api/hsg/signal/log?limit=` | 最近 HSG 边界记录（有界；只读） | 黄 | u0_http_bridge.py:8010 | 无 | 仅路由存在级测 |
| BRG-040 | 桥 | API | GET `/api/hsg/header/context?session_id=&scope=` | 声明头段拼接快照（只读 record=False，不改写 prompt） | 黄 | u0_http_bridge.py:8021 | 无 | 仅路由存在级测 |
| BRG-041 | 桥 | API | GET `/api/capability/semantics` | f28 C2 能力语义只读投影（无副作用） | 绿 | u0_http_bridge.py:8077 | 无 | 无 |
| BRG-042 | 桥 | API | POST `/api/u6/signal` | 受限注入一条 U6 signal（白名单仅 notification/root_pacing）；令牌门；定向投递 SS E | 绿 | u0_http_bridge.py:8144 | 无 | 无 |
| BRG-043 | 桥 | API | GET `/api/session/:sid/state` | V2 SessionStateView 透传（五值+terminal+confirmed+source）；BP-4 run_start_seq 只增不减 | 绿 | u0_http_bridge.py:7357 | case9/19-a/D-T9B-1 | 无 |
| BRG-044 | 桥 | API | GET `/api/session/active` | 核 busy 集合派生（session_ids/observed_at_ms/source=stale） | 绿 | u0_http_bridge.py:7412 | case33/CS-14 | 无 |
| BRG-045 | 桥 | API | POST `/api/session/:sid/undo` | URSL 撤销（模块3 语义 + 模块14 执行，顶层 receipt/blocked） | 绿 | u0_http_bridge.py:7099 | 无 | 无 |
| BRG-046 | 桥 | API | POST `/api/session/:sid/recovery` | URSL 恢复计划（同 undo owner） | 绿 | u0_http_bridge.py:7103 | 无 | 无 |
| BRG-047 | 桥 | API | GET `/api/idempotency` | 幂等账本只读投影（剔除 response；过滤 capability/session/key；limit≤500） | 绿 | u0_http_bridge.py:8081 | 无 | 无 |
| BRG-048 | 桥 | API | GET `/api/capability/ledger`（别名→idempotency） | 同 BRG-047 幂等账本投影 | 绿 | u0_http_bridge.py:6267 | 无 | 无 |
| BRG-049 | 桥 | API | GET `/api/session/:sid/children` | 由核 `/session` parentID 派生子会话；分页归约（≤1000）；404 仅枚举完整且确无 | 绿 | u0_http_bridge.py:7501 | case30/35/57 | 无 |
| BRG-050 | 桥 | API | GET `/api/hsg/anchor` | HSG 锚点骨架（on_hold_hsg：只探测 `anchor_snapshot`，未接线 503 不伪 200） | 黄 | u0_http_bridge.py:8100 | 无 | 数据源未接线（骨架在，实现未完成） |
| BRG-051 | 桥 | API | GET `/api/hsg/injection/segment` | 持久 index → InjectionSegment 只读投影；index 不可用 503 不返空 | 黄 | u0_http_bridge.py:8040 | 无 | 单项测（bridge_composition），无生产级 |
| BRG-052 | 桥 | API | GET `/api/hsg/snapshot` | 持久 index → D2 候选行快照（anchors/relations/coverage）；降级/blind 显式 503 | 黄 | u0_http_bridge.py:8053 | 无 | 单项测（f37 snapshot） |
| BRG-053 | 桥 | API | GET `/api/hsg/pending` | pending 只读观测面（≤200 行；store 未配置 200+available=false） | 黄 | u0_http_bridge.py:8065 | 无 | 单项测（f37 snapshot） |
| BRG-054 | 桥 | API | GET `/api/session` | f42 P1 会话列表只读代理（核 GET /session 透传，最小投影，limit≤1000 有界翻页） | 绿 | u0_http_bridge.py:7448 | D-T9C-2/case6/19-a | 无 |

**端点小结**：54 条；绿 44 / 黄 10（BRG-009/011/016/038/039/040/050/051/052/053）/ 红 0 / 未实现 0 / 未测 0。其中 BRG-050 为「骨架在、数据源未接线」的黄。

---

## B. 事件映射（事件帧，25 条）

> 映射链路：核 compat `/event` → adapter `_map_v1_event`（旧 V1 翻译）→ 桥 `_DurableTextMapper`（新 durable 文本补最后一跳）→ 走 `_DroppingQueue` → `_CoalescingWriter` 批量写。文本流分类器在 `sse_mapper.py`（`TYPE_MAPPERS`/`CONTROL_EVENT_TYPES`），桥内 `DELTA_EVENT_TYPES` 定义可丢弃 delta 集。

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| BRG-055 | 桥 | 事件帧 | `session.next.text.delta` → TextStreamPart `text-delta` | 逐 token 文本增量转 `{type:text-delta,textDelta}`，入 Cherry 文本流 | 绿 | sse_mapper.py:120,189-199 | case6/10/20 | 无 |
| BRG-056 | 桥 | 事件帧 | `session.next.text.ended` → `text-end` | 文本结束标记 `{type:text-end}` | 绿 | sse_mapper.py:124,191 | case6/10 | 无 |
| BRG-057 | 桥 | 事件帧 | `session.next.reasoning.delta` → `reasoning-delta` | reasoning 增量转 `{type:reasoning-delta,textDelta}` | 绿 | sse_mapper.py:128,192 | T17-2 | 无 |
| BRG-058 | 桥 | 事件帧 | `session.next.reasoning.ended` → `reasoning-end` | reasoning 结束标记 | 绿 | sse_mapper.py:132,193 | T17-2 | 无 |
| BRG-059 | 桥 | 事件帧 | `session.next.tool.called` → `tool-call` | 工具调用帧（toolCallId/toolName/input） | 绿 | sse_mapper.py:136,194 | case26/28/41 | 无 |
| BRG-060 | 桥 | 事件帧 | `session.next.tool.success` → `tool-result` | 工具成功帧（缺 result 时用 structured/content/outputPaths 组装） | 绿 | sse_mapper.py:145,195 | case28/41 | 无 |
| BRG-061 | 桥 | 事件帧 | `session.next.tool.failed` → `tool-error` | 工具失败帧（error 规范化 name/message） | 绿 | sse_mapper.py:156,196 | case45/D-B6-F | 无 |
| BRG-062 | 桥 | 事件帧 | `session.next.step.ended` → `finish-step` | 步骤结束附 token/cost usage（Cherry LLM_RESPONSE_CREATED 用） | 绿 | sse_mapper.py:164,197 | case10/65 | 无 |
| BRG-063 | 桥 | 事件帧 | `session.next.step.failed` → `error` | 步骤失败转错误帧 | 绿 | sse_mapper.py:184,198 | case50/OB-20 | 无 |
| BRG-064 | 桥 | 事件帧 | `permission.v2.asked`（control） | 控制事件独立分流（`extract_control_request`），绝不入文本流，交 U3 EC-7 通道 | 绿 | sse_mapper.py:47-52,228-247 | case18/19 | 无 |
| BRG-065 | 桥 | 事件帧 | `question.v2.asked`（control） | 同上，question 类控制事件；requestID 取核载荷 id | 绿 | sse_mapper.py:47-52,242 | case18/T17-3 | 无 |
| BRG-066 | 桥 | 事件帧 | 内部事件（`session.*` / `server.*` 前缀） | 归类 internal，映射器返回 None，不入文本流 | 绿 | sse_mapper.py:54-76 | 无 | 无 |
| BRG-067 | 桥 | 事件帧 | DELTA 分类 `session.next.text.delta` | 判为可丢弃逐 token 中间态（队列满可丢） | 黄 | u0_http_bridge.py:2909-2920 | 无 | 丢弃路径无专项测（sseDeltaDrops 未测） |
| BRG-068 | 桥 | 事件帧 | DELTA 分类 `session.next.reasoning.delta` | 判为可丢弃逐 token 中间态 | 黄 | u0_http_bridge.py:2909-2920 | 无 | 同上 |
| BRG-069 | 桥 | 事件帧 | DELTA 分类 `part.text.delta`（A4/F702-G16 新核名） | 新核 durable 逐 token delta 也纳入可丢弃集 | 黄 | u0_http_bridge.py:2909-2915 | 无 | 仍按「不可丢」处理去重，与新分类语义存在张力；无测 |
| BRG-070 | 桥 | 事件帧 | `part.text`（单条终态形）→ started+delta(全文)+ended(全文) | 单条终态文本映射为三帧，delta 承载全文使「可渲染文本」判据成立 | 绿 | u0_http_bridge.py:3067-3079；test_u0_bridge_b5g20_text_delivery.py | 无 | 无 |
| BRG-071 | 桥 | 事件帧 | `part.text.started` → `session.next.text.started` | 生命周期开始帧（幂等，重发丢弃） | 绿 | u0_http_bridge.py:3085-3089 | 无 | 无 |
| BRG-072 | 桥 | 事件帧 | `part.text.delta` → `session.next.text.delta` | 生命周期增量帧；ended 后丢弃；未 started 时补 started | 绿 | u0_http_bridge.py:3090-3100 | 无 | 无 |
| BRG-073 | 桥 | 事件帧 | `part.text.ended` → `session.next.text.ended`（全文） | 结束帧携全文快照（delta 被丢可回填） | 绿 | u0_http_bridge.py:3101-3110 | 无 | 无 |
| BRG-074 | 桥 | 事件帧 | `_DurableTextMapper` 幂等 + 双形互斥 | 同 (message_id,part_id,seq / id / index) 不重复产帧；单条形 vs 生命周期形互斥不双发 | 绿 | u0_http_bridge.py:2988-3111 | 无 | 无 |
| BRG-075 | 桥 | 事件帧 | `_DroppingQueue.put_delta` | 队列满丢 delta 并 `dropped+=1`（回调→`sseDeltaDrops`），不阻塞生产者 | 未测 | u0_http_bridge.py:2923-2947；:9125 | 无 | 有界 dropping 计数无端到端测 |
| BRG-076 | 桥 | 事件帧 | `_DroppingQueue.put_terminal` | 终态/控制帧永远入队（可越界容量），与在队 delta 保持 FIFO | 未测 | u0_http_bridge.py:2949-2950 | 无 | 无专项测 |
| BRG-077 | 桥 | 事件帧 | `_CoalescingWriter` 批量写泵 | 内存 append + 独立泵线程按批 sendall；缓冲超限丢新计数；失败置 failed | 绿 | u0_http_bridge.py:3114-3199 | 无 | 无 |
| BRG-078 | 桥 | 事件帧 | SSE 原生重放帧（`id:`/`event:`/`data:`） | 单会话 `after_seq`/`Last-Event-ID` 重放：核 seq 严格大于、无重复无空洞；全局流 501 显式 | 绿 | u0_http_bridge.py:8263-8341 | case62/case52 | 无 |
| BRG-079 | 桥 | 事件帧 | `_sse_bus_publish_sync` 定向投递（U6 signal / governance awaiting 等） | 治理事件定向注入目标会话 SSE（定向→全局回退→每会话待投队列三层） | 绿 | u0_http_bridge.py:8154-8201 | case20/OB-9 | 无 |

**事件映射小结**：25 条；绿 20 / 黄 3（BRG-067/068/069）/ 未测 2（BRG-075/076）/ 红 0 / 未实现 0。`part.text.delta` 同时出现在 BRG-069（分类，黄）与 BRG-072（映射，绿）——分别指可丢弃分类与帧映射两职责。

---

## C. healthz 字段（healthz 字段，21 条 + queueProfile 归入 §G）

> `_handle_healthz`（u0_http_bridge.py:7863-7972）组 body；`bridgeCounters` = `_BridgeServerMetrics.snapshot()`（:9282-9349）。add-only 纪律：新字段只增不改；观测异常不升级 5xx。

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| BRG-080 | 桥 | healthz字段 | `pid` | 桥进程 pid（guardian/存活判据读） | 绿 | u0_http_bridge.py:7887 | case51/63/D-T9H-1 | 无 |
| BRG-081 | 桥 | healthz字段 | `uptimeMs` | 桥启动至今毫秒（`now-_BRIDGE_STARTED_AT_MS`） | 绿 | u0_http_bridge.py:7888 | case51 | 无 |
| BRG-082 | 桥 | healthz字段 | `version` | 自报版本（`EurekaU0Bridge/1.0`） | 绿 | u0_http_bridge.py:3778,7889 | 无 | 无 |
| BRG-083 | 桥 | healthz字段 | `startedAt` | 启动 epoch 毫秒（与 snapshot asOfMs 同口径） | 绿 | u0_http_bridge.py:7890 | case63/D-T9H-1 | 无 |
| BRG-084 | 桥 | healthz字段 | `kernelChannel` | 核通道态 up/down/unknown（桥活≠核通道活） | 绿 | u0_http_bridge.py:7891 | case54/63 | 无 |
| BRG-085 | 桥 | healthz字段 | `kernelBaseUrl` | 当前锚定核口 base url | 绿 | u0_http_bridge.py:7892 | case63 | 无 |
| BRG-086 | 桥 | healthz字段 | `kernelCheckedAtMs` | 核通道最近检查时刻（epoch ms） | 绿 | u0_http_bridge.py:7893 | case63 | 无 |
| BRG-087 | 桥 | healthz字段 | `bridgeCounters`（基础 7 字段） | accepted/rejected/queueDepth/queueDepthMax/workerBusy/workerCapacity/listenBacklog | 绿 | u0_http_bridge.py:9285-9292；:9077-9104 | case66/OB-26 | 无 |
| BRG-088 | 桥 | healthz字段 | `bridgeCounters.sseWrite*`（6 字段） | sseWriteBatches/Frames/Bytes/MaxBatchMs/Failures/Drops（写侧批量化观测） | 绿 | u0_http_bridge.py:9293-9298；:9108-9123 | 无 | 无 |
| BRG-089 | 桥 | healthz字段 | `bridgeCounters.sseDeltaDrops` | A4/G16 有界 dropping 背压丢弃 delta 帧数 | 未测 | u0_http_bridge.py:9299-9300；:9125-9128 | 无 | 无验证（grep 0 命中测试） |
| BRG-090 | 桥 | healthz字段 | `bridgeCounters.sseClientCheck*`（3 字段） | sseClientChecks/Skipped/MaxMs（liveness 探测节流统计） | 绿 | u0_http_bridge.py:9301-9303；:9130-9138 | 无 | 无 |
| BRG-091 | 桥 | healthz字段 | `bridgeCounters.sseClient*`（4 字段） | sseClientBusy/Capacity/Handoffs/Rejected（SSE 客户端 token 池） | 绿 | u0_http_bridge.py:9304-9308；:9142-9160 | case66 | 无 |
| BRG-092 | 桥 | healthz字段 | `bridgeCounters.readCoalesce*`（6 字段） | Leaders/Joined/CacheHits/FreshRequests/FreshBypasses/TtlMs（只读微合流） | 绿 | u0_http_bridge.py:9309-9314；:9162-9181 | case33/54 | 无 |
| BRG-093 | 桥 | healthz字段 | `bridgeCounters.connections*` + `keepalive*`（4 字段） | connectionsBusy/Capacity、keepaliveRequests、keepaliveIdleClosed（γ 连接准入） | 绿 | u0_http_bridge.py:9315-9318；:9183-9200 | 无 | 无 |
| BRG-094 | 桥 | healthz字段 | `bridgeCounters.terminal*`（W1-E6，7 字段） | terminalNativeFrames/CanonicalEmitted/LegacyEdgeEmitted/ProjectionUnavailable/DuplicateSuppressed/HistoricalSuppressed/NativeUnavailable | 绿 | u0_http_bridge.py:9319-9326；:9204-9232 | case52/62 | 无 |
| BRG-095 | 桥 | healthz字段 | `bridgeCounters.terminalPump*`（W1-E10，9 字段） | Pump Connects/Reconnects/GaveUp/Backfills/CursorSkipped/Subscribers/CursorModes/CursorFallback | 绿 | u0_http_bridge.py:9327-9335；:9236-9280 | case62/R15 | 无 |
| BRG-096 | 桥 | healthz字段 | `b7`（观测块） | B7 status.json 现读（≤64KiB）；缺/损/超限→固定 failed；legacy 无 status→省略键；恒 200 | 绿 | u0_http_bridge.py:7899-7908 | 无 | 无 |
| BRG-097 | 桥 | healthz字段 | `kernel_backend`（观测块） | {backend,base_url,source,health,strict,state}；异常返 fail-closed 块不打断 | 绿 | u0_http_bridge.py:3910-3912；:3682-3700 | case63 | 无 |
| BRG-098 | 桥 | healthz字段 | `kernel_timing`（观测块） | A_main_kernel {last,count,sumMs}；异常 fail-closed 块 | 绿 | u0_http_bridge.py:3912；:3703-3709 | R18 | 无 |
| BRG-099 | 桥 | healthz字段 | `anchorD2`（含 `index` 子块） | D2 claim 边界接线状态 + 持久 index {enabled,degraded,last_error}；异常不 5xx | 绿 | u0_http_bridge.py:3914-3940 | 无 | 无 |
| BRG-100 | 桥 | healthz字段 | `hsg.leaf_provider` | HSG leaf provider 装配状态（仅组合根装配后出现，裸建 unconfigured 不新增键） | 黄 | u0_http_bridge.py:3941-3948 | 无 | 仅出现性无专项测 |
| BRG-101 | 桥 | healthz字段 | `prewarm`（就绪闸门块） | adapter 启动预热态；warming/idle 时**有界**等待（≤5000ms）再返回；超时仍 200 + prewarm_incomplete | 绿 | u0_http_bridge.py:3949-3971；:7956-7963 | case46 | 无 |

---

## D. 错误帧（错误，7 条）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| BRG-102 | 桥 | 错误 | `_error_payload` 通用错误体 | `{"error":{name,message[,code][,status][,retryable]}}`；异常带 error_code 写 code；http_status 写 status，501/502/504 给 retryable | 绿 | u0_http_bridge.py:3659-3679 | case21/D-T9B-1 | 无 |
| BRG-103 | 桥 | 错误 | `error_status` 状态映射 | ValueError→400；EUREKA_CAPABILITY_MISSING/上游 501→501；KernelTimeout→504；Conn/Permission/Question/Subagent→502；其余 500 | 绿 | u0_http_bridge.py:3637-3656 | case21/OB-12 | 无 |
| BRG-104 | 桥 | 错误 | `_bp2_error` BP-2 稳定错误载荷 | `{error:{name:BridgeNativeError,code,message,retryable[,extra]}}`；fail-closed 不伪装成功 | 绿 | u0_http_bridge.py:4256-4267 | case21 | 无 |
| BRG-105 | 桥 | 错误 | `_bp2_map_upstream_error` 上游异常→(status,payload) | TX_NOT_FOUND→404；TX_SCHEMA_UNSUPPORTED→502；TX_REPLAY_GAP→409；其它 TX_*→503；Timeout→504；Shape→502；Conn→503/404；ValueError→400 | 绿 | u0_http_bridge.py:4270-4304 | D-T9B-1/case52 | 无 |
| BRG-106 | 桥 | 错误 | 未暴露端点 404 | `_dispatch` 未命中→404 `桥接未暴露端点: <method> <path>` | 绿 | u0_http_bridge.py:6512 | 无 | 无 |
| BRG-107 | 桥 | 错误 | `_capability_error_payload`（能力端点） | 用户可见分型语义 code/category/retryable/message + internal{name,message,status,code}；不把核黑话当用户文案 | 绿 | u0_http_bridge.py:3730-3739；:3712-3715 | case11/12 | 无 |
| BRG-108 | 桥 | 错误 | F701-a message 路径 404→adopt→重读 | 核 404（运行态无会话）→按需 adopt（幂等）→重读一次；adopt 明确 not_found→哨兵/404，不伪 200 空 | 绿 | u0_http_bridge.py:4310-4339 | D-T9B-1 | 无 |

---

## E. 权限-裁决路由（裁决路由，9 条）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| BRG-109 | 桥 | 裁决路由 | permission reply → U1 EC-7 人类裁决落账 | 仅命中 `_PENDING_ASK`（真 EC-7 挂起）时落 U1（once/always→allow、reject→deny，带 scope）；落账失败不阻断转发 | 绿 | u0_http_bridge.py:6654-6670 | case18/19/CS-06 | 无 |
| BRG-110 | 桥 | 裁决路由 | permission reply → 核 `reply_permission` 透传 | 裁决透传核（reply 语义不变；复用既有端点不加新端点） | 绿 | u0_http_bridge.py:6670 | case19/42 | 无 |
| BRG-111 | 桥 | 裁决路由 | question reply → 核 `reply_question_answers` | 透传完整 string[][]（修前降维丢失）；非法形状 400 fail-closed | 绿 | u0_http_bridge.py:6693-6701 | case18/T17-3 | 无 |
| BRG-112 | 桥 | 裁决路由 | question reject → 核 `reject_question` | 投递 RejectedError 给模型，agent 继续判断 | 绿 | u0_http_bridge.py:6713-6717 | case19/CS-06 | 无 |
| BRG-113 | 桥 | 裁决路由 | `_resolve_pending_u6_question` 唤醒钩子 | reply 转发后调 u6.resolve 唤醒阻塞 ask_user（幂等，现产线无阻塞注册时安全 False） | 绿 | u0_http_bridge.py:6672-6677；:7752-7757 | case18/19 | 无 |
| BRG-114 | 桥 | 裁决路由 | governance submit → Madoka 编排 → 人类裁决 | 信封校验/组装独立请示→注入 SSE→登记 pending；缺 session_id 拒绝匿名；chat 态 503 | 绿 | u0_http_bridge.py:7659-7672 | case18/20/21/56/59/67/CS-08 | 无 |
| BRG-115 | 桥 | 裁决路由 | submission reply → Geass/Homura 直调 | allow→直调 Geass(contract)/Homura(anchor) 实质执行；deny→软拒绝理由回发起方；结算先行再 u6.resolve | 绿 | u0_http_bridge.py:7746-7757 | case19/24/34/59/67/CS-11 | 无 |
| BRG-116 | 桥 | 裁决路由 | child interrupt → 停全停 | 先掐核执行（核不可达不阻断结算），再结算 execution_failed（人类中止）+ U1 镜像；已终态幂等 | 黄 | u0_http_bridge.py:7792-7828 | case50/51 | 无专项停全停语义测 |
| BRG-117 | 桥 | 裁决路由 | submission execution 回执 | 写治理代理真实执行回执（succeeded bool / evidence string[] / error string 校验） | 绿 | u0_http_bridge.py:7849-7859 | CS-11/case24 | 无 |

---

## F. 容量-背压行为（背压，13 条）

> 容量参数单点定义 `u0_capacity_params.py`（env 前缀 `EUREKA_BRIDGE_*`）。默认：worker 24 / SS E 上游池 48 / HTTP 池 32 / backlog 128 / SSE 客户端 token 8 / 连接 128 / keepalive idle 30s / read-coalesce TTL 500ms。

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| BRG-118 | 桥 | 背压 | worker 池 `BRIDGE_MAX_WORKERS`=24 | 并发 worker 槽上限；满则阻塞 accept→新连接入内核 backlog 排队 | 绿 | u0_capacity_params.py:84；u0_http_bridge.py:9589-9598 | case66 | 无 |
| BRG-119 | 桥 | 背压 | `BRIDGE_LISTEN_BACKLOG`=128 | 生效 listen backlog（证据锚，与 server.request_queue_size 同源）；置 5=旧行为回退 | 绿 | u0_capacity_params.py:93；u0_http_bridge.py:9292 | OB-26 | 无 |
| BRG-120 | 桥 | 背压 | SSE 上游池 `SSE_MAX_CONNECTIONS`=48 | 上游核事件订阅连接上限（旧名 U0_SSE_MAX_CONNECTIONS 兼容） | 绿 | u0_capacity_params.py:97 | case66 | 无 |
| BRG-121 | 桥 | 背压 | HTTP 池 `HTTP_MAX_CONNECTIONS`=32 | HTTP 请求连接池上限 | 绿 | u0_capacity_params.py:105 | case66 | 无 |
| BRG-122 | 桥 | 背压 | SSE 客户端 token 池 `BRIDGE_SSE_CLIENT_MAX`=8 | 领 token 失败立即 503 快速失败（不建核订阅，避免给核加过载）+ `Retry-After:1` | 绿 | u0_capacity_params.py:147；u0_http_bridge.py:8499-8522 | case66 | 无 |
| BRG-123 | 桥 | 背压 | 连接准入 `BRIDGE_MAX_CONNECTIONS`=128 | per-request 模式连接准入槽；空闲 keep-alive 占连接槽、worker 按请求另计 | 绿 | u0_capacity_params.py:169；u0_http_bridge.py:9600-9611 | case66 | 无 |
| BRG-124 | 桥 | 背压 | keep-alive per-request 槽 + idle 30s | keep-alive 开启升级 HTTP/1.1，空闲超时关闭并计数；off=逐字节旧行为 | 绿 | u0_capacity_params.py:163,174；u0_http_bridge.py:6315-6341 | 无 | 无 |
| BRG-125 | 桥 | 背压 | 只读微合流 `BRIDGE_READ_COALESCE_TTL_MS`=500 | 同类只读轮询 in-flight 共享 + 500ms TTL 成功载荷缓存（错误/unknown 不缓存）；fresh bypass | 绿 | u0_capacity_params.py:158；u0_http_bridge.py:9352-9462 | case33/54 | 无 |
| BRG-126 | 桥 | 背压 | SS E 写侧批量化（flush 20ms / max send 256KiB / max buffer 4MiB） | 内存 append + 泵批量 sendall；缓冲超 4MiB 丢新；OSError 置 failed | 绿 | u0_capacity_params.py:119-125；u0_http_bridge.py:3114-3199 | 无 | 无 |
| BRG-127 | 桥 | 背压 | 有界 dropping 队列 delta 丢弃 | 满时丢 delta（计数），终态/控制永不丢且保持 FIFO | 未测 | u0_http_bridge.py:2923-2950 | 无 | 无端到端测（sseDeltaDrops 未测） |
| BRG-128 | 桥 | 背压 | touch 端点限流（1s 滑窗，缺省 5/s） | 超限 202+throttled+droppedTotal（非 429，fail-open 观测语义保留） | 绿 | u0_http_bridge.py:8213-8230 | 无 | 无 |
| BRG-129 | 桥 | 背压 | 槽位解耦 `BRIDGE_SLOT_PARTITION`=on | α/β/γ 槽位解耦；off=旧共享行为（逐案逐字节回退口） | 绿 | u0_capacity_params.py:153；u0_http_bridge.py:8496-8522 | 无 | 无 |
| BRG-130 | 桥 | 背压 | SS E 写超时 `SSE_SEND_TIMEOUT_S`=15s | 客户端停读时有界写，防阻塞写成无限冻结全局 loop | 绿 | u0_http_bridge.py:3312,8546-8549 | OB-26 | 无 |

---

## G. F5 排队分位 profile + F2 kernel-recv 打点（本轮新增，4 条）

> 二者均为 **add-only 观测**，不改准入/调度语义。F5 经 healthz `bridgeCounters.queueProfile` 暴露（不新增 `/metrics` 端点）；F2 为 `interrupt` 路径日志打点。

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| BRG-131 | 桥 | healthz字段 | `bridgeCounters.queueProfile`（F5 排队分位块） | loopLag/executorWait/admissionWait 的 p50/p95 + count + dropped（最近秩分位、有界样本 1024）；仅观测 | 未测 | u0_http_bridge.py:9336-9348；:8938-8957 | 无 | 本轮新增，无任何测试（grep queueProfile=0）；136 未覆盖 → 净增测设计 |
| BRG-132 | 桥 | 事件帧 | loop-lag 采样器（0.05s 间隔 tick） | 度量全局 event loop 期望定时 vs 实到偏差，喂 `record_loop_lag`；env `EUREKA_BRIDGE_LOOP_LAG_PROFILE=0` 可关 | 未测 | u0_http_bridge.py:281-327 | 无 | 无测；采样器自愈异常路径无覆盖 |
| BRG-133 | 桥 | 背压 | executor/admission 等待打点 | `_acquire_worker_slot` / `_acquire_conn_slot` 记录 acquire 阻塞时长；`process_request` 记录 accept→取槽 admission 等待 | 未测 | u0_http_bridge.py:9589-9606,9650-9660 | 无 | 仅打点，无测 |
| BRG-134 | 桥 | 事件帧 | F2 `bridge-recv` 逐跳计时（interrupt 路径） | interrupt 记录 recv/fwd epoch 戳 + own_ms/total_ms 到 `[eureka-timing] hop=bridge-recv` 日志；不改控制流 | 未测 | u0_http_bridge.py:7278-7294 | R18（性能，非功能案） | 无测（grep bridge-recv=0）；仅 interrupt 一端点接线，其他端点无 recv 打点 |

---

## 三段交接

- **(1) 工程过程**：读组级契约 → 读 `u0_http_bridge.py` 路由表/分派/各 handler/映射/healthz/metrics/error/capacity + `sse_mapper.py` + `u0_capacity_params.py` → 按 schema 逐条填入 → 扫测试目录定状态 → 落盘本档。
- **(2) 交接状态**：桥面枚举 = 已闭合（本条），组级合成（`SEM_BASELINE.md` / `SEM_GAP_vs_136.md`）为下一步（owner=面-E leader）。
- **(3) 最终结果**：见下「统计」与「关键缺口 Top 10」。

---

## 统计

| 指标 | 值 |
|---|---|
| 条目总数 | 134 |
| 端点条数（API） | 54（BRG-001..054） |
| 事件映射条数 | 25（BRG-055..079，含 DELTA 分类 3 + durable 4 + TYPE_MAPPERS 9 + control 2 + 内部 1 + 队列/写泵/重放/定向投递 6） |
| healthz 字段条数 | 22（BRG-080..101；queueProfile 归 §G） |
| 错误帧条数 | 7（BRG-102..108） |
| 裁决路由条数 | 9（BRG-109..117） |
| 背压/容量条数 | 13（BRG-118..130） |
| F5/F2 条数 | 4（BRG-131..134） |
| 状态-绿 | 111 |
| 状态-黄 | 15（BRG-009, 011, 016, 038, 039, 040, 050, 051, 052, 053, 067, 068, 069, 100, 116） |
| 状态-红 | 0 |
| 状态-未实现 | 0 |
| 状态-未测 | 8（BRG-075, 076, 089, 127, 131, 132, 133, 134） |
| 与 136 案有映射的条目 | 77（有 case id 命中） |
| 与 136 案无映射（`无`） | 57（f26/f28/f35/f37/f42 新面 + F5/F2 性能观测 + URSL/幂等/derived children 等） |

> 口径说明：黄/未测的精确集合以下方「状态分布按 id」为准（避免人工加减误算）。

**状态分布按 id（精确）**
- 绿（111）：其余全部未列入下行的条目。
- 黄（15）：BRG-009, 011, 016, 038, 039, 040, 050, 051, 052, 053, 067, 068, 069, 100, 116。
- 未测（8）：BRG-075, 076, 089, 127, 131, 132, 133, 134。
- 红（0）/ 未实现（0）：无。

---

## 关键缺口 Top 10（供合成 `SEM_GAP_vs_136.md`）

1. **F5 queueProfile 完全无测（BRG-131）**：本轮新增 p50/p95 分位块，`queueProfile`/`loopLag`/`executorWait`/`admissionWait` 全 0 测试命中；136 未覆盖 → 需新测设计（红先证两跑制）。
2. **F2 bridge-recv 仅 interrupt 一端点接线、无测（BRG-134）**：`[eureka-timing] hop=bridge-recv` 只在 interrupt；prompt/state/message 等主路径无 recv 打点且无测试；R18 性能结论缺逐跳证据。
3. **有界 dropping 背压无端到端测（BRG-075/076/127/089）**：delta 丢弃 + 终态旁路 + `sseDeltaDrops` 计数均未验证；G16/F702 背压删除语义无机械证据。
4. **`part.text.delta` 分类与 durable 映射语义张力（BRG-069 vs 072）**：它既被列为「可丢弃 delta」又被 `_DurableTextMapper` 以「ended 前不丢」处理；高负载下可渲染文本可丢性无判据、无测。
5. **HSG 面数据源未接线（BRG-050 hsg/anchor on_hold + BRG-051/052/053 仅单项测）**：anchor 503 骨架在但 `anchor_snapshot` 未接；snapshot/pending/injection 无生产级验证。
6. **治理观测端深语义缺测（BRG-009 cross-section / BRG-011 checkpoint / BRG-016 child interrupt）**：仅路由存在级测，无「做到哪了/锚点落盘/停全停幂等」深语义机械验证。
7. **HSG signal/header 只读面仅路由测（BRG-038/039/040）**：latest/log/header-context 无端到端行为判据。
8. **f26/f28/f35/f37/f42 新面 136 零覆盖**：mode(get/apply)、madoka state、revert/unrevert/summarize/fork、URSL undo/recovery、idempotency/ledger、u6/signal、session list 等均为黄金基线**净增项**，需新测设计。
9. **`/metrics` 端点不存在（设计现状）**：F5 分位仅经 healthz 暴露；若外部监控期望 Prometheus `/metrics`，属未实现（当前非缺口，需与需求对齐）。
10. **`hsg.leaf_provider` 仅出现性无测（BRG-100）**：组合根装配后才出现的 add-only 键，无装配/未装配两态断言。

---

> 未闭合项 / 回退点：本档为只读枚举产物；如需二次核对，回退源 = `u0_http_bridge.py` 路由表（:6137-6281）+ `_BridgeServerMetrics`（:8961-9349）。合成与差距矩阵见 `SEM_BASELINE.md` / `SEM_GAP_vs_136.md`（owner=面-E leader，非本叶越级闭合）。
