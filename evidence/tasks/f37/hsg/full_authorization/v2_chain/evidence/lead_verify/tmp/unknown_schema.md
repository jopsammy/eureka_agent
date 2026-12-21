# v2 relation fixture c (no relations)

```anchor-header
{
  "schema": "anchor-header/v9",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "fixture.v2.c",
      "subject": {
        "kind": "task",
        "id": "fixture-v2-c"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合",
      "asserted_by": {
        "kind": "subagent",
        "actor": "d1-fixture-gen"
      },
      "asserted_at": "2026-11-19T10:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:f337621e2d4f4bf2d8e94607026d03b7ffe62e4634d897de5022d11b20e14a27",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/full_authorization/v2_chain/fixtures/staging_v2/evidence_c.txt",
          "hash": "sha256:751ca0def1a3e5b34a76c524206af609623a890cb66156fad562a380d5ad2058"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "human",
        "decided_at": "2026-11-19T09:00:00+08:00"
      },
      "valid_until": {
        "seq": 10
      },
      "provenance": "declared"
    }
  ]
}
```

Fixture C declares no relations. Expected producer projection: relations.state=none with explicit zero counts.
