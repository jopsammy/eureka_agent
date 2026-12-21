# 3-09 · WP9 (FC9 naming) channel-B live — verdict evidence (dev-68)

## Verdict: `UNDECIDABLE` (naming effect not observable; NOT product FAIL)

## What happened (observation actually occurred)
- CDP page `http://127.0.0.1:5241/#/agents` reached; visible `textarea` present.
- Injected prompt `请只用一句话回答：1 加 1 等于几？` via native setter + `input` + Enter → `SENT len=19` (drive action happened).
- **Kernel turn COMPLETED** (truth DB `test_reports/instances/dev-68/kernel-data/truth_eureka.db`):
  - `session.status busy` for `ses_mabyua6kbmqnfrzi444jhdvv`
  - `message.user` → `message.assistant` (`http_status=200`, `latency_ms=1076`, `chunks=10`) → `part.text` → `session.terminal` (accepted_at `2026-11-27T07:40:43.702Z`).

## Why naming could not be judged (oracle / infra gap, not naming logic)
- Kernel `GET /session` returned a transient session whose `title` stayed `None` for the full 24s poll window (prokaryon does not auto-title; the naming effect is expected on the Cherry agent-session path, not the kernel title).
- **Cherry `agents.db` did NOT gain a new session row**: `sessions_count=46`, newest row still `2026-11-25T06:45:56Z` (none from this live run). So the agent session was **not registered** (出生-登记 gap, §4.14 K2C domain), and `messageThunk.renameAgentSessionIfNeeded` (the naming writer) had no Cherry session row to update.
- UI recon at launch already showed `历史加载失败（… 15:32:47 起） 重试`; bridge `/healthz` `b7.persistentInconsistencies=16`, `b7.lagMs≈62.5e6` (shared global-submission-ledger residual; the `EUREKA_LEGACY_BRIDGE_GUARD=1` fallback was applied, shared ledger NOT modified per instructions).

## Naming wiring status (static confirmation, not a live PASS)
- `sessionNaming.ts` IS imported by `renderer/src/store/thunk/messageThunk.ts:23` (agent-session real entry) and `renderer/src/hooks/useTopic.ts:5` — the discipline (validate / bounded retry / fallback) is wired into the naming chain. Defaults: `enableTopicNaming=true` (settings.ts:355); `renameAgentSessionIfNeeded` requires `apiServer.apiKey` (messageThunk.ts:608).

## Four-value discipline
- NOT `PASS`: naming effect not observed.
- NOT `FAIL`: the naming oracle could not be applied (agent session not registered; kernel title is the wrong surface) — attributing red here would be a harness/infra misattribution.
- NOT `BLOCKED`: the tested path was entered (injection + real kernel turn completed 200).
- ⇒ `UNDECIDABLE`. Unlock = fix session registration / history-load on the instance (WP8/registration domain) so the Cherry agent-session row exists, then re-run: expect `renameAgentSessionIfNeeded` → `resolveValidatedSessionName` → Cherry `sessions.name` discipline-valid.
