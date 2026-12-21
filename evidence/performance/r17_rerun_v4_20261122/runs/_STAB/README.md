# R17-RERUN-V4 · leaf STAB — dev-70 stack rebuild + single-slot pilot

Run: 2026-11-22 (local). Scope: **dev-70 own stack only**. No product / public /
current-note / dev-77 / shared-surface writes.

## Why

Leaf D diagnosis: the live dev-70 kernel was running AEP `lease_ttl_ms=30000` even
though `kernel_config_70.json` says `180000`, because the kernel guardian respawns
`session/server.py` **without `--config`** (and strips `EUREKA_SPECTRUM_OFFSET`). Result:
root went `idle{lease_expired}` at +30.2~30.6s, tree stalled at 3–4 nodes.

## What was done

1. **Precise stop** of the old own stack: `start_dev.py --stop --json`
   (env `EUREKA_SPECTRUM_OFFSET=70` / `EUREKA_INSTANCE_TAG=dev-70`). It killed its own
   recorded tree (start_dev 21232, dev node 24584, electron 42516, HSG 6808) which also
   took down the old kernel guardian (24700) and kernel (46952). **Bridge 8781 (25888,
   standalone owned=false) was intentionally kept alive** and reused.
2. **Rebuild with target env** (set in the launching shell so start_dev/guardian inherit):
   - `EUREKA_LEASE_TTL_MS=180000`
   - `EUREKA_KERNEL_CONFIG_PATH=D:\eureka_agent\test_reports\r17\arms\clean\kernel-data-70\kernel_config_70.json`
   - `EUREKA_EXEC_CONFIG=<same path>` **(leaf-STAB addition, test-instance knob)** — the
     prokaryon server reads `--config` default from `EUREKA_EXEC_CONFIG`; without it a
     guardian respawn loses `instance.offset` (guardian pops `EUREKA_SPECTRUM_OFFSET` and
     does not pass `--config`).
   - `EUREKA_KERNEL_WRITE_LAG_MS_MAX=120000` (test-instance config: guardian half_dead
     uses `event_append_lag_ms = now - last_append`; default 30s; 120s reduces idle respawns)
   - `TASK_MAX_DEPTH=3`, `MAX_TOOL_ROUNDS=12`, `MAX_MODEL_CALLS=16` (plus the
     `EUREKA_`-prefixed names the kernel actually reads; guardian strips caps on respawn
     per F701-a, code default None)
3. Order: `kernel_launcher_r17.py --arm clean` → bridge already healthy (reused) →
   `launch_dev70_r17.py --arm clean` = READY/PASS.

## Env-effectiveness evidence (facts)

| item | value |
|---|---|
| initial kernel | pid **46944**, `--config` on cmdline, `/healthz instance.offset=70`, env `EUREKA_LEASE_TTL_MS=180000` |
| new guardian | pid **33904**, env carries lease 180000 / EXEC_CONFIG / WRITE_LAG 120000 |
| respawned kernels | **44036**, **24680** — cmdline has no `--config`, yet `/healthz instance.offset=70` and env lease 180000 (config + lease effective on respawn) |
| lease probe | 1 session; busy **0→74.5s**, max observed **76.5s**, terminal `reason=completed`, `lease_expired` **not seen** (old baseline: +30.5s) |
| 3-min bounded obs | kernel pid changed 46944→44036; **1 respawn** within window, guardian reason `event_append_lag_ms_exceeded`; offset kept 70; avail min 7572MB; self RSS peak 28.5MB |
| CDP | `/json/version` 2/2 200; `/json/list` hits `#/agents`; kernel `GET /session` 200 |

Note: respawns only occur on idle >120s (the guardian's lag metric grows while idle).
Two respawns happened after rebuild (17:36:02 → 44036, 17:41:30 → 24680); both kept
offset 70. **A respawn mid-pilot would still drop in-flight sessions** — for the later
batch either keep activity continuous or raise `EUREKA_KERNEL_WRITE_LAG_MS_MAX` further.

## Pilots (F40 adapter, `--mdlt-gate hard`, manifest `r17add_ui_normal_stop.md`)

- **root pilot** `R17V4-STAB-ROOT-PILOT` (`--mode root-stop`) — script verdict
  `UNDECIDABLE(no_terminal_dom_flip_observed)`. Facts: `max_node=10`,
  `pause_present_at_gate=true`, `pause.trusted_n=2`, `pause.hit.inAnchor=true`,
  `node_at_stop=10`, `label_at_stop=3`, `busy_at_stop=3`, root `session.terminal`
  count=1 `reason=interrupted` (+interrupt_id), root never idle-before-gate, selfcheck ok.
  → `max_node>=10`, pause, trusted, inAnchor, root-terminal all hold; only the DOM flip
  (and thus D_total) is missing.
- **child pilot** `R17V4-STAB-CHILD-PILOT` (`--mode child-stop`) — script verdict
  `UNDECIDABLE(gate_not_reached_while_busy)`. Facts: 91 polls, `max_node=2`,
  `max_busy_n=3`; the child-stop gate (DOM node>=4) was never reached, so **no busy child
  was selected and no terminate confirm was observed**. Attempt 1 was cut by a transient
  CDP HTTP/WS non-response (mislabeled `probe_total_wall_exceeded`); after a bounded
  recovery + cache reseed, attempt 2 ran to its own gate timeout.

## Four values (facts, not product closure)

- stack/env rebuild: **PASS** (env effective; tree reached 10 with pause)
- root pilot: **UNDECIDABLE(no_terminal_dom_flip_observed)**
- child pilot: **UNDECIDABLE(gate_not_reached_while_busy)**
- product closure: **NOT CLAIMED**

## Live stack (kept running) + stop command

PID snapshot (`final_stack.json`): start_dev 16956, vite node 11544, electron 6204,
HSG 25904, guardian 33904, kernel 24680 (subject to idle respawn), bridge 25888.

```
$env:EUREKA_SPECTRUM_OFFSET='70'; $env:EUREKA_INSTANCE_TAG='dev-70'; python D:\eureka_agent\start_dev.py --stop --json
```

This kills the offset-70 own tree (includes the kernel guardian/kernel). Bridge 8781 is
standalone and should be left running; shared 8770/23336/23333/4096 were never touched.

## Evidence index

- `preflight_old_stack.json` — old own-stack PIDs/owners/guardian counts (respawn_ok=31 before)
- `stop_startdev.json` — precise stop result
- `step1_kernel.stdout.txt` / `step3_dev70.stdout.txt` — rebuild READY payloads
- `lease_probe.json` — >60s session survival, no `lease_expired`
- `observation_3min.json` — 180s kernel stability window
- `R17V4-STAB-ROOT-PILOT/` — adapter + `run/stop_pilot.json`
- `R17V4-STAB-CHILD-PILOT/` — adapter + `run/stop_pilot.json`
- `_adapter_rejected_ROOT_preflight/` — adapter refused the first root invocation (missing
  `--approved-overrun`); kept for traceability
- `_adapter_rejected_CHILD_transient_cdp/` — child attempt 1 (transient CDP)
- `STAB_SUMMARY.json` — consolidated facts
