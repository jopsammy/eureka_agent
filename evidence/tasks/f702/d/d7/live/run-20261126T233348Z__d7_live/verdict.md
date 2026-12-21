# F702 面-D · D7 LIVE 真测（channel B / MDLT）· verdict

> 组：D7 补齐组（中层 · group lead，人类 2026-11-26 授权越面修）。任务：补 D7 通道 B（MDLT live）+ 证据补强。
> 正式证据 run = `run-20261126T233348Z__d7_live`（`mdlt_runner.py --mdlt-gate hard --recipe f702_d7`）。
> **case verdict（真实 renderer + 真实模型深树）= `PASS`**（adapter exit 0 / case_verdict PASS / manifest_ok true / 无 verdict_conflict / wall 18.884s）。
> **仍 `待独立复核`**（本组不自称面级/全局闭合；最终闭合由面-D leader / GN-004 独立观察 / 人类裁决）。

## 一、实例（隔离 dev，共享面未重启）

| 项 | 值 |
|---|---|
| tag / offset | `dev-30` / `30`（OFFSET_REGISTRY append 领用 → 释放） |
| 隔离档 | **`EUREKA_ISOLATION=full`**（本实例独占核/桥/HSG/truth DB） |
| 端口 | vite **5203** / cdp **9363** / api **23363**（+1 23364）/ kernel **23366** / bridge **8800** / HSG **8809** |
| 核 | 专用 prokaryon `23366`（pid 22468，owned=true，reused=false；`DEEPSEEK_API_KEY` present=true、`EUREKA_MODEL_RUNNER=active`、per-instance truth DB） |
| 桥 | 专用 `8800`（pid 7812；kernelBaseUrl=`http://127.0.0.1:23366`，kernelChannel=up） |
| provider | `present` credential_present=true；运行期 `/v1/agents`（x-api-key）eureka `model=deepseek:deepseek-flash`（`agent_model_bound=true`） |
| 共享面 | 共享核 `23336`（pid 27952）/ 共享桥 `8770`（pid 28544）**本叶未重启/未替换**；基线 dev 5173 / 人类 Cherry 23333 / dev-11 / dev-13 **未触** |
| 清理 | `start_dev --stop --offset 30`（EUREKA_ISOLATION=full）：killed=[dev 38952, hsg 6964] + guard_stops kernel/bridge(23366/8800) ok；端口 5203/9363/23363/23364/23366/8800/8809 **ALL FREE** |

### 为什么用 full 隔离（偏离「shared attach」的如实登记）

- **preflight 期间发现共享核 `23336` 处于降级态**：owner pid 1932 的 env **无 `DEEPSEEK_API_KEY` / 无 `EUREKA_MODEL_RUNNER`**（`cmdline` 直起 `server.py --host 127.0.0.1`）；一次真实 prompt 在共享核上直接 `session.terminal: cause=model_credential_missing`（根会话未进模型）。
- 按 §4.15 共享核不得单方重启；为取得真实模型且**不触碰共享面**，改用 `EUREKA_ISOLATION=full` 自起**专用核 23366（start_dev 注入 provider key）+ 专用桥 8800**（与 dev-13 同型）。共享核/桥全程未重启。
- 首个 shared-dev-30 试跑（`run-20261126T232409Z`）因共享核 credential-missing 得 0 树 → `UNDECIDABLE`（如实保留，非产品红）。

## 二、recipe / manifest

- `f702_d7` **v1.0.0**（`references/recipes.yaml` 已注册；本次更新 `last_verified`/`notes`，判据结构未改）。
- manifest：`references/manifests/f702_d7.md` v1.0.0；hard 闸门 `manifest_validation.json.ok=true`（recipe_hit / v1.0.0 / P0–P3 / evidence 齐 / problems=[]）。
- **只新增/不扩展语义**：未改既有 pass_criteria；补强落 recipe notes + manifest 头注。

## 三、四值结论 + 逐环

**case verdict = `PASS`**（真实模型深树 + 真实 renderer 机制）。

| 环 | 结论 | 实测 |
|---|---|---|
| 真实深树（root→child→grandchild，depth≥2） | **PASS** | 真实模型产出 depth2 树：`嵌套委派测试 D7`（depth1, `session_1795707233296_iacj0oh1h`）→ `D7 grandchild echo`（depth2, `session_1795707234278_lkyiqtb5y`）；truth（dev-30 agents.db BFS）count=2 / max_depth=2 |
| 深度不因 256/2s 截断（默认 full collect） | **PASS** | 真实 renderer 单例 `collectChildSessionsToDepth(root)` → count=2 == truth 2，`truncated=false`，chunks=1，max_depth=2 |
| 命中预算自动续采（forced 续采） | **PASS** | `collectChildSessionsToDepth(root, limit=1, maxChunks=400, totalLimit=1e6)` → 逐 chunk 截断后**自动续采** count=2 == truth 2，chunks=2，`truncated=false` |
| 事件→增量、不重扫 root（primitive） | **PASS** | `collectChildSessionsToDepth(child)` → parents_queried=[child, grandchild]，`queried_root=false`，count=1 == child 子树真值 1 |
| BFS/list 调用计数（真实 renderer 客户端） | **PASS** | patch `AgentApiClient.prototype.listChildSessions` 真实计数（pre-reconcile 事件驱动）：total=10 / root_calls=6 / child_calls=4；post-reconcile（含本探针对账）：root12/child10/grandchild6 |
| 产品 DOM 委托树深度（`data-delegation-depth`） | **PASS** | 展开后 `dom_found=2` / `dom_max_depth=2`（grandchild 经 focus/`DELEGATION_SUBTREE_REFRESH` 对账 + expand toggle 展开可见） |
| 红先证两跑 | **PASS** | RED：单 chunk(limit=1) 未收全→抛 `AssertionError`；GREEN：toDepth 收全 2/2 chunks=2 通过 |
| oracle 可观测性（P0） | **PASS** | 模块 import（useChildSessions / api.agent）+ store + apiBridge + DOM 锚点均可达（`oracle_recon.json`） |
| 器械自检 | **PASS** | module import + client + injection readback + 真实树 depth2 + DOM anchor found=2 + red-first 全成立 |

> 关键：`collectChildSessionsToDepth` + `AgentApiClient` 均在**真实 renderer（vite dev 同一 ESM 单例）**上运行，`list` 打真实 `/children` 端点，truth = dev-30 **agents.db 全量子树**（root 深度 0，grandchild 深度 2）。DOM 深度为真实 `[data-delegation-depth]`（展开后）。

## 四、证据路径（run-scoped）

`test_reports/f702/d/d7/live/run-20261126T233348Z__d7_live/`
- `d7_live/`（adapter 契约）：`manifest_validation.json` / `preflight.json` / `time_wall.json` / `resources.json` / `orphans.json` / `result.json` / `case_result.json` / `progress.txt` / `phases.jsonl` / `cmd.json`
- `probe/`（探针产物）：`oracle_recon.json` / `preflight.json` / `p1_drive.json` / `renderer_judge.json` / `bfs_calls.json` / `selfcheck.json` / `red_first.json` / `result.json` / `phases.jsonl`
- 过程留痕（非正式证据）：`run-20261126T232409Z__d7_live/`（shared 核 credential-missing → UNDECIDABLE）、`../run-20261126T233137Z__d7_live/`（DOM 同步读未 yield → 探针早期 FAIL，机制全 PASS；已修为 async 展开）。

## 五、证据补强（通道 A）

- `run_d7_vitest.py`：**修复 `tests_passed` 机器计数解析**（剥 ANSI SGR 后 `Tests\s+(\d+)\s+passed`；兜底对勾计数），新增 `count_source`/`test_files_passed`。
- 通道 A 复跑 `test_reports/f702/d/d7/channelA_fix/20261126T232342Z/`：`tests_passed=44`（原误报 0）、`test_files_passed=2`、`count_source=stdout:Tests N passed`、adapter exit 0。
- **`approval_ref` 补齐**：该复跑 `--rss-limit-mb 2048 --approval-ref "F702-D7-renderer-browser-2048-AGENTS-4.16-2026-11-16"`；`summary.json.args_effective.approval_ref` 已非空。

## 六、残差 / 观察

- **R-D7-LIVE-1（共享核降级，非本叶写面）**：共享核 `23336` 在 preflight 时 `model_credential_missing`（无 DEEPSEEK_API_KEY / 无 EUREKA_MODEL_RUNNER env），疑为 D6 incident recovery 直起 `server.py` 未注入 provider 所致；本叶未重启共享核（§4.15），改 full 隔离取证。**观测**：共享核 owner pid 在窗口内 1932→27952 漂移（非本叶动作，疑 guardian），须核 owner/协同复核该降级。
- **R-D7-LIVE-2（真实树规模小）**：真实模型产出 depth2 / 2 节点；"256 节点截断"边界由「forced limit=1 逐 chunk 截断 + 自动续采」+ 通道 A 的 260 节点用例共同覆盖（真实深度2树满足目标深度不截断；更大规模的真实树非本轮可得）。自动续采安全界仍 `maxChunks(8)×256`。
- **R-D7-LIVE-3（DOM grandchild 对账时机）**：grandchild 经 `focus`/`DELEGATION_SUBTREE_REFRESH` 对账 + 展开后可见（初始 DOM 仅 depth1，属事件→列表同步延迟，非截断）；已在 `dom_poll` 留痕（i=0 depth1 → i=1 depth2）。
- 无闸门包（未触碰 `public/**`、`src/main/**`、`session/**`、桥/适配器；子树契约未变；改动仅 `test_reports/**` + mdlt-machinery recipe/manifest 元数据）。

## 七、回退

- 实例：dev-30（full）已精确停止，端口全空；共享核/桥/HSG、基线 Cherry、他路 dev-11/dev-13 全程未触。
- 通道 A runner 改动仅计数解析（不改判据语义）；manifest 判据结构未改（v1.0.0）。

## 八、三段交接

- **(1) 工程过程**：P0 recon（发现共享核 credential-missing）→ full 隔离 dev-30（dedicated kernel 23366 带 key）→ 真实模型派发 deep tree → 真实 renderer 单例 collectChildSessionsToDepth 对 agents.db 真值（full/forced/from-child）→ DOM data-delegation-depth → 红先证 → adapter hard gate 正式取证 → 清理。
- **(2) 交接状态**：D7 通道 B 交付 **未闭合（待独立复核）**；case verdict=PASS（真实 renderer + 真实深树 + 机制 + 红先证全绿）。
- **(3) 最终结果**：证据 `test_reports/f702/d/d7/live/run-20261126T233348Z__d7_live/**`；通道 A 补强 `channelA_fix/20261126T232342Z/**`；recipe/manifest 元数据更新；残差 R-D7-LIVE-1/2/3 在案；共享核降级需核 owner/协同处置。
