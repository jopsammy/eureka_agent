# F701-a 残余台账（W18 / RESIDUAL-LEDGER，只读分析）

> 叶：`F701A-RESIDUAL-LEDGER`（只读；不改产品代码；不跑 live；不写 public/current-note/产品锚点）
> 日期：2026-11-17
> 角色：**叶**（上游显式指定；G0 已召回；每节点显式召回 G0；已载入 `popper-sword` + `popper-sword-coding`）
> 输出目录：`test_reports/f701a/closeout/w18_residual_ledger/`
> **本文件不宣称 F701-a / TX / BP / INT / IS / MB 闭合，也不宣称「已闭合收口」；只回答「能否作为 closeout 输入」。**

---

## 〇、边界与口径

| 项 | 内容 |
|---|---|
| 允许写面 | 仅本目录（`test_reports/f701a/closeout/w18_residual_ledger/**`） |
| 未写 | `public/**`、`modules/**`、cherry 产品码、`.eureka/**`、`.trae/**`、`current-note.md` |
| 未跑 | live、MDLT 通道 B、F40 适配器、任何测试；命令均为只读文件读取/`Get-ChildItem`/`Select-String`（均 < 5s） |
| 证据原则 | 每条附 `file:line` 或 `run_id`/`task_id`；无证据项标 `不可判定`，**不写成闭合、不写成 PASS** |
| 三值纪律 | `已静态闭合但有残余` ≠ 闭合；`静态可闭合` = 路径明确但**尚未实施**；`通道 B`/`不可判定` 是合法终态，不得降级为默认完成 |

### 分类定义（五档，互斥）

| 分类 | 含义 |
|---|---|
| **静态可闭合** | 无需人类裁决、无需真实运行即可补完；当前**未实施**（有明确 file:line 与最小动作） |
| **已静态闭合但有残余** | 该子项静态层面已接/已验，残余为另一维度（生产端/运行期/文档口径） |
| **通道 B** | 只能由机械活测（真实 dev/核/桥/DOM）或受控运行观测判定；静态不可补 |
| **人类** | 需人类 `[V]`/契约 owner/架构裁决；LLM 不得自行拍板 |
| **不可判定** | 观测面缺失、触发不可行或证据不足；连续不可判定须按 `rules-5 §2.4` 升级请示 |

---

## 一、判定摘要

### 1.1 明确结论

> **仍不可进入 closeout 输入（更不可进入「已闭合」收口）。**

理由（三条同时成立）：

1. **IS 已静态评估但仍有阻断**：W20 IS 静态矩阵 51 项（28 已闭合 / 14 可闭合 / 4 通道 B / 3 人类 / 0 UNDECIDABLE / 2 BLOCKED）；IS-02（W18 无评估）被取代/移除，但 IS-6 零样本、IS-5 producer 未接、IS-7 未全覆仍阻断。
2. **未决人类项**：`R14` BLOCKED(resource)/未成功、`E4b` frozen + live r5 `BLOCKED(resource_rss_high)`、`U-42` 仍开、`P0` 未排除 —— 均未经人类裁决排除。
3. **阻断项 25 条**（见 §二表格"阻断"列 = 是）：人类 11 + 通道 B 10 + 不可判定 2 + 静态可闭合 2（W20 IS-5/IS-7）。

### 1.2 各域计数（52 项）

| 域 | 静态可闭合 | 通道 B | 人类 | 已静态闭合但有残余 | 不可判定 | 小计 |
|---|---:|---:|---:|---:|---:|---:|
| V2 | 0 | 0 | 1 | 5 | 0 | **6** |
| TX | 2 | 2 | 5 | 3 | 1 | **13** |
| BP | 2 | 4 | 3 | 2 | 0 | **11** |
| IS | 2 | 2 | 0 | 1 | 0 | **5** |
| INT | 4 | 3 | 0 | 4 | 1 | **12** |
| R14/E4b/P0/S5 | 0 | 0 | 5 | 0 | 0 | **5** |
| **合计** | **10** | **11** | **14** | **15** | **2** | **52** |

> 计数以 `F701A_RESIDUAL_LEDGER.json` 的 `items[]` 为准（本文表格逐条一致，可复算）。
> 阻断 closeout 输入的项：**25**（人类 11 + 通道 B 10 + 不可判定 2 + 静态可闭合 2）；不阻断：27。

### 1.2.1 W18 public 收尾现状（只读复核）

- `public/schema/terminal/__pycache__` = **不存在**；`public/interface_stub/__pycache__` 保留（历史件，另议）。
- 族 CHANGELOG 头部 = **1.1.0，已落盘（2026-11-17）**；sha `15EEB5A4…`/6669B；单点回退可恢复 `65D9DB43…`/6653B。
- `validate_contract.py` 5/5 expected；`verify_package.py --landed` = **FAIL 3/12**：两份 schema（1.1.0 预期）+ CHANGELOG（1.1.0 追加同源），其余 9 match；**未改 MANIFEST/历史包**。
- **归因未成立**：变更 mtime 08:20:05 早于 Geass 任务窗口；Geass `pre_state` 采集于改后（pre==post）；无治理事务记录。`S0601-CLEANUP-REVIEW ses_e19189000ffe6FQbxi8x2bVdp0` 判 PASS_WITH_RESIDUALS。**只能写“现状已验证 / 来源未归因”，不得写“Geass 删除/改写”**。
- 该两项不再阻断 closeout；**W19 人类确认 08:20:05 写者 = 隔壁线程/本人 → provenance 关闭，C6 closed_w19**；IS/R14/E4b/P0 等仍阻断 → closeout 输入判定保持 **STILL_NOT_ELIGIBLE**。

### 1.2.2 W19 MANIFEST 1.1.0 修正（测试产物）

- `V2_LANDING_PACKAGE/MANIFEST.json` 三条目更新为 public 1.1.0 当前 sha/size：terminal `c5814e07…`/17721、state `6d8fec74…`/9254、CHANGELOG `15EEB5A4…`/6669；`previous_*` 保留 1.0.0；旧 package 副本归档 `history_1_0_0/terminal/**`。
- `verify_package.py --landed` = **12/12 PASS**；package = **14/14 PASS**；`v2_landing_check` G5 = **25/25 PASS**；`contract/v2_landing_check.py` = **PASS/post_landing_skip=true**；`tx1_contract_redgreen.py` = **RED 17/17 + GREEN 22/22**。
- public 未改；证据 `test_reports/f701a/tx/v2_fix_12of12_20261116/w19_manifest_1_1_0/**`。
- `interface_stub/__pycache__` 9 pyc 保留（另议）；F701-a 仍不可进入 closeout 输入。

### 1.2.3 W20 IS 静态评估 / R14 运行

- **IS 静态**：`test_reports/f701a/closeout/w20_is_static/IS_STATIC_MATRIX.json`（51 项：28 静态已闭合 / 14 静态可闭合 / 4 通道 B / 3 人类 / 0 UNDECIDABLE / 2 BLOCKED；FC：IS-1/3/4 已闭合、IS-2/5/7 可闭合、IS-6 BLOCKED）。
  - W18 `IS-02`（本波未评估）**被取代/移除**；IS-01 拆为静态已闭合 + P0/live blocked；IS-6 零有效样本、IS-5 最小终态生产链路未接、IS-7 未全覆 → 仍阻断 closeout。
  - ledger 已重映射为 52 项（IS-02 转残余、新增 IS-04/05）；IS 明细以 W20 矩阵为准。
- **R14**：`test_reports/f34/r14/R14_RUN_SPEC.md` + `report_design/R14_REPORT_SPEC.md`；offset 60（5233/9393/23393）；smoke 前 F40 `BLOCKED(resource_avail_low 6067.3<6144)`，**0 有效样本/21**；`R14_REPORT.html` + `REPORT.md` 已出（BLOCKED，不伪造数据）；offset 60 已释放；共享 owner 未变；不重试。
  - R14-A/B = BLOCKED(NOT_RUN)；R14-C/D = UNDECIDABLE（layout_hash/G8 vocab/longtask 缺）；channel B 未跑。
- **判定**：仍 **STILL_NOT_ELIGIBLE**；最大阻断 R14（BLOCKED/未运行）+ E4b/P0 + IS-6/5/7。

### 1.2.4 W21 R14 重跑（observed / spec 违规）

- W21：21 attempted / **20 observed**；case13 TIMEOUT；**`no_retry_violated=true`**，最早 batch3 BLOCKED → valid_before=4（case 级 6）；20 标 `OBSERVED_WITH_RETRIES`；spec-valid 4/6；campaign spec verdict **UNDECIDABLE(spec_violation_no_retry)**。
- observed：D_total p50 1439.8 FAIL；R14-A 6.0ms UNDECIDABLE；R14-B post_idle p95 1686.3 FAIL；R14-C D_commit 105.2 FAIL（layout_hash 无基线）；R14-D UNDECIDABLE（G5 20/20；G8 词表；commit_seq）；longtask OBSERVED 423/580.5。
- HTML `test_reports/f34/r14/w21/R14_REPORT_W21.html`；offset 60 RELEASED；共享 owner 外部变动；channel B 未跑。
- 结论：R14 **无 spec-compliant 成功 campaign**；不能以 20 observed 宣称 21 例或达标。

### 1.3 最大阻断项

> **`R14` 已尝试但 BLOCKED(resource_avail_low)** —— 结构性硬依赖：`spec.md:29/43/68`（FC6 / J9 / V5）明确规定 F701-a 闭合后接 **F34 R14 二次验收尾部**；R14 未成功/未取得数据时不得全局闭合。该项既非静态可补，也非 LLM 可自行裁决；它单独就足以否掉「已闭合收口」，并使「closeout 输入」缺少尾部判据。

次大阻断（同为必要条件，非并列可省）：`E4b frozen/U-42/P0 未排除`（阻断 live 与 IS/MB 解冻）、`IS-6 零样本/IS-5 producer/IS-7 未全覆`（W20 静态评估后仍阻断）、`S3/S4 = UNDECIDABLE`（BP/INT 真相面）、`INT live 全链未跑`。

---

## 二、分域清单

> 列：`id` / 证据（`file:line` 或 `run_id`/`task_id`） / 分类 / 阻断 / 下一步 / 负责

### 2.1 V2（6 项）

| id | 证据 | 分类 | 阻断 | 下一步 | 负责 |
|---|---|---|---|---|---|
| V2-01 | `tx/v2_fix_12of12_20261116/landed_verify_after_manifest_update.json:1-10`（total 12 / failed 0 / PASS）；`tx/V2_LANDING_PACKAGE/G5_RECHECK.json`（25/25）；`int_matrix_w17.json:114-121` | 已静态闭合但有残余 | 否 | 保持 12/12 口径；残余=public 第 46 行历史说明（`note.md:2068/2200`）不改 | M2 / Geass（若人类要求文本同步） |
| V2-02 | W19 MANIFEST 1.1.0 修正：`--landed` 12/12 PASS、package 14/14、G5 25/25、contract 17/22；`history_1_0_0/terminal/**` + `previous_*` 保留 1.0.0；`POST_LANDING_CORRECTION` 1.1.0 supersede | 已静态闭合但有残余 | 否 | 双口径并列：historical 1.0.0 / current 1.1.0；不得以 12/12 掩盖历史 | M2（W19） |
| V2-03 | `checklist.md:545-547`（E-9 修正包 draft/未提交；RED 17/17 + GREEN 22/22）；`note.md:872`（V2 `-02` `awaiting_human`）；`note.md:677`（TX-1 `BLOCKED(V2)`） | **人类** | **是** | 人类裁定 V2 `-02`（`causation_id/correlation_id` required 口径）→ 提交/驳回；未决前 TX-1 保持 BLOCKED | 人类 → Geass |
| V2-04 | W18 实测 `public/schema/terminal/__pycache__` 不存在；`interface_stub/__pycache__` 保留；`S0601-CLEANUP-REVIEW ses_e19189000ffe6FQbxi8x2bVdp0`：state 验证成立，但**归因未成立**（变更 mtime 08:20:05 早于 Geass 窗口；Geass pre_state 采集于改后；无治理事务） | 已静态闭合但有残余 | 否 | 记录「现状已验证 / 来源未归因」；C6 保持 open，直到写者/授权登记；不得写成 Geass 删除 | M2 / 人类（provenance） |
| V2-05 | `public/schema/terminal/CHANGELOG.md:1` = 「1.1.0，已落盘（2026-11-17）」；sha `15EEB5A4…`/6669B；单点回退 1.0.0 恢复 `65D9DB43…`/6653B | 已静态闭合但有残余 | 否 | 记录 header/sha；来源同 V2-04 未归因；不改历史条目 | M2 / 人类（provenance） |
| V2-06 | `int_matrix_w17.json:22-38`（LANDED_1_1_0）；`s0601_w17_run_start_seq/evidence/{red_run,green_run,green_boundary,regression_old_samples}.json`；sha terminal `c5814e07…` / state `6d8fec74…`；复核 `ses_e1945568dffeap7YZlUh8z3Z3X` | 已静态闭合但有残余 | 否 | 残余见 V2-04/V2-05/BP-08/BP-02；**不得**据 s0601 PASS 推 INT/BP 闭合 | Geass / BP owner |

### 2.2 TX（13 项）

| id | 证据 | 分类 | 阻断 | 下一步 | 负责 |
|---|---|---|---|---|---|
| TX-01 | `note.md:2101-2109`；`checklist.md:961-967`；run `20261116T153848Z_33116`（15/15）、`20261116T153850Z_23256`（RED 30/GREEN 33）、module i `20261116T153849Z_30380`（351） | 已静态闭合但有残余 | 否 | 受理面已接；残余见 TX-02 | TX owner |
| TX-02 | `note.md:2139-2148`；`checklist.md:983-992`；`tx4_exec_w16_20261116/TX4_EXEC_SUMMARY.md`；run `160744Z_9984`(11/11)、`162524Z_34628`(16/16)、`163853Z_29248`(17/17)、adapter `164050Z_17372`、module i `163900Z_23488`(355) | 已静态闭合但有残余 | 否 | execution slice 1 已接（static/offline）；真实 shard/live 见 TX-13 | TX owner |
| TX-03 | `note.md:2147`；`checklist.md:991`；`.trae/documents/20261116_模块i_TX4_actual_termination.md:215`（HARD-2 范围仅 interrupt/override 路径） | **人类** | **是** | 内部 `model_*`/`TOOL_ROUND_LIMIT` 写入 schema 合法终端的命名空间：需 s0601 契约扩（错误码全集）或 owner 决策；不得局部伪造 | 人类/契约 owner → Geass |
| TX-04 | `note.md:2147`；`.trae/.../TX4_actual_termination.md:217/259`（HARD-1 无 shard IPC 鉴权；已禁 completed、failed 须合法码） | **人类** | **是** | shard `/interrupt` IPC 鉴权属安全边界 + 跨进程契约；需架构裁决（token/仅本地 socket/信任域） | 人类（架构） |
| TX-05 | `note.md:2147`；`.trae/.../TX4_actual_termination.md:217`（HARD-3/R3-2：control DB 单所有者；恢复重试可误判在跑 txn） | **人类** | **是** | 选 per-instance DB 或 owner lease（二者均改部署/架构语义） | 人类 |
| TX-06 | `note.md:2147`；`.trae/.../TX4_actual_termination.md:160`（父 terminal 后迟到子仅 `late_targets` + `complete=false`，不停） | **人类** | **是** | `late_after_parent` 策略（阻断父 confirm / 仅报告）未定；属终止语义取值 | 人类/owner |
| TX-07 | `note.md:2147`（N1 发现预算）；`note.md:2109`（N1 下批） | 静态可闭合 | 否 | 为 `discover(force,strict)` 加总预算上限 + 有界翻页复用（`router.py:222` 已有 ≤50 页范式） | TX owner |
| TX-08 | `.trae/.../TX4_actual_termination.md:169`（`expected_state_seq` 依 router meta best-effort `_refresh_state`；刷新失败用当次 meta） | 静态可闭合 | 否 | 显式标记 `expected_state_seq_meta_stale=true` 或刷新失败即拒（不得静默用旧 meta） | TX owner |
| TX-09 | `note.md:1995`（TX-5 首窗/LEI 部分静态/部分 UNDECIDABLE）；`checklist.md:910`（TX-5 = 通道 B）；`note.md:1956` | 不可判定 | **是** | 首窗 gap/LEI 5000 已登记；中途空洞与真实 LEI 需产品决定或通道 B | 人类/通道 B |
| TX-10 | `tx/x6_w15_residual/VERDICT.json`（A=`PASS_STATIC`；`f40/TX6-RESIDUAL-W15/result.json`；`residual_facts.json`） | 已静态闭合但有残余 | 否 | A 已静态闭合；残余 = 测试事实字段未补（VERDICT `minimal_patch_suggestions[0]`） | TX owner |
| TX-11 | `tx/x6_w15_residual/VERDICT.json`（B=`PARTIAL_UNDECIDABLE`；串行 0/16、8 线程 1/16 `TX_INVALID_TRANSITION`；split-brain 0；`fail_open=false`） | **人类** | 否 | 越界并发 commit 是否需产品互斥/`TX_BUSY`；当前契约不要求 → 人类定范围（checklist:948 记为"非门禁"） | 人类/产品 owner |
| TX-12 | `note.md:1997`（TX-7.2 = 需 IS owner/通道 B；adapter/module-i 契约不冒充 IS）；`checklist.md:910` | 通道 B | **是** | 交 IS owner；不得把 adapter/module-i 观测冒充 IS 的 IS-7.2 | IS owner + 通道 B |
| TX-13 | `note.md:2147`（无 live/通道 B）；`checklist.md:989`（无 live） | 通道 B | **是** | 真实 shard `/interrupt` 语义差异、idle/noop 目标是否应 confirmed、父 internal interrupt 字段组合 | 通道 B（TX owner 主持） |

### 2.3 BP（11 项）

| id | 证据 | 分类 | 阻断 | 下一步 | 负责 |
|---|---|---|---|---|---|
| BP-01 | `bp/bp78_w15_residual/residual_matrix.json` items.`7b`（PARTIAL_UNDECIDABLE；spec `subs/F701-a-BP/spec.md:170-175` vs adapter `u0_kernel_adapter.py:2155-2156`；Cherry `EurekaAgentService.ts:564-572` 忽略 ended.text）；`note.md:2128` | **人类** | **是** | 三选一：A 契约修正（允许 additive ended.text）/ B adapter 改 full-text delta / C bridge 剥离（不安全，`residual_matrix` 已标 risk）；需契约 owner + 人类 | 人类/PL → 契约 owner |
| BP-02 | `bp/bp7d_w16_20261116/REPORT.md:60-63`（离线 PASS；真实核 `model` 端到端未验）；`note.md:2150-2155`；`checklist.md:993-994` | 通道 B | **是** | 真实核→桥→Cherry `record.model.id` 渲染端到端；provider 语义 | 通道 B（BP owner） |
| BP-03 | `bp/bp_static_w14_20261116/REPORT.md` §一 8c（`u0_http_bridge.py:3009/3015/3019/3036/3065`；tests `:886/933/952`）；`checklist.md:949` | 已静态闭合但有残余 | 否 | 8c 静态 PASS；残余=真实 TTL 时间序（见 BP-06 S3） | BP owner |
| BP-04 | `bp/bp_static_w14_20261116/REPORT.md` §一 8d（`u0_http_bridge.py:3783/3796/3876/3892/3923/3986/4021`；tests `:1042/1079/1099/1110`）；`checklist.md:950` | 已静态闭合但有残余 | 否 | 冲突原文/native 胜静态 PASS；残余=运行期可达性（见 BP-05） | BP owner |
| BP-05 | `bp/bp_static_w14_20261116/REPORT.md:109-124`（8d 冲突分支在真实 TX-MAP 生产路径上未经运行观测；`unobserved` → INT/通道 B） | 通道 B | **是** | 在真实 `/state`+terminal 双流冲突下观测 `winner_side/resolution` 是否可达 | 通道 B |
| BP-06 | `bp/bp78_w15_residual`（S3 未列静态结论）；`integration/int_w12_20261116/INT_W12_CLOSEOUT_INPUTS.md:38-42/51-59`（S3 缓存年龄/TTL 语义不可静态证明）；`int_matrix_w17.json:111` | 通道 B | **是** | 真实 TTL 变更 + 时间序采样；`observed_at_ms/stale` 当前取响应时刻且 stale 恒 false | 通道 B |
| BP-07 | 同上（S4）；`INT_W12_CLOSEOUT_INPUTS.md:57`（真实核 terminal 在 `/session/status` 的 `type` 未观测） | 通道 B | **是** | 真实核观测 terminal 会话 `type`；若非 idle 则 `/active` 会残留 terminal | 通道 B |
| BP-08 | `note.md:2187-2192`；`bp/bp_runseq_w17_20261117/README.md` §6-2（直连模块i `/state` 无 `run_start_seq`） | 静态可闭合 | 否 | 在模块i `session/http_api.py` 的 `/state` 投影处填充（与桥同口径，缺失→null，不伪造） | 模块i owner |
| BP-09 | `bp/bp_runseq_w17_20261117/README.md` §6-5（`send_prompt` 抛错不登记，保留上一 run 起点）；`int_matrix_w17.json:97`（SOFT 待 accept/decision） | **人类** | 否 | SOFT-1 接受或改判（语义可辩护：无新 run）；记录裁决即可 | 人类/组长 |
| BP-10 | `bp/bp_runseq_w17_20261117/README.md` §6-4（capture→send 窗口方向与"保守判 stale"相反，文档需更正）；`int_matrix_w17.json:97` | 静态可闭合 | 否 | 更正文档方向措辞（更少 stale = 窗口变窄，非缺陷） | BP owner |
| BP-11 | `bp/bp_runseq_w17_20261117/README.md` §6-1/§6-3（无持久化 → 桥重启 null；compat `last_event_seq` 缺 seq 填 0，无法区分真 0/unknown） | **人类** | 否 | 两口径取值：①是否持久化 run 起点；②compat 缺 seq 应 null 还是 0（影响 stale 判定）→ 契约 owner | 人类/契约 owner |

### 2.4 IS（5 项）

| id | 证据 | 分类 | 阻断 | 下一步 | 负责 |
|---|---|---|---|---|---|
| IS-01 | `is/n_slo/IS6_STATUS_v3.md`（IS-6 = `BLOCKED(instance_frozen_high_cpu)`；有效样本 **0**；N/SLO 全 `undecidable`）；`subs/F701-a-IS/checklist.md:878-890`（0 PASS / 0 FAIL / 10 BLOCKED）；`:941-964`（runner `BLOCKED(resource)`，s10 1818-2099MB > 1800） | 通道 B | **是** | 先分诊实例冻结根因；修环境后按 `run_is6_live.py` 直接跑；N runner 需容量/口径（U-23） | 通道 B + 人类（解冻） |
| IS-02 | W20 IS 静态矩阵已评估（`closeout/w20_is_static/IS_STATIC_MATRIX.{md,json}`；51 项；IS-1/3/4 已闭合、IS-2/5/7 可闭合、IS-6 BLOCKED） | 已静态闭合但有残余 | 否 | W18「无评估」阻断项被取代/移除；IS-6/5/7 仍阻断（IS-01/04/05） | IS owner（W20 静态） |
| IS-03 | `is/n_slo/IS6_STATUS_v3.md §3`（P0 信号：dev-53/dev-56 均在 ~12 分钟后 10 条 mirror 注册后冻结、electron 95.3% CPU、HTTP 假就绪；H1-H4 均未定） | 通道 B | **是** | H1-H4 分诊：冻结根因未明前**不再起新 live 实例** | 通道 B（PL/MB 分诊） |
| IS-04 | W20 IS-5：`terminalFacts` producer 0 / `IsTerminalFact` 仅类型 / `isDelta` 生产 import 0（`IS_STATIC_MATRIX.md:197-209`） | 静态可闭合 | **是** | 接最小 `IsTerminalFact` producer + `terminalFacts` pass-through，再补静态/browser 测试 | IS owner / 模块12+cherry |
| IS-05 | W20 IS-7：FC-IS-1..7 未全覆（`IS_STATIC_MATRIX.md:171-176/331-342`） | 静态可闭合 | **是** | 补 IS-7 细项 parity 或由 IS owner 显式缩范围 | IS owner |

> **纪律声明**：W20 IS 静态矩阵是**静态评估**，不替代 IS-6 live / 通道 B；不得把 51 项计数当 IS 闭合，更不得据此判 F701-a 收口。

### 2.5 INT（12 项）

| id | 证据 | 分类 | 阻断 | 下一步 | 负责 |
|---|---|---|---|---|---|
| INT-01 | `note.md:2179-2185`；`checklist.md:1009-1012`；domain `000606Z_23080`(17/17)、host `000614Z_34172`(13/13)、module12 `000622Z_34564`(11/11)、v2key `000627Z_7880`、f39 `000636Z_6856`；复核 `ses_e19456418ffeOgUS4m0HBScAmf` | 已静态闭合但有残余 | 否 | 1C+2A+A′ 已实现静态；生产 P3 需真实 `/state`（见 INT-10） | INT owner |
| INT-02 | `note.md:2196`；`checklist.md:1018`（completed 仍 `fact_withheld`；锁定用例/注释；未改 UI）；`int_matrix_w17.json:107-110` | 已静态闭合但有残余 | 否 | I-3=B 已裁（人类已决）；残余=UI「完成」语义未映射（owner 决策，当前有意不做） | 人类/owner（不阻塞） |
| INT-03 | `note.md:2187-2192`；`checklist.md:1014-1017`；`int_matrix_w17.json:79-106` | 已静态闭合但有残余 | 否 | 桥侧已接；直连未填（见 BP-08 / INT-04） | BP owner |
| INT-04 | `note.md:2192`；`int_matrix_w17.json:101`（direct module i `/state` not filled） | 静态可闭合 | 否 | 同 BP-08（同一修法，一处实施） | 模块i owner |
| INT-05 | `note.md:2185`；`int_matrix_w17.json:73`（A′ overlapping runs / late old fact can still suppress） | 不可判定 | **是** | 需 runId 门（休眠）或重叠 run 的契约/时序判据；`tolMs` 未标定（`note.md:2117`） | 人类/通道 B |
| INT-06 | `note.md:2185`；`int_matrix_w17.json:74`（`mergeV2Facts` late-old-fact overwrite remains） | 静态可闭合 | 否 | 合并时按 `seq`/`run_start_seq` 比较，拒绝更旧 fact 覆盖较新（纯函数，可红先证） | 模块12 owner |
| INT-07 | `note.md:2185`；`int_matrix_w17.json:75`（shared mode does not subscribe f39 terminalFacts evidence changes） | 静态可闭合 | 否 | shared 模式补订阅（同 hook 已有非 shared 路径可参照） | cherry/模块12 owner |
| INT-08 | `int_matrix_w17.json:76`（V2 runId gate dormant; time gate not enabled） | 已静态闭合但有残余 | 否 | 休眠属 1C 选择的**有意状态**；需在收口文档注明"非缺陷" | INT owner（文档） |
| INT-09 | `int_matrix_w17.json:76`（`v2Facts/v2GateMeta` unbounded）；`note.md:2081`（SOFT-R1 INFO） | 静态可闭合 | 否 | 加容量上限 + 逐出（沿用 BP-RUNSEQ `:4065` 有界 map 范式） | 模块12 owner |
| INT-10 | `INT_W12_CLOSEOUT_INPUTS.md:36-47`；`note.md:2200`（INT = host 调用 + id 映射 + 1C/A′ + 桥填充已接；直连/live 未闭环） | 通道 B | **是** | 真实核→桥→消费者端到端（FC5-07/14/17/20/23）；需真实 dev + DOM | 通道 B |
| INT-11 | `checklist.md:929/1021`；`INT_W12_CLOSEOUT_INPUTS.md:64`（`/active` terminal 消失时序待通道 B） | 通道 B | **是** | 观测 terminal 从 active 消失的时序（含 S4 前置） | 通道 B |
| INT-12 | `note.md:2082`（未映射会话不合并 = 有意）；`checklist.md:929` | 通道 B | 否 | live 下验证"未映射不合并"不导致事实丢失（保守合并已由 SOFT-1 保证） | 通道 B |

### 2.6 R14 / E4b / P0 / S5 暂停（5 项）

| id | 证据 | 分类 | 阻断 | 下一步 | 负责 |
|---|---|---|---|---|---|
| R14-01 | `spec.md:29`（F701-a 闭合后接 F34 R14 尾部）；`spec.md:43`（J9）；`spec.md:68`（FC6）；`note.md:2200`（R14 未跑）；`int_matrix_w17.json:120`（`r14: NOT_RUN`） | **人类** | **是** | 需 F34 R14 版本 A/B/C/D 锚点 + 二次验收；**R14 未跑时不得全局闭合** | 人类（主线程主持） |
| E4B-01 | `note.md:1664-1703`（E4b live r5 = `BLOCKED(resource_rss_high)`；实测 child **2224.137MB** > 2048）；`checklist.md:804-805/815` | **人类** | **是** | E4b live 需人类批准 F40 dev-tree 口径/上限 + 单次 live（失败不重跑） | 人类 |
| E4B-02 | `note.md:1549/1598/1648/1691`（U-42 仍开：F40 case RSS 覆盖不到 dev 子进程树 + runner 未覆盖 dev 树 RSS；1536/2048 均不足） | **人类** | **是** | 选 ①专项额度 + 实测依据；②F40 dev-tree 树内计口径（runner `dev_tree_rss`）；未选前 live 免谈 | 人类 |
| P0-01 | `note.md:1942/2002`（P0 未排除）；`IS6_STATUS_v3.md §3`（P0 信号：实例冻结高 CPU，H1-H4 未定） | **人类** | **是** | P0 分诊（与 IS-03 同源）；未排除前不得作为"产品无缺陷"证据 | 人类（PL/MB） |
| S5-01 | `note.md:2002`；`checklist.md:932/1022`（E4b/MB/IS live 冻结）；`spec.md:81`（R14 未就绪项） | **人类** | **是** | 解冻需人类授权（E4b/MB/IS live 冻结面）；解冻前这些面只能保留 BLOCKED | 人类 |

---

## 三、器械自检（观测动作发生性 + 关键值核对）

> 本叶为**只读台账**，不使用探针/注入判据，故不适用"红先证两跑制"；但仍须证明**观测动作确实发生**（§4.13 器械自检纪律），否则不得报任何"闭合/不存在"。

| # | 自检项 | 观测动作（实际执行） | 结果 | 判定 |
|---|---|---|---|---|
| S1 | 文件到达性 | `read` / `Get-ChildItem` / `Select-String` 命中 | 所有引用路径均返回内容（非空） | 成立 |
| S2 | 关键值：V2 12/12 | 读 `landed_verify_after_manifest_update.json` | `total=12 / failed=0 / verdict=PASS` | 成立 |
| S3 | 关键值：历史 drift | 读 `POST_LANDING_CORRECTION.json` | `observed {total:12, failed:1, verdict:FAIL}` + `expected_doc_only_deviation=true` | 成立 |
| S4 | 关键值：pycache | `Get-ChildItem public\schema\terminal\__pycache__` | 输出为空（目录不存在/无文件） | 成立（"当前不存在"） |
| S5 | 关键值：CHANGELOG header | `Get-Content public\schema\terminal\CHANGELOG.md -TotalCount 12` | 首行含 `1.1.0，已落盘（2026-11-17）` | 成立 |
| S6 | 关键值：schema 版本 | `Select-String $id` | `urn:eureka:terminal:terminal-view:1.1.0` / `urn:eureka:terminal:session-state-view:1.1.0` | 成立 |
| S7 | 关键值：契约 red/green | 目录列举 `s0601_w17_run_start_seq/evidence/**` | `red_run.json` / `green_run.json` / `green_boundary.json` / `regression_old_samples.json` 均在 | 成立 |
| S8 | 关键值：TX-6 B | 读 `tx6_w15_residual/VERDICT.json` | `overall_verdict=PARTIAL_UNDECIDABLE`；`fail_open=false`；`silent_split_brain=false` | 成立 |
| S9 | 关键值：7b/7d | 读 `bp78_w15_residual/residual_matrix.json` | `7b=PARTIAL_UNDECIDABLE`；`7d.statically_closable_with_patch=true`（W16 已落地 `PASS_OFFLINE`） | 成立 |
| S10 | 本波无 live | 全程未 spawn dev / 未调 F40 / 无 `start_dev` | 命令清单仅读操作（均 <5s） | 成立 |

> **器械自检不成立项**：无。
> **不得由自检反推**：S4/S5 只证明"当前文件状态"，**不证明**处置授权存在 —— 故 V2-04/V2-05 仍记 `人类`/`有残余`。

---

## 四、翻转条件（从"仍不可"到"可作为 closeout 输入"的最小集）

> 以下为**并列必要条件**，缺一不可；满足后也只能进入 **closeout 输入**，不等于闭合。

| # | 条件 | 当前状态 | 需谁 |
|---|---|---|---|
| C1 | IS 必需面完成显式裁定或评估（静态可评估面 + live 面分列） | W20 静态已评估；IS-6/5/7 仍阻断 | IS owner / 人类 |
| C2 | R14 取得人类裁决：重跑（释放资源/空闲窗口）或明示"本波排除且记残余" | `BLOCKED(resource_avail_low)` | 人类 |
| C3 | E4b/U-42/P0 取得人类裁决：解冻 + 额度口径，或明示排除并登记 | frozen / 仍开 / 未排除 | 人类 |
| C4 | `不可判定`（TX-09 / INT-05）各给出通道 B 计划或人类裁定口径；IS-04/05 静态可闭合 | 未定 / IS-04/05 待做 | 人类/owner |
| C5 | 阻断型通道 B 有明确触发路径 + 机判判据 + 陷阱规避（§4.13 计划纪律） | 仅有定性描述 | 通道 B owner |
| C6 | V2-04/V2-05 的 W18 留痕落账（pycache 处置授权出处 + header 现状 vs 矩阵记录差异） | closed_w19 | M2/人类 |
| C7 | 人类项中与收口判据直接相关的（E-9 / 7b / TX-03/04/05/06）有逐条裁决或"收口前不解决"的显式接受 | 未决 | 人类 |

---

## 五、不宣称清单（防误读）

1. **不宣称** F701-a 闭合、FC0–FC5 全过、CP3/CP4/CP5/CP6 达成。
2. **不宣称** TX / BP / INT / IS / MB 任一子支线闭合。
3. **不把** `BLOCKED` / `UNDECIDABLE` / `PARTIAL_*` 写成 `PASS`；**不把** `已静态闭合但有残余` 写成`闭合`。
4. **不把** s0601 1.1.0 契约 PASS 推成生产端填充完成（生产端 = BP-08/INT-04 仍未填）。
5. **不把** 测试层绿证推成运行期正确（8c/8d/TX-4 均缺 live）。
6. **不把** IS 既有静态辅助证据推成 IS 可静态闭合（IS-6/N/SLO 全 `undecidable`）。
7. **不把** "pycache 现已不存在"、"header 现已 1.1.0" 反推为已获授权（授权留痕仍缺）。
8. **不写** `current-note.md`（主线程专属）；**不写** 产品码/public/产品侧锚点。

---

## 六、复算（只读，均 < 30s）

```powershell
# 1) 本台账 JSON 合法性 + 计数
python -c "import json;d=json.load(open(r'test_reports/f701a/closeout/w18_residual_ledger/F701A_RESIDUAL_LEDGER.json',encoding='utf-8'));print(d['counts']);print(len(d['items']))"

# 2) V2 landed 口径
python -c "import json;d=json.load(open(r'test_reports/f701a/tx/v2_fix_12of12_20261116/landed_verify_after_manifest_update.json',encoding='utf-8'));print(d['total'],d['failed'],d['verdict'])"

# 3) public 现状（pycache / header / $id）
Test-Path "public\schema\terminal\__pycache__"
Get-Content "public\schema\terminal\CHANGELOG.md" -TotalCount 1
Select-String -Path "public\schema\terminal\terminal_view.schema.json","public\schema\terminal\session_state_view.schema.json" -Pattern '"\$id"'

# 4) 矩阵汇总
python -c "import json;d=json.load(open(r'test_reports/f701a/integration/int_w17_20261116/int_matrix_w17.json',encoding='utf-8'));print(d['summary'])"

# 5) 残余矩阵（7b/7d）
python -c "import json;d=json.load(open(r'test_reports/f701a/bp/bp78_w15_residual/residual_matrix.json',encoding='utf-8'));print({k:v['conclusion'] for k,v in d['items'].items()})"

# 6) TX-6
python -c "import json;d=json.load(open(r'test_reports/f701a/tx/tx6_w15_residual/VERDICT.json',encoding='utf-8'));print(d['overall_verdict'],[i['verdict'] for i in d['items']])"
```

---

## 七、接续入口

- 本台账 JSON：`test_reports/f701a/closeout/w18_residual_ledger/F701A_RESIDUAL_LEDGER.json`（含逐项字段与计数，供 M2/收口文档直接消费）。
- 上一轮收口输入基线：`test_reports/f701a/integration/int_w12_20261116/INT_W12_CLOSEOUT_INPUTS.md`（S3/S4/IS 口径）。
- 本波未覆盖面（需另行派叶）：**IS-6 live / IS-5 producer / IS-7**、**S3/S4 通道 B 设计**、**E4b/P0 分诊**、**R14 重跑尾部**。
- 本叶 `task_id`：**由拉起方从 task 工具返回结果捕获**（本叶未见 → 当前不可判定，不伪造）。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**R14 已尝试但 BLOCKED(resource_avail_low，0/21)**；**E4b frozen / U-42 仍开 / P0 未排除**；**INT = 静态已接（1C/A′/completed B/桥侧填充），pending 直连 `/state`、live/未映射/`/active` 时序、A′ 重叠 run**；**TX-4 = 受理面 + 执行 slice 1，HARD-1/2/3 + late-after-parent + N1 未闭环**；**S3/S4 = UNDECIDABLE**；**IS = W20 静态 51 项（28/14/4/3/0/2），IS-6 零样本/IS-5 producer/IS-7 未全覆仍阻断**；**V2 = 12/12 landed + MANIFEST 1.1.0 + 14/14 package + contract 17/22**；**F701-a 不可进入 closeout 输入**；不得把 FAIL/BLOCKED/UNDECIDABLE 写成 PASS。
