---
timestamp: "2026-10-18 22:30:00"
issue_id: "模块0-20261018-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/apiServer/utils/index.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/__tests__/OpenCodeKernelManager.providersReadFailure.test.ts"
affected_modules: ["模块0"]
---

# P1：provider 读取失败 fail-close（f24 攻坚批）

## 第一章：问题分析

- **问题现象**：f24 台账 c 类 P1——`OpenCodeKernelManager.providersReadFailure.test.ts` 持续红：Redux 读取失败时 `ensureReady` resolve `{restarted:false, providers:0}` 而非 reject。
- **影响范围**：核启动/模型选择路径；读取失败窗口期带病运行（核缺 provider 配置）。
- **根因分析（本轮复核）**：**产品源码已 fail-close**——`apiServer/utils/index.ts:60-72` catch 已抛 `Provider 配置暂时不可读…(provider config temporarily unreadable)`（2026-08-27 修复在案）。现存红为**测试侧 mock 未生效**：`vi.mock('@main/services/ReduxService')` 在本机 rolldown-vite 下对路径别名拦截失效（AGENTS §4.9 同族前科），`reduxService.select` 走真实现返回空 → 得到 `providers:0`。属**a/b 类夹具问题**，非再次产品缺陷。

## 第二章：修复方案

- 测试改用 `vi.spyOn(reduxService, 'select')`（真实模块对象方法替换）注入 reject/resolve，不经别名 mock；保留两用例语义（失败关闭 / 真·空列表不误伤）。
- 替代方案：vitest alias 替换（已在主进程 project 用 `@logger` 先例，但本用例只需方法 spy，最小改动）。
- 风险评估：低；仅测试文件。

## 第三章：实现步骤

- [x] 改 `OpenCodeKernelManager.providersReadFailure.test.ts`：去 `vi.mock('@main/services/ReduxService')`，改 `vi.spyOn(reduxService,'select')`（import 真实模块）
- [x] 复跑该文件（期望 2/2 绿）；红先证：反事实（spy resolve [] 时断言 reject）应失败
- [x] 复跑同类 `OpenCodeKernelManager` 测试回归

## 第四章：预期效果

- 验证方式：`pnpm vitest run --project main src/main/services/__tests__/OpenCodeKernelManager.providersReadFailure.test.ts`（经 Python subprocess）。
- 回滚方案：改前快照回退。

## 第五章：执行结果（2026-10-19 回填）

- **复核补充（实际根因，比第二章更完整）**：除 `vi.mock('@main/services/ReduxService')` 别名拦截失效外，主进程 vitest project 还把 `@main/apiServer/utils` 直钉替身（`tests/__mocks__/apiServerUtils.ts`，AGENTS §4.9/F20 批 3），故 manager 拿到的是恒返回 `[]` 的替身，真实 `getAvailableProviders` 根本未进入链路。修复因此为**双缝收敛**：① 替身导出的 `getAvailableProviders` 经 `mockImplementation` 转发到相对路径加载的真实实现（`../../apiServer/utils`，不经别名）；② `reduxService.select` / `CacheService.get|set` 用 `vi.spyOn` 注入。
- **产品源码核对**：`src/main/apiServer/utils/index.ts:60-72` 已 fail-close（抛 `Provider 配置暂时不可读…(provider config temporarily unreadable)`），产品文件本轮零改动。
- **复跑数字**：改前 1 failed | 1 passed（2）；改后 2 passed（2）；同类回归 5 文件 28 passed（28）。
- **红先证**：第一用例 spy 反事实改 `mockResolvedValue([])` → `AssertionError: promise resolved "{ restarted: false, providers: +0 }" instead of rejecting`（`_p1_redfirst.txt`）；恢复后重跑 2 passed（`_p1_after2.txt`）。
- **最终哈希**：`2d0f64269dd1c4043f96beedbac7da742541a7f733a48abcf923962ce36db9c1`（SHA256）。
- **证据与复算**：`test_reports/f24/close_gap/cherry_sync_result.md`。
- **经验教训**：主进程测试的别名替身（config 级 `resolve.alias`）会先于 `vi.mock` 生效；断言「真实链路」时必须显式转发到相对路径真身，不能只看 `vi.mock` 是否写了。
