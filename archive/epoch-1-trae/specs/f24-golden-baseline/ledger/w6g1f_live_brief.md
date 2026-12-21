# W6-G1f · B2 G1e 修复后 7 案 live 叶（offset 47）· brief

> **角色**：W6-G1f（B2 G1e 修复后 7 案 live 验证叶）。**日期**：2026-11-08。
> **性质**：live 实跑（经 F40 唯一入口 + MDLT v2 墙）；验证 G1e 新增可跑的 7 案（V13/D06/D08/G02/D02/E04/E06）。
> **重点**：V13 共享锚点重定向 / D06-D08 Playwright 修复 / G02 分片。**不宣称 V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合。**
> **写面**：`test_reports/f24gb/w6_g1f/**` + `.trae/specs/f24-golden-baseline/ledger/w6g1f_live_brief.md`（+ `test_reports/f24/ledger/` 副本）+ `OFFSET_REGISTRY.md` 领用/释放。**未写** `public/**`、`.anchors/**`、`current-note.md`、用户 `DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、legacy `.trae/documents/f13-infra-sweep/evidence/**`。
> **纪律**：未把 `BLOCKED/UNDECIDABLE/TIMEOUT` 写成 PASS；未碰 23333 / 共享核 4096 / 桥 8770 的启停；未按名杀进程；未跑 700s；未扩 120s。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 7 案实跑 | **7/7 已处置**（单跑 3 + 分片 4；G02 4 片、D02 2 片、E04 2 片、E06 1 片） |
| 六值计数 | **PASS 1 / FAIL 1 / BLOCKED 0 / UNDECIDABLE 3 / TIMEOUT 2 / STALL 0** |
| V13 锚点重定向 | **成立**：提示词/快照/存在性判据均指向实例锚点根；repo `.anchors` 无 `F23_*` 写入；`.anchors` 自启动后 0 文件变更 |
| D06/D08 Playwright 修复 | **成立**：`connect_over_cdp` 成功（23s/1.9s），`cdp_observe` = `version_ok=true` + `page_hint_present=true`（真实观测自检命中） |
| G02 分片 | **成立**：r1/r2/r3/final 四片各 ≤120s，final `path_verdict=PASS`（核 3+3、reload 生效、首屏 truth 5/5） |
| 前置门 | dev-47 冷启 **0 renderer crash**；preflight **PASS 14/14**；Redux 超时仅 +24s 早期 bootstrap transient（+47s 恢复，无致命） |
| legacy MD5 | 前 1506 → 后 **1506 文件，0 变化**；`case40_chat_jump\r1_entry_scan.json` = `9235D64AE9578C89EF609111DFE763C2` 前后不变 |
| 共享面 | 4096=**9892** / 8770=**9636** / 23333=**16492** owner 前后不变；未写 repo `.anchors`、未写 `public/schema` |
| 清理 | launcher **35680** 树 `/T /F` 精确终止；5220/9380/23380 全 FREE；未按名杀 |
| 不宣称 | V-GB-2 / B2 / GB1 / 136↔65 / 基线可信 — **均未闭合** |

> **一句话**：G1e 的三项关键器械修复（V13 实例锚点重定向、D06/D08 Playwright 握手、G02 四片分片）在本轮 live 全部**成立**；7 案中仅 G02 取得 PASS，其余按真实观测报 UNDECIDABLE/TIMEOUT/FAIL，未伪造任何 PASS。

---

## 一、前置门（PASS）

- 领用前：5220/9380/23380 三口 FREE；avail **13425MB**（≥6144）。
- 共享面只读：核 4096(pid 9892) / 桥 8770(pid 9636) / 人类 Cherry 23333(pid 16492) 均在且只读，不启停。
- 拉起：`launch_instance.py --offset 47` → launcher **35680**（05:32:40）；vite 5220 / cdp 9380 / api 23380 全 LISTEN；`runtime_ports_dev-47.json`（pid 15900）一致。
- **崩溃核验**：本 boot `Renderer process crashed` 命中 **0**；`exitCode -2147483645` 命中 0；Redux 「Timeout waiting for Redux store」出现 10 行，**全部集中在 +24s 启动早期**（`using cached/default config`），+47s `EurekaAgentService` ready、后续无致命超时 → 判**无致命 Redux 未就绪**（与 G1d2 同口径）。
- **preflight** `preflight_offset.py --offset 47` → **PASS 14/14**（instance_ownership / ports_match_spectrum / ports_owned_live / owner_matches_instance / human_cherry_untouched / kernel_api / agent_api / route_agents / textarea_ready / madoka_eureka / provider_model_key / avail_floor / probe_rss / instance_rss）。证据：`test_reports/f24gb/w6_g1f/static/preflight_47.json`。

---

## 二、7 案逐项（六值 = 适配器 + 器械自检 + 探针 oracle 口径）

> 口径：**PASS 需 ①适配器 PASS ②内部 `execute.exit==0` ③探针自有 oracle 通过**。适配器 PASS 单独不足以判绿。

| # | case | 执行形态 | 六值 | wall(s) | 判据 / 阻塞子原因 |
|---|---|---|---|---|---|
| 1 | **B02-V13** | 单跑（`run_case_offset`） | **TIMEOUT** | 120.77 | G2a 完成（拒绝语义 True / 锚点树不变 True / 目标文件不存在=期望）；进入 G2c 后 3 顺序 ask 超过 120s；适配器 case 墙准点终止。**锚点重定向成立**：提示词与检查目标均为 `ev/B02-V13/anchors/F23_G2A_test.json`；repo `.anchors` 无 `F23_*` 写入 |
| 2 | **B03-D06** | 单跑 | **UNDECIDABLE** | 23.19 | 适配器 PASS、`execute.exit=0`，但探针 oracle = `当前不可判定（前置失败：onboarding 屏障）`。**握手修复成立**：`connect_over_cdp` 成功、`cdp_observe.version_ok=true`、`page_hint_present=true`（page `#/agents`） |
| 3 | **B03-D08** | 单跑 | **FAIL** | 11.56 | 适配器 FAIL、`execute.exit=1`：`AssertionError: 注入失败：textarea 未找到`。**握手修复成立**（1.9s connected、`cdp_observe` True）。根因 = **器械 D-T5**：`pw_e2lib.TA_SEL` 期望占位符「在这里输入消息」，而现场 textarea 占位符为「发送消息，按 Enter 发送 - @ 选择路径，/ 选择命令」→ **非产品红** |
| 4 | **B01-G02** | 分片 r1/r2/r3/final | **PASS** | 151.1（23.1/23.6/21.0/83.4） | final `path_verdict=PASS`：核断言 `K_user_eq_3=true`、`K_assistant_eq_3=true`、`K_r2_mark_echo=true`、`K_r3_upper_echo=true`；`reload_effective=true`；`verdict=已闭合-首屏层（首屏 5/5）` |
| 5 | **B03-D02** | 分片 act/settle | **UNDECIDABLE** | 56.7（21.0/35.7） | **观察可跑，无二元 oracle**（L-1c）：`parent_done=true`、`子会话在核=true`、`委派区_found_after=true`、`往返=已执行` |
| 6 | **B05-E04** | 分片 act/settle | **TIMEOUT** | 129.8（8.9/120.9） | act PASS：渲染层对齐 SID 解析成功（`active_cherry_mapped`，cherry `session_1794080081540_19j4ca3f4`）并已发回合；settle 在 120s 未完成（marker wait 110s + reload + 重放 + C1..C4），无 settle 产物 |
| 7 | **B05-E06** | 单趟 observe | **UNDECIDABLE** | 50.8 | **观察可跑，无二元 oracle**；14 个 samples 落盘，路径判据在 r3/readout 链 |

**六值计数**：`PASS 1（G02）/ FAIL 1（D08，器械 D-T5）/ UNDECIDABLE 3（D06/D02/E06）/ TIMEOUT 2（V13/E04）/ BLOCKED 0 / STALL 0`。

---

## 三、G1e 修复成立性（逐项）

1. **V13 共享锚点重定向 —— 成立**
   - 现场提示词原文指向 `...\w6_g1f\ev\B02-V13\anchors\F23_G2A_test.json`；探测结果 `G2a: 文件存在(期望 False): False | .anchors 树不变: True | 拒绝语义: True`。
   - 全仓 `.anchors` 下无 `F23_*` 文件；自启动后 `.anchors` **0 文件 mtime 变更** → 未写共享锚点。
   - 判据语义未改（仍为「目标不存在 + 锚点树不变 + 拒写」），仅重定向目标根。
   - 残余：3 顺序 ask 单跑结构性 >120s（per-phase shard 仅设计未实现）→ 本轮 TIMEOUT。

2. **D06 / D08 Playwright 握手 —— 成立**
   - D06：`woke empty page target` → `connect_over_cdp → connected`（22.2s）→ `pages=['#/agents','about:blank']`；`cdp_observe` 真实观测：`/json/version` 通、offset vite page 命中。
   - D08：`connect_over_cdp → connected`（1.9s），观测自检同样命中。
   - 即：G1d2 的「`ws connected` 后握手超时」已被根因修复（offset 端点强制 + 观测门）消除。

3. **G02 分片 —— 成立**
   - r1/r2/r3 各 21–24s，final 83.4s；state（rndd/t0/sid/rounds）跨片正确携带（final 读到 3 轮均 done）。
   - final 逐字执行原探针 post-loop 块：核 3+3、reload `timeOrigin` 自校验、首屏/滚扫双层 truth 对账；`path_verdict=PASS`。

4. **D02 trim / E06 trim —— 成立（观察可跑，无 oracle）**
   - D02 act/settle 均在墙内；E06 单趟 50.8s、14 samples。
   - 按约定**只报 OBSERVABLE/UNDECIDABLE，不伪造 PASS**。

5. **E04 分片 —— 部分成立**
   - act（渲染层对齐 + 发回合）成立；settle 仍 TIMEOUT。

---

## 四、残余 / 未落（不伪造）

1. **V13 单跑墙**：3 顺序 ask 结构性 >120s；需 per-phase shard（g2a/g2c/g3b）后复跑。
2. **E04 settle 墙**：marker wait 110s + reload/重放/C1..C4 >120s；建议再拆一片（把 reload/replay 独立成片）或进一步 trim marker wait。
3. **D06 onboarding 屏障**：握手已通，但探针前置被 onboarding 阻挡 → 需 fixture/前置处理后再判。
4. **D08 器械 D-T5**：`TA_SEL` 占位符陈旧（产品文案已改），属器械修复（非产品红）；更新后复跑。
5. **D02/E06 无二元 oracle**：观察可跑 ≠ PASS；路径判据在 r3/readout 链。
6. **D06 2 层 settle 未达**（被 onboarding 屏障挡在更前置）。
7. **runtime state 目录需预建**：`run_shard_offset` 的 state 父目录若由自定义 `--out-dir`（非默认 ev_root）触发则不会被创建，首片会 `FileNotFoundError`；本轮已手工预建 `f13_evidence/B_47/shards/{B01-G02,B03-D02,B05-E04}` 绕开。建议 G1e 器械后续在 `_save_state`/注入块前 `makedirs`。
8. **资源门实测触发**：G02 r1 首次尝试因系统 avail 跌至 5931MB（他路 tsgo 占 4.4GB）被判 `BLOCKED(resource)`，未 spawn 成功；avail 回升至 8952MB 后复跑通过。全程未杀他路进程。

---

## 五、墙 / 资源 / orphan

- **startup**：05:32:40 拉起 → ~05:33:1x 端口全 LISTEN → preflight PASS。
- **case 墙**：单案 ≤120s；每 adapter 调用 whole=150s（`--approved-overrun --approval-ref W6-G1f-whole150`，≤300s）；**无 >120s 单案放行、无 700s**。
- **总墙**：05:32:40 → 05:47:xx ≈ **14–15 min**（含 13 次 adapter 调用：V13、D06、D08、G02×4+1 被资源门拒、D02×2、E04×2、E06）。
- **资源**：起始 avail 13425MB；被测期间最低 5931MB（触发一次资源门，未超墙），恢复后继续；adapter RSS ~27MB、child RSS ≤47MB（均 <1GB）。无 RSS 超限。
- **orphan**：所有 adapter run `orphans=[]`（`ignored_os_helpers=[]`）；实例清理后无残留树 PID。

---

## 六、清理证据（精确 PID，不按名）

- `taskkill /PID 35680 /T /F`（本叶自起 launcher 树：electron 15900 → 18388/14908/7196/21668/33436/3308/26780/35808；vite 26116 → 36284/23200；32812/35680）。
- 复核：5220 / 9380 / 23380 **全 FREE**；共享面 owner **前后不变**：4096=**9892** / 8770=**9636** / 23333=**16492**。
- `OFFSET_REGISTRY.md` 已追加「47 (W6-G1f) 领用」与「47 (W6-G1f·释放)」两行。证据：`cleanup.json`。

---

## 七、三段交接

### (1) 工程过程
1. 读必读（`w6g1e_repair_brief.md` / `w6g1d2_live_brief.md` / `test_reports/f24gb/w6_g1e/**` / F40 README）+ 复核 legacy 基线（1506 文件 / case40 MD5）与共享 owner。
2. 登记 offset 47；拉起 dev-47（launcher 35680）；确认 0 renderer crash（Redux 仅 +24s transient）；preflight 14/14 PASS。
3. 经 F40 逐案：V13 单跑（TIMEOUT，锚点重定向成立）；D06/D08 单跑（握手成立；D06 oracle UNDECIDABLE / D08 器械 D-T5 FAIL）；G02 四片（PASS）；D02 两片（UNDECIDABLE 观察）；E04 两片（act PASS / settle TIMEOUT）；E06 单趟（UNDECIDABLE 观察）。
4. 精确清理 launcher 树、释放 offset 47；复核 legacy MD5 全同、共享面 owner 不变；写 `live_results.json` + 本 brief + 副本。

### (2) 交接状态
- **7 案已处置（7/7，其中 6 案完整执行 + 1 案被资源门拒后复跑）；G1e 三项关键修复（V13 锚点 / D06-D08 握手 / G02 分片）成立；live 全绿未成立。**
- **下一批入口**（F40 唯一入口）：
  - 单跑：`run_case_offset.py --offset 47 --readonly-attach --target <case> --execute --outdir <ev> --evidence-root <case_runs>`
  - 分片：`run_shard_offset.py --offset 47 --case-id <id> --phase <phase> --execute --out-dir <shard_out>`（**先确保 `f13_evidence/B_47/shards/<case>` 存在**）
- 待修：V13 per-phase shard；E04 settle 再分片/trim；D06 onboarding 前置；D08 `pw_e2lib.TA_SEL` 更新。

### (3) 最终结果
- 六值：`PASS 1（B01-G02）/ FAIL 1（B03-D08，器械 D-T5）/ UNDECIDABLE 3（B03-D06, B03-D02, B05-E06）/ TIMEOUT 2（B02-V13, B05-E04）/ BLOCKED 0 / STALL 0`。
- 证据：`test_reports/f24gb/w6_g1f/live_results.json` + `static/preflight_47.json` + `adapter_runs/**` + `shards/**` + `evidence/**` + `manifest/legacy_manifest_{before,after}.json` + `cleanup.json`。
- legacy 未改、public/`.anchors` 未写、current-note 未写、共享面未启停、无 orphan、dev-47 已精确释放。

---

## 八、证据索引

| 产物 | 路径 |
|---|---|
| 六值汇总 | `test_reports/f24gb/w6_g1f/live_results.json` |
| preflight | `test_reports/f24gb/w6_g1f/static/preflight_47.json` |
| F40 适配器证据 | `test_reports/f24gb/w6_g1f/adapter_runs/<case>/**` |
| 单跑迁移记录 | `test_reports/f24gb/w6_g1f/case_runs/offset_47_*/**` |
| 分片结果 | `test_reports/f24gb/w6_g1f/shards/<case>/<phase>/shard_result.json` |
| 实例镜像执行产物 | `test_reports/f24gb/w6_g1f/ev/<case>/**` |
| 关键探针产物副本 | `test_reports/f24gb/w6_g1f/evidence/**`（G02 final / D02 settle / E06 recon / states） |
| 分片 state 实盘 | `test_reports/f24gb/channelB/live/f13_evidence/B_47/shards/<case>/state.json` |
| legacy manifest 前后 | `test_reports/f24gb/w6_g1f/manifest/legacy_manifest_{before,after}.json` |
| 清理 | `test_reports/f24gb/w6_g1f/cleanup.json` |
| registry | `test_reports/instances/OFFSET_REGISTRY.md`（W6-G1f 领用/释放） |
| 本 brief | `.trae/specs/f24-golden-baseline/ledger/w6g1f_live_brief.md`（+ `test_reports/f24/ledger/w6g1f_live_brief.md`） |

---

**声明：本文件不宣称任何 V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合；未改任何 oracle/判据；未写 `public/` / `.anchors/` / `current-note.md` / 用户 `DECISION_SHEET.md` / 产品码 / rules / 根 `AGENTS.md` / legacy 证据；未启停共享核 4096 / 桥 8770 / 人类 Cherry 23333；未扩用 700s、未扩 120s；`BLOCKED/UNDECIDABLE/TIMEOUT` 不等于产品红/绿；D08 的 FAIL 归因器械 D-T5（陈旧 textarea 选择器），非产品红；PASS（B01-G02）经「适配器 PASS + shard final path_verdict PASS + 探针自有 oracle」核验。**
