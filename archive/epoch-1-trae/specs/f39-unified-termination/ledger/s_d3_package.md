# f39 · S-D3 · W1 实现准备 / 证据收口 / heavy / G2 前置包

> **身份**：S-D3（f39 W1 实现准备叶）。
> **性质**：**静态设计 + 实现收口包**；不跑 live、不改产品码、不写 `public/**`、不写 `current-note.md`、不改 rules/根 AGENTS、不碰共享核/桥。
> **写面**：`.trae/specs/f39-unified-termination/ledger/s_d3_package.md`（本文件）+ `note.md`（append）。
> **结论口径**：**f39 未闭合、W1 未闭合、V1/V2 未完成治理终态、G2 未做**。本包不宣称任何闭合。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + `note.md` —— 已读（2026-11-07 10:44–10:52，dev-45 窗口，只读）。
> **另读**：`branch_gap_audit.md` f39 段 + §3.6；`test_reports/f39/**`（W0/W1/W2/W3/W7 证据）；`test_reports/_harness/README.md`。

---

## 〇、先读结论（地面事实 ≠ 四锚状态，必须先对齐）

四锚（v15，2026-11-06）与 `branch_gap_audit.md`（2026-11-07 08:19）仍写：**“W1 未开始 / V1、V2 可提交但不可冻结、不可开工”**。**但工作区地面事实与此不一致**（本叶静态核查 + 既有证据）：

| 项 | 四锚/审计口径 | 地面事实（2026-11-07 10:4x 静态核查） | 证据 |
|---|---|---|---|
| **W1（WP1 核 + WP6 桥）** | 未开始 | **代码已落盘**：`CancelBackgroundJobsResult` / `listChildSessionIds` / session-parent 闭包 / `AbortResult.affectedSessionIds` / U0 适配器与桥透传均已在源码中 | `opencode/packages/opencode/src/session/{session,run-state,prompt}.ts`、`.../httpapi/{groups,handlers}/session.ts`；`modules/模块0_核适配层/{u0_kernel_adapter,u0_http_bridge}.py` |
| **W1 测试/构建** | 未开始 | 单测/HTTP/桥测试绿；`bun run generate` 已执行；**dist 已重建**（2026-11-06 21:58；含 `affectedSessionIds` 字符串） | `test_reports/f39/w1/kernel_20261105/**`、`.../build_20261105/**` |
| **核是否已加载新 dist** | 未提 | **大概率已加载**：构建前核 pid 12348；构建后 live 证据中 4096 owner = **pid 3300**，且 T3 真实返回 `affectedSessionIds` | `w1/.../build_20261105/BUILD_SUMMARY.md`、`w7/live_20261105/results.json`、`case_t3_kernel_k.json` |
| **V1 契约** | 未冻结 | **已落 `public/`**：cluster_actions **2.0.0** / root **2.0.0** / state **1.2.0** / tree **1.0.0**；Geass 落位校验 75/75 | `test_reports/f39/geass_landing_20261105/{LANDING.md,validation.json}`；`public/schema/subagent/**` `$comment` |
| **V2 核授权** | 未取得 | **已登记 + 已实现**：`advisory` 提交 `f39-v2-kernel-affected-ids-20261105`，治理账本仍 `awaiting_human` | `geass_landing_20261105/V2_KERNEL_AUTHORIZATION.md` |
| **W2/W3 实现** | 未开始 | **代码已落盘**：cherry `KTarget`/`abortK`/`computeSubtreeActivity`/`deriveNodeActivity`/`cluster-subtree-activity` IPC 均在 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`、`channels/sessionStreamIpc.ts`、`src/preload/index.ts`；`w2/w3` SUMMARY |
| **W5-R record store** | 未开始 | **确实未落**：`EurekaAgentService.ts` 无 `terminalRecordStore` / `getByFrameId` | 静态 grep 0 命中 |
| **规则变更档（rules-6）** | — | **未见 W1/W2/W3 产品码变更档**（仅 W0 草案/变更档 + 证据域 SUMMARY） | `.trae/documents` 检索 `cancelBackgroundJobs|K_target|affectedSessionIds|abortK` = 0 |

> **处置原则**：本包按“地面事实”给出可执行收口，但**不自行改写四锚状态、不宣称闭合**。状态对齐属主线程/收口叶（见 §五 G2 前置），且必须先于任何 closeout 声明。

---

## 一、W1 实现包（WP1 核 + WP6 桥）

> W1 = `tasks.md` 的 **W1-K2（WP1）+ W1-B2（WP6）**；W2（WP3 cherry）不在 W1 写面，但 W1 的 K 形状是 W2 的输入。
> **实现状态**：代码已落盘（非本叶所写）；本叶只做“收口可执行包”。**W1 未闭合**。

### 1.1 WP1 核（`opencode/**`，V2 授权面）

| # | 文件 / 区段 | 改动（目标接口） | 依赖 | 验收 | 回退 |
|---|---|---|---|---|---|
| K1 | `opencode/packages/opencode/src/session/session.ts`（~L945-1068） | `CancelBackgroundJobsResult {cancelledJobIds,cancelledSessionIds,unresolvedSessionIds}`；`SessionTreeDeps.listChildSessionIds`；`cancelBackgroundJobs` 改 **session parent 树闭包 BFS**（动态扩张、失败逐 id 入 unresolved、`recurse=false` 保留 legacy 语义） | 无代码依赖；需 V2 授权留痕 + rules-6 变更档 | 3 层样本：A→B（job completed）→C（running），abort A 必停 C；红先证（改前 metadata-only ⇒ 断言失败） | 反向恢复该文件 + 测试；保留 cherry `/children` 树腿兜底 |
| K2 | `.../session/run-state.ts`（~L22-26、L98-133、L181-184） | `cancel` 返回结果对象；**target busy 时把 target 合入 `cancelledSessionIds`**（不依赖 background job）；deps 增 `Session.node` | K1 | target running + 无 background job ⇒ K 含 target（P1-1 样本） | 同上 |
| K3 | `.../session/prompt.ts`（L104、L147、L153-156） | `cancel` 返回结果对象；`TaskPromptOps.cancel` 保持 `.asVoid()` | K2 | task-tool 调用点不因返回值形状回归 | 同上 |
| K4 | `.../httpapi/groups/session.ts`（~L84-106、L276-289） | `AbortResult {success,affectedSessionIds[],accepted?,targetSessionId?,confirmedAt?}`；`abort` success 由 Boolean → 对象；`terminate` 可加同名字段但**仅探针** | K1/K2 | `KernelAbortResponse` 形状与 public 契约一致；只保留 `ses_*` | 恢复 schema 声明；SDK 重新 generate |
| K5 | `.../httpapi/handlers/session.ts`（~L272-305、L321-343） | `abort` 返回 `AbortResult`；空 body legacy 也返回对象；`terminate` 仅探针 | K4 | 响应非空；`{"data":...}` 可 unwrap；目标 idle 时正确排除 target | 同上 |
| K6 | 测试：`test/session/cancel-background-jobs.test.ts`（4 例）、`test/session/prompt.test.ts`（target 取消）、`test/server/httpapi-session.test.ts`、`test/server/session-actions.test.ts` | 3 层/target/HTTP/session-actions | K1–K5 | 全绿 + 红先证；`bun typecheck` 0 | 恢复测试文件 |
| K7 | SDK/构建：`bun run generate`（`packages/client`）；`packages/opencode` 单目标 build | 生成物不手改；dist 可加载 | K4 | 构建 RC=0；dist 含 `affectedSessionIds`；smoke 通过 | 恢复 `dist_prev_20261105_w1k2`；撤销生成物 |

**WP1 验收（T3 最小集）**：
1. 目标 abort 响应非空且 `affectedSessionIds` 与核 status/DB 一致；
2. 3 层递归样本（中间 job completed + 孙 running）中止目标必须停孙、K 含孙；
3. target running 时 K 含 target；target idle 时正确排除；
4. 只保留 session id（非 `ses_*` job id 过滤）；
5. 红先证：改前 metadata-only / 空响应 ⇒ `AssertionError`；
6. 器械自检：PID/端口 owner 与预期一致（IPv4/IPv6 去重）。

### 1.2 WP6 桥（`modules/模块0_核适配层/**`，自建面）

| # | 文件 / 区段 | 改动（目标接口） | 依赖 | 验收 | 回退 |
|---|---|---|---|---|---|
| B1 | `u0_kernel_adapter.py`（~L988-1017） | `interrupt_session(...) -> Optional[dict]`：返回核响应体；旧 Boolean/空 body 归一为 `{success,affectedSessionIds:[]}`；**不得 `-> None`** | WP1 形状（W0 已冻结；可 [P]） | 函数返回对象；不吞响应体；`terminal` body 透传 | 恢复旧 `-> None` 实现（但会使 T3 传输链断） |
| B2 | `u0_http_bridge.py`（~L3731-3760） | `_handle_interrupt_session` 返回 JSON（200 非空 body），**不得空 body** | B1 | `POST /api/session/:id/interrupt` 返回 `{"data":{"affectedSessionIds":[...]}}` | 恢复原 handler |
| B3 | `u0_http_bridge.py`（~L3966-4004） | `_handle_child_interrupt`：`interrupt_session` 结果合并 `affectedSessionIds` 进 settlement/stopping/unknown，**保留 settlement 字段** | B1/B2 | governance-child 腿 K 非空；settlement 不丢；`settle_submission_human_aborted` 由 handler 追加 K（不改编排函数本体） | 恢复原 handler |
| B4 | `test_u0.py` / `test_u0_http_bridge.py` | K 透传、legacy Boolean 归一、merge、空 body 反例 | B1–B3 | 目标测试全绿；红先证（临时 `return None` ⇒ `JSONDecodeError`） | 恢复测试 |
| B5 | `u0_session_capability_bridge.py` / `u0_governance_consumer.py` | **不改**（K 在 bridge handler 合并；consumer 语义不变） | — | 静态确认无第二 K 地址 | — |

### 1.3 依赖 / 串并行 / 门（W1）

| 项 | 判定 |
|---|---|
| **WP1 → WP6** | **接口依赖，可 [P]**（形状由 W0 冻结）；形状未冻则串行 |
| **WP1 核 lane** | **宽度 = 1**（任一时点仅一个核改叶） |
| **共享面** | 核 4096 / 桥 8770：**只读 attach + 探针；不得单方重启**；需重启时 §4.15 协同 + ack |
| **V2** | 必须：核改授权 + rules-6 + ledger；当前 `advisory` 仍 `awaiting_human` ⇒ **治理终态未闭合** |
| **V1** | WP6 消费 `KernelAbortResponse` 形状；public 已落位（2.0.0 等），但治理签收未终态 |
| **资源门** | `avail ≥ 6144MB`；本实例 RSS <1GB（测试装置）；live 单案 ≤120s（F40 case 墙）；无界循环禁止 |

### 1.4 可先做 / 需 V1·V2 人类裁决（W1）

**可先做（无需新授权）**：
- 静态核对 W1 代码 ↔ spec/§2.1/§5.1 的字段与语义（本叶已做，见 §一）；
- 准备 T3/T4 的**适配器化复跑脚本/命令**（不执行 live）；
- 汇总 W1 证据索引、缺口与回退清单；
- 主线程可做的四锚状态对齐（不在本叶写面）。

**需 V2/人类记录（不做则 W1 不能判闭合）**：
- V2-1：`abort` affected 承载形状（当前实现 = 响应变体 `AbortResult`）正式确认；
- V2-2：`cancelBackgroundJobs` resolver profile（当前实现 = `Session.children` 映射）正式确认；
- 治理账本 `f39-v2-kernel-affected-ids-20261105` 的 `awaiting_human` → 人类终态；
- 核改 rules-6 变更档（W1 产品码变更档缺失，见 §八 G2）。

**需 V1 终态（不做则 W1/W2 只能“实现证据”不能“契约闭合”）**：
- 4 个 public 契约已落位，但治理账本 `f39-v1-cluster-actions-2.0.0-20261105` 仍 `awaiting_human`；
- 需 GN-004 + 人类最终签收（不是本叶可代签）。

---

## 二、T10 / T11 证据收口

> **口径**：只有“前置 PASS + 器械自检 PASS + 逐环判据满足 + 经 F40 适配器”才算当前纪律下的 PASS；历史 direct-run 证据只作行为证据，**不得直接写成闭合**。

### 2.1 T10（续接 / 重激活）

| 证据 | 状态 | 关键值 | 判读 |
|---|---|---|---|
| `test_reports/f39/w7/fix_20261106/runid_parity_20261107/adapter_t10_parity_r1/**` | **PASS（历史，适配器）** | 29.379s；4 samples exact；`run:session_1793978118441_d9mfzv4eu:1794000867528:2`；`mismatches=[]`；red-first `T10_runid_parity_dom_vs_main` non-tautological | **T10 main runId 逐字一致子项 = PASS** |
| `.../runstate_20261107/live_t10_t11_t13/**` + `FIX_RUNSTATE_SUMMARY.md` | **PASS（适配器）** | `T10_ui_run_state_running=true`、`T10_run_id_observed=true`；kernel B 重激活 / 同 session / reuse / 无重复 id | **T10 run-state / 重激活子项 = PASS** |
| `.../parity_rerun_20261107/**` | **UNDECIDABLE（D-T4 采样）** | 仅 1 sample、`main_run_id=null`；T11 子检查 11/11 true | **不是产品红**；稳定性未证 |
| `terminalRecordStore.get/list`（spec T10 API） | **缺失** | 静态 grep `terminalRecordStore` 在 `EurekaAgentService.ts` = 0 | **T10 旧 record 查询子项 = 当前不可判定**（属 W5-R） |

**T10 结论**：`runId parity` + `run-state/重激活` 已有 PASS；**整条 T10 仍未闭合**（旧 record 查询缺失 + 稳定采样未复跑）。
**仍缺**：
1. **稳定采样复跑**：单案 ≥4 samples、B run 持续 ≥15s、全程经适配器；期望 `mismatches=[]`、`T10_runid_parity_dom_vs_main` non-tautological；若仍 1 sample ⇒ 记 `UNDECIDABLE`，不得回写 PASS。
2. **旧 record 查询**：W5-R `terminalRecordStore` 落地后补 `get/list` 断言（同一 `(sessionId,runId)` 可查、旧 record 不被覆盖）。
3. 若投影/runId 代码再改，T10 与 T11 同窗口复跑。

### 2.2 T11（回合存在性）

| 证据 | 状态 | 关键值 | 判读 |
|---|---|---|---|
| `.../t11_dedicated_20261107_r2/**` | **PASS（适配器，专用重跑）** | 18.772s；12/12 checks true；turn1 origin `msg_1b16da149001YfWmZ1qWo4t1fi` points=[root,B,C] 且 turn2 后保留；turn2 reuse `reuse:msg_1b3a085e4001eDeKmCEb5K3CyD:session_1793978118441_d9mfzv4eu`，`usageOrigin == archive.currentOrigin`；history=13；无重复 id；selfcheck PASS；red-first non-tautological | **T11 = PASS（当前有效证据）** |
| `.../t11_dedicated_20261107_r1` / `.../parity_rerun_20261107` | **UNDECIDABLE（测试缺陷/D-T4）** | r1 为新 oracle 读错层级；parity 为 1 sample | **非产品红**；r2 已修复 |
| `test_reports/f39/w7/live_20261105/case_t10_t11.json` | **FAIL（历史旧证据，已过时）** | 当时 UI 只显 root；后续 `20261106_模块12_f39LiveUI投影修复.md` + runstate 修复 | 不得用于当前判红；保留为历史对照 |

**T11 结论**：**当前有专用 PASS 证据**；仍缺：若 `usageInstances` / `turnArchive` / `clusterSubtreeTrigger` 代码再改 ⇒ 同窗口复跑（非稳定采样问题）。

### 2.3 其他已 PASS 证据（归位参考，勿与 T10/T11 混写）

| 判据 | 证据 | 状态 | 口径 |
|---|---|---|---|
| T2 单按钮 / T3 核 K 3 层 / T4 activity-scoped / T5 cascade / T6 幂等 / T9（record/frame/残影）/ T13 / S9 / S10 | `test_reports/f39/w7/live_20261105/**`（`results.json`、`case_t3_kernel_k.json`、`case_product_ui.json`、`case_idempotency.json`、`red_first.json`） | **PASS（direct-run，2026-11-06）** | **未过 F40 唯一入口**（当时尚未强制）；**行为证据有效，形式不合当前纪律** ⇒ 需适配器复跑后方可作为闭合证据 |
| T9 同帧（frameId 相等 + ≤200ms） | 同上 `results.json` | **UNDECIDABLE** | DOM 不暴露 terminal frame frameId；精确埋点被 session 绑定异常阻断；**不得写成红/绿** |
| T13 root 级 / LIVE-1/2/3 | `.../runstate_20261107/live_t13_root/**`、`live_t10_t11_t13/**` | **PASS（适配器）** | 37.07s（7/7）、16.24s（18/18）；`panel_reopened=false`；red-first non-tautological |
| S3/S5 root human record 投递 | `live_20261105/case_s3_s5.json` | **PASS(kernel) / UNDECIDABLE(record)** | W2 R5 残余：renderer 未收到 root human record |
| S4 子会话视图停止 | — | **未执行** | 不得写成红/绿 |

### 2.4 `checklist.md` 归位补丁（建议主线程/收口叶 append；本叶未改 checklist）

> 建议在 `checklist.md` **§一 T10/T11 行后只追加“证据归位”子段**，不改原判据文本：

```text
### 2026-11-07 S-D3 证据归位（append-only；不改原判据）

T10（续接/重激活）：
- PASS 子项：main runId 逐字一致 = `adapter_t10_parity_r1`（29.379s，4 samples exact，值 run:session_1793978118441_d9mfzv4eu:1794000867528:2，mismatches=[]，red-first non-tautological）。
- PASS 子项：run-state/重激活 = `runstate_20261107/live_t10_t11_t13`（T10_ui_run_state_running / T10_run_id_observed / reuse / no duplicate）。
- 仍未闭合：terminalRecordStore.get/list 缺失（W5-R）⇒ 旧 record 查询 = 当前不可判定；稳定性复跑待做（≥4 samples）。
- 不得写成：T10 整条 PASS。

T11（回合存在性）：
- PASS：`t11_dedicated_20261107_r2`（18.772s，12/12 checks；turn1 origin msg_1b16da149001YfWmZ1qWo4t1fi -> root,B,C；turn2 reuse reuse:msg_1b3a085e4001eDeKmCEb5K3CyD:session_1793978118441_d9mfzv4eu；history=13；no duplicate；selfcheck PASS；red-first non-tautological）。
- 复跑条件：usageInstances / turnArchive / ClusterTreeTrigger 代码再改时同窗口复跑。
- 不得引用：`live_20261105/case_t10_t11.json`（历史旧红，已被 20261106 投影修复覆盖）。

T3/T4（W1/W2 交叉）：
- 行为证据：`live_20261105/case_t3_kernel_k.json`（T3 PASS，3 层）、`case_product_ui.json`（T4 PASS，activity-scoped）。
- 形式缺陷：direct-run，未过 F40 唯一入口 ⇒ 需适配器复跑；复跑前不得作为闭合证据。
```

### 2.5 仍缺的复跑（T10/T11 相关）

| # | 复跑 | 触发 | 通过判据 | 证据落点 |
|---|---|---|---|---|
| R1 | T10 parity 稳定采样 | 立即可排（需 dev/核窗口） | ≥4 samples exact；`mismatches=[]`；red-first non-tautological；单案 ≤120s | `test_reports/f39/w7/**`（新 run 目录） |
| R2 | T10 旧 record 查询 | W5-R 落地后 | `get/list` 可查旧 record；新 run 不覆盖 | 同窗口 |
| R3 | T11 复跑 | T11 相关代码变更 | 12/12 checks + selfcheck + red-first | 同窗口 |
| R4 | T3/T4 适配器化 | W1 收口前 | T3：K_target 非空、含 3 层孙、只含 `ses_*`；T4：activity-scoped 投影 | `test_reports/f39/w1/**` + w2 |

---

## 三、Heavy 资源残余处置（R4Integration / typecheck web）

### 3.1 证据现状

| 面 | 证据 | 状态 | 关键数 |
|---|---|---|---|
| renderer-browser 3 项 | `.../rb_1536_rerun_20261107/**` | **PASS** | 38.863s；ClusterTreeTrigger 18.575 / ClusterTreeReuse 15.412 / terminalFacts 4.824 |
| **R4Integration** | `.../rb_R4_1536_rerun_20261107/**` | **BLOCKED(resource)** | child **1517.672MB** + adapter 27.492MB = **1545.164 > 1536**；wall 19.3s；orphans=[] |
| **typecheck web** | `.../typecheck_web_1536*/**`（5 组证据） | **BLOCKED(resource)** | child max：1631.48 / 1648.719 / 1715.531 / **1513.125**（single 变体）/**1744.309**（r2）；adapter ~27.2–27.5 |
| 结论 | — | **不得写 PASS** | 均为**测试装置资源门**，非产品红/绿 |

### 3.2 处置选项（逐项评估）

| 选项 | R4Integration | typecheck web | 评价 / 前置 |
|---|---|---|---|
| **A. 接受残余（登记 BLOCKED）** | 可 | 可 | 最低风险、不伪造绿；但 W7 收口会留 `BLOCKED` 项，需人类在 [V] 时知悉/接受。**推荐兜底** |
| **B. 分段 / 拆分（1536 内）** | 把一个测试文件按场景拆成 2 个测试文件（AUTH-TEST/f27 owner），分别跑 | 按 §4.10 R-04 的 **L0-e typecheck 分片 4→5** 口径，把 `tsconfig.web` 按目录/子工程分片；每片经适配器 | **推荐优先**（符合既有 R-04；不改产品语义）；需测试/配置变更授权与红先证保持 |
| **C. 1536 上限内复跑** | 已在 1536 复跑（仍超） | 已多轮复跑（5 组证据，含 single；single child 1513 <1536 但 tree 1540 >1536） | **已基本穷尽**；若仅差 adapter 本体 ~27MB，属“限值计入口径”问题——**不得自行改口径**，需人类另行裁定 |
| **D. 提高上限（>1536）** | 需人类新授权 | 需人类新授权 | **当前不允许**（人类只批 1536；AGENTS §4.13 “不得再高”） |
| **E. 暖增量类型检查** | — | current-note 建议“暖增量 + 分段 + 一次性诊断”；冷构建仍重 | 可作为 C 的补充，但**不能替代**分片；需有可用增量缓存 |

### 3.3 建议

1. **typecheck web**：优先 **B（分段）**；若分段成本高，则 **A（接受残余）** 并在 checklist/收口包登记 `BLOCKED(resource)` + 现有 typecheck 基线红（R2C1 2 条）分开列。
2. **R4Integration**：优先 **B（测试级拆分）**；若 f27/AUTH-TEST owner 无窗口，则 **A（接受残余）**。
3. **禁止**：把 `BLOCKED` 写成 `PASS`；自行升 1536；绕过适配器直跑。
4. 任何复跑仍须：`--approved-overrun --approval-ref`（如 whole>120）+ `--rss-limit-mb 1536 --approval-ref USER-20261107-RSS-1536`；证据含 `resources.json` / `orphans.json`。

---

## 四、G2 前置（主线程 closeout 所需字段/证据）

> `current-note.md` 由**主线程**写；本叶只读、未写。以下为**建议落点**，不是已完成。

| # | current-note 七字段 | f39 应写内容 | 必附证据 |
|---|---|---|---|
| 1 | **做到哪里** | W1/W2/W3 代码已落盘（非未开始）；W1 未闭合；T10 parity + T11 专用 PASS；T3/T4 行为证据待适配器化；heavy 残余；G2 本次同步 | 本文件 §〇/§一/§二/§三；`test_reports/f39/{w1,w2,w3,w7}/**` |
| 2 | **为什么** | 四锚 v15 + branch_gap 与地面事实漂移（W1/V1/V2 状态）；未闭合不因代码已落而自动闭合；V1/V2 治理账本仍 `awaiting_human` | `geass_landing_20261105/LANDING.md`、`V2_KERNEL_AUTHORIZATION.md`；本文件 §〇 |
| 3 | **已闭合** | 只列可判 PASS 的子项：W0 草案/校验；T11 专用；T10 runId parity；runstate/T13 B+root/LIVE1-3；Geass 落位 75/75 | 对应 `summary.json` / `results.json` / `validation.json` |
| 4 | **未闭合 / 残余** | W1/W2/W3 完整闭合；T3/T4 适配器复跑；T10 旧 record（W5-R）；T9 同帧；S3/S5 root record 投递；S4；heavy R4/typecheck；GN-004 T3；人类 [V]；rules-6 变更档；§4.2.1 补列；f27/f34 ERRATA；G-KERNEL/G-CHERRY/G-TEST/closure ledger | 本文件 §二/§三/§八 |
| 5 | **当前不可判定** | T9 同帧；T10 稳定采样（D-T4）；T10 旧 record 查询；typecheck web 冷构建；R4Integration；S4；S3/S5 renderer record | 对应 `defects.json` / `resources.json` / 本文件 |
| 6 | **下一步** | ① 主线程状态对齐（四锚 append-only）+ G2；② T3/T4 适配器复跑；③ T10 稳定采样 + W5-R record store；④ heavy 按 §三 选项处置；⑤ GN-004 T3 → 人类 [V] | 本文件 §二.5 / §三.3 / §五 |
| 7 | **失败回退点** | 核 dist `dist_prev_20261105_w1k2`；W7 fix presnap `test_reports/f39/w7/fix_20261106/presnap/**`；f39 四锚本身；public 回滚包 `geass_landing_20261105/rollback_bundle/pre/**` | 对应 SHA256/快照文件 |

**G2 完成判据（主线程）**：
- `current-note.md` 七字段已更新（含 f39 行/段）；
- `tasks.md` W7-G2 行可标记（仍不得据此宣称 f39 闭合）；
- `checklist.md` CP-G2 有对应证据引用；
- **C0–C7 + G2** 才可谈全局闭合；当前 **C0–C7 未满足**（T1–T13/S1–S10 未全 + GN-004/人类 [V] 未做）。

---

## 五、可执行顺序（建议主线程调度）

| 序 | 动作 | owner | 门 / 前置 | 产出 |
|---|---|---|---|---|
| P0 | **状态对齐**：四锚 append-only 记录“W1/V1/V2 地面事实 vs 纸面”；不闭合声明 | 主线程 | 本包 §〇 | 四锚 append / note（主线程） |
| P1 | **V1/V2 治理终态**：确认 advisory/contract 提交的人类终态；V2-1/V2-2 记录；rules-6 变更档补齐 | 主线程 + Geass/人类 | 人类裁决 | ledger/authorization + `.trae/documents/` |
| P2 | **T3/T4 适配器复跑**（W1/W2 交叉） | G-KERNEL/G-TEST 叶 | dev-45 / 核桥只读 attach；§4.13/§4.16 | `test_reports/f39/w1/**`、`w2/**` |
| P3 | **T10 稳定采样 + 旧 record** | G-TEST / G-RUN（W5-R） | W5-R record store；同窗口 | `test_reports/f39/w7/**`、`w5/record/**` |
| P4 | **heavy 处置**（分段或接受） | G-TEST | 人类/owner 选择 §三 选项 | 新 run 证据或 BLOCKED 登记 |
| P5 | **GN-004 T3 → 人类 [V] → G2** | 主线程 | P2–P4 全绿/残余登记 | 审查回执 + current-note 七字段 |

---

## 六、三段交接（本文件）

- **(1) 工程过程**：读四锚 + note + `branch_gap_audit` f39/§3.6 + `test_reports/f39/**` + `_harness/README` → 静态核对 W1/W2/W3 代码与 W0 设计 → 核对 V1 public 落位 / V2 授权登记 / 核 dist → 归位 T10/T11/T13 证据 → 评估 heavy 选项 → 整理 G2 前置。**仅静态只读核查 + 本文件写入。**
- **(2) 交接状态**：**包已产出；W1 代码已落盘但未闭合；V1/V2 治理终态未完成；T10 部分 PASS（旧 record 缺）；T11 专用 PASS；T3/T4 待适配器复跑；heavy 未处置；G2 未做。**
- **(3) 最终结果**：本文件 = 可执行收口包；**无产品码/public/current-note/rules/共享核桥改动**；**不宣称 f39/W1/S5 闭合**。

---

## 七、残余与不越权声明

- **未做**：live、dev 启动、共享核/桥重启、产品码修改、`public/**`、`current-note.md`、rules/根 AGENTS、`checklist.md`、`tasks.md`、`spec.md`、`topology.md`。
- **未取得**：GN-004 / 人类 [V] / G2；V1/V2 治理终态；W1 适配器 T3/T4；T10 稳定采样；W5-R record store。
- **静态核查 wall**：2026-11-07 10:44–10:52（≈8min）；全部命令为只读（Get-ChildItem / Get-Content / Select-String / grep / 读取 JSON）；单条命令均秒级，**无 live、无资源门触发、无 spawned 进程**；未触碰共享核 4096 / 桥 8770 / 人类 Cherry 23333 / offset 47/48。
- **风险提示**：本包揭示的“锚点滞后于地面事实”若不同步，后续 closeout 会依据旧状态误判 W1 未开始；但**状态更正必须由主线程/收口叶执行**，且不得借更正宣称闭合。
