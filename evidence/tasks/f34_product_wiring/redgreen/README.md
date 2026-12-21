# G1 WP-B prokaryon adapter — RED/GREEN evidence

- Date: 2026-12-02
- Leaf: W1-G1 (f34 core adapter)
- Test file: `modules/模块0_核适配层/test_f34_prokaryon_adapter.py`
- Snapshot (before code change): `test_reports/f34_product_wiring/snapshots/20261202_203924/` (+ `SHA256SUMS`, `FILES.txt`)

## RED (before adapter / client support)

Command:

```
python -m pytest modules/模块0_核适配层/test_f34_prokaryon_adapter.py -q
```

Result: `10 failed in 5.49s` (raw log: `prokaryon_adapter_RED.txt`).

Representative RED exceptions (verbatim):

- inventory: `f34_hang_guard.SourceUnavailable: /session: expected array` (old client rejected `{sessions:[...]}`).
- missing surfaces / terminate / messages / 415: `TypeError: KernelHTTPClient.__init__() got an unexpected keyword argument 'protocol'`.
- activity mapping: `AssertionError: ... activity=False, reason='non-whitelisted'` for `part.text.delta` / `part.reasoning.delta` / `tool.call` / `tool.result`.
- aggregate_id: `EventObservation(session_id=None, ...)` for a frame carrying only `aggregate_id`.
- grant hook: `AttributeError: module 'f34_hang_guard' has no attribute '_hang_grant_deadline_ms'`.

## GREEN (after implementation)

Command:

```
python -m pytest modules/模块0_核适配层/test_f34_prokaryon_adapter.py -q
```

Result: `11 passed in 4.61s` (raw log: `prokaryon_adapter_GREEN.txt`).

Regression (existing f34 suites):

```
python -m pytest test_f34_prokaryon_adapter.py test_f34_hang_guard_logic.py \
  test_f34_hang_guard_integration.py test_f34_eureka_guard.py -q
```

Result: `86 passed in 112.78s` (raw log: `existing_f34_REGRESSION.txt`; this run also includes the 11 new cases).

## Covered contract points

- `GET /session` `{sessions:[...]}` + `session_id` -> `id` + bounded cursor pagination.
- local `parentID` tree; `/children` returns empty without hitting the endpoint.
- `/permission`, `/question` absence -> empty set (no `SourceUnavailable`).
- `/session/{id}/message` shape + `state.input.hangWindow` pickup.
- terminate V2 payload (`schema_version/request_id/scope/cascade/reason`), 202 -> poll idle, 409 idempotent.
- `classify_event`: `part.text.delta` / `part.reasoning.delta` / `tool.call` / `tool.result` = activity; `session.status` / `: hb` = not activity; `aggregate_id` preferred.
- optional `time_wall_grant.active_grant(session_id, "hang")` hook: missing module = no-op.

## W2 — real time_wall_grant integration + protocol switch (2026-12-02)

Test file: `modules/模块0_核适配层/test_f34_prokaryon_adapter.py` (18 cases total).

```
python -m pytest modules/模块0_核适配层/test_f34_prokaryon_adapter.py -q
→ 18 passed in 6.68s   (log: prokaryon_adapter_W2_GREEN.txt)

python -m pytest test_f34_prokaryon_adapter.py test_f34_hang_guard_logic.py \
  test_f34_hang_guard_integration.py test_f34_eureka_guard.py -q
→ 93 passed in 70.65s  (log: existing_f34_REGRESSION_W2.txt)
```

Added coverage:

- `time_wall_grant.issue_grant(wall=WALL_HANG, ...)` → `_hang_grant_deadline_ms` returns the exact `expires_at_ms`.
- expired grant (`now_ms >= expires_at_ms`) → `None` → default window.
- no grant → `None` → default window.
- evaluate-level: grant suppresses `ses_child` termination past its 1500ms window; after expiry the same session is terminated by the default window.
- `--kernel-protocol prokaryon` CLI → `Config.kernel_protocol == "prokaryon"`.
- lease-resolved guard client is actually created with `protocol == "prokaryon"` (config → client_factory wiring).
- `auto` stays `opencode` before `list_sessions`, becomes `prokaryon` after (documented behavior).
- prokaryon evaluate path: terminate decision via local parentID tree, with zero `/children` / `/permission` / `/question` probes (no opencode fallback).

Snapshot (before W2 code change): `test_reports/f34_product_wiring/snapshots/20261202_205610/`.

## W3 — SSE ready / blind semantics (2026-12-02)

Product blocker fixed: prokaryon `/api/event` sends no `server.connected` ready
frame, and frame silence was being mistaken for stream blindness.

- `StreamState.on_connect` now sets `readyAtMs` (HTTP 200 == ready); no first frame required.
- `StreamState.on_error(message, at_ms)` records `disconnectedAtMs`.
- `_stream_blind` now blinds only when (a) not connected past connect grace
  (from the last disconnect, allowing transient reconnect recovery), or
  (b) the reader thread is dead while stop was not requested.
- Removed `now-lastFrame > staleFactor*tick` stream-stale branch; session
  silence is judged by `tree_last_activity`.
- `: hb` comments only touch connection liveness; they are never offered as
  session events, so they cannot mask session silence.
- Conservative gate: while disconnected (within grace) the guard does not
  arbitrate (no blind yet, no kill); arbitration resumes after reconnect.

Test file: `modules/模块0_核适配层/test_f34_stream_ready_semantics.py` (new, 7 cases).

RED (before fix), `stream_ready_RED.txt`:

```
python -m pytest modules/模块0_核适配层/test_f34_stream_ready_semantics.py -q
→ 5 failed, 1 passed
```

RED exceptions: `assert 0 > 0` (`readyAtMs` stayed 0); `Decision(kind='undecidable',
reason='blind: stream stale: now-lastFrame=2000ms > 3x100ms')`;
`TypeError: StreamState.on_error() takes 2 positional arguments but 3 were given`.

GREEN (after fix), `stream_ready_GREEN.txt`:

```
python -m pytest modules/模块0_核适配层/test_f34_stream_ready_semantics.py -q
→ 7 passed in 33.43s
```

Full regression, `existing_f34_REGRESSION_W3.txt`:

```
python -m pytest test_f34_prokaryon_adapter.py test_f34_hang_guard_logic.py \
  test_f34_hang_guard_integration.py test_f34_eureka_guard.py \
  test_f34_stream_ready_semantics.py -q
→ 100 passed in 97.18s
```

Covered: zero-frame connect ready + silent child terminate; hb-only ready + still
terminate; transient disconnect within grace not blind and does not kill;
permanent disconnect / dead reader -> blind undecidable; opencode
`server.connected` ready regression.

Updated legacy expectations (intentionally changed semantics):
`test_a08b_frame_silence_is_not_stream_blind` and
`test_stream_connected_without_frame_is_ready_and_can_terminate`.

Snapshot (before W3 code change): `test_reports/f34_product_wiring/snapshots/20261202_215439/`.

## W4 — V2 terminate requester (TX_INVALID_SCOPE fix, 2026-12-02)

Product blocker: e2e terminate got `HTTP 400 TX_INVALID_SCOPE: requester 缺失`.
Router `_actor_scope` requires `requester={kind, actor_id}`; `system` = whole tree.

- `f34_prokaryon_adapter.TERMINATE_REQUESTER`:29 = `{"kind":"system","actor_id":"f34e"}`.
- `build_terminate_request`:133 now emits `requester` (:143) and a path-matching
  `session_id` (:142); `schema_version` / `scope` / `cascade` / `reason` unchanged.

Actual payload:

```json
{
  "schema_version": "1.0.0",
  "request_id": "req-123",
  "session_id": "ses_child",
  "requester": {"kind": "system", "actor_id": "f34e"},
  "scope": {"kind": "subtree", "root_id": "ses_child"},
  "cascade": {
    "policy": "all_in_scope",
    "ordering": "children_first",
    "on_missing": "fail_closed",
    "on_late_child": "inherit_and_block_parent_confirm"
  },
  "reason": "system"
}
```

RED (before fix), `requester_RED.txt`:

```
python -m pytest modules/模块0_核适配层/test_f34_prokaryon_adapter.py -q
→ 2 failed, 17 passed
KernelHTTPError: HTTP 400 on /session/ses_child/terminate:
{"code": "TX_INVALID_SCOPE", "message": "requester 缺失"}
```

GREEN (after fix), `requester_GREEN.txt`:

```
→ 19 passed in 6.98s
```

Full regression, `existing_f34_REGRESSION_W4.txt`:

```
python -m pytest test_f34_prokaryon_adapter.py test_f34_hang_guard_logic.py \
  test_f34_hang_guard_integration.py test_f34_eureka_guard.py \
  test_f34_stream_ready_semantics.py -q
→ 101 passed in 96.73s
```

Snapshot (before W4 code change): `test_reports/f34_product_wiring/snapshots/20261202_223443/`.

## W5 — kernel terminate cancelReason + confirm heartbeat (2026-12-02)

Product residuals fixed:

1. kernel-terminate success produced `cancelReason={}`; now base
   `terminate_session` synthesizes the main_action-shaped reason when the
   receipt has none.
2. long `_confirm_idle` loop left heartbeat stale; heartbeat is now written
   before terminate, before each call attempt, and each confirm iteration.

Code:

- `HangGuard._terminal_frame_id`:2139 — prefers receipt `terminal_id` /
  `terminal_ref` / `interrupt_id` (incl. nested `raw`), else `f34d_<uuid>`.
- `HangGuard._synthesize_cancel_reason`:2168 — `reason=hung`, `source=arbiter`,
  `owner`, and guard `terminal` projection `actor=guard/state=failed/cause=arbitrated`.
- applied at `terminate_session`:2302 only when receipt cancelReason is empty
  (eureka/main_action receipts keep their own reason).
- confirm heartbeat: `phase=confirm` / `confirm_wait` / `confirmed` around
  2019-2050; terminate heartbeat at 2236/2244.

Actual synthesized `cancelReason` (abi sample, receipt `terminal_ref.terminal_id=trm_123`):

```json
{
  "reason": "hung",
  "sessionId": "ses_child",
  "silenceMs": 8518,
  "owner": {"projectId": "proj", "agent": "eureka", "treeRootId": "ses_parent"},
  "source": "arbiter",
  "terminal": {
    "frameId": "trm_123",
    "targetSessionId": "ses_child",
    "parentSessionId": "ses_parent",
    "actor": "guard",
    "state": "failed",
    "cause": "arbitrated",
    "confirmedAt": "2026-12-02T22:57:23.994000+08:00"
  }
}
```

RED (before fix), `cancel_reason_RED.txt`:

```
python -m pytest modules/模块0_核适配层/test_f34_prokaryon_adapter.py -q
→ 2 failed, 19 passed
KeyError: 'reason'      (terminated arbitration cancelReason was {})
KeyError: 'terminal'
```

GREEN (after fix), `cancel_reason_GREEN.txt`:

```
→ 21 passed in 7.95s
```

Full regression, `existing_f34_REGRESSION_W5.txt`:

```
python -m pytest test_f34_prokaryon_adapter.py test_f34_hang_guard_logic.py \
  test_f34_hang_guard_integration.py test_f34_eureka_guard.py \
  test_f34_stream_ready_semantics.py -q
→ 103 passed in 97.45s
```

Heartbeat behavior: during a ~5s confirm (10 busy polls, StepClock), heartbeat
writes carry `asOfMs == current clock`, `state=terminating`, `phase=confirmed`,
`confirmSessionId=ses_child`; `check_freshness(tick_ms=1000, stale_factor=3)`
returns `fresh` (without the loop writes the final age would exceed 3000ms).

Snapshot (before W5 code change): `test_reports/f34_product_wiring/snapshots/20261202_225256/`.

## W6 — SSE read timeout + stable ready frontier (2026-12-03)

Product defect: kernel SSE heartbeat is 15s (`config.py: sse_heartbeat_ms=15000`)
while the guard read timeout was hard-coded 15.0s. A 15.27s first heartbeat
tripped the read timeout → reconnect → `on_connect` reset `readyAtMs` → the
900s stream frontier never completed, so the guard never arbitrated a truly
silent session (8s-window tests hid this because window < 15s).

Fixes:

- `DEFAULT_SSE_READ_TIMEOUT_S = 45.0`:98 (3x 15s heartbeat); `Config` default:296;
  CLI `--sse-read-timeout` default:2834, `EventStreamReader` consumes it (:1334 area).
- `StreamState.ready_frontier_ms`:984; `on_connect`:991 only sets
  `readyAtMs`/`readyFrontierMs` if not already set (reconnect keeps frontier);
  `reset_frontier`:1022.
- `_candidate` uses `readyFrontierMs` (fallback `readyAtMs`):1883.
- `_stream_blind` resets frontier only after `connect grace + 2 x read timeout`
  (:1419); normal ~15s reconnect never resets.

RED (before fix), `frontier_RED.txt`:

```
python -m pytest modules/模块0_核适配层/test_f34_stream_ready_semantics.py -q
→ 4 failed, 7 passed
assert 15.0 == 45.0
assert 16300 == 1000                 # on_connect reset frontier
Decision(kind='none', ... 'stream frontier warm-up')
```

GREEN (after fix), `frontier_GREEN.txt`:

```
→ 11 passed in 4.85s
```

Full regression, `existing_f34_REGRESSION_W6.txt`:

```
python -m pytest test_f34_prokaryon_adapter.py test_f34_hang_guard_logic.py \
  test_f34_hang_guard_integration.py test_f34_eureka_guard.py \
  test_f34_stream_ready_semantics.py -q
→ 107 passed in 68.74s
```

Values: default read timeout `45.0s`; configurable via `--sse-read-timeout <s>`.
Stream frontier is first-connect time and survives normal reconnects; only a
long disconnect (grace + 90s) starts a fresh frontier.

Snapshot (before W6 code change): `test_reports/f34_product_wiring/snapshots/20261203_053623/`.


