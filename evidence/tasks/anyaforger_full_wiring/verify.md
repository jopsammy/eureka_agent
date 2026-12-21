# anyaforger-full-wiring · V1 独立验证报告（verify.md）

> 角色：**V1 独立验证叶（非实施者）**；禁止采信实施方自述——本文所有结论均来自 V1 独立读盘/复算/复跑。
> 写边界：仅 `test_reports/anyaforger_full_wiring/**`；未改任何产品代码/契约/锚点。
> 日期：2026-12-15（Asia/Shanghai）；独立于实施叶上下文。
> 必读输入（已读原文）：冻结四锚 `.eureka/.anchors/specs/anyaforger-full-wiring/{spec,topology,tasks,checklist,note}.md`；勘察报告 `test_reports/anyaforger_audit/{A_core,B_guardians,C_statemachine,D_docs_surface}.md`；`P0/contract_proposal.md`；三组 `GROUP_PACK.md` + M1/K1a/K1b/K2/G1/G2/C1 报告/U1a/U1b 证据 + 变更档；public 契约与实现源文件。
> Skill 召回：已显式加载 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）与 `mdlt-machinery`。

## 0. 总裁定

**条件 PASS（HARD-1 / SOFT-1 经返修后 V1 独立复跑已关闭；可进入 D1 收口；D1/通道 B 未闭合项按现状登记，不伪 PASS）**

- FC1/FC2/FC3/FC4/FC5：**PASS**（独立复算/通道 A 目标套件全绿；见 §2–§6）。
- FC6/FC7：**PASS（HARD-1 已关闭）** —— C1 返修已恢复 `case 'interrupted':` 单行语法 + 模块级 helper；V1 独立复跑 `U1A_RENDERER_REG` **13 files / 245 passed（rc=0）**、`C1_BG3_BG4` **8 files / 92 passed（rc=0）**；修复后 `channels/subagentState.ts` sha256 `1921620d7afbd990…` 与 C1 FIX_HARD1 记录一致（V1 复算）。证据：`runs/adapter_evidence/fix1/20261215_225526/{U1A_RENDERER_REG,C1_BG3_BG4}`。
- FC8：**PARTIAL（待 D1 文档项）** —— `audit_reconciliation.md` 已完成全量 64 项对账（O/S/B-C/C-C/D§⑤）与残余归因；**SOFT-1（`run_opener_seq` 透传）已由 K1b 追加批修复并经 V1 复跑确认关闭**；旧变更档 superseded 指针未追加、D1 未执行（FC8 文档项未闭合）。
- FC9：**条件 PASS** —— 通道 A 目标套件（含返修后复跑）经 `test_entry_adapter.py` 全绿；**通道 B = BLOCKED(资源门/环境)**（已登记 `lived/BLOCKED.md`，未伪造 PASS）；独立复核条件 PASS。
- FC10：**未闭合（待 D1/主线程 closeout）** —— 四锚状态仍 `未闭合`、`current-note.md` 无 anyaforger 记录（mtime 20:41）、Homura 未续更、旧档 superseded 指针缺失、总档/契约提案 `status: 分析中`；V1 不写锚点。

## 1. 发现列表

### HARD（需返修）

**HARD-1（已关闭 · 2026-12-15 22:55 复核）｜跨分支回归：C1 主镜像 `mapMadokaStatus` 改动破坏 renderer 双镜像测试 `R-A12`**
> **关闭记录（V1 独立复跑，不采信自述）**：C1 将 `channels/subagentState.ts` 恢复 `case 'interrupted':` 单行 + 模块级 helper `interruptedResumableWaitStatus()`（单参首条 `return { to: 'cancelled' }` 保留）；V1 复跑 `U1A_RENDERER_REG` → **13 files / 245 passed，rc=0**（`runs/adapter_evidence/fix1/20261215_225526/U1A_RENDERER_REG`）；`C1_BG3_BG4` → **8 files / 92 passed，rc=0**；修复后文件 sha256 `1921620d7afbd9900aee9fcae95b8bd68a5ab2f6ee3db3920982da72e1f92a42`（V1 实算，与 `cherry/C1/FIX_HARD1/hash_after_fix.json` 一致；修复前 `7fe6c232…`）。写面：仅 `channels/subagentState.ts`（在 BG-1 表内；未触 renderer/其他模块/public）；变更档已追加返修记录。以下为原始发现留痕。
- 现象（V1 独立复跑，经适配器）：`U1A_RENDERER_REG`（13 文件）→ `244 passed, 1 failed`，rc=1；失败用例：
  `src/renderer/src/services/subagent/__tests__/stateIdempotency.redteam.test.ts > R-A12 mapMadokaStatus 双镜像语义表 > 主镜像缺 token=interrupted: expected false to be true`（测试文件 L396）。
- 根因：`cherry-studio-v1.9/src/main/services/agents/services/channels/subagentState.ts:256` 由 `case 'interrupted':`（纯 `return {…}`）改为 `case 'interrupted': { ... }` 块（为支持可选 `terminalResumable` 三态）。renderer 测试 `parseMainMapMadoka()` 用脆弱文本解析（只识别 `^case 'x':$` + `^return {` / `^return null`），对 `case 'interrupted': {` 无法登记 token → 报「主镜像缺 interrupted」。
- 新增性证明：U1a 自己在 21:16:56 复跑同一文件 **31 passed（rc=0）**（`cherry/U1a/logs/REG_stateIdempotency.redteam.test.log`）；C1 于 **21:25:11** 改 `channels/subagentState.ts`（mtime）；V1 复跑在 22:26 失败。不是基线失败。
- 证据：`test_reports/anyaforger_full_wiring/runs/adapter_evidence/cherry2/20261215_222602/U1A_RENDERER_REG/U1A_RENDERER_REG/{result.json,stdout.log}`；源码 `channels/subagentState.ts:227-274`、测试 `.../__tests__/stateIdempotency.redteam.test.ts:366-398`。
- 备注：单参旧调用语义仍返回 `cancelled`（既有镜像语义），仅解析器不识别新语法。修复二选一（需按写面授权）：① C1 侧保持解析器兼容的 `case 'interrupted':` 结构（或在两分支仍写顶格 `case`）；② U1a 侧经 `cherry-write-surface.md` 逐文件授权更新该测试解析器并红先证。修后须重跑 13 文件回归与 C1 8 文件回归。

### SOFT / 未闭合 / 残余（已归因，不阻断语义但需主线程处置）

- **SOFT-1（已关闭 · 2026-12-15 22:55 复核）｜K1b 残差 `run_opener_seq` 透传缺失**：原状 `event/port.py`/`event/gateway.py` 0 命中。**返修后（V1 实读+复跑）**：`event/port.py:245` `run_opener_seq=payload.get("run_opener_seq")`、`event/gateway.py:428` `run_opener_seq=data.get("run_opener_seq")`（透传至 `store.terminal`，store 侧校验/落账不变）；`event/test_k1b_envelope_contract.py` 新增 2 条红先证测试；V1 复跑：`K_K1B_NEW` **42 passed**（40+2）、`K_EVENT` **128 passed**、`K_READMODEL_EVENT` **252 passed**、定向 `-k run_opener_seq` 4 passed（含 `test_local_port_terminal_forwards_run_opener_seq` / `test_http_port_gateway_terminal_forwards_run_opener_seq`）；证据 `runs/adapter_evidence/fix1/20261215_225526/{K_K1B_NEW,K_EVENT,K_READMODEL_EVENT}`；hashes `port.py=018227c5…`、`gateway.py=36058a59…`、`test_k1b_envelope_contract.py=24a453f1…`；K1b change doc 已追加「写面：仅 event/port.py、event/gateway.py、event/test_k1b_envelope_contract.py + 本档/报告」。**写面观察（SOFT 低）**：`event/port.py`/`event/gateway.py` 不在原 K1b topology §三列名写面（原 K1b REPORT 曾自述“不在写面”），本次系主线程返修令范围并已写入 K1b 变更档「追加批」；记录为范围扩展而非越界，但建议 D1 在交付清单注明。
- **SOFT-2｜模块12 f27 独占区段缺 owner ack**：U1b 修改 `modules/模块12_集群树可视化/src/domain/sessionStatusView.ts`（`src/domain/**` 属 f27 独占，topology §四要求改前取 ack/令牌）；仅登记 `module12_domain_owner_ack.md` 说明未取 ack。属流程缺口，需主线程/owner 追认或补 ack。
- **SOFT-3｜D1/FC10 未执行**：22 份旧变更档未追加 superseded 指针（`runs/docs_surface_check.log`：相关 12-08～12-15 旧档均无）；总变更档与 `20261215_模块17_anyaforger契约与写面.md` `status: 分析中`；`current-note.md` 无 anyaforger 记录；四锚状态/ Homura 未更新。
- **SOFT-4｜模块12 全量套件未能独立复跑（适配器 RSS 门 1024MB）**：`M12_FULL`/分组 `M12_FULL_A/B`/`M12_FULL_1..4`/`M12_REC` 均 adapter `BLOCKED(resource_rss_high)`（child tree 992–1060MB + adapter ~32MB > 1024MB；单文件 `domainParity`/`cpvRootBreathing` 在 forks 下亦 ~0.97–1.02GB）。已独立复跑 `M12_NEW`(4 files/42 passed)、`M12_REC_LIGHT`(4 files/39 passed)、`M12_BASELINE_E1`(1 failed，与 U1b 既有基线一致)。U1b 自报全量 644 passed/2 既有失败未获 V1 独立复现（标未覆盖/不可判定部分）。未使用未获批的 2048MB 例外。
- **SOFT-5｜并发漂移（外部任务）**：`session/router.py`、`session/http_api.py`、`u0_kernel_adapter.py`、`u0_http_bridge.py` 实施后 hash 与 K1a/G1 报告写后值不同——归因于并行任务 `.trae/documents/20261215_模块0_桥全局事件流尾随修复.md`（修改 tail/cursor 与连接层）。V1 在当前文件上重跑相关套件全绿（§3；K_SESSION_REG 等运行于 http_api mtime 22:17 之后），**不回退**；`http_api.py` 当前 sha256 `c8cfdd23e33ffa0a…`（22:17:18，较 GROUP_PACK 记 `e8bf00cf…` 又前移，归因同任务/并发，返修批未碰它）。记录为归属已明的并发漂移。
- **SOFT-6｜cherry 非本任务并发文件**：V1 按 mtime 扫描 cherry `src/**` 发现 7 个本任务外并发改动文件（`main/index.ts`、`EurekaRuntimeManager.ts`、`SessionService.ts`、`eurekaEngageProbe.ts`、`SessionService.probeGuard.test.ts`、`prokaryonProviderContract.test.ts`、`renderer aiCore providerConfig(.test).ts`），归属以下并发任务：`20261215_模块0_engage探针幽灵会话修复.md` / `opencode内置provider接入.md` / `opencode连接失败_aiCore请求头修复.md` / `packaged路径与重定向修复.md`（mtime 19:03–21:52）。**anyaforger 实际改动的 21 个 cherry 文件 21/21 在 BG 表内**。
- **SOFT-7｜模块17 公开导出多于 stub**：`anyaforger_api.pyi` 声明符号在模块17 `__all__` 中 **missing=[]**；`__all__` 额外含 24 个扩展符号（`PaceContract`、`get_policy_thresholds`、`THRESHOLD_VERSION` 等，含既有实现与 G2 消费的阈值/策略辅助）。无缺失，仅提示 stub 可扩展登记（非阻断）。
- **SOFT-8｜既有失败/预存项**：
  - Cherry tsc：`TSC_CHERRY_NODE` rc=2、18 条既有错误（全部在非 anyaforger 改动文件；与 C1 基线清单一致）；`TSC_CHERRY_WEB` rc=2、20 条既有错误（与 U1a `TSC_web.log` 一致，0 条在改动/新增文件）。web 复跑使用 `--singleThreaded` + AGENTS §4.16 cherry web typecheck 2048MB 例外（`--approval-ref AGENTS-4.16-cherry-web-typecheck-2026-11-16`，实际 child RSS 1136.6MB）。
  - `tests/test_start_dev_reclaim_on_start.py::test_wired_before_dev_spawn` 失败：测试文件 mtime 2026-11-23 期望同步名 `reclaim_userdata_baselines_on_start(os.environ`，而 `start_dev.py:5984` 自 12-02 f43 起为 `_async` 版本（`20261202_模块0_f43启动端口鲁棒性与bringup事件.md`）；**预存失败，非 anyaforger 引入**（`start_dev.py` 当前 hash `4cff647e…` 与 G2 写后一致）。
  - `test_state_idempotency_redteam.py:684` pin 断言接受 `("1.3.0","1.4.0")`（宽松但不阻断；代码 pin 与 expected dict 已 1.4.0）。
  - 模块12 既有 2 失败中 `terminalViewFact.test.ts` E1 已由 V1 复跑确认 `1 failed / 10 passed`（与 U1b 基线一致）。

## 2. FC1 契约独立核验 — **PASS**

复算脚本/日志：`runs/fc1_verify.py` → `runs/fc1_verify.log`；`runs/pins_surface_verify.py` → `runs/pins_surface_verify.log`；`runs/docs_surface_check.py` → `runs/docs_surface_check.log`。

- **public 落盘与版本**（V1 实读）：
  - `public/schema/terminal/session_state_view.schema.json` → `$id=urn:eureka:terminal:session-state-view:1.4.0`；新增 optional `axes`（canonical 四轴+三态+observer/coverage/progress/isolation/generation/last_action/reason_code/terminal `$ref terminal-view:1.2.0`）；顶层 6 optional 保持；`required` 未变。`run_id.pattern="^rs[0-9]+$(?!\\n)"`；实测 `rs0/rs01/rs3` ACCEPT、`rs3\n`/`rs3\r\n`/`RS3`/`rs` REJECT。
  - `public/schema/module17/state_envelope.schema.json` 1.0.0：18 字段 required、`additionalProperties:false`；样本校验：running+active ACCEPT；running+liveness=null REJECT；suspended+suspend_kind=null REJECT；completed+terminal_resumable=true REJECT；interrupted+null/false ACCEPT；transport=dead REJECT；缺 observer REJECT；不恢复 lifecycle=abnormal（仅 transport）。
  - `public/interface_stub/anyaforger_api.pyi` 1.0.0：完整 308 行（Protocol/TypedDict/公开函数/create_provider），模块17 公开面 missing=[]。
  - `public/schema/session/rm_session_columns.schema.json` 1.2.0：`run_start_seq` 在 props、非 required；`session/rm_terminal_columns.schema.json` 2.0.0：required=7 列（对齐 projector DDL/INSERT；`resumable/error_code/fencing_token` 仅 x-derived 说明不进 required）；`session/rm_terminal_quarantine_columns.schema.json` 1.0.0 required=6 列。
  - `public/schema/prokaryon/event_envelope.schema.json` 1.4.0：`session.status` 入 type enum；`session_terminal_data` 含 optional `resumable`/`run_opener_seq`（`x-run-start-seq-mapping` 说明与账本/读模型/核帧同源映射，不发明 run_start_seq 字段）。
  - `session/session_lifecycle.schema.json` 2.0.0：no-change（三态分工：新投影 interrupted 必须 bool；持久化 legacy NULL=不可判定）；复核 `$id`/version 一致。
  - 7 份 schema Draft-07 meta 全部 PASS（`fc1_verify.log`）；`state_envelope` 与 `axes` 合法/非法样例全部符合预期（ACCEPT/REJECT 与提案一致）。
- **落盘 sha 与草案**：`state_envelope.schema.json`、`anyaforger_api.pyi`、`rm_terminal_columns.schema.json`、`rm_terminal_quarantine_columns.schema.json` 与 P0 drafts **逐字节 sha256 一致**；`session_state_view`/`rm_session_columns`/`event_envelope` 的 draft 是 delta 文件（非全文件，sha 不同属预期），V1 逐项核实 delta 语义已全部落到 public 全文（见上）。
- **CHANGELOG**：`public/schema/CHANGELOG.md`（续/续2/续3 三条 LANDED 记录）、`schema/terminal/CHANGELOG.md`（1.4.0）、`schema/session/CHANGELOG.md`（1.2.0/2.0.0/1.0.0 及 no-change 说明）、`schema/prokaryon/CHANGELOG.md`（1.4.0）、`schema/module17/CHANGELOG.md`（1.0.0 NEW）均实读存在且含版本/原因/影响/回滚/测试记录（`fc1_verify.log` 摘录）。
- **版本 pin 同步**：`modules/模块i_EurekaProkaryon/session/activation.py:31` → `"1.4.0"`；`modules/模块0_核适配层/u0_http_bridge.py:4760` → `"1.4.0"`；`_TERMINAL_STATE_VIEW_OPTIONAL_KEYS` 含 `axes`（`u0_kernel_adapter.py:4229,4240,5216`）；测试断言 `session/test_activation_handshake.py:158`、`modules/模块0_核适配层/test_activation_handshake_bridge.py:84` = `"1.4.0"`，`test_state_idempotency_redteam.py:676` expected `"1.4.0"`；stale 1.3.0 仅剩注释与宽松断言元组（`test_state_idempotency_redteam.py:684`，SOFT-8）。B04 xfail 已移除并转绿（M0_G1_TARGET 121 passed）。
- **cherry-write-surface**：当前文件 sha256 = `734d9121d68d2867cea0439c95f1d8aec21bc290d617b3e580a930ec5fe31c6f`，与 cherry GROUP_PACK 声称一致；BG-1/BG-2/BG-3/BG-4 逐文件行存在（`.trae/specs/s5-finalization/cherry-write-surface.md:111-117`）；anyaforger 实际改动 cherry 文件 21/21 均在表（V1 独立清单核对）；另有 7 个非本任务并发文件（见 SOFT-6），未越界归因到 anyaforger。
- **Geass/P0 事务**：公开文件已落盘且内容/CHANGELOG 与 Geass LANDED 记录一致；TASK_LEDGER 记 V5 曾 `awaiting_human`、后续 CHANGELOG 记 LANDED（人类 12-15 直接授权）；V1 未在写面内查到具体 submission_id 终态 JSON（以 public 落盘实态+CHANGELOG 为证；此点不影响契约实态）。

## 3. FC2 模块17 生产接线独立核验 — **PASS**

- **模块17 包**：`modules/模块17_anyaforger-system/{anyaforger_public.py,state_envelope.py,m17_test_helpers.py,test_*.py}`；`create_provider({})` 实测可构造 `_AnyaForgerProvider`，`policy_version=anyaforger-policy/1`、`threshold_version=anyaforger-thresholds/1`；`build_envelope` 产 18 字段信封；`__all__` 60 符号含 stub 全部 36 声明符号（missing=[]，见 SOFT-7）。
- **无生产桩 / 无反向 import**：模块17 全 `.py` 检索 `NotImplementedError` **0 命中**；对 `execution/builtin_tools/router/http_api/readmodel/event/u0_*/comm_health/kernel_guardian/f34_*/bridge_guardian` 的 import **0 命中**（`runs/pins_surface_verify.log`）。
- **生产调用点（file:line，V1 实读）**：
  - 核 `session/execution.py:46-108`（`_load_anyaforger_public`、`create_provider`、`build_envelope`、`canonical_axes`、`provider.decide` 封装 `_m17_*`；`:1339/:1453` frame/list_row 产 `axes`；`:4099/:4160/`:4310-4438/:6926-7150` 安全阀/reclaim policy）。
  - 核 `session/builtin_tools.py:105-185`（`_ServiceKernelClientPort` + `create_provider` + `get_child_state`/`await_child_outcome(timeout_ms=0)`；`:4054/:4068/:7916` task_status/await_child_terminal 消费）。
  - 核 `session/config.py:95-126,187-219`（阈值单源 `get_thresholds`）。
  - 模块0 `u0_kernel_adapter.py:79-99,847-883,5216-5415`（公开入口、provider 装配、`build_envelope`/`axes_payload`/axes 校验）；`u0_http_bridge.py:165-223,5447-5560,12907`（装配 + `/api/session` 列表/status axes）；`comm_health.py:53-69,187-216,652-701`（`create_provider` + `map_transport_health`）。
  - 守护 `guardian_config.py:71-93`（`anyaforger_public.get_thresholds/get_policy_thresholds/THRESHOLD_VERSION`，`THRESHOLD_SOURCE=module17:anyaforger_public`）。
- **契约一致**：`test_u0_module17_wiring.py`、`test_k1a_state_read_four_axes.py::test_module17_public_consumption_and_axes_contract`、`test_k2_policy_unification.py` 等均通过（K_NEW 87、M0_G1_TARGET 121）；`create_provider` 注入路径可构造（实测 + provider 建信封）。
- **模块17 测试**：`K_M17`（`modules/模块17_anyaforger-system`）**49 passed**（适配器 PASS）。

## 4. FC3 内核四轴 canonical 单真 — **PASS**（通道 A）

- 复跑（适配器）：`K_NEW` **87 passed**（`test_k1a_state_read_four_axes.py` 7 判据、`test_k2_policy_unification.py` 17 判据、`readmodel/test_k1b_contract_alignment.py`、`event/test_k1b_envelope_contract.py`、`test_state_axes_shadow.py`、`test_anyaforger_lease_stall_robustness.py`）；`K_MOD17_SESSION` **83 passed**（`test_mod17_{edge_scenarios,four_axes_events,leaf1_api_four_axes,leaf4_schema_contract,orphan_reconcile,r1_wiring,reasoning_only_guard,resume_p3,task_wait_exempt}` + `test_activation_handshake`）；`K_READMODEL_EVENT` **250 passed**（readmodel+event 全量）；`K_SESSION_REG` **80 passed, 1 skipped**（r15_e12/phase0/f702/f701a/leafK/run_revival/stall_suspend/activity_epoch/safety_valve/transient_resume）。`K_M17` 49 passed。
- 代码核验（V1 实读）：`router.py:344-460,482-512` 统一输出 `lifecycle/liveness/suspend_kind/terminal_resumable/resumable/run_start_seq/run_id`+`axes`（live/durable/fallback 同形逻辑 `_sync`/`_apply_view_to_meta`）；`execution.py:1162-1164,1355-1361` legacy `terminal_resumable` null 保真；`execution.py:6926-7150` lease_expired→`fence` 非死亡、独立死亡证据→`reclaim`→`interrupted(resumable=true)`+`enqueue_resume`；`execution.py:7724-7796` 读面默认无 reclaim（`EUREKA_RECLAIM_ON_READ=1` 才回退），`list_sessions_no_reclaim` 永不清扫；`state_axes_shadow.py:2-15,194-270` 退役为兼容投影（`canonical=False/deprecated=True`）；`builtin_tools.py:105-185,7916` 父接口消费 module17 envelope/await_child_outcome；`activation.py:31` pin 1.4.0。
- 注释矛盾（B ③-C5）：`session/config.py:187-219` 已清除「F34 15min 为主」旧文，改为 module17 单源 + policy 语义（grep `f34|F34` 0 命中）。
- 未做：真实运行期 `/state` vs `/session/status` HTTP 对拍（通道 B BLOCKED）；由 `test_k1a_state_read_four_axes.py` 进程内 live/durable/fallback 同形断言与 K1b 投影测试覆盖。

## 5. FC4 旧防呆执行器统一/退役 — **PASS**（通道 A；活测未做）

处置与代码核验（`runs/retired_paths_check.log`）：
- **K2 执行器**：`test_k2_policy_unification.py` 17 passed；`session/execution.py:4099,4160,4310-4438,6926-7150` 判死处置经 `provider.decide`；`enqueue_resume` 自动续跑；`test_mod17_resume_p3.py`/`test_mod17_four_axes_events.py`/`test_mod17_orphan_reconcile.py` 通过；`builtin_tools` 父接口生产调用点 + `test_k2_*` 通过。
- **G2 守护**：`f34_eureka_guard.py` 旧 transport/rootStrict/opt-in terminate 退役（`:211-217,1945-2014,2173-2187,2504-2510`）；`f34_hang_guard.py:3175-3246` 基类无独立死亡证据拒绝 terminate（`terminate_suppressed`）；`bridge_guardian.py` 旧 `_terminate_owned_hung_proc`/`owned_hung_detected` **0 命中**，仅 `owned_unhealthy_observed`（`:507-547,1234-1272`），仅进程退出/sidecar 死重启；`kernel_guardian.py` `_reclaim_unhealthy`/`action=reclaim` **0 命中**，`ours_unhealthy_no_kill` + `_escalate_slow`，`_respawn` 仅确死路径；`u0_aux_guardian.py` `.terminate(` **0 命中**，`ward_unhealthy_observed`/`kernel_unobservable_escalated`/`kernel_death_evidence_fn`；`start_dev.py:6969-7232` `_ensure_chatbox_guardian_coverage` + `guardian_coverage`；`guardian_config.py:71-93` 阈值单源。`f34_guard_supervisor.py` G2 未改（verify grep terminate=0）。
- 复跑（适配器）：`M0_G2_NEW` **26 passed**；`M0_G2_REG_GUARDIANS` **145 passed**；`M0_G2_REG_F34` **209 passed**（86.7s）；`M0_G2_REG_STARTDEV` **20 passed**。
- **C1 主进程**：`EurekaAgentService.ts:2756-2779`（interrupted true/null 等待不 abort、false reject）、`:2783-2815`（lease fencing/reclaimed 不 abort）、`:2996-3018`（terminal 三态）、`:2831-2887`（awaiting-human）；`channels/subagentState.ts:204-274`（三态 map）；`BridgeProcessManager.ts` 保持 exit/error-only（packaged 处置登记）；C1 测试 `C1_BG3_BG4` **8 files / 92 passed**。
- **U1a/U1b 渲染/模块12/10**：U1A_RENDERER_NEW 62 passed；U1A_MAIN_LEXICON 4 passed；M12_NEW 42 passed；M10_NEW 92 passed；M10_FULL 453 passed。**HARD-1 返修后 V1 复跑 `U1A_RENDERER_REG` 13 files / 245 passed（已关闭）**。

## 6. FC5 通信/桥健康面统一 — **PASS**（通道 A；活测未做）

- `comm_health.py:652-701` 经 module17 `map_transport_health`/公开映射；`u0_http_bridge.py:4455-4517` `comm_healthz_block` `_fill` **不覆盖真实采样**（仅在无 `bridge_to_kernel` 且 status 存在时填显式 `unknown` + `reason=kernel_channel:<status>;unwired`，transport 通道 `abnormal` 不伪装 `disconnected_confirmed`）；`u0_kernel_adapter.py:4229-4240,5216` 校验 axes 值域/跨轴不变量/未知键，compat 透传 `axes`；`u0_http_bridge.py:4760` pin 1.4.0，桥列表/status 带 canonical 轴（`u0_http_bridge.py:5447-5560`）。
- 复跑（适配器）：`M0_G1_TARGET` **121 passed**（含 `test_u0_compat_state_axes_passthrough.py`、`test_state_idempotency_redteam.py`、`test_activation_handshake_bridge.py`、`test_healthz_channel_truth.py`、`test_comm_health_transport.py`、`test_m17_comm_healthz_block.py`、`test_u0_module17_wiring.py`）；`M0_G1_REG` **119 passed, 2 skipped**。`TSC_CHERRY_NODE/WEB` 见 SOFT-8。
- 残余：五通道真实采样（sse/cherry_to_bridge）未全接 → unwired→unknown 诚实；见 B-C7/C-C10 残余（SOFT-1 已关闭）。

## 7. FC6 Cherry 主进程状态机对齐 — **PASS（HARD-1 已关闭）**

- 语义实现经 V1 读码确认：`interrupted(resumable=true/null)` 不 abort（`EurekaAgentService.ts:2756-2771,2996-3018`）；`lease_expired` 仅 fencing 不走 abort（`:2799-2815`）；`reclaimed` v2 对齐；`awaiting-human`（`:2831-2887`）；task truth/parse axes 已改；`channels/subagentState.ts` 三态映射（`:227-276`，单行 `case 'interrupted':` + `interruptedResumableWaitStatus()` helper，单参旧语义保持 `cancelled`）；`BridgeProcessManager` 处置登记；C1 目标套件 `C1_BG3_BG4` **92 passed**（`EurekaAgentService.watchdogAwaitingHuman/m17StalledNoDeath/phase0WatchdogReclaim/stateIdempotency.redteam/p3SlowIsUnknown/w5WatchdogTreeExempt/canonicalAxes` + `BridgeProcessManager.alignment`）。
- **HARD-1 返修关闭（V1 独立复跑）**：`U1A_RENDERER_REG` 13 files → **245 passed，rc=0**（`runs/adapter_evidence/fix1/20261215_225526/U1A_RENDERER_REG`）；`C1_BG3_BG4` 8 files → **92 passed，rc=0**；`subagentState.ts` 当前 sha256 `1921620d…`；写面仅该文件（BG-1 表内）。原 FAIL 留痕见 §1 HARD-1（已关闭）。

## 8. FC7 UI/委派/模块12/10 对齐 — **PASS（HARD-1 返修后复跑全绿；未覆盖项见 SOFT-4）**

- 通过项（适配器）：`U1A_RENDERER_REG` 13 files/**245 passed**（返修复跑，`fix1/.../U1A_RENDERER_REG`）；`U1A_RENDERER_NEW` 4 files/62 passed（`useSessionStatusView.anyaforger`、`useSessionStatusView.canonicalAxes`、`subagentState.canonicalAxes`、`subagentCallbacks.canonicalAxes`）；`U1A_MAIN_LEXICON` 4 passed；`M12_NEW` 4 files/42 passed；`M12_REC_LIGHT` 4 files/39 passed；`M10_NEW` 5 files/92 passed；`M10_FULL` 39 files/453 passed；`TSC_M12` PASS、`TSC_M10` PASS。
- 既有基线项：`M12_BASELINE_E1` 1 failed（既有基线，10 passed，与 U1b 一致）。
- tsc cherry：`TSC_CHERRY_NODE` 18 既有错误（0 in changed/new）；`TSC_CHERRY_WEB` 20 既有错误（0 in changed/new）；非新增。
- 未独立复跑：模块12 全量 68 files（RSS 门 1024MB 阻断，SOFT-4；U1b 自报 644 passed/2 既有失败）。
- 代码读码：`useSessionStatusView.ts:32-44,100-125,157-260`（axes 权威/三态/stale 守卫/legacy 仅兼容投影）；模块12 `sessionStatusView.ts:9-10`、`ClusterTreeCardModel.ts`、`SessionStatusStrip.tsx`、模块10 `orchestrator.ts:1581-1584`/`panelModel.ts` 仅观察映射；`blackbox/index.ts:54-58,464` 词汇对齐+仅观察声明。

## 9. FC8 审计对账 — **PARTIAL（代码/契约层关闭；文档项待 D1）**

- 全量对账表见 `test_reports/anyaforger_full_wiring/audit_reconciliation.md`（O1–O8 / S1–S11 / B-C1..B-C13 / C-C1..C-C10 / D §⑤ 1–22 全量逐项，处置+证据+残余）。
- 更新：SOFT-1（`run_opener_seq` 透传）已返修关闭（V1 复跑 K_K1B_NEW 42 / K_EVENT 128 / K_READMODEL_EVENT 252）；HARD-1 已关闭。
- 未闭合项：旧档 superseded 指针未追加（D1）、总档/契约提案 status=分析中、D1 未执行；其余代码/契约/测试层残余已归因（SOFT-2/3/4 等）。

## 10. FC9 双通道与独立复核 — **条件 PASS（通道 A 全绿；通道 B BLOCKED 已登记）**

### 10.1 通道 A（正式执行经 `test_entry_adapter.py`）

统一命令模板（每 case 独立 run-scoped evidence dir；`--case-timeout-s 115 --whole-timeout-s 118`；驱动脚本 `runs/run_channel_a.py <batch> <cases...>`；单 case 示例）：
```
python test_reports/_harness/test_entry_adapter.py --script test_reports/anyaforger_full_wiring/runs/case_pytest.py \
  --script-arg modules/模块17_anyaforger-system --script-arg -q \
  --cwd D:\eureka_agent --case-id K_M17 \
  --evidence-dir test_reports/anyaforger_full_wiring/runs/adapter_evidence/kernel/20261215_221935/K_M17 \
  --case-timeout-s 115 --whole-timeout-s 118
```
（node 类 case 用 `case_node.py <case_id>`，定义 `runs/node_cases.json`；`TSC_CHERRY_WEB` 额外 `--rss-limit-mb 2048 --approval-ref AGENTS-4.16-cherry-web-typecheck-2026-11-16`。）

| 批次 | 结果（适配器状态 / 通过数 / 耗时 / 证据） | 基线核对 |
|---|---|---|
| K_M17 | PASS / 49 passed / 2.1s / `adapter_evidence/kernel/20261215_221935/K_M17` | 与 M1 报告一致（49） |
| K_NEW | PASS / 87 passed / 5.2s / `.../K_NEW` | 新删改判据全绿（含红先证后）；无失败 |
| K_MOD17_SESSION | PASS / 83 passed / 8.9s / `.../K_MOD17_SESSION` | 既有 mod17 套件全绿 |
| K_READMODEL_EVENT | PASS / 250 passed / 41.2s / `.../K_READMODEL_EVENT` | 与 K1b 全量 250 一致 |
| K_SESSION_REG | PASS / 80 passed, 1 skipped / 54.4s / `.../K_SESSION_REG` | 既有 session 回归全绿；1 skip 为既有 |
| M0_G1_TARGET | PASS / 121 passed / 2.6s / `adapter_evidence/module0/20261215_222133/M0_G1_TARGET` | 与 G1 报告 121 一致 |
| M0_G1_REG | PASS / 119 passed, 2 skipped / 22.0s / `.../M0_G1_REG` | 与 G1 回归一致 |
| M0_G2_NEW | PASS / 26 passed / 2.6s / `.../M0_G2_NEW` | 新判据全绿（配置/守护） |
| M0_G2_REG_GUARDIANS | PASS / 145 passed / 11.5s / `.../M0_G2_REG_GUARDIANS` | 全绿 |
| M0_G2_REG_F34 | PASS / 209 passed / 86.7s / `.../M0_G2_REG_F34` | 与 G2 回归一致 |
| M0_G2_REG_STARTDEV | PASS / 20 passed / 2.1s / `.../M0_G2_REG_STARTDEV` | chatbox coverage/bridge standalone/ensure 全绿 |
| C1_BG3_BG4 | PASS / 8 files, 92 passed / 18.4s / `adapter_evidence/cherry2/20261215_222602/C1_BG3_BG4` | 与 C1 报告一致 |
| U1A_RENDERER_NEW | PASS / 4 files, 62 passed / 5.8s / `.../U1A_RENDERER_NEW` | 新测试全绿 |
| U1A_MAIN_LEXICON | PASS / 1 file, 4 passed / 3.1s / `.../U1A_MAIN_LEXICON` | 全绿 |
| U1A_RENDERER_REG（初跑） | FAIL / 13 files, 244 passed, 1 failed / 17.7s / `adapter_evidence/cherry2/20261215_222602/U1A_RENDERER_REG` | NEW 回归（HARD-1）；U1a 21:16 曾 31 passed |
| **U1A_RENDERER_REG（返修复跑）** | **PASS / 13 files, 245 passed / 17.2s / `adapter_evidence/fix1/20261215_225526/U1A_RENDERER_REG`** | HARD-1 关闭；无新增失败 |
| **C1_BG3_BG4（返修复跑）** | **PASS / 8 files, 92 passed / 17.8s / `adapter_evidence/fix1/20261215_225526/C1_BG3_BG4`** | 与初跑/基线一致 |
| **K_K1B_NEW（返修复跑）** | **PASS / 42 passed / 3.1s / `adapter_evidence/fix1/20261215_225526/K_K1B_NEW`** | 原 40 + 新增 2（run_opener_seq 透传红先证转绿）；定向 `-k run_opener_seq` 4 passed |
| **K_EVENT（返修复跑）** | **PASS / 128 passed / 8.3s / `adapter_evidence/fix1/20261215_225526/K_EVENT`** | K1b event 目录全绿 |
| **K_READMODEL_EVENT（返修复跑）** | **PASS / 252 passed / 36.1s / `adapter_evidence/fix1/20261215_225526/K_READMODEL_EVENT`** | 原 250 + 新增 2；无新增失败 |
| M12_NEW | PASS / 4 files, 42 passed / 4.7s / `.../M12_NEW` | 与 U1b 新测试 42 一致 |
| M12_REC_LIGHT | PASS / 4 files, 39 passed / 4.7s / `adapter_evidence/cherry7/20261215_223745/M12_REC_LIGHT` | 相关轻量回归全绿 |
| M12_BASELINE_E1 | FAIL / 1 file, 10 passed, 1 failed / 2.1s / `.../M12_BASELINE_E1` | 与既有基线一致（terminalViewFact E1） |
| M10_NEW | PASS / 5 files, 92 passed / 3.7s / `.../M10_NEW` | 与 U1b 92 一致 |
| M10_FULL | PASS / 39 files, 453 passed / 14.1s / `.../M10_FULL` | 与 U1b 453 一致 |
| TSC_M12 / TSC_M10 | PASS / rc=0 / 5.2s, 2.6s / `.../TSC_M12`, `.../TSC_M10` | 基线 PASS |
| TSC_CHERRY_NODE | adapter FAIL(rc=2) / 18 既有错误（0 在改动/新增文件）/ 4.2s / `adapter_evidence/cherry3/20261215_223211/TSC_CHERRY_NODE` | 与 C1 基线 18 条一致 |
| TSC_CHERRY_WEB | adapter FAIL(rc=2) / 20 既有错误（0 在改动/新增文件）/ 6.4s / `.../TSC_CHERRY_WEB`（2048 例外，child RSS 1136.6MB） | 与 U1a TSC_web 20 条一致 |
| M12_FULL / M12_FULL_A/B / M12_FULL_1..4 / M12_REC | **BLOCKED(resource_rss_high)**（child tree 992–1060MB + adapter 32 > 1024） / `adapter_evidence/cherry{2,3,4,5,6}/**` | 资源门阻断（SOFT-4），未伪造 PASS |

- 首轮 cherry 用 `C:\Program Files\nodejs\node.exe`(v24.11.1) 时 vitest 树 RSS 1.18–1.25GB 被 adapter 阻断（`adapter_evidence/cherry/20261215_222347`）；改 `C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe`(v24.18.0)+`--maxWorkers=1` 后通过（RSS 0.24–0.69GB）。
- 汇总 JSON：`runs/adapter_summary_{kernel,module0,cherry,cherry2,cherry3,cherry4,cherry5,cherry6,cherry7}.json`；抽取脚本 `runs/extract_evidence.py`。
- 适配器边界说明：适配器只判时间墙/资源门/退出码；tsc rc=2 的「FAIL」不自动等于产品红，已对照既有错误清单核对 0 条落在改动文件。

### 10.2 通道 B（MDLT 隔离活测）— **BLOCKED(资源门/环境)**

- 结论：`BLOCKED`，详见 `lived/BLOCKED.md`；manifest 字段草案 `lived/manifest.md`（`recipe_id=anyaforger_full_wiring_live, version=v1, applies_to, phases{P0,P1,P2,P3}, evidence`）；recipe 未注册于 `recipes.yaml`（unknown recipe 按 MDLT 规则拒绝执行）。
- 阻塞理由：(1) 现场 avail=8382.1MB/load=70%，spawn 峰值 ~2.9GB 后投影 ≈5482MB < 6144MB 硬门（目标 8192MB）；(2) 活栈在跑（start_dev chatbox 36932、kernel_guardian 33664、bridge 44772、f34 guards 20012/44248），不得触碰；(3) 无已领用隔离 offset/独立 userData/临时 DB 窗口；(4) recipe/manifest 未注册；(5) 时间/配额窗口不足。
- 未启动任何实例、未注入提示词、未触碰活栈；**未伪造 PASS**。人类活测清单见 `lived/BLOCKED.md`（12 项：/state 四轴、question awaiting、interrupted auto-resume、reclaim 可续、bridge health-miss 不杀、f34 无 terminate、Cherry watchdog、读面无 reclaim、healthz comm 诚实、UI 展示、父接口、清理）。

## 11. 并发漂移核对（归属不明/已归因项，不回退）

| 文件 | 报告写后值（实施叶） | V1 当前实测 | 归因 / 影响 |
|---|---|---|---|
| `modules/模块i_EurekaProkaryon/session/router.py` | K1a `0ae2e288…`（GROUP_PACK 记当前 `99de67c8…`） | `99de67c8311de846111e79f5d7d85b5903748fbfbf6c06805f3a3e77edcc081f` | 并发任务 `20261215_模块0_桥全局事件流尾随修复.md`（21:30 文档/修改 tail+cursor）mtime 22:01；K1a/K2/K1b 新测与回归 V1 复跑全绿（§3）；不回退 |
| `modules/模块i_EurekaProkaryon/session/http_api.py` | K1a `2fe6c70f…`（GROUP_PACK 记 `e8bf00cf…`） | `c8cfdd23e33ffa0a9e96531282e682d34d7b64dd17ad4832ca08ad1f055a621e` | 并发漂移（mtime 22:17:18，返修批 22:49+ 未触碰）；K_SESSION_REG/K_MOD17_SESSION/K_READMODEL_EVENT 等 V1 复跑全绿；不回退 |
| `event/port.py` / `event/gateway.py` / `event/test_k1b_envelope_contract.py` | K1b 追加批修改 | `018227c5…` / `36058a59…` / `24a453f1…` | 返修范围（主线程返修令 + K1b 变更档「追加批」记录）；`run_opener_seq` 透传已复跑关闭（K_K1B_NEW 42 / K_EVENT 128 / K_READMODEL_EVENT 252） |
| `cherry.../channels/subagentState.ts` | C1 返修后 `1921620d…` | `1921620d7afbd9900aee9fcae95b8bd68a5ab2f6ee3db3920982da72e1f92a42` | 与 FIX_HARD1 hash_after_fix 一致；BG-1 表内；HARD-1 关闭 |
| `u0_kernel_adapter.py` | G1 `1FC20BFD…` | `c0b1932bfd285fe5…` | 同上任务（mtime 21:52）；M0_G1_TARGET 121 passed |
| `u0_http_bridge.py` | G1 `E2D0E682…` | `ff52507d602f1447…` | 同上任务（mtime 21:53）；M0_G1_TARGET 121 passed；pin 1.4.0/comm 诚实/_canonical_axes_from_frame 仍在 |
| `start_dev.py` | G2 `4cff647e…` | `4cff647e4454c9217a22a7d917fae9dcfc3783e1f787e95eac24b2af00038d05` | 一致（无漂移） |
| 其余 kernel/module0 生产文件（execution/config/builtin_tools/state_axes_shadow/activation/projector/query/rewind/store/comm_health/bridge_guardian/f34*/kernel_guardian/guardian_config/u0_aux_guardian） | 各叶报告 | V1 逐一 sha256 复算**全部一致**（`runs/pins_surface_verify.log`） | 无漂移 |

- 归属不明项：无（4 个漂移文件均可归因到同一并发变更档；cherry 7 个非本任务改动文件归因到 5 份其他 12-15 变更档，见 SOFT-6）。
- 结论：当前 hash/测试状态不受破坏——K1a/K2/K1b 与 G1 目标/回归均 V1 在当前文件上通过；`event/port.py`/`gateway.py` 的 `run_opener_seq` 残差已返修关闭（SOFT-1 关闭）；返修批（22:49–22:53）改动仅 `subagentState.ts`、`event/port.py`、`event/gateway.py`、`event/test_k1b_envelope_contract.py` 与两份变更档/报告（均在授权/返修令范围，runtime logs 除外）。

## 12. 未覆盖 / 不可判定项

1. 通道 B 全链路（真实核+桥+Cherry/HSG 隔离实例、真实 provider 注入）→ `BLOCKED`（资源门/环境）；未观测，不可判定产品行为层（不写成红绿）。
2. 模块12 全量 68 文件 vitest → 适配器 1024MB RSS 门阻断（SOFT-4）；已覆盖新/对齐 4 文件、相关轻量 4 文件、既有 E1 失败文件；全量「644 passed/2 既有失败」未获独立复现。
3. 真实人类 GUI 观感/活测（V6）→ 未发生（停点 ③）。
4. FC10 锚点/current-note/Homura/D1 文档收口 → 未执行（待主线程/D1）。
5. 旧档 superseded 指针（22 旧档）→ 未做（待 D1）。
6. Geass 事务终态 JSON 未按 submission_id 独立查询（以 public 落盘实态+CHANGELOG LANDED 为据）。

## 13. 返回主线程的返修/处置清单（建议）

1. **HARD-1（已关闭）**：C1 返修 + V1 复跑 `U1A_RENDERER_REG` 245 passed、`C1_BG3_BG4` 92 passed，关闭。
2. **D1（闭合前置）**：补旧变更档 superseded 指针；完成总档/契约提案 status 与最终结果；四锚三值更新；主线程 `current-note.md` G2 closeout；Homura 续更；交付前校验。**V1 结论：可进入 D1 收口（条件：D1 项完成 + 通道 B BLOCKED 保留登记，不得伪 PASS）。**
3. **残余处置（非阻断但需登记/排期）**：SOFT-1 已关闭（`run_opener_seq` port/gateway 透传；写面扩展已在 K1b 变更档记录）；SOFT-2 模块12 f27 owner ack；SOFT-4 模块12 全量未独立复跑（RSS）；O8 参数集中单源；N1/BRG 契约；Inputbar 多块去重。
4. **通道 B**：资源窗口满足后按 `lived/BLOCKED.md` 12 项清单 + `lived/manifest.md` 执行；如需注册 recipe/manifest 正本，请主线程/owner 处理（V1 写面不允许）。
