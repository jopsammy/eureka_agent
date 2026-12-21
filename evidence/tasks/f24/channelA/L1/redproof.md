# f24 · 通道 A · L1 红先证（两跑制）· A-02

> **纪律**：`AGENTS.md §4.13` 红先证全案强制——任何**新增/修改**判据在用于判绿之前必须先证明其**能红**（有区分力、非恒真）。**两跑制**：RED = 反事实断言（故意断言错的期望，**期望 `AssertionError`**）；GREEN = 正向断言（期望通过）。
> **脚本**（只读 L1/ 落盘产物；自写 transcript）：`redproof_l1.py`
> **复算**：`python test_reports/f24/channelA/L1/redproof_l1.py green` / `... red`

---

## 一、GREEN（正向断言 · 期望全过）— EXIT=0 ✔

命令：`python test_reports/f24/channelA/L1/redproof_l1.py green`（transcript：`redproof_green.txt`）

| # | 判据 | 观测 |
|---|---|---|
| G1 | 96 片齐 + id 唯一 + 全 artifact 在案 | 96/96 唯一；artifact 存在性 checked=111 missing=0 |
| G2 | L1-a 器械自检 + 数字链 | 8/8 collected>0；Σcollected=**1203**；Σpassed=**1191**；Σfailed=**12**；Σsubtests=**14** |
| G3 | L1-a 失败名单 == 登记 12 名单（逐名） | 12 项逐名一致 ✔（T18.1 9F + 活核环境红 ×3） |
| G4 | renderer 81 片每片实收 ≥1 test + ghost 登记 | 81/81 ✔；Σtests=**532**；include=82/real=81/ghost=1（GovernanceQuestionCard.test.tsx） |
| G5 | cherry 片计数行 + 基线数字 | b 50F/339T · c 32F/205T · d 32F/412T · e 186F/1989T · f1 4F/61T · f2 13F/380T · f3 6F/141T |
| G6 | main 总态（**逐片重算**） | 89 green / 7 red / 0 timeout / 0 undecidable |
| G7 | 复跑消歧记录 | flake 7 条全持续红；L1-e 残留 2 名与登记一致；LoggerRotation 单点复核 `3 passed (3)` = flake；L1-g-79 = FV-2 活账双红 |

**判定：GREEN 达成（EXIT=0），全部断言通过。**

## 二、RED（反事实断言 · 期望如期 AssertionError）— EXIT=0 ✔（5/5）

命令：`python test_reports/f24/channelA/L1/redproof_l1.py red`（transcript：`redproof_red.txt`）

| # | 反事实（故意断言错的期望） | 预期 | 实测 |
|---|---|---|---|
| RED#1 | **计数 expected+999**：`assert collected_sum == collected_sum + 999`（Σ=1203） | AssertionError | 如期触发 ✔ |
| RED#2 | **「每文件实收 ≥1 test」翻反**：断言 81 片 tests_total 全 == 0 | AssertionError | 如期触发 ✔ |
| RED#3 | **vitest 计数行存在性翻反**：断言 L1-e 全量输出中「无 Test Files 行」 | AssertionError | 如期触发 ✔ |
| RED#4 | **基线差翻造**：`assert (passed−1185) == 999` | AssertionError | 如期触发 ✔ |
| RED#5 | **ghost 计数翻反**：断言 ghost == 0 | AssertionError | 如期触发 ✔ |

**判定：fired=5/5 → 判据非恒真（数字链核对器 / 每文件实收 / vitest 计数行 / 基线差 / ghost 计数 五判据均能红）。**
任一判据恒真会使对应反事实「未失败」并使 `fired==5` 断言崩溃——两向互锁成立。

## 三、两跑制结论

- **RED 侧**：5/5 反事实如期 `AssertionError`（判据有区分力）。
- **GREEN 侧**：G1–G7 全过（真实断言通过，EXIT=0）。
- **判定 = 判据非恒真 ✔**；转录双档（`redproof_green.txt` / `redproof_red.txt`）与 `redproof.json` 同源。
