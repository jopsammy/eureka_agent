# invalid · L-08 archived b7 is not exempt

- 用途：归档豁免只放宽 `.anchors/` 历史 ref；archived+structured 但 evidence=origin=b7 仍触发 L-04 + L-08。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/b7",
  "claims": [
    {
      "id": "h02.l08.archived.b7",
      "subject": {
        "kind": "artifact",
        "id": "legacy-h02-b7"
      },
      "claim_type": "closure",
      "asserted_status": "fixture claim",
      "asserted_by": {
        "kind": "agent",
        "actor": "h02-fixture"
      },
      "asserted_at": "2026-10-30T11:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:bdcaef9be5e14f052990fba39e74426c16af22bc63071c9079b0c96608babc45",
      "evidence": [
        {
          "kind": "event",
          "ref": "event:origin=b7:note-2",
          "hash": "sha256:0000000000000000000000000000000000000000000000000000000000000000"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T11:00:00+08:00"
      },
      "valid_until": {
        "dependency": "sha256:0000000000000000000000000000000000000000000000000000000000000000"
      },
      "provenance": "structured"
    }
  ]
}
```
