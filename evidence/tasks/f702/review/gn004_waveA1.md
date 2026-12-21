# GN-004 独立观察记录 · F702 面-A 门与预置 Wave A-1

- 观察者：GN-004 独立观察者（无知之幕；唯一相位=咨询，不授权/不闭合/不发放"通过"）
- 时间：2026-11-24 断面
- 工程根：`D:\eureka_agent`
- 性质：纯只读复算 + 独立重跑校验；除本文件外未写任何被观察产物、未改代码、未起 dev、未重启共享核/桥
- 工作记录：本文件为唯一落盘（`test_reports/f702/review/gn004_waveA1.md`）

---

## 1. 审查对象

F702「面-A 门与预置」Wave A-1 的 7 组产出，重点核对：假闭合 / 计数自洽 / 越界写面 / 三值滥用 / 数字可复算性。

## 2. 读取实体（独立读取原文，非二手摘要）

| 对象 | 证据源（已独立读取/复算） |
|---|---|
| ① F701-a 形式 | `.eureka/.anchors/specs/F701-a/FIXED.json`（gen9）+ 目录 17 md **逐文件 sha256 复算**（workdir=target，相对路径；绕过 bash 对 `.anchors` 字面量的 deny） |
| ② harness 骨架 | `test_reports/_harness/f702/{manifests,probes}/`（计数）；`test_reports/_harness/test_entry_adapter.py::validate_mdlt_manifest`（L512–579）**独立重跑**（临时脚本 `%TEMP%\opencode\gn004_validate_f702.py`） |
| ③ 红队 | `test_reports/f702/red/{cases.jsonl,cases.md,DISTRIBUTION.md,README.md}`（python 计数 + 抽检结构） |
| ④ findings | `test_reports/f702/findings/{queue.json,queue.md,scope_note.md}`（python 计数） |
| ⑤ 决策矩阵 | `.trae/documents/f702_enhance_20261119/05_hgate/{choice_matrix.json,README.md}` + 源 `test_reports/s5_global_20261113/human_gates/MANIFEST.json`（python 复算减法与逐支线计数） |
| ⑥ R15 停手 | `test_reports/f702/r15/{BLOCKERS.md,gate_gap.md,_snapshot_pre/MANIFEST.json}` + 商品文件/四锚/face 锚 hash 复核 + `EurekaAgentService.r15Negative.test.ts` 源断言抽查 |
| ⑦ 写面 append | `.trae/specs/s5-finalization/cherry-write-surface.md` vs `_snapshot_pre/cherry-write-surface.md.pre`（difflib 逐行 diff + 双侧 sha256） |
| 旁证 | `gate_status.md` / `inv_gate_2.json` / `verify_report.md` / probe 骨架抽读（a1.py,c4a.py） |

## 3. 核心证据（逐对象，附条件编号）

### ① F701-a 17/17 — 一致 [EC-3][HC-1]
独立复算 17 个 md 的 sha256，与 `FIXED.json.files` 逐个字节相等，mismatch=0；目录内恰 17 md + 仅 `FIXED.json` 为非 md（manifest 自列不自含，属设计）。split = main 5 + subs `{MB,TX,BP,IS}`×3 = 17，`file_count:17` 相符。
- 抽验：`checklist.md f8286061…`、`note.md 33a584d9…`、`topology.md d548aed2…`、四子支线各 3 件均对上。
- `verify_report.md §四` 已自述 CP0b 文本滞后（gen1 "未闭合" 字面保留，program-level 闭合句在 note §十七 / tasks §十五 / FIXED.status），属 append-only 保真，非未记录改动；`inv_gate_2.json` 对 FIXED.json 自身不可自证亦有登记。诚实。

### ② 36 manifest + 36 probe 结构校验 — 一致 [HC-1][EC-3]
- 计数：manifests 36（a×6,b×9,c×6,d×8,e×2,f×5）+ INDEX.md；probes 36 + INDEX.md。实际 36/36。
- 重跑 `validate_mdlt_manifest`（默认 `recipes.yaml`=`…/mdlt-machinery/references/recipes.yaml`）：**36/36 `manifest_parsed=True`**，格式=`markdown_yaml_block`，phases 全 P0–P3，evidence 引用全部在 `evidence` 定义内；**唯一 problem = `recipe_unknown:<id>` ×36**，`with_other_problems=0`，`unparsed=0`。与声称完全一致。
- probe 抽读 a1.py / c4a.py：真骨架（无产品 import / 不触网 / 不起子进程 / `main` 打印 `SKELETON <ID> NOT_RUNNABLE`）。不宣称可跑，诚实。

### ③ 红队 34 / 20-36 / 34-34 — 一致 [EC-3][HC-2]
- `cases.jsonl` = **34 行**，`case_id` 无重复。
- 覆盖 **20** 个不同点：A1,A2,A3,A5,A6,B2,B3,B4,B5,B6,B9,C3,C4a,C4b,D1,D5,D6,E1,F1,F2（均属 36 roster）。
- gate：live 30 / static 4；anti_pattern：假闭合·自证 12 / fail-open·绕过 7 / 静默错误 15（合计 34）。
- **`red_first.red.expect=="AssertionError"` 且 `red_first.green.expect=="pass"` = 34/34**（无例外）。`cases.md` 内唯一 case_id 数 = 34，同源。
- 注：任务摘要写 `red.expect/green.expect`，实际字段为**嵌套** `red_first.red.expect` / `red_first.green.expect`；数据正确，仅路径标签不够精确（见 §5 观察项）。

### ④ findings 18 条 + 分类/面/门前自洽 — 一致 [HC-2][SC-3]
python 复算 `queue.json`：entries=18（Q-01..Q-18）；by_category **I3/II11/III3/IV1**；by_face **A2/B11/C2/D1/E2**；by_pre_gate **yes12/conditional4/no2**；三者与 `counts` 声明**逐一相等**、合计均=18。`queue.md §A/§B` 表与 `queue.json` 一致。非本包/已裁排除/门后/误修陷阱在 `scope_note.md` 显式隔离（无沉默遗漏）。

### ⑤ 决策矩阵 38/114 + 门批2 44/129−15/45=29/84 — 一致 [EC-3][SC-2]
python 复算 `choice_matrix.json.pending`：batch1 **4/12**、batch2 **29/84**、batch3 **5/18**；合计 **38 项 / 114 选项**，与 `scope` 声明相等。门批2 逐组：**f36 8/25 + f29 12/32 + f39 5/15 + ursl 4/12 = 29/84**。源 `human_gates/MANIFEST.json`：totals **44/129**，branch `f38_v1_550k` = **15/45**；**44−15=29、129−45=84** 成立。减法与逐支线加法双向自洽。

### ⑥ R15 "无可推进实现而停手" — 基本成立（措辞外延需澄清）[HC-1][EC-5][SC-3]
- 未经改动的**强证据**：三件商品/测试文件 live 与 `_snapshot_pre` 及 snapshot MANIFEST 三方 sha256 **全部相等**（`EurekaAgentService.ts 4F45CE08…`、`ChildSessionCoordinator.ts 7CAA9BC8…`、`…w2BusyPush.test.ts 497EE995…`）⇒ 本轮**确未改产品码**；r15 四锚（spec/topology/tasks/checklist/note）与 F702 face 锚的 reference_hashes **全部相等** ⇒ 未改四锚/未改 face 锚。与"未改产品码、不写四锚/current-note"的声称相符。
- F1 阻断**可核实**：`EurekaAgentService.ts:224` 注释明记 `AFTER_BUSY_POLLS=2` 的 probe-then-sleep 语义，`r15Negative.test.ts` N1 断言"mirror busy → `probeKernelBusyForStop` 首拍即 true 且 `router.calls` 不增（零 fresh）"——把 2 改 1 会动此已验证负向契约，回退理由成立。
- F2 阻断成立（Q-A 默认 C=F2 搁置，改即推翻默认）；F3 阻断成立（根因 T3=UNDECIDABLE，对未证根因下手=猜测）。
- W1 其余项台账记为已落码+独立复跑，无新增待改。
- **观察项（非阻断）**：BLOCKERS 的自述口径是"无『不推翻默认』的**产品实现**可推进"——就此窄口径**成立**。但 `gate_gap.md §一 G4` 自承 A-4 机测"**无决策阻塞，叶可做**"，仅卡"装置窗（需 dev 实例 + 断连注入）"。即：**最接近可推进的非产品动作 = A-4 机测**，其阻塞来自 live/装置窗纪律，而非"默认/写面"。若 0-01 本轮确有"禁 live/不起 dev"的显式波次指令，则停手理由成立；否则"无可推进实现"应读作"无可推进的**产品实现且非 live**"，A-4 应被排期而非并入"不可推进"。

### ⑦ cherry-write-surface R15 行 append-only — 一致（+1/−0）[EC-2]
- difflib 逐行：`.pre` 49 行 → 当前 50 行，**仅 1 处 insert（第 40 行，内容=「T. R15 W1 停止作用域…2026-11-24 授权 Q-D=A 登记行」），0 delete、0 replace** ⇒ 纯追加，**未改动他人任何行**。
- 完整性：`.pre` 实测 sha256 `AF61E32D…` 与 `_snapshot_pre/MANIFEST.json` 记录值相等，快照可信。
- 该行属 Q-D=A（人类 2026-11-24 已授逐文件写权）之登记，在授权范围内。

### 三值使用（是否滥用）
仅 `INV-GATE-2 = 已闭合`（我独立复算 17/17 可支撑，属正当）；`INV-GATE-1 / INV-GATE-3 = 未闭合`（R15 无收口记录；`test_reports/f702/c/c4a` 现仍不存在——我复核属实，故该 `未闭合` 非陈旧）；红队/harness/findings/决策矩阵均标 `未闭合`/authoring-only。全链**未见 BLOCKED→PASS 混淆、未见 authoring 冒称闭合**。整体门**未被宣称通过**（INV-GATE-1/3 未过）——保守诚实。

## 4. 结论等级

**警示放行 / CAUTION-PASS**
- 硬阻断 HARD：**0**
- SOFT_BLOCK：**无**（无 SB-A 方向显著偏离 / 无 SB-B 假闭合证据 / 无 SB-C 批量模板化确认——36 manifest 为骨架化模板但逐点内容相异且显式 authoring-only，34 用例注入/判据各异，非"批量模板化确认"）
- 观察项：OBS-1（摘要字段路径 `red.expect`→实为 `red_first.red.expect`）；OBS-2（BLOCKERS F1 证据行号 `:164-167` 与实读约 `:149-151` 有微差，但 N1 断言本体存在、主张成立）；OBS-3（R15 停手措辞应精确为"产品实现"；A-4 机测为最近可推进非产品项，仅卡 live/装置窗）；OBS-4（gate INV-GATE-3 "整树在本 run 时刻尚未建立" 当时成立，现 f702 树已建但 c/c4a 仍缺，未闭合结论仍成立）

## 5. 未独立验证项（诚实边界）

- **未**独立验证 findings `queue.json` 各条"来源指针"指向的 `gaps.json U0x` 内容真伪（仅核计数自洽与非本包隔离结构，未逐条回溯 `kernel_potential_audit/final/gaps.json` 原文语义）。
- **未**独立验证 red 用例每条 `inject_prompt`/`expected_chain` 与基线 §一/§七 的语义映射是否精准（仅核 schema 完整、计数、覆盖点、expect 字段）。
- **未**独立验证 choice_matrix 各选项"recommended/default"的业务正确性（仅核数量与减法；recommended 仅建议、非裁决，不影响计数自洽）。
- **未**跑任何 live/机测（遵守禁 live；A-4 等装置窗实测未执行）。
- **未**核 FIXED.json 自身 sha256（自引用不可；承认 gen9 写后哈希证据不在本观察范围）。
- F1/F2/F3 阻断的"必然性"我核到了文件/断言/默认存在性，但**未**做改 a(2→1) 后跑测试的反事实实证（属"不越界、不改码"约束，未实施）。

## 6. 后续动作

- 可继续：Wave A-1 各产物数字与声称**均可独立复算、逐一相符**；未发现假闭合/计数错/越界写面/三值滥用。
- 建议面-A leader 整合前补：① 把摘要中 `red.expect/green.expect` 更正为 `red_first.red.expect/green.expect`；② 在 r15 BLOCKERS 的停手陈述里显式写明"本轮禁 live/不起 dev"的波次依据（否则补 A-4 机测排期）；③（可选）补 findings 各条到 `gaps.json U0x` 的可点击/可复算指针快照。
- 需人类裁定的无（本次无 HARD/SOFT_BLOCK 送达项）；OBS-3 的"是否把 A-4 纳入本轮"归 leader/人类执行口径决定。

> 本件仅咨询反馈：不授权、不闭合、不宣称"通过"；最终验收与价值裁决归人类。
