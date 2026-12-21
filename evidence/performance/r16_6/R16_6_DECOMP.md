# R16.6 · DECOMP（D_total 花在哪）

> **状态：代表树未取到有效样本 ⇒ 产品分解 `UNDECIDABLE`。** 仅 micro 2-node pilot 有分解值（器械/口径校验用，非产品结论）。

## 1. 恒等式（逐样本，主判据）

```
D_total   = A_main + B_render
A_main    = t_frame_emit − t_decide
B_render  = t_ui − t_frame_emit
D_commit  = t_commit − t_store_post
D_DOM_MO  = t_ui − t_commit
D_DOM_paint = t_paint_raf − t_commit      (observer ON)
t_paint_ind = 独立截图首个像素变化 − t_commit (上界)
```

micro pilot：`|D_total − (A_main+B_render)|` **max = 0.0ms**（7+7 valid）。

## 2. micro 2-node pilot 分解（非产品基线）

| 臂 | n | `D_total` | `A_main` | `B_render` | `D_commit` | `D_DOM_MO` | `D_DOM_paint` | other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C0-OFF | 7 | 599.9 | 123.3 | 412.9 | 177.9 | 259.5 | — (observer off) | 0.0 |
| C0-ON | 7 | 417.2 | 110.1 | 345.3 | 180.1 | 181.1 | 408.7 | 0.0 |

观察（仅 pilot，不外推）：
- `D_DOM_MO` 在 2-node 树仍 ~181–260ms，与 R16.5 的 197.1 同量级 ⇒ **不是树规模单独决定**（与 R16.5「树规模排除为主因」一致）。
- `D_commit` ~178–180ms，占 `D_total` 约 30–43%。
- `D_DOM_paint`（ON）408.7 vs `D_DOM_MO` 181.1 ⇒ **post-MO gap ≈ 227.6ms**，与 R16.5 的 224.7ms 同量级；**paint 有效性仍未自检**（B1d 未跑）。

## 3. 代表树分解

| 项 | 值 |
|---|---|
| `node_count` / `label_count` | 12 / 6（门 PASS） |
| `D_total` / `A_main` / `B_render` / `D_commit` / `D_DOM_*` | **null（样本未成立）** |
| 失败点 | 注入后新 child 未在 UI 出现（`ui_anchor_zero`），`t_ui` 无值 |
| 器械判定 | `UNDECIDABLE`（不得报产品红/绿） |

## 4. INSTR 字段（H-5）

| 字段 | micro live | 说明 |
|---|---|---|
| `root_commit_count` / `subtree_commit_count` | `null + instr_off` | B1f 未跑（`--instr` 默认 off） |
| `notify_sources` | `null + instr_off` | 同上 |
| `commit_seq` | `null + instr_off` | 产品 `__f02seq` 仍需实测；R16.5 为 D-T2 |
| `instrument_seq` | `null + instr_off` | 器械序号（非产品 seq） |
| `runId` / `terminalId` | `null + truth_db_not_queried` | micro 未传 `--truth-db`（参数已支持，B1f 会传 arm truth DB） |
| `registry_listener_invocations` | `null + registry_listener_invocations_not_readonly_observable` | 只读不可得 |

**语义纪律**：缺失一律 `null + reason`，未写 0（redfirst 已覆盖「缺失不得读 0」）。

## 5. 结论

- micro pilot 证明：器械、恒等式、observer OFF/ON 口径、invalid 分层可运行。
- 产品级分解（代表树）**未取得**；`D_total`/`A_main`/`B_render`/`D_commit`/`D_DOM` 在 12-node 树上仍为 `null`。
- 不得用 micro 的 599.9 或 R16.5 的 481.8 冒充 R16.6 可信 `D_total`。
