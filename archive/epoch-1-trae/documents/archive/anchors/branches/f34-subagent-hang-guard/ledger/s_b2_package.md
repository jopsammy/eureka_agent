# f34 · S-B2 收口准备包（静态证据 + 可执行方案）

> **角色**：S-B2（f34 收口准备叶）。**只做静态证据整理 / 方案**；不跑 live、不启 dev、不启停共享核/桥、不改产品码、不写 `public/**`/`current-note.md`/rules/根 AGENTS。
> **写面**：`.trae/specs/f34-subagent-hang-guard/ledger/**` + `note.md`（append）。
> **日期**：2026-11-07。**本包不宣称 f34 闭合，也不宣称 CP-f34-2 / C-f34-3 双通道全绿。**

## 四锚已读（强制记录）

| 锚 | 路径 | 读取 |
|---|---|---|
| spec.md | `.trae/specs/f34-subagent-hang-guard/spec.md` | **全文已读**（305 行） |
| topology.md | `.trae/specs/f34-subagent-hang-guard/topology.md` | **全文已读**（218 行） |
| tasks.md | `.trae/specs/f34-subagent-hang-guard/tasks.md` | **全文已读**（677 行） |
| checklist.md | `.trae/specs/f34-subagent-hang-guard/checklist.md` | **全文已读**（988 行） |
| note.md（非第五锚） | `.trae/specs/f34-subagent-hang-guard/note.md` | 关键段已读（§⑨/§⑩/§⑫/§⑳/末段 855–1002） |

读取时间：2026-11-07（本轮执行前）。另读：`branch_gap_audit.md` f34 段（§二 行63 / §3.3）、`test_reports/f34/f34e/b6_live/REPORT.md`、`test_reports/f34/w1/{LIVE_PREREQ.md,T3-5_ROOT_CAUSE.md}`、`redteam_20261104/phaseB/{SUMMARY.md,gate_package.md}`、`public/schema/subagent/root_terminal_record.schema.json`（只读）。

---

## 一、CP-f34-2 缺口清单（逐条判据 / 证据 / 缺口 / 复算命令 / owner）

> **先消歧**：`CP-f34-2` = **检查点「双通道全绿（E/D 分线）」**（checklist §二 行35），**不是** `C-f34-2`（实现落地判据，已闭合）。
> `C-f34-2`（实现）= **已闭合（附 G-5）**；且 **G-5 现已由契约补齐** → 见 §1.0。

### 1.0 C-f34-2 / G-5 静态复核（本轮新发现）

| 判据 | 现状 | 证据 | 复算命令（只读） | owner |
|---|---|---|---|---|
| C-f34-2 默认 15min | 已闭合 | `f34_hang_guard.py:85 DEFAULT_WINDOW_MS = 900_000` | `Select-String -Path modules\模块0_核适配层\f34_hang_guard.py -Pattern "DEFAULT_WINDOW_MS = 900_000"` | f34 |
| C-f34-2 特批 `hangWindow` + N7 审计 | 已闭合（通道 A） | `f34_hang_guard.py:1430-1522`（`n7_audit`、非法回退默认）；`test_f34_hang_guard_logic.py::test_an7_*` | §五 F40 复算（3 passed） | f34 |
| **G-5 `graceMs/confirmMs` 契约对齐** | **已闭合（2026-11-05 已补）** | `public/config_template/subagent_limits.schema.json` **@version 1.1.0**，`timeouts.graceMs=30000` / `confirmMs=5000`（含 defaults） | `Get-Content public\config_template\subagent_limits.schema.json -Raw`（只读） | f34（已完成）；**checklist §十九「无 graceMs/confirmMs」为旧口径，应回改** |

> **结论**：`C-f34-2` 不再有 G-5 未闭合项。**CP-f34-2 未闭合的原因已收敛为「双通道真机证据」**，与实现契约无关。

### 1.1 CP-f34-2 子判据总表

| 子项 | 判据 | 当前证据 | 三值 | 缺口 | owner |
|---|---|---|---|---|---|
| CP-2a | **T1** 真机：eureka 真实 child 静默→仲裁终止→主进程动作→父 task 收 cancelReason | 历史：`f34e/b6_live/REPORT.md §1`、`f34e/live/REPORT.md`（2026-10-21/22 旧代码，root `ses_ea11da20…`/child `ses_ea089112…`） | **当前不可判定**（当前版本未重跑） | `fix_r1~r4`/root 语义批之后**未在同一版本重跑** | f34 live 叶（GL-S5-W1-INFRA）+ 人类窗口 |
| CP-2b | **T8** 真机：父自动 retry 新 running 子 | 历史：`b6_live/REPORT.md §1`（同 §1 「父自动 retry 新 running 子」） | **当前不可判定**（同上） | 同上（与 T1 同窗重跑即可） | f34 live 叶 |
| CP-2c | **T2** V10.3：真实双叶（静默终止 / 活跃存活）、零父 user、结构化终态投影、frameId 同值 | `w1_live/fix_r3_live/T2/result.json` + GN-004 `ses_e61d78869ffe7MhRRi5rm15nPK`（7/7，附原生 T4/T5=false 披露） | **已闭合（条件签收，附披露）** | 原生探针 T4/T5=false 已披露、经 guard-aware 重算；非阻断 | f34 |
| CP-2d | **T3-1/3-2/3-4**（同一样本）：逐层≥2 证据 / delivered+零 fallback / `guard/failed/arbitrated`+mismatch=false | `w1/t3_record_20261103/T3R/result.json.criteria` + `terminalAttribution_records.json` | **已闭合** | — | f34 |
| CP-2e | **T3-5** 后代同终态 | guard subtree：`w1/clean_20261103/T3/t3_5_terminal_events_strict.json`（3/3、`missing=[]`）**已闭合**；**node-scope 变体：当前不可判定** | **部分闭合** | node-scope 待 N6/N7/N13 人类裁决（见 §三） | 人类 + f27/cherry（若选选项2） |
| CP-2f | **root-auto 真实路径**：root 严格级终止 + 起搏 + 根恢复，**真实 provider** | 受控 provider（红队）：`redteam_20261104/phaseB/root_strict/result.json` = PASS（treeSilence 10152ms≥9000、27 次 in-flight 全空、`delivered=true`、`F34-RT-RECOVERED`）；**fake provider 证据**：`f34e/b6_live/root_auto/summary.json`（`syntheticContinuationMarked=false`）= **排除** | **当前不可判定（真实模型路径）**；受控 provider 边界已 PASS | **唯一缺口 = 「真实 provider/真实模型」样本**（或人类裁定接受受控 provider 边界） | f34 live 叶 + 人类（provider/资源/裁决） |
| CP-2g | E/D 双线双通道全绿 | 通道 A：pytest 90/91、vitest 22+68、typecheck 仅既有基线；通道 B：T2/T3/case0/root-auto(受控) | **未全绿**（被 2f/2a-2b/2e 拖住） | 见「最短闭合路径」 | f34 + 人类 |
| CP-2h | 人类 final [V] 签收 | 未发生 | **未闭合** | 人类裁决 | 人类 |

### 1.2 明确「还差什么」才能闭合 CP-f34-2

1. **T1/T8 同版本重跑**（一个 dev 窗口，真实模型）：判据 = 静默子终止 + 主进程动作 + 父 task part `cancelReason`（guard→failed/arbitrated 或 human 驱动口径）+ 父自动 retry；证据落 `test_reports/f34/w1_live/**`，经 F40 适配器执行。
2. **root-auto「真实 provider」样本**：二选一——
   - (A) 造「真实 provider + 受控网络故障（代理黑洞）」样本（模型 id 真实、continuation 由真实模型生成）；或
   - (B) **人类裁定**接受「受控 provider 边界」为 root-auto 的充分证据（即 `phaseB/gate_package.md` 选项 A）。
3. **T3-5 node-scope 裁决**（N6/N7/N13）：若人类要求 node 终止也须后代终态，则转 f27/cherry 产品需求（选项2），**不由 f34 闭合**；否则以 guard subtree 样本作为 f34 的 T3-5 正本。
4. **人类 final [V]**：在 1–3 后由人类签收（CP-f34-2 聚合检查点，非技术判据）。

### 1.3 可复算命令（只读；owner/后续叶执行）

```powershell
# 1) 默认窗口 15min
Select-String -Path "D:\eureka_agent\modules\模块0_核适配层\f34_hang_guard.py" -Pattern "DEFAULT_WINDOW_MS = 900_000"

# 2) N7 审计事件
Select-String -Path "D:\eureka_agent\modules\模块0_核适配层\f34_hang_guard.py" -Pattern "n7_audit|hang_window_ms"

# 3) A-N6 / A-N7 通道 A（经 F40 唯一入口；本轮已跑，见 §五）
python test_reports\_harness\test_entry_adapter.py --script python `
  --script-arg -m --script-arg pytest `
  --script-arg "modules\模块0_核适配层\test_f34_hang_guard_logic.py::test_an6_retry_counts_as_no_activity" `
  --script-arg "modules\模块0_核适配层\test_f34_hang_guard_logic.py::test_an7_per_task_hang_window_and_audit" `
  --script-arg "modules\模块0_核适配层\test_f34_hang_guard_logic.py::test_an7_invalid_hang_window_falls_back_to_default" `
  --script-arg -q --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir ".trae\specs\f34-subagent-hang-guard\ledger\s_b2_static_evidence_v2"

# 4) T3-5 guard subtree（读取既有证据，不重跑）
python -c "import json;d=json.load(open(r'test_reports/f34/w1/clean_20261103/T3/t3_5_terminal_events_strict.json',encoding='utf-8'));print(d.get('terminal_events_judgement'))"

# 5) root-auto 受控样本（读取既有证据）
python -c "import json;d=json.load(open(r'test_reports/f34/w1/redteam_20261104/phaseB/root_strict/result.json',encoding='utf-8'));print({k:d.get(k) for k in ('root_strict_met','terminatedBy','root_repacing_result','recovery')})"
```

---

## 二、真实 root-auto：现状与最小真机测试方案（**本轮不执行**）

### 2.1 当前证据（fake / 不可判定）

| 证据 | 性质 | 关键字段 | 判定 |
|---|---|---|---|
| `test_reports/f34/f34e/b6_live/root_auto/summary.json` | **fake E-d**（`syntheticContinuationMarked=false`） | `root_arbitration.terminated=true`、`root_repacing_result.delivered=true` | **直接排除**，不得判绿（人类批#2 #5） |
| `test_reports/f34/w1/redteam_20261104/phaseB/root_strict/result.json` | **受控 provider 边界**（真实核/桥/guard；唯一替换 = provider 上游） | `treeSilence=10152ms≥3×3000`、in-flight 27 次全空、`terminatedBy=f34d_hang_guard`、`delivered=true`、`F34-RT-RECOVERED`、`bare_prompt_count=0` | **PASS（受控 provider 边界）**；**不=真实模型路径** |
| `test_reports/f34/w1/cherry_mainaction_20261104/canonical/**` | 样本A：eureka root main-action **403 结构阻断**；样本B：guard 作用域根（Cherry child）main-action 200 + TerminalRecord | 样本B `trm_d0a95a5f…` 四路同帧 | 样本B 证明 main-action 机制可用，**不证明 eureka root-auto** |
| `test_reports/f34/w1/root_semantics_20261104/live/**` | dev-41 eureka root main-action `RootTerminalRecord` 三路同帧 | `trm_0d031c04…`、scope=root/parent=null | root 记录技术面 PASS；真实模型路径仍另项 |

> 结论：root-auto 的**判据机制**已被受控样本覆盖；**唯一未证的是「真实 provider/真实模型」**。

### 2.2 最小真机测试设计（供后续 live 叶执行）

**设计 A（推荐，严格满足 LIVE_PREREQ §7-a「非 fake、有真实 model id」）**：真实 provider + 受控网络故障。

| 维度 | 设计 |
|---|---|
| **dev/窗口** | 单 offset 实例（避开 1–10 与近期槽；例：offset 26 → vite 5199 / cdp 9359 / api 23359），三口实测 FREE + `OFFSET_REGISTRY.md` append 领用；共享核 4096 / 桥 8770 **只读 attach，不重启**。 |
| **注入** | 本地 HTTP 代理置于 app→真实 provider 之间：对**攻击回合**请求**不响应（黑洞）**，对**续跑回合**转发到真实 provider；模型 id 保持真实（如 deepseek-flash），**不出现 fake 标记**。配置注入前后 SHA256 快照 + 精确还原。 |
| **触发** | 向 eureka root 发送一个需真实生成、且会经代理的 prompt（`agent:"eureka"`）；根进入 busy、无 in-flight part、3×window（建议 window=3000ms，strict=9000ms）静默。 |
| **观测点** | ① guard `events.jsonl`：`root_strict_pending` → `root_arbitration.terminated=true`、`treeSilence≥3×window` → `root_repacing_attempt/result delivered=true`（`syntheticContinuation=true`）；② 核 DB/消息：攻击 user 1 条 + 续跑 synthetic 1 条 + assistant 恢复文本；③ 起搏上游真实模型 SSE 帧 >0；④ `bare_prompt_count=0`、父/根 user delta=0；⑤ 器械自检：guard PID/heartbeat seq 前进、in-flight 采样 N≥10 全空、busy 有观测、SSE frames>0。 |
| **六值** | `PASS`（全部判据成立）/ `FAIL`（判据成立但反例）/ `BLOCKED`（前置/资源/审批不过，不注入）/ `UNDECIDABLE`（观测动作未发生/未接通）/ `STALL`（30s 无进展）/ `TIMEOUT`（到墙）。**BLOCKED/UNDECIDABLE 不得写成产品红/绿。** |
| **时间墙** | 单 case **≤120s**（strict 9s + confirm 5s + repacing + 恢复，实测应 <60s）；whole **≤120s**（如需 300s 得 `--approved-overrun --approval-ref`）；step **≤30s**；stall **30s**；资源 RSS <1024MB、avail ≥6144MB；finally 精确 PID 树清理 + 配置还原 + 端口释放。 |
| **红先证** | RED（反事实：断言 `terminated=false` 或 `delivered=false` 必 `AssertionError`）+ GREEN（正向）；两跑均留证据。 |
| **执行入口** | 一律经 **F40** `test_reports/_harness/test_entry_adapter.py`；证据落 `test_reports/f34/w1/<live-batch>/**`（由后续 live 叶写，非本叶）。 |

**设计 B（退路，成本最低）**：不补真实模型样本，由**人类裁定**接受 `phaseB/gate_package.md` 选项 A（受控 provider 边界为 root-auto 充分证据，销项）。

### 2.3 Live 前置（两设计共用）

1. **窗口协同**：与 f27 R9 / f36 W6 错峰 + 对方显式 ack（`cross-branch-coordination`）；不启停共享核/桥。
2. **资源门**：`avail ≥6144MB`（目标 ≥8192）；单 dev ≈2.6GB + guard；不得并存 2 套 dev；本进程 RSS <1GB。
3. **部署态**：4096 有 LISTEN 且 lease.pid == owner；`GET /` version 可读；一次 terminate 的 `record.frameId == terminal.frameId`。
4. **provider**：真实凭据有效；代理黑洞可控；配置 snapshot/restore SHA256 一致。
5. **offset**：三口 FREE + registry append；CDP ≠9333（禁 baseline 作前置门）。
6. **F40 审批**：默认 `case=120s/whole=120s` 无审批；>120s 需 overrun 审批；>5min 需人类专项授权（本设计不需要）。
7. **清理边界**：只按自记 PID 树 `taskkill /PID <pid> /T /F`；不按名/端口模糊杀；不碰他线 dev / 共享核桥 / 人类 Cherry。

> **本轮声明**：以上为方案，**未执行**，**不产生任何 live 红/绿**。

---

## 三、T3-5 / N6 / N7 / N13（含编号消歧）+ 证据 + 裁决需求 + 建议

> **编号撞号（必须显式记录）**：
> - **A-N6 / A-N7**（note §⑩ 行261；checklist §三）= 原设计判据：`retry` 计无活动 / per-task `hangWindow` 自填+审计。
> - **N6 / N7（T3-5 域）**（checklist §十 10.6）= T3-5 判据改判 / node 终止补后代投影。
> - **N6 / N7（W1-INFRA 域）**（note 行400–401）= T2 决策 tick 无 stream 过渡事件 / 无 f34 专用 live 执行器。
> 本包按任务要求同时给出 A-N6/A-N7 与 T3-5 域 N6/N7/N13，避免把不同域的同号混为一谈。

### 3.1 T3-5

| 项 | 证据 | 三值 | 裁决/动作 |
|---|---|---|---|
| T3-5 **guard subtree** | `w1/clean_20261103/T3/t3_5_terminal_events_strict.json`：`terminal_events_judgement.ok=true`、`missing_descendants=[]`、3/3 `guard/failed/arbitrated` | **已闭合** | 作为 f34 的 T3-5 正本 |
| T3-5 **node-scope 变体** | `T3-5_ROOT_CAUSE.md`：主因 = **判据-驱动不匹配**（UI 默认 `scope=node`=「仅终止该节点」，T3-5 却要求子树全覆盖）；核已级联 abort（C1/C2 `MessageAbortedError`），但 renderer 无后代 terminal 帧 | **当前不可判定** | 待 N6/N7/N13 人类裁决 |

### 3.2 A-N6（retry 计无活动）— 现状：已实现 + 通道 A 绿

| 项 | 内容 |
|---|---|
| 设计口径 | note §⑩ 行261：`retry` 无 part **计无活动**（会终止） |
| 实现/测试 | `f34_hang_guard.py` 把 `status_type=="retry"` 视为 busy；`test_f34_hang_guard_logic.py::test_an6_retry_counts_as_no_activity`：`red_green("A-N6 retry is busy", status_type, "retry", "idle")` + `target == ses_child` + selfcheck |
| 本轮复算 | 经 F40：**3 passed / 1.26s**（`ledger/s_b2_static_evidence_v2`） |
| 三值 | **通道 A 已闭合**；通道 B（真实 retry 形态）**未单列证据** |
| 建议 | 维持现口径（retry=无活动）；如需强化，在 T1/T8 重跑窗口顺带造真实 `retry` 样本，登记即可，**无需人类新裁决** |

### 3.3 A-N7（特批允许自填 + 审计留痕）— 现状：已实现 + 通道 A 绿

| 项 | 内容 |
|---|---|
| 设计口径 | note §⑩ 行261 / spec I5：per-task `hangWindow` **允许模型自填 + 须审计留痕**；不填=默认 15min |
| 实现/测试 | `f34_hang_guard.py:1430-1522`：从父 task part `input.hangWindow`/`metadata.hangWindowMs` 解析；合法则覆盖（5000ms），非法回退默认；落 `n7_audit`（`hang_window_ms`/`sessionId`/`treeRootId`/`source=task-part`）。测试：`test_an7_per_task_hang_window_and_audit` + `test_an7_invalid_hang_window_falls_back_to_default` |
| 本轮复算 | 经 F40：**3 passed / 1.26s**（同上证据目录） |
| 三值 | **通道 A 已闭合**；**「真实模型是否会在真实回合自填 hangWindow」= 通道 B 未证** |
| 建议 | 口径不变（允许自填+审计）；若 CP-f34-2 要求「特批路径真机」，在 live 窗口加一步「模型按提示词自填 hangWindow → `n7_audit` 命中」；否则登记为「设计+通道 A 已证，真实模型自填未采样」 |

### 3.4 N13（T3-5 判据时间窗 vs 投影收敛）

| 项 | 内容 |
|---|---|
| 证据 | `retry_20261103`：T3-5 窗口内 depth3 `session_1793640938319_95d0w5234` 仍 running；窗口后（+2–3min）收敛 `succeeded`（`T3/post_descendants_dom.json`） |
| 性质 | **观测窗 vs 投影收敛时序**：DOM 投影滞后于核执行终止 |
| 三值 | **待人类裁决**（与 N6 同域） |
| 建议 | f34 闭合以**终止记录（`terminal_events`/`TerminalRecord`）**为准，不以「窗口内 DOM 即时状态」为准；DOM 收敛时限/责任归 f27/cherry（模块12 投影）。给 T3-5 定义显式**结算窗**（如 confirm+settle 后判定），并在判据中区分「核执行终态」与「renderer 投影终态」 |

### 3.5 T3-5 域 N6 / N7（checklist §十 10.6）— 待人类裁决

| 项 | 内容 | 选项 | 建议 |
|---|---|---|---|
| **N6** | T3-5 判据改判（1a/1b） | 1a 起 guard 驱动 T3（与 T3-1/T3-2 自洽）；1b 保留 UI node 驱动，后代改判「核执行终止」 | **选 1a**：T3 本质是 guard 测试（T3-1/T3-2 已依赖 guard 事件）；node 语义作为独立产品需求另账 |
| **N7** | node 终止是否补后代终态投影（选项2） | 2 在 `terminateClusterNode`/`useClusterTreeActions` 为已 abort 后代补 terminal frame | 若人类要「node 终止→后代 UI 终态」，**转 f27/cherry 产品需求**（复用 `stopSessionCascade`，注意 UI 文案语义）；**不作 f34 闭合门** |
| **N13** | 判据时间窗 vs 投影收敛 | 见 §3.4 | 以终止记录为准 + 定义结算窗；DOM 收敛归 f27 |

> **一致性建议**：N6/N7/N13 三者应**一并裁决**，避免「1a 通过但 N13 用 DOM 即时态又判红」的自相矛盾。

---

## 四、C-f34-3 双通道全绿：通道 A/B 缺口与最短路径

> 口径：`C-f34-3` 现为 **已闭合（授权口径）**；但**严格「双通道全绿」仍未达成**，CP-f34-2 不受益于授权。以下列缺口。

### 4.1 通道 A（过饱和机械化测试）

| 面 | 现状 | 缺口 |
|---|---|---|
| guard pytest | 90/91 passed（logic/integration/eureka/mapping） | 无功能缺口 |
| cherry vitest | root record 4 + 回归 82；主行动 22；终止回归 68 | 无功能缺口 |
| typecheck | node exit=2（1 错 `R9BusContract.test.ts:140`）/ web exit=2（2 错 `R2C1DetailSafe.r2c1.test.tsx:17,28`） | **预存在、非 f34 写面**；人类已授权接受，**未修复**（独立支线） |
| A-N6/A-N7 | 本轮 F40 复算 3 passed | 通道 A 无缺口；真实模型自填属通道 B |

### 4.2 通道 B（MDLT 机械活测）

| 面 | 现状 | 缺口 |
|---|---|---|
| T1/T8 | 历史旧代码通过 | **当前版本未重跑** → 当前不可判定 |
| T2 | fix_r3_live 7/7（附原生 T4/T5=false 披露） | 条件签收；非阻断 |
| T3-1/3-2/3-4 | t3_record_20261103 同一样本闭合 | 无 |
| T3-5 | guard subtree 闭合；node-scope 待裁 | N6/N7/N13 |
| root-auto | 受控 provider PASS；真实模型未证 | **真实 provider 样本**（或人类裁定接受受控边界） |
| case 0 | C-f34-4 已闭合（CASE0FG2） | 无 |

### 4.3 最短路径（按投入产出排序）

1. **单窗口重跑 T1/T8**（真实模型，现有 guard/主进程代码）：补齐 CP-2a/2b。
2. **root-auto 真实 provider 样本**（设计 A）或**人类裁定选项 A**（设计 B）：补齐 CP-2f。
3. **人类一并裁 N6/N7/N13**：决定 T3-5 node-scope 是否属 f34 门（建议不属，选 1a + 转 f27）。
4. **人类 final [V]**：CP-f34-2 聚合签收。
   > 1+2 可并行（不同窗口），3 可离线裁决；完成 1–3 后 CP-f34-2 具备签发条件。

---

## 五、静态复算（经 F40 · wall / 资源）

| 项 | 值 |
|---|---|
| 唯一入口 | `test_reports/_harness/test_entry_adapter.py`（F40） |
| 命令 | `--script python -m pytest` 三个 node id：`test_an6_retry_counts_as_no_activity` / `test_an7_per_task_hang_window_and_audit` / `test_an7_invalid_hang_window_falls_back_to_default` |
| 结果 | `counts={'PASS':1}`，`exit_code=0` |
| pytest | `3 passed in 1.26s` |
| **wall** | 适配器 `total_wall=7.742s`（case 墙 ≤120s、whole ≤120s；未触墙） |
| 资源门 | preflight 通过；avail≥6144；未起 dev/核/桥；未触 `public/**` 写 |
| 证据 | `.trae/specs/f34-subagent-hang-guard/ledger/s_b2_static_evidence_v2/**`（`result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/`resources.json`/`orphans.json`） |
| 器械自检 | stdout 有 `3 passed`（观测动作确实发生）；stderr 空 |

> 说明：首跑因 `whole-timeout-s=300` 未审批被 F40 `BLOCKED(approval_required)`（**未 spawn**），改用 120/120 后 PASS；两次均如实留证（`s_b2_static_evidence/` 为被拒轮）。

---

## 三段交接（rules-5）

### (1) 工程过程

1. 读齐 f34 四锚（spec/topology/tasks/checklist 全文）+ note 关键段 + branch_gap_audit f34 段 + b6_live REPORT + LIVE_PREREQ + T3-5_ROOT_CAUSE + redteam SUMMARY/gate_package + root_terminal_record schema（只读）。
2. 消歧 `CP-f34-2`（检查点）vs `C-f34-2`（实现判据）vs 三套 N 编号。
3. 逐条整理 CP-f34-2 子判据（CP-2a~2h）与证据/缺口/owner。
4. 复核 `C-f34-2`/G-5：发现 `subagent_limits.schema.json` 已升 1.1.0（graceMs/confirmMs 已补）→ G-5 已闭合。
5. 设计 root-auto 最小真机测试（设计 A 真实 provider+代理黑洞 / 设计 B 人类裁定），列六值与时间墙。
6. 经 F40 静态复算 A-N6/A-N7（3 passed，wall 7.742s）。
7. 产出本包 + append note。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| 本包（静态证据/方案） | **已完成（本叶）** |
| CP-f34-2 | **未闭合**（T1/T8 未重跑、root-auto 真实模型未证、T3-5 node-scope 待裁、人类未终签） |
| C-f34-3（严格双通道全绿） | **未达成**（C-f34-3 仅授权口径闭合） |
| C-f34-2（实现）/ G-5 | **已闭合**（G-5 已由契约 1.1.0 补齐） |
| root-auto | **受控 provider 边界 PASS；真实模型路径当前不可判定** |
| T3-5 guard subtree | **已闭合** |
| T3-5 node-scope / N6 / N7 / N13 | **待人类裁决** |
| A-N6 / A-N7 通道 A | **已闭合（本轮 F40 复算 3 passed）** |

### (3) 最终结果 / 接续入口

- 关键结论：**CP-f34-2 的剩余缺口已收敛为 3 件真机证据 + 1 个人类裁决**（T1/T8 重跑；root-auto 真实 provider 或裁定；N6/N7/N13 一并裁；final [V]）。实现/契约项（含 G-5）已不再是缺口。
- 接续入口（按序）：
  1. 人类先裁 **N6/N7/N13**（建议 N6=1a、N7 转 f27、N13 以终止记录为准）。
  2. live 叶在单窗口重跑 **T1/T8**（经 F40）。
  3. 按 **2.2 设计 A** 补 root-auto 真实 provider 样本；或人类按 **设计 B** 销项。
  4. 回填 `checklist.md`（G-5 旧口径更正 + CP-f34-2 子项三值）→ 再送 GN-004 复核。
- **不得**宣称 f34 闭合、CP-f34-2 闭合、或 C-f34-3 严格双通道全绿；本包仅静态整理与方案。

---

*S-B2（f34 收口准备叶）| 2026-11-07 | 不自报 task_id（由拉起方捕获登记）| 未跑 live / 未改产品码 / 未碰共享面*
