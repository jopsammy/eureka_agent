# H-07b · LEDGER

| 字段 | 值 |
|---|---|
| 叶 | f37/homura-s-gun W3 · H-07b（core：能力令牌 / 回滚纪元 / valid_until 求值） |
| subagent_type | `general` |
| actual_agent_id | `ses_e74ecf35fffeyvhFFC3JDqufu5`（GL-0 于 2026-10-30 回填；source = task 工具返回） |
| source | 待拉起方回填（`task` 工具返回的 `task_id` 字段） |
| 写面（实际） | `modules/模块13_Homura-s-gun锚点契约/core/tokens.py`、`core/rollback.py`、`core/valid_until.py`、`test_reports/f37/hsg/h07/b/**`（本轮仅改 `core/rollback.py` + `h07/b/**`） |
| 第二落点 | 本文件 + `test_reports/f37/hsg/h07/b/REPORT.md` |
| 状态 | 叶级交付完成（证据具备；含 H-07a content_hash 单源联调）；**H-07b / H-07 / W3 / F37 未闭合** |
| C-HSG-13 | **证据具备，待 GL-0 集成 + GN-004 签收** |
| H-07a 集成 | **已完成（同 task_id 续接）**：`rollback.py` 调用 `CommitmentBuilder.build`；7/7 新世代样本相等；无双源 |
| 未做 | 未提交 git；未跑 live；未写 `public/**`、`.anchors/**`、`core/api.py`、`core/INTERFACES.md`、`core/__init__.py`、`core/scopes.yaml`、`core/fold*`、`h07/a`、共享核/桥/b7；未接入产品运行时 |
| 下一步 | GL-0 集成 → H-07a content_hash 口径对齐 → GN-004 独立复核 → C-HSG-13 验收 |

## 证据索引

| 文件 | 内容 |
|---|---|
| `summary.json` | 总判定 PASS（tokens/rollback/valid_until/red_first/integration_h07a/performance/self_check） |
| `tokens_results.json` | 14/14 案，70 步 |
| `rollback_results.json` | 8/8 案；受影响 `[A,B,C,E]`；新 gen A2/B2/C2/E3；stale target 拒绝、历史世代保留 |
| `valid_until_results.json` | 24/24 案（含 4097 依赖护栏） |
| `red_first.json` | 10/10 两跑红先证 |
| `integration_h07a.json` | **7/7 回滚新世代**与 `CommitmentBuilder.build` 逐字段相等、verify=True；单源 `core.commitment` |
| `performance.json` | tokens 1449.629ms；rollback 126.988ms/300 叶（含 300 次 build）；valid_until 149.292ms/20000 次（负载敏感） |
| `self_check.json` | 21/21；保护面（含 `commitment.py`）哈希前后一致；无双源 |
| `fixtures/tokens_cases.json` | 令牌 fixtures（14 案） |
| `fixtures/rollback_graph.json` | 回滚依赖图 + 7 epoch + 预期 |
| `fixtures/valid_until_cases.json` | 时效 fixtures（23 案） |
| `tools/check_h07b.py` | 机判编排（GREEN + RED 两跑） |

## 复跑命令

```powershell
python "D:\eureka_agent\test_reports\f37\hsg\h07\b\tools\check_h07b.py"
```

退出码 0 = 全绿；1 = 有失败（失败明细打印到 stdout）。
