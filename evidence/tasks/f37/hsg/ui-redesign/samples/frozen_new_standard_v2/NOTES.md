# new_standard_v2 · implementation notes

Sample only. This file does not claim F37 or W6 closure.

## Input

- `test_reports/f37/hsg/new_standard/snapshot_v2.js` (`window.HSG_NEW_STANDARD_V2`)
- 86 anchor documents: `test_reports/f37/hsg/new_standard/documents/*.md`
- archive copies: `.trae/documents/archive/anchors/legacy/*.md`

The requested `samples/new_standard/NOTES.md` did **not** exist; the base sample
was read from `samples/new_standard/index.html` plus `deepdive/B1_V2_SPEC.md`
and `DOCS_MIGRATION_REPORT.md`.

## What this sample adds

1. **Direct anchor documents**
   - Each claim group carries `data-document-ref`.
   - Each member dossier exposes `#dosDocLink` ("打开锚点文档", real `<a href>` to
     the Markdown) and `#dosEvidenceLink` ("查看证据（JSON）", real `<a href>` to
     `.anchors/<file>.json`).
   - `archive_document_ref` is displayed as `archive/<basename>`; the full path is
     in `title` / `data-archive-ref` and is copied by "复制归档路径".
   - 86 mobile roster rows each carry a real `.row-doc` Markdown link.

2. **Family layering**
   - Family strip: `state 86 / craft 0 / evidence 0 / other 0`.
   - Claims only carry `data-family="state"`.
   - Selecting a zero family expands the scene, hides all claims, and shows the
     honest empty state "该族暂无锚点"; it never creates a claim.
   - Legacy buckets remain provenance only (dossier small print), never a family
     or a cluster.

3. **Real relations only**
   - Selecting a claim draws exactly three edges:
     `cluster -> claim (part_of)`, `claim -> evidence (evidenced_by)`,
     `claim -> document (document)`.
   - Dossier shows `part_of`, `evidenced_by`, `supersedes=null`,
     `generation=1`, `batch`, and the sentence
     `causal_edges=[]；无前驱/后继，只有 part_of + evidenced_by。`
   - `supersedes` arc slot exists but is hidden/empty; no fabricated edge.
   - With no selection the relation layer is empty (no 86-line hairball).

4. **Hit / hover / drag**
   - Every star has a transparent `.star-hit` updated to at least 18px screen
     diameter (larger at narrow viewports).
   - Labels, status arcs, the cluster glyph, roster rows and document nodes are
     hit targets (`data-hit-target`).
   - Tooltip enters after 90ms, leaves after 150ms, follows the pointer, shows
     claim name / status / family / "点击看卷宗", and flips to avoid covering the
     target.
   - Background cursor `grab`; drag state `grabbing`; drag threshold 5px; a drag
     suppresses the following click.
   - Claims are keyboard focusable with a visible focus ring; Enter opens the
     dossier; arrow keys move between claims.

5. **Dossier human factors**
   - First screen is 10 visual lines and ~80 Chinese characters at 1600.
   - `h2` uses `subject.id`, never the `legacy.` prefix.
   - One judgment sentence plus one "这意味着" sentence; trust line explains
     `authority none` and `0 supported` in words.
   - Three groups: `judge` / `relation` / `document`.
   - Primary "打开锚点文档"; secondary "查看证据（JSON）"; "复制 id";
     "复制归档路径"; "返回".
   - No em dash, no raw JSON, no hash on the first screen.
   - `legacy_bucket` appears only in the provenance line.

## State model

- Default `data-fold-state="collapsed"`: one cluster, 86, status arcs, hollow core
  for 0 supported, empty active slot.
- Expanded: same SVG; 320ms crossfade/scale; 86 members.
- Filters and selection survive collapse; no manual far/mid/near control.
- Family and status filters compose; family reset also resets status to keep
  "state 86" exact.

## Selectors for verification

`data-cluster`, `data-family`, `data-family-count`, `data-active-count`,
`data-status`, `data-key-label`, `data-fold-state`, `data-claim`,
`data-document-ref`, `data-archive-ref`, `data-evidence-ref`, `data-relation`,
`data-relation-edge`, `data-hit-target`, `data-family-empty`,
`data-supersedes-slot`.

## Boundaries

- No `modules/**`, `cherry-studio-v1.9/**`, `public/**`, `.anchors/**` changes.
- No dev stack, kernel, bridge, or visible window.
- Verification writes only under `verify_new_standard_v2/**`.
