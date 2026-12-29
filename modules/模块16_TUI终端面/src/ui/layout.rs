use std::time::{Duration, Instant};

use ratatui::layout::{Alignment, Constraint, Direction, Layout, Rect};
use ratatui::style::{Color, Modifier, Style};
use ratatui::text::{Line, Span};
use ratatui::widgets::{Block, Clear, Paragraph};
use ratatui::Frame;
use unicode_segmentation::UnicodeSegmentation;

use crate::bridge::client::SessionInfo;
use crate::bridge::event_adapter::PendingDecision;
use crate::ui::cluster_tree::ClusterTree;
use crate::ui::composer::Composer;
use crate::ui::cjk;
use crate::ui::modal::{ConfirmChoice, Modal, ModalKind};
use crate::ui::palette::{Palette, PaletteKind};
use crate::ui::scroll::ScrollState;
use crate::ui::theme::Theme;
use crate::ui::transcript::{SearchState, Transcript};

/// View model handed to the renderer. The four original fields
/// (`title` / `transcript` / `scroll` / `cluster`) are kept for compatibility;
/// the rest was appended across the B0/B1/B2 work.
pub struct ViewState {
    pub title: String,
    pub transcript: Transcript,
    pub scroll: ScrollState,
    pub cluster: ClusterTree,
    pub composer: Composer,
    pub modal: Modal,
    pub mode_label: String,
    /// Custom-agent badge label (the bound agent id). `None` = unbound (`eureka`),
    /// in which case no badge is drawn on the composer's first row.
    pub agent_label: Option<String>,
    /// Optional model / variant locked by the bound custom agent. When present
    /// the badge shows them ahead of the id and `fit_badge` drops them first on a
    /// narrow window (id is the highest-priority segment).
    pub agent_model: Option<String>,
    pub agent_variant: Option<String>,
    /// Local session index keyed by id: `(parent, title, workspace_root)`.
    pub sessions: std::collections::BTreeMap<String, (Option<String>, String, Option<String>)>,
    pub pending: Option<PendingDecision>,
    /// In-session transcript search (Ctrl-F / `/find`); the search line reuses
    /// the footer hint row so the four-band layout is unchanged.
    pub search: SearchState,

    // ---- streaming / feedback ----
    pub busy: bool,
    pub busy_since: Option<Instant>,
    pub connected: bool,
    pub interrupt_requested: bool,
    pub error_banner: Option<String>,
    pub toast: Option<(String, Instant)>,
    /// Frame ids already applied (bounded); makes replayed/duplicate SSE frames
    /// idempotent so an incremental delta is not appended twice.
    pub recent_frame_ids: std::collections::HashSet<String>,
    pub recent_frame_order: std::collections::VecDeque<String>,
    /// Event ids of canonical terminal frames already displayed (used to drop
    /// the legacy/compat `session.idle` that shares the same event id).
    pub seen_terminal_ids: std::collections::HashSet<String>,
    /// After an interrupt, content frames of the (now cancelled) stream are
    /// suppressed until a new user turn / prompt starts.
    pub stream_suppressed: bool,

    // ---- session / sidebar ----
    pub current_session: Option<String>,
    pub sessions_list: Vec<SessionInfo>,
    /// Workspace-directory catalog truth for the active workspace. `Some` means
    /// the catalog endpoint loaded successfully (the session list is the
    /// directory list, even when empty); `None` means not loaded / fell back to
    /// the legacy bridge+local-index source.
    pub session_catalog: Option<Vec<SessionInfo>>,
    pub sidebar_override: Option<bool>,
    pub sidebar_offset: usize,
    pub exit_armed: Option<Instant>,
    pub interrupt_armed: Option<Instant>,

    // ---- B2: theme / palette / leader / environment ----
    pub theme: Theme,
    /// True when the terminal is (best-effort) judged unable to render 24-bit
    /// SGR. The hint row then shows a "配色已降级" notice instead of silently
    /// displaying wrong colors. Set once at real startup (`run_terminal`); stays
    /// false in tests so hint assertions are stable.
    pub color_degraded: bool,
    pub palette: Palette,
    pub leader_armed: Option<Instant>,
    pub cwd: String,
    pub branch: String,
    /// Active workspace root used to filter the cluster tree / derived views.
    /// Kept in sync by the app with its own `workspace_root`.
    pub workspace_root: String,

    /// Monotonic reference for the startup loading spinner so its phase keeps
    /// advancing even before `busy_since` is set (W4 SH-002 / CH spinner fix).
    pub started_at: Instant,
    /// Last rendered terminal width. Ctrl-B inverts the *effective* sidebar
    /// visibility (auto rules included) instead of the tri-state override, so a
    /// single press always takes effect (W4 CH-003 fix).
    pub last_width: u16,
    /// Standalone which-key panel pinned by Ctrl+Alt+K (SH-031). Independent of
    /// the leader-armed panel so both entry points can show the keymap.
    pub whichkey_pinned: bool,

    // ---- W7M: turn lifecycle / mode / tool aggregation ----
    /// Last time an accepted (current-session) frame arrived. Drives the
    /// "no response" fallback so a dead stream cannot spin forever.
    pub last_event_at: Option<Instant>,
    /// True when `busy` has had no accepted frame for the stall window.
    pub stalled: bool,
    /// C4: tool-call generation phase (the tool name, e.g. `write`). Set from a
    /// `session.status` frame carrying `phase:"tool_call"` + `tools`; cleared by
    /// any text/tool/terminal frame (the model has returned to visible output or
    /// the turn has ended). While present the stalled fallback must not fire.
    pub phase: Option<String>,
    /// Monotonic reference for when `phase` was first observed; drives the
    /// `... Ns` suffix. Set only on a phase transition, so repeated phase frames
    /// do not reset the elapsed counter.
    pub phase_since: Option<Instant>,
    /// Once a turn reaches a terminal frame (idle/terminal/error) later late
    /// content frames of the SAME turn must not re-arm `busy` (W7M-A root fix).
    pub turn_closed: bool,
    /// Current governance tier label (贤者/指挥/议会/疯狂) as reported by the bridge.
    pub gov_mode: Option<String>,
    /// Persistent human compaction state label (compacting / succeeded seq /
    /// failed-retry / cancelled-retry / only-summary). Rendered as its own status
    /// segment so the state survives transient toasts.
    pub compact_status: Option<String>,
    /// True while a compaction operation is actively running. Drives the
    /// breathing-dot prefix on the compaction status segment (Compacting only).
    pub compact_active: bool,
    /// Wall-clock anchor for the breathing animation. Set once when a compaction
    /// turns active; the renderer derives the frame from `elapsed()` (300ms/frame,
    /// tick-rate independent). `None` when not breathing.
    pub compact_since: Option<Instant>,
    /// True while a background `/fork` worker is in flight. Drives the persistent
    /// "分叉中... Ns" status segment so a slow fork (large sessions) stays human-
    /// visible past the transient toast lifetime.
    pub fork_active: bool,
    /// Wall-clock anchor for the fork spinner + elapsed seconds. `None` when idle.
    pub fork_since: Option<Instant>,
    /// W4c: selected unified reasoning level. `None` renders as `think:auto`.
    pub think_level: Option<String>,
    /// Per-tool-name invocation counts for the single-line tool status.
    pub tool_counts: std::collections::BTreeMap<String, usize>,
    /// Call ids already counted (so one tool call is counted once, not once per
    /// running/completed heartbeat).
    pub tool_seen_calls: std::collections::HashSet<String>,
    pub tool_running: usize,
    pub tool_completed: usize,
    pub tool_failed: usize,
    /// Child sessions whose completion summary was already surfaced in the
    /// parent (dedupe so one child completion is one line, not a flood).
    pub seen_child_done: std::collections::HashSet<String>,
    /// W7Q-B: expand the (default-folded) reasoning block. Ctrl-R toggles.
    pub expand_reasoning: bool,
    /// W7Q-B: expand the (default-capped) tool output. Ctrl-O toggles.
    pub expand_tools: bool,

    // ---- context usage (numerator = usage.prompt_tokens; denominator = limit) ----
    /// Context-length numerator: the last usage-bearing assistant message's
    /// `prompt_tokens`. `None` = never observed (segment hidden; never faked).
    pub context_input: Option<u64>,
    /// Context-window denominator: the current model's `limit.context` (config
    /// value). `None` = unknown -> show `Ctx <input> tok` only, no percentage.
    pub context_limit: Option<u64>,
}

impl ViewState {
    /// Effective sidebar visibility for a given terminal width: honour the
    /// manual override when set, otherwise auto-show on wide terminals, always
    /// gated by a hard minimum width.
    pub fn sidebar_effective(&self, width: u16) -> bool {
        let auto = match self.sidebar_override {
            Some(v) => v,
            None => width >= 100,
        };
        auto && width >= 48
    }

    /// Inner width of the transcript pane for a terminal of `width` columns,
    /// mirroring `plan_bands` (sidebar width + 2 border columns).
    pub fn transcript_inner_width(&self, width: u16) -> usize {
        let side_w = if self.sidebar_effective(width) {
            (width / 3).clamp(20, 42)
        } else {
            0
        };
        width.saturating_sub(side_w).saturating_sub(2).max(1) as usize
    }

    /// Width-aware logical line count using the last rendered terminal width.
    pub fn transcript_len(&self) -> usize {
        self.transcript
            .styled_len_at(Some(self.transcript_inner_width(self.last_width)))
    }
}

impl Default for ViewState {
    fn default() -> Self {
        ViewState {
            title: "eureka-tui".to_string(),
            transcript: Transcript::default(),
            scroll: ScrollState::default(),
            cluster: ClusterTree::default(),
            composer: Composer::default(),
            modal: Modal::default(),
            mode_label: "档位: (未定)".to_string(),
            agent_label: None,
            agent_model: None,
            agent_variant: None,
            sessions: std::collections::BTreeMap::new(),
            pending: None,
            search: SearchState::default(),
            busy: false,
            busy_since: None,
            connected: false,
            interrupt_requested: false,
            error_banner: None,
            toast: None,
            recent_frame_ids: std::collections::HashSet::new(),
            recent_frame_order: std::collections::VecDeque::new(),
            seen_terminal_ids: std::collections::HashSet::new(),
            stream_suppressed: false,
            current_session: None,
            sessions_list: Vec::new(),
            session_catalog: None,
            sidebar_override: None,
            sidebar_offset: 0,
            exit_armed: None,
            interrupt_armed: None,
            theme: Theme::Light,
            color_degraded: false,
            palette: Palette::default(),
            leader_armed: None,
            cwd: String::new(),
            branch: String::new(),
            workspace_root: String::new(),
            started_at: Instant::now(),
            last_width: 100,
            whichkey_pinned: false,
            last_event_at: None,
            stalled: false,
            phase: None,
            phase_since: None,
            turn_closed: false,
            gov_mode: None,
            compact_status: None,
            compact_active: false,
            compact_since: None,
            fork_active: false,
            fork_since: None,
            think_level: None,
            tool_counts: std::collections::BTreeMap::new(),
            tool_seen_calls: std::collections::HashSet::new(),
            tool_running: 0,
            tool_completed: 0,
            tool_failed: 0,
            seen_child_done: std::collections::HashSet::new(),
            expand_reasoning: false,
            expand_tools: false,
            context_input: None,
            context_limit: None,
        }
    }
}

const SPINNER: [&str; 10] = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"];

/// Home is shown whenever the visible timeline is empty (a brand-new session or
/// startup), but not while an error banner / pending decision needs attention.
fn is_home(view: &ViewState) -> bool {
    view.transcript.is_empty() && view.error_banner.is_none() && view.pending.is_none()
}

/// Minimum terminal size for the four-band layout. Below this the bands would
/// crush into each other, so we render a single-screen "too small" notice.
pub const MIN_COLS: u16 = 40;
pub const MIN_ROWS: u16 = 12;

/// Resolved geometry of the normal four-band layout. All rects are absolute
/// (relative to the frame area) so callers and the grid dump share one source.
#[derive(Debug, Clone, Copy)]
pub struct Bands {
    pub transcript: Rect,
    pub sidebar: Option<Rect>,
    pub composer: Rect,
    pub hint: Rect,
    pub status: Rect,
}

/// Composer height given the terminal row count: grow with the number of typed
/// lines up to 8, but never starve the transcript (always leave >= 4 rows).
fn composer_height(view: &ViewState, rows: u16) -> u16 {
    let desired = view.composer.text().split('\n').count().clamp(1, 8) as u16;
    let cap = rows.saturating_sub(6).clamp(1, 8);
    desired.min(cap).max(1)
}

/// Compute the four vertical bands (plus optional sidebar). `None` means the
/// window is too small and the caller should take the single-screen fallback.
pub fn plan_bands(area: Rect, view: &ViewState) -> Option<Bands> {
    if area.width < MIN_COLS || area.height < MIN_ROWS {
        return None;
    }
    let composer_h = composer_height(view, area.height);
    let chunks = Layout::default()
        .direction(Direction::Vertical)
        .constraints([
            Constraint::Min(1),
            Constraint::Length(composer_h),
            Constraint::Length(1),
            Constraint::Length(1),
        ])
        .split(area);
    let main_area = chunks[0];
    let composer = chunks[1];
    let hint = chunks[2];
    let status = chunks[3];

    // Sidebar: auto by width (stable, never pops in on first content), with a
    // manual override cycle (Ctrl-B) and a hard minimum width.
    let (transcript, sidebar) = if view.sidebar_effective(area.width) {
        let side_w = (area.width / 3).clamp(20, 42);
        let cols = Layout::default()
            .direction(Direction::Horizontal)
            .constraints([Constraint::Min(20), Constraint::Length(side_w)])
            .split(main_area);
        (cols[0], Some(cols[1]))
    } else {
        (main_area, None)
    };

    Some(Bands {
        transcript,
        sidebar,
        composer,
        hint,
        status,
    })
}

/// Single-screen fallback for windows smaller than [`MIN_COLS`] x [`MIN_ROWS`].
fn render_too_small(frame: &mut Frame, view: &ViewState, area: Rect) {
    let theme = view.theme;
    let msg = format!(
        "窗口过小: 请放大到 >={}x{} (当前 {}x{})",
        MIN_COLS, MIN_ROWS, area.width, area.height
    );
    // Wrap to the available width so the full notice stays readable even at very
    // narrow sizes (a truncated single line was the old failure mode).
    let mut lines: Vec<Line> = vec![Line::from("")];
    for part in cjk::wrap_text(&msg, area.width.max(1) as usize) {
        lines.push(Line::from(Span::styled(
            part,
            Style::default()
                .fg(theme.error())
                .add_modifier(Modifier::BOLD),
        )));
    }
    let para = Paragraph::new(lines).alignment(Alignment::Center);
    frame.render_widget(para, area);
}

/// Build the append-only diagnostic JSON line for the grid dump. Contains only
/// structural fields (sizes / theme name / rects / flags) - never user content
/// or secrets. `truecolor` reflects the effective paint mode.
pub fn grid_dump_json(view: &ViewState, cols: u16, rows: u16, ts_millis: u64) -> String {
    let area = Rect {
        x: 0,
        y: 0,
        width: cols,
        height: rows,
    };
    let theme = view.theme.name().replace('\\', "\\\\").replace('"', "\\\"");
    let truecolor = !view.color_degraded;
    let welcome = is_home(view);
    let (composer_h, transcript, sidebar, composer, hint, status) = match plan_bands(area, view) {
        Some(b) => (
            b.composer.height,
            b.transcript,
            b.sidebar,
            b.composer,
            b.hint,
            b.status,
        ),
        None => {
            // Too-small fallback is one full-screen band; zero the others.
            let zero = Rect {
                x: 0,
                y: rows,
                width: 0,
                height: 0,
            };
            (0u16, area, None, zero, zero, zero)
        }
    };
    let rect = |r: Rect| {
        format!(
            "[{},{},{},{}]",
            r.y,
            r.x,
            r.y.saturating_add(r.height),
            r.x.saturating_add(r.width)
        )
    };
    let sidebar_json = match sidebar {
        Some(r) => rect(r),
        None => "null".to_string(),
    };
    format!(
        "{{\"ts\":{ts_millis},\"rows\":{rows},\"cols\":{cols},\"theme\":\"{theme}\",\"truecolor\":{truecolor},\"composer_h\":{composer_h},\"rects\":{{\"transcript\":{},\"sidebar\":{},\"composer\":{},\"hint\":{},\"status\":{}}},\"welcome\":{welcome}}}",
        rect(transcript),
        sidebar_json,
        rect(composer),
        rect(hint),
        rect(status),
    )
}

/// Append one grid-dump line. Fail-silent: a bad path or unwritable disk must
/// never crash the TUI or interrupt rendering.
fn dump_grid_line(path: &std::path::Path, view: &ViewState, cols: u16, rows: u16) {
    use std::io::Write;
    let ts = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_millis() as u64)
        .unwrap_or(0);
    let line = grid_dump_json(view, cols, rows, ts);
    if let Ok(mut f) = std::fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(path)
    {
        let _ = writeln!(f, "{line}");
    }
}

/// Pure render pass: transcript (fills) + composer + hint row + status row, with
/// an optional right sidebar, home screen, palette and which-key overlays.
pub fn render_ui(frame: &mut Frame, view: &ViewState) {
    let area = frame.area();
    if area.width == 0 || area.height == 0 {
        return;
    }
    let theme = view.theme;

    // Solarized rays a reproducible base03 surface; light leaves the terminal
    // background untouched. Painting the whole area first also clears any stale
    // glyphs from a previous frame.
    frame.render_widget(
        Block::default().style(Style::default().bg(theme.bg()).fg(theme.fg())),
        area,
    );

    // Too-small windows get a single-screen notice instead of a crushed four-band
    // layout (the bands + sidebar cannot fit); this is the "never blow up" guard.
    let bands = match plan_bands(area, view) {
        Some(b) => b,
        None => {
            render_too_small(frame, view, area);
            return;
        }
    };
    let transcript_area = bands.transcript;
    let sidebar_area = bands.sidebar;
    let composer_area = bands.composer;
    let hint_area = bands.hint;
    let status_area = bands.status;

    // ---- transcript / home ----
    let block = Block::bordered()
        .border_style(Style::default().fg(theme.border()))
        .title(Line::from(Span::styled(
            transcript_title(view),
            Style::default().fg(theme.accent()),
        )));
    let inner = block.inner(transcript_area);
    frame.render_widget(block, transcript_area);
    if inner.width > 0 && inner.height > 0 {
        if is_home(view) {
            render_home(frame, view, inner);
        } else {
            let width = inner.width as usize;
            let height = inner.height as usize;
            let opts = crate::ui::transcript::RenderOpts {
                expand_reasoning: view.expand_reasoning,
                expand_tools: view.expand_tools,
            };
            let searching = view.search.active && view.search.has_query();
            let rows = if view.scroll.follow {
                if searching {
                    view.transcript.styled_tail_search(
                        &theme,
                        opts,
                        width,
                        height,
                        &view.search.matches,
                        view.search.current,
                    )
                } else {
                    view.transcript.styled_tail_opts(&theme, opts, width, height)
                }
            } else if searching {
                view.transcript.styled_window_search(
                    &theme,
                    opts,
                    view.scroll.offset,
                    width,
                    height,
                    &view.search.matches,
                    view.search.current,
                )
            } else {
                view.transcript
                    .styled_window_opts(&theme, opts, view.scroll.offset, width, height)
            };
            frame.render_widget(Paragraph::new(rows), inner);
        }
    }

    // ---- sidebar ----
    if let Some(sarea) = sidebar_area {
        render_sidebar(frame, view, sarea);
    }

    // ---- composer ----
    render_composer(frame, view, composer_area);

    // ---- hint + status ----
    if hint_area.height > 0 {
        // 本地纯对话降级态：常驻显式提示，优先于普通快捷键提示（不静默）。
        if is_local_trial(view) {
            frame.render_widget(
                Paragraph::new(Line::from(Span::styled(
                    LOCAL_TRIAL_NOTICE,
                    Style::default().fg(theme.accent_alt()).add_modifier(Modifier::BOLD),
                ))),
                hint_area,
            );
        } else {
            frame.render_widget(
                Paragraph::new(Line::from(Span::styled(
                    hint_text(view),
                    Style::default().fg(theme.muted()),
                ))),
                hint_area,
            );
        }
    }
    if status_area.height > 0 {
        frame.render_widget(
            Paragraph::new(status_line(view, Some(inner.width as usize))),
            status_area,
        );
    }

    // ---- overlays (draw order: pending < palette/which-key < modal < toast) ----
    // The modal is drawn last among the input surfaces so the top-of-stack
    // dialog is visually above a background palette / which-key panel.
    if let Some(p) = &view.pending {
        render_pending(frame, view, p, area);
    }
    if view.palette.visible {
        render_palette(frame, view, area, composer_area.y);
    } else if view.leader_armed.is_some() || view.whichkey_pinned {
        render_whichkey(frame, view, area, composer_area.y);
    }
    if view.modal.visible {
        render_modal(frame, view, area);
    }
    // Toasts render in the footer (hint row), never as a floating box over the
    // transcript/sidebar: a startup toast (file index ready / history loaded)
    // must never hide the right sidebar or break its assertions.
    if let Some((msg, born)) = &view.toast {
        if born.elapsed() <= Duration::from_secs(5) {
            render_toast(frame, view, msg, hint_area);
        }
    }
}

/// 本地纯对话降级态常驻提示（与 renderer 横幅同文案语义）。
pub const LOCAL_TRIAL_NOTICE: &str = "本地试用模型不支持任何 eureka 功能";

/// 是否处于本地纯对话降级态：内核会话绑定为 `local-chat`，或模型为随包本地模型。
///
/// 纯函数（可单测）：只要消费方可见信号命中其一即视为降级，避免静默。
pub fn is_local_trial(view: &ViewState) -> bool {
    let agent_hit = view
        .agent_label
        .as_deref()
        .map(|a| a.trim().eq_ignore_ascii_case("local-chat"))
        .unwrap_or(false);
    let model_hit = view
        .agent_model
        .as_deref()
        .map(|m| m.to_ascii_lowercase().contains("qwen2.5-0.5b-instruct-q3_k_m"))
        .unwrap_or(false);
    agent_hit || model_hit
}

fn transcript_title(view: &ViewState) -> String {
    let mut t = if let Some(sid) = &view.current_session {
        format!(" {} | {} ", view.title, short_id(sid))
    } else {
        format!(" {} ", view.title)
    };
    if view.busy {
        t.push_str("...");
    }
    cjk::normalize_visible(&t)
}

fn render_home(frame: &mut Frame, view: &ViewState, inner: Rect) {
    let theme = view.theme;
    let tier = cjk::normalize_visible(
        &view
            .gov_mode
            .clone()
            .unwrap_or_else(|| "未知".to_string()),
    );
    let mut lines: Vec<Line> = vec![
        Line::from(""),
        Line::from(Span::styled(
            "  ⚡ eureka",
            Style::default()
                .fg(theme.accent())
                .add_modifier(Modifier::BOLD),
        )),
        Line::from(Span::styled(
            "  长程实践 Agent | 终端界面",
            Style::default().fg(theme.muted()),
        )),
        Line::from(""),
    ];
    if view.connected {
        lines.push(Line::from(Span::styled(
            "  * 已连接桥服务",
            Style::default().fg(theme.user()),
        )));
    } else {
        // Advance from app start so the loading braille actually animates even
        // while disconnected (busy_since is None here).
        let (spin, _) = spinner(Some(view.started_at));
        lines.push(Line::from(Span::styled(
            format!("  {spin} 连接桥服务 | 加载中..."),
            Style::default().fg(theme.accent()),
        )));
    }
    // Status ribbon: mode + theme, so a fresh session is not a blank void.
    lines.push(Line::from(vec![
        Span::styled("  档位 ", Style::default().fg(theme.muted())),
        Span::styled(
            tier,
            Style::default()
                .fg(theme.mode_badge())
                .add_modifier(Modifier::BOLD),
        ),
        Span::styled("   主题 ", Style::default().fg(theme.muted())),
        Span::styled(view.theme.name().to_string(), Style::default().fg(theme.accent())),
    ]));
    lines.push(Line::from(""));
    lines.push(Line::from(Span::styled(
        "  常用命令",
        Style::default().fg(theme.accent()).add_modifier(Modifier::BOLD),
    )));
    for (cmd, desc) in [
        ("/new", "新建会话"),
        ("/mode", "查看/切换 贤者|指挥|议会|疯狂"),
        ("/theme solarized", "切换主题"),
        ("/sessions", "会话列表"),
        ("/help", "全部命令与快捷键"),
    ] {
        lines.push(Line::from(vec![
            Span::styled(format!("    {cmd:<16} "), Style::default().fg(theme.tool())),
            Span::styled(desc.to_string(), Style::default().fg(theme.muted())),
        ]));
    }
    lines.push(Line::from(""));
    lines.push(Line::from(Span::styled(
        "  输入消息开始 | /new 新建会话 | Ctrl-P 命令面板 | Ctrl-X 键位",
        Style::default().fg(theme.muted()),
    )));
    let pad = (inner.height as usize).saturating_sub(lines.len()) / 3;
    let mut all: Vec<Line> = Vec::new();
    for _ in 0..pad {
        all.push(Line::from(""));
    }
    all.extend(lines);
    frame.render_widget(Paragraph::new(all), inner);
}

fn render_sidebar(frame: &mut Frame, view: &ViewState, area: Rect) {
    let theme = view.theme;
    let cblock = Block::bordered()
        .border_style(Style::default().fg(theme.border()))
        .title(Line::from(Span::styled(
            format!(" 会话 ({}) ", view.cluster.len()),
            Style::default().fg(theme.accent()),
        )));
    let cinner = cblock.inner(area);
    frame.render_widget(cblock, area);
    if cinner.width == 0 || cinner.height == 0 {
        return;
    }
    let max_w = cinner.width as usize;
    let max_h = cinner.height as usize;
    let lines: Vec<Line> = if view.cluster.is_empty() {
        vec![Line::from(Span::styled(
            "（无会话）",
            Style::default().fg(theme.muted()),
        ))]
    } else {
        let off = view.sidebar_offset.min(view.cluster.nodes.len().saturating_sub(1));
        view.cluster
            .nodes
            .iter()
            .skip(off)
            .take(max_h)
            .map(|n| {
                let label = if n.label.is_empty() { n.id.as_str() } else { n.label.as_str() };
                let text = clip(&format!("{}{}", "  ".repeat(n.depth), label), max_w.saturating_sub(2));
                let is_cur = view.current_session.as_deref() == Some(n.id.as_str());
                let style = if is_cur {
                    Style::default()
                        .fg(theme.accent())
                        .add_modifier(Modifier::BOLD)
                } else {
                    Style::default().fg(theme.assistant())
                };
                let prefix = if is_cur { "▸ " } else { "  " };
                Line::from(Span::styled(format!("{prefix}{text}"), style))
            })
            .collect()
    };
    frame.render_widget(Paragraph::new(lines), cinner);
}

/// Right-side composer badge for the active custom agent. `None` when unbound
/// (`eureka`), so no badge is drawn. A locked variant / model is shown ahead of
/// the id; [`fit_badge`] drops them first on a narrow window and only clips the
/// id as a last resort.
fn composer_badge(view: &ViewState, max_width: usize) -> Option<String> {
    let id = view.agent_label.as_deref()?.trim();
    if id.is_empty() {
        return None;
    }
    // Ordered most-droppable first: variant, then model, then `agent <id>`.
    let mut parts: Vec<String> = Vec::new();
    if let Some(v) = view.agent_variant.as_deref().map(str::trim) {
        if !v.is_empty() {
            parts.push(format!("variant {v}"));
        }
    }
    if let Some(m) = view.agent_model.as_deref().map(str::trim) {
        if !m.is_empty() {
            parts.push(format!("model {m}"));
        }
    }
    parts.push(format!("agent {id}"));
    fit_badge(&parts, max_width)
}

/// Fit an ordered list of badge segments into `max_width` display columns.
/// Segments are ordered **most-droppable first**; earlier segments are removed
/// before the final (highest-priority) segment is truncated with an ellipsis.
/// Returns `None` when nothing can be shown.
fn fit_badge(parts: &[String], max_width: usize) -> Option<String> {
    if max_width == 0 || parts.is_empty() {
        return None;
    }
    let mut cur: Vec<&str> = parts.iter().map(|s| s.as_str()).collect();
    while !cur.is_empty() {
        let joined = cjk::normalize_visible(&cur.join(" | "));
        if cjk::display_width(&joined) <= max_width {
            return Some(joined);
        }
        if cur.len() == 1 {
            let clipped = clip(&joined, max_width);
            return if clipped.is_empty() { None } else { Some(clipped) };
        }
        // Drop the most-droppable remaining segment and retry.
        cur.remove(0);
    }
    None
}

fn render_composer(frame: &mut Frame, view: &ViewState, area: Rect) {
    if area.width == 0 || area.height == 0 {
        return;
    }
    let theme = view.theme;

    // Reserve a right-hand slice of the composer for the agent badge, then draw
    // the input into the LEFT sub-rectangle so text and the cursor never collide
    // with the badge. Very narrow windows drop the badge entirely.
    let badge = composer_badge(view, area.width.saturating_sub(4) as usize);
    let badge_cols = badge
        .as_ref()
        .map(|b| cjk::display_width(b) as u16)
        .unwrap_or(0);
    let reserved = if badge_cols > 0 {
        badge_cols.saturating_add(1)
    } else {
        0
    };
    let text_area = Rect {
        x: area.x,
        y: area.y,
        width: area.width.saturating_sub(reserved),
        height: area.height,
    };

    let text = view.composer.text();
    let all: Vec<&str> = text.split('\n').collect();
    let max_lines = text_area.height as usize;
    let start = all.len().saturating_sub(max_lines);
    let line_budget = (text_area.width as usize).saturating_sub(2);
    let mut lines: Vec<Line> = Vec::new();
    for (i, line) in all.iter().enumerate().skip(start) {
        let (pfx, pstyle) = if i == 0 {
            ("> ", Style::default().fg(theme.accent()))
        } else {
            ("  ", Style::default().fg(theme.muted()))
        };
        let mut spans = vec![Span::styled(pfx.to_string(), pstyle)];
        if !line.is_empty() {
            spans.push(Span::styled(
                clip(line, line_budget),
                Style::default().fg(theme.assistant()),
            ));
        }
        lines.push(Line::from(spans));
    }
    frame.render_widget(Paragraph::new(lines), text_area);

    if let Some(badge) = badge {
        if badge_cols > 0 {
            let brect = Rect {
                x: area.x + area.width - badge_cols,
                y: area.y,
                width: badge_cols,
                height: 1,
            };
            frame.render_widget(
                Paragraph::new(Span::styled(badge, Style::default().fg(theme.muted())))
                    .alignment(Alignment::Right),
                brect,
            );
        }
    }

    if !view.modal.visible && view.pending.is_none() && !view.palette.visible {
        if let Some((x, y)) = composer_cursor(view, text_area, start) {
            frame.set_cursor_position((x, y));
        }
    }
}

fn composer_cursor(view: &ViewState, area: Rect, start: usize) -> Option<(u16, u16)> {
    let buf = &view.composer.buffer;
    let target = view.composer.cursor();
    let mut line = 0usize;
    let mut col = 0usize;
    let mut count = 0usize;
    for g in buf.graphemes(true) {
        if count >= target {
            break;
        }
        let g_chars = g.chars().count();
        if count + g_chars > target {
            let prefix: String = g.chars().take(target - count).collect();
            col += cjk::display_width(&cjk::normalize_visible(&prefix));
            break;
        }
        if g.contains('\n') {
            line += 1;
            col = 0;
        } else {
            col += cjk::display_width(&cjk::normalize_visible(g));
        }
        count += g_chars;
    }
    let rel = line.saturating_sub(start);
    let x = area.x.saturating_add(2).saturating_add(col as u16);
    let y = area.y.saturating_add(rel as u16);
    if x < area.x + area.width && y < area.y + area.height {
        Some((x, y))
    } else {
        None
    }
}

fn hint_text(view: &ViewState) -> String {
    let base = hint_text_base(view);
    let text = if view.color_degraded {
        // Prepend (not append): the base hint already exceeds narrow widths, so a
        // trailing notice would be clipped. The warning must stay visible.
        format!("! \u{2713}truecolor，配色已降级 | {base}")
    } else {
        base
    };
    cjk::normalize_visible(&text)
}

fn hint_text_base(view: &ViewState) -> String {
    if view.search.active {
        return format!(
            " 搜索: {}  |  {}  |  Enter/n 下一个 | N 上一个 | Esc 关闭",
            view.search.query,
            view.search.status_text()
        );
    }
    if view.leader_armed.is_some() {
        return " leader: h 帮助 | s 会话 | n 新建 | m 档位 | t 主题 | p 面板 | ? 键位 | Esc 取消"
            .to_string();
    }
    if view.modal.visible {
        return match view.modal.kind() {
            ModalKind::Confirm => " Left/Right 选择 | Enter 执行 | Esc 取消".to_string(),
            ModalKind::List => {
                " Up/Down 选择 | Enter 进入 | 输入过滤 | Esc 清空/关闭".to_string()
            }
            ModalKind::Info => " Up/Down 滚动 | Enter/Esc 关闭".to_string(),
        };
    }
    if view.palette.visible {
        return match view.palette.kind {
            PaletteKind::Command => {
                " 命令面板: Up/Down 选择 | Enter 执行 | 输入过滤 | Esc 关闭".to_string()
            }
            PaletteKind::Slash => {
                " 补全: Up/Down 选择 | Tab 补全 | Enter 发送 | Esc 关闭".to_string()
            }
        };
    }
    if view.exit_armed.is_some() {
        return " 再按 Ctrl-C 退出（Esc 取消）".to_string();
    }
    if view.interrupt_armed.is_some() {
        return " 再按 Esc 中断（或 Ctrl-C）".to_string();
    }
    if view.pending.is_some() {
        return " 治理问询待裁决：a/1 通过 | d/2 否决 | r 稍后".to_string();
    }
    if view.busy {
        return " 生成中... Esc 中断 | Up/Down/滚轮 滚动 | Ctrl-J 换行".to_string();
    }
    // CH-024: a subagent session (has a parent) gets a dedicated footer line so
    // the Parent/Prev/Next hints are not clipped off the right of the base hint.
    if let Some(cur) = &view.current_session {
        if view
            .sessions
            .get(cur)
            .and_then(|(p, _, _)| p.as_ref())
            .is_some()
        {
            return " 子会话 | 父 Ctrl+Alt+U | 上一个 Ctrl+Alt+O | 下一个 Ctrl+Alt+P | Enter 发送 | Ctrl-J 换行 | Up/Down 滚动"
                .to_string();
        }
    }
    if view.composer.text().trim_start().starts_with('/') {
        return " Enter 执行 | Tab 补全 | Esc 清空".to_string();
    }
    let mut s = String::from(
        " Enter 发送 | Ctrl-J 换行 | Up/Down/PgUp/PgDn 滚动 | Ctrl-F 搜索 | Ctrl-B 侧栏 | Ctrl-P 面板 | Ctrl-X leader | /help | Ctrl-C 清空/退出",
    );
    if view.cluster.len() > 1 {
        s.push_str(" | 子会话 Ctrl+Up/Down");
    }
    s
}

fn status_line(view: &ViewState, transcript_width: Option<usize>) -> Line<'static> {
    let theme = view.theme;
    let mut spans: Vec<Span<'static>> = Vec::new();
    let sep = || Span::styled(" | ".to_string(), Style::default().fg(theme.muted()));

    spans.push(Span::styled(" ".to_string(), Style::default()));
    if view.busy {
        let (spin, secs) = spinner(view.busy_since);
        if let Some(phase) = &view.phase {
            // C4: a tool call is being generated: show the real tool name and
            // the time spent in this phase. This is visible progress, never the
            // misleading "无响应" fallback.
            let psecs = view
                .phase_since
                .map(|t| t.elapsed().as_secs())
                .unwrap_or(secs);
            spans.push(Span::styled(
                format!("{spin} "),
                Style::default().fg(theme.accent()),
            ));
            spans.push(Span::styled(
                format!("生成工具调用 {phase}... {psecs}s"),
                Style::default().fg(theme.accent()),
            ));
        } else if view.stalled {
            // Fallback: busy with no phase and no accepted frame within the
            // stall window. Say "无可见更新" (not "无响应"): the model may still
            // be working without a visible-output frame; keep the interrupt hint
            // available in the hint row.
            spans.push(Span::styled(
                format!("! 无可见更新 {secs}s"),
                Style::default().fg(theme.error()).add_modifier(Modifier::BOLD),
            ));
        } else {
            spans.push(Span::styled(
                format!("{spin} "),
                Style::default().fg(theme.accent()),
            ));
            spans.push(Span::styled(
                format!("streaming... {secs}s"),
                Style::default().fg(theme.accent()),
            ));
        }
    } else {
        spans.push(Span::styled(
            "idle".to_string(),
            Style::default().fg(theme.muted()),
        ));
    }
    spans.push(sep());
    let sid = view
        .current_session
        .as_deref()
        .map(short_id)
        .unwrap_or_else(|| "-".to_string());
    spans.push(Span::styled(sid, Style::default().fg(theme.fg())));
    spans.push(sep());
    spans.push(Span::styled(
        view.mode_label.clone(),
        Style::default().fg(theme.muted()),
    ));
    // W4c: unified reasoning level. Explicit `auto` and "never set" both render
    // as `think:auto`; the actual field is only sent when the human chose one.
    spans.push(sep());
    spans.push(Span::styled(
        format!(
            "think:{}",
            view.think_level.as_deref().unwrap_or("auto")
        ),
        Style::default().fg(theme.mode_badge()),
    ));
    // Governance tier badge (贤者/指挥/议会/疯狂) - the thing the human asked "在哪里设置".
    if let Some(tier) = &view.gov_mode {
        spans.push(sep());
        spans.push(Span::styled(
            format!("档位 {tier}"),
            Style::default()
                .fg(theme.mode_badge())
                .add_modifier(Modifier::BOLD),
        ));
    }
    // Persistent human compaction state segment (survives toasts). While a
    // compaction is actively running a 1-col breathing dot leads the label:
    // small -> medium -> large -> medium, tinted by DIM/normal/BOLD so the
    // intensity itself breathes too.
    if let Some(cs) = &view.compact_status {
        spans.push(sep());
        if view.compact_active {
            let (frame, modifier) = compact_breath(view.compact_since);
            spans.push(Span::styled(
                format!("{frame} "),
                Style::default().fg(theme.accent()).add_modifier(modifier),
            ));
        }
        spans.push(Span::styled(
            cs.clone(),
            Style::default()
                .fg(theme.accent())
                .add_modifier(Modifier::BOLD),
        ));
    }
    // Persistent background-fork progress segment (survives the short toast).
    // Reuses the shared spinner and elapsed-seconds derivation so the human can
    // see a slow fork (large session) still running.
    if view.fork_active {
        spans.push(sep());
        let (spin, secs) = spinner(view.fork_since);
        let style = Style::default()
            .fg(theme.accent())
            .add_modifier(Modifier::BOLD);
        spans.push(Span::styled(format!("{spin} "), style));
        spans.push(Span::styled(format!("分叉中... {secs}s"), style));
    }
    // Aggregated tool activity: one compact segment instead of a wall of rows.
    if !view.tool_counts.is_empty() {
        spans.push(sep());
        let total: usize = view.tool_counts.values().sum();
        let mut names: Vec<String> = view
            .tool_counts
            .iter()
            .map(|(n, c)| format!("{n}x{c}"))
            .collect();
        names.sort();
        let legend = if names.len() > 3 {
            format!("{}, ...共{}种", names[..3].join(" "), names.len())
        } else {
            names.join(" ")
        };
        spans.push(Span::styled(
            format!("工具 {total} [{}]", legend),
            Style::default().fg(theme.tool()),
        ));
    }
    // Context usage: `Ctx <input>/<limit> (<pct>%)` tinted by water level. An
    // unknown limit degrades to `Ctx <input> tok` (no percentage, no fake value).
    if let Some(input) = view.context_input {
        spans.push(sep());
        let (label, color) = context_segment(theme, input, view.context_limit);
        spans.push(Span::styled(label, Style::default().fg(color)));
    }
    spans.push(sep());
    let (conn_txt, conn_color) = if view.connected {
        ("* 连接", theme.user())
    } else {
        ("o 未连接", theme.error())
    };
    spans.push(Span::styled(conn_txt.to_string(), Style::default().fg(conn_color)));
    spans.push(sep());
    let follow = if view.scroll.follow { "FOLLOW" } else { "MANUAL" };
    let n = view.transcript.styled_len_at(transcript_width);
    spans.push(Span::styled(
        format!("{follow}({:.0}%)", view.scroll.ratio(n) * 100.0),
        Style::default().fg(theme.accent()),
    ));
    spans.push(sep());
    spans.push(Span::styled(
        view.theme.name().to_string(),
        Style::default().fg(theme.muted()),
    ));
    if !view.cwd.is_empty() || !view.branch.is_empty() {
        spans.push(sep());
        let mut loc = view.cwd.clone();
        if !view.branch.is_empty() {
            if !loc.is_empty() {
                loc.push('|');
            }
            loc.push_str(&view.branch);
        }
        spans.push(Span::styled(loc, Style::default().fg(theme.muted())));
    }
    if let Some(e) = &view.error_banner {
        spans.push(sep());
        spans.push(Span::styled(
            format!("! {e}"),
            Style::default().fg(theme.error()),
        ));
    }
    Line::from(spans.into_iter().map(normalize_span).collect::<Vec<_>>())
}

fn normalize_span(span: Span<'static>) -> Span<'static> {
    if !cjk::needs_normalize(span.content.as_ref()) {
        return span;
    }
    let text = cjk::normalize_visible(span.content.as_ref());
    Span::styled(text, span.style)
}

/// Rounded context-usage percentage `round(input / limit * 100)`. A zero limit
/// is treated as unknown upstream, but guard here so this never divides by zero.
fn context_pct(input: u64, limit: u64) -> u64 {
    if limit == 0 {
        return 0;
    }
    ((input as f64 / limit as f64) * 100.0).round() as u64
}

/// Threshold tint shared with the GUI water level: `≤30` low (green),
/// `>30 且 ≤70` mid (yellow), `>70` high (red).
fn context_tint(theme: Theme, pct: u64) -> Color {
    if pct <= 30 {
        theme.context_low()
    } else if pct <= 70 {
        theme.context_mid()
    } else {
        theme.context_high()
    }
}

/// The status-line text for a known numerator + optional denominator. An
/// unknown/invalid limit yields `Ctx <input> tok` (no percentage, no fake value).
fn context_usage_label(input: u64, limit: Option<u64>) -> String {
    match limit {
        Some(l) if l > 0 => format!("Ctx {input}/{l} ({}%)", context_pct(input, l)),
        _ => format!("Ctx {input} tok"),
    }
}

/// Text + tint for the status-line context segment. Unknown limit uses the muted
/// role (not a water-level tint) so it can never read as a fabricated percentage.
fn context_segment(theme: Theme, input: u64, limit: Option<u64>) -> (String, Color) {
    let label = context_usage_label(input, limit);
    let color = match limit {
        Some(l) if l > 0 => context_tint(theme, context_pct(input, l)),
        _ => theme.muted(),
    };
    (label, color)
}

fn spinner(since: Option<Instant>) -> (String, u64) {
    let ms = since.map(|t| t.elapsed().as_millis()).unwrap_or(0);
    let idx = ((ms / 100) as usize) % SPINNER.len();
    (SPINNER[idx].to_string(), (ms / 1000) as u64)
}

/// Breathing frames for the active-compaction dot: small -> medium -> large ->
/// medium. All are single-column braille glyphs (width 1; no East-Asian-Ambiguous
/// column shift, unlike U+00B7 / U+25CF which the layout avoids). The frame is
/// derived from the wall-clock anchor `since` at one frame per `COMPACT_FRAME_MS`
/// (300ms), so the rhythm is a fixed 1.2s cycle regardless of the draw tick rate.
const COMPACT_BREATH: [&str; 4] = ["⠂", "⠆", "⠶", "⠆"];
const COMPACT_FRAME_MS: u128 = 300;

fn compact_breath(since: Option<Instant>) -> (&'static str, Modifier) {
    let elapsed_ms = since.map(|t| t.elapsed().as_millis()).unwrap_or(0);
    let idx = (elapsed_ms / COMPACT_FRAME_MS) as usize % COMPACT_BREATH.len();
    // Strong/weak breathing: dim at the smallest dot, bold at the largest.
    let modifier = match idx {
        0 => Modifier::DIM,
        2 => Modifier::BOLD,
        _ => Modifier::empty(),
    };
    (COMPACT_BREATH[idx], modifier)
}

fn short_id(id: &str) -> String {
    let id = cjk::normalize_visible(id);
    let gs: Vec<&str> = id.graphemes(true).collect();
    if gs.len() <= 12 {
        id
    } else {
        let tail: String = gs[gs.len() - 8..].concat();
        format!("...{tail}")
    }
}

/// Truncate to `max` display columns with an ellipsis.
fn clip(s: &str, max: usize) -> String {
    if max == 0 {
        return String::new();
    }
    let s = cjk::normalize_visible(s);
    if cjk::display_width(&s) <= max {
        return s;
    }
    let budget = max.saturating_sub(1);
    let mut out = cjk::truncate_display(&s, budget);
    out.push('.');
    out
}

fn render_pending(frame: &mut Frame, view: &ViewState, p: &PendingDecision, area: Rect) {
    let theme = view.theme;
    let w = area.width.saturating_sub(4).clamp(24, 72);
    // 1 heading + 1 blank + N options (1 when empty) + 1 blank + 1 key footer,
    // plus the two border lines.
    let opt_lines = p.options.len().max(1);
    let h = ((opt_lines + 6) as u16).min(area.height);
    let x = area.width.saturating_sub(w) / 2;
    let y = area.height.saturating_sub(h) / 2;
    let rect = Rect {
        x,
        y,
        width: w.min(area.width),
        height: h,
    };
    let (tag, id) = if p.source == "governance_question" {
        ("治理问询", short_id(&p.question_id))
    } else {
        ("问询", short_id(&p.request_id))
    };
    frame.render_widget(Clear, rect);
    let block = Block::bordered()
        .border_style(Style::default().fg(theme.error()))
        .title(format!(" {tag} #{id} "));
    let inner = block.inner(rect);
    frame.render_widget(block, rect);
    if inner.width > 0 && inner.height > 0 {
        let mut body = String::new();
        if p.title.is_empty() {
            body.push_str("（无标题）");
        } else {
            body.push_str(&p.title);
        }
        body.push_str("\n\n");
        if p.options.is_empty() {
            body.push_str("（无补充选项）\n");
        } else {
            for opt in &p.options {
                body.push_str(&format!(" | {opt}\n"));
            }
        }
        body.push_str("\n 裁决: [a/1] 通过   [d/2] 否决   [r] 稍后 ");
        frame.render_widget(Paragraph::new(cjk::normalize_visible(&body)), inner);
    }
}

fn render_modal(frame: &mut Frame, view: &ViewState, area: Rect) {
    if view.modal.message.is_empty() {
        return;
    }
    match view.modal.kind() {
        ModalKind::Confirm => render_confirm_modal(frame, view, area),
        ModalKind::List => render_list_modal(frame, view, area),
        ModalKind::Info => render_info_modal(frame, view, area),
    }
}

fn render_info_modal(frame: &mut Frame, view: &ViewState, area: Rect) {
    let theme = view.theme;
    let w = area.width.saturating_sub(4).clamp(30, 80).min(area.width);
    let inner_w = w.saturating_sub(2).max(1) as usize;
    let wrapped = cjk::wrap_text(&view.modal.message, inner_w);
    let max_h = area.height.saturating_sub(2).max(3);
    let h = ((wrapped.len() as u16) + 2).min(max_h).min(area.height);
    let x = area.width.saturating_sub(w) / 2;
    let y = area.height.saturating_sub(h) / 2;
    let rect = Rect {
        x,
        y,
        width: w,
        height: h,
    };
    frame.render_widget(Clear, rect);
    let block = Block::bordered()
        .border_style(Style::default().fg(theme.accent()))
        .title(" 信息 | Enter/Esc 关闭 ");
    let inner = block.inner(rect);
    frame.render_widget(block, rect);
    if inner.width > 0 && inner.height > 0 {
        // Honour the modal scroll offset (tall /help / info popups). Clamp so
        // the last page stays flush with the bottom.
        let page = inner.height as usize;
        let max_off = wrapped.len().saturating_sub(page);
        let off = (view.modal.scroll as usize).min(max_off);
        let lines: Vec<Line> = wrapped
            .into_iter()
            .skip(off)
            .take(page)
            .map(|l| Line::from(Span::styled(l, Style::default().fg(theme.assistant()))))
            .collect();
        frame.render_widget(Paragraph::new(lines), inner);
    }
}

fn render_confirm_modal(frame: &mut Frame, view: &ViewState, area: Rect) {
    let theme = view.theme;
    let w = area.width.saturating_sub(4).clamp(30, 80).min(area.width);
    let inner_w = w.saturating_sub(2).max(1) as usize;
    let wrapped = cjk::wrap_text(&view.modal.message, inner_w);
    let body_lines = wrapped.len() + 2;
    let max_h = area.height.saturating_sub(2).max(3);
    let h = ((body_lines as u16) + 2).min(max_h).min(area.height);
    let x = area.width.saturating_sub(w) / 2;
    let y = area.height.saturating_sub(h) / 2;
    let rect = Rect {
        x,
        y,
        width: w,
        height: h,
    };
    frame.render_widget(Clear, rect);
    let block = Block::bordered()
        .border_style(Style::default().fg(theme.error()))
        .title(" 确认 | Left/Right 选择 | Enter 执行 | Esc 取消 ");
    let inner = block.inner(rect);
    frame.render_widget(block, rect);
    if inner.width == 0 || inner.height == 0 {
        return;
    }
    let mut lines: Vec<Line> = wrapped
        .into_iter()
        .map(|l| Line::from(Span::styled(l, Style::default().fg(theme.assistant()))))
        .collect();
    lines.push(Line::from(""));
    let selected = view.modal.choice();
    let mut spans: Vec<Span> = Vec::new();
    for (i, choice) in view.modal.choices().iter().enumerate() {
        if i > 0 {
            spans.push(Span::styled("  ", Style::default()));
        }
        let style = if *choice == selected {
            Style::default()
                .fg(theme.accent())
                .bg(theme.selection_bg())
                .add_modifier(Modifier::BOLD)
        } else {
            Style::default().fg(theme.muted())
        };
        spans.push(Span::styled(
            cjk::normalize_visible(&format!(" [ {} ] ", choice.label())),
            style,
        ));
    }
    lines.push(Line::from(spans));
    frame.render_widget(Paragraph::new(lines), inner);
}

fn render_list_modal(frame: &mut Frame, view: &ViewState, area: Rect) {
    let theme = view.theme;
    let w = area.width.saturating_sub(4).clamp(40, 90).min(area.width);
    let max_h = area.height.saturating_sub(2).max(4);
    let h = max_h.min(area.height).max(1);
    let x = area.width.saturating_sub(w) / 2;
    let y = area.height.saturating_sub(h) / 2;
    let rect = Rect {
        x,
        y,
        width: w,
        height: h,
    };
    frame.render_widget(Clear, rect);
    let block = Block::bordered()
        .border_style(Style::default().fg(theme.accent()))
        .title(" 会话列表 | Up/Down 选择 | Enter 进入 | 输入过滤 | Esc 清空 ");
    let inner = block.inner(rect);
    frame.render_widget(block, rect);
    if inner.width == 0 || inner.height == 0 {
        return;
    }
    let visible = view.modal.list_visible();
    let total = visible.len();
    // header + filter + one blank separator
    let chrome = if view.modal.list_filter().is_empty() { 2 } else { 3 };
    let max_items = (inner.height as usize).saturating_sub(chrome).max(1);
    let sel = view.modal.list_selected_slot().min(total.saturating_sub(1));
    let offset = if sel >= max_items { sel + 1 - max_items } else { 0 };
    let mut lines: Vec<Line> = Vec::new();
    lines.push(Line::from(Span::styled(
        cjk::normalize_visible(&view.modal.message),
        Style::default().fg(theme.accent()).add_modifier(Modifier::BOLD),
    )));
    if !view.modal.list_filter().is_empty() {
        lines.push(Line::from(Span::styled(
            cjk::normalize_visible(&format!("搜索: {}", view.modal.list_filter())),
            Style::default().fg(theme.muted()),
        )));
    }
    lines.push(Line::from(""));
    if total == 0 {
        lines.push(Line::from(Span::styled(
            "（无匹配）",
            Style::default().fg(theme.muted()),
        )));
    } else {
        for (slot, entry) in visible.iter().enumerate().skip(offset).take(max_items) {
            let is_sel = slot == sel;
            let style = if is_sel {
                Style::default()
                    .fg(theme.accent())
                    .bg(theme.selection_bg())
                    .add_modifier(Modifier::BOLD)
            } else {
                Style::default().fg(theme.assistant())
            };
            lines.push(Line::from(Span::styled(
                cjk::normalize_visible(&format!(
                    "{} {}",
                    if is_sel { "> " } else { " " },
                    entry.label
                )),
                style,
            )));
        }
    }
    frame.render_widget(Paragraph::new(lines), inner);
}

fn render_palette(frame: &mut Frame, view: &ViewState, area: Rect, composer_y: u16) {
    let theme = view.theme;
    let p = &view.palette;
    let max_items = ((area.height / 3).max(3).min(12) as usize).saturating_sub(2).max(1);
    let offset = if p.selected >= max_items {
        p.selected + 1 - max_items
    } else {
        0
    };
    let shown = p.items.len().saturating_sub(offset).min(max_items).max(1);
    let h = (shown as u16 + 2).min(area.height);
    let w = area.width.saturating_sub(4).clamp(40, 90).min(area.width);
    let x = area.width.saturating_sub(w) / 2;
    let y = composer_y.saturating_sub(h);
    let rect = Rect {
        x,
        y,
        width: w,
        height: h,
    };
    frame.render_widget(Clear, rect);
    let title = match p.kind {
        PaletteKind::Command => format!(" 命令面板 | {} 项 (Up/Down/Enter) ", p.items.len()),
        PaletteKind::Slash => format!(" 补全 | {} 项 (Tab) ", p.items.len()),
    };
    let block = Block::bordered()
        .border_style(Style::default().fg(theme.accent()))
        .title(title);
    let inner = block.inner(rect);
    frame.render_widget(block, rect);
    if inner.width == 0 || inner.height == 0 {
        return;
    }
    let mut lines: Vec<Line> = Vec::new();
    if p.items.is_empty() {
        lines.push(Line::from(Span::styled(
            "（无匹配）",
            Style::default().fg(theme.muted()),
        )));
    } else {
        for (i, it) in p.items.iter().enumerate().skip(offset).take(shown) {
            let sel = i == p.selected;
            let text = cjk::normalize_visible(&format!(
                "{}{}   {}",
                if sel { "> " } else { "  " },
                it.usage,
                it.summary
            ));
            let style = if sel {
                Style::default()
                    .fg(theme.accent())
                    .bg(theme.selection_bg())
                    .add_modifier(Modifier::BOLD)
            } else {
                Style::default().fg(theme.assistant())
            };
            lines.push(Line::from(Span::styled(text, style)));
        }
    }
    frame.render_widget(Paragraph::new(lines), inner);
}

fn render_whichkey(frame: &mut Frame, view: &ViewState, area: Rect, composer_y: u16) {
    let theme = view.theme;
    let entries = [
        ("h", "帮助"),
        ("s", "会话列表"),
        ("n", "新建会话"),
        ("t", "切换主题"),
        ("p", "命令面板"),
        ("?", "键位"),
        ("Esc", "取消"),
    ];
    let h = (entries.len() as u16 + 2).min(area.height);
    let w = 34u16.min(area.width);
    let x = area.width.saturating_sub(w) / 2;
    let y = composer_y.saturating_sub(h);
    let rect = Rect {
        x,
        y,
        width: w,
        height: h,
    };
    frame.render_widget(Clear, rect);
    let title = if view.leader_armed.is_some() {
        " leader (Ctrl+X) "
    } else {
        " 键位表 (Ctrl+Alt+K) "
    };
    let block = Block::bordered()
        .border_style(Style::default().fg(theme.accent()))
        .title(title);
    let inner = block.inner(rect);
    frame.render_widget(block, rect);
    if inner.width == 0 || inner.height == 0 {
        return;
    }
    let lines: Vec<Line> = entries
        .iter()
        .take(inner.height as usize)
        .map(|(k, d)| {
            Line::from(vec![
                Span::styled(format!(" {k:<4}"), Style::default().fg(theme.accent())),
                Span::styled(
                    cjk::normalize_visible(d),
                    Style::default().fg(theme.assistant()),
                ),
            ])
        })
        .collect();
    frame.render_widget(Paragraph::new(lines), inner);
}

/// Render a toast into the footer row. Deliberately **not** a floating overlay:
/// it must never cover the transcript/sidebar region (startup toasts used to
/// sit on top of the right sidebar and hide it). A single clipped footer line is
/// enough feedback; the status row and sidebar stay fully rendered.
fn render_toast(frame: &mut Frame, view: &ViewState, msg: &str, area: Rect) {
    if area.width == 0 || area.height == 0 {
        return;
    }
    let theme = view.theme;
    frame.render_widget(Clear, area);
    let text = clip(&format!("提示: {msg}"), area.width as usize);
    frame.render_widget(
        Paragraph::new(Span::styled(text, Style::default().fg(theme.accent()))),
        area,
    );
}

/// Real terminal entry point (raw mode + alternate screen + mouse capture +
/// bracketed paste + event loop). Always restores the terminal.
pub fn run_terminal(app: &mut crate::app::App) -> Result<(), String> {
    use crossterm::cursor;
    use crossterm::event::{DisableMouseCapture, EnableMouseCapture};
    use crossterm::execute;
    use crossterm::terminal::{
        disable_raw_mode, enable_raw_mode, EnterAlternateScreen, LeaveAlternateScreen,
    };
    use ratatui::backend::CrosstermBackend;
    use ratatui::Terminal;

    enable_raw_mode().map_err(|e| format!("enable_raw_mode: {e}"))?;
    let mut stdout = std::io::stdout();
    execute!(stdout, EnterAlternateScreen, EnableMouseCapture)
        .map_err(|e| format!("enter alternate screen: {e}"))?;
    write_paste_mode(&mut stdout, true).map_err(|e| format!("enable bracketed paste: {e}"))?;

    let backend = CrosstermBackend::new(stdout);
    let mut terminal = Terminal::new(backend).map_err(|e| format!("terminal init: {e}"))?;

    // Surface a colour-degraded notice rather than silently emitting 24-bit SGR
    // a legacy console would mangle. Set once, before the first draw.
    app.view.color_degraded = !crate::ui::theme::truecolor_supported();

    let loop_result = run_loop(&mut terminal, app);
    drop(terminal);

    let _ = disable_raw_mode();
    let mut restore = std::io::stdout();
    let _ = write_paste_mode(&mut restore, false);
    // Clear the terminal title on exit (CH-052).
    let _ = crossterm::execute!(
        restore,
        crossterm::terminal::SetTitle(""),
        DisableMouseCapture,
        LeaveAlternateScreen,
        cursor::Show
    );

    loop_result
}

fn desired_title(app: &crate::app::App) -> String {
    let v = &app.view;
    // The welcome *screen* shows for an empty transcript, but the window title
    // still reflects the selected session id once one is bound.
    let mut t = match &v.current_session {
        Some(sid) => format!("eureka | {}", short_id(sid)),
        None => "eureka".to_string(),
    };
    if v.busy {
        t.push('.');
    }
    t
}

fn run_loop(
    terminal: &mut ratatui::Terminal<ratatui::backend::CrosstermBackend<std::io::Stdout>>,
    app: &mut crate::app::App,
) -> Result<(), String> {
    use crossterm::event;
    use std::time::Duration;

    let mut last_title = String::new();
    let dump_path = std::env::var_os("EUREKA_TUI_GRID_DUMP").map(std::path::PathBuf::from);
    let mut last_size: Option<(u16, u16)> = None;
    let mut last_theme: Option<Theme> = None;
    while app.running {
        // Record the live width so Ctrl-B can invert the *effective* sidebar
        // visibility (auto rules included), not just the tri-state override.
        let (cols, rows) = match terminal.size() {
            Ok(s) => (s.width, s.height),
            Err(_) => (app.view.last_width, 0),
        };
        app.view.last_width = cols;

        // Resize (and first entry): clear the whole screen before redrawing so
        // no stale glyphs / half-painted bands survive the reflow.
        if last_size != Some((cols, rows)) {
            let _ = terminal.clear();
            if let Some(path) = dump_path.as_deref() {
                dump_grid_line(path, &app.view, cols, rows);
            }
            last_size = Some((cols, rows));
            // Width-fitted lines (markdown tables) can shift logical indices;
            // keep an open search aligned after a resize.
            app.search_refresh();
        }
        // Theme switch: full repaint so no half-screen keeps the old background.
        if last_theme != Some(app.view.theme) {
            let _ = terminal.clear();
            last_theme = Some(app.view.theme);
        }

        app.tick();
        terminal
            .draw(|frame| render_ui(frame, &app.view))
            .map_err(|e| format!("draw: {e}"))?;

        let want = desired_title(app);
        if want != last_title {
            let _ = crossterm::execute!(
                terminal.backend_mut(),
                crossterm::terminal::SetTitle(want.clone())
            );
            last_title = want;
        }

        // Idle keeps the 50ms tick (no content changes, so extra wakeups are pure
        // CPU cost with no visible benefit). During an active turn the SSE reader
        // fills the queue between ticks, so a 50ms wait batches deltas into a
        // ~20fps cadence; 16ms lets bursty token/delta frames render at up to
        // ~60fps. Idle CPU is unchanged; only active-turn redraws get smoother
        // and the drain-to-render latency drops from <=50ms to <=16ms.
        let poll_ms = if app.view.busy { 16 } else { 50 };
        match event::poll(Duration::from_millis(poll_ms)) {
            Ok(true) => loop {
                let ev = event::read().map_err(|e| format!("event read: {e}"))?;
                handle_event(ev, app);
                match event::poll(Duration::from_millis(0)) {
                    Ok(true) => continue,
                    Ok(false) => break,
                    Err(e) => return Err(format!("event poll: {e}")),
                }
            },
            Ok(false) => {}
            Err(e) => return Err(format!("event poll: {e}")),
        }
    }

    Ok(())
}

/// T1: decision reply keys are registered ONLY on a root surface.
pub fn decision_keys_registered(mode: crate::decision::mode::SurfaceMode) -> bool {
    mode.is_root()
}

/// T1: emit the bracketed-paste enable/disable control sequence (testable).
pub fn write_paste_mode<W: std::io::Write>(w: &mut W, enable: bool) -> std::io::Result<()> {
    use crossterm::event::{DisableBracketedPaste, EnableBracketedPaste};
    if enable {
        crossterm::execute!(w, EnableBracketedPaste)
    } else {
        crossterm::execute!(w, DisableBracketedPaste)
    }
}

fn handle_event(ev: crossterm::event::Event, app: &mut crate::app::App) {
    use crossterm::event::{Event, KeyEventKind, MouseEventKind};
    match ev {
        Event::Paste(s) => app.on_paste(&s),
        Event::Key(key) => {
            if key.kind == KeyEventKind::Press {
                handle_key(key, app);
            }
        }
        Event::Mouse(m) => match m.kind {
            MouseEventKind::ScrollUp => {
                let n = app.view.transcript_len();
                app.view.scroll.scroll_by(-3, n);
            }
            MouseEventKind::ScrollDown => {
                let n = app.view.transcript_len();
                app.view.scroll.scroll_by(3, n);
            }
            _ => {}
        },
        Event::Resize(cols, _) => {
            app.view.last_width = cols;
            crate::ui::scroll::tick(&mut app.view);
        }
        _ => {}
    }
}

/// Palette key routing. Returns true when the key was consumed.
fn handle_palette_key(key: crossterm::event::KeyEvent, app: &mut crate::app::App) -> bool {
    use crossterm::event::KeyCode::*;
    let kind = app.view.palette.kind;
    match kind {
        PaletteKind::Command => {
            match key.code {
                Esc => app.palette_close(),
                Up => app.palette_move(true),
                Down => app.palette_move(false),
                Enter => app.palette_accept(),
                Backspace => app.palette_backspace(),
                Char(c) => app.palette_push_char(c),
                _ => {}
            }
            true
        }
        PaletteKind::Slash => match key.code {
            Esc => {
                app.palette_close();
                true
            }
            Up => {
                app.palette_move(true);
                true
            }
            Down => {
                app.palette_move(false);
                true
            }
            Tab => {
                app.palette_tab_complete();
                true
            }
            _ => false,
        },
    }
}

fn handle_key(key: crossterm::event::KeyEvent, app: &mut crate::app::App) {
    use crossterm::event::{KeyCode::*, KeyModifiers};
    let ctrl = key.modifiers.contains(KeyModifiers::CONTROL);
    let shift = key.modifiers.contains(KeyModifiers::SHIFT);
    let alt = key.modifiers.contains(KeyModifiers::ALT);

    // ---- modal is the top layer: it captures ALL input (no background leak) ----
    if app.view.modal.visible {
        let kind = app.view.modal.kind();
        let is_list = app.view.modal.is_list();
        if ctrl && matches!(key.code, Char('c') | Char('C')) {
            app.view.modal.cancel();
            app.after_modal_dismiss();
            return;
        }
        match key.code {
            Esc => {
                if is_list && !app.view.modal.list_filter().is_empty() {
                    // Esc clears the list filter first; a second Esc closes.
                    for _ in 0..app.view.modal.list_filter().chars().count() {
                        app.view.modal.list_backspace();
                    }
                } else {
                    app.view.modal.cancel();
                    app.after_modal_dismiss();
                }
            }
            Up => {
                if is_list {
                    app.view.modal.list_move(true);
                } else {
                    app.view.modal.scroll_up();
                }
            }
            Down => {
                if is_list {
                    app.view.modal.list_move(false);
                } else {
                    app.view.modal.scroll_down();
                }
            }
            PageUp => {
                for _ in 0..5 {
                    if is_list {
                        app.view.modal.list_move(true);
                    } else {
                        app.view.modal.scroll_up();
                    }
                }
            }
            PageDown => {
                for _ in 0..5 {
                    if is_list {
                        app.view.modal.list_move(false);
                    } else {
                        app.view.modal.scroll_down();
                    }
                }
            }
            Left | Right | Tab => app.view.modal.toggle_choice(),
            Enter => match kind {
                ModalKind::Confirm => {
                    let choice = app.view.modal.confirm();
                    app.on_modal_confirm(choice);
                }
                ModalKind::List => app.on_modal_list_accept(),
                ModalKind::Info => app.view.modal.close(),
            },
            Backspace => {
                if is_list {
                    app.view.modal.list_backspace();
                }
            }
            Char(' ') => {
                if kind == ModalKind::Confirm {
                    app.view.modal.toggle_choice();
                } else if is_list {
                    app.view.modal.list_push_char(' ');
                } else {
                    app.view.modal.close();
                }
            }
            Char(c) => {
                if is_list && !ctrl {
                    app.view.modal.list_push_char(c);
                } else if kind == ModalKind::Confirm
                    && !ctrl
                    && matches!(c, 'y' | 'Y')
                    && app.view.modal.is_binary_confirm()
                {
                    // `y`/`n` are only meaningful for the binary [Yes, No] dialog;
                    // on a multi-choice quit dialog they must never select a
                    // system-quit option.
                    if app.view.modal.choice() != ConfirmChoice::Yes {
                        app.view.modal.toggle_choice();
                    }
                } else if kind == ModalKind::Confirm
                    && !ctrl
                    && matches!(c, 'n' | 'N')
                    && app.view.modal.is_binary_confirm()
                {
                    if app.view.modal.choice() != ConfirmChoice::No {
                        app.view.modal.toggle_choice();
                    }
                }
            }
            _ => {}
        }
        return;
    }

    // ---- in-session search line (owns the keyboard while open) ----
    if app.view.search.active {
        match key.code {
            Esc => app.search_close(),
            Enter => {
                app.search_next();
            }
            Char('n') => {
                app.search_next();
            }
            Char('N') => {
                app.search_prev();
            }
            Up => {
                app.search_prev();
            }
            Down => {
                app.search_next();
            }
            Backspace => app.search_backspace(),
            Char('f') | Char('F') if ctrl => app.search_close(),
            Char('c') | Char('C') if ctrl => app.search_close(),
            Char(c) if !ctrl && !alt => app.search_push_char(c),
            _ => {}
        }
        return;
    }

    // ---- palette (captures navigation / accept) ----
    if app.view.palette.visible && handle_palette_key(key, app) {
        return;
    }

    // ---- leader sequence (Ctrl+X then a key) ----
    if app.leader_active() {
        // Pressing Ctrl+X again closes the which-key panel (toggle). The panel
        // is NOT closed by any idle/tick timer - only Esc / a leader key /
        // Ctrl+X again (W7M-B).
        if ctrl && matches!(key.code, Char('x') | Char('X')) {
            app.disarm_leader();
            return;
        }
        match key.code {
            Esc => {
                app.disarm_leader();
            }
            Char(c) => {
                app.leader_action(c);
            }
            _ => {
                app.disarm_leader();
            }
        }
        return;
    }
    if ctrl && matches!(key.code, Char('x') | Char('X')) {
        app.arm_leader();
        return;
    }

    // ---- Ctrl+Alt+K: standalone which-key keymap toggle (SH-031) ----
    if ctrl && alt && matches!(key.code, Char('k') | Char('K')) {
        app.view.whichkey_pinned = !app.view.whichkey_pinned;
        return;
    }

    // ---- SV-050: per-line scroll Ctrl+Alt+Y / Ctrl+Alt+E ----
    // Must precede the plain `ctrl && Char('e')` (line-end) branch below, which
    // otherwise swallows Alt+Ctrl+E.
    if ctrl && alt && matches!(key.code, Char('y') | Char('Y')) {
        app.view.scroll.scroll_up(1);
        return;
    }
    if ctrl && alt && matches!(key.code, Char('e') | Char('E')) {
        let n = app.view.transcript_len();
        app.view.scroll.scroll_down(1, n);
        return;
    }

    // ---- CH-024: subagent Parent/Prev/Next (only when a parent exists) ----
    if ctrl && alt {
        if let Char(c) = key.code {
            if matches!(c, 'u' | 'U' | 'o' | 'O' | 'p' | 'P') && app.subagent_nav(c) {
                return;
            }
        }
    }

    // ---- control chords ----
    if ctrl && matches!(key.code, Char('f') | Char('F')) {
        app.search_open();
        return;
    }
    if ctrl && matches!(key.code, Char('c') | Char('C')) {
        app.ctrl_c();
        return;
    }
    if ctrl && matches!(key.code, Char('q') | Char('Q')) {
        // f48 E1: root opens the two-way quit confirm; spawned closes current.
        app.request_quit();
        return;
    }
    // Ctrl-D exits only on an empty composer (SH-049); never drops typed input.
    if ctrl && matches!(key.code, Char('d') | Char('D')) {
        if app.view.composer.is_empty() {
            app.request_quit();
        }
        return;
    }
    if ctrl && matches!(key.code, Char('o') | Char('O')) {
        // W7Q-B2: Ctrl-O expands capped tool output when there is any; with no
        // tool output it keeps its legacy meaning (IDE reveal).
        if app.view.transcript.has_tool_parts() {
            app.toggle_tools();
        } else {
            app.reveal_selected();
        }
        return;
    }
    if ctrl && matches!(key.code, Char('b') | Char('B')) {
        app.toggle_sidebar();
        return;
    }
    if ctrl && matches!(key.code, Char('p') | Char('P')) {
        app.open_palette();
        return;
    }
    if ctrl && matches!(key.code, Char('t') | Char('T')) {
        app.cycle_theme();
        return;
    }
    if ctrl && matches!(key.code, Char('r') | Char('R')) {
        // W7Q-B1: reasoning is visible by default (folded); Ctrl-R always
        // toggles and reports, so the key is never a silent no-op.
        app.toggle_reasoning();
        return;
    }
    if ctrl && matches!(key.code, Char('j') | Char('J')) {
        app.on_newline();
        return;
    }
    if ctrl && matches!(key.code, Char('w') | Char('W')) {
        app.on_delete_word_back();
        return;
    }
    if ctrl && matches!(key.code, Char('u') | Char('U')) {
        app.on_delete_to_line_start();
        return;
    }
    if ctrl && matches!(key.code, Char('k') | Char('K')) {
        app.on_delete_to_line_end();
        return;
    }
    if ctrl && matches!(key.code, Char('a') | Char('A')) {
        app.on_home();
        return;
    }
    if ctrl && matches!(key.code, Char('e') | Char('E')) {
        app.on_end();
        return;
    }
    // Word-level cursor movement (Ctrl/Alt + Left/Right; PR-024/PR-003).
    if (ctrl || alt) && matches!(key.code, Left) {
        app.on_word_left();
        return;
    }
    if (ctrl || alt) && matches!(key.code, Right) {
        app.on_word_right();
        return;
    }
    // Alt+Up/Down browses input history (avoids clashing with transcript scroll).
    if alt && matches!(key.code, Up) {
        app.on_history_prev();
        return;
    }
    if alt && matches!(key.code, Down) {
        app.on_history_next();
        return;
    }
    if ctrl && matches!(key.code, Up) {
        app.scroll_sidebar(-1);
        return;
    }
    if ctrl && matches!(key.code, Down) {
        app.scroll_sidebar(1);
        return;
    }
    if ctrl && matches!(key.code, Home) {
        app.view.scroll.scroll_to_top();
        return;
    }
    if ctrl && matches!(key.code, End) {
        app.view.scroll.jump_bottom();
        return;
    }

    // ---- pending decision (root only) ----
    if app.view.pending.is_some() && decision_keys_registered(app.mode) {
        match key.code {
            Char('a') | Char('1') => {
                app.submit_decision("allow");
                return;
            }
            Char('d') | Char('2') => {
                app.submit_decision("deny");
                return;
            }
            Char('r') => {
                app.view.pending = None;
                return;
            }
            _ => {}
        }
    }

    match key.code {
        Esc => app.on_escape(),
        Up => {
            if app.view.composer.is_browsing()
                || (app.view.composer.is_empty()
                    && !app.view.composer.history().is_empty())
                || app.view.composer.cursor() == 0
            {
                app.on_history_prev();
            } else if app.view.composer.has_newline() {
                app.on_cursor_up();
            } else {
                app.view.scroll.scroll_up(1);
            }
        }
        Down => {
            if app.view.composer.is_browsing() {
                app.on_history_next();
            } else if app.view.composer.has_newline() {
                app.on_cursor_down();
            } else {
                let n = app.view.transcript_len();
                app.view.scroll.scroll_down(1, n);
            }
        }
        PageUp => app.view.scroll.scroll_up(10),
        PageDown => {
            let n = app.view.transcript_len();
            app.view.scroll.scroll_down(10, n);
        }
        Home => {
            if app.view.composer.is_empty() {
                app.view.scroll.scroll_to_top();
            } else {
                app.on_home();
            }
        }
        End => {
            if app.view.composer.is_empty() {
                app.view.scroll.jump_bottom();
            } else {
                app.on_end();
            }
        }
        Left => app.on_left(),
        Right => app.on_right(),
        Delete => app.on_delete(),
        Enter => {
            app.palette_close();
            // On Windows/ConPTY a line feed (Ctrl-J) surfaces as
            // Enter+CONTROL; shift/ctrl/alt+Enter are all the newline chord
            // (PR-007). Plain Enter submits (PR-008).
            if shift || ctrl || alt {
                app.on_newline();
            } else {
                app.submit_current_line();
            }
        }
        Backspace => {
            app.on_backspace();
        }
        Char(c) => {
            if !ctrl {
                app.on_char(c);
            }
        }
        _ => {}
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ui::palette::PaletteItem;
    use ratatui::backend::TestBackend;
    use ratatui::Terminal;

    fn render(view: &ViewState, width: u16, height: u16) -> Terminal<TestBackend> {
        let mut terminal = Terminal::new(TestBackend::new(width, height)).unwrap();
        terminal.draw(|frame| render_ui(frame, view)).unwrap();
        terminal
    }

    fn row(terminal: &Terminal<TestBackend>, y: u16) -> String {
        let buffer = terminal.backend().buffer();
        let width = buffer.area.width;
        let mut s = String::new();
        let mut x = 0u16;
        while x < width {
            let symbol = buffer[(x, y)].symbol();
            if symbol.is_empty() {
                x += 1;
                continue;
            }
            s.push_str(symbol);
            let step = crate::ui::cjk::display_width(symbol).max(1) as u16;
            x += step;
        }
        s
    }

    fn all(terminal: &Terminal<TestBackend>) -> String {
        let height = terminal.backend().buffer().area.height;
        (0..height)
            .map(|y| row(terminal, y))
            .collect::<Vec<_>>()
            .join("\n")
    }

    fn dump(view: &ViewState, w: u16, h: u16, dir: &std::path::Path, name: &str) {
        let t = render(view, w, h);
        let text = all(&t);
        let _ = std::fs::write(dir.join(format!("{name}.txt")), text);
    }

    /// Deterministic grid snapshots (clean, no ConPTY flattening). Gated by
    /// `F42_SNAPSHOT_DIR` so normal test runs do not write files.
    #[test]
    fn dump_ui_snapshots_when_enabled() {
        let dir = match std::env::var_os("F42_SNAPSHOT_DIR") {
            Some(d) => std::path::PathBuf::from(d),
            None => return,
        };
        let _ = std::fs::create_dir_all(&dir);

        // 1) startup / home
        let mut home = ViewState::default();
        home.cwd = "eureka_agent".to_string();
        home.branch = "main".to_string();
        dump(&home, 80, 24, &dir, "01_startup_80x24");
        dump(&home, 140, 40, &dir, "01_startup_140x40");

        // 2) conversation with typed rendering (md / code / diff / tool / meta)
        let mut conv = ViewState::default();
        conv.current_session = Some("ses_snapdemo01".to_string());
        conv.connected = true;
        conv.cwd = "eureka_agent".to_string();
        conv.branch = "main".to_string();
        conv.transcript.push_user("请给出一个 diff 和一段代码");
        conv.transcript.append_delta(
            Some("m1"),
            Some("p_reason"),
            crate::ui::transcript::MsgRole::Assistant,
            crate::ui::transcript::PartKind::Reasoning,
            "先分析一下：需要展示 diff 与代码块。",
        );
        conv.transcript.settle_part(
            Some("m1"),
            Some("p_text"),
            crate::ui::transcript::MsgRole::Assistant,
            crate::ui::transcript::PartKind::Assistant,
            "# 方案\n这是 **粗体** 与 *斜体*，以及 `inline code`。\n- 第一点\n- 第二点\n```diff\n+added line\n-removed line\n@@ hunk\n context line\n```\n```rust\nfn main() { println!(\"hi\"); }\n```",
        );
        conv.transcript.upsert_tool(
            Some("c1"),
            "bash",
            Some("done"),
            Some("echo hi\nhi"),
            None,
        );
        conv.transcript
            .set_last_model(Some("deepseek-flash"), Some("贤者"));
        conv.transcript.set_last_duration(1234);
        dump(&conv, 80, 24, &dir, "02_conversation_80x24");
        dump(&conv, 140, 40, &dir, "02_conversation_140x40");

        // 3) long output, scrolled up (manual mode)
        let mut long = ViewState::default();
        long.current_session = Some("ses_long00001".to_string());
        long.connected = true;
        long.cwd = "eureka_agent".to_string();
        long.branch = "main".to_string();
        for i in 0..60 {
            long.transcript
                .push_text(&format!("L{i:02} | 长输出行用于验证滚动与跟随"));
        }
        long.scroll.follow = false;
        long.scroll.offset = 30;
        dump(&long, 80, 24, &dir, "03_long_scrolled_80x24");
        dump(&long, 140, 40, &dir, "03_long_scrolled_140x40");

        // 3b) W7Q deterministic scenario: markdown table + long reasoning
        //     (folded) + 200-line tool output (capped) + one 2000-col line +
        //     control bytes. Used for the before/after frame pair in the report.
        let mut base = ViewState::default();
        base.current_session = Some("ses_w7qdemo".to_string());
        base.connected = true;
        base.cwd = "eureka_agent".to_string();
        base.branch = "main".to_string();
        base.transcript.push_user("请用表格对比并解释");
        base.transcript.append_delta(
            Some("m1"),
            Some("p_reason"),
            crate::ui::transcript::MsgRole::Assistant,
            crate::ui::transcript::PartKind::Reasoning,
            &(0..20)
                .map(|i| format!("思考第{i}步：先拆解表格列宽，再核对 CJK 宽字符。"))
                .collect::<Vec<_>>()
                .join("\n"),
        );
        base.transcript.settle_part(
            Some("m1"),
            Some("p_text"),
            crate::ui::transcript::MsgRole::Assistant,
            crate::ui::transcript::PartKind::Assistant,
            "## 对比\n| 名称 | 数量 | 备注 |\n| --- | ---: | :--- |\n| 苹果 | 3 | 红色 |\n| banana | 12 | yellow |\n| 西瓜 | 1 | 大 |\n\n| one | two |\n| --- | --- |\n| z | 9 |",
        );
        base.transcript.insert_part(
            "m1",
            "p_wide",
            crate::ui::transcript::MsgRole::Assistant,
            crate::ui::transcript::PartKind::Assistant,
            &format!("LONGLINE {}", "x".repeat(2000)),
            None,
            None,
            None,
        );
        // Top view (manual scroll, offset 0): reasoning fold + table box.
        let mut top = base;
        top.scroll.follow = false;
        top.scroll.offset = 0;
        dump(&top, 100, 30, &dir, "06_w7q_reason_table_100x30");

        // Tool-heavy view: 200-line bash output (capped) + control bytes.
        let mut tool = ViewState::default();
        tool.current_session = Some("ses_w7qtool".to_string());
        tool.connected = true;
        tool.cwd = "eureka_agent".to_string();
        tool.branch = "main".to_string();
        tool.transcript.push_user("运行命令");
        tool.transcript.upsert_tool(
            Some("c1"),
            "bash",
            Some("done"),
            Some(
                &(0..200)
                    .map(|i| format!("out line {i:03} 输出内容"))
                    .collect::<Vec<_>>()
                    .join("\n"),
            ),
            None,
        );
        tool.transcript.insert_part(
            "m1",
            "p_ctrl",
            crate::ui::transcript::MsgRole::Assistant,
            crate::ui::transcript::PartKind::Tool,
            "a\u{1b}[31mred\u{1b}[0m\r\nb\u{0}c\u{7f}",
            Some("bash"),
            Some("done"),
            None,
        );
        dump(&tool, 100, 30, &dir, "07_w7q_tool_cap_100x30");

        // Expanded variants (Ctrl-R / Ctrl-O).
        let mut topx = top;
        topx.expand_reasoning = true;
        topx.expand_tools = true;
        dump(&topx, 100, 30, &dir, "08_w7q_expanded_reason_table_100x30");
        let mut toolx = tool;
        toolx.expand_tools = true;
        dump(&toolx, 100, 30, &dir, "09_w7q_tool_expanded_100x30");

        // 4) acceptance size sweep (home) + small-window fallback frames.
        for &(w, h) in &[(40u16, 12u16), (60, 20), (80, 24), (100, 30), (140, 42)] {
            dump(&home, w, h, &dir, &format!("04_sweep_{w}x{h}"));
        }
        dump(&home, 30, 10, &dir, "05_tiny_30x10");
        dump(&home, 20, 8, &dir, "05_tiny_20x8");

        // 5) grid-dump JSONL sample (what EUREKA_TUI_GRID_DUMP appends at runtime).
        let mut sample = String::new();
        for &(w, h) in &[(40u16, 12u16), (80, 24), (100, 30), (30, 10)] {
            sample.push_str(&grid_dump_json(&home, w, h, 1_700_000_000_000));
            sample.push('\n');
        }
        let _ = std::fs::write(dir.join("grid_dump_sample.jsonl"), sample);
    }

    #[test]
    fn scroll_keys_and_wheel_route_correctly() {
        use crossterm::event::{
            Event, KeyCode, KeyEvent, KeyModifiers, MouseEvent, MouseEventKind,
        };
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.current_session = Some("s".to_string());
        for i in 0..40 {
            app.view.transcript.push_text(&format!("L{i}"));
        }
        handle_key(KeyEvent::new(KeyCode::PageUp, KeyModifiers::NONE), &mut app);
        assert!(!app.view.scroll.follow, "PageUp must enter manual");
        for _ in 0..40 {
            handle_event(
                Event::Mouse(MouseEvent {
                    kind: MouseEventKind::ScrollDown,
                    column: 0,
                    row: 0,
                    modifiers: KeyModifiers::NONE,
                }),
                &mut app,
            );
        }
        assert!(app.view.scroll.follow, "wheel to bottom must resume follow");
        handle_key(KeyEvent::new(KeyCode::PageUp, KeyModifiers::NONE), &mut app);
        assert!(!app.view.scroll.follow);
        handle_key(KeyEvent::new(KeyCode::End, KeyModifiers::NONE), &mut app);
        assert!(app.view.scroll.follow, "End on empty composer must re-follow");
    }

    #[test]
    fn slash_palette_tab_completes() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        for c in "/th".chars() {
            app.on_char(c);
        }
        assert!(app.view.palette.visible, "typing /th must open slash completion");
        handle_key(KeyEvent::new(KeyCode::Tab, KeyModifiers::NONE), &mut app);
        assert_eq!(app.view.composer.text(), "/theme ");
        assert!(!app.view.palette.visible);
    }

    #[test]
    fn leader_ctrl_x_then_h_opens_help() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        handle_key(
            KeyEvent::new(KeyCode::Char('x'), KeyModifiers::CONTROL),
            &mut app,
        );
        assert!(app.leader_active(), "Ctrl-X must arm leader");
        handle_key(
            KeyEvent::new(KeyCode::Char('h'), KeyModifiers::NONE),
            &mut app,
        );
        assert!(app.view.modal.visible, "leader h must open help");
        assert!(!app.leader_active());
    }

    #[test]
    fn ctrl_t_switches_theme() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        let before = app.view.theme;
        handle_key(
            KeyEvent::new(KeyCode::Char('t'), KeyModifiers::CONTROL),
            &mut app,
        );
        assert_ne!(app.view.theme, before, "Ctrl-T must switch theme");
    }

    #[test]
    fn cjk_snapshot_renders_wide_text() {
        let mut view = ViewState::default();
        view.title = "测试".to_string();
        view.current_session = Some("ses_1".into());
        view.transcript.push_text("你好世界");
        let terminal = render(&view, 80, 24);
        let text = all(&terminal);
        assert!(text.contains("你好世界"), "buffer missing CJK text, got:\n{text}");
    }

    #[test]
    fn cjk_wraps_by_display_width() {
        // 20 CJK chars = 40 columns; at a 40-wide window the transcript inner
        // width is ~38, so the text wraps across two lines without being dropped.
        let mut view = ViewState::default();
        view.current_session = Some("ses_1".into());
        view.transcript.push_text(
            "\u{4f60}\u{597d}\u{4e16}\u{754c}\u{4e00}\u{4e8c}\u{4e09}\u{56db}\u{4e94}\u{516d}\u{4e03}\u{516b}\u{4f60}\u{597d}\u{4e16}\u{754c}\u{4e00}\u{4e8c}\u{4e09}\u{56db}\u{4e94}\u{516d}\u{4e03}\u{516b}",
        );
        let terminal = render(&view, 40, 12);
        let text = all(&terminal);
        assert!(
            !text.contains("\u{7a97}\u{53e3}\u{8fc7}\u{5c0f}"),
            "must be a real layout:\n{text}"
        );
        let alphabet =
            "\u{4f60}\u{597d}\u{4e16}\u{754c}\u{4e00}\u{4e8c}\u{4e09}\u{56db}\u{4e94}\u{516d}\u{4e03}\u{516b}";
        let got: String = text.chars().filter(|c| alphabet.contains(*c)).collect();
        assert_eq!(
            got,
            "\u{4f60}\u{597d}\u{4e16}\u{754c}\u{4e00}\u{4e8c}\u{4e09}\u{56db}\u{4e94}\u{516d}\u{4e03}\u{516b}\u{4f60}\u{597d}\u{4e16}\u{754c}\u{4e00}\u{4e8c}\u{4e09}\u{56db}\u{4e94}\u{516d}\u{4e03}\u{516b}",
            "wide text must survive wrapping intact:\n{text}"
        );
    }

    #[test]
    fn virtual_scroll_renders_only_window() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_1".into());
        for i in 0..20 {
            view.transcript.push_text(&format!("L{i}"));
        }
        view.scroll.follow = false;
        view.scroll.offset = 15;
        let terminal = render(&view, 40, 12);
        let text = all(&terminal);
        assert!(text.contains("L19"), "latest visible line missing:\n{text}");
        assert!(!text.contains("L14"), "out-of-window line L14 must not render:\n{text}");
    }

    #[test]
    fn follow_mode_pins_to_tail() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_1".into());
        for i in 0..20 {
            view.transcript.push_text(&format!("L{i}"));
        }
        assert!(view.scroll.follow);
        let terminal = render(&view, 40, 12);
        let text = all(&terminal);
        assert!(text.contains("L19"), "tail line missing:\n{text}");
        assert!(!text.contains("L10"), "early line L10 must not render in follow mode:\n{text}");
    }

    #[test]
    fn streaming_block_grows_in_one_row() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_1".into());
        view.transcript.append_delta(
            Some("m1"),
            Some("p1"),
            crate::ui::transcript::MsgRole::Assistant,
            crate::ui::transcript::PartKind::Assistant,
            "你",
        );
        view.transcript.append_delta(
            Some("m1"),
            Some("p1"),
            crate::ui::transcript::MsgRole::Assistant,
            crate::ui::transcript::PartKind::Assistant,
            "好",
        );
        let terminal = render(&view, 40, 12);
        let text = all(&terminal);
        assert!(text.contains("你好"), "streamed text missing:\n{text}");
    }

    #[test]
    fn home_screen_shows_when_empty() {
        let view = ViewState::default();
        let terminal = render(&view, 80, 24);
        let text = all(&terminal);
        assert!(text.contains("eureka"), "home logo missing:\n{text}");
        assert!(text.contains("输入消息开始"), "home hint missing:\n{text}");
    }

    #[test]
    fn home_welcome_ribbon_for_empty_new_session() {
        // A brand-new session (selected, but empty transcript) must be decorated,
        // not a blank void (W7M-G).
        let mut view = ViewState::default();
        view.current_session = Some("ses_new".into());
        view.gov_mode = Some("指挥".into());
        let terminal = render(&view, 100, 30);
        let text = all(&terminal);
        assert!(text.contains("常用命令"), "welcome command list missing:\n{text}");
        assert!(text.contains("档位"), "welcome mode ribbon missing:\n{text}");
        assert!(text.contains("solarized"), "welcome theme missing:\n{text}");
        assert!(text.contains("/mode"), "welcome /mode hint missing:\n{text}");
    }

    #[test]
    fn home_hidden_once_transcript_has_content() {
        // Once any content exists (even a system note) the welcome screen must
        // yield to the transcript.
        let mut view = ViewState::default();
        view.current_session = Some("ses_x".into());
        view.transcript.push_text("hello content");
        let terminal = render(&view, 80, 24);
        let text = all(&terminal);
        assert!(text.contains("hello content"), "transcript not shown:\n{text}");
        assert!(!text.contains("常用命令"), "welcome must not overlay content:\n{text}");
    }

    #[test]
    fn status_line_shows_gov_mode_and_no_visible_update() {
        let mut view = ViewState::default();
        view.transcript.push_text("x");
        view.gov_mode = Some("疯狂".into());
        view.busy = true;
        view.stalled = true;
        view.phase = None;
        view.busy_since = Some(Instant::now() - Duration::from_secs(31));
        let terminal = render(&view, 120, 16);
        let text = all(&terminal);
        assert!(text.contains("档位 疯狂"), "tier badge missing:\n{text}");
        assert!(text.contains("无可见更新"), "stall label missing:\n{text}");
        assert!(
            !text.contains("无响应"),
            "stalled turn must NOT say 无响应 (C4 wording):\n{text}"
        );
        assert!(!text.contains("streaming"), "stalled turn must not say streaming:\n{text}");
    }

    #[test]
    fn status_line_renders_persistent_compact_segment() {
        let mut view = ViewState::default();
        view.transcript.push_text("x");
        assert!(
            !all(&render(&view, 160, 16)).contains("压缩"),
            "no compaction state => no status segment"
        );
        view.compact_status = Some("已压缩至 seq 12".to_string());
        let text = all(&render(&view, 160, 16));
        assert!(
            text.contains("已压缩至 seq 12"),
            "persistent compaction segment missing:\n{text}"
        );
    }

    /// Red-first: the compaction segment must carry a 1-col breathing dot while
    /// a compaction is active, and the frame must be derived from elapsed wall
    /// time (300ms/frame) so it is independent of the draw tick rate. Run against
    /// the tick-based renderer this fails (frame ignores `compact_since`).
    #[test]
    fn status_line_shows_persistent_fork_segment() {
        // Idle: no fork segment.
        let mut view = ViewState::default();
        view.transcript.push_text("x");
        let idle = all(&render(&view, 160, 16));
        assert!(
            !idle.contains("分叉中"),
            "idle state must not render a fork segment:\n{idle}"
        );

        // Active fork: persistent spinner + "分叉中... Ns" derived from fork_since.
        view.fork_active = true;
        view.fork_since = Some(Instant::now() - Duration::from_secs(3));
        let text = all(&render(&view, 160, 16));
        assert!(
            text.contains("分叉中"),
            "active fork status segment missing:\n{text}"
        );
        assert!(
            text.contains("分叉中... 3s"),
            "fork elapsed seconds missing/implausible:\n{text}"
        );
    }

    #[test]
    fn status_line_breathing_dot_when_compact_active_red_first() {
        let mut view = ViewState::default();
        view.transcript.push_text("x");
        view.compact_status = Some("压缩中".to_string());

        // Non-active: the label renders but no breathing dot.
        let plain = all(&render(&view, 160, 16));
        assert!(plain.contains("压缩中"), "label missing:\n{plain}");
        assert!(
            !plain.contains('⠂') && !plain.contains('⠆') && !plain.contains('⠶'),
            "non-active must NOT render a breathing dot:\n{plain}"
        );

        // elapsed ~0ms -> frame 0 (small dot).
        view.compact_active = true;
        view.compact_since = Some(Instant::now() - Duration::from_millis(0));
        let f0 = all(&render(&view, 160, 16));
        assert!(
            f0.contains('⠂'),
            "elapsed 0ms must render breathing frame 0:\n{f0}"
        );

        // elapsed ~300ms -> frame 1 (medium dot), not the small dot.
        view.compact_since = Some(Instant::now() - Duration::from_millis(300));
        let f1 = all(&render(&view, 160, 16));
        assert!(
            f1.contains('⠆'),
            "elapsed 300ms must switch to frame 1:\n{f1}"
        );
        assert!(
            !f1.contains('⠂'),
            "frame 1 must not still show frame 0:\n{f1}"
        );

        // elapsed ~600ms -> frame 2 (large dot).
        view.compact_since = Some(Instant::now() - Duration::from_millis(600));
        let f2 = all(&render(&view, 160, 16));
        assert!(
            f2.contains('⠶'),
            "elapsed 600ms must show the large dot:\n{f2}"
        );
    }

    #[test]
    fn status_line_shows_think_level_default_auto_red_first() {
        let mut view = ViewState::default();
        view.transcript.push_text("x");
        let text = all(&render(&view, 140, 16));
        assert!(text.contains("think:auto"), "default think label missing:\n{text}");

        view.think_level = Some("high".into());
        let text = all(&render(&view, 140, 16));
        if std::env::var("W4C_THINK_STATUS_RED").is_ok() {
            assert!(
                !text.contains("think:high"),
                "RED: selected level must not render (counterfactual):\n{text}"
            );
            return;
        }
        assert!(text.contains("think:high"), "selected think label missing:\n{text}");
    }

    // ---- C4: tool-call generation phase in the status line (red-first) ------

    #[test]
    fn status_line_phase_shows_tool_and_seconds_not_no_response_red_first() {
        let mut view = ViewState::default();
        view.transcript.push_text("x");
        view.busy = true;
        view.stalled = false;
        view.busy_since = Some(Instant::now() - Duration::from_secs(12));
        view.phase = Some("write".into());
        view.phase_since = Some(Instant::now() - Duration::from_secs(7));
        let text = all(&render(&view, 160, 16));
        if std::env::var("C4_PHASE_STATUS_RED").is_ok() {
            // Counterfactual: a phase-bearing turn wrongly falls back to 无响应.
            assert!(
                text.contains("无响应"),
                "RED: phase present must wrongly show 无响应 (counterfactual):\n{text}"
            );
        } else {
            assert!(text.contains("生成工具调用"), "phase status label missing:\n{text}");
            assert!(text.contains("write"), "tool name missing from status:\n{text}");
            assert!(text.contains("7s"), "phase elapsed seconds missing:\n{text}");
            assert!(
                !text.contains("无响应"),
                "phase present must NOT say 无响应:\n{text}"
            );
        }
    }

    #[test]
    fn status_line_no_phase_stalled_shows_no_visible_update_red_first() {
        let mut view = ViewState::default();
        view.transcript.push_text("x");
        view.busy = true;
        view.stalled = true;
        view.phase = None;
        view.busy_since = Some(Instant::now() - Duration::from_secs(31));
        let text = all(&render(&view, 140, 16));
        if std::env::var("C4_STALL_STATUS_RED").is_ok() {
            // Counterfactual: the old "无响应" wording is still shown.
            assert!(
                text.contains("无响应"),
                "RED: stalled turn must wrongly say 无响应 (counterfactual):\n{text}"
            );
        } else {
            assert!(text.contains("无可见更新"), "stalled label missing:\n{text}");
            assert!(
                !text.contains("无响应"),
                "stalled turn must NOT say 无响应:\n{text}"
            );
        }
    }

    // ---- context usage: percentage / thresholds / degrade (red-first) ------

    #[test]
    fn context_pct_rounds_and_handles_zero_limit() {
        // Pure percentage with rounding.
        assert_eq!(context_pct(30, 100), 30);
        assert_eq!(context_pct(31, 100), 31);
        assert_eq!(context_pct(70, 100), 70);
        assert_eq!(context_pct(71, 100), 71);
        // round(): 1/6 = 16.67% -> 17; 1/3 = 33.33% -> 33; 2/3 = 66.67% -> 67.
        assert_eq!(context_pct(1, 6), 17);
        assert_eq!(context_pct(1, 3), 33);
        assert_eq!(context_pct(2, 3), 67);
        // A zero limit never panics (treated as unknown upstream).
        assert_eq!(context_pct(500, 0), 0);
    }

    #[test]
    fn context_tint_threshold_boundaries_30_70() {
        let t = Theme::Light;
        // 30 stays low; 31 flips mid; 70 stays mid; 71 flips high.
        assert_eq!(context_tint(t, 0), t.context_low());
        assert_eq!(context_tint(t, 30), t.context_low());
        assert_eq!(context_tint(t, 31), t.context_mid());
        assert_eq!(context_tint(t, 70), t.context_mid());
        assert_eq!(context_tint(t, 71), t.context_high());
        assert_eq!(context_tint(t, 100), t.context_high());
        if std::env::var("F42_CTX_TINT_RED").is_ok() {
            // Counterfactual: the 30/70 boundary is off-by-one.
            assert_eq!(
                context_tint(t, 31),
                t.context_low(),
                "RED: 31% must wrongly tint as low (counterfactual)"
            );
        }
    }

    #[test]
    fn context_usage_label_formats_and_degrades_on_unknown_limit() {
        assert_eq!(
            context_usage_label(75198, Some(128000)),
            format!("Ctx 75198/128000 ({}%)", context_pct(75198, 128000))
        );
        // Unknown / null / zero limit -> input only; never a percentage or fake value.
        assert_eq!(context_usage_label(75198, None), "Ctx 75198 tok");
        assert_eq!(context_usage_label(75198, Some(0)), "Ctx 75198 tok");
        if std::env::var("F42_CTX_LABEL_RED").is_ok() {
            // Counterfactual: a fabricated percentage appears for an unknown limit.
            assert!(
                context_usage_label(75198, None).contains('%'),
                "RED: unknown limit must fabricate a percentage (counterfactual)"
            );
        }
    }

    #[test]
    fn status_line_renders_context_segment_and_degrades() {
        // Known limit -> full `Ctx input/limit (pct%)` segment.
        let mut view = ViewState::default();
        view.transcript.push_text("x");
        view.context_input = Some(50);
        view.context_limit = Some(100);
        let text = all(&render(&view, 220, 16));
        assert!(text.contains("Ctx 50/100 (50%)"), "context segment missing:\n{text}");

        // Unknown limit -> input only, no `Ctx <input>/` rigid pair.
        let mut view = ViewState::default();
        view.transcript.push_text("x");
        view.context_input = Some(50);
        view.context_limit = None;
        let text = all(&render(&view, 220, 16));
        assert!(text.contains("Ctx 50 tok"), "degraded context segment missing:\n{text}");
        assert!(!text.contains("Ctx 50/"), "unknown limit must not show a fake denominator:\n{text}");

        // No input -> no segment at all.
        let mut view = ViewState::default();
        view.transcript.push_text("x");
        let text = all(&render(&view, 220, 16));
        assert!(!text.contains("Ctx "), "no-input view must not show a context segment:\n{text}");
    }

    #[test]
    fn theme_name_shown_in_status() {
        let mut view = ViewState::default();
        view.transcript.push_text("x");
        view.theme = Theme::Light;
        let terminal = render(&view, 100, 16);
        let text = all(&terminal);
        assert!(text.contains("light"), "theme not shown in status:\n{text}");
    }

    #[test]
    fn palette_overlay_renders() {
        let mut view = ViewState::default();
        view.transcript.push_text("x");
        view.palette.open(
            PaletteKind::Command,
            vec![PaletteItem {
                name: "help".into(),
                usage: "/help".into(),
                summary: "显示帮助".into(),
            }],
            "",
        );
        let terminal = render(&view, 80, 24);
        let text = all(&terminal);
        assert!(text.contains("命令面板"), "palette title missing:\n{text}");
        assert!(text.contains("/help"), "palette item missing:\n{text}");
    }

    #[test]
    fn hint_reflects_leader_state() {
        let mut view = ViewState::default();
        view.transcript.push_text("x");
        view.leader_armed = Some(Instant::now());
        let text = hint_text(&view);
        assert!(text.contains("leader"), "leader hint missing: {text:?}");
    }

    #[test]
    fn render_handles_tiny_area() {
        let view = ViewState::default();
        let _ = render(&view, 2, 2);
    }

    /// Invariant across arbitrary sizes: the four vertical bands
    /// (transcript / composer / hint / status) fill exactly `rows` with no gap
    /// and no overlap, and the composer always abuts the transcript block.
    #[test]
    fn layout_four_band_fills_rows_no_overlap_matrix_red_first() {
        let sizes = [
            (10u16, 6u16),
            (20, 5),
            (40, 15),
            (48, 12),
            (79, 24),
            (80, 24),
            (99, 30),
            (100, 30),
            (120, 40),
            (140, 40),
            (200, 50),
        ];
        for &(w, h) in &sizes {
            let view = ViewState::default();
            let t = render(&view, w, h);
            assert_eq!(t.backend().buffer().area.height, h, "buffer height {w}x{h}");
            if w < MIN_COLS || h < MIN_ROWS {
                // Below the minimum the four-band layout is intentionally not
                // drawn; a single-screen notice must appear instead.
                assert!(
                    all(&t).contains("窗口过小"),
                    "small window must show fallback at {w}x{h}:\n{}",
                    all(&t)
                );
                continue;
            }
            let r = |y: u16| row(&t, y);
            let bottom = (0..h)
                .find(|&y| r(y).chars().next() == Some('└'))
                .unwrap_or_else(|| panic!("no transcript bottom border at {w}x{h}:\n{}", all(&t)));
            let prompt = (0..h)
                .find(|&y| r(y).contains('>'))
                .unwrap_or_else(|| panic!("no composer prompt at {w}x{h}:\n{}", all(&t)));
            let band_h = bottom + 1;
            // Composer occupies prompt..h-3 inclusive; hint = h-2, status = h-1.
            let composer_h = (h - 2).saturating_sub(prompt);
            let expect_prompt = if std::env::var("F42_LAYOUT_RED").is_ok() {
                bottom + 2 // counterfactual: leave a one-row gap -> must fail
            } else {
                bottom + 1
            };
            assert_eq!(
                prompt,
                expect_prompt,
                "composer must abut the transcript band at {w}x{h}:\n{}",
                all(&t)
            );
            assert!(
                prompt + composer_h <= h - 2,
                "composer must not overlap hint/status at {w}x{h}:\n{}",
                all(&t)
            );
            assert_eq!(
                band_h + composer_h + 2,
                h,
                "band+composer+hint+status must == rows at {w}x{h}:\n{}",
                all(&t)
            );
            assert!(!r(h - 1).trim().is_empty(), "status row blank at {w}x{h}");
            assert!(!r(h - 2).trim().is_empty(), "hint row blank at {w}x{h}");
        }
    }

    /// F42 7S: the search line reuses the hint row, so the four-band invariant
    /// (sum == rows, no overlap) must still hold while it is open.
    #[test]
    fn search_line_keeps_four_band_layout_invariant() {
        use crate::ui::transcript::SearchMatch;
        let sizes = [(48u16, 12u16), (80, 24), (120, 40)];
        for &(w, h) in &sizes {
            let mut view = ViewState::default();
            view.transcript.push_text("alpha beta alpha");
            view.search.active = true;
            view.search.query = "alpha".into();
            view.search.matches = vec![
                SearchMatch { line: 0, start: 0, len: 5 },
                SearchMatch { line: 0, start: 11, len: 5 },
            ];
            view.search.current = 1;

            let area = Rect { x: 0, y: 0, width: w, height: h };
            let b = plan_bands(area, &view).expect("normal size must plan");
            assert_eq!(
                b.transcript.height + b.composer.height + b.hint.height + b.status.height,
                h,
                "four bands must sum to rows with the search line open at {w}x{h}"
            );
            assert_eq!(b.transcript.y + b.transcript.height, b.composer.y);
            assert_eq!(b.composer.y + b.composer.height, b.hint.y);
            assert_eq!(b.hint.y + b.hint.height, b.status.y);

            let t = render(&view, w, h);
            let hint = row(&t, b.hint.y);
            assert!(hint.contains("搜索"), "search line missing at {w}x{h}: {hint:?}");
            assert!(
                hint.contains("匹配 2/2"),
                "search counter missing at {w}x{h}: {hint:?}"
            );
            // The search line is the hint row, never an extra band over the composer.
            assert!(!row(&t, b.composer.y).contains("搜索:"));
        }
    }

    #[test]
    fn base_hint_advertises_ctrl_f() {
        let view = ViewState::default();
        let text = hint_text(&view);
        assert!(text.contains("Ctrl-F"), "hint must advertise Ctrl-F: {text:?}");
    }

    #[test]
    fn sessions_list_esc_clears_filter_then_closes_red_first() {
        use crate::ui::modal::ListEntry;
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.modal.open_list(
            "会话列表",
            vec![
                ListEntry { id: "ses_a".into(), label: "1. 会话A".into() },
                ListEntry { id: "ses_b".into(), label: "2. 会话B".into() },
            ],
        );
        for c in "ses_b".chars() {
            handle_key(
                crossterm::event::KeyEvent::new(
                    crossterm::event::KeyCode::Char(c),
                    crossterm::event::KeyModifiers::NONE,
                ),
                &mut app,
            );
        }
        assert_eq!(app.view.modal.list_filter(), "ses_b");
        handle_key(
            crossterm::event::KeyEvent::new(
                crossterm::event::KeyCode::Esc,
                crossterm::event::KeyModifiers::NONE,
            ),
            &mut app,
        );
        if std::env::var("F42_SEARCH_FILTER_RED").is_ok() {
            assert_eq!(
                app.view.modal.list_filter(),
                "ses_b",
                "RED: Esc must not clear the list filter (counterfactual)"
            );
        } else {
            assert!(
                app.view.modal.list_filter().is_empty(),
                "first Esc clears the filter"
            );
            assert!(app.view.modal.visible, "filter clear must keep the list open");
            handle_key(
                crossterm::event::KeyEvent::new(
                    crossterm::event::KeyCode::Esc,
                    crossterm::event::KeyModifiers::NONE,
                ),
                &mut app,
            );
            assert!(!app.view.modal.visible, "second Esc closes the list");
        }
    }

    /// Full fallback invariant matrix: for every size the bands are non-negative,
    /// non-overlapping, and fill exactly `rows`; too-small sizes take the single
    /// screen fallback instead of a crushed layout.
    #[test]
    fn layout_invariant_matrix_all_sizes() {
        let rows_set = [8u16, 10, 12, 15, 24, 30, 40, 60];
        let cols_set = [20u16, 40, 60, 80, 100, 140, 200];
        for &rows in &rows_set {
            for &cols in &cols_set {
                let area = Rect {
                    x: 0,
                    y: 0,
                    width: cols,
                    height: rows,
                };
                let view = ViewState::default();
                let t = render(&view, cols, rows);
                let text = all(&t);
                if rows < MIN_ROWS || cols < MIN_COLS {
                    assert!(
                        plan_bands(area, &view).is_none(),
                        "{cols}x{rows} below minimum must not plan a layout"
                    );
                    assert!(
                        text.contains("窗口过小"),
                        "fallback notice missing at {cols}x{rows}:\n{text}"
                    );
                    continue;
                }
                let b = plan_bands(area, &view).expect("normal size must plan");
                // every band is non-negative and non-empty
                assert!(b.transcript.width >= 1 && b.transcript.height >= 1);
                assert!(b.composer.width >= 1 && b.composer.height >= 1);
                assert_eq!(b.hint.height, 1);
                assert_eq!(b.status.height, 1);
                // transcript always keeps at least 4 rows
                assert!(
                    b.transcript.height >= 4,
                    "transcript starved at {cols}x{rows}: {b:?}"
                );
                // vertical stack: abutting, no gap, no overlap, sums to rows
                assert_eq!(b.transcript.y, 0);
                assert_eq!(b.transcript.y + b.transcript.height, b.composer.y);
                assert_eq!(b.composer.y + b.composer.height, b.hint.y);
                assert_eq!(b.hint.y + b.hint.height, b.status.y);
                assert_eq!(
                    b.status.y + b.status.height,
                    rows,
                    "bands must fill rows at {cols}x{rows}"
                );
                // horizontal: transcript + sidebar fill the full width
                let side_w = b.sidebar.map(|s| s.width).unwrap_or(0);
                assert_eq!(
                    b.transcript.width + side_w,
                    cols,
                    "width not filled at {cols}x{rows}"
                );
                if let Some(s) = b.sidebar {
                    assert!(s.width >= 1, "empty sidebar at {cols}x{rows}");
                    assert_eq!(s.height, b.transcript.height);
                    assert_eq!(b.transcript.x + b.transcript.width, s.x);
                }
                // normal size must not show the fallback
                assert!(
                    !text.contains("窗口过小"),
                    "normal size wrongly fell back at {cols}x{rows}"
                );
            }
        }
    }

    /// Composer height is capped by the row budget: even with many typed lines it
    /// must leave the transcript at least 4 rows on a minimal 12-row window.
    #[test]
    fn composer_height_capped_leaves_transcript() {
        let mut view = ViewState::default();
        view.composer.buffer = "a\nb\nc\nd\ne\nf\ng\nh\n".to_string();
        let area = Rect {
            x: 0,
            y: 0,
            width: 80,
            height: 12,
        };
        let b = plan_bands(area, &view).expect("80x12 is a valid size");
        assert!(b.composer.height <= 6, "composer ate transcript: {b:?}");
        assert!(b.transcript.height >= 4, "transcript starved: {b:?}");
        // Rows still add up exactly.
        assert_eq!(
            b.transcript.height + b.composer.height + b.hint.height + b.status.height,
            12
        );
    }

    /// Grid-dump JSON carries every required field and never includes user text.
    #[test]
    fn grid_dump_json_fields_complete() {
        let mut view = ViewState::default();
        view.composer.buffer = "SUPER-SECRET-TOKEN-123".to_string();
        view.current_session = Some("ses_grid0001".to_string());
        view.transcript
            .push_text("SECRET-USER-CONTENT-should-not-leak");
        let mut conn = ViewState::default();
        conn.connected = true;

        let json = grid_dump_json(&conn, 100, 30, 42);
        for needle in [
            "\"ts\":42",
            "\"rows\":30",
            "\"cols\":100",
            "\"theme\":\"",
            "\"truecolor\":",
            "\"composer_h\":",
            "\"rects\":{",
            "\"transcript\":[",
            "\"sidebar\":",
            "\"composer\":[",
            "\"hint\":[",
            "\"status\":[",
            "\"welcome\":",
        ] {
            assert!(json.contains(needle), "missing field {needle} in {json}");
        }
        // Structural only: no user content / secrets leak into the dump.
        let leak = grid_dump_json(&view, 80, 24, 7);
        assert!(
            !leak.contains("SECRET"),
            "dump leaked user content: {leak}"
        );

        // Too-small window still emits well-formed rect fields.
        let small = grid_dump_json(&ViewState::default(), 20, 8, 1);
        assert!(small.contains("\"welcome\":true"), "{small}");
        assert!(small.contains("\"composer_h\":0"), "{small}");
    }

    /// The dump file is append-only: two writes yield two lines, never truncated.
    #[test]
    fn grid_dump_file_is_append_only() {
        let mut path = std::env::temp_dir();
        path.push(format!(
            "eureka_grid_dump_test_{}_{}.jsonl",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .map(|d| d.as_nanos())
                .unwrap_or(0)
        ));
        let view = ViewState::default();
        dump_grid_line(&path, &view, 80, 24);
        dump_grid_line(&path, &view, 100, 30);
        let body = std::fs::read_to_string(&path).expect("dump file readable");
        let _ = std::fs::remove_file(&path);
        let lines: Vec<&str> = body.lines().collect();
        assert_eq!(lines.len(), 2, "append-only expected 2 lines: {body:?}");
        assert!(lines[0].contains("\"cols\":80"));
        assert!(lines[1].contains("\"cols\":100"));
    }

    /// W7Q-A1: the default theme is now Solarized **Light**, and it paints the
    /// base3 (#fdf6e3) surface over the entire frame (never `Reset`, so the
    /// palette is reproducible and does not follow the terminal theme). Dark is
    /// still selectable and paints base03.
    #[test]
    fn theme_default_renders_solarized_light_surface_red_first() {
        use ratatui::style::Color;
        let view = ViewState::default();
        if std::env::var("F42_THEMEBG_RED").is_ok() {
            assert_eq!(
                view.theme,
                crate::ui::theme::Theme::Dark,
                "RED: default must still be dark (counterfactual)"
            );
        } else {
            assert_eq!(view.theme, crate::ui::theme::Theme::Light);
            assert_eq!(view.theme.name(), "solarized-light");
        }
        let expect = if view.theme == crate::ui::theme::Theme::Light {
            Color::Rgb(253, 246, 227)
        } else {
            Color::Rgb(0, 43, 54)
        };
        let t = render(&view, 80, 24);
        let buf = t.backend().buffer();
        let mut non_base = 0usize;
        let mut offenders: Vec<String> = Vec::new();
        for y in 0..buf.area.height {
            for x in 0..buf.area.width {
                let bg = buf[(x, y)].bg;
                let sym = buf[(x, y)].symbol().to_string();
                // Skip blank cells: the ratatui TestBackend renders the tail of a
                // wide (CJK) glyph as a " " with a Reset bg; it carries no ink
                // (the real terminal keeps the theme surface there). Only actual
                // glyph cells must sit on the painted theme background.
                if sym.is_empty() || sym == " " {
                    continue;
                }
                if bg != expect {
                    non_base += 1;
                    if offenders.len() < 12 {
                        offenders.push(format!("({x},{y}) bg={bg:?} sym={sym:?}"));
                    }
                }
            }
        }
        if std::env::var("F42_THEMEBG_DUMP").is_ok() {
            eprintln!("non-surface visible cells: {non_base} -> {offenders:?}");
        }
        if std::env::var("F42_THEMEBG_RED").is_ok() {
            assert!(non_base > 0, "RED: expected unpainted (off-surface) cells");
        } else {
            assert_eq!(
                non_base, 0,
                "default theme must paint its surface over every cell ({} bad)",
                non_base
            );
        }

        // Dark remains available and paints its own base03 surface.
        let mut dark = ViewState::default();
        dark.theme = crate::ui::theme::Theme::Dark;
        let dt = render(&dark, 80, 24);
        let dbuf = dt.backend().buffer();
        let mut dark_off = 0usize;
        for y in 0..dbuf.area.height {
            for x in 0..dbuf.area.width {
                let sym = dbuf[(x, y)].symbol().to_string();
                if sym.is_empty() || sym == " " {
                    continue;
                }
                if dbuf[(x, y)].bg != Color::Rgb(0, 43, 54) {
                    dark_off += 1;
                }
            }
        }
        assert_eq!(dark_off, 0, "dark theme must still paint base03");
    }

    #[test]
    fn color_degraded_notice_red_first() {
        let mut view = ViewState::default();
        view.transcript.push_text("x");
        let normal = hint_text(&view);
        view.color_degraded = true;
        let degraded = hint_text(&view);
        if std::env::var("F42_DEGRADE_RED").is_ok() {
            assert_eq!(normal, degraded, "RED: notice must be absent (counterfactual)");
        } else {
            assert!(!normal.contains("truecolor"), "no notice when capable: {normal:?}");
            assert!(
                degraded.contains("truecolor") && degraded.contains("降级"),
                "degraded notice missing: {degraded:?}"
            );
        }
    }

    #[test]
    fn local_trial_notice_red_first() {
        // 非降级：无提示（红先证：反事实断言提示必在，失败即证明判据非恒真）。
        let base = ViewState::default();
        assert!(!is_local_trial(&base));
        let text = all(&render(&base, 100, 24));
        if std::env::var("F42_LOCAL_TRIAL_RED").is_ok() {
            assert!(
                text.contains(LOCAL_TRIAL_NOTICE),
                "RED: notice must be absent on a standard session (counterfactual)"
            );
        } else {
            assert!(
                !text.contains(LOCAL_TRIAL_NOTICE),
                "standard session must not show local trial notice: {text}"
            );
        }

        // agent=local-chat => 常驻提示可见。
        let mut view = ViewState::default();
        view.agent_label = Some("local-chat".to_string());
        assert!(is_local_trial(&view));
        let text = all(&render(&view, 100, 24));
        assert!(
            text.contains(LOCAL_TRIAL_NOTICE),
            "local-chat session must show the notice: {text}"
        );

        // 模型为随包本地模型 => 亦判降级。
        let mut model_view = ViewState::default();
        model_view.agent_model = Some("qwen2.5-0.5b-instruct-q3_k_m".to_string());
        assert!(is_local_trial(&model_view));
    }

    #[test]
    fn home_command_column_has_gap_red_first() {
        let view = ViewState::default(); // empty -> home
        let text = all(&render(&view, 80, 24));
        if std::env::var("F42_SPACING_RED").is_ok() {
            assert!(
                text.contains("/theme solarized切换主题"),
                "RED: expect glued command/desc (counterfactual)"
            );
        } else {
            assert!(
                text.contains("/theme solarized 切换主题"),
                "command/desc must have a gap:\n{text}"
            );
            assert!(
                !text.contains("/theme solarized切换主题"),
                "command/desc must not be glued:\n{text}"
            );
        }
    }

    #[test]
    fn desired_title_reflects_route_and_busy() {
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        assert_eq!(desired_title(&app), "eureka", "home title");
        app.view.current_session = Some("ses_abcdef012345".to_string());
        let t = desired_title(&app);
        assert!(t.starts_with("eureka"), "session title: {t}");
        assert!(t.contains('.'), "session title should show a short id: {t}");
        app.view.busy = true;
        assert!(
            desired_title(&app).ends_with('.'),
            "busy title should be marked"
        );
    }

    #[test]
    fn footer_and_sidebar_render() {
        let mut view = ViewState::default();
        view.sidebar_override = Some(true);
        view.current_session = Some("ses_abcdef012345".to_string());
        view.cluster = ClusterTree::build(&[(
            "root".to_string(),
            None,
            "根会话标题".to_string(),
        )]);
        view.connected = true;
        let terminal = render(&view, 120, 20);
        let text = all(&terminal);
        assert!(text.contains("会话"), "sidebar title missing:\n{text}");
        assert!(text.contains("FOLLOW"), "footer status missing:\n{text}");
    }

    #[test]
    fn toast_never_covers_sidebar_region_red_first() {
        let mut view = ViewState::default();
        view.sidebar_override = Some(true);
        view.cluster = ClusterTree::build(&[(
            "root".to_string(),
            None,
            "根会话标题".to_string(),
        )]);
        // A long error/warning toast (the only class still allowed to use the
        // hint row after startup): the old floating box spanned the full width
        // and sat over the right sidebar for ~5s, hiding its content.
        view.toast = Some((
            "断线：桥服务不可用（连接超时）AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA".to_string(),
            std::time::Instant::now(),
        ));
        let terminal = render(&view, 120, 20);
        let text = all(&terminal);
        let sidebar_present = text.contains("根会话标题");
        if std::env::var("F42_TOAST_RED").is_ok() {
            // Old defect: the floating toast overlay hid the sidebar content.
            assert!(
                !sidebar_present,
                "RED: sidebar must be hidden by the floating toast (counterfactual)"
            );
            return;
        }
        assert!(sidebar_present, "toast must not cover the sidebar:\n{text}");
        assert!(
            text.contains("断线"),
            "toast message must still be shown:\n{text}"
        );
        assert!(
            text.contains("提示:"),
            "toast must render in the footer band, not float over the sidebar:\n{text}"
        );
    }

    #[test]
    fn snapshot_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_1".into());
        view.transcript.push_text("你好世界");
        let terminal = render(&view, 80, 24);
        let text = all(&terminal);
        let expected = if std::env::var("P12_RED").is_ok() {
            "错误快照EXPECTED"
        } else {
            "你好世界"
        };
        assert!(
            text.contains(expected),
            "expected {expected:?} in rendered buffer, got:\n{text}"
        );
    }

    #[test]
    fn spawned_has_no_decision_keys_red_first() {
        use crate::decision::mode::SurfaceMode;
        let spawned = decision_keys_registered(SurfaceMode::Spawned);
        if std::env::var("F42_P1R_RED").is_ok() {
            assert!(spawned, "counterfactual: spawned registered decision keys (must fail)");
        } else {
            assert!(!spawned, "spawned must not register decision keys");
        }
        assert!(decision_keys_registered(SurfaceMode::Root));
        assert!(decision_keys_registered(SurfaceMode::RootGui));
    }

    #[test]
    fn modal_body_is_rendered() {
        let mut view = ViewState::default();
        view.modal.open("命令: /help  /quit  /clear");
        let terminal = render(&view, 80, 20);
        let text = all(&terminal);
        assert!(text.contains("/quit"), "modal body missing from screen:\n{text}");
    }

    #[test]
    fn question_box_renders_for_pending() {
        let mut view = ViewState::default();
        view.pending = Some(PendingDecision {
            session_id: "ses_x".to_string(),
            request_id: String::new(),
            source: "governance_question".to_string(),
            submission_id: "sub_1".to_string(),
            question_id: "q_1".to_string(),
            title: "是否受理该契约上交？".to_string(),
            options: vec!["受理".to_string(), "暂缓".to_string()],
        });
        let terminal = render(&view, 80, 24);
        let text = all(&terminal);
        if std::env::var("F42_QDISPLAY_RED").is_ok() {
            assert!(
                !text.contains("治理问询"),
                "RED armed: the governance card title must be absent (counterfactual fails)"
            );
            return;
        }
        assert!(text.contains("治理问询"), "governance card title missing:\n{text}");
        assert!(text.contains("是否受理该契约上交？"), "card title/heading missing:\n{text}");
        assert!(text.contains("受理"), "question options missing from card:\n{text}");
        assert!(text.contains("[a/1] 通过"), "decision keys missing:\n{text}");
        // No authorization/approval wording may leak into the card.
        for bad in ["授权", "审批", "允许", "拒绝"] {
            assert!(!text.contains(bad), "banned wording {bad:?} leaked:\n{text}");
        }
    }

    #[test]
    fn paste_event_inserts_multiline_without_submit() {
        use crossterm::event::Event;
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        handle_event(Event::Paste("第一行\n第二行".to_string()), &mut app);
        assert_eq!(app.view.composer.text(), "第一行\n第二行");
        assert!(app.view.transcript.is_empty(), "paste must not submit/echo into transcript");
        let submitted = app.view.composer.submit();
        assert_eq!(submitted.as_deref(), Some("第一行\n第二行"));
    }

    #[test]
    fn paste_large_text_is_not_truncated_in_buffer() {
        use crossterm::event::Event;
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        let big = "x\n".repeat(2048);
        handle_event(Event::Paste(big.clone()), &mut app);
        assert_eq!(app.view.composer.text().len(), big.len());
    }

    #[test]
    fn bracketed_paste_sequences_emitted_on_enter_and_exit() {
        let mut on = Vec::new();
        write_paste_mode(&mut on, true).unwrap();
        let on_s = String::from_utf8_lossy(&on).to_string();
        assert!(on_s.contains("\u{1b}[?2004h"), "enable sequence missing: {on_s:?}");
        let mut off = Vec::new();
        write_paste_mode(&mut off, false).unwrap();
        let off_s = String::from_utf8_lossy(&off).to_string();
        assert!(off_s.contains("\u{1b}[?2004l"), "disable sequence missing: {off_s:?}");
    }

    #[test]
    fn paste_event_not_ignored_red_first() {
        use crossterm::event::Event;
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        handle_event(Event::Paste("第一行\n第二行".to_string()), &mut app);
        let got = app.view.composer.text();
        if std::env::var("F42_P13_PASTE_RED").is_ok() {
            assert!(got.is_empty(), "RED armed: counterfactual (paste ignored) must fail");
        } else {
            assert!(got.contains("第一行") && got.contains("第二行"), "paste got {got:?}");
        }
    }

    /// Red-first probe for the LF/Ctrl-J -> submit conflation. On Windows the
    /// ConPTY reports Ctrl-J (0x0a) as `Enter + CONTROL`; it must insert a
    /// newline, not submit.
    #[test]
    fn enter_control_inserts_newline_red_first() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.on_char('a');
        handle_key(
            KeyEvent::new(KeyCode::Enter, KeyModifiers::CONTROL),
            &mut app,
        );
        let got = app.view.composer.text();
        if std::env::var("F42_P14_RED").is_ok() {
            assert!(!got.contains('\n'), "RED armed: LF submitted instead of newline (must fail)");
        } else {
            assert_eq!(got, "a\n", "Ctrl-J / LF must insert a newline");
        }
    }

    #[test]
    fn modifier_enter_variants_insert_newline() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        for m in [KeyModifiers::SHIFT, KeyModifiers::CONTROL, KeyModifiers::ALT] {
            let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
            app.on_char('x');
            handle_key(KeyEvent::new(KeyCode::Enter, m), &mut app);
            assert!(
                app.view.composer.text().contains('\n'),
                "Enter+{m:?} should insert a newline"
            );
        }
    }

    #[test]
    fn ctrl_w_and_u_do_not_insert_letters() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.composer.insert_str("foo bar");
        handle_key(KeyEvent::new(KeyCode::Char('w'), KeyModifiers::CONTROL), &mut app);
        assert_eq!(app.view.composer.text(), "foo ", "Ctrl-W must delete the previous word");
        handle_key(KeyEvent::new(KeyCode::Char('u'), KeyModifiers::CONTROL), &mut app);
        assert_eq!(app.view.composer.text(), "", "Ctrl-U must delete to line start");
    }

    #[test]
    fn ctrl_arrows_move_by_word() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.composer.insert_str("foo bar");
        handle_key(KeyEvent::new(KeyCode::Left, KeyModifiers::CONTROL), &mut app);
        assert_eq!(app.view.composer.cursor(), 4, "Ctrl-Left stops at word start");
        handle_key(KeyEvent::new(KeyCode::Right, KeyModifiers::CONTROL), &mut app);
        assert_eq!(app.view.composer.cursor(), 7, "Ctrl-Right stops past the word");
    }

    #[test]
    fn up_down_recall_history_when_idle() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.composer.insert_str("/help");
        app.submit_current_line();
        handle_key(KeyEvent::new(KeyCode::Esc, KeyModifiers::NONE), &mut app);
        assert!(!app.view.modal.visible, "Esc closes the help modal");
        handle_key(KeyEvent::new(KeyCode::Up, KeyModifiers::NONE), &mut app);
        assert_eq!(app.view.composer.text(), "/help", "Up recalls last history entry");
        handle_key(KeyEvent::new(KeyCode::Down, KeyModifiers::NONE), &mut app);
        assert_eq!(app.view.composer.text(), "", "Down past newest restores the empty stash");
    }

    /// W4 SH-002 / CH spinner: the startup loading braille must advance over
    /// time, not stay pinned on the first frame because `busy_since` is None.
    #[test]
    fn loading_spinner_advances_red_first() {
        let mut view = ViewState::default();
        // ~500ms in: the phase must be a later frame than the initial `⠋`.
        view.started_at = Instant::now() - Duration::from_millis(500);
        let terminal = render(&view, 80, 24);
        let text = all(&terminal);
        if std::env::var("F42_SPINNER_RED").is_ok() {
            assert!(
                text.contains("⠋ 连接桥服务"),
                "RED: startup spinner must stay static (counterfactual must fail)"
            );
        } else {
            assert!(
                !text.contains("⠋ 连接桥服务"),
                "startup spinner still on first frame after 500ms:\n{text}"
            );
            assert!(
                text.contains("连接桥服务 | 加载中"),
                "loading line missing:\n{text}"
            );
        }
    }

    /// W4 CH-003: one Ctrl-B on an auto-shown wide terminal must hide the
    /// sidebar immediately (the tri-state override used to make the first press
    /// a no-op). The second press brings it back.
    #[test]
    fn ctrl_b_toggles_sidebar_once_red_first() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.last_width = 100; // auto-shown at >=100
        assert!(app.view.sidebar_effective(100), "precondition: sidebar auto-shown");
        handle_key(KeyEvent::new(KeyCode::Char('b'), KeyModifiers::CONTROL), &mut app);
        if std::env::var("F42_SIDEBAR_RED").is_ok() {
            assert!(
                app.view.sidebar_effective(100),
                "RED: first Ctrl-B must be a no-op (counterfactual must fail)"
            );
        } else {
            assert!(
                !app.view.sidebar_effective(100),
                "one Ctrl-B must hide the auto-shown sidebar"
            );
        }
        handle_key(KeyEvent::new(KeyCode::Char('b'), KeyModifiers::CONTROL), &mut app);
        assert!(
            app.view.sidebar_effective(100),
            "second Ctrl-B must show the sidebar again"
        );
    }

    /// W4 SH-049: Ctrl-D exits only on an empty composer.
    #[test]
    fn ctrl_d_exits_when_empty_red_first() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        handle_key(KeyEvent::new(KeyCode::Char('d'), KeyModifiers::CONTROL), &mut app);
        if std::env::var("F42_CTRLD_RED").is_ok() {
            assert!(app.running, "RED: Ctrl-D must not exit on empty (counterfactual must fail)");
        } else {
            assert!(!app.running, "Ctrl-D on empty composer must exit");
        }
        // Non-empty composer must never drop typed input via Ctrl-D.
        let mut app2 = crate::app::App::new("http://127.0.0.1:1".to_string());
        app2.on_char('x');
        handle_key(KeyEvent::new(KeyCode::Char('d'), KeyModifiers::CONTROL), &mut app2);
        assert!(app2.running, "Ctrl-D must not exit with typed input");
        assert_eq!(app2.view.composer.text(), "x", "Ctrl-D must keep typed input");
    }

    /// W4 SH-031: Ctrl+Alt+K toggles a standalone which-key panel.
    #[test]
    fn ctrl_alt_k_toggles_whichkey_red_first() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        assert!(!app.view.whichkey_pinned);
        handle_key(KeyEvent::new(KeyCode::Char('k'), KeyModifiers::CONTROL | KeyModifiers::ALT), &mut app);
        if std::env::var("F42_WHICHKEY_RED").is_ok() {
            assert!(!app.view.whichkey_pinned, "RED: Ctrl+Alt+K must not open (counterfactual must fail)");
        } else {
            assert!(app.view.whichkey_pinned, "Ctrl+Alt+K must pin the which-key panel");
            let text = all(&render(&app.view, 80, 24));
            assert!(text.contains("键位表"), "which-key panel title missing:\n{text}");
        }
        handle_key(KeyEvent::new(KeyCode::Char('k'), KeyModifiers::CONTROL | KeyModifiers::ALT), &mut app);
        assert!(!app.view.whichkey_pinned, "second Ctrl+Alt+K must hide it");
        // Esc also dismisses the pinned panel.
        handle_key(KeyEvent::new(KeyCode::Char('k'), KeyModifiers::CONTROL | KeyModifiers::ALT), &mut app);
        assert!(app.view.whichkey_pinned);
        handle_key(KeyEvent::new(KeyCode::Esc, KeyModifiers::NONE), &mut app);
        assert!(!app.view.whichkey_pinned, "Esc must dismiss the pinned keymap");
    }

    /// W6 SV-050: Ctrl+Alt+Y / Ctrl+Alt+E scroll the transcript one line.
    #[test]
    fn ctrl_alt_y_e_line_scroll_red_first() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        for i in 0..30 {
            app.view.transcript.push_text(&format!("L{i}"));
        }
        crate::ui::scroll::tick(&mut app.view);
        assert!(app.view.scroll.follow);
        handle_key(
            KeyEvent::new(KeyCode::Char('y'), KeyModifiers::CONTROL | KeyModifiers::ALT),
            &mut app,
        );
        if std::env::var("F42_LINESCROLL_RED").is_ok() {
            assert!(
                app.view.scroll.follow,
                "RED: Ctrl+Alt+Y must be a no-op (counterfactual must fail)"
            );
        } else {
            assert!(!app.view.scroll.follow, "Ctrl+Alt+Y must enter manual scroll");
            let after_up = app.view.scroll.offset;
            // Alt+Ctrl+E must scroll back down (not be swallowed by Ctrl+E).
            handle_key(
                KeyEvent::new(KeyCode::Char('e'), KeyModifiers::CONTROL | KeyModifiers::ALT),
                &mut app,
            );
            assert!(
                app.view.scroll.offset > after_up || app.view.scroll.follow,
                "Ctrl+Alt+E must scroll down one line"
            );
        }
    }

    /// W6 CH-024: a subagent session shows Parent/Prev/Next hints and can
    /// navigate to its parent.
    #[test]
    fn subagent_footer_hint_red_first() {
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        let ws = Some(app.workspace_root.clone());
        app.view
            .sessions
            .insert("ses_p".to_string(), (None, "Parent".to_string(), ws.clone()));
        app.view.sessions.insert(
            "ses_c".to_string(),
            (Some("ses_p".to_string()), "Child".to_string(), ws),
        );
        app.view.current_session = Some("ses_c".to_string());
        let hint = hint_text(&app.view);
        if std::env::var("F42_SUBFOOT_RED").is_ok() {
            assert!(
                !hint.contains("父 Ctrl+Alt+U"),
                "RED: subagent footer must not show parent nav (counterfactual must fail)"
            );
        } else {
            assert!(
                hint.contains("父 Ctrl+Alt+U"),
                "subagent footer must hint Parent/Prev/Next: {hint}"
            );
            assert!(app.subagent_nav('u'), "Ctrl+Alt+U must be handled for a subagent");
            assert_eq!(app.view.current_session.as_deref(), Some("ses_p"));
        }
    }

    /// W4 SH-036/#7: /help must list leader + key bindings, not only commands.
    #[test]
    fn help_lists_leader_and_keys_red_first() {
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        for c in "/help".chars() {
            app.on_char(c);
        }
        app.submit_current_line();
        let m = &app.view.modal.message;
        if std::env::var("F42_HELP_RED").is_ok() {
            assert!(
                !m.contains("leader (Ctrl+X)"),
                "RED: help must omit leader/keys (counterfactual must fail)"
            );
        } else {
            assert!(m.contains("命令:"), "help must list commands: {m}");
            assert!(m.contains("leader (Ctrl+X)"), "help must list leader keys: {m}");
            assert!(m.contains("Ctrl-J"), "help must list input keys: {m}");
            assert!(m.contains("/retarget") && m.contains("/switch"), "commands missing: {m}");
        }
    }

    /// W4 #7: tall modal bodies scroll instead of truncating the tail.
    #[test]
    fn modal_body_scrolls_red_first() {
        let mut view = ViewState::default();
        let long: String = (0..40).map(|i| format!("row{i:02}\n")).collect();
        view.modal.open(&long);
        view.modal.scroll = 20;
        let text = all(&render(&view, 40, 12));
        if std::env::var("F42_MODALSCROLL_RED").is_ok() {
            assert!(text.contains("row00"), "RED: modal must not scroll (counterfactual must fail)");
        } else {
            assert!(text.contains("row20"), "scrolled modal must show row20:\n{text}");
            assert!(!text.contains("row00"), "row00 must be scrolled out of view:\n{text}");
        }
    }

    /// W5 DG-007: while a modal is open it captures ALL input; background
    /// shortcuts (Ctrl-T here) must not fire.
    #[test]
    fn modal_blocks_background_shortcuts_red_first() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.modal.open("帮助内容");
        let before = app.view.theme;
        handle_key(KeyEvent::new(KeyCode::Char('t'), KeyModifiers::CONTROL), &mut app);
        if std::env::var("F42_MODALBLOCK_RED").is_ok() {
            assert_ne!(
                app.view.theme, before,
                "RED: Ctrl-T must reach the background while a modal is open (counterfactual must fail)"
            );
        } else {
            assert_eq!(
                app.view.theme, before,
                "background Ctrl-T must be blocked by the modal"
            );
        }
        assert!(app.view.modal.visible, "modal must stay open on a background chord");
    }

    /// W5 DG-092: list Enter activates the selected row and closes the list.
    #[test]
    fn modal_list_enter_switches_red_first() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        let ws = Some(app.workspace_root.clone());
        app.view
            .sessions
            .insert("ses_a".to_string(), (None, "A".to_string(), ws.clone()));
        app.view
            .sessions
            .insert("ses_b".to_string(), (None, "B".to_string(), ws));
        app.refresh_sessions();
        assert_eq!(app.view.modal.kind(), ModalKind::List);
        handle_key(KeyEvent::new(KeyCode::Down, KeyModifiers::NONE), &mut app);
        handle_key(KeyEvent::new(KeyCode::Enter, KeyModifiers::NONE), &mut app);
        if std::env::var("F42_LISTENTER_RED").is_ok() {
            assert_eq!(
                app.view.modal.kind(),
                ModalKind::List,
                "RED: Enter must not activate the list row (counterfactual must fail)"
            );
        } else {
            assert_eq!(
                app.view.current_session.as_deref(),
                Some("ses_b"),
                "Enter must switch to the highlighted session"
            );
            assert_eq!(
                app.view.modal.kind(),
                ModalKind::Info,
                "list closes into the switch notice"
            );
        }
    }

    /// W5 DG-002: closing the last modal returns focus to the composer.
    #[test]
    fn modal_close_returns_focus_to_composer() {
        use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.modal.open("帮助内容");
        handle_key(KeyEvent::new(KeyCode::Esc, KeyModifiers::NONE), &mut app);
        assert!(!app.view.modal.visible);
        handle_key(KeyEvent::new(KeyCode::Char('a'), KeyModifiers::NONE), &mut app);
        assert_eq!(app.view.composer.text(), "a", "typing must hit the composer again");
    }

    /// W5 DG-011: confirm renders both choices and the safe default is No.
    #[test]
    fn confirm_modal_renders_safe_choices() {
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.modal.open_confirm("退出 TUI？");
        let text = all(&render(&app.view, 80, 24));
        assert!(text.contains("确认"), "confirm title missing:\n{text}");
        assert!(text.contains("Yes") && text.contains("No"), "choices missing:\n{text}");
        assert_eq!(app.view.modal.choice(), ConfirmChoice::No);
    }

    /// f48 E1: a multi-choice confirm renders all three quit options.
    #[test]
    fn confirm_modal_renders_multi_choice_quit_options() {
        use crate::ui::modal::ConfirmChoice;
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.modal.open_confirm_choices(
            "退出？",
            &[
                ConfirmChoice::QuitCurrent,
                ConfirmChoice::QuitSystem,
                ConfirmChoice::No,
            ],
            ConfirmChoice::No,
        );
        let text = all(&render(&app.view, 100, 24));
        assert!(text.contains("只关当前 TUI"), "quit-current missing:\n{text}");
        assert!(
            text.contains("彻底关 eureka 系统"),
            "quit-system missing:\n{text}"
        );
        assert_eq!(app.view.modal.choice(), ConfirmChoice::No);
    }

    /// f48 E1: `y`/`n` shortcuts must not touch a multi-choice confirm (they
    /// could otherwise select the system-quit option by accident).
    #[test]
    fn yn_shortcuts_do_not_touch_multi_choice_confirm() {
        use crate::ui::modal::ConfirmChoice;
        use crossterm::event::{KeyCode, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.modal.open_confirm_choices(
            "退出？",
            &[
                ConfirmChoice::QuitCurrent,
                ConfirmChoice::QuitSystem,
                ConfirmChoice::No,
            ],
            ConfirmChoice::No,
        );
        handle_key(key(KeyCode::Char('y'), KeyModifiers::NONE), &mut app);
        assert_eq!(app.view.modal.choice(), ConfirmChoice::No);
        handle_key(key(KeyCode::Char('n'), KeyModifiers::NONE), &mut app);
        assert_eq!(app.view.modal.choice(), ConfirmChoice::No);
        assert!(app.view.modal.visible, "y/n must not confirm the dialog");
    }

    // ---- F702 S3-TUI: key routing / sidebar / modal closure (TUI-013..082) ----

    fn key(code: crossterm::event::KeyCode, mods: crossterm::event::KeyModifiers) -> crossterm::event::KeyEvent {
        crossterm::event::KeyEvent::new(code, mods)
    }

    #[test]
    fn sidebar_effective_matrix_auto_min_and_override() {
        let mut view = ViewState::default();
        // Auto: >=100 shows, <100 hides.
        assert!(view.sidebar_effective(100));
        assert!(!view.sidebar_effective(99));
        // Hard minimum: <48 is always hidden, even with a forced-on override.
        view.sidebar_override = Some(true);
        assert!(view.sidebar_effective(60));
        assert!(!view.sidebar_effective(47), "width <48 must hard-hide");
        // Forced-off override hides a wide terminal.
        view.sidebar_override = Some(false);
        assert!(!view.sidebar_effective(120));

        if std::env::var("F42_TUI_LAYOUT_RED").is_ok() {
            view.sidebar_override = None;
            assert!(
                view.sidebar_effective(47),
                "RED: width 47 must show the sidebar (counterfactual must fail)"
            );
        }
    }

    #[test]
    fn ctrl_p_opens_palette_and_esc_closes() {
        use crossterm::event::{KeyCode, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        handle_key(key(KeyCode::Char('p'), KeyModifiers::CONTROL), &mut app);
        assert!(app.view.palette.visible, "Ctrl-P must open the command palette");
        handle_key(key(KeyCode::Esc, KeyModifiers::NONE), &mut app);
        assert!(!app.view.palette.visible, "Esc must close the palette");
    }

    // ---- f48 E1: Ctrl-Q / Ctrl-D / leader-q quit routing -------------------

    fn quit_calls(app: &mut crate::app::App) -> std::sync::Arc<std::sync::atomic::AtomicUsize> {
        use std::sync::atomic::AtomicUsize;
        use std::sync::Arc;
        let calls = Arc::new(AtomicUsize::new(0));
        let c = Arc::clone(&calls);
        app.set_system_quit_handler(Box::new(move || {
            c.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
            Ok(())
        }));
        calls
    }

    fn has_system_quit_option(app: &crate::app::App) -> bool {
        app.view.modal.visible
            && app.view.modal.kind() == ModalKind::Confirm
            && app
                .view
                .modal
                .choices()
                .contains(&ConfirmChoice::QuitSystem)
    }

    #[test]
    fn ctrl_q_root_opens_two_way_confirm() {
        use crate::decision::mode::SurfaceMode;
        use crossterm::event::{KeyCode, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.force_mode_for_test(SurfaceMode::Root);
        let calls = quit_calls(&mut app);
        handle_key(key(KeyCode::Char('q'), KeyModifiers::CONTROL), &mut app);
        assert!(app.running, "root Ctrl-Q must not quit before confirmation");
        assert!(has_system_quit_option(&app), "root must offer the system option");
        assert_eq!(app.view.modal.choice(), ConfirmChoice::No, "safe default");
        assert_eq!(calls.load(std::sync::atomic::Ordering::SeqCst), 0);
    }

    #[test]
    fn ctrl_q_spawned_closes_current_without_system_option() {
        use crate::decision::mode::SurfaceMode;
        use crossterm::event::{KeyCode, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.force_mode_for_test(SurfaceMode::Spawned);
        let calls = quit_calls(&mut app);
        handle_key(key(KeyCode::Char('q'), KeyModifiers::CONTROL), &mut app);
        assert!(!app.running, "spawned Ctrl-Q closes the current TUI");
        assert!(!has_system_quit_option(&app), "spawned must not expose system exit");
        assert_eq!(calls.load(std::sync::atomic::Ordering::SeqCst), 0);
    }

    #[test]
    fn ctrl_d_and_leader_q_spawned_close_current_without_system_option() {
        use crate::decision::mode::SurfaceMode;
        use crossterm::event::{KeyCode, KeyModifiers};

        // Ctrl-D on an empty composer.
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.force_mode_for_test(SurfaceMode::Spawned);
        let calls = quit_calls(&mut app);
        handle_key(key(KeyCode::Char('d'), KeyModifiers::CONTROL), &mut app);
        assert!(!app.running, "spawned Ctrl-D on empty composer closes current");
        assert!(!has_system_quit_option(&app));
        assert_eq!(calls.load(std::sync::atomic::Ordering::SeqCst), 0);

        // Leader q.
        let mut leader = crate::app::App::new("http://127.0.0.1:1".to_string());
        leader.force_mode_for_test(SurfaceMode::Spawned);
        let calls_l = quit_calls(&mut leader);
        handle_key(key(KeyCode::Char('x'), KeyModifiers::CONTROL), &mut leader);
        handle_key(key(KeyCode::Char('q'), KeyModifiers::NONE), &mut leader);
        assert!(!leader.running, "spawned leader-q closes current");
        assert!(!has_system_quit_option(&leader));
        assert_eq!(calls_l.load(std::sync::atomic::Ordering::SeqCst), 0);
    }

    /// FC11 red-first: with `EUREKA_E1_RED=1` the counterfactual
    /// ("spawned Ctrl-Q exposes a system-quit option") is asserted and must fail.
    #[test]
    fn red_first_ctrl_q_spawned_must_not_have_system_option() {
        use crate::decision::mode::SurfaceMode;
        use crossterm::event::{KeyCode, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.force_mode_for_test(SurfaceMode::Spawned);
        let _ = quit_calls(&mut app);
        handle_key(key(KeyCode::Char('q'), KeyModifiers::CONTROL), &mut app);
        if std::env::var("EUREKA_E1_RED").as_deref() == Ok("1") {
            assert!(
                has_system_quit_option(&app),
                "RED counterfactual: spawned Ctrl-Q must expose system quit (must fail)"
            );
        } else {
            assert!(!has_system_quit_option(&app));
        }
    }

    #[test]
    fn leader_escape_disarms_without_action() {
        use crossterm::event::{KeyCode, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        handle_key(key(KeyCode::Char('x'), KeyModifiers::CONTROL), &mut app);
        assert!(app.leader_active());
        handle_key(key(KeyCode::Esc, KeyModifiers::NONE), &mut app);
        assert!(!app.leader_active(), "Esc must disarm the leader prefix");
        assert!(!app.view.modal.visible, "Esc must not open help");
    }

    #[test]
    fn leader_n_returns_home_and_leader_e_r_toast_without_state() {
        use crossterm::event::{KeyCode, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.current_session = Some("ses_x".into());
        app.view.transcript.push_text("x");
        handle_key(key(KeyCode::Char('x'), KeyModifiers::CONTROL), &mut app);
        handle_key(key(KeyCode::Char('n'), KeyModifiers::NONE), &mut app);
        assert!(app.view.current_session.is_none(), "leader n must return Home");
        assert!(app.view.transcript.is_empty());

        // No next_cursor -> silent no-op, no background load. A session must be
        // bound, otherwise `load_more_history` would warn "未选择会话" instead.
        app.view.current_session = Some("ses_x".into());
        handle_key(key(KeyCode::Char('x'), KeyModifiers::CONTROL), &mut app);
        handle_key(key(KeyCode::Char('e'), KeyModifiers::NONE), &mut app);
        assert!(
            app.view.toast.is_none(),
            "leader e with no cursor must not toast: {:?}",
            app.view.toast
        );

        // No prior error -> retry is a silent no-op.
        handle_key(key(KeyCode::Char('x'), KeyModifiers::CONTROL), &mut app);
        handle_key(key(KeyCode::Char('r'), KeyModifiers::NONE), &mut app);
        assert!(
            app.view.toast.is_none(),
            "leader r without error must not toast: {:?}",
            app.view.toast
        );
    }

    #[test]
    fn modal_esc_and_ctrl_c_cancel_without_confirming() {
        use crossterm::event::{KeyCode, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.modal.open_confirm("危险操作？");
        handle_key(key(KeyCode::Esc, KeyModifiers::NONE), &mut app);
        assert!(!app.view.modal.visible, "Esc must cancel the modal");
        app.view.modal.open_confirm("危险操作？");
        handle_key(key(KeyCode::Char('c'), KeyModifiers::CONTROL), &mut app);
        assert!(!app.view.modal.visible, "Ctrl-C must cancel the modal");
    }

    #[test]
    fn modal_y_n_and_space_select_without_confirming() {
        use crossterm::event::{KeyCode, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.modal.open_confirm("退出？");
        handle_key(key(KeyCode::Char('y'), KeyModifiers::NONE), &mut app);
        assert_eq!(app.view.modal.choice(), ConfirmChoice::Yes);
        assert!(app.view.modal.visible, "y only selects, it does not confirm");
        handle_key(key(KeyCode::Char('n'), KeyModifiers::NONE), &mut app);
        assert_eq!(app.view.modal.choice(), ConfirmChoice::No);
        assert!(app.view.modal.visible);

        handle_key(key(KeyCode::Char(' '), KeyModifiers::NONE), &mut app);
        assert_eq!(app.view.modal.choice(), ConfirmChoice::Yes, "Space toggles a confirm");
        assert!(app.view.modal.visible);

        app.view.modal.close_all();
        app.view.modal.open("纯信息");
        handle_key(key(KeyCode::Char(' '), KeyModifiers::NONE), &mut app);
        assert!(!app.view.modal.visible, "Space closes an info popup");
    }

    #[test]
    fn modal_page_keys_move_five_rows_and_clamp_at_top() {
        use crossterm::event::{KeyCode, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.modal.open(&"line\n".repeat(40));
        handle_key(key(KeyCode::PageDown, KeyModifiers::NONE), &mut app);
        assert_eq!(app.view.modal.scroll, 5, "PageDown must scroll 5 rows");
        handle_key(key(KeyCode::PageUp, KeyModifiers::NONE), &mut app);
        assert_eq!(app.view.modal.scroll, 0, "PageUp clamps at the top");
    }

    #[test]
    fn up_recalls_history_when_idle_and_moves_cursor_in_multiline() {
        use crossterm::event::{KeyCode, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        // Seed composer history without sending a prompt.
        for c in "previous".chars() {
            app.view.composer.insert_char(c);
        }
        assert!(app.view.composer.submit().is_some());
        assert!(app.view.composer.is_empty());
        handle_key(key(KeyCode::Up, KeyModifiers::NONE), &mut app);
        assert_eq!(app.view.composer.text(), "previous");

        // Multiline: Up moves the cursor to the previous line, not history.
        let mut multi = crate::app::App::new("http://127.0.0.1:1".to_string());
        for c in "ab".chars() {
            multi.on_char(c);
        }
        multi.on_newline();
        multi.on_char('c');
        let before = multi.view.composer.cursor();
        handle_key(key(KeyCode::Up, KeyModifiers::NONE), &mut multi);
        assert!(
            multi.view.composer.cursor() < before,
            "Up in a multiline buffer must move the cursor up"
        );
    }

    #[test]
    fn decision_keys_are_root_only_and_r_dismisses_pending() {
        use crate::decision::mode::SurfaceMode;
        assert!(decision_keys_registered(SurfaceMode::Root));
        assert!(decision_keys_registered(SurfaceMode::RootGui));
        assert!(!decision_keys_registered(SurfaceMode::Spawned));

        // `r` dismisses a pending root decision without submitting it.
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.force_mode_for_test(SurfaceMode::Root);
        app.view.pending = Some(crate::bridge::event_adapter::PendingDecision {
            source: "kernel_question".to_string(),
            session_id: "ses_x".to_string(),
            request_id: "req_1".to_string(),
            ..Default::default()
        });
        handle_key(key(crossterm::event::KeyCode::Char('r'), crossterm::event::KeyModifiers::NONE), &mut app);
        assert!(app.view.pending.is_none(), "r must dismiss the pending decision");
        assert!(!app.view.modal.visible, "dismiss must not open a decision dialog");
    }

    #[test]
    fn ctrl_up_down_scroll_sidebar_and_clamp() {
        use crossterm::event::{KeyCode, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        app.view.sidebar_offset = 1;
        handle_key(key(KeyCode::Up, KeyModifiers::CONTROL), &mut app);
        assert_eq!(app.view.sidebar_offset, 0, "Ctrl-Up scrolls one row up");
        handle_key(key(KeyCode::Up, KeyModifiers::CONTROL), &mut app);
        assert_eq!(app.view.sidebar_offset, 0, "scroll clamps at zero");
        handle_key(key(KeyCode::Down, KeyModifiers::CONTROL), &mut app);
        assert_eq!(app.view.sidebar_offset, 1, "Ctrl-Down scrolls one row down");
    }

    #[test]
    fn leader_s_t_p_q_and_question_route_correctly() {
        use crossterm::event::{KeyCode, KeyModifiers};

        // leader s -> refresh + list (offline keeps the local index and opens List)
        let mut a = crate::app::App::new("http://127.0.0.1:1".to_string());
        a.view
            .sessions
            .insert("ses_a".to_string(), (None, "A".to_string(), Some(a.workspace_root.clone())));
        handle_key(key(KeyCode::Char('x'), KeyModifiers::CONTROL), &mut a);
        handle_key(key(KeyCode::Char('s'), KeyModifiers::NONE), &mut a);
        assert!(a.view.modal.visible, "leader s must open the session list");
        assert_eq!(a.view.modal.kind(), ModalKind::List);

        // leader ? -> help
        let mut h = crate::app::App::new("http://127.0.0.1:1".to_string());
        handle_key(key(KeyCode::Char('x'), KeyModifiers::CONTROL), &mut h);
        handle_key(key(KeyCode::Char('?'), KeyModifiers::NONE), &mut h);
        assert!(h.view.modal.visible, "leader ? must open help");

        // leader t -> theme cycle
        let mut t = crate::app::App::new("http://127.0.0.1:1".to_string());
        let before = t.view.theme;
        handle_key(key(KeyCode::Char('x'), KeyModifiers::CONTROL), &mut t);
        handle_key(key(KeyCode::Char('t'), KeyModifiers::NONE), &mut t);
        assert_ne!(t.view.theme, before, "leader t must cycle the theme");

        // leader p -> palette
        let mut p = crate::app::App::new("http://127.0.0.1:1".to_string());
        handle_key(key(KeyCode::Char('x'), KeyModifiers::CONTROL), &mut p);
        handle_key(key(KeyCode::Char('p'), KeyModifiers::NONE), &mut p);
        assert!(p.view.palette.visible, "leader p must open the palette");

        // leader q -> quit
        let mut q = crate::app::App::new("http://127.0.0.1:1".to_string());
        handle_key(key(KeyCode::Char('x'), KeyModifiers::CONTROL), &mut q);
        handle_key(key(KeyCode::Char('q'), KeyModifiers::NONE), &mut q);
        assert!(!q.running, "leader q must quit");
    }

    #[test]
    fn subagent_nav_moves_to_parent_and_siblings() {
        use crossterm::event::{KeyCode, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        let ws = Some(app.workspace_root.clone());
        app.view
            .sessions
            .insert("p".into(), (None, "P".into(), ws.clone()));
        app.view
            .sessions
            .insert("c1".into(), (Some("p".into()), "C1".into(), ws.clone()));
        app.view
            .sessions
            .insert("c2".into(), (Some("p".into()), "C2".into(), ws));
        app.view.current_session = Some("c1".into());
        let ctrl_alt = KeyModifiers::CONTROL | KeyModifiers::ALT;

        handle_key(key(KeyCode::Char('u'), ctrl_alt), &mut app);
        assert_eq!(app.view.current_session.as_deref(), Some("p"), "Ctrl+Alt+U -> parent");

        // switch_session opens a notice modal; clear it so the next chord lands.
        app.view.modal.close_all();
        app.view.current_session = Some("c1".into());
        handle_key(key(KeyCode::Char('p'), ctrl_alt), &mut app);
        assert_eq!(app.view.current_session.as_deref(), Some("c2"), "Ctrl+Alt+P -> next sibling");

        app.view.modal.close_all();
        app.view.current_session = Some("c1".into());
        handle_key(key(KeyCode::Char('o'), ctrl_alt), &mut app);
        assert_eq!(
            app.view.current_session.as_deref(),
            Some("c2"),
            "Ctrl+Alt+O wraps to the previous sibling"
        );
    }

    #[test]
    fn up_down_fall_through_to_transcript_scroll_with_text() {
        use crossterm::event::{KeyCode, KeyModifiers};
        let mut app = crate::app::App::new("http://127.0.0.1:1".to_string());
        for i in 0..40 {
            app.view.transcript.push_text(&format!("L{i}"));
        }
        app.view.scroll.jump_bottom();
        app.on_char('a'); // cursor > 0, single line, empty history
        handle_key(key(KeyCode::Up, KeyModifiers::NONE), &mut app);
        assert!(
            !app.view.scroll.follow,
            "Up with a non-empty single-line composer must scroll the transcript"
        );
        let before = app.view.scroll.offset;
        handle_key(key(KeyCode::Down, KeyModifiers::NONE), &mut app);
        assert!(
            app.view.scroll.offset >= before,
            "Down must scroll the transcript downward"
        );
    }

    // ---- f45 P13: composer agent badge ----

    #[test]
    fn composer_badge_unbound_is_absent() {
        let view = ViewState::default();
        assert!(view.agent_label.is_none());
        let text = all(&render(&view, 80, 24));
        assert!(
            !text.contains("agent "),
            "unbound session must not draw an agent badge:\n{text}"
        );
        assert!(composer_badge(&view, 40).is_none());
    }

    #[test]
    fn composer_badge_bound_renders_on_first_row() {
        let mut view = ViewState::default();
        view.agent_label = Some("my-agent".to_string());
        let text = all(&render(&view, 80, 24));
        assert!(
            text.contains("agent my-agent"),
            "bound session must draw the badge:\n{text}"
        );
    }

    #[test]
    fn composer_badge_long_id_is_clipped_to_width() {
        let mut view = ViewState::default();
        view.agent_label = Some("x".repeat(200));
        let max = 40usize;
        let badge = composer_badge(&view, max).expect("badge must still render");
        assert!(
            crate::ui::cjk::display_width(&badge) <= max,
            "badge {badge:?} exceeds {max} cols"
        );
        assert!(badge.starts_with("agent "), "badge keeps its prefix: {badge:?}");
        // Nothing renderable at all when there is no room.
        assert!(composer_badge(&view, 0).is_none());
    }

    #[test]
    fn composer_badge_shows_variant_model_then_drops_them() {
        let mut view = ViewState::default();
        view.agent_label = Some("my-agent".to_string());
        view.agent_variant = Some("fast".to_string());
        view.agent_model = Some("m1".to_string());
        // Wide: variant + model + id all survive.
        let full = composer_badge(&view, 80).expect("badge");
        assert!(full.contains("variant fast"), "{full:?}");
        assert!(full.contains("model m1"), "{full:?}");
        assert!(full.contains("agent my-agent"), "{full:?}");
        // Narrow: variant (then model) drop, id stays.
        let narrow = composer_badge(&view, 16).expect("badge");
        assert!(!narrow.contains("variant"), "{narrow:?}");
        assert!(narrow.contains("agent my-agent"), "{narrow:?}");
    }

    #[test]
    fn fit_badge_drops_variant_then_model_before_id() {
        let parts = vec![
            "variant fast".to_string(),
            "model m1".to_string(),
            "agent id".to_string(),
        ];
        // Wide enough: all three survive.
        let full = fit_badge(&parts, 100).unwrap();
        assert!(full.contains("variant fast") && full.contains("model m1") && full.contains("agent id"));
        // Mid width: variant drops first, model + id remain.
        let mid = fit_badge(&parts, 24).unwrap();
        assert!(!mid.contains("variant"), "variant drops first: {mid:?}");
        assert!(mid.contains("model m1"));
        assert!(mid.contains("agent id"));
        // Narrow: model drops next, id is kept as long as possible.
        let narrow = fit_badge(&parts, 10).unwrap();
        assert!(!narrow.contains("variant") && !narrow.contains("model"));
        assert!(narrow.contains("agent id"));
    }

    #[test]
    fn short_id_truncation_is_grapheme_safe() {
        let fam = "👨\u{200D}👩\u{200D}👧\u{200D}👦";
        let id = fam.repeat(13);
        let out = short_id(&id);
        assert!(out.starts_with("..."));
        let tail: Vec<&str> = out[3..].graphemes(true).collect();
        assert_eq!(tail.len(), 8);
        assert!(tail.iter().all(|g| *g == fam), "split cluster: {out:?}");
    }

    #[test]
    fn transcript_inner_width_matches_plan_bands_geometry() {
        for w in [40u16, 47, 48, 80, 99, 100, 120, 160] {
            let view = ViewState::default();
            let area = Rect {
                x: 0,
                y: 0,
                width: w,
                height: 30,
            };
            let bands = plan_bands(area, &view).expect("size is supported");
            let inner = Block::bordered().inner(bands.transcript);
            assert_eq!(
                view.transcript_inner_width(w),
                inner.width as usize,
                "width {w}"
            );
        }
    }

    #[test]
    fn clip_never_splits_grapheme_clusters_red_first() {
        let fam = "👨\u{200D}👩\u{200D}👧\u{200D}👦";
        assert_eq!(clip(&format!("{fam}abc"), 3), format!("{fam}."));
        assert_eq!(clip("\u{26A0}\u{FE0F}\u{26A0}\u{FE0F}x", 3), "\u{26A0}\u{FE0F}.");
        assert_eq!(clip("🇨🇳x", 2), ".");
        assert_eq!(clip("🇨🇳xy", 3), "🇨🇳.");
    }

    #[test]
    fn resize_render_keeps_graphemes_intact_red_first() {
        let fam = "👨\u{200D}👩\u{200D}👧\u{200D}👦";
        let mut view = ViewState::default();
        view.current_session = Some("ses_1".into());
        view.transcript.push_text(&fam.repeat(12));
        for (w, h) in [(40u16, 12u16), (60, 20), (80, 24), (120, 30)] {
            let term = render(&view, w, h);
            let text = all(&term);
            assert_eq!(
                text.matches(fam).count(),
                12,
                "width {w}: every family emoji must stay intact:\n{text}"
            );
            for y in 0..h {
                let line = row(&term, y);
                let fam_count = line.matches(fam).count();
                for base in ["👨", "👩", "👧", "👦"] {
                    assert_eq!(
                        line.matches(base).count(),
                        fam_count,
                        "width {w} row {y} split a ZWJ cluster: {line:?}"
                    );
                }
            }
        }
    }

    #[test]
    fn halfwidth_kana_at_width3_keeps_trailing_x_red_first() {
        let mut t = crate::ui::transcript::Transcript::default();
        t.push_text("\u{FF76}\u{FF9E}X");
        let rows = t.styled_tail(&Theme::Light, 3, 2);
        let mut terminal = Terminal::new(TestBackend::new(3, 2)).unwrap();
        terminal
            .draw(|f| f.render_widget(ratatui::widgets::Paragraph::new(rows), f.area()))
            .unwrap();
        let text = all(&terminal);
        assert!(
            text.contains("ガ") && text.contains('X'),
            "width-3 viewport dropped X: {text:?}"
        );
        assert!(!text.contains('\u{FF9E}'));
    }

    #[test]
    fn render_ui_normalizes_visible_text_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_1".into());
        let long = format!("{}\u{FF76}\u{FF9E}Q", "a".repeat(35));
        view.transcript.push_text(&long);
        view.transcript.push_text(
            "好的 \u{270C}\u{FE0F}\u{1F3FD} \u{231A}\u{FE0E} \u{FF8A}\u{FF9F}X",
        );
        view.composer.set_text("ｶﾞ");
        let terminal = render(&view, 40, 12);
        let text = all(&terminal);
        assert!(
            text.contains("ガQ"),
            "normalized kana missing or trailing Q dropped:\n{text}"
        );
        assert!(
            text.contains("好的 ✌\u{1F3FD} ⌚ パX"),
            "mixed normalized sentence missing:\n{text}"
        );
        assert!(text.contains("> ガ"), "composer not normalized:\n{text}");
        assert!(!text.contains('\u{FF9E}') && !text.contains('\u{FF9F}'));
    }

    #[test]
    fn sidebar_cluster_label_normalizes_visible_red_first() {
        let mut view = ViewState::default();
        view.current_session = Some("ses_1".into());
        view.transcript.push_text("hi");
        view.cluster.push_node("id", "\u{FF76}\u{FF9E}X", 0);
        let text = all(&render(&view, 120, 30));
        assert!(text.contains("ガX"), "sidebar label not normalized:\n{text}");
        assert!(!text.contains('\u{FF9E}'));
    }

    #[test]
    fn layout_visible_helpers_normalize_visible_red_first() {
        assert_eq!(clip("\u{FF76}\u{FF9E}X", 10), "ガX");
        assert_eq!(clip("\u{270C}\u{FE0F}\u{1F3FD}Z", 10), "✌\u{1F3FD}Z");
        assert_eq!(clip("\u{231A}\u{FE0E}A", 10), "⌚A");

        let mut view = ViewState::default();
        view.title = "\u{FF76}\u{FF9E}标题".to_string();
        view.gov_mode = Some("\u{FF76}\u{FF9E}".to_string());
        view.error_banner = Some("\u{270C}\u{FE0F}\u{1F3FD}\u{231A}\u{FE0E}".to_string());
        view.search.active = true;
        view.search.query = "\u{FF8A}\u{FF9F}".to_string();
        view.search.matches.clear();

        let title = transcript_title(&view);
        assert!(title.contains("ガ标题") && !title.contains('\u{FF76}'));
        let hint = hint_text(&view);
        assert!(hint.contains("パ") && !hint.contains('\u{FF8A}'));
        let status = crate::ui::transcript::line_text(&status_line(&view, Some(80)));
        assert!(status.contains("档位 ガ"), "status not normalized: {status}");
        assert!(
            status.contains("✌\u{1F3FD}⌚"),
            "status skin/VS15 not normalized: {status}"
        );
        assert!(
            !status.contains('\u{FF9E}') && !status.contains('\u{FE0E}'),
            "status leaked raw glyph: {status}"
        );

        view.modal.open("\u{FF76}\u{FF9E}X \u{270C}\u{FE0F}\u{1F3FD}");
        let text = all(&render(&view, 80, 24));
        assert!(text.contains("ガX"), "info modal not normalized:\n{text}");
        assert!(
            text.contains("✌\u{1F3FD}"),
            "info modal skin not normalized:\n{text}"
        );
        assert!(
            !text.contains('\u{FF9E}') && !text.contains('\u{FE0E}'),
            "info modal leaked raw glyph:\n{text}"
        );
    }

    #[test]
    fn composer_cursor_uses_normalized_width_red_first() {
        let mut view = ViewState::default();
        view.composer.set_text("\u{FF76}\u{FF9E}");
        let area = Rect {
            x: 0,
            y: 0,
            width: 20,
            height: 1,
        };
        assert_eq!(composer_cursor(&view, area, 0), Some((4, 0)));
    }
}
