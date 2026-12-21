# valid - L-08 same basename different path

- Purpose: G-HSG-W2 P1 positive fixture. Document basename is REPORT.md; evidence points to REPORT.md in a different directory (same basename, different path, real hash) -> must NOT be treated as self-reference.

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h02.l08.samebase",
      "subject": {
        "kind": "checkpoint",
        "id": "T-H02-L08-SAMEBASE"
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
      "body_hash": "sha256:a80cc0d3402215963024937d0c192958dbcaddafd130f99df3a31bafa4cea294",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/h02/fixtures/other/REPORT.md",
          "hash": "sha256:e412593e532e290e07b3bb827fd04e92a142b079954d7e325fe739118bf6eca2"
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
