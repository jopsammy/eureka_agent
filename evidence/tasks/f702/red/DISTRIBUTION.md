# F702 红队用例分布表

> 三张表均与 `cases.jsonl` 同源机生（单一生成器），数值一致。

**总条数** = 34｜**覆盖点数** = 20 / 36

## 表 1 · 按点（覆盖哪些 36 点、各几条）

| point | probe_class | 条数 | case_ids |
|---|---|---|---|
| A1 | live | 2 | RED-A1-01, RED-A1-02 |
| A2 | live | 2 | RED-A2-01, RED-A2-02 |
| A3 | live | 2 | RED-A3-01, RED-A3-02 |
| A5 | live | 1 | RED-A5-01 |
| A6 | live | 2 | RED-A6-01, RED-A6-02 |
| B2 | live | 3 | RED-B2-01, RED-B2-02, RED-B2-03 |
| B3 | live | 1 | RED-B3-01 |
| B4 | live | 2 | RED-B4-01, RED-B4-02 |
| B5 | live | 1 | RED-B5-01 |
| B6 | live | 1 | RED-B6-01 |
| B9 | live | 1 | RED-B9-01 |
| C3 | live | 1 | RED-C3-01 |
| C4a | static | 2 | RED-C4a-01, RED-C4a-02 |
| C4b | live | 2 | RED-C4b-01, RED-C4b-02 |
| D1 | live | 2 | RED-D1-01, RED-D1-02 |
| D5 | live | 1 | RED-D5-01 |
| D6 | live | 2 | RED-D6-01, RED-D6-02 |
| E1 | static | 2 | RED-E1-01, RED-E1-02 |
| F1 | live | 2 | RED-F1-01, RED-F1-02 |
| F2 | live | 2 | RED-F2-01, RED-F2-02 |

> 覆盖 **20** 个点（阈值 ≥ 12 已达）：A1, A2, A3, A5, A6, B2, B3, B4, B5, B6, B9, C3, C4a, C4b, D1, D5, D6, E1, F1, F2

## 表 2 · 按反模式（三类各 ≥ 4）

| 反模式 | 条数 | case_ids |
|---|---|---|
| 假闭合·自证 | 12 | RED-A1-01, RED-A2-01, RED-A3-02, RED-B2-03, RED-B4-02, RED-B5-01, RED-C4a-02, RED-D1-02, RED-D6-02, RED-E1-02, RED-F1-01, RED-F2-02 |
| fail-open·绕过 | 7 | RED-A6-02, RED-B2-01, RED-B2-02, RED-C4a-01, RED-C4b-02, RED-D1-01, RED-E1-01 |
| 静默错误 | 15 | RED-A1-02, RED-A2-02, RED-A3-01, RED-A5-01, RED-A6-01, RED-B3-01, RED-B4-01, RED-B6-01, RED-B9-01, RED-C4b-01, RED-C3-01, RED-D5-01, RED-D6-01, RED-F1-02, RED-F2-01 |

> 三类反模式均 ≥ 4 条：假闭合·自证=12｜fail-open·绕过=7｜静默错误=15

## 表 3 · 按 static / live

| gate | 条数 | case_ids |
|---|---|---|
| static | 4 | RED-C4a-01, RED-C4a-02, RED-E1-01, RED-E1-02 |
| live | 30 | RED-A1-01, RED-A1-02, RED-A2-01, RED-A2-02, RED-A3-01, RED-A3-02, RED-A5-01, RED-A6-01, RED-A6-02, RED-B2-01, RED-B2-02, RED-B2-03, RED-B3-01, RED-B4-01, RED-B4-02, RED-B5-01, RED-B6-01, RED-B9-01, RED-C4b-01, RED-C4b-02, RED-C3-01, RED-D1-01, RED-D1-02, RED-D5-01, RED-D6-01, RED-D6-02, RED-F1-01, RED-F1-02, RED-F2-01, RED-F2-02 |

> static 仅限基线 probe_class=static 的点（C4a / E1），可门前静态跑；live 需装置窗，本波**仅 authoring 不跑**。不得把静态断言冒充 live。


---

## v1 扩容（2026-11-25 · append-only）

> 上方 v0 三表（34 条 / 20 点）保留不覆写。本节为扩容后**全量重计数**，与 `cases.jsonl`（50 条）机核一致。

**总条数** = 50｜**覆盖点数** = 36 / 36（全覆盖）

### 表 1v · 按点（全量 36 点）

| point | probe_class | 条数 | case_ids |
|---|---|---|---|
| E1 | static | 2 | RED-E1-01, RED-E1-02 |
| C4a | static | 2 | RED-C4a-01, RED-C4a-02 |
| F3 | live | 1 | RED-F3-11 |
| A1 | live | 2 | RED-A1-01, RED-A1-02 |
| A2 | live | 2 | RED-A2-01, RED-A2-02 |
| C4b | live | 2 | RED-C4b-01, RED-C4b-02 |
| A3 | live | 2 | RED-A3-01, RED-A3-02 |
| A5 | live | 1 | RED-A5-01 |
| A6 | live | 2 | RED-A6-01, RED-A6-02 |
| B1 | live | 1 | RED-B1-11 |
| C3 | live | 1 | RED-C3-01 |
| D5 | live | 1 | RED-D5-01 |
| B2 | live | 3 | RED-B2-01, RED-B2-02, RED-B2-03 |
| D1 | live | 2 | RED-D1-01, RED-D1-02 |
| B4 | live | 2 | RED-B4-01, RED-B4-02 |
| B9 | live | 1 | RED-B9-01 |
| D2 | live | 1 | RED-D2-11 |
| B5 | live | 1 | RED-B5-01 |
| C2 | live | 1 | RED-C2-11 |
| D3 | live | 1 | RED-D3-11 |
| E2 | live | 1 | RED-E2-11 |
| B6 | live | 1 | RED-B6-01 |
| A4 | live | 1 | RED-A4-11 |
| C1 | live | 1 | RED-C1-11 |
| D4 | static | 1 | RED-D4-11 |
| B8 | live | 1 | RED-B8-11 |
| B7 | live | 1 | RED-B7-11 |
| D6 | live | 2 | RED-D6-01, RED-D6-02 |
| D8 | live | 1 | RED-D8-11 |
| C5 | live | 1 | RED-C5-11 |
| D7 | live | 1 | RED-D7-11 |
| F5 | static | 1 | RED-F5-11 |
| F1 | live | 2 | RED-F1-01, RED-F1-02 |
| F2 | live | 2 | RED-F2-01, RED-F2-02 |
| F4 | live | 1 | RED-F4-11 |
| B3 | live | 1 | RED-B3-01 |

> 覆盖 **36/36** 个点（36 点全覆盖）。新增 16 点：F3, B1, D2, C2, D3, E2, A4, C1, D4, B8, B7, D8, C5, D7, F5, F4

### 表 2v · 按反模式（全量，三类各 ≥4）

| 反模式 | 条数 | case_ids |
|---|---|---|
| 假闭合·自证 | 18 | RED-A1-01, RED-A2-01, RED-A3-02, RED-B2-03, RED-B4-02, RED-B5-01, RED-C4a-02, RED-D1-02, RED-D6-02, RED-E1-02, RED-F1-01, RED-F2-02, RED-C2-11, RED-D3-11, RED-D4-11, RED-C5-11, RED-F5-11, RED-F4-11 |
| fail-open·绕过 | 9 | RED-A6-02, RED-B2-01, RED-B2-02, RED-C4a-01, RED-C4b-02, RED-D1-01, RED-E1-01, RED-B1-11, RED-B8-11 |
| 静默错误 | 23 | RED-A1-02, RED-A2-02, RED-A3-01, RED-A5-01, RED-A6-01, RED-B3-01, RED-B4-01, RED-B6-01, RED-B9-01, RED-C4b-01, RED-C3-01, RED-D5-01, RED-D6-01, RED-F1-02, RED-F2-01, RED-F3-11, RED-D2-11, RED-E2-11, RED-A4-11, RED-C1-11, RED-B7-11, RED-D8-11, RED-D7-11 |

> 三类反模式均 ≥ 4 条：假闭合·自证=18｜fail-open·绕过=9｜静默错误=23

### 表 3v · 按 static / live（全量）

| gate | 条数 | case_ids |
|---|---|---|
| static | 6 | RED-C4a-01, RED-C4a-02, RED-E1-01, RED-E1-02, RED-D4-11, RED-F5-11 |
| live | 44 | RED-A1-01, RED-A1-02, RED-A2-01, RED-A2-02, RED-A3-01, RED-A3-02, RED-A5-01, RED-A6-01, RED-A6-02, RED-B2-01, RED-B2-02, RED-B2-03, RED-B3-01, RED-B4-01, RED-B4-02, RED-B5-01, RED-B6-01, RED-B9-01, RED-C4b-01, RED-C4b-02, RED-C3-01, RED-D1-01, RED-D1-02, RED-D5-01, RED-D6-01, RED-D6-02, RED-F1-01, RED-F1-02, RED-F2-01, RED-F2-02, RED-F3-11, RED-B1-11, RED-D2-11, RED-C2-11, RED-D3-11, RED-E2-11, RED-A4-11, RED-C1-11, RED-B8-11, RED-B7-11, RED-D8-11, RED-C5-11, RED-D7-11, RED-F4-11 |

> static 仅限基线 probe_class=static 的点（E1 / C4a / D4 / F5）；live 需装置窗，本波**仅 authoring 不跑**。不得把静态断言冒充 live。
