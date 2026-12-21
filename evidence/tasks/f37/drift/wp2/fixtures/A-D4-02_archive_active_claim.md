# Archive fixture

Same shape but status=active (must not be exempt).

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/b7",
  "claims": [
    {
      "id": "f37.wp2.archive_active",
      "subject": {
        "kind": "checkpoint",
        "id": "f37:drift:wp2:archive_active"
      },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "f37-wp2-leaf-p2"
      },
      "asserted_at": "2026-11-11T12:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "active",
      "body_hash": "sha256:d31585b964dbf648e2959924a7823540e23ab04d9a52c7a405eb31848d926546",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/drift/wp2/fixtures/evidence_payload.json",
          "hash": "sha256:b74fcc069046e88e82a1ee4379bd6c3858d6fc9e3b74de7913379593bf3e0d1c"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-11-11T12:00:00+08:00"
      },
      "valid_until": {
        "time": "2026-12-31T00:00:00+08:00"
      },
      "provenance": "declared"
    }
  ]
}
```
