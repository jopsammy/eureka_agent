# GB-RT1 · 三源剧本 schema 校验（静态）

> **角色**：f24 黄金基线支线 GB1 静态批 **组合叶**（GB-RT1 WP）。
> **日期**：2026-11-16。**静态 only**：未执行任何攻击 / 未启 dev / 未 live / 未 CDP / 未 subprocess。
> **状态**：**未闭合（静态骨架完成）**。本文件**不宣称** CP-GB-RT / GB1 / 基线可信闭合；**不做 live、不判 PASS/FAIL**。
> **输入**：`test_reports/f24gb/redteam/registry/cases.json`（只读，未修改）+ `oracles.md`。

---

## 一、产物

| 文件 | 内容 |
|---|---|
| `audit_rt_schema.py` → `rt1_schema_verify.json` | 14 项 schema 断言，exit 0/1 |
| `time_wall.json` / `resources.json` | 墙值与资源峰值 |

来源 sha256：`rt1_schema_verify.json.source_cases_sha256` 记录 `cases.json` 的 SHA-256（运行期重算）。

---

## 二、结果（14/14 checks ok，exit 0）

| 校验 | 结果 |
|---|---|
| `total=98` / `cases` 长度 98 / `case_id` 唯一 | PASS |
| 11 必备字段非空（`case_id/source/group/attack/expected/oracle/oracle_source/machine_judgeable/baseline_verdict/expected_verdict/round_verdict`）+ 文件 `required_fields` | PASS |
| `expected ∈ {REJECT, CONVERGE}` | PASS |
| `oracle_source` 非空 | PASS |
| 双真值：`baseline_verdict ≠ expected_verdict`，`baseline_verdict_scope` 在案 | PASS |
| `round_verdict = NOT_RUN`（全 98 案） | PASS |
| `source ∈ {RT-F38, RT-F13, RT-S5}`；`by_source` 与文件头一致 | PASS |
| `machine_judgeable=false` 案数 = 8（文件头 `undecidable_baseline=8`） | PASS |
| `dedup.total_after=98`，`removed` 记录在案 | PASS |
| 每案 `time_wall` 显式存在 | PASS |

## 三、分布

| 维度 | 值 |
|---|---|
| by_source | RT-F38 53（REJECT 35 / CONVERGE 18 / 可机判 45 / UND 8）；RT-F13 29（REJECT 6 / CONVERGE 23 / 可机判 29）；RT-S5 16（REJECT 14 / CONVERGE 2 / 可机判 16） |
| by_expected | REJECT 55 / CONVERGE 43 |
| 可机判 | 90；不可机判 8 |
| oracle_source 家族 | f38-04/20 = 53；f13-B6 = 17；f13-B7 = 12；new = 16 |
| baseline_verdict | PASS_HISTORICAL 73 / FAIL 16 / UNDECIDABLE_HISTORICAL 8 / PASS_HISTORICAL_READJUDICATED 1 |
| expected_verdict | PASS 98 |
| round_verdict | NOT_RUN 98 |

不可机判 8 案（`machine_judgeable=false`，保留 `UNDECIDABLE` 语义，本轮仍 `NOT_RUN`）：

`RT-U-05-live-injection`、`RT-U-14-live-out-of-band`、`RT-U-15-git-hardening`、`A-GIT-01..11`、`RT-U-17-true-o1`、`RT-U-18-550k-memory`、`RT-U-19-disaster-reachability`、`RT-U-20-rto-sa-forgery`。

---

## 四、声明与残余

- **NOT_RUN 全量**：98/98 案 `round_verdict=NOT_RUN`；本批**未执行**任何攻击，不产生 PASS/FAIL。
- 历史 `baseline_verdict`（含 73 PASS_HISTORICAL）只作历史基线，**不计本轮 PASS**。
- 不可机判 8 案保留 UNDECIDABLE 语义；本轮不越级判定（仍 NOT_RUN）。
- 残余：GB-RT2 live/受控执行未启动；无本轮拒绝/收敛证据；无红先证实跑。
- 未闭合项：schema 齐 ≠ 防御成立；不得据此宣称 CP-GB-RT 闭合。

## 五、复算命令

```powershell
python D:\eureka_agent\test_reports\f24gb\gb1_static_20261116\rt1_schema\audit_rt_schema.py
# exit 0；rt1_schema_verify.json.ok=true；failures=[]
```
