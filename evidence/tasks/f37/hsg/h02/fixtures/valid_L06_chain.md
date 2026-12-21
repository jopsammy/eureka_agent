# valid · L-06 generation chain

- 用途：L-06 正例（同键 gen1 -> gen2，supersedes 指向上一代）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h02.chain.a",
      "subject": {
        "kind": "checkpoint",
        "id": "T-H02-CHAIN"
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
      "body_hash": "sha256:1b545bb1c8952bbcae8e6f92bbab7415a87770c781779454d1b3e3811f3c7714",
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
      "id": "h02.chain.b",
      "subject": {
        "kind": "checkpoint",
        "id": "T-H02-CHAIN"
      },
      "claim_type": "craft",
      "asserted_status": "fixture claim",
      "asserted_by": {
        "kind": "agent",
        "actor": "h02-fixture"
      },
      "asserted_at": "2026-10-30T11:00:00+08:00",
      "generation": 2,
      "supersedes": "h02.chain.a",
      "status": "declared",
      "body_hash": "sha256:1b545bb1c8952bbcae8e6f92bbab7415a87770c781779454d1b3e3811f3c7714",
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
