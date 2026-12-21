# 2026-08-07 Cherry API 服务器端口鲁棒性增强

> **类型**：Cherry 参考仓定向改造（人类授权）
> **依据**：2026-08-07 人类在 S1 阶段集成验证时实测发现——dev 实例与正式版/测试服 Cherry 并存时，API server 固定绑定默认端口 23333，端口被占用直接抛 `EADDRINUSE`，智能体页面（Agents）前置依赖 API server 状态，导致页面卡在"请启用 API 服务器"。人类授权增强端口鲁棒性。
> **AGENTS.md 边界**：§4.2 规定 cherry-studio-v1.9「本体零改动；S1 定向改造」。本变更属于运行期故障鲁棒性定向改造，**不触碰** `CodeToolsService.run()`、claudecode、agent 路由等既有改造面。

---

## 一、问题现象

1. 机器上同时运行两个 Cherry 实例（正式版/测试服 + dev 实例），正式版已占用 `127.0.0.1:23333`。
2. dev 实例点「启用并启动 API 服务器」→ 报 `listen EADDRINUSE: address already in use 127.0.0.1:23333`。
3. 根因：`src/main/apiServer/server.ts` 的 `start()` 固定用 `config.load()` 的 port 直接 `listen`，端口冲突时**原样抛错、无自动顺延、无友好提示**；而 renderer 的 Agents 页面（`useAgents.ts` L30-34）在 `apiServerRunning=false` 时拒绝工作。

## 二、改造方案

### 2.1 `src/main/apiServer/server.ts` —— 端口冲突自动顺延

`start()` 改为循环尝试端口：从配置端口开始，遇 `EADDRINUSE` 自动 +1 重试（上限 +20），成功绑定后：
- 若实际端口 ≠ 配置端口，调用 `config.setPort(actualPort)` 同步
- 照常发送 `ApiServer_Ready` 事件通知 renderer
- 全部顺延仍失败，才 reject（错误信息带出占用详情）

### 2.2 `src/main/apiServer/config.ts` —— 新增 `setPort()`

`setPort(port)`：更新内存 `_config.port` 并 dispatch `settings/setApiServerPort` 持久化到 redux——保证 renderer 的 `apiServerConfig.port` 与实际监听端口一致（`useApiServer` 状态栏、`useAgentClient` 的请求 URL 都读它）。

## 三、行为变更

| 场景 | 改造前 | 改造后 |
|------|--------|--------|
| 配置端口被其他进程占用 | `EADDRINUSE` 直接失败，Agents 页面不可用 | 自动顺延到相邻可用端口启动，Agents 页面可用；配置持久化为实际端口 |
| 全部 +20 端口均被占用 | — | 才失败，错误信息列出尝试范围 |
| 无冲突 | 不变 | 不变（仍在配置端口启动） |

## 四、影响面

- **代码**：`server.ts`（start 循环）+ `config.ts`（setPort 方法）
- **renderer**：无改动（复用现有 `ApiServer_Ready` 事件 + redux `setApiServerPort` action，均已存在）
- **测试**：dev 实例启动后 API server 应落在 23334（23333 被正式版占用时）；`/health` 200；Agents 页面不再提示启用
- **回退**：删除两处改动即恢复原行为（参考仓 git 可回溯）

## 五、验证记录（待填）

- [ ] dev 实例重启后 API server 自动顺延端口启动
- [ ] `/health` 返回 200
- [ ] Cherry Agents 页面可用（无"请启用 API 服务器"提示）
- [ ] typecheck 全绿
