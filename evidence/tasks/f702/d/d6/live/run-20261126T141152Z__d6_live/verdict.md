# F702 面-D · D6 LIVE 真测（channel B / MDLT）· verdict

> 叶：D6 live 真测叶（人类 2026-11-26 授权：起全新干净隔离 dev 实例做 D6 端到端真测，资源无瓶颈）。
> 正式证据 run = `run-20261126T141152Z__d6_live`（`mdlt_runner.py --mdlt-gate hard --recipe f702_d6`）。
> **verdict（机制，live renderer）= `PASS`**；**product-path e2e 时窗残差 R-D6-LIVE-1/2 如实登记**。**仍 `待独立复核`**。

## 一、实例（干净隔离，attach 共享核/桥，未重启共享面）

| 项 | 值 |
|---|---|
| tag / offset | `dev-30` / `30`（OFFSET_REGISTRY append 领用；此前 last released 2026-11-04） |
| 端口 | vite **5203** / cdp **9363** / api **23363**（+1 23364） |
| 共享核 | prokaryon `23336`（pid 15960，`reused=true`，owned=false；attach-only） |
| 共享桥 | `8770`（pid 28544，`shared-standalone-attach`，owned=false） |
| HSG | `8779`（attached，owned=false） |
| provider | `present` credential_present=true；运行期 `/v1/agents`（带 x-api-key）eureka `model=deepseek:deepseek-flash`（provider=deepseek / Cherry-deepseek），`agent_model_bound=true` |
| userData | `test_reports/instances/dev-30/userData`（seed 首启已消费：Cherry-deepseek/deepseek-flash） |
| 基线不受影响 | 基线 dev 5173/9333/23333 + 人类 Cherry 全程未触；共享桥 8770 / HSG 8779 未重启未替换；**注意**：共享核 23336 于清理窗口 DOWN（crash-loop，见 §七 INCIDENT），本叶未重启共享核 |

## 二、recipe 注册

- `f702_d6` **v1.0.0** 已在 `.opencode/skills/mdlt-machinery/references/recipes.yaml` 注册（F702 骨架批已登记，本次确认可直接 `--mdlt-gate hard`）。
- manifest：`.opencode/skills/mdlt-machinery/references/manifests/f702_d6.md` v1.0.0；hard 闸门 `manifest_validation.json.ok=true`（recipe_hit / v1.0.0 / P0–P3 / evidence 齐 / problems=[]）。
- 未改既有 recipe 语义，只消费既有注册。

## 三、四值结论 + 逐环

**正式 case verdict = `PASS`**（adapter counts PASS:1；wall 9.43s < 120s；orphans=[]；无 verdict_conflict）。

| 环 | 结论 | 证据 |
|---|---|---|
| 核侧 canonical terminal（真实会话） | **PASS** | 真实提示词（needle D6LIVE）驱动真实模型打出真实子会话 `D6LIVE child echo`（kernel `ses_plc4f5xeurswjf73gvuxnkw7`，root `ses_4ccboz45bo5ceanncpmvmabn`）；truth DB `session.terminal` 25 字段，reason=`completed`，terminal_seq=5，run_start_seq=0 |
| 核侧 `/state` 生产 IPC（真时窗可达） | **PASS** | `window.api.agentSessionStream.getKernelSessionState(child)` → `{ok:true}`，20 字段，`terminal{status=confirmed,confirmed=true,integrity=verified,source=kernel,reason=completed,seq=5}`，`state=terminal`，`run_start_seq=0` |
| renderer 注入→终态（**非 settling**） | **PASS** | 真实 renderer 单例（vite dev `import('/src/services/subagent/subagentState.ts')` = app 同 ESM 实例，size>0）注入**权威 /state view**：`accepted=true, target=succeeded, state=succeeded, isTerminal=true, non_settling=true` |
| runId 门（旧 run 不封新 run） | **PASS** | observe new run=1 → 注入旧 run(0) terminal = `rejected_old_run`（state 仍非终态、未被旧 run 封）；再注入新 run(1) terminal = `accepted/succeeded` |
| 12/14 形状漂移 fail-closed | **PASS** | 删 transaction_id/scope/cascade → `parse_failed`，不落终态 |
| `fast_terminal>0` | **PASS** | 真实单例 `getCanonicalTerminalMetrics()`：fastTerminal=4，rejectedOldRun=2（机制在本实例真跑计数） |
| 生产 caller 存在（U-1=A） | **PASS** | 静态命中 `AgentChat.tsx`：`probeCanonicalTerminalIngest` + `ingestCanonicalTerminal` |
| 器械自检 | **PASS** | module import + 同单例(size>0) + textarea 回读 match + 真实注入命中 + 核 truth 子会话/终态可检索 |
| 红先证两跑 | **PASS** | RED：drift 被判 confirmed→抛 `AssertionError`；GREEN：权威 view 判 succeeded 通过 |

> 关键技术点：`canonical_view_source = product_ipc_getKernelSessionState`——注入用的 canonical view 直接取自**产品自身 `/state` IPC**（非自造），忠实度最高。

## 四、证据路径

`test_reports/f702/d/d6/live/run-20261126T141152Z__d6_live/`
- `d6_live/`（adapter 契约）：`manifest_validation.json` / `preflight.json` / `time_wall.json` / `resources.json` / `orphans.json` / `result.json` / `case_result.json` / `progress.txt` / `phases.jsonl`
- `probe/`（探针产物）：`preflight.json`（P0 六项全 true）/ `p1_drive.json` / `canonical_view.json` / `renderer_registry.json` / `selfcheck.json` / `red_first.json` / `caller_scan.json` / `result.json`

## 五、残差（如实登记，非静默）

- **R-D6-LIVE-1（共享核终止即淘汰）**：共享 prokaryon 核 `23336` 对 finished session 会淘汰——终态后若干分钟 `GET /session` 列表为空、`/api/session/{sid}/state` 返回 `404 TX_NOT_FOUND`（recon 实测）。本正式 run 在 terminal 后**即时**抓到 `/state ok:true`（时窗内可达）；但若生产 caller 的 hygiene 探针晚于淘汰窗口触发即 404 → 无法收口。**建议**：全 e2e 产品路径复验用「不即时淘汰」的专用核，或核对淘汰上限/窗口与 D6 轮询冷却匹配。此为共享面/时窗条件，不贬损 D6 机制 PASS。
- **R-D6-LIVE-2（产品自触发未观测）**：本 run 注入前 `subagentStateRegistry.has(child)=false`（`product_self_ingest.present=false`）——即产品自身 hygiene 探针在窗口内未先落下该 child 终态（可能因委派块已由 block-status 收口 / 冷却期）。因此本测以「产品自身 `/state` 权威 view + 真实单例注入」直接验证 D6 机制；产品自动触发路径的 live 观测未取得（channel A jsdom 已覆盖 wiring 自动调用）。不伪造为该环 PASS。
- 其它：早期 recon 曾见 `/state` 404=淘汰后时窗外（与 R-D6-LIVE-1 同源）；回收站/失败次 run（`run-…141135Z`/`run-…141143Z`）为 adapter 审批/参数前置拒绝（BLOCKED），非产品红，保留作过程留痕。
- 装置：注入采用 vite dev 同 ESM 单例（真实 renderer 进程）+ 产品 `/state` view；未改任何产品码。

## 六、回退

- D6 机制回退：`AgentChat.tsx` 收口段删 1 行 `probeCanonicalTerminalIngest(...)` 即回 D6 前语义（新 API 纯附加）。本轮**未改产品码**。
- 实例回退：dev-30 已 `start_dev --stop --offset 30` 精确停止（killed=[start_dev child 33268, dev(owned) 21544]），端口 5203/9363/23363/23364 已释放（`ALL FREE`）。
- **共享面**：桥 8770（pid 28544）/ HSG 8779（pid 27472）owner 前后**不变**（未重启/未替换）。**共享 prokaryon 核 23336 在清理窗口内 DOWN**（见 §七 INCIDENT）——本叶**未重启/未替换共享核**（遵任务指令 + §4.15，交由人类/协同处置）。

## 七、INCIDENT（共享核 23336 DOWN，需人类/协同处置）

- **事实**：清理前后 `GET :23336/healthz` 由 200 → DOWN；核 lease `pid=6460, actualPort=23336, generation=6, guardPid=9380`，`6460` 与 guardian `9380` 均已死，23336 无监听（仅 TimeWait）；桥 `/healthz` 报 `kernelChannel:"down"`、`kernel_backend.state:"down"`。基线 dev 5173 / API 23333 仍 200（Cherry 主进程与 API Server 在，但 eureka 核不可用）。
- **候选根因（真实缺陷，非本叶代码）**：`modules/模块i_EurekaProkaryon/cold/service.py:415` `_error_backoff` 计算 `self._error_backoff_ms * (2 ** exponent)`——持续报错使 `exponent` 增大，大整数×float 触发 `OverflowError: int too large to convert to float`（共享核日志 `prokaryon_kernel_dev-default.log` 实证 1 次；`min(...,cap)` 在乘法溢出后才生效，无法兜底）→ 冷服务崩溃 → guardian 重启（`generation:6`）→ crash-loop → guardian 死亡。
- **与本叶的关系（如实）**：本叶 heavy live 负载（多会话/子会话、/state、truth DB 读）**可能是触发该潜在缺陷的外部负载**；但 23336 由 guardian 管理、非 dev-30 自起（start_dev 报 `kernel.reused=true / owned=false`），`--stop` 的 killed 列表仅含 dev-30 自身 PID，**未显式针对 23336**；亦不能排除 /T 树杀对当时在树内的瞬时核进程有连带。**不臆断单一归因**，两面证据并列如上。
- **本叶处理**：**未重启/替换共享核**（遵守任务指令「不得重启/替换共享核(23336)」+ AGENTS §4.15），仅登记与上报，交由人类/跨支线协同决定恢复；且该 OverflowError 未修复前，重启仍可能 crash-loop。
- **建议**：① 修 `cold/service.py` `_error_backoff`（对 `exponent` 封顶，如 `min(consecutive, 30)` 或用 `float` 幂并先 `min` 到 cap）；② 人类/协同恢复共享 prokaryon 核 23336（`start_dev.py` 默认路径或 kernel guardian），恢复后基线 Cherry eureka 恢复；③ 本 D6 正式证据已在核 DOWN 前采集完成，不受影响。

