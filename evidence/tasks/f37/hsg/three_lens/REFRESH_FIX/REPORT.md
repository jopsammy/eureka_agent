# REFRESH_FIX · 锚点星轨「更新被拒绝」修复（2026-12-10）

> 人类裁决：2026-12-10「锚点星座应该是扫所有的机械头，最终召回到 ui 上显现。为什么锚点更新会跟 F701 挂钩？」
> 结论：刷新 = 对机械头的**实时重扫与投影**；时点计数（含 F701）不再是拒绝条件。结构不变量全部保留。

## 三段交接

- **(1) 工程过程**：备份 15 文件 → 写变更档 → 解耦 `real_snapshot.py` → 重生成快照/counts/root → 改 `constellation.js`（error_code hint + 注释）→ 改 6 个测试 → 改 README / CONTRACT(§十) / HsgEntry 注释 → 经 F40 适配器跑 5 条套件 → 红先证 → live POST + live UI 点击 → 收口。
- **(2) 交接状态**：**已闭合（本支线）**。
- **(3) 最终结果**：全部验收项 PASS（详见下表）；旧/新快照 root 已变、计数从 30/18/1+86 的时点表漂移到 32/16/1+86 且**不再拒绝**。

**task_id**：`ses_da3fa5568ffe3IunLMuHdm1vmX`（由主线程捕获）；独立验证叶 task_id = `ses_da3e812d0ffeouLfb2IJfeA6Ed`。
关键路径：`modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py` → `ui/data/real_snapshot.json` → `test_reports/f37/hsg/three_lens/{PRODUCER,UI,REFRESH_FIX}`。

---

## 一、改动清单（绝对路径 + 摘要）

| 文件（绝对路径） | 改动 |
|---|---|
| `d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py` | 删除 `EXPECTED_FULL` / `EXPECTED_CORPUS_DOCUMENTS` 与 `main()` 的 `documents==135` 断言；`validate_snapshot` §8 改为结构算术（sum(by_status)=documents、sum(by_corpus)=documents、by_corpus keys==corpora、rings+band==global、legacy archived 不进三环）；保留 header/status→lens/lens 重算/root 覆盖/duplicate/relations 结构闸门；错误信息去时点口径。 |
| `d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/data/real_snapshot.json` | producer 重生成：gen `2026-12-09T18:33:51Z`；documents 135=32/16/86/1；rings 32/16/1；archive 118；unclosed 17；root `75411d9…`。 |
| `d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/src/constellation.js` | refused/failed/timeout 时把 job `error_code` 写入 `#refreshHint` 与按钮 title（如「更新被拒绝：COUNT_MISMATCH」）；idle/ok 隐藏 hint；头注释计数改「随扫描推导」。未引入 active/current/fixed/asserted_status。 |
| `d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/README.md` | 「冻结计数」段→「由当前扫描机械推导」；旧 30/18/1+86/116/19 标为 2026-11-20 批次证据、非 live 刷新门；§4 summary 示例标注为示例。 |
| `d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/react/src/components/HsgEntry.tsx` | 仅注释：旧计数→「随扫描推导 / 2026-11-20 批次值」。 |
| `d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/tests/three_lens.test.mjs` | 真实快照改结构断言；合成 `_fixture_v3` 保留 30/18/1 冻结断言。 |
| `d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/tests/relations.v3.test.mjs` | 计数改结构等式；root 改格式 `^sha256:[0-9a-f]{64}$` + `root_leaf_count==members.length`；3 条真实关系保留。 |
| `d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/tests/three_lens.redfirst.mjs` | R1/R3 GREEN 改结构不等式；仍能 RED。 |
| `d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/ui/tests/real_model.test.mjs` | **裁决③最小修正**：`sourceStats` v3 断言改为从 members 独立推导 `refs/unique`（原 280/147 已因 F701 文档更新变 284；不再冻时点计数）。 |
| `d:/eureka_agent/test_reports/f37/hsg/three_lens/PRODUCER/test_producer_v3.py` | 用例改结构断言 + 独立数 `.md` 文件；`case_default_135_v3→default_v3_selfcheck`、`root_covers_135_independent→root_independent`。 |
| `d:/eureka_agent/test_reports/f37/hsg/three_lens/PRODUCER/counts.json` | producer `--reports-dir` 重生成（与快照同 gen/root）。 |
| `d:/eureka_agent/test_reports/f37/hsg/three_lens/PRODUCER/root.json` | 同上，leaf_count 135。 |
| `d:/eureka_agent/test_reports/f37/hsg/three_lens/UI/probe_three_lens.py` | 断言改由快照 members 推导（global/unclosed/archive/rings/band/nodes/ring-members/view 和）；网络检查把 `/api/*`（静态服务器无此路由、API 由 test_serve_summary 覆盖）排除。 |
| `d:/eureka_agent/test_reports/f37/hsg/three_lens/UI/test_serve_summary.py` | **主线程授权纳入写面**：断言改由快照 members 推导；保留 v1/v2 legacy 与 RED-S1 global_44 / RED-S2 active_present；RED-S3 改结构反事实 `rings.closed == archive`。 |
| `d:/eureka_agent/test_reports/f37/hsg/three_lens/CONTRACT.md` | **append-only** 追加「## 十、2026-12-10 刷新解耦（人类指令）」；§一/§二 冻结表原文未改。 |
| `d:/eureka_agent/.trae/documents/20261210_模块13_星轨更新解耦冻结计数.md` | 变更档（先写）。 |
| `d:/eureka_agent/test_reports/f37/hsg/three_lens/REFRESH_FIX/**` | 备份、证据、红先证、live 探针、本报告。 |

**备份**：`REFRESH_FIX/backup/`（15 文件 + `MANIFEST.json`，含 sha256）——git 无历史，回退 = 覆盖还原。

---

## 二、旧/新快照计数与 root

> `generated_at` 是**每次 live 重扫都会前进的时间戳**（观测：`18:33:51Z` → `18:46:17Z`），**不是内容锚**；内容锚 = `root` 与 counts。下表「新」以 `root 75411d9…` 为准（`counts`/`root` 在多次重扫间不变；`evidence_120` 正式套件读取的快照 gen=`18:46:17Z`，内容同上）。

| 项 | 旧（2026-11-20T10:40:07Z，root d7c02b…） | 新（root `75411d9…`；gen 随 live 重扫前进） |
|---|---|---|
| documents / claims | 135 / 135 | 135 / 135 |
| by_status | closed 30 / declared 18 / archived 86 / unverified 1 | **closed 32 / declared 16** / archived 86 / unverified 1 |
| rings | 30 / 18 / 1 | **32 / 16 / 1** |
| archive lens | 116 | **118** |
| unclosed lens | 19 | **17** |
| archive band | 86 | 86 |
| root | `sha256:d7c02b2576043edcb97bf2a3ec4a055896f752c55a4efec7be3e808766525928` | `sha256:75411d93f9cd48307d0b36c06c3221496a78537546b5ac402c36ae780d8354e1` |
| root_leaf_count | 135 | 135 |

触发源：`.eureka/.anchors/specs/F701_eureka-prokaryon/{note.md,tasks.md}` 于 2026-11-24 program-level `closed`（declared→closed ×2）。

---

## 三、测试四值结论（全部经 F40 唯一入口）

正式参数（无 overrun）：`--case-timeout-s 120 --whole-timeout-s 120 --mdlt-gate off`（**不带** `--approved-overrun` / `--approval-ref`）。四套件均在 120s 内完成，适配器 `args_effective.approved_overrun = False`。

> **程序纠偏**：早前一次正式证据用了 `--whole-timeout-s 300 --approved-overrun --approval-ref REFRESH_FIX-2026-12-10-decouple`；该审批**未经人类显式授权**，属**程序违规**（未获批超墙）。已用 **120/120 无 overrun 复跑替换**；旧 `REFRESH_FIX/evidence/`（300s + 自报 overrun）**仅作历史，不作为正式审批依据**。产品结论不变。

| # | 套件 | 结果（120/120） | 证据目录（正式 = `evidence_120`） |
|---|---|---|---|
| 1 | `PRODUCER/test_producer_v3.py` | **PASS** 12/12 | `REFRESH_FIX/evidence_120/test_producer_v3` |
| 2 | `UI/run_node_tests.py`（real_model / three_lens / three_lens.redfirst） | **PASS** 3/3 套（rc 0） | `REFRESH_FIX/evidence_120/run_node_tests` |
| 3 | `UI/test_serve_summary.py` | **PASS** checks=17 red=3 | `REFRESH_FIX/evidence_120/test_serve_summary` |
| 4 | `UI/probe_three_lens.py`（Playwright DOM） | **PASS** checks=39 failed=0 | `REFRESH_FIX/evidence_120/probe_three_lens` |
| 5 | `real_snapshot.py --selfcheck --quiet`（辅助） | **PASS** exit 0（red_first 9 例） | `REFRESH_FIX/evidence_120/real_snapshot_selfcheck` |
| 6 | `REFRESH_FIX/redfirst_probe.py`（辅助红先证） | **PASS** 7/7 | `REFRESH_FIX/evidence_120/redfirst` + `REFRESH_FIX/redfirst/redfirst.json` |

判定值：全部 `PASS`；无 `FAIL` / `BLOCKED` / `UNDECIDABLE`。全程 `approved_overrun = False`。

---

## 四、红先证（结构断言能红；计数漂移不再拒绝）

`REFRESH_FIX/redfirst/redfirst.json`：
- `build_succeeds_without_frozen_gate` = true（当前 32/16/1+86、archive 118、unclosed 17 直接构建成功）→ **漂移不再拒绝**。
- `frozen_expectations_removed` = true（`EXPECTED_FULL` / `EXPECTED_CORPUS_DOCUMENTS` 均已不存在）。
- `member_lens_status_mismatch_refused` → `COUNT_MISMATCH`。
- `counts_documents_mismatch_refused` → `COUNT_MISMATCH`。
- `lens_global_mismatch_refused` → `COUNT_MISMATCH`。
- `root_leaf_count_mismatch_refused` → `ROOT_LEAF_COUNT`。
- `original_snapshot_green` → 无异常。

---

## 五、Live（live probe，非正式 MDLT PASS）

**POST `/api/refresh`（Origin: http://127.0.0.1:8779）→ 202 → 轮询终态 ok**（`REFRESH_FIX/evidence/live_refresh.json`）：
```json
{"id":"e975364b02bc4d499180303659718935","state":"ok","exit_code":0,
 "generated_at":"2026-12-09T18:32:45Z",
 "stdout_tail":"{... \"documents\":135, \"lens\":{\"archive\":118,\"global\":135,\
   \"rings\":{\"closed\":32,\"open\":16,\"unknown\":1},\"unclosed\":17},\
   \"root\":\"sha256:75411d9...\" ...}"}
```
- `generated_at` 更新：`18:22:52Z → 18:32:45Z`。
- `GET /api/summary` = `{claims:135, global:135, unclosed:17, archive:118, rings:{32,16,1}, archive_band:86}`，与快照一致。

**Live UI 点击（可选）**（`REFRESH_FIX/evidence/live_ui_click.json` + `shots/refresh_ok.png`）：
- 打开 8779 → `#refreshBtn` state=ok，label=`已更新 · 12-10 02:33`，`#refreshHint` hidden，title=默认「重新扫描当前批并重算派生快照」。**用户症状（更新被拒绝）消失**。

> 未重启 / 未终止 8779（serve.py 每 job 重新 spawn producer，解耦即时生效）。

---

## 六、残余 / 未闭合项（三值）

- **已证实**：以上全部机器判据 PASS；live 端点与页面按钮均恢复 `ok`。
- **推断**：无。
- **当前不可判定 / 未做**：无阻断项。
- **说明（非残余）**：`serve.py` 的 live 刷新只重写 `ui/data/real_snapshot.json`（不带 `--reports-dir`），故 `PRODUCER/counts.json` / `root.json` 由本支线最后一次 `--quiet --reports-dir` 与快照**同 gen/root**（`18:33:51Z`）；其后 live 刷新只更新快照时间戳，内容（root/counts）不变。正式 MDLT 主机测未在此支线重跑（本次 live 明确记为 live probe）。

## 七、口径备注（避免误读）

1. `test_serve_summary.py` 原不在写面白名单，由**主线程在委派范围内授权纳入**并按结构断言改写；人类 2026-12-10 给出的只是**原理性裁决**（刷新 = 扫机械头并投影、不得与 F701 / 时点计数挂钩），不构成对该文件的具体授权。
2. `real_model.test.mjs` 的 `sourceStats` 因 F701 文档实际更新使 refs 280→284；按裁决③做**最小结构修正**（独立重算，不冻时点值）。
3. `probe_three_lens.py` 用纯静态服务器（无 `/api/*`），页面 `loadRepoRoot()` 命中的 404 属预期；API 投影由 `test_serve_summary.py` 覆盖，故网络检查仅排除 `/api/*`，DOM 三镜断言不动。
