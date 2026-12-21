# FC12 判据镜像对账

> 由 `fc12_reconcile.py --mode report` 生成；正本 = `gn004-eurekaspec-review/references/判据执行卡.md`，审查视图 = 仪器 `SKILL.md`，自检视图 = `kongming-spec-forge/SKILL.md`。

| 判据ID | 正本条文 sha256[:8] | 审查视图存在 | 自检视图存在 | 摘要一致 | 判定 |
|---|---|---|---|---|---|
| SP-01 | 7f296891 | Y | Y | Y | PASS |
| SP-02 | fbf6afdb | Y | Y | Y | PASS |
| SP-03 | a268be89 | Y | Y | Y | PASS |
| SP-04 | fb42c943 | Y | Y | Y | PASS |
| SP-05 | 23c2d5f2 | Y | Y | Y | PASS |
| SP-06 | 63c2761c | Y | Y | Y | PASS |
| SP-07 | 6f317178 | Y | Y | Y | PASS |
| SP-08 | c135b985 | Y | Y | Y | PASS |
| SP-09 | b88cbb6f | Y | Y | Y | PASS |

差异清单：（空）
镜像范围违规：（无）

## 红先证（对账器自身可红）

| 跑 | 对象 | 期望 | 实测 | 证据 |
|---|---|---|---|---|
| RED | 变异副本 `fixtures/p1_selfcheck_mutated.md`（SP-01 摘要被改：「无知识黑洞」→「无明显遗漏」） | `AssertionError`（断言差异清单为空） | AssertionError 已触发，差异数 = 1 | `fc12_redgreen_red.json` |
| GREEN | 真实三件 | 差异清单为空、9 条全 PASS | 差异数 = 0，9 条 PASS | `fc12_redgreen_green.json` |

> 复算：`python fc12_reconcile.py --mode red --p1 fixtures/p1_selfcheck_mutated.md` → RED_CONFIRMED；`python fc12_reconcile.py --mode green` → GREEN_CONFIRMED。
