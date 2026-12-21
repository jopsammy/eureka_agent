# B0_LEDGER — deterministic writer rebuild ledger

> Role: **B0 deterministic-writer implementation leaf** under the lelouch/Zero-authorized branch.
> Leaf closure unit only; no subagents were launched, so there is no child `task_id` to register.
> Writable face used: `test_reports/f37/hsg/migration_v2/b0/**` (sources, other 44 anchors, `public/`, prompts, UI, Cherry, `.anchors` untouched).
> Forced skill: `G0-zero-mask-meta-discipline-ritual` (recalled at session start; leaf role per `references/leaf.md`).

## 0. Planning hook (rules-1 §4.1)

```text
规划三问结论：Q1=是｜Q2=否｜Q3=否｜定档=L0
```

Single closure (one builder + checker + red-green + reports), no parallel/shared write face, no contract/public/irreversible action.

## 1. Environment

| item | value |
|---|---|
| repo root | `D:\eureka_agent` |
| python | 3.13.5 (Windows-11-10.0.26200) |
| jsonschema (checker/validator) | 4.25.1 |
| F40 adapter | `test_reports/_harness/test_entry_adapter.py` |
| anchor validator | `modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py` @ `1.0.0` |
| header policy | `EUREKA_HSG_HEADER=enforce` |

## 2. Artifacts created (sha256)

| artifact | bytes | sha256 |
|---|---|---|
| `b0/b0_builder.py` | 17834 | `c7048e05f0f2d8b61467e0bb7c7d712ed9c315b7696d98da4dd85d7bfed6456a` |
| `b0/b0_check.py` | 13460 | `b5963422f7107c346ec619419b392121668a82228b63f05d6a81c46ec04e1aeb` |
| `b0/b0_redgreen.py` | 11904 | `dc58b358b69fda950f552b15fc7aeae32351420064f629733288d1fec795fd3e` |
| `b0/staging/s1-activation.md` | 6819 | `55f98ee29c7229c260f419d50182f59feb50903452dc82fb248db209e8ba2e1f` |
| `b0/staging/s2-b-delegation.md` | 6426 | `83c9fea29348478c304e4ecf2b3c7fc684bcd7a0eb321f4f72b2bb48ba386195` |
| `b0/staging/s3a-power-control.md` | 7324 | `194f4d5f5a53ebd85e6319da51b3fa0febc45096483cc6ae1f8a831ff19d0c68` |
| `b0/manifest.json` | 5502 | `aae947430ec40bc162047c401fc477edcb58087be577e75cc79a76198cd7bdf9` |
| `b0/baseline.json` | 3179 | `1c13e5e0612c659fcd8dcbc162012417a0a6e4472ffdea133b9704f6e4808825` |
| `b0/B0_VALIDATE.json` | 4403 | `0e916f41e66bb4f06446d1944bfafabf48fec11dc54a3ac8b1932d8795c0d837` |
| `b0/B0_REDGREEN.json` | 5277 | `6bc3b9f3d58882182b75efe86fb0ba672cdb57b4884e6fdeaf67d260ff54c050` |
| `b0/B0_DIFF.md` | 3060 | `3e9ab3378ac52e3ff94d223e89700d2ac5a6631ccca933facde6256e2d5e9048` |

Note: staging SHAs are identical to the preserved `homura_broken_attempt/` copies — the deterministic writer reproduces the intended bytes exactly (see `B0_REPORT.md §3` honest note).

## 3. Preserved prior attempt (not deleted, not consumed)

`b0/homura_broken_attempt/` holds verbatim copies of the prior `staging/*.md` plus prior `BASELINE.json` / `B0_VALIDATE.json`; fingerprints and provenance are in `homura_broken_attempt/PROVENANCE.md`.

## 4. Commands executed

```text
# 1) build staging + manifest + baseline
python test_reports\f37\hsg\migration_v2\b0\b0_builder.py
→ verdict=PASS, 3 docs, relations only on s3a (basis spec.md:31 ok)

# 2) red-before-green through the single test entry (F40 adapter)
python test_reports\_harness\test_entry_adapter.py ^
  --script test_reports/f37/hsg/migration_v2/b0/b0_redgreen.py ^
  --cwd D:\eureka_agent --case-id b0_redgreen ^
  --case-timeout-s 120 --whole-timeout-s 300 --stall-s 60 ^
  --approved-overrun --approval-ref "f37-hsg-b0-writer-2026-11-19" ^
  --evidence-dir test_reports/f37/hsg/migration_v2/b0/adapter_evidence ^
  --json-out test_reports/f37/hsg/migration_v2/b0/adapter_evidence/summary.json
→ status=PASS exit=0 wall=1.04s/120s

# 3) public validator (also invoked inside b0_redgreen.py)
python modules\模块13_Homura-s-gun锚点契约\validators\anchor_validate.py ^
  test_reports/f37/hsg/migration_v2/b0/staging ^
  --carrier header --hash-scope all --cross-doc --timeout 30 ^
  --json-out test_reports/f37/hsg/migration_v2/b0/B0_VALIDATE.json
→ files=3 claims=3 violations=0 block=0 hash_recomputations=12 verdict=PASS
```

## 5. F40 evidence pointer

`b0/adapter_evidence/b0_redgreen/` → `result.json` (`status=PASS`), `time_wall.json`, `preflight.json`, `cmd.json`, `stdout.log`, `stderr.log`, `progress.txt`, `resources.json`, `orphans.json`; aggregate at `b0/adapter_evidence/summary.json`.

## 6. Progress (three-section handover)

- **Project process:** recalled G0 → inspected v1 sources / v2 contract / validator → built `b0_builder.py` → built independent `b0_check.py` → built `b0_redgreen.py` → built staging → ran adapter (red-green + validator) → wrote reports.
- **Handover status:** **已闭合（本叶范围）** — build PASS, checker PASS (64 checks), validator PASS, 6/6 red cases caught, determinism PASS. Global/S5 state not touched.
- **Final result:** staging is a faithful v2 projection (body bytes + 3/3 body_hash + source SHAs unchanged); relations only on s3a with explicit `spec.md:31` basis; ready for Homura read-only formalization.

## 7. Fallback points

| failure | fallback |
|---|---|
| builder rejects a source | restore source is unnecessary (read-only); inspect `baseline.json` fingerprints and re-derive |
| checker disagrees with validator | `B0_VALIDATE.json` is the public-contract truth; adjust builder (never the staging by hand) |
| relation basis unavailable | builder emits `BLOCKED`, relations refused, no partial write (basis gate tested) |
| need to undo | delete/regenerate `b0/staging/` via `b0_builder.py`; prior attempt remains in `homura_broken_attempt/` |

## 8. Boundaries honoured

- No write to the 3 sources, the 44 other anchors, `public/`, prompts, UI, Cherry, `.anchors`, `.trae/`.
- No Homura call, no publish, no `.anchors` formalization, no closure claim outside this ledger's leaf scope.
- `.trae/documents/` change record intentionally not written (out of the granted writable face); this ledger + `B0_REPORT.md` are the record.
