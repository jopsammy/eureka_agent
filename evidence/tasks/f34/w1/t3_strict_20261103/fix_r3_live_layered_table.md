# T3-1 逐层计数表（严格口径：每层 ≥ 2 条独立证据）

- artifact: `D:\eureka_agent\test_reports\f34\w1_live\fix_r3_live\T3\result.json`
- target: `ses_e61ea0e5cffe6DWsy16C5j1NW1` / depth=2 / subtree_size=3
- required_layers: [0, 1] / missing_layers: [] / under_min_layers: [1]
- **T3-1 ok = False**（evaluable=True）

| layer | required | sessions | terminated_sessions | arbitration | kernel_terminal | projection | evidence_total | meets_min |
|---|---|---|---|---|---|---|---|---|
| 0 | Y | 1 | 1 | 1 | 1 | 1 | 3 | PASS |
| 1 | Y | 2 | 0 | 0 | 0 | 0 | 0 | FAIL |

> excluded（子树外终止，不计证据）: ['ses_e61e9b8c6ffetU21kUmDO7tWVP']
> legacy（旧口径 layers>=depth）: {'subtree_terminated_layers': 1, 'required_min': 2, 'ok': False}
