# f30 R1 D3 whitelist extension (W-DEP-PATH)

- target: `D:\eureka_agent\test_reports\f30\b5_copy\brand_whitelist.json`
- sha256 before: `2e1b559bd226274f46209afa2e6ffc087ce5c9284434e79d7893cd6caa67591f` (1299 bytes)
- sha256 after:  `abecb34aa20679137c64b3c550e2c278a156943e5e664bb3e4f6a517ab0d8a1f` (1746 bytes)
- change: entries append-only — added `W-DEP-PATH` (dependency-identifier, line_regex `(?i)@(cherrystudio|kangfenmao)/`)
- untouched: `W-DEP-SCOPE` / `W-LICENSE` (verified deep-equal after parse)
- note: D2 evidence recorded sha256 of the pre-extension version (`2e1b559bd226274f46209afa2e6ffc087ce5c9284434e79d7893cd6caa67591f`); this append is intentional (D3 adds the non-quoted dependency-path form). D2 hash references remain valid for that point in time.

## appended entry

```json
{
  "id": "W-DEP-PATH",
  "category": "dependency-identifier",
  "reason": "依赖命名空间技术标识符的非引号邻接形态（--filter @cherrystudio/...、npm:@cherrystudio/...、node_modules/@cherrystudio/... 等）；替换会破坏依赖解析",
  "path_globs": [
    "**"
  ],
  "pattern_ids": [
    "*"
  ],
  "line_regex": "(?i)@(cherrystudio|kangfenmao)/",
  "status": "active",
  "added": "2026-10-17"
}
```

## unified diff (before -> after)

```diff
--- brand_whitelist.json (before)
+++ brand_whitelist.json (after)
@@ -20,7 +20,17 @@
       "pattern_ids": ["*"],
       "line_regex": "(?i)\\b(copyright|licen[cs]e)\\b|版权",
       "status": "active",
       "added": "2026-10-17"
+    },
+    {
+      "id": "W-DEP-PATH",
+      "category": "dependency-identifier",
+      "reason": "依赖命名空间技术标识符的非引号邻接形态（--filter @cherrystudio/...、npm:@cherrystudio/...、node_modules/@cherrystudio/... 等）；替换会破坏依赖解析",
+      "path_globs": ["**"],
+      "pattern_ids": ["*"],
+      "line_regex": "(?i)@(cherrystudio|kangfenmao)/",
+      "status": "active",
+      "added": "2026-10-17"
     }
   ]
 }
```
