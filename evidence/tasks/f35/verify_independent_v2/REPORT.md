# VERIFY-F35-V2 独立复核报告

- 复核叶：VERIFY-F35-V2（不采信前序自述，全部命令自跑）
- 日期：2026-11-09
- 解释器：`D:\miniconda3\python.exe`（Python 3.13.5），`PYTHONPATH=C:\Users\jopsa\AppData\Local\Temp\opencode\pytheory_inspect\site`（`pytheory 0.57.13`）
- 唯一测试入口：`test_reports/_harness/test_entry_adapter.py`（全部 case 经适配器执行；case 墙 120s / whole 墙 120s）
- 未联网、未启 dev、未写 cherry/public/current-note/共享核桥；所有临时输出在 `%TEMP%` 与证据目录内，已清理。
- 证据根：`test_reports/f35/verify_independent_v2/`（`results/` 原始 JSON、`evidence/` 适配器证据、`dump_sources/` 抽查脚本副本）

## 结论速览

| 项 | 判定 | 关键数 |
|---|---|---|
| A. V1 未动 | **PASS** | V1 SHA 20/20 与 `manifest.json` 一致；`REVIEW.html` 存在 730,710 B ≠ `REVIEW_V2.html` 1,696,772 B |
| B. V2 复现 | **PASS** | `verify_repro_v2.py` exit=0 / `VERDICT: PASS (22/22 full + 22/22 independent + V1 unchanged)`；自跑全量重建 22/22 SHA + manifest 字节级一致；抽查 4/4 单脚本 SHA 一致 |
| C. V2 脚本结构 | **PASS** | `sounds_v2/gen_*.py` = 22；22/22 仅持本音参数 + `import soundscape_core_v2`；3 个源码已落盘抽查 |
| D. HTML 完整性 | **PASS** | base64 音频 42；卡片 22（20 既有 + 2 新增）；既有卡 V1/V2 双试听 20/20；新增卡仅 V2 且标「新增语义」2/2；7 章标记齐；外部引用 0 |
| E. 指标一致性 | **PASS** | 22 卡片 dur/peak/rms 对 manifest 22/22；42 条 `<audio>` data-* 对 manifest 42/42 |
| F. 预算/时长（事实） | 如实报告 | V2 22 WAV = **680,108 B**（超出 V1 20 音 ≤600,000 B 上界 13.35%）；4 音超出 V1 时长带（详见下） |

**V1 未动：是。V2 可独立复现 22/22：是。HTML 42 音频/22 卡片/A-B 齐全/自包含：是。**

> 本报告不宣称 F35 闭合；仅交付本次独立复核结论与证据。

---

## A. V1 资产未变（自算 SHA-256）

命令（经适配器）：
```text
python test_reports/_harness/test_entry_adapter.py \
  --script .../verify_independent_v2/probe_a_v1.py \
  --script-arg --out-json --script-arg .../results/A_v1.json \
  --evidence-dir .../evidence/A --case-id A_v1 \
  --case-timeout-s 120 --whole-timeout-s 120
```
结果：adapter exit 0，`PASS 1/1`。

- V1 WAV SHA 与 `assets/audio/manifest.json` 比对：**20/20 一致**，0 失败。
- V1 20 WAV 总字节：**490,390 B**（与既有 `w4p4_impl_brief.md` 记录一致）。
- `manifest.json` SHA-256：`B92CD344A6CDFB4BCCB5A694AA7C0BEDEE1FD4BDEABE32376CC59BC8779F6C1E`。
- `REVIEW.html`：存在，**730,710 B**；`REVIEW_V2.html`：**1,696,772 B**；两者大小不同（1,696,772 ≠ 730,710）。

原始结果：`results/A_v1.json`。

## B. V2 复现（三个独立证据）

### B-1 前序复现脚本（我独立运行，不采信自述）
```text
python test_reports/_harness/test_entry_adapter.py \
  --script "D:\eureka_agent\modules\模块15_音景资产\scripts\verify_repro_v2.py" \
  --evidence-dir .../evidence/verify_repro --case-id verify_repro_v2 \
  --case-timeout-s 120 --whole-timeout-s 120
```
- adapter exit **0**；脚本自身 exit **0**；wall 28.27s。
- 关键 stdout：
  - `[FULL]  SUMMARY 22/22 SHA match`
  - `[INDEP] SUMMARY 22/22 SHA match`
  - `[V1]    SUMMARY 20/20 V1 assets unchanged`
  - `VERDICT: PASS (22/22 full + 22/22 independent + V1 unchanged)`

### B-2 我自己的全量重建（不走前序 verify 脚本）
命令：`python .../gen_soundscape_v2.py --out <tempfile>`（由 probe_b_full.py 自建临时 out）
- driver exit **0**；生成 WAV **22** 个。
- 22 音 SHA 与 `v2/manifest_v2.json`：**22/22 一致**。
- 重生成的 `manifest_v2.json` 与参考：**解析相等=True，字节 SHA 相等=True**
  （`0F957804F9B7F3D9CD9F33F516247EBE3F68642378EE224F63400D36CE21D695`）。
- 同时生成 `THIRD_PARTY_NOTICES.md`。

### B-3 单音脚本独立运行（抽查 4 个，>3）
`gen_action_success.py / gen_question_asked.py / gen_root_pacing.py / gen_tool_failed.py` 各自独立子进程 `--out <tmp>`：
- 4/4 exit 0，4/4 SHA 与 `manifest_v2.json` 对应行一致。

原始结果：`results/B1_full.json`、`results/B2_spot.json`、`evidence/verify_repro/`。

## C. V2 脚本结构

- `scripts/sounds_v2/gen_*.py` 计数 = **22**（另有 `__init__.py`，不计）。
- 22/22 同时满足：文件名与 `SOUND_ID` 对应、`from soundscape_core_v2 import ...`、`SPEC = SoundSpec(...)`、有 `generate(out_dir)`、**不直接 import numpy/pytheory**、无 `render*`/`write_pcm16`/自定义 `build_row` 实现。
- 抽查 3 个源码已复制到 `dump_sources/gen_action_success.py`、`gen_question_asked.py`、`gen_root_pacing.py`：均只见本音 `SOUND_ID / INVENTORY_ID / CLASS / TARGET_MS / EVENTS / FX` 参数，渲染逻辑全在 `soundscape_core_v2.py`。

原始结果：`results/C_structure.json`（含 22 条逐文件 checks）。

## D. REVIEW_V2.html 完整性

- 文件存在，大小 **1,696,772 B**。
- `data:audio/wav;base64,` 计数 = **42**；`<audio>` 标签 = **42**；解码成功 42，全部为合法 `RIFF/WAVE`。
- 42 段解码 SHA 多重集 vs `V1 manifest 20 + V2 manifest 22`：**匹配 42/42，缺失 0，多余 0**。
- 逐槽位 `data-audio-for` 对照：`v1:*` **20/20 一致**、`v2:*` **22/22 一致**。
- 逐音区（`<section id="sounds">`）卡片 = **22**，唯一 sound id = **22**：
  - 既有卡 **20**：`existing_ok=20/20`（均有 V1+V2 dur/peak/rms 与 V1/V2 两个试听按钮）。
  - 新增卡 **2**：`question_asked`、`root_pacing`；均 `class` 含 `is-new` + 文案「新增语义」+ V1 侧 `disabled`（“无 V1 对照（新增语义）”）+ 仅 V2 试听 + 无 V1 指标属性，`new_ok=2/2`。
  - 试听控件计数：`data-play="v1:*"` = **20**，`data-play="v2:*"` = **22**。
- 章节标记（7 类）：`philosophy / details / sounds / matrix / chatbox / w9 / footer` **全部存在**；导航 7 条链接同序。
- chatbox 专区另有 2 张复用卡（`turn_complete`、`turn_failed`，不同标记、无 dur/peak/rms data 属性）——与逐音区 22 卡分开统计，非缺陷。
- 自包含：`http(s)://`=0，`<link>`=0，`<script src=...>`=0，外链 img=0，`@import`=0，`url(http…)=0`；仅 1 个内联 `<script>`（播放器），无外部依赖。

原始结果：`results/D_html.json`。

## E. 指标一致性（dur / peak / rms）

- 22 张逐音卡的 `data-v2-dur/peak/rms` 对 `manifest_v2.json`：**22/22 一致**；其中 20 张既有卡的 `data-v1-*` 对 `manifest.json`：**20/20 一致**。
- 42 条 `<audio data-dur/data-peak/data-rms>` 对各自 manifest 行：**42/42 一致**（容差 0.011）。
- 失败项：0。

原始结果：`results/E_metrics.json`。

## F. 预算 / 时长（事实报告，不作通过判据）

- V2 22 WAV 总字节：**680,108 B**（V1 20 WAV = 490,390 B）。
- V1 spec §七预算：20 音估算 ≈490 KB、上限 **≤600 KB**（600,000 B）。V2 为 **22 音候选**，**未接线**。
  - 对比：V2 = 600,000 B 的 **113.35%**（超上限 80,108 B）；另 `manifest_v2.json` 27,873 B + notices 500 B。
  - 该数值与 `v2_design_brief.md` D9 登记一致（680,108 B）；V2 未接线，故不触发预算闸门，但**未来接线不得直接套用 V1 ≤600KB 结论**。
- 时长带（V1 spec §七：瞬时操作 60–180ms、启闭母题 300–320ms、提示 250–600ms、错误 180–500ms）：
  - **4 音超出**：`madoka_engage` 360ms（母题带上限 320）、`madoka_disengage` 340ms（母题带上限 320）、`decision_submitted` 210ms（操作带上限 180）、`turn_failed` 560ms（错误带上限 500）。
  - 其余 18 音在带内；新增 `question_asked` 380ms / `root_pacing` 600ms 按提示带 250–600 在带内。
  - V2 总时长 7,700ms vs V1 5,550ms。
  - 上述 4 项与设计简报 §十三 D10 已登记偏差（O-01 360 / O-02 340 / O-07 210 / turn_failed 560）逐项吻合。

原始结果：`results/F_budget.json`。

---

## 红先证（判据非恒真，两跑制）

`probe_rf.py` 在临时副本上做 RED/GREEN 对照（不触碰产品文件）：

| case | 期望 | 实际 |
|---|---|---|
| GREEN_D（原样副本） | 0 | 0 ✅ |
| GREEN_E（原样副本） | 0 | 0 ✅ |
| RED_A（篡改 1 条 V1 manifest SHA） | 1 | 1 ✅ |
| RED_C（删除 1 个 gen 脚本 → 21） | 1 | 1 ✅ |
| RED_D1（删 1 个 `<audio>` → 41） | 1 | 1 ✅ |
| RED_D2（篡改 1 条 V2 manifest SHA） | 1 | 1 ✅ |
| RED_E（篡改 1 张卡 data-v2-dur） | 1 | 1 ✅ |

原始结果：`results/RF.json`。

## 偏差与自纠（不掩饰）

1. **器械假红（自我纠正）**：E 首跑（`evidence/E/`，记录保留）报 FAIL。根因是**我的探针**把 chatbox 专区复用卡（`turn_complete` / `turn_failed`，无 `data-v2-*`）当成逐音卡，属测试缺陷（D-T1/D-T3），**非产品缺陷**。修正为仅统计 `<section id="sounds">` 后重跑（`evidence/E2/`）为 PASS：卡片 22/22、音频 42/42。
2. **适配器审批门**：首轮误用默认 `whole=300s` 被适配器以 `approval_required` 拒绝（exit 2，未 spawn）；改为 `120s` 后重跑，符合审批门纪律。
3. 无其它偏差；未执行项均未写成 PASS。

## 边界声明

- 本复核只覆盖 A–F 指定范围；未验证运行时接线（V2 明确未接线，catalog 仍指 V1）、未做主观听感评价。
- 不宣称 F35 闭合。
