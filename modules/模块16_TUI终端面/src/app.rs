use std::path::PathBuf;
use std::sync::mpsc::{self, Receiver, TryRecvError};
use std::time::{Duration, Instant};

use crate::bridge;
use crate::bridge::client::{AgentInfo, BindAgentError, HistoryError, HistoryPage, SessionInfo};
use crate::decision;
use crate::surface;
use crate::ui;
use crate::ui::modal::{ConfirmChoice, ListEntry};

// `@` file completion lives in its own directory (`src/completion/`). It is
// declared here (rather than in `main.rs`) so the boundary stays a single
// `#[path]` seam: extracting it into a module/crate later only moves this line.
#[path = "completion/mod.rs"]
pub mod completion;

pub const DEFAULT_BRIDGE_URL: &str = "http://127.0.0.1:8770";

/// Retired informational toasts no longer occupy the footer hint row: the hint
/// row must always reflect live state (idle / busy / pending / leader / palette).
/// When `EUREKA_TUI_INFO_LOG` names a path the message is appended there for
/// diagnostics; otherwise it is silently dropped. Errors/warnings still use
/// `view.toast`.
fn log_info(msg: &str) {
    let Some(path) = std::env::var_os("EUREKA_TUI_INFO_LOG") else {
        return;
    };
    use std::io::Write;
    if let Ok(mut f) = std::fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(path)
    {
        let _ = writeln!(f, "{msg}");
    }
}

/// A destructive action that is staged behind a confirm dialog. Nothing is
/// performed until the user explicitly picks the matching option (safe default
/// for every destructive dialog is `No`).
#[derive(Debug, Clone, PartialEq, Eq)]
enum ConfirmAction {
    /// f48 E1: close only the current TUI.
    QuitCurrent,
    /// f48 E1: ask the owning Electron to quit the whole eureka system.
    QuitSystem,
    Retarget(String),
}

/// Which history page a background load is fetching.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum HistoryLoadMode {
    /// First page — used on session switch / startup restore.
    Initial,
    /// Follow-up page via the previous page's `next_cursor`.
    More,
}

/// Which catalogue/list the open modal list represents. Needed because the list
/// modal carries only `ListEntry { id, label }`; accepting a row must know
/// whether to switch session or merely remember a trial-static selection.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
enum ListMode {
    #[default]
    Sessions,
    Models,
    /// Live category from `GET /api/agent`; accepting a row binds the session.
    Agents,
    /// Trial-static fallback (fetch failed); accepting a row only remembers it.
    AgentsStatic,
}

/// A background history fetch. The worker owns its own REST call so the UI
/// thread never blocks on the network; the result is delivered over `rx` and
/// drained from `App::tick`.
struct HistoryLoad {
    session_id: String,
    mode: HistoryLoadMode,
    rx: Receiver<Result<HistoryPage, HistoryError>>,
}

/// Per-session history bookkeeping (cursor / last error / in-flight load).
#[derive(Default)]
struct HistoryState {
    load: Option<HistoryLoad>,
    next_cursor: Option<String>,
    last_error: Option<String>,
    last_mode: Option<HistoryLoadMode>,
}

/// Outcome of a background prompt send (`create_session` + `post_prompt`),
/// delivered to the UI thread over a channel. The REST calls used to run on the
/// UI thread and block rendering/input; they now run in a worker and the result
/// is folded in by `App::poll_send_prompt`.
enum SendOutcome {
    /// The prompt was accepted (session created lazily when needed). `agent` is
    /// the envelope actually used so the local binding mirrors the kernel.
    Ok { session_id: String, agent: String },
    /// Lazy session creation failed — no prompt was posted.
    CreateFailed(String),
    /// The session resolved but `post_prompt` failed.
    PostFailed {
        session_id: String,
        agent: String,
        error: String,
    },
}

/// A background prompt send in flight (one at a time; the old synchronous path
/// could never overlap two sends). The worker owns its own REST client. `epoch`
/// stamps the send so a result delivered after the human switched / created a
/// session is discarded instead of resurrecting the stale one.
struct SendInflight {
    rx: Receiver<SendOutcome>,
    epoch: u64,
    /// Workspace root captured when the send was launched; a result whose
    /// creation workspace no longer matches the active root is discarded and
    /// any local index entry uses this creation workspace, never the current.
    workspace_root: String,
}

/// A background session fork in flight (at most one). The worker owns its own
/// REST client and returns the child session id over `rx`. `epoch` stamps the
/// fork so a result delivered after the human switched / created a session is
/// discarded instead of navigating away to a stale child.
struct ForkInflight {
    rx: Receiver<Result<String, String>>,
    epoch: u64,
}

/// Persistent human-initiated compaction view. Mirrors the bridge operation
/// state so the status bar keeps showing it across toasts (compacting / success
/// with seq / failed-retry / cancelled-retry / only-summary).
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub enum CompactUi {
    /// No compaction has been tracked for the current session.
    #[default]
    Idle,
    /// An operation is running.
    Compacting {
        operation_id: Option<String>,
        phase: Option<String>,
        upto_seq: Option<u64>,
        can_cancel: bool,
    },
    /// The last operation succeeded.
    Succeeded {
        upto_seq: Option<u64>,
        summary: Option<String>,
    },
    /// The last operation failed; `/compact` retries.
    Failed { error: String },
    /// The operation was cancelled; `/compact` retries.
    Cancelled,
    /// Only a summary exists; nothing to compress until new content arrives.
    OnlySummary,
}

impl CompactUi {
    /// Persistent status-bar label for the current compaction state.
    fn status_label(&self) -> Option<String> {
        match self {
            CompactUi::Idle => None,
            CompactUi::Compacting {
                phase, upto_seq, ..
            } => Some(match (phase, upto_seq) {
                (Some(p), Some(s)) => format!("压缩中 {p} → seq {s}"),
                (Some(p), None) => format!("压缩中 {p}"),
                (None, Some(s)) => format!("压缩中 seq {s}"),
                (None, None) => "压缩中".to_string(),
            }),
            CompactUi::Succeeded { upto_seq, .. } => Some(match upto_seq {
                Some(s) => format!("已压缩至 seq {s}"),
                None => "已压缩".to_string(),
            }),
            CompactUi::Failed { .. } => Some("压缩失败（/compact 重试）".to_string()),
            CompactUi::Cancelled => Some("压缩已终止（/compact 重试）".to_string()),
            CompactUi::OnlySummary => Some("只有一份摘要，暂无可压缩内容".to_string()),
        }
    }
}

/// Build a `Compacting` view from an optional operation. `default_can_cancel`
/// covers the optimistic pre-operation window (the bridge confirms via GET).
fn compacting_from(
    op: Option<bridge::client::CompactionOperation>,
    default_can_cancel: bool,
) -> CompactUi {
    match op {
        Some(o) => CompactUi::Compacting {
            operation_id: if o.operation_id.trim().is_empty() {
                None
            } else {
                Some(o.operation_id)
            },
            phase: o.phase,
            upto_seq: o.upto_seq,
            can_cancel: o.can_cancel,
        },
        None => CompactUi::Compacting {
            operation_id: None,
            phase: None,
            upto_seq: None,
            can_cancel: default_can_cancel,
        },
    }
}

/// A background startup session-list hydration (bridge proxy). Non-blocking:
/// the worker fetches, the UI thread merges the rows on the next tick. A failure
/// is silent — the SSE index is kept.
/// One hydration result: rows plus whether they came from the workspace
/// directory catalog (`true`) or the legacy bridge `/api/session` fallback
/// (`false`).
struct HydrateRows {
    rows: Vec<SessionInfo>,
    catalog: bool,
}

struct SessionHydrate {
    rx: Receiver<Result<HydrateRows, String>>,
    /// Workspace root the worker fetched for; a result whose workspace no
    /// longer matches the app's active root is discarded.
    workspace_root: String,
}

/// TUI-side glue for `@` file completion.
///
/// The heavy lifting (scan / scoring / ranking) lives in [`completion`]; this
/// only remembers the last query result so acceptance survives the palette
/// being closed by the Enter keystroke (the layout closes the palette before
/// calling `submit_current_line`).
struct FileComplete {
    enabled: bool,
    handle: Option<completion::FileIndex>,
    /// Root the current index was spawned for (test seam / switch audit).
    root: Option<PathBuf>,
    active: bool,
    candidates: Vec<completion::Candidate>,
    selected: usize,
}

impl FileComplete {
    fn new(enabled: bool) -> Self {
        FileComplete {
            enabled,
            handle: None,
            root: None,
            active: false,
            candidates: Vec::new(),
            selected: 0,
        }
    }

    fn reset(&mut self) {
        self.active = false;
        self.candidates.clear();
        self.selected = 0;
    }
}

pub struct App {
    pub bridge_url: String,
    pub client: bridge::client::BridgeClient,
    pub view: ui::layout::ViewState,
    pub surface: surface::protocol::SurfaceContext,
    pub mode: decision::mode::SurfaceMode,
    pub running: bool,
    pub session_id: Option<String>,
    /// Active workspace root (env `EUREKA_TUI_WORKSPACE_ROOT` -> cwd fallback;
    /// switchable via `/workspace <abs path>`). Not persisted across restarts.
    pub workspace_root: String,
    pending_confirm: Option<ConfirmAction>,
    /// f48 E1: injectable system-quit handler (E2 control client by default).
    /// Tests inject a spy so no real endpoint/network is touched; production
    /// resolves env + descriptor and POSTs `/control/system-quit`.
    system_quit_handler: Option<Box<dyn Fn() -> Result<(), String>>>,
    history: HistoryState,
    /// Which list the open modal represents (sessions / models / agents).
    list_mode: ListMode,
    /// Trial-static model selection, remembered only inside the UI (never a live
    /// switch — no bridge call is made).
    selected_model: Option<String>,
    /// W4b: explicit unified reasoning level for the next prompt turn. `None`
    /// keeps legacy behavior (no `variant` field); `Some("auto")` sends the
    /// literal `"auto"` (short-circuit, not provider default).
    selected_variant: Option<String>,
    /// W4d: legal `/think` levels from the provider catalog. Defaults to
    /// auto-only so an unreachable/empty catalog can never permit a static
    /// fallback list.
    think_levels: Vec<String>,
    /// One-shot background provider-catalog fetch (W4d).
    think_catalog_rx: Option<Receiver<Vec<String>>>,
    /// Model/provider key the last catalog fetch targeted (refresh on change).
    think_catalog_key: Option<String>,
    think_catalog_requested: bool,
    /// Trial-static agent selection (same trial-static caveat as the model).
    selected_agent: Option<String>,
    /// Per-session custom-agent binding (`session_id -> agent id`). A missing
    /// entry (or the literal `eureka`) means unbound. Mirrors the bridge's
    /// authoritative bind (`BridgeClient::bind_agent`).
    session_bindings: std::collections::BTreeMap<String, String>,
    /// Metadata for known custom agents (from `GET /api/agent`), keyed by id.
    /// Drives the badge's optional model / variant segments.
    agent_infos: std::collections::BTreeMap<String, AgentInfo>,
    /// Staged agent for a not-yet-created session. When the next prompt lazily
    /// creates a session, its create/prompt bodies carry this agent. `/new`
    /// clears it (J4: a fresh session defaults to `eureka`).
    pending_agent: Option<String>,
    /// Bumped on session switch / new. A send result carrying a stale epoch is
    /// discarded so an in-flight turn cannot resurrect a navigated-away session.
    session_epoch: u64,
    /// Test seam for the session-bind transport (avoids a live bridge in unit
    /// tests). `None` in production; the real POST is used then.
    #[cfg(test)]
    bind_result_override: Option<Result<(), BindAgentError>>,
    /// `@` file completion state + background file index.
    file_complete: FileComplete,
    /// One-shot: was the governance tier loaded from the bridge at startup?
    gov_mode_loaded: bool,
    /// Background prompt send in flight (at most one).
    send: Option<SendInflight>,
    /// Background session fork in flight (at most one).
    fork: Option<ForkInflight>,
    /// Persistent human compaction state (drives the status bar).
    compact_ui: CompactUi,
    /// A summarize POST (start / retry) in flight.
    compact_start: Option<Receiver<Result<bridge::client::SummarizeOutcome, String>>>,
    /// A compaction `GET` poll in flight.
    compact_poll: Option<Receiver<Result<bridge::client::CompactionStatus, String>>>,
    /// A cancel POST in flight.
    compact_cancel: Option<Receiver<Result<(), String>>>,
    /// When the last compaction `GET` poll was fired (throttles to ~1s).
    compact_last_poll: Option<Instant>,
    /// Epoch guard so a compaction result after a session switch is discarded.
    compact_epoch: u64,
    /// Background startup session-list hydration (at most one).
    sessions_hydrate: Option<SessionHydrate>,
    /// Provider model context limits (`GET /api/providers/limits`), ref → context.
    /// Empty until fetched / on any failure (degrade to input-only, never fake).
    provider_limits: std::collections::BTreeMap<String, u64>,
    /// One-shot background limits fetch (at most one in flight).
    limits_rx: Option<Receiver<std::collections::BTreeMap<String, u64>>>,
    /// Whether a limits fetch was already requested (avoid re-spawning per tick).
    limits_requested: bool,
}

impl App {
    pub fn new(bridge_url: String) -> Self {
        let mode = decision::mode::SurfaceMode::detect();
        let client = bridge::client::BridgeClient::new(&bridge_url);
        let cwd = std::env::current_dir()
            .ok()
            .map(|p| p.to_string_lossy().to_string());
        let workspace_root = crate::workspace::resolve_initial_workspace(
            std::env::var(crate::workspace::WORKSPACE_ROOT_ENV)
                .ok()
                .as_deref(),
            cwd.as_deref(),
        );
        let mut view = ui::layout::ViewState::default();
        view.mode_label = mode_label_for(mode);
        view.cwd = crate::workspace::workspace_basename(&workspace_root);
        view.workspace_root = workspace_root.clone();
        view.branch = read_branch();
        let surface = surface::protocol::SurfaceContext::default();
        App {
            bridge_url,
            client,
            view,
            surface,
            mode,
            running: true,
            session_id: None,
            workspace_root,
            pending_confirm: None,
            system_quit_handler: None,
            history: HistoryState::default(),
            list_mode: ListMode::Sessions,
            selected_model: None,
            selected_variant: None,
            think_levels: vec!["auto".to_string()],
            think_catalog_rx: None,
            think_catalog_key: None,
            think_catalog_requested: false,
            selected_agent: None,
            session_bindings: std::collections::BTreeMap::new(),
            agent_infos: std::collections::BTreeMap::new(),
            pending_agent: None,
            session_epoch: 0,
            #[cfg(test)]
            bind_result_override: None,
            file_complete: FileComplete::new(completion::enabled_from_env()),
            gov_mode_loaded: false,
            send: None,
            fork: None,
            compact_ui: CompactUi::Idle,
            compact_start: None,
            compact_poll: None,
            compact_cancel: None,
            compact_last_poll: None,
            compact_epoch: 0,
            sessions_hydrate: None,
            provider_limits: std::collections::BTreeMap::new(),
            limits_rx: None,
            limits_requested: false,
        }
    }

    pub fn tick(&mut self) {
        bridge::event_adapter::drain(&mut self.client, &mut self.view);
        self.poll_history();
        self.poll_send_prompt();
        self.poll_fork_session();
        self.poll_compact_session();
        self.poll_hydrate_sessions();
        self.poll_limits();
        self.poll_file_index();
        ui::scroll::tick(&mut self.view);
        let _ = surface::server::maybe_start(&mut self.surface);

        // Surface backport: answer `surface.observe` with a `surface.state` frame
        // and record any rejected (forbidden/unknown) inbound frames.
        let (frames, rejects) = surface::server::poll(&self.surface);
        for f in frames {
            if f.msg_type == "surface.observe" {
                let payload = serde_json::json!({
                    "attached": true,
                    "cluster": self.view.cluster.nodes.len(),
                    "mode": if self.mode.is_root() { "root" } else { "spawned" },
                    "surface_mode": self.mode.as_surface_mode(),
                    "origin": self.mode.origin(),
                });
                let _ = surface::server::push(&self.surface, "surface.state", payload);
            }
        }
        if !rejects.is_empty() {
            self.record_surface_rejects(&rejects);
        }

        // Feedback / lifecycle bookkeeping.
        self.view.connected = self.client.connected;
        // One-shot provider-limit fetch once the bridge is reachable; a failure
        // leaves the map empty (the status line degrades to input-only).
        if self.client.connected {
            self.ensure_limits_loaded();
            // W4d: provider catalog gates the legal `/think` levels. Unreachable
            // / empty degrades to auto-only (never the static six).
            self.ensure_think_catalog_loaded();
        }
        self.poll_think_catalog();
        // Keep the denominator aligned with the current session's model ref.
        if self.view.context_input.is_some() {
            self.refresh_context_limit();
        }
        // Keep the composer badge aligned with the active session's binding.
        self.sync_agent_badge();
        self.expire_timers(Instant::now());

        // One-shot startup: load the current governance tier once the SSE stream
        // is connected (non-fatal; the status badge simply stays absent on error).
        if !self.gov_mode_loaded && self.client.connected {
            self.gov_mode_loaded = true;
            self.refresh_gov_mode(true);
        }
        // A background history fetch used to pin an info toast here; that was
        // removed so the footer hint row always reflects live state. The load
        // progress is intentionally silent (see `log_info`).
        let nodes = self.view.cluster.len();
        if nodes == 0 {
            self.view.sidebar_offset = 0;
        } else if self.view.sidebar_offset >= nodes {
            self.view.sidebar_offset = nodes - 1;
        }

        // A spawned surface never carries an actionable decision (defence in
        // depth: don't even keep a pending slot populated off a root surface).
        if !self.mode.is_root() {
            self.view.pending = None;
        }
    }

    /// Time-based feedback bookkeeping, split out so the Ctrl+X persistence
    /// invariant is unit-testable without the network loop.
    ///
    /// W7M-B: `leader_armed` is deliberately NOT expired here — the which-key
    /// panel closes only on Esc / a leader key / Ctrl+X again.
    fn expire_timers(&mut self, now: Instant) {
        if let Some((_, born)) = &self.view.toast {
            if now.duration_since(*born) > Duration::from_secs(5) {
                self.view.toast = None;
            }
        }
        if let Some(t) = self.view.exit_armed {
            if now.duration_since(t) > Duration::from_secs(2) {
                self.view.exit_armed = None;
            }
        }
        if let Some(t) = self.view.interrupt_armed {
            if !self.view.busy || now.duration_since(t) > Duration::from_secs(2) {
                self.view.interrupt_armed = None;
            }
        }

        // W7M-A fallback: a busy turn with no accepted frame for the stall
        // window is shown as "无可见更新" (C4 wording; never "无响应") instead of
        // an endless spinner. C4: a live tool-generation `phase` is real progress
        // — the stall flag must NOT fire while a phase is present.
        self.view.stalled = self.view.busy
            && self.view.phase.is_none()
            && self
                .view
                .last_event_at
                .map(|t| now.duration_since(t) > Duration::from_secs(30))
                .unwrap_or(false);
    }

    /// Start the background file index for the current working directory.
    ///
    /// Called once from `run()` so the index is warm before the first `@`.
    /// Opt-out via `EUREKA_TUI_AT_COMPLETE=0`. Idempotent.
    pub fn prewarm_file_index(&mut self) {
        self.prewarm_file_index_in(None);
    }

    /// Like [`prewarm_file_index`] but overrides the scan root (tests / callers).
    pub fn prewarm_file_index_in(&mut self, root: Option<PathBuf>) {
        if !self.file_complete.enabled || self.file_complete.handle.is_some() {
            return;
        }
        let root = root.unwrap_or_else(|| {
            let ws = self.workspace_root.trim();
            if ws.is_empty() {
                std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."))
            } else {
                PathBuf::from(ws)
            }
        });
        self.file_complete.root = Some(root.clone());
        self.file_complete.handle = Some(completion::FileIndex::spawn(root));
    }

    /// Fold background index lifecycle events (non-blocking).
    fn poll_file_index(&mut self) {
        let Some(handle) = self.file_complete.handle.as_ref() else {
            return;
        };
        for ev in handle.poll_events() {
            if let completion::IndexEvent::Ready { files, truncated } = ev {
                let msg = if truncated {
                    format!("文件索引就绪（{files} 项，已截断）")
                } else {
                    format!("文件索引就绪（{files} 项）")
                };
                // Startup-class info: silent, never a footer toast.
                log_info(&msg);
            }
        }
    }

    pub fn quit(&mut self) {
        self.running = false;
    }

    /// Root-only decision capability gate.
    pub fn can_decide(&self) -> bool {
        self.mode.is_root()
    }

    /// One-time startup marker making the surface mode explicit (T1). The mode is
    /// already shown in the status line (`mode_label`), so this no longer emits a
    /// toast — a startup-class info must not occupy the footer hint row.
    pub fn push_banner(&mut self) {
        let marker = mode_label_for(self.mode);
        log_info(&marker);
    }

    /// T2: produce the existing GUI deep-link payload for a file path and open
    /// it via the OS protocol handler (fire-and-forget). No decision, no
    /// backport. `EUREKA_REVEAL_OPEN=0` suppresses the OS open (capture only).
    pub fn reveal_path(&mut self, path: &str) {
        match ui::deep_link::build_reveal_url(path, None, None, "chat_ref") {
            Ok(url) => {
                self.view.transcript.push_text(&format!("[reveal] {url}"));
                let suppress =
                    std::env::var("EUREKA_REVEAL_OPEN").ok().as_deref() == Some("0");
                if let Some(cmd) = ui::deep_link::open_command_for(&url, suppress) {
                    if let Err(e) = ui::deep_link::spawn_open(&cmd) {
                        self.view
                            .transcript
                            .push_text(&format!("[reveal open error] {e}"));
                    }
                }
            }
            Err(e) => self.view.modal.open(&format!("reveal 失败: {e}")),
        }
    }

    /// Reveal target from `EUREKA_REVEAL_PATH` (the selected session has no file
    /// path of its own in Phase 1); explicit hint when no target is configured.
    pub fn reveal_selected(&mut self) {
        match std::env::var_os("EUREKA_REVEAL_PATH") {
            Some(p) => {
                let p = p.to_string_lossy().to_string();
                self.reveal_path(&p);
            }
            None => self
                .view
                .modal
                .open("无 reveal 目标：设 EUREKA_REVEAL_PATH（当前选中项无文件路径）"),
        }
    }

    fn record_surface_rejects(&mut self, rejects: &[String]) {
        for r in rejects {
            self.view.transcript.push_text(&format!("[surface reject] {r}"));
        }
        if let Some(path) = std::env::var_os("EUREKA_SURFACE_REJECT_FILE") {
            use std::io::Write;
            if let Ok(mut f) = std::fs::OpenOptions::new()
                .create(true)
                .append(true)
                .open(path)
            {
                for r in rejects {
                    let _ = writeln!(f, "{r}");
                }
            }
        }
    }

    // ---- R1 integration call points: input / command / modal / tree ----
    // Thin glue only: all real behaviour lives in the ui::* / surface::* modules.

    pub fn on_char(&mut self, c: char) {
        self.view.composer.insert_char(c);
        self.after_input();
    }

    pub fn on_backspace(&mut self) {
        self.view.composer.backspace();
        self.after_input();
    }

    pub fn on_paste(&mut self, text: &str) {
        self.view.composer.paste(text);
        self.after_input();
    }

    // ---- composer editing glue (thin delegation) ----

    pub fn on_newline(&mut self) {
        self.view.composer.insert_newline();
    }

    pub fn on_delete(&mut self) {
        self.view.composer.delete();
    }

    pub fn on_left(&mut self) {
        self.view.composer.move_left();
    }

    pub fn on_right(&mut self) {
        self.view.composer.move_right();
    }

    pub fn on_home(&mut self) {
        self.view.composer.move_home();
    }

    pub fn on_end(&mut self) {
        self.view.composer.move_end();
    }

    pub fn on_history_prev(&mut self) {
        self.view.composer.history_prev();
    }

    pub fn on_cursor_up(&mut self) {
        self.view.composer.move_up();
    }

    pub fn on_cursor_down(&mut self) {
        self.view.composer.move_down();
    }

    pub fn on_word_left(&mut self) {
        self.view.composer.move_word_left();
    }

    pub fn on_word_right(&mut self) {
        self.view.composer.move_word_right();
    }

    pub fn on_delete_word_back(&mut self) {
        self.view.composer.delete_word_back();
    }

    pub fn on_delete_to_line_start(&mut self) {
        self.view.composer.delete_to_line_start();
    }

    pub fn on_delete_to_line_end(&mut self) {
        self.view.composer.delete_to_line_end();
    }

    pub fn on_history_next(&mut self) {
        self.view.composer.history_next();
    }

    // ---- theme / palette / leader ---------------------------------------------

    pub fn set_theme(&mut self, t: ui::theme::Theme) {
        self.view.theme = t;
        log_info(&format!("主题: {}", t.name()));
    }

    pub fn cycle_theme(&mut self) {
        let t = self.view.theme.next();
        self.set_theme(t);
    }

    /// W7R: reasoning is always rendered in full (the 6-line fold was removed
    /// per the human ruling "输出不允许有上限"). Ctrl-R no longer has anything
    /// to expand; it reports the full-display state instead of toggling.
    pub fn toggle_reasoning(&mut self) {
        self.view.toast = Some((
            "思考内容已完整显示（无折叠、无上限）".to_string(),
            Instant::now(),
        ));
    }

    /// W7R: tool output is always rendered in full (80-line / 8 KiB caps and
    /// the Ctrl-O expand control were removed). With `has_tool_parts()` now
    /// returning false, Ctrl-O falls back to IDE reveal; this stays as an
    /// inert compatibility shim for the layout chord.
    pub fn toggle_tools(&mut self) {
        self.view.toast = Some((
            "工具输出已完整显示（无截断、无上限）".to_string(),
            Instant::now(),
        ));
    }

    fn palette_items() -> Vec<ui::palette::PaletteItem> {
        ui::command::COMMAND_TABLE
            .iter()
            .map(|s| ui::palette::PaletteItem {
                name: s.name.to_string(),
                usage: s.usage.to_string(),
                summary: s.summary.to_string(),
            })
            .collect()
    }

    pub fn open_palette(&mut self) {
        self.view.palette.open(
            ui::palette::PaletteKind::Command,
            Self::palette_items(),
            "",
        );
    }

    pub fn palette_close(&mut self) {
        self.file_complete.reset();
        self.view.palette.close();
    }

    pub fn palette_move(&mut self, up: bool) {
        if up {
            self.view.palette.move_up();
        } else {
            self.view.palette.move_down();
        }
        if self.file_complete.active {
            self.file_complete.selected = self.view.palette.selected;
        }
    }

    pub fn palette_push_char(&mut self, c: char) {
        // In `@` completion mode the palette is a pure view of the composer: the
        // character belongs to the prompt, and typing re-queries the index.
        if self.file_complete.active {
            self.view.composer.insert_char(c);
            self.after_input();
            return;
        }
        let mut f = self.view.palette.filter.clone();
        f.push(c);
        self.view.palette.set_filter(&f);
    }

    pub fn palette_backspace(&mut self) {
        if self.file_complete.active {
            self.view.composer.backspace();
            self.after_input();
            return;
        }
        let mut f = self.view.palette.filter.clone();
        f.pop();
        self.view.palette.set_filter(&f);
    }

    /// Slash-completion Tab: insert `/<name> ` and close.
    pub fn palette_tab_complete(&mut self) {
        if let Some(it) = self.view.palette.current().cloned() {
            self.view.composer.set_text(&format!("/{} ", it.name));
            self.view.palette.close();
        }
    }

    /// Command-palette Enter: execute a no-argument command, else insert its usage.
    pub fn palette_accept(&mut self) {
        // `@` completion reuses the palette overlay but Enter must *insert* the
        // selected path, never execute a command.
        if self.file_complete.active {
            self.accept_file_completion();
            return;
        }
        if let Some(it) = self.view.palette.current().cloned() {
            self.view.palette.close();
            if it.usage.contains('<') {
                self.view.composer.set_text(&format!("/{} ", it.name));
            } else if let Some(intent) = ui::command::handle_line(&format!("/{}", it.name)) {
                self.apply_intent(intent);
            }
        }
    }

    /// Insert the selected `@` candidate in place of the in-progress token.
    fn accept_file_completion(&mut self) {
        let (start, token) = self.view.composer.token_before_cursor();
        if token.starts_with('@') {
            if let Some(cand) = self
                .file_complete
                .candidates
                .get(self.file_complete.selected)
                .cloned()
            {
                let insertion = completion::format_at_insertion(&cand.path);
                let end = self.view.composer.cursor();
                self.view.composer.replace_range_chars(start, end, &insertion);
            }
        }
        self.file_complete.reset();
        self.view.palette.close();
    }

    /// Detect an in-progress `@token` at the cursor and (re)populate the
    /// candidate overlay. Returns true when `@` completion now owns the input.
    fn sync_file_completion(&mut self) -> bool {
        if !self.file_complete.enabled {
            if self.file_complete.active {
                self.file_complete.reset();
                self.view.palette.close();
            }
            return false;
        }
        let (_, token) = self.view.composer.token_before_cursor();
        if !token.starts_with('@') {
            if self.file_complete.active {
                self.file_complete.reset();
                self.view.palette.close();
            }
            return false;
        }
        let query = token.trim_start_matches('@');
        let candidates = match self.file_complete.handle.as_ref() {
            Some(handle) => handle.query(query, completion::DEFAULT_LIMIT),
            None => Vec::new(),
        };
        self.present_file_candidates(query, candidates);
        true
    }

    fn present_file_candidates(&mut self, query: &str, candidates: Vec<completion::Candidate>) {
        let items: Vec<ui::palette::PaletteItem> = candidates
            .iter()
            .map(|c| ui::palette::PaletteItem {
                name: c.path.clone(),
                usage: c.path.clone(),
                summary: if c.is_dir {
                    "目录".to_string()
                } else {
                    String::new()
                },
            })
            .collect();
        let p = &mut self.view.palette;
        p.visible = true;
        // Reuse the existing overlay rendering (see the layout module); the
        // `Command` arm routes Esc/Enter/Char/Backspace back through the App
        // methods we override for file-completion semantics.
        p.kind = ui::palette::PaletteKind::Command;
        p.filter = query.to_string();
        p.items = items.clone();
        p.all = items;
        p.selected = 0;

        self.file_complete.active = true;
        self.file_complete.candidates = candidates;
        self.file_complete.selected = 0;
    }

    /// Keep the slash-completion palette in sync with the composer.
    fn after_input(&mut self) {
        // `@` file completion takes precedence when the cursor sits in an @token.
        if self.sync_file_completion() {
            return;
        }
        let text = self.view.composer.text();
        let slash = matches!(self.view.palette.kind, ui::palette::PaletteKind::Slash);
        if let Some(rest) = text.strip_prefix('/') {
            if !rest.contains(' ') {
                if slash || !self.view.palette.visible {
                    self.view.palette.open(
                        ui::palette::PaletteKind::Slash,
                        Self::palette_items(),
                        rest,
                    );
                } else {
                    self.view.palette.set_filter(rest);
                }
            } else if slash {
                self.view.palette.close();
            }
        } else if slash {
            self.view.palette.close();
        }
    }

    pub fn arm_leader(&mut self) {
        self.view.leader_armed = Some(Instant::now());
    }

    pub fn disarm_leader(&mut self) {
        self.view.leader_armed = None;
    }

    pub fn leader_active(&self) -> bool {
        self.view.leader_armed.is_some()
    }

    /// Execute a leader (Ctrl+X) follow-up key. Returns true if handled.
    pub fn leader_action(&mut self, c: char) -> bool {
        self.disarm_leader();
        match c {
            'h' | '?' => {
                let help = self.help_text();
                self.view.modal.open(&help);
                true
            }
            's' => {
                self.refresh_sessions();
                true
            }
            'n' => {
                self.create_new_session();
                true
            }
            't' => {
                self.cycle_theme();
                true
            }
            'm' => {
                // Leader m: show the current governance tier and how to switch.
                self.show_gov_mode();
                true
            }
            'p' => {
                self.open_palette();
                true
            }
            'q' => {
                self.request_quit();
                true
            }
            'e' => {
                self.load_more_history();
                true
            }
            'r' => {
                self.retry_history();
                true
            }
            _ => {
                self.view.toast = Some((format!("未知 leader 键: {c}"), Instant::now()));
                true
            }
        }
    }

    // ---- dangerous-key safety (Esc never quits; Ctrl-C is two-stage) ----

    /// Ctrl-C: cancel generation > clear non-empty input > arm two-press exit.
    pub fn ctrl_c(&mut self) {
        if self.view.busy {
            self.request_interrupt();
            return;
        }
        if !self.view.composer.is_empty() {
            self.view.composer.clear();
            self.view.exit_armed = None;
            return;
        }
        let now = Instant::now();
        if let Some(t) = self.view.exit_armed {
            if now.duration_since(t) <= Duration::from_secs(2) {
                self.quit();
                return;
            }
        }
        self.view.exit_armed = Some(now);
        // No toast: the footer hint row already renders the armed exit prompt
        // from `view.exit_armed` (see `hint_text`).
    }

    /// Esc: close palette > close modal > dismiss pending > interrupt > clear.
    /// It never quits, so a stray Esc can no longer drop the user out.
    pub fn on_escape(&mut self) {
        // The Ctrl+X which-key panel closes on Esc (W7M-B).
        if self.view.leader_armed.is_some() {
            self.disarm_leader();
            return;
        }
        if self.view.whichkey_pinned {
            self.view.whichkey_pinned = false;
            return;
        }
        if self.file_complete.active {
            // Dismiss the completion panel without inserting anything.
            self.file_complete.reset();
            self.view.palette.close();
            return;
        }
        if self.view.palette.visible {
            self.view.palette.close();
            return;
        }
        if self.view.modal.visible {
            self.view.modal.close();
            return;
        }
        if self.view.pending.is_some() {
            self.view.pending = None;
            return;
        }
        if self.view.busy {
            // First Esc arms, second Esc (within 2s) interrupts (SS-043/044).
            let now = Instant::now();
            if let Some(t) = self.view.interrupt_armed {
                if now.duration_since(t) <= Duration::from_secs(2) {
                    self.request_interrupt();
                    return;
                }
            }
            self.view.interrupt_armed = Some(now);
            // No toast: the armed interrupt prompt is rendered by the footer
            // hint row from `view.interrupt_armed` (see `hint_text`).
            return;
        }
        if !self.view.composer.is_empty() {
            self.view.composer.clear();
        }
    }

    /// Request interruption of the in-flight generation. Phase-2 will forward a
    /// real cancel frame; here it gives immediate, visible feedback and unsticks
    /// the spinner so the UI is never wedged on a dead stream.
    pub fn request_interrupt(&mut self) {
        self.view.interrupt_requested = true;
        self.view.busy = false;
        // Record elapsed time so the interrupted assistant message still renders
        // a summary line ("▣ … · Xs · interrupted") even without a model id (SV-015).
        if let Some(t) = self.view.busy_since {
            self.view
                .transcript
                .set_last_duration(t.elapsed().as_millis() as u64);
        }
        self.view.busy_since = None;
        self.view.phase = None;
        self.view.phase_since = None;
        self.view.interrupt_armed = None;
        // Drop any further frames of the cancelled stream until a new turn.
        self.view.stream_suppressed = true;
        self.view.turn_closed = true;
        self.view.transcript.mark_interrupted();
        // Info only: the interrupted summary is already in the transcript and
        // the status line returns to idle, so no footer toast is emitted.
    }

    pub fn toggle_sidebar(&mut self) {
        // Invert the *effective* visibility (auto rule included) so the first
        // Ctrl-B on a wide terminal actually hides the sidebar. The default at
        // 100 cols auto-shows it, so a naive tri-state cycle was a no-op once.
        let eff = self.view.sidebar_effective(self.view.last_width);
        self.view.sidebar_override = Some(!eff);
    }

    pub fn scroll_sidebar(&mut self, delta: isize) {
        let cur = self.view.sidebar_offset as isize;
        self.view.sidebar_offset = (cur + delta).max(0) as usize;
    }

    // ---- CH-024: subagent Parent/Prev/Next navigation ----
    /// Act on a subagent navigation chord (ctrl+alt+u/o/p). Returns true only
    /// when the current session is a subagent (has a parent) and the move was
    /// recognised; otherwise false so the caller can fall through to the normal
    /// Ctrl-based chord behaviour.
    pub fn subagent_nav(&mut self, c: char) -> bool {
        let cur = match self.view.current_session.clone() {
            Some(s) => s,
            None => return false,
        };
        let parent = match self.view.sessions.get(&cur).and_then(|(p, _, _)| p.clone()) {
            Some(p) => p,
            None => return false,
        };
        match c {
            'u' | 'U' => {
                self.switch_session(&parent);
                true
            }
            'o' | 'O' | 'p' | 'P' => {
                let mut sibs: Vec<String> = self
                    .view
                    .sessions
                    .iter()
                    .filter(|(_, (p, _, _))| p.as_deref() == Some(parent.as_str()))
                    .map(|(id, _)| id.clone())
                    .collect();
                sibs.sort();
                self.switch_sibling(&sibs, &cur, if matches!(c, 'o' | 'O') { -1 } else { 1 })
            }
            _ => false,
        }
    }

    fn switch_sibling(&mut self, sibs: &[String], cur: &str, delta: isize) -> bool {
        if sibs.len() < 2 {
            return false;
        }
        if let Some(i) = sibs.iter().position(|x| x == cur) {
            let n = sibs.len() as isize;
            let j = ((i as isize) + delta).rem_euclid(n) as usize;
            let target = sibs[j].clone();
            self.switch_session(&target);
            true
        } else {
            false
        }
    }

    // ---- session management ----

    /// List sessions. Fetch the bridge/kernel index (via the bridge proxy) and
    /// **merge** it into the local SSE `session.created/updated` index, deduped
    /// by id with titles preserved (an empty SSE title is filled from the bridge,
    /// a non-empty one is never clobbered).
    ///
    /// A fetch failure is **non-blocking**: the existing index is kept, the list
    /// still opens, and the reason is surfaced in the header / error banner and a
    /// toast — never replacing the list with an error-only dialog. An empty list
    /// (bridge down *and* no SSE sessions) stays an explicit empty state; rows
    /// are never fabricated.
    pub fn refresh_sessions(&mut self) {
        let mut fetch_err: Option<String> = None;
        let workspace = self.workspace_root.clone();
        let src: &str;
        match self.client.list_catalog(Some(&workspace)) {
            Ok(rows) => {
                self.apply_catalog(rows);
                src = "目录单源";
            }
            Err(_catalog_err) => match self.client.list_sessions(Some(&workspace)) {
                Ok(rows) => {
                    self.view.session_catalog = None;
                    self.merge_bridge_sessions(rows);
                    src = "桥+本地索引";
                }
                Err(e) => {
                    fetch_err = Some(e.to_string());
                    src = "桥拉取失败·本地索引";
                }
            },
        }
        let list = self.merged_session_list();
        self.view.sessions_list = list.clone();
        bridge::event_adapter::rebuild_cluster(&mut self.view, &self.workspace_root);

        if let Some(err) = &fetch_err {
            let msg = format!("会话拉取失败（已保留本地索引）: {err}");
            self.view.error_banner = Some(msg.clone());
            self.view.toast = Some((msg, Instant::now()));
        }

        self.list_mode = ListMode::Sessions;

        if list.is_empty() {
            // Empty state remains an explicit info popup (no fake entries).
            self.view.modal.open(&format!(
                "会话列表[{src}]（/switch <编号|id> 切换）:\n  （空：尚无会话，发送消息即可创建）"
            ));
            return;
        }
        let current = self.view.current_session.clone();
        let entries: Vec<ListEntry> = list
            .iter()
            .enumerate()
            .map(|(i, s)| {
                let cur = row_is_current(s, current.as_deref());
                let title = display_title(s);
                let archived_marker = if s.content_state.as_deref() == Some("archived") {
                    " [已归档]"
                } else {
                    ""
                };
                let parent_marker = match &s.parent {
                    Some(p) => format!(" [子·父{}]", short_id(p)),
                    None => String::new(),
                };
                ListEntry {
                    id: s.id.clone(),
                    label: format!(
                        "{}{}. {}{}{}{}",
                        if cur { ">" } else { " " },
                        i + 1,
                        title,
                        archived_marker,
                        parent_marker,
                        if cur { "  (当前)" } else { "" }
                    ),
                }
            })
            .collect();
        let header = match &fetch_err {
            Some(err) => format!(
                "会话列表[{src}]（↑↓ 选择 · Enter/Esc 关闭 · 输入搜索）\n  ! {err}"
            ),
            None => format!("会话列表[{src}]（↑↓ 选择 · Enter/Esc 关闭 · 输入搜索）"),
        };
        self.view.modal.open_list(&header, entries);
    }

    /// Startup hydration: fetch the bridge list and merge it into the SSE index
    /// **without** opening a dialog. Non-blocking: the bridge GET runs on a
    /// worker and the result is merged by [`Self::poll_hydrate_sessions`] on a
    /// later tick, so the first frame paints immediately even when the bridge is
    /// slow. On failure the (possibly empty) SSE index is kept silently —
    /// `/sessions` is where a failure becomes visible.
    pub fn start_hydrate_sessions(&mut self) {
        if self.sessions_hydrate.is_some() {
            return;
        }
        let base = self.bridge_url.clone();
        let workspace = self.workspace_root.clone();
        let (tx, rx) = mpsc::channel();
        let worker_workspace = workspace.clone();
        let spawned = std::thread::Builder::new()
            .name("eureka-hydrate".to_string())
            .spawn(move || {
                let client = bridge::client::BridgeClient::new(&base);
                let result = match client.list_catalog(Some(&worker_workspace)) {
                    Ok(rows) => Ok(HydrateRows {
                        rows,
                        catalog: true,
                    }),
                    Err(_catalog_err) => client
                        .list_sessions(Some(&worker_workspace))
                        .map(|rows| HydrateRows {
                            rows,
                            catalog: false,
                        })
                        .map_err(|e| e.to_string()),
                };
                let _ = tx.send(result);
            });
        if spawned.is_ok() {
            self.sessions_hydrate = Some(SessionHydrate { rx, workspace_root: workspace });
        }
        // A spawn failure is silent: the SSE index remains the session source.
    }

    /// Drain a completed background hydration (called every tick). A failed,
    /// stale-workspace or empty fetch leaves the SSE index untouched.
    fn poll_hydrate_sessions(&mut self) {
        let received = match self.sessions_hydrate.as_ref() {
            Some(h) => match h.rx.try_recv() {
                Ok(r) => Some((r, h.workspace_root.clone())),
                Err(TryRecvError::Empty) => None,
                Err(TryRecvError::Disconnected) => {
                    Some((Err("会话水合线程断开".to_string()), h.workspace_root.clone()))
                }
            },
            None => None,
        };
        let Some((result, fetched_workspace)) = received else { return };
        self.sessions_hydrate = None;
        // A result fetched for an old workspace (the human switched meanwhile)
        // is dropped: never let the old repo's rows pollute the new workspace.
        if !crate::workspace::workspace_matches(
            &self.workspace_root,
            Some(&fetched_workspace),
        ) {
            return;
        }
        if let Ok(h) = result {
            if h.catalog {
                self.apply_catalog(h.rows);
            } else {
                self.view.session_catalog = None;
                self.merge_bridge_sessions(h.rows);
            }
            self.view.sessions_list = self.merged_session_list();
            bridge::event_adapter::rebuild_cluster(&mut self.view, &self.workspace_root);
        }
    }

    /// Adopt the workspace-directory catalog as the authoritative session list.
    /// Rows are filtered to the active workspace preserving directory order;
    /// available root rows with a kernel mapping are also merged into the SSE
    /// index (keyed by kernel id) so the sidebar cluster / current markers see
    /// them. SSE child entries are never deleted.
    fn apply_catalog(&mut self, rows: Vec<SessionInfo>) {
        let filtered: Vec<SessionInfo> = rows
            .into_iter()
            .filter(|r| {
                crate::workspace::workspace_matches(
                    &self.workspace_root,
                    r.workspace_root.as_deref(),
                )
            })
            .collect();
        for row in &filtered {
            let Some(kernel) = row
                .agent_session_id
                .as_deref()
                .map(str::trim)
                .filter(|s| !s.is_empty())
            else {
                continue;
            };
            if row.content_state.as_deref() == Some("archived") {
                continue;
            }
            let ws = row
                .workspace_root
                .clone()
                .filter(|w| !w.trim().is_empty())
                .unwrap_or_else(|| self.workspace_root.clone());
            let entry = self
                .view
                .sessions
                .entry(kernel.to_string())
                .or_insert((None, String::new(), None));
            entry.0 = None;
            if !row.title.trim().is_empty() {
                entry.1 = row.title.clone();
            }
            entry.2 = Some(ws);
        }
        self.view.session_catalog = Some(filtered);
    }

    fn merge_bridge_sessions(&mut self, rows: Vec<SessionInfo>) {
        let workspace = self.workspace_root.clone();
        merge_session_rows(&mut self.view.sessions, rows, &workspace);
    }

    /// The display list built from the merged index (bridge rows + SSE index),
    /// already deduped by id because the index is keyed by id. Only entries
    /// whose recorded workspace strictly matches the active workspace are
    /// emitted; entries with missing workspace are never shown cross-repo.
    /// Record the active workspace root on a freshly created local session row
    /// so SSE `session.created/updated` events that omit `workspace_root` still
    /// surface the session in this workspace.
    fn remember_local_session_workspace(&mut self, sid: &str, workspace_root: &str) {
        let sid = sid.trim();
        let workspace_root = workspace_root.trim();
        if sid.is_empty() || workspace_root.is_empty() {
            return;
        }
        let entry = self
            .view
            .sessions
            .entry(sid.to_string())
            .or_insert((None, String::new(), None));
        entry.2 = Some(workspace_root.to_string());
    }

    fn merged_session_list(&self) -> Vec<SessionInfo> {
        if let Some(cat) = &self.view.session_catalog {
            return cat
                .iter()
                .filter(|s| {
                    crate::workspace::workspace_matches(
                        &self.workspace_root,
                        s.workspace_root.as_deref(),
                    )
                })
                .cloned()
                .collect();
        }
        self.view
            .sessions
            .iter()
            .filter(|(_, (_, _, ws))| {
                crate::workspace::workspace_matches(&self.workspace_root, ws.as_deref())
            })
            .map(|(id, (parent, title, ws))| SessionInfo {
                id: id.clone(),
                title: title.clone(),
                parent: parent.clone(),
                created_at: None,
                updated_at: None,
                workspace_root: ws.clone(),
                catalog_id: None,
                agent_session_id: None,
                content_state: None,
                sort_order: None,
            })
            .collect()
    }

    /// Switch to a session by index (1-based, from the list) or by id. Catalog
    /// rows accept both the Cherry catalog id and the kernel id, mapping to the
    /// kernel id for history/sending; archived rows and rows without a kernel
    /// mapping are refused without touching any state. Legacy rows keep the
    /// workspace-scoped known check. Resets timeline, scroll and input so the
    /// new session starts clean.
    pub fn switch_session(&mut self, target: &str) {
        let target = target.trim();
        let numeric_index = target.parse::<usize>().ok();
        let matched: Option<SessionInfo> = match numeric_index {
            Some(n) => self.view.sessions_list.get(n.saturating_sub(1)).cloned(),
            None => self
                .view
                .sessions_list
                .iter()
                .find(|s| {
                    s.id == target
                        || s.catalog_id.as_deref() == Some(target)
                        || s.agent_session_id.as_deref() == Some(target)
                })
                .cloned(),
        };
        if let Some(row) = matched {
            let archived = row.content_state.as_deref() == Some("archived");
            let kernel = row
                .agent_session_id
                .as_deref()
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .map(str::to_string);
            let no_kernel = row.catalog_id.is_some() && kernel.is_none();
            if archived || no_kernel {
                let label = display_title(&row);
                let msg = if archived {
                    format!("会话 {label} 已归档，不可打开")
                } else {
                    format!("会话 {label} 缺少内核映射，不可打开")
                };
                self.view.modal.open(&msg);
                self.view.toast = Some((msg, Instant::now()));
                return;
            }
            let kernel_sid = kernel.unwrap_or_else(|| row.id.clone());
            self.navigate_session(&kernel_sid);
            self.view
                .modal
                .open(&format!("已切换到会话 {kernel_sid}"));
            return;
        }
        let sid = if numeric_index.is_some() {
            String::new()
        } else {
            target.to_string()
        };
        // Legacy fallback (no displayed row matched): workspace-scoped known
        // check: only a session whose recorded workspace strictly matches the
        // active workspace is switchable. A real id from another (or
        // workspace-less) local index entry is a cross-repo error, not an
        // unknown/Home fallback.
        let known_here = self
            .view
            .sessions
            .get(&sid)
            .map(|(_, _, ws)| {
                crate::workspace::workspace_matches(&self.workspace_root, ws.as_deref())
            })
            .unwrap_or(false)
            || self.view.sessions_list.iter().any(|s| {
                s.id == sid
                    && crate::workspace::workspace_matches(
                        &self.workspace_root,
                        s.workspace_root.as_deref(),
                    )
            });
        let known_elsewhere = self.view.sessions.contains_key(&sid) && !known_here;
        if known_elsewhere {
            let msg = format!(
                "会话 {sid} 属于其它工程仓，不能跨仓切换；请先用 /workspace <path> 切换到对应工程仓后再访问"
            );
            self.view.modal.open(&msg);
            self.view.toast = Some((msg, Instant::now()));
            return;
        }
        // SV-070: when we already know a non-empty session set, refuse to route to
        // an unknown id — surface an error and return Home. With an empty index we
        // cannot judge existence, so stay permissive (avoids rejecting real ids
        // before the session list has loaded, cf. ss.switch_no_leak). Note: an
        // index that only holds other-repo rows is still non-empty; cross-repo ids
        // were rejected above, and any other unseen id stays an unknown → Home.
        let known_any = !self.view.sessions.is_empty() || !self.view.sessions_list.is_empty();
        if sid.is_empty() || (known_any && !known_here) {
            let shown = if target.is_empty() { "?" } else { target };
            self.create_new_session();
            self.view
                .modal
                .open(&format!("会话不存在: {shown}（已返回 Home）"));
            self.view.toast = Some((format!("会话不存在: {shown}"), Instant::now()));
            return;
        }
        // Navigate: bump the epoch so any in-flight send/fork result is
        // discarded, then reset the per-session UI state and load its history.
        self.navigate_session(&sid);
        self.view.modal.open(&format!("已切换到会话 {sid}"));
    }

    /// Reset all per-session UI state and start an async history load. Shared by
    /// `/switch` and `/fork` after validation. It never opens a dialog (the
    /// caller owns the user-facing message) and it bumps `session_epoch`, so a
    /// fork result must complete its epoch check *before* calling this.
    fn navigate_session(&mut self, sid: &str) {
        // Bump the epoch so any in-flight send/fork result is discarded, and
        // drop a staged agent (it belongs to a new, not-yet-created session).
        self.session_epoch = self.session_epoch.wrapping_add(1);
        self.pending_agent = None;
        self.reset_compact_ui();
        self.clear_fork_progress();
        self.session_id = Some(sid.to_string());
        self.view.current_session = Some(sid.to_string());
        self.sync_agent_badge();
        self.view.transcript = ui::transcript::Transcript::default();
        self.view.scroll = ui::scroll::ScrollState::default();
        self.view.composer.clear();
        self.view.pending = None;
        self.view.busy = false;
        self.view.busy_since = None;
        self.view.phase = None;
        self.view.phase_since = None;
        self.view.exit_armed = None;
        self.view.stream_suppressed = false;
        self.view.turn_closed = false;
        self.view.stalled = false;
        self.view.last_event_at = None;
        self.view.tool_counts.clear();
        self.view.tool_seen_calls.clear();
        self.view.tool_running = 0;
        self.view.tool_completed = 0;
        self.view.tool_failed = 0;
        self.view.recent_frame_ids.clear();
        self.view.recent_frame_order.clear();
        self.view.context_input = None;
        self.view.context_limit = None;
        self.history = HistoryState::default();
        // 7B-1: hydrate history asynchronously. The empty-overwrite guard lives
        // in `merge_history`, so an empty/failed fetch never wipes the timeline.
        self.start_history_load(HistoryLoadMode::Initial);
    }

    /// `/new`: return to a clean Home (like opencode `session.new`). The next
    /// prompt lazily creates a fresh session, so this works offline too.
    pub fn create_new_session(&mut self) {
        // A fresh session is unbound (`eureka`, J4); drop any staged agent and
        // invalidate an in-flight send so it cannot resurrect the old session.
        self.session_epoch = self.session_epoch.wrapping_add(1);
        self.pending_agent = None;
        self.reset_compact_ui();
        self.clear_fork_progress();
        self.session_id = None;
        self.view.current_session = None;
        self.view.transcript = ui::transcript::Transcript::default();
        self.view.scroll = ui::scroll::ScrollState::default();
        self.view.composer.clear();
        self.view.pending = None;
        self.view.busy = false;
        self.view.busy_since = None;
        self.view.palette.close();
        self.view.phase = None;
        self.view.phase_since = None;
        self.view.exit_armed = None;
        self.view.stream_suppressed = false;
        self.view.turn_closed = false;
        self.view.stalled = false;
        self.view.last_event_at = None;
        self.view.tool_counts.clear();
        self.view.tool_seen_calls.clear();
        self.view.tool_running = 0;
        self.view.tool_completed = 0;
        self.view.tool_failed = 0;
        self.view.recent_frame_ids.clear();
        self.view.recent_frame_order.clear();
        self.view.context_input = None;
        self.view.context_limit = None;
        self.history = HistoryState::default();
        // New session resets the agent binding to `eureka` (J4).
        self.sync_agent_badge();
        // No toast: returning Home is visible from the empty Home screen itself.
    }

    /// Startup / reopen restore: bind an existing session and merge its history
    /// **without clearing** the current timeline, so any live content already
    /// rendered is preserved (history is merged in canonical order — history
    /// before live-only content, deduped by `(message_id, part_id)`).
    pub fn restore_session(&mut self, sid: &str) {
        let sid = sid.trim();
        if sid.is_empty() {
            return;
        }
        self.session_id = Some(sid.to_string());
        self.view.current_session = Some(sid.to_string());
        self.sync_agent_badge();
        self.history = HistoryState::default();
        self.view.context_input = None;
        self.view.context_limit = None;
        self.start_history_load(HistoryLoadMode::Initial);
    }

    // ---- 7B-1: history hydration (async, non-blocking) ---------------------

    /// Kick off a background history fetch. Non-blocking: the worker performs
    /// the REST call and the result is folded in by `poll_history` on `tick`.
    fn start_history_load(&mut self, mode: HistoryLoadMode) {
        let sid = match self.view.current_session.clone() {
            Some(s) if !s.is_empty() => s,
            _ => {
                self.view.toast = Some(("未选择会话".to_string(), Instant::now()));
                return;
            }
        };
        if self.history.load.is_some() {
            // Already in flight — silent no-op (no startup info toast).
            return;
        }
        let cursor = match mode {
            HistoryLoadMode::Initial => None,
            HistoryLoadMode::More => match self.history.next_cursor.clone() {
                Some(c) => Some(c),
                None => {
                    // No further page: silent no-op (no info toast).
                    return;
                }
            },
        };

        let base = self.bridge_url.clone();
        let worker_sid = sid.clone();
        let (tx, rx) = mpsc::channel();
        let spawned = std::thread::Builder::new()
            .name("eureka-history".to_string())
            .spawn(move || {
                // K2: the initial load walks forward pages (after_seq) inside
                // the worker (bounded 25 pages / 5000 messages); LoadMore fetches
                // the next forward page from the stored cursor.
                let res = match mode {
                    HistoryLoadMode::Initial => {
                        bridge::client::fetch_initial_history_at(&base, &worker_sid)
                    }
                    HistoryLoadMode::More => {
                        bridge::client::fetch_messages_at(&base, &worker_sid, cursor)
                    }
                };
                let _ = tx.send(res);
            });
        if let Err(e) = spawned {
            let msg = format!("历史加载失败: {e}");
            self.history.last_error = Some(msg.clone());
            self.view.error_banner = Some(msg.clone());
            self.view.toast = Some((msg, Instant::now()));
            return;
        }

        self.history.last_error = None;
        self.history.last_mode = Some(mode);
        self.history.load = Some(HistoryLoad {
            session_id: sid,
            mode,
            rx,
        });
        // Loading progress is silent; the footer hint row keeps live state.
    }

    /// Drain a completed background history load (called every tick). Stale
    /// results (user switched sessions mid-load) are discarded, never applied.
    fn poll_history(&mut self) {
        let received = match self.history.load.as_ref() {
            Some(load) => match load.rx.try_recv() {
                Ok(r) => Some(r),
                Err(TryRecvError::Empty) => None,
                Err(TryRecvError::Disconnected) => Some(Err(HistoryError::Transport(
                    "history worker disconnected".to_string(),
                ))),
            },
            None => None,
        };
        let Some(result) = received else { return };
        let load = match self.history.load.take() {
            Some(l) => l,
            None => return,
        };
        // Discard a result whose session is no longer selected.
        if self.view.current_session.as_deref() != Some(load.session_id.as_str()) {
            return;
        }
        match result {
            Ok(page) => {
                let was_follow = self.view.scroll.follow;
                self.apply_history_page(page, load.mode, was_follow);
            }
            Err(e) => {
                let msg = format!("历史加载失败: {e}");
                self.history.last_error = Some(msg.clone());
                self.view.error_banner = Some(msg.clone());
                self.view.toast = Some((msg.clone(), Instant::now()));
                self.view.transcript.push_error(&msg);
            }
        }
    }

    // ---- context usage: provider limits + denominator resolution -----------

    /// The model ref that governs the context denominator: the actual model of
    /// the newest assistant message, else the bound agent's locked model, else
    /// the trial-static selection, else the effective default. Never empty.
    fn current_model_ref(&self) -> String {
        let from_transcript = self
            .view
            .transcript
            .messages
            .iter()
            .rev()
            .find(|m| m.role == ui::transcript::MsgRole::Assistant)
            .and_then(|m| m.model.clone());
        from_transcript
            .or_else(|| self.view.agent_model.clone())
            .or_else(|| self.selected_model.clone())
            .filter(|s| !s.trim().is_empty())
            .unwrap_or_else(|| {
                bridge::client::resolve_model(std::env::var("EUREKA_TUI_MODEL").ok().as_deref())
            })
    }

    /// The (model id, provider) to carry on the NEXT prompt turn.
    ///
    /// Unlike [`Self::current_model_ref`] (which prefers the newest assistant
    /// message's model so the context denominator matches what actually ran),
    /// this deliberately prefers the explicit trial selection / env so a *new*
    /// turn FOLLOWS a changed model instead of locking the model of the first
    /// request. The provider resolves from `EUREKA_TUI_PROVIDER` (same source
    /// as session creation), keeping selection + env consistent.
    fn prompt_model_ref(&self) -> (String, String) {
        resolve_prompt_model(
            self.selected_model.as_deref(),
            std::env::var("EUREKA_TUI_MODEL").ok().as_deref(),
            std::env::var("EUREKA_TUI_PROVIDER").ok().as_deref(),
        )
    }

    /// Resolve `context_limit` from the fetched limit map using the current
    /// model ref. A missing/unknown ref leaves the denominator `None` (degrade).
    fn refresh_context_limit(&mut self) {
        let model = self.current_model_ref();
        self.view.context_limit = self.provider_limits.get(&model).copied();
    }

    /// Kick off the one-shot provider-limit fetch (non-blocking). A spawn failure
    /// clears the requested latch so a later tick can retry.
    fn ensure_limits_loaded(&mut self) {
        if self.limits_requested || self.limits_rx.is_some() {
            return;
        }
        self.limits_requested = true;
        let base = self.bridge_url.clone();
        let (tx, rx) = mpsc::channel();
        match std::thread::Builder::new()
            .name("eureka-limits".to_string())
            .spawn(move || {
                let map = bridge::client::fetch_provider_limits(&base);
                let _ = tx.send(map);
            }) {
            Ok(_) => self.limits_rx = Some(rx),
            Err(_) => self.limits_requested = false,
        }
    }

    /// Drain a completed provider-limit fetch (called every tick).
    fn poll_limits(&mut self) {
        let received = match self.limits_rx.as_ref() {
            Some(rx) => match rx.try_recv() {
                Ok(map) => Some(map),
                Err(TryRecvError::Empty) => None,
                Err(TryRecvError::Disconnected) => {
                    self.limits_rx = None;
                    return;
                }
            },
            None => None,
        };
        if let Some(map) = received {
            self.limits_rx = None;
            self.provider_limits = map;
            self.refresh_context_limit();
        }
    }

    // ---- W4d: provider catalog → legal reasoning levels ---------------------

    /// Kick off the one-shot catalog fetch (non-blocking). The result is always
    /// at least `["auto"]`; a spawn failure clears the latch so a later tick can
    /// retry.
    fn ensure_think_catalog_loaded(&mut self) {
        let (model_id, model_provider) = self.prompt_model_ref();
        let key = format!("{model_id}\u{0}{model_provider}");
        if self.think_catalog_rx.is_some() {
            return;
        }
        if self.think_catalog_requested && self.think_catalog_key.as_deref() == Some(&key) {
            return;
        }
        self.think_catalog_requested = true;
        self.think_catalog_key = Some(key);
        let base = self.bridge_url.clone();
        let (tx, rx) = mpsc::channel();
        match std::thread::Builder::new()
            .name("eureka-think-catalog".to_string())
            .spawn(move || {
                let levels = bridge::client::fetch_provider_catalog_levels(
                    &base,
                    &model_id,
                    &model_provider,
                );
                let _ = tx.send(levels);
            }) {
            Ok(_) => self.think_catalog_rx = Some(rx),
            Err(_) => {
                self.think_catalog_requested = false;
                self.think_catalog_key = None;
            }
        }
    }

    /// Drain a completed catalog fetch. Empty/never-started stay auto-only.
    /// A previously selected level that the new catalog no longer declares is
    /// cleared (honest: the level is no longer legal for this model).
    fn poll_think_catalog(&mut self) {
        let received = match self.think_catalog_rx.as_ref() {
            Some(rx) => match rx.try_recv() {
                Ok(levels) => Some(levels),
                Err(TryRecvError::Empty) => None,
                Err(TryRecvError::Disconnected) => {
                    self.think_catalog_rx = None;
                    return;
                }
            },
            None => None,
        };
        if let Some(mut levels) = received {
            self.think_catalog_rx = None;
            levels.retain(|l| !l.trim().is_empty());
            if !levels.iter().any(|l| l == "auto") {
                levels.insert(0, "auto".to_string());
            }
            self.think_levels = levels;
            if let Some(level) = self.selected_variant.clone() {
                if !self.think_levels.iter().any(|l| l == &level) {
                    self.selected_variant = None;
                    self.view.think_level = None;
                }
            }
        }
    }

    /// `/think <level>`: busy turns freeze the change (report only, no state
    /// mutation); a level outside the catalog is rejected explicitly.
    fn apply_think(&mut self, level: &str) {
        if self.send.is_some() || self.view.busy {
            self.view.toast = Some((
                "当前回合进行中，思考档位未修改（空闲时再试）".to_string(),
                Instant::now(),
            ));
            return;
        }
        let level = level.trim().to_ascii_lowercase();
        if !self.think_levels.iter().any(|l| l == &level) {
            self.view.modal.open(&format!(
                "思考档位不支持: {level}\n当前模型可用: {}",
                self.think_levels.join(" | ")
            ));
            return;
        }
        self.selected_variant = Some(level.clone());
        self.view.think_level = Some(level.clone());
        self.view.toast = Some((
            format!("思考档位已设为 {level}，将随下一条消息下发"),
            Instant::now(),
        ));
    }

    /// Fold one history page into the timeline. Empty/failed history leaves the    /// existing timeline intact (guard), only scrolls to the bottom when the
    /// viewport was already following, and records the next cursor.
    fn apply_history_page(&mut self, page: HistoryPage, mode: HistoryLoadMode, was_follow: bool) {
        self.history.next_cursor = page.next_cursor.clone();
        self.history.last_error = None;
        self.view.error_banner = None;

        // Context numerator from the newest usage-bearing assistant message this
        // page carried (chronological pages accumulate: later loads win).
        if let Some(input) = bridge::client::last_assistant_prompt_tokens(&page.parts) {
            self.view.context_input = Some(input);
        }
        self.refresh_context_limit();
        if mode == HistoryLoadMode::Initial && self.history.next_cursor.is_some() {
            // Bounded walk hit its cap (or a later page failed): the rest is
            // explicitly continuable via LoadMore, never silently dropped.
            log_info("历史超过单次加载上限，已加载前缀（可按 e 继续加载）");
        }

        let merged = bridge::event_adapter::merge_history(&page.parts, &mut self.view);
        if merged == 0 {
            // Empty-overwrite guard fired: the timeline was not touched. This is
            // an informational lifecycle outcome, not an error — no toast.
            log_info(if mode == HistoryLoadMode::More {
                "没有更多历史"
            } else {
                "历史为空"
            });
            return;
        }
        // Only snap to the tail when the user had not intentionally scrolled up.
        if was_follow {
            self.view.scroll.jump_bottom();
        }
        log_info(&format!("已加载 {merged} 段历史"));
    }

    /// Leader `e`: fetch the next history page via `next_cursor` (no-op with a
    /// toast when the last page had no cursor).
    pub fn load_more_history(&mut self) {
        self.start_history_load(HistoryLoadMode::More);
    }

    /// Leader `r`: retry the most recent history fetch after an error. Never
    /// loops automatically — only an explicit user retry triggers it.
    pub fn retry_history(&mut self) {
        if self.history.last_error.is_none() && self.history.load.is_none() {
            // Nothing to retry — informational no-op, no toast.
            log_info("无需重试：无历史加载错误");
            return;
        }
        let mode = self.history.last_mode.unwrap_or(HistoryLoadMode::Initial);
        self.start_history_load(mode);
    }

    // ---- F42 7S: in-session search (Ctrl-F / `/find`) -----------------------

    /// Open (or toggle closed) the bottom search line. Modal / palette are top
    /// layers and keep the keyboard; the scroll position is remembered so Esc
    /// returns to exactly where the user was.
    pub fn search_open(&mut self) {
        if self.view.modal.visible || self.view.palette.visible {
            return;
        }
        if self.view.search.active {
            self.search_close();
            return;
        }
        self.view.search.saved_follow = self.view.scroll.follow;
        self.view.search.saved_offset = self.view.scroll.offset;
        self.view.search.active = true;
        self.view.search.query.clear();
        self.view.search.matches.clear();
        self.view.search.current = 0;
    }

    /// Close the search line and restore the pre-search scroll position.
    pub fn search_close(&mut self) {
        if !self.view.search.active {
            return;
        }
        let follow = self.view.search.saved_follow;
        let offset = self.view.search.saved_offset;
        self.view.search.clear();
        self.view.scroll.follow = follow;
        self.view.scroll.offset = offset;
    }

    /// Append one query char (incremental matching) and jump to the first hit.
    pub fn search_push_char(&mut self, c: char) {
        if !self.view.search.active {
            return;
        }
        self.view.search.query.push(c);
        self.search_recompute();
        self.view.search.current = 0;
        self.search_jump_current();
    }

    pub fn search_backspace(&mut self) {
        if !self.view.search.active {
            return;
        }
        self.view.search.query.pop();
        self.search_recompute();
        self.view.search.current = 0;
        self.search_jump_current();
    }

    /// `/find <text>`: same search surface as Ctrl-F, pre-filled.
    pub fn search_find(&mut self, query: &str) {
        let q = query.trim();
        if q.is_empty() {
            self.view
                .modal
                .open("用法: /find <文本>\n大小写不敏感，跨全部已发生内容（含工具/推理）。");
            return;
        }
        if !self.view.search.active {
            self.view.search.saved_follow = self.view.scroll.follow;
            self.view.search.saved_offset = self.view.scroll.offset;
            self.view.search.active = true;
        }
        self.view.search.query = q.to_string();
        self.search_recompute();
        self.view.search.current = 0;
        self.search_jump_current();
    }

    /// Recompute match coordinates after a terminal resize (logical-line
    /// indices of width-fitted content can shift).
    pub fn search_refresh(&mut self) {
        if self.view.search.active {
            self.search_recompute();
        }
    }

    /// Advance to the next match (wraps). Returns false when there are none.
    pub fn search_next(&mut self) -> bool {
        match self.view.search.next() {
            Some(line) => {
                self.scroll_to_line(line);
                true
            }
            None => false,
        }
    }

    /// Step to the previous match (wraps). Returns false when there are none.
    pub fn search_prev(&mut self) -> bool {
        match self.view.search.prev() {
            Some(line) => {
                self.scroll_to_line(line);
                true
            }
            None => false,
        }
    }

    fn scroll_to_line(&mut self, line: usize) {
        self.view.scroll.follow = false;
        let max = self.view.transcript_len().saturating_sub(1);
        self.view.scroll.offset = line.min(max);
    }

    fn search_jump_current(&mut self) {
        if let Some(line) = self.view.search.current_line() {
            self.scroll_to_line(line);
        }
    }

    fn search_recompute(&mut self) {
        let query = self.view.search.query.clone();
        let opts = crate::ui::transcript::RenderOpts {
            expand_reasoning: self.view.expand_reasoning,
            expand_tools: self.view.expand_tools,
        };
        // Match the renderer's logical-line coordinate space (tables fit the
        // transcript's inner width, so search must use the same width).
        let terminal = self.view.last_width;
        let inner_w = self.view.transcript_inner_width(terminal);
        self.view.search.matches = crate::ui::transcript::search_transcript(
            &self.view.transcript,
            &self.view.theme,
            opts,
            &query,
            Some(inner_w),
        );
        if self.view.search.matches.is_empty() {
            self.view.search.current = 0;
        } else {
            self.view.search.current = self
                .view
                .search
                .current
                .min(self.view.search.matches.len() - 1);
        }
    }

    /// Submit the current composer line: slash commands are dispatched as
    /// intents; plain input is sent to the bridge as a real prompt (D6).
    pub fn submit_current_line(&mut self) {
        // If an `@` completion panel is active, Enter inserts the selection
        // instead of submitting the prompt. Ordinary Enter is untouched.
        if self.file_complete.active {
            self.accept_file_completion();
            return;
        }
        self.view.palette.close();
        if let Some(line) = self.view.composer.submit() {
            if matches!(line.as_str(), "exit" | "quit" | ":q") {
                self.request_quit();
                return;
            }
            // `/find <text>` is a TUI-side view command (search the retained
            // transcript); handled before the intent table so it never becomes
            // a prompt or an "unknown command".
            if line == "/find" || line.starts_with("/find ") {
                let q = line.trim_start_matches("/find").trim();
                self.search_find(q);
                return;
            }
            // The trial-static model catalogue is a view command outside the
            // intent table. `/agents` is no longer special-cased: it flows
            // through `dispatch` as the `/agent list` alias.
            if let Some(cmd) = ui::command::parse(&line) {
                if cmd.name.trim() == "models" {
                    self.open_models();
                    return;
                }
            }
            match ui::command::handle_line_with_levels(&line, &self.think_levels) {
                Some(intent) => self.apply_intent(intent),
                None => self.send_prompt(&line),
            }
        }
    }

    /// Send a real prompt: lazily create a session, then POST the prompt.
    ///
    /// The REST calls (`create_session` + `post_prompt`) used to run on the UI
    /// thread and blocked rendering / input for the whole round trip. They now
    /// run in a background worker; the request is fired, the optimistic UI state
    /// (user line + busy + streaming reset) is applied immediately, and the
    /// outcome is folded back in by [`Self::poll_send_prompt`] on a later tick.
    /// The streaming reply is consumed from the background SSE reader as before.
    pub fn send_prompt(&mut self, text: &str) {
        // SV-048: submitting a prompt always snaps the viewport back to the tail.
        self.view.scroll.jump_bottom();
        // A new turn means new content: clear a terminal compaction view so
        // `/compact` is allowed again (a still-running operation is kept).
        if matches!(
            self.compact_ui,
            CompactUi::Succeeded { .. }
                | CompactUi::Failed { .. }
                | CompactUi::Cancelled
                | CompactUi::OnlySummary
        ) {
            self.reset_compact_ui();
        }
        // One send at a time (the old synchronous path could never overlap). If a
        // send is still in flight, keep the text and report it rather than
        // creating a second session / interleaving two prompts.
        if self.send.is_some() {
            self.view.composer.set_text(text);
            self.view.toast = Some(("上一条消息正在发送，请稍候".to_string(), Instant::now()));
            return;
        }
        // Optimistic UI: mirror the success-path state mutations immediately so
        // the user line, spinner and fresh-turn stream state appear the instant
        // Enter is pressed (identical field-for-field to the old success branch).
        self.view.transcript.push_user(text);
        self.view.busy = true;
        self.view.busy_since = Some(Instant::now());
        self.view.error_banner = None;
        // New turn: re-arm streaming and forget prior-turn frame ids.
        self.view.stream_suppressed = false;
        self.view.turn_closed = false;
        self.view.stalled = false;
        self.view.phase = None;
        self.view.phase_since = None;
        self.view.last_event_at = Some(Instant::now());
        self.view.tool_counts.clear();
        self.view.tool_seen_calls.clear();
        self.view.tool_running = 0;
        self.view.tool_completed = 0;
        self.view.tool_failed = 0;
        self.view.recent_frame_ids.clear();
        self.view.recent_frame_order.clear();

        // Fire the request on a worker; the UI thread stays responsive. The
        // agent (session binding, or the staged agent for a lazy create) rides
        // along so the turn runs under the custom agent.
        let base = self.bridge_url.clone();
        let known = self.session_id.clone();
        let text = text.to_string();
        let agent = self.agent_for_send();
        let epoch = self.session_epoch;
        // Carry the current model/provider on the prompt so a reused session
        // follows a switched model on the next turn (in-turn stays fixed: the
        // kernel freezes a changed model with a 409 while a turn is busy).
        let (model_id, model_provider) = self.prompt_model_ref();
        // W4b: carry the selected unified reasoning level. `None` = omit the
        // field; an explicit `auto` is still sent as the literal `"auto"`.
        let variant = self.selected_variant.clone();
        let workspace_root = self.workspace_root.clone();
        let worker_workspace = workspace_root.clone();
        let (tx, rx) = mpsc::channel();
        let spawned = std::thread::Builder::new()
            .name("eureka-send".to_string())
            .spawn(move || {
                let _ = tx.send(send_prompt_worker(
                    &base,
                    known.as_deref(),
                    &text,
                    &agent,
                    &model_id,
                    &model_provider,
                    variant.as_deref(),
                    Some(&worker_workspace),
                ));
            });
        match spawned {
            Ok(_) => {
                self.send = Some(SendInflight {
                    rx,
                    epoch,
                    workspace_root,
                })
            }
            Err(e) => {
                let msg = format!("发送失败: {e}");
                self.view.modal.open(&msg);
                self.view
                    .transcript
                    .push_text(&format!("[prompt error] {msg}"));
                self.view.error_banner = Some(msg.clone());
                self.view.toast = Some((msg, Instant::now()));
                self.view.busy = false;
                self.view.busy_since = None;
            }
        }
    }

    /// Drain a completed background prompt send (called every tick). Success
    /// binds the (lazily created) session id; a failure shows the same
    /// modal / banner / toast / `[prompt error]` row the blocking path did and
    /// clears `busy`. Duplicate / stale results are impossible (one send slot).
    fn poll_send_prompt(&mut self) {
        let received = match self.send.as_ref() {
            Some(s) => match s.rx.try_recv() {
                Ok(o) => Some((o, s.epoch, s.workspace_root.clone())),
                Err(TryRecvError::Empty) => None,
                Err(TryRecvError::Disconnected) => Some((
                    SendOutcome::PostFailed {
                        session_id: self.session_id.clone().unwrap_or_default(),
                        agent: self.agent_for_send(),
                        error: "发送线程已断开".to_string(),
                    },
                    s.epoch,
                    s.workspace_root.clone(),
                )),
            },
            None => None,
        };
        let Some((outcome, epoch, inflight_workspace)) = received else { return };
        self.send = None;
        // The human switched / created a session or workspace while the send was
        // in flight: drop the stale result (never resurrect the discarded session,
        // never leak its agent binding or an old-workspace session id into the
        // active workspace). Both epoch and workspace are checked as a double lock.
        if epoch != self.session_epoch
            || !crate::workspace::workspace_matches(
                &self.workspace_root,
                Some(&inflight_workspace),
            )
        {
            return;
        }
        match outcome {
            SendOutcome::Ok { session_id, agent } => {
                self.session_id = Some(session_id.clone());
                self.view.current_session = Some(session_id.clone());
                self.remember_local_session_workspace(&session_id, &inflight_workspace);
                self.adopt_binding(&session_id, &agent);
                self.sync_agent_badge();
                // busy / busy_since / stream state were set optimistically on
                // submit; the turn stays busy until SSE reports it closed.
            }
            SendOutcome::CreateFailed(e) => {
                self.view.modal.open(&format!("建会话失败: {e}"));
                self.view
                    .transcript
                    .push_text(&format!("[prompt error] create_session: {e}"));
                self.view.error_banner = Some(format!("建会话失败: {e}"));
                self.view.toast = Some((format!("建会话失败: {e}"), Instant::now()));
                self.view.busy = false;
                self.view.busy_since = None;
            }
            SendOutcome::PostFailed {
                session_id,
                agent,
                error,
            } => {
                // The session id is real even though the prompt failed (matches
                // the old path, which kept the created session on a post error).
                if !session_id.is_empty() {
                    self.session_id = Some(session_id.clone());
                    self.view.current_session = Some(session_id.clone());
                    self.remember_local_session_workspace(&session_id, &inflight_workspace);
                    self.adopt_binding(&session_id, &agent);
                    self.sync_agent_badge();
                }
                self.view.modal.open(&format!("发送失败: {error}"));
                self.view
                    .transcript
                    .push_text(&format!("[prompt error] {error}"));
                self.view.error_banner = Some(format!("发送失败: {error}"));
                self.view.toast = Some((format!("发送失败: {error}"), Instant::now()));
                self.view.busy = false;
                self.view.busy_since = None;
            }
        }
    }

    // ---- /fork: fork the current session -------------------------------------

    /// Fork the current session and switch to the child. Bare `/fork` is a full
    /// fork (no `messageID`: the kernel forks the whole effective context and
    /// needs no user turn to anchor on); `/fork <messageID>` is an exclusive
    /// fork at that message. Runs on a background worker
    /// (`POST /api/session/:id/fork`); the UI never blocks and no prompt is sent.
    /// Only one fork may be in flight at a time.
    pub fn fork_current_session(&mut self, explicit_message_id: Option<&str>) {
        if self.fork.is_some() {
            self.view.toast = Some(("分叉请求进行中".to_string(), Instant::now()));
            return;
        }
        // The active session is `view.current_session` (set by send / switch /
        // restore). An empty one means Home — nothing to fork.
        let sid = match self.view.current_session.clone() {
            Some(s) if !s.trim().is_empty() => s,
            _ => {
                self.view.toast = Some(("当前没有会话可分叉".to_string(), Instant::now()));
                return;
            }
        };
        // An explicit (non-blank) id is an exclusive fork; bare / blank is a
        // full fork (`None`, body omits `messageID`). This never inspects the
        // transcript: a full fork is valid even when no user turn has landed.
        let mid = explicit_message_id
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(str::to_string);

        let base = self.bridge_url.clone();
        let epoch = self.session_epoch;
        let (tx, rx) = mpsc::channel();
        let sid_worker = sid.clone();
        let spawned = std::thread::Builder::new()
            .name("eureka-fork".to_string())
            .spawn(move || {
                let client = bridge::client::BridgeClient::new(&base);
                let _ = tx.send(client.fork_session(&sid_worker, mid.as_deref()));
            });
        match spawned {
            Ok(_) => {
                self.fork = Some(ForkInflight { rx, epoch });
                self.view.fork_active = true;
                self.view.fork_since = Some(Instant::now());
                self.view.toast = Some(("正在分叉会话...".to_string(), Instant::now()));
            }
            Err(e) => {
                let msg = format!("分叉失败: {e}");
                self.view.modal.open(&msg);
                self.view.error_banner = Some(msg.clone());
                self.view.toast = Some((msg, Instant::now()));
            }
        }
    }

    /// Clear the persistent fork-progress state (status-bar segment). Called on
    /// any fork result and whenever navigation invalidates an in-flight fork so
    /// the segment can never stay stuck on screen.
    fn clear_fork_progress(&mut self) {
        self.view.fork_active = false;
        self.view.fork_since = None;
    }

    /// Drain a completed background fork (called every tick). A stale result
    /// (epoch mismatch — the human switched/created a session meanwhile) is
    /// discarded. Success navigates to the child, silently refreshes the session
    /// list, and reports it; failure shows the reason and leaves the current
    /// session unchanged. The epoch check runs *before* `navigate_session` (which
    /// bumps the epoch).
    fn poll_fork_session(&mut self) {
        let received = match self.fork.as_ref() {
            Some(f) => match f.rx.try_recv() {
                Ok(r) => Some((r, f.epoch)),
                Err(TryRecvError::Empty) => None,
                Err(TryRecvError::Disconnected) => {
                    Some((Err("分叉线程已断开".to_string()), f.epoch))
                }
            },
            None => None,
        };
        let Some((result, epoch)) = received else { return };
        self.fork = None;
        // Any delivered result (success / failure / disconnect) ends the visible
        // fork progress; a stale one is discarded below.
        self.clear_fork_progress();
        if epoch != self.session_epoch {
            return;
        }
        match result {
            Ok(child_id) => {
                self.navigate_session(&child_id);
                // Silent list refresh so the new child shows up (hydrate merges
                // bridge rows into the SSE index without opening a dialog).
                self.start_hydrate_sessions();
                let msg = format!("已分叉会话: {child_id}");
                self.view.modal.open(&msg);
                self.view.toast = Some((msg, Instant::now()));
            }
            Err(e) => {
                let msg = format!("分叉失败: {e}");
                self.view.modal.open(&msg);
                self.view.error_banner = Some(msg.clone());
                self.view.toast = Some((msg, Instant::now()));
            }
        }
    }

    // ---- /compact: human-initiated manual compaction ------------------------

    /// Start (or retry) a human manual compaction via
    /// `POST /api/session/:id/summarize {initiator:"human"}`. Independent of the
    /// tier-gated agent-exposed `compact` capability. Runs on a background
    /// worker; the UI never blocks. The 202 operation then drives a ~1s
    /// `GET .../compaction` poll so the state survives in the status bar.
    ///
    /// Guards:
    /// - `Compacting` → never fire a second POST; show the live operation and
    ///   point at `/compact cancel`.
    /// - `OnlySummary` → refuse with the only-summary message until a new turn.
    pub fn compact_current_session(&mut self) {
        if let CompactUi::Compacting { operation_id, .. } = &self.compact_ui {
            let op = operation_id.as_deref().unwrap_or("(等待 operation_id)");
            self.view.toast = Some((
                format!("压缩进行中（操作 {op}），可用 /compact cancel 终止"),
                Instant::now(),
            ));
            return;
        }
        if self.compact_ui == CompactUi::OnlySummary {
            self.view.toast = Some((
                "只有一份摘要，暂无可压缩内容".to_string(),
                Instant::now(),
            ));
            return;
        }
        // The active session is `view.current_session` (set by send / switch /
        // restore). An empty one means Home — nothing to compact.
        let sid = match self.view.current_session.clone() {
            Some(s) if !s.trim().is_empty() => s,
            _ => {
                self.view.toast = Some(("当前无会话可压缩".to_string(), Instant::now()));
                return;
            }
        };

        let base = self.bridge_url.clone();
        let epoch = self.session_epoch;
        let (tx, rx) = mpsc::channel();
        let sid_worker = sid.clone();
        let spawned = std::thread::Builder::new()
            .name("eureka-compact".to_string())
            .spawn(move || {
                let client = bridge::client::BridgeClient::new(&base);
                let _ = tx.send(client.summarize_manual(&sid_worker));
            });
        match spawned {
            Ok(_) => {
                self.compact_start = Some(rx);
                self.compact_epoch = epoch;
                self.compact_ui = CompactUi::Compacting {
                    operation_id: None,
                    phase: None,
                    upto_seq: None,
                    can_cancel: true,
                };
                self.view.toast = Some(("正在压缩会话...".to_string(), Instant::now()));
                self.sync_compact_status_label();
            }
            Err(e) => {
                let msg = format!("压缩失败: {e}");
                self.compact_ui = CompactUi::Failed { error: msg.clone() };
                self.view.modal.open(&msg);
                self.view.error_banner = Some(msg.clone());
                self.view.toast = Some((msg, Instant::now()));
                self.sync_compact_status_label();
            }
        }
    }

    /// `/compact cancel` — terminate the active operation. Only valid while an
    /// operation is `Compacting` and carries a concrete `operation_id`.
    pub fn cancel_current_compaction(&mut self) {
        let op = match &self.compact_ui {
            CompactUi::Compacting {
                operation_id: Some(id),
                ..
            } if !id.trim().is_empty() => id.clone(),
            CompactUi::Compacting { .. } => {
                self.view.toast = Some((
                    "压缩操作尚未返回 operation_id，无法终止".to_string(),
                    Instant::now(),
                ));
                return;
            }
            _ => {
                self.view.toast = Some(("当前没有可终止的压缩".to_string(), Instant::now()));
                return;
            }
        };
        let Some(sid) = self
            .view
            .current_session
            .clone()
            .filter(|s| !s.trim().is_empty())
        else {
            self.view.toast = Some(("当前无会话可终止".to_string(), Instant::now()));
            return;
        };
        let base = self.bridge_url.clone();
        let (tx, rx) = mpsc::channel();
        let op_worker = op.clone();
        let spawned = std::thread::Builder::new()
            .name("eureka-compact-cancel".to_string())
            .spawn(move || {
                let client = bridge::client::BridgeClient::new(&base);
                let _ = tx.send(client.cancel_compaction(&sid, &op_worker));
            });
        match spawned {
            Ok(_) => {
                self.compact_cancel = Some(rx);
                self.view.toast = Some((format!("正在终止压缩（{op}）..."), Instant::now()));
            }
            Err(e) => {
                self.view.toast = Some((format!("终止失败: {e}"), Instant::now()));
            }
        }
    }

    /// `/compact summary` — open the last applied summary in a modal.
    pub fn show_compaction_summary(&mut self) {
        match &self.compact_ui {
            CompactUi::Succeeded {
                summary: Some(s), ..
            } if !s.trim().is_empty() => self.view.modal.open(s),
            CompactUi::Succeeded { .. } => {
                self.view.toast = Some(("该次压缩未返回摘要文本".to_string(), Instant::now()));
            }
            _ => {
                self.view.toast = Some(("暂无压缩摘要".to_string(), Instant::now()));
            }
        }
    }

    /// Drain background compaction start / poll / cancel work and drive the
    /// ~1s `GET .../compaction` poll while an operation is `Compacting`. A stale
    /// result (epoch mismatch — the human switched/created a session meanwhile)
    /// is discarded. The current session is never changed by a compaction.
    fn poll_compact_session(&mut self) {
        // 1) Fold a completed start POST.
        if let Some(rx) = self.compact_start.as_ref() {
            match rx.try_recv() {
                Ok(result) => {
                    self.compact_start = None;
                    if self.compact_epoch != self.session_epoch {
                        return;
                    }
                    self.fold_compact_start(result);
                }
                Err(TryRecvError::Empty) => {}
                Err(TryRecvError::Disconnected) => {
                    self.compact_start = None;
                    if self.compact_epoch == self.session_epoch {
                        self.compact_ui = CompactUi::Failed {
                            error: "压缩线程已断开".to_string(),
                        };
                    }
                }
            }
        }
        // 2) Fold a completed cancel POST.
        if let Some(rx) = self.compact_cancel.as_ref() {
            match rx.try_recv() {
                Ok(result) => {
                    self.compact_cancel = None;
                    match result {
                        Ok(()) => {
                            self.compact_ui = CompactUi::Cancelled;
                            self.view.toast = Some((
                                "压缩已终止（可 /compact 重试）".to_string(),
                                Instant::now(),
                            ));
                        }
                        Err(e) => {
                            self.view.toast =
                                Some((format!("终止失败: {e}"), Instant::now()));
                        }
                    }
                }
                Err(TryRecvError::Empty) => {}
                Err(TryRecvError::Disconnected) => {
                    self.compact_cancel = None;
                }
            }
        }
        // 3) Fold a completed GET poll.
        if let Some(rx) = self.compact_poll.as_ref() {
            match rx.try_recv() {
                Ok(result) => {
                    self.compact_poll = None;
                    if self.compact_epoch == self.session_epoch {
                        self.fold_compaction_status(result);
                    }
                }
                Err(TryRecvError::Empty) => {}
                Err(TryRecvError::Disconnected) => {
                    self.compact_poll = None;
                }
            }
        }
        // 4) While compacting (and the start POST has resolved), poll every ~1s.
        if matches!(self.compact_ui, CompactUi::Compacting { .. })
            && self.compact_start.is_none()
            && self.compact_poll.is_none()
            && self
                .compact_last_poll
                .map(|t| t.elapsed() >= Duration::from_secs(1))
                .unwrap_or(true)
        {
            self.spawn_compaction_poll();
        }
        self.sync_compact_status_label();
    }

    /// Fold a completed `summarize` outcome (202 / 200 / 409).
    fn fold_compact_start(&mut self, result: Result<bridge::client::SummarizeOutcome, String>) {
        use bridge::client::SummarizeOutcome;
        match result {
            Ok(SummarizeOutcome::Accepted(op)) => {
                self.compact_ui = compacting_from(op, true);
                self.compact_last_poll = Some(Instant::now());
                self.view.toast = Some(("正在压缩会话...".to_string(), Instant::now()));
            }
            Ok(SummarizeOutcome::OnlySummary) => {
                self.compact_ui = CompactUi::OnlySummary;
                self.view.toast = Some((
                    "只有一份摘要，暂无可压缩内容".to_string(),
                    Instant::now(),
                ));
            }
            Ok(SummarizeOutcome::Busy(op)) => {
                self.compact_ui = compacting_from(op, true);
                self.compact_last_poll = Some(Instant::now());
                self.view.toast = Some((
                    "压缩进行中（可用 /compact cancel 终止）".to_string(),
                    Instant::now(),
                ));
            }
            Err(e) => {
                self.compact_ui = CompactUi::Failed { error: e.clone() };
                let msg = format!("压缩失败: {e}");
                self.view.modal.open(&msg);
                self.view.error_banner = Some(msg.clone());
                self.view.toast = Some((msg, Instant::now()));
            }
        }
    }

    /// Fold a completed `GET .../compaction` snapshot into the persistent state.
    fn fold_compaction_status(
        &mut self,
        result: Result<bridge::client::CompactionStatus, String>,
    ) {
        let status = match result {
            Ok(s) => s,
            Err(e) => {
                // A transient poll failure must never fabricate a terminal state.
                self.view.toast =
                    Some((format!("压缩状态查询失败: {e}"), Instant::now()));
                return;
            }
        };
        let Some(op) = status.operation else {
            // No operation: only a summary may remain.
            if !status.can_compact {
                self.compact_ui = CompactUi::OnlySummary;
            }
            return;
        };
        match op.state.as_str() {
            "compacting" => {
                if let CompactUi::Compacting {
                    operation_id,
                    phase,
                    upto_seq,
                    can_cancel,
                } = &mut self.compact_ui
                {
                    if !op.operation_id.is_empty() {
                        *operation_id = Some(op.operation_id.clone());
                    }
                    *phase = op.phase.clone();
                    *upto_seq = op.upto_seq;
                    *can_cancel = op.can_cancel;
                }
            }
            "succeeded" => {
                self.compact_ui = CompactUi::Succeeded {
                    upto_seq: op.upto_seq,
                    summary: op.summary.clone(),
                };
                let msg = match op.upto_seq {
                    Some(seq) => format!("会话已压缩至 seq {seq}"),
                    None => "会话已压缩".to_string(),
                };
                self.view.toast = Some((msg, Instant::now()));
            }
            "failed" => {
                let err = op.error.clone().unwrap_or_else(|| "未知错误".to_string());
                self.compact_ui = CompactUi::Failed { error: err.clone() };
                let msg = format!("压缩失败: {err}（可 /compact 重试）");
                self.view.modal.open(&msg);
                self.view.error_banner = Some(msg.clone());
                self.view.toast = Some((msg, Instant::now()));
            }
            "cancelled" => {
                self.compact_ui = CompactUi::Cancelled;
                self.view.toast = Some((
                    "压缩已终止（可 /compact 重试）".to_string(),
                    Instant::now(),
                ));
            }
            _ => {}
        }
    }

    /// Fire one background `GET .../compaction` poll.
    fn spawn_compaction_poll(&mut self) {
        let Some(sid) = self
            .view
            .current_session
            .clone()
            .filter(|s| !s.trim().is_empty())
        else {
            return;
        };
        let base = self.bridge_url.clone();
        let (tx, rx) = mpsc::channel();
        let spawned = std::thread::Builder::new()
            .name("eureka-compact-poll".to_string())
            .spawn(move || {
                let client = bridge::client::BridgeClient::new(&base);
                let _ = tx.send(client.get_compaction(&sid));
            });
        if spawned.is_ok() {
            self.compact_poll = Some(rx);
            self.compact_last_poll = Some(Instant::now());
        }
    }

    /// Mirror the persistent compaction state into the status-bar label, and
    /// drive the breathing animation from wall time: only `Compacting` is
    /// "active" and gets a one-shot anchor (set on the first active tick, never
    /// reset while active, so the 300ms/frame rhythm is independent of the tick
    /// rate); every other state clears both. This never touches the compaction
    /// state machine or the `GET .../compaction` poll cadence.
    fn sync_compact_status_label(&mut self) {
        self.view.compact_status = self.compact_ui.status_label();
        if matches!(self.compact_ui, CompactUi::Compacting { .. }) {
            self.view.compact_active = true;
            if self.view.compact_since.is_none() {
                self.view.compact_since = Some(Instant::now());
            }
        } else {
            self.view.compact_active = false;
            self.view.compact_since = None;
        }
    }

    /// Reset compaction tracking on a session switch / new session (a stale
    /// operation belongs to the old session).
    fn reset_compact_ui(&mut self) {
        self.compact_ui = CompactUi::Idle;
        self.compact_start = None;
        self.compact_poll = None;
        self.compact_cancel = None;
        self.compact_last_poll = None;
        self.view.compact_status = None;
        self.view.compact_active = false;
        self.view.compact_since = None;
    }

    /// The agent to send with for the next prompt. For an existing session it is
    /// that session's binding; for a not-yet-created session it is the staged
    /// pending agent (default `eureka`). Never empty.
    fn agent_for_send(&self) -> String {
        match &self.view.current_session {
            Some(_) => self.effective_binding(),
            None => self
                .pending_agent
                .clone()
                .filter(|a| !a.trim().is_empty())
                .unwrap_or_else(|| "eureka".to_string()),
        }
    }

    /// Mirror the agent that actually carried the create/prompt request into the
    /// local binding map, and clear any staged agent (it has now been consumed).
    fn adopt_binding(&mut self, session_id: &str, agent: &str) {
        let a = agent.trim();
        self.pending_agent = None;
        if a.is_empty() || a == "eureka" {
            self.session_bindings.remove(session_id);
        } else {
            self.session_bindings
                .insert(session_id.to_string(), a.to_string());
        }
    }

    /// Perform the session-agent bind. Test seam: an override lets unit tests
    /// drive the busy / not-found paths deterministically; production always
    /// calls the real bridge endpoint.
    fn bind_session_agent(&self, sid: &str, agent: &str) -> Result<(), BindAgentError> {
        #[cfg(test)]
        {
            if let Some(r) = &self.bind_result_override {
                return r.clone();
            }
        }
        self.client.bind_agent(sid, agent).map(|_| ())
    }

    /// Root-only: submit the current pending decision to the bridge.
    ///
    /// Product route decision channel = a governance `question_card`
    /// (`source == "governance_question"`), replied through
    /// `POST /api/governance/submission/{sid}/reply`. Tool *permission* semantics
    /// do not exist in the product route and are never routed here (they are
    /// dropped, observably, in the event adapter). A legacy kernel `question.*`
    /// pending is tolerated and replied through the question transport.
    pub fn submit_decision(&mut self, decision: &str) {
        let pending = match self.view.pending.take() {
            Some(p) => p,
            None => return,
        };
        if !self.mode.is_root() {
            self.view.pending = Some(pending);
            self.view.modal.open("spawned 面无裁决入口");
            return;
        }
        if pending.source == "governance_question" {
            if pending.submission_id.is_empty() {
                self.view.pending = Some(pending);
                self.view.modal.open("裁决缺少 submission_id，无法提交");
                return;
            }
            match self.client.reply_submission(
                &pending.submission_id,
                decision,
                None,
                Some(&pending.question_id),
            ) {
                Ok(_) => self
                    .view
                    .modal
                    .open(&format!("裁决已提交: {}", decision_label(decision))),
                Err(e) => {
                    self.view.pending = Some(pending);
                    self.view.modal.open(&format!("裁决提交失败: {e}"));
                }
            }
            return;
        }
        // Legacy kernel `question.*` pending.
        let answers = vec![vec![decision.to_string()]];
        match self
            .client
            .reply_question(&pending.session_id, &pending.request_id, &answers)
        {
            Ok(_) => self.view.modal.open(&format!("裁决已提交: {decision}")),
            Err(e) => {
                self.view.pending = Some(pending);
                self.view.modal.open(&format!("裁决提交失败: {e}"));
            }
        }
    }

    /// Close a modal list and activate the selected row (Enter). The action
    /// depends on which catalogue the list represents.
    pub fn on_modal_list_accept(&mut self) {
        let entry = self.view.modal.list_selected_entry();
        let mode = self.list_mode;
        match entry {
            Some(entry) => {
                self.view.modal.close();
                match mode {
                    ListMode::Sessions => self.switch_session(&entry.id),
                    ListMode::Models => self.remember_model(&entry.id),
                    // Live list: accepting a row binds the active session.
                    ListMode::Agents => self.apply_agent_set(&entry.id),
                    // Trial-static fallback: remember only, never a fake bind.
                    ListMode::AgentsStatic => self.remember_agent(&entry.id),
                }
            }
            None => self.view.modal.close(),
        }
    }

    /// `/models`: open the **trial-static** model catalogue. No private file is
    /// read and no key is printed; the list is descriptive only.
    pub fn open_models(&mut self) {
        let entries = ui::modal::static_model_entries(self.selected_model.as_deref());
        self.list_mode = ListMode::Models;
        self.view.modal.open_list(
            "模型目录（试用期静态：非实时端点，选择仅在界面内记忆，不切换）",
            entries,
        );
    }

    /// Trial-static fallback catalogue (used when `GET /api/agent` fails). Same
    /// caveat as the model catalogue: selecting a row only remembers it.
    pub fn open_agents(&mut self) {
        let entries = ui::modal::static_agent_entries(self.selected_agent.as_deref());
        self.list_mode = ListMode::AgentsStatic;
        self.view.modal.open_list(
            "Agent 目录（试用期静态：实时拉取失败，选择仅在界面内记忆，不切换）",
            entries,
        );
    }

    /// Remember a model choice in the UI only — never fakes a live switch.
    fn remember_model(&mut self, name: &str) {
        self.selected_model = Some(name.to_string());
        // Informational selection: silent, no footer toast.
        log_info(&format!(
            "已选择模型: {name}（试用期静态，仅本界面记忆，未切换）"
        ));
    }

    /// Remember an agent choice in the UI only — never fakes a live switch.
    fn remember_agent(&mut self, name: &str) {
        self.selected_agent = Some(name.to_string());
        // Informational selection: silent, no footer toast.
        log_info(&format!(
            "已选择 agent: {name}（试用期静态，仅本界面记忆，未切换）"
        ));
    }

    // ---- f45 P13: custom-agent binding (per session) -----------------------

    /// The agent the active session is bound to; unbound resolves to `eureka`.
    pub fn effective_binding(&self) -> String {
        self.view
            .current_session
            .as_deref()
            .and_then(|sid| self.session_bindings.get(sid))
            .filter(|id| !id.trim().is_empty())
            .cloned()
            .unwrap_or_else(|| "eureka".to_string())
    }

    /// Recompute the composer badge from the active session's binding. A missing
    /// entry or the literal `eureka` clears the badge; a custom agent shows
    /// `agent <id>`.
    fn sync_agent_badge(&mut self) {
        let custom = self
            .view
            .current_session
            .as_deref()
            .and_then(|sid| self.session_bindings.get(sid))
            .filter(|id| !id.trim().is_empty() && id.as_str() != "eureka")
            .cloned();
        // Snapshot the optional metadata before mutating `self.view` (avoids
        // holding a borrow of `self.agent_infos` across the field writes).
        let meta = custom
            .as_deref()
            .and_then(|id| self.agent_infos.get(id))
            .map(|info| (info.model.clone(), info.variant.clone()));
        self.view.agent_label = custom;
        match meta {
            Some((model, variant)) => {
                self.view.agent_model = model;
                self.view.agent_variant = variant;
            }
            None => {
                self.view.agent_model = None;
                self.view.agent_variant = None;
            }
        }
    }

    /// `/agent` / `/agent info`: report the active session's binding (plus any
    /// staged agent for the next session).
    fn apply_agent_info(&mut self) {
        let current = self.effective_binding();
        let sid = self
            .view
            .current_session
            .clone()
            .unwrap_or_else(|| "(未选择会话)".to_string());
        let tail = if current == "eureka" {
            "eureka（未套皮）".to_string()
        } else {
            current
        };
        let pending = self
            .pending_agent
            .as_deref()
            .map(|a| format!("\n暂存代理（下一会话）: {a}"))
            .unwrap_or_default();
        self.view.modal.open(&format!(
            "会话 {sid} 当前代理: {tail}{pending}\n\n/agent list 查看 · /agent set <id> 套皮 · /agent off 解绑"
        ));
    }

    /// `/agent list` (and `/agents` alias): fetch the live catalogue from
    /// `GET /api/agent`. On failure, fall back (non-blocking) to the trial-static
    /// catalogue with the reason surfaced — never an error-only dialog.
    fn apply_agent_list(&mut self) {
        match self.client.list_agents() {
            Ok(list) => {
                for a in &list.agents {
                    self.agent_infos.insert(a.id.clone(), a.clone());
                }
                if list.agents.is_empty() {
                    let mut msg = "代理列表为空（GET /api/agent）".to_string();
                    if !list.errors.is_empty() {
                        msg.push_str(&format!(
                            "\n非法条目 {} 个:\n  {}",
                            list.errors.len(),
                            list.errors.join("\n  ")
                        ));
                    }
                    msg.push_str("\n\n/agent set <id> 可手动绑定（需真实端点可用）");
                    self.view.modal.open(&msg);
                    return;
                }
                let current = self.effective_binding();
                let entries: Vec<ListEntry> = list
                    .agents
                    .iter()
                    .map(|a| agent_entry(a, &current))
                    .collect();
                let mut header = "代理列表[实时]（↑↓ 选择 · Enter 绑定 · Esc 关闭）".to_string();
                if !list.errors.is_empty() {
                    let preview: Vec<String> = list.errors.iter().take(3).cloned().collect();
                    header.push_str(&format!(
                        "\n  ! 非法条目 {} 个已排除: {}",
                        list.errors.len(),
                        preview.join("; ")
                    ));
                }
                self.list_mode = ListMode::Agents;
                self.view.modal.open_list(&header, entries);
            }
            Err(e) => {
                let msg = format!("代理拉取失败（已回退静态目录）: {e}");
                self.view.error_banner = Some(msg.clone());
                self.view.toast = Some((msg, Instant::now()));
                self.open_agents();
            }
        }
    }

    /// Refresh `agent_infos` for one id (best-effort, non-fatal) so the badge can
    /// show a locked model / variant. No-op when already cached or `eureka`.
    fn ensure_agent_meta(&mut self, agent: &str) {
        if agent == "eureka" || self.agent_infos.contains_key(agent) {
            return;
        }
        if let Ok(list) = self.client.list_agents() {
            for a in list.agents {
                self.agent_infos.insert(a.id.clone(), a);
            }
        }
    }

    /// `/agent set <id>`: bind the active session through the real bridge
    /// endpoint. Frozen while a turn runs (V3: busy -> 409). With no session yet,
    /// stage the agent so the lazy create carries it (`create_session_body_v2`).
    fn apply_agent_set(&mut self, agent: &str) {
        let agent = agent.trim();
        if agent.is_empty() {
            self.view.modal.open("用法: /agent set <id>");
            return;
        }
        if self.view.busy {
            self.view
                .modal
                .open("回合进行中，已冻结（V3）：请等待当前回合结束后再 /agent set");
            return;
        }
        let Some(sid) = self.view.current_session.clone() else {
            // Not-yet-created session: stage the agent for the lazy create.
            if agent == "eureka" {
                self.pending_agent = None;
                self.view.modal.open(
                    "未选择会话：已是 eureka（首条消息将创建会话）",
                );
            } else {
                self.pending_agent = Some(agent.to_string());
                self.view.modal.open(&format!(
                    "未选择会话：已暂存代理 {agent}，首条消息将以该代理创建会话（/new 重置为 eureka）"
                ));
            }
            return;
        };
        match self.bind_session_agent(&sid, agent) {
            Ok(()) => {
                self.ensure_agent_meta(agent);
                if agent == "eureka" {
                    self.session_bindings.remove(&sid);
                    self.view.modal.open("已解绑代理（eureka）");
                } else {
                    self.session_bindings.insert(sid.clone(), agent.to_string());
                    self.view.modal.open(&format!("已切换代理: {agent}"));
                }
                self.sync_agent_badge();
            }
            Err(BindAgentError::Busy(_)) => {
                self.view.modal.open(
                    "回合进行中，已冻结（V3）：请等待当前回合结束后再切换代理",
                );
            }
            Err(err) => {
                self.view.modal.open(&format!("切换代理失败: {err}"));
            }
        }
    }

    /// `/agent off`: unbind back to `eureka` via `{agent:"eureka"}`. Frozen while
    /// a turn runs (V3).
    fn apply_agent_off(&mut self) {
        if self.view.busy {
            self.view
                .modal
                .open("回合进行中，已冻结（V3）：请等待当前回合结束后再 /agent off");
            return;
        }
        let Some(sid) = self.view.current_session.clone() else {
            if self.pending_agent.take().is_some() {
                self.view.modal.open("已清除暂存代理（eureka）");
            } else {
                self.view.modal.open("未选择会话：当前没有可解绑的代理");
            }
            return;
        };
        match self.bind_session_agent(&sid, "eureka") {
            Ok(()) => {
                self.session_bindings.remove(&sid);
                self.sync_agent_badge();
                self.view.modal.open("已解绑代理（eureka）");
            }
            Err(BindAgentError::Busy(_)) => {
                self.view.modal.open(
                    "回合进行中，已冻结（V3）：请等待当前回合结束后再 /agent off",
                );
            }
            Err(err) => {
                self.view.modal.open(&format!("解绑代理失败: {err}"));
            }
        }
    }

    /// Called after an Esc / Ctrl-C dismissal. Always drops a staged action so a
    /// cancelled confirm can never fire later, even if a lower layer remains.
    pub fn after_modal_dismiss(&mut self) {
        self.pending_confirm = None;
    }

    /// Resolve a confirm dialog. `None` means the popup was informational.
    ///
    /// f48 E1: a root quit dialog returns `QuitCurrent` / `QuitSystem` / `No`;
    /// `Yes` remains the opt-in for binary dialogs (retarget, legacy staged
    /// actions). `QuitSystem` is the **only** path that calls the system-quit
    /// handler, and the handler never kills (it only asks the Electron control
    /// endpoint; failure falls back to closing the current TUI).
    pub fn on_modal_confirm(&mut self, choice: Option<ConfirmChoice>) {
        let action = self.pending_confirm.take();
        match (choice, action) {
            (Some(ConfirmChoice::QuitCurrent), _) => self.quit(),
            (Some(ConfirmChoice::QuitSystem), _) => self.execute_system_quit(),
            (Some(ConfirmChoice::Yes), Some(ConfirmAction::QuitCurrent)) => self.quit(),
            (Some(ConfirmChoice::Yes), Some(ConfirmAction::QuitSystem)) => {
                self.execute_system_quit()
            }
            (Some(ConfirmChoice::Yes), Some(ConfirmAction::Retarget(url))) => self.do_retarget(&url),
            // Safe side (`No`) or informational popup: never act.
            _ => {}
        }
    }

    /// Unified quit entry (f48 E1) shared by `/quit`, Ctrl-Q, Ctrl-D (empty),
    /// leader-q and the bare `quit`/`exit`/`:q` input.
    ///
    /// - Root / RootGui (`decision::root_spawned::can_decide == true`): open a
    ///   safe two-way confirm `[只关当前 TUI / 彻底关 eureka 系统 / 取消]`
    ///   (default `No`).
    /// - Spawned / machine: **no system-exit option** and no control-client
    ///   call — just close the current TUI.
    pub fn request_quit(&mut self) {
        if decision::root_spawned::can_decide(self.mode) {
            self.pending_confirm = Some(ConfirmAction::QuitCurrent);
            self.view.modal.open_confirm_choices(
                "退出：只关当前 TUI（eureka 后端继续）还是彻底关 eureka 系统（由 Electron 执行）？默认 No（安全侧），←→ 选择后 Enter 执行",
                &[
                    ConfirmChoice::QuitCurrent,
                    ConfirmChoice::QuitSystem,
                    ConfirmChoice::No,
                ],
                ConfirmChoice::No,
            );
        } else {
            // No decision authority: never expose a system-exit option.
            self.pending_confirm = None;
            self.quit();
        }
    }

    /// `Intent::QuitSystem`: only a root surface may ask the system to quit;
    /// spawned degrades to closing the current TUI (never kills).
    fn request_system_quit(&mut self) {
        if decision::root_spawned::can_decide(self.mode) {
            self.execute_system_quit();
        } else {
            self.quit();
        }
    }

    /// Install a test/custom system-quit handler (avoids a live endpoint).
    pub fn set_system_quit_handler(&mut self, handler: Box<dyn Fn() -> Result<(), String>>) {
        self.system_quit_handler = Some(handler);
    }

    /// Default production handler: E2 control client (env/descriptor →
    /// `POST /control/system-quit`). **Failure is honest and never kills.**
    fn default_system_quit() -> Result<(), String> {
        crate::control::client::from_process_env()
            .and_then(|d| crate::control::client::request_system_quit(&d))
            .map_err(|e| e.to_string())
    }

    /// Run the system-quit handler. On success the Electron side owns the
    /// shutdown (this TUI just closes). On failure we **do not kill** anything:
    /// surface an honest toast and close only the current TUI (FC12).
    fn execute_system_quit(&mut self) {
        let result = match self.system_quit_handler.as_ref() {
            Some(handler) => handler(),
            None => Self::default_system_quit(),
        };
        match result {
            Ok(()) => self.quit(),
            Err(e) => {
                let msg = format!(
                    "系统退出未完成：{e}（未触碰后端，仅关闭当前 TUI）"
                );
                self.view.toast = Some((msg.clone(), Instant::now()));
                log_info(&msg);
                self.quit();
            }
        }
    }

    /// Stage `/retarget` behind a confirm dialog (safe default = No).
    fn request_confirm_retarget(&mut self, url: &str) {
        self.pending_confirm = Some(ConfirmAction::Retarget(url.to_string()));
        self.view.modal.open_confirm(&format!(
            "切换桥目标到 {url}？默认 No（安全侧），←→ 选择 Yes 后 Enter 执行"
        ));
    }

    fn do_retarget(&mut self, url: &str) {
        match surface::retarget::retarget(&mut self.client, url) {
            Ok(()) => {
                self.bridge_url = url.to_string();
                self.view.modal.open("已切换桥目标（旧桥任务保留）");
            }
            Err(e) => self.view.modal.open(&format!("retarget 失败: {e}")),
        }
    }

    pub fn apply_intent(&mut self, intent: ui::command::Intent) {
        use ui::command::Intent;
        match intent {
            Intent::Help => {
                let help = self.help_text();
                self.view.modal.open(&help);
            }
            Intent::QuitCurrent => self.request_quit(),
            Intent::QuitSystem => self.request_system_quit(),
            Intent::Clear => self.view.composer.clear(),
            Intent::SetMode(arg) => {
                self.view.modal.open(&format!(
                    "{}（显示切换，不改变实际 SurfaceMode）",
                    ui::modal::mode_text(arg)
                ));
            }
            Intent::ModeInfo => self.show_gov_mode(),
            Intent::SetGovMode(mode) => self.request_gov_mode(mode),
            Intent::SetThink(level) => self.apply_think(&level),
            Intent::Retarget(url) => self.request_confirm_retarget(&url),
            Intent::NewSession => self.create_new_session(),
            Intent::ListSessions => self.refresh_sessions(),
            Intent::SwitchSession(target) => self.switch_session(&target),
            Intent::ForkSession(arg) => self.fork_current_session(arg.as_deref()),
            Intent::CompactSession => self.compact_current_session(),
            Intent::CompactCancel => self.cancel_current_compaction(),
            Intent::CompactSummary => self.show_compaction_summary(),
            Intent::SetTheme(arg) => match ui::theme::Theme::parse(&arg) {
                Some(t) => self.set_theme(t),
                None => self.view.modal.open(&format!(
                    "未知主题: {arg}（可用 solarized | light）"
                )),
            },
            Intent::AgentInfo => self.apply_agent_info(),
            Intent::AgentList => self.apply_agent_list(),
            Intent::SetAgent(id) => self.apply_agent_set(&id),
            Intent::AgentOff => self.apply_agent_off(),
            Intent::WorkspaceInfo => self.show_workspace(),
            Intent::SetWorkspace(path) => self.set_workspace(&path),
            Intent::Error(err) => self.view.modal.open(&err.message()),
        }
    }

    /// Bare `/workspace`: show the current workspace root (visible modal).
    pub fn show_workspace(&mut self) {
        self.view
            .modal
            .open(&format!("当前工程仓: {}", self.workspace_root));
    }

    /// `/workspace <path>`: switch the active workspace root when `path` is an
    /// existing absolute directory; otherwise report an error and keep the old
    /// root. On success: status-bar cwd, `@` index root, session list/hydration
    /// reset & refetch for the new workspace, and local index filter refresh.
    /// Not persisted across restarts.
    pub fn set_workspace(&mut self, path: &str) {
        let trimmed = path.trim();
        let candidate = std::path::Path::new(trimmed);
        if trimmed.is_empty() || !candidate.is_absolute() || !candidate.is_dir() {
            let msg = format!(
                "工程仓切换失败: {trimmed}（需为存在的绝对路径；当前保持 {}）",
                self.workspace_root
            );
            self.view.modal.open(&msg);
            self.view.toast = Some((msg, Instant::now()));
            return;
        }
        self.workspace_root = trimmed.to_string();
        self.view.workspace_root = trimmed.to_string();
        self.view.cwd = crate::workspace::workspace_basename(&self.workspace_root);
        // Invalidate in-flight session mutations for the old workspace: bump the
        // epoch so stale send/fork results are discarded, and drop the send slot
        // (clearing the optimistic busy spinner it set) so an old repo's create
        // can never be bound/labelled into the new workspace.
        self.session_epoch = self.session_epoch.wrapping_add(1);
        if self.send.take().is_some() {
            self.view.busy = false;
            self.view.busy_since = None;
            self.view.phase = None;
            self.view.phase_since = None;
            self.view.stalled = false;
        }
        // Drop any in-flight hydration for the old workspace, reset the display
        // list, rebuild the `@` completion index for the new root, and re-hydrate.
        self.sessions_hydrate = None;
        self.view.session_catalog = None;
        self.view.sessions_list.clear();
        self.file_complete.handle = None;
        self.file_complete.root = None;
        self.file_complete.reset();
        self.prewarm_file_index();
        // Local index filter refresh: emit only rows matching the new workspace.
        self.view.sessions_list = self.merged_session_list();
        bridge::event_adapter::rebuild_cluster(&mut self.view, &self.workspace_root);
        self.start_hydrate_sessions();
        let msg = format!("已切换工程仓: {}", self.workspace_root);
        self.view.modal.open(&msg);
        self.view.toast = Some((msg, Instant::now()));
    }

    pub fn set_cluster(&mut self, rows: &[ui::cluster_tree::SessionRef]) {
        self.view.cluster = ui::cluster_tree::ClusterTree::build(rows);
    }

    // ---- W7M-F: governance tier (贤者/指挥/议会/疯狂) ------------------------------

    /// Read the current governance tier (`GET /api/governance/mode`). `silent`
    /// is used for the one-shot startup load (no modal on failure). The token is
    /// never involved in a GET and is never printed.
    pub fn refresh_gov_mode(&mut self, silent: bool) {
        match self.client.get_governance_mode() {
            Ok(raw) => match bridge::client::parse_mode_label(&raw) {
                Some(label) => {
                    self.view.gov_mode = Some(label.clone());
                    if !silent {
                        self.view.modal.open(&format!(
                            "当前档位: {label}\n\n切换: /mode sage | command | council | madness\n（适配桥 UI 通道 · 贤者/指挥/议会/疯狂）"
                        ));
                    }
                }
                None => {
                    if !silent {
                        self.view.modal.open("读取档位失败: 响应无法解析");
                    }
                }
            },
            Err(e) => {
                if !silent {
                    self.view.modal.open(&format!("读取档位失败: {e}"));
                }
            }
        }
    }

    /// Bare `/mode`: show the current tier and how to switch.
    pub fn show_gov_mode(&mut self) {
        self.refresh_gov_mode(false);
    }

    /// `/mode sage|command|council|madness`: switch via the bridge UI channel. The
    /// `X-Eureka-Mode-Token` header is required by the bridge; without it the
    /// switch is refused with a clear, actionable message (never a silent no-op).
    pub fn request_gov_mode(&mut self, mode: ui::command::GovMode) {
        let Some(token) = bridge::client::resolve_mode_token() else {
            self.view.modal.open(
                "无权限切换档位：缺少 X-Eureka-Mode-Token。\n请通过 Cherry UI 的档位开关切换（UI 为唯一模式通道）。",
            );
            return;
        };
        match self.client.set_governance_mode(mode.wire(), &token) {
            Ok(raw) => {
                let label = bridge::client::parse_mode_label(&raw)
                    .unwrap_or_else(|| mode.label().to_string());
                self.view.gov_mode = Some(label.clone());
                self.view
                    .modal
                    .open(&format!("档位已切换: {label}（贤者 / 指挥 / 议会 / 疯狂）"));
            }
            Err(e) => self.view.modal.open(&format!("档位切换失败: {e}")),
        }
    }

    /// Cycle to the next tier (best-effort; used by a shortcut if wired later).
    pub fn cycle_gov_mode(&mut self) {
        let cur = self.view.gov_mode.as_deref().unwrap_or("贤者");
        let next = match ui::command::GovMode::parse(cur) {
            Some(g) => g.next(),
            None => ui::command::GovMode::Sage,
        };
        self.request_gov_mode(next);
    }

    /// Decision entry point. A spawned surface has no decision path at all; only
    /// a root surface reaches the reply router (still [V6]-gated; does not
    /// actually submit in Phase 1).
    pub fn try_decide(&mut self, request_id: &str, decision: &str) -> Result<(), String> {
        if !decision::root_spawned::can_decide(self.mode) {
            return Err("E_NOT_ROOT: spawned surface has no decision entry".to_string());
        }
        decision::reply::submit_reply(self.mode, request_id, decision)
    }

    fn help_text(&self) -> String {
        let mut s = String::from("命令: ");
        for (i, spec) in ui::command::COMMAND_TABLE.iter().enumerate() {
            if i > 0 {
                s.push_str("  ");
            }
            s.push_str(spec.usage);
        }
        s.push_str(
            "\n\nleader (Ctrl+X): h 帮助 · s 会话 · n 新建 · t 主题 · p 面板 · e 更多历史 · r 重试历史 · q 退出 · ? 键位 · Esc 取消",
        );
        s.push_str(
            "\n\n输入: Enter 发送 · Ctrl-J/Shift-Enter 换行 · Ctrl-A/E 行首尾 · Ctrl-W 删词 · Ctrl-U/K 删到行首/尾 · Ctrl-C 清空",
        );
        s.push_str(
            "\n\n视图: ↑↓ 滚动 · PgUp/PgDn 翻页 · Ctrl-Home/End 顶/底 · Ctrl-B 侧栏 · Ctrl-P 命令面板 · Ctrl-T 主题 · Ctrl-Alt-K 键位表",
        );
        s.push_str("\n\n搜索: Ctrl-F 打开底部搜索行 · /find <文本> 等价入口 · Enter/n 下一个 · N 上一个 · Esc 关闭并回到原滚动位");
        s.push_str("\n\n退出: Ctrl-Q / leader q / Ctrl-D(空输入) · Esc 关闭本帮助（↑↓/PgUp/PgDn 滚动）");
        s.push_str("\n代理(套皮): /agent info|list(实时)|set <id>|off（/agents 为 list 别名；回合进行中冻结）");
        s.push_str("\n静态目录(试用期静态): /models 模型（仅界面内记忆，不切换）");
        s
    }

    #[cfg(test)]
    pub fn force_mode_for_test(&mut self, mode: decision::mode::SurfaceMode) {
        self.mode = mode;
        self.view.mode_label = mode_label_for(mode);
    }
}

fn mode_label_for(mode: decision::mode::SurfaceMode) -> String {
    match mode {
        decision::mode::SurfaceMode::Root => "ROOT · 可裁决".to_string(),
        decision::mode::SurfaceMode::RootGui => "ROOT · 可裁决 (GUI)".to_string(),
        decision::mode::SurfaceMode::Spawned => {
            "SPAWNED · 无裁决通道（裁决请到 root 面）".to_string()
        }
    }
}

/// User-facing label for a governance decision value (`allow`/`deny`). The wire
/// values stay `allow`/`deny`; the UI speaks 通过/否决 (问询/裁决 vocabulary).
fn decision_label(decision: &str) -> &'static str {
    match decision {
        "allow" => "通过",
        "deny" => "否决",
        _ => "已提交",
    }
}

/// Best-effort git branch label read from `.git/HEAD` (read-only, no subprocess).
fn read_branch() -> String {
    std::fs::read_to_string(".git/HEAD")
        .ok()
        .map(|s| {
            let s = s.trim();
            if let Some(r) = s.strip_prefix("ref: ") {
                r.rsplit('/').next().unwrap_or(r).to_string()
            } else {
                s.chars().take(7).collect()
            }
        })
        .unwrap_or_default()
}

/// Truncate a session id for display fallback (ids can be long `ses_...`).
fn short_id(id: &str) -> String {
    let gs: Vec<&str> = unicode_segmentation::UnicodeSegmentation::graphemes(id, true).collect();
    if gs.len() <= 10 {
        id.to_string()
    } else {
        let s: String = gs[..8].concat();
        format!("{s}…")
    }
}

/// Display title for a session row: the title when present, otherwise a
/// truncated id (so a row is never blank).
fn display_title(s: &SessionInfo) -> String {
    if !s.title.trim().is_empty() {
        s.title.trim().to_string()
    } else {
        short_id(&s.id)
    }
}

/// Whether a list row is the current session. Catalog rows match by kernel id,
/// catalog id or operation id; a missing current session never matches.
fn row_is_current(s: &SessionInfo, current: Option<&str>) -> bool {
    let Some(cur) = current else {
        return false;
    };
    s.id == cur
        || s.agent_session_id.as_deref() == Some(cur)
        || s.catalog_id.as_deref() == Some(cur)
}

/// One row of the live custom-agent list. `id` is the bind payload; the label
/// carries optional description / mode / model / variant and a current marker.
fn agent_entry(a: &AgentInfo, current: &str) -> ListEntry {
    let cur = a.id == current;
    let marker = if cur { ">" } else { " " };
    let mut meta: Vec<String> = Vec::new();
    if !a.mode.is_empty() {
        meta.push(a.mode.clone());
    }
    if let Some(m) = a.model.as_deref().map(str::trim).filter(|m| !m.is_empty()) {
        meta.push(format!("model:{m}"));
    }
    if let Some(v) = a.variant.as_deref().map(str::trim).filter(|v| !v.is_empty()) {
        meta.push(format!("variant:{v}"));
    }
    let mut suffix = String::new();
    if !meta.is_empty() {
        suffix.push_str(&format!(" [{}]", meta.join(" · ")));
    }
    if cur {
        suffix.push_str("  (当前)");
    }
    let desc = a.description.trim();
    let desc = if desc.is_empty() || desc == a.id {
        String::new()
    } else {
        let mut it = unicode_segmentation::UnicodeSegmentation::graphemes(desc, true);
        let brief: String = it.by_ref().take(40).collect();
        if it.next().is_some() {
            format!(" — {brief}…")
        } else {
            format!(" — {brief}")
        }
    };
    ListEntry {
        id: a.id.clone(),
        label: format!("{marker}{}{desc}{suffix}", a.id),
    }
}

/// Merge bridge session rows into the local index keyed by id. Only rows whose
/// `workspace_root` strictly matches `workspace_root` are admitted (missing or
/// mismatched rows are dropped — never shown cross-repo). Deduped by id; a
/// non-empty existing title/parent is never clobbered (title preserved), while
/// a missing title/parent/workspace is filled from the bridge row.
fn merge_session_rows(
    index: &mut std::collections::BTreeMap<String, (Option<String>, String, Option<String>)>,
    rows: Vec<SessionInfo>,
    workspace_root: &str,
) {
    for r in rows {
        if r.id.is_empty() {
            continue;
        }
        if !crate::workspace::workspace_matches(workspace_root, r.workspace_root.as_deref()) {
            continue;
        }
        match index.get_mut(&r.id) {
            Some((parent, label, ws)) => {
                if label.trim().is_empty() && !r.title.trim().is_empty() {
                    *label = r.title.clone();
                }
                if parent.is_none() && r.parent.is_some() {
                    *parent = r.parent.clone();
                }
                if ws.is_none() {
                    *ws = r.workspace_root.clone();
                }
            }
            None => {
                index.insert(
                    r.id.clone(),
                    (r.parent.clone(), r.title.clone(), r.workspace_root.clone()),
                );
            }
        }
    }
}

/// Pure resolution of the model ref carried on the next prompt turn. An explicit
/// non-blank `selected` (trial selection) wins as the model id; otherwise the
/// `EUREKA_TUI_MODEL` env / [`bridge::client::DEFAULT_MODEL`] is used. The
/// provider always comes from the `EUREKA_TUI_PROVIDER` env / default — the same
/// source as session creation. Split out so the preference/trim rules are
/// unit-testable without touching process-global env.
fn resolve_prompt_model(
    selected: Option<&str>,
    model_env: Option<&str>,
    provider_env: Option<&str>,
) -> (String, String) {
    let model = match selected {
        Some(s) if !s.trim().is_empty() => s.trim().to_string(),
        _ => bridge::client::resolve_model(model_env),
    };
    let provider = bridge::client::resolve_provider(provider_env);
    (model, provider)
}

/// Worker body for a background prompt send. Constructs its own REST client (so
/// nothing non-`Send` crosses the thread boundary), lazily creates the session
/// when none is bound, then posts the prompt. Every failure is reported back as
/// data, never panicked. The prompt carries the current `model` (`model_id` /
/// `model_provider`) so a reused session follows a switched model/provider.
fn send_prompt_worker(
    base: &str,
    known_sid: Option<&str>,
    text: &str,
    agent: &str,
    model_id: &str,
    model_provider: &str,
    variant: Option<&str>,
    workspace_root: Option<&str>,
) -> SendOutcome {
    let client = bridge::client::BridgeClient::new(base);
    let agent = {
        let a = agent.trim();
        if a.is_empty() {
            "eureka".to_string()
        } else {
            a.to_string()
        }
    };
    let sid = match known_sid {
        Some(s) if !s.is_empty() => s.to_string(),
        // Lazy create: carry the agent (create_session_body_v2) so a staged
        // custom agent is born with the session; `eureka` keeps the default body.
        _ => {
            let created = if agent == "eureka" {
                client.create_session(workspace_root)
            } else {
                client.create_session_with_agent(&agent, workspace_root)
            };
            match created {
                Ok(s) => s,
                Err(e) => return SendOutcome::CreateFailed(e),
            }
        }
    };
    // Carry the agent AND the current model on the prompt: the turn runs under
    // the custom agent, and a reused session follows the switched model instead
    // of staying locked to the first one. A busy 409 is surfaced, not swallowed.
    match client.post_prompt_with_agent_model_and_variant(
        &sid,
        text,
        Some(&agent),
        Some((model_id, model_provider)),
        variant,
    ) {
        Ok(_) => SendOutcome::Ok {
            session_id: sid,
            agent,
        },
        Err(error) => SendOutcome::PostFailed {
            session_id: sid,
            agent,
            error,
        },
    }
}

pub fn run(args: Vec<String>) -> Result<(), String> {
    let bridge_url = parse_bridge_url(&args);
    let mut app = App::new(bridge_url);
    // D3: assemble the real surface context (root vs spawned) from argv/env and
    // bind the backport listener when this is a spawned child.
    app.surface = surface::protocol::SurfaceContext::from_cli(&args);
    let _ = surface::server::maybe_start(&mut app.surface);
    app.push_banner();
    // Warm the `@` file index in the background so the first `@` never cold-scans.
    app.prewarm_file_index();
    // Startup session-list hydration (bridge proxy). Opt-out via
    // EUREKA_TUI_HYDRATE_SESSIONS=0; a failure silently keeps the SSE index.
    if std::env::var("EUREKA_TUI_HYDRATE_SESSIONS").ok().as_deref() != Some("0") {
        app.start_hydrate_sessions();
    }
    // 7B-1 startup/reopen restore: bind an existing session (opt-in via
    // EUREKA_SESSION_ID) and hydrate its history without clearing the timeline.
    if let Ok(sid) = std::env::var("EUREKA_SESSION_ID") {
        if !sid.trim().is_empty() {
            app.restore_session(sid.trim());
        }
    }
    // Let an orchestrator discover this surface's listener address (opt-in).
    if let Some(path) = std::env::var_os("EUREKA_SURFACE_LISTEN_FILE") {
        if let Some(addr) = app.surface.listen_addr.clone() {
            use std::io::Write;
            if let Ok(mut f) = std::fs::File::create(path) {
                let _ = writeln!(f, "{addr}");
            }
        }
    }
    ui::layout::run_terminal(&mut app)
}

pub fn parse_bridge_url(args: &[String]) -> String {
    let mut url = DEFAULT_BRIDGE_URL.to_string();
    let mut i = 0;
    while i < args.len() {
        if args[i] == "--bridge" && i + 1 < args.len() {
            url = args[i + 1].clone();
            i += 2;
            continue;
        }
        if let Some(v) = args[i].strip_prefix("--bridge=") {
            url = v.to_string();
        }
        i += 1;
    }
    url
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::bridge::client::{HistoryPage, HistoryPart};
    use crate::decision::mode::SurfaceMode;

    fn app() -> App {
        App::new("http://127.0.0.1:8770".to_string())
    }

    #[test]
    fn new_assembles_input_and_status_state() {
        let a = app();
        assert!(a.view.composer.is_empty());
        assert!(!a.view.modal.visible);
        assert!(!a.view.mode_label.is_empty());
        // No permission/authorization label exists in the product route.
        assert!(a.view.pending.is_none());
    }

    // ---- F42 7S: in-session search -----------------------------------------

    fn searching_app() -> App {
        let mut a = app();
        a.view.transcript.push_text("alpha beta");
        a.view.transcript.push_text("gamma ALPHA");
        a.view.transcript.push_user("alpha last");
        a
    }

    #[test]
    fn search_incremental_count_and_navigation_wrap_red_first() {
        let mut a = searching_app();
        a.search_open();
        for c in "alpha".chars() {
            a.search_push_char(c);
        }
        let count = a.view.search.count();
        if std::env::var("F42_SEARCH_COUNT_RED").is_ok() {
            assert_eq!(count, 0, "RED: incremental search must find nothing (counterfactual)");
        } else {
            assert_eq!(count, 3, "alpha + ALPHA + alpha across messages: {count}");
            assert_eq!(a.view.search.status_text(), "匹配 1/3");
            assert!(a.search_next());
            assert_eq!(a.view.search.status_text(), "匹配 2/3");
            assert!(a.search_next());
            assert_eq!(a.view.search.status_text(), "匹配 3/3");
            if std::env::var("F42_SEARCH_WRAP_RED").is_ok() {
                a.search_next();
                assert_eq!(
                    a.view.search.status_text(),
                    "匹配 3/3",
                    "RED: n must not wrap to the first match (counterfactual)"
                );
            } else {
                assert!(a.search_next(), "n wraps to the first match");
                assert_eq!(a.view.search.status_text(), "匹配 1/3");
                assert!(a.search_prev(), "N wraps back to the last match");
                assert_eq!(a.view.search.status_text(), "匹配 3/3");
            }
        }
    }

    #[test]
    fn search_no_match_hint_red_first() {
        let mut a = searching_app();
        a.search_find("zzz-not-here");
        if std::env::var("F42_SEARCH_NOMATCH_RED").is_ok() {
            assert_ne!(
                a.view.search.status_text(),
                "无匹配",
                "RED: empty result must not report 无匹配 (counterfactual)"
            );
        } else {
            assert!(a.view.search.matches.is_empty());
            assert_eq!(a.view.search.status_text(), "无匹配");
            assert!(!a.search_next(), "no match -> navigation is a no-op");
        }
    }

    #[test]
    fn search_find_command_opens_search_and_jumps() {
        let mut a = searching_app();
        for c in "/find gamma".chars() {
            a.on_char(c);
        }
        a.submit_current_line();
        assert!(a.view.search.active, "/find must open the search line");
        assert_eq!(a.view.search.query, "gamma");
        assert_eq!(a.view.search.count(), 1);
        // Jumped to the matching logical line (2nd pushed note).
        assert_eq!(a.view.scroll.offset, 1);
        assert!(!a.view.scroll.follow);
    }

    #[test]
    fn search_find_without_argument_shows_usage() {
        let mut a = app();
        for c in "/find".chars() {
            a.on_char(c);
        }
        a.submit_current_line();
        assert!(a.view.modal.visible);
        assert!(a.view.modal.message.contains("用法"), "{}", a.view.modal.message);
    }

    #[test]
    fn search_esc_restores_pre_search_scroll() {
        let mut a = searching_app();
        a.view.scroll.follow = false;
        a.view.scroll.offset = 2;
        a.search_open();
        a.search_push_char('a');
        assert_ne!(a.view.scroll.offset, 2, "search jumps to the first hit");
        a.search_close();
        assert!(!a.view.search.active);
        assert!(!a.view.scroll.follow);
        assert_eq!(a.view.scroll.offset, 2, "Esc must restore the original scroll");
    }

    #[test]
    fn search_uses_width_aware_logical_line_coordinates() {
        let table = "| h0 | h1 | h2 | h3 | h4 | h5 | h6 | h7 | h8 | h9 |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n| 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | needle |";
        let mut a = app();
        a.view.last_width = 40;
        a.view.transcript.append_delta(
            Some("m1"),
            Some("p1"),
            ui::transcript::MsgRole::Assistant,
            ui::transcript::PartKind::Assistant,
            table,
        );
        a.search_find("needle");
        assert_eq!(a.view.search.count(), 1);
        assert_eq!(a.view.search.matches[0].line, 2);
        assert_eq!(a.view.scroll.offset, 2);
        assert!(!a.view.scroll.follow);
    }

    #[test]
    fn search_reaches_10k_rows_red_first() {
        let mut a = app();
        let mut body = String::new();
        for i in 0..10_000 {
            if i > 0 {
                body.push('\n');
            }
            if i == 9_999 {
                body.push_str("needle-at-the-end");
            } else {
                body.push_str(&format!("line {i}"));
            }
        }
        a.view.transcript.push_text(&body);
        let started = Instant::now();
        a.search_find("needle-at-the-end");
        let elapsed = started.elapsed();
        eprintln!("F42 10k-row search elapsed: {:?}", elapsed);
        assert_eq!(a.view.search.count(), 1, "the last of 10k rows must be found");
        if std::env::var("F42_SEARCH_10K_RED").is_ok() {
            assert_ne!(
                a.view.search.current_line(),
                Some(9_999),
                "RED: the last row must be unreachable (counterfactual)"
            );
        } else {
            assert_eq!(a.view.search.current_line(), Some(9_999));
            assert_eq!(a.view.scroll.offset, 9_999);
        }
    }

    #[test]
    fn typing_then_help_command_opens_modal() {
        let mut a = app();
        for c in "/help".chars() {
            a.on_char(c);
        }
        a.submit_current_line();
        assert!(a.view.modal.visible, "help command should open a modal");
        assert!(a.view.modal.message.contains("/help"));
    }

    #[test]
    fn bare_question_mark_opens_help_not_prompt() {
        // Unreachable endpoint: if `?` were sent as a prompt it would record a
        // [prompt error] row; an untouched transcript + help modal proves the
        // line dispatched as the Help intent instead.
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.on_char('?');
        a.submit_current_line();
        assert!(a.view.modal.visible, "bare ? should open the help modal");
        assert!(
            !a
                .view
                .transcript
                .logical_rows()
                .iter()
                .any(|r| r.contains("[prompt error]")),
            "bare ? must not be sent as a prompt"
        );
    }

    // ---- f48 E1: two-way quit (root vs spawned) ----------------------------

    fn set_quit_spy(a: &mut App) -> std::sync::Arc<std::sync::atomic::AtomicUsize> {
        use std::sync::atomic::AtomicUsize;
        use std::sync::Arc;
        let calls = Arc::new(AtomicUsize::new(0));
        let c = Arc::clone(&calls);
        a.set_system_quit_handler(Box::new(move || {
            c.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
            Ok(())
        }));
        calls
    }

    #[test]
    fn root_quit_command_opens_two_way_confirm_with_safe_default() {
        let mut a = app();
        a.force_mode_for_test(SurfaceMode::Root);
        let calls = set_quit_spy(&mut a);
        for c in "/quit".chars() {
            a.on_char(c);
        }
        a.submit_current_line();
        assert!(a.running, "/quit must not exit before confirmation");
        assert!(a.view.modal.visible);
        assert_eq!(a.view.modal.kind(), ui::modal::ModalKind::Confirm);
        assert_eq!(a.view.modal.choice(), ConfirmChoice::No, "safe default");
        let choices = a.view.modal.choices();
        assert!(choices.contains(&ConfirmChoice::QuitCurrent));
        assert!(choices.contains(&ConfirmChoice::QuitSystem));
        assert!(choices.contains(&ConfirmChoice::No));
        // Default (safe) Enter must cancel and keep the process alive.
        let choice = a.view.modal.confirm();
        a.on_modal_confirm(choice);
        assert!(a.running, "safe default must not quit");
        assert_eq!(calls.load(std::sync::atomic::Ordering::SeqCst), 0);
        assert!(!a.view.modal.visible);
    }

    #[test]
    fn root_gui_quit_command_also_opens_two_way_confirm() {
        let mut a = app();
        a.force_mode_for_test(SurfaceMode::RootGui);
        a.apply_intent(ui::command::Intent::QuitCurrent);
        assert!(a.view.modal.visible, "RootGui must also confirm");
        let choices = a.view.modal.choices();
        assert!(choices.contains(&ConfirmChoice::QuitCurrent));
        assert!(choices.contains(&ConfirmChoice::QuitSystem));
        assert!(choices.contains(&ConfirmChoice::No));
        assert_eq!(a.view.modal.choice(), ConfirmChoice::No);
    }

    #[test]
    fn root_quit_current_stops_only_current() {
        let mut a = app();
        a.force_mode_for_test(SurfaceMode::Root);
        let calls = set_quit_spy(&mut a);
        for c in "/quit".chars() {
            a.on_char(c);
        }
        a.submit_current_line();
        while a.view.modal.choice() != ConfirmChoice::QuitCurrent {
            a.view.modal.toggle_choice();
        }
        let choice = a.view.modal.confirm();
        a.on_modal_confirm(choice);
        assert!(!a.running, "QuitCurrent must stop the TUI");
        assert_eq!(
            calls.load(std::sync::atomic::Ordering::SeqCst),
            0,
            "QuitCurrent must not call the system-quit handler"
        );
    }

    #[test]
    fn spawned_quit_command_closes_current_without_system_option() {
        let mut a = app();
        a.force_mode_for_test(SurfaceMode::Spawned);
        let calls = set_quit_spy(&mut a);
        for c in "/quit".chars() {
            a.on_char(c);
        }
        a.submit_current_line();
        assert!(!a.running, "spawned /quit must close current directly");
        assert!(
            !(a.view.modal.visible
                && a.view.modal.kind() == ui::modal::ModalKind::Confirm
                && a.view.modal.choices().contains(&ConfirmChoice::QuitSystem)),
            "spawned must never show a system-quit option"
        );
        assert_eq!(calls.load(std::sync::atomic::Ordering::SeqCst), 0);
    }

    #[test]
    fn spawned_request_quit_direct_and_system_quit_degrades() {
        let mut a = app();
        a.force_mode_for_test(SurfaceMode::Spawned);
        let calls = set_quit_spy(&mut a);
        a.request_quit();
        assert!(!a.running, "spawned request_quit closes current");
        assert_eq!(calls.load(std::sync::atomic::Ordering::SeqCst), 0);

        // `Intent::QuitSystem` on spawned degrades to closing current.
        let mut b = app();
        b.force_mode_for_test(SurfaceMode::Spawned);
        let calls_b = set_quit_spy(&mut b);
        b.apply_intent(ui::command::Intent::QuitSystem);
        assert!(!b.running, "spawned QuitSystem degrades to close current");
        assert_eq!(calls_b.load(std::sync::atomic::Ordering::SeqCst), 0);
    }

    #[test]
    fn root_quit_system_success_calls_handler_once_and_stops() {
        let mut a = app();
        a.force_mode_for_test(SurfaceMode::Root);
        let calls = set_quit_spy(&mut a);
        a.request_quit();
        while a.view.modal.choice() != ConfirmChoice::QuitSystem {
            a.view.modal.toggle_choice();
        }
        let choice = a.view.modal.confirm();
        a.on_modal_confirm(choice);
        assert!(!a.running, "system quit success closes the TUI");
        assert_eq!(calls.load(std::sync::atomic::Ordering::SeqCst), 1);
    }

    #[test]
    fn root_quit_system_failure_closes_current_with_honest_toast() {
        use std::sync::atomic::AtomicUsize;
        use std::sync::Arc;
        let mut a = app();
        a.force_mode_for_test(SurfaceMode::Root);
        let calls = Arc::new(AtomicUsize::new(0));
        let c = Arc::clone(&calls);
        a.set_system_quit_handler(Box::new(move || {
            c.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
            Err("endpoint unreachable".to_string())
        }));
        a.request_quit();
        while a.view.modal.choice() != ConfirmChoice::QuitSystem {
            a.view.modal.toggle_choice();
        }
        let choice = a.view.modal.confirm();
        a.on_modal_confirm(choice);
        assert_eq!(calls.load(std::sync::atomic::Ordering::SeqCst), 1);
        assert!(
            !a.running,
            "failure must close only the current TUI (never leave it running silently)"
        );
        let (msg, _) = a
            .view
            .toast
            .as_ref()
            .expect("failure must surface an honest toast");
        assert!(msg.contains("系统退出未完成"), "toast: {msg}");
        assert!(msg.contains("仅关闭当前 TUI"), "toast: {msg}");
    }

    /// FC11 red-first: with `EUREKA_E1_RED=1` the counterfactual
    /// ("a spawned surface has a system-quit option") is asserted and must fail.
    #[test]
    fn red_first_spawned_must_not_have_system_quit_option() {
        let mut a = app();
        a.force_mode_for_test(SurfaceMode::Spawned);
        let _ = set_quit_spy(&mut a);
        a.request_quit();
        if std::env::var("EUREKA_E1_RED").as_deref() == Ok("1") {
            assert!(
                a.view.modal.visible
                    && a.view.modal.choices().contains(&ConfirmChoice::QuitSystem),
                "RED counterfactual: spawned must expose a system-quit option (must fail)"
            );
        } else {
            assert!(!a.running, "spawned must close current directly");
            assert!(
                !(a.view.modal.visible
                    && a.view.modal.choices().contains(&ConfirmChoice::QuitSystem)),
                "spawned must never expose a system-quit option"
            );
        }
    }

    #[test]
    fn plain_input_offline_records_prompt_error() {
        // Point at an unreachable endpoint so this never touches a real bridge.
        let mut a = App::new("http://127.0.0.1:1".to_string());
        for c in "hello".chars() {
            a.on_char(c);
        }
        a.submit_current_line();
        // Non-blocking send: the optimistic user line + busy appear instantly,
        // before the network result. The failure is folded in on later ticks.
        assert!(
            !a.view.transcript.is_empty(),
            "optimistic user line must appear immediately"
        );
        assert!(a.view.busy, "the send must flip busy immediately, before the network");
        let deadline = Instant::now() + Duration::from_secs(5);
        while !a.view.modal.visible && Instant::now() < deadline {
            a.tick();
            std::thread::sleep(Duration::from_millis(5));
        }
        assert!(
            a.view.modal.visible,
            "offline create_session failure must surface a modal"
        );
        let rows = a.view.transcript.logical_rows();
        assert!(
            rows.iter().any(|r| r.starts_with("[prompt error]")),
            "offline prompt must record an error, got: {rows:?}"
        );
        assert!(!a.view.busy, "failure must clear busy");
    }

    #[test]
    fn esc_never_quits_and_ctrl_c_is_two_stage() {
        let mut a = app();
        a.on_escape();
        assert!(a.running, "Esc must not quit");
        a.ctrl_c();
        assert!(a.running, "first Ctrl-C must arm, not quit");
        a.ctrl_c();
        assert!(!a.running, "second Ctrl-C quits");
    }

    #[test]
    fn esc_twice_interrupts_when_busy() {
        let mut a = app();
        a.view.busy = true;
        a.on_escape();
        assert!(a.view.busy, "first Esc arms the interrupt, does not cancel");
        assert!(a.view.interrupt_armed.is_some());
        a.on_escape();
        assert!(!a.view.busy, "second Esc interrupts the generation");
        assert!(a.view.interrupt_requested);
        if std::env::var("F42_ESC_RED").is_ok() {
            assert!(a.view.busy, "RED: first Esc must interrupt immediately (counterfactual)");
        }
    }

    #[test]
    fn new_session_returns_home() {
        let mut a = app();
        a.view.current_session = Some("s1".to_string());
        a.view.transcript.push_text("x");
        a.create_new_session();
        assert!(a.view.current_session.is_none(), "/new must clear current session");
        assert!(a.view.transcript.is_empty(), "/new must clear timeline");
        assert!(a.session_id.is_none(), "/new must drop the session id (lazy recreate)");
    }

    #[test]
    fn sessions_fetch_failure_keeps_local_index_nonblocking() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.sessions.insert(
            "ses_a".to_string(),
            (None, "会话A".to_string(), Some(a.workspace_root.clone())),
        );
        a.refresh_sessions();
        if std::env::var("F42_LISTKEEP_RED").is_ok() {
            assert!(
                a.view.error_banner.is_none(),
                "RED: fetch failure must stay silent (counterfactual)"
            );
            return;
        }
        // A failure must NOT become an error-only dialog: the list still opens.
        assert!(a.view.modal.visible);
        assert_eq!(a.view.modal.kind(), ui::modal::ModalKind::List);
        let m = &a.view.modal.message;
        assert!(m.contains("会话列表"), "modal: {m}");
        let labels = a.view.modal.list_labels();
        assert!(
            labels.iter().any(|l| l.contains("会话A")),
            "local index must survive a fetch failure: {labels:?}"
        );
        // Non-blocking reason is surfaced (banner + header), not hidden.
        assert!(
            a.view.error_banner.as_deref().unwrap_or("").contains("失败"),
            "failure must surface a non-blocking error"
        );
        assert!(m.contains("失败"), "header must note the failure: {m}");
    }

    #[test]
    fn empty_session_list_is_not_fabricated() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.refresh_sessions();
        // Both the bridge and the SSE index are empty → explicit empty state,
        // never a fabricated row.
        assert!(
            a.view.modal.list_labels().is_empty(),
            "no rows may be fabricated: {:?}",
            a.view.modal.list_labels()
        );
        assert!(
            a.view.modal.message.contains("空"),
            "empty state must be explicit: {}",
            a.view.modal.message
        );
    }

    #[test]
    fn merge_session_rows_dedupes_and_keeps_title() {
        let ws = "D:/proj";
        let mut idx = std::collections::BTreeMap::new();
        // SSE rows: one with no title, one with a title + parent.
        idx.insert(
            "ses_a".to_string(),
            (None, String::new(), Some(ws.to_string())),
        );
        idx.insert(
            "ses_b".to_string(),
            (
                Some("p".to_string()),
                "B-local".to_string(),
                Some(ws.to_string()),
            ),
        );
        let rows = vec![
            SessionInfo {
                id: "ses_a".into(),
                title: "A-title".into(),
                parent: Some("p".into()),
                created_at: None,
                updated_at: None,
                workspace_root: Some("d:/PROJ/".into()),
                ..Default::default()
            },
            SessionInfo {
                id: "ses_b".into(),
                title: "B-bridge".into(),
                parent: None,
                created_at: None,
                updated_at: None,
                workspace_root: Some(ws.into()),
                ..Default::default()
            },
            SessionInfo {
                id: "ses_c".into(),
                title: "C".into(),
                parent: None,
                created_at: None,
                updated_at: None,
                workspace_root: Some(ws.into()),
                ..Default::default()
            },
        ];
        merge_session_rows(&mut idx, rows, ws);
        if std::env::var("F42_LISTMERGE_RED").is_ok() {
            assert_eq!(idx.len(), 4, "RED: dedupe must not collapse ids (counterfactual)");
            return;
        }
        assert_eq!(idx.len(), 3, "duplicate ids must collapse to one row");
        assert_eq!(idx["ses_a"].1, "A-title", "empty SSE title filled from bridge");
        assert_eq!(idx["ses_a"].0.as_deref(), Some("p"), "missing parent filled");
        assert_eq!(
            idx["ses_b"].1, "B-local",
            "a non-empty title is never clobbered by the bridge row"
        );
        assert_eq!(
            idx.get("ses_c").map(|(_, t, _)| t.as_str()),
            Some("C")
        );
        assert_eq!(
            idx.get("ses_c").and_then(|(_, _, w)| w.as_deref()),
            Some(ws),
            "workspace recorded for matched bridge row"
        );
    }

    #[test]
    fn merge_bridge_sessions_filters_strict_workspace() {
        let mut a = app();
        a.workspace_root = "D:\\proj".to_string();
        let rows = vec![
            SessionInfo {
                id: "match".into(),
                title: "match".into(),
                parent: None,
                created_at: None,
                updated_at: None,
                workspace_root: Some("d:/PROJ/".into()),
                ..Default::default()
            },
            SessionInfo {
                id: "other".into(),
                title: "other".into(),
                parent: None,
                created_at: None,
                updated_at: None,
                workspace_root: Some("D:\\other".into()),
                ..Default::default()
            },
            SessionInfo {
                id: "missing".into(),
                title: "missing".into(),
                parent: None,
                created_at: None,
                updated_at: None,
                workspace_root: None,
                ..Default::default()
            },
        ];
        a.merge_bridge_sessions(rows);
        assert!(a.view.sessions.contains_key("match"), "same repo admitted");
        assert!(!a.view.sessions.contains_key("other"), "other repo excluded");
        assert!(
            !a.view.sessions.contains_key("missing"),
            "missing workspace excluded (never treated as match)"
        );
        let list = a.merged_session_list();
        assert_eq!(list.len(), 1);
        assert_eq!(list[0].id, "match");
    }

    #[test]
    fn merged_session_list_excludes_local_entries_without_workspace() {
        let mut a = app();
        a.workspace_root = "D:\\proj".to_string();
        a.view
            .sessions
            .insert("old".into(), (None, "Old".into(), None));
        a.view.sessions.insert(
            "wrong".into(),
            (None, "Wrong".into(), Some("D:\\other".into())),
        );
        a.view.sessions.insert(
            "ok".into(),
            (None, "Ok".into(), Some("D:/proj".into())),
        );
        let list = a.merged_session_list();
        assert_eq!(list.len(), 1);
        assert_eq!(list[0].id, "ok");
    }

    #[test]
    fn models_dialog_lists_trial_static_entries() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.open_models();
        if std::env::var("F42_MODELS_RED").is_ok() {
            assert!(
                !a.view.modal.message.contains("试用期静态"),
                "RED: static marker missing (counterfactual)"
            );
            return;
        }
        assert_eq!(a.view.modal.kind(), ui::modal::ModalKind::List);
        assert!(a.view.modal.message.contains("试用期静态"));
        let labels = a.view.modal.list_labels();
        assert!(!labels.is_empty());
        assert!(
            labels.iter().all(|l| l.contains("试用期静态")),
            "every row must be labelled trial-static: {labels:?}"
        );
        assert!(labels.iter().any(|l| l.contains("deepseek-flash")));
    }

    #[test]
    fn agents_dialog_lists_trial_static_entries() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.open_agents();
        let labels = a.view.modal.list_labels();
        assert!(!labels.is_empty());
        assert!(
            labels.iter().all(|l| l.contains("试用期静态")),
            "every row must be labelled trial-static: {labels:?}"
        );
    }

    #[test]
    fn selecting_model_only_remembers_without_switching() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.open_models();
        a.on_modal_list_accept();
        if std::env::var("F42_MODELS_RED").is_ok() {
            assert!(
                a.selected_model.is_none(),
                "RED: selection must not be remembered (counterfactual)"
            );
            return;
        }
        assert!(a.selected_model.is_some(), "selection is remembered in the UI");
        // Informational selection is silent: no footer toast, and no session
        // switch (only the UI-side selection changed).
        assert!(
            a.view.toast.is_none(),
            "selection must be silent, not a toast: {:?}",
            a.view.toast
        );
    }

    // ---- 回合模型/provider 跟随: next-turn model resolution --------------------

    #[test]
    fn resolve_prompt_model_prefers_selection_else_env() {
        // Explicit trial selection wins over the env model; provider always comes
        // from the provider env / default (same source as session creation).
        assert_eq!(
            resolve_prompt_model(Some("deepseek-pro"), Some("env-model"), Some("openrouter")),
            ("deepseek-pro".to_string(), "openrouter".to_string())
        );
        // No selection → env model; blank selection is ignored too.
        assert_eq!(
            resolve_prompt_model(None, Some("env-model"), Some("openrouter")),
            ("env-model".to_string(), "openrouter".to_string())
        );
        assert_eq!(
            resolve_prompt_model(Some("   "), Some("env-model"), Some("openrouter")),
            ("env-model".to_string(), "openrouter".to_string())
        );
        // No env anywhere → documented defaults, never empty.
        assert_eq!(
            resolve_prompt_model(None, None, None),
            (
                crate::bridge::client::DEFAULT_MODEL.to_string(),
                crate::bridge::client::DEFAULT_PROVIDER.to_string()
            )
        );
        // Selection trims and overrides even when the env model is set.
        assert_eq!(
            resolve_prompt_model(Some("  deepseek-flash "), Some("ignored"), None),
            (
                "deepseek-flash".to_string(),
                crate::bridge::client::DEFAULT_PROVIDER.to_string()
            )
        );
    }

    #[test]
    fn reusing_session_prompt_carries_current_model_not_first() {
        // A *reused* session (known sid) must send the CURRENT model on the
        // prompt so a switched model/provider follows on the next turn. The fake
        // bridge captures the prompt body; we assert it carries the model ref.
        let (base, captured) = spawn_capturing_bridge();
        let outcome = send_prompt_worker(
            &base,
            Some("ses_reuse"),
            "hello",
            "eureka",
            "deepseek-pro",
            "openrouter",
            None,
            None,
        );
        assert!(matches!(outcome, SendOutcome::Ok { .. }), "send must succeed");
        let bodies = captured.lock().expect("capture lock");
        let prompt = bodies
            .iter()
            .find(|(line, _)| line.contains("/prompt"))
            .expect("a prompt request must have been captured");
        let v: serde_json::Value = serde_json::from_str(&prompt.1).expect("prompt body json");
        assert_eq!(v["prompt"]["text"], "hello");
        assert!(v["model"].is_object(), "reuse prompt must carry model: {v}");
        assert_eq!(v["model"]["id"], "deepseek-pro");
        assert_eq!(v["model"]["providerID"], "openrouter");
        assert_eq!(v["agent"], "eureka");
        // No create request should be made for a reused session.
        assert!(
            !bodies.iter().any(|(line, _)| line.contains("POST /api/session ")),
            "reused session must not create a new one"
        );
    }

    #[test]
    fn switch_session_resets_timeline_and_input() {
        let mut a = app();
        a.view.transcript.push_text("old");
        a.on_char('x');
        a.view.busy = true;
        a.session_id = Some("s1".to_string());
        a.switch_session("s_new");
        assert_eq!(a.view.current_session.as_deref(), Some("s_new"));
        assert!(a.view.transcript.is_empty(), "timeline must reset on switch");
        assert!(a.view.composer.is_empty(), "input must reset on switch");
        assert!(a.view.scroll.follow, "scroll must reset to follow on switch");
        assert!(!a.view.busy);
    }

    /// W3 SV-015 red-first hook: on interrupt the assistant summary line must
    /// carry `interrupted` (grey ▣ line), not only a separate marker.
    #[test]
    fn interrupt_summary_shows_interrupted_meta() {
        use crate::ui::transcript::{MsgRole, PartKind};
        let mut a = app();
        a.view.current_session = Some("s1".to_string());
        a.view.transcript.append_delta(
            Some("m1"),
            Some("p1"),
            MsgRole::Assistant,
            PartKind::Assistant,
            "PARTIAL",
        );
        a.view.busy = true;
        a.view.busy_since = Some(Instant::now());
        a.request_interrupt();
        let rows = a.view.transcript.logical_rows();
        let meta = rows
            .iter()
            .any(|r| r.contains('\u{25a3}') && r.contains("interrupted"));
        if std::env::var("F42_INTSUM_RED").is_ok() {
            assert!(
                !meta,
                "RED: interrupt must NOT add a summary interrupted line (counterfactual)"
            );
        } else {
            assert!(meta, "interrupted summary line missing, rows={rows:?}");
        }
    }

    /// W3 SV-048 red-first hook: submitting a prompt snaps the viewport to the tail.
    #[test]
    fn submit_jumps_to_bottom() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.transcript.push_text("x");
        a.view.scroll.scroll_to_top();
        assert!(!a.view.scroll.follow);
        for c in "hello".chars() {
            a.on_char(c);
        }
        a.submit_current_line();
        if std::env::var("F42_JUMPBOTTOM_RED").is_ok() {
            assert!(
                !a.view.scroll.follow,
                "RED: submit must NOT jump to bottom (counterfactual)"
            );
        } else {
            assert!(a.view.scroll.follow, "submit must snap the viewport to bottom");
        }
    }

    /// W3 SV-070 red-first hook: switching to an unknown session errors and
    /// returns Home (only when a non-empty known set exists).
    #[test]
    fn switch_unknown_session_returns_home() {
        let mut a = app();
        a.view.sessions.insert(
            "ses_a".to_string(),
            (None, "A".to_string(), Some(a.workspace_root.clone())),
        );
        a.view.current_session = Some("ses_a".to_string());
        a.session_id = Some("ses_a".to_string());
        a.view.transcript.push_text("old");
        a.switch_session("ghost");
        let home = a.view.current_session.is_none() && a.view.transcript.is_empty();
        if std::env::var("F42_SWITCHGUARD_RED").is_ok() {
            assert!(
                !home && a.view.current_session.as_deref() == Some("ses_a"),
                "RED: unknown switch must NOT return Home (counterfactual)"
            );
        } else {
            assert!(home, "unknown session must return Home");
            assert!(
                a.view.modal.visible && a.view.modal.message.contains("会话不存在"),
                "modal: {:?}",
                a.view.modal.message
            );
            assert!(a.view.toast.is_some(), "error toast must be set");
        }
    }

    #[test]
    fn set_cluster_builds_readonly_tree() {
        let mut a = app();
        let rows = vec![
            ("root".to_string(), None, "根".to_string()),
            ("c".to_string(), Some("root".to_string()), "子".to_string()),
        ];
        a.set_cluster(&rows);
        assert_eq!(a.view.cluster.nodes.len(), 2);
    }

    #[test]
    fn spawned_surface_has_no_decision_entry() {
        let mut a = app();
        a.force_mode_for_test(SurfaceMode::Spawned);
        let err = a.try_decide("req", "allow").unwrap_err();
        assert!(err.contains("E_NOT_ROOT"));
    }

    #[test]
    fn governance_submit_decision_requires_submission_id() {
        use crate::bridge::event_adapter::PendingDecision;
        let mut a = app();
        a.force_mode_for_test(SurfaceMode::Root);
        a.view.pending = Some(PendingDecision {
            session_id: "ses_x".to_string(),
            request_id: String::new(),
            source: "governance_question".to_string(),
            submission_id: String::new(),
            question_id: "q_1".to_string(),
            title: "是否受理？".to_string(),
            options: vec!["通过".to_string(), "暂缓".to_string()],
        });
        a.submit_decision("allow");
        if std::env::var("F42_SUBMIT_RED").is_ok() {
            assert!(
                !a.view.modal.visible,
                "RED armed: missing submission_id must NOT be reported (counterfactual fails)"
            );
            return;
        }
        assert!(a.view.modal.visible, "missing submission_id must surface a modal");
        assert!(
            a.view.modal.message.contains("submission_id"),
            "modal must explain the missing key: {}",
            a.view.modal.message
        );
        // The pending item is restored so the user can retry after the bridge is fixed.
        assert!(a.view.pending.is_some(), "pending must be kept on a failed submit");
    }

    #[test]
    fn paste_normalizes_through_app() {
        let mut a = app();
        a.on_paste("a\r\nb");
        assert_eq!(a.view.composer.buffer, "a\nb");
    }

    // ---- 7B-1: app-level history merge / guard / scroll --------------------

    fn hist_part(mid: &str, pid: &str, role: &str, kind: &str, text: &str) -> HistoryPart {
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
    fn history_empty_page_keeps_timeline_and_has_no_cursor() {
        let mut a = app();
        a.view.current_session = Some("s1".into());
        a.view.transcript.push_text("existing");
        let page = HistoryPage {
            session_id: "s1".into(),
            parts: Vec::new(),
            next_cursor: None,
        };
        a.apply_history_page(page, HistoryLoadMode::Initial, true);
        if std::env::var("F42_HIST_APP_RED").is_ok() {
            assert!(
                a.view.transcript.is_empty(),
                "RED: empty history page must wipe the timeline (counterfactual)"
            );
            return;
        }
        assert!(
            a.view.transcript.logical_rows().iter().any(|r| r.contains("existing")),
            "empty history must not clear existing timeline"
        );
        assert!(a.history.next_cursor.is_none());
    }

    #[test]
    fn history_page_sets_cursor_and_respects_manual_scroll() {
        let mut a = app();
        a.view.current_session = Some("s1".into());
        let page = || HistoryPage {
            session_id: "s1".into(),
            parts: vec![hist_part("m1", "p1", "assistant", "text", "hello")],
            next_cursor: Some("7".into()),
        };
        // Manual (not following) → no forced jump to bottom.
        a.view.scroll.scroll_to_top();
        a.apply_history_page(page(), HistoryLoadMode::Initial, false);
        if std::env::var("F42_HIST_SCROLL_RED").is_ok() {
            assert!(a.view.scroll.follow, "RED: manual scroll forced to bottom (counterfactual)");
            return;
        }
        assert!(!a.view.scroll.follow, "manual scroll must not be forced to bottom");
        assert_eq!(a.history.next_cursor.as_deref(), Some("7"));
        assert_eq!(a.history.last_error, None);

        // Following → snap to the tail.
        a.view.scroll.jump_bottom();
        a.apply_history_page(page(), HistoryLoadMode::More, true);
        assert!(a.view.scroll.follow, "following viewport must snap to bottom");
    }

    #[test]
    fn load_more_history_appends_newer_page_after_existing_red_first() {
        let mut a = app();
        a.view.current_session = Some("s1".into());
        let p1 = HistoryPage {
            session_id: "s1".into(),
            parts: vec![
                hist_part("m1", "p1", "user", "text", "第一页问题 中文"),
                hist_part("m2", "p2", "assistant", "text", "第一页回答 🙂"),
            ],
            next_cursor: Some("100".into()),
        };
        a.apply_history_page(p1, HistoryLoadMode::Initial, true);
        assert_eq!(a.history.next_cursor.as_deref(), Some("100"));
        let p2 = HistoryPage {
            session_id: "s1".into(),
            parts: vec![
                hist_part("m3", "p3", "user", "text", "第二页问题 中文"),
                hist_part("m4", "p4", "assistant", "text", "第二页回答 🙂"),
            ],
            next_cursor: None,
        };
        a.apply_history_page(p2, HistoryLoadMode::More, false);
        let rows = a.view.transcript.logical_rows();
        let pos = |needle: &str| rows.iter().position(|r| r.contains(needle));
        if std::env::var("K2_APP_LOADMORE_RED").is_ok() {
            assert!(
                pos("第二页问题").unwrap() < pos("第一页问题").unwrap(),
                "RED: LoadMore page must prepend before older history (counterfactual), rows={rows:?}"
            );
            return;
        }
        assert!(pos("第一页问题").unwrap() < pos("第一页回答").unwrap(), "{rows:?}");
        assert!(pos("第一页回答").unwrap() < pos("第二页问题").unwrap(), "{rows:?}");
        assert!(pos("第二页问题").unwrap() < pos("第二页回答").unwrap(), "{rows:?}");
        assert!(a.history.next_cursor.is_none());
    }

    #[test]
    fn history_usage_sets_context_input_and_resolves_limit() {
        let mut a = app();
        a.view.current_session = Some("s1".into());
        // Pin the model ref so the limit lookup is env-independent.
        a.view.agent_model = Some("deepseek-flash".into());
        a.provider_limits
            .insert("deepseek-flash".to_string(), 128_000);
        let mut assistant = hist_part("m2", "p2", "assistant", "text", "answer");
        assistant.prompt_input_tokens = Some(75198);
        let page = HistoryPage {
            session_id: "s1".into(),
            parts: vec![hist_part("m1", "p1", "user", "text", "hi"), assistant],
            next_cursor: None,
        };
        a.apply_history_page(page, HistoryLoadMode::Initial, true);
        assert_eq!(a.view.context_input, Some(75198));
        assert_eq!(a.view.context_limit, Some(128_000));

        // Unknown model → denominator degrades to None (no fake value).
        a.view.agent_model = Some("unknown-ref".into());
        a.refresh_context_limit();
        assert_eq!(a.view.context_limit, None);
        // The numerator is unaffected by an unknown denominator.
        assert_eq!(a.view.context_input, Some(75198));

        // A new session resets the context usage entirely.
        a.create_new_session();
        assert_eq!(a.view.context_input, None);
        assert_eq!(a.view.context_limit, None);
    }

    #[test]
    fn switch_session_starts_async_history_load() {
        let mut a = app();
        a.switch_session("s_new");
        assert_eq!(a.view.current_session.as_deref(), Some("s_new"));
        assert_eq!(
            a.history.load.as_ref().map(|l| l.session_id.as_str()),
            Some("s_new")
        );
        assert!(a.history.load.is_some(), "switch must start a history load");
    }

    #[test]
    fn switch_session_clears_tool_counters_and_seen_calls_red_first() {
        let mut a = app();
        a.view.current_session = Some("s_old".to_string());
        a.view.tool_counts.insert("bash".to_string(), 3);
        a.view.tool_seen_calls.insert("bash:c1".to_string());
        a.view.tool_seen_calls.insert("bash:c2".to_string());
        a.view.tool_running = 2;
        a.view.tool_completed = 1;
        a.view.tool_failed = 1;
        a.switch_session("s_new");
        if std::env::var("K2_NAV_TOOL_CLEAR_RED").is_ok() {
            assert_eq!(
                a.view.tool_running, 2,
                "RED: old-session tool counters leak across switch (counterfactual)"
            );
            return;
        }
        assert_eq!(a.view.current_session.as_deref(), Some("s_new"));
        assert!(a.view.tool_counts.is_empty(), "tool_counts cleared on switch");
        assert!(a.view.tool_seen_calls.is_empty(), "tool_seen_calls cleared on switch");
        assert_eq!(a.view.tool_running, 0);
        assert_eq!(a.view.tool_completed, 0);
        assert_eq!(a.view.tool_failed, 0);
        // navigate_session is the shared path for /switch and /fork.
        a.view.tool_counts.insert("grep".to_string(), 5);
        a.view.tool_seen_calls.insert("grep:c9".to_string());
        a.view.tool_running = 4;
        a.view.tool_completed = 1;
        a.view.tool_failed = 0;
        a.navigate_session("s_third");
        assert!(a.view.tool_counts.is_empty());
        assert!(a.view.tool_seen_calls.is_empty());
        assert_eq!(a.view.tool_running, 0);
        assert_eq!(a.view.tool_completed, 0);
        assert_eq!(a.view.tool_failed, 0);
    }

    // ---- /fork: state machine (offline, no bridge) -------------------------

    #[test]
    fn navigate_session_resets_state_and_bumps_epoch() {
        // Port 1 is closed; the history worker fails to connect and never touches
        // the shared bridge (8770) / kernel.
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.transcript.push_text("old");
        a.on_char('x');
        a.view.busy = true;
        a.session_id = Some("s_old".to_string());
        let epoch_before = a.session_epoch;
        a.navigate_session("s_child");
        assert_eq!(a.view.current_session.as_deref(), Some("s_child"));
        assert_eq!(a.session_id.as_deref(), Some("s_child"));
        assert!(a.view.transcript.is_empty(), "timeline resets on navigate");
        assert!(a.view.composer.is_empty(), "input resets on navigate");
        assert!(a.view.scroll.follow, "scroll resets to follow");
        assert!(!a.view.busy);
        assert_eq!(a.session_epoch, epoch_before.wrapping_add(1));
    }

    #[test]
    fn fork_without_session_toasts_and_does_not_spawn() {
        let mut a = app();
        a.fork_current_session(None);
        assert!(a.fork.is_none(), "no session => no fork worker");
        assert_eq!(
            a.view.toast.as_ref().map(|(m, _)| m.as_str()),
            Some("当前没有会话可分叉")
        );
    }

    // New contract (user 2026-12-11): a bare `/fork` is a FULL fork — it sends
    // no `messageID` and forks the whole effective context, so it must start
    // even when the transcript has no user turn.
    //
    // Old contract (being replaced, kept verbatim for traceability):
    //   "Bare `/fork` uses the newest user message; when there is no user
    //    message it toasts 没有可分叉的用户消息 and does not spawn."
    // Reason for change: the kernel's message-less fork already forks the full
    // effective context; refusing without a user turn made the common
    // post-compaction fork impossible and was the root TUI usability defect.
    #[test]
    fn fork_without_user_message_starts_full_fork() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_x".to_string());
        a.fork_current_session(None);
        assert!(
            a.fork.is_some(),
            "bare /fork must start a full fork regardless of transcript"
        );
        assert!(a
            .view
            .toast
            .as_ref()
            .map(|(m, _)| m.contains("正在分叉会话"))
            .unwrap_or(false));
        assert!(
            !a.view
                .toast
                .as_ref()
                .map(|(m, _)| m.contains("没有可分叉的用户消息"))
                .unwrap_or(false),
            "the old 'no fork-able user message' refusal is gone"
        );
    }

    // Old contract: an un-landed (empty id) user turn made a bare `/fork` toast
    // 尚未落账 and refuse. New contract: bare `/fork` does not look at the
    // transcript at all, so it starts a full fork.
    //
    // Old contract (verbatim): "An un-landed user turn carries an empty id; the
    // app must refuse it." Reason: bare fork no longer derives a boundary from
    // a user message.
    #[test]
    fn fork_with_empty_id_user_message_starts_full_fork() {
        use crate::ui::transcript::{Message, MsgRole};
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_x".to_string());
        a.view.transcript.messages.push(Message {
            id: String::new(),
            role: MsgRole::User,
            ..Default::default()
        });
        a.fork_current_session(None);
        assert!(
            a.fork.is_some(),
            "bare /fork ignores transcript ids and starts a full fork"
        );
        assert!(
            !a.view
                .toast
                .as_ref()
                .map(|(m, _)| m.contains("尚未落账"))
                .unwrap_or(false)
        );
    }

    // Old contract: a locally echoed user turn with a synthetic `__userN` id
    // made a bare `/fork` toast 尚未落账 and refuse. New contract: bare `/fork`
    // sends no id at all, so the synthetic id is irrelevant.
    //
    // Old contract (verbatim): "A bare `/fork` must not send it to the kernel as
    // a `messageID`." Reason: the full fork carries no messageID by construction.
    #[test]
    fn fork_with_synthetic_user_id_starts_full_fork() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_x".to_string());
        a.view.transcript.push_user("hello");
        assert!(a
            .view
            .transcript
            .last_user_message()
            .unwrap()
            .id
            .starts_with("__user"));
        a.fork_current_session(None);
        assert!(
            a.fork.is_some(),
            "bare /fork ignores the synthetic id and starts a full fork"
        );
        assert!(
            !a.view
                .toast
                .as_ref()
                .map(|(m, _)| m.contains("尚未落账"))
                .unwrap_or(false)
        );
    }

    #[test]
    fn fork_start_sets_persistent_active_state() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_x".to_string());
        assert!(!a.view.fork_active);
        assert!(a.view.fork_since.is_none());
        a.fork_current_session(None);
        assert!(a.fork.is_some(), "fork worker must start");
        assert!(a.view.fork_active, "starting a fork must set fork_active");
        assert!(
            a.view.fork_since.is_some(),
            "starting a fork must anchor fork_since"
        );
    }

    #[test]
    fn poll_fork_clears_persistent_active_on_result() {
        for result in [
            Ok("ses_child".to_string()),
            Err("fork target has no copyable history".to_string()),
        ] {
            let mut a = App::new("http://127.0.0.1:1".to_string());
            a.view.current_session = Some("ses_parent".to_string());
            a.session_id = Some("ses_parent".to_string());
            a.view.fork_active = true;
            a.view.fork_since = Some(Instant::now());
            let (tx, rx) = mpsc::channel::<Result<String, String>>();
            tx.send(result).unwrap();
            a.fork = Some(ForkInflight {
                rx,
                epoch: a.session_epoch,
            });
            a.poll_fork_session();
            assert!(!a.view.fork_active, "poll result must clear fork_active");
            assert!(
                a.view.fork_since.is_none(),
                "poll result must clear fork_since"
            );
        }
    }

    #[test]
    fn poll_fork_stale_epoch_clears_persistent_active() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_parent".to_string());
        a.view.fork_active = true;
        a.view.fork_since = Some(Instant::now());
        let (tx, rx) = mpsc::channel::<Result<String, String>>();
        tx.send(Ok("ses_child".to_string())).unwrap();
        a.fork = Some(ForkInflight {
            rx,
            epoch: a.session_epoch,
        });
        a.session_epoch = a.session_epoch.wrapping_add(1);
        a.poll_fork_session();
        assert!(
            !a.view.fork_active,
            "a discarded stale result must not leave fork_active stuck"
        );
        assert!(a.view.fork_since.is_none());
    }

    #[test]
    fn navigate_session_clears_persistent_fork_active() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.fork_active = true;
        a.view.fork_since = Some(Instant::now());
        a.navigate_session("s_other");
        assert!(!a.view.fork_active);
        assert!(a.view.fork_since.is_none());
    }

    #[test]
    fn fork_inflight_guard_refuses_second_request() {
        let mut a = app();
        a.view.current_session = Some("ses_x".to_string());
        let (_tx, rx) = mpsc::channel::<Result<String, String>>();
        a.fork = Some(ForkInflight {
            rx,
            epoch: a.session_epoch,
        });
        a.fork_current_session(Some("msg_y"));
        assert_eq!(
            a.view.toast.as_ref().map(|(m, _)| m.as_str()),
            Some("分叉请求进行中")
        );
        assert!(a.fork.is_some(), "existing inflight is untouched");
    }

    #[test]
    fn fork_with_explicit_id_spawns_inflight() {
        // Closed port 1: the worker's POST fails immediately and is never polled
        // here; this only asserts the background request was launched.
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_x".to_string());
        a.fork_current_session(Some("msg_y"));
        assert!(a.fork.is_some(), "explicit id must start the fork worker");
        assert!(a
            .view
            .toast
            .as_ref()
            .map(|(m, _)| m.contains("正在分叉会话"))
            .unwrap_or(false));
    }

    #[test]
    fn poll_fork_success_navigates_to_child() {
        // Inject a completed result (no network): the child must become current.
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_parent".to_string());
        a.session_id = Some("ses_parent".to_string());
        let (tx, rx) = mpsc::channel::<Result<String, String>>();
        tx.send(Ok("ses_child".to_string())).unwrap();
        a.fork = Some(ForkInflight {
            rx,
            epoch: a.session_epoch,
        });
        a.poll_fork_session();
        assert!(a.fork.is_none(), "completed fork slot is cleared");
        assert_eq!(a.view.current_session.as_deref(), Some("ses_child"));
        assert_eq!(a.session_id.as_deref(), Some("ses_child"));
        assert!(a
            .view
            .toast
            .as_ref()
            .map(|(m, _)| m.contains("已分叉会话: ses_child"))
            .unwrap_or(false));
    }

    #[test]
    fn poll_fork_empty_child_error_shows_failure_not_success() {
        // A kernel 400 (`fork target has no copyable history`) surfaces as Err;
        // the TUI must show failure (error banner + modal), never "已分叉会话",
        // and must not navigate away from the current session.
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_parent".to_string());
        a.session_id = Some("ses_parent".to_string());
        let (tx, rx) = mpsc::channel::<Result<String, String>>();
        tx.send(Err("fork target has no copyable history".to_string()))
            .unwrap();
        a.fork = Some(ForkInflight {
            rx,
            epoch: a.session_epoch,
        });
        a.poll_fork_session();
        assert!(a.fork.is_none(), "failed fork slot is cleared");
        assert_eq!(
            a.view.current_session.as_deref(),
            Some("ses_parent"),
            "a failed fork must not navigate away"
        );
        let toast = a.view.toast.as_ref().map(|(m, _)| m.clone()).unwrap_or_default();
        assert!(
            toast.contains("分叉失败") && toast.contains("fork target has no copyable history"),
            "failure reason is surfaced: {toast}"
        );
        assert!(!toast.contains("已分叉会话"), "no success toast on failure");
        assert_eq!(
            a.view.error_banner.as_deref(),
            Some(toast.as_str()),
            "failure also raises the error banner"
        );
    }

    #[test]
    fn poll_fork_stale_epoch_is_discarded() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_parent".to_string());
        let (tx, rx) = mpsc::channel::<Result<String, String>>();
        tx.send(Ok("ses_child".to_string())).unwrap();
        a.fork = Some(ForkInflight {
            rx,
            epoch: a.session_epoch,
        });
        // Human switched/created a session while the fork was in flight.
        a.session_epoch = a.session_epoch.wrapping_add(1);
        a.poll_fork_session();
        assert!(a.fork.is_none());
        assert_eq!(
            a.view.current_session.as_deref(),
            Some("ses_parent"),
            "a stale fork must not navigate away"
        );
    }

    #[test]
    fn apply_intent_fork_routes_to_fork_state_machine() {
        let mut a = app();
        // No current session → the fork path toasts and does not spawn.
        a.apply_intent(ui::command::Intent::ForkSession(None));
        assert!(a.fork.is_none());
        assert_eq!(
            a.view.toast.as_ref().map(|(m, _)| m.as_str()),
            Some("当前没有会话可分叉")
        );
    }

    // ---- /compact: persistent state machine (offline, no bridge) -----------

    fn op(state: &str, seq: Option<u64>) -> bridge::client::CompactionOperation {
        bridge::client::CompactionOperation {
            operation_id: "op_1".to_string(),
            state: state.to_string(),
            phase: None,
            upto_seq: seq,
            summary: None,
            error: None,
            can_cancel: state == "compacting",
        }
    }

    #[test]
    fn compact_without_session_toasts_and_does_not_spawn() {
        let mut a = app();
        a.compact_current_session();
        assert!(a.compact_start.is_none(), "no session => no compact worker");
        assert_eq!(a.compact_ui, CompactUi::Idle);
        assert_eq!(
            a.view.toast.as_ref().map(|(m, _)| m.as_str()),
            Some("当前无会话可压缩")
        );
    }

    #[test]
    fn compact_active_shows_operation_and_does_not_repost() {
        // 连点：an active operation must NOT fire a second POST.
        let mut a = app();
        a.view.current_session = Some("ses_x".to_string());
        a.compact_ui = CompactUi::Compacting {
            operation_id: Some("op_7".to_string()),
            phase: Some("summarize".to_string()),
            upto_seq: Some(3),
            can_cancel: true,
        };
        a.compact_current_session();
        assert!(a.compact_start.is_none(), "active => no second POST");
        let toast = a.view.toast.as_ref().map(|(m, _)| m.as_str()).unwrap_or("");
        assert!(toast.contains("压缩进行中"), "toast: {toast}");
        assert!(toast.contains("op_7"), "toast must show the operation: {toast}");
        assert!(toast.contains("/compact cancel"), "toast must hint cancel: {toast}");
    }

    #[test]
    fn compact_with_session_spawns_inflight() {
        // Closed port 1: the worker fails; this only asserts the request launched.
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_x".to_string());
        a.compact_current_session();
        assert!(a.compact_start.is_some(), "a live session must start the worker");
        assert!(matches!(a.compact_ui, CompactUi::Compacting { .. }));
        assert!(a
            .view
            .toast
            .as_ref()
            .map(|(m, _)| m.contains("正在压缩会话"))
            .unwrap_or(false));
    }

    #[test]
    fn fold_start_accepted_enters_compacting_with_operation() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.fold_compact_start(Ok(bridge::client::SummarizeOutcome::Accepted(Some(op(
            "compacting",
            Some(4),
        )))));
        match a.compact_ui {
            CompactUi::Compacting {
                ref operation_id, ..
            } => assert_eq!(operation_id.as_deref(), Some("op_1")),
            other => panic!("expected compacting, got {other:?}"),
        }
    }

    #[test]
    fn fold_start_only_summary_rejects() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.fold_compact_start(Ok(bridge::client::SummarizeOutcome::OnlySummary));
        assert_eq!(a.compact_ui, CompactUi::OnlySummary);
        assert_eq!(
            a.view.toast.as_ref().map(|(m, _)| m.as_str()),
            Some("只有一份摘要，暂无可压缩内容")
        );
    }

    #[test]
    fn fold_start_busy_enters_compacting() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.fold_compact_start(Ok(bridge::client::SummarizeOutcome::Busy(Some(op(
            "compacting",
            None,
        )))));
        assert!(matches!(a.compact_ui, CompactUi::Compacting { .. }));
    }

    #[test]
    fn poll_start_failure_sets_failed_with_retry_hint() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        let (tx, rx) = mpsc::channel::<Result<bridge::client::SummarizeOutcome, String>>();
        tx.send(Err("boom".to_string())).unwrap();
        a.compact_start = Some(rx);
        a.compact_epoch = a.session_epoch;
        a.poll_compact_session();
        assert!(a.compact_start.is_none());
        assert!(matches!(a.compact_ui, CompactUi::Failed { .. }));
        assert!(a
            .view
            .toast
            .as_ref()
            .map(|(m, _)| m.contains("压缩失败: boom"))
            .unwrap_or(false));
    }

    #[test]
    fn fold_status_succeeded_shows_seq_and_summary() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.compact_ui = CompactUi::Compacting {
            operation_id: Some("op_1".to_string()),
            phase: None,
            upto_seq: None,
            can_cancel: true,
        };
        let mut operation = op("succeeded", Some(12));
        operation.summary = Some("the summary".to_string());
        a.fold_compaction_status(Ok(bridge::client::CompactionStatus {
            ok: true,
            operation: Some(operation),
            can_compact: true,
            ..Default::default()
        }));
        assert_eq!(
            a.compact_ui,
            CompactUi::Succeeded {
                upto_seq: Some(12),
                summary: Some("the summary".to_string())
            }
        );
        assert!(a
            .view
            .toast
            .as_ref()
            .map(|(m, _)| m.contains("seq 12"))
            .unwrap_or(false));
        // `/compact summary` exposes the summary.
        a.show_compaction_summary();
        assert!(a.view.modal.visible);
    }

    #[test]
    fn fold_status_failed_shows_retry() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.compact_ui = CompactUi::Compacting {
            operation_id: Some("op_1".to_string()),
            phase: None,
            upto_seq: None,
            can_cancel: true,
        };
        let mut operation = op("failed", None);
        operation.error = Some("model timeout".to_string());
        a.fold_compaction_status(Ok(bridge::client::CompactionStatus {
            ok: false,
            operation: Some(operation),
            can_compact: true,
            ..Default::default()
        }));
        assert!(matches!(a.compact_ui, CompactUi::Failed { .. }));
        assert!(a
            .view
            .toast
            .as_ref()
            .map(|(m, _)| m.contains("重试"))
            .unwrap_or(false));
    }

    #[test]
    fn fold_status_cancelled_sets_cancelled_with_retry() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.compact_ui = CompactUi::Compacting {
            operation_id: Some("op_1".to_string()),
            phase: None,
            upto_seq: None,
            can_cancel: true,
        };
        a.fold_compaction_status(Ok(bridge::client::CompactionStatus {
            ok: true,
            operation: Some(op("cancelled", None)),
            can_compact: true,
            ..Default::default()
        }));
        assert_eq!(a.compact_ui, CompactUi::Cancelled);
        assert!(a
            .view
            .toast
            .as_ref()
            .map(|(m, _)| m.contains("重试"))
            .unwrap_or(false));
    }

    #[test]
    fn poll_compaction_stale_epoch_is_discarded() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        let (tx, rx) = mpsc::channel::<Result<bridge::client::SummarizeOutcome, String>>();
        tx.send(Ok(bridge::client::SummarizeOutcome::Accepted(None)))
            .unwrap();
        a.compact_start = Some(rx);
        a.compact_epoch = a.session_epoch;
        // Human switched/created a session while the compaction was in flight.
        a.session_epoch = a.session_epoch.wrapping_add(1);
        a.poll_compact_session();
        assert!(a.compact_start.is_none());
        assert_eq!(a.compact_ui, CompactUi::Idle, "stale result discarded");
        assert!(a.view.toast.is_none(), "stale compaction must not toast");
    }

    #[test]
    fn only_summary_rejects_without_post() {
        let mut a = app();
        a.view.current_session = Some("ses_x".to_string());
        a.compact_ui = CompactUi::OnlySummary;
        a.compact_current_session();
        assert!(a.compact_start.is_none(), "only_summary => no POST");
        assert_eq!(
            a.view.toast.as_ref().map(|(m, _)| m.as_str()),
            Some("只有一份摘要，暂无可压缩内容")
        );
    }

    #[test]
    fn cancel_without_active_is_noop() {
        let mut a = app();
        a.view.current_session = Some("ses_x".to_string());
        a.cancel_current_compaction();
        assert!(a.compact_cancel.is_none());
        assert_eq!(
            a.view.toast.as_ref().map(|(m, _)| m.as_str()),
            Some("当前没有可终止的压缩")
        );
    }

    #[test]
    fn cancel_active_spawns_cancel_worker() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_x".to_string());
        a.compact_ui = CompactUi::Compacting {
            operation_id: Some("op_1".to_string()),
            phase: None,
            upto_seq: None,
            can_cancel: true,
        };
        a.cancel_current_compaction();
        assert!(a.compact_cancel.is_some());
        assert!(a
            .view
            .toast
            .as_ref()
            .map(|(m, _)| m.contains("正在终止压缩"))
            .unwrap_or(false));
    }

    #[test]
    fn apply_intent_compact_routes_to_compact_state_machine() {
        let mut a = app();
        // No current session → the compact path toasts and does not spawn.
        a.apply_intent(ui::command::Intent::CompactSession);
        assert!(a.compact_start.is_none());
        assert_eq!(
            a.view.toast.as_ref().map(|(m, _)| m.as_str()),
            Some("当前无会话可压缩")
        );
    }

    #[test]
    fn apply_intent_cancel_routes_to_cancel_state_machine() {
        let mut a = app();
        a.apply_intent(ui::command::Intent::CompactCancel);
        assert_eq!(
            a.view.toast.as_ref().map(|(m, _)| m.as_str()),
            Some("当前没有可终止的压缩")
        );
    }

    #[test]
    fn new_session_resets_compaction_state() {
        let mut a = app();
        a.view.current_session = Some("ses_x".to_string());
        a.compact_ui = CompactUi::Succeeded {
            upto_seq: Some(9),
            summary: Some("s".to_string()),
        };
        a.view.compact_status = Some("已压缩至 seq 9".to_string());
        a.create_new_session();
        assert_eq!(a.compact_ui, CompactUi::Idle);
        assert!(a.view.compact_status.is_none());
    }

    /// Red-first: only `Compacting` drives the breathing flag + per-tick pulse;
    /// Red-first: only `Compacting` drives the breathing flag + wall-clock anchor;
    /// every terminal/idle state resets both. Pre-feature this fails (sync never
    /// touches `compact_since`).
    #[test]
    fn compact_sync_drives_breathing_active_and_pulse() {
        let mut a = app();
        a.view.current_session = Some("ses_x".to_string());

        // Idle: never active; stale anchor is cleared.
        a.view.compact_active = true;
        a.view.compact_since = Some(Instant::now());
        a.compact_ui = CompactUi::Idle;
        a.sync_compact_status_label();
        assert!(!a.view.compact_active, "idle must not be active");
        assert!(a.view.compact_since.is_none(), "idle must clear compact_since");

        // Compacting: active + anchor set exactly once (no per-tick bump).
        a.compact_ui = CompactUi::Compacting {
            operation_id: Some("op".to_string()),
            phase: None,
            upto_seq: None,
            can_cancel: true,
        };
        a.sync_compact_status_label();
        assert!(a.view.compact_active, "compacting must be active");
        let anchor = a.view.compact_since;
        assert!(anchor.is_some(), "compacting must set a wall-clock anchor");
        // A second sync must not reset the anchor (breathing keeps its phase).
        a.sync_compact_status_label();
        assert_eq!(
            a.view.compact_since.map(|t| t.elapsed().as_secs_f64() >= 0.0),
            Some(true),
            "anchor must persist across ticks"
        );
        assert!(
            a.view.compact_since.is_some(),
            "anchor must survive a second sync"
        );

        // Succeeded: not active; anchor cleared.
        a.compact_ui = CompactUi::Succeeded {
            upto_seq: Some(3),
            summary: None,
        };
        a.sync_compact_status_label();
        assert!(!a.view.compact_active, "succeeded must not breathe");
        assert!(a.view.compact_since.is_none(), "succeeded must clear anchor");
    }

    /// Switching / creating a session must clear the breathing animation too.
    #[test]
    fn reset_compact_ui_clears_breathing() {
        let mut a = app();
        a.view.current_session = Some("ses_a".to_string());
        a.compact_ui = CompactUi::Compacting {
            operation_id: None,
            phase: None,
            upto_seq: None,
            can_cancel: true,
        };
        a.sync_compact_status_label();
        assert!(a.view.compact_active, "compacting must be active before reset");
        assert!(a.view.compact_since.is_some(), "compacting must have an anchor");

        a.create_new_session();
        assert!(!a.view.compact_active, "new session must reset breathing");
        assert!(a.view.compact_since.is_none(), "new session must clear anchor");
    }

    #[test]
    fn retry_history_without_error_is_a_silent_noop() {
        let mut a = app();
        a.retry_history();
        assert!(a.history.load.is_none(), "no error → no background retry");
        // Non-error lifecycle outcomes must not occupy the footer hint row.
        assert!(
            a.view.toast.is_none(),
            "retry without error must not toast: {:?}",
            a.view.toast
        );
    }

    #[test]
    fn startup_and_info_paths_do_not_occupy_hint_row() {
        let mut a = app();
        // Startup mode banner (marker) must be silent — the status line already
        // shows the mode.
        a.push_banner();
        assert!(
            a.view.toast.is_none(),
            "push_banner must not toast: {:?}",
            a.view.toast
        );

        // Theme change is informational.
        a.set_theme(ui::theme::Theme::Dark);
        assert!(
            a.view.toast.is_none(),
            "theme change must not toast: {:?}",
            a.view.toast
        );

        // Returning Home is visible from the Home screen itself.
        a.create_new_session();
        assert!(
            a.view.toast.is_none(),
            "create_new_session must not toast: {:?}",
            a.view.toast
        );

        // Interrupt acknowledgement is informational (idle status reflects it).
        a.view.busy = true;
        a.request_interrupt();
        assert!(
            a.view.toast.is_none(),
            "request_interrupt must not toast: {:?}",
            a.view.toast
        );
        assert!(!a.view.busy, "interrupt must clear busy");
    }

    #[test]
    fn history_completion_is_silent_not_a_toast() {
        let mut a = app();
        a.view.current_session = Some("ses_x".into());
        let page = HistoryPage {
            session_id: "ses_x".into(),
            parts: vec![HistoryPart {
                message_id: "m1".into(),
                part_id: "p1".into(),
                call_id: None,
                role: "user".into(),
                kind: "text".into(),
                text: "hi".into(),
                tool_name: None,
                tool_state: None,
                tool_input: None,
                prompt_input_tokens: None,
            }],
            next_cursor: None,
        };
        a.apply_history_page(page, HistoryLoadMode::Initial, false);
        assert!(
            a.view.toast.is_none(),
            "history completion must not toast: {:?}",
            a.view.toast
        );

        // Empty page (empty-overwrite guard) is informational too.
        let empty = HistoryPage {
            session_id: "ses_x".into(),
            parts: Vec::new(),
            next_cursor: None,
        };
        a.apply_history_page(empty, HistoryLoadMode::Initial, false);
        assert!(
            a.view.toast.is_none(),
            "empty history must not toast: {:?}",
            a.view.toast
        );
    }

    // ---- 7E-1: `@` file completion app-level wiring -----------------------

    fn install_files(a: &mut App, files: &[&str]) {
        a.file_complete.enabled = true;
        a.file_complete.handle = Some(completion::FileIndex::from_entries(
            files.iter().map(|p| (p.to_string(), false)),
        ));
    }

    #[test]
    fn at_completion_opens_and_enter_inserts_path() {
        let mut a = app();
        install_files(&mut a, &["src/main.rs", "src/lib.rs", "docs/readme.md"]);
        for c in "@m".chars() {
            a.on_char(c);
        }
        assert!(a.view.palette.visible, "typing @m must open the completion panel");
        assert!(a.file_complete.active);
        assert_eq!(
            a.file_complete.candidates.first().map(|c| c.path.as_str()),
            Some("src/main.rs"),
            "the basename match must rank first"
        );
        // The Command-kind palette routes Enter to `palette_accept`.
        a.palette_accept();
        assert_eq!(a.view.composer.text(), "@src/main.rs ");
        assert!(!a.view.palette.visible);
        assert!(!a.file_complete.active);
    }

    #[test]
    fn at_completion_escape_closes_without_insert() {
        let mut a = app();
        install_files(&mut a, &["src/main.rs"]);
        for c in "@ma".chars() {
            a.on_char(c);
        }
        assert!(a.file_complete.active);
        // Esc on the Command-kind palette calls `palette_close`.
        a.palette_close();
        assert!(!a.view.palette.visible);
        assert!(!a.file_complete.active);
        assert_eq!(a.view.composer.text(), "@ma", "Esc must not insert or alter text");
    }

    #[test]
    fn at_completion_disabled_never_opens() {
        let mut a = app();
        install_files(&mut a, &["src/main.rs"]);
        a.file_complete.enabled = false;
        for c in "@ma".chars() {
            a.on_char(c);
        }
        assert!(!a.view.palette.visible);
        assert!(!a.file_complete.active);
        assert_eq!(a.view.composer.text(), "@ma");
    }

    #[test]
    fn plain_enter_still_submits_without_at_context() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        install_files(&mut a, &["src/main.rs"]);
        for c in "hello".chars() {
            a.on_char(c);
        }
        assert!(!a.view.palette.visible, "no @token → no completion panel");
        assert!(!a.file_complete.active);
        a.submit_current_line();
        assert!(
            a.view.composer.text().is_empty(),
            "ordinary Enter must still submit (consume) the line"
        );
    }

    // ---- F702 S3-TUI: CLI parsing + intent effect + status labels -------------

    #[test]
    fn parse_bridge_url_forms_and_last_wins() {
        assert_eq!(parse_bridge_url(&[]), DEFAULT_BRIDGE_URL);
        assert_eq!(
            parse_bridge_url(&["--bridge".to_string(), "http://a:1".to_string()]),
            "http://a:1"
        );
        assert_eq!(
            parse_bridge_url(&["--bridge=http://b:2".to_string()]),
            "http://b:2"
        );
        // The last occurrence wins.
        assert_eq!(
            parse_bridge_url(&[
                "--bridge".to_string(),
                "http://first:1".to_string(),
                "--bridge=http://last:2".to_string(),
            ]),
            "http://last:2"
        );
        // `--bridge` with no following value is ignored (keeps the default).
        assert_eq!(
            parse_bridge_url(&["--bridge".to_string()]),
            DEFAULT_BRIDGE_URL
        );
    }

    #[test]
    fn mode_labels_distinguish_three_modes() {
        let root = mode_label_for(SurfaceMode::Root);
        let gui = mode_label_for(SurfaceMode::RootGui);
        let spawned = mode_label_for(SurfaceMode::Spawned);
        assert!(root.contains("ROOT") && root.contains("可裁决"));
        assert!(gui.contains("ROOT") && gui.contains("GUI"));
        assert!(spawned.contains("SPAWNED") && spawned.contains("无裁决通道"));
        assert_ne!(root, gui);
    }

    #[test]
    fn decision_labels_map_allow_deny_and_other() {
        assert_eq!(decision_label("allow"), "通过");
        assert_eq!(decision_label("deny"), "否决");
        assert_eq!(decision_label("anything-else"), "已提交");
    }

    #[test]
    fn short_id_and_display_title_fall_back_safely() {
        assert_eq!(short_id("short"), "short");
        assert_eq!(short_id("0123456789"), "0123456789");
        let long = short_id("ses_0123456789");
        assert!(long.ends_with('…') && !long.contains("0123456789"));
        let fam = "👨\u{200D}👩\u{200D}👧\u{200D}👦";
        let gshort = short_id(&fam.repeat(11));
        let body = gshort.strip_suffix('…').expect("ellipsis");
        let gs: Vec<&str> =
            unicode_segmentation::UnicodeSegmentation::graphemes(body, true).collect();
        assert_eq!(gs.len(), 8);
        assert!(gs.iter().all(|g| *g == fam), "split cluster: {gshort:?}");

        let titled = SessionInfo {
            id: "ses_a".into(),
            title: "  标题  ".into(),
            parent: None,
            created_at: None,
            updated_at: None,
            workspace_root: None,
            ..Default::default()
        };
        assert_eq!(display_title(&titled), "标题");
        let untitled = SessionInfo {
            id: "ses_longidentifier".into(),
            title: "   ".into(),
            parent: None,
            created_at: None,
            updated_at: None,
            workspace_root: None,
            ..Default::default()
        };
        assert_eq!(display_title(&untitled), short_id("ses_longidentifier"));
    }

    #[test]
    fn apply_intent_clear_empties_composer_only() {
        let mut a = app();
        for c in "/clear leftover".chars() {
            a.on_char(c);
        }
        a.view.current_session = Some("ses_keep".into());
        a.apply_intent(ui::command::Intent::Clear);
        assert!(a.view.composer.is_empty(), "/clear must empty the buffer");
        assert_eq!(
            a.view.current_session.as_deref(),
            Some("ses_keep"),
            "/clear must not switch/exit"
        );
        assert!(a.running);
    }

    #[test]
    fn apply_intent_theme_valid_and_invalid() {
        let mut a = app();
        a.apply_intent(ui::command::Intent::SetTheme("light".into()));
        assert_eq!(a.view.theme, ui::theme::Theme::Light);

        a.apply_intent(ui::command::Intent::SetTheme("neon".into()));
        assert_eq!(
            a.view.theme,
            ui::theme::Theme::Light,
            "invalid theme must not change the theme"
        );
        assert!(a.view.modal.visible);
        assert!(a.view.modal.message.contains("未知主题"));
    }

    #[test]
    fn apply_intent_mode_is_display_only() {
        let mut a = app();
        a.force_mode_for_test(SurfaceMode::Root);
        a.apply_intent(ui::command::Intent::SetMode(ui::command::ModeArg::Spawned));
        assert_eq!(
            a.mode,
            SurfaceMode::Root,
            "/mode must not change the real SurfaceMode"
        );
        assert!(a.view.modal.visible);
        assert!(a.view.modal.message.contains("不改变实际 SurfaceMode"));
    }

    #[test]
    fn restore_session_binds_without_clearing_timeline() {
        let mut a = app();
        a.view.current_session = Some("ses_old".into());
        a.view.transcript.push_text("live content");
        a.restore_session("  ses_new  ");
        assert_eq!(a.view.current_session.as_deref(), Some("ses_new"));
        assert_eq!(a.session_id.as_deref(), Some("ses_new"));
        assert!(
            !a.view.transcript.is_empty(),
            "restore must not wipe already-rendered content"
        );
        assert_eq!(
            a.history.load.as_ref().map(|l| l.session_id.as_str()),
            Some("ses_new")
        );
    }

    #[test]
    fn restore_session_empty_is_noop() {
        let mut a = app();
        a.restore_session("   ");
        assert!(a.view.current_session.is_none());
        assert!(a.history.load.is_none());
    }

    #[test]
    fn submit_decision_without_pending_is_noop() {
        let mut a = app();
        a.force_mode_for_test(SurfaceMode::Root);
        a.submit_decision("allow");
        assert!(a.view.pending.is_none());
        assert!(!a.view.modal.visible);
    }

    #[test]
    fn submit_decision_governance_requires_submission_id_and_keeps_pending() {
        let mut a = app();
        a.force_mode_for_test(SurfaceMode::Root);
        a.view.pending = Some(crate::bridge::event_adapter::PendingDecision {
            source: "governance_question".to_string(),
            session_id: "ses_x".to_string(),
            request_id: "req_1".to_string(),
            submission_id: String::new(),
            question_id: "q_1".to_string(),
            title: "是否受理？".to_string(),
            options: vec!["受理".to_string()],
        });
        a.submit_decision("allow");
        assert!(
            a.view.pending.is_some(),
            "pending must be kept when submission_id is missing"
        );
        assert!(a.view.modal.visible);
        assert!(a.view.modal.message.contains("submission_id"));
    }

    #[test]
    fn red_first_bridge_url_default_counterfactual() {
        let got = parse_bridge_url(&[]);
        if std::env::var("F42_TUI_APP_RED").is_ok() {
            assert_eq!(
                got, "http://wrong-default",
                "RED: default must be wrong (counterfactual must fail)"
            );
        } else {
            assert_eq!(got, DEFAULT_BRIDGE_URL);
        }
    }

    // ---- W7M: turn lifecycle / leader persistence / mode ------------------

    /// W7M-B: the Ctrl+X which-key panel must NOT be auto-closed by a tick 60s
    /// later. `expire_timers` is the tick's time bookkeeping (no network).
    #[test]
    fn ctrl_x_panel_persists_past_60s_red_first() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.arm_leader();
        // Pretend the panel was opened 61s ago.
        a.view.leader_armed = Some(Instant::now() - Duration::from_secs(61));
        a.expire_timers(Instant::now());
        if std::env::var("F42_LEADER_PERSIST_RED").is_ok() {
            assert!(
                !a.leader_active(),
                "RED: panel must auto-close (counterfactual must fail)"
            );
        } else {
            assert!(a.leader_active(), "Ctrl+X panel must survive 60s of ticks");
        }
        // Esc closes it (the only allowed close besides a leader key / Ctrl+X).
        a.on_escape();
        assert!(!a.leader_active(), "Esc must close the leader panel");
    }

    /// W7M-A fallback: busy + no accepted frame for 30s => `stalled` (rendered
    /// as "无响应", not an endless spinner).
    #[test]
    fn stall_flag_after_30s_without_events_red_first() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.busy = true;
        a.view.busy_since = Some(Instant::now());
        a.view.last_event_at = Some(Instant::now() - Duration::from_secs(31));
        a.expire_timers(Instant::now());
        if std::env::var("F42_STALL_RED").is_ok() {
            assert!(!a.view.stalled, "RED: stall must not trigger (counterfactual)");
        } else {
            assert!(a.view.stalled, "30s without events must mark the turn stalled");
        }
        // A fresh event clears the stall.
        a.view.last_event_at = Some(Instant::now());
        a.expire_timers(Instant::now());
        assert!(!a.view.stalled, "recent activity must clear the stall flag");
    }

    /// C4: a live tool-generation phase is real progress — even with a stale
    /// liveness clock (a phase frame that arrived before the 30s poll), the stall
    /// fallback must not fire while a phase is present.
    #[test]
    fn phase_present_suppresses_stall_red_first() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.busy = true;
        a.view.busy_since = Some(Instant::now());
        a.view.last_event_at = Some(Instant::now() - Duration::from_secs(31));
        a.view.phase = Some("write".to_string());
        a.view.phase_since = Some(Instant::now() - Duration::from_secs(12));
        a.expire_timers(Instant::now());
        if std::env::var("C4_PHASE_STALL_RED").is_ok() {
            assert!(
                a.view.stalled,
                "RED: a live phase must wrongly trigger the stall (counterfactual)"
            );
        } else {
            assert!(
                !a.view.stalled,
                "a live phase must suppress the stall flag"
            );
        }
    }

    /// W7M-F: `/mode <tier>` surfaces a clear outcome (success or actionable
    /// failure) and never silently no-ops. Uses an unreachable bridge so the
    /// error path is deterministic; the token file (if any) is only read.
    #[test]
    fn set_gov_mode_surfaces_outcome() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.apply_intent(ui::command::Intent::SetGovMode(ui::command::GovMode::Command));
        assert!(a.view.modal.visible, "mode switch must report an outcome");
        let msg = a.view.modal.message.clone();
        assert!(
            msg.contains("档位") || msg.contains("无权限"),
            "mode outcome must mention 档位/无权限, got {msg:?}"
        );
    }

    // ---- F702 TUI async-send: RED/GREEN blocking probe + SSE replay ----------

    /// Spawn a minimal fake bridge on 127.0.0.1:0. `create_ms` delays
    /// `POST /api/session` (lazy session create), `prompt_ms` delays
    /// `POST /api/session/:id/prompt`. Both answer with valid JSON.
    fn spawn_fake_bridge(create_ms: u64, prompt_ms: u64) -> String {
        use std::io::{Read, Write};
        use std::net::TcpListener;
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let addr = listener.local_addr().unwrap();
        std::thread::spawn(move || {
            for conn in listener.incoming() {
                let Ok(mut stream) = conn else { continue };
                std::thread::spawn(move || {
                    let mut buf = Vec::new();
                    let mut tmp = [0u8; 2048];
                    loop {
                        match stream.read(&mut tmp) {
                            Ok(0) => break,
                            Ok(n) => {
                                buf.extend_from_slice(&tmp[..n]);
                                if buf.windows(4).any(|w| w == b"\r\n\r\n") {
                                    break;
                                }
                            }
                            Err(_) => break,
                        }
                    }
                    let req = String::from_utf8_lossy(&buf).to_string();
                    let first = req.lines().next().unwrap_or("").to_string();
                    let is_prompt = first.contains("/prompt");
                    let is_create = !is_prompt && first.contains("POST /api/session ");
                    let delay = if is_prompt {
                        prompt_ms
                    } else if is_create {
                        create_ms
                    } else {
                        0
                    };
                    if delay > 0 {
                        std::thread::sleep(Duration::from_millis(delay));
                    }
                    let body = if is_prompt {
                        "{\"ok\":true}"
                    } else {
                        "{\"data\":{\"id\":\"ses_probe\"}}"
                    };
                    let resp = format!(
                        "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                        body.len(),
                        body
                    );
                    let _ = stream.write_all(resp.as_bytes());
                    let _ = stream.flush();
                });
            }
        });
        format!("http://{}", addr)
    }

    /// Spawn a minimal fake bridge that records every request as `(first_line,
    /// body)`. Used to assert what the prompt worker actually puts on the wire
    /// (e.g. that a reused-session prompt carries the current `model`).
    fn spawn_capturing_bridge() -> (String, std::sync::Arc<std::sync::Mutex<Vec<(String, String)>>>) {
        use std::io::{Read, Write};
        use std::net::TcpListener;
        use std::sync::{Arc, Mutex};
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let addr = listener.local_addr().unwrap();
        let captured: Arc<Mutex<Vec<(String, String)>>> = Arc::new(Mutex::new(Vec::new()));
        let sink = Arc::clone(&captured);
        std::thread::spawn(move || {
            for conn in listener.incoming() {
                let Ok(mut stream) = conn else { continue };
                let sink = Arc::clone(&sink);
                std::thread::spawn(move || {
                    let mut buf = Vec::new();
                    let mut tmp = [0u8; 2048];
                    loop {
                        match stream.read(&mut tmp) {
                            Ok(0) => break,
                            Ok(n) => {
                                buf.extend_from_slice(&tmp[..n]);
                                if let Some(pos) = buf.windows(4).position(|w| w == b"\r\n\r\n") {
                                    // Read exactly the declared Content-Length body.
                                    let head = String::from_utf8_lossy(&buf[..pos]).to_string();
                                    let want = head
                                        .lines()
                                        .find_map(|l| {
                                            let l = l.to_ascii_lowercase();
                                            l.strip_prefix("content-length:")
                                                .map(|v| v.trim().to_string())
                                        })
                                        .and_then(|s| s.parse::<usize>().ok())
                                        .unwrap_or(0);
                                    while buf.len() < pos + 4 + want {
                                        match stream.read(&mut tmp) {
                                            Ok(0) => break,
                                            Ok(n) => buf.extend_from_slice(&tmp[..n]),
                                            Err(_) => break,
                                        }
                                    }
                                    break;
                                }
                            }
                            Err(_) => break,
                        }
                    }
                    let req = String::from_utf8_lossy(&buf).to_string();
                    let first = req.lines().next().unwrap_or("").to_string();
                    let body = req
                        .split_once("\r\n\r\n")
                        .map(|(_, b)| b.to_string())
                        .unwrap_or_default();
                    let is_prompt = first.contains("/prompt");
                    let is_create = !is_prompt && first.contains("POST /api/session ");
                    sink.lock().unwrap().push((first, body));
                    let resp_body = if is_prompt {
                        "{\"ok\":true}"
                    } else if is_create {
                        "{\"data\":{\"id\":\"ses_captured\"}}"
                    } else {
                        "{}"
                    };
                    let resp = format!(
                        "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                        resp_body.len(),
                        resp_body
                    );
                    let _ = stream.write_all(resp.as_bytes());
                    let _ = stream.flush();
                });
            }
        });
        (format!("http://{}", addr), captured)
    }

    fn now_millis() -> u128 {
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_millis())
            .unwrap_or(0)
    }

    /// RED/GREEN probe. `TUI_PROBE_MODE=legacy_inline` reproduces the pre-change
    /// send path exactly (create_session + post_prompt inline on the calling
    /// thread = what `send_prompt` used to do) and shows it blocks the caller for
    /// the full round trip. `TUI_PROBE_MODE=async` drives the new `send_prompt`
    /// and shows it returns immediately while the worker finishes in the
    /// background. Writes numbers to `TUI_PROBE_OUT` (JSON). Measurement only —
    /// always passes so both phases can record.
    #[test]
    fn probe_send_prompt_blocking() {
        let Ok(out_path) = std::env::var("TUI_PROBE_OUT") else {
            return;
        };
        let mode = std::env::var("TUI_PROBE_MODE").unwrap_or_else(|_| "async".to_string());
        let create_ms = std::env::var("TUI_PROBE_CREATE_MS")
            .ok()
            .and_then(|s| s.parse().ok())
            .unwrap_or(700u64);
        let prompt_ms = std::env::var("TUI_PROBE_PROMPT_MS")
            .ok()
            .and_then(|s| s.parse().ok())
            .unwrap_or(300u64);
        let base = spawn_fake_bridge(create_ms, prompt_ms);
        let round_trip = (create_ms + prompt_ms) as f64;

        let (submit_ms, completion_ms, current_at_submit, busy_at_submit, user_at_submit) =
            if mode == "legacy_inline" {
                // Faithful reconstruction of the OLD send_prompt: both REST calls
                // run inline on the caller (UI) thread.
                let client = crate::bridge::client::BridgeClient::new(&base);
                let t0 = Instant::now();
                let sid = client.create_session(None).unwrap_or_default();
                let _ = client.post_prompt(&sid, "hello");
                let submit_ms = t0.elapsed().as_secs_f64() * 1000.0;
                (submit_ms, submit_ms, true, true, true)
            } else {
                let mut a = App::new(base);
                let t0 = Instant::now();
                a.send_prompt("hello");
                let submit_ms = t0.elapsed().as_secs_f64() * 1000.0;
                let current_at_submit = a.view.current_session.is_some();
                let busy_at_submit = a.view.busy;
                let user_at_submit = !a.view.transcript.is_empty();
                let deadline = Instant::now() + Duration::from_secs(20);
                while a.view.current_session.is_none() && Instant::now() < deadline {
                    a.tick();
                    std::thread::sleep(Duration::from_millis(5));
                }
                let completion_ms = t0.elapsed().as_secs_f64() * 1000.0;
                (
                    submit_ms,
                    completion_ms,
                    current_at_submit,
                    busy_at_submit,
                    user_at_submit,
                )
            };

        let ui_thread_blocked = submit_ms >= round_trip * 0.5;
        let json = serde_json::json!({
            "probe": "send_prompt_blocking",
            "mode": mode,
            "create_delay_ms": create_ms,
            "prompt_delay_ms": prompt_ms,
            "round_trip_ms": round_trip,
            "submit_return_ms": submit_ms,
            "completion_ms": completion_ms,
            "current_session_bound_at_submit": current_at_submit,
            "busy_at_submit": busy_at_submit,
            "user_line_at_submit": user_at_submit,
            "ui_thread_blocked": ui_thread_blocked,
            "next_tick_would_wait_ms": submit_ms,
            "note": "legacy_inline = old inline create_session+post_prompt (submit_return ~= full round trip => UI blocked). async = new send_prompt (submit_return << round trip => non-blocking; worker completes in background).",
            "ts_ms": now_millis(),
        });
        let _ = std::fs::write(&out_path, serde_json::to_vec_pretty(&json).unwrap());
    }

    /// Env-gated SSE replay: read captured `{event,data}` frames (one JSON per
    /// line, from the live bridge) and feed them through `apply_event`, asserting
    /// the transcript grows monotonically across delta frames — i.e. the TUI
    /// adapter renders incrementally given incremental frames. Writes a summary
    /// to `TUI_REPLAY_OUT`. Skips silently when the env vars are absent.
    #[test]
    fn replay_captured_sse_grows_incrementally() {
        let (Ok(path), Ok(out)) = (
            std::env::var("TUI_REPLAY_SSE"),
            std::env::var("TUI_REPLAY_OUT"),
        ) else {
            return;
        };
        let sid = std::env::var("TUI_REPLAY_SID").unwrap_or_default();
        let raw = std::fs::read_to_string(&path).unwrap_or_default();
        let mut a = App::new("http://127.0.0.1:1".to_string());
        if !sid.is_empty() {
            a.view.current_session = Some(sid);
        }
        let mut lengths: Vec<usize> = Vec::new();
        let mut frames = 0usize;
        for line in raw.lines() {
            let line = line.trim();
            if line.is_empty() {
                continue;
            }
            let Ok(v) = serde_json::from_str::<serde_json::Value>(line) else {
                continue;
            };
            let ev = crate::bridge::client::RawEvent {
                event: v.get("event").and_then(|x| x.as_str()).unwrap_or("").to_string(),
                data: v.get("data").and_then(|x| x.as_str()).unwrap_or("").to_string(),
            };
            crate::bridge::event_adapter::apply_event(ev, &mut a.view);
            lengths.push(a.view.transcript.len());
            frames += 1;
        }
        let monotonic = lengths.windows(2).all(|w| w[1] >= w[0]);
        let first = lengths.first().copied().unwrap_or(0);
        let last = lengths.last().copied().unwrap_or(0);
        let json = serde_json::json!({
            "probe": "replay_sse_incremental",
            "frames": frames,
            "transcript_len_first": first,
            "transcript_len_last": last,
            "grew": last > first,
            "monotonic": monotonic,
            "lengths_tail": lengths.iter().rev().take(8).rev().collect::<Vec<_>>(),
            "ts_ms": now_millis(),
        });
        let _ = std::fs::write(&out, serde_json::to_vec_pretty(&json).unwrap());
    }

    // ---- f45 P13: /agent binding, badge, turn freeze (B5 wiring) ----------

    /// Install a successful bind transport + warm the metadata cache so the set
    /// path performs no network I/O in unit tests.
    fn install_bind_ok(a: &mut App, ids: &[&str]) {
        a.bind_result_override = Some(Ok(()));
        for id in ids {
            a.agent_infos.insert(
                (*id).to_string(),
                AgentInfo {
                    id: (*id).to_string(),
                    name: (*id).to_string(),
                    description: String::new(),
                    mode: "all".to_string(),
                    model: None,
                    variant: None,
                },
            );
        }
    }

    #[test]
    fn agent_set_off_switches_binding_and_badge() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        install_bind_ok(&mut a, &["my-agent"]);
        a.view.current_session = Some("ses_a".to_string());
        assert_eq!(a.effective_binding(), "eureka");
        assert!(a.view.agent_label.is_none());

        a.apply_intent(ui::command::Intent::SetAgent("my-agent".to_string()));
        assert_eq!(a.effective_binding(), "my-agent");
        assert_eq!(a.view.agent_label.as_deref(), Some("my-agent"));

        a.apply_intent(ui::command::Intent::AgentOff);
        assert_eq!(a.effective_binding(), "eureka");
        assert!(a.view.agent_label.is_none(), "off must clear the badge");
    }

    #[test]
    fn agent_set_and_off_are_frozen_while_turn_runs() {
        // set frozen
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_a".to_string());
        a.view.busy = true;
        a.apply_intent(ui::command::Intent::SetAgent("my-agent".to_string()));
        assert_eq!(a.effective_binding(), "eureka", "busy set must not bind");
        assert!(a.session_bindings.is_empty(), "no local binding may leak through");
        assert!(
            a.view.modal.message.contains("回合进行中，已冻结"),
            "busy set must explain the freeze: {}",
            a.view.modal.message
        );

        // off frozen (bind first while idle, then start a turn)
        let mut b = App::new("http://127.0.0.1:1".to_string());
        install_bind_ok(&mut b, &["my-agent"]);
        b.view.current_session = Some("ses_b".to_string());
        b.apply_intent(ui::command::Intent::SetAgent("my-agent".to_string()));
        b.view.modal.close_all();
        b.view.busy = true;
        b.apply_intent(ui::command::Intent::AgentOff);
        assert_eq!(b.effective_binding(), "my-agent", "busy off must not unbind");
        assert!(
            b.view.modal.message.contains("回合进行中，已冻结"),
            "busy off must explain the freeze: {}",
            b.view.modal.message
        );
    }

    #[test]
    fn agent_bind_busy_409_freezes_and_does_not_bind() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_a".to_string());
        a.bind_result_override = Some(Err(BindAgentError::Busy("busy".to_string())));
        a.apply_intent(ui::command::Intent::SetAgent("my-agent".to_string()));
        assert!(
            !a.session_bindings.contains_key("ses_a"),
            "a 409 busy bind must not bind locally"
        );
        assert!(a.view.agent_label.is_none());
        assert!(
            a.view.modal.message.contains("回合进行中，已冻结"),
            "409 must surface the V3 freeze: {}",
            a.view.modal.message
        );
    }

    #[test]
    fn agent_bind_not_found_fails_loud_without_binding() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_a".to_string());
        a.bind_result_override = Some(Err(BindAgentError::NotFound("no such session".into())));
        a.apply_intent(ui::command::Intent::SetAgent("my-agent".to_string()));
        assert!(!a.session_bindings.contains_key("ses_a"));
        assert!(
            a.view.modal.message.contains("切换代理失败"),
            "404 must fail loud: {}",
            a.view.modal.message
        );
    }

    #[test]
    fn agent_set_without_session_stages_pending() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.apply_intent(ui::command::Intent::SetAgent("my-agent".to_string()));
        assert!(a.session_bindings.is_empty(), "no session -> no direct binding");
        assert_eq!(a.pending_agent.as_deref(), Some("my-agent"), "staged for lazy create");
        assert!(
            a.view.modal.message.contains("未选择会话"),
            "must explain the staging: {}",
            a.view.modal.message
        );
        // `/new` resets to eureka (J4).
        a.create_new_session();
        assert!(a.pending_agent.is_none(), "/new must clear the staged agent");
    }

    #[test]
    fn agent_info_reports_current_binding() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_a".to_string());
        a.apply_intent(ui::command::Intent::AgentInfo);
        assert!(a.view.modal.message.contains("eureka"));
        a.view.modal.close_all();
        install_bind_ok(&mut a, &["my-agent"]);
        a.apply_intent(ui::command::Intent::SetAgent("my-agent".to_string()));
        a.view.modal.close_all();
        a.apply_intent(ui::command::Intent::AgentInfo);
        assert!(
            a.view.modal.message.contains("my-agent"),
            "info must report the active binding: {}",
            a.view.modal.message
        );
    }

    #[test]
    fn switching_sessions_reflects_their_bindings() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        install_bind_ok(&mut a, &["my-agent"]);
        let ws = Some(a.workspace_root.clone());
        a.view
            .sessions
            .insert("ses_a".to_string(), (None, "A".to_string(), ws.clone()));
        a.view
            .sessions
            .insert("ses_b".to_string(), (None, "B".to_string(), ws));
        a.view.current_session = Some("ses_a".to_string());
        a.session_id = Some("ses_a".to_string());
        a.apply_intent(ui::command::Intent::SetAgent("my-agent".to_string()));
        assert_eq!(a.view.agent_label.as_deref(), Some("my-agent"));

        a.switch_session("ses_b");
        assert_eq!(a.effective_binding(), "eureka", "session B is unbound (J4)");
        assert!(a.view.agent_label.is_none());

        a.switch_session("ses_a");
        assert_eq!(a.view.agent_label.as_deref(), Some("my-agent"), "binding is per session");
    }

    #[test]
    fn new_session_resets_binding_to_eureka() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        install_bind_ok(&mut a, &["my-agent"]);
        a.view.current_session = Some("ses_a".to_string());
        a.apply_intent(ui::command::Intent::SetAgent("my-agent".to_string()));
        assert_eq!(a.view.agent_label.as_deref(), Some("my-agent"));
        a.create_new_session();
        assert_eq!(a.effective_binding(), "eureka");
        assert!(a.view.agent_label.is_none());
        assert!(a.pending_agent.is_none());
    }

    #[test]
    fn agent_metadata_drives_badge_model_and_variant() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.view.current_session = Some("ses_a".to_string());
        a.bind_result_override = Some(Ok(()));
        a.agent_infos.insert(
            "styled".to_string(),
            AgentInfo {
                id: "styled".to_string(),
                name: "styled".to_string(),
                description: "d".to_string(),
                mode: "all".to_string(),
                model: Some("m1".to_string()),
                variant: Some("fast".to_string()),
            },
        );
        a.apply_intent(ui::command::Intent::SetAgent("styled".to_string()));
        assert_eq!(a.view.agent_label.as_deref(), Some("styled"));
        assert_eq!(a.view.agent_model.as_deref(), Some("m1"));
        assert_eq!(a.view.agent_variant.as_deref(), Some("fast"));
        // Unbinding clears the metadata too.
        a.view.modal.close_all();
        a.apply_intent(ui::command::Intent::AgentOff);
        assert!(a.view.agent_model.is_none() && a.view.agent_variant.is_none());
    }

    #[test]
    fn agent_list_failure_falls_back_to_static_catalogue() {
        // Unreachable bridge: the live list fails and the static fallback opens
        // with a visible non-blocking reason (never an error-only dialog).
        let mut a = App::new("http://127.0.0.1:1".to_string());
        a.apply_intent(ui::command::Intent::AgentList);
        assert_eq!(a.view.modal.kind(), ui::modal::ModalKind::List);
        let labels = a.view.modal.list_labels();
        assert!(!labels.is_empty(), "static fallback must list rows");
        assert!(
            labels.iter().all(|l| l.contains("试用期静态")),
            "fallback rows are trial-static: {labels:?}"
        );
        assert!(
            a.view.error_banner.as_deref().unwrap_or("").contains("代理拉取失败"),
            "failure must surface a non-blocking reason"
        );
    }

    #[test]
    fn agent_for_send_uses_pending_for_lazy_then_session_binding() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        assert_eq!(a.agent_for_send(), "eureka");
        a.pending_agent = Some("pending-x".to_string());
        assert_eq!(a.agent_for_send(), "pending-x", "lazy create uses staged agent");
        // An active session ignores the staged agent and uses its own binding.
        a.view.current_session = Some("ses_a".to_string());
        a.session_bindings.insert("ses_a".to_string(), "bound-y".to_string());
        assert_eq!(a.agent_for_send(), "bound-y");
    }

    #[test]
    fn stale_send_result_is_discarded_after_new_session() {
        let mut a = App::new("http://127.0.0.1:1".to_string());
        let (tx, rx) = std::sync::mpsc::channel();
        let epoch = a.session_epoch;
        let ws = a.workspace_root.clone();
        a.send = Some(SendInflight {
            rx,
            epoch,
            workspace_root: ws,
        });
        // The human navigates away (/new bumps the epoch) while the send runs.
        a.create_new_session();
        let _ = tx.send(SendOutcome::Ok {
            session_id: "ses_stale".to_string(),
            agent: "my-agent".to_string(),
        });
        a.poll_send_prompt();
        assert!(
            a.view.current_session.is_none(),
            "a stale send must not resurrect a navigated-away session"
        );
        assert!(
            a.session_bindings.is_empty(),
            "a stale send must not leak its agent binding"
        );
        assert!(a.send.is_none(), "the in-flight slot is cleared");
    }

    // ==== 独立验证叶（2026-12-09，对抗性）：下一回合模型解析 + 复用会话跟随 -----
    mod verify_prompt_model_follow {
        use super::*;

        #[test]
        fn resolve_follows_changed_selection_and_provider() {
            // 回合 1：无选择 → env modelA / provA。
            assert_eq!(
                resolve_prompt_model(None, Some("modelA"), Some("provA")),
                ("modelA".to_string(), "provA".to_string())
            );
            // 回合 2：人类选中 modelB 且 provider 换为 provB → 新回合跟随改变。
            assert_eq!(
                resolve_prompt_model(Some("modelB"), Some("modelA"), Some("provB")),
                ("modelB".to_string(), "provB".to_string())
            );
            // 空白选择回退 env（不误带空 model）。
            assert_eq!(
                resolve_prompt_model(Some("  "), Some("modelA"), Some("provA")),
                ("modelA".to_string(), "provA".to_string())
            );
        }

    // ---- W4: /think catalog gating, selected variant, status ---------------

    #[test]
    fn think_defaults_to_auto_only_until_catalog_arrives() {
        let a = app();
        assert_eq!(a.think_levels, vec!["auto".to_string()]);
        assert!(a.selected_variant.is_none());
        assert!(a.view.think_level.is_none(), "status renders auto when unset");
    }

    #[test]
    fn apply_think_rejects_level_outside_catalog_red_first() {
        let mut a = app();
        a.think_levels = vec!["auto".to_string()];
        a.apply_intent(ui::command::Intent::SetThink("high".to_string()));
        if std::env::var("W4_CATALOG_GUARD_RED").is_ok() {
            assert_eq!(
                a.selected_variant.as_deref(),
                Some("high"),
                "RED: catalog-unreachable high must wrongly be accepted (counterfactual)"
            );
            return;
        }
        assert!(
            a.selected_variant.is_none(),
            "high must be rejected when catalog only declares auto"
        );
        assert!(a.view.modal.visible);
        assert!(a.view.modal.message.contains("不支持"));
    }

    #[test]
    fn apply_think_allowed_sets_variant_and_status() {
        let mut a = app();
        a.think_levels = vec!["auto".to_string(), "high".to_string()];
        a.apply_think("HIGH");
        assert_eq!(a.selected_variant.as_deref(), Some("high"));
        assert_eq!(a.view.think_level.as_deref(), Some("high"));
        assert!(a
            .view
            .toast
            .as_ref()
            .map(|(m, _)| m.contains("high"))
            .unwrap_or(false));
    }

    #[test]
    fn apply_think_busy_only_toasts_without_mutation() {
        let mut a = app();
        a.think_levels = vec!["auto".to_string(), "high".to_string()];
        a.view.busy = true;
        a.apply_think("high");
        assert!(a.selected_variant.is_none(), "busy turn must not change state");
        assert!(a.view.think_level.is_none());
        assert!(a
            .view
            .toast
            .as_ref()
            .map(|(m, _)| m.contains("进行中"))
            .unwrap_or(false));
    }

    #[test]
    fn think_command_runtime_is_catalog_gated() {
        // Declared level is accepted through the real command path.
        let mut a = app();
        a.think_levels = vec!["auto".to_string(), "high".to_string(), "xhigh".to_string()];
        for c in "/think xhigh".chars() {
            a.on_char(c);
        }
        a.submit_current_line();
        assert_eq!(a.selected_variant.as_deref(), Some("xhigh"));

        // Default (catalog unavailable) allows auto only; `high` is rejected.
        let mut b = app();
        for c in "/think high".chars() {
            b.on_char(c);
        }
        b.submit_current_line();
        assert!(b.selected_variant.is_none());
        assert!(b.view.modal.visible, "rejection must be explicit");
        assert!(b.view.modal.message.contains("参数无效"));
    }

    #[test]
    fn poll_think_catalog_normalizes_and_clears_stale_selection() {
        let mut a = app();
        a.selected_variant = Some("high".to_string());
        a.view.think_level = Some("high".to_string());
        let (tx, rx) = mpsc::channel();
        a.think_catalog_rx = Some(rx);
        tx.send(vec!["off".to_string()]).unwrap();
        a.poll_think_catalog();
        assert_eq!(
            a.think_levels,
            vec!["auto".to_string(), "off".to_string()],
            "auto is always present"
        );
        assert!(
            a.selected_variant.is_none(),
            "a level no longer declared must be cleared"
        );
        assert!(a.view.think_level.is_none());
    }

        #[test]
        fn reused_session_prompt_follows_second_turn_model() {
            // 同一个复用会话，两次人类输入换 model/provider → 第二次 prompt 跟随新值。
            let (base, captured) = spawn_capturing_bridge();
            let o1 = send_prompt_worker(&base, Some("ses_reuse"), "first", "eureka", "modelA", "provA", None, None);
            assert!(matches!(o1, SendOutcome::Ok { .. }), "turn 1 must succeed");
            let o2 = send_prompt_worker(&base, Some("ses_reuse"), "second", "eureka", "modelB", "provB", None, None);
            assert!(matches!(o2, SendOutcome::Ok { .. }), "turn 2 must succeed");

            let bodies = captured.lock().expect("capture lock");
            let prompts: Vec<&(String, String)> = bodies
                .iter()
                .filter(|(line, _)| line.contains("/prompt"))
                .collect();
            assert_eq!(prompts.len(), 2, "two prompt requests expected");
            // 调用是同步阻塞的，请求按序落账：prompts[0]=turn1, prompts[1]=turn2。
            let v1: serde_json::Value = serde_json::from_str(&prompts[0].1).expect("turn1 json");
            let v2: serde_json::Value = serde_json::from_str(&prompts[1].1).expect("turn2 json");
            assert_eq!(v1["model"]["id"], "modelA");
            assert_eq!(v1["model"]["providerID"], "provA");
            assert_eq!(v2["model"]["id"], "modelB", "second turn must follow new model");
            assert_eq!(v2["model"]["providerID"], "provB", "second turn must follow new provider");
            // 复用会话不应新建核会话。
            assert!(
                !bodies.iter().any(|(line, _)| line.contains("POST /api/session ")),
                "reused session must not create a new one"
            );
        }
    }

    fn unique_temp_dir(tag: &str) -> PathBuf {
        let nanos = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_nanos())
            .unwrap_or(0);
        std::env::temp_dir().join(format!(
            "eureka_tui_{tag}_{}_{}",
            std::process::id(),
            nanos
        ))
    }

    #[test]
    fn initial_workspace_drives_status_cwd() {
        let a = app();
        assert!(!a.workspace_root.trim().is_empty());
        assert!(!a.view.cwd.is_empty());
        assert_eq!(
            a.view.cwd,
            crate::workspace::workspace_basename(&a.workspace_root),
            "initial status-bar cwd must reflect the resolved workspace root"
        );
    }

    #[test]
    fn workspace_command_shows_switches_and_rejects_invalid() {
        let dir = unique_temp_dir("ws_switch");
        std::fs::create_dir_all(&dir).unwrap();
        std::fs::write(dir.join("hello.txt"), "x").unwrap();
        let path_str = dir.to_string_lossy().to_string();

        let mut a = app();
        a.file_complete.enabled = true;
        // Bare `/workspace` shows the current root visibly.
        a.apply_intent(ui::command::Intent::WorkspaceInfo);
        assert!(a.view.modal.visible);
        assert!(a.view.modal.message.contains(&a.workspace_root));
        a.view.modal.close_all();

        // Seed an old-workspace local row; it must not show after the switch.
        a.view.sessions.insert(
            "old".into(),
            (None, "Old".into(), Some(a.workspace_root.clone())),
        );

        a.apply_intent(ui::command::Intent::SetWorkspace(path_str.clone()));
        if std::env::var("TUI_WS_RED").is_ok() {
            assert_eq!(a.workspace_root, path_str, "RED: switch must apply");
            return;
        }
        assert_eq!(a.workspace_root, path_str);
        assert_eq!(a.view.cwd, crate::workspace::workspace_basename(&path_str));
        assert!(a.view.modal.message.contains("已切换工程仓"));
        assert!(
            a.view.sessions_list.is_empty(),
            "old-repo local rows must be filtered out in the new workspace"
        );
        assert_eq!(
            a.file_complete.root.as_deref(),
            Some(std::path::Path::new(&path_str)),
            "`@` completion index root must switch to the new workspace"
        );
        let hydrate = a
            .sessions_hydrate
            .as_ref()
            .expect("hydration must restart for the new workspace");
        assert!(
            crate::workspace::workspace_matches(&path_str, Some(&hydrate.workspace_root)),
            "restarted hydration must carry the new workspace"
        );
        // The rebuilt index picks up files under the new root.
        let deadline = Instant::now() + Duration::from_secs(5);
        let mut found = false;
        while Instant::now() < deadline {
            if let Some(h) = a.file_complete.handle.as_ref() {
                if h.query("hello", 10)
                    .iter()
                    .any(|c| c.path.contains("hello.txt"))
                {
                    found = true;
                    break;
                }
            }
            std::thread::sleep(Duration::from_millis(10));
        }
        assert!(found, "completion index must index files under the new root");

        // Relative / nonexistent / non-directory paths are rejected and keep
        // the original workspace root.
        let before = a.workspace_root.clone();
        let bads = vec![
            "relative\\path".to_string(),
            dir.join("does_not_exist").to_string_lossy().to_string(),
            dir.join("hello.txt").to_string_lossy().to_string(),
        ];
        for bad in bads {
            a.view.modal.close_all();
            a.apply_intent(ui::command::Intent::SetWorkspace(bad.clone()));
            assert_eq!(a.workspace_root, before, "invalid path {bad} must keep original");
            assert_eq!(
                a.view.cwd,
                crate::workspace::workspace_basename(&before),
                "cwd label must stay unchanged"
            );
            assert!(
                a.view.modal.visible && a.view.modal.message.contains("切换失败"),
                "invalid path {bad} must surface an error modal, got: {}",
                a.view.modal.message
            );
        }
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn hydrate_filters_by_workspace_and_discards_stale_results() {
        let mut a = app();
        a.workspace_root = "D:\\new".to_string();
        let row = |id: &str, ws: Option<&str>| SessionInfo {
            id: id.into(),
            title: id.into(),
            parent: None,
            created_at: None,
            updated_at: None,
            workspace_root: ws.map(|s| s.to_string()),
            ..Default::default()
        };

        // Stale result fetched for the old workspace is discarded.
        let (tx, rx) = mpsc::channel();
        tx.send(Ok(HydrateRows {
            rows: vec![row("old", Some("D:\\old"))],
            catalog: false,
        }))
        .unwrap();
        a.sessions_hydrate = Some(SessionHydrate {
            rx,
            workspace_root: "D:\\old".to_string(),
        });
        a.poll_hydrate_sessions();
        assert!(a.sessions_hydrate.is_none());
        assert!(!a.view.sessions.contains_key("old"), "stale workspace row dropped");

        // Matching hydration merges only rows strictly matching the workspace.
        let (tx, rx) = mpsc::channel();
        tx.send(Ok(HydrateRows {
            rows: vec![
                row("new", Some("d:/NEW/")),
                row("other", Some("D:\\other")),
                row("missing", None),
            ],
            catalog: false,
        }))
        .unwrap();
        a.sessions_hydrate = Some(SessionHydrate {
            rx,
            workspace_root: "D:\\new".to_string(),
        });
        a.poll_hydrate_sessions();
        assert!(a.view.sessions.contains_key("new"));
        assert!(!a.view.sessions.contains_key("other"));
        assert!(!a.view.sessions.contains_key("missing"));
        assert_eq!(a.view.sessions_list.len(), 1);
        assert_eq!(a.view.sessions_list[0].id, "new");
    }

    #[test]
    fn poll_send_prompt_records_local_session_workspace() {
        let mut a = app();
        a.workspace_root = "D:\\proj".to_string();
        let (tx, rx) = mpsc::channel();
        let epoch = a.session_epoch;
        let ws = a.workspace_root.clone();
        a.send = Some(SendInflight {
            rx,
            epoch,
            workspace_root: ws,
        });
        tx.send(SendOutcome::Ok {
            session_id: "ses_new".to_string(),
            agent: "eureka".to_string(),
        })
        .unwrap();
        a.poll_send_prompt();
        assert_eq!(a.session_id.as_deref(), Some("ses_new"));
        assert_eq!(
            a.view
                .sessions
                .get("ses_new")
                .and_then(|(_, _, ws)| ws.as_deref()),
            Some("D:\\proj"),
            "newly created session must remember the active workspace locally"
        );
        assert!(a.merged_session_list().iter().any(|s| s.id == "ses_new"));
    }

    #[test]
    fn lazy_create_body_carries_location_directory() {
        let (base, captured) = spawn_capturing_bridge();
        let outcome = send_prompt_worker(
            &base,
            None,
            "hello",
            "eureka",
            "deepseek-pro",
            "openrouter",
            None,
            Some("D:\\proj"),
        );
        assert!(matches!(outcome, SendOutcome::Ok { .. }), "send must succeed");
        let bodies = captured.lock().expect("capture lock");
        let create = bodies
            .iter()
            .find(|(line, _)| line.contains("POST /api/session "))
            .expect("a create request must have been captured");
        let v: serde_json::Value =
            serde_json::from_str(&create.1).expect("create body json");
        assert_eq!(
            v["location"]["directory"], "D:\\proj",
            "create body must carry location.directory = workspace_root"
        );
    }

    #[test]
    fn switch_session_rejects_cross_repo_id_and_keeps_state() {
        let mut a = app();
        a.workspace_root = "D:\\proj".to_string();
        a.view.workspace_root = "D:\\proj".to_string();
        a.view.current_session = Some("ses_here".to_string());
        a.session_id = Some("ses_here".to_string());
        a.view.transcript.push_text("keep-me");
        a.view
            .sessions
            .insert("ses_here".into(), (None, "Here".into(), Some("D:/PROJ/".into())));
        a.view.sessions.insert(
            "ses_other".into(),
            (None, "Other".into(), Some("D:\\other".into())),
        );
        a.view
            .sessions
            .insert("ses_bare".into(), (None, "Bare".into(), None));

        for cross in ["ses_other", "ses_bare"] {
            a.view.modal.close_all();
            a.view.toast = None;
            a.switch_session(cross);
            assert_eq!(
                a.view.current_session.as_deref(),
                Some("ses_here"),
                "cross-repo id {cross} must not switch current session"
            );
            assert_eq!(
                a.session_id.as_deref(),
                Some("ses_here"),
                "cross-repo id {cross} must not change session_id"
            );
            assert!(
                a.view.transcript.logical_rows().iter().any(|r| r.contains("keep-me")),
                "cross-repo id {cross} must not clear the current transcript"
            );
            assert!(
                a.view.modal.visible
                    && a.view.modal.message.contains("/workspace")
                    && a.view.modal.message.contains("其它工程仓"),
                "cross-repo {cross} must surface an error pointing at /workspace, got: {}",
                a.view.modal.message
            );
            assert!(
                a.view
                    .toast
                    .as_ref()
                    .map(|(m, _)| m.contains("/workspace"))
                    .unwrap_or(false),
                "cross-repo {cross} must also toast with /workspace guidance"
            );
        }
    }

    #[test]
    fn switch_session_cross_repo_rejected_even_when_current_repo_has_zero_rows() {
        // Only an other-repo row exists in the local index; the id is still found
        // in the unfiltered index → cross-repo error, NOT permissive allow/Home.
        let mut a = app();
        a.workspace_root = "D:\\proj".to_string();
        a.view.workspace_root = "D:\\proj".to_string();
        a.view.current_session = Some("ses_keep".to_string());
        a.session_id = Some("ses_keep".to_string());
        a.view
            .sessions
            .insert("ses_other".into(), (None, "Other".into(), Some("D:\\other".into())));
        a.switch_session("ses_other");
        assert_eq!(
            a.view.current_session.as_deref(),
            Some("ses_keep"),
            "cross-repo id must not be allowed when only other-repo rows exist"
        );
        assert!(a.view.modal.message.contains("/workspace"));

        // A truly unknown id with a non-empty (other-repo) index keeps the
        // existing unknown → Home semantics.
        a.view.modal.close_all();
        a.switch_session("ghost");
        assert!(a.view.current_session.is_none(), "unknown id must return Home");
        assert!(a.view.modal.message.contains("会话不存在"));
    }

    #[test]
    fn switch_session_allows_same_workspace_id() {
        let mut a = app();
        a.workspace_root = "D:\\proj".to_string();
        a.view.workspace_root = "D:\\proj".to_string();
        a.view
            .sessions
            .insert("ses_same".into(), (None, "Same".into(), Some("d:/PROJ/".into())));
        a.switch_session("ses_same");
        assert_eq!(a.view.current_session.as_deref(), Some("ses_same"));
        assert_eq!(a.session_id.as_deref(), Some("ses_same"));
        assert!(a.view.modal.message.contains("已切换到会话"));
    }

    #[test]
    fn set_workspace_invalidates_inflight_send_and_discards_old_workspace_outcome() {
        let dir = unique_temp_dir("ws_race");
        std::fs::create_dir_all(&dir).unwrap();
        let new_ws = dir.to_string_lossy().to_string();

        let mut a = app();
        a.workspace_root = "D:\\old".to_string();
        a.view.workspace_root = "D:\\old".to_string();
        a.view.current_session = Some("ses_keep".to_string());
        a.session_id = Some("ses_keep".to_string());
        let (tx, rx) = mpsc::channel();
        let epoch = a.session_epoch;
        a.send = Some(SendInflight {
            rx,
            epoch,
            workspace_root: "D:\\old".to_string(),
        });
        a.view.busy = true;
        a.view.busy_since = Some(Instant::now());

        a.set_workspace(&new_ws);
        assert!(a.send.is_none(), "set_workspace must drop the in-flight send slot");
        assert_ne!(a.session_epoch, epoch, "set_workspace must bump session_epoch");
        assert!(
            !a.view.busy && a.view.busy_since.is_none(),
            "stale send spinner must be cleared on workspace switch"
        );
        assert_eq!(a.view.current_session.as_deref(), Some("ses_keep"));
        assert_eq!(a.session_id.as_deref(), Some("ses_keep"));

        // The dropped worker's outcome arriving later must be ignored.
        let _ = tx.send(SendOutcome::Ok {
            session_id: "ses_from_old".to_string(),
            agent: "eureka".to_string(),
        });
        a.poll_send_prompt();
        assert_eq!(a.view.current_session.as_deref(), Some("ses_keep"));
        assert!(!a.view.sessions.contains_key("ses_from_old"));

        // Double lock: even with an old-workspace inflight still present at poll
        // time (e.g. a race), the workspace mismatch discards the outcome.
        let (tx2, rx2) = mpsc::channel();
        let epoch2 = a.session_epoch;
        a.send = Some(SendInflight {
            rx: rx2,
            epoch: epoch2,
            workspace_root: "D:\\old".to_string(),
        });
        tx2.send(SendOutcome::Ok {
            session_id: "ses_from_old2".to_string(),
            agent: "eureka".to_string(),
        })
        .unwrap();
        a.poll_send_prompt();
        assert_eq!(
            a.view.current_session.as_deref(),
            Some("ses_keep"),
            "old-workspace outcome must not switch current_session"
        );
        assert!(!a.view.sessions.contains_key("ses_from_old2"));
        assert!(
            a.merged_session_list().iter().all(|s| s.id != "ses_from_old2"),
            "old workspace session must not appear in the new workspace list"
        );
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn remember_local_session_workspace_uses_creation_workspace_not_current() {
        let mut a = app();
        a.workspace_root = "D:\\new".to_string();
        a.view.workspace_root = "D:\\new".to_string();
        a.remember_local_session_workspace("ses_from_old", "D:\\old");
        assert_eq!(
            a.view
                .sessions
                .get("ses_from_old")
                .and_then(|(_, _, ws)| ws.as_deref()),
            Some("D:\\old"),
            "remember must record the creation-time workspace, not current"
        );
        assert!(
            a.merged_session_list().iter().all(|s| s.id != "ses_from_old"),
            "a creation-time old-workspace session must not be relabelled as current"
        );
    }

    // ---- 20261218 workspace-directory catalog (TUI side) -------------------

    fn spawn_routed_bridge(
        catalog: Option<&str>,
        legacy: Option<&str>,
    ) -> (String, std::sync::Arc<std::sync::Mutex<Vec<String>>>) {
        use std::io::{Read, Write};
        use std::net::TcpListener;
        use std::sync::{Arc, Mutex};
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let addr = listener.local_addr().unwrap();
        let requests: Arc<Mutex<Vec<String>>> = Arc::new(Mutex::new(Vec::new()));
        let sink = Arc::clone(&requests);
        let catalog = catalog.map(|s| s.to_string());
        let legacy = legacy.map(|s| s.to_string());
        std::thread::spawn(move || {
            for conn in listener.incoming() {
                let Ok(mut stream) = conn else { continue };
                let mut buf = [0u8; 8192];
                let n = stream.read(&mut buf).unwrap_or(0);
                let req = String::from_utf8_lossy(&buf[..n]).to_string();
                let line = req.lines().next().unwrap_or("").to_string();
                sink.lock().unwrap().push(line.clone());
                let (status, body): (&str, &str) = if line.contains("/api/session/catalog") {
                    match catalog.as_deref() {
                        Some(b) => ("200 OK", b),
                        None => ("404 Not Found", "{\"error\":\"no catalog\"}"),
                    }
                } else if line.contains("/api/session") {
                    match legacy.as_deref() {
                        Some(b) => ("200 OK", b),
                        None => ("404 Not Found", "{\"error\":\"no list\"}"),
                    }
                } else {
                    ("200 OK", "{}")
                };
                let resp = format!(
                    "HTTP/1.1 {status}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
                    body.len()
                );
                let _ = stream.write_all(resp.as_bytes());
                let _ = stream.flush();
            }
        });
        (format!("http://{}", addr), requests)
    }

    fn catalog_row(
        id: &str,
        kernel: Option<&str>,
        name: &str,
        state: Option<&str>,
        ws: Option<&str>,
    ) -> SessionInfo {
        SessionInfo {
            id: kernel.unwrap_or(id).to_string(),
            title: name.to_string(),
            parent: None,
            created_at: None,
            updated_at: None,
            workspace_root: ws.map(|s| s.to_string()),
            catalog_id: Some(id.to_string()),
            agent_session_id: kernel.map(|s| s.to_string()),
            content_state: state.map(|s| s.to_string()),
            sort_order: None,
        }
    }

    #[test]
    fn catalog_rows_preserve_directory_order_not_id_order() {
        let mut a = app();
        a.workspace_root = "D:\\proj".to_string();
        a.view.workspace_root = "D:\\proj".to_string();
        let rows = vec![
            catalog_row("session_z", Some("ses_z"), "Z", Some("available"), Some("D:/proj")),
            catalog_row("session_a", Some("ses_a"), "A", Some("available"), Some("D:/proj")),
            catalog_row("session_m", Some("ses_m"), "M", Some("available"), Some("D:/proj")),
        ];
        a.apply_catalog(rows);
        let list = a.merged_session_list();
        let ids: Vec<&str> = list.iter().map(|s| s.id.as_str()).collect();
        assert_eq!(ids, vec!["ses_z", "ses_a", "ses_m"], "catalog order is authoritative");
        assert!(a.view.sessions.contains_key("ses_z"));
        assert!(a.view.sessions.contains_key("ses_a"));
        assert!(a.view.sessions.contains_key("ses_m"));
    }

    #[test]
    fn archived_catalog_row_is_listed_tagged_and_rejected_on_switch() {
        let mut a = app();
        a.workspace_root = "D:\\proj".to_string();
        a.view.workspace_root = "D:\\proj".to_string();
        let body = r#"{"data":{"sessions":[
            {"id":"session_arc","agent_session_id":"ses_arc","name":"旧会话","content_state":"archived","sort_order":0,"workspace_root":"D:/proj"}
        ]}}"#;
        let (base, _reqs) = spawn_routed_bridge(Some(body), None);
        a.client = crate::bridge::client::BridgeClient::new(&base);
        a.view.current_session = Some("ses_keep".to_string());
        a.session_id = Some("ses_keep".to_string());
        a.view.transcript.push_text("keep-me");
        a.refresh_sessions();
        let labels = a.view.modal.list_labels();
        assert_eq!(labels.len(), 1);
        assert!(labels[0].contains("[已归档]"), "archived tag missing: {labels:?}");
        assert_eq!(a.view.sessions_list.len(), 1);
        assert_eq!(a.view.sessions_list[0].catalog_id.as_deref(), Some("session_arc"));

        for target in ["1", "session_arc", "ses_arc"] {
            a.view.modal.close_all();
            a.view.toast = None;
            a.switch_session(target);
            assert_eq!(a.view.current_session.as_deref(), Some("ses_keep"), "archived {target} must not switch");
            assert_eq!(a.session_id.as_deref(), Some("ses_keep"));
            assert!(a.view.transcript.logical_rows().iter().any(|r| r.contains("keep-me")));
            let msg = &a.view.modal.message;
            assert!(
                msg.contains("已归档") && msg.contains("不可打开"),
                "archived {target} message: {msg}"
            );
            assert!(a
                .view
                .toast
                .as_ref()
                .map(|(m, _)| m.contains("不可打开"))
                .unwrap_or(false));
        }
    }

    #[test]
    fn catalog_id_switch_maps_to_kernel_session_id() {
        let mut a = app();
        a.workspace_root = "D:\\proj".to_string();
        a.view.workspace_root = "D:\\proj".to_string();
        a.apply_catalog(vec![catalog_row(
            "session_x",
            Some("ses_k"),
            "X",
            Some("available"),
            Some("D:/proj"),
        )]);
        a.view.sessions_list = a.merged_session_list();
        a.switch_session("session_x");
        assert_eq!(a.session_id.as_deref(), Some("ses_k"));
        assert_eq!(a.view.current_session.as_deref(), Some("ses_k"));
        assert!(a.view.modal.message.contains("已切换到会话 ses_k"));
        a.create_new_session();
        a.switch_session("ses_k");
        assert_eq!(a.session_id.as_deref(), Some("ses_k"));
        assert_eq!(a.view.current_session.as_deref(), Some("ses_k"));
    }

    #[test]
    fn available_catalog_row_without_kernel_is_listed_but_not_openable() {
        let mut a = app();
        a.workspace_root = "D:\\proj".to_string();
        a.view.workspace_root = "D:\\proj".to_string();
        a.view.current_session = Some("ses_keep".to_string());
        a.session_id = Some("ses_keep".to_string());
        a.view.transcript.push_text("keep-me");
        a.apply_catalog(vec![catalog_row(
            "session_nokernel",
            None,
            "无内核",
            Some("available"),
            Some("D:/proj"),
        )]);
        a.view.sessions_list = a.merged_session_list();
        assert_eq!(a.view.sessions_list.len(), 1, "available row without kernel is still listed");
        assert!(
            !a.view.sessions.contains_key("session_nokernel"),
            "no SSE root fabricated without kernel"
        );
        for target in ["1", "session_nokernel"] {
            a.view.modal.close_all();
            a.view.toast = None;
            a.switch_session(target);
            assert_eq!(a.view.current_session.as_deref(), Some("ses_keep"));
            assert_eq!(a.session_id.as_deref(), Some("ses_keep"));
            assert!(a.view.modal.message.contains("内核映射"));
            assert!(a.view.modal.message.contains("不可打开"));
        }
    }

    #[test]
    fn apply_catalog_filters_cross_workspace_and_empty_catalog_is_authoritative() {
        let mut a = app();
        a.workspace_root = "D:\\proj".to_string();
        a.view.workspace_root = "D:\\proj".to_string();
        a.view.sessions.insert(
            "ses_sse_root".into(),
            (None, "SSE".into(), Some("D:/proj".into())),
        );
        a.apply_catalog(vec![
            catalog_row("session_here", Some("ses_here"), "Here", Some("available"), Some("d:/PROJ/")),
            catalog_row("session_other", Some("ses_other"), "Other", Some("available"), Some("D:/other")),
            catalog_row("session_nows", Some("ses_nows"), "NoWs", Some("available"), None),
        ]);
        let cat = a.view.session_catalog.as_ref().expect("catalog set");
        assert_eq!(cat.len(), 1);
        assert_eq!(cat[0].catalog_id.as_deref(), Some("session_here"));
        assert!(!a.view.sessions.contains_key("ses_other"));
        assert!(!a.view.sessions.contains_key("ses_nows"));
        a.apply_catalog(Vec::new());
        assert_eq!(a.view.session_catalog.as_ref().map(|v| v.len()), Some(0));
        assert!(
            a.merged_session_list().is_empty(),
            "empty catalog must not fall back to SSE roots"
        );
    }

    #[test]
    fn catalog_fetch_failure_falls_back_to_legacy_session_list() {
        let mut a = app();
        a.workspace_root = "D:\\proj".to_string();
        a.view.workspace_root = "D:\\proj".to_string();
        let legacy = r#"{"data":{"sessions":[
            {"id":"ses_legacy","title":"L","workspace_root":"D:/proj"}
        ]}}"#;
        let (base, requests) = spawn_routed_bridge(None, Some(legacy));
        a.client = crate::bridge::client::BridgeClient::new(&base);
        a.refresh_sessions();
        assert!(a.view.session_catalog.is_none(), "legacy fallback leaves catalog unset");
        assert!(a.view.sessions.contains_key("ses_legacy"));
        let list = a.merged_session_list();
        assert_eq!(list.len(), 1);
        assert_eq!(list[0].id, "ses_legacy");
        assert!(
            a.view.modal.message.contains("桥+本地索引"),
            "modal: {}",
            a.view.modal.message
        );
        let reqs = requests.lock().unwrap();
        assert!(
            reqs.iter().any(|r| r.contains("/api/session/catalog")),
            "catalog attempted first: {reqs:?}"
        );
        assert!(
            reqs.iter().any(|r| r.contains("GET /api/session?")),
            "legacy fallback attempted: {reqs:?}"
        );
    }

    #[test]
    fn hydrate_catalog_result_applies_directory_order() {
        let mut a = app();
        a.workspace_root = "D:\\new".to_string();
        a.view.workspace_root = "D:\\new".to_string();
        let (tx, rx) = mpsc::channel();
        tx.send(Ok(HydrateRows {
            rows: vec![
                catalog_row("session_b", Some("ses_b"), "B", Some("available"), Some("d:/NEW/")),
                catalog_row("session_a", Some("ses_a"), "A", Some("available"), Some("d:/NEW/")),
            ],
            catalog: true,
        }))
        .unwrap();
        a.sessions_hydrate = Some(SessionHydrate {
            rx,
            workspace_root: "D:\\new".to_string(),
        });
        a.poll_hydrate_sessions();
        assert!(a.view.session_catalog.is_some());
        let ids: Vec<&str> = a.view.sessions_list.iter().map(|s| s.id.as_str()).collect();
        assert_eq!(ids, vec!["ses_b", "ses_a"], "hydrated catalog order preserved");
    }
}
