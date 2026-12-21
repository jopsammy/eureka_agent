# F37 WP1 合法头部样张

```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.wp1.fixture.header.valid",
      "subject": { "kind": "checkpoint", "id": "f37:drift-repair:wp1:fixture:valid" },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": { "kind": "agent", "actor": "f37-wp1-leaf-p1" },
      "asserted_at": "2026-11-11T12:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "active",
      "body_hash": "sha256:408ff1e886a3b90708465222569d0e309cebe5457014519e6fae12a2aef2c3b9",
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

正文：本文件是 f37 漂移修复 WP1 的 schema 正例样张，仅用于结构断言（14 必填齐全、顶层三键、无 notary 字段），不承载任何治理语义，也不代表任何闭合。
