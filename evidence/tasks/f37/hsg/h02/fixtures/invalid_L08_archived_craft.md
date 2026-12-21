# invalid · L-08 P2-1 claim_type gate

- 用途：P2-1 门（archived + structured + .anchors/ 但 claim_type=craft → 不豁免，L-08）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/b7",
  "claims": [
    {
      "id": "h02.l08.craft",
      "subject": {
        "kind": "artifact",
        "id": "legacy-h02-craft"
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
      "status": "archived",
      "body_hash": "sha256:6bf1d3831a36008dea86b26a0a1ae54400a3e1429735f3ba1d768f4d955929ee",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/E28_r2_webfetch-repro.json",
          "hash": "sha256:d333eb90acd9dab077a394f6a5387c7af6bb55f1feaaacb53e64d760de6cb2b8"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T11:00:00+08:00"
      },
      "valid_until": {
        "dependency": "sha256:d333eb90acd9dab077a394f6a5387c7af6bb55f1feaaacb53e64d760de6cb2b8"
      },
      "provenance": "structured"
    }
  ]
}
```
