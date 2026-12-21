# URSL P2c 闸门包（返回上级裁决）

> 本批 UI 写面已闭合到「意图构造 + 收据呈现」；以下两项**不在 P2c UI 叶写面**，需上级/owner 处置。未处置前 live 为 `BLOCKED`，不得报假绿。

## G-P2C-1：桥缺 URSL 端点（真实运行断链）

**现状**

- 渲染层 POST `{bridgeBaseURL}/api/session/:sid/undo` 与 `/recovery`。
- `modules/模块0_核适配层/u0_http_bridge.py` 的 `_ROUTES` 只有 `revert / unrevert / summarize / fork / title / delete`，**无 undo/recovery**。
- 因此真实运行会 404/失败；本批 UI 不伪造收据，测试用 helper 与组件 fixture 验证形状/呈现。

**精确路径**：`d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py`

**最小补丁（方案 A，推荐）**

1. 在 `_ROUTES`（约 L2979-L2984）追加：
   ```python
   (re.compile(r"^/api/session/(?P<sid>[^/]+)/undo$"), "POST", "_handle_session_undo"),
   (re.compile(r"^/api/session/(?P<sid>[^/]+)/recovery$"), "POST", "_handle_session_recovery"),
   ```
2. 在 `_handle_session_revert` 附近新增两个 handler：
   - 读取 JSON body（`eureka.undo.intent/1` / `eureka.recovery.intent/1`）；
   - **调用既有 P2a 编排器/编译器**（`modules/模块3_控制面闸门/undo_semantics/orchestrator.py` 的 `execute_undo` / `execute_recovery`，executor 注入 F38 `ControlServer`），**不得在桥内新建第二编译器**；
   - 返回 `eureka.undo.receipt/1` / `eureka.recovery.receipt/1`，或 `eureka.undo.blocked/1`（HTTP 200；blocked 是语义终态，不是传输错误）。
3. 若坚持不新增 `模块0 → 模块3` import（I4/G-C2-I4-1 同类），采用方案 B：单独起 URSL `HttpTransportServer`（`/undo/execute`），把 UI 的 base 指向该端点，并把 intent→plan 的编译放在该服务侧；需配置一源（不得 UI 内编译）。

**归属/令牌**：模块0 = f28 WP2 写面（T3）；跨模块 import 需按既有 I4 口径登记/裁决。URSL UI 叶不越界。

**UI 侧已就绪的契约**

- 请求体 = `UndoIntent` / `RecoveryIntent`（public schema `public/schema/undo/{undo,recovery}_intent.schema.json`）。
- 响应体 = receipt 或 blocked（UI 已兼容直接对象、`{data}`、`{result}`、`{receipt}`、`{recovery_receipt}`、`{blocked}` 包装）。
- `priority=preempt` 位于 `policy.priority`；`policy.mode` 缺省由 kind 映射。

## G-P2C-2：browser include 未登记（A 组集成叶）

**现状**：`cherry-studio-v1.9/vitest.config.ts` 的 `renderer-browser` 项目使用显式 `include` 白名单；新测试文件不在其中，`pnpm test` / `vitest --project renderer-browser` 不会自动执行。

**精确路径**：`d:/eureka_agent/cherry-studio-v1.9/vitest.config.ts`

**最小补丁**：在 `test.projects[renderer-browser].test.include` 数组追加一行：

```ts
'src/renderer/src/pages/home/Messages/__tests__/MessageMenubar.ursl.p2c.test.tsx',
```

**归属**：A 组集成叶（AGENTS §4.2.1），非 P2c UI 叶写面；本批用证据 runner `test_reports/ursl/p2c_ui_20261105/vitest.p2c.config.ts` 完成执行与红先证。

## 非闸门说明

- **没有新建产品组件文件**：收据/blocked 面板内联在已列名的 `MessageMenubar.tsx`，不触发「新组件不在 H 组」授权问题。
- **i18n**：仅在 `messageMenubar.eureka.undo.*` 追加 key，符合 H 组 `messageMenubar.*` 追加边界；`i18n:check` rc=0。
- **未起 dev / 未碰共享核桥 / 未 git**：live MDLT 未执行，四值 = `BLOCKED(no_bridge_route)`（前置不满足，不注入）。
