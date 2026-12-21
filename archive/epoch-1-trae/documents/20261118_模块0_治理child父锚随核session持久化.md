---
timestamp: "2026-11-18 11:20:00"
issue_id: "模块0-20261118-05"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_kernel_adapter.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/router.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_spawn_parentid_compat.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.kernelMirror.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/SessionService.test.ts"
affected_modules: ["模块0", "模块i"]
---

# 治理 child 父锚随核 session 持久化（SSE 丢弃自愈）

## 第一章：问题分析

### 问题现象

dev-58 新核（PID 24320，kernel 23336）并发 MDLT B run1：父回合终止后，治理 child 的
`subagent-start` SSE 无订阅被丢弃；本地只剩镜像行且 `parent_session_id=null`，左栏为空。

### 影响范围

- 治理三族（Geass / Homura / GN-004）在 prokaryon strict 后端下的子会话父锚归属。
- Cherry `sessions` 镜像行（`registerKernelMirrorSession`）的父锚自愈。
- 不改 `public/`、不改 0/0 契约、不改左栏徽标渲染。

### 根因分析

1. `u0_kernel_adapter.spawn_subagent`：strict prokaryon 且 parentID 非 kernel 形
   （`session_...` 或旧式 `ses_` 大写 id）时**完全省略** parentID
   （`u0_kernel_adapter.py:1856-1866`）⇒ 核侧 `session.created` 无 `parentID`，
   child 核 session 无父锚。
2. 新核 `execution.create_session` 只把 `id/agent/title/parentID/model` 放进
   `session.created.data.info`，**不带 metadata**（`execution.py:376-382`）；
   `SessionState.creation_frame()/frame()/list_row()` 也不投影 metadata
   （`execution.py:210-237`）。
3. Cherry 镜像登记 `extractKernelMirrorPayload` 只读 `info.parentID`，
   `mapKernelSessionRecord` 只读 `r.parentID`，`KernelMirrorRegistration` 无
   `parentCherrySessionId` 字段 ⇒ SSE 丢弃后经 reconcile/heal 登记也无法恢复父锚
   （`EurekaAgentService.ts:8226-8242`、`9154-9172`；`SessionService.ts:158-165`）。

## 第二章：修复方案

### 方案描述

首选方案：**父 Cherry 锚随核 session 持久化**，SSE 丢弃后经读面自愈。

1. `u0_kernel_adapter.spawn_subagent`：strict prokaryon 且 parentID 不是 kernel 形时，
   不发 `parentID`，改发 `metadata.parentCherryId=<原 parentID>`（与既有 metadata 合并；
   不伪造 kernel parent）；kernel 形 parentID 仍原样发送。
2. 新核 `execution.py`：`session.created` 的 `info` 增加安全白名单 `metadata`
   （至少 `parentCherryId`）；`creation_frame()` 同步带 `metadata`，`frame()/list_row()`
   供读面（GET /session/:id、列表）获取；`router.py` 的 `SessionMeta` 同步投影。
3. `EurekaAgentService`：`extractKernelMirrorPayload` / `mapKernelSessionRecord` 读
   `info.metadata.parentCherryId`（兼容 `r.metadata.parentCherryId`）；
   `KernelMirrorSessionInfo` / `KernelMirrorRegistration` 增加 `parentCherrySessionId?`；
   `reconcile` / `heal` / birth 三源透传。
4. `SessionService.registerKernelMirrorSession`：`parentCherrySessionId` 存在时按
   **Cherry sessions.id** 解析父行并设置 `parent_session_id`（优先于
   `parentKernelSessionId`；父行暂缺则保留 null + `configuration.parentCherryId` 待自愈）；
   幂等命中缺锚镜像行可按 `parentCherryId` 补锚。source/name 保持治理分类。

### 替代方案

- 让核接受 Cherry id 作 parentID：违反 prokaryon `SESSION_RE` 契约（400），否决。
- 仅在 Cherry 侧根据 `agent` 猜测父会话：父行不唯一且会伪造归属，否决。

### 风险评估

- add-only 字段（`metadata` / `parentCherrySessionId`）；opencode 路径逐字不变。
- 不改变 `parentKernelSessionId` 既有优先级语义，仅在缺 kernel 父锚时补 Cherry 锚。

## 第三章：实现步骤

- [ ] `u0_kernel_adapter.py`：AgentConfig 增 `metadata`；spawn 省略 parentID 时注入
      `metadata.parentCherryId`（合并既有 metadata）。
- [ ] `execution.py`：`session.created.info.metadata` 白名单投影；`SessionState`
      `creation_frame/frame/list_row` 带 metadata。
- [ ] `router.py`：`SessionMeta.metadata` 字段 + frame 投影 + create/discover/_sync 同步。
- [ ] `EurekaAgentService.ts`：类型字段 + payload/record 读取 + 三源透传。
- [ ] `SessionService.ts`：父锚解析优先 Cherry id + configuration 留存 + 幂等补锚。
- [ ] 红先证测试（adapter / kernel mirror tap / SessionService）→ 转绿。
- [ ] 回归镜像登记 + 会话服务；F40 adapter ≤120s。

## 第四章：预期效果

### 验证方式

- RED：SSE 丢弃（不发布 subagent-start）+ 新核 child `metadata.parentCherryId` +
  mirror 登记 → 修前 `parent_session_id=null`；GREEN → parent = root Cherry。
- 反例：无 `parentCherryId` 不伪造；非治理 source 不误标；父行不存在保留待自愈。
- 重启 dev-58 新核后 `/healthz` + dev 端口 + bridge 健康。

### 回滚方案

逐文件回退上述 add-only 改动；镜像行既有数据不变（只增配置字段）。

## 第五章：最终结果

### 实际修改

- `u0_kernel_adapter.py`：`AgentConfig.metadata`；`spawn_subagent` 省略 parentID 时注入
  `metadata.parentCherryId`（合并既有 metadata）。
- `execution.py`：`_public_metadata` 白名单；`session.created.info.metadata`；
  `SessionState.creation_frame/frame/list_row` 带 metadata。
- `router.py`：`SessionMeta.metadata` + frame 投影 + create/discover/_sync 同步。
- `EurekaAgentService.ts`：`KernelMirrorSessionInfo.parentCherrySessionId`；
  `extractKernelMirrorPayload` / `mapKernelSessionRecord` 读取 metadata；三源透传。
- `SessionService.ts`：父锚优先 Cherry sessions.id；configuration 留存 parentCherryId；
  幂等命中补锚（含父行暂缺保留）。

### 测试结果

- 红先证：适配器 3 项、SessionService 3 项、mirror payload 1 项（修前 FAIL，恢复后 GREEN）。
- GREEN：Python（u0 + kernel metadata + task child 回归）PASS；vitest main
  （SessionService + kernelMirror）2 files / 56 tests passed。
- 重启 dev-58 新核：PID 24320 → 34680，healthz `ok/ready`，23336/8770/5231/9391/23391 均健康。
- 核侧真实探针：creation_frame / state / list 三处 `metadata.parentCherryId` 均命中。
- 证据索引：`test_reports/session_paging_fix/mdlt_0_concurrency/fix_parentcherry/20261118_103049/EVIDENCE.md`。

### 经验教训

- 父锚不能只依赖「事件驱动」：出生帧无订阅即永久丢失；把父锚写进核 session 的持久化
  读面（metadata），使 reconcile/heal 成为第二证据源，符合三选一不变量（对账收口）。
- 治理 spawn 的非 kernel parentID 是「省略即丢失」的静默错误形态，必须在同一 payload
  内换载体承载，而不是丢弃。

### 未闭合项

1. B 三族 live run：dev-58 运行修复前构建；需重建/重启 dev 后由主线程 MDLT 验证左栏 parent。
2. typecheck 仅剩他支线在飞的未跟踪 R15 测试文件错误；本改动自身文件 TS 错误已清零。

