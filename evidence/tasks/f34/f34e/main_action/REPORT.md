# F34-E 主进程动作桥（C-2-B）· 测试与证据

> 日期：2026-10-21
> 变更档：`.trae/documents/20261021_模块0_F34E主进程动作桥.md`
> 范围：终止 / 上级留言动作优先走 Cherry 主进程既有动作链；失败降级核 / 桥。

---

## 一、测试命令与结果

| # | 命令 | 结果 | 日志 |
|---|---|---|---|
| 1 | `python -m pytest modules/模块0_核适配层/test_f34_eureka_guard.py -q` | **17 passed**（原 10 + 新增 7；27s） | `pytest_main_action.log` |
| 2 | `pnpm exec vitest run --project main src/main/services/agents/services/__tests__/F34EMainActionServer.test.ts` | **8 passed**（RC 0） | `vitest_main_action.log` |
| 3 | `pnpm run typecheck:node`（主进程相关腿） | **RC 0** | `typecheck_node.log` |
| 4 | `python -m pytest modules/模块0_核适配层/test_f34_hang_guard_logic.py modules/模块0_核适配层/test_f34_hang_guard_integration.py -q` | **34 passed**（F34-D 回归） | `pytest_f34d_regression.log` |

Python 用例：

| 用例 | 覆盖 |
|---|---|
| E-m1 | 主进程 `/terminate` 优先成功：核 `/terminate` 零调用；`terminatedBy=cherry_main_action` |
| E-m2 | 主进程 HTTP 500 → 降级核；`main_action_fallback` 含 `cause=http_error` / `httpStatus=500` |
| E-m2b | 主进程 §5.5 gate 拒绝（403）→ 记录 `httpStatus=403` / `errorCode=forbidden` 后降级核，不吞 |
| E-m3 | sidecar 缺失 → 降级核；`cause=sidecar_missing` |
| E-m4 | 主进程超时 → 降级核；`cause=timeout`，不伪造 `main_action_ok` |
| E-m5 | 上级留言优先走主进程：桥零调用；`parent_notification_fallback.via=cherry_main_action` |
| E-m6 | 主进程留言失败 → 桥降级；记录 `mainAction.cause=http_error` |

红先证（两跑制）：`red_green.jsonl` = **34 组 RED + 34 组 GREEN**（每组反事实断言先 `AssertionError`，再正向通过）。
器械自检：`selfcheck.jsonl` = **7 案**（E-m1 / E-m2 / E-m2b / E-m3~E-m6），含主进程调用数、核调用数、`terminatedBy`、sidecar 存在性、核 idle 状态。
每案独立运行目录：`main_action/runs/<case>_<ms>/`（lease / sidecar / events / heartbeat / log）。

---

## 二、sidecar 路径与协议

- 路径：`modules/模块0_核适配层/data/logs/f34e_main_action.json`
- 写入方：Cherry 主进程 `app.whenReady()` 后启动的 loopback action server。
- 读取方：`f34_eureka_guard.py` 的 `MainActionClient`（`--main-action-sidecar` 可覆盖）。
- `schemaVersion=1.0.0`、`kind=f34e_main_action`。

| 字段 | 类型 | 说明 |
|---|---|---|
| `baseUrl` | string | `http://127.0.0.1:<ephemeral>`（仅接受 loopback） |
| `token` | string | 32 字节随机十六进制；`Authorization: Bearer <token>` |
| `pid` | number | 主进程 pid |
| `startedAt` | string | ISO 时间 |
| `startedAtMs` | number | epoch ms |

端点（仅 POST）：

| 端点 | 请求体 | 成功响应 | 错误 |
|---|---|---|---|
| `/terminate` | `{sessionId, scope: node\|subtree, actorSessionId?}` | `{ok:true, result:<ClusterTerminateResult>}` | 400 / 401 / 403 / 500 |
| `/parent-message` | `{parentSessionId, text, actorSessionId?}` | `{ok:true, result:<ClusterParentMessageResult>}` | 400 / 401 / 403 / 500 |

错误体：`{ok:false, error:{code, message}}`。403 映射既有 §5.5 gate 拒绝（`FORBIDDEN` / `MISSING_ACTOR`），guard 落 `main_action_fallback`（含 `httpStatus` / `errorCode`）后降级，不吞。

---

## 三、实现文件

| 文件 | 变更 |
|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/F34EMainActionServer.ts` | 新增 loopback action server（token / schema / sidecar / 注入 handler） |
| `cherry-studio-v1.9/src/main/services/agents/services/__tests__/F34EMainActionServer.test.ts` | 新增 8 个主进程单测 |
| `cherry-studio-v1.9/src/main/index.ts` | `app.whenReady()` 启动；`will-quit` 停止 |
| `modules/模块0_核适配层/f34_eureka_guard.py` | `MainActionClient` + 配置 / CLI + 主进程优先与降级 + 事件 |
| `modules/模块0_核适配层/test_f34_eureka_guard.py` | fake main action server + 6 个新用例 + 证据目录 |

未修改：`EurekaAgentService.ts` 既有 `terminateClusterNode` / `sendClusterParentMessage`（只调用）；`public/`；f27 视觉文件；`.trae` 锚点三件套。

---

## 四、未闭合项 / 已知边界

1. **真实 MDLT 未执行**：本轮按指令不启动 dev / 不触真实核；fake 核 + fake 桥 + fake main action server 只证明通道与降级语义。
2. **root 自终止的 §5.5 语义**：root 无父时 actor = root 自身；现有严格祖先 gate 可能返回 403，guard 如实落 `main_action_fallback` 后降级核。若要求 root 也由主进程动作链成功，需要人类裁决「自身 actor 是否放行」。
3. **多实例 sidecar 同路径**：默认路径为单文件，多个 Cherry 实例会互相覆盖（后启动者胜）。F34-E guard 可用 `--main-action-sidecar` 指定实例私有路径；是否把 offset 编入默认路径待后续裁决。
4. **sidecar 写入非原子**：guard 读到半写文件时按 `sidecar_missing` 降级（不伪造），不影响终止覆盖率；如需更强一致性可后续改 temp+rename。
