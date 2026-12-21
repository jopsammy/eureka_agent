---
timestamp: "2026-11-13 09:12:00"
issue_id: "模块0-20261113-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/__tests__/OpenCodeKernelManager.r13_5.test.ts"
  - "d:/eureka_agent/test_reports/f34/r13_5/wiring_fix/p3/run_vitest_r13_5_p3.py"
  - "d:/eureka_agent/test_reports/f34/r13_5/wiring_fix/p3/run_typecheck_r13_5_p3.py"
affected_modules: ["模块0"]
---

# cherry 主进程 prokaryon 后端门（F701 / R13.5 · 叶 P3）

## 第一章：问题分析

**问题现象**：dev-51 以 `EUREKA_BRIDGE_PORT=8771`（bridge backend=prokaryon → 新核 23336）运行时，
会话/核 base 已走新核（新会话在 23336 返回 200、旧核 4096 返回 404），但 dev 日志仍出现

```
[OpenCodeKernelManager] shared kernel healthy — attached (attach-only; no spawn/kill) { port: 4096 }
```

（`test_reports/f34/r11/harness/dev51_r11_stdout.log:1070210`，08:42:45 与 08:48:38 / 08:49:12 三次复现）。
即 A0-wiring 的「旧核不在路径」未完全成立。

**影响范围**：cherry 主进程 `OpenCodeKernelManager`（`EurekaAgentService.runInvocation` 每次调用前
`ensureReady()`）→ 旧核 4096 的 attach 探测与旧核全局 config 同步；prokaryon 模式下这些动作全部为越界触碰。

**根因分析**：`OpenCodeKernelManager` 不知道 `EUREKA_KERNEL_BACKEND` 的存在——
`ensureReadyInternal()` 无条件执行 `syncAllProviders()`（写 `~/.config/opencode/opencode.json`）→
`applyMadokaProductionConfig()`（madoka 编译落旧核 config）→ `ensureRunning()` →
`ensureAttachedSharedKernel()`（`GET <kernelPort>/api/health` 健康即 attach），
`kernelPort()` 按 D15 解析 lease / canonical 4096。于是 prokaryon 模式下仍 attach 旧核 4096。
（file:line 基线：`ensureAttachedSharedKernel` 的 attach 分支与 `ensureReadyInternal` 的无条件 provider 同步。）

## 第二章：修复方案

**方案描述**：在 `OpenCodeKernelManager` 增加**显式后端门**，口径与 U0 `u0_kernel_adapter.kernel_backend()`
逐字一致（`EUREKA_KERNEL_BACKEND` trim + 小写 === `prokaryon`）：

- `ensureReadyInternal()` 首行门控：prokaryon → 不 `syncAllProviders`、不 madoka 编译、不 reload、
  不 spawn、不 attach、不探测 4096；返回显式 prokaryon 句柄
  `{ restarted:false, providers:0, backend:'prokaryon', baseUrl, skipped:true }` + 一条 info 日志。
- `ensureRunning()` / `restart()` 入口同门（防御性：即使被直接调用也不触碰旧核）。
- 缺 `EUREKA_KERNEL_BASE_URL`（含空白）→ **fail-closed 抛错**，绝不回落 canonical 4096。
- `EUREKA_KERNEL_BACKEND` 缺省 / `opencode` / 未知值 → 既有行为**逐字不变**（返回形状不新增字段）。

**替代方案**：① 在 `EurekaAgentService` 调用点判断 backend 并跳过 `ensureReady`——否决：核管家的
自保职责应在其自身，调用点分散（IPC `Kernel_EnsureReady` 亦直调）；② 仅跳过 attach、保留 provider
同步——否决：prokaryon 下旧核全局 config 同属旧核面，且 madoka 编译对 prokaryon 无意义。

**风险评估**：opencode 路径零新增行为（门控不命中即原样执行，既有单测以 `toEqual` 精确断言返回形状）；
prokaryon 路径跳过 provider 同步属预期（provider/model 由 prokaryon 侧
`EUREKA_KERNEL_DEFAULT_MODEL` 承载）；`onReady` 监听者在 prokaryon 下仍收到一次就绪通知（prokaryon 即核，
回填源 `KERNEL_MIRROR_BASE_URL` 同源 `EUREKA_KERNEL_BASE_URL`）。

## 第三章：实现步骤

- [x] `OpenCodeKernelManager.ts`：新增 `KernelBackend` / `resolveKernelBackend()` /
      `resolveProkaryonKernelBaseUrl()` / `KernelReadyResult`（L215-249）
- [x] `ensureReady` / `ensureReadyInternal` 返回类型改 `KernelReadyResult`，首行 prokaryon 门（L332 / L346-351）
- [x] 新增 `skipForProkaryonBackend(stage)`（fail-closed + info 日志 + 显式句柄，L384-408）
- [x] `ensureRunning`（L661-664）/ `restart`（L736-739）入口防御性同门
- [x] 新增目标测试 `src/main/services/__tests__/OpenCodeKernelManager.r13_5.test.ts`（5 用例）
- [x] 测试/typecheck 运行脚本（唯一入口适配器 F40）+ 证据落 `test_reports/f34/r13_5/wiring_fix/p3/**`

## 第四章：预期效果

**验证方式**：
- 目标测试单跑（vitest, main project）：5/5 PASS（含红先证变因对照）；
- cherry `typecheck:node`（tsgo, `tsconfig.node.json`）：rc=0，零错误；
- 现场验证（后续 A0-wiring 复跑）：dev 日志不再出现 `attached … { port: 4096 }`，改为
  `kernel backend=prokaryon — skip … { backend:'prokaryon', baseUrl:'http://127.0.0.1:23336', skipped:true }`。

**回滚方案**：删除 `ensureReadyInternal` / `ensureRunning` / `restart` 三处门控与
`skipForProkaryonBackend` 即回到改前行为（opencode 路径本无改动，回滚不影响之）。

## 第五章：实际结果

- 目标测试：`Test Files 1 passed / Tests 5 passed`（vitest 3.2.4，main project，1.14s；
  证据 `test_reports/f34/r13_5/wiring_fix/p3/evidence_rerun2/01_run_vitest_r13_5_p3.py/`）。
- typecheck:node：`tsgo --noEmit -p tsconfig.node.json --composite false` rc=0 零诊断
  （证据同上 `02_run_typecheck_r13_5_p3.py/`）；基线错误 `EurekaAgentService.R9BusContract.test.ts:140`
  在当前代码已不存在（该行内容已变化），故「不得新增错误」成立且基线为空。
- 干净全量复核（`--tsBuildInfoFile` 指向新文件）因进程树 RSS ~1.55GB 超适配器 1536MB 上限被
  `BLOCKED(resource)`（非产品红；两次一致），以官方增量命令结果为准。
- 回归（逐文件单跑）：`u4b` 19/19 PASS、`OpenCodeKernelManager.test.ts` 2/2 PASS、`r92b` PASS、
  `siConfig` PASS；`providersReadFailure` 因进程树 RSS 超限 BLOCKED(resource)（与本改动无交集，
  如实登记，不写成 PASS）。6 文件合并跑 RSS 1560.9MB 超限 → 拆单文件。
- 经验教训：F40 适配器下运行 pnpm 包装的 node 工具会多挂一个 node 进程（进程树 ~+200MB）；
  typecheck 类应经 Python subprocess 直调 `node tsgo.js` 以留在资源护栏内。
- **未闭合项 / 移交（实况前置）**：实测 dev-51 在场进程环境——bridge（pid 41592）有
  `EUREKA_KERNEL_BACKEND=prokaryon` + base=23336；cherry dev（pid 16712 / 40260）**无 backend 且
  `EUREKA_KERNEL_BASE_URL=http://127.0.0.1:4096`**。故本门在实况中不会自动生效：须由 launcher 把
  prokaryon env 注入 cherry dev 进程树（属 launch wiring / A0 复跑前置，不在本变更写面）。
  在此之前 live 日志仍会 attach 4096，**单测绿证不得当作现场闭合**。
