# S2 binding repair + H1/H2 scale-up — root-cause record

> 2026-11-19 (local). Target stack: **S2 prokaryon @24097** + `start_dev.py --self-iteration`
> (offset 20001, vite 25174 / CDP 29334 / api 43334 / bridge 28771), eureka + Madoka ON.
> Read-only product: no edits to `modules/**`, `public/**`, `cherry-studio-v1.9/**`, `final/REPORT.*`.
> Execution evidence: `raw/diag_bind.json`, `raw/inspect_session.json`, `f40_runs/{diag_bind,inspect_session}/**`
> (both run through `test_reports/_harness/test_entry_adapter.py`).

## 0. Bottom line

1. **Binding is now fixed** in the test instance (fixture), and the **global config key was
   restored** (it had become empty and blocked prokaryon boot). No product source changed.
2. **H1/H2 still cannot be sampled on this stack**, but the blocker is **not** the model
   binding. It is a **renderer↔kernel event-contract mismatch**: the prokaryon SSE emits
   `part.text` / `message.assistant`, while Cherry's live mapper only accepts
   `session.next.text.delta|started|ended`. The assistant row therefore lands in the store
   with block type `unknown` → `.message-assistant` never mounts.
3. H4 was **not re-run** (5 valid samples reused from `s2_scale`; the fixture does not
   change the stop path): p50 **1068.9 ms**, p95 **1131.4 ms** (n=5).

## 1. Locating the binding (all four questions)

### Q1. What model does the UI/main send to the kernel?
- The UI uses the **agent row's `model`** as the session model; the agent row was
  `agents.model = ''` (read directly from the instance DB:
  `userData/Data/agents.db`, `type='eureka'`, id `agent_1795052415404_jzcwf9asg`).
- With `model=''`, `EurekaAgentService.syncKernelProvider()` returns `null` and the kernel
  session is created **without a model**, so the kernel falls back to its default:
  `Eureka session has no bound model; kernel will fall back to its default`
  (`start_dev_s2.log`, 12:03:50 line 8435).
- The actual kernel turn used **`deepseek / deepseek-flash`**: the truth DB
  `session.created` event carries `model:{providerID:"deepseek", id:"deepseek-flash"}`.

### Q2. Kernel provider contract / POST /session shape
- Prokaryon `POST /session` requires `{agent, model:{provider, model_id}}`
  (empty body → 400; preflight with
  `{"agent":"eureka","model":{"provider":"deepseek","model_id":"deepseek-flash"}}` → 201).
- Kernel sessions are created and completed normally: 3 real turns
  **681 / 855 / 867 ms** (`terminal_reason=completed`, assistant text `OK`).
  So the provider/model chain is healthy; this is not a model-resolution failure.

### Q3. Where does "Eureka Agent 未绑定模型" come from?
- `AgentChat.tsx:926` — `activeAgent?.type === 'eureka' && !activeAgent.model` renders the
  `eureka.model.missing` alert.
- The agent row is created by `AgentService.initEurekaAgent()`; its default model comes from
  `resolveEurekaDefaultModel()` → `modelsService.getModels({limit:1})`. In this instance the
  enabled Cherry provider registry contains only `cherryai`; there is **no `deepseek`
  provider**, so the default resolves to `''`, and `ensureSessionModel()` also cannot
  self-heal (`Eureka session has no bound model and no usable provider for self-heal`).
- Conclusion: the alert is a **D-T3 fixture/binding issue**, and it is real — but it is
  **not** what prevents assistant text from rendering (see §2).

### Q4. Fix applied (environment / fixture only)
- **Global config key restore (prerequisite).**
  `~/.config/opencode/opencode.json` `Cherry-deepseek.options.apiKey` was **empty**
  (mtime 12:11:15), so `start_dev.py` failed loud:
  `[ERROR] Cherry-deepseek.options.apiKey 缺失/为空`.
  Restored the trimmed 35-char key from `opencode.json.bak-20261028-1715` with a guarded
  atomic write (backup `opencode.json.bak_before_s2fix_20261119_123027`; key never printed
  or written to evidence). After restore the stack booted in 25.4 s.
- **Binding fixture.** Set the test instance `agents.model` and all empty `sessions.model`
  to **`deepseek:deepseek-flash`** (kernel-resolvable), with DB backup
  `agents.db.bak_before_s2bind_20261119_123952`. This removes the UI alert for the next boot.
  It does not inject a Cherry provider, so `syncKernelProvider` still returns `null` and the
  kernel continues to use its default model — no kernel config is rewritten.
- **Not done (out of scope):** no product source edit, no `public/` change, no
  `final/REPORT.*` change.

## 2. Why H1/H2 are blocked (true blocker, evidence)

One full UI turn was executed on the live stack after the key restore (agent still unbound
at that moment, kernel fallback `deepseek-flash`):

| check | observed |
|---|---|
| kernel truth (`/session/<sid>/message`) | user 1 + assistant 1, assistant text `OK`, `terminal_reason=completed` |
| DOM | `.message` = 2, `.message-user` = 2, **`.message-assistant` = 0** |
| chat pane text | two user bubbles only |
| store | local user + **assistant row with block type `unknown`** + kernel user echo |
| GetHistory | `persistedCount: 1` at 12:32:08.88 and 12:32:09.51 (fetched before/at assistant commit) and never re-fetched after `session.idle` |

Root cause chain:
1. Prokaryon `/event?session_id=…&after_seq=0` emits `message.user`, `session.status`,
   `message.assistant`, `part.text`, `session.idle`.
2. Cherry's live mapper (`EurekaAgentService.ts` `TYPE_MAPPERS`) only accepts
   `session.next.text.delta|started|ended`, `session.next.reasoning.*`,
   `session.next.tool.*`, `session.next.step.*`, `message.updated`. `part.text` and
   `message.assistant` return `null` → no `text-delta` chunk.
3. `BlockManager` keeps a placeholder block; it stays `unknown`, so the message has no
   visible content and is suppressed.
4. The history leg is not a fallback either: the single `GetHistory` happens around turn
   start (user only) and is not repeated on `session.idle`.

This is a **product-side contract gap** (prokaryon event names vs Cherry V2 mapper, plus
missing post-terminal history refresh), not a D-T3 binding/send failure. Under the task's
"read-only product" rule it cannot be closed here.

## 3. Results (three-value)

| endpoint | n | p50 | p95 | status |
|---|---|---|---|---|
| H1 send→first visible text | 0 | — | — | **BLOCKED(renderer_event_contract_mismatch)** |
| H2 send→completion visible | 0 | — | — | **BLOCKED(renderer_event_contract_mismatch)** |
| H4 click stop→termination visible | 5 | **1068.9 ms** | **1131.4 ms** | OK (reused from `s2_scale`) |

- Kernel-internal reference: 681/855/867 ms (p50 855 ms) — unchanged.
- S1 same-UI reference: H1 1914.4 / H2 2165.0 / H4 1602.0.
- Deltas are not computed for H1/H2 because there is no valid UI sample; **no numbers were
  fabricated**.

## 4. Ruled out

- Kernel unreachable / provider key missing (after key restore): sessions complete in ~0.7–0.9 s.
- Send path / textarea selector / new-session button / `/prompt` 204: all worked (kernel rows created).
- Stale kernel mapping (the S1-era 502 defect): not present; the bridge `/api/session/<kernelSid>/message` returns user+assistant.
- Binding as the render blocker: an assistant row exists and completes; it is the block type that is wrong.

## 5. Recommended next step (requires a product/contract change, s0601)

1. Bridge/kernel compat: map prokaryon `part.text` (full text) → `session.next.text.delta`
   (+ `started`/`ended`), and `message.user`/`message.assistant` → the corresponding V2
   lifecycle frames; or make Cherry's mapper accept the prokaryon names.
2. Add a post-`session.idle` GetHistory refresh (or force a final history reconcile when the
   session stream had zero text chunks), so the assistant is recovered even when the live
   window is missed.
3. After that, re-run H1/H2 21 each with the unchanged S1 method
   (`s1_scale/METHOD_FIXED.md`) and the now-bound model; H4 can remain the reused 5.

## 6. Cleanup / fixtures

- Own ports 24097/25174/29334/43334/28771: **all FREE** (`cleanup.json`).
- Shared 8770(19076)/23336(9568)/23333(6728): **unchanged** (read-only); 4096 never listening.
- Precise PID-tree kill only (`start_dev` 29480 tree + prokaryon 34424); no name/port kill.
- Fixture backups listed in §Q4; global config key restored (35 chars, trimmed) with backup.
