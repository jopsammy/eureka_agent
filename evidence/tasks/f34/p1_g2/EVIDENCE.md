# F34 B2 G2 · K-7 terminate + abort 404 + exercise + K-10 · 证据

日期：2026-10-20
执行叶：G2（D1 → D2 → E1 → K-10）

## 一、改动文件（仅范围内）

| 文件 | 改动 |
|---|---|
| `opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts` | + `SessionPaths.terminate`；+ `TerminatePayload` / `TerminateResult`；+ `session.terminate` 端点（error = BadRequest + ApiNotFoundError）；`session.abort` error 补 `ApiNotFoundError`（handler 现可 404，契约必须同步） |
| `opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts` | + `rootSessionID`（parent 链推导，失败/环降级当前 id）；+ `terminate` handler（requireSession 404 → mode!=subtree 400 → owner 推导 → cancelReason{reason:hung,source:arbiter} → promptSvc.cancel → 回执不含 confirmed）；`abort` 先 `requireSession`；注册 `.handle("terminate", terminate)` |
| `opencode/packages/opencode/test/server/httpapi-exercise/index.ts` | `session.abort.missing` 期望 200 → 404；新增 `session.terminate` / `.self` / `.node` / `.missing` 四演练 |
| `opencode/packages/client/src/generated/**` | 仅经 `bun run generate`；**本次生成物无 diff**（见 §三 K-10） |

未触 `public/**`；未 git commit。`g2_source.diff` 为本三文件改动留档。

## 二、红先证（两跑制 + 器械自检）

### 器械自检

- 观测动作确实发生：GREEN 跑显示 `selected=4`（terminate 四案）与 `selected=2`（abort 两案），逐案 PASS；反事实跑逐案 FAIL 且错误来自断言/状态码比较，不是“0 命中”。
- 反事实编辑前后被测文件 SHA256：
  - 反事实前（GREEN 基线）：`C5A984E28A59F4D7CA57A15EEC32E6EB9EA4B5B4F6906A6E7528D454BE9778C8`
  - 恢复后：`C5A984E28A59F4D7CA57A15EEC32E6EB9EA4B5B4F6906A6E7528D454BE9778C8`（一致，证明反事实修改已完全撤回）

### RED（反事实断言，期望失败）

反事实编辑（仅 exercise 文件，运行后已逐字撤回）：abort.missing 期望 200；terminate 成功案断言 `mode === "self"`；self/node/missing 期望 200。

日志：`red_counterfactual_terminate.log` / `red_counterfactual_abort.log`，结果：

```
FAIL session.terminate        Error: CTF terminate receipt should report subtree mode
FAIL session.terminate.self   Error: expected 200, got 400: {"_tag":"BadRequest"}
FAIL session.terminate.node   Error: expected 200, got 400: {"_tag":"BadRequest"}
FAIL session.terminate.missing Error: expected 200, got 404: {"name":"NotFoundError","data":{"message":"Session not found: ses_httpapi_missing"}}
FAIL session.abort.missing    Error: expected 200, got 404: {"name":"NotFoundError","data":{"message":"Session not found: ses_httpapi_missing"}}
EXIT=1
```

### GREEN（正向断言，撤回后重跑）

日志：`green_after_revert_terminate.log` / `green_after_revert_abort.log`

```
PASS session.terminate / .self / .node / .missing   summary pass=4 fail=0 skip=0
PASS session.abort / .abort.missing                 summary pass=2 fail=0 skip=0
EXIT=0
```

## 三、命令与精确结果

| 命令（包目录） | 结果 | 日志 |
|---|---|---|
| `bun typecheck`（packages/opencode） | exit 0，无类型错误 | `typecheck_opencode.log` |
| `bun run generate`（packages/client） | exit 0；`git status` 对 `src/generated`、`src/generated-effect` **无改动** | `client_generate.log` |
| `bun typecheck`（packages/client） | exit 0 | `client_typecheck.log` |
| `bun run check:generated`（packages/client） | exit 0（仅 LF/CRLF 警告，无 diff） | `client_check_generated.log` |
| `bun run test:httpapi`（packages/opencode） | **exit 1**：`pass=212 fail=0 skip=0 missing=1 extra=0`；唯一 missing = `POST /config/reload`（**非本批引入**，见 §五） | `httpapi_full.log` |
| 定向 `--mode effect --include terminate` | pass=4 fail=0（另有同一 missing=1） | `httpapi_terminate_green.log` |
| 定向 `--mode effect --include ".abort"` | pass=2 fail=0（另有同一 missing=1） | `httpapi_abort_green.log` |

### K-10 说明

`packages/client` 的生成契约来源是 `@opencode-ai/protocol` 的 default API（`packages/client/src/contract.ts: makeDefaultApi`），**不包含** `packages/opencode` 的 experimental instance HttpApi（`/session/...`）。因此本次 `bun run generate` 对 terminate 端点**无生成物变化**；`check:generated` 通过（生成物稳定）。这不是跳过再生成，而是再生成的实际结论。

## 四、回执语义（实现事实）

- 成功（mode=subtree，会话存在）：200，`{ sessionId, mode:"subtree", accepted:true, requestedAt:<ms>, cancelReason:{reason:"hung", sessionId, silenceMs: 入参 ?? 0, owner:{projectId, agent?, treeRootId}, source:"arbiter"} }`。
- **不含 `confirmed`**；回执只表示“终止请求已受理”，不表示会话已 idle、也不表示子进程已被收割（U-1 当前不可判定）。
- `mode=self|node`：400（Phase-2 才实现）。
- 会话不存在：terminate 与 abort 均为 404（`ApiNotFoundError`）。
- owner 推导：`projectId/agent` 取目标 `Session.Info`；`treeRootId` 沿 `parentID` 链上溯，链断/成环时降级为当前会话 id。

## 五、未决点与偏差

1. **`test:httpapi` 非全绿 = 先存环境偏差**：`POST /config/reload` 在工作区已有端点（`groups/config.ts`、`handlers/config.ts` 为**非本批**未提交改动），但 exercise 无对应场景。本批六个相关场景全绿；未越权补该无关场景。需由其归属工作线补 exercise 或主线程裁决。
2. **K-10 无 diff**：如上，terminate 不在 protocol default API；若期望 SDK 暴露该实验端点，需要另行设计（不属本批范围）。
3. **U-1**：本批不声称“已确认 idle / 已杀子进程”；确认属检测器 5s 职责。
4. **U-4**：`treeRootId` 基于本地 `Session.Info.parentID` 链；V2/local placement 下的一致性留待 B3 对账。
5. 未执行 `bun test` 其它套件（G2 未触 core/prompt/processor/task 代码；G0/G1 已过 typecheck）。
