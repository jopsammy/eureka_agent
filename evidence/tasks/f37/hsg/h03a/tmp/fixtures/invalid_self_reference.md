# H-03a invalid-write fixture

Hamilton-style mechanical probe.

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h03a.inv.selfref",
      "subject": {
        "kind": "checkpoint",
        "id": "C-H03a-inv-selfref"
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
      "evidence": [
        {
          "kind": "file",
          "ref": "invalid_self_reference.md",
          "hash": "sha256:0000000000000000000000000000000000000000000000000000000000000000"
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
      "provenance": "declared",
      "body_hash": "sha256:38b150173efbb7a1bac06d5d7d36f0d95e3a18fa6d7d8a300eff8d0e42286ab3"
    }
  ]
}
```
