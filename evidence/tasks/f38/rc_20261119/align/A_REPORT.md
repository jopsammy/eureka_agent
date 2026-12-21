# A_REPORT — Rc feature-alignment leaf (f38 / Rc / A)

> Leaf: `f38 / Rc / A` (leaf, **does not declare closure upward**).
> Authority: `RC_PREREG.md` §6 (frozen `RCPREREG-20261119-v1`) +
> `RC_PREREG_AMENDMENT-01.md` (effective v1.1) +
> `20261119_模块0_Rc回合轴证据指导.md` §3.1 (leg A) / §4 (R5) / §5 (G1).
> Scope: compare the offline-simulation feature table with the E (real-CUI replay
> fixture) feature table, apply the preregistered thresholds, decide G1.
> **Does not write `C_d`, does not modify offline / E / PREREG / product code.**

This file is the process evidence (commands / walls / self-check / red-first).
The human-readable verdict lives in `../RC_ALIGN.md`; the machine-readable
payload is `RC_ALIGN.json`.

---

## 1. Bottom line

**G1 = `model-conditional` (not closed).**

| Core feature | KS p | median ratio | verdict |
|---|---:|---:|---|
| `tools_per_turn` | 1.6e-146 | 0.429 | **FAIL** |
| `checkpoint_bytes` | ≈0 (underflow) | 15.928 | **FAIL** |
| event types (5 time points, occurrence) | chi2 p 1.97e-67 / **TVD 0.060** | — | **PASS** (via TVD, per "chi2 OR TVD") |

- Reweighting attempt: **failed** (attainable offline mass 0.1922, ESS 40.8 < 200,
  weighted core features still red).
- `turn_length_s`, `write_bytes`, `bash_ratio`: **NOT_ALIGNABLE** (see §3).
- ⇒ the offline `C_d` **must not** be extrapolated to a real / production coverage claim.

---

## 2. Exact command (single case, F40 adapter only)

Run from repo root `D:\eureka_agent`.

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --evidence-dir test_reports/f38/rc_20261119/align/f40/align_final `
  --case-id align-analyze `
  --script test_reports/f38/rc_20261119/align/analyze_align.py `
  --script-arg --offline --script-arg test_reports/f38/rc_20261119/offline/sim/features_offline.jsonl `
  --script-arg --e2e --script-arg test_reports/f38/rc_20261119/e2e/features_e2e.jsonl `
  --script-arg --out --script-arg test_reports/f38/rc_20261119/align/RC_ALIGN.json `
  --script-arg --deadline-s --script-arg 100
```

No overrun approval was needed: `case = whole = 120 s`. In-code walls default to
`--deadline-s 100` / `--step-s 30` / `--stall-s 30`.

Prior runs in this session (superseded, kept only as audit trail):

| evidence dir | purpose | status | note |
|---|---|---|---|
| `align/f40/align_smoke/` | first smoke | PASS (5.25 s) | weighted-KS bootstrap p-value was **defective (D-T1,恒真)**; payload `align/align_smoke.json` |
| `align/f40/align_dry2/` | after fixing the criterion | PASS (1.57 s) | payload `align/align_dry2.json` |
| **`align/f40/align_final/`** | **authoritative** | **PASS (2.08 s)** | payload = `align/RC_ALIGN.json` |

---

## 3. Alignment scope (why three features are excluded)

E is a **real-CUI, real-filesystem, private-workspace replay fixture** with
**synthetic content**. It is not a captured production session. Therefore:

| Feature | Status | Measurement justification |
|---|---|---|
| `turn_length_s` | `NOT_ALIGNABLE` | E = fixture replay wall (~0.33–0.60 s/turn); offline = declared LogNormal(median 30 s). No production turn inter-arrival exists on the E side. |
| `write_bytes` | `NOT_ALIGNABLE` | E = real bytes into a synthetic 13-file fixture (60–160 B/turn); offline = declared LogNormal(median 4096 B). Volume is fixture-content driven. |
| `bash_ratio` | `NOT_ALIGNABLE` | E = `null` on 300/300 rows (`NOT_MEASURABLE(watcher absent)`). No substitute value was fabricated; the offline declared Beta(2,8) is not used as a stand-in. |

These are **UNDECIDABLE, not PASS and not FAIL**; none of their values may be
quoted as evidence of alignment.

---

## 4. Walls and resources (from `f40/align_final/`)

| Item | Value |
|---|---:|
| adapter status | `PASS` (`natural_exit`, exit 0) |
| case wall / limit | **2.079 s** / 120 s |
| whole wall / limit | 2.1 s / 120 s |
| in-code deadline / step / stall | 100 s / 30 s / 30 s (never tripped) |
| in-code elapsed | 0.697 s |
| child RSS max | **109.3 MB** (< 1024 MB) |
| adapter RSS max | 28.2 MB |
| avail min | **13884.4 MB** (≥ 6144 MB) |
| orphans | **0** |
| shared surface | **not touched** — no listener opened; 4096 / 8770 / 23333 / 23336 never connected or bound; no process killed by name |

Nine-piece evidence present under `f40/align_final/`:
`summary.json`, `adapter.log`, `align-analyze/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}.json|log|txt`.

Progress heartbeat (`PROGRESS {...}` lines) is written to `progress.txt` /
`stdout.log`; phases: `start → loaded → self_check → features_done → events_done →
reweight_done → red_first_done → exit`.

---

## 5. Instrument self-check (must hold before any red/green claim)

| Check | Result |
|---|---|
| offline rows read = non-blank lines = expected | **5000 / 5000 / 5000** ✓ |
| E rows read = non-blank lines = expected | **300 / 300 / 300** ✓ |
| parse errors | 0 / 0 ✓ |
| required fields missing | 0 (both sides) ✓ |
| nulls | `bash_ratio`: E 300, offline 0; all other monitored fields 0 — **as expected** ✓ |
| distributions non-degenerate (observation really happened) | `tools_per_turn` distinct 17 (off) / 6 (E); `checkpoint_bytes` distinct 4473 (off) / 119 (E) ✓ |
| E shape | 10 scenarios × 30 turns ✓ |
| input SHA256 recorded, files untouched | `ee65b57f…` (off) / `5c0cd5c7…` (E) ✓ |
| overall | **PASS** (`status=PASS`) |

If any of these had failed, the script sets `analysis_status=UNDECIDABLE` and exits
non-zero; the G1 verdict is then forced to `UNDECIDABLE` rather than reported as
product red/green.

---

## 6. Red-first proofs (4/4 valid; two-run: RED must raise, GREEN must pass)

| ID | Criterion under test | RED (counterfactual) | GREEN | Observed | valid |
|---|---|---|---|---|---|
| RF1 | KS p ≥ 0.05 for an i.i.d. split of one distribution | `assert p < 0.05` → **AssertionError** | `p ≥ 0.05` | p = 0.3227 | ✓ |
| RF2 | KS p < 0.05 for a ≈ +42% median shift | `assert p ≥ 0.05` → **AssertionError** | `p < 0.05` | p = 3.59e-46 | ✓ |
| RF3 | TVD ≤ 0.15 for identical vectors, > 0.15 for a 0.4 shift | `assert tvd(identity) > 0.15` → **AssertionError** | identity 0 / shift 0.40 | 0.0 / 0.4 | ✓ |
| RF4 | weighted-KS (asymp, ESS) p ≥ 0.05 same-dist, p < 0.05 on +20 s shift | `assert p_shift ≥ 0.05` → **AssertionError** | both | p = 0.3313 / 5.0e-60 | ✓ |

RF4 was added **because** the first implementation's weighted-KS p-value could not
go red (see §7).

---

## 7. Methodology note: a rejected criterion (D-T1 oracle defect, fixed)

First smoke (`align/f40/align_smoke/`) computed the weighted-KS p-value by
bootstrapping **from the weighted E distribution itself**. Under that null the
observed statistic is compared against resamples of its *own* distribution, so the
p-value sits at ≈0.5 even for D = 0.72 (it reported p = 0.497 for
`tools_per_turn`). That is a恒真 criterion (D-T1): it can never go red on a real
mismatch.

Fix: weighted asymptotic two-sample KS (Kolmogorov `Q_KS` law) with the E side's
effective size set to the Kish ESS. Under the fix, D = 0.72 with ESS = 40.8 gives
p = 1.6e-19 (i.e. it now goes red where it should), and RF4 pins this behaviour.

Note both variants agree on the verdict — the median-ratio leg already failed. The
fix matters because a green p-value from the defective version could otherwise
have been (wrongly) used to argue "the weighted KS passes".

---

## 8. Reweighting (prereg-mandated; deviation documented, thresholds unchanged)

- **Deviation-by-necessity**: PREREG §6 asks for `turn_length` quintiles × `tools`
  tertiles. `turn_length_s` is `NOT_ALIGNABLE` here, so the axis is
  `tools_per_turn` quintiles × `checkpoint_bytes` tertiles. **Thresholds, ESS floor
  (200) and judgement rules are unchanged.**
- Offline-defined edges: tools `[5, 6, 7, 9]` (integer ties collapse the requested
  quintiles), checkpoint `[881.41, 1940.54]`.
- 15 cells, only **2** populated on both sides.
- **Attainable offline mass = 0.1922** → 0.8078 of offline mass lives in cells with
  zero E observations.
- **ESS = 40.77** < 200.
- Weighted medians: tools 2 vs 7 (ratio 0.286), checkpoint 19621 vs 1321.47
  (ratio 14.85); weighted KS D = 0.722 (p 1.6e-19) and 0.505 (p 8.8e-10).
- **Success = false.** Root cause is support non-overlap: reweighting can only
  redistribute existing E points; it cannot create E mass at `tools > 5` or
  `checkpoint < 19.7 KB`.
- **Identification caveat**: the stratifiers are the features under test, so a
  matched marginal is circular, not independent evidence. Reported because PREREG
  mandates the attempt; explicitly **not** used to upgrade the verdict.

---

## 9. Deliverables

- `../RC_ALIGN.md` — human-readable: sources, per-feature table, event types,
  reweighting, G1, limits, "must not write".
- `RC_ALIGN.json` — machine-readable (single source of every number above).
- `analyze_align.py` — the analysis instrument (stdlib + numpy + scipy).
- `A_REPORT.md` — this file.
- `f40/align_final/` — F40 nine-piece evidence.

---

## 10. Not claimed / limits

- **G1 is not closed** by this leaf; the verdict goes up to GL / main thread / human.
- **No `C_d`** is produced, revised, or extrapolated here. Offline `C_d` is
  `model-conditional` only.
- Event-type PASS covers the **occurrence** discipline only (E has no capture
  flags); it is **not** evidence that capture (\(p_{cap}\)) is aligned.
- E is a **replay fixture**, not a production capture; its wall time and write
  volume are fixture artefacts and are excluded from alignment by construction.
- No product code, PREREG, offline, or e2e file was modified; inputs were read-only
  and their SHA256 is recorded.
- No shared surface (ports 4096 / 8770 / 23333 / 23336, shared core/bridge, human
  Cherry) was touched; no process was killed by name.
