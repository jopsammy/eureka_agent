# VERIFY-F35 — Independent Verification Summary

- Verifier: independent leaf (VERIFY-F35). No prior self-report trusted; all commands re-executed here.
- Date: 2026-11-09
- base python: `D:\miniconda3\python.exe` (3.13.5), pytheory 0.57.13, numpy 2.3.1, scipy 1.16.0
- PYTHONPATH: `C:\Users\jopsa\AppData\Local\Temp\opencode\pytheory_inspect\site`
- Baseline manifest: `modules/模块15_音景资产/assets/audio/manifest.json` (count=20)
  sha256 of manifest = `B92CD344A6CDFB4BCCB5A694AA7C0BEDEE1FD4BDEABE32376CC59BC8779F6C1E`
  (identical to `modules/模块15_音景资产/manifest.json`)

## Final verdicts

| Item | Verdict | Key evidence |
|------|---------|--------------|
| A. Script structure | **PASS** | 20 `scripts/sounds/gen_*.py`; all import `build_row` from `soundscape_core`, none import pytheory directly; each holds only `SOUND_ID/INVENTORY_ID/CLASS/TARGET_MS/NOTES` (+ `_SCRIPTS_DIR` path scaffolding); params of all 20 match manifest rows; assembly `gen_soundscape.py` contains no per-sound parameter table |
| B1. Delivered `verify_repro.py` | **PASS** | exit code 0; `VERDICT: PASS (20/20 full + 20/20 independent)` |
| B2. Self-run full rebuild | **PASS** | independently ran `gen_soundscape.py --out <tmp>`; 20/20 SHA match; regenerated manifest byte-equal to baseline; rc=0 |
| B3. Self-run single scripts | **PASS** | independently ran 5 scripts (madoka_engage, message_send, turn_failed, tool_rejected, bringup_done) standalone; each 1/1 SHA match, rc=0 |
| B4. On-disk WAVs vs manifest | **PASS** | 20/20 SHA match (files untouched) |
| C. REVIEW.html integrity | **PASS** | see below |
| D. Boundary (no modification) | **PASS** | see below |

## A. Structure detail
- `scripts/sounds/gen_*.py` count = 20.
- Assembly `gen_soundscape.py`: `driver_has_no_per_sound_table = True`; no `NOTES` token, no pitch literals, no module-level tuple/list param table.
- (Initial harness flagged `_SCRIPTS_DIR` as "extra"; reclassified as sys.path scaffolding, not a per-sound audio parameter — deliverable is correct, harness fixed.)

## B. Reproduction detail
- **B1** command:
  `python modules/模块15_音景资产/scripts/verify_repro.py --manifest modules/模块15_音景资产/assets/audio/manifest.json`
  → `[FULL] SUMMARY 20/20 SHA match` + `[INDEP] SUMMARY 20/20 SHA match` → `VERDICT: PASS`, exit 0.
- **B2** self-run: own subprocess `gen_soundscape.py --out <tempdir>`; computed SHA-256 of each of 20 WAVs → 20/20 == manifest; regenerated `manifest.json` == baseline (full JSON equality).
- **B3** self-run: 5 single scripts run in isolated temp dirs; all SHA match their manifest row, exit 0.
- **B4** on-disk `assets/audio/f35_*.wav`: 20/20 SHA match manifest.
  WAV mtimes = `2026-11-08 03:46:34` (predate script split 2026-11-09 08:23–08:24).

## C. HTML integrity
- Path: `modules/模块15_音景资产/REVIEW.html`; size = **730710 bytes**.
- `data:audio/wav;base64,` count = **20**; `<audio` tags = **20**.
- Decoded 20 base64 payloads → SHA-256 set == manifest sha256 set: **20/20 match**, missing 0, extra 0.
- Card ids (`data-sound-id`) 20 = manifest 20 ids: set-equal (missing 0, extra 0).
- Section markers all present: 全局设计理念 / 设计细节 / 逐音 / 矩阵 / chatbox / W9 / 免责 → `sections_all = True`.
- Self-contained: external `http(s)` refs = 0; external `<script src>` = 0; external `<link href>` = 0 → `self_contained = True`.

## D. Boundary
- `assets/audio/*.wav` content matches manifest (B4) and mtime 2026-11-08 03:46:34 (not rewritten by this run).
- `assets/audio/manifest.json` sha256 unchanged `B92CD3…F6C1E`, mtime 2026-11-08 03:46:34.
- Script/HTML writes were on 2026-11-09; WAVs/manifest were not touched.

## Deviations / gaps
- None affecting the deliverables. One harness-internal false-negative (`_SCRIPTS_DIR` flagged extra) was corrected; re-run is 100% PASS.
- This verifier does NOT declare F35 closed (per instructions).

## Evidence files
- `run_verify.py` — independent harness (structure / full rebuild / singles / disk / HTML)
- `verify_result.json` — full machine-readable results
- `verify_stdout.txt` — harness stdout
- `verify_repro_run.txt` — delivered `verify_repro.py` full output
