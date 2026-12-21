# Archive fixture

Archived legacy claim copied outside the archive path.

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/b7",
  "claims": [
    {
      "id": "f37.wp2.archive_positive",
      "subject": {
        "kind": "checkpoint",
        "id": "f37:drift:wp2:archive_positive"
      },
      "claim_type": "closure",
      "asserted_status": "未闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "f37-wp2-leaf-p2"
      },
      "asserted_at": "2026-11-11T12:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:739e502004da9bda166dec80891aaaf64312b7681e4e8a2f021bd14d5a5c0b6a",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/b8_d1_step6.json",
          "hash": "sha256:85c0a7994e1bca5f9754e1f244bb4d3eb998442f4efe260bdccfdae5698482c1"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T09:40:27+08:00"
      },
      "valid_until": {
        "dependency": "sha256:85c0a7994e1bca5f9754e1f244bb4d3eb998442f4efe260bdccfdae5698482c1"
      },
      "provenance": "structured"
    }
  ]
}
```
