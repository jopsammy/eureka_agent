# invalid_L07_xxx_placeholder（既有 token 回归 → L-07）

- 期望判定：`L-07` @ `/claims/0/asserted_status`
- 说明：`XXX-PLACEHOLDER` 既有 token 仍须拒绝（P2-2 改动后回归）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l07.xxx_placeholder",
      "subject": { "kind": "document", "id": "fixtures/invalid_L07_xxx_placeholder.md" },
      "claim_type": "craft",
      "asserted_status": "XXX-PLACEHOLDER",
      "asserted_by": { "kind": "agent", "actor": "h01-fixture" },
      "asserted_at": "2026-10-30T10:08:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:3be116b5f57f1355a6f9017f328f90010567a04e9448827340ea12d869791358",
      "evidence": [
        {
          "kind": "report",
          "ref": "test_reports/f37/hsg/h01/REPORT.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        }
      ],
      "authority": { "kind": "gn004", "actor": "fixture-gn004", "decided_at": "2026-10-30T10:09:00Z" },
      "valid_until": { "seq": 10200 },
      "provenance": "declared"
    }
  ]
}
```
