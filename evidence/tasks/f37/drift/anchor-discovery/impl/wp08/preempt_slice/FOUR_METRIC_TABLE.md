# C-AD-14 four-metric table (same 口径; measurement only, no PASS/FAIL)

- implementation: `reference_loop (L4 mechanics; NOT wired product)`
- corpus: rows=10000 / bytes=5370000

| metric | value | RED control |
|---|---|---|
| preempt p50/p95/max (ms) | 0.8970 / 1.4982 / 1.7289 (n=20) | end-only checkpoint: 154.5500 / 178.3953 / 191.9114 |
| slice gate wall/files/bytes | 208.3472 ms / 10000 / 5370000 (slices=1, round=0.2084 s) | file budget: on=20000 vs off=25000 |
| slice sensitivity wall/files/bytes | 19.1879 ms / 1000 / 537000 (slices=10, file-capped) | wall demo: on=150.0294 ms vs off=542.0117 ms |
| ratio proxy_bounded (PROXY) | during p95 0.1832 / idle p95 0.1319 = 1.3889 | no-bg 1.1001 / heavy 1.8499 |
| ratio proxy_full (PROXY) | during p95 5.8030 / idle p95 5.2207 = 1.1115 | no-bg 0.9085 / heavy 1.2328 |
| ratio real_bounded (REAL) | during p95 0.4156 / idle p95 0.4223 = 0.9841 | no-bg 0.9751 / heavy 1.0028 |
| ratio real_full (REAL) | during p95 29.8382 / idle p95 13.9782 = 2.1346 | no-bg 1.0259 / heavy 2.1725 |
| RSS (MB) | 48.184 | psutil=True |

- ratio replicate (2nd run, both reported, not cherry-picked): proxy_bounded=1.2004, proxy_full=1.2836, real_bounded=1.4997, real_full=2.2404

- undecidable: none
