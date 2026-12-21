# F37 WP1 反例：header 块前有正文段落

本文档在标题之后先写了一段人读前言，然后才放声明块。

这违反 AH-POS-3：剥掉 front matter 与首个 H1、跳过空行后，第一个非空行必须是 header 块的开 fence。

```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.wp1.fixture.header.position",
      "subject": { "kind": "checkpoint", "id": "f37:drift-repair:wp1:fixture:position" },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": { "kind": "agent", "actor": "f37-wp1-leaf-p1" },
      "asserted_at": "2026-11-11T12:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "active",
      "body_hash": "sha256:235c3d317e8878aaa6a062ce497eccfa6ceae24ab444c5e468c650092f9da2c3",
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

正文：期望主码 AH-POSITION（块在文件第 7 行，块前有正文且无前序围栏 → 违反 AH-POS-3）。
