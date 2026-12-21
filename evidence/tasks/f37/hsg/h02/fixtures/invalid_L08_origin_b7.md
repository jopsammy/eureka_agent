# invalid · L-08 origin=b7 evidence

- 用途：L-08 反例（origin=b7 注记不得作为证据；event ref 不参与 L-03 文件校验）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h02.l08.b7",
      "subject": {
        "kind": "checkpoint",
        "id": "T-H02-L08-B7"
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
      "body_hash": "sha256:ac30240785162eefb25680a329daddf1e65efe20c90ab839c4d2bb31168eecd4",
      "evidence": [
        {
          "kind": "event",
          "ref": "event:origin=b7:note-1",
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
