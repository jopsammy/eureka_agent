# invalid · L-06 supersedes key mismatch

- 用途：L-06 反例（supersedes 目标 subject 不同键）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h02.target2",
      "subject": {
        "kind": "checkpoint",
        "id": "C-H02-OLD"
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
      "body_hash": "sha256:17108cbcad3ec96ae4247157ed8b8f1e7ccd86417c7eff21ca1b0c11607efcd2",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/h02/fixtures/evidence_payload.json",
          "hash": "sha256:0498b6313a268c982e4506a1cd0057774f69962ce0735576d2d6675f13637db6"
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
    },
    {
      "id": "h02.cur2",
      "subject": {
        "kind": "checkpoint",
        "id": "C-H02-NEW"
      },
      "claim_type": "craft",
      "asserted_status": "fixture claim",
      "asserted_by": {
        "kind": "agent",
        "actor": "h02-fixture"
      },
      "asserted_at": "2026-10-30T11:00:00+08:00",
      "generation": 2,
      "supersedes": "h02.target2",
      "status": "declared",
      "body_hash": "sha256:17108cbcad3ec96ae4247157ed8b8f1e7ccd86417c7eff21ca1b0c11607efcd2",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/h02/fixtures/evidence_payload.json",
          "hash": "sha256:0498b6313a268c982e4506a1cd0057774f69962ce0735576d2d6675f13637db6"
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
