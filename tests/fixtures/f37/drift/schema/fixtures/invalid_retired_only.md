# F37 WP1 反例：只有旧 anchor 载体（活跃 claim）

本文档没有 anchor-header 块，只有文末的旧 `anchor` 块。

期望主码 AH-RETIRED（warn 档 warn / enforce 档 block），且 AH-MISSING 记入 also[]（被主码优先级抑制，不双报为主码）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.wp1.fixture.header.retired-only",
      "subject": { "kind": "checkpoint", "id": "f37:drift-repair:wp1:fixture:retired-only" },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": { "kind": "agent", "actor": "f37-wp1-leaf-p1" },
      "asserted_at": "2026-11-11T12:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "active",
      "body_hash": "sha256:d75fbde626992db10fad1bff5dc8892bcd10a99b9aaf82178432b1fb2224cb29",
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
