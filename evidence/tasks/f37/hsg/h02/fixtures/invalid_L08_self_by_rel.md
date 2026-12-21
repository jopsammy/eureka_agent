# invalid ? L-08 self by repo-relative path

- ???G-HSG-W2 P1 ????????????? ? L-08?L-03 hash mismatch ?????????

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h02.l08.selfrel",
      "subject": {
        "kind": "checkpoint",
        "id": "T-H02-L08-SELFREL"
      },
      "claim_type": "craft",
      "asserted_status": "fixture claim",
      "asserted_by": {
        "kind": "agent",
        "actor": "h02-fixture"
      },
      "asserted_at": "2026-10-30T11:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:95e4e6cb88e687440dcacf06360599e1ac322de65cf26dd45c86ac84630bd532",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/h02/fixtures/invalid_L08_self_by_rel.md",
          "hash": "sha256:0000000000000000000000000000000000000000000000000000000000000000"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "fixture-human",
        "decided_at": "2026-10-30T11:00:00+08:00"
      },
      "valid_until": {
        "time": "2026-12-31T00:00:00+08:00"
      },
      "provenance": "declared"
    }
  ]
}
```
