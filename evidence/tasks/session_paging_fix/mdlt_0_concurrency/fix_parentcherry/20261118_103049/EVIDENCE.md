# fix_parentcherry 证据索引（2026-11-18）

> 变更档：`.trae/documents/20261118_模块0_治理child父锚随核session持久化.md`
> 时间墙：step30 / case120 / whole300 / stall30；所有正式执行经 F40 唯一入口
> `test_reports/_harness/test_entry_adapter.py`。
> 重载运行器（main vitest / tsgo）经人类授权的 F40 例外：`--rss-limit-mb 1536`
> + `--approval-ref delegation_time_wall_case120_whole300+F40_heavy_runner_rss1536`。

## 1. 根因与改动

治理 spawn 在 prokaryon strict 后端下省略非 kernel 形 parentID，但父 Cherry 锚
无处承载；SSE 丢弃后镜像行无法恢复父锚。修复 = 父 Cherry 锚随核 session 持久化：

| 层 | 文件 | 改动 |
|---|---|---|
| 核适配 | `modules/模块0_核适配层/u0_kernel_adapter.py` | `spawn_subagent`：省略 parentID 时 `metadata.parentCherryId=<原 parentID>`（合并既有 metadata）；kernel 形 parentID 原样 |
| 新核 | `modules/模块i_EurekaProkaryon/session/execution.py` | `session.created.info.metadata` 白名单投影（至少 parentCherryId）；`SessionState.creation_frame/frame/list_row` 带 metadata |
| 新核路由 | `modules/模块i_EurekaProkaryon/session/router.py` | `SessionMeta.metadata` 投影 + create/discover/_sync 同步 |
| 镜像登记 | `cherry.../EurekaAgentService.ts` | `KernelMirrorSessionInfo.parentCherrySessionId`；payload/record 读取；reconcile/heal/birth 三源透传 |
| 会话服务 | `cherry.../SessionService.ts` | 父锚优先按 Cherry sessions.id 解析；configuration 留存 parentCherryId；幂等命中补锚 |

不改 `public/`、不改 0/0 契约、不改左栏徽标。

## 2. 红先证（RED，修前必须失败）

| 层 | 证据 | 结果 |
|---|---|---|
| 适配器 | `red/u0/red_adapter_metadata/` | FAIL：3 失败（parentCherryId 未持久化） |
| 镜像 payload | `red/vitest_payload/` | FAIL：`session.created + info.metadata.parentCherryId → 透传 parentCherrySessionId` |
| 会话服务父锚 | `red/vitest/` | FAIL：3 失败（SSE 丢弃自愈 / 父锚优先级 / 非治理来源） |

红证据为**临时消融**（删除承重行）后跑出，随后立即恢复；见各 stdout/stderr 原文。
GREEN 恢复后重跑见 §3。

## 3. GREEN（修后）

| 套件 | 证据 | 结果 |
|---|---|---|
| Python（u0 + kernel metadata + task child 回归） | `final/py_final/` | PASS：31 passed |
| vitest main（SessionService + kernelMirror） | `final/vitest_final/` | PASS：2 files / 56 tests passed |
| 核会话回归（test_execution + test_task_bash + test_compat_opencode） | `regression/kernel_regression/` | PASS：63 passed |

## 4. 重启 dev-58 新核（精确 PID，不杀 bridge/dev）

- 旧核：PID 24320，`127.0.0.1:23336`（`healthz_before.json`）。
- 精确终止：`taskkill /PID 24320 /T /F`（`kill_24320.txt`），仅本 PID 树；未触碰
  bridge(8770)/dev(28504, 5231/9391/23391)。
- 新核：PID 34680，`healthz_after.json`：`ok=true ready=true port=23336`。
- 重启后端口复查：`23336(34680) / 8770(32832) / 5231 / 9391 / 23391` 均 LISTENING；
  bridge `/healthz` 200、api `23391` 200。

## 5. 真实核路径探针（metadata 读面）

- 脚本：`restart/probe_kernel_metadata.py`，经 F40 适配器执行：`restart/probe/` PASS。
- 结果：`create_status=201`；`frame_metadata_ok / state_metadata_ok / list_metadata_ok`
  全 true（`metadata.parentCherryId=session_probe_root_20261118`）。
- 清理：探针创建的 idle 会话在 dev-58 agents.db 中曾以旧码镜像为
  `source=user, parent_session_id=null`（快照 `probe_mirror_row_before_cleanup.json`），
  已按精确 `id + agent_session_id` 删除（`remaining=0`）。

## 6. 未闭合项

1. **B 三族 live run**：dev-58 运行的是**修复前构建**的 Cherry main bundle；要让
   `registerKernelMirrorSession` 新逻辑生效需重建并重启 dev（本委派未授权）。
   因此 UI 左栏 parent 的端到端验证返回主线程 MDLT；核侧持久化 + TS 单测已闭合。
2. **typecheck 跨支线红**：`tsgo -p tsconfig.node.json` 仅剩两处**未跟踪的 R15 测试文件**
   错误（`EurekaAgentService.r15MirrorTerminal.test.ts:398`、
   `EurekaAgentService.r15Negative.test.ts:135`），属他支线在飞文件；本改动自身文件
   TS 错误已清零（`typecheck2/`）。
3. 真实 provider 未使用（本次仅机制/单元验证，无模型调用）。
