# invalid_archive_exempt_requires_structured（archived 但 provenance=declared → 豁免不生效）

- 期望判定：**同时** `L-04` @ `/claims/0/authority/kind` 与 `L-08` @ `/claims/0/evidence/0/ref`
- 说明：`status=archived` + `authority.kind=none` + `.anchors/` ref 看起来像归档，但 `provenance=declared` → `is_archived_legacy(claim)` 为假，**豁免不生效**（归档豁免必须五项同时成立）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/b7",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.exempt.declared",
      "subject": { "kind": "other", "id": "not-a-legacy-archive" },
      "claim_type": "closure",
      "asserted_status": "archived 但 provenance 不是 structured",
      "asserted_by": { "kind": "agent", "actor": "h01-fixture" },
      "asserted_at": "2026-10-30T09:04:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:2fe192a029b22101779fbb18062adf46646234669203abf7f60788913abf7bbf",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3a_Case6_anchor-01.json",
          "hash": "sha256:e3d06069b98e5d07328dce16110ac8c4185aeeb73ec1bfe3d3f8d6587532c37e"
        }
      ],
      "authority": { "kind": "none", "actor": "none", "decided_at": "2026-10-30T09:04:00Z" },
      "valid_until": { "dependency": "sha256:e3d06069b98e5d07328dce16110ac8c4185aeeb73ec1bfe3d3f8d6587532c37e" },
      "provenance": "declared"
    }
  ]
}
```
