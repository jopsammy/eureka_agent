# 550k cold-build scaling evidence (F38 leaf)

- run_at: 2026-11-04T03:48:33+08:00
- python: 3.13.5 / CPython / psutil 7.2.2
- same process, build path: replica of tests/test_cui_perf_migration.py::TestScaled550k
- deadline/tier: 90.0s, RSS hard: 2048.0MB

## Samples

| n | reps | total_s med/max | put_s med | build_s med/max | base RSS | after RSS | peak RSS | oids (content/node) | entries | shard_count |
|---|------|-----------------|-----------|-----------------|----------|-----------|----------|---------------------|---------|-------------|
| 1000 | 2 | 0.679/0.766 | 0.009 | 0.669/0.755 | 47.9 | 56.9 | 56.9 | 13614 (1000/12614) | 1000 | 256 |
| 5000 | 2 | 3.415/3.649 | 0.049 | 3.366/3.593 | 51.1 | 104.4 | 104.6 | 61702 (5000/56702) | 5000 | 256 |
| 10000 | 2 | 7.170/7.231 | 0.099 | 7.071/7.132 | 54.6 | 173.1 | 173.1 | 120642 (10000/110642) | 10000 | 256 |
| 20000 | 2 | 14.635/15.244 | 0.196 | 14.439/15.049 | 60.2 | 308.5 | 309.2 | 236832 (20000/216832) | 20000 | 256 |
| 50000 | 1 | 36.164/36.164 | 0.551 | 35.613/35.613 | 56.4 | 689.8 | 702.2 | 576519 (50000/526519) | 50000 | 256 |

## Fits

- total_s = y = 0.00072594*n + -0.0736286  (R2=0.999926, RMSE=0.110s, max|res|=0.190s)
- build_s = y = 0.000714847*n + -0.0636843  (R2=0.999914)
- delta_rss_mb = y = 0.0128135*n + -7.85988  (R2=0.999887, RMSE=2.4MB)
- entries_dict: y = 0.000270868*n + -0.137125  (R2=0.999336)
- cas_content_blobs(stored+raw): y = 3.02735e-05*n + -0.0117036  (R2=0.999902)
- root_cas_nodes(stored+raw): y = 0.00319293*n + 1.29276  (R2=0.999911)
- interpreter_overhead(measured_minus_components): y = 0.00931941*n + -9.00419  (R2=0.999735)
- baseline_rss(constant): y = 32.164 (constant; per-run baselines drift upward from allocator retention)  (R2=1.000000)
- residual note: interpreter_overhead(measured_minus_components) = measured delta RSS minus (entries_dict + content blobs + root nodes); absorbs _Record dataclasses, dict internal tables, oid/index maps and allocator fragmentation. It is a residual, not a direct measure.
- cross-check 50k: observed total 36.164s vs reference 30.3727s (ratio 1.1907); observed peak 702.242MB vs reference 789.5MB

## 550k projection [投影] (50k->550k = 11x)

- time center: 399.194s | conservative upper: 421.155s
- RSS center: 7071.716MB | conservative upper: 8866.264MB
- assumptions: cost stays linear through 550k (no superlinear merge/sort blowup); same in-memory CAS (stored+raw retained) and full entries dict as measured; no external merge / streaming; all entries resident during build; interpreter baseline stays at the smallest observed baseline

## Gate analysis

- time gate 600.0s: center pass=True, upper pass=True
- RSS gate 1024.0MB: center pass=False, upper pass=False (center overshoot 6.91x)
- merge gate 150.0MB: applicable=False (current implementation has no external merge stage; everything is resident in memory)
- main cause: RSS, not time: CAS retains both stored and raw copies of every content blob and every node, plus a full entries dict and node dicts. Measured 50k already approaches/exceeds the 1GB hard line; linear projection to 550k is ~7-9GB.
- can pass current impl: False

## Streaming recommendation (not implemented)

- recommended: True (budget sum 144.0MB vs gate 150.0MB)
- CAS content blobs (stored+raw duplicate): measured 27.3 B/entry -> projected 14.3MB; target 16.0MB; spill payloads to disk / drop raw duplicate; keep only compact oid->offset index
- entries dict (full in-memory map): measured 270.5 B/entry -> projected 141.9MB; target 32.0MB; external merge: bounded buffer + sorted-run spill, never hold all entries
- root CAS nodes (stored+raw duplicates): measured 3964.7 B/entry -> projected 2079.6MB; target 32.0MB; write nodes through a streaming sink; do not retain raw+stored copies
- interpreter/dict overhead residual: measured 5259.7 B/entry -> projected 2758.8MB; target 64.0MB; bounded buffers, slots/dataclass overhead reduction, periodic gc

## Red/green (non-tautology)

- TIME-CENTER-POSITIVE: green=True red_assertion=True pair_ok=True (red: expected center time <= 0 (wrong))
- WRONG-FORMULA-R2-IMPOSSIBLE: green=True red_assertion=True pair_ok=True (red: expected r2 == 2.0 (wrong))
- WRONG-THRESHOLD-MERGE-AS-RSS: green=True red_assertion=True pair_ok=True (red: expected rss <= 150MB (wrong))
- WRONG-SCALE-50K-AS-550K: green=True red_assertion=True pair_ok=True (red: expected 550k == 50k (wrong))

## Self-check

- all_checks_pass: True ; aborted: None ; elapsed 89.402s

## Verdict: pass (pass = measurement + computation completed with self-check and red/green; it does NOT mean the 550k gate passes)

