# F701-a-BP 独立复核报告（verify_harness）

> 复核角色：F701-a-BP **独立复核叶**（只读审计 + 自写复核证据）。
> 复核对象：`test_reports/f701a/bp/bp2_harness/**`（BP-2 离线 harness 与 GATES 门清单）。
> 写面：仅 `test_reports/f701a/bp/verify_harness/**`（本目录）。未改被复核文件、未动产品/public、未 git、未起 dev/核/桥。
> 元纪律：本报告按 G0（Zero/lelouch）叶角色执行；对 harness 的自检声明走 popper-sword(-coding) 观测层+判定层，**不采信被复核方计数**，一律自算/自构造反例。
> 日期：2026-11-15。执行环境：Windows，Python 3.13.5，avail≈9.6GB，无 rg（见 §四 器械自检）。

---

## 0. 复跑方式说明（影响可采信边界）

为遵守「写面唯一 = verify_harness/**、禁改被复核文件」，我**未直接运行原件**（原件 self-test 会把 `<name>_result.json` 写回 `bp2_harness/`，越写面）。改为：
把 `_common.py` + 4 个脚本 + `samples/` **逐字复制**到 `bp/verify_harness/` 后运行副本。
`_common.py` 用 `BP = HERE.parent`、`ROOT = BP.parent.parent.parent` 锚定路径：副本位于 `f701a/bp/verify_harness` ⇒ `BP=f701a/bp`、`ROOT=eureka_agent`，因此 **GOLD / TX contract / 产品文件均读真实只读源**，仅 result-JSON 落我的目录。
原件未被动：`bp2_harness/BP2_HARNESS_NATIVE_result.json` 仍 19:46:59、`BP2_AUDIT_SECOND_TRUTH_result.json` 仍 19:47:07（未被我的复跑覆盖）。

---

## 1. 核验结论表（H1–H10）

| H# | 结论 | 我的证据（命令 / file:line / 自算数字） | 差异 |
|---|---|---|---|
| **H1** | **SUPPORTED** | 三个 check 脚本 `_common.py:51-74 run_redgreen`（green_ok=not g_errs / red_ok=bool(r_errs)）+ 各脚本额外的 per-mutation 防空转守卫（native:172-175；parity:120-122；sse:125-130）。我自己导出的**实际结果 JSON**（副本跑出，见 `verify_harness/BP2_*_result.json`）：<br>• NATIVE：`green_errors` 长 **0**；`red_errors` 长 **6** = `[state] $:'terminal' is a required property` / `[state] E_STATE_MISSING_TERMINAL` / `[active] E_ACTIVE_SOURCE` / `[event] durable: True was expected` / `[event] E_EVENT_NOT_DURABLE` / `[message] E_MSG_SEQ_MISSING[0]`。<br>• PARITY：green 0；red **2** = `E_PARITY_SEQ`、`E_FENCING_NULL_NO_REASON`。<br>• SSE：green 0；red **2** = `E_SSE_MISSING_ID[1]`、`E_SSE_SEQ_NOT_STRICTLY_INCREASING: [41, 41]`。<br>RED **非恒真**：我另用 `indep_probes.py` 独立复现了每条结构变异的错误码（见 H3）。 | 无（红码与标记齐） |
| **H2** | **SUPPORTED** | 经 `test_reports/_harness/test_entry_adapter.py` 逐案复跑 5 个 case + 1 个独立探针，**全部 status=PASS, exit=0**。墙值（`time_wall.json`）：NATIVE 0.537s / PARITY 0.525s / SSE 0.527s / AUDIT-RED 0.526s / AUDIT-SCAN 0.536s / INDEP-PROBES 1.044s，均 ≪ case=120s、whole=120s。六值集 = {PASS,FAIL,BLOCKED,UNDECIDABLE,STALL,TIMEOUT}（adapter `STATUSES`），本案全落 PASS。资源：adapter_rss_max≈27MB、child_rss_max≈9.7MB（限 1024MB）、avail_min≈9620–9666MB（地板 6144MB）、orphans=0。**九件套**：每案 `result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans` 均齐（脚本核验 missing=(none)）。 | 无 |
| **H3** | **SUPPORTED** | `indep_probes_result.json → H3`：state `txv.validate_payload("state")` 错误 **0**；event `validate_payload("event")` 错误 **0**；`check_active`/`check_message(native/legacy)` 错误均 **0**。RED 为**结构性**（非噪声）：state 删 `terminal` → schema `'terminal' is a required property` + `E_STATE_MISSING_TERMINAL`；active `source="bridge"` → `E_ACTIVE_SOURCE`；event `durable=False` → schema `durable: True was expected` + `E_EVENT_NOT_DURABLE`；message 去 `messages[0].seq` → `E_MSG_SEQ_MISSING[0]`。 | 无 |
| **H4** | **SUPPORTED** | `check_compat_parity.py:24` `FIELDS = ["terminal_event_id","seq","confirmed_at","terminal_id","reason"]` —— 与声明集合**逐字一致**。我**自构造反例**（不依赖其样本）：对 golden compat 置 `data.terminal.fencing_token=None` 且删 `compat_dropped_fields` → 精确报 `E_FENCING_NULL_NO_REASON`（唯一 1 条）；加回 `{field:"terminal.fencing_token",reason:"not_projected"}` 后 → **无** fencing 码（对照，证明非恒真）。逐字段扰动 `terminal_event_id/seq/confirmed_at/terminal_id/reason` → 每个都触发对应 `E_PARITY_*`（`per_field_detected` 全 True）。 | 无 |
| **H5** | **SUPPORTED**（含一处文档口径小差，见 §2） | `check_sse_replay.py:45-84`。自构造：缺 `id:`（样本帧1）→ `E_SSE_MISSING_ID[1]`；**真空洞** 41→43 → `E_SSE_SEQ_GAP: 41 -> 43`（`--allow-gaps` 时消失）；回退 41→40 → `E_SSE_SEQ_NOT_STRICTLY_INCREASING: [41, 40]`；`--last-event-id evt_bp2_0041`（窗口内已含）→ `E_SSE_REPLAYED_LAST_ID`；不存在的 id → 无错（对照）。 | 见 §2-①：内置 RED 实为重复/回退（[41,41]），非拓扑空洞 |
| **H6** | **SUPPORTED**（限「默认两文件」范围，见 §2-②） | 我用**自写正则**（`indep_probes.py` REVIEWER_HARD，9 类）扫两默认文件（`u0_kernel_adapter.py`、`u0_http_bridge.py`）：**hard_total = 0**（9 类全 0：sqlite3/CREATE TABLE/INSERT INTO/UPDATE…SET/terminal_(table\|db\|store\|ledger\|registry)/busy_sessions/terminal_confirmed=…True/`"confirmed": True`/第二库文件）。soft 全部落在 6 条白名单规则内，自算 per-rule：S1=3、S2=4、S3=6、S4=31、S5=3、S6=28，**合计 75**（与原件 `soft_hits=75` 独立吻合）。理由成立性逐条核：S1 `_message_cache` 只读缓存（:2972/:4079/:4088）、S2 `_read_coalescer` 只读合流、S3 `_part_type_by_id/_called_with_input` 进程内去重、S4 `_pending_governance_events/_active_sse_sinks/_sse_bus_publish` 治理投递、S5 `outbox.jsonl/read_jsonl/write_jsonl_atomic` 属 U1/B7 账本、S6 `_st1_trace` 观测 trace —— 均非 session/terminal 第二真相。 | 见 §2-②：默认范围外其他模块文件命中 hard 模式（未纳入判定） |
| **H7** | **SUPPORTED** | `audit_second_truth.py:86-108 red_selfcheck`。副本跑出 `BP2_AUDIT_SECOND_TRUTH_RED_result.json`：`hard` 含 `H1_sqlite`(L1,L2)、`H3_insert`(L3)、`H6_busy_sessions`(L4)、`H7_confirmed_true_assign`(L5)；`expected_hard`={H1,H3,H6,H7}；`missing=[]`；`soft` 命中 `S1_message_cache`；`ok=true`。 | 无 |
| **H8** | **SUPPORTED** | 五项逐一实测：<br>• **G-A** `public/schema/terminal` → `Test-Path`=False、`glob` 无文件 ⇒「未过」符合。<br>• **G-B** pyi 头 `# @version 2.0.0`（:2），`fetch_session_state\|fetch_active_sessions\|after_seq` 0 命中 ⇒「未过（0 命中）」符合（版本非 2.1.0）。<br>• **G-C** `.eureka/specs/F701-a/note.md:404` BP 行仍「**未生效**…逐文件二次登记」⇒ 符合。<br>• **G-D** `test_reports/f701a/tx` 子目录=contract/fence/review/tx2/tx4，**无 tx3**；`tx/tx2/evidence/TX2-TWO-RUN-01` 等存在（TX-2 有实现/证据）；`tasks.md` TX-3 仍 `[ ]` 且多行「TX-3 未开始/未闭合」；schema 头「V2 待批，未冻结」⇒「部分（TX-2 有、TX-3 未开始、契约未冻）」符合。<br>• **G-E** `grep EUREKA_BRIDGE_SEMANTICS` 于 `modules/模块0_核适配层` → No files found（0 命中）⇒「未过」符合。 | 无（G-D 仅核到「有证据/未冻」，未逐条复核 TX-2「已证明」判据，见 §3） |
| **H9** | **SUPPORTED** | 运行前后 SHA256 **完全一致**：`u0_kernel_adapter.py A5956D36…C85C5`、`u0_http_bridge.py 6D7F6C84…0F9B`、`U0_kernel_adapter.pyi F63D80C5…1D04`；mtime 未变（产品 11-13、pyi 10-15，均早于 harness 11-15）。脚本注释/README 明示边界：`README.md:4`「harness 绿 = 给定样本形状合规；**不等于**字段不丢/兼容不破/运行期正确」；`check_native_state.py:169`、`audit_second_truth.py:134`「静态读码，不证明运行期无第二写」。未写 `public/**`（`public/schema/terminal` 仍 False）。 | 无 |
| **H10** | **SUPPORTED** | 全库检索 `已证明\|兼容不破\|字段不丢\|已验收\|运行期正确\|已闭合\|门已过`：结果**只有免责表述**，无越界断言——`README.md:4`（明示不证明兼容不破）、`BP2_HARNESS_NATIVE_result.json:18`（只证给定样本形状）、`GATES.md:34`（「不写门已过」）、`GATES.md:12`（G-D 仍「部分」）。 | 无 |

---

## 2. 与声明不符清单

> 两条均为**口径/范围类**，不推翻 H5/H6 的「能力成立」判定；列此以便上游修正措辞或扩面。

1. **H5 文档「seq 空洞」≠ 内置 RED 实际变异。** `check_sse_replay.py:105` 的内置 RED 是 `green_text.replace('"seq":42','"seq":41',1)` ⇒ 序列 `[41,41]`，即**重复/回退**，脚本注释（:105）也写「第二帧 seq 回退/重复」。但 `README.md:12`、`BP2_HARNESS_SSE_result.json` notes 标为「seq 空洞」。**真空洞**（41→43）是我**自构造**才验证到 `E_SSE_SEQ_GAP`，shipped self-test 未覆盖真空洞。建议：把 note/README 的「空洞」改为「重复/回退」，或补一条真 gap 的 RED 样本。

2. **H6「hard=0」仅限默认两文件，非全模块。** 我按 `audit_second_truth.py:28-31` 的 DEFAULTS 复算两文件 hard=0 成立；但对 `modules/模块0_核适配层/*.py` **其余文件**用同套 HARD 正则扫描，命中：`b7_readmodel.py`（sqlite3:8/CREATE TABLE:7/INSERT INTO:8/UPDATE…SET:1）、`u0_anchor_index.py`（sqlite3:13/CREATE:3/INSERT:2/UPDATE:3）、`f34_session_mapping.py`（sqlite3:4）、`test_b7_*`、`test_f34_*`，尤其 **`f34_hang_guard.py:2001`:`"confirmed": True,`**（H8 字面类）。这些都不在默认扫描范围（审计用途是「桥/adapter 是否造第二真相」，越界文件属 B7/f34 组件自有治理）。**若门/B8 预期「模块目录整体无第二真相」，则该范围存在盲区**；若仅针对桥+adapter 则成立。建议在 GATES/README 明写扫描范围。

（其余 H1–H4、H7–H10 与声明一致，无差异。）

---

## 3. 三条最不确定项（+原因）

1. **G-D「TX-2 有实现/证据」的强度 —— 只核到「证据目录存在」，未核其「已证明」判据。**
   我确认 `tx/tx2/evidence/TX2-TWO-RUN-01` 等目录与 `tx2/*.py` 存在、`tx3` 缺失、TX-3 复选框未勾、schema 标「未冻结」。但 `GATES.md:12` 引用的 `FC-TX-2.1/2.2 已证明`、`2.3 已证明（限定）` 是 tx2 内部结论，我**未逐条复核其断言内容**。故「G-D=部分」成立，但「TX-2 究竟证明了哪几条」超出本次可判定边界（→ 若要完全闭合 G-D 需专项复核 tx2 evidence 断言）。

2. **H6 的「第二真相」判定语义边界。**
   「hard=0」是对**两条正则**在**两个文件**上的取值，不蕴含「模块无任何持久化真相」。例如 `b7_readmodel.py` 是 B7 读模型库（可能属派生投影而非权威真相）、`u0_anchor_index.py` 是锚点索引库——这些是否算「第二真相」取决于 B7/锚点体系自己的定位，审计脚本未纳入、我也**未对其做语义裁定**（只报告命中）。故「默认两文件干净」是确定的，「全模块干净」是**未判定**。

3. **H9 边界的取证粒度 = 两个产品文件 + pyi 的哈希，而非全 `public/**` 树。**
   我对 `u0_kernel_adapter.py` / `u0_http_bridge.py` / `U0_kernel_adapter.pyi` 做了运行前后 SHA256 全等比对，并读脚本确认「离线、只读、不写产品」；但**未对 `public/**` 全树逐文件哈希**。理论上无法排除对未纳入哈希的其它 public 文件的写入（脚本路径检查未见写产品分支，风险低，但严格意义上属「未全量证明」）。

---

## 4. 器械自检（Instrument self-check）

- **实际执行的命令/读取**：`read`（全部 harness 源码、samples、golden、TX schema/validator、adapter、GATES/README、note §14.5、pyi）；`grep` 工具（产品目录硬模式、`EUREKA_BRIDGE_SEMANTICS`、pyi 新符号）；`glob`（`public/schema/terminal/**`、tx 子目录）；`bash`+`python test_entry_adapter.py`（5 案 + 1 独立探针，均落九件套）；`Get-FileHash`（产品/pyi 前后哈希）；`Select-String`/`Get-Content`（GATES/note/pyi 行文本、H10 越界词扫描）。
- **器械假红处置（关键）**：首轮尝试用 `rg` 统计 hard 命中，环境**无 rg**（`CommandNotFoundException`），脚本 fallback 打印出假的「0」。**该 0 已作废**，不作为任何证据；随后改用 `grep` 工具 + 自写 Python 正则（`indep_probes.py`）重算，得到 hard=0（这才是有效证据），并以 `soft_total=75` 与原件独立吻合作为器械正确性交叉校验。
- **结论证据完整性**：H1–H10 每条均有可复算证据（文件/命令/自算数字/构造反例）。**无结论缺证据**（无因缺证而降级 UNDETERMINED）。唯一「未判定」项 = §3 列出的三条边界（G-D 断言强度 / H6 全模块语义 / H9 全树哈希），已在正文显式标注为未判定，未偷换为通过。
- **红先证**：H1/H3/H4/H5 均做了「反事实/变异必红」的构造（fencing-null、真 gap、回退、缺 id、逐字段扰动、结构变异），确认判据**非恒真**后才判绿。
- **adapter 九件套**：5 个复跑 case + 1 探针，`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans` **全部齐备**（脚本枚举 missing=(none)）；orphans 全 0；退出码全 0。
- 证据落点：`test_reports/f701a/bp/verify_harness/`（`indep_probes_result.json`、`indep_probes.py`、`BP2_*_result.json`、`evidence/<CASE>/<CASE>/*`）。

---

## 5. 总评

**可采信**（H1–H10 全部 SUPPORTED；附 2 条口径/范围修正建议：H5「seq 空洞」措辞、H6 扫描范围明示；3 条已显式标未判定的边界见 §3）。harness 绿仅代表「给定样本形状合规」，与 README/GATES 自述一致，**未越界声称运行期兼容不破**。
