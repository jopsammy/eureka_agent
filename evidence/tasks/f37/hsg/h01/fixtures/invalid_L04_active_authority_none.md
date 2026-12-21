# invalid_L04_active_authority_none（活跃 claim 不放宽 → L-04）

- 期望判定：`L-04` @ `/claims/0/authority/kind`
- 说明：closure + `authority.kind=none`，但 `status=declared` / `provenance=declared` / 证据非 `.anchors/` → **不满足** `is_archived_legacy`，归档豁免不生效。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l04.active_none",
      "subject": { "kind": "checkpoint", "id": "C-INVALID-L04-ACTIVE" },
      "claim_type": "closure",
      "asserted_status": "已闭合",
      "asserted_by": { "kind": "agent", "actor": "h01-fixture" },
      "asserted_at": "2026-10-30T09:00:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:e50936658777957432e8950c601937215e926d9292cf04cf81cfa54cfd5df26c",
      "evidence": [
        {
          "kind": "report",
          "ref": "test_reports/f37/hsg/h01/REPORT.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        }
      ],
      "authority": { "kind": "none", "actor": "none", "decided_at": "2026-10-30T09:00:00Z" },
      "valid_until": { "seq": 10200 },
      "provenance": "declared"
    }
  ]
}
```
