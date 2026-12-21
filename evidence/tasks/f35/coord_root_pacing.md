# F35 root_pacing 跨支线接线——协同锚点（先落）

> 角色：F35「root_pacing 跨支线接线叶」
> 日期：2026-11-09
> 状态：代码级进行中；**本轮不重启任何共享实例**。

## 1. 人类授权

- 人类已显式授权 **跨支线最小方案**：把 F34-E root 自动起搏事件接到渲染层并触发
  `root_pacing` 音（P-12）。
- 约束：**加法式改动**；不得重启共享桥 8770 / 共享核 4096 / 人类 Cherry 23333；
  不得改动既有语义行为（既有 U6 四桶语义、既有路由、`CodeToolsService.run()`、
  claudecode、V1–V4 音频/manifest/REVIEW、`public/**`、rules/AGENTS、current-note、
  DECISION_SHEET 均不动）。
- 本轮只落**代码 + 测试证据**；部署生效需**协同窗口**（见 §5）。

## 2. 受影响共享面

| 共享面 | 变更性质 | 本轮动作 |
|---|---|---|
| 桥 `modules/模块0_核适配层/u0_http_bridge.py`（共享桥 8770 代码面） | **加法**：新增一条受限路由 `POST /api/u6/signal` + handler；不改既有路由/handler | 只改代码，**不重启 8770** |
| F34-E `modules/模块0_核适配层/f34_eureka_guard.py` | **加法**：`BridgePromptClient.publish_signal` + delivered 分支发布 root_pacing 信号 | 只改代码；既有起搏主流程行为不变 |
| Cherry 主进程转发 `SessionStreamBus.ts` / `EurekaAgentService.ts` | **零改动**：复用既有 `u6_signal.v2.published` → `eureka-u6-signal` 通道 | 只读确认，不改 |
| 渲染层 `soundscape/adapters.ts` | **加法**：快照增 `notificationIds`，新增 root_pacing 触发环（kind 白名单） | 只改适配器与测试 |
| U6 信号呈现 `U6SignalPresenter.tsx` | **零改动**：notification 无 `content` 时已跳过 toast | 只读确认 |

## 3. 方案（最小加法）

1. 桥新增 `POST /api/u6/signal`：
   - 鉴权沿用既有机器令牌惯例 `X-Eureka-Mode-Token`（`_mode_control.verify_token`），
     不新增全局鉴权语义；
   - 最小校验：`signal_id` / `signal_type` / `session_id` 非空，`signal_type` 属四枚举；
   - **白名单**：仅接受 `signal_type=notification` 且 `payload.kind=root_pacing`；
   - 通过 `_sse_bus_publish_sync(session_id, {type:"u6_signal.v2.published", id:signal_id, data:signal})`
     注入目标会话 SSE（与 `_u6_delivery_channel` 同信封，复用定向→全局→待投三层保证）。
2. F34-E `BridgePromptClient.publish_signal(signal)`：从 `bridge_instance.json` 读
   `bridgePort` 与 `modeControlTokenPath`，POST 新路由；失败**不抛断**起搏主流程，
   只返回 outcome 并计数登记。
   - 在 `_attempt_root_repacing` 的 `root_repacing_result` **delivered=true** 分支发布：
     ```
     {"signal_id":"root-pacing:<root_id>:<attempt>:<at_ms>","signal_type":"notification",
      "level":"L2","session_id":"<root_id>","parent_session_id":null,
      "payload":{"kind":"root_pacing","attempt":<n>,"root_session_id":"<root_id>"},
      "created_at":"<ISO>"}
     ```
   - **不设 `content`**（避免 U6 toast）。
3. 渲染层 `adapters.ts`：快照追加 `notificationIds`（读 `state.u6Signal.notifications`）；
   新 signal 且 `payload.kind==='root_pacing'` → `emit('root_pacing', 'root-pacing:'+signal_id)`；
   沿用 `isFreshSignal` + dedupeKey 幂等。
4. toast 处置：`U6SignalPresenter` 对 notification 无 `content` 已跳过 toast（第 101–102 行），
   **不改 presenter**，选最小改动路径。

## 4. 回退

- 回退粒度 = 文件级：桥新增路由/handler、guard `publish_signal` + delivered 分支、
  adapters 新增快照环、对应测试。均为**纯加法**，回退 = 删除新增块即可；
  不改动既有路由/handler/U6 四桶语义，删除新增块后行为与接线前一致。
- 无数据/契约迁移，无 `public/**` 变更，无不可逆路径。

## 5. 部署（协同窗口）

- 代码落盘**不等于部署生效**：桥是长驻进程，新路由需**重启共享桥**才可被调用；
  F34-E guard 若为长驻进程亦需重启加载 `publish_signal`。
- 重启共享桥 = 影响全部支线（会话面重置）⇒ 必须走跨支线协同窗口，**不在本轮执行**。
- 本轮交付口径：**代码级完成、测试在临时端口/临时实例内 PASS；共享桥重启窗口待主线程协调**。

## 6. 不改他支线锚点

- 不修改 `f34/`、`s5-finalization/` 等共享锚点；共享锚点路由留主线程处理。
- 证据落点：`test_reports/f35/root_pacing_wiring/**`（本文件同目录树）。
