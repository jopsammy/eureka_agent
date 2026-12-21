# invalid relation targetting its own claim

```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "fixture.v2.a",
      "subject": {
        "kind": "task",
        "id": "fixture-v2-invalid"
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
      "body_hash": "sha256:dcdf8f2b1500da62a1e8197eb05a496b2daf771b26eba6fc39f78eefb45d7d5a",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/full_authorization/v2_chain/fixtures/staging_v2/evidence_a.txt",
          "hash": "sha256:57d27d0a4aca1f9e88248ea2c9758465bbb49aab82520669e47035ab8a39dec8"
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
      "provenance": "declared",
      "relations": [
        {
          "type": "refines",
          "target": "fixture.v2.a"
        }
      ]
    }
  ]
}
```

Deliberately invalid fixture: target equals the enclosing claim id.
