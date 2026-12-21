# T3-1 逐层计数表（严格口径：每层 ≥ 2 条独立证据）

- artifact: `D:\eureka_agent\test_reports\f34\w1_live\retry_20261103\T3\v4_f34_t3_20261103_013544.json`
- target: `ses_e62ab4c09ffePKJJlOfIWS694J` / depth=2 / subtree_size=2
- required_layers: [0, 1] / missing_layers: [] / under_min_layers: [0, 1]
- **T3-1 ok = False**（evaluable=True）

| layer | required | sessions | terminated_sessions | arbitration | kernel_terminal | projection | evidence_total | meets_min |
|---|---|---|---|---|---|---|---|---|
| 0 | Y | 1 | 0 | 0 | 1 | 0 | 1 | FAIL |
| 1 | Y | 1 | 0 | 0 | 0 | 0 | 0 | FAIL |

> excluded（子树外终止，不计证据）: []
> legacy（旧口径 layers>=depth）: {'subtree_terminated_layers': 0, 'required_min': 2, 'ok': False}
