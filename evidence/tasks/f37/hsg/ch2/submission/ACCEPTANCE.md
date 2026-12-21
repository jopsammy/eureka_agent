# CH-HSG-2 · 验收测试清单（含红先证）

> 复算入口：`python test_reports/f37/hsg/ch2/submission/tools/validate_submission.py`
> 产物：`validation.json`、`red_first.json`、`manifest.json`。

---

## 一、机器判据（全绿才可送审）

| # | 判据 | 期望 | 实测（2026-11-02） |
|---|---|---|---|
| A-1 | 6 个 schema `Draft7Validator.check_schema` | 6/6 PASS | **6/6 PASS** |
| A-2 | 合法 fixture | 12/12 通过 | **12/12** |
| A-3 | 非法 fixture | 12/12 拒绝，且 **pointer 精确命中** | **12/12**（逐条见 `validation.json.fixtures[].pointers`） |
| A-4 | 真实产物回放：h09 push card | PASS | **PASS** |
| A-5 | 真实产物回放：h09 pull view graph | PASS | **PASS** |
| A-6 | 真实产物回放：live `scopes.yaml`（14 scope） | PASS | **PASS** |
| A-7 | `anchor.schema.json` ≡ H-01 draft（`definitions/properties/required/additionalProperties`） | 等价 | **等价**（仅 `$id/title/$comment` 不同） |
| A-8 | `anchor_adapter` L2/L3 无法声明 `can_affect_closure=true` | 拒绝 | 见 `invalid_01_L2_can_affect`（pointer `/output/can_affect_closure`） |
| A-9 | `signal` card 缺 `action` | 拒绝 | 见 `invalid_01_card_missing_action`（pointer `/cards/0/action`） |
| A-10 | `inconsistency` `status=resolved` 无 `resolution` | 拒绝 | 见 `invalid_02_resolved_without_resolution`（pointer `/resolution`） |
| A-11 | 器械自检 | 6 schema 读入 / 24 fixture 读入 / 3 真实产物 | 全部 > 0（`instrument_self_check`） |
| A-12 | 红先证非恒真 | 3/3 | **3/3**（见 §二） |

---

## 二、红先证（反事实，必须成立）

| 案 | 构造 | 期望 | 实测 |
|---|---|---|---|
| **R-1** | 把 `anchor` schema 的 `definitions.claim.additionalProperties` 改为 `true` | notary 字段夹具**不再被拒** → 判据能感知 schema 放宽 | `violations_under_loose_schema=0` → **detected=true** |
| **R-2** | 取合法 fixture，删除 `claims[0].authority` | 在 `/claims/0/authority` 被拒 | 命中 → **detected=true** |
| **R-3** | 取 live `scopes.yaml`，把 `scopes[0].status` 改成 `frozen` | 在 `/scopes/0/status` 被拒 | 命中 → **detected=true** |

> 器械自检：R-1/R-2/R-3 均基于**实际读入**的 schema/registry 与**实际执行**的校验；非纯文本断言。

---

## 三、落位后必做的追加验收（Geass/主线程）

| # | 项 | 方法 |
|---|---|---|
| B-1 | 落位前后 `public/schema/**` 快照 | 6 文件 sha256 与 `manifest.json` 一致 |
| B-2 | CHANGELOG 条目 | 与 `CHANGELOG_ENTRY.md` 一致（路径替换后） |
| B-3 | H-14 控制面回归 | `python test_reports/f37/hsg/h14/d/tools/recheck_after_ruling.py` → 44/0/0 |
| B-4 | 适配器路径切换（若做） | `adapters/anchor_v1.py:SCHEMA_REL` 指公共路径后，H-06 提取回归 |
| B-5 | 双源漂移防护 | 建议补一条「anchor 内联 evidence 定义 ≡ anchor_evidence 定义」深比较断言（本批 A-2/A-3 已间接覆盖，显式断言列为 CH 后 TODO） |

---

## 四、不做为验收项的内容（防止范围膨胀）

- 不改 `host_protocol`、不改 `ide_panel/**`、不改 `subagent/**`；
- 不提升 `hsg-ui-snapshot/v1` / `h14-practice-snapshot/v1`；
- 不要求 H-14 的 44 篇文档重写；
- 不要求 H-09 输出结构变更（当前样本已通过）。
