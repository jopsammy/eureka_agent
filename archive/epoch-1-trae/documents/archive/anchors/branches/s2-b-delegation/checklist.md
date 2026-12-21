# S2-b Checklist

> **对应 spec**：[spec.md](spec.md)
> **闭合判据**：所有复选框勾选 + 红线全部通过 = S2-b 闭合。

---

## L0 数据地基（Task 1 + Task 2）

- [x] Task 1.1: `_STATE` 中存在 `bus_publish_fn` 回调槽位，桥接初始化时注入
- [x] Task 1.2: `_spawn_homura` 注入 `subagent-start` 事件（subagent/ref/childSessionId/task）——`childSessionId` 来自 `handle.session_id`，`parentSessionId` 可为 `null`（治理消费者不持主会话上下文）
- [x] Task 1.3: `request_checkpoint_anchor` 注入 `subagent-finish` 事件（ref/anchorPath/status/decision）——注：发布点在 `_spawn_homura` 内 Homura 完成路径，`request_checkpoint_anchor` 经 `_dispatch_homura` 间接触发（测试验证成对发布）
- [x] Task 1.4: `u0_http_bridge.py` 正确绑定 `bus_publish_fn` 到主线会话总线
- [x] Task 1.5: 单测验证 subagent-start/subagent-finish 事件被发布（pytest 实测 69 passed + 14 subtests）
- [x] Task 2.1: `newMessage.ts` 中 `MessageBlockType.SUBAGENT` 枚举值存在
- [x] Task 2.2: `SubagentMessageBlock` 接口定义完整（含 subagent/ref/childSessionId/parentSessionId/task/anchorPath/status/decision）
- [x] Task 2.3: `EurekaAgentService.ts` 正确映射 subagent 事件为 raw chunk
- [x] Task 2.4: 渲染层 stream callback 创建/更新 SUBAGENT block（subagent-start→writing, subagent-finish→done）
- [x] Task 2.5: SUBAGENT block 持久化落库——重开会话后仍存在（补丁：bulkPut Dexie + fetchMessages 策略 A/B 还原合并）

---

## L1 委派思考链（Task 3）

- [x] Task 3.1: `SubagentBlock` 组件文件存在且可渲染
- [x] Task 3.2: 运行时状态（writing）显示流动动画 + "Homura 正在被委派：..."（代码级✅；动画实际流动效果需运行时目视）
- [x] Task 3.3: 完成状态（done）收起为一行 + 跳转入口可见（代码级✅；视觉呈现需运行时目视）
- [x] Task 3.4: 异常状态（failed）显示"委派异常" + 错误摘要
- [x] Task 3.5: block 渲染分发处正确路由 `SUBAGENT` 类型到 `SubagentBlock`
- [x] Task 3.6: 委派思考链与普通工具块有视觉区分

---

## L2 委派收纳区（Task 4 + Task 5）

- [x] Task 4.1: IPC handler `getSubagentSession` 在主进程注册——内部复用 `fetchKernelSessionMessages` + `kernelMessagesToPersisted`（**不修改底层直连核路径**，该路径迁移归 S3a）
- [x] Task 4.2: 渲染层 `window.api.agentSessionStream.getSubagentSession(sessionId)` 可调用，返回 Cherry Message 数组
- [x] Task 4.3: 边界——子 session pending 时返回已有消息（可空）+ 无对应 session 返回空数组 + 内核不可达返回错误
- [x] Task 5.1: Sessions 侧栏出现【委派（Delegated）】分组（与"我的对话"视觉隔离），数据源为 topic message blocks（filter `type===SUBAGENT`，按 `ref` 去重）
- [x] Task 5.2: 委派分组条目渲染正确（图标按 `block.subagent.kind` 取色 + 名称 + ref + 状态圆点来自 `block.status`）
- [x] Task 5.3: `AgentSessionMessages` 支持 `readOnly` prop——true 时隐藏 `AgentSessionInputbar`
- [x] Task 5.4: 子会话视图通过 `getSubagentSession(childSessionId)` 拉取并渲染 Homura 内部对话（含 Write `.anchors/` 工具调用）
- [x] Task 5.5: 委派思考链跳转入口 → 通过 `ref` 定位侧栏条目 + 进入子会话视图联动正常（代码级✅；点击联动需运行时验证）
- [x] Task 5.6: 空状态——当前 topic 无 SUBAGENT blocks 时分组隐藏（不显示空壳）

---

## 人类闭合审查（Human Closure Review）

> 执行 spec.md §验收 A 的 5 步骤操作序列。

- [x] 步骤①：主线消息流中出现委派思考链（流动"委派中"→收起"已写入"）
- [x] 步骤②：点击跳转入口 → 侧栏委派区高亮对应条目
- [x] 步骤③：进入子会话只读视图——展示 Homura 内部对话/工具调用/锚点判断；输入框不存在
- [x] 步骤④：关闭 Cherry → 重开 → 委派思考链仍在 + 跳转正常
- [x] 步骤⑤（红线）：子会话视图底部无输入控件

---

## 红线

> 任一触发则 S2-b 未闭合。

- [x] **红线 1**：主线消息流中看不到任何委派标记 → 目视：Case 1 运行时主线出现 SUBAGENT block（流动"委派中"）
- [x] **红线 2**：子会话视图有输入框 → 目视：进入子会话视图后底部无 AgentSessionInputbar
- [x] **红线 3**：委派区条目与常规会话混在一起（无隔离） → 目视：侧栏有独立"委派（Delegated）"分组标题
- [x] **红线 4**：子会话内容不由核真实数据驱动 → **DevTools 验证**：(1) 打开 Network 面板 → 进入子会话视图 → 确认 `GET /api/session/<childSessionId>/message` 请求发出；(2) 响应中含 Homura 工具调用（如 Write `.anchors/S2_步N.json`），非纯 L0 摘要。**若无此请求或返回纯摘要==红线**
