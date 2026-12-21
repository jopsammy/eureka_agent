# cross-doc L-07 · TODO_value B

- 用途：跨文档 L-07 正例 B（与 A 共享占位 token 指纹）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h02.xdoc.b",
      "subject": {
        "kind": "checkpoint",
        "id": "T-H02-XDOC-B"
      },
      "claim_type": "craft",
      "asserted_status": "TODO_value",
      "asserted_by": {
        "kind": "agent",
        "actor": "h02-fixture"
      },
      "asserted_at": "2026-10-30T11:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:d9df9a06a083b7b54822685c3531cf43cafc96a334b27ef3f73383c51f203862",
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
