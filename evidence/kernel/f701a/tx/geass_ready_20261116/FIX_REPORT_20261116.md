# V2-R 修订轮报告（F-1…F-12 逐条处置）

- 角色：**V2 Geass 就绪包修订叶**（只读 + 包内文档）
- 上报：**F701-a-PL**
- 日期：**2026-11-16**（本轮执行时点见 `verification_rerun_20261116/rerun_commands.out.txt` 首行）
- 技能（每节点显式召回）：`G0-zero-mask-meta-discipline-ritual`（leaf ref：`references/leaf.md`）+ `popper-sword`（coding 域 → `popper-sword-coding`：本案对端 = **确定性机制**——校验器/校验脚本/哈希器械；判据走「器械自检 + 红先证」，不自我闭合）
- 写面：`test_reports/f701a/tx/geass_ready_20261116/**` + `V2_LANDING_PACKAGE` 的**期望值/步骤文档**
- **边界声明**：public 零写入；payload 零改动；草案 schema 与 payload 语义零改动；未调 `governance_submit` / 未拉起 Geass；未起 dev；R14 未跑。

---

## 一、F-1…F-12 逐条处置

| # | 处置 | 改哪里（精确落点） | 证据（可复算） |
|---|---|---|---|
| **F-1** | **已修**：落盘后 `total` 期望 `13` → **`12`** | `V2_LANDING_PACKAGE/VALIDATION_COMMANDS.md §2`；`LANDING_STEPS.md §5`；`GEASS_READY.md §5 步骤5`（原注释已改口径） | 代码侧：`verify_package.py:59-73` 的 `check_landed()` = 10 files + `pyi_version` + `root_changelog` = **12 行**。实测：`python ...\verify_package.py --landed` → `{"mode":"landed","total":12,"failed":12,"verdict":"FAIL"}`（`failed=12` 因未落盘，属预期）；原文见 `verification_rerun_20261116/rerun_commands.out.txt` C2 |
| **F-2** | **已修**：§3.2 期望文本改为实际消息 `causation_id: '' should be non-empty`（±`minLength` 字样删除），保留 `ok=false` + `causation_id` + `rc=1` 判据 | `VALIDATION_COMMANDS.md §3.2`；`GEASS_READY.md §6 V3 3.2` | 实测（草案 schema + `--schema-dir`）：`{"ok": false, "errors": ["causation_id: '' should be non-empty"], ...}`，`rc=1`；`rerun_commands.out.txt` C3.2 |
| **F-3** | **已修**：§3 标题「三种调用方式」→「**四种**」；§3.4 补 `Remove-Item Env:\EUREKA_TERMINAL_SCHEMA_DIR` + 复原断言 | `VALIDATION_COMMANDS.md §3` 标题、§3.4 | 实测 C3.4：`ok=true`、`rc=0`，随后 `env_cleared=True` |
| **F-4** | **已修**：`LANDING_STEPS §1` 由「pre_snapshot」扩为「pre_snapshot + **字节备份**」（`New-Item` + `Copy-Item` ×2 + `Get-FileHash` ×2）；`§6.2/6.3` 改为**按字节备份 `Copy-Item` 还原**（原「按 pre_snapshot 还原」不可执行）；`§7` 表述同步 | `LANDING_STEPS.md §1/§6/§7`；`GEASS_READY.md §5 步骤0`、`§7 回滚`（原已含字节备份，本轮统一口径） | `snapshot.py:25-37` 只写 `sha256/size/lines`（读码证据）；`snapshot.py` **未改**。回滚命令与 `§1` 备份路径同名对应（`pre_landing_bytes/U0_kernel_adapter.2.0.0.pyi` / `CHANGELOG.root.md`） |
| **F-5** | **已修**：`LANDING_STEPS §4`「插到**顶部**」→「文件头部区块之后、**首个 `## ` 条目之前**」并注明破坏文档头的原因 | `LANDING_STEPS.md §4` | 目标结构：第 1 行标题 / 第 3 行说明块 / 首个 `## ` 在第 5 行（与 `GEASS_READY.md §5 步骤4` 一致） |
| **F-6** | **不适用（需人类裁决，文档不代裁）**；已把风险**显式前移到执行手册前提段**：`-02` 只载 E-9、10+2 范围来自 `-01`、须人类裁定「`-02` 替换 `-01`」、回滚以 MANIFEST **10 项**为准 | `LANDING_STEPS.md` 顶部前提段 | 治理只读复核（本轮）：`-02`/`-01` 均 `status=awaiting_human`；`-02.content_hash=75469517…06c26`、`-01.content_hash=8692cd97…e2dbd`（见 `GOVERNANCE_STATUS.json` 与本轮只读查询） |
| **F-7** | **不适用（payload 不可改）**：`-02` payload 的 `contract.semver` 未写 pyi 版本；落盘以 `S0601_CHECKLIST`/`MANIFEST` 的 `2.0.0→2.1.0 (MINOR)` 为准 | 原登记保留于 `CONSISTENCY_RECHECK §二`；`GEASS_READY.md §② 2.2 A1` 已写版本 | `MANIFEST.json:101-108` `append[0].version = "2.0.0 -> 2.1.0 (MINOR)"` |
| **F-8** | **不适用（状态项，非缺陷）**：清单未勾选项须由 Geass 落盘时逐项勾选并留图；本叶不得代勾 | `S0601_CHECKLIST.md`、`GEASS_READY.md §④` | 清单 A/B/E 段仍有未勾项（原文保留） |
| **F-9** | **已修**：§5 计数正则由裸 `def (…|…)` 收紧为 `^async def (…)\(` 且要求 `@version` 计数 = 1；`PYI_APPENDIX §四` 同步；给出**实测计数**与**红先证** | `VALIDATION_COMMANDS.md §5`；`append/PYI_APPENDIX.md §四`；`GEASS_READY.md §6 V5`（原已用锚定式，本轮补器械自检） | 器械：`verification_rerun_20261116/regex_selftest.py` → `regex_selftest.out.txt`：构造件 **GREEN 新=4**；反事实 **RED 新=3 / 旧=4**（证明新判据非恒真、旧判据确会多计）；**真实 pyi（落盘前 2.0.0）新=0、旧=0、`^# @version`=1**，`lines=311` |
| **F-10** | **已修（判据层；未改脚本）**：`verify_package.py` 的 `"# @version 2.1.0" in text` 为**弱判据**（旧行残留 + 新行并存仍通过）→ 文档强制**与 §5 `Count=1` 联合判定**；脚本不在本叶写面故不改 | `VALIDATION_COMMANDS.md §5`（F-10 约束段）、`GEASS_READY.md §6 V5` | 读码：`verify_package.py:66-68` 子串判定（file:line 证据） |
| **F-11** | **已修**：`LANDING_STEPS §3` 由两行散文改为**组装表 3.1–3.7**（含 `interrupt_session` docstring 补句 3.7、`fetch_terminal` 返回类型覆盖 3.4、4 个 §五独有类型 3.2）；`PYI_APPENDIX §一`「差异仅两处」→**三处** + 四类型提示；`§四` 增类型计数断言 | `LANDING_STEPS.md §3`；`append/PYI_APPENDIX.md §一/§四`；`GEASS_READY.md §5 步骤3`（3.7 括注已更新为「原漏列，V2-R 已补」） | `pyi_diff_proposal.md:214,219-278`（§三 D3 约定 + §五 四类型 + `fetch_terminal -> Optional[TerminalView]`）；`PYI_APPENDIX.md:10-13`（原文「仅两处」） |
| **F-12** | **不适用（写面外）**：`v2_landing_precheck_20261116/REPORT.md:25` 的 `validate_contract.py` 旧哈希已过期（`95db8a9c…`/9072 B → `bc074033…`/11163 B）；该目录不属本叶写面。权威口径已在就绪包内两处登记 | `GEASS_READY.md §3` 哈希变化注、`CONSISTENCY_RECHECK §五 F-12`（原文保留） | `MANIFEST.json:83-90` = `bc074033…` / 11163；本包 10/10 逐项重算一致 |

**汇总**：已修 **8**（F-1/2/3/4/5/9/10/11）；不适用 **4**（F-6 需人类裁决、F-7 payload 不可改、F-8 状态项、F-12 写面外）；**观测受限 1 项（沿用原登记）**：`public/**` 的目录枚举/批量直读被权限规则 DENY，本叶**不产出** public 全量字节级 sha256 —— 以 `verify_package.py --landed` 的 12 项缺项 + 单点 `--pyi` 统计作为「未落盘 / pyi 未改版 / 根 CHANGELOG 未改」的**第二证据源**，不判产品红/绿（D-T2）。

---

## 二、复跑关键验证命令（实测输出，与期望一致）

原文：`verification_rerun_20261116/rerun_commands.out.txt`

| 命令 | 实测 | 与期望 |
|---|---|---|
| V1 契约套件（F40 适配器，`--case-id TX1-E9-FINAL-R2`） | `status=PASS`，`rc=0`，`counts={'PASS':1,...}`，`total_wall=0.548s` | ✅（独立证据目录 `runs/TX1-E9-FINAL-R2/**`） |
| V1 判据明细 | `red_green.json`：`red.hit=17/17 passed=true`；`green.passed_count=22/22`；`non_tautological=true`；`verdict=PASS`；`oracle_hash=sha256:2a888e56…` | ✅ 与文档「RED 17/17 + GREEN 22/22」一致 |
| V2 `verify_package.py --landed` | `{"mode":"landed","total":12,"failed":12,"verdict":"FAIL"}` | ✅ `total=12`（F-1 改正）；`failed=12` = 未落盘，预期 |
| V3.1 null 因果 | `ok=true, errors=[]`，`rc=0` | ✅ |
| V3.2 空串必拒 | `ok=false, errors=["causation_id: '' should be non-empty"]`，`rc=1` | ✅（F-2 改正后一致） |
| V3.3 显式 `--schema-dir` | `ok=true`，`rc=0` | ✅ |
| V3.4 环境变量 | `ok=true`，`rc=0`；`env_cleared=True` | ✅（F-3 补复原） |
| V4 schema meta | `meta ok: 7/7`，`rc=0` | ✅ |
| V5 pyi 断言（落盘前） | `^async def …(` = 0；旧裸 `def …` = 0；`^# @version` = 1；`lines=311` | ✅ 落盘前 0 命中为预期；落盘后应为 4 / 1（器械已证可判 4） |
| V6 G-5 门 | `{"verdict":"PASS","total":25,"failed":0,...}`，`rc=0` | ✅ |
| 包自检（默认模式） | `{"mode":"package","total":14,"failed":0,"verdict":"PASS"}`，`rc=0` | ✅ |

**器械自检（观测动作确实发生）**：C1–C7 每条均有 `rc=` 行 + 原文；V1 有适配器 9 件套 + `adapter.log`（`run_id=20261116T012502Z_23432`）；V5 有构造件 GREEN/RED 两样本（无 `--pyi` 也能复算判据区分力）。**未出现「0 命中即报缺陷」类误判**——落盘前 0 命中按「未落盘」解释，不判产品红。

**收尾复核（C8，文档改完后复跑）**：`selfcheck_hash` `mismatch=0 / two_run_identical=true`；`verify_package`（package）`total=14, failed=0, PASS`；`v2_landing_check` `total=25, failed=0, PASS`；`verify_package --landed` 首行 `total=12`（`failed=12` = 未落盘）。原文见 `rerun_commands.out.txt` C8。

---

## 三、哈希 / 一致性重算

- `selfcheck_hash.py`（两跑，每跑独立重算 10 个包内文件 sha256 + size，并核对 2 个 append 源文档存在）：
  `{"two_run_identical": true, "mismatch_run1": 0, "mismatch_run2": 0, "listed_files": 10, "listed_append": 2, "append_sources_all_exist": true, "verdict": "PASS"}`
- **mismatch = 0**（10/10 逐项 sha256 + size 一致）；`hash_recheck_run1.json` / `hash_recheck_run2.json` 已按本轮刷新。
- 本轮编辑的文档（`VALIDATION_COMMANDS.md` / `LANDING_STEPS.md` / `append/PYI_APPENDIX.md` / 就绪包内 md）**不在 MANIFEST `files[]` 哈希清单内**（清单只登记 10 个落盘目标），故编辑不改变 mismatch 口径；`append` 文档仅做**存在性**校验（与 `verify_package.py` 同口径），仍 `all exist = true`。
- `MANIFEST.json` 未改：`content_hash = 7546951777ca0a18d5c2992a5ced869f1673bdff34917a3897a563330e406c26`，与治理侧 `-02.content_hash` **一致**（本轮只读查询复核）。

---

## 四、`GEASS_READY.md` 章节完整性（①–⑧）

| 段 | 标题 | 状态 |
|---|---|---|
| ① | 治理状态（只读查询，未提交） | ✅ 完整（含 `-02`/`-01` 双 `awaiting_human` 与 content_hash 对照） |
| ② | 落盘目标逐文件（10 新 + 2 append） | ✅ 完整（2.1 十行表 + 2.2 A1/A2） |
| ③ | 每文件 sha256（MANIFEST 登记值 + 独立重算） | ✅ 完整（10 行 + mismatch=0 + 哈希变化留痕） |
| ④ | 执行前置 P1–P9 | ✅ 完整（P5 已标「字节备份」；P1/P2 为硬阻塞） |
| ⑤ | 执行步骤 0–6 | ✅ 完整（步骤 0 含字节备份；步骤 3 组装表 3.1–3.7；步骤 5 期望 12） |
| ⑥ | 落盘后验证 V1–V6 | ✅ 完整（V2=12、V3.2 实际文本、V5 锚定+联合判定） |
| ⑦ | 回滚（只碰本批文件） | ✅ 完整（7.1 删 10 + 7.2/7.3 字节备份还原 + 7.4 断言 + 降级路径标注） |
| ⑧ | 禁止项 1–10 | ✅ 完整（含第 9 条「禁止把 total 写成 13」） |

`GEASS_READY.md` 顶部另加 **V2-R 修订轮**一行（指向本报告与复跑证据），不改原有 ①–⑧ 结构与编号。

---

## 五、task_id 链（逐字）

```yaml
链式登记:
  本叶（V2 Geass 就绪包修订叶）:
    description: "V2 Geass 就绪包修订（F-1..F-12）"
    subagent_type: "未知（本叶不可见拉起参数；由拉起方 F701-a-PL 按其拉起记录填写，不得自造）"
    actual_agent_id: "当前不可判定 —— 本叶运行上下文中无可读的 task 工具返回；须由拉起方 F701-a-PL 从 task 工具结果逐字捕获"
    source: "拉起方 task 工具返回结果的 task_id 字段（本叶不可见，不得自造）"
    purpose: "修文档/期望值（F-1..F-12），复跑关键校验，回 PL"
    second_location: "test_reports/f701a/tx/geass_ready_20261116/FIX_REPORT_20261116.md（本文件）+ CONSISTENCY_RECHECK.md §七"
    status: "仅记录不续接（无下级 subagent 拉起）"
  下级: "无（本轮未拉起任何子代理/子会话）"
```

> 说明：本叶**未**拉起任何 `task`，故链上只有本节点；`actual_agent_id` 记「当前不可判定」而非猜测值。

---

## 六、三值状态

| 对象 | 三值 |
|---|---|
| **Geass 就绪包（V2-R 后）** | **就绪（待人类 / Geass）** |
| **V2（`-02`）** | **`awaiting_human`**（未批准、未落盘；`-01` 同） |
| F701-a 任务 | **未闭合**（本叶只做就绪包修订） |
| R14 | **未跑** |

---

## 七、明确声明（边界）

1. **public 零写入**：本轮**无任何** `write`/`edit` 指向 `public/**`；`bash` 对 `public/**` 的**目录枚举/批量直读**被权限规则 DENY（`Get-ChildItem -Recurse public` 实测被拦），仅保留单点只读（`verify_package.py --landed`、`regex_selftest.py --pyi <单文件>`）。第二证据源：`--landed` 12 项全 `hash mismatch/missing`，其中 `landed:pyi_version` 失败 ⇒ `# @version 2.1.0` **不在** pyi 中（仍 2.0.0）；`landed:root_changelog` 失败 ⇒ 根 CHANGELOG 无 `2026-11-16` + `schema/terminal/` ⇒ **未落盘、未改版**。
2. **未调 Geass**：未调用 `governance_submit`；仅两次只读 `governance_query`。
3. **F701-a 未闭合**：本叶不宣称任务闭合、不发起 GN-004、不写 current-note/主锚。
4. **R14 未跑**。
5. 未改草案 schema / payload / `MANIFEST.json` / 校验脚本语义；未起 dev/核/桥。
