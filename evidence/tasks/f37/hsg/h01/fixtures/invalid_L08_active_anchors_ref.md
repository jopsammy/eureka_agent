# invalid_L08_active_anchors_ref（活跃 claim 不放宽 → L-08）

- 期望判定：`L-08` @ `/claims/0/evidence/0/ref`
- 说明：活跃 claim（`status=declared` / `provenance=declared`）的 evidence 指向 `.anchors/` 历史文件 → 归档豁免**不生效**，仍是自指/B7 注记引用。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l08.active_anchors",
      "subject": { "kind": "document", "id": "fixtures/invalid_L08_active_anchors_ref.md" },
      "claim_type": "craft",
      "asserted_status": "活跃 claim 引用 .anchors 历史文件",
      "asserted_by": { "kind": "agent", "actor": "h01-fixture" },
      "asserted_at": "2026-10-30T09:02:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:ba98791047551361aa3ae78121bbb87e718e5c3381b54d310487164fee2a5cda",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3a_Case6_anchor-01.json",
          "hash": "sha256:e3d06069b98e5d07328dce16110ac8c4185aeeb73ec1bfe3d3f8d6587532c37e"
        }
      ],
      "authority": { "kind": "gn004", "actor": "fixture-gn004", "decided_at": "2026-10-30T09:03:00Z" },
      "valid_until": { "seq": 10200 },
      "provenance": "declared"
    }
  ]
}
```
