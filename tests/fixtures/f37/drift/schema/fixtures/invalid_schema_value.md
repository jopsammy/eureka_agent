# F37 WP1 反例：schema 值写成 anchor/v1

```anchor-header
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.wp1.fixture.header.schema-value",
      "subject": { "kind": "checkpoint", "id": "f37:drift-repair:wp1:fixture:schema-value" },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": { "kind": "agent", "actor": "f37-wp1-leaf-p1" },
      "asserted_at": "2026-11-11T12:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "active",
      "body_hash": "sha256:6fffc72963fe88c5899ca316122b1084c80cf9b4c7b123d5db834d36cb7166ed",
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

正文：本文件故意把 discriminator 写成 anchor/v1（旧载体值），期望命中 AH-SCHEMA，错误 pointer 可读出为 /schema 的 const 不符。
