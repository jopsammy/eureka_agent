# L0 双块非法 fixture

- 期望：`DOC-UNIQUE` 错误，pointer `/blocks/1`。
- 说明：文档级最多一个 fenced `anchor` 块。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h06.l0.two.block1",
      "subject": { "kind": "checkpoint", "id": "C-HSG-15" },
      "claim_type": "closure",
      "asserted_status": "未闭合",
      "asserted_by": { "kind": "agent", "actor": "h06-fixture" },
      "asserted_at": "2026-10-30T10:00:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "evidence": [],
      "authority": { "kind": "none", "actor": "none", "decided_at": "2026-10-30T10:00:00Z" },
      "valid_until": { "seq": 1 },
      "provenance": "declared"
    }
  ]
}
```

中间正文。

```anchor
{ "note": "second block only for counting" }
```
