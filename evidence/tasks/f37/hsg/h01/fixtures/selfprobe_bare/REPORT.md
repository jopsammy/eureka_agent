# invalid_L08_self_bare（裸 basename 指向自身 → L-08）

- 文档 basename = `REPORT.md`（位于 `fixtures/selfprobe_bare/`）。
- evidence `ref` = 裸 `REPORT.md`（无路径）→ 与文档自身 basename 相同 → **self**（P1-1 修复保留的 self 分支之一）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l08.self_bare",
      "subject": { "kind": "document", "id": "fixtures/selfprobe_bare/REPORT.md" },
      "claim_type": "craft",
      "asserted_status": "裸 basename 证据指向自身",
      "asserted_by": { "kind": "agent", "actor": "h01-fixture" },
      "asserted_at": "2026-10-30T11:04:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:7c4b5b9a992480f44808a59ece7444c6e4c15f13fcb847cb203f95cc9ec4e724",
      "evidence": [
        {
          "kind": "file",
          "ref": "REPORT.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        }
      ],
      "authority": { "kind": "gn004", "actor": "fixture-gn004", "decided_at": "2026-10-30T11:05:00Z" },
      "valid_until": { "seq": 10200 },
      "provenance": "declared"
    }
  ]
}
```
