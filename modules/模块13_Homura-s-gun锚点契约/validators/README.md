# anchor_validate (H-02)

Mechanical legality checker for document-level ```` ```anchor ```` (legacy) and
```` ```anchor-header ```` (v2) blocks.
Local only, no network, no LLM. It does **not** judge semantic truth and never
produces `SUPPORTED`.

## Header carrier (f37 drift repair, WP2)

`EUREKA_HSG_HEADER` is read **only** by `core/header_policy.py` (`off | warn |
enforce`, default `warn`). `off` is the code-level rollback: the validator
behaves exactly like pre-WP2 and emits no `AH-*` code.

| rule | meaning | `warn` | `enforce` |
|---|---|---|---|
| `AH-SCHEMA` | header block fails `anchor-header/v1` (discriminator / required / extra / notary field) | block | block |
| `AH-MISSING` | no header and not archive-exempt | warn | block |
| `AH-POSITION` | AH-POS-2/AH-POS-3 violation (header exists) | block | block |
| `AH-DUAL` | header and legacy `anchor` coexist | warn | block |
| `AH-RETIRED` | legacy carrier only and not archive-exempt | warn | block |
| `AH-MULTI` | more than one header block | block | block |
| `AH-BODYHASH` | header carrier `body_hash` mismatch (legacy keeps `L-03`) | block | block |
| `legacy_carrier` | information: legacy carrier only (not a pass) | info | info |
| `AH-RETIRED-MANIFEST` | information: explicit `RETIRED_CARRIERS` hit | info | info |

Exactly one primary code is reported per document, in the frozen priority
`AH-DUAL > AH-MULTI > AH-SCHEMA > AH-POSITION > AH-RETIRED > AH-MISSING >
AH-BODYHASH`; other hits go to `result.ah.also[]` (audit only). Informational
markers are emitted in `result.notes[]` with `severity=info` and never count as
violations.

The archive exemption is document-level: **path guard**
(`.trae/documents/archive/anchors/legacy/**` or exactly
`modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h05/legacy-86.anchor.draft.md`) **and** every claim
satisfies the existing `is_archived_legacy()` predicate. `new_standard` copies
of the same archived claims are deliberately **not** exempt.

`--carrier auto` (default) follows the policy; `--carrier header` requires a
header (legacy-only documents become `AH-MISSING`); `--carrier legacy` is a
pre-migration audit (no AH codes, legacy `DOC-UNIQUE` semantics).
`--print-carrier-policy` prints the effective policy snapshot and exits.

## Usage

```powershell
# single document
python modules\模块13_Homura-s-gun锚点契约\validators\anchor_validate.py `
  modules\模块13_Homura-s-gun锚点契约\ui\fixtures\hsg\h05\legacy-86.anchor.draft.md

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
| L-02 | scope missing / not registered | scope registry (read, never hard-coded). Resolution order: explicit `--registry` always wins; otherwise a non-platform `--repo-root <project repo>` uses `<repo-root>/.eureka/.anchors/scopes.yaml` (missing local registry is fail-closed, **never** falls back to the platform registry); no `--repo-root` or the platform repo root keeps the platform `core/scopes.yaml` |
| L-03 | evidence missing / real sha256 mismatch / body_hash mismatch (legacy carrier; header carrier uses `AH-BODYHASH`) | local file system, `.anchors/` read-only |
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
