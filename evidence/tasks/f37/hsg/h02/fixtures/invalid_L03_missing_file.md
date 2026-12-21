# invalid · L-03 missing evidence file

- 用途：L-03 反例（证据文件不存在）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h02.l03.missing",
      "subject": {
        "kind": "checkpoint",
        "id": "T-H02-L03-MISSING"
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
      "body_hash": "sha256:3c0c6e3eaea7d812569f047448bb81a0b02a725339c713b4343710471d053c4f",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/h02/fixtures/does_not_exist_evidence.json",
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
