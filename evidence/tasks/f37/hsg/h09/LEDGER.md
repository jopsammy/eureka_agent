# H-09 · Subagent ledger（叶级）

> 本文件只记录 H-09 自身的调度/续接事实，不替代 W4 总台账。
> 叶级子代理在 opencode 中**看不到自身 `task_id`**（`task` 工具结果只回传上级）；故本叶不猜测、不伪造 ID。

| 字段 | 值 |
|---|---|
| 阶段标签 | H-09（W4 · signal_api push/pull + 五视图） |
| `[P]组` | —（单叶；W4 内与 H-08 串行：H-09 依赖 H-08） |
| `subagent_type` | `general` |
| `actual agent id` | `ses_e74423ca4ffeXTtyWwKC0rcWHQ`（GL-0 于 2026-10-30 回填；source = task 工具返回） |
| `source` | 本叶内无 `task` 工具结果可读；按 rules-7 §四/§六 `POST_TASK_ID_GATE` 如实标记缺失 |
| `预期产物` | `signal_api/**`、`views/**` + `test_reports/f37/hsg/h09/**` |
| `第二落点` | `test_reports/f37/hsg/h09/REPORT.md`、`evidence.json`、`push_samples.json`、`pull_samples.json`、`permissions.json`、`authority_gate.json`、`condition_precedence.json`、`combination_scan.json`、`import_modes.json`、`red_first.json`、`selfcheck.json`、`perf.json`、`summary.json` |
| `组级包 / 组级 owner` | —（单叶，无组级契约；W4 addendum P2-4/P2-6/P2-7 为 GL-0 口径） |
| `失败回退点` | 删除 `signal_api/**`、`views/**` 与 `h09/**` 即可回退（未改 core/契约/注册表/H-07/H-08；无外部依赖） |
| `状态` | 叶级完成（自测 PASS；GN-004/人类未审；W4/F37 未闭合） |
| `task_id_used` | —（首次拉起，非续接） |
| `previous_task_id` | — |
| `task_id_result` | 本叶不可见；上级捕获后回填本行 |

## 依赖与边界

- 只读：`core/api.py`、`core/INTERFACES.md`（W4 addendum）、`core/scopes.yaml`（H-04）、`core/{fold,fold_epoch}.py`（H-08）、`core/{state_vector,merkle,scope_order,snapshot,commitment}.py`（H-07a）、`core/{tokens,rollback,valid_until}.py`（H-07b）。
- 本叶写面：`modules/模块13_Homura-s-gun锚点契约/signal_api/**`、`views/**`；`test_reports/f37/hsg/h09/**`。
- 未触碰：`core/api.py`、`core/INTERFACES.md`、`core/scopes.yaml`、`core/__init__.py`、`core/fold*.py`、H-07 文件、`ui/`、`public/`、`.anchors/`、共享核桥、`b7`。
- 未跑 live、未开可见窗、未接产品运行时、未提交 git。

## 运行与复跑

```powershell
python test_reports/f37/hsg/h09/tools/run_h09.py
```

- 结果：`PASS`；119/119 checks；16/16 红先证；≈3.1s（deadline 110s）。
- 产物：`REPORT.md` + 12 份 JSON 证据 + `fixtures/**` + `tools/run_h09.py`。
- G-HSG-W4 修复：P2-1（quorum 注册副本）/ P2-3（views 相对导入）/ P1-1（authority 门）/ r2 P1-2（多原因优先级）/ P1-3（registry 不可读模板）/ r3 守卫收窄（critical+state_unknown 出卡）；同 `task_id` 续接。

## 未闭合项（如实登记）

1. GN-004 独立审查 / 人类裁决未发生；本叶不宣称 W4/F37 闭合。
2. UI（H-10）、双通道（H-11）、收口（H-12）未执行；C-HSG-9/16/19 仅叶级证据具备。
3. push 四边界为库级 API；产品运行时的真实边界调用（live）未接线、未实测。
4. `PushLog` 仅内存；`time` 回滚纪元、`expired_claims` 由调用方传入（本层不做时效语义裁判）。
5. 关键簇 >10 时卡可 >10 行（如 120 叶合成 fixture 28 关键簇 → 29 行），已用 `over_expected/over_reason=critical_retention` 明示；典型 hot 卡实测 ≤9 行。
6. r2/r3 回归：多原因、registry_unavailable、critical+state_unknown 均出卡；2520 组合扫描 **0 例外**（`combination_scan.json`）。
7. H-07b 接口缺口：无（`quorum_ok_for` 包装为 addendum 明文允许；`core/**` 零改动）。
