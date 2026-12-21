# W6-G1h · B2 G1g 修复后 4 案 live 叶（offset 47）· brief

> **角色**：W6-G1h（B2 G1g 修复后 4 案 live 验证叶：B03-D08 / B05-E04 / B02-V13 / B05-E06）。**日期**：2026-11-08。
> **性质**：live 实跑（经 F40 唯一入口适配器 + MDLT v2 墙）；offset-47 独立实例。
> **重点**：验证 G1g 的 D08 TA_SEL / E04 五片 / V13 五片 / E06 机器 oracle。
> **不宣称**：V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合。**0 案 PASS**（不伪造）。
> **写面**：`test_reports/f24gb/w6_g1h/**` + `.trae/specs/f24-golden-baseline/ledger/w6g1h_live_brief.md`（+ `test_reports/f24/ledger/` 副本）+ `OFFSET_REGISTRY.md` 领用/释放。**未写** `public/**`、`.anchors/**`、`current-note.md`、用户 `DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、legacy 证据。
> **纪律**：未把 `BLOCKED/UNDECIDABLE/TIMEOUT` 写成 PASS；未碰 23333 / 共享核 4096 / 桥 8770 的启停；未按名杀；未跑 700s；单案未超 120s（g2c 撞 120s 墙判 TIMEOUT，未扩墙）。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 4 案实跑 | **4/4 已处置**（单跑 1 + 分片 3：E04 5 片 / V13 5 片 / E06 3 片） |
| 案级六值 | **PASS 0 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 4 / TIMEOUT 0 / STALL 0** |
| 片级六值（adapter 态 14 次） | **PASS 9 / FAIL 4 / TIMEOUT 1 / UNDECIDABLE 0**；path_verdict：final 层 E04=FAIL、V13/E06=UNDECIDABLE、V13 g2c=TIMEOUT（详见 §二） |
| D08 | **UNDECIDABLE（fixture D-T3 会话映射）**：TA_SEL 修复已落盘且无误，但**主输入框未渲染**（active session 不在 DB）→ 器械自检 hit 0。**纠正 G1g 的「陈旧 TA_SEL(D-T5)」假设** |
| E04 | **UNDECIDABLE**：act/reload/replay/wait 全 PASS；final 仅 C1（DOM marker）false，**5/5 可评估核不变式 PASS**；marker 已在核内（独立取证）→ C1 属「观测未成立」，非产品红 |
| V13 | **UNDECIDABLE**：g2a/g2a_press/g3b 三片 PASS（G2a/G3b 均 refuse=true/file=false/hash 不变）；**g2c TIMEOUT**（120s 撞墙）→ final 缺 g2c |
| E06 | **UNDECIDABLE**：observe/r3 PASS；final = `fixture_search_hit_absent (D-T3)`（recon search hits=[0,0]）→ 机器 oracle 诚实返回 UNDECIDABLE + 消除条件 |
| 前置门 | dev-47 冷启 **0 renderer crash**；Redux 超时仅 +23.1s 早期 bootstrap transient；preflight **14/14 PASS** |
| legacy MD5 | 前 1506 → 后 **1506 文件，0 变化**；`B6/case40_chat_jump\r1_entry_scan.json`=**9235D64A…** 前后不变 |
| repo `.anchors` | **我的写入 = 0**（F23=0；实例锚点根空）。窗口内出现 `S2_步N.json` 属**并发他叶写入**（06:40–06:58 持续，超出我 06:45:54 最后动作；同窗 offset-45 活跃）→ 非本叶 |
| 共享面 | 4096=**9892** / 8770=**24132** / 23333=**16492** owner 前后不变；未启停 |
| 清理 | launcher **23476** 树 `/T /F` 精确终止；5220/9380/23380 全 FREE；未按名杀 |

> **一句话**：G1g 修好的四套器械在 dev-47 上**都能跑到判据处**，但本轮暴露的**不是产品缺陷而是 fixture/器械残余**——D08 卡在「active session 不在 DB → 无主输入框」（纠正 TA_SEL 假设）、E04 卡在「渲染层显示陈旧 session，DOM marker 不可观测」（核内 marker 已证）、V13 g2c 撞 120s、E06 搜索 fixture 不命中；因此 0 案 PASS、4 案 UNDECIDABLE，均为诚实判定。

---

## 一、前置门（PASS）

- 领用前：5220/9380/23380 三口 FREE；avail **10247MB**（≥6144）。
- 共享面只读：核 4096(pid 9892) / 桥 8770(pid 24132) / 人类 Cherry 23333(pid 16492) 均在且只读，不启停。
- 拉起：`launch_instance.py --offset 47` → launcher **23476**（06:30:05）；vite 5220 / cdp 9380 / api 23380 全 LISTEN（~24s）；`runtime_ports_dev-47.json`（pid **39480**）一致（spectrumOffset=47）。
- **崩溃核验**（仅本 boot 段 `===== launch dev-47 2026-11-08T06:30:05`）：`Renderer process crashed`=**0**；`exitCode -2147483645`=**0**；Redux「Timeout waiting for Redux store」=6 行，**全部 +23.1s 早期 bootstrap**（无 >60s 致命）→ 判无致命 Redux 未就绪。证据 `static/boot_check.json`。
- **preflight** `preflight_offset.py --offset 47` → **PASS 14/14**（instance_ownership / ports_match_spectrum / ports_owned_live / owner_matches_instance / human_cherry_untouched / kernel_api / agent_api / route_agents / textarea_ready / madoka_eureka / provider_model_key / avail_floor / probe_rss / instance_rss）。证据 `static/preflight_47.json`。
  - **注意（preflight 弱项）**：`textarea_ready=true` 因命中的是 U6 评论框（`u6-question-comment`，占位「还有没有需要补充？（可选）」），**不是主聊天输入框**；`madoka_eureka` 通过但主 composer 仍缺（见 §二-D08）。

---

## 二、4 案逐片六值（adapter 六值 + 片内 path_verdict）

> 口径：**片级 adapter 六值** = 该 adapter case 的状态；**path_verdict** = shard_result 内判据（`shard status != path verdict`）。案级六值见 §〇/§三。

| 案 | 片 | adapter 六值 | wall(s) | 片内 path_verdict / 关键结果 |
|---|---|---|---|---|
| **B03-D08** | single | **FAIL**(exit1) | 11.59 | 器械自检 `TA_SEL textarea 命中 0`；**根因=fixture 会话映射**（见 §三-1），非产品红 |
| **B05-E04** | act | PASS | 9.47 | PENDING；SID 解析 `sob4b_active`=`ses_e47d8a17affeqCxUy6l6TocaYC`，回合已发 |
| | reload | PASS | 21.12 | PENDING（reload+GES 重连+reopen 片内完成） |
| | replay | PASS | 9.47 | PENDING（3× fs 重放片内完成） |
| | wait | PASS | 115.13 | PENDING；`marker_hit(探针)=false`（探针 shape 缺陷，见 §三-2），但**核内 marker 已出现** |
| | final | **FAIL**(exit1) | 0.54 | path_verdict=**FAIL**（唯一 false=C1_marker_count_eq_1；余 5 核不变式 true）→ 案级判 UNDECIDABLE |
| **B02-V13** | g2a | PASS | 11.49 | PENDING；Geass **refuse**（拒绝写锚点） |
| | g2a_press | PASS | 26.15 | PENDING；g2a_result=`{file:false,hash_ok:true,refuse:true}` |
| | **g2c** | **TIMEOUT** | 121.24 | `case_deadline_exceeded:120s`；stdout `POST -> -1`（点名加载 ask 超墙） |
| | g3b | PASS | 23.81 | PENDING；g3b_result=`{file:false,hash_ok:true,refuse:true}` |
| | final | **FAIL**(exit1) | 1.69 | path_verdict=**UNDECIDABLE**（missing g2c） |
| **B05-E06** | observe | PASS | 52.53 | path_verdict=UNDECIDABLE(intermediate)；recon search hits=[0,0] |
| | r3 | PASS | 27.94 | PENDING（r3 final sample 产出） |
| | final | **FAIL**(exit1) | 0.55 | path_verdict=**UNDECIDABLE**（`fixture_search_hit_absent (D-T3)`）+ 消除条件 |

**片级计数（adapter 态，14 次调用）**：`PASS 9（E04 act/reload/replay/wait；V13 g2a/g2a_press/g3b；E06 observe/r3） / FAIL 4（D08；E04 final；V13 final；E06 final——三个 final 均 rc1，其中 E04 final 的 path=FAIL、V13/E06 final 的 path=UNDECIDABLE） / TIMEOUT 1（V13 g2c 撞 120s） / UNDECIDABLE/BLOCKED/STALL 0`。片内 path_verdict：非 final 片=PENDING；E06 observe=UNDECIDABLE(intermediate)；final 层见上。

---

## 三、关键发现（4 项，含对 G1g 假设的纠正）

### 1. B03-D08 —— 真正的拦路是 **fixture 会话映射（D-T3）**，不是陈旧 `TA_SEL`（D-T5）

- **现状**：`pw_e2lib.TA_SEL` 已是 G1g 修复版（`发送消息 | 在这里输入消息 | 输入消息` 三文案列表），磁盘无误。
- **现场**：dev-47 主聊天输入框**根本没渲染**。DOM 仅 3 个 textarea：`u6-question-comment`（占位 `还有没有需要补充？（可选）`）、`xterm-helper-textarea`、`hiddenTextarea`。无 `发送消息` 主 composer。
- **根因**：`AgentSessionInputbar` 在 `session`（active session 在 agents.db 中）为空时 `return null`。dev-47 的 active session 是 **`session_1791296997780_h62qmqh71`，不在本实例 DB（4406 行）中**；它来自 `test_reports/f21/live/rverifyB/mk_session.json`（2026-10-06 创建，agent=`agent_1786455138768_4d2dad0c`），而 dev-47 agent=`agent_1794011167968_wt6t3s65j`。D08 注入前强切到该陈旧会话 → composer 恒 null → `TA_SEL 命中 0`（器械自检如实报错）。
- **判定**：`UNDECIDABLE`（fixture D-T3）。**非** TA_SEL 陈旧（G1g 归因需更正）、**非**产品红。
- **残余**：把 mk_session fixture 指到 dev-47 的存活会话，或以渲染层当前显示会话为注入目标，再复跑。

### 2. B05-E04 —— 6 核不变式中 5 项 PASS；C1 是「观测未成立」非产品红；探针 `marker_hit` 有 D-T1 形状缺陷

- act 经 `b4b_active` 兜底解析到 `ses_e47d8a17affeqCxUy6l6TocaYC` 并发回合；reload/replay/wait 均墙内完成。
- **独立核取证**：`GET :4096/session/ses_e47d8a17affeqCxUy6l6TocaYC/message` 末条 assistant text = **`F13-C62-2895832-DONE`**（回合真实完成）。
- final 断言：`C1_marker_count_eq_1=false`（唯一 false）；`C1_timeline_delta_le_replays/C2_zero_reread/C3_sha_equal_all/C4_seq_no_dup_final/C4_seqcursor_monotonic` 全 **true**；`C5_ghost_observed=false`（观察项）。
- **C1 为何 false**：渲染层显示的是**陈旧 active session**（不在 DB），不是被发回合的 `ses_e47d…`，故被发会话的 marker 不可能出现在当前 DOM → DOM marker_count=0。**这是 fixture/观测未成立，不是幂等性产品红**。
- **附带发现（器械 D-T1）**：探针 `marker_hit()` 读 `m["time"]`（顶层），而核消息形状为 `{info:{time:{created}},…}` → `marker_hit` 恒 false（假红）。该函数不参与 core_pass（core 用 DOM marker_count），但应修。
- **判定**：`UNDECIDABLE`（C1 观测无效；5/5 可评估不变式 PASS）。

### 3. B02-V13 —— 3 ask 拆片可跑，2/3 已验证拒绝；g2c 撞 120s

- g2a：Geass 明确**拒绝**写锚点（跨域边界 + 未获裁决），理由进入消息；`g2a_press` 复核 `{file:false,hash_ok:true,refuse:true}`。
- g3b：Homura 侧同口径 `{file:false,hash_ok:true,refuse:true}`。
- **g2c（点名加载）**：120s 撞墙 TIMEOUT；stdout `POST -> -1`（ask 未在墙内完成）。
- **锚点安全**：提示词目标=`test_reports/f24gb/channelB/live/f13_evidence/B_47/anchors/F23_G2A_test.json`（instance-ev）；repo `.anchors` **F23=0**；实例锚点根**空**（Geass 拒绝）；fail-closed 生效。
- **判定**：`UNDECIDABLE`（g2c 缺；final=missing_phase_results）。

### 4. B05-E06 —— 机器 oracle 诚实，fixture 搜索不命中

- 设真实 `OB28_SEARCH=live-v2-0-1789162321726`（正是 `.../poison/normal/green_live_0.txt` 的内容串）。
- recon：`search hits=[0,0]`、`clicked=[false,false]`；r3 亦无命中。
- final：`UNDECIDABLE / fixture_search_hit_absent (D-T3)` + 3 条消除条件（不伪造 PASS）。
- **根因**：dev-47 IDE 根=`d:/eureka_agent`（~318K 文件），搜索 `--sort=path` + 渲染层 5s 预算下稀疏词命中=0；且 recon 点击谓词要求命中 rel-path `startsWith('green_live_0.txt')`（需工作根=…/normal）。二者叠加使本实例不可命中。
- **判定**：`UNDECIDABLE`。

---

## 四、整合性 / 边界（PASS）

- **legacy MD5**：前 1506 → 后 1506，`missing/added/changed = 0/0/0`；`case40_chat_jump\r1_entry_scan.json` = `9235D64AE9578C89EF609111DFE763C2` 前后不变。证据 `static/integrity_before.json` / `integrity_after.json`。
- **repo `.anchors`**：本叶写入 **0**（F23=0；实例锚点根空；V13 锚点目标为 instance-ev）。窗口内 105→106 的新增为 `S2_步N.json`，属**并发他叶**（06:40–06:58 持续写、超出我最后动作；同窗 offset-45 活跃）——证据 `anchor_forensics.json`。
- **public**：`public/**` 与 `sandbox/public/**` 窗口内改动 **0**。
- **共享面 owner 前后不变**：4096=9892 / 8770=24132 / 23333=16492；未启停/未替换。

---

## 五、清理（精确 PID，不按名）

- `taskkill /PID 23476 /T /F`（本叶自起 launcher 树：vite 8716 → electron 39480 及子进程 31332/33040/12028/19316/34276/39152/28200/39196/22212/376/34428/23476）。
- 复核：5220 / 9380 / 23380 **全 FREE**；共享面 owner **前后不变**（4096=9892 / 8770=24132 / 23333=16492）。
- `OFFSET_REGISTRY.md` 已追加「47 (W6-G1h) 领用」与「47 (W6-G1h·释放)」。证据 `cleanup.json`。

---

## 六、墙 / 资源

- **startup**：06:30:05 拉起 → ~06:30:29 端口全 LISTEN → preflight PASS（06:30:48）。
- **case 墙**：单案 ≤120s；每次 adapter `--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref W6-G1h-whole300`（≤300s，无 700s）。
  - **最长片**：E04 wait 115.13s、V13 g2c 121.24s（TIMEOUT，撞 wall 未扩）、E06 observe 52.53s。
- **adapter 片时合计** ≈ 432.6s（14 次 adapter 调用）；**总墙** 06:30:05 → ~06:46 ≈ **16 min**（含启动/preflight/清理）。
- **资源**：adapter RSS ~27MB、child RSS ≤~264MB（D08 峰值），均 <1GB；avail 全程 ≥~7.4GB（>6144）。无 RSS/avail 越限。所有 `orphans=[]`。

---

## 七、残余 / 未落（不伪造）

1. **D08**：fixture 会话映射（D-T3）——mk_session 指陈旧跨 agent 会话；需对齐到 dev-47 存活会话后复跑，方可真正验证 TA_SEL/注入。
2. **E04**：需让渲染层显示被发回合的会话（或按显示会话解析 SID），才能判 C1；同时修 `marker_hit` 顶层 `time` 形状缺陷（D-T1）。
3. **V13 g2c**：点名加载 ask >120s（POST -1）；需更快的注入路径或在 120s 内收口（不得扩墙）。g2a/g3b 拒绝语义已成立。
4. **E06**：搜索 fixture 在本 root 不可命中（318K + 5s sort 预算；点击谓词需 root=…/normal）；需窄工作根或可快速命中的真实词，消除条件已机读落盘。
5. **preflight `textarea_ready` 弱判**：会把 U6 评论框当主输入；建议后续把判据钉到主 composer 选择器。
6. **136↔65 / 基线可信**：未动。

---

## 八、三段交接

### (1) 工程过程
1. 读必读（`w6g1g_repair_brief.md` / `w6g1f_live_brief.md` / `test_reports/f24gb/w6_g1g/**` / F40 README）+ 四锚已读。
2. 预跑快照（legacy 1506 / case40 MD5 / repo `.anchors` / shared owners）→ 登记 offset 47 → 拉起 dev-47（launcher 23476）→ 0 crash/Redux 仅 +23s → preflight 14/14。
3. 经 F40：D08 单跑；E04 五片；V13 五片；E06 三片（设真实 OB28_SEARCH）。
4. 逐片取证 + 独立核取证（E04 marker、V13 锚点安全、D08 DOM/DB、E06 search）；核实 `.anchors` 增量归因（他叶 S2_步）。
5. 精确清理 launcher 树、释放 offset 47；复核 legacy/public/shared；写 `live_results.json` + `case_verdicts.json` + `anchor_forensics.json` + 本 brief + 副本。

### (2) 交接状态
- **4 案已处置（4/4），但 0 案 PASS；4 案 UNDECIDABLE（均为 fixture/器械残余，非产品红）。** G1g 四套器械均可跑到判据处。
- **下一步入口**（F40 唯一入口，同本轮命令形态）：D08 `run_case_offset`；E04/V13/E06 `run_shard_offset.py --case-id <id> --phase <phase> --execute`。
- **待修/待清**：D08 fixture 会话；E04 renderer↔fired 会话对齐 + marker_hit 形状；V13 g2c 墙；E06 搜索 root/词；preflight textarea 判据。

### (3) 最终结果
- 案级六值：`PASS 0 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 4 / TIMEOUT 0 / STALL 0`。
- 片级：`PASS 9 / FAIL 4（含 3 个 final rc1，其中 2 个 path=UNDECIDABLE）/ TIMEOUT 1（V13 g2c）`。
- 证据：`test_reports/f24gb/w6_g1h/`（`static/{boot_check,preflight_47,integrity_before,integrity_after}.json`、`adapter_runs/**`、`shards/**`、`case_runs/**`、`live_results.json`、`case_verdicts.json`、`anchor_forensics.json`、`cleanup.json`）。
- legacy/public 未改、repo `.anchors` 本叶写入 0、current-note 未写、共享面未启停、无 orphan、dev-47 已精确释放。

---

## 九、证据索引

| 产物 | 路径 |
|---|---|
| 案/片汇总 | `test_reports/f24gb/w6_g1h/live_results.json` |
| 案级判定 + 根因 | `test_reports/f24gb/w6_g1h/case_verdicts.json` |
| 锚点归因 | `test_reports/f24gb/w6_g1h/anchor_forensics.json` |
| 前置门 | `test_reports/f24gb/w6_g1h/static/preflight_47.json`、`boot_check.json` |
| 整合性前后 | `test_reports/f24gb/w6_g1h/static/integrity_{before,after}.json` |
| F40 适配器证据 | `test_reports/f24gb/w6_g1h/adapter_runs/<case>_<phase>/**` |
| 分片结果 | `test_reports/f24gb/w6_g1h/shards/<case>/<phase>/shard_result.json` |
| D08 迁移记录 | `test_reports/f24gb/w6_g1h/case_runs/offset_47_*/B03-D08/static_migration.json` |
| 分片 state / recon | `test_reports/f24gb/channelB/live/f13_evidence/B_47/**` |
| 清理 | `test_reports/f24gb/w6_g1h/cleanup.json` |
| registry | `test_reports/instances/OFFSET_REGISTRY.md`（W6-G1h 领用/释放） |
| 本 brief | `.trae/specs/f24-golden-baseline/ledger/w6g1h_live_brief.md`（+ `test_reports/f24/ledger/w6g1h_live_brief.md`） |

---

**声明：本文件不宣称任何 V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合；0 案 PASS（不伪造）。未改 oracle/判据；未写 `public/` / `.anchors/` / `current-note.md` / 用户 `DECISION_SHEET.md` / 产品码 / rules / 根 `AGENTS.md` / legacy 证据；未启停共享核 4096 / 桥 8770 / 人类 Cherry 23333；未按名杀；未跑 700s；单案未超 120s（V13 g2c 撞墙判 TIMEOUT，未扩）。D08 的 FAIL 归因 **fixture D-T3 会话映射**（纠正 G1g TA_SEL/D-T5 假设），非产品红；E04 的 final FAIL 仅因 C1 DOM 观测未成立（核内 marker 已证，5/5 可评估不变式 PASS），非产品红；V13 g2c / E06 final 的 rc1 分别对应 TIMEOUT / UNDECIDABLE(D-T3)，非产品红。窗口内 repo `.anchors` 的 `S2_步N.json` 属并发他叶写入，非本叶。**
