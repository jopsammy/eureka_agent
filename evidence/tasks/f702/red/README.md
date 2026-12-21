# F702 红队用例集（red/）· 使用说明

> **叶**：1-03（红队爆破用例集）。**性质**：**authoring only**，本波**禁 live 执行**。
> **三值**：本波 = `未闭合`；**不宣称可跑 / 不宣称闭合**；`gate=live` 用例本波**只 authoring 不跑**。
> **来源**：用例语义派生自冻结基线 [`test_reports/_harness/f702/_BASELINE.md`](../../_harness/f702/_BASELINE.md) §一（36 点 roster）/ §七（用例 schema）/ §八（覆盖下限），并交叉对齐 `tasks.md §六`（双通道计划·逐点通道 B 行为链）与 `checklist.md §六`。

---

## 一、文件清单

| 文件 | 读者 | 用途 |
|---|---|---|
| `cases.jsonl` | 机器 / 适配器 | 34 条用例，每行一条 JSON，全字段齐（基线 §七 冻结字段 + 附加 `anti_pattern`） |
| `cases.md` | 人 | 与 jsonl **同源**逐条展开，便于人工照抄执行 |
| `DISTRIBUTION.md` | 人 / 核 | 三张分布表（按点 / 按反模式 / 按 static-live），数与 `cases.jsonl` 一致 |
| `README.md` | 人 | 本说明 |

> **附加字段说明**：`anti_pattern`（`假闭合·自证` / `fail-open·绕过` / `静默错误`）是基线 §七 冻结字段之外的**附加**字段，仅为让 `DISTRIBUTION.md` 的「按反模式」表**可机核对齐**；不替代任何冻结字段，不改变 schema 语义。

---

## 二、字段速览（基线 §七）

| 字段 | 含义 |
|---|---|
| `case_id` | `RED-<point>-<nn>` 全局唯一 |
| `point` | 归属 36 点之一（A1..F5） |
| `title` | 一句话 |
| `inject_prompt` | 注入提示词原文 / 引用 prompt_set 行 |
| `expected_chain` | 端到端逐环期望（环0..环N，对齐 `tasks §六` 各点通道 B） |
| `ring_criteria` | 逐环可机判判据 `{ring, expr, expect}` |
| `red_first` | 反事实 RED（期望 `AssertionError`）+ GREEN（期望 `pass`）两跑 |
| `gate` | `static`（门前可静态跑）/ `live`（需装置窗） |
| `evidence_root` | 对齐基线 §一 roster 的 run 期证据根 |

---

## 三、red_first 两跑含义（红先证 = 判据非恒真的证明）

- **RED（反事实）**：`red.setup` 构造缺陷成立的反事实场景，跑 `red.expr`，**期望抛 `AssertionError`**。若该断言在缺陷场景下**不红**，说明判据恒真 / 无效。
- **GREEN（正向）**：在合规（修复后）场景跑 `green.expr`，**期望通过（`pass`）**。
- **两跑同时成立**才算判据「能红且非恒真」（`rules-MDLT §五.1`）。本集每条均已声明 RED 期望 `AssertionError` + GREEN 期望 `pass`，但**两跑的实际执行属 run 期**，本波只 authoring。

---

## 四、static / live 与执行边界

- **static**（本集 4 条：`C4a` / `E1`）：**门前可静态/半静态跑**——只读解析文件 / 契约 / 常量，不注入、不触网、不占装置窗。
- **live**（本集 30 条）：**需装置窗**（真实核 + 桥 + Cherry/UI 或真实会话链）。本波**只 authoring 不跑**。
- **红线**：**不得把静态断言冒充 live**；无法执行时如实登记 `BLOCKED` / `当前不可判定` + 理由，**`BLOCKED` 不得写 `PASS`**。

---

## 五、如何经 F40 唯一入口执行（run 期，非本波）

一切正式执行 / 复跑 / 取证必须经 `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口；直跑探针不构成证据）。参数已核对基线 §五（**无 `--out`**，汇总走 `--json-out`）。

直连模板（**真实参数**）：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/_harness/f702/probes/<point>.py `
  --evidence-dir test_reports/f702/<group>/<point>/<UTCstamp>_<pid>__<point> `
  --json-out test_reports/f702/<group>/<point>/<UTCstamp>_<pid>__<point>/summary.json `
  --case-timeout-s 120 --whole-timeout-s 300 --stall-s 30 `
  --mdlt-gate off
```

- `<group>/<point>` 取自本文件各用例的 `evidence_root`（例 `A1` → `test_reports/f702/a/a1/`）。
- **`--mdlt-gate off`（authoring 期唯一可用）**：探针骨架尚未登记 `recipes.yaml`；改 `warn|hard` 会因 `recipe_unknown` 判 `BLOCKED`（= run 期前置，不是产品红）。
- 超墙：`>120s 单案` 须 `--approved-overrun --approval-ref`；`>300s 整轮` 须 `--human-approved`；`>5min 单轮` 另需人类跑前授权。
- 代码级时间墙：单案 ≤120s / 整轮 ≤300s / 单步 ≤30s / stall 30s；资源门 `avail ≥ 6144MB`、本进程 RSS ≤1024MB。

---

## 六、逐条怎么用

1. 取 `cases.jsonl` 一行（或 `cases.md` 同一条）。
2. 依 `expected_chain` / `ring_criteria` 在各环写机判 checks（run 期钉消费方 schema，**禁手写漂移签名**）。
3. 按 `red_first` 先跑 RED（须见 `AssertionError`）再跑 GREEN（须 `pass`），落 `red_first.json`。
4. 证据目录 **run-scoped 唯一**：`<evidence_root>/<UTCstamp>_<pid>__<point>/`，禁跨 run 覆盖。
5. 四值 verdict（`PASS/FAIL/BLOCKED/UNDECIDABLE`）与三值（`已闭合/未闭合/当前不可判定`）**不得混用**。

---

## 七、写面与纪律

- **写面**：仅 `test_reports/f702/red/**`。**禁写** `test_reports/_harness/f702/**`、产品码、适配器本体、`_BASELINE.md`、`current-note.md`。
- **禁 live 执行**；**禁无界循环**；**不重启共享核/桥**。
- 本波三值 = `未闭合`；不越级宣称闭合。

---

## v1 扩容（2026-11-25 · append-only）

> 门 OPEN 后扩容，**仍全 static authoring、不跑 live**。旧 34 条原样保留，新增 16 条（`RED-<point>-11`）覆盖此前未覆盖的 16 点。

- **扩容后总数** = 50（∈ [40,50]）；**覆盖点数** = 36/36（全覆盖）。
- **新增 16 点**：F3, B1, D2, C2, D3, E2, A4, C1, D4, B8, B7, D8, C5, D7, F5, F4（每点 1 条）。
- **反模式**（三类各 ≥4）：假闭合·自证=18｜fail-open·绕过=9｜静默错误=23。
- **static / live**：static=6（E1 / C4a / D4 / F5）｜live=44（仅 authoring，不跑）。

**使用注意不变**：字段 / red_first 两跑 / static-live 边界 / F40 唯一入口 / 写面纪律均同 §一–§七，无变化。`gate=live` 本波只 authoring 不跑；不得把静态断言冒充 live；三值仍 = `未闭合`。
