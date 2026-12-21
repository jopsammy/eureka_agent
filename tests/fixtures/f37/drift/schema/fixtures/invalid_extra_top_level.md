# F37 WP1 反例：顶层新增摘要字段 summary

```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "f37/homura-s-gun",
  "summary": "本文件在头部块顶层偷偷加了一层摘要，违反人类裁决②（不引入摘要层）",
  "claims": [
    {
      "id": "f37.wp1.fixture.header.extra-top-level",
      "subject": { "kind": "checkpoint", "id": "f37:drift-repair:wp1:fixture:extra-top-level" },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": { "kind": "agent", "actor": "f37-wp1-leaf-p1" },
      "asserted_at": "2026-11-11T12:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "active",
      "body_hash": "sha256:98efdd9d288297e6e1a261321343e93e23201a742bf2aa1fcc76935baff2911d",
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

正文：本文件在顶层多加 summary 字段，期望被 additionalProperties:false 拒绝，错误可读出为根的额外属性 summary（顶层只允许 schema / scope / claims 三键）。
