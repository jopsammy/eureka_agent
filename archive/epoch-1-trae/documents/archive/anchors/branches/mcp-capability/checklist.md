# MCP 客户端能力 · checklist

> 证据面：闭合判据 → 独立证据映射 / 双通道 / 硬闸门 / 停手条件。
> 四值：PASS / FAIL / BLOCKED / UNDECIDABLE（不得压扁）。

## 1. 闭合判据（C0–C7 + G2）

| # | 判据 | 通过标准 | 证据 |
|---|---|---|---|
| C0 | 四锚已读 | 主线程/各叶在首个实质动作前读 `spec/topology/tasks/checklist` 原文并记录 | note/current-note 记录 |
| C1 | 配置契约 | 缺省/合法/非法/原子写/覆盖路径测试 PASS | `test_mcp_config.py` 输出 |
| C2 | 客户端协议 | stdio 与 remote 的 initialize/list/call/超时/关闭均 PASS；子进程回收 | `test_mcp_client.py` + PID 清单 |
| C3 | 工具面注入 | enabled 工具出现在 turn tools；disabled/错误不出现；hub 不可用不阻断 | `test_mcp_dispatch.py` 等 |
| C4 | 调用路由 | 成功/工具错误/超时/未知工具四类结果正确 | 同上 |
| C5 | API + 桥 | GET/PUT/reload/test 状态码与信封正确；桥 add-only 不破坏冻结表 | `test_mcp_api.py` + 桥测试 |
| C6 | 前端管理面 | 页面可增删改/开关/测试/保存/重载；错误显式；i18n 三语齐 | renderer/main 测试 + UI 证据 |
| C7 | 端到端与卫生 | 真实核+桥+真实 MCP server：agent 真实调用并落 `tool.call/tool.result`；无可见窗；退出无残留 | MDLT 案卷 + 进程清单 |
| G2 | 全局锚点同步 | `current-note.md` 七字段更新；四锚终态；变更档结果章节完整 | `current-note.md` + 变更档 |

## 2. 独立证据映射

| 判据 | 独立证据 | 采集方式 |
|---|---|---|
| C1–C5 | pytest 输出（run-scoped 日志） | 经 `test_entry_adapter.py` 或 pytest 直接记录（注明入口） |
| C6 | 主进程/渲染测试输出 + 类型检查 | 经唯一入口适配器 |
| C7 | MDLT manifest/run 目录、SSE 事件摘录、PID/RSS、MCP 调用记录 | `test_reports/mcp/<run>/` |
| G2 | current-note 首屏 + 四锚 diff/时间戳 | 主线程写入后复核 |

### 已采集证据（2026-12-10）

| 判据 | 证据 | 结果 |
|---|---|---|
| C1–C5 | `test_reports/mcp/kernel/*`、`test_mcp_bridge_routes.py` | 核 38 passed / 桥 35 passed |
| C6 | `test_reports/mcp/frontend/20261210_F_frontend_evidence.md`、`20261210_F_bounded_poll_evidence.md` | main 10 / renderer 28 passed；typecheck 本变更零错 |
| C7（后端） | `test_reports/mcp/integration/20261210_mcp_integration_v1/` | 真实核+桥+真实 stdio MCP+确定性 fake provider：`tool.call`→`tool.result` PASS；进程回收 PASS |
| C7（UI） | `test_reports/mcp/ui/20261210_offset350_ui_r2/` | 添加/测试/保存自动 connected（1.77s）/禁用/重启用/删除 PASS；无 MCP console 错误 |
| G2 | `current-note.md` 2026-12-10 MCP 段 | 已写入（待最终复核） |

### GN-004（2026-12-10）

- 结论：**CAUTION-PASS**（无 HARD / 无 SOFT_BLOCK；独立复跑核 45 passed）。
- 观察项：① 受限 `allowed_tools` agent 仍可调用 MCP（与「启用即全允许」一致，治理边界扩张，需人类知悉）；② 文档元数据/交接状态已按本轮回填；③ 通道 B 用确定性 fake provider（真实 deepseek-flash 未驱动）；④ 优雅关机未直证（PID 树回收+无残留已证）；⑤ 打包 `mcp` SDK 入库 defer。
- 事务：`mcp-capability-20261210`（GN-004 子会话 `ses_izae4ou6xnfozqt7pa4dyvyl`）。

## 3. 双通道

- **通道 A（机械化）**：pytest（核/桥/配置/客户端/路由）+ 主进程/渲染单元测试；覆盖 C1–C6。
- **通道 B（MDLT）**：真实内核 + 桥 + 真实 stdio/HTTP MCP 测试服务器；提示词注入让 agent 调用 MCP 工具；逐环判据；覆盖 C7。
- 两通道全绿才可提呈人类活测；任一通道未跑通不得宣称闭合。

## 4. 硬闸门

1. 不写 `public/**`（无 s0601）。
2. Cherry 写面必须先在 `cherry-write-surface.md` 有 AS 行（逐文件）；未列名文件不动。
3. 不引 claudecode / `CodeToolsService.run()` / 23333；不改共享核/桥生命周期。
4. stdio MCP 子进程必须 `windowsHide`，退出按 PID 精确回收；禁止按名杀。
5. 环境/headers 秘密不得写入日志或证据。
6. 单次测试 ≤5min；MDLT 单案 ≤120s、整轮 ≤300s；超时=停手收口。
7. 任何 BLOCKED/UNDECIDABLE 不得写成 PASS/FAIL 产品结论；证据缺失不得 PASS。
8. 未过 G2 不得宣称全局闭合。

## 5. 停手条件

- 官方 `mcp` SDK 不可用且无法降级 → 标 `BLOCKED(mcp_sdk_missing)`，反馈人类（不静默实现第二协议栈）。
- 内核 API/桥契约与前端实现漂移 → 停手回主线程裁决（不单方改契约）。
- MCP 子进程无法精确回收 / 出现可见窗 → 立即停手，按 §4.15/§4.16 清理并上报。
- 端到端调用不出现 `tool.call/tool.result` 或结果不符 → `FAIL`，回派 K/F；不得以 UI 点选替代。
- 资源门（avail <6144MB / 进程 RSS >1GB）触发 → 停止、清理、上报。

## 6. 闭合声明模板

```
MCP 客户端能力：C0–C7 + G2 = 已闭合（program-level）
证据：test_reports/mcp/<run>/（A 通道 ...；B 通道 ...）
残余：<无 / 列表>
未闭合项：<无 / 列表>
```
