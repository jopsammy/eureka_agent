# Debug vitest logger mock（已闭合归档）

> **归档注记（2026-09-04 锚点优化）**：本文件自工程根目录移入。原 [OPEN] 状态已不反映现状——vi.mock('@logger') 问题已于 2026-08-26 定论并修复（rolldown-vite 根因 + alias 替换方法论，固化 AGENTS.md §4.9；详见 20260826_模块0_回退rolldown-vite与主进程测试重设计.md）；尾部遗留的 renderer Hook 问题（React 双实例）已定论环境级不可用并转 Vitest Browser Mode 路线（§7.4 五场景已补测闭合）。归档保真，原文如下。

状态：[OPEN]（原始记录时点；实际已闭合，见上注）
会话目标：定位并修复 Vitest 中 `vi.mock('@logger')` 无法阻断真实 `LoggerService` 加载的问题。

## 现象

- `vi.mock('@logger')` 未能阻断 `LoggerService.getInstance()`。
- `pool: 'threads'` 下出现 worker thread 限制错误。
- `pool: 'forks'` 下可继续暴露真实 LoggerService 的 Electron/Winston 依赖问题。
- `vi.mock('winston')`、`vi.mock('electron')` 的行为与别名 mock 不同。

## 假设

1. mock 注册 ID 与被测导入解析 ID 不一致。
2. 相对路径导入绕过 `@logger` 别名 mock。
3. setup mock 与测试文件 mock 存在作用域或优先级冲突。
4. rolldown-vite 的路径别名 mock transform 存在可复现缺陷。
5. worker pool 只是放大症状，不是 mock 失效根因。

## 证据记录

| 阶段 | 证据 | 结论 |
|---|---|---|
| pre-fix | `vi.mock('@logger')` 加载到替身，但本地模块 mock 整体不生效；`vite@7.3.0`（rolldown）存在于 Vitest peer 链 | 确认工具链问题 |
| post-fix | 普通 `vite@7.3.6` + Vite peer 统一后，主进程 `SessionService` 与传输层回归通过 | 主进程问题已修复；renderer Hook 问题独立存在 |

## 修复记录

- 移除 `rolldown-vite@7.3.0` 的项目依赖与 pnpm override，恢复普通 `vite@7.3.6`。
- 统一 pnpm workspace 中 Vitest 的 Vite peer 到 `7.3.6`。
- 将生产代码中 13 个 LoggerService 相对导入统一为 `@logger`，使模块替身边界唯一。
- 恢复 `vitest.config.ts` 干净配置，删除诊断插件和临时诊断文件。

## 验证记录

- `SessionService.test.ts`: 4 passed。
- 方案 C 主进程回归：ChildSessionCoordinator 9 + GlobalEventStream 2 + governance 5 = 16 passed。
- 合计：4 个测试文件、20 个测试通过。
- `AgentChat.test.tsx` 仍失败于 React 19 Hook dispatcher 不一致；最小 `useRef` renderer 对照同样复现，未将其误报为业务通过。
- 状态：[OPEN]，等待 renderer 测试基础设施修复后继续 §7.4 五场景。（注：§7.4 五场景已于 2026-08-26 经 Browser Mode 路线补测闭合）
