# fs1 MDLT device — execution notes (for leaf D)

Recipe: `ide_panel_fullscreen@1.0.0` (registered in `.opencode/skills/mdlt-machinery/references/recipes.yaml`, append-only).
Canonical manifest: `.opencode/skills/mdlt-machinery/references/manifests/ide_panel_fullscreen.md`.
Device scripts: `ide_panel_fullscreen_driver.py` + `fs1_cdp_lib.py`.
Status: **driver_ready_not_executed** (device complete; live run is leaf D; requires leaf A's rebuilt `dist`).

## What it verifies
- Editor fullscreen button -> panel covers the whole Electron content area
  (`data-fullscreen=editor`, computed `position=fixed`, `z-index>=1000`, `getBoundingClientRect()`
  covers `window.innerWidth/innerHeight` +/-2 CSS px; deviceScaleFactor recorded), exit button text switched.
- Exit -> `data-fullscreen=none`, rect back to sidebar width.
- Terminal fullscreen -> `data-fullscreen=terminal`, rect covers window, terminal body visible h>0,
  terminal tabs preserved, editor still in DOM but hidden.
- Five-axis mutual exclusion + dirty-combo (fullscreen=true & maximized=false) zero tolerance.
- Device self-check: trusted CDP pointer events (`Input.dispatchMouseEvent`) + DOM anchors + rect readback + screenshots.
- Red counterfactual: on a clean idle state the SAME judge must raise `AssertionError`.

## Discipline
- Connect-only: the driver never spawns/kills processes or restarts the stack; it only opens/closes a CDP socket.
- Ports resolved from `test_reports/runtime_ports_dev-<offset>.json` (or env). Never hard-coded to 9333 baseline.
- Code-level walls: step<=30s, case<=120s; heartbeat every ~3s to avoid adapter false STALL.
- Secrets: API key is only read in memory (never printed / never written); evidence records presence only.

## Entry (single adapter/runner; run from repo root)
Normal case + red-control case, two separate case ids under one run-scoped dir:

```powershell
$RUN = "test_reports/ide_panel_fullscreen/mdlt/runs/" + (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
python .opencode\skills\mdlt-machinery\scripts\mdlt_runner.py --recipe ide_panel_fullscreen `
  --script test_reports/ide_panel_fullscreen/mdlt/scripts/ide_panel_fullscreen_driver.py `
  "--script-arg=--offset" "--script-arg=322" `
  "--script-arg=--avail-baseline-mb" "--script-arg=7000" `
  --case-id fs1_main --evidence-dir $RUN `
  --case-timeout-s 120 --whole-timeout-s 120

python .opencode\skills\mdlt-machinery\scripts\mdlt_runner.py --recipe ide_panel_fullscreen `
  --script test_reports/ide_panel_fullscreen/mdlt/scripts/ide_panel_fullscreen_driver.py `
  "--script-arg=--offset" "--script-arg=322" "--script-arg=--red-control" `
  "--script-arg=--avail-baseline-mb" "--script-arg=7000" `
  --case-id fs1_red_control --evidence-dir $RUN `
  --case-timeout-s 120 --whole-timeout-s 120
```

Notes:
- `--avail-baseline-mb <spawn 前 avail>`：AGENTS §4.16 资源门 = **spawn 前基线**。传该值后 P0 resource
  以基线 >=6144 判定（目标 8192 提示），运行期 avail 仅记 `avail_runtime_mb` informational；
  live dev 自身 ≈2.6GB 足迹属 DUT 场景负载，不判装置违规。**先取 spawn 前 avail 再传入**（如 7000）。
  未传则退回运行期 avail>=6144 口径。
- `--script-arg=<value>` equals-form is required for flag-like values (`--script-arg=--offset`).
- `--whole-timeout-s 120` stays within the no-approval band (<=120s). If you need up to 300s,
  add `--approved-overrun --approval-ref <ref>` (and <=300s total).
- Exit codes: PASS=0 / FAIL=1 / BLOCKED=3 / UNDECIDABLE=4. The four-value product verdict lives in
  `result.json` (`case_verdict` read from `case_result.json`); never judge by rc alone (B-106).
- Red-control verdict meaning: `mode=red_control`, `product_verdict=NOT_APPLICABLE`; PASS means the red
  side was reproduced on idle (no fullscreen click). It is a device self-proof, not a product case.

## Evidence (per case dir under the run-scoped <UTC> root)
`preflight.json` (P0 six checks) · `selfcheck.json` (device self-check) · `red_first.json` (RED/GREEN) ·
`detail.json` (per-ring measures + trusted click evidence) · `case_result.json` (four-value for adapter) ·
`result.json` / `time_wall.json` / `phases.jsonl` / `progress.txt` / `stdout.log` / `stderr.log` /
`resources.json` / `orphans.json` (adapter-written) · `screenshots/` (baseline/editor/terminal/exit/dirty).

## Non-live self-check (no instance, no CDP)
```
python test_reports/ide_panel_fullscreen/mdlt/scripts/_selfcheck.py
```
Checks py_compile, imports, --help, manifest structural gate (via the real adapter validator),
recipe registry, and an offline judge red/green (proves the judge is non-vacuous).

## Cleanup after live (D owns this)
`EUREKA_SPECTRUM_OFFSET=322; python start_dev.py --stop --json`; verify own ports free and shared
kernel 23336 / bridge 8770 owners unchanged; append a release line to `test_reports/instances/OFFSET_REGISTRY.md`.
Do not kill by process name; do not touch dev-default / shared kernel / shared bridge.
