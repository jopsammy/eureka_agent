# f24 · 通道 A · L5 红先证（两跑制）· 2026-10-18

> **工作包**：A-06（L5 故障注入层）｜ **纪律**：`AGENTS.md §4.13`（红先证全案强制——新增/修改判据须证**非恒真**；两跑制：RED = 反事实断言期望 `AssertionError` / GREEN = 真实断言通过）｜ A-00 runbook §七 L5 行
> **脚本**：`test_reports/f24/channelA/L5/redproof_l5.py`（只读：读 L5/ 落盘产物 + 生产账本；除 `--out` 外零写）
> **判据面**：J1 计数判据（pytest collected 等值）｜ J2 私有核健康判据（`selfcheck_kernel_health.txt` spawn_ok/200 + 死口探针区分力）｜ J3 私有端口隔离判据（`kernel_delta` 端口 ∉ {4096,4097} 且非空）｜ J4 用例结果检出判据（`::<test> FAILED/PASSED` 行判定）｜ J5 账本链判据（生产账本恰 `accepted→question_asked→human_rejected` 链 ≥1）｜ J6 reanchor 归因证据判据（诊断落盘含 `核口重锚 ... -> 4096`）
> **判定**：**RED/GREEN 双双成立 → 判据非恒真 ✔**（复算命令见下，任何时点可独立复跑）
> **证据原文**：`redproof_out_green.txt` / `redproof_out_red.txt`（UTF-8 落盘）

---

## 一、GREEN 跑（真实断言通过）

```powershell
python test_reports/f24/channelA/L5/redproof_l5.py green --out test_reports/f24/channelA/L5/redproof_out_green.txt
```

实测输出（2026-10-18，**EXIT_GREEN=0**）：

```text
[GREEN] J1 计数判据（collected 实测值等值）…
[GREEN]   J1 L5-a collected=2 ✔ / L5-b collected=6 ✔
[GREEN] J2 私有核健康判据（selfcheck_kernel_health.txt）…
[GREEN]   J2 spawn_ok=True status_code=200 port=6629 pid=29312 ✔
[GREEN] J3 私有端口隔离判据（kernel_delta 不命中共享族）…
[GREEN]   J3 L5-a 私核口=[1633] / L5-b 私核口=[1374, 8137, 9689]（均 ∉ {4096,4097}）✔
[GREEN] J4 用例结果检出判据（批次落盘逐行判定）…
[GREEN]   J4 L5-a 两失败行 + L5-b i01/i06 失败行 + i03 通过行 均检出 ✔
[GREEN] J5 账本链判据（真实账本动态扫描）…
[GREEN]   J5 恰 «accepted→question_asked→human_rejected» 链 170 条（≥1）✔
[GREEN] J6 reanchor 归因证据判据（UTF-8 保真解码）…
[GREEN]   J6 diag_l5a_kill_rerun.txt: http://127.0.0.1:1815 -> http://127.0.0.1:4096 ✔
[GREEN]   J6 diag_l5b_i01_i06_rerun.txt: http://127.0.0.1:5196 -> http://127.0.0.1:4096 ✔
[GREEN] ===== 全部真实断言通过 =====
EXIT_GREEN=0
```

- **真实样本来源（非自造）**：J1/J2/J3 读本层 runner 实测落盘（collect/自检/kernel_delta）；J4 读批次 `L5-a.txt` / `L5-b.txt`（含本轮真实 FAILED/PASSED 行）；J5 = 生产账本 `modules/模块3_控制面闸门/data/submission_events.jsonl`（2290 行/479 提交，动态扫描）；J6 = 两份诊断复跑原始输出（含被测代码自身 reanchor 日志原文）。

## 二、RED 跑（反事实断言如期 `AssertionError`）

```powershell
python test_reports/f24/channelA/L5/redproof_l5.py red --out test_reports/f24/channelA/L5/redproof_out_red.txt
```

实测输出（**EXIT_RED=0**）：

```text
[RED#1] AssertionError 如期触发（计数等值：喂 expected+999）✔ [collected 2 != 期望 1001（L5-a.collect.txt）]
[RED#2] AssertionError 如期触发（健康：status_code=500 喂「应 200」判据）✔ [私有核 /api/health 状态码应为 200，实际 500]
[RED#3] AssertionError 如期触发（私有隔离：合成含「listening on 4096」样本）✔ [私有片端口不应命中共享族 {4096, 4097}，实际 [4096]]
[RED#4] AssertionError 如期触发（结果检出：真实 PASSED 用例喂「应 FAILED」判据）✔ [未见 ::test_i03_wait_true_timeout_fails_closed FAILED 行]
[RED#5] AssertionError 如期触发（健康探针区分力：死口探测判「应可达」反事实）✔ [死口 14327 探测不应判可达（实际 None）]
[RED#6] AssertionError 如期触发（账本链：喂不存在链（追加 human_approved））✔ [生产账本中未见恰 ['accepted', 'question_asked', 'human_rejected', 'human_approved'] 链]
[RED#7] AssertionError 如期触发（归因证据：喂无 «核口重锚 -> 4096» 行样本）✔ [diag_l5a_kill_rerun.txt 未见 «核口重锚 ... -> 4096» 行（UTF-8 解码后）]
[RED] 判定 = 判据非恒真（7/7 反事实如期红）
EXIT_RED=0
```

| # | 反事实（故意断言错） | 翻转语义 | 期望 | 实测 |
|---|---|---|---|---|
| RED#1 | 计数 `collected == collected + 999`（L5-a 实测 2） | 计数等值翻造 | `AssertionError` | ✔ 如期触发 |
| RED#2 | `judge_health(500, True)` | 健康 200 → 500 | `AssertionError` | ✔ 如期触发 |
| RED#3 | 合成 `listening on http://127.0.0.1:4096` 喂私有隔离判据 | 私核口 → 共享口 | `AssertionError` | ✔ 如期触发 |
| RED#4 | 真实 PASSED 用例（i03）喂「应 FAILED」检出判据 | 通过 → 失败 | `AssertionError` | ✔ 如期触发 |
| RED#5 | 死口探测断言「status==200」 | 不可达 → 可达 | `AssertionError` | ✔ 如期触发（探针有区分力） |
| RED#6 | 账本链喂不存在组合（追加 human_approved） | 存在链 → 不存在链 | `AssertionError` | ✔ 如期触发 |
| RED#7 | 喂无 reanchor 行的样本给归因证据判据 | 有证据 → 无证据 | `AssertionError` | ✔ 如期触发 |

> RED 使「判据恒真」不可能出现——若任一判据恒真，对应反事实会**通过**（异常!）并使 `len(fired) == 7` 断言失败（EXIT=1）。本轮 7/7 如期红。

## 三、结论与边界

- **判定 = 判据非恒真**（RED 7/7 + GREEN 全过）；计数 / 私有核健康（含探针区分力）/ 私有端口隔离 / 用例结果检出 / 账本链 / reanchor 归因证据六类判据均具区分力。
- **边界**：RED/GREEN 覆盖 L5 判据层（成败判定所用机件）；产品级逐片红/绿与成因分解见 `summary.md` §四（① L5-a test1 与 ② I-06 稳定红＝reanchor 自愈 × 共享核 4096 在场；③ L5-a test2＝keep-alive 同步族；④ I-01＝重连竞态 flaky——全部附原样证据 `verbatim_evidence.txt`）。
- **口径修正注记（2026-10-18）**：J6 初版按「GBK 解码」编写并首跑失败——经字节级核验（`\xe6\xa0\xb8`=核），两份诊断文件实为**合法 UTF-8**（pytest `-X utf8` + `PYTHONIOENCODING=utf-8` 产出）；早前控制台所见「乱码」为 GBK 控制台显示层现象。已修正 J6 解码与样本文件 `verbatim_evidence.txt`（UTF-8 重生成）。
- **复算命令**：上两行（`green` / `red`），任何时点可独立复跑；脚本自身只读。

---

*文件：`test_reports/f24/channelA/L5/redproof.md`｜产出：f24 A-06（2026-10-18）*
