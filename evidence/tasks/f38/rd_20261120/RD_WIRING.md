# RD_WIRING — Rd R1/B0 接线与 G1 特征对齐（B0 trace + A0 影子）

> **Episode**：M4-RD-20261120｜**阶段**：R1/B0（接线/影子）｜**叶**：Rd R1/B0 叶（leaf）
> **执行授权**：R0-DECISION-20261120（Full Rd；opt-in 真实 trace；占位阈值）
> **consent**：`consent-rd-20261120-01`｜`source=live-optin`｜schema `rd-trace-1.0.0`
> **run_id**：`run-20261123T060839Z-rdb0-bd4cf2`｜**run-scoped 目录**：`test_reports/f38/rd_20261120/run/trace/run-20261123T060839Z-rdb0-bd4cf2/`
> **最终状态**：**pilot 采集 `PASS`（12 sessions / 29 windows / 224 events）；但 72 次 write 全被治理拒绝、成功写 0/12 → 叶状态 `PARTIAL`；G1 `NOT_ALIGNABLE`（core `checkpoint_bytes` 失败）；claim 仍 `model-conditional`（未升级）。**
> **补跑（定向成功写）**：见 §十三；6 sessions / 12 windows / 18 successful writes / 12 checkpoint；G1 仍 NOT_ALIGNABLE（probe-scale）。

---

## 召回记录（本节点三项纪律逐项点名）

- **我是谁**：Rd R1/B0 叶（leaf），负责 B0 trace 采集器、真实 pilot、A0 影子决策点、G1 五指标对齐结论。
- **当前节点**：R1/B0——写 `run/trace/trace_collector.py`、`a0_shadow.py`、`g1_metrics.py`、`pilot_driver.py`、`pilot_reuse.py`，落 run-scoped trace / A0 / G1 / manifest，并给 G1 三值结论。
- **① 翁法罗斯之环（M4-ringofamphoreus）**：执行叶（非父中层；不创建代表、不主持协商、不裁定）。本节点产物 = 本文件 + 代码 + run-scoped 证据；证据落点 = `run/trace/run-20261123T060839Z-rdb0-bd4cf2/**` 与 `f40/**`。未向下委派。
- **② 石心十人（TSL = cross-branch-coordination）**：写自身目录叶；I-1 锚点先行（以 `RD_PREREG` / `RD_TRACE_SCHEMA` / `L1_trace` / `_SHARED_SCHEMA §五.1` 为准）、I-7 各锚其锚（只写 `test_reports/f38/rd_20261120/run/trace/**` 与 `RD_WIRING.md`）。本节点**未重启/未 kill 共享栈**；发现共享栈实际形态与任务描述不一致（见 §六），按只读观察登记，未做跨线动作。
- **③ lelouch（G0-zero-mask-meta-discipline-ritual）**：角色按上级链指定为**叶**（覆盖 G0 默认主线程锚定）。本叶闭合 = 最小可验收单元（B0 采集器 + A0 影子 + G1 表 + 证据）。自建 G1 数字与 A0 计数交 F40 证据 + 本文件复算口径；**不自我宣称 G1 闭合、不越级宣称产品可用**。

---

## 一、一句话结论

**B0 采集器 / A0 影子 / G1 计算器已落地并通过自检；真实 pilot 用现有桥 `8781` + 核 `23342` 驱动 12 个 eureka 会话、29 个窗口、224 个事件。但 72 次 write 全被治理拒绝（成功写 0/12），因此叶状态为 `PARTIAL`。G1（core = `tools_per_turn`/`checkpoint_bytes`）：`tools_per_turn` = `ALIGNED`（中位数比 1.0，KS **D=0.0937，p=0.9412**；以 `g1_metrics_corrected.json` 为准，原 `g1_metrics.json` 保留为历史；live 分母=window、offline=turn，该项对齐以 T1 成立为前提，T1 当前不可判定），`checkpoint_bytes` / `turn_length` / `write` / `bash` = `NOT_ALIGNABLE`；G1 总体 = `NOT_ALIGNABLE`（真实阻断项 = `checkpoint_bytes` 未对齐；`turn_length`/`write`/`bash` 按 RC_ALIGN 显式排除），claim 仍 `model-conditional`，离线 `C_d` 不可外推。核因 `checkpoint_bytes` 失败：sage 模式下 72 次 write 全被治理拒绝（reversible=false），无成功 checkpoint；这是真实产品行为面，不是采集器缺失。**

---

## 二、B0 schema 落地（`rd-trace-1.0.0`）

`trace_collector.py` 逐事件输出顶层键（缺一即 schema FAIL）：

```
schema_version, ts, source, consent_ref, session, request, window, step, tool,
write, bash, out_of_band, checkpoint, timepoint, cost, features
```

- `schema_version = "rd-trace-1.0.0"`；`source ∈ {live-optin, replay-private}`。
- `live-optin` **必带** `consent_ref`；`replay-private` 的 `consent_ref=null`（防伪装）。
- `request.window_index` = 产品 checkpoint 窗口序号（`trigger_id=turn:<session>:<n>` 的 `n`），**不是人类回合**。
- `step.phase`：prokaryon 工具事件为 `post_exec`；**`post_exec ≠ pre-action`**（SSE 异步），`pre_exec` 也不自动等于 pre-action。
- `checkpoint.emitted` 只在窗口内存在**成功的可逆写/编辑**时为 true；被治理拒绝的 write **不计**（`tool.reversible=false`、`write.bytes_logical=0`）。
- `window.close_reason ∈ {session.idle, session.terminal, disconnect, timeout, eof}`；断连/超时以 `timeout` 收口，不伪 complete。
- `features` 仅允许 `POLICY_FEATURE_KEYS` 子集；本实现为空对象，**禁止 truth key**。
- 脱敏：`session_id` 为 `sid_<sha256前16>` token；`request_id`/`step_id`/`tool_call_id` 全 token 化；`prompt_hash = sha256(规范化 prompt)`；`bash.cmd_hash = sha256(规范化命令)`；`path_scope` 仅工作区相对路径；**无 prompt/cmd/文件内容/密钥明文**。
- 工具调用去重：同一 `tool_call_id` 的 `tool.call` / `tool.result` 合并为一个 step；`tool.result` 只更新成功/拒绝状态，不重复计数。
- 终端补读：主 SSE 流 quiet timeout 后，按 `after_seq=cur_seq` 短重连最多 2 次；idle 事件按 seq 去重，避免重复窗口。

**run-scoped 存储**：`run/trace/run-<UTC>-<runid>/`；本 run 的 `trace.jsonl` = **224 行**；`a0_shadow.jsonl` = **195 行**。

---

## 三、consent 校验（无 consent 不采集）

`consent/consent_record.json` 逐项校验（`trace_collector.py check_consent`）：

| 检查 | 结果 |
|---|---|
| `consent_id_present` | true |
| `consent_id_matches`（`consent-rd-20261120-01`） | true |
| `source_live_optin` | true |
| `scope_covers_live`（`live-optin eureka sessions for Rd`） | true |
| `not_revoked` | true |
| `expiry_present` / `not_expired`（`2026-11-27`） | true |
| 总体 | **PASS** |

> 采集前置硬门：无 consent / 失效 / 过期 / scope 不符 / source 不符 → **BLOCKED，不采集**。本实现为前置门，不是 trace 内事后过滤。

---

## 四、采集面与命令

| 项 | 内容 |
|---|---|
| 桥 | `http://127.0.0.1:8781`（`EurekaU0Bridge/1.0`，pid 48032） |
| 核 | `http://127.0.0.1:23342`（prokaryon；`default_model=deepseek:deepseek-flash`） |
| 事件面 | `GET /api/event?session_id=<sid>&after_seq=<seq>`（replay/live SSE） |
| 采集器 | `run/trace/trace_collector.py`（外部进程；std-lib only；不嵌产品） |
| 驾驶器 | `run/trace/pilot_driver.py`（attach-only：`POST /api/session`、`POST /api/session/:sid/prompt`、`GET /api/session/status`；后台 Popen + 重定向 + 记录 PID；无前台启动器） |
| 续跑器 | `run/trace/pilot_reuse.py`（对既有 12 sessions 追加 prompt，不开新 session；再全量 replay 以累计窗口） |
| 时间墙 | 脚本内 `time.monotonic` deadline + socket timeout；单案 ≤120s、整轮 ≤300s |
| 清理 | 只按适配器记录的自身 PID 树；不碰共享核/桥/他人实例/人类 Cherry |

---

## 五、真实 pilot 实际数（12/24 vs 实际）

| 项 | 要求 | 实际 |
|---|---:|---:|
| sessions | 12 | **12** |
| windows | ≥24 | **29** |
| events | — | **224** |
| 每会话 write + bash/read | ≥1 + ≥1 | 每会话 6 次 write **尝试**（共 72，均被治理拒绝）+ 3–9 次 read + 1–4 次 bash；write 成功数 0，`checkpoint.emitted` 总数 0 |
| **成功 write** | ≥1/会话 | **0/12**（`path_not_allowed`，`tool.reversible=false`）→ 要求未达成，叶状态 `PARTIAL` |
| provider | `deepseek-flash` | `deepseek:deepseek-flash` |
| 单案/整轮墙 | ≤120s / ≤300s | 最大 case **83.57s**；无 wall violation |
| 资源 | avail ≥6144MB；RSS ≤1GB | 成功轮 `avail_min` 8650.6–11403.5MB；child RSS 最大 **71.793MB** |

**轮次明细**：

| 轮 | sessions | windows | events | wall | 证据 |
|---|---:|---:|---:|---:|---|
| round1 | 3 | 4 | 29 | 66.557s | `f40/pilot_round1/` |
| round2 | 3 | 4 | 32 | 65.641s | `f40/pilot_round2/` |
| round3 | 3 | 5 | 37 | 83.57s | `f40/pilot_round3/` |
| round4 | 3 | 4 | 32 | 67.697s | `f40/pilot_round4/` |
| reuse_a | 6（既有） | 14（累计） | 109 | 72.19s | `f40/pilot_reuse_a/` |
| reuse_b | 6（既有） | 15（累计） | 115 | 80.389s | `f40/pilot_reuse_b/` |

> **口径**：rounds 1–4 创建 12 个 session；reuse A/B 对**同一 12 个 session**各加 1 个 prompt 后全量 replay（`after_seq=0`），聚合时每个 session 取**最新** trace，因此 29 windows 是同一 12 sessions 的累计窗口，不新增 session。

**失败/无效历史（保留，不进入 G1）**：
- `pilot-smoke3`：机制冒烟 1 window；修复前把被拒 write 计为可逆写 → 判无效。
- `pilot-probe-sandbox`：`avail=6060.3MB < 6144` → `BLOCKED(resource_avail_low)`。
- `pilot-probe-sandbox2`：mem cleaner 后 5920.4MB 仍不足 → `BLOCKED(resource_avail_low)`。
- `pilot-direct-sandbox1`：核 `23342` 再次 down → `BLOCKED(kernel_unreachable)`。

---

## 六、环境事实与偏差（诚实登记）

| 任务描述 | 实测 |
|---|---|
| `23336=10508` | `23336` NONE（无监听） |
| `8770=23188` | `8770` NONE；实际桥在 **8781**（pid 48032） |
| `5232=5160` | `5232` NONE |
| `9392/23392=22648` | `9392`/`23392` NONE |
| `23333 FREE` | `23333` 为 **Cherry Studio API**（pid 28632），非空闲 |
| 核 | 实际 `23342`（prokaryon）；06:07 down → 06:14 up → 06:32 down → 06:36 up（用于 pilot） |

> 未重启、未 kill 任何共享进程；未改 `u0_http_bridge.py` / 核 / Cherry / `builtin_tools.py`。以上偏差作为环境事实登记。

**DUT 行为（真实、影响 G1）**：sage 模式（`mode=贤者`，`default_reply=ask`，`human_approval_required=true`）下，eureka agent 对 `sandbox/rd_probe_*` 的 write 被 path allowlist 拒绝（该前缀不在 `_WRITE_PREFIXES`；`tool.reversible=false`）——**这不是「eureka 不能写 sandbox」**：补跑对 `sandbox/undo_turn_e2e/rd_trace/` 的 18 次写全部成功（见 §十三）。本轮 run1 的 72 次 write 尝试全部被拒，窗口 `checkpoint.emitted=false`，`checkpoint_bytes=0`。agent 转而提交 advisory governance_submit，并用 read/bash 完成任务。该行为属产品治理配置（path allowlist），不是采集器缺陷；**未为采集而修改产品权限**。

---

## 七、A0 影子决策点

**设计**：`a0_shadow.py` 只读导入 producer 常量与 `normalize_event`；**从不调用** `CheckpointProducer.feed` / `runtime.checkpoint`。对 trace 的每个 `pre_exec/post_exec` tool 事件逐点判定：

- `should_checkpoint(step)`：
  - write/edit 且 `tool.reversible=true` → `true`（`reversible_write/edit`）；
  - write/edit 且 `tool.reversible=false`（治理拒绝）→ `false`（`denied_write`）；
  - write/edit 且 `reversible=null` → `false`（`reversible_unknown`，保守）；
  - bash → `false`（`bash_not_checkpointed`，bash 只降 coverage）；
  - read/other → `false`（`non_write_tool`）。
- **不把 `post_exec` 说成 pre-action**；不作为当前步保护。
- 预算档：以 `extra_points_over_baseline / windows` 的密度映射到 S6 占位档 `0 / 0.25 / 0.5 / 1.0`；baseline = 每个 emitted 窗口 1 点。
- 参考密度：默认 theta `density = D_REF_HOURS/D_DEFAULT_HOURS = 0.0625`（只作参考，不是产品阈值）。

**实际计数（live trace）**：224 events / 195 tool events / **29 windows**；write 72（全部 `denied_write`）、read 66、bash 29、other 28；`would_checkpoint=0`；`density_extra=0.0`；`budget_tier=0.00`；`real_checkpoint_emitted=false`。
**自检计数（fixture）**：4 tool events（write/bash/read/edit）→ `would_checkpoint=2`（write+edit）、bash 0、`density_extra=0.0`、`tier=0.00`；`real_checkpoint_emitted=false`。

**A0 产物**：`a0_shadow.jsonl`（195 行）、`a0_summary.json`、`selftest/a0_selftest.json`。

---

## 八、G1 五指标对齐表（live vs Rc 离线）

> 判定：`ALIGNED`（KS p≥0.05 且中位数比 ∈[0.70,1.43]）/ `PARTIAL`（二者仅一过）/ `NOT_ALIGNABLE`（均不过或不可对齐）。**NOT_ALIGNABLE 不是 PASS，也不是产品红/绿。**
> **仪器与口径（2026-11-23 修正）**：D/p 以 `g1_metrics_corrected.json` 为准；原 `g1_metrics.json` 保留为历史（旧 `_ks_2samp` 对并列整数系统性高估 D，见 `run/G1_CORRECTION.md`）。**G1 判据 = core `(tools_per_turn, checkpoint_bytes)` 对齐 + `turn_length`/`write`/`bash` 可显式排除**（`RD_FULL_PLAN §S2.3`），**不是「五指标同轮对齐」**。`tools_per_turn` 的 live 分母=window、offline=turn ⇒ 该项对齐**以 T1（turn↔window）成立为前提，T1 当前不可判定**，不得读作同量纲已证。

| 指标 | Rc 离线中位数（n=5000） | Live n=29 中位数 | 判定 | 理由 |
|---|---:|---:|---|---|
| `tools_per_turn` | 7.0 | **7.0** | **ALIGNED** | KS **D=0.0937，p=0.9412** ≥0.05（`g1_metrics_corrected.json`）；中位数比 **1.0** ∈[0.70,1.43] |
| `checkpoint_bytes` | 1321.47 | **0.0** | **NOT_ALIGNABLE** | 72 次 write 全被治理拒绝 → 无成功 checkpoint；不能与离线生产分布比较 |
| `turn_length` | 30.42 | 0.003（结构性不可比） | **NOT_ALIGNABLE** | Rc 已证无生产人类回合轨迹（E 侧为夹具 wall time） |
| `write` | 3551.56 | **0.0** | **NOT_ALIGNABLE** | 所有 write 被拒绝（reversible=false），live 写量为 0；不能与离线生产写量比较 |
| `bash` | 0.1823 | 0.1429（事件比） | **NOT_ALIGNABLE** | Rc 的 `bash_ratio` 是 watcher 归因口径且为 null；live bash 事件比是不同 metric，不能混同 |

**G1 总体**：`NOT_ALIGNABLE`（`at least one core feature failed alignment`）。
**claim_level**：`model-conditional`（**未升级**）；离线 `C_d` **不可外推**为真实/生产覆盖；`causal` 保持留空（S3 未授权）。
**产物**：`g1_metrics.json`；F40 证据 `f40/g1_live3/`。

---

## 九、F40 适配器证据索引

| 内容 | 路径 |
|---|---|
| collector selftest PASS | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/f40/collector_selftest2/` |
| a0 selftest PASS | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/f40/a0_selftest2/` |
| pilot round1–4 PASS | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/f40/pilot_round{1,2,3,4}/` |
| pilot reuse A/B PASS | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/f40/pilot_reuse_{a,b}/` |
| A0 live PASS | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/f40/a0_live2/` |
| G1 live UNDECIDABLE（NOT_ALIGNABLE） | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/f40/g1_live3/` |
| preflight PASS（最终，核 up） | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/f40/preflight_pass_final/` |
| 早期 preflight/g1 BLOCKED（核 down） | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/f40/{preflight_final,g1_metrics}/` |
| 失败/无效历史 | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/f40/{pilot_smoke3,pilot_probe_sandbox,pilot_probe_sandbox2,pilot_direct_sandbox1}/` |
| 运行清单（PID/命令/时长/资源） | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/run_manifest.json` |

---

## 十、残差 / 缺口（交 group lead，不越界）

1. **`checkpoint_bytes` 不可对齐（核心缺口）**：sage 模式下 72 次 write 全被治理拒绝（reversible=false，bytes=0），无成功 checkpoint。需要人类/group lead 裁决：① 指定一个 eureka 可写的 DUT 路径（不改产品权限）；或 ② 明确“write 尝试 + bash/read”作为代理口径，并将 `checkpoint_bytes` 记为产品治理副产物；或 ③ 在授权范围内调整治理模式（属产品行为变更，须人类批准）。
2. **`tools_per_turn` 已对齐**：中位数比 1.0、KS D=0.0937 / p=0.9412（corrected；且以 T1 成立为前提）；这是本轮唯一 G1 对齐的核心特征。
3. **`turn_length` / `write` / `bash` 结构性不可对齐**：分别因无生产人类回合轨迹 / 拒绝写导致 0 / watcher 归因 metric collision。不得写成 PASS。
4. **G1 未闭合**：总体 `NOT_ALIGNABLE`；claim 仍 `model-conditional`；`n_main` 仍 `PENDING-PILOT`；不得进入 R5 正式分类。
5. **任务描述的共享栈与实机不一致**：`23336/8770/5232/9392/23392` 均无监听；实际桥 8781 + 核 23342。请确认是否应使用 8781/23342。
6. **pilot-smoke3 无效**：其 1 个窗口由修复前采集器生成；未并入主 trace、未用于 G1。保留作机制冒烟证据。
7. **A0 的 `would_checkpoint=0` 是真实结果**：72 次 write 全被拒，不是“无写”；不得读作“策略无需 checkpoint”。
8. **无产品代码改动**：若后续需要“允许写路径 / 同步 pre-action hook / 改 producer 决策”才能让 `checkpoint_bytes` 可对齐，属 C 类机制投资，须走闸门包，不先改后报。

---

## 十一、写面合规

- 写入：`test_reports/f38/rd_20261120/run/trace/**`、`RD_WIRING.md`、`RD_EVIDENCE_INDEX.md`（append）。
- 未写：产品代码、`public/`、`.eureka/**`、`current-note.md`、rules、cherry、他支线、共享栈配置。
- 未改：`u0_http_bridge.py`、核、Cherry、`builtin_tools.py`、producer。
- **最小 diff**：0（无产品代码改动）。若未来确需产品侧改动，将按 §十-8 返回闸门包（最小 diff + 影响 + 审批点）。

---

## 十二、证据索引

- 冻结契约：`RD_PREREG.md`、`RD_TRACE_SCHEMA.md`、`leaves/L1_trace.md §3.a–§3.h`、`leaves/_SHARED_SCHEMA.md §五.1`、`rc_20261119/RC_ALIGN.md`
- 代码：`run/trace/trace_collector.py`、`a0_shadow.py`、`g1_metrics.py`、`pilot_driver.py`、`pilot_reuse.py`
- 数据：`run/trace/run-20261123T060839Z-rdb0-bd4cf2/{trace.jsonl (224), a0_shadow.jsonl (195), a0_summary.json, g1_metrics.json, run_manifest.json, pilot/all_sessions_final.json}`
- 自检：`run/trace/run-20261123T060839Z-rdb0-bd4cf2/selftest/{selftest_report.json, trace_fixture.jsonl, a0_selftest.json, selftest_meta.json}`
- F40：`run/trace/run-20261123T060839Z-rdb0-bd4cf2/f40/**`
- 环境事实：`test_reports/instances/dev-70/{start_dev_state.json, logs/bridge_instance.json}`；bridge `/healthz`；`/api/governance/mode`；`/api/blackbox/pending`

---

## 十三、补跑（定向成功写/checkpoint；2026-11-23T07:06Z）

> **触发**：上一轮 `successful_writes=0`、`checkpoint_bytes=0` → G1 NOT_ALIGNABLE。本轮只改 DUT 写路径到已特批的 `sandbox/undo_turn_e2e/rd_trace/`，沿用原 prompt 形态（write + read + bash），不重做全量、不改产品代码、不改 `_WRITE_PREFIXES`、不绕过治理。
> **新 run-scoped 目录**：`test_reports/f38/rd_20261120/run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/`（不覆盖旧 run）。
> **manifest**：同目录 `run_manifest.json`。

### 13.1 实际栈 owner（本轮）

| 资源 | 观测 |
|---|---|
| bridge | `http://127.0.0.1:8781`，pid **50564**（`EurekaU0Bridge/1.0`，kernelBaseUrl `http://127.0.0.1:23342`） |
| kernel | `23342`（prokaryon，pid observed **42844**）；rounds 1–3 up，round4/收尾 down |
| 人类 Cherry | `23333`（pid 28632）**未触碰** |
| 旧端口 | `23336/8770/5232/9392/23392` 已关闭/未用 |
| 治理模式 | `贤者`（sage），`default_reply=ask`，`human_approval_required=true`；未改 |

### 13.2 补跑轮次

| 轮 | sessions | windows | successful_writes | checkpoint_emitted | files_verified | wall | 证据 |
|---|---:|---:|---:|---:|---:|---:|---|
| targeted_smoke1 | 1 | 2 | 3 | 2 | 2 | 23.321s | `f40/targeted_smoke1/` |
| targeted_round1 | 3 | 6 | 9 | 6 | 6 | 65.869s | `f40/targeted_round1/` |
| targeted_round2 | 3 | 6 | 9 | 6 | 6 | 66.866s | `f40/targeted_round2/` |
| targeted_round3 | 3 | 2 | 3 | 2 | 6 | 51.385s | `f40/targeted_round3/`（**排除**：2/3 session replay 为空；文件名复用覆盖） |
| targeted_round4 | 0 | 0 | 0 | 0 | 0 | 2.661s | `f40/targeted_round4/`（**BLOCKED** kernel_unreachable） |

**聚合口径（rounds1+2，干净 6 sessions）**：**6 sessions / 12 windows / 59 events / 47 tool events / 18 successful writes / 12 checkpoint_emitted**；每 session 均为 **3 成功 write + 2 windows + 2 checkpoint**；`write.bytes_logical` 为 11–59 B（中位 14 B）；`checkpoint_bytes` 中位 28 B。
**文件系统核验**：round1 `file_checks 6/6`、round2 `6/6`（exists=true, size>0），见各轮 `pilot_report.json`；trace 同步记录 `tool.reversible=true` + `write.bytes_logical>0` + `checkpoint.emitted=true`。最终 `sandbox/undo_turn_e2e/rd_trace/` 仅保留 6 个被排除 round3 的文件（文件名复用），round1/2 的即时文件核验保留在各自 `pilot_report.json`。

### 13.3 G1 五指标（补跑 live vs Rc 离线）

| 指标 | Rc 离线中位（n=5000） | 补跑 live 中位（n=12） | 三值 | 理由 |
|---|---:|---:|---|---|
| `tools_per_turn` | 7.0 | **3.5** | **NOT_ALIGNABLE** | targeted prompt 为 3–4 tools/window（KS D=0.7144，p=1.0788e-6）；与上轮 6-tool prompt 不可比（上轮曾 ALIGNED） |
| `checkpoint_bytes` | 1321.47 | **28.0** | **NOT_ALIGNABLE** | **已非 0，可判**（KS D=1.0，p=3.86e-36）；但 probe 写入内容很小（11–59 B），非生产规模，不能对上离线 1321 B |
| `turn_length` | 30.42 | 6.942 | **NOT_ALIGNABLE** | Rc 已证无生产人类回合轨迹（E 侧夹具 wall time） |
| `write` | 3551.56 | **28.0** | **NOT_ALIGNABLE** | live 写量为 probe 规模（中位 28 B，KS D=0.8946，p=4.29e-12），非生产写量 |
| `bash` | 0.1823 | 0.2667 | **NOT_ALIGNABLE** | Rc watcher 归因 null；live bash 事件比是不同 metric |

**G1 总体：`NOT_ALIGNABLE`**（`checkpoint_bytes` 已可测但仍 probe-scale）；claim 仍 `model-conditional`。

> D/p 以 `g1_metrics_corrected.json` 为准；原 `g1_metrics.json` 保留为历史对照（见 `run/G1_CORRECTION.md`）。G1 判据 = core `(tools_per_turn, checkpoint_bytes)` + `turn_length`/`write`/`bash` 显式排除；`tools_per_turn` 分母 live=window / offline=turn，以 T1 成立为前提。

### 13.4 A0 影子（补跑）

- 59 events / 47 tool events / 12 windows。
- `would_checkpoint=18`（18 个 `reversible_write`），密度 **1.5/window**；baseline 12 窗口均 emitted；`extra_points=6`，`density_extra=0.5/window`，**预算档 0.50**。
- `bash_not_checkpointed=11`、`non_write_tool=18`；`real_checkpoint_emitted=false`。

### 13.5 与上轮差异（关键）

| 项 | 上轮（run-20261123T060839Z） | 本轮补跑（run-20261123T065654Z） |
|---|---|---|
| 写路径 | `sandbox/rd_probe_*`（拒绝） | **`sandbox/undo_turn_e2e/rd_trace/`（成功）** |
| sessions / windows | 12 / 29 | **6 / 12**（round3 空 session 排除；round4 核 down） |
| successful_writes | **0** | **18**（每 session 3） |
| checkpoint_emitted | **0** | **12**（每 session 2） |
| `checkpoint_bytes` 中位 | **0** | **28 B**（可判，但 probe-scale） |
| `tools_per_turn` | **ALIGNED**（7.0 vs 7.0） | **NOT_ALIGNABLE**（3.5 vs 7.0；prompt 变窄） |
| G1 总体 | NOT_ALIGNABLE | **NOT_ALIGNABLE**（原因从“全 0”变为“可测但 probe-scale”） |

### 13.6 残余（补跑）

1. **成功写/checkpoint 已证明**：18 次成功 write、12 次 checkpoint、文件系统逐轮核验；`checkpoint_bytes` 不再为 0。
2. **G1 仍不可对齐**：probe 写入量太小（11–59 B）且 targeted prompt 仅 3–4 tools/window；不能把 `checkpoint_bytes=28 B` 或 `tools_per_turn=3.5` 写成 PASS/生产对齐。
3. **round3 排除**：2/3 session replay 为空；文件名复用导致后轮覆盖前轮文件；不进入聚合。
4. **round4 BLOCKED**：核 `23342` 在创建 session 前 down；未达成 12 sessions（6/12 已满足最低）。
5. **最终栈 down**：bridge 8781 / kernel 23342 收尾均 down；未重启/未 kill。
6. **若要让 G1 可对齐**：需下一次定向轮使用生产规模内容（约 1.3 KB）与约 7 tools/window，或明确声明该 probe 与离线分布不可比；不得通过调参“凑绿”。
7. **无产品代码改动**：未改 `_WRITE_PREFIXES`、权限、producer、bridge、核、Cherry。
8. **run2 provenance 未固定**：run2 `run_manifest.json` **无 `code` 段**；`pilot_driver.py` 在 run2 结束后又被修改（mtime 晚于 targeted rounds 结束，sha 与 run1 记录不一致）⇒ **run2 由哪一版脚本产生当前不可判定**，run2 复现性当前不可判定（GN-004 DEV-6）。

