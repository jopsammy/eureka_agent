# T3-1 逐层计数表（严格口径：每层 ≥ 2 条独立证据）

- artifact: `D:\eureka_agent\test_reports\f34\w1\t3_live_layered_20261103\T3\result.json`
- target: `ses_e6173f612ffeuDNjyrW82l3Va0` / depth=2 / subtree_size=3
- required_layers: [0, 1] / missing_layers: [] / under_min_layers: []
- **T3-1 ok = True**（evaluable=True）

| layer | required | sessions | terminated_sessions | arbitration | kernel_terminal | projection | evidence_total | meets_min |
|---|---|---|---|---|---|---|---|---|
| 0 | Y | 1 | 1 | 1 | 1 | 0 | 2 | PASS |
| 1 | Y | 2 | 2 | 2 | 2 | 0 | 4 | PASS |

> excluded（子树外终止，不计证据）: []
> legacy（旧口径 layers>=depth）: {'subtree_terminated_layers': 2, 'required_min': 2, 'ok': True}
