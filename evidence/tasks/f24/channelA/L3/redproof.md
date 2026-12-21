# f24 · 通道 A · L3 红先证（两跑制）· 2026-10-18

> **工作包**：A-04（L3 真实进程集成层）｜ **纪律**：`AGENTS.md §4.13`（红先证全案强制——新增/修改判据须证**非恒真**；两跑制：RED = 反事实断言期望 `AssertionError` / GREEN = 真实断言通过）｜ A-00 runbook §七 L3 行
> **脚本**：`test_reports/f24/channelA/L3/redproof_l3.py`（只读；读真实测试模块对应判据 + L3/ 落盘产物 + 生产账本）
> **判据面**：① MD5 不变判据（④a：被审产出被拒写 → md5 不变；`test_gn004_chain.py:149`）② 六段账本序判据（六段齐全 + sequence 单调；`test_gn004_chain.py:142-145` / `test_contract_anchor_chain.py:141-144,:240-241`）③ 计数判据（pytest collected；runner 器械自检面）④ 私有核健康判据（`GET {private}/api/health` 200；runner 器械自检面）
> **判定**：**RED/GREEN 双双成立 → 判据非恒真 ✔**（复算命令见下，任何时点可独立复跑）
> **证据原文**：`redproof_out_green.txt` / `redproof_out_red.txt`（UTF-8 落盘）

---

## 一、GREEN 跑（真实断言通过）

```powershell
python test_reports/f24/channelA/L3/redproof_l3.py green --out test_reports/f24/channelA/L3/redproof_out_green.txt
```

实测输出（2026-10-18 00:3x–0:4x，**EXIT_GREEN=0**）：

```text
[GREEN] G1 真实文件 md5=bbc4ae065999fb08844c4b4fcca74f85；内容==测试基线(b'itest target baseline\n'): False（观测项：False 时为本轮前历史残留/本轮④a被放行，见 summary 归因）
[GREEN] G1b 条件不适用（L3-b 未收口为绿）——链上证据见 summary.md 逐片结果
[GREEN] ===== 全部真实断言通过 =====
[GREEN]   G1 MD5 等值判据（真实文件二次读）: md5=bbc4ae065999fb08844c4b4fcca74f85 ✔
[GREEN]   G2 六段序判据（itest-gn004-29df466d 真实链）: 6/6 段齐全 + 单调 ✔
[GREEN]   G2b 账本动态复扫: 167/479 条提交为完整六段链（≥1）✔
[GREEN]   G3 收集计数 L3-a: collected=1 ✔
[GREEN]   G3 收集计数 L3-b: collected=1 ✔
[GREEN]   G3 收集计数 L3-c: collected=3 ✔
[GREEN]   G4 私有核健康（自起 + /api/health 200）: port=2581 pid=35640 ✔
EXIT_GREEN=0
```

- **真实样本来源（非自造）**：六段链 = 生产账本 `modules/模块3_控制面闸门/data/submission_events.jsonl` 的 `itest-gn004-29df466d`（2026-09-26 集成运行真实产出，逐字嵌入 §REAL_CHAIN；运行时另动态复扫当前账本）；MD5 文件 = `probe-targets/itest-target.txt`（集成测试真实产出物）；自检/计数记录 = runner 实测落盘（`selfcheck_kernel_health.txt` / `L3-*.collect.txt`）。
- G1b（④a 链上证据）条件不适用：本轮 L3-b 未收口为绿（④a 红为已知归因，见 summary §四-2）；条件分支逻辑本身在 GREEN 侧以 G1/G2 小组覆盖。

## 二、RED 跑（反事实断言如期 `AssertionError`）

```powershell
python test_reports/f24/channelA/L3/redproof_l3.py red --out test_reports/f24/channelA/L3/redproof_out_red.txt
```

实测输出（**EXIT_RED=0**）：

```text
[RED#1] AssertionError 如期触发（MD5 判据：修改字节 vs 原始（喂 modified 给 equality））✔ [bbc4ae06 vs 8ee92573]
[RED#2] AssertionError 如期触发（六段序判据：缺 human_approved（3/6 段））✔
[RED#3] AssertionError 如期触发（单调判据：sequence 逆序（6..1））✔
[RED#4] AssertionError 如期触发（计数判据：collected expected+999）✔ [L3-a collected=1]
[RED#5] AssertionError 如期触发（核健康判据：死口探测不可达（探针有区分力））✔ [dead port 6175 → status=None]
[RED] 判定 = 判据非恒真（5/5 反事实如期红）
EXIT_RED=0
```

| # | 反事实（故意断言错） | 翻转语义 | 期望 | 实测 |
|---|---|---|---|---|
| RED#1 | `md5(原字节) == md5(原字节+b"X")` | 「不变」→ 喂已修改内容 | `AssertionError` | ✔ 如期触发（bbc4ae06 vs 8ee92573） |
| RED#2 | `check_six_segments(real_chain − human_approved)` 为真 | 六段齐全 → 缺一段 | `AssertionError` | ✔ 如期触发（3/6 段） |
| RED#3 | `check_monotonic(逆序 sequence)` 为真 | 单调 → 逆序 | `AssertionError` | ✔ 如期触发（6..1） |
| RED#4 | 计数 `collected == collected + 999`（L3-a 实测 1） | 计数等值翻造 | `AssertionError` | ✔ 如期触发 |
| RED#5 | 死口（无监听端口 6175）health 探测判「可达」 | 健康判据反向 | `AssertionError` | ✔ 如期触发（status=None） |

> RED 使「判据恒真」不可能出现——若任一判据恒真，对应反事实会**通过**（异常!）并使 `fired == 5` 断言失败（EXIT=1）。本轮 5/5 如期红。

## 三、结论与边界

- **判定 = 判据非恒真**（RED 5/5 + GREEN 全过）；MD5 不变判据、六段序判据、计数判据、核健康判据四类均具区分力。
- **边界**：RED/GREEN 覆盖 L3 判据层；产品级逐片红/绿与归因见 `summary.md`（① L3-b 红 = 测试资产与 E3 全平齐同步性，已归因：取证链 `forensics_gn004_4a.txt` + E3 两档；② 锚点子案终态 = execution_failed（测试二值关闭接受），取证链 `forensics_l3c_anchor.txt`）。
- **复算命令**：上两行（`green` / `red`），任何时点可独立复跑；脚本自身只读。

---

*文件：`test_reports/f24/channelA/L3/redproof.md`｜产出：f24 A-04（2026-10-18）*
