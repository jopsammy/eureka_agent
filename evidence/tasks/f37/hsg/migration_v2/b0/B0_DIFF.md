# B0_DIFF — v1 source → v2 staging (format + relations only)

> Range: `test_reports/f37/hsg/h14/documents/{s1-activation,s2-b-delegation,s3a-power-control}.md`
> → `test_reports/f37/hsg/migration_v2/b0/staging/*.md`
> Builder: `b0/b0_builder.py` (stdlib, deterministic). Sources are read-only; nothing under `.trae/` or `public/` was written.

## 1. Per-document equality table

| doc | source sha256 | staging sha256 | bytes (src → dst) | declared body_hash | body bytes equal | 14 claim fields identical |
|---|---|---|---|---|---|---|
| s1-activation | `c4dd5c4e6476d1ba…b8c193b055d` | `55f98ee29c7229c2…9e8ba2e1f` | 6796 → 6819 | `4bdd33c96a5de7ee…4e38c089` | yes | yes |
| s2-b-delegation | `bee79b9d7c0f2089…0b708fa7d93` | `83c9fea29348478c…48ba386195` | 6403 → 6426 | `d9dead8c80056be8…d11c6b05` | yes | yes |
| s3a-power-control | `9bad2a4ab41b7042…060c38ad` | `194f4d5f5a53ebd8…ff19d0c68` | 7097 → 7324 | `e93ee6aab4b9ef7e…b8f3bae68` | yes | yes |

The byte growth is entirely inside the fenced block (pretty-printed v2 JSON + `relations`).

## 2. Header diff (the only changed region)

### s1-activation / s2-b-delegation

```diff
-  "schema": "anchor-header/v1",
+  "schema": "anchor-header/v2",
...
       "provenance": "declared"
+      ,"relations": []
     }
```

(Writer emits `"provenance": "declared",` + `"relations": []`; shown collapsed.)

### s3a-power-control

```diff
-  "schema": "anchor-header/v1",
+  "schema": "anchor-header/v2",
...
-      "provenance": "declared"
+      "provenance": "declared",
+      "relations": [
+        { "type": "depends_on", "target": "h14.task.s1-activation" },
+        { "type": "depends_on", "target": "h14.task.s2-b-delegation" }
+      ]
     }
```

## 3. What is explicitly *not* changed

- `generation` stays `3`; `status` stays `closed`; `authority` stays `human`/`human+gn004`; `evidence[]` byte-identical (4 items each); `supersedes`, `asserted_*`, `valid_until`, `provenance`, `subject`, `claim_type` all verbatim.
- Document body outside the fenced block is byte-identical to the source (verified as raw UTF-8 bytes, LF).
- `body_hash` is not rewritten to fit new bytes — it is *recomputed and required to equal* the source value.
- No derived edges (`part_of` / `at_time` / `owned_by` / `shares_source`), no self-target, ≤ 8 relations.
- `s1` / `s2` carry an explicit empty `relations: []`.

## 4. Relation basis (s3a only)

| edge | target claim | basis |
|---|---|---|
| `depends_on` | `h14.task.s1-activation` | `.trae/specs/s3a-power-control/spec.md:31` |
| `depends_on` | `h14.task.s2-b-delegation` | `.trae/specs/s3a-power-control/spec.md:31` |

Line 31 (verbatim, `sha256:e95d8855…ac1dd1` of the spec file):

> 上游依赖阶段：S1（能动，已闭合——2026-08-11 GN-004 T3 CAUTION-PASS 定稿）；S2（不忘，已闭合——2026-08-13 人类闭合审查全通过）；S2-b（委派显式展示，已闭合——2026-08-13）

Both targets resolve to claim ids actually present in this staging batch. No other relation is proposed.
