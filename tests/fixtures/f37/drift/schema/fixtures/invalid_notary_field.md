# F37 WP1 反例：claim 内写 notary 派生字段 content_hash

```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.wp1.fixture.header.notary-field",
      "subject": { "kind": "checkpoint", "id": "f37:drift-repair:wp1:fixture:notary-field" },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": { "kind": "agent", "actor": "f37-wp1-leaf-p1" },
      "asserted_at": "2026-11-11T12:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "active",
      "body_hash": "sha256:e49a5b0a0c3dbd75e7d8d1875a9d33c724982dc47f8457a0e6d27e3c8af8dd51",
      "content_hash": "sha256:235f2c193892a722494fde027fe45f7c06177e5e83e6f8a974bb7958e521cb67",
      "evidence": [
        {
          "kind": "file",
          "ref": "modules/模块13_Homura-s-gun锚点契约/validators/schemas/anchor_header.schema.json",
          "hash": "sha256:9a586cbf928ee62dbf0b40d7174b470d21a8c003c522834d6813c3a002f7b9f2"
        }
      ],
      "authority": { "kind": "none", "actor": "none", "decided_at": "2026-11-11T12:00:00+08:00" },
      "valid_until": { "time": "2026-12-31T00:00:00+08:00" },
      "provenance": "declared"
    }
  ]
}
```

正文：本文件故意在 claim 内写入 notary 派生字段 content_hash，期望被 additionalProperties:false 拒绝，错误可读出为 claims[0] 的额外属性 content_hash。
