# B0_REPORT — deterministic writer rebuild of v2 staging (3 anchors)

> Scope: `test_reports/f37/hsg/migration_v2/b0/**` only.
> Sources (`h14/documents/*.md`), the other 44 anchors, `public/`, prompts, UI, Cherry and `.anchors` were **not** written.
> Homura was **not** called; nothing was published.

## 1. Verdict

**PASS — the three staging documents are ready to be handed to Homura for a read-only formalization review.**

| acceptance item | result |
|---|---|
| 3 staging bodies byte-equal to source (only header changes) | 3/3 PASS |
| `body_hash` recomputed == declared == source | 3/3 PASS |
| strict UTF-8, zero U+FFFD / BOM / mojibake | 3/3 PASS |
| v2 schema + relations schema + `anchor_validate` (v2) | PASS (3 files / 3 claims / 0 violations) |
| only-s3a relations, each with a written basis | 2 edges, basis `spec.md:31` |
| source sha256 unchanged | 3/3 PASS |
| prior Homura staging preserved | `b0/homura_broken_attempt/` |
| red-before-green (UTF-8 / body_hash / relation target …) | 6/6 red cases caught + green PASS |

## 2. What was built

| file | role |
|---|---|
| `b0/b0_builder.py` | stdlib-only deterministic writer: validates v1 sources (schema/14 fields/UTF-8/body_hash **and** a frozen known-good body_hash oracle), rebuilds the fenced block as `anchor-header/v2`, preserves the 14 fields, writes `staging/`, `manifest.json`, `baseline.json` |
| `b0/b0_check.py` | independent checker: strict UTF-8, body byte equality, body_hash, public v2 + relations schema, relation semantics, source immutability (64 checks) |
| `b0/b0_redgreen.py` | determinism + green + 6 red mutations + basis gate + public validator; writes `B0_REDGREEN.json` |
| `b0/staging/*.md` | the three v2 documents |
| `b0/manifest.json`, `b0/baseline.json` | machine-readable build record / source baseline |
| `b0/B0_VALIDATE.json` | raw `anchor_validate` payload (policy=enforce, carrier=header) |
| `b0/B0_REDGREEN.json` | red-before-green evidence |

The writer refuses rather than infers: if `spec.md:31` did not declare `上游依赖阶段 … S1 … S2-b`, it would emit **no** relations and the manifest verdict would be `BLOCKED` (exercised in the red-green run with a fake spec).

## 3. UTF-8 evidence

- Every staging file was decoded with strict `utf-8` (no `errors=` fallback) and re-checked on read-back.
- U+FFFD count = 0, GBK-mojibake marker `锟` = 0, no UTF-8 BOM, LF only, 3/3.
- `no_replacement_char:*` is a named check in `b0_check.py`; the red case that replaces `任务锚点` with `任<U+FFFD>锚点` is caught (`no_replacement_char:s2-b-delegation`).

> Honest note on the incident: at backup time the on-disk prior staging decoded cleanly (0 U+FFFD). The reported `已闭�?` corruption is therefore not present in the *preserved snapshot* — it may have been an earlier/transient copy or a console-decoding artifact of the reporting run. Bytes were preserved verbatim anyway (`homura_broken_attempt/PROVENANCE.md`), and the new staging is generated from sources by a deterministic writer rather than from that snapshot. Notably the rebuilt staging reproduces the preserved SHAs exactly, i.e. the intended content was already correct in those bytes.

## 4. body_hash evidence (unchanged, recomputed not rewritten)

| doc | declared == recomputed == source |
|---|---|
| s1-activation | `sha256:4bdd33c96a5de7eefcd3180d46efb138bf664a3aead4b5774b28983a4e38c089` |
| s2-b-delegation | `sha256:d9dead8c80056be8e03fa6c3adf715cc09c2744fe66d42ac0643e690d11c6b05` |
| s3a-power-control | `sha256:e93ee6aab4b9ef7ee3b82ae9e4f953edb8a05c5fa019c3711ec2cc8b8f3bae68` |

The checker also re-derives the body with the block removed and compares raw bytes against the source body, so a header-only edit cannot hide a body drift.

## 5. Source immutability

| doc | source sha256 (before == after) |
|---|---|
| s1-activation | `sha256:c4dd5c4e6476d1ba6de19b6bb4ec88880c01b774509c644f30581b8c193b055d` |
| s2-b-delegation | `sha256:bee79b9d7c0f2089e10118c8c832cb5fc9844909301d1288192de0b708fa7d93` |
| s3a-power-control | `sha256:9bad2a4ab41b70427122bc8c6e226d3cf6c04bede819ba15370d127c060c38ad` |

`baseline.json` records these at build time; `b0_check.py` re-hashes the live sources against that baseline on every run (`source_sha_unchanged:*`).

## 6. Relations basis

- Only `s3a-power-control` carries relations: `depends_on → h14.task.s1-activation`, `depends_on → h14.task.s2-b-delegation`.
- Basis `.trae/specs/s3a-power-control/spec.md:31` (file sha `sha256:e95d8855504d745494bec171c053afe11fe1bb661803066fbfd9f6df43ac1dd1`):
  `上游依赖阶段：S1（能动，已闭合…）；S2（不忘，已闭合…）；S2-b（委派显式展示，已闭合——2026-08-13）`
- s1/s2 `relations = []`; no derived edges, no self-target, 2 ≤ 8.

## 7. Mechanical validation

`anchor_validate.py` (public v2 schema, `EUREKA_HSG_HEADER=enforce`, `--carrier header --hash-scope all --cross-doc`):

```text
files=3 claims=3 violations=0 block=0 warn=0 hash_recomputations=12
ah_carrier={"header":3}  verdict=PASS
```

`b0_check.py` green run: 64 checks, 0 failed, verdict `PASS`.

## 8. Red-before-green (oracle discrimination)

| case | mutation | caught by |
|---|---|---|
| invalid_utf8 | append byte `0xFF` | `utf8_strict:s1-activation` |
| replacement_char | `任<U+FFFD>锚点` | `no_replacement_char:s2-b-delegation` (+body/hash) |
| body_drift | append a body line | `body_hash_recompute:s1-activation` (+body equality) |
| relation_target | retarget to `h14.task.does-not-exist` | `relations_targets_resolvable:s3a-power-control` |
| relation_self | target = own claim id | `relations_no_self:s3a-power-control` |
| claim_field_drift | `status: closed → archived` | `fields_identical_14:s3a-power-control` |
| basis_missing | fake spec without line 31 | builder refuses relations (`ok=false`) |
| green | untouched staging | `PASS` |
| determinism | two independent builds + in-place rebuild | identical bytes / canonical manifest / baseline |

All 6 red cases produced `FAIL` with the expected named rule; none was a false green. Executed through the F40 entry adapter:

- `test_reports/f37/hsg/migration_v2/b0/adapter_evidence/b0_redgreen/result.json` → `status=PASS`, `exit_code=0`, `wall=1.04s / 120s`
- evidence set present: `result.json`, `time_wall.json`, `preflight.json`, `cmd.json`, `stdout.log`, `stderr.log`, `progress.txt`, `resources.json`, `orphans.json`

## 9. Residuals / limits (explicit, not silent)

1. The builder itself does **not** run JSON-Schema; structural contract validation is delegated to `b0_check.py` + `anchor_validate.py` (now both green). This keeps the writer stdlib-only.
2. `supersedes` is `h14.task.<own-id>` in the sources (generation 3). Per instruction it is preserved verbatim; `anchor_validate` emits an informational L-06 note ("target not present in validation set; not judged"), not a violation. Cross-time resolution stays with H-07/notary.
3. The s3a "上游依赖" basis is textual (`spec.md:31`), not a machine-authored relation proposal from D2; this pilot only proves the writer's deterministic path, not general relation inference (which the interface forbids).
4. No formalization, no `.anchors` write, no publish, no Homura call. This report is **not** a closure claim; formalization review is Homura's next read-only step.
5. Out of scope by instruction: `.trae/documents/` change record was not written (writable face is `b0/**`); this report + `B0_LEDGER.md` are the change record for this pilot.

## 10. Decision

**Yes — submit to Homura for read-only formalization.** Inputs: `b0/staging/`, `b0/manifest.json`, `b0/baseline.json`, `b0/B0_VALIDATE.json`, `b0/B0_REDGREEN.json`.
