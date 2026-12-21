//! Conversation model + tolerant streaming aggregation.
//!
//! The transcript is a `Timeline` of messages, each holding ordered parts. A
//! streamed reply is aggregated **in place**: successive `delta` frames append
//! to the same part's text (so the part grows as one block, never one new line
//! per frame), and a `settle` frame replaces that part's text with the
//! server-side full text. Unknown/missing ids degrade gracefully.
//!
//! Rendering to display rows keeps the previous `window` / `tail_window` shape
//! (logical lines wrapped to terminal width at draw time) so a resize never
//! mutates stored history.

use std::collections::HashMap;

use ratatui::style::{Modifier, Style};
use unicode_segmentation::UnicodeSegmentation;
use ratatui::text::{Line, Span};

use crate::ui::cjk;
use crate::ui::markdown::{self, MdRow};
use crate::ui::theme::Theme;

// W7R: all output truncation/fold caps were removed per the human ruling
// "输出不允许有上限，工具不允许有上限。解除掉。" Every part (assistant text,
// reasoning, tool output) is now rendered in full. Correctness cleaning —
// control-byte sanitising, display-width wrapping, wide-glyph alignment —
// stays in place; that is not a cap.

/// Per-frame render toggles retained only for source compatibility.
///
/// Since W7R there is nothing to expand: the flags are inert and every part is
/// always rendered in full. Kept so `layout.rs` (owned by another leaf) still
/// compiles while its Ctrl-O / Ctrl-R bindings are retired.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct RenderOpts {
    pub expand_reasoning: bool,
    pub expand_tools: bool,
}

/// One occurrence of a search query inside a **styled logical line**.
///
/// `line` indexes `styled_logical_lines_opts` (the same coordinate space the
/// scroll offset uses), `start` / `len` are **char** offsets (CJK is one char,
/// never a byte) so wrapping and display width stay untouched.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct SearchMatch {
    pub line: usize,
    pub start: usize,
    pub len: usize,
}

/// In-session transcript search state. Lives on the view so the renderer can
/// highlight without re-running the search.
#[derive(Debug, Clone, Default)]
pub struct SearchState {
    /// The bottom search line is open and owns the keyboard.
    pub active: bool,
    pub query: String,
    pub matches: Vec<SearchMatch>,
    /// Index into `matches` (0-based); `status_text` renders it 1-based.
    pub current: usize,
    /// Scroll position captured when the search line opened; restored on Esc.
    pub saved_follow: bool,
    pub saved_offset: usize,
}

impl SearchState {
    pub fn has_query(&self) -> bool {
        !self.query.is_empty()
    }

    pub fn count(&self) -> usize {
        self.matches.len()
    }

    /// Human-readable match counter (`匹配 3/12`, `无匹配`, `空查询`).
    pub fn status_text(&self) -> String {
        if !self.has_query() {
            return "空查询".to_string();
        }
        if self.matches.is_empty() {
            "无匹配".to_string()
        } else {
            format!("匹配 {}/{}", self.current.min(self.matches.len() - 1) + 1, self.matches.len())
        }
    }

    pub fn current_line(&self) -> Option<usize> {
        self.matches.get(self.current).map(|m| m.line)
    }

    /// Advance to the next match, wrapping around. Returns the target line.
    pub fn next(&mut self) -> Option<usize> {
        if self.matches.is_empty() {
            return None;
        }
        self.current = (self.current + 1) % self.matches.len();
        self.current_line()
    }

    /// Step to the previous match, wrapping around. Returns the target line.
    pub fn prev(&mut self) -> Option<usize> {
        if self.matches.is_empty() {
            return None;
        }
        self.current = if self.current == 0 {
            self.matches.len() - 1
        } else {
            self.current - 1
        };
        self.current_line()
    }

    pub fn clear(&mut self) {
        self.active = false;
        self.query.clear();
        self.matches.clear();
        self.current = 0;
    }
}

/// Case-insensitive, char-indexed substring search. `start` / `len` are char
/// offsets into `text`; non-overlapping occurrences are returned in order.
pub fn find_matches(text: &str, query: &str) -> Vec<(usize, usize)> {
    let q: Vec<char> = query.chars().map(lower_char).collect();
    if q.is_empty() {
        return Vec::new();
    }
    let t: Vec<char> = text.chars().map(lower_char).collect();
    let mut out = Vec::new();
    let mut i = 0usize;
    while i + q.len() <= t.len() {
        if t[i..i + q.len()] == q[..] {
            out.push((i, q.len()));
            i += q.len();
        } else {
            i += 1;
        }
    }
    out
}

/// Per-char lowercase that never changes the char count (CJK and most scripts
/// are unchanged); used so offsets map straight back into the original text.
fn lower_char(c: char) -> char {
    c.to_lowercase().next().unwrap_or(c)
}

/// Concatenated visible text of one styled line (styles ignored).
pub fn line_text(line: &Line<'static>) -> String {
    let mut s = String::new();
    for span in &line.spans {
        s.push_str(span.content.as_ref());
    }
    s
}

/// Search the whole retained transcript (no cap) across every message / part.
pub fn search_transcript(
    transcript: &Transcript,
    theme: &Theme,
    opts: RenderOpts,
    query: &str,
    width: Option<usize>,
) -> Vec<SearchMatch> {
    let query = cjk::normalize_visible(query);
    if query.is_empty() {
        return Vec::new();
    }
    let mut out = Vec::new();
    for (line_idx, line) in transcript
        .styled_logical_lines_opts(theme, opts, width)
        .iter()
        .enumerate()
    {
        for (start, len) in find_matches(&line_text(line), &query) {
            out.push(SearchMatch {
                line: line_idx,
                start,
                len,
            });
        }
    }
    out
}

#[derive(Clone, Copy)]
struct SearchOverlay<'a> {
    matches: &'a [SearchMatch],
    current: usize,
    theme: &'a Theme,
}

/// Rebuild one styled line with matched char ranges recoloured. Characters,
/// span order and therefore display width / wrapping are preserved exactly;
/// only styles change. The current match uses `accent`, other hits use
/// `selection_bg`.
fn highlight_line(
    line: &Line<'static>,
    line_idx: usize,
    matches: &[SearchMatch],
    current: usize,
    theme: &Theme,
) -> Line<'static> {
    let mut chars: Vec<char> = Vec::new();
    let mut styles: Vec<Style> = Vec::new();
    for span in &line.spans {
        for ch in span.content.chars() {
            chars.push(ch);
            styles.push(span.style);
        }
    }
    if chars.is_empty() {
        return line.clone();
    }
    let mut kind = vec![0u8; chars.len()];
    let mut touched = false;
    for (gi, m) in matches.iter().enumerate() {
        if m.line != line_idx {
            continue;
        }
        let k = if gi == current { 2u8 } else { 1u8 };
        let end = (m.start + m.len).min(chars.len());
        if m.start < end {
            touched = true;
            for slot in kind.iter_mut().take(end).skip(m.start) {
                if k > *slot {
                    *slot = k;
                }
            }
        }
    }
    if !touched {
        return line.clone();
    }
    let hit_style = |base: Style, k: u8| -> Style {
        if k == 2 {
            base.bg(theme.accent())
                .fg(theme.bg())
                .add_modifier(Modifier::BOLD)
        } else {
            base.bg(theme.selection_bg())
        }
    };
    let mut spans: Vec<Span<'static>> = Vec::new();
    let mut run_start = 0usize;
    for i in 1..=chars.len() {
        let boundary = i == chars.len()
            || kind[i] != kind[i - 1]
            || styles[i] != styles[i - 1];
        if boundary {
            let text: String = chars[run_start..i].iter().collect();
            let base = styles[run_start];
            let style = if kind[run_start] == 0 {
                base
            } else {
                hit_style(base, kind[run_start])
            };
            spans.push(Span::styled(text, style));
            run_start = i;
        }
    }
    Line::from(spans)
}

/// The semantic kind of a message part. Drives prefixing / grouping.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PartKind {
    User,
    Assistant,
    Reasoning,
    Tool,
    System,
    Error,
}

impl Default for PartKind {
    fn default() -> Self {
        PartKind::Assistant
    }
}

/// Message author / role.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum MsgRole {
    User,
    Assistant,
    System,
}

impl Default for MsgRole {
    fn default() -> Self {
        MsgRole::Assistant
    }
}

/// One ordered piece of a message (text block, reasoning, tool call, …).
#[derive(Debug, Clone, Default)]
pub struct Part {
    pub id: String,
    pub kind: PartKind,
    pub text: String,
    pub tool_name: Option<String>,
    pub tool_state: Option<String>,
    /// JSON text of the tool's input arguments (grep pattern / glob path / url /
    /// query …). Add-only: absent when the frame/history did not carry it.
    pub tool_input: Option<String>,
    /// Tool call id (cross-path alias: live frames may be keyed by callID while
    /// history parts carry the kernel part id). `None` for non-tool parts.
    pub call_id: Option<String>,
    /// True when this part's text came from a complete history snapshot; a late
    /// live replay of the same tool output must not append a duplicate copy.
    pub hydrated: bool,
}

impl Part {
    pub fn new(kind: PartKind, text: impl Into<String>) -> Self {
        Part {
            kind,
            text: text.into(),
            ..Default::default()
        }
    }
}

/// One message (a user turn, an assistant turn, or a local system note).
#[derive(Debug, Clone, Default)]
pub struct Message {
    pub id: String,
    pub role: MsgRole,
    pub parts: Vec<Part>,
    pub model: Option<String>,
    pub mode: Option<String>,
    pub duration_ms: Option<u64>,
    pub interrupted: bool,
    pub error: Option<String>,
    /// True when the message was created/populated by history hydration. Used
    /// to keep the timeline in canonical order (history region before live-only
    /// content) while still appending newer history pages after older ones.
    pub from_history: bool,
}

/// Append-only, id-indexed conversation timeline.
#[derive(Debug, Clone, Default)]
pub struct Transcript {
    pub messages: Vec<Message>,
    msg_index: HashMap<String, usize>,
    /// Part identity index scoped by `(message_id, part_id)` so identical part
    /// ids in different messages never collide.
    part_index: HashMap<(String, String), (usize, usize)>,
    /// Tool alias index scoped by `(message_id, call_id)` so a live tool frame
    /// (keyed by callID / bridge partID) and a history tool part (keyed by the
    /// kernel part id) converge onto the same block.
    tool_call_index: HashMap<(String, String), (usize, usize)>,
    seq: u64,
    /// Bumped on every mutation; useful for diagnostics / future render caching.
    pub revision: u64,
}

fn is_terminal_tool_state(s: &str) -> bool {
    let low = s.to_ascii_lowercase();
    low.contains("complet")
        || low.contains("done")
        || low.contains("success")
        || low.contains("error")
        || low.contains("fail")
}

impl Transcript {
    fn touch(&mut self) {
        self.revision = self.revision.wrapping_add(1);
    }

    // ---- message / part resolution -------------------------------------------

    /// Resolve (and create if needed) the message a frame belongs to.
    ///
    /// * `Some(id)` reuses the indexed message, creating it on first sight.
    /// * `None` coalesces into the *last* message of the same role so a stream
    ///   with missing ids still grows one block instead of one line per frame.
    ///
    /// `allow_real_fold` (R1 hardening): when a frame has **no** message id, it
    /// may only be folded into the last same-role message if that message is a
    /// synthetic one (id starts with `__`) — i.e. it belongs to an id-less
    /// stream. Coalescing into a message that carries a **real** kernel id would
    /// fold one turn's (possibly late/old) content into another turn's keyed
    /// message. Content writers (`append_delta` / `settle_part`) pass `false` so
    /// such a frame is isolated into a fresh synthetic message instead; tool /
    /// error writers pass `true` to keep attaching to the current assistant
    /// message (tools are additionally idempotent via a global `tool:{cid}` key).
    fn ensure_message(&mut self, id: Option<&str>, role: MsgRole, allow_real_fold: bool) -> usize {
        if let Some(id) = id {
            if !id.is_empty() {
                if let Some(&i) = self.msg_index.get(id) {
                    return i;
                }
            }
        } else if let Some(last) = self.messages.len().checked_sub(1) {
            if self.messages[last].role == role
                && (allow_real_fold || self.messages[last].id.starts_with("__"))
            {
                return last;
            }
        }
        self.seq += 1;
        let mid = match id {
            Some(s) if !s.is_empty() => s.to_string(),
            _ => format!("__m{}", self.seq),
        };
        let idx = self.messages.len();
        self.messages.push(Message {
            id: mid.clone(),
            role,
            ..Default::default()
        });
        if !mid.starts_with("__") {
            self.msg_index.insert(mid, idx);
        }
        idx
    }

    /// Resolve (and create if needed) the part inside `msg_idx`.
    ///
    /// When a keyed part id first appears after an anonymous part of the same
    /// kind already exists (e.g. a `message.assistant` snapshot then a
    /// `part.text` with a `part_id`), the anonymous part is adopted and re-keyed
    /// so the two shapes converge into ONE block instead of duplicating text.
    fn ensure_part(
        &mut self,
        msg_idx: usize,
        part_id: Option<&str>,
        kind: PartKind,
    ) -> (usize, usize) {
        match part_id {
            Some(pid) if !pid.is_empty() => {
                let msg_key = self.messages[msg_idx].id.clone();
                let scoped = (msg_key, pid.to_string());
                if let Some(&(mi, pi)) = self.part_index.get(&scoped) {
                    return (mi, pi);
                }
                if let Some(pi) = self.messages[msg_idx]
                    .parts
                    .iter()
                    .rposition(|p| p.kind == kind && p.id.starts_with("__"))
                {
                    let pid = pid.to_string();
                    self.messages[msg_idx].parts[pi].id = pid.clone();
                    self.part_index
                        .insert((self.messages[msg_idx].id.clone(), pid), (msg_idx, pi));
                    return (msg_idx, pi);
                }
                let pid = pid.to_string();
                let pi = self.messages[msg_idx].parts.len();
                self.messages[msg_idx].parts.push(Part {
                    id: pid.clone(),
                    kind,
                    ..Default::default()
                });
                self.part_index
                    .insert((self.messages[msg_idx].id.clone(), pid), (msg_idx, pi));
                (msg_idx, pi)
            }
            _ => {
                if let Some(pi) = self.messages[msg_idx]
                    .parts
                    .iter()
                    .rposition(|p| p.kind == kind)
                {
                    return (msg_idx, pi);
                }
                self.seq += 1;
                let pid = format!("__p{}", self.seq);
                let pi = self.messages[msg_idx].parts.len();
                self.messages[msg_idx].parts.push(Part {
                    id: pid,
                    kind,
                    ..Default::default()
                });
                (msg_idx, pi)
            }
        }
    }

    // ---- content writers ------------------------------------------------------

    /// Append a local/system note (banner, error hint, command output). Always a
    /// fresh block so ordering with streamed content stays intuitive.
    pub fn push_text(&mut self, text: &str) {
        self.seq += 1;
        self.messages.push(Message {
            id: format!("__sys{}", self.seq),
            role: MsgRole::System,
            parts: vec![Part::new(PartKind::System, text.to_string())],
            ..Default::default()
        });
        self.touch();
    }

    /// Append a visible user turn (deduped if it is byte-identical to the last
    /// user turn, so a local echo + a server `message.user` do not double).
    pub fn push_user(&mut self, text: &str) {
        self.push_user_with_id(text, None);
    }

    /// Append a visible user turn, optionally adopting the server message id.
    ///
    /// Deduped against the last user turn when the text is byte-identical (local
    /// echo + server `message.user`). On that dedupe a **real** `message_id`
    /// (non-empty and not a synthetic `__userN` id) replaces the local synthetic
    /// id — otherwise the synthetic id would later be sent to the kernel as a
    /// `/fork` `messageID` and rejected.
    pub fn push_user_with_id(&mut self, text: &str, message_id: Option<&str>) {
        let real_id = message_id
            .map(str::trim)
            .filter(|id| !id.is_empty() && !is_synthetic_user_id(id));
        if let Some(last_idx) = self.messages.len().checked_sub(1) {
            if self.messages[last_idx].role == MsgRole::User {
                if let Some(p) = self.messages[last_idx].parts.first() {
                    if p.text == text {
                        if let Some(rid) = real_id {
                            let old = self.messages[last_idx].id.clone();
                            if old != rid && is_synthetic_user_id(&old) {
                                self.msg_index.remove(&old);
                                self.messages[last_idx].id = rid.to_string();
                                self.msg_index.insert(rid.to_string(), last_idx);
                                self.touch();
                            }
                        }
                        return;
                    }
                }
            }
        }
        self.seq += 1;
        let id = real_id
            .map(|s| s.to_string())
            .unwrap_or_else(|| format!("__user{}", self.seq));
        let idx = self.messages.len();
        self.messages.push(Message {
            id: id.clone(),
            role: MsgRole::User,
            parts: vec![Part::new(PartKind::User, text.to_string())],
            ..Default::default()
        });
        if !is_synthetic_user_id(&id) {
            self.msg_index.insert(id, idx);
        }
        self.touch();
    }

    /// Append streamed text to a part (creating it if needed). Same part id ⇒
    /// one growing block.
    pub fn append_delta(
        &mut self,
        message_id: Option<&str>,
        part_id: Option<&str>,
        role: MsgRole,
        kind: PartKind,
        delta: &str,
    ) {
        if delta.is_empty() {
            return;
        }
        let mi = self.ensure_message(message_id, role, false);
        let (mi, pi) = self.ensure_part(mi, part_id, kind);
        self.messages[mi].parts[pi].text.push_str(delta);
        self.touch();
    }

    /// Replace a part's text with the server-side full text (settlement).
    ///
    /// R2 stale guard (INV-1 / INV-8 "only advance, never regress"): an already
    /// streamed part must never be shrunk by a late, shorter full-text
    /// settlement. When the incoming `full` is shorter (by bytes) than the text
    /// already on screen, the settlement is dropped. Equal-length corrections
    /// and normal growth are allowed. This centralises the guard for the
    /// assistant-envelope and part-settlement branches, which previously had
    /// none (only the delta branches compared lengths).
    pub fn settle_part(
        &mut self,
        message_id: Option<&str>,
        part_id: Option<&str>,
        role: MsgRole,
        kind: PartKind,
        full: &str,
    ) {
        let mi = self.ensure_message(message_id, role, false);
        let (mi, pi) = self.ensure_part(mi, part_id, kind);
        if self.messages[mi].parts[pi].text.len() > full.len() {
            return;
        }
        self.messages[mi].parts[pi].text = full.to_string();
        self.touch();
    }

    /// Insert (or replace) a part with **explicit** message/part ids, indexing
    /// both so a later duplicate is recognised. Used by history hydration so a
    /// hydrated part and a live part sharing `(message_id, part_id)` converge
    /// onto the same block. Unlike `settle_part`, the ids are always keyed
    /// (even anonymous-looking keys), which avoids re-creating a synthetic
    /// message once per part during a rebuild.
    pub fn insert_part(
        &mut self,
        message_id: &str,
        part_id: &str,
        role: MsgRole,
        kind: PartKind,
        text: &str,
        tool_name: Option<&str>,
        tool_state: Option<&str>,
        tool_input: Option<&str>,
    ) {
        self.insert_part_with_call(
            message_id,
            part_id,
            None,
            role,
            kind,
            text,
            tool_name,
            tool_state,
            tool_input,
        );
    }

    /// Like [`Transcript::insert_part`] but also carries the tool call id so a
    /// history tool part (kernel part id) and a live tool frame (possibly keyed
    /// by callID) converge onto the same part via the `(message_id, call_id)`
    /// alias index. History hydration marks the owning message `from_history`.
    #[allow(clippy::too_many_arguments)]
    pub fn insert_part_with_call(
        &mut self,
        message_id: &str,
        part_id: &str,
        call_id: Option<&str>,
        role: MsgRole,
        kind: PartKind,
        text: &str,
        tool_name: Option<&str>,
        tool_state: Option<&str>,
        tool_input: Option<&str>,
    ) {
        self.insert_part_impl(
            message_id,
            part_id,
            call_id,
            role,
            kind,
            text,
            tool_name,
            tool_state,
            tool_input,
            true,
        );
    }

    /// Insert/replace a **live** part while rebuilding a merged transcript: same
    /// identity/dedupe handling but the part is not marked hydrated and a newly
    /// created message stays in the live region (`from_history = false`).
    #[allow(clippy::too_many_arguments)]
    pub fn insert_live_part_with_call(
        &mut self,
        message_id: &str,
        part_id: &str,
        call_id: Option<&str>,
        role: MsgRole,
        kind: PartKind,
        text: &str,
        tool_name: Option<&str>,
        tool_state: Option<&str>,
        tool_input: Option<&str>,
    ) {
        self.insert_part_impl(
            message_id,
            part_id,
            call_id,
            role,
            kind,
            text,
            tool_name,
            tool_state,
            tool_input,
            false,
        );
    }

    #[allow(clippy::too_many_arguments)]
    fn insert_part_impl(
        &mut self,
        message_id: &str,
        part_id: &str,
        call_id: Option<&str>,
        role: MsgRole,
        kind: PartKind,
        text: &str,
        tool_name: Option<&str>,
        tool_state: Option<&str>,
        tool_input: Option<&str>,
        hydrated: bool,
    ) {
        let cid = call_id.map(str::trim).filter(|s| !s.is_empty());
        let mi = if !message_id.is_empty() {
            if let Some(&i) = self.msg_index.get(message_id) {
                if hydrated {
                    self.messages[i].from_history = true;
                }
                i
            } else {
                self.seq += 1;
                let idx = self.messages.len();
                self.messages.push(Message {
                    id: message_id.to_string(),
                    role,
                    from_history: hydrated,
                    ..Default::default()
                });
                self.msg_index.insert(message_id.to_string(), idx);
                idx
            }
        } else {
            self.ensure_message(None, role, true)
        };
        let msg_key = self.messages[mi].id.clone();

        let (mi, pi) = if !part_id.is_empty() {
            let scoped = (msg_key.clone(), part_id.to_string());
            if let Some(&(mi0, pi0)) = self.part_index.get(&scoped) {
                (mi0, pi0)
            } else if let Some(alias) = cid
                .and_then(|c| self.tool_call_index.get(&(msg_key.clone(), c.to_string())))
                .copied()
            {
                // A live part for the same (message, call) already exists under a
                // different id shape: re-key it to the incoming native part id.
                let (mi0, pi0) = alias;
                let old = self.messages[mi0].parts[pi0].id.clone();
                if !old.is_empty() && old != part_id {
                    self.part_index
                        .remove(&(self.messages[mi0].id.clone(), old));
                }
                self.messages[mi0].parts[pi0].id = part_id.to_string();
                self.part_index
                    .insert(scoped.clone(), (mi0, pi0));
                (mi0, pi0)
            } else {
                let pi = self.messages[mi].parts.len();
                self.messages[mi].parts.push(Part {
                    id: part_id.to_string(),
                    kind,
                    ..Default::default()
                });
                self.part_index.insert(scoped, (mi, pi));
                (mi, pi)
            }
        } else {
            self.ensure_part(mi, None, kind)
        };

        if let Some(c) = cid {
            self.tool_call_index
                .insert((msg_key, c.to_string()), (mi, pi));
        }
        let p = &mut self.messages[mi].parts[pi];
        if let Some(c) = cid {
            p.call_id = Some(c.to_string());
        }
        p.hydrated = hydrated;
        p.text = text.to_string();
        if let Some(n) = tool_name.filter(|s| !s.is_empty()) {
            p.tool_name = Some(n.to_string());
        }
        if let Some(s) = tool_state.filter(|s| !s.is_empty()) {
            p.tool_state = Some(s.to_string());
        }
        if let Some(i) = tool_input.filter(|s| !s.is_empty()) {
            p.tool_input = Some(i.to_string());
        }
        self.touch();
    }

    /// Existing text for a (message, part) without creating anything. Used to
    /// guard against out-of-order cumulative snapshots shrinking a part.
    pub fn part_text(
        &self,
        message_id: Option<&str>,
        part_id: Option<&str>,
        role: MsgRole,
        kind: PartKind,
    ) -> Option<&str> {
        let mi = match message_id {
            Some(id) if !id.is_empty() => *self.msg_index.get(id)?,
            _ => {
                let last = self.messages.len().checked_sub(1)?;
                if self.messages[last].role != role {
                    return None;
                }
                last
            }
        };
        let msg_key = self.messages[mi].id.clone();
        let pi = match part_id {
            Some(pid) if !pid.is_empty() => self
                .part_index
                .get(&(msg_key, pid.to_string()))
                .map(|&(_, p)| p)?,
            _ => self.messages[mi].parts.iter().rposition(|p| p.kind == kind)?,
        };
        self.messages[mi].parts.get(pi).map(|p| p.text.as_str())
    }

    /// Upsert a tool call block (header + streamed output text). Legacy
    /// signature: attaches to the current assistant message and keys by the
    /// call id fallback; production live frames use
    /// [`Transcript::upsert_tool_identified`] with explicit message/part ids.
    pub fn upsert_tool(
        &mut self,
        call_id: Option<&str>,
        name: &str,
        state: Option<&str>,
        output_delta: Option<&str>,
        tool_input: Option<&str>,
    ) {
        self.upsert_tool_identified(None, None, call_id, name, state, output_delta, tool_input);
    }

    /// Upsert a tool block attached to its owning `(message_id, part_id)`.
    ///
    /// * `message_id` present ⇒ the tool part is placed in that message (never
    ///   blindly in the last assistant message).
    /// * `part_id` present ⇒ native part identity; otherwise a call-scoped
    ///   fallback key is used (still scoped by the message in the index).
    /// * `call_id` present ⇒ registered as an alias so history/live identity
    ///   shapes converge and never duplicate.
    #[allow(clippy::too_many_arguments)]
    pub fn upsert_tool_identified(
        &mut self,
        message_id: Option<&str>,
        part_id: Option<&str>,
        call_id: Option<&str>,
        name: &str,
        state: Option<&str>,
        output_delta: Option<&str>,
        tool_input: Option<&str>,
    ) {
        let real_mid = message_id.map(str::trim).filter(|s| !s.is_empty());
        let mi = self.ensure_message(real_mid, MsgRole::Assistant, true);
        let msg_key = self.messages[mi].id.clone();
        let cid = call_id.map(str::trim).filter(|s| !s.is_empty());
        let pid = part_id
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(|s| s.to_string())
            .or_else(|| cid.map(|c| format!("tool:{c}")));

        let mut loc: Option<(usize, usize)> = None;
        if let Some(pid) = &pid {
            if let Some(&l) = self.part_index.get(&(msg_key.clone(), pid.clone())) {
                loc = Some(l);
            }
        }
        if loc.is_none() {
            if let Some(c) = cid {
                if let Some(&l) = self.tool_call_index.get(&(msg_key.clone(), c.to_string())) {
                    loc = Some(l);
                }
            }
        }

        let (mi, pi) = match loc {
            Some((m, p)) => {
                // Prefer the incoming native part id when the existing part is
                // only a fallback call-keyed alias.
                if let Some(pid) = &pid {
                    let old = self.messages[m].parts[p].id.clone();
                    if old.is_empty() || (old.starts_with("tool:") && old != *pid) {
                        if !old.is_empty() {
                            self.part_index
                                .remove(&(self.messages[m].id.clone(), old));
                        }
                        self.messages[m].parts[p].id = pid.clone();
                        self.part_index
                            .insert((self.messages[m].id.clone(), pid.clone()), (m, p));
                    }
                }
                (m, p)
            }
            None => {
                let (m, p) = match pid {
                    Some(pid) => self.ensure_part(mi, Some(&pid), PartKind::Tool),
                    None => self.ensure_part(mi, None, PartKind::Tool),
                };
                (m, p)
            }
        };
        if let Some(c) = cid {
            self.tool_call_index
                .insert((self.messages[mi].id.clone(), c.to_string()), (mi, pi));
        }
        let p = &mut self.messages[mi].parts[pi];
        if let Some(c) = cid {
            p.call_id = Some(c.to_string());
        }
        if !name.is_empty() {
            p.tool_name = Some(name.to_string());
        }
        if let Some(s) = state.filter(|s| !s.is_empty()) {
            let incoming_terminal = is_terminal_tool_state(s);
            let existing_terminal = p
                .tool_state
                .as_deref()
                .map(is_terminal_tool_state)
                .unwrap_or(false);
            // A hydrated history snapshot is already terminal; a late replay of
            // an earlier running/called frame must not regress its state.
            if !(p.hydrated && existing_terminal && !incoming_terminal) {
                p.tool_state = Some(s.to_string());
            }
        }
        if let Some(d) = output_delta.filter(|s| !s.is_empty()) {
            let duplicate = p.hydrated && p.text.contains(d);
            if !duplicate {
                p.text.push_str(d);
            }
        }
        if let Some(i) = tool_input.filter(|s| !s.is_empty()) {
            p.tool_input = Some(i.to_string());
        }
        self.touch();
    }

    pub fn push_error(&mut self, text: &str) {
        let mi = self.ensure_message(None, MsgRole::Assistant, true);
        let (mi, pi) = self.ensure_part(mi, None, PartKind::Error);
        self.messages[mi].parts[pi].text = text.to_string();
        self.touch();
    }

    /// W7R: output truncation was removed, so there is nothing to expand.
    /// Returns `false` so the legacy Ctrl-O chord in `layout.rs` falls back to
    /// its pre-7Q meaning (IDE reveal) instead of acting as an expand toggle.
    pub fn has_tool_parts(&self) -> bool {
        false
    }

    /// True when any part is reasoning (Ctrl-R has something to toggle).
    pub fn has_reasoning(&self) -> bool {
        self.messages
            .iter()
            .any(|m| m.parts.iter().any(|p| p.kind == PartKind::Reasoning))
    }

    /// Mark the newest assistant message as interrupted (Esc / cancel).
    pub fn mark_interrupted(&mut self) {
        if let Some(m) = self
            .messages
            .iter_mut()
            .rev()
            .find(|m| m.role == MsgRole::Assistant)
        {
            m.interrupted = true;
        }
        self.touch();
    }

    /// Like [`Transcript::mark_interrupted`] but scoped to the current turn:
    /// only an assistant message after the last user message may be marked
    /// (never a previous turn's assistant). With no user message at all it
    /// conservatively falls back to the newest assistant. Reports whether an
    /// assistant message was marked (used for the terminal `interrupted`
    /// fallback line).
    pub fn try_mark_interrupted(&mut self) -> bool {
        let last_user = self
            .messages
            .iter()
            .rposition(|m| m.role == MsgRole::User);
        let idx = match last_user {
            Some(u) => self.messages[u + 1..]
                .iter()
                .rposition(|m| m.role == MsgRole::Assistant)
                .map(|rel| u + 1 + rel),
            None => self
                .messages
                .iter()
                .rposition(|m| m.role == MsgRole::Assistant),
        };
        if let Some(i) = idx {
            self.messages[i].interrupted = true;
            self.touch();
            true
        } else {
            false
        }
    }

    /// Set model / mode metadata on the newest assistant message (summary line).
    pub fn set_last_model(&mut self, model: Option<&str>, mode: Option<&str>) {
        if let Some(m) = self
            .messages
            .iter_mut()
            .rev()
            .find(|m| m.role == MsgRole::Assistant)
        {
            if let Some(v) = model.filter(|s| !s.is_empty()) {
                m.model = Some(v.to_string());
            }
            if let Some(v) = mode.filter(|s| !s.is_empty()) {
                m.mode = Some(v.to_string());
            }
            self.touch();
        }
    }

    /// Record the wall-clock duration of the newest assistant turn.
    pub fn set_last_duration(&mut self, ms: u64) {
        if let Some(m) = self
            .messages
            .iter_mut()
            .rev()
            .find(|m| m.role == MsgRole::Assistant)
        {
            m.duration_ms = Some(ms);
            self.touch();
        }
    }

    // ---- flattened view -------------------------------------------------------

    /// Flatten messages→parts into unwrapped logical lines (prefixes included).
    /// Wrapping to terminal width happens later in `window` / `tail_window`.
    pub fn logical_rows(&self) -> Vec<String> {
        let mut out: Vec<String> = Vec::new();
        for m in &self.messages {
            let parts = &m.parts;
            let mut i = 0;
            while i < parts.len() {
                // W7M-D: coalesce a run of tool parts with the same name into a
                // single logical row (tool name + result count) so a tool-heavy
                // turn does not become a wall of one-line heartbeats.
                if parts[i].kind == PartKind::Tool {
                    let name = parts[i]
                        .tool_name
                        .as_deref()
                        .unwrap_or("tool")
                        .to_string();
                    let mut j = i + 1;
                    while j < parts.len()
                        && parts[j].kind == PartKind::Tool
                        && parts[j].tool_name.as_deref().unwrap_or("tool") == name
                    {
                        j += 1;
                    }
                    let count = j - i;
                    if count == 1 {
                        let p = &parts[i];
                        let state = p.tool_state.as_deref().unwrap_or("");
                        let head = if state.is_empty() {
                            format!("[tool] {name}")
                        } else {
                            format!("[tool] {name} {state}")
                        };
                        out.push(cjk::normalize_visible(&head));
                        if let Some(summary) = tool_param_summary(&name, p.tool_input.as_deref()) {
                            out.push(format!("  {summary}"));
                        }
                        if !p.text.is_empty() {
                            for line in p.text.split('\n') {
                                out.push(format!("  {}", cjk::normalize_visible(line)));
                            }
                        }
                    } else {
                        let mut failed = 0usize;
                        let mut running = 0usize;
                        for p in &parts[i..j] {
                            let st = p.tool_state.as_deref().unwrap_or("").to_ascii_lowercase();
                            if st.contains("fail") || st.contains("error") {
                                failed += 1;
                            } else if !(st.contains("complet")
                                || st.contains("done")
                                || st.contains("success"))
                            {
                                running += 1;
                            }
                        }
                        let mut line = format!("[工具] {name} ×{count}");
                        if failed > 0 {
                            line.push_str(&format!(" · 失败{failed}"));
                        }
                        if running > 0 {
                            line.push_str(&format!(" · 进行{running}"));
                        }
                        out.push(cjk::normalize_visible(&line));
                        // W7M-D fidelity: never silently drop per-call output when
                        // coalescing. Render every run's output in order under the
                        // aggregate header.
                        for p in &parts[i..j] {
                            if p.text.is_empty() {
                                continue;
                            }
                            for ln in p.text.split('\n') {
                                out.push(format!("  {}", cjk::normalize_visible(ln)));
                            }
                        }
                    }
                    i = j;
                    continue;
                }
                let p = &parts[i];
                match p.kind {
                    PartKind::User => push_prefixed(&mut out, "\u{203a} ", &p.text),
                    PartKind::Assistant => push_plain(&mut out, &p.text),
                    PartKind::Reasoning => push_prefixed(&mut out, "\u{00b7} ", &p.text),
                    PartKind::System => push_plain(&mut out, &p.text),
                    PartKind::Error => push_prefixed(&mut out, "\u{2717} ", &p.text),
                    PartKind::Tool => {}
                }
                i += 1;
            }
            if m.interrupted {
                out.push("  \u{25a0} interrupted".to_string());
            }
            if let Some(e) = &m.error {
                out.push(cjk::normalize_visible(&format!("  \u{2717} {e}")));
            }
            if m.role == MsgRole::Assistant
                && (m.model.is_some() || m.duration_ms.is_some() || m.mode.is_some())
            {
                let mut meta = String::from("  \u{25a3}");
                if let Some(md) = &m.mode {
                    meta.push_str(&format!(" {md}"));
                }
                if let Some(md) = &m.model {
                    meta.push_str(&format!(" · {md}"));
                }
                if let Some(ms) = m.duration_ms {
                    meta.push_str(&format!(" · {:.1}s", ms as f64 / 1000.0));
                }
                if m.interrupted {
                    meta.push_str(" · interrupted");
                }
                out.push(cjk::normalize_visible(&meta));
            }
        }
        out
    }

    /// Number of logical (unwrapped) display lines.
    pub fn len(&self) -> usize {
        self.logical_rows().len()
    }

    /// Number of *styled* logical lines (matches what `styled_window` /
    /// `styled_tail` index). Differs from `len()` when markdown adds fences /
    /// folds / diff-stat headers. Used for scroll clamping + progress so the
    /// manual offset and the styled viewport agree.
    pub fn styled_len(&self) -> usize {
        self.styled_len_at(None)
    }

    /// Number of styled logical lines for a given viewport width context.
    /// `Some(width)` matches the width-aware render path (tables may degrade to
    /// plain text when the viewport is too narrow, changing the line count).
    pub fn styled_len_at(&self, width: Option<usize>) -> usize {
        self.styled_logical_lines_opts(&Theme::Dark, RenderOpts::default(), width)
            .len()
    }

    pub fn is_empty(&self) -> bool {
        self.messages.is_empty()
    }

    /// True once there is at least one user or assistant turn (system/banner
    /// notes do not count). Drives the Home view and startup loading state.
    pub fn has_conversation(&self) -> bool {
        self.messages
            .iter()
            .any(|m| m.role == MsgRole::User || m.role == MsgRole::Assistant)
    }

    /// The newest user turn, scanning `messages` in reverse. Returns `None` when
    /// there is no user message. An empty `Message.id` is **not** skipped here —
    /// the caller decides whether an un-landed (empty-id) message is forkable.
    pub fn last_user_message(&self) -> Option<&Message> {
        self.messages.iter().rev().find(|m| m.role == MsgRole::User)
    }

    /// Build the visible window for a *manual* scroll: start at logical line
    /// `offset`, wrap forward, stop once `height` display rows are filled.
    pub fn window(&self, offset: usize, width: usize, height: usize) -> Vec<String> {
        if height == 0 {
            return Vec::new();
        }
        let w = width.max(1);
        let rows = self.logical_rows();
        let mut out: Vec<String> = Vec::new();
        let mut i = offset.min(rows.len());
        while i < rows.len() && out.len() < height {
            for row in cjk::wrap_text(&rows[i], w) {
                if out.len() >= height {
                    break;
                }
                out.push(row);
            }
            i += 1;
        }
        out
    }

    /// Build the visible window for *auto-follow*: the tail of the fully wrapped
    /// content, pinned to the bottom.
    pub fn tail_window(&self, width: usize, height: usize) -> Vec<String> {
        if height == 0 {
            return Vec::new();
        }
        let rows = self.logical_rows();
        if rows.is_empty() {
            return Vec::new();
        }
        let w = width.max(1);
        let mut all: Vec<String> = Vec::new();
        for r in &rows {
            all.extend(cjk::wrap_text(r, w));
        }
        let start = all.len().saturating_sub(height);
        all.split_off(start)
    }

    // ---- styled rendering (theme + markdown + diff + tool dispatch) ----------

    /// All logical (unwrapped) styled lines, one per logical display line.
    pub fn styled_logical_lines(&self, theme: &Theme) -> Vec<Line<'static>> {
        self.styled_logical_lines_opts(theme, RenderOpts::default(), None)
    }

    /// Styled logical lines with explicit viewport options. `width` (when known)
    /// lets markdown tables fit the viewport instead of a fixed budget.
    pub fn styled_logical_lines_opts(
        &self,
        theme: &Theme,
        opts: RenderOpts,
        width: Option<usize>,
    ) -> Vec<Line<'static>> {
        let mut out: Vec<Line<'static>> = Vec::new();
        for m in &self.messages {
            let parts = &m.parts;
            let mut i = 0;
            while i < parts.len() {
                // W7M-D: coalesce a run of same-named tool parts into ONE row.
                if parts[i].kind == PartKind::Tool {
                    let name = parts[i]
                        .tool_name
                        .as_deref()
                        .unwrap_or("tool")
                        .to_string();
                    let mut j = i + 1;
                    while j < parts.len()
                        && parts[j].kind == PartKind::Tool
                        && parts[j].tool_name.as_deref().unwrap_or("tool") == name
                    {
                        j += 1;
                    }
                    let count = j - i;
                    if count == 1 {
                        push_styled_part(&mut out, &parts[i], theme, opts, width);
                    } else {
                        let mut failed = 0usize;
                        let mut running = 0usize;
                        for p in &parts[i..j] {
                            let st = p.tool_state.as_deref().unwrap_or("").to_ascii_lowercase();
                            if st.contains("fail") || st.contains("error") {
                                failed += 1;
                            } else if !(st.contains("complet")
                                || st.contains("done")
                                || st.contains("success"))
                            {
                                running += 1;
                            }
                        }
                        let mut head = format!(
                            "{} {} {name} ×{count}",
                            tool_icon(&name),
                            "·"
                        );
                        if failed > 0 {
                            head.push_str(&format!(" · 失败{failed}"));
                        }
                        if running > 0 {
                            head.push_str(&format!(" · 进行{running}"));
                        }
                        out.push(Line::from(Span::styled(
                            cjk::normalize_visible(&head),
                            Style::default().fg(theme.tool()),
                        )));
                        // W7M-D fidelity: render every run's output in order under
                        // the aggregate header instead of dropping it.
                        for p in &parts[i..j] {
                            if p.text.is_empty() {
                                continue;
                            }
                            let clean = sanitize_text(&p.text);
                            for ln in clean.split('\n') {
                                out.push(Line::from(Span::styled(
                                    format!("  {ln}"),
                                    Style::default().fg(theme.muted()),
                                )));
                            }
                        }
                    }
                    i = j;
                    continue;
                }
                push_styled_part(&mut out, &parts[i], theme, opts, width);
                i += 1;
            }
            if m.interrupted {
                out.push(Line::from(Span::styled(
                    "  ■ interrupted".to_string(),
                    Style::default()
                        .fg(theme.muted())
                        .add_modifier(Modifier::ITALIC),
                )));
            }
            if let Some(e) = &m.error {
                out.push(Line::from(Span::styled(
                    cjk::normalize_visible(&format!("  ✗ {e}")),
                    Style::default().fg(theme.error()),
                )));
            }
            if m.role == MsgRole::Assistant
                && (m.model.is_some() || m.duration_ms.is_some() || m.mode.is_some())
            {
                let mut meta = String::from("  ▣");
                if let Some(md) = &m.mode {
                    meta.push_str(&format!(" {md}"));
                }
                if let Some(md) = &m.model {
                    meta.push_str(&format!(" · {md}"));
                }
                if let Some(ms) = m.duration_ms {
                    meta.push_str(&format!(" · {:.1}s", ms as f64 / 1000.0));
                }
                if m.interrupted {
                    meta.push_str(" · interrupted");
                }
                out.push(Line::from(Span::styled(
                    cjk::normalize_visible(&meta),
                    Style::default().fg(theme.muted()),
                )));
            }
        }
        out
    }

    /// Manual-scroll window of styled lines (offset = logical line index).
    pub fn styled_window(
        &self,
        theme: &Theme,
        offset: usize,
        width: usize,
        height: usize,
    ) -> Vec<Line<'static>> {
        self.styled_window_opts(theme, RenderOpts::default(), offset, width, height)
    }

    pub fn styled_window_opts(
        &self,
        theme: &Theme,
        opts: RenderOpts,
        offset: usize,
        width: usize,
        height: usize,
    ) -> Vec<Line<'static>> {
        self.styled_window_inner(theme, opts, offset, width, height, None)
    }

    /// Search-highlighted manual-scroll window (same coordinate space as
    /// [`Self::styled_window_opts`]; `matches` are char offsets into styled
    /// logical lines).
    pub fn styled_window_search(
        &self,
        theme: &Theme,
        opts: RenderOpts,
        offset: usize,
        width: usize,
        height: usize,
        matches: &[SearchMatch],
        current: usize,
    ) -> Vec<Line<'static>> {
        let overlay = SearchOverlay {
            matches,
            current,
            theme,
        };
        self.styled_window_inner(theme, opts, offset, width, height, Some(overlay))
    }

    fn styled_window_inner(
        &self,
        theme: &Theme,
        opts: RenderOpts,
        offset: usize,
        width: usize,
        height: usize,
        overlay: Option<SearchOverlay<'_>>,
    ) -> Vec<Line<'static>> {
        if height == 0 {
            return Vec::new();
        }
        let logical = self.styled_logical_lines_opts(theme, opts, Some(width));
        let mut out: Vec<Line<'static>> = Vec::new();
        let mut i = offset.min(logical.len());
        while i < logical.len() && out.len() < height {
            let line = match overlay {
                Some(o) => highlight_line(&logical[i], i, o.matches, o.current, o.theme),
                None => logical[i].clone(),
            };
            for row in wrap_styled(&line, width) {
                if out.len() >= height {
                    break;
                }
                out.push(row);
            }
            i += 1;
        }
        out
    }

    /// Auto-follow tail of styled lines, pinned to the bottom.
    pub fn styled_tail(&self, theme: &Theme, width: usize, height: usize) -> Vec<Line<'static>> {
        self.styled_tail_opts(theme, RenderOpts::default(), width, height)
    }

    pub fn styled_tail_opts(
        &self,
        theme: &Theme,
        opts: RenderOpts,
        width: usize,
        height: usize,
    ) -> Vec<Line<'static>> {
        self.styled_tail_inner(theme, opts, width, height, None)
    }

    /// Search-highlighted auto-follow tail (same coordinate space as
    /// [`Self::styled_tail_opts`]).
    pub fn styled_tail_search(
        &self,
        theme: &Theme,
        opts: RenderOpts,
        width: usize,
        height: usize,
        matches: &[SearchMatch],
        current: usize,
    ) -> Vec<Line<'static>> {
        let overlay = SearchOverlay {
            matches,
            current,
            theme,
        };
        self.styled_tail_inner(theme, opts, width, height, Some(overlay))
    }

    fn styled_tail_inner(
        &self,
        theme: &Theme,
        opts: RenderOpts,
        width: usize,
        height: usize,
        overlay: Option<SearchOverlay<'_>>,
    ) -> Vec<Line<'static>> {
        if height == 0 {
            return Vec::new();
        }
        let logical = self.styled_logical_lines_opts(theme, opts, Some(width));
        // W7R: wrap only the trailing lines needed to fill the viewport, then
        // trim — instead of wrapping the whole (now uncapped) history every
        // frame. Data stays complete; only off-screen wrap work is skipped.
        let mut chunks: Vec<Vec<Line<'static>>> = Vec::new();
        let mut have = 0usize;
        for (i, line) in logical.iter().enumerate().rev() {
            let line = match overlay {
                Some(o) => highlight_line(line, i, o.matches, o.current, o.theme),
                None => line.clone(),
            };
            let rows = wrap_styled(&line, width);
            if rows.is_empty() {
                continue;
            }
            have += rows.len();
            chunks.push(rows);
            if have >= height {
                break;
            }
        }
        chunks.reverse();
        let mut all: Vec<Line<'static>> = chunks.into_iter().flatten().collect();
        if all.len() > height {
            all.split_off(all.len() - height)
        } else {
            all
        }
    }

    /// Logical lines flagged as errors (used by the toast/banner helpers).
    pub fn has_errors(&self) -> bool {
        self.messages.iter().any(|m| {
            m.error.is_some() || m.parts.iter().any(|p| p.kind == PartKind::Error)
        })
    }
}

/// A synthetic local user-message id (`__userN`) used before the server id arrives.
fn is_synthetic_user_id(id: &str) -> bool {
    id.starts_with("__user")
}

fn push_plain(out: &mut Vec<String>, text: &str) {
    if text.is_empty() {
        return;
    }
    for line in text.split('\n') {
        out.push(cjk::normalize_visible(line));
    }
}

fn push_prefixed(out: &mut Vec<String>, prefix: &str, text: &str) {
    let mut first = true;
    for line in text.split('\n') {
        let line = cjk::normalize_visible(line);
        if first {
            out.push(format!("{prefix}{line}"));
            first = false;
        } else {
            // Indent continuation lines under the prefix width.
            out.push(format!("{}{line}", " ".repeat(cjk::display_width(prefix))));
        }
    }
    if text.is_empty() {
        out.push(prefix.trim_end().to_string());
    }
}

// ---- styled rendering helpers --------------------------------------------

fn push_styled_part(
    out: &mut Vec<Line<'static>>,
    p: &Part,
    theme: &Theme,
    opts: RenderOpts,
    width: Option<usize>,
) {
    match p.kind {
        PartKind::User => {
            let style = Style::default().fg(theme.user());
            push_prefixed_styled(out, "▎ ", &p.text, style);
        }
        PartKind::Assistant => {
            let (a, d) = markdown::diff_stats(&p.text);
            if a + d > 0 {
                out.push(Line::from(Span::styled(
                    format!("  ▵ diff +{a} −{d}"),
                    Style::default().fg(theme.muted()),
                )));
            }
            let clean = sanitize_text(&p.text);
            for md in markdown::render_block_width(&clean, width) {
                out.push(mdline_to_line(md, theme));
            }
        }
        PartKind::Reasoning => push_reasoning_block(out, &p.text, theme, opts),
        PartKind::Tool => push_tool_block(out, p, theme, opts),
        PartKind::System => {
            for line in sanitize_text(&p.text).split('\n') {
                out.push(Line::from(Span::styled(
                    line.to_string(),
                    Style::default().fg(theme.system()),
                )));
            }
        }
        PartKind::Error => {
            let style = Style::default()
                .fg(theme.error())
                .add_modifier(Modifier::BOLD);
            push_prefixed_styled(out, "\u{258c} ", &p.text, style);
        }
    }
}

/// Reasoning: a dim `思考` header plus an indented body. W7R renders every
/// line — no fold, no cap (the human ruled output must never be truncated).
fn push_reasoning_block(
    out: &mut Vec<Line<'static>>,
    text: &str,
    theme: &Theme,
    _opts: RenderOpts,
) {
    let style = Style::default()
        .fg(theme.reasoning())
        .add_modifier(Modifier::ITALIC);
    out.push(Line::from(Span::styled(
        "  思考",
        Style::default()
            .fg(theme.reasoning())
            .add_modifier(Modifier::BOLD),
    )));
    let clean = sanitize_text(text);
    if clean.trim().is_empty() {
        return;
    }
    for line in clean.split('\n') {
        if line.is_empty() {
            continue;
        }
        out.push(Line::from(vec![
            Span::styled("  │ ".to_string(), style),
            Span::styled(line.to_string(), style),
        ]));
    }
}

/// Tool output: rendered in full. W7R removed the 80-line / 8 KiB caps and the
/// Ctrl-O expand hint — every line of tool output stays scrollable.
fn push_tool_block(out: &mut Vec<Line<'static>>, p: &Part, theme: &Theme, _opts: RenderOpts) {
    let name = p.tool_name.as_deref().unwrap_or("tool");
    let state = p.tool_state.as_deref().unwrap_or("");
    let head = format!(
        "{} {} {name}{}",
        tool_icon(name),
        tool_state_glyph(state),
        if state.is_empty() {
            String::new()
        } else {
            format!(" {state}")
        }
    );
    out.push(Line::from(Span::styled(
        cjk::normalize_visible(&head),
        Style::default().fg(theme.tool()),
    )));
    if let Some(summary) = tool_param_summary(name, p.tool_input.as_deref()) {
        out.push(Line::from(Span::styled(
            format!("  {summary}"),
            Style::default().fg(theme.muted()),
        )));
    }
    if p.text.is_empty() {
        return;
    }
    let clean = sanitize_text(&p.text);
    if clean.is_empty() {
        return;
    }
    for line in clean.split('\n') {
        out.push(Line::from(Span::styled(
            format!("  {line}"),
            Style::default().fg(theme.muted()),
        )));
    }
}

/// Strip terminal-hostile control bytes from every logical line. Correctness
/// cleaning only: long lines are NOT truncated here — display-width wrapping
/// happens downstream (`cjk::wrap_text` / `wrap_styled`), so content stays
/// complete and merely wraps (W7R).
fn sanitize_text(text: &str) -> String {
    let mut out: Vec<String> = Vec::with_capacity(text.len() / 32 + 1);
    for raw in text.split('\n') {
        out.push(cjk::sanitize_line(raw));
    }
    out.join("\n")
}

fn mdline_to_line(md: markdown::MdLine, theme: &Theme) -> Line<'static> {
    let base = match md.row {
        MdRow::Plain => Style::default().fg(theme.assistant()),
        MdRow::Heading => Style::default()
            .fg(theme.heading())
            .add_modifier(Modifier::BOLD),
        MdRow::ListItem => Style::default().fg(theme.assistant()),
        MdRow::Code => Style::default().fg(theme.code()).bg(theme.code_bg()),
        MdRow::DiffAdd => Style::default().fg(theme.diff_add()).bg(theme.code_bg()),
        MdRow::DiffDel => Style::default().fg(theme.diff_del()).bg(theme.code_bg()),
        MdRow::DiffHunk => Style::default().fg(theme.diff_hunk()).bg(theme.code_bg()),
        MdRow::CodeFence => Style::default().fg(theme.border()),
        MdRow::Fold => Style::default()
            .fg(theme.muted())
            .add_modifier(Modifier::ITALIC),
        MdRow::TableBorder => Style::default().fg(theme.border()),
        MdRow::TableHeader => Style::default()
            .fg(theme.heading())
            .add_modifier(Modifier::BOLD),
        MdRow::TableRow => Style::default().fg(theme.assistant()),
    };
    let mut spans: Vec<Span<'static>> = Vec::new();
    for s in md.spans {
        let mut st = base;
        if s.strong {
            st = st.add_modifier(Modifier::BOLD);
        }
        if s.italic {
            st = st.add_modifier(Modifier::ITALIC);
        }
        if s.code {
            st = st.fg(theme.code()).bg(theme.code_bg());
        }
        spans.push(Span::styled(s.text, st));
    }
    if spans.is_empty() {
        spans.push(Span::styled(String::new(), base));
    }
    Line::from(spans)
}

fn push_prefixed_styled(
    out: &mut Vec<Line<'static>>,
    prefix: &str,
    text: &str,
    style: Style,
) {
    if text.is_empty() {
        out.push(Line::from(Span::styled(prefix.trim_end().to_string(), style)));
        return;
    }
    let clean = sanitize_text(text);
    let mut first = true;
    for line in clean.split('\n') {
        let pfx = if first { prefix } else { "  " };
        let mut spans = vec![Span::styled(pfx.to_string(), style)];
        if !line.is_empty() {
            spans.push(Span::styled(line.to_string(), style));
        }
        out.push(Line::from(spans));
        first = false;
    }
}

/// Wrap one styled logical line into display lines no wider than `width`.
///
/// Per-character work must be linear: the previous implementation rebuilt the
/// last span's `String` on every char (`last.content.to_string()`), which is
/// O(n²) and could hang for a single multi-hundred-KB line. Here chars are
/// accumulated in a `Vec<(Style, String)>` and only materialised per row.
pub fn wrap_styled(line: &Line<'static>, width: usize) -> Vec<Line<'static>> {
    let w = width.max(1);
    let mut out: Vec<Line<'static>> = Vec::new();
    let mut cur: Vec<(Style, String)> = Vec::new();
    let mut cur_w = 0usize;

    let mut text = String::new();
    let mut styles: Vec<Style> = Vec::new();
    for span in &line.spans {
        let content = cjk::normalize_visible(span.content.as_ref());
        text.push_str(&content);
        styles.extend(std::iter::repeat(span.style).take(content.chars().count()));
    }

    let mut char_idx = 0usize;
    for g in text.graphemes(true) {
        let style = styles.get(char_idx).copied().unwrap_or_default();
        char_idx += g.chars().count();
        let cw = cjk::grapheme_width(g);
        if cur_w > 0 && cur_w + cw > w {
            out.push(take_row(&mut cur));
            cur_w = 0;
        }
        match cur.last_mut() {
            Some((st, s)) if *st == style => s.push_str(g),
            _ => cur.push((style, g.to_string())),
        }
        cur_w += cw;
    }
    out.push(take_row(&mut cur));
    out
}

fn take_row(cur: &mut Vec<(Style, String)>) -> Line<'static> {
    let spans: Vec<Span<'static>> = cur
        .drain(..)
        .map(|(st, s)| Span::styled(s, st))
        .collect();
    Line::from(spans)
}

fn tool_icon(name: &str) -> &'static str {
    match name {
        "bash" | "shell" => "$",
        "edit" => "✎",
        "write" => "✍",
        "read" => "▤",
        "grep" | "rg" => "⌕",
        "glob" | "ls" => "⌗",
        "task" | "agent" => "⛓",
        "webfetch" | "fetch" => "↯",
        "websearch" | "web_search" | "search" => "❖",
        "todowrite" | "todo" => "☑",
        _ => "⚙",
    }
}

/// Sanitize a raw tool parameter value before it is folded into the one-line
/// summary. Newline-ish runs (`\r` / `\n` / `\t`) collapse to a single space so
/// a value can never break the rendered row, and every remaining control char
/// (`\x00-\x1f`, which includes ESC, plus `\x7f`) is dropped — so an injected
/// ANSI escape sequence (`\x1b[…m`) cannot reach the terminal grid. Printable
/// Unicode (CJK included) is preserved verbatim.
fn sanitize_tool_param(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for ch in s.chars() {
        match ch {
            '\r' | '\n' | '\t' => out.push(' '),
            c if (c as u32) < 0x20 || c == '\u{7f}' => {}
            c => out.push(c),
        }
    }
    out
}

/// A one-line, compact parameter summary for the few tools whose arguments are
/// worth surfacing in the transcript. `input` is the JSON text captured by the
/// bridge (tool frame `input`, or a parsed `arguments` string). Returns `None`
/// for tools we deliberately keep quiet, for absent/blank input, or for input
/// that is not a JSON object — never panics on malformed input.
fn tool_param_summary(name: &str, input: Option<&str>) -> Option<String> {
    let raw = input?;
    let val: serde_json::Value = serde_json::from_str(raw).ok()?;
    let obj = val.as_object()?;
    let keys: &[&str] = match name {
        "grep" | "rg" => &["pattern", "path", "include"],
        "glob" => &["pattern", "path"],
        "webfetch" | "fetch" => &["url"],
        "websearch" | "web_search" => &["query"],
        _ => return None,
    };
    let mut pieces: Vec<String> = Vec::new();
    for key in keys {
        let value = match obj.get(*key) {
            Some(serde_json::Value::String(s)) if !s.is_empty() => s.clone(),
            Some(serde_json::Value::Null) | None => continue,
            Some(other) => other.to_string(),
        };
        let value = cjk::normalize_visible(&sanitize_tool_param(&value));
        if value.is_empty() {
            continue;
        }
        pieces.push(format!("{key}=\"{}\"", truncate_chars(&value, 40)));
    }
    if pieces.is_empty() {
        None
    } else {
        Some(pieces.join(" "))
    }
}

/// Truncate to at most `max` grapheme clusters, appending `…` when shortened.
fn truncate_chars(s: &str, max: usize) -> String {
    let mut it = s.graphemes(true);
    let mut out = String::new();
    for _ in 0..max {
        match it.next() {
            Some(g) => out.push_str(g),
            None => return s.to_string(),
        }
    }
    if it.next().is_none() {
        return s.to_string();
    }
    out.push('…');
    out
}

fn tool_state_glyph(state: &str) -> &'static str {
    let s = state.to_ascii_lowercase();
    if s.contains("run") || s.contains("pending") || s.contains("start") {
        "~"
    } else if s.contains("error") || s.contains("fail") {
        "✗"
    } else if s.contains("done") || s.contains("complete") || s.contains("finish") || s.contains("ok")
    {
        "✓"
    } else {
        "·"
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn red() -> bool {
        std::env::var("F42_STREAM_RED").map(|v| v == "1").unwrap_or(false)
    }

    // ---- F42 7S: in-session search -----------------------------------------

    #[test]
    fn search_is_case_insensitive_red_first() {
        let hits = find_matches("Hello hello HELLO", "hello");
        if std::env::var("F42_SEARCH_CI_RED").is_ok() {
            assert!(
                hits.is_empty(),
                "RED: case-insensitive search must find nothing (counterfactual)"
            );
        } else {
            assert_eq!(hits.len(), 3, "all case variants must match: {hits:?}");
            assert_eq!(hits[0], (0, 5));
        }
    }

    #[test]
    fn search_cjk_is_char_indexed_red_first() {
        // 7 chars: 你(0) 好(1) ，(2) 世(3) 界(4) 你(5) 好(6)
        let hits = find_matches("你好，世界你好", "你好");
        if std::env::var("F42_SEARCH_CJK_RED").is_ok() {
            assert_eq!(hits.len(), 1, "RED: CJK must only match once (counterfactual)");
        } else {
            assert_eq!(hits, vec![(0, 2), (5, 2)], "CJK offsets are chars, not bytes");
        }
    }

    #[test]
    fn search_highlight_preserves_text_and_marks_current_red_first() {
        let theme = Theme::Light;
        let mut t = Transcript::default();
        t.push_text("alpha beta alpha");
        let matches = search_transcript(&t, &theme, RenderOpts::default(), "alpha", None);
        assert_eq!(matches.len(), 2);
        let rows = t.styled_tail_search(&theme, RenderOpts::default(), 80, 10, &matches, 0);
        let flat: String = rows.iter().map(line_text).collect::<Vec<_>>().join("\n");
        assert_eq!(flat, "alpha beta alpha", "highlight must not change text/width");
        let uses_accent = rows.iter().any(|l| {
            l.spans
                .iter()
                .any(|s| s.style.bg == Some(theme.accent()))
        });
        if std::env::var("F42_SEARCH_HL_RED").is_ok() {
            assert!(!uses_accent, "RED: current match must not be accented (counterfactual)");
        } else {
            assert!(uses_accent, "current match must use the accent background");
        }
    }

    #[test]
    fn delta_frames_coalesce_into_one_growing_part() {
        let mut t = Transcript::default();
        t.append_delta(Some("m1"), Some("p1"), MsgRole::Assistant, PartKind::Assistant, "你");
        t.append_delta(Some("m1"), Some("p1"), MsgRole::Assistant, PartKind::Assistant, "好");
        // RED: a counterfactual "each delta is a new part" expectation must fail.
        if red() {
            assert_eq!(
                t.messages[0].parts.len(),
                2,
                "RED armed: deltas must NOT coalesce (counterfactual fails)"
            );
        } else {
            assert_eq!(t.messages.len(), 1);
            assert_eq!(t.messages[0].parts.len(), 1);
            assert_eq!(t.messages[0].parts[0].text, "你好");
            // Exactly one logical row -> the block grew, it did not spawn lines.
            assert_eq!(t.logical_rows(), vec!["你好".to_string()]);
        }
    }

    #[test]
    fn settle_replaces_text_without_duplicating() {
        let mut t = Transcript::default();
        t.append_delta(Some("m1"), Some("p1"), MsgRole::Assistant, PartKind::Assistant, "你");
        t.settle_part(Some("m1"), Some("p1"), MsgRole::Assistant, PartKind::Assistant, "你好！");
        assert_eq!(t.messages[0].parts.len(), 1);
        assert_eq!(t.messages[0].parts[0].text, "你好！");
    }

    #[test]
    fn missing_ids_still_coalesce_into_last_role() {
        let mut t = Transcript::default();
        t.append_delta(None, None, MsgRole::Assistant, PartKind::Assistant, "a");
        t.append_delta(None, None, MsgRole::Assistant, PartKind::Assistant, "b");
        t.append_delta(None, None, MsgRole::Assistant, PartKind::Assistant, "c");
        assert_eq!(t.messages.len(), 1);
        assert_eq!(t.messages[0].parts[0].text, "abc");
    }

    #[test]
    fn user_turns_are_distinct_but_dedupe_echo() {
        let mut t = Transcript::default();
        t.push_user("hi");
        t.push_user("hi"); // duplicate echo collapsed
        t.push_user("again");
        assert_eq!(t.messages.len(), 2);
        assert_eq!(t.logical_rows(), vec![
            "\u{203a} hi".to_string(),
            "\u{203a} again".to_string()
        ]);
    }

    #[test]
    fn tool_upsert_updates_state_and_output() {
        let mut t = Transcript::default();
        t.upsert_tool(Some("c1"), "bash", Some("running"), None, None);
        t.upsert_tool(Some("c1"), "bash", Some("done"), Some("ok\n"), None);
        let rows = t.logical_rows();
        assert_eq!(rows[0], "[tool] bash done");
        assert_eq!(rows[1], "  ok");
        assert_eq!(rows[2], "  ");
    }

    // ---- W4: tool input visibility + merge fidelity ----------------------

    #[test]
    fn tool_input_summary_renders_grep_params() {
        let mut t = Transcript::default();
        t.upsert_tool(
            Some("c1"),
            "grep",
            Some("running"),
            None,
            Some(r#"{"pattern":"foo","path":"src"}"#),
        );
        let rows = t.logical_rows();
        assert!(
            rows.iter().any(|r| r.contains("pattern=\"foo\"")),
            "plain rows must show pattern: {rows:?}"
        );
        assert!(
            rows.iter().any(|r| r.contains("path=\"src\"")),
            "plain rows must show path: {rows:?}"
        );
        let styled = texts(&t.styled_logical_lines(&Theme::Dark)).join("\n");
        assert!(
            styled.contains("pattern=\"foo\""),
            "styled rows must show pattern: {styled}"
        );
    }

    #[test]
    fn tool_input_summary_truncates_and_ignores_unknown_tools() {
        let mut t = Transcript::default();
        t.upsert_tool(
            Some("c1"),
            "glob",
            Some("done"),
            None,
            Some(&format!("{{\"pattern\":\"{}\"}}", "x".repeat(100))),
        );
        let rows = t.logical_rows().join("\n");
        assert!(rows.contains('…'), "long value must be truncated: {rows}");
        // Unknown tool: no summary line is added.
        let mut u = Transcript::default();
        u.upsert_tool(Some("c2"), "bash", Some("done"), None, Some(r#"{"command":"ls"}"#));
        assert_eq!(u.logical_rows(), vec!["[tool] bash done".to_string()]);
    }

    #[test]
    fn tool_param_summary_strips_ansi_escapes() {
        let mut t = Transcript::default();
        t.upsert_tool(
            Some("c1"),
            "grep",
            Some("done"),
            None,
            Some(r#"{"pattern":"\u001b[31mred\u001b[0m"}"#),
        );
        let plain = t.logical_rows().join("\n");
        assert!(!plain.contains('\x1b'), "ESC leaked to plain row: {plain:?}");
        let styled = texts(&t.styled_logical_lines(&Theme::Dark)).join("\n");
        assert!(!styled.contains('\x1b'), "ESC leaked to styled row: {styled:?}");
        // ESC char is dropped; the printable remainder survives.
        assert!(styled.contains("red"), "printable remainder must survive: {styled:?}");
    }

    #[test]
    fn tool_param_summary_newlines_stay_single_line() {
        let mut t = Transcript::default();
        t.upsert_tool(
            Some("c1"),
            "grep",
            Some("done"),
            None,
            Some(r#"{"pattern":"a\nb"}"#),
        );
        // Exactly one summary row (header + one summary = 2 rows total).
        let rows = t.logical_rows();
        assert_eq!(rows.len(), 2, "newline must not split the summary: {rows:?}");
        assert!(rows[1].contains("a b"), "newline must become a space: {rows:?}");
        assert!(!rows.iter().any(|r| r.contains('\n') || r.contains('\r')));
    }

    #[test]
    fn tool_param_summary_cjk_truncation_does_not_panic() {
        let mut t = Transcript::default();
        let long_cjk = "中文测试".repeat(20);
        let input = format!("{{\"pattern\":\"{long_cjk}\"}}");
        t.upsert_tool(Some("c1"), "grep", Some("done"), None, Some(&input));
        let styled = texts(&t.styled_logical_lines(&Theme::Dark)).join("\n");
        assert!(styled.contains('…'), "long CJK value must be truncated: {styled:?}");
        // Truncate at 40 chars, then append '…' => 41 chars inside the quotes.
        let inner = styled
            .split("pattern=\"")
            .nth(1)
            .and_then(|s| s.split('"').next())
            .expect("pattern value present");
        assert_eq!(inner.chars().count(), 41, "truncation must be char-based: {inner:?}");
    }

    #[test]
    fn merged_same_name_tools_preserve_all_outputs() {
        let mut t = Transcript::default();
        t.upsert_tool(Some("c1"), "grep", Some("done"), Some("hit-one"), None);
        t.upsert_tool(Some("c2"), "grep", Some("done"), Some("hit-two"), None);
        t.upsert_tool(Some("c3"), "grep", Some("done"), Some("hit-three"), None);
        let rows = t.logical_rows();
        let joined = rows.join("\n");
        assert!(joined.contains("×3"), "aggregate header missing count: {joined}");
        for needle in ["hit-one", "hit-two", "hit-three"] {
            assert!(joined.contains(needle), "plain rows dropped {needle}: {joined}");
        }
        let styled = texts(&t.styled_logical_lines(&Theme::Dark)).join("\n");
        for needle in ["hit-one", "hit-two", "hit-three"] {
            assert!(styled.contains(needle), "styled rows dropped {needle}: {styled}");
        }
    }

    #[test]
    fn websearch_tool_has_distinct_icon_and_query() {
        assert_eq!(tool_icon("websearch"), "❖");
        assert_eq!(tool_icon("web_search"), "❖");
        assert_eq!(tool_icon("search"), "❖");
        assert_ne!(tool_icon("websearch"), tool_icon("grep"));
        let mut t = Transcript::default();
        t.upsert_tool(
            Some("c1"),
            "websearch",
            Some("done"),
            Some("results"),
            Some(r#"{"query":"rust async"}"#),
        );
        let styled = texts(&t.styled_logical_lines(&Theme::Dark)).join("\n");
        assert!(styled.contains('❖'), "websearch icon missing: {styled}");
        assert!(
            styled.contains("query=\"rust async\""),
            "websearch query summary missing: {styled}"
        );
    }

    #[test]
    fn window_and_tail_wrap_by_display_width() {
        let mut t = Transcript::default();
        t.push_text("你好世界");
        // width 4 -> 你好 / 世界
        assert_eq!(t.tail_window(4, 10), vec!["你好".to_string(), "世界".to_string()]);
        assert_eq!(t.window(0, 4, 1), vec!["你好".to_string()]);
    }

    #[test]
    fn interruption_and_meta_render() {
        let mut t = Transcript::default();
        t.append_delta(Some("m1"), Some("p1"), MsgRole::Assistant, PartKind::Assistant, "partial");
        t.set_last_model(Some("deepseek-flash"), Some("贤者"));
        t.mark_interrupted();
        let rows = t.logical_rows();
        assert!(rows.iter().any(|r| r.contains("partial")));
        assert!(rows.iter().any(|r| r.contains("interrupted")));
        assert!(rows.iter().any(|r| r.contains("deepseek-flash")));
    }

    #[test]
    fn push_text_accumulates_logical_lines() {
        let mut t = Transcript::default();
        t.push_text("第一行");
        t.push_text("第二行");
        t.push_text("hello world");
        assert_eq!(t.len(), 3);
        assert!(!t.is_empty());
    }

    #[test]
    fn empty_transcript_yields_empty_window() {
        let t = Transcript::default();
        assert!(t.window(0, 10, 5).is_empty());
        assert!(t.tail_window(10, 5).is_empty());
        assert_eq!(t.len(), 0);
    }

    #[test]
    fn styled_user_has_bar_and_color() {
        let mut t = Transcript::default();
        t.push_user("hi");
        let theme = Theme::Dark;
        let lines = t.styled_logical_lines(&theme);
        assert_eq!(lines.len(), 1);
        let text: String = lines[0].spans.iter().map(|s| s.content.as_ref()).collect();
        assert!(text.starts_with('▎'), "user line must have a bar: {text:?}");
        assert!(text.contains("hi"));
        assert_eq!(lines[0].spans[0].style.fg, Some(theme.user()));
    }

    #[test]
    fn styled_diff_lines_use_diff_colors() {
        let mut t = Transcript::default();
        t.append_delta(
            Some("m1"),
            Some("p1"),
            MsgRole::Assistant,
            PartKind::Assistant,
            "```diff\n+added\n-removed\n```",
        );
        let theme = Theme::Dark;
        let lines = t.styled_logical_lines(&theme);
        let add = lines
            .iter()
            .find(|l| l.spans.iter().any(|s| s.content.contains("+added")))
            .expect("+added line present");
        let del = lines
            .iter()
            .find(|l| l.spans.iter().any(|s| s.content.contains("-removed")))
            .expect("-removed line present");
        let add_fg = add.spans[0].style.fg;
        let del_fg = del.spans[0].style.fg;
        if std::env::var("F42_STYLE_RED").is_ok() {
            assert_eq!(add_fg, del_fg, "RED: diff add/del must share a color (counterfactual)");
        } else {
            assert_eq!(add_fg, Some(theme.diff_add()));
            assert_eq!(del_fg, Some(theme.diff_del()));
            assert_ne!(add_fg, del_fg);
        }
    }

    #[test]
    fn styled_tool_uses_icon_and_color() {
        let mut t = Transcript::default();
        t.upsert_tool(Some("c1"), "bash", Some("done"), Some("ok"), None);
        let theme = Theme::Dark;
        let lines = t.styled_logical_lines(&theme);
        let head = lines
            .iter()
            .find(|l| l.spans.iter().any(|s| s.content.contains("bash")))
            .expect("tool head present");
        let text: String = head.spans.iter().map(|s| s.content.as_ref()).collect();
        assert!(text.contains('$'), "bash icon missing: {text:?}");
        assert!(text.contains('✓'), "done glyph missing: {text:?}");
        assert_eq!(head.spans[0].style.fg, Some(theme.tool()));
    }

    fn flag(name: &str) -> bool {
        std::env::var(name).map(|v| v == "1").unwrap_or(false)
    }

    /// W3 SV-016 red-first hook: an error part renders as a red left-border block.
    #[test]
    fn error_part_renders_left_border() {
        let mut t = Transcript::default();
        t.push_error("BOOM");
        let theme = Theme::Dark;
        let lines = t.styled_logical_lines(&theme);
        let err = lines
            .iter()
            .find(|l| l.spans.iter().any(|s| s.content.contains("BOOM")))
            .expect("error line present");
        let prefix = err.spans[0].content.to_string();
        if flag("F42_ERRBORDER_RED") {
            assert_eq!(
                prefix, "\u{2717} ",
                "RED: error must render inline ✗ prefix (counterfactual)"
            );
        } else {
            assert_eq!(prefix, "\u{258c} ", "error must render a left-border prefix");
            assert_eq!(err.spans[0].style.fg, Some(theme.error()));
        }
    }

    /// W3 SV-025 red-first hook: an unfinished tool shows the `~` pending glyph.
    #[test]
    fn pending_tool_shows_tilde() {
        let mut t = Transcript::default();
        t.upsert_tool(Some("c1"), "bash", Some("running"), None, None);
        let lines = t.styled_logical_lines(&Theme::Dark);
        let head = lines
            .iter()
            .find(|l| l.spans.iter().any(|s| s.content.contains("bash")))
            .expect("tool head present");
        let text: String = head.spans.iter().map(|s| s.content.as_ref()).collect();
        if flag("F42_PENDTILDE_RED") {
            assert!(
                text.contains('\u{2026}'),
                "RED: pending tool must show … (counterfactual): {text:?}"
            );
        } else {
            assert!(text.contains('~'), "pending tool must show ~ glyph: {text:?}");
        }
    }

    // ---- W7Q-B: reasoning visibility, tool caps, sanitisation, long lines ----

    fn line_text(l: &Line<'static>) -> String {
        l.spans.iter().map(|s| s.content.as_ref()).collect()
    }

    fn texts(lines: &[Line<'static>]) -> Vec<String> {
        lines.iter().map(line_text).collect()
    }

    #[test]
    fn reasoning_fully_visible_red_first() {
        let mut t = Transcript::default();
        let body = (0..20).map(|i| format!("思考第{i}步")).collect::<Vec<_>>().join("\n");
        t.append_delta(
            Some("m1"),
            Some("r1"),
            MsgRole::Assistant,
            PartKind::Reasoning,
            &body,
        );
        let all = t.styled_logical_lines(&Theme::Light);
        let ts = texts(&all);
        if flag("F42_REASON_FOLD_RED") {
            assert_eq!(
                ts.iter().filter(|s| s.contains("思考第")).count(),
                6,
                "RED: reasoning must NOT be capped (counterfactual = old 6-line fold)"
            );
        }
        // Never hidden: a header and every body line are present.
        assert!(ts.iter().any(|s| s.contains("思考")), "reasoning header missing: {ts:?}");
        assert_eq!(
            ts.iter().filter(|s| s.contains("思考第")).count(),
            20,
            "reasoning must render all 20 lines (no fold): {ts:?}"
        );
        assert!(
            !ts.iter().any(|s| s.contains("Ctrl-R") || s.contains("… (+")),
            "no fold/expand hint may remain: {ts:?}"
        );
    }

    #[test]
    fn tool_output_all_lines_red_first() {
        let mut t = Transcript::default();
        let out = (0..200).map(|i| format!("out-{i}")).collect::<Vec<_>>().join("\n");
        t.upsert_tool(Some("c1"), "bash", Some("done"), Some(&out), None);
        let ts = texts(&t.styled_logical_lines(&Theme::Light));
        if flag("F42_TOOL_CAP_RED") {
            assert_eq!(
                ts.iter().filter(|s| s.starts_with("  out-")).count(),
                80,
                "RED: tool output must NOT be capped (counterfactual = old 80-line cap)"
            );
        }
        assert_eq!(
            ts.iter().filter(|s| s.starts_with("  out-")).count(),
            200,
            "tool output must render every line"
        );
        assert!(
            !ts.iter().any(|s| s.contains("Ctrl-O") || s.contains("已截断") || s.contains("… (+")),
            "no truncation marker may remain: {ts:?}"
        );
    }

    #[test]
    fn tool_output_has_no_byte_cap() {
        let mut t = Transcript::default();
        let line = "y".repeat(200);
        let out = (0..200).map(|_| line.clone()).collect::<Vec<_>>().join("\n");
        t.upsert_tool(Some("c1"), "bash", Some("done"), Some(&out), None);
        let ts = texts(&t.styled_logical_lines(&Theme::Light));
        let kept = ts.iter().filter(|s| s.starts_with("  yy")).count();
        assert_eq!(kept, 200, "byte cap must be gone: kept={kept} (>8KB total)");
        assert!(!ts.iter().any(|s| s.contains("已截断")), "byte-cap marker must be gone");
    }

    #[test]
    fn thousand_line_tool_output_last_line_reachable_by_scroll_red_first() {
        let mut t = Transcript::default();
        let out = (0..1000)
            .map(|i| format!("out-{i:04}"))
            .collect::<Vec<_>>()
            .join("\n");
        t.upsert_tool(Some("c1"), "bash", Some("done"), Some(&out), None);

        // Content is complete: header + 1000 body lines, nothing dropped.
        let total = t.styled_len();
        assert!(
            total >= 1001,
            "all 1000 tool lines must exist: styled_len={total}"
        );

        // Auto-follow tail shows the final line.
        let tail = texts(&t.styled_tail(&Theme::Light, 80, 10));
        assert!(
            tail.iter().any(|s| s.contains("out-0999")),
            "tail must show the 1000th line: {tail:?}"
        );

        // Manual scroll to the bottom shows it too.
        let scrolled = texts(&t.styled_window(
            &Theme::Light,
            total.saturating_sub(10),
            80,
            10,
        ));
        assert!(
            scrolled.iter().any(|s| s.contains("out-0999")),
            "scrolling to the bottom must reach the 1000th line: {scrolled:?}"
        );

        if flag("F42_FULL_SCROLL_RED") {
            assert!(
                !tail.iter().any(|s| s.contains("out-0999")),
                "RED: a capped build cannot reach line 1000 (counterfactual)"
            );
        }
    }

    #[test]
    fn one_megabyte_single_line_is_kept_whole_and_wraps() {
        let mut t = Transcript::default();
        t.insert_part(
            "m1",
            "p1",
            MsgRole::Assistant,
            PartKind::Tool,
            &"x".repeat(1_000_000),
            Some("bash"),
            Some("done"),
            None,
        );
        assert_eq!(
            t.messages[0].parts[0].text.len(),
            1_000_000,
            "1MB payload must be stored whole (no ingress cap)"
        );
        let rows = t.styled_tail(&Theme::Light, 80, 10);
        assert_eq!(rows.len(), 10);
        for r in &rows {
            assert!(cjk::display_width(&line_text(r)) <= 80, "row overflows width: {r:?}");
        }
    }

    #[test]
    fn control_chars_are_stripped_before_grid_red_first() {
        let mut t = Transcript::default();
        t.insert_part(
            "m1",
            "p1",
            MsgRole::Assistant,
            PartKind::Tool,
            "a\x1b[31mred\x1b[0m\r\nb\0c\x7f",
            Some("bash"),
            Some("done"),
            None,
        );
        let joined = texts(&t.styled_logical_lines(&Theme::Light)).join("\n");
        if flag("F42_CTRL_CLEAN_RED") {
            assert!(joined.contains('\x1b'), "RED: ESC must survive (counterfactual)");
        }
        assert!(!joined.contains('\x1b'), "ESC leaked to the grid: {joined:?}");
        assert!(!joined.contains('\r'));
        assert!(!joined.contains('\0'));
        assert!(!joined.contains('\x7f'));
    }

    #[test]
    fn long_cjk_line_wraps_without_overflow() {
        let mut t = Transcript::default();
        t.append_delta(
            Some("m1"),
            Some("p1"),
            MsgRole::Assistant,
            PartKind::Assistant,
            &"中文测试".repeat(250),
        );
        let rows = t.styled_tail(&Theme::Light, 40, 50);
        assert!(!rows.is_empty());
        for r in &rows {
            assert!(cjk::display_width(&line_text(r)) <= 40, "CJK row overflow: {r:?}");
        }
    }

    #[test]
    fn thousand_line_frame_render_within_budget() {
        let mut t = Transcript::default();
        let out = (0..1000)
            .map(|i| format!("out-{i:04} 输出内容 line"))
            .collect::<Vec<_>>()
            .join("\n");
        t.upsert_tool(Some("c1"), "bash", Some("done"), Some(&out), None);
        let theme = Theme::Light;

        // Warm-up (allocator / caches), then sample 30 full viewport renders.
        let _ = t.styled_tail(&theme, 100, 30);
        let iters = 30usize;
        let mut samples = Vec::with_capacity(iters);
        for _ in 0..iters {
            let start = std::time::Instant::now();
            let rows = t.styled_tail(&theme, 100, 30);
            std::hint::black_box(&rows);
            samples.push(start.elapsed());
        }
        samples.sort();
        let avg = samples.iter().sum::<std::time::Duration>() / iters as u32;
        let p95 = samples[(iters * 95 / 100).min(iters - 1)];
        println!(
            "1000-line styled_tail: min={:?} avg={avg:?} p95={p95:?}",
            samples[0]
        );
        assert!(
            avg < std::time::Duration::from_millis(16),
            "1000-line frame render must stay under 16ms: avg={avg:?}"
        );
    }

    #[test]
    fn push_text_and_user_are_complete() {
        let mut t = Transcript::default();
        t.push_text(&"S".repeat(1_000_000));
        t.push_user(&"U".repeat(1_000_000));
        assert_eq!(t.messages[0].parts[0].text.len(), 1_000_000);
        assert_eq!(t.messages[1].parts[0].text.len(), 1_000_000);
        // No silent (or visible) ingress truncation marker.
        assert!(!t.messages[0].parts[0].text.contains("已截断"));
        assert!(!t.messages[1].parts[0].text.contains("已截断"));
    }

    #[test]
    fn table_inside_assistant_text_is_boxed() {
        let mut t = Transcript::default();
        t.append_delta(
            Some("m1"),
            Some("p1"),
            MsgRole::Assistant,
            PartKind::Assistant,
            "| 名称 | 值 |\n| --- | --- |\n| 甲 | 1 |\n| beta | 22 |",
        );
        let ts = texts(&t.styled_logical_lines_opts(&Theme::Light, RenderOpts::default(), Some(60)));
        let boxed: Vec<&String> = ts.iter().filter(|s| s.starts_with('+') || s.starts_with('|')).collect();
        assert!(boxed.len() >= 6, "table must render as a box: {ts:?}");
        let widths: Vec<usize> = boxed.iter().map(|s| cjk::display_width(s)).collect();
        assert!(widths.windows(2).all(|p| p[0] == p[1]), "table rows must align: {widths:?}");
    }

    // ---- /fork: newest user turn lookup ------------------------------------

    #[test]
    fn last_user_message_none_when_no_user_turn() {
        let mut t = Transcript::default();
        assert!(t.last_user_message().is_none());
        t.push_text("system note");
        assert!(t.last_user_message().is_none(), "system notes are not user turns");
        t.append_delta(
            Some("a1"),
            Some("p1"),
            MsgRole::Assistant,
            PartKind::Assistant,
            "reply",
        );
        assert!(t.last_user_message().is_none(), "assistant turns do not count");
    }

    #[test]
    fn last_user_message_returns_the_most_recent_user_turn() {
        let mut t = Transcript::default();
        t.push_user("first");
        t.append_delta(
            Some("a1"),
            Some("p1"),
            MsgRole::Assistant,
            PartKind::Assistant,
            "reply",
        );
        t.push_user("second");
        let m = t.last_user_message().expect("a user turn exists");
        assert_eq!(m.parts.first().map(|p| p.text.as_str()), Some("second"));
    }

    #[test]
    fn last_user_message_returns_even_with_empty_id() {
        // An un-landed user turn (empty id) must still be surfaced so the caller
        // can report it; the lookup itself never skips empty ids.
        let mut t = Transcript::default();
        t.messages.push(Message {
            id: String::new(),
            role: MsgRole::User,
            ..Default::default()
        });
        let m = t.last_user_message().expect("empty-id user turn is still returned");
        assert_eq!(m.id, "");
    }

    // ---- /fork: adopt the real server message id ---------------------------

    #[test]
    fn push_user_with_id_adopts_real_id_on_dedupe() {
        let mut t = Transcript::default();
        t.push_user("hello");
        assert_eq!(t.last_user_message().unwrap().id, "__user1");
        // The server echo carries the real id: dedupe (no new turn) + adopt id.
        t.push_user_with_id("hello", Some("msg_real"));
        let users: Vec<&Message> =
            t.messages.iter().filter(|m| m.role == MsgRole::User).collect();
        assert_eq!(users.len(), 1, "dedupe must not add a second user turn");
        assert_eq!(t.last_user_message().unwrap().id, "msg_real");
        // The real id resolves through msg_index; no stale synthetic key.
        let idx = *t.msg_index.get("msg_real").expect("real id is indexed");
        assert_eq!(t.messages[idx].role, MsgRole::User);
        assert!(!t.msg_index.contains_key("__user1"));

        // A genuinely new turn with a real id uses it directly and is indexed.
        t.push_user_with_id("second", Some("msg_2"));
        assert_eq!(t.last_user_message().unwrap().id, "msg_2");
        assert_eq!(t.msg_index.get("msg_2").copied(), Some(t.messages.len() - 1));
    }

    #[test]
    fn wrap_styled_keeps_graphemes_intact_and_fits_width_red_first() {
        let corpus = [
            "a",
            "中",
            "😀",
            "👨\u{200D}👩\u{200D}👧\u{200D}👦",
            "⚠\u{FE0F}",
            "❤\u{FE0E}",
            "👍\u{1F3FD}",
            "🇨🇳",
            "1\u{FE0F}\u{20E3}",
            "e\u{0301}",
        ];
        for g_raw in corpus {
            let g = cjk::normalize_visible(g_raw);
            let w = cjk::display_width(&g).max(1);
            let line = Line::from(Span::styled(format!("{g_raw}{g_raw}"), Style::default()));
            let rows = wrap_styled(&line, w);
            let got: Vec<String> = rows.iter().map(line_text).collect();
            assert_eq!(
                got,
                vec![g.clone(), g.clone()],
                "cluster {g_raw:?} (normalized {g:?}, w={w}) split or miswrapped: {got:?}"
            );
            for r in &got {
                assert!(cjk::display_width(r) <= w, "row {r:?} exceeds width {w}");
            }
        }
    }

    #[test]
    fn wrap_styled_keeps_grapheme_split_across_spans_intact_red_first() {
        let fam = "👨\u{200D}👩\u{200D}👧\u{200D}👦";
        let line = Line::from(vec![
            Span::styled("👨\u{200D}".to_string(), Style::default()),
            Span::styled("👩\u{200D}👧\u{200D}👦".to_string(), Style::default()),
        ]);
        let rows = wrap_styled(&line, 2);
        assert_eq!(rows.len(), 1, "one 2-col grapheme must stay on one row");
        assert_eq!(line_text(&rows[0]), fam);
    }

    #[test]
    fn styled_tail_grapheme_corpus_rows_fit_width_red_first() {
        let fam = "👨\u{200D}👩\u{200D}👧\u{200D}👦";
        let mut t = Transcript::default();
        let text = format!(
            "{}{}{}",
            fam.repeat(8),
            "⚠\u{FE0F}".repeat(8),
            "e\u{0301}".repeat(8)
        );
        t.append_delta(
            Some("m1"),
            Some("p1"),
            MsgRole::Assistant,
            PartKind::Assistant,
            &text,
        );
        for width in [10usize, 20, 37] {
            let rows = t.styled_tail(&Theme::Light, width, 20);
            assert!(!rows.is_empty());
            for r in &rows {
                let s = line_text(r);
                assert!(
                    cjk::display_width(&s) <= width,
                    "width {width}: row {s:?} overflows"
                );
                let fam_count = s.matches(fam).count();
                for base in ["👨", "👩", "👧", "👦"] {
                    assert_eq!(
                        s.matches(base).count(),
                        fam_count,
                        "width {width}: row split a ZWJ cluster: {s:?}"
                    );
                }
            }
        }
    }

    #[test]
    fn truncate_chars_is_grapheme_safe_red_first() {
        let fam = "👨\u{200D}👩\u{200D}👧\u{200D}👦";
        let s = format!("{fam}{fam}z");
        assert_eq!(truncate_chars(&s, 1), format!("{fam}…"));
    }

    #[test]
    fn styled_len_at_matches_width_aware_render_lines() {
        let table = "| h0 | h1 | h2 | h3 | h4 | h5 | h6 | h7 | h8 | h9 |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n| 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |";
        let mut t = Transcript::default();
        t.append_delta(
            Some("m1"),
            Some("p1"),
            MsgRole::Assistant,
            PartKind::Assistant,
            table,
        );
        assert_eq!(t.styled_len(), 5);
        assert_eq!(t.styled_len_at(Some(160)), 5);
        assert_eq!(t.styled_len_at(Some(38)), 3);
        assert_eq!(
            t.styled_len_at(Some(38)),
            t.styled_logical_lines_opts(&Theme::Dark, RenderOpts::default(), Some(38))
                .len()
        );
    }

    #[test]
    fn push_user_with_id_ignores_blank_or_synthetic_ids() {
        let mut t = Transcript::default();
        t.push_user("hi");
        let before = t.last_user_message().unwrap().id.clone();
        t.push_user_with_id("hi", Some("   "));
        assert_eq!(t.last_user_message().unwrap().id, before, "blank id ignored");
        t.push_user_with_id("hi", Some("__user99"));
        assert_eq!(t.last_user_message().unwrap().id, before, "synthetic id ignored");
        assert_eq!(
            t.messages.iter().filter(|m| m.role == MsgRole::User).count(),
            1,
            "ignored ids must not duplicate the turn"
        );
    }

    // ---- K2: part identity scoped by (message_id, part_id) ------------------

    #[test]
    fn part_index_scoped_by_message_same_part_id_no_collision_red_first() {
        let mut t = Transcript::default();
        t.insert_part(
            "m1",
            "p1",
            MsgRole::Assistant,
            PartKind::Assistant,
            "first",
            None,
            None,
            None,
        );
        t.insert_part(
            "m2",
            "p1",
            MsgRole::Assistant,
            PartKind::Assistant,
            "second",
            None,
            None,
            None,
        );
        if std::env::var("K2_PART_INDEX_RED").is_ok() {
            assert_eq!(
                t.messages.len(),
                1,
                "RED: same part_id across messages must collide (counterfactual)"
            );
            return;
        }
        assert_eq!(t.messages.len(), 2, "same part_id in two messages must not collide");
        assert_eq!(t.messages[0].id, "m1");
        assert_eq!(t.messages[0].parts[0].text, "first");
        assert_eq!(t.messages[1].id, "m2");
        assert_eq!(t.messages[1].parts[0].text, "second");
    }

    #[test]
    fn upsert_tool_identified_attaches_to_owning_message_red_first() {
        let mut t = Transcript::default();
        t.insert_part("m1", "p1", MsgRole::Assistant, PartKind::Assistant, "a", None, None, None);
        t.insert_part("m2", "p2", MsgRole::Assistant, PartKind::Assistant, "b", None, None, None);
        t.upsert_tool_identified(
            Some("m1"),
            Some("prt_tool"),
            Some("c1"),
            "bash",
            Some("completed"),
            Some("ok"),
            None,
        );
        let tool_in = |t: &Transcript, mid: &str| {
            t.messages
                .iter()
                .find(|m| m.id == mid)
                .map(|m| m.parts.iter().filter(|p| p.kind == PartKind::Tool).count())
                .unwrap_or(0)
        };
        if std::env::var("K2_TOOL_OWNER_RED").is_ok() {
            assert_eq!(
                tool_in(&t, "m2"),
                1,
                "RED: tool must attach to the last assistant message (counterfactual)"
            );
            return;
        }
        assert_eq!(tool_in(&t, "m1"), 1, "tool must attach to its owning message m1");
        assert_eq!(tool_in(&t, "m2"), 0, "tool must not attach to the last assistant message");
        let p = &t.messages[0].parts[1];
        assert_eq!(p.call_id.as_deref(), Some("c1"));
        assert_eq!(p.tool_name.as_deref(), Some("bash"));
    }

    #[test]
    fn tool_identity_converges_live_part_id_and_history_native_id() {
        let mut t = Transcript::default();
        // Live frame arrives first keyed by callID / bridge partID.
        t.upsert_tool_identified(
            Some("m1"),
            Some("c1"),
            Some("c1"),
            "bash",
            Some("running"),
            Some("partial"),
            None,
        );
        // History snapshot later carries the kernel-native tool part id.
        t.insert_part_with_call(
            "m1",
            "m1:tool_call:c1",
            Some("c1"),
            MsgRole::Assistant,
            PartKind::Tool,
            "final-output",
            Some("bash"),
            Some("completed"),
            None,
        );
        let m1 = t.messages.iter().find(|m| m.id == "m1").expect("m1");
        assert_eq!(m1.parts.len(), 1, "live and history tool part must converge");
        assert_eq!(m1.parts[0].id, "m1:tool_call:c1", "native id wins");
        assert_eq!(m1.parts[0].text, "final-output");
        // Late replay of the same live result must not duplicate output or
        // regress the hydrated terminal state.
        t.upsert_tool_identified(
            Some("m1"),
            Some("c1"),
            Some("c1"),
            "bash",
            Some("running"),
            Some("final-output"),
            None,
        );
        let m1 = t.messages.iter().find(|m| m.id == "m1").expect("m1");
        assert_eq!(m1.parts.len(), 1, "replay must not add a duplicate part");
        assert_eq!(m1.parts[0].text, "final-output", "no duplicated output");
        assert_eq!(m1.parts[0].tool_state.as_deref(), Some("completed"));
    }

    #[test]
    fn render_normalizes_visible_sequences_red_first() {
        let mut t = Transcript::default();
        t.push_text("\u{FF76}\u{FF9E}X");
        t.append_delta(
            Some("m1"),
            Some("p1"),
            MsgRole::Assistant,
            PartKind::Assistant,
            "\u{270C}\u{FE0F}\u{1F3FD} \u{231A}\u{FE0E} \u{FF8A}\u{FF9F}X",
        );
        t.upsert_tool(
            Some("c1"),
            "grep",
            Some("done"),
            None,
            Some(r#"{"pattern":"\uFF76\uFF9EX"}"#),
        );
        let styled = texts(&t.styled_logical_lines(&Theme::Light)).join("\n");
        assert!(styled.contains("ガX"), "halfwidth kana not normalized: {styled}");
        assert!(
            styled.contains("✌\u{1F3FD}"),
            "skin sequence not normalized: {styled}"
        );
        assert!(styled.contains("⌚"), "VS15 not stripped: {styled}");
        assert!(styled.contains("パX"), "semi-voiced kana not normalized: {styled}");
        assert!(
            styled.contains("pattern=\"ガX\""),
            "tool param summary not normalized: {styled}"
        );
        assert!(
            !styled.contains('\u{FF9E}')
                && !styled.contains('\u{FF9F}')
                && !styled.contains('\u{FE0E}'),
            "raw non-normalizable glyph leaked: {styled}"
        );
    }

    #[test]
    fn wrap_styled_normalizes_span_text_red_first() {
        let line = Line::from(Span::raw("\u{FF76}\u{FF9E}X"));
        let rows = wrap_styled(&line, 10);
        assert_eq!(line_text(&rows[0]), "ガX");
        assert!(cjk::display_width(&line_text(&rows[0])) <= 10);
    }
}
