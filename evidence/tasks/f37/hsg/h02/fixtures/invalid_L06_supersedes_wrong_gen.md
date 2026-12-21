# invalid · L-06 supersedes wrong generation

- 用途：L-06 反例（gen3 supersedes 只到 gen1，期望 gen2）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h02.target",
      "subject": {
        "kind": "checkpoint",
        "id": "T-H02-SUP"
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
      "body_hash": "sha256:5075a6363e4747d07f52db74a86c1397aecdc88f61a06b8c6ce7e48232328636",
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
      "id": "h02.cur",
      "subject": {
        "kind": "checkpoint",
        "id": "T-H02-SUP"
      },
      "claim_type": "craft",
      "asserted_status": "fixture claim",
      "asserted_by": {
        "kind": "agent",
        "actor": "h02-fixture"
      },
      "asserted_at": "2026-10-30T11:00:00+08:00",
      "generation": 3,
      "supersedes": "h02.target",
      "status": "declared",
      "body_hash": "sha256:5075a6363e4747d07f52db74a86c1397aecdc88f61a06b8c6ce7e48232328636",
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
