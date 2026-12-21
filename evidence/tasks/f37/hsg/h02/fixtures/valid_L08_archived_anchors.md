# valid · L-08 archived legacy .anchors exemption

- 用途：L-04/L-08 归档豁免正例（closure + archived + structured + .anchors/ file + authority none）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/b7",
  "claims": [
    {
      "id": "h02.l08.archived",
      "subject": {
        "kind": "artifact",
        "id": "legacy-h02-archived"
      },
      "claim_type": "closure",
      "asserted_status": "当前不可判定",
      "asserted_by": {
        "kind": "agent",
        "actor": "h02-fixture"
      },
      "asserted_at": "2026-10-30T11:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:8a097f30992e8c4a92f64667b30e440531d1858c3360e699eeb58ad81b5d4a7a",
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
