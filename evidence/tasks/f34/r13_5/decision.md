# R13.5 因果账本（decision.md）

> **判定：`WIRING_FAIL`**（A0-wiring 硬门失败）。按 `R13_5_GUIDE` §5/§9：**停止，不跑阶段 1–4 性能臂**。
> 本账本的实测值来自 **R13 已有 raw（旧核 4096）** 的只读再分析，标注为 `R13-raw(old)`；**不是** R13.5 新核新数据。

## 1. 因果账本

| 段 | 实测 p50/p95（R13-raw(old)；ON n=21 / OFF n=22） | 归属假设 | 证据（trace/mark/log/identity） | 置信 | R14 动作 |
|---|---:|---|---|---|---|
| A_main | ON 117.9 / OFF 105.9（快 110.2 / 慢 121.5） | H7；H8 | R13 harness `KERNEL=http://127.0.0.1:4096`、`KDB=opencode-dev.db`；F701 未接线（W-A..E 全 false） | 高（值是旧核）；**新核转移不可判定** | **先修 F701 接线**；不在 renderer 上找 A_main |
| frame→store | ON 2.4 / OFF 2.1（慢样本 1.9 / 1.7） | H1；H8-direct | 逐样本恒等式 + 段中位数 | 高 | 不是 170ms 的归属；H8-direct 对 170ms 不成立 |
| store→commit | ON 110.5 / OFF 108.0（慢样本 109.2 / 99.4） | H2/H6/H10 | 快/慢样本几乎相同 | 高（位置）；**构成 UNDECIDABLE** | 接线后做 Profiler/feature-off |
| commit→DOM | ON 22.5 / OFF 28.9；**慢样本 273.1 / 268.6** | H3/H9/H4 | 慢簇完全落在 c2u；快样本 18.8/26.9 | 高（位置）；**原因 UNDECIDABLE** | 接线后做 trace/quiescent/observer/二次 commit |
| **“170ms 未归属”** | ON p50 B_render 303.1 − 段 p50 和 135.7 = **167.4**；OFF 11.0 | 测量伪影 | **逐样本恒等式成立：ON 21/21、OFF 22/22，max abs err 0.0** | 高 | **无此段**；禁止再用 p50 相加分解 |

> 关键：`B_render = frame→store + store→commit + commit→DOM` 逐样本严格成立。p50 的 167.4ms 差是**双峰分布下“和的 p50 ≠ p50 的和”**；真正的额外时间在慢样本的 `commit→DOM ≈270ms`。

## 2. H1–H10 判定

| ID | 判定 | 证据 |
|---|---|---|
| H7（接线/A_main） | **CONFIRMED（WIRING_FAIL）** | W-A..W-E 全 false；0 运行期引用；旧核 4096；F701 README「核侧仅登记未联调」「不宣称可替代旧核」「V6 未裁」 |
| H4（测量/配对/时钟/切臂） | **PARTIAL** | p50 相加伪影已证；R13 AB 切臂 STALL 已知；新核臂未跑，frame id/clock 未复测 |
| H1（frame→store/IPC/SSE） | **FALSIFIED（对 170ms）** | frame→store ~2ms，且慢/快样本相同 |
| H8（旧核队列/帧突发） | **direct FALSIFIED（对 170ms）；indirect UNDECIDABLE** | 旧核排队直接段在 A_main；frame→store 不随慢模式变；新核 A/B 未跑 |
| H2（React commit/DOM/layout） | **位置成立、构成 UNDECIDABLE** | store→commit 稳定 ~110ms；未跑 Profiler/feature-off |
| H10（labels/rails/camera） | **UNDECIDABLE** | feature-off 臂未跑 |
| H3（post-commit/二次 commit/observer） | **位置成立、原因 UNDECIDABLE** | 慢簇 = commit→DOM ~270ms；未跑 trace/quiescent |
| H9（rAF/GC/paint） | **UNDECIDABLE** | 未跑 trace/periodogram |
| H5（N++ 副作用） | **NOT_RUN** | 无干净 ON/OFF 同样本；无新核臂 |
| H6（dev build/Profiler） | **NOT_RUN** | dev vs production 未跑 |

## 3. R14 决策

**主决策：R14 先修 F701 接线，不优化 renderer。** 最小接线清单（独立复核叶确认）：
1. 起 prokaryon 服务（`server.py --port 23336`），`/session` 可读、有真实 DB；
2. **健康语义对齐**：U0/guardian 探 `/api/health`，prokaryon 只有 `/healthz` → 需补 `/api/health` 或后端切换探针（否则指过去也会回退 4096）；
3. 显式 kernel backend/base URL 配置 + flag 读回；lease 解析不得被 hard canonical 4096 压住；
4. lease/guardian 支持 prokaryon 作为 kernel owner；
5. 补 `gosec-permission-reply` / `gosec-question-reply` 两点（prokaryon 无实现）；
6. compat 事件/frame 兼容层（当前 proposal-only）；
7. 会话映射/DB 对账（cherry agents.db ↔ prokaryon truth DB）；
8. F34 器械支持新核 base/DB + **独立 `A_main_kernel`**（不与 F34 `A_main` 混）。

**备选（接线完成后）**：R14 的第二目标 = **commit→DOM 慢簇**（位置已锁定 ~270ms），用 trace/CPU profile/quiescent/observer 审计区分 post-commit 流式、二次 commit、observer 延迟、paint/GC。

**不做什么**：不在 R13.5 数据上做 renderer 优化；不用 p50 相加分解；不把 N++/旧核数据当新核收益。

## 4. 未归属

- 逐样本未归属：**0.0ms**（ON 21/21、OFF 22/22 恒等式成立）。
- 新核 A_main/B_render：**UNDECIDABLE**（未接线，性能臂未跑）。
- `store→commit` 内部构成、`commit→DOM` 慢簇原因：**UNDECIDABLE**（需 R14 臂）。

## 5. Post-wiring（2026-11-13，A0-wiring）

**结论：A0-wiring = PASS（pre `WIRING_FAIL` → post `PASS`，W-A..W-E 全真）。** 只做了接线与可观测性，未跑 R13.5 性能臂、未做 N++/renderer 优化。

接线形态（独立实例，不碰共享面）：cherry dev-51（`EUREKA_BRIDGE_PORT=8771` + `EUREKA_KERNEL_BACKEND=prokaryon` + `EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336`）→ 独立 U0 bridge 8771（strict）→ F701 prokaryon 23336。旧核 4096 仍在运行但不承载本路径会话。

| 项 | 证据 |
|---|---|
| W-A 新核健康 | 23336 LISTEN + `/api/health` 200（ready/shard 活） |
| W-B F34/cherry 路径走新核 | cherry 新会话 `ses_rk3xndlgekdwnyeiw4z2n5xf` 在 23336=200；dev log `kernelSessionId` + `bridge=8771` |
| W-C 旧核不在路径 | 同一会话在 4096=404；cherry `ensureReady` prokaryon 门 skip（dev log「skip opencode kernel spawn/attach/health probe」） |
| W-D flag 读回 | bridge `/healthz.kernel_backend` = prokaryon / 23336 / source=explicit / strict=true / default_model |
| W-E A_main_kernel | bridge `kernel_timing.metric=A_main_kernel`，count=1，未混 F34 A_main |

审计：`wiring_fix/wiring_audit_post.py` → `wiring_fix/wiring_audit_post.json`（PASS）；无 prokaryon listener 时强判 FAIL（非恒真）。独立复核叶 `ses_e2d9de8cbffeovkISrW1iZUUTh` → `WIRING_PASS_CONFIRMED`（会话/核 base 路径）。

**残余（随 PASS 一起读）**：① 端到端 turn 未跑通（`Eureka model provider not found {providerId:'Cherry-deepseek'}` + dummy 模型 base），A0-wiring 不等于能力达标；② sidecar `kernelBaseUrl` 仍 4096（无消费方寻址）；③ A_main_kernel n=1；④ 旧核 4096 仍供其他支线使用。清理：`wiring_fix/cleanup.json` PASS（23336/8771/dev 口 FREE；4096/8770/23333 不变）。

## 6. Provider 修复 + 端到端 turn + R13.5 single-tier（2026-11-13）

**Provider 根因**：prokaryon 模型面只读 env（`session/model_runner.py:232`）；上一实例 `F701_MODEL_BASE=http://127.0.0.1:9` + `DEEPSEEK_API_KEY=dummy-r135` ⇒ `model_network_error`（terminal failed ~95ms）。Cherry 的 `getAvailableProviders()` 在 dev-51 不含 `Cherry-deepseek`（`EurekaAgentService.ts:1451-1456`）只是 Redux 投影缺口，不应成为执行依赖。

**最小修复**：新增显式 provider 契约（无密钥）`provider_fix/provider_contract.json`；`ModelRunner.from_provider_contract` 解析 `Cherry-deepseek/deepseek-v4-flash` → base `https://api.deepseek.com/v1`、model `deepseek-flash`；key 仍只从 env 读取（只读注入，不打印/不落盘）；`shard_worker.build_runner` 在 `EUREKA_PROVIDER_CONTRACT` 下启用。P4 测试 19 passed，session 全套 126 passed。

**端到端 turn = PASS**（真实 provider）：session `ses_dnsu6mklcled52cnu2zupzq5`，text `OK`，model `deepseek-flash`，usage `{33,12,45}`，state=terminal/terminal_reason=completed；事件链 `created→user→assistant→part.text→terminal`；旧核 4096 对同一 session = 404。红先证：坏契约 → `ProviderContractError`；key 空 → `model_credential_missing`，0 assistant（无假回复）。证据 `provider_fix/e2e/e2e_result.json`。

**R13.5 single-tier campaign**（n≥21，独立实例，F40；只 single tier）：

| arm | 结果 |
|---|---|
| B-old | **PASS 21/21**；A_main p50 131.9 / p95 184.2；B_render 260.2 / 534.4；段 3.0/8.7、0.3/0.7、165.5/204.9、52.9/380.1；逐样本恒等式 max err **0.0ms**（未触发 >30ms） |
| B-new（F34 A_main） | **UNDECIDABLE**：single tier 终止的是 delegated child；prokaryon 只挂 `f701_echo`（无 task/bash），truth DB 0 子会话。P7 已修复并活证新核观测面，但产品能力缺口不是器械问题 |
| B-new（A_main_kernel） | **PASS 21/21**：p50 6.7 / p95 8.3ms；与 F34 A_main 分列，不互替 |
| B-new-nplus | **SKIPPED(condition)**：B-new F34 A_main 不可测 |
| A0-static / A1-frame-only / A2-quiescent | **BLOCKED(no_faithful_instrumentation)**：无 headless 静态夹具 / 无只发终态帧开关 / 无静默开关；慢模式阈值 = null（不沿用 200ms） |

**结论**：Provider 修复与真实 turn = PASS；H7 接线 PASS；H8 与 A_main 跨核转移 **UNDECIDABLE**（prokaryon 缺 task/bash）；未归属仅 B-old 可判（0.0ms），B-new 不适用。R14 前置 = 补 prokaryon task/bash（或治理子会话路径）+ A0/A1/A2 忠实器械；不得据当前数据优化 renderer。证据：`analysis/causal_ledger.md`、`analysis/arms.json`、`redfirst.json`、`f40/**`、`raw/**`。

## 7. P10 · B-new / B-new-nplus / A1 / A2 正式重跑（2026-11-13）

> 人类裁 A：只跑 single-tier；不跑 7 tier；不进 R14 优化；不改 N++ 默认 ON。
> 预注册：`harness/CAMPAIGN.md`（不变）+ `harness/run_p10.py` 文档串（跑前写死 P10 臂差异）。
> 慢阈值（预注册）= A0-static d_dom p99 65.73ms + 30ms = **95.73ms**；A2 p99 并列记录、不静默改判据。

### 7.1 臂状态

| arm | 实例/栈 | 状态 | n | 证据 |
|---|---|---|---:|---|
| B-new | dev-51 → bridge 8771 → prokaryon 23336 | **UNDECIDABLE**（F34 面缺失） | 7 attempts / 0 valid | `raw/b_new_p10/**`、`f40/p10_b_new_p10_*` |
| B-new smoke | 同上 | **PASS（字面门）**：truth DB child（nonce 命中）+ terminal (interrupted) | 1 | `f40/p10_b_new_p10_smoke_check/smoke_child_check.json` |
| B-new-nplus | 未起栈 | **SKIPPED(condition)**：B-new F34 A_main p50 = null | 0 | `analysis/arms.json` |
| A1-frame-only | B-new 栈 | **UNDECIDABLE**（无 UI 可终止 child；filter 0 chunk） | 2 attempts / 0 valid | `raw/a1_frame_only_p10/**` |
| A2-quiescent | B-new 栈 | **BLOCKED**（无 UI 目标 + `resource_avail_low` ×2） | 0 | `f40/p10_a2_quiescent_p10_*/summary.json` |
| A0-static | P9 headless Chromium | PASS（复用 n=100，不重跑） | 100 | `harness/p9_final_summary.json` |

### 7.2 根因（P8 之后的新缺口）

1. **child 已真实存在**：smoke 的 truth DB 按 nonce 找到 child（`ses_5svut3rxjhjxmwf2ph4k4n7u`），child user 文本含 `OK-S-<nonce>`，`session.terminal.reason=interrupted`；红先证（伪造 child/nonce ⇒ AssertionError）PASS。
2. **但 F34 观测面仍缺失**：`GET /session/status` 仅 **1** 条（router 的 `_meta` 不含 shard 内 task 创建的 child）；child 不在 router status；child 不在 cherry `agents.db`（0 行）。⇒ probe 无 `child_cherry`、无 DOM 锚点、无终止帧 ⇒ F34 `A_main` 不可测。
3. **不是 P8 回退**：P8 的 `task/bash` 使 child 出生（truth 面已证）；P10 新缺口是 **出生后的跨层登记/可见性**——bridge 合成器要求 `session.created.info.parentID` + `(@<agent> subagent)` title 签名，prokaryon `session.created` 两者皆无；router 状态也不含 shard 内 child。
4. **n=21 不可达**：blocked 样本每例吃掉 55s stall 窗口，108s case deadline 只容 1 样本（7/7 case `TIMEOUT_PARTIAL`）⇒ 记录 7 attempts；不是放弃，而是该面下不可达（不得把 blocked 写成产品红/绿）。

### 7.3 段 / 归属 / 证据 / 置信 / R14

| 段 | P10 实测 | 归属 | 置信 | R14 |
|---|---|---|---|---|
| F34 A_main（B-new） | null（0 OK） | H7/H8 | 位置=高；值=UNDECIDABLE | 先补 child 登记 + router 可见性，再复测 |
| frame→store（B-new） | null | H1 | UNDECIDABLE | 同上 |
| store→commit（B-old 参考 P6） | p50 165.5 / p95 204.9 | H2/H6/H10 | 位置=高；成分=UNDECIDABLE | feature-off/Profiler 仍缺 |
| commit→DOM（B-old 参考 P6） | p50 52.9 / p95 380.1；慢簇 ~270ms | H3/H9 | 位置=高；原因=UNDECIDABLE | observer/二次 commit/paint trace |

- **未归属**：B-old 逐样本恒等式 max err **0.0ms**（n=21，>30ms 未触发）；B-new 无 OK ⇒ null（非 0）。
- **七段恒等式（P9 A1/A2 n=3）**：A1 / A2 的 `A_main+B_render=D_total` 与四段和=B_render 均 **max err 0.0ms**（n=3 / 0 不可评估）。
- **A2 并列 p99**：P9 A2 n=3 after-commit D_DOM = 338.2 / 21.8 / 282.7ms，p99 **337.1ms**；`dom_stable=false`、`dom_claim=changed_by_non_chunk_path`。n=3 且含慢簇 ⇒ 不作底噪、不改 95.73ms 判据；仅并列记录。
- **补充臂（明确标注，非指令臂）**：因 B-new 栈无法承载 UI 可终止 child，A1/A2 的忠实 live 渲染面只能在旧核 dev-51 栈（P9 同设备）运行；P10 尝试 n≥21 时被 `resource_avail_low`（avail 6117MB < 6144MB）拦下，**未获新数据**；A1/A2 仍引用 P9 n=3。

### 7.4 H1–H10

| H | 判定 | 证据 |
|---|---|---|
| H7 | WIRING PASS / A_MAIN TRANSFER **UNDECIDABLE** | A0-wiring PASS；truth child 存在但 router/cherry 不可见 |
| H1 | 对旧 170ms **FALSIFIED** / B-new **UNDECIDABLE** | P6 frame→stream 3.0ms；B-new 无终止帧 |
| H8 | direct **FALSIFIED** / indirect **UNDECIDABLE** | 逐样本恒等式 0.0ms；无 B-new A_main |
| H2 | 位置成立 / 成分 **UNDECIDABLE** | store→commit 165.5ms vs A0 d_commit p50 16.85ms |
| H10 | **UNDECIDABLE** | feature-off 未跑 |
| H3 | 作为唯一原因 **FALSIFIED**（P9 n=3）/ n≥21 **UNDECIDABLE** | quiescent 后慢簇仍在；dom_stable=false |
| H9 | **UNDECIDABLE（已收窄）** | 非 chunk 的 commit 后路径（observer/二次 commit/paint/GC）仍候选 |
| H4 | 器械 **PASS** / 跨臂 **UNDECIDABLE** | 红先证两项两跑 PASS；B-old identity 0.0ms |
| H5 | **SKIPPED(condition)** | B-new A_main p50 null |
| H6 | **NOT_RUN** | dev vs production 不在 P10 范围 |

### 7.5 R14 决策（不优化 renderer）

1. 先恢复 prokaryon 上可测的 F34 single-tier 目标：**child 登记/链接到 cherry**（bridge 合成器所需 `info.parentID` + `(@<agent> subagent)` title）**且** child 对 router `/session/status` 可见；然后 B-new n≥21 复测。
2. 在内存地板允许时，A1/A2 n≥21 在忠实 live 渲染栈复跑（本次被 `resource_avail_low` 拦下）。
3. **不得**据当前数据做 renderer 优化；**不得**改 N++ 默认 ON。

### 7.6 墙与清理

- 每 case 经 F40（`test_entry_adapter.py`）：case 120s / whole 120s / step 30s / stall 30s；外层 135s。
- 清理只按本实例 PID 树：dev 5224/9384/23384、bridge 8771、prokaryon 23336 全部 FREE；共享 4096/8770/23333 owner 不变；`cleanup.verdict=PASS`（`harness/p10/run_*.json`）。
- key 只读注入子进程 env；未打印、未落盘、未进 argv。未改产品/public/cherry/U0/`r12_equiv3`/F701 freeze/N++ 默认。



## 8. P12 · child 登记验证 + 正式臂（2026-11-13）

**结论**：child 登记 **REGISTERED_LIVE**（P11 残余闭合）；四个正式臂 **BLOCKED(resource_avail_low)**，n=0。
**不优化 renderer、不改 N++ 默认**。<!-- P12-FINALIZE -->

### 8.1 child 登记（实测）
- truth：child `ses_ld6esh6ndkys26gyyqf6jcp6` / parent `ses_hg4v4ecqsfoxzwk6joro7ib3`，title `F02S-F02SI1794551073_0 (@general subagent)`，
  `parentID` 与 `info.parentID` 一致，nonce `F02SI1794551073_0` 命中，`session.terminal` = `failed`。
- cherry `agents.db`：child 行 `agent_session_id=ses_ld6esh6ndkys26gyyqf6jcp6`，
  `parent_session_id=session_1794551059633_8iddmgbgn` → 解析到父行 `agent_session_id=ses_hg4v4ecqsfoxzwk6joro7ib3`
  （= parent kernel）。⇒ **P11 的 R1/R2/R3 修复在真实链路上生效**，且 start 帧确实被 cherry 消费。
- 该行来自一次**资源 BLOCKED** 的 smoke 案例（t=46s 处被地板拦下）；案例本身不可判 PASS。

### 8.2 臂状态
| arm | 状态 | n | 说明 |
|---|---|---:|---|
| B-new | BLOCKED(resource_avail_low) | 0 | avail 运行中 6069–6140MB < 6144；dev 栈稳态 6.33–6.86GB |
| B-new-nplus | SKIPPED(condition) | 0 | B-new A_main p50 = null |
| A1-frame-only | NOT_RUN(BLOCKED_RESOURCE) | 0 | 栈无法承载 |
| A2-quiescent | NOT_RUN(BLOCKED_RESOURCE) | 0 | 同上 |
| A0-static | PASS（P9 n=100 复用） | 100 | 慢阈值 95.73ms 不变 |

### 8.3 H7 / R14
- **H7**：child 登记这一跳 **已解除**（原 WIRING/A_MAIN_TRANSFER 的登记阻断不再成立）；A_main **跨核转移**
  仍 **UNDECIDABLE**（无 B-new 样本）。
- **R14**：先解决运行窗口（跨支线协同 / 人类裁定的资源口径），再复跑 B-new n≥21 与 A1/A2；
  **不得**据当前 null 数据做 renderer 优化。


## 9. P13 · B-new n=21 + A1/A2 n=21（2026-11-13）
<!-- P13-FINALIZE -->

**结论**：资源窗口（trim）足够，**B-new n=21 完成**；`A_main p50 183.0ms` **未低于
131.9 ⇒ B-new-nplus = SKIPPED(condition)**；A1/A2 各 21（器械介入 PASS 7/7）。**不优化 renderer、
不改 N++ 默认、不改产品**。

### 9.1 三条硬结论

1. **未归属归零**：三臂 identity 逐样本 max err **0.0ms**（n=21 each）；`>30ms` 不触发。
2. **热段 = 主侧 frame 路径**：B-new `A_main − A_main_kernel` p50 **152.1ms**，tail 达 1354ms（4/21 >800ms），
   而 `A_main_kernel` p50 仅 23.0ms、`frame→stream` 仅 2.3ms。
3. **D_DOM 慢簇 = post-commit 主因**：A2 quiescent 把慢簇 7/21 → **1/21**、p95 380.1 → **51.4ms**。

### 9.2 臂表

| arm | 状态 | n(OK) | A_main p50/p95 | 说明 |
|---|---|---:|---|---|
| B-new | RUN | 21 | 183.0 / 1360.8 | 7×3 案例 + 14×1 补足；7 条 sample_wall TIMEOUT 如实记录 |
| B-new-nplus | SKIPPED(condition) | 0 | — | 条件 p50<131.9 不成立 |
| A1-frame-only | RUN | 21 | 128.9 / 174.5 | frame 器械 PASS 7/7 |
| A2-quiescent | RUN | 21 | 122.2 / 163.0 | quiescent 器械 PASS 7/7 |
| A0-static | PASS（复用） | 100 | — | 慢阈值 95.73ms |

### 9.3 child 登记 / 器械
- truth + cherry `agents.db` 双面成立（G1–G4,G6,G7）；G5/G8 = UNDECIDABLE（router status n=0 /
  replay 面），**不屏蔽测量**。
- 器械自检：`p13_selftest` v2 6/6 绿（红先证两跑）；期间抓到并修复 **D-T1 oracle 缺陷**
  （status 大写 `OK` 被小写比较丢弃）——原始数据未改，重算后 B-new n=21。
- 资源门：floor **6144 未降**（CLI 拒降 rc=2）；35 case 的 case 内 min avail **8124.2MB**。

### 9.4 R14
- 第一优先：**主进程/桥 frame emit 路径**（A_main tail）。
- 第二优先：store→commit 成分（feature-off + Profiler）。
- 第三优先：D_DOM 终态串行化 / observer 隔离。
- **不做**：不据跨栈 A_main 比较判 F701 优劣；不叠 N++；不做 memo 微优化。
