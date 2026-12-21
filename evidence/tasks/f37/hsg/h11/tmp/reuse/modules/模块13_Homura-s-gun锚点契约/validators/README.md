# anchor_validate (H-02)

Mechanical legality checker for document-level ```` ```anchor ```` blocks.
Local only, no network, no LLM. It does **not** judge semantic truth and never
produces `SUPPORTED`.

## Usage

```powershell
# single document
python modules\模块13_Homura-s-gun锚点契约\validators\anchor_validate.py `
  test_reports\f37\hsg\h05\legacy-86.anchor.draft.md

# batch (auto cross-doc when >1 file), deterministic JSON
python modules\模块13_Homura-s-gun锚点契约\validators\anchor_validate.py `
  test_reports\f37\hsg\h01\fixtures\valid_01_closure_and_craft.md `
  test_reports\f37\hsg\h01\fixtures\valid_02_supersede_chain.md `
  test_reports\f37\hsg\h01\fixtures\valid_03_legacy_archived.md `
  test_reports\f37\hsg\h02\fixtures\valid_L03_real_file.md `
  --hash-scope file --json-out out.json

# strict evidence hash mode (default)
python ...anchor_validate.py <path...> --hash-scope all

# bounded batch
python ...anchor_validate.py <dir> --max-files 64 --max-claims 256 --timeout 2
```

Exit codes: `0` no block violations, `1` block violations, `2` usage/environment/
batch cap, `3` internal deadline.

## Rules

| rule | check | source |
|---|---|---|
| L-01 | schema / required / enum / notary-derived fields rejected | H-01 `draft/anchor.schema.json` (reused, never copied) |
| L-02 | scope missing / not registered | H-04 `core/scopes.yaml` (read, never hard-coded) |
| L-03 | evidence missing / real sha256 mismatch / body_hash mismatch | local file system, `.anchors/` read-only |
| L-04 | closure authority not `human|gn004` | explicit `is_archived_legacy()` exemption |
| L-05 | closure without `valid_until` seq/time/dependency | — |
| L-06 | duplicate/non-monotonic generation, invalid in-batch `supersedes` | same batch/document |
| L-07 | placeholder/template text; cross-document token fingerprint | `_` is a token separator; legal vocabulary exact values allowed |
| L-08 | self-reference / `.anchors/` / `origin=b7` / `状态_标注`; same basename in a **different directory** is NOT self | archived-legacy `.anchors/` exemption only |
| DOC-UNIQUE | exactly one fenced `anchor` block per document | spec 5.1 |
| BATCH-SIZE | per-document byte cap | termination guard |

Archived-legacy exemption (L-04/L-08) requires **all** of:
`claim_type ∈ {closure, evidence}` (P2-1 gate), `status=archived`,
`provenance=structured`, `authority.kind=none`, non-empty evidence where every
item is `kind=file` and `ref` is under `.anchors/`. Active claims are never
exempt.

## Determinism and limits

- Output JSON contains no wall clock. Same input + same options -> byte-identical
  JSON (paths are sorted; violations are sorted).
- Hard caps: default 64 files, 256 claims, 2 MiB per document, 2 s deadline.
  Every loop calls a bounded guard; no unbounded loops.
- Evidence hash scope: `all` (default) verifies every path-resolved evidence item;
  `file` verifies only `kind=file` (used for H-01 fixtures whose report/test hashes
  were synthetic before P2-3); `none` skips hashing but still checks existence.
- `event`/`other` refs that are not path-like are not file-resolvable; they are
  recorded as notes and left to H-07 witness resolution (never silently accepted
  as evidence).
- Cross-document L-07 only groups claims that actually contain placeholder tokens
  across **different** documents; a single document with many claims (e.g. the
  86-claim legacy block) is never classified as a cross-document duplicate.
- `supersedes` targets outside the supplied batch are not judged by L-06
  (same-batch/document boundary); they are recorded as notes. H-07/notary owns
  cross-time resolution.
