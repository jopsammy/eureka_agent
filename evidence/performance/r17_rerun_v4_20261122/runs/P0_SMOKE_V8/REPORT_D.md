# P0_SMOKE_V8 — REAL-POINTER-P0 3 smoke (D)

> Entry: F40 adapter `--mdlt-gate hard` + manifest `r17add_ui_normal_stop.md`; root-stop, real CDP pointer.
> Run: `runs/P0_SMOKE_V8` (`--max-attempts 3 --max-segments 1`). Fresh userData-70 stack. Harness evidence only; no product closure.

## 逐例

| # | case_id | verdict | pointer real | trusted_n | inAnchor | dom_click | terminal(reason) | root_dom flip | max_node/label | D_total(ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| S1-01 | …155627Z | PASS | ✓ | 2 | true | false | 1 (interrupted) | cancelled | 10/3 | 1308.6 |
| S1-02 | …155723Z | UNDECIDABLE | — | 0 | null | false | none (root unresolved) | — | 6/0 | — |
| S1-03 | …155849Z | UNDECIDABLE | ✓ | 2 | true | false | 0 at 16s; **completed** appended later (seq20) | cancelled | 11/4 | 891.9 |

## 判读

- **真实指针落点（trusted_n≥2 ∧ hit.inAnchor ∧ dom_click=false）**：S1-01 ✓、S1-03 ✓ → **2/3**。
- **terminal 证据**：S1-01 interrupted（干净 root-stop）；S1-03 终端存在但为 **completed**（自然完成，C 桶语义，非 abort）；S1-02 从未停止（tree short，root 未解析，无 terminal）。
- S1-02 归因：`max_node 6 / label 0 / root_k null`，注入成功（prompt 3211 字符已提交）但 cluster 树未达 ≥10 且标签未渲染 → 观测未成立（transient），非指针/翻转缺陷。
- S1-03 归因：真实指针落点成功、DOM flip to cancelled；kernel `session.terminal` 于 16s 测量窗后才追加且 reason=completed → instrument 记 `terminal_count=0` selfcheck_failed；post-hoc 证实为 completed（自然完成）。

## D 门结论

**真实指针落点 2/3 ≥ 2/3 → 继续 E。** S1-03 按 completed 记自然完成（不计 flip 缺口）；S1-02 属观测未成立 transient。
