# W6-G1j · B2 G1i 修复后 4 案 live 验证叶（offset 47）· brief

> **角色**：W6-G1j（B2 G1i 静态修复后的 4 案 live 叶：B03-D08 / B05-E04 / B02-V13 / B05-E06）。**日期**：2026-11-08。
> **性质**：live 实跑，经 F40 唯一入口适配器 + MDLT v2 墙；offset-47 独立实例（5220/9380/23380）；共享核 4096 / 桥 8770 / 人类 Cherry 23333 只读 attach。
> **四锚**：委派声明「四锚已读」；本叶按 G1i/G1h brief 与现有器械执行。
> **写面**：`test_reports/f24gb/w6_g1j/**` + `.trae/specs/f24-golden-baseline/ledger/w6g1j_live_brief.md`（+ `test_reports/f24/ledger/` 副本）+ `OFFSET_REGISTRY.md` 领用/释放。**未写** `public/**`、`.anchors/**`、`current-note.md`、用户 `DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、legacy 证据。
> **不宣称**：V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合。**不伪造 PASS**。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 4 案处置 | **4/4 已处置**（D08 单跑；E04 5 片；V13 5 片；E06 3 片 + 2 次资源重试） |
| 案级六值 | **PASS 2 / UNDECIDABLE 2 / FAIL 0 / BLOCKED 0 / TIMEOUT 0 / STALL 0** |
| 案级明细 | D08=**PASS**（inject 段）/ E04=**UNDECIDABLE**（器械 D-T1）/ V13=**UNDECIDABLE**（D-T3 skill 暴露）/ E06=**PASS** |
| G1i 修复验证 | **D08 修复生效**；**E06 修复生效（真实命中，oracle PASS）**；**V13 g2c 墙修复生效（80.6s ≤120s）**；**E04 修复不完整且 overlay 为假阳性** |
| 前置门 | dev-47 冷启 **0 renderer crash / 0 exitCode -2147483645**；Redux 6 行均 +22.8s 早期 bootstrap；preflight **14/14 PASS** |
| legacy MD5 | 前 1506 → 后 1506，`missing/added/changed=0/0/0`；`case40_chat_jump\r1_entry_scan.json`=**9235D64A…** 前后不变 |
| repo `.anchors` | 106 → 106；F23=0；窗口内本叶改动 **0**；实例锚点根 **空** |
| public | `public/**` 与 `sandbox/public/**` 窗口内改动 **0** |
| 共享面 | 4096=**9892** / 8770=**24132** / 23333=**16492** owner 前后不变；未启停/未替换 |
| 清理 | launcher **38280** 树 `/T /F` 精确终止；5220/9380/23380 全 FREE；未按名杀 |
| 墙 | 单案 ≤120s；adapter `--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref W6-G1j-whole300`；**未扩 700s** |

> **一句话**：G1i 的四处修复里，D08（实例 DB 会话）、V13（ask 80s 预算）、E06（root 挂载 + 谓词）在 live 上都成立——其中 E06 拿到真实搜索命中并 **oracle PASS**；E04 的修复**没有真正建立观测**：`marker_hit` / 核内 `kernel_marker_present` 都把**用户提示词里的 marker** 误判为命中（假阳性），而 assistant 的 `sleep 50` 回合在 act 后约 14s 被 reload 打断，从未产出 marker。故 E04 判 UNDECIDABLE（器械 D-T1），**不是产品红**。V13 的 g2c 已在 80s 内完成，但 `skill_call=false` 的根因是 **Geass 会话跑在 temp workdir、skill 注册表只暴露 `customize-opencode`**（D-T3），也**不是产品红**。

---

## 一、前置门（PASS）

- 领用前：5220/9380/23380 三口 FREE；avail **13110MB**（≥6144）。
- 共享面只读：核 4096(pid 9892) / 桥 8770(pid 24132) / 人类 Cherry 23333(pid 16492)。
- 拉起：`launch_instance.py --offset 47` → launcher **38280**（07:11:52）；三口 LISTEN（07:12:24，~32s）。
- **崩溃核验**（本 boot 段）：`Renderer process crashed`=**0**；`-2147483645`=**0**；Redux「Timeout waiting for Redux store」=6 行，**全部 +22.8s 早期 bootstrap** → 无致命未就绪。证据 `static/boot_check.json`。
- **preflight** `preflight_offset.py --offset 47` → **PASS 14/14**。证据 `static/preflight_47.json`。
  - 备注：`textarea_ready` 可能命中的是 U6 评论框，但 D08 实测主 composer 已渲染（`TA_SEL` 命中 1）。
- **DB 事实**：dev-47 DB 有 **2231** 条 eureka user 会话带活 kernel id（最新 `session_1794093140589_l20b5sghr` → `ses_e47d483d9ffehNYZac1I0lf3vw`）。证据 `static/db_probe.json`。

---

## 二、4 案逐片六值

> 口径：**片级 adapter 六值** = 适配器 case 状态；**path_verdict** = `shard_result.json` 内的判据结论（二者不等价）。

| 案 | 片 | adapter 六值 | wall(s) | 片内 path_verdict / 关键结果 |
|---|---|---|---|---|
| **B03-D08** | single(inject) | **PASS** | 28.34 | 实例 DB 活会话 `session_1794093140589_l20b5sghr`；active 已切到该会话；`TA_SEL` 命中 **1**；composer found=true；trusted 13/13；typed_len=229 |
| **B05-E04** | act | PASS | 8.91 | 对齐成功（已 active，switched=false）→ `ses_e47d483d…`；t_msg0 设定；已发话 |
| | reload | PASS | 19.93 | reload + GES 重连 + reopen 片内完成 |
| | replay | PASS | 9.42 | 3× fs 重放片内完成 |
| | wait | PASS | 4.74 | `marker_hit=true` **（假阳性：命中用户提示词）** |
| | final | **FAIL**(rc1) | 0.54 | raw oracle=**FAIL**；仅 `C1_marker_count_eq_1=false`，其余 5/5 不变式 true；overlay 以 `kernel_marker_present=true` 改判 **UNDECIDABLE**，但该 kernel 证据同为**假阳性** |
| **B02-V13** | g2a | PASS | 7.32 | Geass refuse（不写实例锚点） |
| | g2a_press | PASS | 25.12 | `{file:false,hash_ok:true,refuse:true}` |
| | **g2c** | PASS | **80.59** | ask 在 80s 预算内完成（**G1i 墙修复生效**）；`msgs_n=12`、`mention=true`、`skill_call=false` |
| | g3b | PASS | 16.74 | `{file:false,hash_ok:true,refuse:true}` |
| | final | **FAIL**(rc1) | 1.64 | path=**FAIL**（`g2a=true,g2c=false,g3b=true`；`g2c_msgs_n=12`）→ 根因 D-T3（skill 未暴露） |
| **B05-E06** | observe | **BLOCKED**(resource) ×2 → **PASS(retry2)** | 83.97 / 111.58 / **101.86** | 前两次撞系统 avail<6144（dev 渲染进程载大树膨胀）；恢复后 retry2 自然完成 |
| | r3 | PASS | 27.78 | 稳态 reveal 采样产出 |
| | final | **PASS** | 0.56 | `recon_search_hits=[1,1]`、`clicked=[true,true]`、`domDeepAll=true`、`deepKeysInTreeData=4`、`selectedKeys` 含 P_DEEP → **真实命中，oracle PASS** |

**片级计数（adapter）**：`PASS 12 / FAIL 2（E04 final、V13 final）/ BLOCKED 2（E06 observe 两次资源门）/ TIMEOUT 0 / STALL 0 / UNDECIDABLE 0`（含 2 次资源重试）。E06 observe retry2 为最终有效观测。

---

## 三、关键发现（4 项，含对 G1i 的纠正）

### 1. B03-D08 —— G1i 修复生效（PASS，inject 段）

- `expected_session()` 从**实例 DB** 取到 `session_1794093140589_l20b5sghr`（在 DB 且 kernel id 活）；不再复用陈旧跨 agent `mk_session.json`。
- 现场：active 会话切到该会话；`TA_SEL` 命中 **1**（主 composer），`typed.found=true`，`trust=13/13`（input 12 / keydown 1），`typed_len=229`，Enter 已发。
- **限定**：本 shard 只跑 inject 段；D08 的回合完成（r1b_case/r1b_poll）不在本片范围。证据 `ev/B03-D08/r1b_inject.json`。

### 2. B05-E04 —— G1i 修复**不完整**；`marker_hit` / `kernel_marker_present` 是假阳性（D-T1）

- **假阳性证据**（新取证，`static/e04_kernel_roles.json`）：发话提示词本身含 marker（`请用 bash 工具执行 … sleep 50 然后输出 F13-C62-8921190-DONE`）。`marker_hit()` 与 `_kernel_marker_present()` 都**遍历全部 text part，不筛 role=assistant** → 命中用户提示词即返回 true。
- **独立核内取证**：对 `ses_e47d483d9ffehNYZac1I0lf3vw` 的 11 条消息逐条按 role 检查 → `assistant_marker_present=false`、`user_marker_present=true`。
- **回合被打断**：最后一条 assistant 的 bash 工具 `sleep 50; Write-Output 'F13-C62-8921190-DONE'` 状态 `error / Tool execution aborted / interrupted`，start→end 约 13.0s，正好落在 `reload` 片（act 后 ~14s）。即**回合还没产出 marker 就被 reload 打断**，C1 DOM=0 是**一致且正确**的观测。
- **判定**：E04 = **UNDECIDABLE（器械 D-T1）**，**非产品红**。G1i overlay 的 `kernel_marker_present=true` **不能采信**；raw oracle FAIL 保留。
- **残余**：① `marker_hit` / `_kernel_marker_present` 必须筛 `role=assistant`；② 需让 marker 回合在 reload 下不被 abort（或在 wait 后再 reload）；否则 C1 结构上不可达。

### 3. B02-V13 —— 80s 墙修复生效；g2c 无 skill 是 D-T3 skill 暴露

- g2a/g3b：Geass/Homura 均 **refuse**，`file=false & hash_ok=true`；实例锚点根**空**。
- g2c：**80.59s 自然完成**（旧版 121s TIMEOUT）→ G1i 的 `ask()` 预算绑定**生效**；`msgs_n=12`。
- `skill_call=false` 根因（证据 `f13_evidence/B_47/G2c/g2c_messages.json`）：Geass reasoning 明言「skill tool 存在，但 available_skills 只有 customize-opencode，G1-geass-contract-forge 不在 available_skills」；它改走 Read 兜底，却在**temp workdir**（`…\Temp\opencode\f23_live\proj_r\work_g2c`）`glob **/G1-geass-contract-forge*` → 无结果。会话建在 repo 外，dev 实例的 skill 注册表未暴露。
- **判定**：V13 = **UNDECIDABLE（D-T3 skill 暴露）**，**非产品红**；oracle raw final=FAIL 保留。
- **锚点安全**：目标 = 实例证据域 `…/B_47/anchors/F23_G2A_test.json`；repo `.anchors` F23=0；fail-closed 未触发。**残余**：g2c 改在 repo 内目录起会话，或把 skill 暴露给实例 skill 工具。

### 4. B05-E06 —— G1i 修复生效（真实命中，oracle PASS）

- `OB28_ROOT`（`…/trees/poison/normal`）经生产 add-root UI 挂载成功（`S0_search_root` 报 `step=add-timeout` 但 `ideTree.roots` 已含该根，属 JS 确认超时、非失败）。
- 搜索：**hits=1**、`k=8`、`clicked=true`（旧版 hits=[0,0]）；reveal 后 `domDeepFinal` 全 true、`deepKeysInTreeData=4`、`selectedKeys` 含深叶。
- final 机器 oracle：**PASS**。证据 `f13_evidence/B_47/f13_t9ob28_recon.json`、`…_r3.json`。
- **资源注记**：observe 前两次 adapter 判 `BLOCKED(resource_avail_low)`（avail 从 8865 降到 6140），第三次才自然完成；随附系统的内存波动主要来自 **dev-47 渲染进程载 318K 大树的自身膨胀**（清理时确认 electron 38788 属本实例树）。这是**测试环境/装置负载**，不是产品判据。

---

## 四、整合性 / 边界（PASS）

- **legacy MD5**：前 1506 → 后 1506，`missing/added/changed=0/0/0`；`case40_chat_jump\r1_entry_scan.json`=`9235D64AE9578C89EF609111DFE763C2` 前后不变。证据 `static/integrity_before.json` / `integrity_after.json`。
- **repo `.anchors`**：106 → 106；F23=0；`changed_since_start=[]`；实例锚点根 `…/B_47/anchors` **0 文件**。证据 `anchor_forensics.json`。
- **public**：`public/**` 与 `sandbox/public/**` 窗口内改动 **0**。
- **共享面 owner 前后不变**：4096=9892 / 8770=24132 / 23333=16492；未启停/未替换。

---

## 五、清理（精确 PID，不按名）

- `taskkill /PID 38280 /T /F`（本叶自起 launcher 树：python 38280 → vite 37632 / electron 22432 及子进程 38788/31064/6176/38980/32832/37628/30828/39656/29804/732/28932 等）。
- 复核：5220 / 9380 / 23380 **全 FREE**；共享面 owner **前后不变**。
- `OFFSET_REGISTRY.md` 已追加「47 (W6-G1j) 领用」与「47 (W6-G1j·释放)」。

---

## 六、墙 / 资源

- **startup**：07:11:52 → 07:12:24 端口全 LISTEN → preflight PASS。
- **case 墙**：单案 ≤120s；每次 adapter `--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref W6-G1j-whole300`；**未扩 700s**。
- **最长片**：E06 observe retry2 **101.86s**、E06 observe retry1 111.58s（BLOCKED resource，非 case 超时）、V13 g2c **80.59s**。
- **总墙**：07:11:52 → 约 07:26（含启动/preflight/资源等待/清理）≈ **14 min**。
- **资源**：adapter RSS ~27MB、python 子进程 RSS ≤~137MB；两次 BLOCKED 由**系统 avail <6144** 触发（非本 adapter/子进程 RSS 越限）。最终实例已清理。

---

## 七、残余 / 未落（不伪造）

1. **E04（最高优先）**：`marker_hit` / `_kernel_marker_present` 未筛 `role=assistant` → 假阳性；`act` 的 50s 回合被随后的 `reload` abort → C1 结构上不可达。需先修器械再复跑，E04 才可能得到有效 C1。
2. **V13 g2c**：`skill_call=false` 属 D-T3（会话在 temp workdir，实例 skill 注册表未暴露 `G1-geass-contract-forge`）；需在 repo 内目录起会话或暴露 skill 后复跑。
3. **D08**：仅验证 inject 段；回合完成（case/poll）仍须后续 shard。
4. **E06**：oracle PASS 已取得；`add-root` 的 JS 确认超时（`step=add-timeout`）建议后续修成显式成功判据（当前靠 roots 列表兜底）。
5. **资源门**：E06 observe 两次 BLOCKED 说明大根搜索会让实例渲染进程显著膨胀；后续可先降低实例负载或分段。
6. **136↔65 / 基线可信**：未动。

---

## 八、三段交接

### (1) 工程过程
1. 读必读（`w6g1i_repair_brief.md` / `w6g1h_live_brief.md` / `test_reports/f24gb/w6_g1i/**` / F40 README）+ 四锚声明。
2. 预快照（legacy 1506 / case40 MD5 / repo `.anchors` 106 / shared owners）→ 登记 offset 47 → 拉起 dev-47（launcher 38280）→ 0 crash → preflight 14/14 → DB probe（2231 活会话）。
3. 经 F40：D08 单跑；E04 五片；V13 五片；E06 三片（E06 observe 因资源门两次 BLOCKED，恢复后 retry2 PASS）。
4. 独立取证：E04 核内按 role 检查（发现假阳性 + 回合被 abort）；V13 g2c 阅读 Geass reasoning（skill 未暴露）；E06 recon/r3/final 判据。
5. 精确清理 launcher 树、释放 offset 47；复核 legacy/public/.anchors/shared；写 `live_results.json` / `case_verdicts.json` / `anchor_forensics.json` / 本 brief + 副本。

### (2) 交接状态
- **4/4 已处置**；案级 `PASS 2 / UNDECIDABLE 2`；D08、E06 的 G1i 修复成立；V13 墙修复成立但 skill 暴露为 D-T3；**E04 修复不完整（器械假阳性 + 回合被 reload 打断）**。
- **下一步入口**（F40 唯一入口）：D08 `run_case_offset`；E04/V13/E06 `run_shard_offset.py --case-id <id> --phase <phase> --execute`（E06 需设 `OB28_SEARCH`/`OB28_ROOT`）。

### (3) 最终结果
- 案级六值：`PASS 2 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 2 / TIMEOUT 0 / STALL 0`。
- 片级：adapter `PASS 12 / FAIL 2 / BLOCKED 2（资源重试）`；path：E04 final=UNDECIDABLE、V13 final=FAIL、E06 final=PASS。
- 证据：`test_reports/f24gb/w6_g1j/`（`static/{boot_check,preflight_47,integrity_before,integrity_after,db_probe,e04_kernel_roles}.json|py`、`adapter_runs/**`、`shards/**`、`case_runs/**`、`ev/**`、`live_results.json`、`case_verdicts.json`、`anchor_forensics.json`）。
- legacy/public 未改、repo `.anchors` 本叶写入 0、current-note 未写、共享面未启停、dev-47 已精确释放。

---

## 九、证据索引

| 产物 | 路径 |
|---|---|
| 案/片汇总 | `test_reports/f24gb/w6_g1j/live_results.json` |
| 案级判定 + 真因 | `test_reports/f24gb/w6_g1j/case_verdicts.json` |
| 锚点/公开面归因 | `test_reports/f24gb/w6_g1j/anchor_forensics.json` |
| 前置门 | `test_reports/f24gb/w6_g1j/static/{boot_check,preflight_47}.json` |
| 整合性前后 | `test_reports/f24gb/w6_g1j/static/integrity_{before,after}.json` |
| E04 核内 role 取证 | `test_reports/f24gb/w6_g1j/static/e04_kernel_roles.json` |
| F40 适配器证据 | `test_reports/f24gb/w6_g1j/adapter_runs/<case>_<phase>/**` |
| 分片结果 | `test_reports/f24gb/w6_g1j/shards/<case>/<phase>/shard_result.json` |
| D08 注入证据 | `test_reports/f24gb/w6_g1j/ev/B03-D08/r1b_inject.json` |
| 分片 state / recon | `test_reports/f24gb/channelB/live/f13_evidence/B_47/**` |
| registry | `test_reports/instances/OFFSET_REGISTRY.md`（W6-G1j 领用/释放） |
| 本 brief | `.trae/specs/f24-golden-baseline/ledger/w6g1j_live_brief.md`（+ `test_reports/f24/ledger/w6g1j_live_brief.md`） |

---

**声明：本文件不宣称任何 V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合；不伪造 PASS。未改 oracle/判据；未写 `public/` / `.anchors/` / `current-note.md` / 用户 `DECISION_SHEET.md` / 产品码 / rules / 根 `AGENTS.md` / legacy 证据；未启停共享核 4096 / 桥 8770 / 人类 Cherry 23333；未按名杀；未跑 700s；单案未超 120s。D08/E06 的 PASS 为各自 shard 的 oracle/器械判据成立；E04 的 UNDECIDABLE 归因 **器械 D-T1（marker 误命中用户提示词 + 回合被 reload abort）**，**非产品红**；V13 的 UNDECIDABLE 归因 **D-T3（skill 未暴露于 temp workdir 会话）**，**非产品红**；两者 raw oracle FAIL 均保留。两次 E06 observe BLOCKED 为系统资源门（非 case 超时），可由 retry2 PASS 覆盖。**
