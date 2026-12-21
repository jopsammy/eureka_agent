# W3 · session_view P1 — scripts & GAP registry

> Leaf: f42 W3 session_view P1 scripts + GAP registry. Generated 2026-11-26.
> Machine-readable source of truth: [`../session_view_gaps.json`](../session_view_gaps.json).
> Recipe: [`../recipes/session_view_w3_p1.yaml`](../recipes/session_view_w3_p1.yaml).
> Discipline: only implemented + observable P1 behaviour is asserted; everything
> else is registered here — **no fake-green**.

## 1. Calibrated P1 cases (all PASS, real content verified)

Run: `runs/w3C_calib` (runner, `--deadline-s 60 --max-cases 5`). 4/4 PASS.

| case id | semantic_ids | verdict | passed/total | asserted (implemented subset) | unimplemented remainder (→ GAP) |
|---|---|---|---|---|---|
| `sv.p1.reasoning_prefix` | SV-021 | PASS | 5/5 | reasoning body rendered & coalesced (`THINK1THINK2` once), `· ` prefix, precedes `BODY`, idle | spinner `Thinking`, `Thought: title · duration`, +/- collapse |
| `sv.p1.bash_block` | SV-028 | PASS | 8/8 | header `$ ✓ bash done`, 3 output lines ordered & indented, ✓ glyph (not `~`), idle | `$ command` echo, 10-line/char fold, Click to expand/collapse |
| `sv.p1.generic_multiline` | SV-043 | PASS | 6/6 | unknown tool → generic head `mytool done`, `G1/G2/G3` each on its own row, ✓ | default single-inline mode, 3-line fold, `session.toggle.generic_tool_output` |
| `sv.p1.jump_first_last` | SV-052 | PASS | 8/8 | Home(empty composer)→`MANUAL`+`R01`(!R40); End→`FOLLOW`+`R40`(!R01) | `Ctrl+G` / `Ctrl+Alt+G` bindings |

Scenarios: `scenarios/svc_bash_block.json`, `scenarios/svc_generic_multiline.json` (new); `scenarios/reasoning.json`, `scenarios/sva_many_lines.json` (reused).

Assertion faces: each case carries **功能** (state/operation result) + **显示** (what appears where) + **反馈** (glyph/prefix/follow-state/idle). No assertion was weakened to go green.

## 2. GAP statistics

| bucket | count |
|---|---|
| P0 items (feature GAP / partial / unobservable / coverage) | 8 |
| P1 items (all 51 registered; 4 as partial-with-tested-subset) | 51 |
| Supplemental items | 11 |
| — GAP(未实现) | 56 |
| — GAP(部分) | 11 |
| — UNOBSERVABLE(平台边界) | 1 |
| — COVERED(代理)+residual | 1 |
| — COVERED(W3) | 1 |
| — COVERAGE_GAP(已实现未覆盖) | 0 |

## 3. P0 gaps

| id | status | short |
|---|---|---|
| SV-023 | GAP(部分) | generic fallback OK (icon dispatch + ⚙); **14 specialized tool block layouts absent** |
| SV-035 | GAP(未实现) | edit diff block (no diff renderer) |
| SV-049 | GAP(部分) | PageUp/Down = fixed 10 lines; **Ctrl+Alt+B/F unbound**, not half-page |
| SV-050 | GAP(未实现) | Ctrl+Alt+Y/E line scroll unbound |
| SV-060 | COVERED(代理)+residual | sv.click_no_action proves click inert; literal "while text selected" predicate UNOBSERVABLE in headless ConPTY/VT |
| SV-003 | GAP(部分) | enter/submit snap-to-bottom OK; **compact clause** unimplementable (no compact) |
| SV-014 | GAP(部分) | `▣ model · duration` covered; **Mode segment never injected** (`event_adapter.rs:292` passes None) |
| SV-025 | COVERED(W3) | pending `~` glyph covered by `svb.tool_icons_pending` / `svb.tool_resolve_glyphs` |

## 4. P1 gaps

### 4a. Partial (implemented subset tested; remainder → GAP)

| id | tested subset | unimplemented remainder |
|---|---|---|
| SV-021 | `· ` prefix + coalescing | spinner/Thinking, Thought·duration, collapse |
| SV-028 | bash head + indented output | `$ command`, fold, click expand |
| SV-043 | generic multi-line indented | default inline, 3-line fold, toggle |
| SV-052 | Home/End top/bottom | Ctrl+G / Ctrl+Alt+G |

### 4b. Unimplemented (47)

| id | short |
|---|---|
| SV-002 | inter-message 1-line spacing |
| SV-004 | 100-message cap / trim |
| SV-007 | multi-part user blank-line join |
| SV-008 | File/Directory attachment badges |
| SV-010 | QUEUED badge |
| SV-011 | click → Message Actions (Revert/Copy/Fork) |
| SV-012 | Compaction divider |
| SV-017 | task/subagent hint line |
| SV-022 | thinking-mode toggle (`/thinking`) |
| SV-026 | tool error colour + click-expand error |
| SV-027 | rejected-tool strikethrough |
| SV-029 | read `↳ Loaded` list |
| SV-030 | glob pattern/count |
| SV-031 | grep pattern/count |
| SV-034 | write diagnostics block |
| SV-036 | apply_patch per-file diff blocks |
| SV-037 | task multi-line status |
| SV-038 | task click → child session |
| SV-040 | todowrite Todos block |
| SV-041 | question Questions block |
| SV-045 | hide completed tools toggle |
| SV-051 | Ctrl+Alt+U/D half-page |
| SV-053 | jump to last user message |
| SV-056 | scroll acceleration / fixed-speed config |
| SV-057 | scrollbar show/hide |
| SV-058 | timeline dialog (`/timeline`) |
| SV-059 | fork dialog (`/fork`) |
| SV-061 | copy last assistant message |
| SV-062 | copy transcript (`/copy`) |
| SV-064 | message-level copy/revert/fork |
| SV-065 | revert marker block |
| SV-066 | revert truncation |
| SV-067 | undo (`/undo`) |
| SV-068 | subagent footer (agent/N-of-M/tokens/Parent nav) |
| SV-069 | subagent keyboard navigation |
| SV-071 | retry dialog |
| SV-074 | diff sources |
| SV-075 | diff loading/empty/error + file count |
| SV-076 | diff file tree |
| SV-077 | diff file-tree ordering/folding |
| SV-078 | diff split/unified by width |
| SV-079 | diff single/all patch |
| SV-080 | diff next/prev hunk |
| SV-081 | diff next/prev file |
| SV-083 | diff focus switch |
| SV-086 | diff close → return route |
| SV-088 | transcript export formatting |

## 5. Supplemental gaps (W3 concerns, not necessarily inventory-tagged)

| id | status | short |
|---|---|---|
| SUP-001 | GAP(未实现) | history hydration (SS-013/021/022/023 data face) — no `/api/session/:id/message` fetch |
| SUP-002 | GAP(未实现) | compact pipeline |
| SUP-003 | GAP(未实现) | fork |
| SUP-004 | GAP(未实现) | share |
| SUP-005 | GAP(未实现) | revert |
| SUP-006 | GAP(未实现) | export |
| SUP-007 | GAP(未实现) | copy (clipboard) |
| SUP-008 | GAP(未实现) | search/filter |
| SUP-009 | GAP(未实现) | footer agent/model |
| SUP-010 | UNOBSERVABLE(平台边界) | OS terminal title (VT cannot observe) |
| SUP-011 | GAP(未实现) | interactive session-list selection (arrow+Enter) |

## 6. Source evidence pointers (read-only)

- Reasoning `· `-prefix only: `src/ui/transcript.rs:642-647`.
- All tools → generic head + indented output: `src/ui/transcript.rs:648-673`; icons/glyphs `782-810`.
- Home/End jump (empty composer): `src/ui/layout.rs:1070-1083`; Ctrl+Home/End `1003-1010`.
- Key matrix (no Ctrl+Alt chords): `src/ui/layout.rs:897-1108`.
- Mouse wheel only (no click): `src/ui/layout.rs:840-849`.
- Slash-command table (only help/quit/clear/mode/retarget/new/sessions/switch/theme): `src/ui/command.rs:125-171`.
- Status line (FOLLOW/MANUAL; no subagent footer/agent/model): `src/ui/layout.rs:417-489`.
- Sidebar display-only: `src/ui/layout.rs:270-314`.
- Bridge client (list/children only; no history fetch): `src/bridge/client.rs:198-206`.
- Retry treated as busy, no dialog: `src/bridge/event_adapter.rs:399-414`.

## 7. Notes / handoff candidates (need middle-layer decision or code)

- **SV-023** remains the highest-leverage P0 gap: implementing per-tool dispatch also unlocks SV-029/030/031/034/036/037/040/041. **SV-025** is now covered (pending `~` glyph, `svb.tool_icons_pending`).
- **SV-060** selection-priority: the inert-click consequence is covered by `sv.click_no_action`, but the literal "while a text selection exists" predicate is a **platform boundary** (headless has no text selection) → accepted residual.
- **SV-014** Mode segment is not injected (`event_adapter.rs:292` always `None`); model+duration covered, Mode registered as GAP(部分).
- **SUP-010** OS title is likewise unobservable in VT — platform boundary.
- **Ctrl+Alt+*** chords (SV-049/050/051/052 remainder) and **click actions** (SV-011/026/038/064) are wholly absent from `layout.rs` key/mouse handling — these are code changes, not test changes.
- Modular tool blocks, diff viewer, fork/revert/copy/export/compact/history-hydration are all missing subsystems (not partial), so they are single large feature lines for a later wave.
