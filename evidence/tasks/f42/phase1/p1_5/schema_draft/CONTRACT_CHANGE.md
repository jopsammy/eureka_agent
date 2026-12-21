# 后端口协议契约变更草案（P1.5 / FC4）

- 状态：**未闭合（等 s0601 + [V5]；本草案仅落证据面，未写入 public/schema）**
- 判据：FC4（P1.5 后端口双向 + 无 decision 类）
- 日期：2026-11-26
- 提案权威落点（待批）：`public/schema/surface/surface_protocol.schema.json`
- 本草案路径：`test_reports/f42/phase1/p1_5/schema_draft/surface_protocol.schema.json`

## 1. 变更性质

- 新增（NEW）跨进程公开契约：模块16 TUI 表面后端口协议帧。
- 传输形态：UTF-8 JSON，一行一帧（`\n` 分隔）；schema 校验单帧解码结果。
- 语义基准：opencode TUI 旁路控制/观测面；**业务仍走桥**，本协议不新建第二桥、不承载第二真相。
- **裁决禁传**：`decision` 命名空间（`decision` / `decision.*`）在 schema 中**不存在**；实现层对其与任何未知类一律 `Err` 拒绝。父、子均无法经此后端口产生裁决。

## 2. 消息类（闭合 allowlist，8 项）

| 类 | 方向 | 说明 |
|---|---|---|
| `surface.spawn` | 父→子 | 请求/确认 spawn 表面 |
| `surface.attach` | 父→子 | 附件/接管已存在表面 |
| `surface.navigate` | 父→子 | 视图/深链跳转 |
| `surface.resize` | 父→子 | 终端尺寸变更 |
| `surface.observe` | 父→子 | 请求观测快照 |
| `surface.close` | 父→子 | 关闭表面 |
| `surface.state` | 子→父 | 状态回报（子→父） |
| `surface.human_notice` | 通知 | 仅通知，**非裁决** |

显式声明：`x-forbidden-class-namespaces = ["decision", "decision.*"]`。

## 3. semver 建议

- 草案期：`0.1.0-draft`（未固定，禁止下游按权威消费）。
- 若 [V5] 批准落 `public/schema/`：首发 **`1.0.0`**（NEW 契约，MAJOR 基线）。
- 后续：新增可选类 = MINOR；删除/改名类、收紧必填 = MAJOR；描述/方向注释修正 = PATCH。

## 4. 影响面（消费者）

- 模块16 自身：`src/surface/{protocol,server,client}.rs`（本叶实现，P1.6 `retarget.rs` 不属本契约叶）。
- 上层父方（GUI / 另一 TUI / agent 编排）：以父端身份发送 `surface.*` 六类、接收 `surface.state`。
- 观测/编排面与 Phase 2 接线（P2.x）：只读消费本协议，不新增裁决通道。
- 与桥（8770）/ 核（4096）**无契约交叠**；后端口独立 loopback。

## 5. CHANGELOG 文案（拟）

```
## surface_protocol 1.0.0
- NEW: 模块16 TUI 后端口帧契约（newline-delimited JSON）。
- 消息类 allowlist（8）：spawn/attach/navigate/resize/observe/close/state/human_notice。
- SECURITY: schema 层不存在任何 decision 类；decision/decision.* 与未知类一律拒绝。
- `surface.state` 为子→父；`surface.human_notice` 仅通知，非裁决。
```

## 6. 未闭合项与前置

1. **s0601 适配 + [V5] 人类裁决未发生** → 本契约**未固定**，不得写入 `public/**`。
2. 版本号（`1.0.0`）待 [V5] 确认；当前 schema 草案标 `0.1.0-draft`。
3. 通道 B（真实双实例注入 navigate/observe、发送 decision→拒绝）**当前不可判定**：无第二 TUI 实例装置 + `f42.p15.surface` manifest 未登记。
4. 方向约束目前为协议元数据（`x-class-direction`），未在解码层强制（解码端无法得知发送方角色）；若需强制，在父/子端按 `SurfaceContext` 角色校验，属后续增强，非本叶闭合判据。
