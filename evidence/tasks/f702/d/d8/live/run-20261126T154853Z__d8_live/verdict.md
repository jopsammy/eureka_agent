# F702 面-D · D8 LIVE 真测（channel B / MDLT）· verdict

> 角色：面-D / D8 补齐组（group lead，中层）。人类 2026-11-26 授权越面修。
> 正式证据 run = `run-20261126T154853Z__d8_live`（`mdlt_runner.py --mdlt-gate hard --recipe f702_d8`，manifest v1.0.0）。
> **机制 verdict（channel B live，真实 renderer）= `PASS`**；**叶视角 / 待独立复核**（不宣称 D8 点级闭合；闭合归面-D leader / GN-004 / 人类）。
> 未改任何产品码；只写 `test_reports/**` + `mdlt-machinery` recipe/manifest（人类授权）。

## 一、实例（干净 full 隔离，自起专用核/桥/HSG）

| 项 | 值 |
|---|---|
| tag / offset | `dev-30` / `30`（OFFSET_REGISTRY append 领用 23:43:39 → 释放 23:51:38） |
| 隔离档 | **`EUREKA_ISOLATION=full`**（不依赖共享核 23336 的 provider 状态） |
| 端口 | vite **5203** / cdp **9363** / api **23363**（+1 23364） |
| 专用核 | prokaryon **23366**（`owned=true, reused=false`，own truth DB `test_reports/instances/dev-30/kernel-data/truth_eureka.db`） |
| 专用桥 | **8800**（`shared-standalone-attach`，本实例桥，指向 23366） |
| 专用 HSG | **8809**（`owned=true`，`bridgeUrl=http://127.0.0.1:8800`） |
| provider | `present` credential_present=true；运行期 `/v1/agents`（带 x-api-key）eureka `model=deepseek:deepseek-flash`（bound）；仅只读注入，未打印/未落盘 key |
| 基线/共享面 | 基线 dev 5173/9333/23333 + 人类 Cherry 全程未触；共享桥 8770（pid 28544）/ HSG 8779（pid 27472）**前后不变**（未重启/未替换） |

## 二、recipe / manifest 落点

- `f702_d8` **v1.0.0**：`.opencode/skills/mdlt-machinery/references/recipes.yaml`（本次仅更新 `judge_face`/`last_verified`/`notes`/`provenance`，version 保持 1.0.0）。
- manifest：`.opencode/skills/mdlt-machinery/references/manifests/f702_d8.md` v1.0.0（**additive** 追加「§实跑判据」，既有 skeleton pass_criteria 阈值不变）。
- hard 闸门：`manifest_validation.json.ok=true`（recipe_hit / v1.0.0 / P0–P3 / evidence 齐 / problems=[]）。
- 探针：`test_reports/f702/d/d8/live/d8_live_probe.py`（新增；只读本实例，代码级时间墙）。

## 三、四值结论 + 逐环（channel B）

**正式 case verdict = `PASS`**（adapter counts PASS:1；wall 5.789s < 120s；orphans=[]；无 verdict_conflict）。

| 环 | 结论 | 证据（机器可判） |
|---|---|---|
| **① 哨兵默认路径走单会话定向** | **PASS** | 默认选项哨兵（无 `probeKernel`/`probeSessionBusy`，真实 `kernelSessionId` + 真实 `bridgeBaseUrl=store.runtime.bridgeBaseURL`）：`probeStats={directed:1, fullTable:0}`；临时包 fetch 捕获真实请求 URL = `http://127.0.0.1:8800/api/session/ses_4vp7bodqnc7soffbpqh567vf/state`，**零** `/api/session/status`。 |
| **② 请求/字节计数（U-2=A）** | **PASS（记残差）** | 单 query / 字节 **1260B**（真实 bridge V2 `SessionStateView`，N 无关）；按 U-2=A「消费层 + N 无关」判满足；字面 >374B（374B = 核原生裸帧，非 bridge 视图）记残差（residual_vs_374B=886）。 |
| **③ 无假终态：busy + 静默 ⇒ 不结算** | **PASS** | running 窗口内（首探即 `state=running,active=true`）注入 now 时钟越过 T_DIV，真实定向探针见证 `busy=true`（bytes=1260），`settle_gate.converged=[]`（不结算）。running 窗口未取得则本环 UNDECIDABLE（本轮已取得）。 |
| **③ 无假终态：unreachable + 静默 ⇒ 不结算** | **PASS** | dead bridge（127.0.0.1:1）+ 静默 + 越过 T_DIV ⇒ `reachable=false` ⇒ `converged=[]`（fail-closed）。 |
| **③ idle/terminal + 静默 ⇒ 可收敛** | **PASS** | 回合终态（bridge `state=terminal`）后 + 静默 + 越过 T_DIV ⇒ 收敛 `D_div`。 |
| **真实回合正常完成** | **PASS** | 核 truth event 链：`session.created → message.user → session.status → message.assistant → part.text → session.terminal`，`reason=completed, terminal_seq=5, transaction_id=txn_0fe39cea…`；`part.text` 687 字（含 needle `D8LIVE-20261126T234853`）；bridge 状态 `running…→terminal`。 |
| **器械自检** | **PASS** | `module_import=true` / 定向探针发起 / 真实 fetch URL 命中 / 核真值可检索；`selfcheck.ok=true`。 |
| **红先证两跑** | **PASS** | RED 3 条全部 `AssertionError`（期望 fullTable≥1 / 期望 busy 结算 / 期望 unreachable 结算 均被现实证伪）+ GREEN 全通过；`red_first.all_ok=true`。 |

> **oracle 可观测性**：P0 已勘察 renderer 可经 CDP 动态 import `turnConvergenceSentinel.ts` 并读 `probeStats` / 调 `probeKernelSessionBusyFromBridge`（`preflight.checks.oracle_observability.ok=true`）；本轮为可观测（未落 UNDECIDABLE）。

## 四、证据路径（run-scoped 唯一）

`test_reports/f702/d/d8/live/run-20261126T154853Z__d8_live/`
- `CASE_RESULT.json`（**聚合机器可判**：`case_verdict=PASS`，channel A + channel B + approval_ref）
- `summary.json`（adapter 聚合，counts PASS:1）
- `d8_live/`（adapter 契约）：`manifest_validation.json` / `preflight.json` / `time_wall.json` / `resources.json` / `orphans.json` / `result.json` / `case_result.json`（含 `case_verdict`）/ `progress.txt` / `phases.jsonl` / `cmd.json`
- `probe/`（探针产物）：`preflight.json`（P0 六项全 true）/ `p1_drive.json` / `running_window.json` / `d8_running.json`（directed=1/fullTable=0/真实 URL/busy 见证/settle_gate=[]）/ `d8_terminal.json` / `terminal_window.json` / `truth_realfact.json`（核 truth event 链）/ `selfcheck.json` / `red_first.json` / `result.json` / `time_wall_probe.json` / `resources_probe.json` / `orphans_probe.json`

## 五、case_result / approval_ref 补强（机器可判，不再仅 human-readable）

- **机器可判 case_result**：`CASE_RESULT.json.case_verdict=PASS`（聚合）+ `d8_live/case_result.json.case_verdict=PASS`（adapter 由 `TEST_WALL_CASE_RESULT_FILE` 读取）；四值 `PASS`，无压扁。
- **approval_ref 改为 U-3=A 口径**（不再借用 renderer-reload）：
  - 值 = `人类 2026-11-26 U-3=A（纯逻辑 jsdom renderer project 合法 + 2048 例外扩展）; AGENTS §4.16 2026-11-16 renderer 重载 2048MB 永久例外；须记录实际 RSS + 审批引用`。
  - 范围：channel A 的 2048 RSS 例外（纯逻辑 jsdom 哨兵套件）。
  - **channel B live 探针为轻量 python（RSS<1GB、无 vitest 子进程），默认 1024 门即通过，无需 2048 例外**（`time_wall.approval.case_level=allowed`）。

## 六、残差（如实登记，非静默）

1. **U-2=A 字节口径**：真实消费层（bridge V2 视图）实测 **1260B**（单查询 / N 无关），相对 374B 核原生裸帧为更完整视图；按 U-2=A 判满足，字面 >374B 记残差。C1 的 374/395B 为核原生 `/state` 裸帧；renderer 不经过。
2. **channel A 全量 web typecheck 未跑**（属面-E/后续）；channel A 默认 1024 门 `BLOCKED(resource_rss_high)` 留存（树 ~1034.5>1024，child<1GB），2048 例外 run PASS。
3. **D3 loading 守卫（messageThunk `probeSessionBusyViaBridge`）仍全表**：非 5s 哨兵轮询（turn 收口/退避路径），位于 messageThunk（面-C/他面写面），本 case 未触；交 owner。本 case 只验证 5s 收敛哨兵的默认定向路径。
4. **产品自哨兵端到端网络抓取为补充证据**：本 case 的定向性/字节以哨兵自身 `probeStats` + 临时 fetch URL 捕获为机判正本（允许口径），未以产品内部实例网络抓取作唯一正本。
5. **共享核 23336 owner 期间外部抖动**：23336 pid 在窗口内由外部发生 29196→29772→38896 变化（本叶全程**未触共享核**，专用核为 23366 已精确清理）；共享桥 8770 / HSG 8779 owner 前后不变。

## 七、清理确认

- `start_dev.py --stop --offset 30`（full）：`killed=[start_dev child 31296, dev(owned) 26300, hsg(owned) 37360]`，`guard_stops kernel rc=0 / bridge rc=0`，`ports_released=true`。
- 端口核对：**5203 / 9363 / 23363 / 23364 / 23366 / 8800 / 8809 全部 FREE**；dev-30 记录 PID 无残留。
- 共享面：共享桥 8770（pid 28544）/ HSG 8779（pid 27472）owner 前后**不变**；共享核 23336 未由本叶重启/替换/停止（仅登记外部 churn）。

## 八、三段交接（强制）

- **(1) 工程过程**：读 5 件面锚点包 + runbook + `f702_d8` manifest + D6/D7 live 模板 → 领 offset 30 起 full 隔离 dev（自起专用核 23366/桥 8800/HSG 8809）→ P0 六项 + oracle 可观测性 → P1 真实提示词注入（busy 集差分 + agents.db 快速解析在 running 窗口内）→ P2 真实 renderer 默认哨兵定向 + 真实 bytes + 无假终态三态 + 红先证 → hard 闸门正式 adapter → 写机器可判 CASE_RESULT + approval_ref 补强 → 精确清理。
- **(2) 交接状态**：channel B **PASS（叶视角，待独立复核）**；channel A 既有 PASS；D8 点级三值仍 `未闭合`（闭合归面-D leader / GN-004 / 人类）。verdict 仍 `待独立复核`。
- **(3) 最终结果**：D8 双通道证据齐（A=jsdom 19/19+RED 4/4+回归 38；B=本次 live PASS）；机器可判 `case_verdict=PASS` + approval_ref=U-3=A 在案；残差 1–5 已登记。
