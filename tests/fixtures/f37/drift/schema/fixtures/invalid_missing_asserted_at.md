# F37 WP1 反例：缺必填字段 asserted_at

```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.wp1.fixture.header.missing-asserted-at",
      "subject": { "kind": "checkpoint", "id": "f37:drift-repair:wp1:fixture:missing-asserted-at" },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": { "kind": "agent", "actor": "f37-wp1-leaf-p1" },
      "generation": 1,
      "supersedes": null,
      "status": "active",
      "body_hash": "sha256:43f4b2a0ccaa9c0267d419294dca8912c7bf325300900fb5403c367639ee90af",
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

正文：本文件故意删除 claim 的 asserted_at（14 必填之一），期望被 anchor-header/v1 schema 精确拒绝，错误可读出为 claims[0] 缺 required 字段 asserted_at。
