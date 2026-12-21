# v2 relation fixture b (refines + unresolved depends_on)

```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "fixture.v2.b",
      "subject": {
        "kind": "task",
        "id": "fixture-v2-b"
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
      "body_hash": "sha256:5951f65c2586d39ed1ae2357237e28592ed2b983cf0d72b8225926326bdd790e",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/full_authorization/v2_chain/fixtures/staging_v2/evidence_b.txt",
          "hash": "sha256:c4d09b0db75e61838e4ee9b164faf9a2f66f0b712949be1f59022ee7b9859a23"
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
        },
        {
          "type": "depends_on",
          "target": "fixture.v2.zzz",
          "unresolved": true
        }
      ]
    }
  ]
}
```

Fixture B refines A and depends on a target that is deliberately outside this fixture set (unresolved:true, never guessed).
