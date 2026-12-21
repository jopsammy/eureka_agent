# Phase B · Leaf A (B1/B5) notes — 2026-11-27

- Frozen copy: `phaseB/B1/_frozen/modules/模块i_EurekaProkaryon` (robocopy, ignored `__pycache__/data/.pytest_cache/sandbox/_freeze`).
  Verified `session/execution.py` sha256 = `D6B34A1C1737CFFC8BD549A80B70A4C4E12EB6C26A48F4CB4D0DB49733CC9A57` (prod + frozen), unchanged after arms.
- Real provider only: `EUREKA_MODEL_REF=Cherry-deepseek/deepseek-v4-flash` → upstream model `deepseek-flash`.
  Key read via `start_dev.read_provider_config()` in the launcher process, injected only into child env; `cmd.json` redacts it.
  `EUREKA_LEASE_TTL_MS` unset (product default 30000ms).
- Arm B1: 2 independent long rounds (`ping -n 40 127.0.0.1`) + 1 short negative control → PASS.
  Model evidence `deepseek-flash`; tools paired; `lease_expired=0`; lease span > 40s; mid@36s busy with live lease.
- Arm B5: one kernel, A (long) + B (short) concurrent → PASS. B completed in 0.55s while A was still in flight (A terminal 41.35s); both `completed`, `lease_expired=0`, no lease_lost.
  `lease_heartbeat_lock_timeouts` is not projected by `/healthz`, `/telemetry`, or `/session/{id}` → sub-item `UNDECIDABLE(计数未投影)` (not fabricated).
- Pool pin rationale: with default `adaptive` the pool starts 7 shards (`initial_n=7`) then autoscaler shrinks 7→1; `RouterService.drain` interrupts busy sessions on victim shards (`session.terminal.cause=user_interrupt`, `interrupt_id` set) ~1s after prompt (observed B1 attempt1 `ses_rvq2z2glmdypxk3nosaqy7ra` @04:26:34.707Z; B5 A `ses_xa2dujpe6ksr6vquj65ymgbh` @04:28:10.687Z; `lease_expired=0`, not a TTL event).
  To isolate lease/heartbeat semantics, both arms pin `AEP_MODE=fixed, AEP_MIN=1, AEP_MAX=1` (single shard, two sessions share one ExecutionService). This is harness config only; production source untouched.
- Cleanup: kernels killed by own PID tree (`taskkill /PID <pid> /T /F`); ports 23554/23555 FREE; shared owners unchanged (23336=4556, 8770=28544, 8779=27472, 23333=32644).
- Four-value verdicts returned to upper layer; no self-closure claimed.
