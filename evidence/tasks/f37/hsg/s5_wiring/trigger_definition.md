# f37 C-HSG-16 S5 · 模块0 四边界触发点定义（近似口径）

> 性质：机器缺口接线说明。**不改写 f37 自有契约语义**；只定义模块0 观测到的边界近似。
> 实现：`modules/模块0_核适配层/u0_hsg_signal.py`；接线：`u0_http_bridge.py`。
> 日期：2026-11-04。共享面：未重启 4096/8770，未写 `public/`、`.anchors`、cherry。

| 边界 | 触发点（精确） | 代码位置 | 去重 / 过滤 | 交付路径 |
|---|---|---|---|---|
| `session_start` | `POST /api/session` 成功后；`session.created` 核事件 | `u0_http_bridge.py:3215`（create）；`u0_hsg_signal.py:observe_kernel_event`（event） | `started_pushed` 按 session id 去重；跳过 `parentID` / 治理族 agent / `(@… subagent)` title | 卡片记录 + `hsg_signal.pushed` SSE；非 OK 卡进入下一次 prompt 注入队列 |
| `session_resume` | 本进程首次向**非本进程创建**的会话发送 prompt | `u0_http_bridge.py:3265` → `u0_hsg_signal.py:prepare_prompt` | `prompted` 按 session id 去重；同进程后续轮次不再触发 | 非 OK 卡直接注入**本轮** prompt；OK 卡只记录 |
| `pre_closure` | 治理上交 `submission_type=GN-004`；或 `anchor.handover_status=已闭合` | `u0_http_bridge.py:3793` → `u0_hsg_signal.py:on_governance_submit` | 每个上交事务一次 | 卡片随 `/api/governance/submit` 结果 `hsg_signal` 字段回传（含 wait=true 终态） |
| `pre_high_risk` | 治理上交 `submission_type=contract`；或权限询问 action ∈ `{bash,write,edit,apply_patch,delete,move,multi_edit}` | 同上；`u0_hsg_signal.py:observe_kernel_event` | 每个上交/询问一次；权限事件额外入下一次 prompt 注入队列 | 上交结果回传；权限事件记录 + `hsg_signal.pushed` SSE |

## 数据源与语义边界

- 卡片由模块13 `signal_api.push.push` 生成；模块0 不重算 fold / meaning / action。
- 当前产品路径没有活跃 `anchor/v1` claim → `leaves=()` → 四边界均为单行 OK（诚实空态）；非 OK 卡的注入/回传路径由测试用真实叶子形状验证。
- `prepare_prompt` 只注入非 OK 卡（OK 卡无 action，注入只会污染每轮 prompt）；注入块以 `[HSG 信号卡 · 模块0 自动注入]` / `[/HSG 信号卡]` 明确分隔。
- 全部失败关闭：模块13 导入/推送/publisher 异常只记录 `errors()`，不阻断 prompt / 治理 / SSE。

## 回退

`EUREKA_HSG_SIGNAL=0` 关闭观察器（`u0_http_bridge.py:5338`）；或删除 `u0_hsg_signal.py` 与接线行。无数据副作用。
