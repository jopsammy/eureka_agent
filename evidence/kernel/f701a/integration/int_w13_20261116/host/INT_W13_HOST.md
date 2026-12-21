# F701-a INT-W13 HOST · cherry/模块12 host 真实接入 `/state`、`/active` 与 TerminalView 消费

> 叶：INT-HOST（F701-a / W13 第 2 项）。日期：2026-11-16。
> 角色：叶；**未自闭合**（INT / FC5 / F701-a 未闭合；R14 未跑）。
> 边界：**未跑 live / MDLT / 通道 B**；**未启动 dev**；**未重启共享核/桥**；
> **未写** `public/**`、`modules/模块0_核适配层/**`、`modules/模块i_EurekaProkaryon/**`、
> `modules/模块12_集群树可视化/src/**`；module12 仅经 `@eureka/cluster-tree` **只读 import**。
> task_id：本会话未见自身 `task_id` → **当前不可判定**（rules-7-a：不伪造）。

## 〇、三链落点（file:line）

| 链 | 落点 | 说明 |
|---|---|---|
| **V2 `/state` 生产→消费** | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:4467` `getKernelSessionState()`；纯解析 `:4362` `parseKernelSessionStateData()`；typed error `:4326` `KernelSessionViewError` | `GET ${resolveBridgeBaseUrl()}/api/session/{encodeURIComponent(id)}/state`，5s `AbortSignal.timeout` |
| **V2 `/active` 生产→消费** | 同文件 `:4479` `getKernelActiveSessions()`；纯解析 `:4399` `parseKernelActiveSessionsData()` | `GET ${resolveBridgeBaseUrl()}/api/session/active`，同一 5s 墙 |
| **IPC（主进程）** | `.../services/channels/sessionStreamIpc.ts:75` 通道常量；`:667` 注册 `get-kernel-session-state`；`:679` 注册 `get-kernel-active-sessions`；`:440` 失败包 `kernelViewFailure()` | 返回 `{ok:true,data}` / `{ok:false,error,code}`；不跨 IPC 抛裸异常 |
| **Preload** | `cherry-studio-v1.9/src/preload/index.ts:833` `getKernelSessionState(sessionId)`；`:842` `getKernelActiveSessions()` | 调对应 `ipcRenderer.invoke`（本地字符串常量，未改 `IpcChannel.ts`） |
| **Renderer hook（TerminalView 消费）** | `.../renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts:4` import `applyTerminalViewToFact`；`:208-289` V2 facts 轮询/合并；`:263` 接受门调用；`:388-395` V2 覆盖 f39 合并 | 5s 间隔 + 每请求 5s 墙 + 单轮在飞抑制；仅 accepted 且 fact 非空才合并 |
| **模块12 纯函数（只读）** | `modules/模块12_集群树可视化/src/domain/terminalViewFact.ts:95` `applyTerminalViewToFact`；`src/domain/isObjectModel.ts:479` `applyTerminalView`（K-11 接受门） | 未改源码；由 renderer alias `@eureka/cluster-tree` 消费 |

## 一、请求 / 响应形状（实现契约）

```text
GET {bridge}/api/session/{encodeURIComponent(sessionId)}/state
  -> 200 {"data": SessionStateView}   # session_id / state / terminal / terminal_confirmed 必需面
  -> 非 2xx | 超时 | 非 JSON | 缺 data | 形状错 => throw KernelSessionViewError{code}

GET {bridge}/api/session/active
  -> 200 {"data": {"session_ids": string[], "observed_at_ms": number, "source": string, "stale": bool}}
  -> 同上 fail-closed

IPC returns:
  {ok:true, data}
  {ok:false, error: string, code: 'http_status'|'timeout'|'network'|'shape'|'unknown'}
```

主进程校验（fail-closed，**不把失败当空**）：
- `/state`：`data` 为对象；`session_id` 非空串；`state` 非空串；`terminal` 在场必须为对象（`null` = 无终止视图）；`terminal_confirmed` 在场必须为 boolean；`terminal_confirmed=true` 但 `terminal` 缺失 ⇒ 形状错。
- `/active`：`data` 为对象；`session_ids` 为**非空字符串数组**（不静默过滤）；`observed_at_ms` 为有限数；`source` 非空串。
- 非 2xx / `AbortSignal.timeout(5s)` / JSON 解析失败 / 缺 `data` 信封 ⇒ typed error。

Renderer 合并纪律：
- 仅当 `terminal` 存在时调用 `applyTerminalViewToFact(snapshotRef.current, terminal)`；
- `accepted === true && fact !== null` 才写入 `next[sessionId]`；
- `endedAt` **只来自 `confirmed_at`**（helper 校验 schema timestamp；本层不补 `now()`）；
- `pending` / `failed`（未确认）/ `unverified` / `corrupt` / `bridge_compat` 由 K-11 拒绝，不产出事实；
- 合并顺序：`{...baseFacts, ...v2Facts}`（V2 confirmed 覆盖同 id f39 fact）；
- `window.api` / 方法缺失 / active 或单会话请求失败 / 超时 ⇒ **静默不合并**（保持上一轮事实，不清空、不伪造）；
- 无根会话（`rootSessionId=null`）⇒ 不轮询、复位 V2 事实；返回类型保持 `ClusterTerminalFacts` 不变。

## 二、红先证（实现缺席 → 失败）

| 证据 | 路径 / run_id | 结果 |
|---|---|---|
| RED | `test_reports/f701a/integration/int_w13_20261116/host/red_impl_missing_v2/`（run `20261116T134857Z_29944`） | **15/15 failed**（`mod.getKernelSessionState is not a function` 等；H-14/H-15 先断言函数存在，防 `toThrow` 假绿） |
| GREEN（main） | `.../host/green_main/`（run `20261116T135133Z_28988`） | **15/15 passed**（H-01..H-15：合法解析 / 非 2xx / 超时 / 畸形 JSON / 缺 session_id / 缺 state / data 非对象 / 路径编码 / active 各字段 / 纯解析器） |
| 器械自检 | 各用例 fetch 路由器**未匹配 URL 抛错**；H-01/H-02/H-08/H-09 断言 `stateFetches/activeFetches > 0` | 观测动作确实发生 |

F40 唯一入口：
```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f701a/integration/int_w13_20261116/host/run_host_vitest.py \
  --script-arg src/main/services/agents/services/__tests__/EurekaAgentService.w13HostViews.test.ts \
  --script-arg --project --script-arg main --script-arg --timeout --script-arg 100 \
  --case-timeout-s 120 --whole-timeout-s 120 \
  --rss-limit-mb 1536 --approval-ref W13-INT-HOST-human-approved
```
> `--rss-limit-mb 1536` 属 AGENTS §4.13 重载运行器例外（W13 人类批准范围内）；无此参数时 main vitest 峰值 1189MB 触发 `BLOCKED(resource_rss_high)`，已留证 `host/red_impl_missing/`（首次无审批的 `BLOCKED(approval_required)` 也保留）。

## 三、测试 / 类型检查

| 项 | 入口 | 结果 |
|---|---|---|
| main 新测试 | F40（上） | **PASS 15/15**（run `20261116T135133Z_28988`） |
| hook 回归（`useSubagentRunning.r7.test.tsx`） | F40，`--project renderer-browser` | **PASS 14/14**（run `20261116T135447Z_33204`；证明 hook 返回形态/空根行为未回归） |
| `ClusterTreeTrigger.test.tsx` 全文件 | F40，`renderer-browser` | **BLOCKED(resource)**：child RSS 峰值 1680MB > 1536 上限（`host/green_regression/`；墙内未 spawn 完成即被资源断言终止，**不记 PASS/FAIL**） |
| 同上（补充诊断，非闭合证据） | cherry 既有入口（Python 子进程 + 100s 二级墙） | **21/22 passed，1 failed**：`R3-1 接线：根输入 id 注入` 第二次 mount 失败。根因 = 测试夹具自身状态污染：`ClusterTreeTrigger.tsx:840` 以 `readClusterPanelOpen()` 从 `sessionStorage` 初始化 open，首段（`:383`）点击后写入 `true`，测试 `:392 cleanup()` 未复位，第二次 mount 初始即 open，点击反而关闭 ⇒ `:397 waitFor not null` 失败。**与本批改动无关**（未触碰 panel open 状态读写）；登记为 `D-T3` 夹具缺陷，待测试 owner 修复。 |
| 类型检查（main） | `tsgo --noEmit -p tsconfig.node.json --composite false` | **PASS**（无输出 = 0 错） |
| 类型检查（web/renderer） | `tsgo --noEmit -p tsconfig.web.json --composite false` | **PASS**（无输出 = 0 错） |

## 四、写面 / 指纹

**改动文件（sha256，W13 时点；W14 已继续修改 main/hook，当前 sha 见 `int_w14_20261116/id_map/INT_W14_ID_MAP.md`）**

| 文件 | sha256 |
|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | `61BD3AA28B11AF42D6309546AB4ED9B4787F0A1EBA565C73E434727D0E0A7AD0` |
| `cherry-studio-v1.9/src/main/services/agents/services/channels/sessionStreamIpc.ts` | `27674391E4F3F84AC173DB2DE394B0C95A95F4F4DF614B362209274E65A829D4` |
| `cherry-studio-v1.9/src/preload/index.ts` | `37BC3BDADED9D087E3F4EBC4516C895E4FF22D552342A771ECC000D40F0BD22F` |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts` | `C525E6441B4502F323741FB1099E2C3694F7C0078849D563CD82E0F1DC790A33` |
| `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.w13HostViews.test.ts` | `253F5806611B4A5FB0F5D36EE38EB4EACAA793E6C813C7151E5BAFE287C301AA` |

**未写**：`public/**`、`modules/模块0_核适配层/**`、`modules/模块i_EurekaProkaryon/**`、
`modules/模块12_集群树可视化/src/**`、`ClusterTreeTrigger.tsx`、`.eureka/**`、`.trae/**`、`current-note.md`、`.opencode/**`。
**是否触碰禁止写面：否。** 未跑 live、未 spawn dev、未重启共享核/桥。

## 五、残余 / 不可判定（不得写成已证明）

1. **id 空间错配（W14 已补映射腿，残余收窄）**：`/api/session/active.session_ids` 是**核 id**（`ses_*`，桥 busy 集），f39 `terminalFacts` 键是 **cherry childSessionId**。W14 已在 main `/state` 结果附加 `cherry_session_id`（只读 `sessionRelay.resolveParentRelay`：`sessions ∪ childRelays ∪ kernelToCherry`），hook 仅以该 cherry key 合并；未映射 ⇒ **不合并**（不得用核 id 冒充）并更新内部 `unmapped` 诊断。**残余**：relay 未登记（桥直驱/重启后未回填/已注销）的会话无 fact；真实覆盖率需 live/通道 B。证据 → `test_reports/f701a/integration/int_w14_20261116/id_map/INT_W14_ID_MAP.md`。
2. **`/active` 时序 + 持久事实（W14 SOFT-1 已修）**：W13 初版每轮 `next={}` 重建，同 `terminal_id` 第二轮被 K-11 判 `idempotent_duplicate` 后 fact 消失（即使会话仍在 active）——W14 已以 `mergeV2Facts` 持久合并修复（`useClusterTerminalFacts.ts:139/333`；证据 `int_w14_20261116/id_map/INT_W14_ID_MAP.md` §三-补）。**残余**：V2 fact 无 run 维度，同一 cherry 会话重派新 run 时旧 fact 可能继续压制新 run（跨轮持久语义的代价）；真实重派场景需 live/通道 B。
3. **`completed` 明确策略（W14 文档化，行为不变）**：`applyTerminalViewToFact` / 模块12 K-11 对 `confirmed + verified + kernel + reason=completed` **扣留**（`fact_withheld:reason:completed`，snapshot 不推进）：`completed` 是**正常完成**，不是 f39 `cancelled/failed` 终止事实；是否映射为 UI「完成」由 owner 决策（当前不映射，禁止静默伪装成 cancelled/failed）。证据：模块12 `src/__tests__/terminalViewFact.test.ts:217-228`（G7），W14 F40 复跑 10/11（G7 PASS；E1 因 jsdom `import.meta.url` 非 file 的既有环境缺陷失败，非产品红）。
4. **未跑 live / 真实 bridge / 真实 Chromium 人类 Case**：V2 `/state` 真实响应、桥错误码、Cherry 端到端呈现均未验证。
5. **`ClusterTreeTrigger` 全文件正式回归未建立**：F40 被 1680MB > 1536 资源墙挡住；R3-1 为夹具缺陷（非产品红）。
6. **rules-6 变更档未写**：本叶写面不含 `.trae/documents/**`；由主线 owner 按 `YYYYMMDD_模块N_*.md` 补留痕。
7. **未自闭合**：以上证据仅证明「host 三链已接线 + main 失败关闭判据成立 + hook 类型/回归通过」，不证明 F701-a 端到端闭合。
8. **独立复核未取得结论**：已按叶纪律提交 GN-004（`submission_id=int-w13-host-gn004-20261116`，skip_human_review=true，dispatched 子会话 `ses_e1b5ab9ddffeEc7oUyNCcOV3qb`），治理层终态 `execution_failed`（未取得 GN-004 子会话结论文本），治理结论登记 = **当前不可判定**；不得据此宣称独立复核通过。建议主线/组级在可用会话环境重拉 GN-004。
