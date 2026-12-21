# invalid claim with nine relations

```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "fixture.v2.invalid",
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
      "body_hash": "sha256:6b92fefec9f0396f74470409c02a0421973a1a8444b1cfb2686d32bd9b3f2257",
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
          "type": "supports",
          "target": "fixture.v2.t00"
        },
        {
          "type": "supports",
          "target": "fixture.v2.t01"
        },
        {
          "type": "supports",
          "target": "fixture.v2.t02"
        },
        {
          "type": "supports",
          "target": "fixture.v2.t03"
        },
        {
          "type": "supports",
          "target": "fixture.v2.t04"
        },
        {
          "type": "supports",
          "target": "fixture.v2.t05"
        },
        {
          "type": "supports",
          "target": "fixture.v2.t06"
        },
        {
          "type": "supports",
          "target": "fixture.v2.t07"
        },
        {
          "type": "supports",
          "target": "fixture.v2.t08"
        }
      ]
    }
  ]
}
```

Deliberately invalid fixture: maxItems=8.
