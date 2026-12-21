# H-03b direct card fixture

Evidence: spec.md (real sha256).

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h03b.card.supported",
      "subject": {
        "kind": "checkpoint",
        "id": "H-03b-card-supported"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "eureka"
      },
      "asserted_at": "2026-10-30T10:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:5ae492fd39f5e9906b537d7ae50c32ab3d768656bcfb94c0fd1eb2b294ff81ac",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f37-homura-s-gun/spec.md",
          "hash": "sha256:7ed7416d501a8d638fc4e1237693dc4990cdbbc4dfd34c1e7344dc00dfdd4a9d"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "jopsa",
        "decided_at": "2026-10-30T10:05:00+08:00"
      },
      "valid_until": {
        "seq": 20000
      },
      "provenance": "declared"
    },
    {
      "id": "h03b.card.unverified",
      "subject": {
        "kind": "checkpoint",
        "id": "H-03b-card-unverified"
      },
      "claim_type": "craft",
      "asserted_status": "当前不可判定",
      "asserted_by": {
        "kind": "agent",
        "actor": "eureka"
      },
      "asserted_at": "2026-10-30T10:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:5ae492fd39f5e9906b537d7ae50c32ab3d768656bcfb94c0fd1eb2b294ff81ac",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f37-homura-s-gun/spec.md",
          "hash": "sha256:7ed7416d501a8d638fc4e1237693dc4990cdbbc4dfd34c1e7344dc00dfdd4a9d"
        }
      ],
      "authority": {
        "kind": "rule_engine",
        "actor": "validator",
        "decided_at": "2026-10-30T10:05:00+08:00"
      },
      "valid_until": {
        "seq": 20000
      },
      "provenance": "declared"
    }
  ]
}
```
