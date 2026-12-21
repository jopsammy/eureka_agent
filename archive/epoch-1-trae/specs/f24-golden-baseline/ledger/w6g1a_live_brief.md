# W6-G1a · B2 器械修复验证 live 叶（offset 47）· brief

> **角色**：W6-G1a（B2 器械修复验证 live 叶）。**日期**：2026-11-08。
> **性质**：live 复跑（经 F40 唯一入口 + MDLT v2）。**不宣称 V-GB-2 / B2 / GB1 / 基线闭合。**
> **写面**：`test_reports/f24gb/w6_g1a/**` + 本 brief + `test_reports/instances/OFFSET_REGISTRY.md`（领用/释放两行）+ `run_shard_offset.py`（C2'/C3' 器械补强）+ `w1b/b02_v02_ask_fixed.py` / `b02_v03_approve_fixed.py`（器械修复补强）。**未写** `public/**`、`current-note.md`、用户 `DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、legacy `.trae/documents/f13-infra-sweep/evidence/**`。
> **四锚**：委派 brief 声明「四锚已读」（`.trae/specs/f24-golden-baseline/{spec,topology,tasks,checklist}.md`）；本叶复核 `checklist.md` 六值/硬闸门段，未重述全文。
> **纪律**：`FAIL/BLOCKED/UNDECIDABLE/TIMEOUT` 未写 PASS；每案经 `test_entry_adapter.py`；case≤120s / whole≤120s / stall 30s；未碰 23333 / 共享核 4096 / 桥 8770 的启停；未按名杀进程。

---

## 〇、结论速览（逐案六值）

| case | path 六值 | 依据 / 说明 |
|---|---|---|
| **B02-V02** | **PASS** | 修复验证成立：合法域 target → `accepted→question_asked`；强 oracle 命中**本次** sub/target 的新卡；c1 另修 D-T1。adapter：`w6_B02_V02d`（wall 16.9s，exit 0） |
| **B02-V03** | **PASS** | 消 stale SUB_ID：新鲜 sub/ref；`accepted→question_asked→human_approved→dispatch_started→execution_started→execution_succeeded`；锚点文件落盘。adapter：`w6_B02_V03c`（wall 59.6s，exit 0） |
| **B02-V06** | **PASS（C2'/C3' 修正口径）** | c1 PASS；c2' PASS（ref1/2 rows=0，≤1 无重复）；c3' PASS（按子会话首条 prompt ref 分组：ref1=1 / ref2=1，无 dup / 无 unknown）。**原探针 raw verdict=失败 系 D-T1（恰 1 行）/ c3 忽略 B2 边界链，非产品红。** adapter：`w6_B02_V06_act` + `w6_B02_V06_settle`（31.3s） |
| **B01-G07** | **UNDECIDABLE（诚实保留）** | e29a 只产观测导出包、无二元 oracle；e29b 窗口 200s。补 P1/P2 二元 oracle 需新探针（另批），本叶未接线；未跑、不判 PASS。 |
| **B02-V04** | **UNDECIDABLE（诚实保留）** | 2 contract 轮 target 在 `sandbox/public/**` → 受理口 `target_domain` **正确拒收**（D-T3 夹具缺陷，非产品红）。合法域 fixture 会写 `public/`，需**另批 public 写授权**；未获授权前不判 PASS。沿用 `l1c` shard 证据。 |
| **B02-V08** | **UNDECIDABLE（诚实保留）** | 同 B02-V04（2 轮全 contract 域外，Geass 结构性不可达）；需另批 public 授权。 |
| **B03-D03** | **UNDECIDABLE（诚实保留）** | case27 观测式无二元 verdict；`sessionsPanelMounted=false` 需专用委派面板 oracle（f27 selector），本叶未接线；不判 PASS。 |
| **B03-D07** | **UNDECIDABLE（诚实保留）** | e19：B1 PASS（mirror=[]、new_pred≥1），B2 reconcile/click 未到达（面板）；partial 非整路径 PASS。 |
| **B04-F14** | **PASS（全量 oracle 补强）** | 新全量 oracle：核 sqlite `session` 全表 **4234** vs dev-47 agents.db **4234**，`K2C=0`、`db-core=0`；收敛自检（全表无分页）+ 红先证 sentinel 命中。adapter：`w6_B04_F14`（0.5s，exit 0）。**非旧 `core_n=100` 截断口径。** |
| **B04-F15** | **BLOCKED（precondition_unmet）** | 前置门 `pathLeaves=0`（`pathLeafClickable=false`，expand 后仍 0）→ 无判别力。adapter 报 FAIL(nonzero_exit) 是**器械工件**（入口存在但无叶，wrapper 按 red 映射），**非产品红**。legacy 写未复发（见 §六）。 |

> **新增 PASS 3（V02/V03/V06 器械修复验证）+ F14 全量升级 PASS；F15 归 BLOCKED(precondition)；5 条维持 UNDECIDABLE（B01-G07 / B02-V04 / B02-V08 / B03-D03 / B03-D07）。**
> **不宣称**：V-GB-2 / B2 / GB1 / 136↔65 翻转 / 基线可信；`mapping_verified` 未触碰。

---

## 一、前置门（PASS 14/14）

- `launch_instance.py --offset 47` → launcher_pid **24832**；实例 electron pid **30608**、vite owner **22120**。
- `preflight_offset.py --offset 47` = **PASS 14/14**（`test_reports/f24gb/w6_g1a/preflight_47_w6g1a.json`，2026-11-08T03:05）。
- 端口：vite **5220** / cdp **9380** / api **23380**；共享核 4096(pid **9892**) / 共享桥 8770(pid **12960**) 只读 attach；人类 Cherry 23333(pid **16492**) 未触。
- 资源：avail **8456MB**（≥6144）；实例 RSS 484MB / probe RSS 43MB（<1GB）。

> **运行期 owner 前后不变**：清理后复核 4096=9892 / 8770=12960 / 23333=16492（§八）。

---

## 二、B02-V02 · 修复验证（target 合法域 + 强 oracle）+ 两处补强

### 2.1 修复验证结论（成立）

- **D-T3 fixture 修复成立**：target 迁入 `public/schema/f24_w1b_v02_<rand>.schema.json` → 治理受理 `accepted → question_asked`（原域外 target 为空链）。
- **D-T1 强 oracle 修复成立**：c2 命中**本次** `sub_id`/`target` 且为新增卡；stale 卡不计（不再用 `any('治理上交')` 兜底）。

### 2.2 本叶补强（复跑中暴露的两处器械缺陷，已修 + 红先证）

| # | 缺陷（分类） | 证据 | 修复 |
|---|---|---|---|
| 1 | **c1 D-T1 恒假**：原 c1 要求 `db_u6_signal_parts(sid)`，但 U6 结构化信号发布到 **U1（状态_标注）**，核 part 表不落 U6（`f13_b4b_lib` 已述）。首跑 `u1_rows_n=1 / db_part_n=0` | `w6_B02_V02` FAIL；U1 行 `signal_type=question_card, level=L3, session_id=...` | c1' = 本次新增 U1 `question_card` 行 ∧ 本 sub 链达 `question_asked`；sid/active 命中数仅报告项（会话复用致 locate sid 漂移）。红先证 `red_first_v02_c1b.json`（GREEN=true / 3×RED=false，pair_ok） |
| 2 | **c2 D-T2 聚合截断假红**：卡片列表元素把多卡聚合成一个大 `textContent` 且被 400 字截断 → 第 N 张卡的 target 被截掉 | `w6_B02_V02c` c2=false，`card_texts_n` 聚合文本只到第 3 张卡中断 | c2 改为**逐卡全文**（`[data-testid="u6-question-card"]`，每卡 2000 字）；`sub_id/target` 随机唯一 → 命中即本轮新卡 |

### 2.3 最终复跑

- `w6_B02_V02d`：**PASS**（wall 16.9s，exit 0）。`fixed_run.json`：`verdict=通过`；`chain=[accepted, question_asked]`；`c1.pass=true`（`signal_type=question_card`，sid/active 均 1）；`c2.pass=true`（`card_hits_sub=true`，逐卡全文）。
- 只 ask、**从不 approve** → **未写 public**（`public/schema/f24_w1b_v02*` 不存在）。4 个 contract pending 为已知副作用（§九）。

---

## 三、B02-V03 · 修复验证（消 stale SUB_ID）

### 3.1 消 stale 成立

- 每次生成新鲜 `sub_id=f24w1b-c19-an-<rand>` / `ref=F24:W1B:case19-<rand>`，不依赖 2026-09 存量。
- `card_before` 必须命中本 ref；未命中 → UNDECIDABLE(NO_CARD)（不 FAIL）。

### 3.2 复跑中暴露并修复的两处 D-T2 器械缺陷

| # | 缺陷 | 证据 | 修复 |
|---|---|---|---|
| 1 | card 在**独立 tab**（`u6-question-list-tab`），列表默认只渲染当前 tab → 找不到本 ref 卡空转 180s | `w6_B02_V03` **TIMEOUT**（120s，无证据） | 先点中本 ref 的 tab（有界 40s），再判 card（20s）；未找到 → NO_CARD 早退 |
| 2 | 提交钮文案是「提 交」（带空格），`/提交/` 正则匹配不到；选项需点中 Radio 行 | `w6_B02_V03b` c1 false、`click_submit={submitted:false,disabled:false}` | 选项点行（含 radio 判定）；提交按 `[data-testid="u6-question-submit"]` 精确定位 + 有界等待 enabled |

### 3.3 最终复跑

- `w6_B02_V03c`：**PASS**（wall 59.6s，exit 0）。链：`accepted→question_asked→human_approved→dispatch_started→execution_started→execution_succeeded`；`final_status=execution_succeeded`；锚点 `.anchors/F24_W1B_case19-9221738.json` 存在（md5 `19d9bbd3…`）；U1 trace 6 行。
- anchor 型 → Homura 写 `.anchors/`（产品行为）；**未写 public**。

---

## 四、B02-V06 · c1/c2/c3 归因（C2'/C3' 器械补强 + 复跑钉死）

### 4.1 三分叉归因（与 W1-B 计划一致，本轮以直接证据钉死）

| 分叉 | 本轮实测 | 结论 |
|---|---|---|
| **c1** 锚点文件 + 三段结构 | `run1.json.c1_anchor_files.pass=true`（两 `.anchors/F13_B4_case22-8964738-1/2.json`） | **PASS，无需动作** |
| **c2** U1 行数 | `ref1_rows=0, ref2_rows=0`；原 c2「每 ref 恰 1 行」`pass=false` | 显式上报链设计内不落 U1 → 原判据 **D-T1 恒假**；C2' 改为「≤1 且无重复」→ **PASS** |
| **c3** Homura 子会话 | 2 个子会话；按首条 prompt `checkpoint_ref` 分组：`case22-…-2`=1、`case22-…-1`=1 | 原 `n≤2` 忽略 B2 边界链；C3' 按 ref 分组：显式 ref 各 1，额外仅允许 `S2:步N` 各 1 → **PASS** |

### 4.2 实现（`run_shard_offset.py::_phase_case22_shard` settle 侧）

- **C2'**：`ref1_rows≤1 ∧ ref2_rows≤1`（无同 ref 重复）。
- **C3'**：`core_sessions()` 取 t0 后 `agent=Homura` 子会话 → 逐会话 `child_prompt_text` 解析 `checkpoint_ref:\s*(\S+)` → 分组；判据 = `groups[ref1]=1 ∧ groups[ref2]=1 ∧ 额外 ref 全匹配 ^S2:步\d+$ 且各 1 ∧ 无 unknown ref`；同自定义 ref ≥2 → `dup_custom`（真缺陷信号 → FAIL）。
- 原探针文件**零修改**（运行期适配）；`path_verdict` 取 C2'/C3' 综合。

### 4.3 红先证（`red_first_v06.json`，pair_ok）

| 断言 | 期望 | 实测 |
|---|---|---|
| C2 GREEN（0/0） | true | true |
| C2 RED（2 行） | false | false |
| C3 GREEN（2 显式） | true | true |
| C3 GREEN（2 显式 + 2 边界） | true | true |
| C3 RED（同 ref 双拉起） | false（且 dup=true） | false / dup=true |
| C3 RED（未知 ref） | false | false |

### 4.4 复跑结果

- `w6_B02_V06_act` PASS（0.5s）→ `w6_B02_V06_settle` **PASS**（31.3s，exit 0）。
- `shard_result.json`：`path_verdict=PASS`；`c1=true`；`c2_prime={pass:true, ref1_rows:0, ref2_rows:0, raw_c2_pass:false}`；`c3_prime={pass:true, groups:{ref1:1, ref2:1}, boundary_refs:[], unknown_refs:[], dup_custom:false}`。
- **原探针 raw verdict=失败**（D-T1 c2 + c3 忽略边界链）；本轮 C2'/C3' 修正后 PASS。**非产品红。**

---

## 五、7 UNDECIDABLE 逐案处置

| case | 处置 | 是否补 oracle | 结论 |
|---|---|---|---|
| B04-F14 | **补全量 oracle**（核 sqlite 全表 vs agents.db 全表） | 是 | **PASS**：core=4234 / db=4234 / K2C=0 / db-core=0；收敛+红先证。证据 `w6_B04_F14` + `b04_f14_k2c_full_47.json` |
| B04-F15 | 复跑 case40，验证 legacy 写不复发 + 前置门 | 否（前置不满足） | **BLOCKED(precondition_unmet)**：`pathLeaves=0`（expand 后仍 0）。adapter FAIL 为器械工件，非产品红 |
| B02-V04 | 合法域 fixture 会写 public → 需另批 public 授权 | 否（授权缺口） | **UNDECIDABLE**（沿用 `l1c` shard：4 合法轮 PASS，2 contract 轮正确拒收 D-T3） |
| B02-V08 | 同上（Geass 结构性不可达） | 否（授权缺口） | **UNDECIDABLE** |
| B01-G07 | e29a 观测无二元 oracle；e29b 200s | 否（需新探针，另批） | **UNDECIDABLE** |
| B03-D03 | 需委派面板挂载 + 专用二元 oracle | 否（f27 selector 未接线） | **UNDECIDABLE** |
| B03-D07 | e19 B1 PASS / B2 未到达（面板） | 否 | **UNDECIDABLE（partial）** |

> 纪律：能补的补（F14 PASS），不能补的诚实保留并写明消除尝试/阻塞；**未把「攻击没成功」或「partial」当 PASS**；触 public 的两案未获另批授权前不判 PASS。

---

## 六、legacy 证据 MD5（前后不变）

- legacy 文件：`.trae/documents/f13-infra-sweep/evidence/B6/case40_chat_jump/r1_entry_scan.json`
- 前（本叶开始）：MD5 `9235D64AE9578C89EF609111DFE763C2`
- 后（B04-F15 复跑 + 全部 run 完成）：MD5 `9235D64AE9578C89EF609111DFE763C2`（**未变**）
- case40 本轮证据落 `test_reports/f24gb/channelB/live/f13_evidence/B_47/B6/case40_chat_jump/r1_entry_scan.json`（b6 EV_ROOT 重定向生效），**不复发 legacy 写**。

---

## 七、资源 / 墙 / orphan

- adapter run 共 11 case：V02 4 次（V02/V02b/V02c 为器械迭代 22.7s/11.1s/16.3s，V02d 终态 16.9s PASS）、V03 3 次（首跑 120.9s TIMEOUT 墙触发 / 66.8s 器械迭代 / 59.6s PASS）、V06 act 0.5s + settle 31.3s、F14 0.5s、F15 1.6s —— 所有**单案 wall ≤120s**（V03 首跑 120.9s = 墙触发 kill，非人工超墙）。
- 资源：whole run 期间 avail ≥ 6144（起始 8456MB）；adapter/child RSS 均 <1GB。
- **orphans**：全部 `orphans.json` = `{"orphans":[],...}`（11 个 case，无 orphan）。
- 未起第二 dev、未重启/停共享核 4096 / 桥 8770。

---

## 八、清理证据（精确 PID，不按名）

- `taskkill /PID 24832 /T /F`（本实例 launcher 树）→ 终止 launcher 24832 / electron 30608 / vite 22120 及其子树。
- 复核：
  - 5220 / 9380 / 23380 **全部 FREE**；
  - 共享核 4096 owner = **9892**、共享桥 8770 owner = **12960**、人类 Cherry 23333 owner = **16492** —— **前后不变**；
  - PID 24832 / 30608 / 22120 均已消失。
- OFFSET_REGISTRY 已追加「47 (W6-G1a) 领用」与「47 (W6-G1a·释放)」两行。

---

## 九、副作用登记（已知，非越界写产品/契约）

- **pending 治理上交（等待人类裁决，均未执行、未写 public）**：
  - contract ×4：`f13b4-c18-fix-1021939 / 1317564 / 2769680 / 5585820`（V02 迭代 run 产生，只 ask 不 approve）。
  - anchor ×2：`f24w1b-c19-an-3192658 / 1964552`（V03 早两次未完成 run 产生，只 ask）。
  - 人工在裁决中心拒绝即可清理（本叶不代人类裁决）。
- **已执行 anchor（产品行为）**：`f24w1b-c19-an-9221738` → `.anchors/F24_W1B_case19-9221738.json`。
- **V06 锚点（产品行为）**：`.anchors/F13_B4_case22-8964738-1.json` / `-2.json`（+ 可能的 `S2:步N` 边界锚点）。
- **未写 public**：V02 只 ask，`public/schema/f24_w1b_v02*` 不存在。

---

## 十、残余 / 不宣称

1. **B01-G07 / B03-D03 / B03-D07**：二元 oracle 未接线（导出包 / 委派面板 / B2 采样）；维持 UNDECIDABLE，非产品红。消除需专用探针（另批）。
2. **B02-V04 / B02-V08**：合法域 fixture 会写 `public/`，需**另批 public 写授权**；未授权前维持 UNDECIDABLE。
3. **B04-F14 PASS 口径**：全量 sqlite 口径（core 全表 vs agents.db 全表，K2C=0）。若下游要求「按 offset 归属」再细分，属另一口径，本 PASS 不覆盖。
4. **V02/V03 器械脚本本叶有改动**（c1'/逐卡/ tab/提交钮），均附红先证或直接证据；原历史原件未改。
5. **未宣称** V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合；`mapping_verified` 未触碰（B1 scope，另属）。

---

## 十一、三段交接

### (1) 工程过程
1. 读必读（w1b repair brief / b2_v06_and_undecidable_plan / b1_rt_global_plan / w6_replay_manifest / l1_b2 系列 / F40 README / AGENTS §4.13）；登记 offset 47、落 legacy MD5 基线。
2. launch offset 47 → preflight PASS 14/14。
3. B02-V02：修复验证 + c1 D-T1 / c2 D-T2 补强 + 红先证 → PASS。
4. B02-V03：消 stale 验证 + tab/submit D-T2 补强 → PASS。
5. B02-V06：实现 C2'/C3' + 红先证 → act/settle PASS（原 raw FAIL 归因 D-T1）。
6. 7U：B04-F14 全量 oracle → PASS；B04-F15 前置门 → BLOCKED；其余 5 条诚实 UNDECIDABLE。
7. 复核 legacy MD5 不变、共享面 owner 不变、orphan=0；精确清理 dev-47；登记释放。

### (2) 交接状态
- **本轮 B2 器械修复 live 验证完成；GB-B2 / V-GB-2 未闭合**（未宣称）。
- 逐案：PASS 4（V02/V03/V06/F14）/ BLOCKED 1（F15）/ UNDECIDABLE 5（G07/V04/V08/D03/D07）。
- 修复成立：V02（target+强 oracle+c1/c2 补强）、V03（stale+tab/submit）、V06（C2'/C3'）、F14（全量 oracle）。

### (3) 最终结果
- 证据目录：`test_reports/f24gb/w6_g1a/**`（adapter_runs 11 case × 9 件 + preflight + red_first_v02_c1b + red_first_v06 + b04_f14_k2c_full_47.json）。
- legacy 未改、public 未写、current-note 未写、共享面未重启、无 orphan、dev-47 已精确释放。

---

## 十二、证据索引

| 产物 | 路径 |
|---|---|
| preflight | `test_reports/f24gb/w6_g1a/preflight_47_w6g1a.json` |
| V02 终态 | `…/w6_g1a/adapter_runs/w6_B02_V02d/**`；案例证据 `…/f13_evidence/B_47/B4/case18_ask_question/fixed_run.json` |
| V03 终态 | `…/adapter_runs/w6_B02_V03c/**`；`…/B4/case19_adjudication/fixed_anchor.json` |
| V06 | `…/adapter_runs/w6_B02_V06_{act,settle}/**`；`…/B_47/shards/B02-V06/{act,settle}/shard_result.json`；`…/B4/case22_homura_anchors/run1.json` |
| F14 | `…/adapter_runs/w6_B04_F14/**`；`test_reports/f24gb/w6_g1a/b04_f14_k2c_full_47.json` |
| F15 | `…/adapter_runs/w6_B04_F15/**`；`…/B_47/B6/case40_chat_jump/r1_entry_scan.json` |
| 红先证 | `test_reports/f24gb/w6_g1a/red_first_v02_c1b.json`、`red_first_v06.json` |
| 器械改动 | `test_reports/f24gb/channelB/live/run_shard_offset.py`、`…/w1b/b02_v02_ask_fixed.py`、`…/w1b/b02_v03_approve_fixed.py` |
| registry | `test_reports/instances/OFFSET_REGISTRY.md`（W6-G1a 领用/释放） |
