# F3-A 闸门包（写面受限项）

> 执行叶：general（本轮不启 dev）。日期：2026-11-07。
> 依据：`d:/eureka_agent/.trae/specs/s5-finalization/cherry-write-surface.md`（§4.2.1 唯一授权清单）与 AGENTS §4.1.1。

## 一、已交付（授权写面内）

| 文件 | 写面依据 | 内容 |
|---|---|---|
| `modules/模块0_核适配层/u0_mode_control.py`（新） | AGENTS §4.1 `modules/` | 令牌装载/生成/限权、恒定时间校验、append-only 审计 |
| `modules/模块0_核适配层/u0_http_bridge.py` | §4.1 `modules/`；f26 WP5 区段 | `_handle_apply_mode` 令牌门 + 审计/回滚；sidecar `modeControlTokenPath`；启动 seed |
| `modules/模块0_核适配层/test_u0_mode_control.py`（新） | §4.1 `modules/` | A1–A5 + 红先证 |
| `test_reports/f26/f3_ui_only_20261107/**` | 证据域 | 通道 A 适配器证据 + 本闸门包 |
| `.trae/documents/20261108_模块0_F3UI唯一模式通道与测试计划.md` | §4.1 `.trae/documents/` | 变更档 + 测试计划 |

通道 A：F40 适配器 2/2 PASS（GREEN 9 passed + 2 skipped；RED 2/2 AssertionError）。

## 二、闸门项

### 闸门 1：cherry 主进程 IPC handler（必需，未列名）

**需要新增/修改**：

- `cherry-studio-v1.9/src/main/services/ApiServerService.ts`（或新 `src/main/services/` 文件）——注册 `ipcMain.handle('eureka:apply-tier', ...)`，读令牌文件、`POST ${bridgeBaseURL}/api/governance/mode` 带 `X-Eureka-Mode-Token`；
- `cherry-studio-v1.9/src/shared/IpcChannel.ts`——新增 channel 常量（如存在且需扩展）；
- `cherry-studio-v1.9/src/preload/index.ts`——暴露 `window.api.eurekaApplyTier(tier)`。

**证据（为何不能写）**：

- `cherry-write-surface.md` 仅列名 f26 C 组渲染文件（`R/config/agent.ts`、`permissionModeTool.tsx` 等），**无任何 main/preload 文件**；
- `preload/index.ts` 仅 K 组 f39「cluster-subtree-activity 区段」授权，不含模式通道；
- 禁止项 #3：「任何未在上表列名的 cherry 文件——无授权」；禁止项 #4：不得以同目录/同类文件外推。

**待决问题**：是否批准 f26/F3-A 对上述 main/preload 文件的**单次写面授权**（逐文件列名）？

**选项**：

- **A（推荐）**：人类批准逐文件写面（`ApiServerService.ts` 或新建 `src/main/services/EurekaModeControlService.ts` + `preload/index.ts` 的 `eurekaApplyTier` 区段 + `IpcChannel` 常量），下一叶与 `R/config/agent.ts` 同批落地；
- **B**：转交集成叶/主进程 owner 落地（f26 只交片段；`R/config/agent.ts` 与 main/preload 同批）；
- **C**：暂不落地 UI IPC——保持桥令牌门（旧 UI fetch 在新码桥下会 403），F3-A 记未闭合。

### 闸门 2：`R/config/agent.ts` 的 IPC 化（授权内，但与闸门 1 同批）

`R/config/agent.ts` 在 f26 C 组授权内，可改。但当前 `applyTierViaBridge` 是唯一可用的应用路径；若单独改为 IPC、而 preload 尚未暴露 `eurekaApplyTier`，UI 会立即断链。

**本叶处理**：不改 `agent.ts`（保持现状），与闸门 1 同批改；届时保留函数名/签名，内部改为调用 IPC，禁止直接 `fetch`，失败向上抛供 `useToggleTransition.onCommit` 回滚。

### 闸门 3：审计写 `.eureka/config/mode_switch.jsonl`

**冲突**：AGENTS §4.1.1 将 `.eureka/config/**` 的写者登记为 f29，并明确「f26/f28 只读」。

**本叶处理**：按人类选定 F3-A 设计实现（默认路径 `.eureka/config/mode_switch.jsonl`，可用 `EUREKA_MODE_AUDIT_PATH` 覆盖；测试全部用临时目录，**本轮无实际写入**）。

**待决问题**：请登记 f26（F3-A）对该单文件的**单次写授权**，或指定替代落点（如 `modules/模块0_核适配层/data/logs/mode_switch.jsonl`）。

### 闸门 4：旧 UI fetch 路径的切换时序（风险登记，非写面）

桥新码生效后，旧 `applyTierViaBridge`（直接 `fetch`、无令牌）会收到 403。当前共享桥 8770 仍旧进程（未重启），故线上暂不受影响。

**约束**：**不得单独重启共享桥到新码**；必须在 UI IPC 叶落地后同批受控重启，或临时以 `EUREKA_MODE_AUDIT_PATH`/令牌 env 方式在受控窗口验证。

## 三、待决问题汇总（选择题）

1. 主进程/preload 是否批准逐文件写面？→ A 批准 / B 转 owner / C 暂不落地。
2. `.eureka/config/mode_switch.jsonl` 写权？→ A 单次授权 / B 改落模块0 data/logs / C 其他。
3. UI IPC 落地的执行者？→ f26 本车道 / 集成叶 / 主进程 owner。
