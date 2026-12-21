# eureka_tier_live — Channel B (MDLT) run summary — 2026-11-27

## Verdict (four-value)
**BLOCKED (resource_avail_low)** — did not enter the tested path. No product red/green.
Root cause: the host (28 GB) is saturated by **other branches'** dev instances + concurrent agent
sessions; the full-isolation dev-82 instance adds ~5.6 GB, leaving system `avail ≈ 5.0–5.5 GB`
< the hard floor `6144 MB`. The adapter preflight refused to spawn the case.

## What WAS established (environment preconditions OK)
- dev-82 (offset 82, `EUREKA_ISOLATION=full`) brought up: `status=ready`, health all true, provider present.
- Ports (own, all isolated): vite 5255 / cdp 9415 / api 23415 (+1 23416) / kernel 23418 / bridge 8852 / HSG 8861.
- Bridge sidecar (`dev-82\bridge\bridge_instance.json`): `bridgePort=8852`,
  `kernelBaseUrl=http://127.0.0.1:23418`, `modeControlTokenPath=...\dev-82\mode\bridge_mode_token`
  → **mode-path redirect verified** (token created at `dev-82\mode` at 23:14:54).
- Kernel `/healthz` 200 (instance offset 82, http_port 23418); bridge `/healthz` 200 (kernelChannel up).
- `GET /api/governance/mode` → `tier=sage`, `mode=常规档`; `bridge_mode.json` absent, `mode_switch.jsonl` absent (audit_lines=0).
- **No shared-surface write-through**: global `.eureka/config/mode_switch.jsonl` lastWrite 2026-11-08,
  global token 2026-11-07, global `bridge_mode.json` 2026-11-27 18:25 (all before this 23:14 run).

## Why the case did not run
- Adapter (sole entry, §4.13) preflight: `avail_mb=5543.2 < 6144` → `resource_avail_low` → BLOCKED, no spawn
  (`evidence_live/.../phases.jsonl`: P0 BLOCKED, P1 SKIPPED preflight_blocked, P2 BLOCKED, P3 DONE).
- Sustained monitor ~60 s: avail 4956–5359 MB (load 81–82%), no recovery.
- Heavy non-own consumers (must not touch): dev-default (5173/node 28160), dev-11 (5184/9344/23344),
  another branch instance (start_dev ppid 19388 → electron-vite node 40700, vite 5269/offset≈96, 2.6 GB),
  plus ≥3 opencode agent sessions (~1.2 GB each). No WinMemoryCleaner / EmptyStandbyList present.

## Instance lifecycle (precise cleanup)
- Claim (OFFSET_REGISTRY): 2026-11-27T23:14:13+08:00. Release: 2026-11-27T23:26:54+08:00.
- Stop: `start_dev --stop` (same env) → `ports_released=true`; killed start_dev child 9784 / dev 40152 / hsg 6544;
  `guard_stops` kernel rc0 + bridge rc0.
- After stop own 7 ports (5255/9415/23415/23416/23418/8852/8861) ALL FREE.
- Shared (5173/8770/8779/23333/23336) and dev-11 (5184/9344/23344) owners **before == after** (unchanged):
  5173=28160, 8770=31656, 8779=27472, 23333=32644, 23336=34004, 5184=26584, 9344=8784, 23344=8784.
- avail recovered to 10621 MB after teardown (confirms instance was the ~5.6 GB marginal load).

## Deviation / caveats
- `--mdlt-gate warn` used: `recipe_unknown:eureka_tier_live` (recipes.yaml is G-B single-writer, not registered here).
  This is **not** official recipe-gated evidence; manifest structural check passed.
- Task-stated sidecar path `dev-82\logs\bridge_instance.json` does not exist; the actual full-isolation sidecar
  is `dev-82\bridge\bridge_instance.json` (both checked; actual used).
- `--approved-overrun --approval-ref` added: adapter requires it for `whole_timeout_s=300 (120,300]`.
- Red-first two-run (RED AssertionError / GREEN ok) NOT produced — the case never spawned (BLOCKED), so
  there is no observed tier-switch datum to assert against. Absent by design for BLOCKED, not a failure.

## Re-run condition
Re-run channel B when system `avail ≥ 6144 MB` **while dev-82 is up** (i.e., sequence other branches' heavy
instances to pause, or free ≥ ~1.2 GB). Command shape (unchanged):
`python test_reports/_harness/test_entry_adapter.py --script <tools>/eureka_tier_live_case.py --case-id eureka_tier_live --evidence-dir <fresh>/evidence --mdlt-gate warn --manifest .opencode/skills/mdlt-machinery/references/manifests/eureka_tier_live.md --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --avail-floor-mb 6144 --approved-overrun --approval-ref <ref>`

## Evidence paths
- Run root: `D:\eureka_agent\test_reports\f702\f\tier_fix_live_20261127T151308Z\`
- Official adapter run (BLOCKED): `...\evidence_live\eureka_tier_live\` → `result.json`, `preflight.json`,
  `phases.jsonl`, `summary.json`, `manifest_validation.json`, `orphans.json`, `resources.json`, `time_wall.json`
- Lifecycle: `...\lifecycle\` → `owners_before.json`, `owners_after_start.json`, `owners_after_stop.json`,
  `start_dev_json.out.txt`, `stop_dev_json.out.txt`, `adapter_stdout_live.txt`
- `...\lifecycle_summary.json`, `...\orphans.json`, `...\resources.json`
- Case script (oracle, ready for re-run): `...\tools\eureka_tier_live_case.py`, `...\tools\gh_lib.py` (CDP 9415 / VITE 5255)
