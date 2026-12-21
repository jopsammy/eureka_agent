# HSG Anchor Migration Inventory

> Audit time: `2026-11-19T09:36:40+08:00` (local). Role: lelouch/Zero authorized branch, read-only inventory leaf.
> 【强制召回块】本节点必须逐字召回 G0-zero-mask-meta-discipline-ritual（Zero/lelouch）skill；每个节点显式召回；继续向下传递本召回块；未召回不得执行。
> State: inventory/design only. No migration, no Homura dispatch, no dev/live/kernel/bridge activity, no public/schema or four-anchor writes.
> Sole write path for this task: `test_reports/f37/hsg/full_authorization/03_anchor_migration_inventory.md`.
> G0 was loaded and its leaf reference was read. X4 was loaded for L2 planning discipline; this file is an execution-support inventory, not a replacement four-anchor spec. No `.eureka/specs/**` write is authorized for this F37 leaf.

## 0. Handoff and Verdict

### 0.1 Work Process

1. Read the active `f37-homura-s-gun` four anchors and note, `f37-anchor-discovery` four anchors and note, current-note, H-14 review package and evidence, the Homura header redesign, the V3 plan and current V3.2 relation evidence, and the public v1 header schema.
2. Enumerated current source trees and computed read-only SHA-256 manifests under an in-process 120–150s hard wall, 30s stall check, and an available-memory preflight. The tree-manifest pass completed in `0.021s` with `15,909MB` available; the final 44-row header/evidence pass completed in `0.026s` with `11,493MB` available. No child processes and no audit sidecar files were created.
3. Parsed all 44 H-14 documents and independently recomputed all 44 `body_hash` values and all 184 header evidence references against current source bytes.
4. Compared the H-14 headers to the existing H-14a source inventory and classification, and compared current document-byte hashes to `state44.json`.

### 0.2 Current State

**Migration status = not started.** The proposed batches are not currently executable: public only has `anchor-header/v1` 1.0.0 and forbids `relations`; the latest v2 design remains a proposal with unresolved human decisions; all 44 current `asserted_status` values differ from H-14a's raw source text; two lifecycle status values differ from the source-derived mapping; and one of 184 evidence hashes is stale. H-14f is still unsigned, and legacy C-HSG-6/C-HSG-12 gates remain open.

The V3.2 relation file is presentation-only demo data: 10 edges are marked `demo:true`; actual `relations[]` in the 44 headers = 0. V3.2's PASS is UI/demo verification, not evidence that those edges are true or that V2b/Homura migration occurred.

### 0.3 Final Result / Handoff

- Produced: this read-only source inventory, current H-14 document register, migration field contract proposal, B0–B3 batch plan, stop/restart protocol, evidence map, and human-signoff routes.
- Not produced: migrated documents, v2 schema, changed prompts, changed oracle/state44, Homura execution, or any closed/signature record.
- Next action is a human decision on the v2 contract and H-14 source discrepancies. Only after those gates and the user's terminal restart may the main thread dispatch B0 to Homura.
- `current-note.md` was read but not changed under the sole-write-path boundary. Main-thread G2 closeout remains separate; this report does not declare global closure.

## 1. Scope, Evidence Classes, and Reproducibility

`[FACT]` means read from current disk or a cited artifact. `[HISTORICAL]` means a dated previous census, not a current count. `[PROPOSAL]` is a suggested process or target. A `PASS` from a parser or snapshot is structural evidence only; it does not establish claim truth or human authority.

The read-only audit did not use git as a rollback source. `git status --short` shows the workspace assets as untracked, so the per-document SHA-256 values and tree-manifest digests in this report are the useful pre-change fingerprints. The tree-manifest algorithm is SHA-256 over sorted repo-relative path bytes, NUL, and the SHA-256 digest of each file's bytes. It is a fingerprint, not a claim that every file in the tree should be migrated.

The scan is not a product test. Its code-level wall was 120s (30s no-progress), no subprocess, and resource preflight `avail >= 6144MB`; observed available memory was 15,909MB for the tree manifest and 11,493MB for the final H-14 pass. The H-14 44-document pass checked one header block per document, recomputed `body_hash` with CRLF/CR normalized to LF and the whole header block removed, checked evidence path existence and SHA-256, and compared source-derived fields. No dev/live/核/桥 was started and no Homura was called.

## 2. Global Inventory

| Source domain | Current inventory / schema / state | Priority / migration status | Homura / human / independent evidence |
|---|---|---|---|
| `test_reports/f37/hsg/h14/documents/**` | 44 Markdown / 44 claims; all `anchor-header/v1`, scope `f37/homura-s-gun`; current header status 32 closed / 11 declared / 1 unverified; `claim_type` 30 closure / 14 evidence; family 36/5/3; authority kind 35 human / 8 GN-004 / 1 none; 184 evidence refs; 0 header `relations[]`; 44/44 self-`supersedes`; body bytes 325,229; manifest `sha256:cbd9a405891171b19f982400d973a2ec5a39c3615e58625f2bb89d213cb2d8c2`. | **P0/B0+B1.** Candidate for v2 after contract and semantic reconciliation. Not ready to write: 44/44 raw asserted-status mismatch, 2 source/header lifecycle mismatches, 1 evidence hash drift, 44 narrative generation/supersedes mismatch, H-14f unsigned. | Formal header writes: Homura only. H-14f human review required. Independent byte/schema/state audit required; current `state44` full-file hashes match 44/44, but this does not validate source semantics. |
| H-14a source cohort under `.trae/specs/**` | Historical cohort = 48 task rows: 44 documents + 4 no-document directories. H-14a mapping feasibility = 30 closure / 13 evidence / 5 unmappable (4 empty dirs + f24-beta deferred). Historical masks: 16/48 full four anchors; 26 missing topology; 1 spec-only; 1 spec+tasks; 4 empty. Current direct task directories = **59**, with masks: 27 full / 26 missing topology / 1 spec-only / 5 empty. Current `.trae/specs/**/*.md` = 629; tree = 791 files / 16,388,541 bytes / manifest `sha256:a77d40f2b3e92af2583836e329bff2185f5a06d0ce017c010f21290ef4529be2`. 12 current dirs are outside H-14a inventory; one historical empty dir (`f26-s-cluster-generalization`) is absent. | **P2/B2.** Use the explicitly frozen 48-row H-14a cohort only after a fresh source scan. The current 59-directory tree is not equivalent to that 48-row cohort. Do not silently expand or silently omit 12 current additions. | Source is read-only. Homura may formalize projections only after scope and target path are approved. Human `[V]` required to expand scope or resolve ambiguous/changed task status. Independent source-byte and mapping audit required. |
| `.trae/documents/**` | Current = **2,121 Markdown**; whole tree = 4,415 files / 217,253,346 bytes / manifest `sha256:85c42962ccc3669a1def661ac35640c6291ce2d162afa2c98c96a7ed17258078`. Historical H-14a/AGENTS census = 1,619 Markdown (2026-11-01), now stale by +502. | **Evidence-only / excluded as a corpus.** Do not create claims from all documents. Only individual refs already cited by a task anchor are evidence inputs, subject to hash refresh. | Homura reads only selected refs; no bulk formalization. Human judgment only where a source assertion/relationship is ambiguous. Independent source hash check per referenced file. |
| `.eureka/.anchors/**` | 30 files: 23 Markdown / 2 JSON / 5 extensionless placeholders; 822,589 bytes; manifest `sha256:762b845d6557cd1ad0b6d01e669c7cc9f4d5e0466ff712512d3a7de4f94556c5`. Includes fixed `F701-a` (17 frozen Markdown files, `FIXED.json` gen 2) and `F701_eureka-prokaryon` (5 Markdown files, `FIXED.json` gen 17), plus README/placeholders. These are formal product-side anchors, not HSG/H-14 claims. | **READ-ONLY / never direct-migrate in this plan.** Keep exact fixed bytes and generation manifests. | Owner is Homura for that product-side fixed store, but this F37 task has no write authorization. Human approval is required for any scope/authority crossing. Existing `FIXED.json` SHA manifests are independent freeze evidence. |
| Root `.anchors/**` | Current = 130 JSON + 1 `.gitkeep` (131 files; manifest `sha256:e532ed1763c4d65d08d08ddcf19fa5f9e32a6b66ad4566ab45aad8fd3c110f61`). JSON has no top-level `schema`; shape is `evidence_ref,handover_sections,id,status,updated_at`; status totals 115 当前不可判定 / 11 未闭合 / 4 已闭合. The frozen legacy id set has 86/86 present; current nonlegacy ids = 44 (not 8/13). 118 JSON are directly under `.anchors`, 12 are nested. | **READ-ONLY / B3 gated.** Never convert all 130 records or treat all 130 as legacy. Only the exact 86 classified ids may enter an explicitly authorized legacy procedure; 44 nonlegacy runtime ids are excluded. | Homura owns any formal anchor-state writes; U1 is the single ledger writer. Human C-HSG-6 approval + human-window token + C-HSG-12/H2 prerequisites before tombstone/rollback work. Existing H-05 classification is old-as-of evidence; current byte/id refresh required. |
| Legacy-86 mirrors / staging | `.trae/documents/archive/anchors/legacy/` = 87 Markdown (86 records + index); `test_reports/f37/hsg/new_standard/documents/` = 86 Markdown copies; `new_standard/legacy-86.anchor.md` = one block / 86 claims; `h05/legacy_classification.json` = 86 rows, 62 placeholder / 12 unbacked / 12 legacy_open, status 74/8/4; `h05` = 19 files; `h12` = 276 files. Mirrors overlap by id; they are not independent task counts. | **B3 audit/archive only.** Preserve archived state; do not regenerate claims from file count. Legacy-86 is not 86 real `.trae` tasks. | Homura formalization only within an approved archive procedure; human C-HSG-6 and C-HSG-12/H2 signatures. Independent id-set/hash and rollback evidence. |
| H-14 evidence workspaces | Current a/b/c/d/e/f/g files: a 12, b 4, c 51, d 60, e 497, f 4, g 168 (a–f = 628; g is a later current addition). Whole `h14/**` = 840 files / 9,528,588 bytes / manifest `sha256:e34c6d3519df10edf28531aa14d7c78c40ccfd562586fb8fa65d13dd3efc37e4`. `e/` includes old DB/WAL/screenshot artifacts; no runtime was opened or started. | **Evidence/reference only.** `a/b` are frozen mapping inputs until refreshed; `c/d/e/f/g` are evidence, not claims. `h14/e/snapshot.json` is 2026-11-02 historical; H-14f package is not a signature. | Homura reads selected evidence; do not rewrite these inputs during migration. H-14f remains human-only. Independent audits must not reuse the Homura/producer result as their sole oracle. |
| `.trae/specs/f37-homura-s-gun/**` | Current four anchors + note + ledger/evidence. Current status: F37 not finally closed; H-14f, C-HSG-6, C-HSG-12/H2 and final human signoff remain open. The directory’s current four anchors have been read in this task. | **Controlling source / READ-ONLY.** Do not migrate the four spec anchors as claim data or alter their semantic content in this leaf. | GL-0/main-thread owns the four-anchor write face. Homura may only write the future approved migration targets. GN-004/Human boundaries remain separate. |
| `.trae/specs/f37-anchor-discovery/**` | 12 Markdown files (four anchors plus note and related plans/decisions); LAND-GN004 R2 CAUTION-PASS, human `[V]` accepted with residuals, LAND-G2 done; cannot be treated as fully closed. Four anchors have been read. | **Separate current task / READ-ONLY source.** It is outside H-14a's 48-row inventory and must not be silently added to B2. | Original owner remains f37-anchor-discovery. Any cross-scope relation is proposal-only until source owner/human confirms. Independent source hash required. |
| `current-note.md` | One global state file; current note says F37 is not finally closed and H-14f/C-HSG-6/C-HSG-12 remain. SHA-256 `sha256:ed9119e9bf249cf3a5366133e1a19d3664080d1db5d5d9b433c561a18fb411b7`. | **READ-ONLY for this leaf; never migrate as a claim.** | Main thread alone updates it at G2 closeout. Independent comparison is source-of-truth reconciliation, not permission to write it. |
| `public/schema/anchor/**` | 13 files. `anchor_header.schema.json` is `anchor-header/v1`, `@version 1.0.0`, exactly 14 required claim fields, `additionalProperties:false`, no `relations`; no v2 header schema exists. | **READ-ONLY / contract gate.** No v2 relation field may be written under v1. Proposed v2 requires s0601 + Geass + human approval before any official header write. | Geass + human own public contract changes; Homura does not substitute for the public contract process. Contract diff and consuming tests are independent evidence. |
| V3.2 `relations_demo.json` | One separate `hsg-demo-relations/v1` file, 10 entries all `demo:true`; by type 3 depends_on / 3 refines / 3 supports / 1 implements; 13 distinct endpoint subjects. UI renders 11 lines because implements is double-drawn. Actual header relation count remains 0. | **DEMO ONLY / never promote.** Use only to locate possible UI samples. It is not evidence for B0 claim relations. | No Homura migration from this file. Human/source owner must affirm each real relationship from source evidence; independent graph check must exclude demo inputs. |
| Current HSG snapshots | H-14g independent run 2026-11-16; `state44.json` has 44 rows and its `document_bytes_sha256` matches current 44 files 44/44. `oracle_frozen.json` root and `real_snapshot.json` root both `sha256:874ec35b5d2330d410c391aa4cf0f785c001a90da2194447c5c03c4aa2d309a8`; snapshot is `hsg-real-snapshot/v1`, generated 2026-11-18. `state44` SHA `sha256:00a5ce6f9bb083cb190cd65b5d61cb2c851d0e35aad69993739c5475cca04f73`; oracle SHA `sha256:897b190626dc1a3ecd2fa5d6e69a3f7c078815604584f9ca85f20a618686060a`; snapshot SHA `sha256:59872cbc365eef687446eccf3ac1281b3f931b7f225430ceb53274687938fd3b`. | **Current v1 baseline evidence, not migration authorization.** The H-14e snapshot at 2026-11-02 and H-14d `recheck_after_ruling.json` at 2026-11-03 are stale for current bytes. | Independent state44/oracle recheck required after any migration. Oracle re-pin is not automatic and requires a reviewed before/after diff. |

`1011` in the H-14 table means source `spec/tasks/checklist` exist and `topology` is missing; `1111` means all four exist; `1000` means only spec exists; `1010` means spec/tasks exist. These masks describe source directories, not approval or semantic truth.

### 2.1 Current Source Coverage by the Historical 48 Rows

| Source mask | H-14a rows | H-14 documents | Classification examples |
|---|---:|---:|---|
| `1111` complete four anchors | 16 | 16 | f23, f24-beta, f24-dual, f25–f31, f32, f34, f36, f37-b7, f37-HSG |
| `1011` missing topology | 26 | 26 | S0–S3, converge-S3a/S4.5, f7–f9, f12–f22, f33, popper-sword, unfreeze |
| `1000` spec only | 1 | 1 | f10 |
| `1010` spec + tasks | 1 | 1 | f35 |
| `0000` empty / no source anchors | 4 | 0 | f23-rules, f24-ac-skill-alignment, f25-prompt-methodology-unify, f26-s-cluster-generalization |

Current directory delta to handle before B2: `.trae/specs/**` has 12 additional direct task folders outside H-14a (`F701_eureka-prokaryon`, `eureka-prokaryon`, `f24-golden-baseline`, `f37-anchor-discovery`, `f37-drift-repair`, `f38-cui-panguan-system`, `f38-undo-turn-projection`, `f39-unified-termination`, `f40-test-entry-adapter`, `r15-stop-scope-identity`, `r16_5-termination-causal-gate`, `ursl-undo-semantics`); historical `f26-s-cluster-generalization` is absent. Some new folders are active/fixed elsewhere and may have separate authority/write-face rules. Do not pull them into B2 without owner and human scope decision.

## 3. H-14 44-Document Register and Before Fingerprints

All rows are current bytes at audit time. `E4/E5` is the number of header evidence entries; the complete exact `kind/ref/hash` array is contained within that row's file SHA and remains readable in the linked source. `R0` means no header `relations[]`; `D#` points to the separate V3 demo file, not to a claim relation. `B` is the full declared body_hash; `SHA` is the full current Markdown file SHA-256. Common header scope is `f37/homura-s-gun`; claim id is `h14.task.<slug>`.

| Task / source dir | Four | H-14 kind/family | Header type/status/asserted_status | Authority kind:actor | Evidence | Relations / gen | body_hash hex | File SHA-256 hex | V3 demo incidence |
|---|---|---|---|---|---:|---|---|---|---|
| `converge-s3a-runtime` | 1011 | closure/state | closure/closed/已闭合 | human:human+gn004 | E4 | R0; G3; self | `81a23a1e96c60bb459247fcd885497decbe82e984484c5bb016375fe8446737b` | `805c91eacf729642c0c1e7106465d1f1f0d89f326adc736aff1dd9b54b01b443` | D7 |
| `converge-s45-render-alignment` | 1011 | closure/state | closure/closed/已闭合 | human:human | E4 | R0; G3; self | `a55acfff70538141baf4bbcf07b6cd3fdb4522f76ffaae6a918279542931f08f` | `1fe681c56f579ec2d6d3bcd3d8376ebaa3d50c43a0491f2a47f3dce14f0a7996` | D7,D8 |
| `converge-s45-unified` | 1011 | closure/state | closure/closed/已闭合 | human:human+gn004 | E4 | R0; G3; self | `f02adee295e051cf8724561a21cd3c22e464d4b1a1206ccd21da31c4a4958593` | `7ecc39ad12ae5f3596c7c21ed290f705e24f08207b63c5ea996c0c23dbcca8ab` | D8 |
| `f10-website-progress-tree` | 1000 | closure/state | closure/closed/已闭合 | human:human | E4 | R0; G3; self | `5d0e02b9b2ed03170fbb1dd80450f5cbc2cb1e976e7d837a06fc1f3705b1d56f` | `34c1550c93e35f742b195ef9a6f5df51c011d4ba9d09dca16c363e1827ffb795` | — |
| `f12-anchor-system` | 1011 | closure/structural | closure/closed/已闭合 | human:human+gn004 | E5 | R0; G3; self | `1b60b61b918b49c7c0a66d07be0a1f4cace12abe089a3f60f8993f1650c2bc20` | `1ba9cbf9659a869d088001f94fbc311dc9556acd569bfcbda599e50db7835913` | D2 |
| `f13-infra-sweep` | 1011 | closure/state | closure/closed/已闭合 | human:human+gn004 | E4 | R0; G3; self | `e8205dccaa3875027098c9285034cfd56efd2a87fcac3916e9485bf5c3d8a0e2` | `e1ea14e2bb1bce2fea9d2bfe3c49bfe19e6e383c7131b58449e152cebeef1122` | — |
| `f14-session-abstraction` | 1011 | closure/state | closure/closed/已闭合 | human:human+gn004 | E5 | R0; G3; self | `137726f695f2b772bde3fb4609bc619557c380bfbbd47c863146f8028347ca65` | `7404c7923ddfc1c618580092c78ffcc1050e58ab50979be9cd46736b8592e680` | — |
| `f16-human-viewpoint-livetest` | 1011 | closure/craft | closure/closed/已闭合 | human:human | E4 | R0; G3; self | `95044bf3970145967ef0b9e42397714132d20f83e7c70a9aea1708751b615147` | `7f450739ddf79ecf34c0c20465190c236121bb6d593413e5616fd727b4676f60` | — |
| `f17-core-render-consistency` | 1011 | closure/state | closure/closed/已闭合 | human:human+gn004 | E4 | R0; G3; self | `0f0a4cadf20f64cfaa6291f8395089cb0750e4453f5475ee9314c25e6fe32869` | `0d382868e5737e3d03b9342f527bf50e49c1429b2f775c8886f4f132f333e000` | — |
| `f18-delegation-area-presentation` | 1011 | closure/state | closure/closed/已闭合 | human:human+gn004 | E4 | R0; G3; self | `a7e54bc26e3856f501710a2b4d8ff022b191fe1b3bd9de9e3173b60944831128` | `0139b660cf8148a2bd11d45ecef0d0defb8ddf1f0ea06145c5c0267696deb2fd` | — |
| `f19-delegation-state-lifecycle` | 1011 | closure/craft | closure/closed/已闭合 | human:human+gn004 | E4 | R0; G3; self | `dc0a62624588275acd526fbafe3972c9d60ebe733e7bfa6a2f5988f11a1f954e` | `d001426c7e2d1a16506ba5a84ca7c79850fc690445a82db704a77a505109303d` | — |
| `f20-abort-and-subagent-tooling` | 1011 | closure/state | closure/closed/已闭合 | human:human | E4 | R0; G3; self | `e98e9c8fe1739b029ac6b8e0b7867672b7601dcfd4e74ae7a53a78ae386f7302` | `b29fcc0569926addb9d83cf46e8c207b1879bde545cb18bb2bb50a341269faed` | — |
| `f21-ide-workbench` | 1011 | closure/state | closure/closed/已闭合 | human:human | E4 | R0; G3; self | `f3c74f187536845b29c71745ba696cdf6a83e3d8f681d741bea358fc2f94b76a` | `a38fdc1010b5c081ab5bf42f3e966d18643db611d487e173af5e0e9ba9af7758` | — |
| `f22-cross-branch-coordination` | 1011 | closure/craft | closure/closed/已闭合 | human:human | E4 | R0; G3; self | `b212a1f754adc66dcb191b9d4abc66becc954f72fd247c970ab1905f77723516` | `f9436738a1b5b179bb42cdf0d7de0754128a51df18666af955f113258e6fb45e` | — |
| `f23-ac-paradigm-migration` | 1111 | closure/structural | closure/closed/已闭合 | human:human+gn004 | E4 | R0; G3; self | `d2ba9cd2fef46f64a8fc4b049ed6b4b523b5e442704792a3bb2ff645acb4df07` | `997e3e84da5ee54638d97e791fe1ccb16a9e1d6a42254608851cf29853619b7e` | — |
| `f24-beta-final-freeze` | 1111 | deferred/state | evidence/unverified/unverified | human:human | E4 | R0; G3; self | `7dd04ae63e40643268ac23afc6a80c26566e7287a384b7f470e120c7fcfc67a4` | `072332b4900cd534314f336231bbc8d1d2d2761ee77c6fe061c66952cd200237` | D9 |
| `f24-dual-channel-suite` | 1111 | closure/state | closure/closed/已闭合 | human:human+gn004 | E4 | R0; G3; self | `dd9f11abb2d90ed53ad3319d69da9e299955f3c19bb23735f117c3bd794c396e` | `b4cf302c4a34d0f139b603c5baca29b9477b72f4f9493d3f375d619feb968cf9` | — |
| `f25-eureka-planning-system` | 1111 | evidence/state | evidence/declared/pending | gn004:gn004 | E4 | R0; G3; self | `61222bf10970e67dcf446ba54b2d5f8fb3c9f75fcb274b07770c1347df82a1da` | `160f81f21c8d260e640c69713aaf99d1ec2390db06a2474a54aff6754b09b45b` | — |
| `f26-mode-switch-system` | 1111 | evidence/state | evidence/declared/pending | gn004:gn004 | E4 | R0; G3; self | `128132285fb401e2797e2891a236be1dd6101f54baed8a7a0bede403213e6918` | `70d4368e56310492504ae4ab668f7d13e212d877bc426b12a51378fa72245090` | D4 |
| `f27-agent-cluster-tree` | 1111 | evidence/state | evidence/declared/pending | gn004:gn004 | E4 | R0; G4; self | `525c1ee84c2dc3f2b95a61dee79083fc02147df836f46aa8fa6285fca5dcdfaf` | `a921ba064d94811042d51d63fb3c98006471e25bf44526ffd3d71c874bc6f920` | D4,D5,D6 |
| `f28-capability-fusion` | 1111 | evidence/state | evidence/declared/pending | gn004:gn004 | E4 | R0; G3; self | `75f3ad8d1e78a09832b42d305f60cde4e14839dea0fce8ac47b56b4e921ac504` | `dfdfda84f1bbc50256cc39a66f09ed292f96ada1970da318f9e049c75c54ebd9` | D5 |
| `f29-runtime-config` | 1111 | evidence/state | evidence/declared/pending | gn004:gn004 | E4 | R0; G3; self | `473dbab90012098c8af01464e8d81a237b6bdc0035f714c93f01c73d3669e375` | `aec45f9d62cf9d7f1d5789e55500eb54c673a17d2650a7776cf17dfd30446680` | — |
| `f30-brand-presentation` | 1111 | closure/state | closure/closed/已闭合 | human:human | E4 | R0; G3; self | `83fe10ce910c0a34a962fbd456d07e4dcfc99dd7231e3c986c8bc43026dce3a9` | `f4129e3537dd015b6f145597763395d8e46a435df23c5d8d10713af336a720c9` | — |
| `f31-architecture-audit` | 1111 | closure/state | closure/closed/已闭合 | human:human+gn004 | E4 | R0; G3; self | `978ab205f1a30ed951bc551f9c374e6bb82ff310ead9479b269b5152cb0f7206` | `307665ed2eb46d548c7c7415374437546b1386725d92f8ea73758d8bc5ebc5ac` | — |
| `f32-guidance-reconciliation` | 1111 | closure/state | closure/closed/已闭合 | human:human+gn004 | E5 | R0; G3; self | `3e959abcf2275d6491fd86c613943f96e6569040ea4a640ce034fd6d26f0de84` | `93995e140cba70531335f8271eb47cff00de8ae269c49f85319f715a09ceea0c` | — |
| `f33-cherry-skill-harvest` | 1011 | closure/state | closure/closed/已闭合 | human:human+gn004 | E5 | R0; G3; self | `3f8083c3f82362edd31386b2b00436119a3e00264d4ba7ed54a62582e195af1f` | `07a0935bdab79914a09d797b20b0007fbfe032afc0887a2ea7d69976532e46f9` | — |
| `f34-subagent-hang-guard` | 1111 | evidence/state | evidence/declared/pending | human:human+gn004 | E5 | R0; G3; self | `ab591e82fe0c32dcfd6cad7018f7eb70aca7f476596862ff90977b26171aa418` | `58abe2aa6a1c89a473462ee258549bf1ab0ecb0186bd5c2642fb8eae445edc45` | D6 |
| `f35-ux-soundscape` | 1010 | evidence/state | evidence/declared/pending | none:none | E4 | R0; G3; self | `6f88dcf3700dcff8da7523a4e000f8519940d25665d54fb1d3ac4c4be5d2c3d6` | `4eb3854ec13a451d3c0f7d3e0983ae02ee9d6a4dbb315296e2d8767fcea71d98` | — |
| `f36-kernel-independence` | 1111 | evidence/state | evidence/declared/pending | human:human+gn004 | E5 | R0; G3; self | `15f3dbc93b3f3e25ebdd8c2c50ff893282f3212cfd83ab36cef815ecfe75c8af` | `8f3471fab594a5d980eea69083a9604043462c48d7bb4483cebe973d7262b754` | — |
| `f37-b7-reconcile-overhaul` | 1111 | evidence/state | evidence/declared/pending | human:human+gn004 | E4 | R0; G3; self | `32bad5cd7bf7dea8a1d4470d0b586160908e8355264a90849a5c85379705be65` | `a187846e6812a9a666162de04ae7232846b05e23843fea7d992b431950c43190` | D1 |
| `f37-homura-s-gun` | 1111 | evidence/state | evidence/closed/已闭合 | human:human+gn004 | E5 | R0; G4; self | `7737e6733d489551623f53a238f8ec2eaecc713abd9cdec3a78d66c0aeec6fc3` | `bf2d4e790ac2854c2a4dbef877b4b87bf8a482552b853bd4d6d88787496a2141` | D1,D2,D3,D9,D10 |
| `f7-watcher-optimization` | 1011 | closure/state | closure/closed/已闭合 | human:human | E4 | R0; G3; self | `d913e0998679b5ac3f0494ca7ac279da7e36e2036fd26413f993feadc24090ca` | `aebc4980fe5107d43a7d2dd7aed459f8ef3632d0a7877dc2d68399510bd222c3` | — |
| `f8-delegation-presentation` | 1011 | closure/state | closure/closed/已闭合 | gn004:gn004 | E5 | R0; G3; self | `79639bf80337f68dcec1c4ea34b8befbae0044007205991b6598be47eaeb2891` | `d55e2ed13988336e5c36b2892ed8386afee83075929b91d9e5cf6fdbfe9230cc` | — |
| `f9-blackbox` | 1011 | closure/state | closure/closed/已闭合 | human:human+gn004 | E4 | R0; G3; self | `995b2327aff67e42db0f232608d61ceaffbadf9adbbb9067e9fd416a38f3d0c2` | `ef7cc78ab1e9b3eb259c8bbbd2f19e443060afdd01ff0cf9d6e487ca1b07b353` | — |
| `popper-sword` | 1011 | closure/craft | closure/closed/已闭合 | gn004:gn004 | E4 | R0; G3; self | `97c19e81e8f222c49b81564a4952a2ddd438090dce73016beb5a69bef49d28cf` | `54fd8cf6405af3584117e8f83ecdc88ffa339e99f7401cff986f6d4f33196b68` | D3 |
| `s0-preparation` | 1011 | closure/structural | closure/closed/已闭合 | human:human+gn004 | E4 | R0; G3; self | `df3b6d30926b3599dff0c4650bd3822a405de86e19538e820429283c9302ab9b` | `96cab008c6c1a8c642270f2066549a40db9da9e2c1866af4ce9f27f2aebf05b2` | — |
| `s1-activation` | 1011 | closure/state | closure/closed/已闭合 | human:human+gn004 | E4 | R0; G3; self | `4bdd33c96a5de7eefcd3180d46efb138bf664a3aead4b5774b28983a4e38c089` | `c4dd5c4e6476d1ba6de19b6bb4ec88880c01b774509c644f30581b8c193b055d` | — |
| `s2-b-delegation` | 1011 | closure/state | closure/closed/已闭合 | human:human | E4 | R0; G3; self | `d9dead8c80056be8e03fa6c3adf715cc09c2744fe66d42ac0643e690d11c6b05` | `bee79b9d7c0f2089e10118c8c832cb5fc9844909301d1288192de0b708fa7d93` | — |
| `s2-continuity` | 1011 | closure/state | closure/closed/已闭合 | human:human | E4 | R0; G3; self | `6c8f40b56030a8583befb8990c0bad0a082f6326cbfec785389d1381f1f0e210` | `5c8d22a597c8ef8a7c8be45407d2edd41df813d180823a5ca66afeb8e3e99c15` | — |
| `s3a-power-control` | 1011 | closure/state | closure/closed/已闭合 | human:human+gn004 | E4 | R0; G3; self | `e93ee6aab4b9ef7ee3b82ae9e4f953edb8a05c5fa019c3711ec2cc8b8f3bae68` | `9bad2a4ab41b70427122bc8c6e226d3cf6c04bede819ba15370d127c060c38ad` | — |
| `s3b-idempotency-branch` | 1011 | evidence/state | evidence/closed/已闭合 | human:human | E4 | R0; G3; self | `a3a6670cafc886e183886ed725cd2d6fbf6d2532a1d9bfde7ad6799c64401dbe` | `6d5078c96f30c0fcaa0fb77e515cc3393ce6fd4523e662ed6ba51d3e57bc2c95` | — |
| `s3b-independent-review` | 1011 | closure/state | closure/closed/已闭合 | human:human | E4 | R0; G3; self | `d50586fa0d1ce0453db00a004a011dfb4b9e107564dfff201c9941529b146509` | `eb9655965c252f5377d9ebe9f266323046033204c8feabf82810b090ef7d5eec` | — |
| `s5-finalization` | 1111 | evidence/state | evidence/declared/pending | human:human+gn004 | E4 | R0; G3; self | `77ddac34758c0622382401e242cc5bd24941682c94171fff50651a1ca36e7792` | `6ec5669f70dcb254abe356dfaf3a31274ee9da561cbb23501ec365d14bf5c8c1` | D10 |
| `unfreeze-tune-anchor-purification` | 1011 | evidence/craft | evidence/declared/pending | gn004:gn004 | E4 | R0; G3; self | `d805a445ff1c7909e502f18411924e7888e7c9efc91565e1ddc52fb1d4d38b92` | `0101777c43f0ea3fcaa5380e2656486efd8527708d3234f5431a83cd26bd05a7` | — |

> Data note: PowerShell decodes Markdown stdout as legacy console encoding; the table values above use the UTF-8 source record values manually cross-checked against `h14/b/classification.json`, `state44.json`, and the JSON header. `E4/E5` counts are exact. Full evidence arrays and hashes remain in the hashed source files.

### 3.1 Evidence Field and Drift Check

- Current header evidence fields contain 184 entries total: 36 documents with 4 entries and 8 documents with 5 entries. The current snapshot reports 55 distinct refs; all 184 referenced paths exist.
- The current audit found one stale evidence hash: `f31-architecture-audit.md` → `.trae/specs/f31-architecture-audit/note.md`; declared `sha256:4c58c8e56090c4bf45e3aed7e294d4ec87a3afb6f917d4633ed9558a6d7b930a`, current source `sha256:62c3b9a125c6a6134a38ea2157264d5710de48cc3b57b7383c99effdcc8fcb07`.
- All 44 current `body_hash` values recompute correctly. All 44 current full-document SHA-256 values match the 2026-11-16 `state44.json` row hashes. This means the current H-14 documents are byte-stable against that state44 baseline while one referenced source file has drifted.
- H-14c/H-14d historical summaries should therefore be read as historical/as-of evidence. Their old `merge_audit` / `recheck` PASS does not clear the current F31 evidence drift.
- The existing `h14/c/merge_audit.json` says `problems=0` but encodes the earlier `anchor/v1`/generation-1 mapping and status totals 30/13/1; current documents are `anchor-header/v1`, generation 3/4, status 32/11/1. It is a prior snapshot, not an audit of current header bytes.
- Current header versus H-14a source mapping: `asserted_status` differs in 44/44 because headers currently store normalized `已闭合`/`pending`/`unverified` values rather than the raw source text. Lifecycle `status` differs for `f37-homura-s-gun` (source bucket `open`, current header `closed`) and `popper-sword` (source bucket `partial`, current header `closed`). These are B0 blockers, not migration results.

### 3.2 Per-Document Primary File Evidence Refs

The evidence count in §3 includes report refs shared across the H-14 batch. The following table lists the task/archive `kind=file` refs contained in each current header; exact kinds, all report refs, and their declared SHA-256 values are preserved by the full-file fingerprint in §3.

| Task | Header file evidence refs |
|---|---|
| `converge-s3a-runtime` | `.trae/specs/converge-s3a-runtime/spec.md` |
| `converge-s45-render-alignment` | `.trae/specs/converge-s45-render-alignment/spec.md` |
| `converge-s45-unified` | `.trae/specs/converge-s45-unified/spec.md` |
| `f10-website-progress-tree` | `.trae/specs/f10-website-progress-tree/spec.md` |
| `f12-anchor-system` | `.trae/specs/f12-anchor-system/spec.md`; `.trae/specs/f12-anchor-system/checklist.md` |
| `f13-infra-sweep` | `.trae/specs/f13-infra-sweep/spec.md` |
| `f14-session-abstraction` | `.trae/specs/f14-session-abstraction/tasks.md`; `.trae/specs/f14-session-abstraction/checklist.md` |
| `f16-human-viewpoint-livetest` | `.trae/documents/archive/anchors/branches/f16-human-viewpoint-livetest/spec.md` |
| `f17-core-render-consistency` | `.trae/documents/archive/anchors/branches/f17-core-render-consistency/spec.md` |
| `f18-delegation-area-presentation` | `.trae/documents/archive/anchors/branches/f18-delegation-area-presentation/spec.md` |
| `f19-delegation-state-lifecycle` | `.trae/documents/archive/anchors/branches/f19-delegation-state-lifecycle/spec.md` |
| `f20-abort-and-subagent-tooling` | `.trae/documents/archive/anchors/branches/f20-abort-and-subagent-tooling/spec.md` |
| `f21-ide-workbench` | `.trae/documents/archive/anchors/branches/f21-ide-workbench/spec.md` |
| `f22-cross-branch-coordination` | `.trae/documents/archive/anchors/branches/f22-cross-branch-coordination/spec.md` |
| `f23-ac-paradigm-migration` | `.trae/specs/f23-ac-paradigm-migration/spec.md` |
| `f24-beta-final-freeze` | `.trae/specs/f24-beta-final-freeze/spec.md` |
| `f24-dual-channel-suite` | `.trae/specs/f24-dual-channel-suite/spec.md` |
| `f25-eureka-planning-system` | `.trae/specs/f25-eureka-planning-system/spec.md` |
| `f26-mode-switch-system` | `.trae/specs/f26-mode-switch-system/spec.md` |
| `f27-agent-cluster-tree` | `.trae/specs/f27-agent-cluster-tree/spec.md` |
| `f28-capability-fusion` | `.trae/specs/f28-capability-fusion/spec.md` |
| `f29-runtime-config` | `.trae/specs/f29-runtime-config/spec.md` |
| `f30-brand-presentation` | `.trae/specs/f30-brand-presentation/note.md` |
| `f31-architecture-audit` | `.trae/specs/f31-architecture-audit/note.md` (**stale header digest; see §3.1**) |
| `f32-guidance-reconciliation` | `.trae/specs/f32-guidance-reconciliation/spec.md`; `.trae/specs/f32-guidance-reconciliation/checklist.md` |
| `f33-cherry-skill-harvest` | `.trae/specs/f33-cherry-skill-harvest/tasks.md`; `.trae/specs/f33-cherry-skill-harvest/spec.md` |
| `f34-subagent-hang-guard` | `.trae/specs/f34-subagent-hang-guard/checklist.md`; `.trae/specs/f34-subagent-hang-guard/note.md` |
| `f35-ux-soundscape` | `.trae/specs/f35-ux-soundscape/note.md` |
| `f36-kernel-independence` | `.trae/specs/f36-kernel-independence/spec.md`; `.trae/specs/f36-kernel-independence/tasks.md` |
| `f37-b7-reconcile-overhaul` | `.trae/specs/f37-b7-reconcile-overhaul/spec.md` |
| `f37-homura-s-gun` | `.trae/specs/f37-homura-s-gun/spec.md`; `.trae/specs/f37-homura-s-gun/tasks.md` |
| `f7-watcher-optimization` | `.trae/specs/f7-watcher-optimization/spec.md` |
| `f8-delegation-presentation` | `.trae/specs/f8-delegation-presentation/spec.md`; `.trae/specs/f8-delegation-presentation/tasks.md` |
| `f9-blackbox` | `.trae/specs/f9-blackbox/spec.md` |
| `popper-sword` | `.trae/specs/popper-sword/spec.md` |
| `s0-preparation` | `.trae/specs/s0-preparation/spec.md` |
| `s1-activation` | `.trae/specs/s1-activation/spec.md` |
| `s2-b-delegation` | `.trae/specs/s2-b-delegation/spec.md` |
| `s2-continuity` | `.trae/specs/s2-continuity/spec.md` |
| `s3a-power-control` | `.trae/specs/s3a-power-control/spec.md` |
| `s3b-idempotency-branch` | `.trae/specs/s3b-idempotency-branch/spec.md` |
| `s3b-independent-review` | `.trae/specs/s3b-independent-review/spec.md` |
| `s5-finalization` | `.trae/specs/s5-finalization/spec.md` |
| `unfreeze-tune-anchor-purification` | `.trae/specs/unfreeze-tune-anchor-purification/spec.md` |

### 3.3 V3 Demo Relation Register (Not Migration Input)

All ten rows below come from `modules/模块13_Homura-s-gun锚点契约/ui/data/relations_demo.json`; each has `demo:true`. They use task subject slugs, not v2 claim ids. The current 44 headers contain none of these edges.

| ID | Demo source → target | Type |
|---|---|---|
| D1 | `f37-b7-reconcile-overhaul` → `f37-homura-s-gun` | `depends_on` |
| D2 | `f37-homura-s-gun` → `f12-anchor-system` | `refines` |
| D3 | `popper-sword` → `f37-homura-s-gun` | `supports` |
| D4 | `f27-agent-cluster-tree` → `f26-mode-switch-system` | `depends_on` |
| D5 | `f28-capability-fusion` → `f27-agent-cluster-tree` | `supports` |
| D6 | `f34-subagent-hang-guard` → `f27-agent-cluster-tree` | `supports` |
| D7 | `converge-s3a-runtime` → `converge-s45-render-alignment` | `refines` |
| D8 | `converge-s45-render-alignment` → `converge-s45-unified` | `refines` |
| D9 | `f24-beta-final-freeze` → `f37-homura-s-gun` | `depends_on` |
| D10 | `f37-homura-s-gun` → `s5-finalization` | `implements` |

V3.2's 2026-11-19 independent verification says the badge/prompt makes demo status visible and the real relation count remains zero. Use D1–D10 as UI fixture IDs only. They must not seed official `relations[]`, `content_hash`, `state44`, or oracle values.

## 4. V1 to V2 / IRPSG and Relation Decision

### 4.1 Current Contract vs Latest Proposal

| Item | Current fact | Migration proposal / decision state |
|---|---|---|
| Public header schema | `anchor-header/v1`, public `@version 1.0.0`; 14 required fields; `additionalProperties:false`; no `relations`; no v2 schema file. | Relations in a document block require an approved new schema and `s0601` + Geass + human `[V]`. Do not add `relations` under v1 or relax `additionalProperties`. |
| IRPSG projection | `11_homura_header_redesign.md` proposes Identity / Relation / Progress / Standing / Grounds. Current V3.2 UI displays four sections (Identity/Relation/Progress/Basis) after removing the Claim/Declaration section; it is not a frozen shared contract. | Treat IRPSG as a human projection, not new free-text fields in the claim. Align Homura prompt and UI projection semantics before formal migration. |
| Relation shape | Current H-14 header `relations[]` absent 44/44. V3 demo uses task subject slugs, not header claim ids. | Latest proposal: optional claim-level `relations[]`, max 8; six types `supersedes/refines/depends_on/supports/contradicts/implements`; `target` is another claim id; optional `target_generation`, optional `note` ≤200 chars; no inferred edges. Candidate schema file = `public/schema/anchor/anchor_header_v2.schema.json`; candidate family bump = 1.0.0→1.1.0 MINOR. Both require Geass/s0601/human approval; G1/G2/G3/G7 remain unapproved. |
| `evidence` vs `sources` | Current v1 schema and all 44 docs use `evidence`; `claim_type=evidence` remains a valid contract enum. | **Latest design recommendation: keep `evidence` and `claim_type=evidence` mechanically; UI label may say “来源” and “支撑”.** Older `06_v2_implementation_plan.md` proposes renaming to `sources`/`support`. The effective decision is still **UNDECIDABLE** until human `[V]` resolves G5; no rename may be treated as approved. |
| `supersedes` | 44/44 current headers self-reference; 42 generation 3 and 2 generation 4. All 44 body summaries still say generation 1 / supersedes null. | Latest redesign calls self a no-op and proposes null when no prior claim; G4 is unresolved. Do not silently rewrite self, increment generations, or create new target IDs. |
| H-14 semantic status | H-14a raw status is intended to be preserved verbatim. Current physical headers canonicalize every raw source status to `已闭合`, `pending`, or `unverified`; 44/44 differ from raw source. Two lifecycle mappings also disagree (f37-HSG and popper-sword). | Before B0, a human must accept a precise status mapping/reconciliation rule. No inference from UI/fold/previous PASS. |

### 4.2 Field / Hash / Snapshot Effects

| Field / artifact | Expected effect of header-only v2 write | Required check / rule |
|---|---|---|
| `body_hash` | Should remain exactly unchanged if only the entire fenced header is edited and body bytes/LF-normalized text stay unchanged. Current audit recomputed 44/44 and matched. Any body/narrative correction (including generation/supersedes prose) changes it and is a separate explicit change. | Recompute from normalized UTF-8 with the complete declaration fence removed; compare 44/44 before/after. No blank/None representation for timeout. |
| `evidence[].hash` | No rename is recommended. Header-only relation addition should preserve each ref/hash; source changes require rehash and human/owner acknowledgement. Current 184 refs include **1 stale ref**. | Resolve stale F31 note digest before any pilot; validate paths and hashes after every batch. |
| `content_hash` / full document bytes | H14g producer currently constructs `AnchorLeaf(content_hash=sha256(full document bytes))`. Header changes change full document SHA/content hash even if `body_hash` is stable. | Record all old and new document SHA-256 values. The v2 implementation must state whether it uses full bytes or canonical claim fields; do not conflate these definitions. |
| Merkle / root | Current snapshot/oracle root is `sha256:874ec35b5d2330d410c391aa4cf0f785c001a90da2194447c5c03c4aa2d309a8`. If leaf content hashes/generation/status change, root is expected to change; relation edges also change canonical claim/content identity under the proposed model. | Rebuild/replay and independent root verification; any mismatch stops. Never keep the old root as if unchanged. |
| `state44.json` | Independent full-file baseline currently matches all 44 current document byte hashes. A v2 batch changes these full-file hashes and may change parsed status/generation/authority/relations. | Rebuild with an independent implementation, not the producer being checked; require 44 rows, exact source status/authority, expected hash diffs, and `diff=[]` only against an explicitly approved new baseline. |
| `oracle_frozen.json` | Pinned expectations include current 44 counts and root. Any changed root/claims makes the old pin stale. | Keep old pin immutable; generate a reviewed before/after proposal and only re-pin after independent verification and human approval. No automatic pinning. |
| V3 demo file / snapshot | `relations_demo.json` is outside the 44 document hashes and current `real_snapshot` relation data; demo edges must not be copied into production claims. | Disable/demo-separate after real relations are approved; require UI and data counts to report `real` and `demo` separately until then. |

**Read compatibility:** keep v1 read support for all archive/history and rollback; deploy v1+v2 dual-read before any v2 write. A rollback must restore original v1 bytes and preserve the v2 candidate/evidence separately; v1 cannot carry a real relation, so rollback must not silently discard approved relation information.

**B1 authorization conflict:** `11_homura_header_redesign.md §4.1` recommends keeping the 44 existing docs on v1 and using v2 for new docs; this task asks for B1 full-44 migration. The requested B1 therefore needs an explicit human `[V]` override of the latest design recommendation (and decisions G3/G4/G5/G8) before any Homura write. Default remains “do not migrate all 44”.

## 5. B0–B3 Batch Proposal

The batch order follows the requested B0 → B1 → B2 → B3. B0/B1 are **blocked** until the contract and H-14 semantic discrepancies are resolved. A batch may not write source `.trae/specs`, `.eureka/.anchors`, or root `.anchors` in this inventory run.

| Batch | Scope / write face | Owner / dependency | Resources / validation | Rollback | Stop condition |
|---|---|---|---|---|---|
| **B0: 3-doc relation pilot** | Candidate docs: `s1-activation`, `s2-b-delegation`, `s3a-power-control`. Proposed candidate edges: `h14.task.s3a-power-control --depends_on--> h14.task.s1-activation` and `... --depends_on--> h14.task.s2-b-delegation`, based on `.trae/specs/s3a-power-control/spec.md:31` upstream dependency statement. Proposed staging write face: `test_reports/f37/hsg/migration_v2/b0/staging/**`; no source or v1 bytes changed until approval. Do not copy any V3 demo edge. | Homura owns any formal candidate header; source-side GL/owner confirms the dependency evidence; GN-004 independently checks after a complete candidate package; human `[V]` approves relation semantics and schema. **Depends on** public v2 schema gate, prompt refresh, user terminal restart, and H-14 raw-status reconciliation. | Offline/static only; 3 source docs + 2 candidate edges; per-case ≤120s, whole ≤300s, step ≤30s, stall 30s, RSS≤1GB, avail≥6144MB; no dev/live/核/桥. Validate target IDs, direction, relation type, no cycles where prohibited, relation count, body_hash, evidence, old v1 read. | Preserve the three v1 files and their SHA256/body_hash manifest. A failed pilot remains in staging/quarantine; restore source bytes by exact manifest only through Homura/authorized writer; do not discard a real relation without human decision. | Missing v2 contract; relation unsupported by source; human/source owner has not confirmed; a status/authority/evidence value changes unexpectedly; hash mismatch; validator or dual reader disagreement; wall/resource threshold. |
| **B1: H-14 44** | All 44 existing `test_reports/f37/hsg/h14/documents/*.md`. Proposed staging face: `test_reports/f37/hsg/migration_v2/b1/staging/**`; after complete review, Homura publishes the approved set to the H-14 projection face. `relations[]` stays empty unless individually curated; preserve H14 identity and evidence refs. | Homura only for formal writes; H-14 lead/GL-S5-F37 integrates; GN-004 independently verifies the full batch; human H-14f review is required before asserting H-14 acceptance. Depends on B0 PASS, schema `[V]`, source inventory refresh, and resolution of the two status and one evidence anomalies. | 44 docs / 44 claims / 184 refs; no live. Structural validation, 44 body hashes stable if body unchanged, exact evidence hashes, zero fabricated authority, source mapping comparison, v1+v2 dual-read, independent state44 and fold/replay, then review package refresh. | Full 44-file preimage manifest (table above); retain immutable v1 package. Any failed item rolls back the complete batch to its exact preimage; retain failed v2 outputs separately; no partial mixture may be published as accepted. | Any unexplained claim/status/authority/type diff; any relation copied from demo; evidence hash drift; body_hash mismatch; root/oracle diff not expected and approved; one file missing/extra; H-14f not signed. |
| **B2: `.trae/specs` 48 task cohort** | Source face remains read-only. Scope is the H-14a frozen 48-task inventory, not a new directory glob. Proposed output is an append-only migration package under `test_reports/f37/hsg/migration_v2/b2_specs/**` until the canonical destination is human-selected. Reuse the same `h14.task.<slug>` identity for the 44 existing projections; do not create a second claim for the same source. Four H-14a no-doc rows remain excluded/no-claim unless content appears and is classified. | Homura owns any formal declarations. GL-S5-F37 coordinates each source owner for cross-branch semantics; GN-004 independently audits source-to-claim mapping; human `[V]` required before adding the 12 current directories not in H-14a. Depends on B1 and refreshed H-14a mapping. | Read-only scan of source four-anchor presence/status/evidence for the 48 frozen slugs; no all-documents claim generation. 48 scope rows, 44 mapped claims, 4 explicit exclusions; all references rehashed. Offline with same ≤5min wall/resource gates. | Source `.trae/specs` remains untouched. Roll back only the migration package to its before manifest; preserve prior B1 claims. No duplicate IDs or silent reassignment. | Current source scope differs: 59 direct task dirs, 12 not in H-14a, 1 old H-14a empty dir absent. Any unresolved new owner/write conflict, a changed source under a frozen hash, duplicate `id`, or nonempty formerly excluded task blocks the batch pending rebaseline. |
| **B3: legacy / archive** | Read-only identity and duplicate map across root `.anchors` JSON, H-05 classification, 86 archived Markdown copies, `new_standard/documents` and legacy draft. Proposed write face is **none** for an ordinary B3 inventory/reconciliation. A future H-05 seal/tombstone operation is a separate human-window job: Homura writes anchor state; U1 appends events; no file move/delete. | Homura + U1 under the existing HSG topology; human C-HSG-6 classification approval, window token, and C-HSG-12/H2 acceptance are prerequisites; GN-004 T3 reviews migration/rollback evidence. | Recompute exact 86 id set, 62/12/12 buckets, status 74/8/4, current 130 JSON / 44 nonlegacy, source hashes and byte-restore dry-run. No dev/live. Resource ≥6144MB; every finite script gets code-level wall. | For a no-write audit, no rollback needed beyond report hash. For a separately approved tombstone window, preserve all original bytes, U1 append-only, rollback only via authorized `anchor.reopened` + new generation/evidence; never `rm/mv/overwrite`. | C-HSG-6 not approved; C-HSG-12/H2 absent; current legacy IDs not exactly 86; current root count/as-of drift unresolved; U1 unavailable; no unique human-window token; any nonlegacy id included; byte/hash mismatch. |

### 5.1 Batch Interpretation

- B0 is the first **pilot package**, not permission to write. `s3a-power-control` names its upstream dependencies explicitly; this is a better positive candidate than the V3 demos. The existing B7/HSG relation note explicitly says predecessor/active but “does not adjudicate”; it is a negative/ambiguity example, not an edge to assert.
- B1 updates the 44 H-14 projections as one batch after B0; B0 output is staging-only and must not be published as a second live copy.
- B2 is the source reconciliation of the user-specified historical 48-task cohort. The 12 extra current task directories are not silently added. This means “all current `.trae/specs` task directories” remains incomplete until a human chooses whether to expand 48→59.
- B3’s default result is “retain/archive/read-only”; the word “batch” does not imply running archive, deleting, moving, tombstoning, or promoting legacy claims.

### 5.2 Per-Batch Homura Input / Output Contract

| Batch | Immutable input | Required output | Validate + readback | Independent evidence / human gate | Second location / task-id ledger |
|---|---|---|---|---|---|
| B0 | The 3 source docs, current H-14a rows, exact source spec line for each candidate edge, v2 schema hash, approved raw-status rule, demo-edge exclusion list. | Three v2 candidate documents in `migration_v2/b0/staging/`; only the two S3a `depends_on` candidates if GL/source owner confirms. No production publish during pilot. | Schema + relation target/edge validation; old/new header diff; body_hash and evidence hashes; reload through both v1 and v2 readers; exact staging file readback. | Independent parser/validator and blind source check; human `[V]` on relation semantics and the current status correction. | Proposed `migration_v2/b0/LEDGER.md` plus this report. Homura task id and GN-004 id both `not started`. |
| B1 | Frozen 44-file preimage SHA list in §3; current refreshed inventory/classification; approved v2 schema and v1 dual-read; human decision on full-44 migration vs retaining v1. | One complete 44-file v2 staging set + manifest + per-field diff + separate before/after root/state/oracle proposal. Only Homura may publish the approved set to `h14/documents/`. | 44/44 file set, 1 header/1 claim each, exact raw status/authority policy, evidence=184 refs with all SHA valid, no demo edges, body_hash rule, dual-read, independent state44 and fold/replay. | Independent verifier uses source facts not Homura output. GN-004 observation after full evidence; H-14f human review fills `REVIEW_PACKAGE.md §五`. | Proposed `migration_v2/b1/LEDGER.md` plus this report. Both agent IDs `not started`. |
| B2 | Fixed H-14a 48-row slug inventory, current directory delta list, source four-anchor snapshots and all current refs. | 48-row source reconciliation package; at most 44 existing claim identities reused; 4 no-doc exclusions stay no-claim. No second claim copy for an existing slug. | Per-source refs/hash and four-anchor mask re-read; map each claim id to exactly one source_dir; compare mapping/status/authority and record current 12 new dirs separately. | Independent source-to-claim audit; human `[V]` decides whether 12 new directories are a scope extension. | Proposed `migration_v2/b2_specs/LEDGER.md` plus this report. IDs `not started`. |
| B3 | Current 130 root `.anchors` JSON manifest, H-05 86-row classification, 86 archived Markdown IDs, H-12 dry-run, C-HSG-6/12 current signoff state. | Default output is an immutable reconciliation report only. A separately approved archive window may produce tombstone proposal, U1 append record, and post-window manifest; no file move/delete. | Exact 86 ids; 44 nonlegacy exclusion; U1 append count; before/after file bytes; reopen/readback and H-12 rollback; no added/removed ids. | Independent id-set and byte verification; human C-HSG-6 approval, C-HSG-12/H2, one-time window token; GN-004 T3 coverage. | Proposed `migration_v2/b3/LEDGER.md` plus this report. Homura, U1, GN-004 IDs all `not started`. |

The target path and runtime call channel are hard gates, not an implicit convention. The available governance anchor-submission contract addresses logical checkpoint refs under `.anchors`; it does not by itself authorize rewriting the H-14 Markdown projection. Before B0, the refreshed Homura prompt/runtime must explicitly authorize the exact H-14 staging and publication paths and specify how the new Homura session is launched. Do not reinterpret a generic `governance_submit(anchor)` target as a Markdown file path. If the new Homura runtime only supports `.anchors` logical refs, a separate authorized writer interface for the Markdown projection is required; do not bypass it with direct file writes.

### 5.3 Existing H-14 Four-Anchor and Signature State

- H-14a/b/c/d/e machine artifacts exist; H-14f review artifacts exist, but `REVIEW_PACKAGE.md §五` remains blank. H-14f has no human result.
- C-HSG-6 has an 86-id classification and dry-run evidence, but no human classification approval. C-HSG-12 has dry-run only; no real `.anchors` window, tombstone, reopen, or H2 signoff.
- `current-note.md` (2026-11-18) still says f37 is not finally closed and lists H-14f/C-HSG-6/C-HSG-12 as residuals. The H-14e 2026-11-02 snapshot and H-14d 2026-11-03 recheck are historical. The H-14g / `state44.json` / oracle root are the current machine baseline observed here, not a human signoff.

## 6. Homura Invocation / Task-ID / Restart Contract

### 6.1 Per-Batch Input and Output

Each future Homura invocation receives, in the prompt and attached manifest:

1. This report revision and batch id; the exact immutable source paths and SHA-256 values; source scope; current H-14a classification row; schema version; relation proposal with source evidence; excluded alternatives; rollback directory/manifest; resource/time-wall limits.
2. Explicit roles: Homura is the sole formal writer; this leaf/other agents are read-only; GN-004 is an independent observer; human `[V]` decisions are not delegated to Homura.
3. Required output: per-file before/after SHA256, parsed old/new headers, field diff, `body_hash` recomputation, evidence-ref verification, `anchor_validate` result, v1+v2 readback, independent audit diff, root/state44/oracle proposal, stop/rollback result, and residuals.

Required checks after Homura returns:

1. `validate`: official schema validator plus independent parser; no missing/extra claim, authority promotion, source-status normalization, copied demo edge, self/ghost target, or hidden relation.
2. `readback`: reopen the exact written bytes and compare every field to the approved proposal; run existing v1 and proposed v2 readers on the same sample. Timeout is `UNDECIDABLE`, never empty/false/zero.
3. Independent verification: verifier must not reuse Homura's generated expected values as its oracle. It recomputes source hashes/mapping and a separate v2 projection; GN-004 is optional by general policy but mandatory for the proposed HSG migration review package, and never an authorization or “pass” stamp.
4. `task_id`: capture exact returned `task_id` from the task/governance launch result; record `batch_id`, `subagent_type=Homura`, `actual_agent_id`, source, purpose, output path, second ledger, status, previous id/retry reason. No ID is invented. Current ledger state: B0–B3 `not started`, no actual task_id.

### 6.1 Planned Task-ID Ledger (No Calls Made)

| Stage / [P] | Proposed dispatch route / role | Expected artifact | Actual Homura session id (`task_id`/`child_session_id`) | `submission_id` | Second location | Group owner / rollback | Status |
|---|---|---|---|---|---|---|---|
| B0 / serial 1 | Homura governance executor (route must be frozen; not dispatched) | 3-doc staging set + validation/readback package | 未启动 | 未创建 | Proposed `migration_v2/b0/LEDGER.md` | GL-S5-F37; restore 3 v1 hashes | 待启动 |
| B1 / serial 2 | Homura governance executor (route must be frozen; not dispatched) | 44-doc complete staging set + full diff/readback | 未启动 | 未创建 | Proposed `migration_v2/b1/LEDGER.md` | GL-S5-F37; restore full 44 preimage | 待启动 |
| B2 / serial 3 | Homura governance executor (route must be frozen; not dispatched) | 48-row source reconciliation, no duplicate ids | 未启动 | 未创建 | Proposed `migration_v2/b2_specs/LEDGER.md` | GL-S5-F37 + source owners; rollback package only | 待启动 |
| B3 / serial 4 | Homura + U1 for separately approved window | Legacy id reconciliation; optional later tombstone package | 未启动 | 未创建 | Proposed `migration_v2/b3/LEDGER.md` | GL-S5-F37/U1; append-only reopen path | 待启动 |

These are planned ledger rows, not launches. No `task_id` was observed in this inventory turn. On dispatch, capture the exact returned `task_id` or `child_session_id`; retain `submission_id` only as the transaction id, never as agent identity. Record the GN-004 session id in a separate reviewer row after an actual independent observation.

### 6.2 User Terminal-Restart Stop

**Stop id: `HSG-MIG-STOP-01`, state `WAIT_USER_PROMPT_REFRESH_AND_TERMINAL_RESTART`.** This report records the stop; no Homura call is dispatched before it.

1. Before the user restarts: leave all source and protected files unchanged; preserve this report and current SHA manifests; do not run Homura; do not update current-note from this leaf.
2. After the user refreshes the Homura prompt and restarts the terminal: the main thread rereads root AGENTS + all four HSG anchors + HSG note + this report; records prompt path/hash and restart acknowledgement in the authorized run ledger; recomputes the B0 source hashes and the currently stale evidence ref.
3. If prompt hash, v2 contract version, H-14 source mapping, resource preflight, or report SHA differs from this basis, return to `BLOCKED(rebaseline)` and issue a new inventory revision. Do not resume using a summary alone.
4. Only after those checks and explicit `[V]` may the main thread dispatch B0 to Homura and capture its real task_id. This leaf does not call Homura or record a fabricated task_id.

Prompt baseline to record again after restart: `.opencode/agents/Homura/prompt.md`, `.eureka/agents/Homura/prompt.md`, and `modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md` are currently byte-identical, 23,381 bytes each, SHA-256 `sha256:bd7adea897e1b0f8f8c930093c62d6fd726d194f12f002baea2d21106008cb29`. This is the pre-refresh read-only baseline, not authorization to edit any prompt. The restart gate must verify the newly approved prompt hash in the runtime-loaded Homura source; merely seeing a modified file on disk is insufficient.

## 7. Machine Evidence and Human Signoff

| Gate / path | Machine-verifiable portion | Human-only portion / current state |
|---|---|---|
| B0/B1 relation and header | v2 schema; `id/target` resolution; relation types/direction/cycles/cap; bytes/body_hash/evidence hashes; source→header field equality; dual-read and independent state/root compare. | Whether each relation expresses real project semantics (G1/G2/G3/G7), whether H14 field corrections are acceptable, and whether a header schema v2/prompt change is authorized. |
| H-14f | Current report/evidence hashes, field parsing, schema checks, missing anchors, and red/green oracle checks can be machine-checked. | Human Q1–Q4 review: source status/authority, evidence SHA, residual completeness, and whether system/UI meets intent. Entry = `test_reports/f37/hsg/h14/f/REVIEW_PACKAGE.md`; fill **§五** (currently blank). Short route = `SHORTEST_PATH_3.md`; this review is not delegated. |
| C-HSG-6 | Exact 86 id set; buckets `62/12/12`; status counts `74/8/4`; current `.anchors` presence and byte hashes. | Human approval of the exact 86 legacy IDs and explicit exclusion of 44 current nonlegacy IDs. Entry = `test_reports/f37/hsg/h05/legacy_classification.json` plus `test_reports/f37/hsg/h12/human_live_checklist.md §III A1`. Current: unsigned. |
| C-HSG-12 / H2 | Dry-run/replay/hash equality, U1 append event count, tombstone/reopen evidence, and independent T3 coverage. | Human H2 final signoff and one-time migration-window authorization. Entry = `test_reports/f37/hsg/h12/human_live_checklist.md §III A2/A3/A6`, `h12/evidence_matrix.md`, plus the HSG main-thread human decision record; H2/A6 is explicitly “不可代签”. Current: dry-run only, no human window, no H2. |
| Current-note / G2 | Seven-field diff can be checked by the main thread. | Current-note write is main-thread-only; not updated here. Global closeout cannot be claimed before that main-thread action. |

**H-14f/C-HSG-6/C-HSG-12 are not interchangeable.** A machine-green H14g/current UI or GN-004 observation does not perform H-14f, approve the legacy set, execute the real window, or sign H2.

## 8. Risks and Stop Conditions

| Risk | Current evidence | Required handling |
|---|---|---|
| Source/status drift | 44/44 header `asserted_status` differs from H-14a raw `status_raw.value`; `status` differs for `f37-homura-s-gun` and `popper-sword`. H14f is blank. | Block B0/B1 until a human-approved exact-source mapping/reconciliation; never normalize to “已闭合” from UI/fold. |
| Stale evidence / duplicate source fingerprints | 1/184 evidence refs stale; F31 note has header digest `4c58...`, body listing digest `cbef...`, current source `62c3...`. | Refresh after source owners stabilize; both duplicates must be reconciled; do not accept old `merge_audit.json`/Nov3 `recheck` as current. |
| `supersedes` / generation drift | 44/44 self `supersedes`; 42 gen3 / 2 gen4; 44 bodies say gen1/null. Latest report 11 G4 is unresolved. | No silent null/self cleanup or generation bump. Obtain `[V]`; maintain old bytes and separate migration diff. |
| Demo relation promoted to fact | Current V3 has 10 demo edges / 13 endpoints, but zero real relation fields. UI now labels demo visibly; the JSON is not a source proof. | Never ingest `relations_demo.json`; derive a real relation from source text and owner confirmation; use demo only for UI fixtures. |
| Duplicate generation / authority promotion | H-14 has 44 projections for the 48-task cohort; legacy has 86 id claims and multiple mirrors; current root `.anchors` has 44 nonlegacy ids. | Deduplicate by stable claim id + generation + source scope. Never merge by filename/subject alone, and never treat legacy IDs as the 48 tasks. |
| Version / consumer mismatch | Public has only v1; `06_v2_implementation_plan` says rename evidence→sources/support while newest `11_homura_header_redesign` says retain fields and add relations; no `[V]` settled G5. | Freeze one contract via s0601/Geass/human before B0. Keep v1 dual-read and do not mix an unapproved v2 into production. |
| Snapshot/oracle/root rollover | Current root is `874ec35b...`; `state44`/oracle match current 44 bytes; header edits change full-byte leaf hash/root. | Independent re-generation, approved before/after manifest and explicit oracle re-pin; no self-repin. |
| Cross-branch/large-scope/long wall | Current 59 task dirs vs fixed 48; `.trae/documents` 2,121 md vs old 1,619; root `.anchors` 130 vs historical 94/99. | Keep exact scope; coordinate added tasks with their owners; split/stop under code-level walls and resource gates; no whole-corpus claims. |

Immediate stop conditions: any protected-path write without owner approval; schema not frozen; prompt/restart checkpoint absent; preflight manifest drift; evidence hash mismatch; any status/authority change beyond approved mapping; candidate relation unresolved/ghost/self/duplicate/cycle; missing rollback bytes; failed independent readback; budget/wall/avail/RSS threshold; human seat omitted or filled by an agent.

## 9. Recommendation: First Three Documents Only

**Proposed B0 sample set after prompt refresh and terminal restart:**

1. `.trae/specs/s1-activation/` → `test_reports/f37/hsg/h14/documents/s1-activation.md`
2. `.trae/specs/s2-b-delegation/` → `test_reports/f37/hsg/h14/documents/s2-b-delegation.md`
3. `.trae/specs/s3a-power-control/` → `test_reports/f37/hsg/h14/documents/s3a-power-control.md`

These three let the pilot test two `depends_on` relations from the explicit S3a upstream list (`.trae/specs/s3a-power-control/spec.md:31`) and exercise distinct human authority actors. The edges are **candidates**, not authorized truth, until the source owner and human `[V]` confirm them. Homura must preserve the source raw assertions, keep `evidence` naming under the recommended design, and add no V3 demo edges. Because all current H-14 `asserted_status` fields differ from their source raw values, this three-document pilot is currently **BLOCKED**, not a green first write.

## 10. Read-Only Closeout

- Current migration inventory target did not exist before this run; its parent `full_authorization/` exists.
- Only this report is written. `public/`, `.eureka/.anchors/`, root `.anchors/`, `.trae/specs/**`, `.trae/documents/**`, all 44 source documents, prompts, snapshots, oracle and state44 remain unchanged by this task.
- No Homura/GN-004 was dispatched. No product test, live, dev, kernel, or bridge was run. Read-only scans observed no in-process output or temp file.
- This inventory status is `未闭合` for migration planning and `当前不可判定` for whether all current 59 `.trae/specs` task directories belong in the requested 48-task B2 scope. No task, batch, H-14, C-HSG-6, C-HSG-12, or F37 closure is claimed.
