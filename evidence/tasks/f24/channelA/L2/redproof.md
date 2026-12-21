# f24 · 通道 A · L2 红先证（两跑制）· 2026-10-17

> **工作包**：A-03（L2 跨进程契约层）｜ **纪律**：`AGENTS.md §4.13`（红先证全案强制——新增/修改判据须证**非恒真**；两跑制：RED = 反事实断言期望 `AssertionError` / GREEN = 真实断言通过）｜ runbook §七 L2 行
> **脚本**：`test_reports/f24/channelA/L2/redproof_l2.py`（只读；读测试模块 + L2/ 落盘产物）
> **判据面**：① 非法载荷**双拒绝**（host_protocol R2：缺必填/类型错/越界/未知型/未知字段/条件必填违例/投影违例全拒）② 合法载荷**双接受**（R1 正例全过）③ 计数判据（pytest `collected`）④ vitest 计数判据（`Test Files` 行）。
> **判定**：**RED/GREEN 双双成立 → 判据非恒真 ✔**（复算命令见下，可独立复跑）。

---

## 一、GREEN 跑（真实断言通过）

```powershell
python test_reports/f24/channelA/L2/redproof_l2.py green
```

实测输出（2026-10-17 22:0x，EXIT=0）：

```text
[GREEN] 样本对结构：valid=26 invalid=26
[GREEN] 双接受：26/26 合法样本全过 ✔
[GREEN] 双拒绝：26/26 非法样本全拒 ✔
[GREEN] 器械自检（观测动作发生性）
   L2-a-1: collected=59 ✔
   L2-a-2: collected=101 ✔
   L2-a-3: collected=59 ✔
   L2-a-4: collected=16 ✔
   L2-b-1: collected=84 ✔
   L2-c-1: collected=114 ✔
   L2-c-2: Test Files  1 passed (1) ✔
   L2-d-1: Test Files  4 passed (4) ✔
[GREEN] 全部断言通过 ✔（双拒绝/双接受成对 + 8 片观测动作发生性）
EXIT_GREEN=0
```

- 判据来源：直接载入真实测试模块 `tests/contract/ide_panel/test_host_protocol_contract.py` 的 `VALID_SAMPLES(26)` / `INVALID_SAMPLES(26)` / `_is_valid()`——非重写样本，防「自造宽松样本」。
- 双接受/双拒绝**成对成立**；8 片全部有观测动作发生性证据（pytest `collected N` N>0；vitest `Test Files` N>0）。

## 二、RED 跑（反事实断言如期 `AssertionError`）

```powershell
python test_reports/f24/channelA/L2/redproof_l2.py red
```

实测输出（EXIT=0）：

```text
[RED#1] AssertionError 如期触发（非法样本=watch-roots-missing-roots 未被双接受——拒绝判据有区分力）✔
[RED#2] AssertionError 如期触发（合法样本=watch-roots 未被双拒绝——接受判据有区分力）✔
[RED#3] AssertionError 如期触发（L2-a-1 collected=59 ≠ +999——计数判据有区分力）✔
[RED#4] AssertionError 如期触发（L2-d-1 无 999 计数行——vitest 计数判据有区分力）✔
[RED] 判定 = 判据非恒真（4/4 反事实如期红）
EXIT_RED=0
```

| # | 反事实（故意断言错） | 翻转语义 | 期望 | 实测 |
|---|---|---|---|---|
| RED#1 | `_is_valid(INVALID_SAMPLES[0])` 为真（喂非法样本给**接受**断言） | 双拒绝 → 双接受 | `AssertionError` | ✔ 如期触发 |
| RED#2 | `_is_valid(VALID_SAMPLES[0])` 为假（喂合法样本给**拒绝**断言） | 双接受 → 双拒绝 | `AssertionError` | ✔ 如期触发 |
| RED#3 | 计数 `collected == collected + 999`（L2-a-1 实测 59） | 计数 expected+999 | `AssertionError` | ✔ 如期触发 |
| RED#4 | `L2-d-1.txt` 含 `Test Files  999 passed` | vitest 计数翻造 | `AssertionError` | ✔ 如期触发 |

> RED 使「判据恒真」不可能出现——若任一判据恒真，对应反事实会**通过**（异常!）并使 `fired == 4` 断言失败（EXIT=1）。本轮 4/4 如期红。

## 三、结论与边界

- **判定 = 判据非恒真**（RED 4/4 + GREEN 全过）；双拒绝判据已含「先红侧」证据（f13 B1 同文件对抗验证亦可回链）。
- 边界：RED/GREEN 覆盖 L2 案的**判据层**；产品级红/绿见 `summary.md`「逐片结果」与「差异归因」节（本案 8 片中 4 红均有登记归因，非判据问题）。
- 复算命令：上两行（`green` / `red`），任何时点可独立复跑；脚本自身只读。

---

*文件：`test_reports/f24/channelA/L2/redproof.md`｜产出：f24 A-03（2026-10-17）*
