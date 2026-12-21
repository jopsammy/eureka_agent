# CH-HSG-2 落位 RUNBOOK（public/schema/anchor/）

> 适用：`ch-hsg2-anchor-v1-20261102` 获人类批准后。**本文件是动作清单，不是执行记录**；本 lane 未写 `public/`。
> 落位裁定（已定）：**家族子目录** `public/schema/anchor/`，**保留 `.interface.json` 后缀**。
> 预演证据：`dry_run.json`（全 PASS）。

---

## 一、落位前（Geass 侧）

| # | 动作 | 产出 |
|---:|---|---|
| P1 | 记录 `public/schema/**` 全量 sha256 快照 + `CHANGELOG.md` sha256 | `presnap_sha256.json` |
| P2 | 校验送审包 `manifest.json` 的 6 个 sha256 与实际文件一致 | 哈希核对表 |
| P3 | 跑 `python test_reports/f37/hsg/ch2/submission/tools/validate_submission.py` | `validation.json` PASS + `red_first.json` PASS |

## 二、落位（Geass 单写 public/）

| # | 动作 | 说明 |
|---:|---|---|
| L1 | 创建 `public/schema/anchor/` | 新目录 |
| L2 | 写入 6 文件（内容 = `submission/schema/*`，**逐字节**） | `anchor.schema.json`、`anchor_evidence.schema.json`、`anchor_scope.schema.json`、`inconsistency.schema.json`、`signal.schema.json`、`anchor_adapter.interface.json` |
| L3 | 在 `public/schema/CHANGELOG.md` 顶部粘贴 `CHANGELOG_ENTRY.md`（替换 `<PATH>` 为 `schema/anchor`） | 版本 1.0.0 |
| L4 | 记录 `post_sha256.json`（6 文件 + CHANGELOG） | 留痕 |

## 三、落位后（代码/工具切换）

| # | 动作 | 精确位置 | 说明 |
|---:|---|---|---|
| S1 | **`SCHEMA_REL` 一行切换** | `modules/模块13_Homura-s-Gun锚点契约/adapters/anchor_v1.py:11`：`SCHEMA_REL = "test_reports/f37/hsg/h01/draft/anchor.schema.json"` → `"public/schema/anchor/anchor.schema.json"` | dry-run 已证明 `load_contract()` 两路径契约完全等价（required/fields/enums） |
| S2 | H-01 工具默认 schema 切换 | `test_reports/f37/hsg/h01/tools/check_h01.py:41` `SCHEMA_PATH` → 公共路径（或保留 draft 并断言字节等价） | 不切则「0 violations」仍只对 draft |
| S3 | H-02 校验器默认 schema 切换 | `modules/模块13…/validators/anchor_validate.py` `DEFAULT_SCHEMA` → 公共路径 | 同上 |
| S4 | 双源漂移防护 | 建议加一条断言：`public/schema/anchor/anchor.schema.json` 的 `definitions.claim` ≡ 内联 evidence 定义 ≡ `anchor_evidence.schema.json` | 防两处文本漂移 |

## 四、落位后回归

| # | 命令 | 期望 |
|---:|---|---|
| R1 | `python test_reports/f37/hsg/h14/d/tools/recheck_after_ruling.py --refresh-on-drift` | 44/44、H-01 0、H-02 0、coverage 44/44、fold A/B true、`verdict=PASS`；记录新 as-of |
| R2 | `python test_reports/f37/hsg/ch2/submission/tools/validate_submission.py` | 6/6 + 12+12 + 3 真实产物 + 等价性 PASS |
| R3 | `python test_reports/f37/hsg/h02/tools/check_h02.py`（H-02 自检套件） | 0 回归（夹具仍 8 规则双跑） |
| R4 | `python test_reports/f37/hsg/ch2/landing/tools/dry_run_landing.py` | 仍 PASS（`sim_public` 可由 public 复制替代） |
| R5 | `python modules/模块13…/ui/h14_snapshot.py --selfcheck` | PASS（快照不受契约路径影响，仅作旁证） |

> **R1/R2 必须绑定同一 as-of 并写入 CP-F37-SYS**；落位后「0 violations」改为「对 public 契约成立」。

## 五、回滚

1. 删除 `public/schema/anchor/`（6 文件）与 CHANGELOG 条目；
2. `SCHEMA_REL` / H-01 / H-02 默认路径切回 draft；
3. 重跑 R1/R2 确认回到落位前状态；
4. 留痕（`.trae/documents/`）。

> 全新增、零存量消费者 → 回滚无数据影响（详见 `submission/ROLLBACK.md`）。

## 六、dry-run 已证明什么（`dry_run.json`）

| 项 | 结果 |
|---|---|
| `sim_public/schema/anchor/` 6 文件 vs 提交包 | **逐字节相等**（6/6） |
| 校验器指向 staged 路径 | **PASS**（24 fixture：12/12 + 12/12；真实产物 3/3；红先证 PASS） |
| `load_contract(公共路径)` vs `load_contract(draft)` | **required/fields/enums 全等** |
| 44 篇真实文档按 staged anchor schema | **44/44 通过** |
| live `scopes.yaml` 按 staged scope schema | **PASS**（14 scope） |
| 红先证 | 篡改 staged 文件 → 哈希不等（检出）；收紧 `scope.maxLength=5` → 44 篇全部违规（检出） |

## 七、未证明 / 残余

- doc 未做 `public/` 实际写入（不可在本 lane 做）。
- 未验证其他潜在消费者（当前 0 个已知）。
- `anchor_evidence` 与 anchor 内联 evidence 的双源漂移防护尚未加断言（S4 建议）。
