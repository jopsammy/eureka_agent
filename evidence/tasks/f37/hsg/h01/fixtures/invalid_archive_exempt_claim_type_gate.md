# invalid_archive_exempt_claim_type_gate（P2-1：craft 不得豁免 → L-08）

- 期望判定：`L-08` @ `/claims/0/evidence/0/ref`
- 说明：claim 具备 archived + structured + `authority.kind=none` + `.anchors/` file ref 的**全部归档外形**，但 `claim_type=craft` → `is_archived_legacy` **为假**（P2-1 门：仅 `closure|evidence`），因此 `.anchors/` ref 仍算自指。
- 口径：L-04 只检查 `claim_type=closure`，所以 craft 不可能报 L-04；本 fixture 的精确断言是 **L-08**（“及/或 L-08”中的 L-08 支）。
- 对照正例：`valid_03_legacy_archived.md`（closure/evidence → 豁免成立）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/b7",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.p21.craft_archived",
      "subject": { "kind": "other", "id": "legacy-craft-claim" },
      "claim_type": "craft",
      "asserted_status": "归档外形齐全但 claim_type 不在豁免门内",
      "asserted_by": { "kind": "agent", "actor": "h01-fixture" },
      "asserted_at": "2026-10-30T10:00:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:d568d6466ccbc59d30ee1529272738cbc2e01e9e2ac16b0a516e1372bfd8110e",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/E28_r2_webfetch-repro.json",
          "hash": "sha256:d333eb90acd9dab077a394f6a5387c7af6bb55f1feaaacb53e64d760de6cb2b8"
        }
      ],
      "authority": { "kind": "none", "actor": "none", "decided_at": "2026-10-30T10:00:00Z" },
      "valid_until": { "dependency": "sha256:d333eb90acd9dab077a394f6a5387c7af6bb55f1feaaacb53e64d760de6cb2b8" },
      "provenance": "structured"
    }
  ]
}
```
