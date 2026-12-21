# F35 V3 独立复核取证 — VERIFY-F35-V3

- 复核叶：VERIFY-F35-V3（独立重跑，不采信前序自述）
- 目标模块：`D:\eureka_agent\modules\模块15_音景资产`
- 环境：`D:\miniconda3\python.exe`；`PYTHONPATH=C:\Users\jopsa\AppData\Local\Temp\opencode\pytheory_inspect\site`
- 未联网、未启 dev、未碰 cherry/public/current-note/共享核桥
- 证据目录：`test_reports/f35/verify_independent_v3/`

## 结论概览

| 项 | 判定 | 关键数 |
|---|---|---|
| A. V1 未变 | PASS | 20/20 SHA 一致；REVIEW.html=730710 |
| B. V2 未变 | PASS | 22/22 SHA 一致；REVIEW_V2.html=1696772 |
| C. V3 复现 | PASS | verify_repro 退出 0/VERDICT PASS；独立全量 22/22；独立单脚本 4/4 |
| D. V3 脚本结构 | PASS | sounds_v3/gen_*.py=22；全 import core_v3；抽查 3 各自仅持本音参数 |
| E. HTML | PASS | 64 base64/64 audio；22 卡顺序一致；解码 SHA 集合=V1+V2+V3 并集 64；7 章齐；外部资源 0 |
| F. 指标一致 | PASS | 192 个 dur/peak/rms 值全等，max_abs_diff=0.0000 |
| G. 预算/时长 | 报告 | V3=621014 B；3 处超 V1 spec 带宽（见下，非通过判据） |

## A/B — V1/V2 未动
- 自算 SHA（独立脚本 `indep_check_sha.py`）：V1 20/20、V2 22/22 与各自 manifest 一致。
- 文件大小：`REVIEW.html=730710`（期望 730710），`REVIEW_V2.html=1696772`（期望 1696772）。

## C — V3 复现
- 运行 `scripts/verify_repro_v3.py`（TEMP 指向自设目录）：
  - `[FULL] 22/22 SHA match`；`manifest_v3 identical`；`[INDEP] 22/22`；`[V1] 20/20`；`[V2] 22/22`
  - `VERDICT: PASS`，退出码 `0`
- 独立全量重跑（不信前序）：`gen_soundscape_v3.py --out <自设 tmp>` → 退出 0，count=22；
  自算 SHA 22/22 与 `manifest_v3.json` 一致；生成 manifest 与参照 identical=True。
- 独立单脚本抽查 4 个（超 ≥3 要求）：`madoka_engage / question_asked / root_pacing / turn_failed`，均 EXIT=0 且 SHA 与 manifest 对应行一致（4/4）。

## D — V3 脚本结构
- `scripts/sounds_v3/gen_*.py` = 22。
- 全 22 个均 `from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli`；无 `gen_→gen_` 交叉 import，无 v1/v2 core import。
- 抽查 3（question_asked / madoka_engage / root_pacing）：各自仅持本音 `SOUND_ID/INVENTORY_ID/CLASS/TARGET_MS/EVENTS/FX`，`generate()` 调 `build_row_v3`。

## E — REVIEW_V3.html
- 存在；大小 `2558569`。
- `data:audio/wav;base64,`=64，`<audio>`=64。
- 卡片 22，顺序 #1..22 与要求逐字一致（madoka_engage … root_pacing）。
- 版本覆盖：20 既有卡 = V1/V2/V3 三试听；2 新增（question_asked/root_pacing）= V2/V3 两试听，`class` 含 `is-new` 且含「新增」标记，无 V1 音频。
- 解码全部 64 段 base64 → SHA：与 V1(20)+V2(22)+V3(22) 并集逐条一致，missing=0 extra=0，sha_mismatches=0。
- 章节：导航 7 锚点（philosophy/details/sounds/matrix/chatbox/w9/footer）全部可解析；`data-section`=7（6 section + 1 footer）。
- 外部资源：`http(s)://`=0、`<script src>`=0、`<link>`=0、外链 img=0。仅有 1 个内联 `<script>`（无 src，自包含播放控制）。

## F — 指标一致性（HTML vs 各版 manifest）
- 192 个度量值（20×3×3 + 2×2×3）全对；v1/v2/v3 的 max_abs_diff 均 = 0.0000。

## G — 预算/时长（如实报告，非通过判据）
- WAV 总字节：V1=490390（20）、V2=680108（22）、V3=621014（22）。
- 超 V1 spec 带宽 3 处：
  - `madoka_engage` 360ms > 启闭≤320
  - `madoka_disengage` 330ms > 启闭≤320
  - `turn_failed` 550ms > 错误≤500
- 其余全部在带内。

## 偏差与说明（不掩饰）
- 首轮把「7 章」按 `<section>` 计数得 6 → 判 FAIL；经查第 7 章为 `<footer id="footer" data-section="footer">`。修正判据为「导航 7 锚点 + data-section=7」后为 PASS（该修正是判据口径纠正，非产品变更）。
- `script=0` 按「外部引用」理解：外部 `<script src>`/`http`/`<link>` 均为 0；文件内有 1 个内联 `<script>`（无 src）。

## 未宣称
- 不宣称 F35 闭合。
