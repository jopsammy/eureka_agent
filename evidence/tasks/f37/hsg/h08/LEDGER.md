# H-08 · Subagent ledger（叶级）

> 本文件只记录 H-08 自身的调度/续接事实，不替代 W4 总台账。
> 叶级子代理在 opencode 中**看不到自身 `task_id`**（`task` 工具结果只回传上级）；故本叶不猜测、不伪造 ID。

| 字段 | 值 |
|---|---|
| 阶段标签 | H-08（W4 · 星座折叠：聚类 / 有界格 fold / delta-epoch / hot-cold / 关键簇 / authority 门） |
| `[P]组` | —（单叶；W4 内与 H-09 串行：H-09 依赖 H-08） |
| `subagent_type` | `general` |
| `actual agent id` | `ses_e745bbb36ffeKWk5264hLagJRp`（GL-0 于 2026-10-30 回填；source = task 工具返回） |
| `source` | 本叶内无 `task` 工具结果可读；按 rules-7 §三/§四 `POST_TASK_ID_GATE` 如实标记缺失 |
| `预期产物` | `core/fold.py`、`core/fold_epoch.py` + `test_reports/f37/hsg/h08/**` |
| `第二落点` | `test_reports/f37/hsg/h08/REPORT.md`、`evidence.json`、`fold_replay.json`、`red_first.json`、`selfcheck.json`、`perf.json`、`summary.json` |
| `组级包 / 组级 owner` | —（单叶，无组级契约；W4 addendum P2-6/P2-7 与复审 P1-1/P2-2/P2-4 为 GL-0 口径） |
| `失败回退点` | 删除 `core/fold.py`、`core/fold_epoch.py` 与 `h08/**` 即可回退（未改契约/注册表/H-07 core；无外部依赖） |
| `状态` | 叶级完成（自测 PASS 131/131；P1-1/P2-2/P2-4 同 ID 续接修复；GN-004/人类未审；W4/F37 未闭合） |
| `task_id_used` | `ses_e745bbb36ffeKWk5264hLagJRp`（续接同一 `task_id`，按上级指令；source = 上级回填 ID） |
| `previous_task_id` | — |
| `task_id_result` | 本叶不可见；上级捕获后回填本行 |

## 续接记录

| 轮次 | 触发 | 续接方式 | 改动 | 结果 |
|---|---|---|---|---|
| R0 | 初始交付 | 首次拉起 | `core/fold.py` / `core/fold_epoch.py` + h08 证据 | PASS 103/103；60/60 fold==replay；12/12 红先证 |
| R1 | **G-HSG-W4 复审 P1-1（authority 门）+ P2-2（registry 不可读）+ P2-4（hot 口径）** | **同一 `task_id` 续接**（按上级指令；本叶仍不可见真实 ID，使用上级回填 `ses_e745bbb36ffeKWk5264hLagJRp`） | 只改 `core/fold.py` / `core/fold_epoch.py` + h08 证据/报告 | PASS 131/131；60/60 fold==replay；15/15 红先证；authority 正反 + registry 不可读 + hot 不变量全绿 |

## 依赖与边界

- 只读：`core/api.py`、`core/INTERFACES.md`、`core/scopes.yaml`（H-04）、`core/{state_vector,merkle,scope_order,commitment,snapshot}.py`（H-07a）、`core/{tokens,rollback,valid_until}.py`（H-07b）。
- 本叶写面：`modules/模块13_Homura-s-gun锚点契约/core/fold.py`、`core/fold_epoch.py`；`test_reports/f37/hsg/h08/**`。
- 未触碰：`core/api.py`、`core/INTERFACES.md`、`core/scopes.yaml`、`core/__init__.py`、H-07 五文件、`signal_api/`、`views/`、`ui/`、`public/`、`.anchors/`、共享核桥、`b7`。
- 未运行 live、未开可见窗、未提交 git。

## 运行与复跑

```powershell
python test_reports/f37/hsg/h08/tools/run_h08.py
```

- 结果：`PASS`，131/131 checks，60/60 fold==replay，15/15 红先证，≈8.5s（deadline 110s）。
- 产物：`REPORT.md` + 6 份 JSON 证据 + `fixtures/**`（7 份）+ `tools/run_h08.py`。

## 未闭合项（如实登记）

1. GN-004 独立审查 / 人类裁决未发生；本叶不宣称 W4/F37 闭合。
2. `meaning + action`、push/pull 五视图属 H-09，未实现；H-09 必须读 `card.status`/`cluster.critical`，不得仅凭 `V/S` 判 OK。
3. 根算法沿用 H-07a `MerkleDAG`（P2-6）；其追加成本未优化，不在本叶权限内（见 REPORT §七）。
4. `(I,V,C,S)` 仍是 H-07a 的 claim 级投影；authority 门由 fold 的 critical/`status`/`nominal` 执行（见 REPORT §2.2/§2.5）。
5. registry 不可读时全簇 critical（`scope:registry_unavailable`）——是否允许该状态下继续 push 由 H-09/人类决定。
6. 通道 B（MDLT）未跑（属 H-11）。

