# valid_03 · legacy archived（合法；L-04/L-08 归档豁免 + L-07 合法词表）

- 用途：P1 清障后的合法 fixture #3，证明 legacy 86 强并入 `anchor/v1` 的口径可机械通过。
- scope：`f37/b7`（legacy 线，注册表命中；**不新增** `f37/b7-legacy`）。
- 形态：`status=archived` + `provenance=structured` + `evidence.kind=file`（`ref=.anchors/...`）+ `authority={kind:none,actor:"none",decided_at=asserted_at}` + `valid_until.dependency` = 证据 sha256。
- 关键：`asserted_status` 含合法词 **`legacy_placeholder`**（62 桶名）→ L-07 **不得误报**；`.anchors/` 历史 ref → L-08 豁免；closure 的 `authority.kind=none` → L-04 豁免。
- 归档 claim 永远不进活跃集；豁免只影响 L-04/L-08，不产生 SUPPORTED。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/b7",
  "claims": [
    {
      "id": "f37.b7.legacy.p62-01",
      "subject": { "kind": "other", "id": "legacy-anchor-p62-01" },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（62 桶；只读归档，不重新声明为新状态）",
      "asserted_by": { "kind": "agent", "actor": "legacy-classifier" },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:be78c54b18cbd46a5460f57b4b321acd8c51eb1264f4728c8de55e11bb8daf57",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/E28_r2_webfetch-repro.json",
          "hash": "sha256:d333eb90acd9dab077a394f6a5387c7af6bb55f1feaaacb53e64d760de6cb2b8"
        }
      ],
      "authority": { "kind": "none", "actor": "none", "decided_at": "2026-10-30T07:40:00Z" },
      "valid_until": {
        "dependency": "sha256:d333eb90acd9dab077a394f6a5387c7af6bb55f1feaaacb53e64d760de6cb2b8"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.unbacked-01",
      "subject": { "kind": "other", "id": "legacy-anchor-unbacked-01" },
      "claim_type": "evidence",
      "asserted_status": "legacy_unbacked（12 桶；零账本事件，只读隔离）",
      "asserted_by": { "kind": "agent", "actor": "legacy-classifier" },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:be78c54b18cbd46a5460f57b4b321acd8c51eb1264f4728c8de55e11bb8daf57",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/b8_d1_step6.json",
          "hash": "sha256:85c0a7994e1bca5f9754e1f244bb4d3eb998442f4efe260bdccfdae5698482c1"
        }
      ],
      "authority": { "kind": "none", "actor": "none", "decided_at": "2026-10-30T07:40:00Z" },
      "valid_until": {
        "dependency": "sha256:85c0a7994e1bca5f9754e1f244bb4d3eb998442f4efe260bdccfdae5698482c1"
      },
      "provenance": "structured"
    }
  ]
}
```
