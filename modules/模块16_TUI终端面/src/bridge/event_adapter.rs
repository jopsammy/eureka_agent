use super::client::{BridgeClient, HistoryPart, RawEvent};
use crate::ui::cluster_tree::ClusterTree;
use crate::ui::layout::ViewState;
use crate::ui::transcript::{MsgRole, PartKind, Transcript};
use serde_json::Value;
use std::time::Instant;

#[derive(Debug, Clone, Default)]
pub struct AdaptedEvent {
    pub kind: String,
    pub text: String,
}

/// A decision item surfaced to the (root) UI. The backport protocol itself can
/// never carry one; this is populated only from the bridge event stream.
///
/// Two sources remain: a governance `u6_signal.v2.published` question_card
/// (`source == "governance_question"`) is the product route; a legacy opencode
/// `question.*` frame (`source == "kernel_question"`) is tolerated but has no
/// prokaryon producer. Tool *permission* semantics do not exist in the product
/// route and are never turned into a decision item (see `apply_event`).
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct PendingDecision {
    pub session_id: String,
    /// Kernel question request id (legacy `question.*` frames); empty for a
    /// governance question_card.
    pub request_id: String,
    /// "governance_question" | "kernel_question"
    pub source: String,
    /// Governance submission id — the reply path key
    /// (`/api/governance/submission/{sid}/reply`); empty for a kernel question.
    pub submission_id: String,
    /// U6 question id — the `u6.resolve` wakeup key; empty for a kernel question.
    pub question_id: String,
    /// Heading / question text shown on the card.
    pub title: String,
    /// Choice labels from the question_card options; empty for a kernel question.
    pub options: Vec<String>,
}

/// Apply every frame currently available on the client and report how many
/// transcript lines were appended (frames that carried no displayable text do
/// not count). Never panics on malformed frames.
pub fn drain(client: &mut BridgeClient, view: &mut ViewState) -> usize {
    let before = view.transcript.len();
    let events = client.poll_events();
    for ev in events {
        apply_event(ev, view);
    }
    view.transcript.len().saturating_sub(before)
}

// ---- 7B-1: history ↔ live merge -------------------------------------------

/// Idempotency key for a part: `(message_id, part_id)` joined by a unit
/// separator so the two ids cannot run together ambiguously.
pub fn history_key(message_id: &str, part_id: &str) -> String {
    format!("{message_id}\u{1f}{part_id}")
}

fn history_role(role: &str) -> MsgRole {
    match role.to_ascii_lowercase().as_str() {
        "user" => MsgRole::User,
        "system" => MsgRole::System,
        _ => MsgRole::Assistant,
    }
}

fn history_kind(role: MsgRole, kind: &str) -> PartKind {
    if role == MsgRole::User {
        return PartKind::User;
    }
    match kind.to_ascii_lowercase().as_str() {
        "user" => PartKind::User,
        "system" => PartKind::System,
        "error" => PartKind::Error,
        "reasoning" | "thinking" => PartKind::Reasoning,
        "tool" => PartKind::Tool,
        _ => PartKind::Assistant,
    }
}

/// Merge hydrated history in canonical timeline order: already-hydrated history
/// messages first (in their original order), then incoming forward-page parts
/// appended in the history region (newer pages land after older ones — never
/// prepended), then live-only content after the history region. Parts are
/// deduped by `(message_id, part_id)` and by the `(message_id, call_id)` tool
/// alias so a part that also arrived over SSE is not shown twice.
///
/// Empty-overwrite guard: an empty `parts` slice is a no-op (returns 0) and the
/// existing timeline is left untouched — a failed/empty history fetch must
/// never wipe content already rendered (live frames during a load, restored
/// content, etc.).
pub fn merge_history(parts: &[HistoryPart], view: &mut ViewState) -> usize {
    if parts.is_empty() {
        return 0;
    }

    let existing = std::mem::take(&mut view.transcript);
    let mut merged = Transcript::default();
    let mut hist_keys: std::collections::HashSet<String> = std::collections::HashSet::new();
    let mut hist_call_keys: std::collections::HashSet<String> = std::collections::HashSet::new();

    // 1. Previously hydrated history messages keep their relative order.
    for m in existing.messages.iter().filter(|m| m.from_history) {
        for p in &m.parts {
            hist_keys.insert(history_key(&m.id, &p.id));
            if let Some(c) = p.call_id.as_deref().filter(|s| !s.is_empty()) {
                hist_call_keys.insert(history_key(&m.id, c));
            }
            merged.insert_part_with_call(
                &m.id,
                &p.id,
                p.call_id.as_deref(),
                m.role,
                p.kind,
                &p.text,
                p.tool_name.as_deref(),
                p.tool_state.as_deref(),
                p.tool_input.as_deref(),
            );
        }
    }

    // 2. Incoming history (kernel forward pages, oldest→newest) is appended in
    //    the history region — newer LoadMore pages land after older history,
    //    never prepended in front of it.
    for hp in parts {
        hist_keys.insert(history_key(&hp.message_id, &hp.part_id));
        if let Some(c) = hp.call_id.as_deref().filter(|s| !s.is_empty()) {
            hist_call_keys.insert(history_key(&hp.message_id, c));
        }
        let role = history_role(&hp.role);
        let kind = history_kind(role, &hp.kind);
        merged.insert_part_with_call(
            &hp.message_id,
            &hp.part_id,
            hp.call_id.as_deref(),
            role,
            kind,
            &hp.text,
            hp.tool_name.as_deref(),
            hp.tool_state.as_deref(),
            hp.tool_input.as_deref(),
        );
    }

    // 3. Live-only content sits after the history region, deduped by both the
    //    `(message_id, part_id)` key and the `(message_id, call_id)` tool alias.
    for m in existing.messages.iter().filter(|m| !m.from_history) {
        let real = !m.id.starts_with("__");
        for p in &m.parts {
            if real && hist_keys.contains(&history_key(&m.id, &p.id)) {
                continue;
            }
            if real {
                if let Some(c) = p.call_id.as_deref().filter(|s| !s.is_empty()) {
                    if hist_call_keys.contains(&history_key(&m.id, c)) {
                        continue;
                    }
                }
            }
            merged.insert_live_part_with_call(
                &m.id,
                &p.id,
                p.call_id.as_deref(),
                m.role,
                p.kind,
                &p.text,
                p.tool_name.as_deref(),
                p.tool_state.as_deref(),
                p.tool_input.as_deref(),
            );
        }
    }

    // 4. Preserve live metadata (model / duration / interrupted / error) on a
    //    message that history also carries.
    for m in &existing.messages {
        if m.id.starts_with("__") {
            continue;
        }
        if let Some(target) = merged.messages.iter_mut().find(|x| x.id == m.id) {
            if target.model.is_none() {
                target.model = m.model.clone();
            }
            if target.mode.is_none() {
                target.mode = m.mode.clone();
            }
            if target.duration_ms.is_none() {
                target.duration_ms = m.duration_ms;
            }
            target.interrupted |= m.interrupted;
            if target.error.is_none() {
                target.error = m.error.clone();
            }
        }
    }

    view.transcript = merged;
    parts.len()
}

/// Adapt one raw SSE frame and fold it into the timeline.
///
/// Streaming semantics: successive deltas for the same (message, part) append to
/// one growing part; a settlement frame replaces that part's text. Unknown or
/// partial frames degrade gracefully and never panic.
pub fn apply_event(ev: RawEvent, view: &mut ViewState) {
    let v: Value = match serde_json::from_str::<Value>(&ev.data) {
        Ok(v) => v,
        Err(_) => {
            // Non-JSON payload: present raw text with an event-name prefix.
            let prefix = if ev.event.is_empty() { "raw" } else { ev.event.as_str() };
            if !ev.data.is_empty() {
                view.transcript.push_text(&format!("[{prefix}] {}", ev.data));
            }
            return;
        }
    };

    let ty = frame_type(&v, &ev.event);
    let tl = ty.to_ascii_lowercase();
    let data = v.get("data").unwrap_or(&v);

    // Frame-level idempotency: a replayed / duplicated frame (same stable id or
    // seq) must not be applied twice. This matters for incremental `delta`
    // frames, which append rather than settle and would otherwise double.
    if let Some(key) = frame_key(&v) {
        if view.recent_frame_ids.contains(&key) {
            return;
        }
        view.recent_frame_ids.insert(key.clone());
        view.recent_frame_order.push_back(key);
        while view.recent_frame_order.len() > 512 {
            if let Some(old) = view.recent_frame_order.pop_front() {
                view.recent_frame_ids.remove(&old);
            }
        }
    }

    // The selected session is needed by several branches below (tx projection
    // gating, subagent lifecycle, child/descendant surfacing).
    let current = view.current_session.clone();

    // Transaction-projection frames (TX4 / `{transaction_id,state}`) are
    // diagnostic, session-agnostic summaries. They are NOT session turn
    // terminals: `session.terminal` / `session.status{state:terminal}` are
    // handled *after* session scoping so only the selected session's turn is
    // closed. (W7M-A: previously any `*terminal*` frame returned here without
    // ever clearing `busy`.)
    let is_tx_projection = (v.get("transaction_id").is_some() && v.get("state").is_some())
        || (data.get("transaction_id").is_some() && data.get("state").is_some());
    if is_tx_projection {
        // W7P (H2 hardening): this branch runs BEFORE session scoping, so an
        // attributed projection frame from an unrelated session would otherwise
        // be written into the selected transcript. Drop it unless it belongs to
        // the selected session or its subtree. Unattributed (no session id)
        // projections still render (session-agnostic summaries).
        if let (Some(cur), Some(fsid_tx)) = (&current, &frame_session_id(&v)) {
            if fsid_tx != cur && !is_descendant_of(fsid_tx, cur, &view.sessions) {
                return;
            }
        }
        let adapted = adapt_value(&v, &ev.event);
        if !adapted.text.is_empty() {
            view.transcript.push_text(&adapted.text);
        }
        return;
    }

    // W7P (nested subagent): `subagent-start` / `subagent-finish` frames are
    // TOP-LEVEL (`childSessionId` / `parentSessionId`, no `sessionID`), so
    // `frame_session_id` cannot attribute them. Left to the generic fallback
    // they leaked into the parent transcript as literal `[subagent-start]` noise
    // and gave no progress signal. Handle them explicitly as the nested-aware
    // progress channel: a frame inside the selected session's subtree surfaces a
    // concise line AND refreshes the liveness clock (a long delegation is
    // progress, not "无响应"); a frame from an unrelated subtree is dropped.
    if tl.contains("subagent-start") || tl.contains("subagent-finish") {
        handle_subagent_lifecycle(&v, &tl, &current, view);
        return;
    }

    // Session lifecycle is always indexed into the read-only cluster (so the
    // sidebar can list every session), independent of the current selection.
    if is_session_meta(&tl) {
        if tl.contains("deleted") {
            delete_session(&v, view);
            return;
        }
        if tl.contains("created") || tl.contains("updated") {
            index_session(&v, view);
            return;
        }
    }

    // The U6 governance signal is the ONLY decision channel in the product
    // route. It is handled before session scoping so a governance question_card
    // surfaces for human adjudication even when no session is selected.
    if tl.contains("u6_signal") {
        apply_u6_signal(&v, view);
        return;
    }

    // Legacy opencode `permission.*` frames have no producer in the product
    // route (a prokaryon kernel has no permission semantics). They are dropped
    // with an observable debug line — never rendered as a decision UI, and never
    // silently swallowed.
    if tl.contains("permission") {
        eprintln!("[eureka-tui][debug] dropped legacy permission decision event type={ty}");
        return;
    }

    // Session scoping: the bridge `/api/event` stream is GLOBAL (every session),
    // so content frames must be filtered to the currently selected session or
    // unrelated sessions would flood the transcript and keep it permanently
    // busy. Unattributed frames (no session id) are always shown; attributed
    // frames with no selection yet are dropped until a session is chosen.
    let fsid = frame_session_id(&v);
    let accept = match (&current, &fsid) {
        (Some(c), Some(f)) => c == f,
        (_, None) => true,
        (None, Some(_)) => false,
    };

    // Turn-terminal detection is computed once and reused: child-completion
    // surfacing (below) and the current-session close both depend on it.
    let turn_terminal = is_turn_terminal(&tl, data);

    // 2026-12-29 评审：`frame_key` 放宽到 `k:{type}:{id}` 后，同一 event id 的
    // 不同型 terminal 帧不再互相去重：桥对一次 terminal 会发 `session.terminal`
    // + compat `session.idle`，native 泵还会对同一 event_id 发 canonical
    // `session.status` + legacy `session.idle`，都会进 display_turn_terminal →
    // 一次失败回合打 2–3 条重复错误行。这里按 id 做一次语义去重：同一 id 已见
    // canonical（terminal / status / 非 idle）终态帧，则后续的 legacy/compat
    // `session.idle` 视为冗余边丢掉。
    if turn_terminal {
        if let Some(tid) = terminal_frame_id(&v, data) {
            let is_idle = tl.contains("idle") && !tl.contains("terminal") && !tl.contains("status");
            if !is_idle {
                view.seen_terminal_ids.insert(tid);
            } else if view.seen_terminal_ids.contains(&tid) {
                return;
            }
        }
    }

    // A DESCENDANT session's completion (direct child OR grandchild) is surfaced
    // in the parent as one summary line. Content frames stay session-filtered
    // (never flood the parent transcript), but the human still sees
    // "[子代理] … 完成" instead of nothing. W7P: ancestry (not just direct
    // parent) so nested grandchildren are visible.
    if let (Some(cur), Some(child)) = (&current, &fsid) {
        if child != cur && turn_terminal && is_descendant_of(child, cur, &view.sessions) {
            surface_child_done(view, child);
        }
    }

    if !accept {
        // W7P (false-stall fix): a frame from a descendant of the selected
        // session is real, ongoing progress even though its content stays
        // filtered out of the parent transcript. Refresh the liveness clock so a
        // long delegation (children/grandchildren streaming) does NOT trip the
        // 30 s stall and render a misleading "无响应".
        if let (Some(cur), Some(fsid)) = (&current, &fsid) {
            if is_descendant_of(fsid, cur, &view.sessions) {
                view.last_event_at = Some(Instant::now());
            }
        }
        return;
    }

    // F16: ignore the hidden compaction opener entirely. The kernel writes an
    // empty `message.user` frame (`data.compaction == true`) only to open the
    // synthetic compaction run; treating it as a real turn would re-arm stream
    // suppression, re-open a closed turn, and (for a non-empty body) push a
    // spurious user line. Real `message.user` frames carry no `compaction` flag.
    if is_hidden_compaction_opener(&tl, data) {
        return;
    }

    // An accepted frame for the selected session resets the stall timer.
    view.last_event_at = Some(Instant::now());

    // A new user turn re-arms streaming; after an interrupt, content frames of
    // the cancelled stream are dropped until that new turn (SS-043/045).
    let is_user_frame =
        tl.contains("message.user") || (tl.contains("user") && !tl.contains("delta"));
    if is_user_frame {
        view.stream_suppressed = false;
        // New turn: re-open the turn so busy can be armed again.
        view.turn_closed = false;
        view.stalled = false;
    }
    let is_content = !is_user_frame
        && (tl.contains("delta")
            || tl.contains("text")
            || tl.contains("thinking")
            || tl.contains("reasoning")
            || tl.contains("tool")
            || tl.contains("part")
            || (tl.contains("message") && !tl.contains("user")));
    if view.stream_suppressed && is_content {
        return;
    }

    // Context numerator (live): a `step.ended` / assistant frame carrying usage
    // updates the last upload size. Missing usage leaves it untouched (no fake).
    if let Some(input) = extract_live_prompt_tokens(data) {
        view.context_input = Some(input);
    }

    // Authoritative turn-terminal for the SELECTED session. Closing here (before
    // the tool/idle branches) is the W7M-A fix: a late text/tool frame that
    // arrives after `idle` can no longer re-arm the spinner, because
    // `touch_busy` is gated by `turn_closed`.
    if turn_terminal {
        close_turn(view);
        display_turn_terminal(view, &v, data);
        return;
    }

    // 1. tool call / result.
    if tl.contains("tool") {
        handle_tool(data, view);
        return;
    }

    // 2. legacy `question.*` decisions (no permission — dropped earlier). These
    //    have no prokaryon producer but are tolerated as a kernel question.
    if tl.contains("question") {
        update_pending(&v, &tl, view);
        return;
    }

    // 3. session status (busy / idle / retry).
    if tl.contains("status") || tl.contains("busy") || tl.contains("idle") || tl.contains("retry") {
        update_status(&tl, data, view);
        if tl.contains("session.") || tl.contains("status") {
            return;
        }
    }

    // 4. session error.
    if tl.contains("error") {
        let msg = first_str(data, &["message", "error", "text", "msg"])
            .unwrap_or_else(|| "会话错误".to_string());
        view.transcript.push_error(&format!("会话错误: {msg}"));
        view.error_banner = Some(msg.clone());
        view.toast = Some((msg, Instant::now()));
        view.busy = false;
        view.busy_since = None;
        view.turn_closed = true;
        view.stalled = false;
        return;
    }

    // 5. remaining session control frames (no transcript line).
    if is_session_meta(&tl) {
        return;
    }

    // Drop transport diagnostics and control-only frames (no renderable body).
    if tl.starts_with("server.") || tl.starts_with("hsg_") || tl.contains("heartbeat") {
        return;
    }
    if tl.contains("started")
        || tl.contains("finished")
        || tl.contains("step-start")
        || tl.contains("step-finish")
    {
        return;
    }

    // `session.next.step.ended` is step bookkeeping — it carries `tokens`/`finish`
    // but no renderable text; without this it falls through to the fallback and
    // prints a literal `[session.next.step.ended]` noise line into the transcript.
    // Deliberately narrow: `.started` is already dropped by the `started` branch
    // above, and `.failed` (mapped to an error by sse_mapper) must stay visible.
    // Placement after token capture is intentional: `.ended` still updates the
    // context numerator above before being dropped here.
    if tl.contains("next.step.ended") {
        return;
    }

    // Assistant message envelope: carries the full reply `text` (or a `parts`
    // array). Settle it into the SAME assistant block — never a new line, or the
    // streamed deltas and this snapshot would render the reply twice.
    if tl.contains("message") && !tl.contains("user") {
        let mid = first_str(data, &["message_id", "messageID", "messageId", "id"]);
        if let Some(parts) = data.get("parts").and_then(|p| p.as_array()) {
            let keyed = parts
                .iter()
                .any(|p| first_str(p, &["part_id", "partID", "partId"]).is_some());
            if keyed {
                // Preserve per-part identity so an envelope snapshot converges
                // with the same streamed/history part instead of duplicating it.
                for p in parts {
                    let Some(t) = first_str(p, &["text", "content"]) else {
                        continue;
                    };
                    let ptype = first_str(p, &["type"]).unwrap_or_default().to_ascii_lowercase();
                    let kind = if ptype.contains("reason") || ptype.contains("think") {
                        PartKind::Reasoning
                    } else {
                        PartKind::Assistant
                    };
                    let pmid = first_str(p, &["message_id", "messageID", "messageId"])
                        .or_else(|| mid.clone());
                    let ppid = first_str(p, &["part_id", "partID", "partId"]);
                    view.transcript.settle_part(
                        pmid.as_deref(),
                        ppid.as_deref(),
                        MsgRole::Assistant,
                        kind,
                        &t,
                    );
                }
            } else {
                let mut joined = String::new();
                for p in parts {
                    if let Some(t) = first_str(p, &["text", "content"]) {
                        if !joined.is_empty() {
                            joined.push('\n');
                        }
                        joined.push_str(&t);
                    }
                }
                if !joined.is_empty() {
                    view.transcript.settle_part(
                        mid.as_deref(),
                        None,
                        MsgRole::Assistant,
                        PartKind::Assistant,
                        &joined,
                    );
                }
            }
        } else if let Some(full) = first_str(data, &["text", "content"]) {
            view.transcript.settle_part(
                mid.as_deref(),
                None,
                MsgRole::Assistant,
                PartKind::Assistant,
                &full,
            );
        }
        return;
    }

    // 6. user turn.
    if tl.contains("message.user") || (tl.contains("user") && !tl.contains("delta")) {
        if let Some(text) = first_str(data, &["text", "content"]) {
            // Adopt the real kernel message id when present so a later `/fork`
            // can use a valid `messageID` instead of the local `__userN` echo id.
            let mid = first_str(data, &["message_id", "messageID", "messageId", "id"]);
            view.transcript.push_user_with_id(&text, mid.as_deref());
        }
        return;
    }

    // 7. reasoning / thinking stream: a frame carrying `delta` is an incremental
    //    chunk (Prokaryon), while a delta-less frame is a full settlement.
    if tl.contains("thinking") || tl.contains("reasoning") {
        clear_phase(view);
        let (mid, pid) = ids(data);
        apply_stream_frame(
            view,
            mid.as_deref(),
            pid.as_deref(),
            PartKind::Reasoning,
            data,
        );
        touch_busy(view);
        return;
    }

    // 8. text stream: a frame carrying `delta` is an incremental chunk (the
    //    Prokaryon bridge sends `delta == text == chunk`), while a delta-less
    //    frame is a legacy cumulative/full snapshot settlement.
    if tl.contains("delta") || data.get("delta").is_some() {
        clear_phase(view);
        let (mid, pid) = ids(data);
        apply_stream_frame(
            view,
            mid.as_deref(),
            pid.as_deref(),
            PartKind::Assistant,
            data,
        );
        if let Some(model) = first_str(data, &["modelID", "model"]) {
            view.transcript.set_last_model(Some(&model), None);
        }
        touch_busy(view);
        return;
    }

    // 9. part settlement (full text replaces accumulated text).
    if tl.contains("part.updated") || tl.contains("part.text") || tl.contains("text") {
        if let Some(full) = first_str(data, &["text", "content", "full"]) {
            clear_phase(view);
            let (mid, pid) = ids(data);
            view.transcript.settle_part(
                mid.as_deref(),
                pid.as_deref(),
                MsgRole::Assistant,
                PartKind::Assistant,
                &full,
            );
            return;
        }
    }

    // 9b. Unknown part kinds carry no renderable body: drop the frame instead of
    //     emitting a `[part.xyz]` placeholder line (SV-013). Only frames with no
    //     text/delta payload reach here; known text/reasoning/tool parts were
    //     handled above.
    let is_part_frame = tl.starts_with("part") || tl.contains("part.");
    if is_part_frame && first_str(data, &["text", "content", "delta", "full"]).is_none() {
        return;
    }

    // 10. Fallback: present whatever `adapt_value` can extract.
    let adapted = adapt_value(&v, &ev.event);
    if !adapted.text.is_empty() {
        view.transcript.push_text(&adapted.text);
    }
    let _ = &view.title;
}

fn touch_busy(view: &mut ViewState) {
    // After a turn reaches a terminal frame, later frames of the SAME turn (late
    // deltas / tool heartbeats) must not re-arm the spinner. A new user turn
    // clears `turn_closed` (see `apply_event`).
    if view.turn_closed {
        return;
    }
    if !view.busy {
        view.busy_since = Some(Instant::now());
    }
    view.busy = true;
    view.stalled = false;
}

/// Close the current turn: stop the spinner, record the duration once, and
/// latch `turn_closed` so late frames cannot re-arm it.
fn close_turn(view: &mut ViewState) {
    if let Some(t) = view.busy_since {
        let ms = t.elapsed().as_millis() as u64;
        view.transcript.set_last_duration(ms);
    }
    view.busy = false;
    view.busy_since = None;
    view.turn_closed = true;
    view.stalled = false;
    clear_phase(view);
    view.last_event_at = Some(Instant::now());
}

// ---- CONTRACT B1/B5: turn-terminal reason display --------------------------

#[derive(Debug, Default)]
struct TerminalOutcome {
    /// Lowercased `reason` (`failed` / `interrupted` / `completed` / ...).
    reason: String,
    error_code: Option<String>,
    details_category: Option<String>,
    details_message: Option<String>,
    prompt_tokens: Option<u64>,
    limit_context: Option<u64>,
}

fn parse_terminal_outcome(v: &Value, data: &Value) -> TerminalOutcome {
    let terminal = data
        .get("terminal")
        .filter(|t| t.is_object())
        .or_else(|| v.get("terminal").filter(|t| t.is_object()));

    let reason = first_str(data, &["reason", "terminal_reason"])
        .or_else(|| terminal.and_then(|t| first_str(t, &["reason", "terminal_reason"])))
        .or_else(|| first_str(v, &["reason", "terminal_reason"]))
        .unwrap_or_default()
        .trim()
        .to_ascii_lowercase();

    let error_code = first_str(data, &["error_code"])
        .or_else(|| terminal.and_then(|t| first_str(t, &["error_code"])))
        .or_else(|| first_str(v, &["error_code"]))
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty());

    let details = data
        .get("error_details")
        .filter(|d| !d.is_null())
        .or_else(|| {
            terminal
                .and_then(|t| t.get("error_details"))
                .filter(|d| !d.is_null())
        })
        .or_else(|| v.get("error_details").filter(|d| !d.is_null()));
    let details_obj = details.filter(|d| d.is_object());

    let details_category = details_obj
        .and_then(|o| first_str(o, &["category"]))
        .map(|s| s.trim().to_ascii_lowercase())
        .filter(|s| !s.is_empty());
    let details_message = details_obj
        .and_then(|o| first_str(o, &["message"]))
        .or_else(|| {
            details
                .and_then(|d| d.as_str())
                .map(|s| s.to_string())
                .filter(|s| !s.trim().is_empty())
        })
        .filter(|s| !s.trim().is_empty());
    let prompt_tokens = details_obj
        .and_then(|o| o.get("prompt_tokens"))
        .and_then(|n| n.as_u64().filter(|n| *n > 0));
    let limit_context = details_obj
        .and_then(|o| o.get("limit_context"))
        .and_then(|n| n.as_u64().filter(|n| *n > 0));

    TerminalOutcome {
        reason,
        error_code,
        details_category,
        details_message,
        prompt_tokens,
        limit_context,
    }
}

/// Flatten whitespace / strip control characters so a multi-line upstream
/// message renders as one transcript row.
fn one_line(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for ch in s.chars() {
        match ch {
            '\n' | '\r' | '\t' => out.push(' '),
            c if c.is_control() => {}
            c => out.push(c),
        }
    }
    out.split_whitespace().collect::<Vec<_>>().join(" ")
}

fn truncate_chars(s: &str, max: usize) -> String {
    if s.chars().count() <= max {
        s.to_string()
    } else {
        let mut t: String = s.chars().take(max).collect();
        t.push('…');
        t
    }
}

/// Surface the reason of a turn-terminal frame after `close_turn`. Completed /
/// reason-less frames add nothing; overflow / failed get an actionable error
/// line + banner; interrupted keeps the existing `mark_interrupted` marker
/// (falling back to a line when there is no assistant message to mark).
fn display_turn_terminal(view: &mut ViewState, v: &Value, data: &Value) {
    const OVERFLOW_TEXT: &str = "上下文已超出模型上限：请压缩上下文或新建会话，并检查设置页 context 配置是否正确（code=model_context_overflow）";

    let outcome = parse_terminal_outcome(v, data);
    let is_overflow = outcome.error_code.as_deref() == Some("model_context_overflow")
        || outcome.details_category.as_deref() == Some("context_overflow");

    if is_overflow {
        let mut line = OVERFLOW_TEXT.to_string();
        if let Some(detail) = outcome.details_message.as_deref() {
            let clean = truncate_chars(&one_line(detail), 200);
            if !clean.is_empty() {
                line.push_str(&format!("；原因: {clean}"));
            }
        }
        if let (Some(p), Some(l)) = (outcome.prompt_tokens, outcome.limit_context) {
            line.push_str(&format!("（当前约 {p} / 上限 {l} tokens）"));
        }
        let line = one_line(&line);
        view.transcript.push_error(&line);
        view.error_banner = Some(line);
        return;
    }

    let mentions_failure = outcome.reason == "failed"
        || ((outcome.reason.is_empty() || outcome.reason == "failed")
            && (outcome.error_code.is_some() || outcome.details_category.is_some()));
    if mentions_failure {
        let mut line = match outcome.error_code.as_deref() {
            Some(code) if !code.is_empty() => format!("回合失败（{code}）"),
            _ => "回合失败（failed）".to_string(),
        };
        if let Some(detail) = outcome.details_message.as_deref() {
            let clean = truncate_chars(&one_line(detail), 200);
            if !clean.is_empty() {
                line.push_str(&format!("：{clean}"));
            }
        }
        let line = one_line(&line);
        view.transcript.push_error(&line);
        view.error_banner = Some(line);
        return;
    }

    if outcome.reason == "interrupted" {
        if !view.transcript.try_mark_interrupted() {
            view.transcript
                .push_error("回合被中断（interrupted）");
        }
        return;
    }

    // completed / no reason / ordinary idle: `close_turn` already ran; no noise.
}

/// Event id used to dedupe terminal-bearing frames of the same turn
/// (`session.terminal` / `session.status{terminal}` vs compat/legacy `session.idle`).
fn terminal_frame_id(v: &Value, data: &Value) -> Option<String> {
    first_str(v, &["event_id", "eventId", "id"])
        .or_else(|| first_str(data, &["event_id", "eventId", "id"]))
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
}

/// True when a frame authoritatively ends the current turn. Part-level
/// `session.next.*` frames are explicitly excluded (they are individual text/
/// reasoning parts, not the turn).
fn is_turn_terminal(tl: &str, data: &Value) -> bool {
    if tl.contains("next.") {
        return false;
    }
    if tl.contains("session.terminal") || tl.contains("session.idle") {
        return true;
    }
    if let Some(state) = first_str(data, &["state"]) {
        if state.eq_ignore_ascii_case("terminal") {
            return true;
        }
    }
    if tl.contains("status") || tl.contains("idle") || tl.contains("done") || tl.contains("complete")
    {
        let raw = first_str(data, &["status", "state", "type"]).unwrap_or_else(|| tl.to_string());
        let s = raw.to_ascii_lowercase();
        if s.contains("idle") || s.contains("done") || s.contains("complete") || s.contains("terminal")
        {
            return true;
        }
    }
    false
}

/// Grapheme-safe fallback label for a child with no explicit title/hint: keep at
/// most 12 visible units without splitting ZWJ / VS16 / combining / emoji
/// modifier / keycap / flag clusters.
fn child_fallback_label(child: &str) -> String {
    use unicode_segmentation::UnicodeSegmentation;
    child.graphemes(true).take(12).collect()
}

/// One-line child-completion summary in the parent, deduped per child.
fn surface_child_done(view: &mut ViewState, child: &str) {
    surface_child_done_with(view, child, None);
}

/// Like [`surface_child_done`] but prefers an explicit label (e.g. the `task`
/// text carried by a `subagent-finish` frame) over the indexed session title.
fn surface_child_done_with(view: &mut ViewState, child: &str, label_hint: Option<&str>) {
    if !view.seen_child_done.insert(child.to_string()) {
        return; // already surfaced (session-terminal and subagent-finish both fire)
    }
    let label = label_hint
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
        .or_else(|| {
            view.sessions
                .get(child)
                .map(|(_, l, _)| l.trim().to_string())
                .filter(|s| !s.is_empty())
        })
        .unwrap_or_else(|| child_fallback_label(child));
    view.transcript
        .push_text(&format!("[子代理] {label} 完成"));
}

/// True when `node` is `ancestor` itself or reachable from it by walking the
/// indexed `parent` chain (i.e. `node` is inside the ancestor's subtree).
/// Cycle-safe (visited set) and depth-capped so a malformed parent graph can
/// never loop. Unknown nodes are simply not descendants.
fn is_descendant_of(
    node: &str,
    ancestor: &str,
    sessions: &std::collections::BTreeMap<String, (Option<String>, String, Option<String>)>,
) -> bool {
    if node.is_empty() || ancestor.is_empty() {
        return false;
    }
    let mut cur = node.to_string();
    let mut visited: std::collections::HashSet<String> = std::collections::HashSet::new();
    let mut steps = 0usize;
    loop {
        if cur == ancestor {
            return true;
        }
        if !visited.insert(cur.clone()) {
            return false;
        }
        steps += 1;
        if steps > 64 {
            return false;
        }
        match sessions.get(&cur).and_then(|(p, _, _)| p.clone()) {
            Some(p) if !p.is_empty() && p != cur => cur = p,
            _ => return false,
        }
    }
}

/// Handle a top-level `subagent-start` / `subagent-finish` frame. These carry
/// `childSessionId` / `parentSessionId` (no `sessionID`), so they are invisible
/// to `frame_session_id`. Only frames inside the selected session's subtree are
/// surfaced (and refresh liveness); everything else is dropped so an unrelated
/// delegation can never pollute the parent transcript.
fn handle_subagent_lifecycle(
    v: &Value,
    tl: &str,
    current: &Option<String>,
    view: &mut ViewState,
) {
    let data = v.get("data").unwrap_or(v);
    let parent = first_str(v, &["parentSessionId", "parent_session_id"])
        .or_else(|| first_str(data, &["parentSessionId", "parent_session_id"]));
    let child = first_str(v, &["childSessionId", "child_session_id"])
        .or_else(|| first_str(data, &["childSessionId", "child_session_id"]))
        .unwrap_or_default();
    let cur = match current {
        Some(c) => c.as_str(),
        None => return, // no selection: nothing to attribute the progress to
    };

    let in_subtree = parent.as_deref().map(|p| p == cur || is_descendant_of(p, cur, &view.sessions))
        == Some(true)
        || (!child.is_empty() && is_descendant_of(&child, cur, &view.sessions));
    if !in_subtree {
        return;
    }

    // Any in-subtree subagent lifecycle frame proves the run is progressing.
    view.last_event_at = Some(Instant::now());

    let label = first_str(v, &["task", "title", "label"])
        .or_else(|| first_str(data, &["task", "title", "label"]))
        .filter(|s| !s.trim().is_empty());

    if tl.contains("finish") {
        if !child.is_empty() {
            surface_child_done_with(view, &child, label.as_deref());
        }
    } else if !child.is_empty() {
        // A subagent was spawned inside the current subtree: give the human an
        // explicit "started" line so a long delegation is visibly in progress.
        let short = label
            .clone()
            .unwrap_or_else(|| child_fallback_label(&child));
        view.transcript
            .push_text(&format!("[子代理] {short} 启动"));
    }
}

fn frame_type(v: &Value, hint: &str) -> String {
    first_str(v, &["type", "event", "kind"])
        .or_else(|| {
            v.get("data")
                .and_then(|d| first_str(d, &["type", "event", "kind"]))
        })
        .unwrap_or_else(|| hint.to_string())
}

/// A stable per-frame identity for idempotency, tolerant of shapes. Only
/// frame-level keys are used (never message/part ids, which recur across the
/// many frames of one stream). Returns None when no stable id is present.
///
/// The bridge stamps one source-event id onto every frame derived from it.
/// derived from that event. A single durable `part.text` becomes
/// `session.next.text.started` + `.delta` + `.ended`, all carrying the same
/// `id`. Keying on `id` alone made this dedupe drop the delta and the ended
/// frame, so the assistant reply never rendered. Include the frame type.
fn frame_key(v: &Value) -> Option<String> {
    let data = v.get("data").unwrap_or(v);
    let id = first_str(v, &["id", "seq", "event_id", "eventId"])
        .or_else(|| first_str(data, &["seq", "event_id", "eventId"]));
    // `type` resolution shares `frame_type`'s shape (top-level → data.type →
    // event/kind), so a frame without a top-level `type` no longer collapses to
    // `k::{id}`.
    let ty = frame_type(v, "");
    id.map(|s| format!("k:{ty}:{s}"))
}

fn ids(data: &Value) -> (Option<String>, Option<String>) {
    let mid = first_str(data, &["messageID", "message_id", "messageId"]);
    let pid = first_str(data, &["partID", "part_id", "partId"]);
    (mid, pid)
}

/// Resolve the current text of the part a stream frame targets, mirroring the
/// resolution used by `Transcript::append_delta` / `settle_part` (anonymous
/// frames only fold into a synthetic assistant tail).
fn stream_part_context(
    view: &ViewState,
    mid: Option<&str>,
    pid: Option<&str>,
    kind: PartKind,
) -> String {
    let msg = match mid.map(str::trim).filter(|s| !s.is_empty()) {
        Some(id) => view.transcript.messages.iter().find(|m| m.id == id),
        None => match view.transcript.messages.last() {
            Some(m) if m.id.starts_with("__") && m.role == MsgRole::Assistant => Some(m),
            _ => None,
        },
    };
    let Some(m) = msg else {
        return String::new();
    };
    let part = match pid.map(str::trim).filter(|s| !s.is_empty()) {
        Some(p) => m.parts.iter().find(|x| x.id == p),
        None => m.parts.iter().rev().find(|x| x.kind == kind),
    };
    part.map(|p| p.text.clone()).unwrap_or_default()
}

/// Apply one text/reasoning stream frame to its part.
///
/// Rules (K2 residual 4.1-2, round 3 freeze):
/// - A frame carrying a `delta` field is an incremental chunk → **append**
///   unconditionally (Prokaryon sends `delta == text == chunk`, including on
///   hydrated history parts). Never guess-drop a legitimate repeated chunk.
/// - Legacy cumulative compatibility only when `text != delta`:
///   * `cur` non-empty and `text` extends/equals `cur` (`text.starts_with(cur)`)
///     → idempotent `settle_part(text)`;
///   * `cur` empty and `text.len() > delta.len()` → `settle_part(text)`;
///   * stale shorter snapshot (`cur.starts_with(text)`) → ignore;
///   * everything else → `append_delta(delta)`.
/// - A delta-less frame is a full settlement (`text` / `part.updated` /
///   `text.ended` / `message.assistant`), with the never-shrink guard.
/// - Stable `frame_key` replay dedupe is handled by `apply_event`'s
///   `recent_frame_ids` before this function; no content-based replay guessing
///   happens here (keyless replay may append twice — recorded residual).
fn apply_stream_frame(
    view: &mut ViewState,
    mid: Option<&str>,
    pid: Option<&str>,
    kind: PartKind,
    data: &Value,
) {
    let delta = first_str(data, &["delta"]);
    let text_field = first_str(data, &["text", "content"]);
    let cur = stream_part_context(view, mid, pid, kind);

    if let Some(d) = delta {
        if let Some(t) = text_field {
            if t != d {
                if !cur.is_empty() {
                    if t.starts_with(cur.as_str()) {
                        // Legacy cumulative snapshot (equal or extended): idempotent.
                        view.transcript
                            .settle_part(mid, pid, MsgRole::Assistant, kind, &t);
                        return;
                    }
                    if cur.starts_with(t.as_str()) {
                        // Stale shorter cumulative snapshot: never shrink / append.
                        return;
                    }
                } else if t.len() > d.len() {
                    // First frame carrying a longer cumulative snapshot.
                    view.transcript
                        .settle_part(mid, pid, MsgRole::Assistant, kind, &t);
                    return;
                }
            }
        }
        if d.is_empty() {
            return;
        }
        view.transcript
            .append_delta(mid, pid, MsgRole::Assistant, kind, &d);
    } else if let Some(t) = text_field {
        if cur.len() > t.len() {
            return;
        }
        view.transcript
            .settle_part(mid, pid, MsgRole::Assistant, kind, &t);
    }
}

/// The session a frame belongs to (tolerant of flat / nested shapes).
fn frame_session_id(v: &Value) -> Option<String> {
    let data = v.get("data").unwrap_or(v);
    first_str(data, &["sessionID", "session_id", "sessionId"])
        .or_else(|| {
            data.get("info")
                .and_then(|i| first_str(i, &["id", "sessionID", "session_id"]))
        })
        .or_else(|| {
            data.get("session")
                .and_then(|s| first_str(s, &["id", "sessionID", "session_id"]))
        })
        .or_else(|| first_str(v, &["sessionID", "session_id"]))
}

fn is_session_meta(tl: &str) -> bool {
    (tl.starts_with("session.") || tl.contains("session.created"))
        && !tl.contains("next.")
        && !tl.contains("text")
        && !tl.contains("delta")
        && !tl.contains("tool")
}

/// The kernel writes a hidden opener `message.user` frame (`data.compaction ==
/// true`, empty text) purely to open the synthetic run used by GUI compaction.
/// It is not a real user turn: the GUI main process does not map it and renders
/// no air bubble. This predicate matches only that hidden opener; a normal
/// `message.user` frame never carries `compaction`, so it is untouched.
fn is_hidden_compaction_opener(tl: &str, data: &Value) -> bool {
    tl.contains("message.user")
        && data
            .get("compaction")
            .and_then(|c| c.as_bool())
            .unwrap_or(false)
}

fn handle_tool(data: &Value, view: &mut ViewState) {
    // C4: a real tool frame means tool-call generation has completed — the
    // "生成工具调用 …" phase label no longer applies.
    clear_phase(view);
    let name = first_str(data, &["tool", "name", "tool_name", "toolName"]).unwrap_or_default();
    let name_label = if name.is_empty() { "tool" } else { name.as_str() };
    let state = first_str(data, &["state", "status", "phase"]);
    let call_id = first_str(data, &["callID", "call_id", "callId", "id"]);
    let output = first_str(data, &["output", "text", "result", "delta"]);
    let input = extract_tool_input(data);

    // W7M-D: aggregate tool activity. Count a call once (deduped by call id) and
    // track outcomes, so the status line can show `工具 bash×3` instead of a
    // wall of per-heartbeat rows.
    let first_seen = match call_id.as_deref().filter(|s| !s.is_empty()) {
        Some(cid) => view.tool_seen_calls.insert(format!("{name_label}:{cid}")),
        None => true,
    };
    if first_seen {
        *view.tool_counts.entry(name_label.to_string()).or_insert(0) += 1;
    }
    let st = state.as_deref().unwrap_or("").to_ascii_lowercase();
    if st.contains("fail") || st.contains("error") {
        view.tool_failed += 1;
    } else if st.contains("complet") || st.contains("done") || st.contains("success") {
        view.tool_completed += 1;
    }
    let total: usize = view.tool_counts.values().sum();
    view.tool_running = total.saturating_sub(view.tool_completed + view.tool_failed);

    let (message_id, part_id) = ids(data);
    view.transcript.upsert_tool_identified(
        message_id.as_deref(),
        part_id.as_deref(),
        call_id.as_deref(),
        &name,
        state.as_deref(),
        output.as_deref(),
        input.as_deref(),
    );
    touch_busy(view);
}

/// Capture a tool call's arguments as JSON text. The bridge's tool frame carries
/// `input` (already an object); some producers send `arguments` as a JSON
/// *string* instead — we canonicalise it when it parses, and otherwise keep the
/// raw string (never panic on malformed payloads). Returns `None` when absent.
fn extract_tool_input(data: &Value) -> Option<String> {
    if let Some(v) = data.get("input") {
        match v {
            Value::Null => {}
            Value::String(s) if s.is_empty() => {}
            Value::String(s) => return Some(s.clone()),
            other => return Some(other.to_string()),
        }
    }
    match data.get("arguments") {
        Some(Value::Null) | None => None,
        Some(Value::String(s)) if s.is_empty() => None,
        Some(Value::String(s)) => match serde_json::from_str::<Value>(s) {
            Ok(parsed) => Some(parsed.to_string()),
            Err(_) => Some(s.clone()),
        },
        Some(other) => Some(other.to_string()),
    }
}

fn update_status(tl: &str, data: &Value, view: &mut ViewState) {
    let raw = first_str(data, &["status", "state", "type"]).unwrap_or_else(|| tl.to_string());
    let s = raw.to_ascii_lowercase();
    if s.contains("idle") || s.contains("done") || s.contains("complete") || s.contains("terminal") {
        close_turn(view);
        return;
    }
    // C4: a `session.status` frame carrying `phase` is real, ongoing progress
    // (e.g. the model is generating `tool_calls`). Record the phase + its start
    // and keep the turn armed/busy so the stall fallback cannot misfire. This is
    // liveness even when the `status` token is unfamiliar.
    if data.get("phase").is_some() {
        apply_phase(data, view);
        touch_busy(view);
        view.last_event_at = Some(Instant::now());
        return;
    }
    if s.contains("busy")
        || s.contains("running")
        || s.contains("working")
        || s.contains("retry")
    {
        touch_busy(view);
    }
}

/// C4: fold a `phase` field into `ViewState.phase` / `phase_since`.
///
/// A tool-call phase (any phase token containing `tool`) becomes the visible
/// "生成工具调用 <tool>…" label, using `tools[]` (first up to 3, joined) and
/// falling back to `tool` when the array is absent. Any other explicit phase
/// means the tool-generation context is over, so the label is cleared. A frame
/// with no `phase` key leaves the current phase untouched (a plain busy/idle
/// frame must not silently wipe a live phase).
fn apply_phase(data: &Value, view: &mut ViewState) {
    let phase = first_str(data, &["phase", "phase_name", "phaseName"]).unwrap_or_default();
    if phase.to_ascii_lowercase().contains("tool") {
        let tools = parse_phase_tools(data);
        let label = if tools.is_empty() {
            "tool".to_string()
        } else {
            tools.join(", ")
        };
        // Only reset the elapsed counter on a real transition; repeated phase
        // frames of the same tool must keep the `Ns` growing.
        if view.phase.as_deref() != Some(label.as_str()) {
            view.phase_since = Some(Instant::now());
        }
        view.phase = Some(label);
    } else {
        clear_phase(view);
    }
}

/// C4: extract an ordered, deduped, ≤3 tool-name list from a phase frame.
fn parse_phase_tools(data: &Value) -> Vec<String> {
    let mut out: Vec<String> = Vec::new();
    if let Some(arr) = data.get("tools").and_then(|t| t.as_array()) {
        for it in arr {
            if let Some(s) = value_str(Some(it)) {
                let s = s.trim();
                if !s.is_empty() && !out.iter().any(|x| x == s) {
                    out.push(s.to_string());
                }
            }
            if out.len() >= 3 {
                break;
            }
        }
    } else if let Some(s) = first_str(data, &["tools", "tool"]) {
        let s = s.trim();
        if !s.is_empty() {
            out.push(s.to_string());
        }
    }
    out
}

/// C4: drop any tool-generation phase label (text/tool/terminal frames, and
/// session resets, mean the phase no longer applies).
fn clear_phase(view: &mut ViewState) {
    view.phase = None;
    view.phase_since = None;
}

/// Remove a deleted session from the read-only cluster index.
fn delete_session(v: &Value, view: &mut ViewState) {
    let data = v.get("data").unwrap_or(v);
    let info = data.get("info");
    let id = first_str(data, &["session_id", "sessionID", "id"])
        .or_else(|| info.and_then(|i| first_str(i, &["id"])))
        .or_else(|| first_str(data, &["sessionID"]));
    if let Some(id) = id {
        view.sessions.remove(&id);
        rebuild_cluster_from_view(view);
    }
}

/// Upsert one session into the read-only cluster index and rebuild the tree.
fn index_session(v: &Value, view: &mut ViewState) {
    let data = v.get("data").unwrap_or(v);
    let info = data.get("info");
    let id = first_str(data, &["session_id", "sessionID", "id"])
        .or_else(|| info.and_then(|i| first_str(i, &["id"])))
        .unwrap_or_default();
    if id.is_empty() {
        return;
    }
    let parent = first_str(data, &["parentID", "parent_id", "parentId"])
        .or_else(|| info.and_then(|i| first_str(i, &["parentID", "parent_id"])));
    let label = first_str(data, &["title", "label", "agent"])
        .or_else(|| info.and_then(|i| first_str(i, &["title", "agent"])))
        .unwrap_or_default();
    let workspace_root = extract_event_workspace_root(v, data, info).or_else(|| {
        view.sessions
            .get(&id)
            .and_then(|(_, _, ws)| ws.clone())
    });
    view.sessions.insert(id, (parent, label, workspace_root));
    rebuild_cluster_from_view(view);
}

/// Extract a non-blank `workspace_root` from a session lifecycle event,
/// checking the event payload `data`, its `info` object and their `metadata`
/// objects (tolerating a stringified metadata JSON).
fn extract_event_workspace_root(
    v: &Value,
    data: &Value,
    info: Option<&Value>,
) -> Option<String> {
    fn from_obj(obj: &Value) -> Option<String> {
        let clean = |s: String| {
            let t = s.trim().to_string();
            if t.is_empty() {
                None
            } else {
                Some(t)
            }
        };
        if let Some(s) = first_str(obj, &["workspace_root"]).and_then(clean.clone()) {
            return Some(s);
        }
        let meta = obj.get("metadata")?;
        if let Some(s) = from_obj(meta).and_then(clean.clone()) {
            return Some(s);
        }
        if let Some(raw) = meta.as_str() {
            if let Ok(parsed) = serde_json::from_str::<Value>(raw) {
                if let Some(s) = from_obj(&parsed).and_then(clean) {
                    return Some(s);
                }
            }
        }
        None
    }
    from_obj(data)
        .or_else(|| info.and_then(from_obj))
        .or_else(|| from_obj(v))
}

/// Rebuild `view.cluster` from the accumulated session index (read-only),
/// strictly filtered to entries whose recorded workspace matches
/// `workspace_root` (missing / blank / other-repo rows are excluded).
pub fn rebuild_cluster(view: &mut ViewState, workspace_root: &str) {
    let refs: Vec<crate::ui::cluster_tree::SessionRef> = view
        .sessions
        .iter()
        .filter(|(_, (_, _, ws))| {
            crate::workspace::workspace_matches(workspace_root, ws.as_deref())
        })
        .map(|(id, (parent, label, _))| (id.clone(), parent.clone(), label.clone()))
        .collect();
    view.cluster = ClusterTree::build(&refs);
}

/// Rebuild using the view's own active workspace root (event-driven path).
fn rebuild_cluster_from_view(view: &mut ViewState) {
    let workspace_root = view.workspace_root.clone();
    rebuild_cluster(view, &workspace_root);
}

/// Handle a legacy `question.*` frame: set or clear the pending decision. This
/// is NOT a permission reply — tool permission semantics do not exist in the
/// product route. A governance question_card goes through [`apply_u6_signal`].
fn update_pending(v: &Value, tl: &str, view: &mut ViewState) {
    let resolved = tl.contains("replied")
        || tl.contains("resolved")
        || tl.contains("answered")
        || tl.contains("cancel");
    if resolved {
        view.pending = None;
        return;
    }
    let data = v.get("data").unwrap_or(v);
    let session_id = first_str(data, &["sessionID", "session_id"]).unwrap_or_default();
    let request_id = first_str(
        data,
        &["requestID", "request_id", "questionID", "questionId", "id"],
    )
    .unwrap_or_default();
    if session_id.is_empty() || request_id.is_empty() {
        return;
    }
    let title = first_str(data, &["title", "description", "prompt", "question", "text"])
        .unwrap_or_else(|| tl.to_string());
    view.pending = Some(PendingDecision {
        session_id,
        request_id,
        source: "kernel_question".to_string(),
        submission_id: String::new(),
        question_id: String::new(),
        title,
        options: Vec::new(),
    });
}

/// Parse a `u6_signal.v2.published` frame (envelope `{type,id,data}` where `data`
/// is a U6 `UiSignal`) into a [`PendingDecision`].
///
/// Field provenance (`u0_governance_consumer._publish_question_card_signal` +
/// `u6_human_signal_gateway.UiSignal/Ec7Question`):
/// - `data.signal_type`              → must be `question_card`
/// - `data.payload.source`           → `governance_submission` (the only producer)
/// - `data.payload.question.submission_id` → reply path key
/// - `data.payload.question.question_id`   → `u6.resolve` wakeup key
/// - `data.payload.question.context_summary` (fallback `title`/`question`) → heading
/// - `data.payload.question.options[].label` → choice labels
/// - `data.session_id`               → owning session
///
/// Non-governance signals (permission_ask source, notification, awaiting_human)
/// are dropped with an observable debug line — they are not product decisions.
fn apply_u6_signal(v: &Value, view: &mut ViewState) {
    let data = v.get("data").unwrap_or(v);
    let signal_type = first_str(data, &["signal_type", "signalType"]).unwrap_or_default();
    if signal_type != "question_card" {
        eprintln!("[eureka-tui][debug] u6 signal type={signal_type} not rendered (only question_card)");
        return;
    }
    let payload = match data.get("payload") {
        Some(p) if p.is_object() => p,
        _ => {
            eprintln!("[eureka-tui][debug] u6 question_card missing payload; dropped");
            return;
        }
    };
    let source = first_str(payload, &["source"]).unwrap_or_default();
    if source != "governance_submission" {
        eprintln!(
            "[eureka-tui][debug] u6 question_card source={source} dropped (only governance_submission)"
        );
        return;
    }
    let question = match payload.get("question") {
        Some(q) if q.is_object() => q,
        _ => {
            eprintln!("[eureka-tui][debug] u6 governance question_card missing question; dropped");
            return;
        }
    };
    let submission_id =
        first_str(question, &["submission_id", "submissionId"]).unwrap_or_default();
    if submission_id.is_empty() {
        eprintln!(
            "[eureka-tui][debug] u6 governance question_card missing submission_id; dropped"
        );
        return;
    }
    let question_id = first_str(question, &["question_id", "questionId"]).unwrap_or_default();
    let title = first_str(
        question,
        &["context_summary", "contextSummary", "title", "question", "description"],
    )
    .unwrap_or_default();
    let session_id = first_str(data, &["session_id", "sessionID"])
        .or_else(|| first_str(question, &["session_id", "sessionID"]))
        .unwrap_or_default();
    let options = parse_options(question.get("options"));

    view.pending = Some(PendingDecision {
        session_id,
        request_id: String::new(),
        source: "governance_question".to_string(),
        submission_id,
        question_id,
        title,
        options,
    });
}

/// Extract human-readable option labels from an `Ec7Question.options` array. Each
/// entry is normally `{label, impact, risk}`; a bare string is tolerated.
fn parse_options(v: Option<&Value>) -> Vec<String> {
    let arr = match v.and_then(|x| x.as_array()) {
        Some(a) => a,
        None => return Vec::new(),
    };
    let mut out = Vec::new();
    for item in arr {
        if let Some(s) = item.as_str() {
            if !s.is_empty() {
                out.push(s.to_string());
            }
            continue;
        }
        if let Some(label) = first_str(item, &["label", "text", "title"]) {
            out.push(label);
        }
    }
    out
}

/// Parse a single frame (JSON string) into a display-agnostic AdaptedEvent.
/// Tolerant by design: missing fields and version differences degrade gracefully
/// (`serde_json::Value` lookups, no strict struct decoding). Only malformed JSON
/// is rejected.
pub fn adapt_frame(json: &str) -> Result<AdaptedEvent, String> {
    let v: Value = serde_json::from_str(json).map_err(|e| format!("invalid json: {e}"))?;
    Ok(adapt_value(&v, ""))
}

fn adapt_value(v: &Value, event_hint: &str) -> AdaptedEvent {
    let ty = first_str(v, &["type", "event", "kind"])
        .or_else(|| v.get("data").and_then(|d| first_str(d, &["type", "event", "kind"])))
        .unwrap_or_else(|| event_hint.to_string());

    let data = v.get("data").unwrap_or(v);

    // (b) TX4-style terminal projection, or a `session.terminal` envelope.
    let looks_terminal = ty.contains("terminal")
        || (v.get("transaction_id").is_some() && v.get("state").is_some())
        || (data.get("transaction_id").is_some() && data.get("state").is_some());
    if looks_terminal {
        return AdaptedEvent { kind: "terminal".to_string(), text: render_terminal(data) };
    }

    // (a) V2 / G07 delta text, or a plain text/message part.
    let text_val = first_str(data, &["text", "delta", "content"])
        .or_else(|| first_str(v, &["text", "delta", "content"]))
        .unwrap_or_default();

    let kind = normalize_kind(&ty, data);
    let text = match kind.as_str() {
        "delta" | "text" => text_val,
        "thinking" => format_thinking(&text_val),
        "tool" => render_tool(data),
        _ => {
            if !text_val.is_empty() {
                text_val
            } else {
                let msg = first_str(data, &["message", "msg", "summary"]).unwrap_or_default();
                if !msg.is_empty() {
                    msg
                } else if ty.is_empty() {
                    "[event]".to_string()
                } else {
                    format!("[{ty}]")
                }
            }
        }
    };
    AdaptedEvent { kind, text }
}

fn normalize_kind(ty: &str, data: &Value) -> String {
    let t = ty.to_ascii_lowercase();
    if t.contains("delta") || data.get("delta").is_some() {
        return "delta".to_string();
    }
    if t.contains("tool") || data.get("tool").is_some() || data.get("tool_name").is_some() {
        return "tool".to_string();
    }
    if t.contains("thinking") || t.contains("reasoning") {
        return "thinking".to_string();
    }
    if t.contains("text") || t.contains("message") {
        return "text".to_string();
    }
    if ty.is_empty() {
        "unknown".to_string()
    } else {
        ty.to_string()
    }
}

fn render_terminal(obj: &Value) -> String {
    let mut parts: Vec<String> = vec!["[terminal]".to_string()];
    for key in ["state", "reason", "cause", "error_code"] {
        if let Some(s) = value_str(obj.get(key)) {
            if !s.is_empty() {
                parts.push(format!("{key}={s}"));
            }
        }
    }
    if let Some(txn) = value_str(obj.get("transaction_id")) {
        if !txn.is_empty() {
            parts.push(format!("txn={txn}"));
        }
    }
    parts.join(" ")
}

fn render_tool(data: &Value) -> String {
    let name = value_str(data.get("tool"))
        .or_else(|| value_str(data.get("name")))
        .or_else(|| value_str(data.get("tool_name")))
        .unwrap_or_else(|| "tool".to_string());
    let state = value_str(data.get("state"))
        .or_else(|| value_str(data.get("status")))
        .or_else(|| value_str(data.get("phase")))
        .unwrap_or_default();
    if state.is_empty() {
        format!("[tool] {name}")
    } else {
        format!("[tool] {name} {state}")
    }
}

fn format_thinking(text: &str) -> String {
    if text.is_empty() {
        "[thinking]".to_string()
    } else {
        format!("[thinking] {text}")
    }
}

fn first_str(obj: &Value, keys: &[&str]) -> Option<String> {
    for key in keys {
        if let Some(s) = value_str(obj.get(key)) {
            if !s.is_empty() {
                return Some(s);
            }
        }
    }
    None
}

fn value_str(v: Option<&Value>) -> Option<String> {
    match v {
        Some(Value::String(s)) => Some(s.clone()),
        Some(Value::Number(n)) => Some(n.to_string()),
        Some(Value::Bool(b)) => Some(b.to_string()),
        _ => None,
    }
}

/// Extract a positive context numerator from a live frame payload. Covers the
/// new-core durable shape (`data.tokens.input`, from `session.next.step.ended`),
/// the raw assistant usage shape (`data.usage.prompt_tokens`), and the legacy
/// nested projection (`data.info.tokens.input`). `None` = absent/invalid; never
/// fabricated.
fn extract_live_prompt_tokens(data: &Value) -> Option<u64> {
    let candidates: [Option<&Value>; 4] = [
        data.get("tokens").and_then(|t| t.get("input")),
        data.get("usage").and_then(|u| u.get("prompt_tokens")),
        data.get("info")
            .and_then(|i| i.get("tokens"))
            .and_then(|t| t.get("input")),
        data.get("data")
            .and_then(|d| d.get("usage"))
            .and_then(|u| u.get("prompt_tokens")),
    ];
    for c in candidates {
        if let Some(v) = c {
            if let Some(n) = v.as_u64().filter(|n| *n > 0) {
                return Some(n);
            }
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::bridge::client::RawEvent;

    // (a) V2 durable delta envelope.
    const V2_DELTA: &str = r#"{"id":"evt_1","type":"part.text.delta","data":{"message_id":"m1","part_id":"p1","text":"你好","index":0},"durable":true}"#;
    // G07-style delta that carries `delta` instead of `text` (version tolerance).
    const G07_DELTA: &str = r#"{"type":"G07","data":{"delta":"world"}}"#;
    // Tool event.
    const TOOL_EVENT: &str =
        r#"{"id":"evt_2","type":"tool.call","data":{"tool":"bash","state":"running","call_id":"c1","input":{"command":"ls"}}}"#;
    // (b) TX4 14-field terminal-transaction projection (exactly 14 keys).
    const TX4_TERMINAL: &str = r#"{
        "transaction_id":"txn_01",
        "session_id":"ses_01",
        "state":"confirmed",
        "cause":"user_cancel",
        "terminal_event_id":"te_01",
        "terminal_id":"term_01",
        "accepted_at":"2026-11-26T00:00:00Z",
        "terminal_at":"2026-11-26T00:00:01Z",
        "committed_at":"2026-11-26T00:00:02Z",
        "confirmed_at":"2026-11-26T00:00:03Z",
        "finished_at":"2026-11-26T00:00:04Z",
        "fast_path":false,
        "attempts":1,
        "last_error":null
    }"#;

    // Red-first hook: with P11_RED=1 the delta judge asserts a wrong value and
    // must fail (real AssertionError-equivalent), proving the judge is non-tautological.
    fn counterfactual() -> bool {
        std::env::var("P11_RED").map(|v| v == "1").unwrap_or(false)
    }

    #[test]
    fn v2_delta_frame_yields_assistant_text() {
        let a = adapt_frame(V2_DELTA).expect("valid frame");
        assert_eq!(a.kind, "delta");
        let expected = if counterfactual() { "__WRONG_TEXT__" } else { "你好" };
        assert_eq!(a.text, expected);

        let mut view = ViewState::default();
        apply_event(
            RawEvent { event: "part.text.delta".into(), data: V2_DELTA.into() },
            &mut view,
        );
        assert_eq!(view.transcript.messages.len(), 1);
        assert_eq!(view.transcript.messages[0].parts[0].text, "你好");
        assert_eq!(view.transcript.logical_rows(), vec!["你好".to_string()]);
    }

    #[test]
    fn two_deltas_same_part_grow_one_block() {
        let mut view = ViewState::default();
        // Real delta frames carry the cumulative `text` so far.
        let f1 = r#"{"type":"session.next.text.delta","data":{"message_id":"m1","part_id":"p1","delta":"你","text":"你"}}"#;
        let f2 = r#"{"type":"session.next.text.delta","data":{"message_id":"m1","part_id":"p1","delta":"好","text":"你好"}}"#;
        apply_event(RawEvent { event: String::new(), data: f1.into() }, &mut view);
        apply_event(RawEvent { event: String::new(), data: f2.into() }, &mut view);
        // RED: two separate blocks/lines would be the old (wrong) behaviour.
        if std::env::var("F42_STREAM_RED").map(|v| v == "1").unwrap_or(false) {
            assert_eq!(
                view.transcript.logical_rows().len(),
                2,
                "RED armed: each delta must NOT start a new line (counterfactual fails)"
            );
        } else {
            assert_eq!(view.transcript.messages.len(), 1);
            assert_eq!(view.transcript.messages[0].parts.len(), 1);
            assert_eq!(view.transcript.logical_rows(), vec!["你好".to_string()]);
        }
    }

    #[test]
    fn delta_only_frames_append() {
        let mut view = ViewState::default();
        let f1 = r#"{"type":"session.next.text.delta","data":{"message_id":"m1","part_id":"p1","delta":"你"}}"#;
        let f2 = r#"{"type":"session.next.text.delta","data":{"message_id":"m1","part_id":"p1","delta":"好"}}"#;
        apply_event(RawEvent { event: String::new(), data: f1.into() }, &mut view);
        apply_event(RawEvent { event: String::new(), data: f2.into() }, &mut view);
        assert_eq!(view.transcript.logical_rows(), vec!["你好".to_string()]);
    }

    #[test]
    fn real_frame_set_renders_reply_once() {
        // The exact frame shapes a real deepseek-flash turn emits (see
        // phase1/_LIVE/evidence/b1_bridge_stream.json): message.assistant full
        // text, part.text, text.started, text.delta (cumulative), text.ended.
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".to_string());
        let frames = [
            r#"{"type":"message.assistant","data":{"message_id":"m1","role":"assistant","text":"OK42","sessionID":"ses_x"}}"#,
            r#"{"type":"part.text","data":{"message_id":"m1","part_id":"prt1","text":"OK42","type":"text","sessionID":"ses_x"}}"#,
            r#"{"type":"session.next.text.started","data":{"sessionID":"ses_x","partID":"prt1","messageID":"m1"}}"#,
            // Round 3 frozen contract: a Prokaryon chunk carries delta == text ==
            // chunk and MUST append (no content-guess dedupe). This legacy
            // cumulative shape keeps delta (chunk "2") != text (full "OK42"),
            // so it settles idempotently against the already-rendered text.
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","delta":"2","text":"OK42","partID":"prt1","messageID":"m1"}}"#,
            r#"{"type":"session.next.text.ended","data":{"sessionID":"ses_x","partID":"prt1","text":"OK42","messageID":"m1"}}"#,
        ];
        for f in frames {
            apply_event(RawEvent { event: String::new(), data: f.into() }, &mut view);
        }
        let rows = view.transcript.logical_rows();
        let count: usize = rows.iter().map(|r| r.matches("OK42").count()).sum();
        if std::env::var("F42_DUP_RED").map(|v| v == "1").unwrap_or(false) {
            assert_eq!(count, 2, "RED armed: expected the duplicate render (counterfactual fails)");
        } else {
            assert_eq!(count, 1, "reply must render exactly once, rows={rows:?}");
        }
    }

    #[test]
    fn transport_diagnostics_are_dropped() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_y".to_string());
        apply_event(
            RawEvent { event: String::new(), data: r#"{"type":"server.connected","data":{}}"#.into() },
            &mut view,
        );
        apply_event(
            RawEvent { event: String::new(), data: r#"{"type":"hsg_signal.pushed","data":{"session_id":"ses_y","boundary":"session_start"}}"#.into() },
            &mut view,
        );
        assert!(
            view.transcript.is_empty(),
            "transport diagnostics must not pollute the transcript, rows={:?}",
            view.transcript.logical_rows()
        );
    }

    #[test]
    fn part_settlement_replaces_accumulated_text() {
        let mut view = ViewState::default();
        let d = r#"{"type":"part.text.delta","data":{"message_id":"m1","part_id":"p1","text":"你"}}"#;
        let s = r#"{"type":"part.updated","data":{"message_id":"m1","part_id":"p1","text":"你好！"}}"#;
        apply_event(RawEvent { event: String::new(), data: d.into() }, &mut view);
        apply_event(RawEvent { event: String::new(), data: s.into() }, &mut view);
        assert_eq!(view.transcript.messages[0].parts.len(), 1);
        assert_eq!(view.transcript.messages[0].parts[0].text, "你好！");
    }

    #[test]
    fn g07_delta_accepts_delta_field() {
        let a = adapt_frame(G07_DELTA).expect("valid frame");
        assert_eq!(a.kind, "delta");
        assert_eq!(a.text, "world");
    }

    #[test]
    fn tool_event_renders_prefixed_text() {
        let a = adapt_frame(TOOL_EVENT).expect("valid frame");
        assert_eq!(a.kind, "tool");
        assert_eq!(a.text, "[tool] bash running");

        let mut view = ViewState::default();
        apply_event(RawEvent { event: String::new(), data: TOOL_EVENT.into() }, &mut view);
        let rows = view.transcript.logical_rows();
        assert_eq!(rows.len(), 1);
        assert!(rows[0].starts_with("[tool] bash"));
    }

    // ---- W4: tool input capture from live frames -------------------------

    #[test]
    fn tool_frame_input_captured_into_model() {
        let frame = r#"{"id":"e1","type":"tool.call","data":{"tool":"grep","state":"running","call_id":"c9","input":{"pattern":"foo","path":"src"}}}"#;
        let mut view = ViewState::default();
        apply_event(RawEvent { event: String::new(), data: frame.into() }, &mut view);
        let part = &view.transcript.messages[0].parts[0];
        let inp = part
            .tool_input
            .as_deref()
            .expect("tool_input must be captured from the frame");
        assert!(inp.contains("foo"), "input={inp}");
        assert!(inp.contains("src"), "input={inp}");
    }

    #[test]
    fn arguments_string_parsed_or_preserved_without_panic() {
        // Valid JSON-string `arguments` -> canonicalised to JSON text.
        let ok = r#"{"type":"tool.call","data":{"tool":"glob","state":"running","call_id":"g1","arguments":"{\"pattern\":\"*.rs\"}"}}"#;
        let mut view = ViewState::default();
        apply_event(RawEvent { event: String::new(), data: ok.into() }, &mut view);
        let inp = view.transcript.messages[0].parts[0]
            .tool_input
            .clone()
            .expect("arguments must be captured");
        assert!(inp.contains("*.rs"), "canonicalised input={inp}");

        // Malformed `arguments` string -> kept raw, no panic on capture/render.
        let bad = r#"{"type":"tool.call","data":{"tool":"glob","state":"running","call_id":"g2","arguments":"not json {{{"}}"#;
        let mut view2 = ViewState::default();
        apply_event(RawEvent { event: String::new(), data: bad.into() }, &mut view2);
        let inp2 = view2.transcript.messages[0].parts[0]
            .tool_input
            .clone()
            .expect("malformed arguments must still be captured raw");
        assert_eq!(inp2, "not json {{{");
        let _ = view2.transcript.logical_rows();
        let _ = view2.transcript.styled_logical_lines(&crate::ui::theme::Theme::Dark);
    }

    #[test]
    fn tx4_terminal_frame_renders_summary() {
        let a = adapt_frame(TX4_TERMINAL).expect("valid frame");
        assert_eq!(a.kind, "terminal");
        assert!(a.text.contains("state=confirmed"), "text={}", a.text);
        assert!(a.text.contains("cause=user_cancel"), "text={}", a.text);
        assert!(a.text.contains("txn=txn_01"), "text={}", a.text);

        let mut view = ViewState::default();
        apply_event(RawEvent { event: String::new(), data: TX4_TERMINAL.into() }, &mut view);
        assert!(view
            .transcript
            .logical_rows()
            .iter()
            .any(|r| r.contains("state=confirmed")));
    }

    #[test]
    fn session_status_toggles_busy() {
        let mut view = ViewState::default();
        let busy = r#"{"type":"session.status","data":{"status":"busy"}}"#;
        let idle = r#"{"type":"session.status","data":{"status":"idle"}}"#;
        apply_event(RawEvent { event: String::new(), data: busy.into() }, &mut view);
        assert!(view.busy);
        apply_event(RawEvent { event: String::new(), data: idle.into() }, &mut view);
        assert!(!view.busy);
    }

    // ---- C4: tool-call generation phase (red-first) ----------------------

    const PHASE_FRAME: &str = r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"busy","phase":"tool_call","tools":["write"],"phase_started_at_ms":1796000000000}}"#;

    #[test]
    fn session_status_phase_sets_phase_liveness_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        let stale = std::time::Instant::now() - std::time::Duration::from_secs(40);
        view.last_event_at = Some(stale);
        apply(&mut view, PHASE_FRAME);
        if red("C4_PHASE_PARSE_RED") {
            assert!(
                view.phase.is_none(),
                "RED: phase frame must not be parsed (counterfactual)"
            );
            return;
        }
        assert!(view.busy, "a phase frame must keep the turn armed/busy");
        assert_eq!(view.phase.as_deref(), Some("write"), "phase must carry the tool name");
        assert!(view.phase_since.is_some(), "phase_since must be set");
        let after = view.last_event_at.expect("liveness set");
        assert!(
            after > stale,
            "a phase frame is progress: it must refresh liveness (no false stall)"
        );
    }

    #[test]
    fn session_status_phase_preserves_elapsed_on_repeat_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(&mut view, PHASE_FRAME);
        let first = view.phase_since.expect("phase_since set");
        // A repeated phase frame of the same tool must not reset the counter.
        apply(&mut view, PHASE_FRAME);
        if red("C4_PHASE_REPEAT_RED") {
            // Counterfactual: a repeated same-tool phase wrongly resets the
            // elapsed counter (phase_since advances on every frame).
            assert_ne!(
                view.phase_since,
                Some(first),
                "RED: repeated phase must wrongly reset phase_since (counterfactual)"
            );
        } else {
            assert_eq!(
                view.phase_since,
                Some(first),
                "repeated same-tool phase must keep phase_since (elapsed keeps growing)"
            );
        }
    }

    #[test]
    fn parse_phase_tools_dedupes_caps_and_falls_back() {
        // Dedup + preserve order + cap at 3.
        let d: Value = serde_json::from_str(
            r#"{"phase":"tool_call","tools":["write","bash","write","edit","grep"]}"#,
        )
        .unwrap();
        assert_eq!(
            parse_phase_tools(&d),
            vec!["write".to_string(), "bash".to_string(), "edit".to_string()],
            "tools must be deduped, order-preserving, and capped at 3"
        );

        // Single `tool` string fallback when the `tools` array is absent.
        let d: Value =
            serde_json::from_str(r#"{"phase":"tool_call","tool":"read"}"#).unwrap();
        assert_eq!(parse_phase_tools(&d), vec!["read".to_string()]);

        // No tools at all -> empty (apply_phase then labels it "tool").
        let d: Value = serde_json::from_str(r#"{"phase":"tool_call"}"#).unwrap();
        assert!(parse_phase_tools(&d).is_empty());
    }

    #[test]
    fn terminal_clears_phase_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(&mut view, PHASE_FRAME);
        assert_eq!(view.phase.as_deref(), Some("write"));
        apply(
            &mut view,
            r#"{"type":"session.terminal","data":{"sessionID":"ses_x","state":"terminal","reason":"completed"}}"#,
        );
        if red("C4_TERM_PHASE_RED") {
            assert!(
                view.phase.is_some(),
                "RED: terminal must not clear phase (counterfactual)"
            );
        } else {
            assert!(!view.busy, "terminal must clear busy");
            assert!(view.phase.is_none(), "terminal must clear phase");
            assert!(view.phase_since.is_none(), "terminal must clear phase_since");
        }
    }

    #[test]
    fn text_frame_clears_phase_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(&mut view, PHASE_FRAME);
        assert_eq!(view.phase.as_deref(), Some("write"));
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","messageID":"m1","partID":"p1","delta":"可见文本","text":"可见文本"}}"#,
        );
        if red("C4_TEXT_PHASE_RED") {
            assert!(
                view.phase.is_some(),
                "RED: a text frame must not clear phase (counterfactual)"
            );
        } else {
            assert!(
                view.phase.is_none(),
                "a text frame means visible output resumed: phase must clear"
            );
            assert!(view.phase_since.is_none(), "text frame must clear phase_since");
        }
    }

    #[test]
    fn tool_frame_clears_phase_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(&mut view, PHASE_FRAME);
        assert_eq!(view.phase.as_deref(), Some("write"));
        apply(
            &mut view,
            r#"{"type":"tool.call","data":{"sessionID":"ses_x","tool":"write","state":"running","call_id":"c1"}}"#,
        );
        if red("C4_TOOL_PHASE_RED") {
            assert!(
                view.phase.is_some(),
                "RED: a tool frame must not clear phase (counterfactual)"
            );
        } else {
            assert!(
                view.phase.is_none(),
                "a real tool frame ends tool-call generation: phase must clear"
            );
        }
    }

    #[test]
    fn content_filtered_to_current_session() {
        let other = r#"{"type":"part.text.delta","data":{"sessionID":"ses_other","message_id":"m1","part_id":"p1","text":"NO"}}"#;
        let mut view = ViewState::default();
        apply_event(RawEvent { event: String::new(), data: other.into() }, &mut view);
        // RED: without filtering the unrelated session floods the transcript.
        if std::env::var("F42_FILTER_RED").map(|v| v == "1").unwrap_or(false) {
            assert!(
                !view.transcript.is_empty(),
                "RED armed: other-session content must NOT be filtered (counterfactual fails)"
            );
        } else {
            assert!(view.transcript.is_empty(), "unattributed selection must drop attributed frames");
        }
        // With a selection, mismatched session is still dropped; matching accepted.
        view.current_session = Some("ses_me".to_string());
        apply_event(
            RawEvent { event: String::new(), data: other.into() },
            &mut view,
        );
        assert!(view.transcript.is_empty(), "mismatched session must be dropped");
        let mine = r#"{"type":"part.text.delta","data":{"sessionID":"ses_me","message_id":"m1","part_id":"p1","text":"YES"}}"#;
        apply_event(RawEvent { event: String::new(), data: mine.into() }, &mut view);
        assert_eq!(view.transcript.logical_rows(), vec!["YES".to_string()]);
    }

    #[test]
    fn adapt_frame_tolerates_missing_fields() {
        // Minimal terminal frame: only the discriminant keys; no panic.
        let a = adapt_frame(r#"{"transaction_id":"txn_x","state":"pending"}"#).expect("valid");
        assert_eq!(a.kind, "terminal");
        assert!(a.text.contains("state=pending"));

        // Unknown object with no type and no text degrades to a non-empty marker.
        let b = adapt_frame(r#"{"foo":1}"#).expect("valid");
        assert!(!b.text.is_empty());
    }

    #[test]
    fn adapt_frame_rejects_invalid_json() {
        assert!(adapt_frame("not json").is_err());
    }

    #[test]
    fn drain_applies_queued_frames_and_counts() {
        let mut client = BridgeClient::new("http://127.0.0.1:8770");
        client.enqueue_for_test(RawEvent {
            event: "part.text.delta".into(),
            data: V2_DELTA.into(),
        });
        client.enqueue_for_test(RawEvent { event: String::new(), data: TOOL_EVENT.into() });
        let mut view = ViewState::default();
        let applied = drain(&mut client, &mut view);
        assert_eq!(applied, 2);
        let rows = view.transcript.logical_rows();
        assert_eq!(rows[0], "你好");
        assert!(rows[1].starts_with("[tool] bash"));
    }

    // ---- W2 stream_sync red-first hooks -----------------------------------

    fn red(flag: &str) -> bool {
        std::env::var(flag).map(|v| v == "1").unwrap_or(false)
    }

    #[test]
    fn duplicate_frame_id_is_deduplicated() {
        let mut view = ViewState::default();
        let f = r#"{"id":"dup1","type":"session.next.text.delta","data":{"message_id":"m1","part_id":"p1","delta":"DUPX"}}"#;
        apply_event(RawEvent { event: String::new(), data: f.into() }, &mut view);
        apply_event(RawEvent { event: String::new(), data: f.into() }, &mut view);
        let text = view.transcript.messages[0].parts[0].text.clone();
        if red("F42_DEDUP_RED") {
            assert_eq!(text, "DUPXDUPX", "RED: duplicate frame must append twice (counterfactual)");
        } else {
            assert_eq!(text, "DUPX", "duplicate frame id must be idempotent");
        }
    }

    #[test]
    fn unknown_part_is_not_rendered() {
        // SV-013: an unknown part kind (no text body) must not add a placeholder.
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".to_string());
        let frame = r#"{"type":"part.snapshot","data":{"sessionID":"ses_x","partID":"p9","snapshot":"noise"}}"#;
        apply_event(RawEvent { event: String::new(), data: frame.into() }, &mut view);
        if red("F42_UNKP_RED") {
            assert!(
                !view.transcript.is_empty(),
                "RED: unknown part must render a placeholder (counterfactual)"
            );
        } else {
            assert!(
                view.transcript.is_empty(),
                "unknown part must not render, rows={:?}",
                view.transcript.logical_rows()
            );
        }
    }

    #[test]
    fn stale_cumulative_does_not_shrink_part() {
        let mut view = ViewState::default();
        let long = r#"{"id":"s1","type":"session.next.text.delta","data":{"message_id":"m1","part_id":"p1","text":"ABCDEF"}}"#;
        let short = r#"{"id":"s2","type":"session.next.text.delta","data":{"message_id":"m1","part_id":"p1","text":"AB"}}"#;
        apply_event(RawEvent { event: String::new(), data: long.into() }, &mut view);
        apply_event(RawEvent { event: String::new(), data: short.into() }, &mut view);
        let text = view.transcript.messages[0].parts[0].text.clone();
        if red("F42_STALE_RED") {
            assert_eq!(text, "AB", "RED: a late shorter cumulative must shrink (counterfactual)");
        } else {
            assert_eq!(text, "ABCDEF", "out-of-order shorter snapshot must not shrink the part");
        }
    }

    #[test]
    fn post_interrupt_suppresses_old_stream() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_z".into());
        view.stream_suppressed = true;
        let late = r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_z","message_id":"m1","part_id":"p1","delta":"LATE"}}"#;
        apply_event(RawEvent { event: String::new(), data: late.into() }, &mut view);
        if red("F42_SUPPRESS_RED") {
            assert!(!view.transcript.is_empty(), "RED: post-interrupt stream must append (counterfactual)");
        } else {
            assert!(view.transcript.is_empty(), "post-interrupt content must be suppressed");
        }
        // A new user turn re-arms streaming.
        let user = r#"{"type":"message.user","data":{"sessionID":"ses_z","text":"hi"}}"#;
        apply_event(RawEvent { event: String::new(), data: user.into() }, &mut view);
        let fresh = r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_z","message_id":"m2","part_id":"p2","delta":"FRESH"}}"#;
        apply_event(RawEvent { event: String::new(), data: fresh.into() }, &mut view);
        assert!(
            view.transcript.logical_rows().iter().any(|r| r.contains("FRESH")),
            "a new turn must re-arm streaming, rows={:?}",
            view.transcript.logical_rows()
        );
    }

    #[test]
    fn message_user_adopts_real_id_instead_of_duplicating() {
        fn user_count(view: &ViewState) -> usize {
            view.transcript
                .messages
                .iter()
                .filter(|m| m.role == MsgRole::User)
                .count()
        }
        let mut view = ViewState::default();
        view.current_session = Some("ses_u".into());
        // Local echo first: a synthetic `__userN` id, no server id yet.
        view.transcript.push_user("hello");
        assert_eq!(user_count(&view), 1);
        // The server echo carries the real kernel message id: adopt it, dedupe.
        let frame = r#"{"type":"message.user","data":{"sessionID":"ses_u","message_id":"msg_real","text":"hello"}}"#;
        apply_event(
            RawEvent {
                event: String::new(),
                data: frame.into(),
            },
            &mut view,
        );
        assert_eq!(
            user_count(&view),
            1,
            "server echo must not duplicate the local turn: {:?}",
            view.transcript.messages
        );
        assert_eq!(
            view.transcript.last_user_message().map(|m| m.id.as_str()),
            Some("msg_real"),
            "the local synthetic id must be replaced by the real message id"
        );
    }

    // ---- F16: hidden compaction opener must not become a user turn --------
    //
    // GUI compaction writes a hidden opener frame into the kernel ledger:
    // `message.user` with `data.compaction == true` and empty text. It exists
    // only to open the synthetic compaction run; the GUI main process never maps
    // it (no air bubble). The TUI adapter must ignore the whole frame: it must
    // NOT reset stream suppression / turn state, and must NOT push a user line.
    // Real `message.user` frames (no `compaction`) keep their exact behaviour.

    fn user_row_count(view: &ViewState) -> usize {
        view.transcript
            .messages
            .iter()
            .filter(|m| m.role == MsgRole::User)
            .count()
    }

    #[test]
    fn compaction_hidden_opener_is_ignored_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        // Pre-arm the stream state as if a turn was mid-stream, so a reset shows.
        view.stream_suppressed = true;
        view.turn_closed = true;
        view.stalled = true;
        let rows_before = user_row_count(&view);

        let frame = r#"{"type":"message.user","data":{"sessionID":"ses_x","text":"","message_id":"msg_c","compaction":true}}"#;
        apply(&mut view, frame);

        if red("F16_COMPACTION_RED") {
            // Counterfactual (old code): the hidden opener was treated as a new
            // user turn — it re-armed streaming and re-opened the turn.
            assert!(!view.stream_suppressed, "RED: old code reset stream_suppressed");
            assert!(!view.turn_closed, "RED: old code re-opened the turn");
        } else {
            assert_eq!(
                user_row_count(&view),
                rows_before,
                "hidden compaction opener must not push a user row, rows={:?}",
                view.transcript.logical_rows()
            );
            assert!(
                view.stream_suppressed,
                "hidden compaction opener must not re-arm a suppressed stream"
            );
            assert!(
                view.turn_closed,
                "hidden compaction opener must not re-open the turn"
            );
            assert!(
                view.stalled,
                "hidden compaction opener must not clear the stall flag"
            );
        }
    }

    #[test]
    fn real_user_frame_still_pushes_row() {
        // Regression: an ordinary `message.user` frame (no `compaction`) still
        // becomes a user turn — the filter matches only the hidden opener.
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        view.turn_closed = true; // a real new turn must re-open it
        let rows_before = user_row_count(&view);

        let frame = r#"{"type":"message.user","data":{"sessionID":"ses_x","text":"hello"}}"#;
        apply(&mut view, frame);

        assert_eq!(
            user_row_count(&view),
            rows_before + 1,
            "a real user frame must push a user row"
        );
        assert!(
            view.transcript
                .last_user_message()
                .map(|m| m.parts.iter().any(|p| p.text == "hello"))
                .unwrap_or(false),
            "the pushed row must carry the frame text: {:?}",
            view.transcript.logical_rows()
        );
        assert!(!view.turn_closed, "a real user turn must re-open the turn");
        assert!(
            !view.stream_suppressed,
            "a real user turn must re-arm streaming"
        );
    }

    // ---- 7B-1: history merge (red-first hooks) -----------------------------

    fn hp(mid: &str, pid: &str, role: &str, kind: &str, text: &str) -> HistoryPart {
        HistoryPart {
            message_id: mid.into(),
            part_id: pid.into(),
            call_id: None,
            role: role.into(),
            kind: kind.into(),
            text: text.into(),
            tool_name: None,
            tool_state: None,
            tool_input: None,
            prompt_input_tokens: None,
        }
    }

    #[test]
    fn merge_history_dedupes_by_key_history_first() {
        let mut view = ViewState::default();
        // Live already rendered part m1/p1 (short) plus a live-only m1/p9.
        view.transcript.append_delta(
            Some("m1"),
            Some("p1"),
            MsgRole::Assistant,
            PartKind::Assistant,
            "hel",
        );
        view.transcript.append_delta(
            Some("m1"),
            Some("p9"),
            MsgRole::Assistant,
            PartKind::Assistant,
            "LIVEONLY",
        );
        let parts = vec![
            hp("m0", "p0", "user", "text", "hi"),
            hp("m1", "p1", "assistant", "text", "hello"),
        ];
        let merged = merge_history(&parts, &mut view);
        let rows = view.transcript.logical_rows();
        if red("F42_HIST_MERGE_RED") {
            // Counterfactual: p1 duplicated -> "hel" and "hello" both present.
            let hello_rows = rows.iter().filter(|r| r.contains("hello")).count();
            assert_eq!(hello_rows, 2, "RED: duplicate key must render twice, rows={rows:?}");
            return;
        }
        assert_eq!(merged, 2);
        // History first (user), then the settled history text (overwrites "hel").
        assert_eq!(rows[0], "\u{203a} hi");
        assert_eq!(rows[1], "hello");
        assert!(rows.iter().any(|r| r.contains("LIVEONLY")), "live-only kept: {rows:?}");
        // Same key appears exactly once (history replaced the live partial).
        assert_eq!(rows.iter().filter(|r| r.contains("hello")).count(), 1);
        assert!(!rows.iter().any(|r| r == "hel"), "history must settle the live partial");
        // History stays in front of the live-only part.
        let hist_pos = rows.iter().position(|r| r == "hello").unwrap();
        let live_pos = rows.iter().position(|r| r.contains("LIVEONLY")).unwrap();
        assert!(hist_pos < live_pos, "history must precede live-only parts: {rows:?}");
    }

    #[test]
    fn empty_history_does_not_clear_existing_timeline() {
        let mut view = ViewState::default();
        view.transcript.push_text("keep me");
        let merged = merge_history(&[], &mut view);
        if red("F42_HIST_EMPTY_RED") {
            assert!(view.transcript.is_empty(), "RED: empty history must wipe timeline (counterfactual)");
            return;
        }
        assert_eq!(merged, 0);
        assert!(
            view.transcript.logical_rows().iter().any(|r| r.contains("keep me")),
            "empty history fetch must not clear the existing timeline, rows={:?}",
            view.transcript.logical_rows()
        );
    }

    #[test]
    fn history_rehydrates_tool_part_fields() {
        let mut view = ViewState::default();
        let parts = vec![HistoryPart {
            message_id: "m2".into(),
            part_id: "p4".into(),
            call_id: None,
            role: "assistant".into(),
            kind: "tool".into(),
            text: "ok".into(),
            tool_name: Some("bash".into()),
            tool_state: Some("completed".into()),
            tool_input: None,
            prompt_input_tokens: None,
        }];
        merge_history(&parts, &mut view);
        let rows = view.transcript.logical_rows();
        assert_eq!(rows[0], "[tool] bash completed");
        assert_eq!(rows[1], "  ok");
    }

    // ---- TUI 旧内容闪入新对话：IMMUNE diagnostic (2026-12-09) --------------
    //
    // Reported symptom (isomorphic with the GUI defect): after a restart, when
    // the human re-enters a new task in an old session, a chunk of the *previous*
    // conversation is rendered *inside* the new conversation and flashes.
    //
    // The GUI root cause is a separate pipeline: turn-fragment coalescing
    // (`turnCoalesce`) + a pagination reset on every `messages` change
    // (`paginateMessages(messages, 0, groupLimit)`) + periodic kernel-snapshot
    // / dirty reconcile (see `20261209_模块8_UI流闪上下滚修复.md` §1.4 and
    // `20261209_模块8_最终回复漏吐反式对账修复.md`).
    //
    // The TUI has none of those: one append-only, id-indexed `Transcript`
    // rendered in insertion order; history is folded with `merge_history`
    // (history strictly before live + `(message_id,part_id)` dedupe); live SSE
    // frames are session-scoped and keyed. The two tests below pin the two
    // load-bearing invariants and can red-first (`TUI_OLDHIST_RED=1`).
    fn oldhist_red() -> bool {
        std::env::var("TUI_OLDHIST_RED").map(|v| v == "1").unwrap_or(false)
    }

    #[test]
    fn slow_initial_history_prepends_before_live_new_turn_keeps_order() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        // The human re-enters a new task while the async Initial history fetch is
        // still in flight; the live new turn renders first (empty transcript).
        view.transcript.push_user("新任务");
        view.transcript.append_delta(
            Some("m_new"),
            Some("p_new"),
            MsgRole::Assistant,
            PartKind::Assistant,
            "新回复",
        );
        // The slow Initial page now arrives: it is the OLD conversation only.
        let old = vec![
            hp("m_old1", "p_old1", "user", "text", "旧问题"),
            hp("m_old2", "p_old2", "assistant", "text", "旧回答"),
        ];
        merge_history(&old, &mut view);
        let rows = view.transcript.logical_rows();
        let pos = |needle: &str| rows.iter().position(|r| r.contains(needle));

        if oldhist_red() {
            // Counterfactual: the late history leaks INTO the new turn (old answer
            // lands after the new user line). Under the real ordered merge this is
            // false, so the RED run fails — proving the judge is non-tautological.
            assert!(
                pos("旧回答").unwrap() > pos("新任务").unwrap(),
                "RED: late history must leak into the new turn (counterfactual), rows={rows:?}"
            );
            return;
        }

        // Chronological: old history strictly precedes the live new turn.
        assert!(pos("旧问题").unwrap() < pos("旧回答").unwrap(), "rows={rows:?}");
        assert!(pos("旧回答").unwrap() < pos("新任务").unwrap(), "rows={rows:?}");
        assert!(pos("新任务").unwrap() < pos("新回复").unwrap(), "rows={rows:?}");
        // Neither side is duplicated when the late page is merged.
        assert_eq!(rows.iter().filter(|r| r.contains("旧回答")).count(), 1, "rows={rows:?}");
        assert_eq!(rows.iter().filter(|r| r.contains("新回复")).count(), 1, "rows={rows:?}");
    }

    #[test]
    fn late_old_frame_after_new_turn_settles_in_place_not_into_new_turn() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        // Old conversation already restored via history.
        let old = vec![
            hp("m_old1", "p_old1", "user", "text", "旧问题"),
            hp("m_old2", "p_old2", "assistant", "text", "旧回答片段"),
        ];
        merge_history(&old, &mut view);
        // New task starts streaming.
        view.transcript.push_user("新任务");
        view.transcript.append_delta(
            Some("m_new"),
            Some("p_new"),
            MsgRole::Assistant,
            PartKind::Assistant,
            "新回复",
        );
        // A LATE frame for the OLD assistant turn arrives after the new turn began
        // (e.g. a delayed settle after a reconnect). It carries the old
        // message/part ids, so it must settle the OLD part in place — never append
        // into the new turn.
        let late_old = r#"{"type":"session.next.text.ended","data":{"sessionID":"ses_x","message_id":"m_old2","part_id":"p_old2","text":"旧回答片段完整"}}"#;
        apply_event(RawEvent { event: String::new(), data: late_old.into() }, &mut view);
        let rows = view.transcript.logical_rows();
        let pos = |needle: &str| rows.iter().position(|r| r.contains(needle));

        if oldhist_red() {
            assert!(
                pos("旧回答片段完整").unwrap() > pos("新任务").unwrap(),
                "RED: a late old frame must leak into the new turn (counterfactual), rows={rows:?}"
            );
            return;
        }

        assert!(pos("旧问题").unwrap() < pos("旧回答片段完整").unwrap(), "rows={rows:?}");
        assert!(pos("旧回答片段完整").unwrap() < pos("新任务").unwrap(), "rows={rows:?}");
        assert!(pos("新任务").unwrap() < pos("新回复").unwrap(), "rows={rows:?}");
        // The old partial is settled in place (one block), not duplicated.
        assert_eq!(rows.iter().filter(|r| r.contains("旧回答片段完整")).count(), 1, "rows={rows:?}");
        assert!(!rows.iter().any(|r| r == "旧回答片段"), "old partial must be settled, rows={rows:?}");
    }

    // ---- context usage: live numerator capture -----------------------------

    #[test]
    fn live_usage_frames_update_context_input() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        // New-core durable `session.next.step.ended` carries `tokens.input`.
        let step = r#"{"type":"session.next.step.ended","id":"evt_9","data":{"sessionID":"ses_x","finish":"stop","tokens":{"input":1234,"output":10}}}"#;
        apply_event(RawEvent { event: String::new(), data: step.into() }, &mut view);
        // Raw assistant usage shape (`data.usage.prompt_tokens`) overrides.
        let assistant = r#"{"type":"message.assistant","id":"evt_10","data":{"sessionID":"ses_x","usage":{"prompt_tokens":4321},"text":"ok"}}"#;
        apply_event(RawEvent { event: String::new(), data: assistant.into() }, &mut view);
        if std::env::var("F42_CTX_USAGE_RED").is_ok() {
            assert_eq!(
                view.context_input, None,
                "RED: live usage frames must be dropped (counterfactual)"
            );
            return;
        }
        assert_eq!(view.context_input, Some(4321));

        // A usage-less frame must not fabricate/overwrite.
        let mut view2 = ViewState::default();
        view2.current_session = Some("ses_x".into());
        view2.context_input = Some(7);
        let plain = r#"{"type":"session.next.step.ended","id":"evt_11","data":{"sessionID":"ses_x","finish":"stop"}}"#;
        apply_event(RawEvent { event: String::new(), data: plain.into() }, &mut view2);
        assert_eq!(view2.context_input, Some(7), "missing usage must not fabricate");
    }

    // ---- f42 7D-3: governance question_card parse + permission cut ----------

    /// Envelope exactly as the bridge emits it (`u0_http_bridge._deliver`):
    /// `{type:"u6_signal.v2.published", id, data:<UiSignal>}`, where the
    /// question_card payload is `{source, question:{options, context_summary,
    /// question_id, session_id, submission_id}}`.
    const U6_QUESTION_CARD: &str = r#"{
        "type":"u6_signal.v2.published",
        "id":"sig_1",
        "data":{
            "signal_id":"sig_1","signal_type":"question_card","level":"L3",
            "session_id":"ses_x","parent_session_id":null,
            "payload":{
                "source":"governance_submission",
                "question":{
                    "options":[
                        {"label":"受理契约变更","impact":"改 public/","risk":"高"},
                        {"label":"暂缓","impact":"不改","risk":"低"}
                    ],
                    "context_summary":"是否受理该契约上交？",
                    "deadline_if_any":null,
                    "question_id":"q_1",
                    "session_id":"ses_x",
                    "submission_id":"sub_1"
                }
            },
            "created_at":""
        }
    }"#;

    #[test]
    fn u6_question_card_populates_governance_pending() {
        let mut view = ViewState::default();
        apply_event(
            RawEvent { event: String::new(), data: U6_QUESTION_CARD.into() },
            &mut view,
        );
        if red("F42_QCARD_RED") {
            assert!(
                view.pending.is_none(),
                "RED armed: governance question_card must NOT populate pending (counterfactual fails)"
            );
            return;
        }
        let p = view.pending.expect("governance question_card must populate pending");
        assert_eq!(p.source, "governance_question");
        assert_eq!(p.submission_id, "sub_1");
        assert_eq!(p.question_id, "q_1");
        assert_eq!(p.title, "是否受理该契约上交？");
        assert_eq!(p.options, vec!["受理契约变更".to_string(), "暂缓".to_string()]);
        assert_eq!(p.session_id, "ses_x");
        // A question_card must not leak into the transcript as chat content.
        assert!(view.transcript.is_empty(), "question_card must not render as text");
    }

    #[test]
    fn legacy_permission_event_is_dropped_not_shown() {
        let mut view = ViewState::default();
        let frame = r#"{"type":"permission.v2.asked","data":{"sessionID":"ses_x","requestID":"per_1","title":"bash"}}"#;
        apply_event(RawEvent { event: String::new(), data: frame.into() }, &mut view);
        if red("F42_PERMDROP_RED") {
            assert!(
                view.pending.is_some(),
                "RED armed: legacy permission must populate pending (counterfactual fails)"
            );
            return;
        }
        assert!(view.pending.is_none(), "legacy permission must not create a decision UI");
        assert!(view.transcript.is_empty(), "dropped permission must not render text");
    }

    #[test]
    fn non_governance_u6_signal_is_ignored() {
        let mut view = ViewState::default();
        let frame = r#"{"type":"u6_signal.v2.published","id":"sig_2","data":{"signal_type":"notification","session_id":"ses_x","payload":{"content":"hi"}}}"#;
        apply_event(RawEvent { event: String::new(), data: frame.into() }, &mut view);
        if red("F42_U6IGN_RED") {
            assert!(view.pending.is_some(), "RED armed: notification must populate pending (counterfactual fails)");
            return;
        }
        assert!(view.pending.is_none(), "only governance question_card becomes a decision");
    }

    // ---- F702 S3-TUI: history role/kind mapping + key closure (TUI-152) -------

    #[test]
    fn history_key_is_unambiguous() {
        assert_eq!(history_key("m", "p"), "m\u{1f}p");
        assert_ne!(history_key("ab", "c"), history_key("a", "bc"));
    }

    #[test]
    fn history_role_maps_case_insensitively() {
        assert_eq!(history_role("user"), crate::ui::transcript::MsgRole::User);
        assert_eq!(history_role("USER"), crate::ui::transcript::MsgRole::User);
        assert_eq!(history_role("system"), crate::ui::transcript::MsgRole::System);
        assert_eq!(
            history_role("assistant"),
            crate::ui::transcript::MsgRole::Assistant
        );
        // Unknown roles default to Assistant (never drop content).
        assert_eq!(
            history_role("tool"),
            crate::ui::transcript::MsgRole::Assistant
        );
    }

    #[test]
    fn history_kind_maps_known_kinds_and_user_override() {
        use crate::ui::transcript::{MsgRole, PartKind};
        assert_eq!(history_kind(MsgRole::User, "assistant"), PartKind::User);
        assert_eq!(history_kind(MsgRole::Assistant, "ERROR"), PartKind::Error);
        assert_eq!(
            history_kind(MsgRole::Assistant, "thinking"),
            PartKind::Reasoning
        );
        assert_eq!(
            history_kind(MsgRole::Assistant, "reasoning"),
            PartKind::Reasoning
        );
        assert_eq!(history_kind(MsgRole::Assistant, "tool"), PartKind::Tool);
        assert_eq!(history_kind(MsgRole::Assistant, "system"), PartKind::System);
        assert_eq!(
            history_kind(MsgRole::Assistant, "whatever"),
            PartKind::Assistant
        );
    }

    #[test]
    fn red_first_history_kind_counterfactual() {
        use crate::ui::transcript::{MsgRole, PartKind};
        let got = history_kind(MsgRole::Assistant, "tool");
        if red("F42_TUI_ADAPTER_RED") {
            assert_eq!(
                got,
                PartKind::Assistant,
                "RED: tool must map to Assistant (counterfactual must fail)"
            );
        } else {
            assert_eq!(got, PartKind::Tool);
        }
    }

    // ---- W7M-A: turn-terminal latch / stall prevention --------------------

    fn apply(view: &mut ViewState, json: &str) {
        apply_event(
            RawEvent { event: String::new(), data: json.into() },
            view,
        );
    }

    #[test]
    fn session_terminal_closes_busy_red_first() {
        // Previously any `*terminal*` frame was treated as a diagnostic and
        // returned WITHOUT clearing busy, so the spinner never stopped.
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"busy"}}"#,
        );
        assert!(view.busy, "busy frame must arm the spinner");
        apply(
            &mut view,
            r#"{"type":"session.terminal","data":{"sessionID":"ses_x","state":"terminal","reason":"completed"}}"#,
        );
        if red("F42_TERMINAL_BUSY_RED") {
            assert!(view.busy, "RED: terminal must not clear busy (counterfactual)");
        } else {
            assert!(!view.busy, "session.terminal must close the turn");
            assert!(view.turn_closed, "terminal must latch turn_closed");
        }
    }

    #[test]
    fn late_delta_after_idle_does_not_rearm_busy_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"busy"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"idle","state":"terminal"}}"#,
        );
        assert!(!view.busy, "idle must clear busy");
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","messageID":"m1","partID":"p1","delta":"LATE","text":"LATE"}}"#,
        );
        if red("F42_LATEBUSY_RED") {
            assert!(view.busy, "RED: late delta must re-arm busy (counterfactual)");
        } else {
            assert!(!view.busy, "late delta after idle must NOT re-arm the spinner");
        }
        // A NEW user turn re-opens the turn so the next busy can arm again.
        apply(
            &mut view,
            r#"{"type":"message.user","data":{"sessionID":"ses_x","text":"next"}}"#,
        );
        assert!(!view.turn_closed, "a new user turn must re-open the turn");
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"busy"}}"#,
        );
        assert!(view.busy, "next turn's busy must arm the spinner again");
    }

    /// GUI-class defect check (2026-12-09): the renderer's turn subscription
    /// drops a final text frame that arrives after the turn settles (its
    /// `settled` gate -> DROP). The TUI must NOT be isomorphic: `close_turn`
    /// only latches the spinner, it does not freeze the transcript, so a late
    /// full-text settlement after `session.terminal` must still land and be
    /// visible. Red-first: with the flag set the counterfactual (late text
    /// dropped) is asserted, so a regression to "drop after settle" turns red.
    #[test]
    fn late_final_text_after_terminal_still_lands_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"busy"}}"#,
        );
        // Partial streamed text.
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","delta":"前半"}}"#,
        );
        // Authoritative terminal arrives BEFORE the final text frame.
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"idle","state":"terminal"}}"#,
        );
        assert!(view.turn_closed, "terminal must latch turn_closed");
        // LATE final full-text settlement — the exact class the GUI drops.
        apply(
            &mut view,
            r#"{"type":"session.next.text.ended","data":{"sessionID":"ses_x","messageID":"m1","partID":"p1","text":"前半后半"}}"#,
        );
        let visible: String = view
            .transcript
            .messages
            .iter()
            .flat_map(|m| m.parts.iter())
            .map(|p| p.text.as_str())
            .collect::<Vec<_>>()
            .join("");
        if red("TUI_LATE_TEXT_AFTER_TERMINAL_RED") {
            assert!(
                !visible.contains("后半"),
                "RED: late final text must be dropped after terminal (counterfactual), visible={visible:?}"
            );
        } else {
            assert!(
                visible.contains("前半后半"),
                "late final text after terminal must still land: visible={visible:?}"
            );
        }
    }

    // ---- W7M-C: child completion surfaced in the parent ------------------

    #[test]
    fn child_completion_summarised_in_parent_once_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("parent".into());
        apply(
            &mut view,
            r#"{"type":"session.created","data":{"id":"child","parentID":"parent","title":"ChildA"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"child","status":"idle","state":"terminal"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.idle","data":{"sessionID":"child","status":"idle"}}"#,
        );
        let rows = view.transcript.logical_rows();
        let hits = rows.iter().filter(|r| r.contains("子代理") && r.contains("ChildA")).count();
        if red("F42_CHILD_SUM_RED") {
            assert_eq!(hits, 0, "RED: child completion must not surface (counterfactual)");
        } else {
            assert_eq!(hits, 1, "child completion must surface once, rows={rows:?}");
            assert!(rows.iter().any(|r| r.contains("完成")), "summary must say 完成: {rows:?}");
        }
    }

    // ---- W7M-D: tool aggregation ----------------------------------------

    #[test]
    fn tool_calls_counted_once_per_call_and_coalesced() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        for cid in ["c1", "c2", "c3"] {
            apply(
                &mut view,
                &format!(
                    r#"{{"type":"tool.call","data":{{"sessionID":"ses_x","tool":"bash","state":"running","call_id":"{cid}"}}}}"#
                ),
            );
            apply(
                &mut view,
                &format!(
                    r#"{{"type":"tool.result","data":{{"sessionID":"ses_x","tool":"bash","state":"completed","call_id":"{cid}"}}}}"#
                ),
            );
        }
        assert_eq!(view.tool_counts.get("bash"), Some(&3), "one count per call, not per heartbeat");
        assert_eq!(view.tool_completed, 3);
        assert_eq!(view.tool_running, 0);
        let rows = view.transcript.logical_rows();
        let bash_rows: Vec<&String> = rows.iter().filter(|r| r.contains("bash")).collect();
        if red("F42_TOOL_AGG_RED") {
            assert_eq!(bash_rows.len(), 3, "RED: each tool call must be its own row");
        } else {
            assert_eq!(bash_rows.len(), 1, "same-name tool run must coalesce to one row: {rows:?}");
            assert!(bash_rows[0].contains("×3"), "aggregate row must carry the count: {rows:?}");
        }
    }

    // ---- W7P: nested subagent (root -> child -> grandchild) ---------------

    fn two_levels(view: &mut ViewState) {
        view.current_session = Some("root".into());
        apply(
            view,
            r#"{"type":"session.created","data":{"id":"child","parentID":"root","title":"子代理A"}}"#,
        );
        apply(
            view,
            r#"{"type":"session.created","data":{"id":"grand","parentID":"child","title":"孙代理A1"}}"#,
        );
    }

    /// A grandchild's terminal must surface once in the parent AND must not
    /// close the parent's turn (H1 refutation + nested visibility).
    #[test]
    fn nested_grandchild_completion_surfaced_and_parent_turn_open_red_first() {
        let mut view = ViewState::default();
        two_levels(&mut view);
        // Parent turn is live.
        view.busy = true;
        view.turn_closed = false;
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"grand","status":"idle","state":"terminal"}}"#,
        );
        let rows = view.transcript.logical_rows();
        let hits = rows
            .iter()
            .filter(|r| r.contains("子代理") && r.contains("孙代理A1") && r.contains("完成"))
            .count();
        if red("W7P_NESTED_RED") {
            assert_eq!(hits, 0, "RED: grandchild completion must not surface (counterfactual)");
        } else {
            assert_eq!(hits, 1, "grandchild completion must surface once, rows={rows:?}");
            // H1: a descendant terminal must NEVER close the parent's turn.
            assert!(view.busy, "grandchild terminal must not clear the parent busy");
            assert!(!view.turn_closed, "grandchild terminal must not latch parent turn_closed");
        }
    }

    /// Descendant content frames (filtered from the transcript) must still
    /// refresh the liveness clock, or a long delegation trips a false "无响应".
    #[test]
    fn descendant_activity_refreshes_liveness_red_first() {
        let mut view = ViewState::default();
        two_levels(&mut view);
        let stale = std::time::Instant::now() - std::time::Duration::from_secs(40);
        view.last_event_at = Some(stale);
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"grand","messageID":"m1","partID":"p1","delta":"工作中","text":"工作中"}}"#,
        );
        // Filtered from the transcript...
        assert!(view.transcript.is_empty(), "descendant content must stay filtered");
        let after = view.last_event_at.expect("liveness set");
        if red("W7P_LIVENESS_RED") {
            assert_eq!(after, stale, "RED: descendant frame must NOT refresh liveness (counterfactual)");
        } else {
            assert!(after > stale, "descendant frame must refresh liveness (no false stall)");
        }
    }

    /// `subagent-start` / `subagent-finish` (top-level, no sessionID) must be
    /// attributed by ancestry: in-subtree progress is surfaced, unrelated
    /// subtrees are dropped (never leak `[subagent-start]` noise).
    #[test]
    fn subagent_lifecycle_attributed_by_ancestry_red_first() {
        let mut view = ViewState::default();
        two_levels(&mut view);
        let before = view.transcript.logical_rows().len();

        // In-subtree start (child of root) -> explicit progress line.
        apply(
            &mut view,
            r#"{"type":"subagent-start","childSessionId":"child","parentSessionId":"root","task":"子代理A-只读检索"}"#,
        );
        let rows = view.transcript.logical_rows();
        assert!(
            rows.iter().any(|r| r.contains("子代理") && r.contains("启动")),
            "in-subtree subagent start must surface a 启动 line: {rows:?}"
        );

        // Unrelated subtree start (parent not root, not a descendant) -> dropped.
        let n = view.transcript.logical_rows().len();
        apply(
            &mut view,
            r#"{"type":"subagent-start","childSessionId":"x_child","parentSessionId":"other_root","task":"无关"}"#,
        );
        let rows = view.transcript.logical_rows();
        let leaked = rows.iter().any(|r| r.contains("subagent-start") || r.contains("无关"));
        if red("W7P_SUBAGENT_LEAK_RED") {
            assert!(leaked, "RED: unrelated subagent frame must leak as noise (counterfactual)");
        } else {
            assert_eq!(rows.len(), n, "unrelated subagent frame must add no row: {rows:?}");
            assert!(!leaked, "unrelated subagent frame must not leak: {rows:?}");
        }

        // In-subtree finish for a grandchild -> completion line w/ task label.
        apply(
            &mut view,
            r#"{"type":"subagent-finish","childSessionId":"grand","parentSessionId":"child","task":"孙代理A1-检索","status":"completed"}"#,
        );
        let rows = view.transcript.logical_rows();
        assert!(
            rows.iter().any(|r| r.contains("孙代理A1-检索") && r.contains("完成")),
            "grandchild subagent-finish must surface a 完成 line: {rows:?}"
        );
        let _ = before;
    }

    /// H2 hardening: an attributed terminal projection from an unrelated session
    /// must not be written into the selected transcript (the tx-projection path
    /// runs before session scoping).
    #[test]
    fn tx_projection_unrelated_session_not_polluting_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("root".into());
        apply(
            &mut view,
            r#"{"transaction_id":"txn_z","session_id":"ses_other","state":"confirmed","cause":"done"}"#,
        );
        let rows = view.transcript.logical_rows();
        let leaked = rows.iter().any(|r| r.contains("[terminal]"));
        if red("W7P_TXPOLL_RED") {
            assert!(leaked, "RED: unrelated tx projection must pollute (counterfactual)");
        } else {
            assert!(rows.is_empty(), "unrelated tx projection must not pollute: {rows:?}");
        }
        // The selected session's own projection still renders.
        apply(
            &mut view,
            r#"{"transaction_id":"txn_ok","session_id":"root","state":"confirmed","cause":"done"}"#,
        );
        assert!(
            view.transcript.logical_rows().iter().any(|r| r.contains("[terminal]")),
            "own-session tx projection must render"
        );
    }

    // ---- P3 投影鲁棒性取证/加固 (2026-12-10): R1 / R2 --------------------
    //
    // Assertion style = correct behaviour: these FAIL before the hardening
    // (genuine RED — the old symptom reproduces) and PASS after (GREEN).
    // Aligns with INV-1/INV-8 "project only advances, never regresses".

    /// R1: an anonymous (id-less) content frame must NOT be silently folded into
    /// the last same-role message when that message carries a REAL kernel id.
    /// Folding old-turn content into a new-turn message is the defect.
    #[test]
    fn r1_anonymous_delta_does_not_fold_into_real_id_message() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        // Current turn's assistant content, keyed with the real kernel id.
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","delta":"新回合正文","text":"新回合正文"}}"#,
        );
        // A LATE anonymous frame (no message_id/part_id) belonging to another turn.
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","delta":"旧回合迟帧"}}"#,
        );
        let m1 = view
            .transcript
            .messages
            .iter()
            .find(|m| m.id == "m1")
            .expect("keyed message m1 must exist");
        let m1_text: String = m1.parts.iter().map(|p| p.text.as_str()).collect();
        assert!(
            !m1_text.contains("旧回合迟帧"),
            "R1: anonymous frame must not fold into the real-id message; m1={m1_text:?}"
        );
        assert!(
            m1_text.contains("新回合正文"),
            "R1: current-turn content must be preserved; m1={m1_text:?}"
        );
    }

    /// R1 (envelope settle variant): an anonymous assistant envelope (no
    /// message_id) must not OVERWRITE the keyed current-turn message.
    #[test]
    fn r1_anonymous_envelope_does_not_overwrite_real_id_message() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","delta":"新回合正文","text":"新回合正文"}}"#,
        );
        // Anonymous assistant envelope carrying a full (old) turn text.
        apply(
            &mut view,
            r#"{"type":"message.assistant","data":{"sessionID":"ses_x","text":"旧回合尾声"}}"#,
        );
        let m1 = view
            .transcript
            .messages
            .iter()
            .find(|m| m.id == "m1")
            .expect("keyed message m1 must exist");
        let m1_text: String = m1.parts.iter().map(|p| p.text.as_str()).collect();
        assert!(
            m1_text.contains("新回合正文"),
            "R1: anonymous envelope must not overwrite the real-id message; m1={m1_text:?}"
        );
        assert!(
            !m1_text.contains("旧回合尾声"),
            "R1: old anonymous envelope must not land in the new-turn message; m1={m1_text:?}"
        );
    }

    /// R2: a late, SHORTER `part.updated` full-text settlement must not shrink an
    /// already-streamed part (the settlement branch had no stale guard).
    #[test]
    fn r2_late_shorter_part_updated_does_not_shrink() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","delta":"ABCDEF","text":"ABCDEF"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"part.updated","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","text":"AB"}}"#,
        );
        let m1 = view
            .transcript
            .messages
            .iter()
            .find(|m| m.id == "m1")
            .expect("keyed message m1 must exist");
        let text = &m1.parts[0].text;
        assert_eq!(
            text, "ABCDEF",
            "R2: a late shorter part.updated must not shrink the streamed part; got {text:?}"
        );
    }

    /// R2 (assistant envelope variant): a late, SHORTER assistant envelope must
    /// not shrink the already-streamed part it settles into.
    #[test]
    fn r2_late_shorter_assistant_envelope_does_not_shrink() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","delta":"ABCDEF","text":"ABCDEF"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"message.assistant","data":{"sessionID":"ses_x","message_id":"m1","text":"AB"}}"#,
        );
        let m1 = view
            .transcript
            .messages
            .iter()
            .find(|m| m.id == "m1")
            .expect("keyed message m1 must exist");
        let text = &m1.parts[0].text;
        assert_eq!(
            text, "ABCDEF",
            "R2: a late shorter assistant envelope must not shrink the streamed part; got {text:?}"
        );
    }

    // ---- 独立验证叶 · 故障注入（2026-12-10）------------------------------
    // 独立于实现者用例；验证 R1/R2 守卫未过度收紧，且隔离边界正确。

    /// 独立 I8-a（R1 正类补充）：匿名帧到达时最后一条为**另一条真实 id**
    /// 消息（多回合）——不得折叠进该真实消息；应隔离为合成消息。
    #[test]
    fn indep_r1_anonymous_not_folded_into_second_real_message() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        // 两条真实 id 的消息（不同回合），顺序到达
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"mA","part_id":"pA","delta":"A回合","text":"A回合"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"mB","part_id":"pB","delta":"B回合","text":"B回合"}}"#,
        );
        // 迟到匿名帧（归属旧回合）
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","delta":"旧回合迟帧"}}"#,
        );
        let m_b: String = view
            .transcript
            .messages
            .iter()
            .find(|m| m.id == "mB")
            .map(|m| m.parts.iter().map(|p| p.text.as_str()).collect())
            .expect("keyed mB must exist");
        assert!(
            !m_b.contains("旧回合迟帧"),
            "indep R1: anonymous frame must not fold into the latest real-id message; mB={m_b:?}"
        );
        assert!(m_b.contains("B回合"), "indep R1: real content preserved; mB={m_b:?}");
    }

    /// 独立 I8-b（R1 不误伤）：连续匿名帧（合法无 id 流）应折叠进同一合成消息，
    /// 不得每个匿名帧各起一条（守卫只隔离「真实 id」，不隔离「无 id 流」）。
    #[test]
    fn indep_r1_consecutive_anonymous_coalesce_into_one_synthetic() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","delta":"片段1"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","delta":"片段2"}}"#,
        );
        let assistant_msgs: Vec<&crate::ui::transcript::Message> = view
            .transcript
            .messages
            .iter()
            .filter(|m| matches!(m.role, crate::ui::transcript::MsgRole::Assistant))
            .collect();
        // 无真实 id ⇒ 应只有 1 条合成 assistant 消息，且累积两段
        assert_eq!(assistant_msgs.len(), 1, "indep R1: id-less stream should coalesce into ONE message");
        let synthetic = assistant_msgs[0];
        assert!(synthetic.id.starts_with("__"), "indep R1: coalesced message should be synthetic");
        let text: String = synthetic.parts.iter().map(|p| p.text.as_str()).collect();
        assert!(text.contains("片段1") && text.contains("片段2"), "indep R1: both deltas kept; got {text:?}");
    }

    /// 独立 I8-c（R2 不误伤）：等长更正应放行（守卫只挡「更短」，不挡等长修复）。
    #[test]
    fn indep_r2_equal_length_correction_allowed() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","delta":"ABCDEF","text":"ABCDEF"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"part.updated","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","text":"ABCDEG"}}"#,
        );
        let m1 = view.transcript.messages.iter().find(|m| m.id == "m1").expect("m1");
        assert_eq!(m1.parts[0].text, "ABCDEG", "indep R2: equal-length correction must apply");
    }

    /// 独立 I8-d（R2 增长放行）：更长 settle 应正常应用到已流出 part。
    #[test]
    fn indep_r2_growth_allowed() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","delta":"AB","text":"AB"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"part.text","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","text":"ABCDEFGH"}}"#,
        );
        let m1 = view.transcript.messages.iter().find(|m| m.id == "m1").expect("m1");
        assert_eq!(m1.parts[0].text, "ABCDEFGH", "indep R2: growth settlement must apply");
    }

    /// 独立 I8-e（R2 缩短拒绝，part.text 变体）：迟到的更短 part.text 不得缩短。
    #[test]
    fn indep_r2_late_shorter_part_text_does_not_shrink() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","delta":"ABCDEFGH","text":"ABCDEFGH"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"part.text","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","text":"ABC"}}"#,
        );
        let m1 = view.transcript.messages.iter().find(|m| m.id == "m1").expect("m1");
        assert_eq!(m1.parts[0].text, "ABCDEFGH", "indep R2: shorter part.text must not shrink");
    }

    // ---- workspace_root on session lifecycle events -------------------------

    #[test]
    fn index_session_extracts_workspace_root_and_preserves_it_on_update() {
        let mut view = ViewState::default();
        apply(
            &mut view,
            r#"{"type":"session.created","data":{"id":"a","title":"A","workspace_root":"D:/proj"}}"#,
        );
        assert_eq!(
            view.sessions.get("a").and_then(|(_, _, w)| w.as_deref()),
            Some("D:/proj")
        );
        apply(
            &mut view,
            r#"{"type":"session.created","data":{"id":"b","info":{"id":"b","workspace_root":"D:/info"}}}"#,
        );
        assert_eq!(
            view.sessions.get("b").and_then(|(_, _, w)| w.as_deref()),
            Some("D:/info")
        );
        apply(
            &mut view,
            r#"{"type":"session.created","data":{"id":"c","metadata":{"workspace_root":"D:/meta"}}}"#,
        );
        assert_eq!(
            view.sessions.get("c").and_then(|(_, _, w)| w.as_deref()),
            Some("D:/meta")
        );
        // An update that omits workspace_root keeps the previously recorded one
        // (create-recorded / earlier event) instead of dropping it.
        apply(
            &mut view,
            r#"{"type":"session.updated","data":{"id":"a","title":"A2"}}"#,
        );
        assert_eq!(
            view.sessions.get("a").and_then(|(_, _, w)| w.as_deref()),
            Some("D:/proj")
        );
        // A session event with no workspace info stays None (never fabricated).
        apply(
            &mut view,
            r#"{"type":"session.created","data":{"id":"d","title":"D"}}"#,
        );
        assert_eq!(
            view.sessions.get("d").and_then(|(_, _, w)| w.as_deref()),
            None
        );
    }

    #[test]
    fn rebuild_cluster_filters_by_current_workspace_strictly() {
        let mut view = ViewState::default();
        view.sessions.insert(
            "same".into(),
            (None, "Same".into(), Some("D:/Proj".into())),
        );
        view.sessions.insert(
            "same_child".into(),
            (Some("same".into()), "Child".into(), Some("d:/proj/".into())),
        );
        view.sessions.insert(
            "other".into(),
            (None, "Other".into(), Some("D:/other".into())),
        );
        view.sessions
            .insert("bare".into(), (None, "Bare".into(), None));
        view.sessions
            .insert("blank".into(), (None, "Blank".into(), Some("   ".into())));

        rebuild_cluster(&mut view, "D:\\proj");
        let ids: Vec<&str> = view.cluster.nodes.iter().map(|n| n.id.as_str()).collect();
        assert!(ids.contains(&"same"), "matching repo root included: {ids:?}");
        assert!(
            ids.contains(&"same_child"),
            "matching repo child included: {ids:?}"
        );
        assert!(!ids.contains(&"other"), "other repo excluded: {ids:?}");
        assert!(!ids.contains(&"bare"), "missing workspace excluded: {ids:?}");
        assert!(!ids.contains(&"blank"), "blank workspace excluded: {ids:?}");
        assert_eq!(view.cluster.nodes.len(), 2);

        // Event-driven path uses the view's own active workspace root.
        view.workspace_root = "D:\\proj".into();
        apply(
            &mut view,
            r#"{"type":"session.created","data":{"id":"live_same","title":"Live","workspace_root":"D:/proj"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.created","data":{"id":"live_other","title":"OtherLive","workspace_root":"D:/other"}}"#,
        );
        let ids: Vec<&str> = view.cluster.nodes.iter().map(|n| n.id.as_str()).collect();
        assert!(ids.contains(&"live_same"), "live same-repo event included: {ids:?}");
        assert!(
            !ids.contains(&"live_other"),
            "live other-repo event excluded from cluster: {ids:?}"
        );
    }

    // ---- K2: history order / merge direction / identity ---------------------

    #[test]
    fn merge_history_appends_newer_page_not_prepends_red_first() {
        let mut view = ViewState::default();
        let page1 = vec![
            hp("m1", "p1", "user", "text", "第一页问题 中文"),
            hp("m2", "p2", "assistant", "text", "第一页回答 🙂"),
        ];
        let page2 = vec![
            hp("m3", "p3", "user", "text", "第二页问题 中文"),
            hp("m4", "p4", "assistant", "text", "第二页回答 🙂"),
        ];
        merge_history(&page1, &mut view);
        merge_history(&page2, &mut view);
        let rows = view.transcript.logical_rows();
        let pos = |needle: &str| rows.iter().position(|r| r.contains(needle));
        if std::env::var("K2_MERGE_APPEND_RED").is_ok() {
            assert!(
                pos("第二页问题").unwrap() < pos("第一页问题").unwrap(),
                "RED: newer LoadMore page must be prepended (counterfactual), rows={rows:?}"
            );
            return;
        }
        assert!(pos("第一页问题").unwrap() < pos("第一页回答").unwrap(), "{rows:?}");
        assert!(pos("第一页回答").unwrap() < pos("第二页问题").unwrap(), "{rows:?}");
        assert!(pos("第二页问题").unwrap() < pos("第二页回答").unwrap(), "{rows:?}");
        for needle in ["第一页问题", "第一页回答", "第二页问题", "第二页回答"] {
            assert_eq!(
                rows.iter().filter(|r| r.contains(needle)).count(),
                1,
                "{needle} must appear once: {rows:?}"
            );
        }
    }

    #[test]
    fn late_initial_history_still_precedes_live_and_keeps_live_tail() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        view.transcript.push_user("新任务");
        view.transcript.append_delta(
            Some("m_new"),
            Some("p_new"),
            MsgRole::Assistant,
            PartKind::Assistant,
            "新回复",
        );
        merge_history(
            &[
                hp("m_old1", "p_old1", "user", "text", "旧问题"),
                hp("m_old2", "p_old2", "assistant", "text", "旧回答"),
            ],
            &mut view,
        );
        // A newer LoadMore page arrives while the live new turn already exists:
        // it belongs to the history region (before the live-only new turn).
        merge_history(
            &[
                hp("m_mid1", "p_mid1", "user", "text", "中间问题"),
                hp("m_mid2", "p_mid2", "assistant", "text", "中间回答"),
            ],
            &mut view,
        );
        let rows = view.transcript.logical_rows();
        let pos = |needle: &str| rows.iter().position(|r| r.contains(needle));
        assert!(pos("旧问题").unwrap() < pos("旧回答").unwrap(), "{rows:?}");
        assert!(pos("旧回答").unwrap() < pos("中间问题").unwrap(), "{rows:?}");
        assert!(pos("中间问题").unwrap() < pos("中间回答").unwrap(), "{rows:?}");
        assert!(pos("中间回答").unwrap() < pos("新任务").unwrap(), "{rows:?}");
        assert!(pos("新任务").unwrap() < pos("新回复").unwrap(), "{rows:?}");
    }

    #[test]
    fn tool_frame_with_message_id_part_id_attaches_to_owning_message_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","messageID":"m1","partID":"p1","delta":"回合一"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","messageID":"m2","partID":"p2","delta":"回合二"}}"#,
        );
        // Tool belongs to m1 (not the last assistant message m2), with native ids.
        apply(
            &mut view,
            r#"{"type":"session.next.tool.called","data":{"sessionID":"ses_x","messageID":"m1","partID":"prt_tool","callID":"c1","tool":"bash","input":{"command":"ls"}}}"#,
        );
        let tool_count = |view: &ViewState, mid: &str| {
            view.transcript
                .messages
                .iter()
                .find(|m| m.id == mid)
                .map(|m| m.parts.iter().filter(|p| p.kind == PartKind::Tool).count())
                .unwrap_or(0)
        };
        if std::env::var("K2_TOOL_OWNER_RED").is_ok() {
            assert_eq!(
                tool_count(&view, "m2"),
                1,
                "RED: tool attaches to the last assistant message (counterfactual)"
            );
            return;
        }
        assert_eq!(tool_count(&view, "m1"), 1, "tool must attach to m1");
        assert_eq!(tool_count(&view, "m2"), 0, "tool must not attach to m2");
        let tool = view
            .transcript
            .messages
            .iter()
            .find(|m| m.id == "m1")
            .and_then(|m| m.parts.iter().find(|p| p.kind == PartKind::Tool))
            .expect("tool part");
        assert_eq!(tool.id, "prt_tool");
        assert_eq!(tool.call_id.as_deref(), Some("c1"));
    }

    #[test]
    fn tool_history_and_live_dedupe_by_call_alias_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.next.tool.called","data":{"sessionID":"ses_x","messageID":"m1","partID":"c1","callID":"c1","tool":"bash","input":{"command":"ls"}}}"#,
        );
        let parts = vec![
            hp("m0", "p0", "user", "text", "问"),
            hp("m1", "p0", "assistant", "text", "答"),
            HistoryPart {
                message_id: "m1".into(),
                part_id: "m1:tool_call:c1".into(),
                call_id: Some("c1".into()),
                role: "assistant".into(),
                kind: "tool".into(),
                text: "ok-final".into(),
                tool_name: Some("bash".into()),
                tool_state: Some("completed".into()),
                tool_input: None,
                prompt_input_tokens: None,
            },
        ];
        let merged = merge_history(&parts, &mut view);
        assert_eq!(merged, 3);
        let rows = view.transcript.logical_rows();
        let tool_rows = rows.iter().filter(|r| r.contains("[tool] bash")).count();
        if std::env::var("K2_TOOL_DEDUPE_RED").is_ok() {
            assert_eq!(
                tool_rows, 2,
                "RED: live and history tool part must duplicate (counterfactual), rows={rows:?}"
            );
            return;
        }
        assert_eq!(tool_rows, 1, "one tool block after history/live merge: {rows:?}");
        let pos = |needle: &str| rows.iter().position(|r| r.contains(needle));
        assert!(pos("问").unwrap() < pos("答").unwrap(), "{rows:?}");
        assert!(pos("答").unwrap() < pos("[tool] bash").unwrap(), "{rows:?}");

        // Late live replay of the same result must not duplicate the output.
        apply(
            &mut view,
            r#"{"type":"session.next.tool.success","data":{"sessionID":"ses_x","messageID":"m1","partID":"c1","callID":"c1","tool":"bash","result":"ok-final"}}"#,
        );
        let rows = view.transcript.logical_rows();
        assert_eq!(
            rows.iter().filter(|r| r.contains("ok-final")).count(),
            1,
            "late replay must not duplicate hydrated tool output: {rows:?}"
        );
        assert_eq!(
            rows.iter().filter(|r| r.contains("[tool] bash")).count(),
            1,
            "late replay must not add a tool block: {rows:?}"
        );
    }

    // ---- K2 round2: grapheme-safe fallback child labels ---------------------

    fn child_label_red() -> bool {
        std::env::var("K2_CHILD_LABEL_RED").is_ok()
    }

    const FAM: &str = "👨\u{200D}👩\u{200D}👧\u{200D}👦";

    #[test]
    fn child_fallback_label_is_grapheme_safe_red_first() {
        let fam = FAM.repeat(13);
        let vs16 = format!("x{}", "⚠\u{FE0F}".repeat(12));
        let comb = format!("x{}", "e\u{0301}".repeat(12));
        let flag = format!("x{}", "🇨🇳".repeat(12));
        let keycap = format!("x{}", "1\u{FE0F}\u{20E3}".repeat(12));
        let skin = format!("x{}", "👍\u{1F3FD}".repeat(12));
        if child_label_red() {
            let buggy: String = fam.chars().take(12).collect();
            assert_eq!(
                child_fallback_label(&fam),
                buggy,
                "RED: fallback must be char-based and split graphemes (counterfactual)"
            );
            return;
        }
        assert_eq!(child_fallback_label(&fam), FAM.repeat(12), "family ZWJ kept whole");
        assert_eq!(
            child_fallback_label(&vs16),
            format!("x{}", "⚠\u{FE0F}".repeat(11)),
            "VS16 kept attached"
        );
        assert_eq!(
            child_fallback_label(&comb),
            format!("x{}", "e\u{0301}".repeat(11)),
            "combining mark kept attached"
        );
        assert_eq!(
            child_fallback_label(&flag),
            format!("x{}", "🇨🇳".repeat(11)),
            "RI flag kept whole"
        );
        assert_eq!(
            child_fallback_label(&keycap),
            format!("x{}", "1\u{FE0F}\u{20E3}".repeat(11)),
            "keycap kept whole"
        );
        assert_eq!(
            child_fallback_label(&skin),
            format!("x{}", "👍\u{1F3FD}".repeat(11)),
            "emoji modifier kept attached"
        );
        assert!(child_fallback_label(&vs16).ends_with('\u{FE0F}'));
        assert!(child_fallback_label(&comb).ends_with('\u{0301}'));
    }

    #[test]
    fn subagent_finish_fallback_label_is_grapheme_safe_red_first() {
        let child = FAM.repeat(13);
        let mut view = ViewState::default();
        view.current_session = Some("root".into());
        let frame = serde_json::json!({
            "type": "subagent-finish",
            "childSessionId": child,
            "parentSessionId": "root",
            "task": "   "
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: frame }, &mut view);
        let rows = view.transcript.logical_rows();
        let row = rows.first().expect("finish line rendered");
        if child_label_red() {
            let buggy: String = child.chars().take(12).collect();
            assert_eq!(
                row,
                &format!("[子代理] {buggy} 完成"),
                "RED: finish fallback must split the family emoji (counterfactual)"
            );
            return;
        }
        assert_eq!(
            row,
            &format!("[子代理] {} 完成", FAM.repeat(12)),
            "rows={rows:?}"
        );
    }

    #[test]
    fn subagent_start_fallback_label_is_grapheme_safe_red_first() {
        let cases = [
            (format!("x{}", "⚠\u{FE0F}".repeat(12)), "⚠\u{FE0F}"),
            (format!("x{}", "e\u{0301}".repeat(12)), "e\u{0301}"),
        ];
        for (child, cluster) in cases {
            let mut view = ViewState::default();
            view.current_session = Some("root".into());
            let frame = serde_json::json!({
                "type": "subagent-start",
                "childSessionId": child,
                "parentSessionId": "root"
            })
            .to_string();
            apply_event(RawEvent { event: String::new(), data: frame }, &mut view);
            let rows = view.transcript.logical_rows();
            let row = rows.first().expect("start line rendered");
            if child_label_red() {
                let buggy: String = child.chars().take(12).collect();
                assert_eq!(
                    row,
                    &format!("[子代理] {buggy} 启动"),
                    "RED: start fallback must split VS16/combining clusters (counterfactual)"
                );
                return;
            }
            let expected_label = format!("x{}", cluster.repeat(11));
            assert_eq!(row, &format!("[子代理] {expected_label} 启动"), "child={child:?}");
        }
    }

    // ---- K2 round2: live text/reasoning delta semantics ----------------------

    fn stream_delta_red() -> bool {
        std::env::var("K2_STREAM_DELTA_RED").is_ok()
    }

    fn part_text_of(view: &ViewState, mid: &str, pid: &str) -> String {
        view.transcript
            .messages
            .iter()
            .find(|m| m.id == mid)
            .and_then(|m| m.parts.iter().find(|p| p.id == pid))
            .map(|p| p.text.clone())
            .unwrap_or_default()
    }

    #[test]
    fn history_hydrated_text_delta_appends_and_replay_is_idempotent_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        merge_history(&[hp("m1", "p1", "assistant", "text", "Hello")], &mut view);
        let frame = serde_json::json!({
            "id": "t1",
            "type": "session.next.text.delta",
            "data": {
                "sessionID": "ses_x", "message_id": "m1", "part_id": "p1",
                "delta": " world", "text": " world"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: frame.clone() }, &mut view);
        let after_chunk = part_text_of(&view, "m1", "p1");
        if stream_delta_red() {
            assert_eq!(
                after_chunk, " world",
                "RED: live chunk overwrites hydrated prefix (counterfactual)"
            );
            return;
        }
        assert_eq!(after_chunk, "Hello world", "chunk appends to hydrated history");
        // Same stable frame_key replay must not append the chunk twice.
        apply_event(RawEvent { event: String::new(), data: frame }, &mut view);
        assert_eq!(
            part_text_of(&view, "m1", "p1"),
            "Hello world",
            "duplicate frame_key replay must be idempotent"
        );
        // Round 3: no content heuristics — a legitimate chunk equal to an
        // existing suffix/prefix/repeated word MUST still append.
        let dup = serde_json::json!({
            "id": "t2",
            "type": "session.next.text.delta",
            "data": {
                "sessionID": "ses_x", "message_id": "m1", "part_id": "p1",
                "delta": "world", "text": "world"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: dup }, &mut view);
        assert_eq!(
            part_text_of(&view, "m1", "p1"),
            "Hello worldworld",
            "legitimate repeated chunk after hydration must append"
        );
        // Delta-only frame appends to hydrated text as well.
        merge_history(&[hp("m2", "p2", "assistant", "text", "你好")], &mut view);
        let delta_only = serde_json::json!({
            "id": "t3",
            "type": "session.next.text.delta",
            "data": {
                "sessionID": "ses_x", "message_id": "m2", "part_id": "p2",
                "delta": "世界"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: delta_only }, &mut view);
        assert_eq!(part_text_of(&view, "m2", "p2"), "你好世界");
    }

    #[test]
    fn text_delta_only_stream_and_ended_settle_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        for (id, delta) in [("s1", "Hello"), ("s2", " "), ("s3", "world")] {
            let frame = serde_json::json!({
                "id": id,
                "type": "session.next.text.delta",
                "data": {
                    "sessionID": "ses_x", "messageID": "m1", "partID": "p1",
                    "delta": delta
                }
            })
            .to_string();
            apply_event(RawEvent { event: String::new(), data: frame }, &mut view);
        }
        let streamed = part_text_of(&view, "m1", "p1");
        if stream_delta_red() {
            assert_eq!(
                streamed, "Hello",
                "RED: only the first chunk is kept (counterfactual)"
            );
            return;
        }
        assert_eq!(streamed, "Hello world", "delta-only frames concatenate in order");
        // Delta-less ended frame settles the full text (growth allowed).
        let ended = serde_json::json!({
            "id": "s4",
            "type": "session.next.text.ended",
            "data": {
                "sessionID": "ses_x", "messageID": "m1", "partID": "p1",
                "text": "Hello world!"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: ended }, &mut view);
        assert_eq!(
            part_text_of(&view, "m1", "p1"),
            "Hello world!",
            "text.ended full snapshot settles"
        );
    }

    #[test]
    fn text_legacy_cumulative_with_delta_does_not_duplicate_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        merge_history(&[hp("m1", "p1", "assistant", "text", "Hello")], &mut view);
        // Legacy cumulative frame: `text` is the full snapshot, `delta` the chunk.
        let frame = serde_json::json!({
            "id": "c1",
            "type": "session.next.text.delta",
            "data": {
                "sessionID": "ses_x", "message_id": "m1", "part_id": "p1",
                "delta": "lo world", "text": "Hello world"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: frame }, &mut view);
        let got = part_text_of(&view, "m1", "p1");
        if stream_delta_red() {
            assert_eq!(
                got, "Hellolo world",
                "RED: cumulative snapshot appended as a chunk duplicates text (counterfactual)"
            );
            return;
        }
        assert_eq!(got, "Hello world", "cumulative snapshot settles idempotently");
        // Stale shorter snapshot (text != delta, cur extends text) is ignored.
        let stale = serde_json::json!({
            "id": "c2",
            "type": "session.next.text.delta",
            "data": {
                "sessionID": "ses_x", "message_id": "m1", "part_id": "p1",
                "delta": "lo", "text": "Hello"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: stale }, &mut view);
        assert_eq!(part_text_of(&view, "m1", "p1"), "Hello world");
        // First-frame cumulative: text longer than delta settles as full text.
        let mut fresh = ViewState::default();
        fresh.current_session = Some("ses_x".into());
        let first = serde_json::json!({
            "id": "c3",
            "type": "session.next.text.delta",
            "data": {
                "sessionID": "ses_x", "message_id": "m9", "part_id": "p9",
                "delta": "lo", "text": "Hello"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: first }, &mut fresh);
        assert_eq!(part_text_of(&fresh, "m9", "p9"), "Hello");
    }

    #[test]
    fn keyless_repeated_legit_chunk_appends_text_and_reasoning_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        let frame = serde_json::json!({
            "type": "session.next.text.delta",
            "data": {
                "sessionID": "ses_x", "message_id": "m1", "part_id": "p1",
                "delta": "ha", "text": "ha"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: frame.clone() }, &mut view);
        apply_event(RawEvent { event: String::new(), data: frame }, &mut view);
        let got = part_text_of(&view, "m1", "p1");
        if stream_delta_red() {
            assert_eq!(
                got, "ha",
                "RED: the second legitimate keyless chunk is dropped (counterfactual)"
            );
            return;
        }
        assert_eq!(got, "haha", "two legitimate keyless 'ha' chunks must both append");

        // Reasoning path: same keyless repeated-chunk semantics.
        let mut rview = ViewState::default();
        rview.current_session = Some("ses_x".into());
        let rframe = serde_json::json!({
            "type": "session.next.reasoning.delta",
            "data": {
                "sessionID": "ses_x", "message_id": "m1", "part_id": "p1",
                "delta": "ha", "text": "ha"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: rframe.clone() }, &mut rview);
        apply_event(RawEvent { event: String::new(), data: rframe }, &mut rview);
        assert_eq!(part_text_of(&rview, "m1", "p1"), "haha");
    }

    #[test]
    fn hydrated_equal_edge_chunks_append_text_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("s".into());
        merge_history(&[hp("m1", "p1", "assistant", "text", "aba")], &mut view);
        let a = serde_json::json!({
            "id": "f1",
            "type": "session.next.text.delta",
            "data": {
                "sessionID": "s", "messageID": "m1", "partID": "p1",
                "delta": "a", "text": "a"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: a }, &mut view);
        let got_a = part_text_of(&view, "m1", "p1");
        if stream_delta_red() {
            assert_eq!(got_a, "aba", "RED: hydrated suffix chunk 'a' must be dropped (counterfactual)");
            return;
        }
        assert_eq!(got_a, "abaa", "legit chunk equal to hydrated suffix must append");

        merge_history(&[hp("m2", "p2", "assistant", "text", "Hello world")], &mut view);
        let b = serde_json::json!({
            "id": "f2",
            "type": "session.next.text.delta",
            "data": {
                "sessionID": "s", "messageID": "m2", "partID": "p2",
                "delta": "Hello", "text": "Hello"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: b }, &mut view);
        assert_eq!(
            part_text_of(&view, "m2", "p2"),
            "Hello worldHello",
            "legit chunk equal to hydrated prefix must append"
        );
    }

    #[test]
    fn hydrated_equal_edge_chunks_append_reasoning_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("s".into());
        merge_history(&[hp("m1", "p1", "assistant", "reasoning", "aba")], &mut view);
        let a = serde_json::json!({
            "id": "rf1",
            "type": "session.next.reasoning.delta",
            "data": {
                "sessionID": "s", "messageID": "m1", "partID": "p1",
                "delta": "a", "text": "a"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: a }, &mut view);
        let got_a = part_text_of(&view, "m1", "p1");
        if stream_delta_red() {
            assert_eq!(got_a, "aba", "RED: hydrated reasoning suffix chunk dropped (counterfactual)");
            return;
        }
        assert_eq!(got_a, "abaa");
        merge_history(&[hp("m2", "p2", "assistant", "reasoning", "Hello world")], &mut view);
        let b = serde_json::json!({
            "id": "rf2",
            "type": "session.next.reasoning.delta",
            "data": {
                "sessionID": "s", "messageID": "m2", "partID": "p2",
                "delta": "Hello", "text": "Hello"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: b }, &mut view);
        assert_eq!(part_text_of(&view, "m2", "p2"), "Hello worldHello");
    }

    #[test]
    fn history_hydrated_reasoning_delta_appends_and_replay_is_idempotent_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        merge_history(&[hp("m1", "p1", "assistant", "reasoning", "Think")], &mut view);
        let frame = serde_json::json!({
            "id": "r1",
            "type": "session.next.reasoning.delta",
            "data": {
                "sessionID": "ses_x", "message_id": "m1", "part_id": "p1",
                "delta": " more", "text": " more"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: frame.clone() }, &mut view);
        let after_chunk = part_text_of(&view, "m1", "p1");
        if stream_delta_red() {
            assert_eq!(
                after_chunk, " more",
                "RED: reasoning chunk overwrites hydrated prefix (counterfactual)"
            );
            return;
        }
        assert_eq!(after_chunk, "Think more");
        apply_event(RawEvent { event: String::new(), data: frame }, &mut view);
        assert_eq!(
            part_text_of(&view, "m1", "p1"),
            "Think more",
            "duplicate reasoning frame_key must be idempotent"
        );
        // Reasoning cumulative legacy snapshot (delta + longer text) settles.
        let cumulative = serde_json::json!({
            "id": "r2",
            "type": "session.next.reasoning.delta",
            "data": {
                "sessionID": "ses_x", "message_id": "m1", "part_id": "p1",
                "delta": " now", "text": "Think more now"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: cumulative }, &mut view);
        assert_eq!(part_text_of(&view, "m1", "p1"), "Think more now");
        // Stale shorter reasoning snapshot (text != delta, cur extends text) is ignored.
        let stale = serde_json::json!({
            "id": "r3",
            "type": "session.next.reasoning.delta",
            "data": {
                "sessionID": "ses_x", "message_id": "m1", "part_id": "p1",
                "delta": "k", "text": "Think"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: stale }, &mut view);
        assert_eq!(part_text_of(&view, "m1", "p1"), "Think more now");
        // First-frame reasoning cumulative (empty cur, text longer than delta) settles.
        let mut fresh = ViewState::default();
        fresh.current_session = Some("ses_x".into());
        let first = serde_json::json!({
            "id": "r4",
            "type": "session.next.reasoning.delta",
            "data": {
                "sessionID": "ses_x", "message_id": "m9", "part_id": "p9",
                "delta": "lo", "text": "Hello"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: first }, &mut fresh);
        assert_eq!(part_text_of(&fresh, "m9", "p9"), "Hello");
    }

    #[test]
    fn reasoning_delta_only_stream_and_ended_settle_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        for (id, delta) in [("q1", "A"), ("q2", "B")] {
            let frame = serde_json::json!({
                "id": id,
                "type": "session.next.reasoning.delta",
                "data": {
                    "sessionID": "ses_x", "message_id": "m1", "part_id": "p1",
                    "delta": delta
                }
            })
            .to_string();
            apply_event(RawEvent { event: String::new(), data: frame }, &mut view);
        }
        let streamed = part_text_of(&view, "m1", "p1");
        if stream_delta_red() {
            assert_eq!(streamed, "A", "RED: only the first reasoning chunk kept (counterfactual)");
            return;
        }
        assert_eq!(streamed, "AB");
        let ended = serde_json::json!({
            "id": "q3",
            "type": "session.next.reasoning.ended",
            "data": {
                "sessionID": "ses_x", "message_id": "m1", "part_id": "p1",
                "text": "AB done"
            }
        })
        .to_string();
        apply_event(RawEvent { event: String::new(), data: ended }, &mut view);
        assert_eq!(
            part_text_of(&view, "m1", "p1"),
            "AB done",
            "reasoning ended full snapshot settles"
        );
    }

    // ---- CONTRACT B5: terminal reason display (context overflow / failed /
    // interrupted / completed; native `session.terminal` + compat `session.idle`
    // terminal payload) -----------------------------------------------------

    fn error_part_texts(view: &ViewState) -> Vec<String> {
        view.transcript
            .messages
            .iter()
            .flat_map(|m| m.parts.iter())
            .filter(|p| p.kind == crate::ui::transcript::PartKind::Error)
            .map(|p| p.text.clone())
            .collect()
    }

    #[test]
    fn terminal_same_id_dedupes_legacy_idle_after_canonical() {
        // 2026-12-29: with `k:{type}:{id}` the bridge emits session.terminal +
        // compat session.idle (and session.status + legacy session.idle) for the
        // same event_id. A failed turn must print ONE error line, not 2-3.
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"busy"}}"#,
        );
        // canonical session.terminal for event ev-1 (failed)
        apply(
            &mut view,
            r#"{"type":"session.terminal","event_id":"ev-1","id":"ev-1","data":{"sessionID":"ses_x","event_id":"ev-1","reason":"failed","error_code":"model_http_400"}}"#,
        );
        // compat session.idle carrying the same event id -> redundant, must drop
        apply(
            &mut view,
            r#"{"type":"session.idle","event_id":"ev-1","id":"ev-1","source_type":"session.terminal","data":{"sessionID":"ses_x","event_id":"ev-1","reason":"failed","error_code":"model_http_400"}}"#,
        );
        let errors = error_part_texts(&view);
        assert_eq!(
            errors.len(),
            1,
            "same-id legacy idle must not add a second error line: {errors:?}"
        );
        assert!(errors[0].contains("回合失败"), "got={:?}", errors[0]);
    }

    #[test]
    fn terminal_different_id_still_prints() {
        // A genuinely different terminal event (different id) must still render.
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"busy"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.terminal","event_id":"ev-1","id":"ev-1","data":{"sessionID":"ses_x","event_id":"ev-1","reason":"failed","error_code":"model_http_400"}}"#,
        );
        // A new user turn re-opens the turn; then busy + terminal with another id.
        apply(
            &mut view,
            r#"{"type":"message.user","data":{"sessionID":"ses_x","text":"next"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"busy"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.terminal","event_id":"ev-2","id":"ev-2","data":{"sessionID":"ses_x","event_id":"ev-2","reason":"failed","error_code":"model_http_400"}}"#,
        );
        let errors = error_part_texts(&view);
        assert_eq!(errors.len(), 2, "distinct event ids both render: {errors:?}");
    }

    #[test]
    fn step_ended_is_silent_but_step_failed_is_visible() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_t".into());
        apply(
            &mut view,
            r#"{"type":"session.next.step.ended","data":{"sessionID":"ses_t","tokens":{"input":10},"finish":"stop"}}"#,
        );
        assert!(
            !all_visible_text(&view).contains("session.next.step.ended"),
            "step.ended must stay silent: {:?}",
            all_visible_text(&view)
        );
        // step.failed maps to an error in sse_mapper; it must leave a trace.
        apply(
            &mut view,
            r#"{"type":"session.next.step.failed","data":{"sessionID":"ses_t","message":"provider timeout"}}"#,
        );
        let combined = all_visible_text(&view) + &error_part_texts(&view).join(" ");
        assert!(
            combined.contains("provider timeout") || combined.contains("session.next.step.failed"),
            "step.failed must remain visible: {combined:?}"
        );
    }

    fn all_visible_text(view: &ViewState) -> String {
        view.transcript
            .messages
            .iter()
            .flat_map(|m| m.parts.iter())
            .map(|p| p.text.as_str())
            .collect::<Vec<_>>()
            .join("\n")
    }

    #[test]
    fn terminal_context_overflow_failed_shows_actionable_error_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"busy"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.terminal","data":{"session_id":"ses_x","reason":"failed","error_code":"model_context_overflow","error_details":{"category":"context_overflow","message":"This model's maximum context length is 1048576 tokens.\nPlease reduce the length of the messages.","prompt_tokens":950000,"limit_context":1048576}}}"#,
        );
        let errors = error_part_texts(&view);
        let joined = errors.join(" | ");
        let banner = view.error_banner.clone();
        if red("TUI_TERM_REASON_RED") {
            assert!(
                banner.is_none() && errors.is_empty(),
                "RED: terminal reason must stay silent (counterfactual), errors={errors:?} banner={banner:?}"
            );
        } else {
            assert!(!view.busy, "terminal must still close the turn");
            assert!(
                joined.contains("上下文已超出模型上限")
                    && joined.contains("model_context_overflow"),
                "overflow must show actionable text with original code, got={joined:?}"
            );
            assert!(
                joined.contains("请压缩上下文或新建会话"),
                "actionable guidance missing, got={joined:?}"
            );
            assert!(
                !joined.contains("回合中断") && !joined.contains("会话错误"),
                "overflow must not be a generic error/interrupt, got={joined:?}"
            );
            assert!(
                errors.iter().all(|e| !e.contains('\n') && !e.contains('\r')),
                "overflow line must be single-line, errors={errors:?}"
            );
            let b = banner.expect("error_banner must be set on overflow");
            assert!(b.contains("model_context_overflow"), "banner={b:?}");
            assert!(
                !b.contains('\n') && !b.contains('\r'),
                "banner must be single-line: {b:?}"
            );
        }
    }

    #[test]
    fn terminal_generic_failed_shows_explicit_reason_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"busy"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.terminal","data":{"session_id":"ses_x","reason":"failed","error_code":"model_http_400","error_details":{"message":"Bad Request: invalid parameter\nline two"}}}"#,
        );
        let errors = error_part_texts(&view);
        let joined = errors.join(" | ");
        let banner = view.error_banner.clone();
        if red("TUI_TERM_REASON_RED") {
            assert!(
                banner.is_none() && errors.is_empty(),
                "RED: generic failed must stay silent (counterfactual), errors={errors:?} banner={banner:?}"
            );
        } else {
            assert!(
                joined.contains("model_http_400"),
                "failed line must carry error_code, got={joined:?}"
            );
            assert!(
                joined.contains("回合失败"),
                "failed line must say 回合失败, got={joined:?}"
            );
            assert!(
                joined.contains("Bad Request: invalid parameter"),
                "failed line should keep detail summary, got={joined:?}"
            );
            assert!(
                errors.iter().all(|e| !e.contains('\n') && !e.contains('\r')),
                "failed line single-line, errors={errors:?}"
            );
            let b = banner.expect("banner set on failed");
            assert!(b.contains("model_http_400"), "banner={b:?}");
            assert!(
                !b.contains('\n') && !b.contains('\r'),
                "banner single-line: {b:?}"
            );
        }
    }

    #[test]
    fn terminal_interrupted_marks_assistant_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"busy"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","delta":"partial"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.terminal","data":{"session_id":"ses_x","reason":"interrupted","error_code":null}}"#,
        );
        let marked = view.transcript.messages.iter().any(|m| {
            m.role == crate::ui::transcript::MsgRole::Assistant && m.interrupted
        });
        let errors = error_part_texts(&view);
        if red("TUI_TERM_REASON_RED") {
            assert!(
                !marked,
                "RED: interrupted must not mark the assistant (counterfactual)"
            );
        } else {
            assert!(
                marked,
                "interrupted terminal must mark the latest assistant message"
            );
            assert!(
                errors.is_empty(),
                "interrupted with assistant must not add error noise: {errors:?}"
            );
            let rows = view.transcript.logical_rows();
            assert!(
                rows.iter().any(|r| r.contains("interrupted")),
                "interrupted marker row expected, rows={rows:?}"
            );
            let joined = all_visible_text(&view);
            assert!(
                !joined.contains("回合失败"),
                "interrupted must not lie as failed: {joined:?}"
            );
        }
    }

    #[test]
    fn terminal_interrupted_without_assistant_pushes_fallback_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.terminal","data":{"session_id":"ses_x","reason":"interrupted"}}"#,
        );
        let errors = error_part_texts(&view);
        let joined = errors.join(" | ");
        if red("TUI_TERM_REASON_RED") {
            assert!(
                errors.is_empty(),
                "RED: interrupted without assistant must be silent (counterfactual), errors={errors:?}"
            );
        } else {
            assert!(
                joined.contains("回合被中断（interrupted）"),
                "fallback line expected, got={joined:?}"
            );
            assert!(
                !joined.contains("回合失败") && !joined.contains("completed"),
                "must not lie completed/failed: {joined:?}"
            );
        }
    }

    #[test]
    fn terminal_interrupted_new_turn_without_assistant_does_not_mark_previous_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        // Previous turn: user -> assistant -> completed terminal.
        apply(
            &mut view,
            r#"{"type":"message.user","data":{"sessionID":"ses_x","text":"first turn"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"m_old","part_id":"p_old","delta":"old reply"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.terminal","data":{"session_id":"ses_x","reason":"completed"}}"#,
        );
        // New turn opens with a user frame; no assistant frame yet.
        apply(
            &mut view,
            r#"{"type":"message.user","data":{"sessionID":"ses_x","text":"second turn"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"busy"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.terminal","data":{"session_id":"ses_x","reason":"interrupted"}}"#,
        );

        let old_interrupted = view
            .transcript
            .messages
            .iter()
            .find(|m| m.id == "m_old")
            .map(|m| m.interrupted)
            .unwrap_or(false);
        let errors = error_part_texts(&view);
        let joined = errors.join(" | ");
        let rows = view.transcript.logical_rows();

        if red("TUI_TERM_TURN_RED") {
            assert!(
                old_interrupted && errors.is_empty(),
                "RED: previous-turn assistant must be wrongly marked and no fallback line (counterfactual), old_interrupted={old_interrupted} errors={errors:?}"
            );
        } else {
            assert!(
                !old_interrupted,
                "previous-turn assistant must NOT be marked interrupted by a new turn"
            );
            assert!(
                joined.contains("回合被中断（interrupted）"),
                "current turn without assistant must push fallback line, errors={errors:?}"
            );
            assert!(
                rows.iter().any(|r| r.contains("回合被中断（interrupted）")),
                "fallback row expected, rows={rows:?}"
            );
            let joined_all = all_visible_text(&view);
            assert!(
                !joined_all.contains("回合失败") && !joined_all.contains("completed"),
                "interrupted must not lie completed/failed: {joined_all:?}"
            );
        }
    }

    #[test]
    fn terminal_interrupted_marks_last_assistant_of_current_turn() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"message.user","data":{"sessionID":"ses_x","text":"turn"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"m_a","part_id":"pa","delta":"tool round 1"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"m_b","part_id":"pb","delta":"tool round 2"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.terminal","data":{"session_id":"ses_x","reason":"interrupted"}}"#,
        );
        let interrupted_of = |id: &str| {
            view.transcript
                .messages
                .iter()
                .find(|m| m.id == id)
                .map(|m| m.interrupted)
                .unwrap_or(false)
        };
        assert!(
            interrupted_of("m_b"),
            "the last assistant of the current turn must be marked interrupted"
        );
        assert!(
            !interrupted_of("m_a"),
            "an earlier assistant of the current turn stays unmarked"
        );
        assert!(
            error_part_texts(&view).is_empty(),
            "current turn has an assistant, so no fallback line is needed"
        );
    }

    #[test]
    fn terminal_completed_adds_no_error_noise_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.status","data":{"sessionID":"ses_x","status":"busy"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","delta":"done ok"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.terminal","data":{"session_id":"ses_x","reason":"completed"}}"#,
        );
        let errors = error_part_texts(&view);
        let banner = view.error_banner.clone();
        if red("TUI_TERM_REASON_RED") {
            assert!(
                !errors.is_empty() || banner.is_some(),
                "RED: completed must add error noise (counterfactual), errors={errors:?} banner={banner:?}"
            );
        } else {
            assert!(
                errors.is_empty(),
                "completed must not add error lines: {errors:?}"
            );
            assert!(
                banner.is_none(),
                "completed must not set error_banner: {banner:?}"
            );
            let rows = view.transcript.logical_rows();
            assert!(
                rows.iter().any(|r| r.contains("done ok")),
                "content preserved: {rows:?}"
            );
            assert!(
                !rows.iter().any(|r| r.contains('\u{2717}')
                    || r.contains("上下文已超出")
                    || r.contains("回合失败")),
                "no error noise rows on completed: {rows:?}"
            );
        }
    }

    #[test]
    fn compat_idle_terminal_payload_context_overflow_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{
              "id":"evt_term_0005",
              "type":"session.idle",
              "source_type":"session.terminal",
              "sessionID":"ses_x",
              "terminal_reason":"failed",
              "data":{
                "sessionID":"ses_x",
                "status":"idle",
                "terminal_reason":"failed",
                "terminal_confirmed":true,
                "terminal":{
                  "reason":"failed",
                  "error_code":"model_context_overflow",
                  "error_details":{
                    "category":"context_overflow",
                    "message":"context window exceeded\nreduce the length",
                    "prompt_tokens":960000,
                    "limit_context":1048576
                  }
                }
              }
            }"#,
        );
        let errors = error_part_texts(&view);
        let joined = errors.join(" | ");
        let banner = view.error_banner.clone();
        if red("TUI_TERM_REASON_RED") {
            assert!(
                banner.is_none() && errors.is_empty(),
                "RED: compat idle terminal payload must stay silent (counterfactual), errors={errors:?} banner={banner:?}"
            );
        } else {
            assert!(!view.busy && view.turn_closed, "compat idle still closes the turn");
            assert!(
                joined.contains("上下文已超出模型上限")
                    && joined.contains("model_context_overflow"),
                "compat overflow must show actionable text with original code, got={joined:?}"
            );
            assert!(
                errors.iter().all(|e| !e.contains('\n') && !e.contains('\r')),
                "compat overflow line must be single-line, errors={errors:?}"
            );
            let b = banner.expect("compat overflow must set error_banner");
            assert!(b.contains("model_context_overflow"), "banner={b:?}");
            assert!(
                !b.contains('\n') && !b.contains('\r'),
                "banner must be single-line: {b:?}"
            );
        }
    }

    #[test]
    fn compat_idle_terminal_payload_completed_no_noise_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.idle","source_type":"session.terminal","sessionID":"ses_x","terminal_reason":"completed","data":{"sessionID":"ses_x","status":"idle","terminal_reason":"completed","terminal":{"reason":"completed","error_code":null,"error_details":null}}}"#,
        );
        let errors = error_part_texts(&view);
        let banner = view.error_banner.clone();
        if red("TUI_TERM_REASON_RED") {
            assert!(
                !errors.is_empty() || banner.is_some(),
                "RED: compat completed must add noise (counterfactual), errors={errors:?} banner={banner:?}"
            );
        } else {
            assert!(
                errors.is_empty(),
                "compat completed must not add error lines: {errors:?}"
            );
            assert!(
                banner.is_none(),
                "compat completed must not set error_banner: {banner:?}"
            );
            assert!(view.turn_closed, "compat completed still closes the turn");
        }
    }

    #[test]
    fn compat_idle_terminal_payload_interrupted_marks_assistant_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        apply(
            &mut view,
            r#"{"type":"session.next.text.delta","data":{"sessionID":"ses_x","message_id":"m1","part_id":"p1","delta":"partial"}}"#,
        );
        apply(
            &mut view,
            r#"{"type":"session.idle","source_type":"session.terminal","sessionID":"ses_x","terminal_reason":"interrupted","data":{"sessionID":"ses_x","status":"idle","terminal_reason":"interrupted","terminal":{"reason":"interrupted","error_code":null}}}"#,
        );
        let marked = view.transcript.messages.iter().any(|m| {
            m.role == crate::ui::transcript::MsgRole::Assistant && m.interrupted
        });
        if red("TUI_TERM_REASON_RED") {
            assert!(
                !marked,
                "RED: compat interrupted must not mark the assistant (counterfactual)"
            );
        } else {
            assert!(
                marked,
                "compat interrupted must mark the latest assistant message"
            );
            let rows = view.transcript.logical_rows();
            assert!(
                rows.iter().any(|r| r.contains("interrupted")),
                "interrupted marker row expected, rows={rows:?}"
            );
        }
    }
}
