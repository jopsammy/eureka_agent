# F701-a Ops Leaf - shared kernel recovery 2026-11-16

verdict: BLOCKED(shared_recovery_failed)
elapsed_total_s: 306 (wall 360, first action 08:27:38+08:00)

## path taken: wait-for-guard-auto-retry (no controlled stop/start executed)
guard=30236 ALIVE degraded; lease=63bdbfaa-d13d-42a7-a7ae-a678d5445f6e degraded pid=22032 (DEAD) gen=2 asOf=08:05:36
retry: fastUsed=5 slowUsed=6 total=11 max=42 nextDelayS=300 quiesced=false

## observed auto-retry cycle (attempt 11)
08:30:58.669 respawn attempt=11 delayS=300
08:30:58.670 spawn
08:31:01 kernel_stdout.log mtime (opencode server listening on 4096)
08:31:08 independent probe: LISTEN 4096=1, GET /api/health => HTTP200
08:31:14.451 spawn_fail pid=26512 reason=health_timeout (guard-side judgement)
08:31:19 LISTEN 4096=0; pid 26512 ALIVE=False; kernel_stderr.log mtime unchanged (2026-11-15T20:44:53) => no crash trace, killed externally
08:31:54/08:32:39 lease still degraded pid=22032, guard retry total=11 -> next spawn no earlier than ~08:35:58

## contradiction (root-cause signal, not fixed here)
independent HTTP probe says kernel reached real readiness (HTTP200 @08:31:08) while guard oracle says health_timeout @08:31:14 ->
guard health oracle / kill window disagrees with observable readiness. Same spawn+health path would be reused by controlled restart =>
repeating it would be 3rd same-class failure (attempt 10 pid=32372 health_timeout, attempt 11 pid=26512 health_timeout).

## three-source state at end
lease: state=degraded pid=22032 (dead) actualPort=4096 guardPid=30236 generation=2 -> NOT ready
listen 4096: none (IPv4/IPv6) -> NOT ready
http 4096/api/health: connection refused -> NOT ready
http 8770/healthz: HTTP200 pid=13364 kernelChannel=up (stale: kernelCheckedAtMs=1794736605039, ~2026-11-15; kernel_backend.health=true from lease projection)
lineage: cannot confirm (no live kernel)
runtime_ports.json: dev-default kernel=4096 bridge=8770 vite=5173 api=23333 (projection only, asOf 2026-10-30)

## side effects
23333 owner 27940 (before 08:27 / after 08:32 identical, untouched)
8770 owner 13364 (before/after identical)
dev listeners 5173-5300: none
processes started by ops: 0
avail_mb_min: 13070

## why no controlled recovery attempt
1) same failure class already observed twice (guard spawn path) -> leaf rule: change hand before 3rd repetition
2) remaining budget 54s < stop+start+stable-ready-verification (~120s); exceeding 360s wall = P0
3) requested recovery would replay the same spawn+health-oracle path that just mis-judged a real-ready kernel

## next-step options for PL
a) fix/relax guard health oracle scope owner (product change, needs owner + s0601-class discipline)
b) authorize manual start bypassing guard oracle with a new explicit wall (this leaf will not self-extend)
c) treat as defect escalation (guard fail-closed on a ready kernel = repeated 300s retry loop, 11/42 used)

## notes
recovery != any branch closure; F701-a NOT closed; R14 NOT run.
