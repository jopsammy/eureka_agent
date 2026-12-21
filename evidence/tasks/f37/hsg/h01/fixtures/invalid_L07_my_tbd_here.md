# invalid_L07_my_tbd_here（P2-2：`_` 两侧边界 → L-07）

- 期望判定：`L-07` @ `/claims/0/asserted_status`
- 说明：`my_TBD_here` 两侧都是 `_` 分隔符 → token `TBD` 命中。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l07.tbd_underscore",
      "subject": { "kind": "document", "id": "fixtures/invalid_L07_my_tbd_here.md" },
      "claim_type": "craft",
      "asserted_status": "my_TBD_here",
      "asserted_by": { "kind": "agent", "actor": "h01-fixture" },
      "asserted_at": "2026-10-30T10:06:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:79074140be157f7fa8cfeaa659c8ff335eb10768f261b43c66430adda348c4da",
      "evidence": [
        {
          "kind": "report",
          "ref": "test_reports/f37/hsg/h01/REPORT.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        }
      ],
      "authority": { "kind": "gn004", "actor": "fixture-gn004", "decided_at": "2026-10-30T10:07:00Z" },
      "valid_until": { "seq": 10200 },
      "provenance": "declared"
    }
  ]
}
```
