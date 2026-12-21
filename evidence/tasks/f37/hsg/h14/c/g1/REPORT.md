# H-14c · g1 文档生成报告

> **角色**：F37 · H-14c 叶 g1（文档生成）
> **生成器**：`test_reports/f37/hsg/h14/c/tools/gen_documents.py`（只读，未修改）
> **清单**：`test_reports/f37/hsg/h14/c/assignments.json` → `groups.g1.slugs`（12 个，未增删）
> **写面**：`test_reports/f37/hsg/h14/documents/<g1 slug>.md` + `test_reports/f37/hsg/h14/c/g1/**`（无越界写入）

---

## 一、工程过程

| # | 动作 | 命令 / 产物 | 结果 |
|---|---|---|---|
| 1 | 读清单与生成器 | `assignments.json`、`gen_documents.py`、`h01/draft/anchor.schema.json` | 12 slug 确认 |
| 2 | 建组目录 | `test_reports/f37/hsg/h14/c/g1/` | 已建（此前不存在） |
| 3 | 生成 12 篇 | `python gen_documents.py --group g1 --manifest .../c/g1/gen_result.json` | exit 0，`count=12` |
| 4 | 机械核验 A（H-01） | `check_h01.py --files <12 绝对路径> --json-out .../c/g1/h01.json` | exit 0，`verdict=PASS` |
| 5 | 机械核验 B（H-02） | `anchor_validate.py <12 绝对路径> --timeout 60 --json-out .../c/g1/h02.json` | exit 0，`verdict=PASS` |
| 6 | 器械自检 | `python .../c/g1/selfcheck.py` → `selfcheck.json` | `verdict=PASS` |
| 7 | 红先证（两跑） | `check_h01.py --files tmp/s0-preparation.md` / `--files documents/s0-preparation.md` | RED exit 1 / GREEN exit 0 → `red_first.json` |
| 8 | 本报告 | `.../c/g1/REPORT.md` | — |

生成器输出摘要（`gen_result.json`）：`kind_counts{closure:9, evidence:3}`、`family_counts{state:10, structural:1, craft:1}`、`authority_kind_counts{human:11, gn004:1}`、`support_counts{supported:11, asserted:1}`。

### 生成文件清单（12 篇，绝对路径）

1. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\s0-preparation.md`
2. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\s1-activation.md`
3. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\s2-b-delegation.md`
4. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\s2-continuity.md`
5. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\s3a-power-control.md`
6. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\s3b-idempotency-branch.md`
7. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\s3b-independent-review.md`
8. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\s5-finalization.md`
9. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\converge-s3a-runtime.md`
10. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\converge-s45-unified.md`
11. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\converge-s45-render-alignment.md`
12. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\unfreeze-tune-anchor-purification.md`

---

## 二、交接状态

**已完成（本叶范围内闭合）**：12/12 文档生成 → 双校验器 PASS → 器械自检 PASS → 红先证成立（RED-ESTABLISHED）。

**未闭合 / 移交上游**：
- 本叶**不做**跨文档 L-06（generation 单调性 / supersedes 目标）与跨组一致性裁定——属 lead / 后续 H 项。
- `g1` 之外的 32 篇不属于本叶（g2/g3/g4），本叶未触碰其目录与文件。
- 生成器只读约束下发现的**任何**输出异常均未绕过；本轮未发现需上报的生成器异常（见 §四）。

---

## 三、最终结果（证据计数）

### 3.1 计数

| 指标 | 期望 | 实测 | 判定 |
|---|---|---|---|
| 文档存在 | 12 | **12** | ✅ |
| `^```anchor$` 行总数 | 12 | **12** | ✅ |
| 每篇恰 1 个 anchor 块 | 12 | **12** | ✅ |
| 每篇 `claims` 长度 = 1 | 12 | **12** | ✅ |
| `body_hash` 与自算（去整块 + LF 归一 + UTF-8 sha256）逐篇相等 | 12 | **12** | ✅ |
| `evidence` ref 存在且哈希 = 真实字节 sha256 | 36 | **36 全通过（坏 0）** | ✅ |

### 3.2 两校验器结论

| 校验器 | 命令要点 | verdict | files | claims | violations |
|---|---|---|---|---|---|
| H-01 `check_h01.py` | `--files <12 abs paths> --json-out c/g1/h01.json` | **PASS** | 12 | — | **0**（逐篇 0） |
| H-02 `anchor_validate.py` | `<12 abs paths> --timeout 60 --json-out c/g1/h02.json` | **PASS** | 12 | 12 | **0**（`block=0`、`hash_recomputations=36`、wall≈121ms） |

### 3.3 器械自检（`selfcheck.json`）

- `docs_exist=12/12`、`fence_total=12`、`docs_with_exactly_one_fence=12`、`docs_with_claims_1=12`、`docs_with_body_hash_equal=12`、`evidence_refs_checked=36`、`evidence_refs_bad=[]`、`errors=[]`。
- **verdict = PASS**。观测动作确实发生（逐篇 `block/claims/body_hash/evidence` 实算，非仅转述校验器）。

### 3.4 红先证（`red_first.json`）

- 变异：`s0-preparation.md` 复制到 `c/g1/tmp/`，在**闭合 fence 之后**追加一行普通文字（anchor 块字节不变）。
- **RED**（变异副本）：`check_h01.py --files c/g1/tmp/s0-preparation.md` → **exit 1**，`verdict=FAIL`，命中规则 **`H01-BODYHASH`**（`/claims/0/body_hash`，declared `84a6df…` vs computed `a11bc3…`）。
- **GREEN**（原文件）：同工具 → **exit 0**，`violations=0`，`verdict=PASS`。
- 块完整性对照：副本与原件的**声明** `body_hash` 完全相同（`sha256:84a6df79…`），证明变异只动了正文、未动 anchor 块 ⇒ **判据有区分力，非恒真**；**红成立（RED-ESTABLISHED）**。

### 3.5 产物索引（均在 `test_reports/f37/hsg/h14/c/g1/`）

`gen_result.json`、`h01.json`、`h02.json`、`selfcheck.py`、`selfcheck.json`、`red_first.json`、`red_first_tmp.json`、`red_first_orig.json`、`tmp/s0-preparation.md`、`REPORT.md`。

---

## 四、异常 / 偏离清单

**无。** 说明：
- 生成器、`check_h01.py`、`anchor_validate.py`、schema 草案均**只读**，未修改。
- 未触碰 `.trae/**`、`.eureka/**`、`.anchors/**`、`public/**`、`modules/**`、`cherry-studio-v1.9/**`、其它组目录。
- 未手改任何生成产物正文（`body_hash` 全等即证）。
- 未启 dev / live / 共享核桥 / git / 网络；单次命令均 <5min；无循环装置；无 `node.exe` 调用。

---

## 五、三值状态

**g1 文档生成 = 已闭合**（12/12 生成、双校验器 PASS、器械自检 PASS、红先证成立、无异常）。

> 注：本叶只对本组文档的**生成与机械合法性**负责；task 语义闭合裁定不在本叶权威内（见 §二 未闭合项）。
