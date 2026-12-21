# F35 V4 独立复核（VERIFY-F35-V4）证据汇总

- 复核者：独立复核叶（不采信前序自述，全部自算 / 自重跑）
- 环境：`D:\miniconda3\python.exe`；`PYTHONPATH=C:\Users\jopsa\AppData\Local\Temp\opencode\pytheory_inspect\site`
- 边界：不联网、不启 dev、未触碰 cherry / public / current-note / 共享核桥
- 日期：2026-11-09
- 本报告**不宣称 F35 闭合**，仅就下列 A–G 给出独立判定

## 判定总览

| 项 | 判定 | 关键结果 |
|---|---|---|
| A V1/V2/V3 未变 | **PASS** | V1 20/20、V2 22/22、V3 22/22；REVIEW 730710 / 1696772 / 2558569 全匹配 |
| B V4 复现 | **PASS** | `verify_repro_v4.py` exit=0 `VERDICT: PASS`；自跑全量 regen 22/22 + manifest 深度相等；抽查 4/4 独立脚本 SHA 一致 |
| C 冻结 8 V4==V3 | **PASS** | 8/8 SHA 相等（且 == V3/V4 manifest 行） |
| D V4 脚本结构 | **PASS** | `gen_*.py`=22；冻结 8 复用 V3 core/参数，调优 14 用 core_v4（22/22 全查，非仅抽查） |
| E HTML | **PASS** | 3410786B；86 base64；22 卡顺序 1..22；20 卡四试听 + 2 卡三试听；冻结 8 标注；7 章齐；外部 http/link/script-src=0；解码 86→逐版 20/22/22/22 全一致、无缺无余；冻结 8 解码 V4==V3 |
| F 指标一致 | **PASS** | 22 音 × 全部版本 86 行 data 属性 + 86 条 ab-meta 文本 vs manifest，0 不符 |
| G 预算/时长（非判据） | 如实报告 | V4 22 WAV 共 621014 B（606.46 KiB），与 V3 总量相等（时长不变）；15/20 共享音长于 V1；2 新增无 V1；最大 560 ms |

**结论：V1/V2/V3 未动；V4 可独立复现 22/22；冻结 8 音 V4==V3；HTML 86 音频 / 22 卡 / 四版齐全 / 自包含。**

---

## A. V1/V2/V3 未变（自算 SHA 与各自 manifest 比对）

命令：
```
$env:PYTHONPATH='...\pytheory_inspect\site'
& D:\miniconda3\python.exe test_reports\f35\verify_independent_v4\part_a_integrity.py
```
关键输出（日志 `part_a` 无独立 log，见运行记录；脚本 `part_a_integrity.py`）：
```
V1: manifest.json           count=20 ok=20 bad=[]
V2: v2/manifest_v2.json     count=22 ok=22 bad=[]
V3: v3/manifest_v3.json     count=22 ok=22 bad=[]
REVIEW.html     actual=730710   expect=730710   match=true
REVIEW_V2.html  actual=1696772  expect=1696772  match=true
REVIEW_V3.html  actual=2558569  expect=2558569  match=true
PART_A_VERDICT: PASS
```

## B. V4 可独立复现

### B1. 官方复现器
命令（exit code + elapsed 由 PowerShell 捕获）：
```
& D:\miniconda3\python.exe modules\模块15_音景资产\scripts\verify_repro_v4.py
```
关键输出（日志 `part_b_verify_repro.stdout.log`，stderr 空）：
```
[FULL]  SUMMARY 22/22 SHA match
[FULL]  PASS manifest_v4 identical
[INDEP] SUMMARY 22/22 SHA match
[FROZEN] SUMMARY 8/8 V4==V3
[V1] SUMMARY 20/20 assets unchanged
[V2] SUMMARY 22/22 assets unchanged
[V3] SUMMARY 22/22 assets unchanged
VERDICT: PASS (22/22 full + 22/22 independent + 8/8 frozen V4==V3 + V1/V2/V3 unchanged)
EXITCODE=0   ELAPSED_SEC=28.67
```

### B2. 我自己全量重跑（不依赖官方复现器）
命令：
```
& D:\miniconda3\python.exe ...\part_b_regen.py
```
关键输出（日志 `part_b_regen.log`）：
```
DRIVER_EXIT: 0 ELAPSED_SEC: 1.5
FULL_REGEN_SHA: 22/22
REGEN_MANIFEST_DEEP_EQUAL: True
SPOT madoka_engage     exit=0 PASS 8F96EC4D...
SPOT ide_panel_toggle  exit=0 PASS CF940304...
SPOT message_send      exit=0 PASS 7F57A33D...
SPOT question_asked    exit=0 PASS A8906CB8...
PART_B_VERDICT: PASS
```
- 生成物落 `regen_v4/`（22 WAV + manifest_v4.json + notices）。
- 抽查 4 个（>要求 3）：2 冻结（madoka_engage / ide_panel_toggle）+ 2 调优（message_send / question_asked），4/4 SHA 与 manifest 一致。

## C. 冻结 8 音 V4==V3

日志 `part_cd.log`：
```
madoka_engage       V4==V3==manifest True
madoka_disengage    True
ide_ref_dropped     True
ide_drag_start      True
ide_panel_toggle    True
decision_submitted  True
action_success      True
subagent_terminal   True
C_SUMMARY: 8/8   C_VERDICT: PASS
```
（SHA 值见 `part_cd.log`，如 madoka_engage = 8F96EC4DB58EC703EBA3B6F45C5ECCA8FE821FFBB9E14D15F17A0238E5EBE3CF。）

## D. V4 脚本结构

日志 `part_cd.log`：
```
GEN_SCRIPT_COUNT: 22   FROZEN=8   TUNED=14
8 个冻结：uses_v3=True  uses_v4(build_row_v4)=False   （复用 soundscape_core_v3.build_row_v3 + sounds_v3.<id>.SPEC）
14 个调优：uses_v4=True uses_v3=False                （soundscape_core_v4.build_row_v4）
D_VERDICT: PASS
```
说明：冻结脚本仍 `import enrich_frozen_row`（来自 core_v4，仅补 manifest 行、不改 WAV），故不构成“冻结音使用 v4 渲染”。

## E. HTML（`REVIEW_V4.html`）

日志 `part_e_html.log` / `part_e_summary.json`：
```
SIZE_BYTES: 3410786
CARD_COUNT(<article class="card): 22
CARD_ORDER_OK: True          # 1..22 与 manifest_v4 顺序（1 madoka_engage … 22 root_pacing）逐位一致
CARD_FROZEN_FLAG_OK: True
AUDIO_COUNT: 86   B64_URI_COUNT: 86   DATA_VERSION_COUNT: 86
DECODED_COUNT: 86  DECODE_ERRORS: 0
PER_CARD_VERSION_SETS_OK: True   # 20 卡 V1/V2/V3/V4 四试听；2 新卡(question_asked/root_pacing) V2/V3/V4 三试听

解码 SHA 与各 manifest 逐版比对：
V1 match 20/20  missing 0  extra 0  sha_mismatch 0
V2 match 22/22  missing 0  extra 0  sha_mismatch 0
V3 match 22/22  missing 0  extra 0  sha_mismatch 0
V4 match 22/22  missing 0  extra 0  sha_mismatch 0
TOTAL_MANIFEST_SHAS(union): 78   TOTAL_HTML_SHAS(set): 78
HTML_MISSING_VS_UNION: []   HTML_EXTRA_VS_UNION: []
FROZEN_DECODED_EQ: 8/8

EXTERNAL: http://=0  https://=0  <link=0  <script src=0  <script=1(内联)
H2_COUNT: 7   CHAPTER_PREFIX_OK: True
FROZEN_CARD_ANNOTATED: 8/8 OK=True
PART_E_VERDICT: PASS
```
- 说明：86 段音频去重后 78 个唯一 SHA = 86 − 8（仅 8 个冻结音在 V3/V4 间同名同字节），符合预期。
- 冻结 8 卡标注文本 `V4=冻结(同V3)` 各 1 处（卡内共 8 处）；另在 A/B 指南章再列 8 处（合计 16），非卡内重复。
- 7 章 = h2 依次以 一、…七、 开头。

## F. 指标一致（HTML ↔ manifest）

日志 `part_f_metrics.log`：
```
SOUNDS_CHECKED: 22
VERSION_ROWS_CHECKED(dp attrs): 86
AB_META_SIDES_CHECKED: 86
ISSUE_COUNT: 0
PART_F_VERDICT: PASS
```
- 全部 86 个（版本×音）`data-vN-dur/peak/rms` 与 `ab-meta` 文本均与对应 manifest 一致。
- 2 个新增音（question_asked / root_pacing）的 V1 属性为占位符“—”（V1 manifest 无此音），符合预期，非缺陷。

## G. 预算 / 时长（如实报告，非判据）

日志 `part_g_budget.log`：
```
V4_WAV_COUNT: 22   V4_TOTAL_BYTES: 621014 (606.46 KiB)
V1_TOTAL_BYTES(20): 490390   V3_TOTAL_BYTES(22): 621014   V4_VS_V3_TOTAL_DELTA: 0
V4_DUR > V1_DUR: 15/20   （另 2 音无 V1：question_asked / root_pacing）
V4_MAX_DUR_MS: 560.0
```
- V4 与 V3 总字节相等，是因为 22 音时长与格式未变（V4 只改音色内容，不改时长）；字节数=时长×格式，故等长非异常。
- 超 V1 时长带情况：20 个共享音中 **15 个长于 V1**（最大增量 tool_failed +130 ms、tool_rejected +100 ms、action_success +80 ms 等）、**4 个短于 V1**（ide_panel_toggle −5.01、decision_submitted −4.99、connection_restored −30、bringup_done −100 ms）、**1 个持平**（connection_lost 0）；2 新增无 V1。详见 `part_g_budget.log`。

---

## 偏差与说明（不掩饰）

1. **git 无法用于佐证“V1/V2/V3 未动”**：整个 `modules/模块15_音景资产/` 在仓库中为未跟踪（`??`），故以“自算 SHA vs manifest 20/20、22/22、22/22”为唯一证据链。
2. **F 项初版脚本误报**：第一版把新增音的 `data-v1-*="—"` 占位符判为“有属性但 manifest 无行”，属我的判据过严（D-T1 假红）。已改为“缺席版本只禁止出现数值、允许占位符”，复跑 0 issue；保留两版日志（`explore_v1miss.log` 说明根因）。
3. **控制台 mojibake**：PowerShell 控制台以 GBK 回显 UTF-8 中文，纯显示层现象；程序内按 utf-8 读取与计数，判定不受影响。
4. **冻结脚本 import `soundscape_core_v4.enrich_frozen_row`**：仅为补 manifest 行，不改 WAV；冻结音字节经 SHA 与 V3 逐字相等验证（C、E 双证）。
5. 本次为独立复核叶，**不宣称 F35 闭合**；是否闭合由主线程 / GN-004 与人类裁决。

## 证据文件索引（本目录）

- 脚本：`part_a_integrity.py` `part_b_regen.py` `part_cd.py` `part_e_html.py` `part_f_metrics.py` `part_g_budget.py`；探查：`explore_html*.py`
- 日志：`part_b_verify_repro.stdout.log` / `.stderr.log` `part_b_regen.log` `part_cd.log` `part_e_html.log` `part_e_summary.json` `part_f_metrics.log` `part_g_budget.log` `explore_html.log` `explore_html2.log` `explore_v1miss.log`
- 生成物：`regen_v4/`（22 WAV + manifest_v4.json + THIRD_PARTY_NOTICES.md）；`spot/`（4 个独立脚本产物）
