# Phase C — Leaf D (C1 / C2 / C5 / C4-exec) — four-value report

Frozen code only: `phaseC/D_frozen/modules/模块i_EurekaProkaryon` (cwd=phaseC/D_frozen).
Production never written; production execution.py sha checked before & after every arm.

## C1 freeze gate — PASS
- expected = prod = frozen = `3EAFE81D6575AF3D10A16C73C246EB9217702F513C354A4B2216EAA7DD301059`
- record: `phaseC/C1_frozen.json`, `phaseC/D_frozen/sha256.txt`

## C2 (k=0..5, fail_k then 40s blocking turn) — PASS
| k | terminal | idle/lease_expired | lease_lost probe | token adv | span ms | renew_failed |
|---|---|---|---|---|---|---|
| 0 (control) | completed | 0 | no | yes | 55117 | 0 |
| 1 | completed | 0 | no | yes | 55337 | 1 |
| 2 | completed | 0 | no | yes | 55796 | 2 |
| 3 | completed | 0 | no | yes | 56616 | 3 |
| 4 | completed | 0 | no | yes | 57418 | 4 |
| 5 | interrupted | 1 | yes | yes | 30000 | 5 |

k=1..4 all recovered (completed, no expiry, token advanced, span>30000).
k=5 visible expiry: lease.renew_retry_exhausted -> lease.lost (rem=-1) -> idle/lease_expired + terminal=interrupted; not silent.

## C5 (new adversarial faults) — PASS (2 new breakthrough points, both VISIBLE fail-closed)
- `C5/k4_delay1p2` (k=4, +1.2s per failing renew): renew_failed attempt4 rem=-1317ms
  -> durable idle/lease_expired + terminal=interrupted. k=4 passes without latency => breakthrough.
- `C5/k3_delay1p8` (k=3, +1.8s per failing renew): renew_failed attempt3 rem=-1162ms
  -> durable idle/lease_expired + terminal=interrupted. k=3 passes without latency => breakthrough.
Both non-silent (visible fail-closed), not UNDECIDABLE.

## C4 exec healthz counters — PASS
`GET :23556/healthz` counters present every arm:
`lease_renew_failures_total`, `lease_heartbeat_lock_timeouts_total`, `lease_lost_total`.
- renew_failures_total Δ == k on each failure arm (1..5, and C5 4/3).
- lease_lost_total Δ == 1 on k=5; 0 elsewhere.
- lock_timeouts_total Δ == 0 everywhere (no lock starvation observed).
- per-arm evidence: `phaseC/C4_healthz/C2_*.json`, `C5_*.json`; aggregate `_summary_leafD.json`.

## Discipline
- avail before/after each arm >= 6144MB (min observed ~12796MB).
- all arms < ~60s; own PID trees only; no shared ports touched (23556-23559).
- Collision note: sibling Leaf E owns `scripts/run_arm_c.py` (ports 23561-23564); Leaf D uses
  `scripts/run_arm_d.py`. C2 arms were executed before the collision was detected (ports distinct).
