# invalid_L01_bad_enum（枚举非法 → L-01）

- 期望判定：`L-01` @ `/claims/0/claim_type`（`claim_type="done"` 不在有限枚举内）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l01.enum",
      "subject": {
        "kind": "checkpoint",
        "id": "C-INVALID-L01-B"
      },
      "claim_type": "done",
      "asserted_status": "已闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "h01-fixture"
      },
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:6c9296cefffc88befc9aba69c2488120c7f418656bd58a16986b9fe5e2a2f29c",
      "evidence": [
        {
          "kind": "report",
          "ref": "test_reports/f37/hsg/h01/REPORT.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "fixture-human",
        "decided_at": "2026-10-30T08:30:00Z"
      },
      "valid_until": {
        "seq": 10200
      },
      "provenance": "declared",
      "asserted_at": "2026-10-30T07:50:00Z"
    }
  ]
}
```
