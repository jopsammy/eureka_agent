# F37 WP1 反例：header 与旧 anchor 双载体并存

```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.wp1.fixture.header.dual-carrier",
      "subject": { "kind": "checkpoint", "id": "f37:drift-repair:wp1:fixture:dual-carrier" },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": { "kind": "agent", "actor": "f37-wp1-leaf-p1" },
      "asserted_at": "2026-11-11T12:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "active",
      "body_hash": "sha256:6957aa43e05cae0167949c45d51c93944bd5760661ad26ea2b7a0db9661981af",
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

正文：本文件故意在头部 header 之外再放一个旧载体 anchor 块，期望主码 AH-DUAL（warn 档 warn / enforce 档 block），旧块内容与头部 claim 相同（本 fixture 只判载体层，不判哈希层）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.wp1.fixture.header.dual-carrier",
      "subject": { "kind": "checkpoint", "id": "f37:drift-repair:wp1:fixture:dual-carrier" },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": { "kind": "agent", "actor": "f37-wp1-leaf-p1" },
      "asserted_at": "2026-11-11T12:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "active",
      "body_hash": "sha256:6957aa43e05cae0167949c45d51c93944bd5760661ad26ea2b7a0db9661981af",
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
