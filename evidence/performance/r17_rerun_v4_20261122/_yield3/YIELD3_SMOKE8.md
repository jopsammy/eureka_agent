# YIELD3 SMOKE8 (R17_YIELD3_SMOKE8) — stage-3 result

Command: `run_r17_root_n21_v4.py --batch-name R17_YIELD3_SMOKE8 --max-attempts 8 --max-segments 2`
(dev-70 own stack, kernel offset 70, segmented keepalive, FLIP55, `in_segment_reconnects` telemetry on).
Stack booted by the runner (seg1 restart_used=True, readiness=True).

## Per-case

| # | case | verdict | class | max_node | max_label | reconnect | wall(s) | note |
|---|---|---|---|---|---|---|---|---|
| 1 | S1-01 | PASS | — | 10 | 3 | 0 | 43.7 | D=957.2 |
| 2 | S1-02 | UNDECIDABLE | tree_short_model | 2 | 0 | 0 | 80.1 | root 4 task calls; **only 1 child session created, 0 child results** in 60s |
| 3 | S1-03 | UNDECIDABLE | dom_flip_missing | 10 | 3 | 0 | 100.9 | tree+pause ok, no terminal DOM flip in 55s |
| 4 | S1-04 | PASS | — | 10 | 3 | 0 | 46.9 | D=1250.6 |
| 5 | S1-05 | UNDECIDABLE | natural_completion | 10 | 3 | 0 | 103.1 | completed→natural (not KPI) |
| 6 | S1-06 | PASS | — | 10 | 3 | 0 | 47.2 | D=1678.9 |
| 7 | S2-01 | UNDECIDABLE | tree_short_model | 6 | 0 | 0 | 82.9 | root 4 task calls; **2 children created, 1 result** in 60s |
| 8 | S2-02 | BLOCKED | preflight_failed:bridge_healthy | — | — | — | 5.9 | bridge `kernelChannel!=up` at case start (flake) |

**valid_n = 3/8** (gate ≥6/8 NOT met → running the authorized single n21 anyway, per mandate).

## What changed vs V14 (the fix's effect)

- **`cdp_unstable` 0** (V14: 3), **`injection` 0** (V14: 3), **`gate_not_reached` 0** (V14: 3) in this smoke.
- **`in_segment_reconnects` total = 0** and **`dom_error` = 0 on every case** — the eval-timeout
  stall family that dominated V14's tree_short did not recur here, so the new reconnect path was
  not exercised live (it is red-first tested and inert on the healthy path).
- The two tree_short cases are a **different sub-cause**: the root emitted 4 `task` calls but only
  1–2 child sessions were created within the 60 s gate (`session.created parentID=root` = 1 / 2;
  `child task tool.result`s = 0 / 1). That is **kernel/provider child-spawn latency**, not a model
  no-fanout, not registration-batched-late (dbn==node), and not an eval stall — outside the
  harness-only tree lever (no KPI was lowered).

## Yield projection into n21 V15

- smoke rate 3/8 = 37.5 % (≥ the 35 % needed for 21/60). The three zeroed classes (cdp/injection/
  gate) were 9/30 in V14; in the smoke they are 0/8. Remaining failure mass ≈ tree_short + a
  dom_flip + an environmental preflight flake + natural (not KPI).
- 37.5 % × 60 ≈ 22.5 → n21 V15 is worth the single authorized run; ceiling 60 attempts / 8 segs /
  3600 s unchanged, no wall/gate lowered, no sample stitched.

## Caveat

`dom_flip_missing` (S1-03) and `preflight_failed:bridge_healthy` (S2-02) are outside the
tree/cdp/injection fix scope; recorded, not "fixed". No product closure claimed.
