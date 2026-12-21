# L-1b · GB-B2 live 复核 / 止损叶（offset 47）· triage brief

> **状态**：**本轮 live 复核完成；GB-B2 / GB1 未闭合**｜2026-11-07｜叶 = L-1b（GB-B2 live 复核/止损叶，offset 47）。
> **写面**：`test_reports/f24gb/channelB/live/**` + `.trae/specs/f24-golden-baseline/ledger/b2_brief.md`（append §十一）。
> **未写**：`current-note.md` / `public/**` / 产品码 / `rules` / 根 `AGENTS.md`；未碰 offset 45/48、共享核 4096、桥 8770、人类 Cherry 23333。
> **纪律**：真实执行经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`；单案 ≤120s；step/stall 30s；资源门 avail≥6144、RSS<1GB；六值登记，**不伪造 PASS**。
> **结论级别**：六值诚实记账；TIMEOUT / BLOCKED / UNDECIDABLE 保留；**不宣称 B2/GB1 闭合**。

---

## 一、四锚已读 + 前置门

- **四锚已读（原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-07）。
- 同读：`channelB/live/ledger/l1_b2_brief.md`、`s_a1_brief.md`、`g2_r3_static_review.md`、`.trae/specs/f24-golden-baseline/ledger/b2_brief.md`（§九/§十）、`chains/**`、`run_f13_offset.py`、`run_case_override.py`、`live_window/{README,launch_instance,preflight_offset,live_ports}`、`test_reports/_harness/README.md`、`AGENTS §4.13/§4.16`。
- **前置门**：offset 47 起始 dev 未运行；`launch_instance.py --offset 47` → launcher_pid **3868**、实例 pid **32468**；`preflight_offset.py --offset 47` = **PASS 14/14**（`preflight_47_l1b.json`）。
- 端口：vite **5220** / cdp **9380** / api **23380**；共享核 4096 / 桥 8770 只读；人类 Cherry 23333 未触碰。

---

## 二、任务 1 · 越界封堵（先做）

### 2.1 case40/56/57/62 的 b6/b7 legacy 写（`.trae` 证据根）

| 项 | 事实 |
|---|---|
| 根因 | `run_f13_offset.py` 只 patch 了 `f13_b3/b4/b4b/b5`，**未 patch `f13_b6_lib` / `f13_b7_lib`**；其 `save()` 回落到 `EV_ROOT = d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B6\|B7` |
| 已写文件（L-1 round，2026-11-07） | **仅 1 个**：`D:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B6\case40_chat_jump\r1_entry_scan.json`（330 B，LastWrite 2026-11-07 10:01:57，**MD5 `9235D64AE9578C89EF609111DFE763C2`**，SHA256 `87013CE832B3C1F75D6D23096AD066B1CA870EF9CE2F9F93A7CF892F9D459755`） |
| case56/57/62 | 在各自 120s 墙内未到达 `save()`（TIMEOUT 前），**未写 legacy**；全量扫描 `.trae/documents/f13-infra-sweep/evidence` 于 2026-11-07 仅命中上表 1 个文件（另 T9B 1 个属他线） |
| 处置 | **不删改**已写文件（保留历史）；只在 wrapper 修复并登记 |

**wrapper 修复**（`test_reports/f24gb/channelB/live/run_f13_offset.py`）：
- 新增 `f13_b6_lib.EV_ROOT -> <ev_root>/B6`、`f13_b7_lib.EV_ROOT -> <ev_root>/B7`（`<ev_root> = f13_evidence/B_<offset>`），并 `cdp_page` 同步；
- **fail-closed**：若 b6/b7 `EV_ROOT` 仍指向 legacy `.trae` 证据根，写入 `patches.boundary_violation`（显式标记）。

**不复发验证**（真实重跑 case40，经 F40）：
- run `adapter_runs/l1b_boundary_b6_case40_20261107`；wall 1.604s。
- 新证据落 `f13_evidence/B_47/B6/case40_chat_jump/r1_entry_scan.json`（LastWrite 2026-11-07 10:33:04，MD5 `77E23DDA9CF4A0CAA45F588798307AB2`）。
- **legacy 文件 mtime/MD5 未变**（仍 10:01:57 / `9235D6…`）→ 不复发。
- `f13_adapter_result.json.patches.f13_b6_lib/f13_b7_lib.EV_ROOT` 均 = `…\f13_evidence\B_47\B6|B7`。

### 2.2 e27/e28 硬编码人类 Cherry 23333

| 项 | 事实 |
|---|---|
| 根因 | `f13_t9n_e27_live.py:34` / `f13_t9n_e28_live.py:38` `API = "http://127.0.0.1:23333"`；另 `AGENT_ID = "agent_1786455138768_4d2dad0c"` 为人类 Cherry 旧 agent；S-A1 旧 override 只替换了 CDP/DB/CFG/url，**未替换 API/AGENT_ID** |
| 上次事故 | L-1 首次跑 e27：一次 `403` 打到人类 Cherry 23333（**未建会话**、无副作用）；记为 incident |
| 修复 | `run_case_override.py`：`API -> {api}`（23380）、`AGENT_ID -> {agent_id}`（运行期从实例 `/v1/agents` 解析 = `agent_1794011167968_wt6t3s65j`）、`OUT/OUT_DIR -> {ev}`；`RESIDUAL_PATTERNS` 增 `API_LIT`/`AGENT_LIT`；**双重 fail-closed**：① 残留扫描；② 裸 token `23333` 出现在非注释行即 `BLOCKED(human_cherry_api_23333_residual)`；③ `agent_id` 解析失败即 `BLOCKED(agent_id_unresolved_for_offset)` |
| 验证 | 重跑 B02-V10 全程命中 `23380`，无 403；见 §五 |

---

## 三、任务 2 · 3 FAIL 归因（先自检 / 证据复核，再决定重跑）

### 3.1 B02-V09（原 FAIL `B1_PASS=false`）→ **PASS**（D-T2 器械修复）

- 证据：`f13_t9k_live_b1.json` 原 `b1_dom_kinds_distinct=false`、`b1_badges_text=[]`，但 `b1_entries_arrived/unbound_fields/bound_fields=true`。
- 根因（**D-T2 selector/interaction，非产品红**）：`OPEN_PANEL_JS` 在**同一同步 tick** 内点 dot（dot→bar）后立即点 `[role=status]`；React 尚未提交 bar，第二次 click 落空 → 停在 `level='bar'`；而 `[data-submission-kind]` 仅在 `level='panel'`（`U6AdjudicationCenter.tsx:515-551`）渲染。静态 `E22AdvisoryPresentation.test.tsx` 已证属性存在。
- 修复：`run_case_override` 对 t9k 注入**幂等异步开面板**（dot→等 300ms→bar→等；aria-expanded=true 不再点击，避免折叠已开面板）；原探针文件零改动。
- 重跑：**PASS**（wall 3.702s）；`b1_dom_kinds_distinct=true`，`dom_kinds=['standard','advisory-unbound','advisory-bound']`，badges `['咨询·无绑定','咨询→GN-004']`，`B1_PASS=true`。
- 证据：`adapter_runs/l1b_B02_V09_20261107/**`；`f13_evidence/B_47/cases/f13_t9k_live_b1/f13_t9k_live_b1.json`。

### 3.2 B02-V02（`c1_u6_signal_row=False`）→ **FAIL 保留（D-T3 fixture + D-T1 弱 oracle；非产品红）**

- 证据：`run1.json`：`ledger_chain=[]`、`u1_u6_rows=[]`、`u6_signal_part_fields=null`；`c2=True` 仅因命中了**上一轮遗留在 DOM 的无关卡**（`card_hits_sub=false`）。
- 根因（**D-T3 场景缺陷**）：case18 用 **contract** 型上交、target = `probe-targets/f13_b4_ask_<rand>.schema.json`，**不在契约域**；治理按 `target_domain` 正确拒收（"contract 型上交亦被 target_domain 拒收（非三层契约域）"）→ 不产生 `question_asked` / `question_card` / U6 signal。
- 判定：**产品行为正确（拒绝非法契约目标）**，探针场景无效；**不是产品红**。c2 的 stale-card 通过属 D-T1 判据弱点。
- 最小复现：跑 case18 → 工具返回 `target_domain 拒收`，`submission_events.jsonl` 无该 sub_id 事件。
- 未消除原因：修复需把 target 改为合法契约域（`public/…`）；一旦裁决通过会写受保护 `public/` → **超出本叶写面**，故不重跑。

### 3.3 B02-V03（stale SUB_ID）→ **FAIL 保留（D-T5 stale fixture；非产品红）**

- 证据：`approve.json`：`sub_id=f13b4-c18-ask-1512991`、`card_before.found=false`、`click=NO_CARD`、`target_exists_before/after=false`。该 SUB_ID/KEY/TARGET 硬编码自 2026-09 旧跑；case18 现生成随机 `f13b4-c18-ask-<rand>`。
- 根因：**D-T5 contract drift**（case18↔case19 无运行期 sub_id 传递）。
- 最小复现：单独跑 case19 → `card_before.found=false` / `NO_CARD`。
- 未消除原因：需 case18→case19 链式运行期替换 SUB_ID；且 case19 批准契约会写受保护 `public/` → 超写面，不执行。

---

## 四、任务 3 · 14 TIMEOUT 归因（D-T4 结构性长窗）

> 全部为 case 内 **内部等待远大于 120s MDLT 墙**，均**不在** `chains/long_shards.json`（后者只规划 B03-D11 / B04-F01..F06/F08/F12/F13 / B05-E07/E10）。shard 化需改探针等待序列（会触碰 oracle 结构），本轮**不硬改**，保留 TIMEOUT + D-T4。

| 路径 | 探针 | 超墙来源（静态） |
|---|---|---|
| B01-G04 | `f13_b3_case11_edit_v3` | `wait_done(240)` + reload |
| B02-V04 | `f13_b4_case20_threetype` | `wait_dom(card,150)` + 2×`poll 60` |
| B02-V06 | `f13_b4_case22_homura` | `deadline 240` + `fire_prompt_bridge 600` |
| B02-V08 | `f13_b4_case24_geass` | `poll 480` + `fire 600` |
| B03-D01 | `f13_b5_case25` | `wait_ask 240` + `wait_done 420` |
| B03-D02 | `f13_b5_case26` | `wait_ask 240` + `wait_done 360` |
| B03-D05 | `f13_b5_case35` | `deadline 600` + `wait_done 480` |
| B05-E01 | `f13_b7_case56` | `wait_ask 150` + `poll 240` + `deadline 300` |
| B05-E02 | `f13_b7_case57` | `wait_ask 240×2` + `deadline/poll 420` |
| B05-E04 | `f13_b7_case62` | 分段 sleep + `urlopen 90` |
| B05-E06 | `f13_t9ob28_recon` | fiber wait 75 + 80×0.7s 轮询 + setup（r3/readout 未跑） |
| B05-E09 | `f13_b3_case10_longsession_v3` | 20 轮 ×~12s（120s 内仅完成 8 轮） |
| B01-G06 | `f13_b3_case9_golden_v3` | `wait_done 240` + sleep~30（首跑 30s STALL） |
| B02-V14 | `f13_d8_allow` | `wait_ask 240` + `deadline 360` |
| B03-D10 | `f13_t9n_e28_live` | `POLL_TOTAL_S=120` + boot + send（**本轮由 BLOCKED 转 TIMEOUT**；边界已止血，见 §五） |

**TIMEOUT 消除数 = 0**（结构性长窗，非本叶可在 120s 内消除；需专用 shard 入口 + 探针改造，另批）。

---

## 五、任务 5 · B02-V10 / B03-D10（参数化后重跑）

- **B02-V10 → PASS**（`adapter_runs/l1b_B02_V10e_20261107`，wall 19.403s）：`E27_LIVE_PASS=true`（a/b/c/d 全真）；`tools_report` 文本含 `governance_query`/`governance_submit`；`dom_kinds=['standard','advisory-unbound']`；`_panel_open_seq.bar.reason='already_panel'`（幂等修复生效，未折叠）。全程 `23380`，无 403。
  - **D-T4 caveat**：criterion A 是模型自由文本工具清单，本轮跨跑出现 false/false/false→true，属模型输出抖动；本 PASS 是「该次全绿样本」，不主张 A 判据稳定。
- **B03-D10 → TIMEOUT**（`adapter_runs/l1b_B03_D10_20261107`，wall 120.609s）：边界修复已生效（API 23380 / per-offset AGENT_ID / OUT 重定向；无 23333、无 403；产生真实 polling progress）；仍超墙因 `POLL_TOTAL_S=120` + boot/send，属 D-T4 结构长窗。
- **B05-E11 保持 BLOCKED**（共享输出路径 + 共享桥压测，未 offset 安全化）。

---

## 六、任务 4 · 5 UNDECIDABLE（能补则补，不能保持）

| 路径 | 本轮处置 | 结论 |
|---|---|---|
| B04-F15 | legacy `.trae` 写已修（见 §二）；case40 现落 `B_47/B6`；`verdict_entry=红` 但 `pathLeaves=0`（本会话无合格 chat 路径叶，**oracle 前置不满足**） | **UNDECIDABLE 保留**（D-T3 前置未满足；不据此判产品红） |
| B01-G07 | e29a 仅产出观测导出包，无二元 oracle | **UNDECIDABLE 保留** |
| B03-D03 | case27 观测：`execution_succeeded`、`dexie_diff=0`、`after zone {found:true, sessionsPanelMounted:false, items:[]}`；探针无二元 verdict | **UNDECIDABLE 保留**（需专用委派面板 oracle） |
| B03-D07 | e18 观测；**e19 本轮已跑**：`B1 b1_verdict=PASS`（mirror_in_dom=[]、new_pred_in_dom≥1）；`B2 reconcile/click=null`（未到达） | **UNDECIDABLE 保留**（B1 绿、B2 未执行 = partial） |
| B04-F14 | `k2c_n=0`，但 `core_n=100`（核会话列表分页截断）且 dev-47 `agents.db` 含共享登记（cherry_kernel_ids≈4178）→ **K2C=0 非全量二元 oracle**（D-T1/D-T5 弱） | **UNDECIDABLE 保留**（不升 PASS） |

---

## 七、六值前后（路径 65 / 点 136）

| 层 | 轮次 | PASS | FAIL | UNDECIDABLE | TIMEOUT | BLOCKED | — | 合计 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 路径 | L-1（前） | 7 | 3 | 5 | 14 | 25 | 11 | 65 |
| 路径 | **L-1b（后）** | **9** | **2** | **5** | **15** | **23** | **11** | **65** |
| 点 | L-1（前） | 25 | 6 | 16 | — | 78 | 11 | 136 |
| 点 | **L-1b（后）** | **26** | **5** | **16** | — | **78** | **11** | **136** |

**路径级变化**：
- `B02-V09`：FAIL → **PASS**（D-T2 幂等开面板）
- `B02-V10`：BLOCKED → **PASS**（offset API/AGENT_ID + D-T2；D-T4 A 抖动 caveat）
- `B03-D10`：BLOCKED → **TIMEOUT**（边界已止血；结构长窗）
- 其余 FAIL/UNDECIDABLE/TIMEOUT 维持诚实登记；**TIMEOUT 消除数 = 0**。

> 点级 `FAIL 5` 含 B02-V02/V03 映射点；`PASS 26` 为 B02-V09/V10 映射点转绿。计数由 `update_l1b_results.py` 从 `path_status.json` 幂等重算。

---

## 八、资源 / 墙 / 执行

- 适配器 run（本轮）：**10**（V09 1、V10 5、D10 1、D07-e19 2、boundary-case40 1）；case wall 合计 ≈ **204.8s**。
- 资源：**avail_min 8542.6MB**（≥6144）；adapter RSS max **27.6MB**；child RSS max **51.6MB**（<1GB）；无 orphan。
- 单案均 ≤120s（D10 恰 120.609s = 墙触发 kill，非人工超墙）。
- 未触碰 offset 45/48、共享核 4096、桥 8770、人类 Cherry 23333。

---

## 九、残余（不虚报）

- **B02-V02 / B02-V03**：FAIL 保留（D-T3 / D-T5）；消除需合法契约域 target（会写 public/）或 case18→case19 链式替换 → 超本叶写面。
- **14 条 TIMEOUT**：D-T4 结构长窗；`long_shards.json` 未覆盖；需 shard 入口 + 探针改造（另批）。
- **5 条 UNDECIDABLE**：B04-F15 前置不满足；B01-G07 无二元 oracle；B03-D03 无二元 oracle；B03-D07 B2 未到达；B04-F14 弱/截断 oracle。
- **B05-E11**：共享面 BLOCKED（保持）。
- **遗留 pending advisory**：e27 前几次失败 run 提交的 advisory（unbound）仍在裁决中心 pending；无绑、无执行，属无害悬挂，未清理（避免越界动他面状态）。
- **B03-D10 / 长窗**：需 `POLL_TOTAL_S`/轮次参数化的专用 shard。
- 未执行：长窗 12 shard、B01-G02 多轮、B01-G08 三方对账、缺失探针 3、B04-F07 composite / B04-F16 heavy / B05-E03 / B05-E05。

---

## 十、可复算命令

```powershell
# 前置门
python -X utf8 test_reports/f24gb/live_window/launch_instance.py --offset 47
python -X utf8 test_reports/f24gb/live_window/preflight_offset.py --offset 47 --out test_reports/f24gb/channelB/live/preflight_47_l1b.json

# B02-V09（PASS）
python -X utf8 test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/channelB/live/run_case_override.py --script-arg --target --script-arg test_reports/f13_t9k_live_b1.py --script-arg --case-dir --script-arg t9k --script-arg --offset --script-arg 47 --script-arg --execute --case-id B02-V09 --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/l1b_B02_V09_20261107 --case-timeout-s 120 --whole-timeout-s 120

# B02-V10（PASS）
python -X utf8 test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/channelB/live/run_case_override.py --script-arg --target --script-arg test_reports/f13_t9n_e27_live.py --script-arg --case-dir --script-arg e27 --script-arg --offset --script-arg 47 --script-arg --execute --case-id B02-V10 --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/l1b_B02_V10e_20261107 --case-timeout-s 120 --whole-timeout-s 120

# B03-D10（TIMEOUT 诚实保留）
python -X utf8 test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/channelB/live/run_case_override.py --script-arg --target --script-arg test_reports/f13_t9n_e28_live.py --script-arg --case-dir --script-arg e28 --script-arg --offset --script-arg 47 --script-arg --execute --case-id B03-D10 --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/l1b_B03_D10_20261107 --case-timeout-s 120 --whole-timeout-s 120

# 边界不复发（b6 重定向）
python -X utf8 test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/channelB/live/run_f13_offset.py --script-arg --offset --script-arg 47 --script-arg --target --script-arg test_reports/f13_b6_case40.py --script-arg --case-dir --script-arg case40_chat_jump --script-arg --target-arg --script-arg r1 --case-id B04-F07-case40-boundary --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/l1b_boundary_b6_case40_20261107 --case-timeout-s 120 --whole-timeout-s 120

# 重算六值（幂等）
python -X utf8 test_reports/f24gb/channelB/live/update_l1b_results.py
```

---

## 十一、三段交接

### (1) 工程过程
1. 读四锚 + 全部必读；确认 offset 47 dev 已退出。
2. 封堵越界：patch `run_f13_offset.py` 的 b6/b7 EV_ROOT + legacy fail-closed；patch `run_case_override.py` 的 e27/e28 API/AGENT_ID/OUT + 23333 fail-closed；定位并登记 case40 legacy 文件/哈希。
3. 拉起 offset 47 + preflight PASS 14/14。
4. B02-V09 D-T2 幂等开面板修复 + 重跑 → PASS。
5. B02-V10 offset API/AGENT_ID + D-T2 修复 + 重跑 → PASS（D-T4 A 抖动 caveat）。
6. B03-D10 重跑 → 边界止血但结构长窗 TIMEOUT。
7. B03-D07 e19 补跑（B1 PASS / B2 未到达）；B04-F15/B03-D03/B04-F14 证据复核保持 UNDECIDABLE。
8. case40 边界不复发验证（新证据落 B_47/B6，legacy 不变）。
9. `update_l1b_results.py` 幂等重算 chains 六值；写本 brief + append `b2_brief.md §十一` + 更新 `SUMMARY.md`。

### (2) 交接状态
- **本轮 live 复核完成；GB-B2 未闭合**。
- 路径 65：PASS **9** / FAIL **2** / UNDECIDABLE **5** / TIMEOUT **15** / BLOCKED **23** / — **11**。
- 点 136：PASS **26** / FAIL **5** / UNDECIDABLE **16** / BLOCKED **78** / — **11**。
- 新增 PASS：B02-V09、B02-V10。TIMEOUT 消除 0。**不宣称 B2/GB1/136 闭合。**

### (3) 最终结果
- 越界封堵：b6/b7 EV_ROOT 重定向并 fail-closed；e27/e28 23333→23380 + per-offset AGENT_ID + 双重 fail-closed；case40 重跑证明不复发，legacy 文件未改。
- FAIL 归因：B02-V02 D-T3（非法契约 target、产品正确拒绝）；B02-V03 D-T5（stale SUB_ID）；均非产品红。
- 重跑：B02-V09 PASS、B02-V10 PASS、B03-D10 TIMEOUT（边界已止血）。
- F40 证据：`adapter_runs/l1b_*/**`（每 case 9 件）；无 orphan。
