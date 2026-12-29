use std::io::{BufRead, BufReader, Read};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use std::thread::JoinHandle;
use std::time::Duration;

/// One raw SSE frame: the (usually empty) `event:` name plus the JSON `data:`.
#[derive(Debug, Clone, Default)]
pub struct RawEvent {
    pub event: String,
    pub data: String,
}

struct Shared {
    events: Mutex<Vec<RawEvent>>,
    stop: AtomicBool,
    gen: AtomicU64,
    target: Mutex<String>,
    connected: AtomicBool,
    last_error: Mutex<Option<String>>,
}

/// Cap the queue so a fast producer with a slow/absent consumer cannot grow
/// without bound (oldest frames are dropped first).
const MAX_QUEUE: usize = 8192;
/// Per-read timeout of the SSE reader.
///
/// This same value is also the socket read timeout used while reading the
/// response HEAD. The bridge `/api/event` applies a readiness barrier (waits
/// for the kernel subscription before sending 200); the documented response
/// header delay is on the order of ~2s, measured ~0.44s TTFB on a local
/// machine. With 150ms the head read timed out first, the worker retried every
/// 200ms and the UI stayed on "连接桥服务 | 加载中...".
/// 3000ms leaves margin for the barrier while still bounding stop
/// responsiveness. See `SSE_STALE_AFTER_MS` for the mid-stream half: the bridge
/// writes a `:hb` comment about every 15s while idle, and a reader that sees
/// no line for two such periods drops the connection and reconnects.
const SSE_READ_TIMEOUT_MS: u64 = 3000;

/// How long the SSE reader tolerates silence (no line at all) before declaring
/// the stream half-open and reconnecting. The bridge writes `:hb` roughly every
/// `SSE_CLIENT_CHECK_INTERVAL_MS` (15s) while idle, so two silent periods mean
/// the connection is dead even if TCP has not sent FIN (mid-stream read
/// timeouts are otherwise swallowed by `is_timeout`).
const SSE_STALE_AFTER_MS: u64 = 32_000;

/// One compaction operation as reported by the bridge
/// (`GET /api/session/:id/compaction`, and the body of a 202 summarize).
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct CompactionOperation {
    pub operation_id: String,
    /// One of `compacting | succeeded | failed | cancelled`.
    pub state: String,
    pub phase: Option<String>,
    pub upto_seq: Option<u64>,
    pub summary: Option<String>,
    pub error: Option<String>,
    pub can_cancel: bool,
}

/// `GET /api/session/:id/compaction` snapshot (the persistent state source).
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct CompactionStatus {
    pub ok: bool,
    pub operation: Option<CompactionOperation>,
    pub can_compact: bool,
    pub block_reason: Option<String>,
    pub has_applied_compaction: bool,
    pub has_new_content: bool,
}

/// Outcome of `POST /api/session/:id/summarize` (frozen 202/200/409 mapping).
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum SummarizeOutcome {
    /// 202 — a fresh operation is running (or an existing one was joined).
    Accepted(Option<CompactionOperation>),
    /// 200 — only a summary exists; nothing to compress.
    OnlySummary,
    /// 409 — a compaction is already running.
    Busy(Option<CompactionOperation>),
}

pub struct BridgeClient {
    pub base_url: String,
    pub connected: bool,
    shared: Arc<Shared>,
    thread: Option<JoinHandle<()>>,
    started: bool,
    #[cfg(test)]
    test_queue: Vec<RawEvent>,
}

impl BridgeClient {
    pub fn new(base_url: &str) -> Self {
        let shared = Arc::new(Shared {
            events: Mutex::new(Vec::new()),
            stop: AtomicBool::new(false),
            gen: AtomicU64::new(0),
            target: Mutex::new(base_url.to_string()),
            connected: AtomicBool::new(false),
            last_error: Mutex::new(None),
        });
        BridgeClient {
            base_url: base_url.to_string(),
            connected: false,
            shared,
            thread: None,
            started: false,
            #[cfg(test)]
            test_queue: Vec::new(),
        }
    }

    fn url(&self, path: &str) -> String {
        let base = self.base_url.trim_end_matches('/');
        if path.starts_with('/') {
            format!("{base}{path}")
        } else {
            format!("{base}/{path}")
        }
    }

    /// Lazily spawn the background SSE reader. A separate thread means UI input
    /// is never serialised behind a network read (D2 fix).
    fn ensure_thread(&mut self) {
        if self.started {
            return;
        }
        self.started = true;
        if let Ok(mut t) = self.shared.target.lock() {
            *t = self.base_url.clone();
        }
        let shared = Arc::clone(&self.shared);
        self.thread = Some(std::thread::spawn(move || sse_worker(shared)));
    }

    pub fn connect(&mut self) -> Result<(), String> {
        self.connected = false;
        match self.get("/healthz") {
            Ok(_) => {
                self.shared.connected.store(true, Ordering::SeqCst);
                self.connected = true;
                self.ensure_thread();
                Ok(())
            }
            Err(healthz_err) => match self.get("/session") {
                Ok(_) => {
                    self.shared.connected.store(true, Ordering::SeqCst);
                    self.connected = true;
                    self.ensure_thread();
                    Ok(())
                }
                Err(_) => Err(healthz_err),
            },
        }
    }

    pub fn get(&self, path: &str) -> Result<String, String> {
        self.get_typed(path).map_err(|e| e.to_string())
    }

    /// Typed GET so transport/status failures can be classified (history fetch)
    /// without parsing error strings at the call site.
    fn get_typed(&self, path: &str) -> Result<String, GetError> {
        let url = self.url(path);
        let agent = build_rest_agent();
        match agent.get(&url).call() {
            Ok(resp) => resp
                .into_string()
                .map_err(|e| GetError::Transport(e.to_string())),
            Err(ureq::Error::Status(code, resp)) => {
                let body = resp.into_string().unwrap_or_default();
                Err(GetError::Status(code, body))
            }
            Err(ureq::Error::Transport(t)) => Err(GetError::Transport(t.to_string())),
        }
    }

    pub fn post_json(&self, path: &str, body: &str) -> Result<String, String> {
        self.post_json_typed(path, body).map_err(|e| e.to_string())
    }

    /// POST returning the HTTP status alongside the body, so a caller can tell
    /// the frozen `202 / 200 / 409` compaction outcomes apart (ureq folds every
    /// 2xx into `Ok`, so the status must be read off the response).
    fn post_json_with_status(&self, path: &str, body: &str) -> Result<(u16, String), PostError> {
        let url = self.url(path);
        let agent = build_rest_agent();
        match agent
            .post(&url)
            .set("Content-Type", "application/json")
            .send_string(body)
        {
            Ok(resp) => {
                let status = resp.status();
                resp.into_string()
                    .map(|b| (status, b))
                    .map_err(|e| PostError::Transport(e.to_string()))
            }
            Err(ureq::Error::Status(code, resp)) => {
                let body = resp.into_string().unwrap_or_default();
                Err(PostError::Status(code, body))
            }
            Err(ureq::Error::Transport(t)) => Err(PostError::Transport(t.to_string())),
        }
    }

    /// POST carrying a typed transport/status error so callers (session agent
    /// bind) can tell a 409 busy apart from 404 / 503 without parsing strings.
    fn post_json_typed(&self, path: &str, body: &str) -> Result<String, PostError> {
        let url = self.url(path);
        let agent = build_rest_agent();
        match agent
            .post(&url)
            .set("Content-Type", "application/json")
            .send_string(body)
        {
            Ok(resp) => resp
                .into_string()
                .map_err(|e| PostError::Transport(e.to_string())),
            Err(ureq::Error::Status(code, resp)) => {
                let body = resp.into_string().unwrap_or_default();
                Err(PostError::Status(code, body))
            }
            Err(ureq::Error::Transport(t)) => Err(PostError::Transport(t.to_string())),
        }
    }

    // ---- D6: prompt send path -------------------------------------------------

    /// Create a new eureka session; returns the session id parsed from
    /// `{"data":{"id":...}}` (tolerant of the bare `{"id":...}` shape).
    ///
    /// The kernel requires a `model` on the create body, and the contract wants
    /// a `Model.Ref` object (`{"id":..., "providerID":...}`) — a bare string is
    /// dropped by U0 and rejected 400 (`field=model`). The defaults match the
    /// static model catalogue ([`DEFAULT_MODEL`]); `EUREKA_TUI_MODEL` /
    /// `EUREKA_TUI_PROVIDER` override them. No key material is ever sent.
    pub fn create_session(&self, workspace_root: Option<&str>) -> Result<String, String> {
        let body = create_session_body(&default_model(), &default_provider(), workspace_root);
        let resp = self.post_json("/api/session", &body)?;
        parse_session_id(&resp)
            .ok_or_else(|| format!("create_session: no id in response: {resp}"))
    }

    /// Create-session body that carries an explicit `agent` (custom agent id).
    /// Mirrors [`create_session`] but lets the caller bind a custom agent at
    /// creation time. B1 skeleton: only builds/serialises the body.
    pub fn create_session_with_agent(
        &self,
        agent: &str,
        workspace_root: Option<&str>,
    ) -> Result<String, String> {
        let body = create_session_body_v2(&default_model(), agent, workspace_root);
        let resp = self.post_json("/api/session", &body)?;
        parse_session_id(&resp)
            .ok_or_else(|| format!("create_session_with_agent: no id in response: {resp}"))
    }

    /// Bind an existing session to a custom agent (`POST /api/session/:id/agent`,
    /// body `{"agent": <id>}`; `off` uses the same endpoint with `agent:"eureka"`).
    ///
    /// The bridge/kernel preserves its status codes, so a busy turn surfaces as
    /// [`BindAgentError::Busy`] (409) and the UI freezes the command (V3). This
    /// never pretends success: every non-2xx is a typed error.
    pub fn bind_agent(&self, session_id: &str, agent: &str) -> Result<String, BindAgentError> {
        let sid = session_id.trim();
        if sid.is_empty() {
            return Err(BindAgentError::BadRequest(
                "bind_agent: empty session id".to_string(),
            ));
        }
        let agent = agent.trim();
        if agent.is_empty() {
            return Err(BindAgentError::BadRequest(
                "bind_agent: empty agent".to_string(),
            ));
        }
        let body = bind_agent_body(agent);
        match self.post_json_typed(&bind_agent_path(sid), &body) {
            Ok(resp) => Ok(resp),
            Err(e) => Err(classify_bind_error(e)),
        }
    }

    /// Send a prompt to a session (`POST /api/session/:id/prompt`, body
    /// `{"prompt":{"text":...}}`). The streaming reply arrives over the SSE
    /// channel and is consumed by the background reader.
    pub fn post_prompt(&self, session_id: &str, text: &str) -> Result<String, String> {
        self.post_prompt_with_agent(session_id, text, None)
    }

    /// Like [`post_prompt`] but carries an optional `agent` so the turn runs
    /// under the bound custom agent (`{"prompt":{...}, "agent":<id>}`). A blank
    /// agent is omitted — never serialised as an empty string.
    pub fn post_prompt_with_agent(
        &self,
        session_id: &str,
        text: &str,
        agent: Option<&str>,
    ) -> Result<String, String> {
        if session_id.is_empty() {
            return Err("post_prompt: empty session id".to_string());
        }
        let body = prompt_body(text, agent, None, None);
        self.post_json(&format!("/api/session/{session_id}/prompt"), &body)
    }

    /// Like [`post_prompt_with_agent`] but optionally carries the current model
    /// as a `Model.Ref` object so a *reused* session follows the switched
    /// model/provider. `None` (or a blank id) omits `model`.
    pub fn post_prompt_with_agent_and_model(
        &self,
        session_id: &str,
        text: &str,
        agent: Option<&str>,
        model: Option<(&str, &str)>,
    ) -> Result<String, String> {
        self.post_prompt_with_agent_model_and_variant(session_id, text, agent, model, None)
    }

    /// Full prompt form: agent + model + unified reasoning `variant`. A
    /// non-empty variant is carried as a top-level `variant` (so an explicit
    /// `auto` is distinguishable from "no field"); `None`/blank omits it.
    pub fn post_prompt_with_agent_model_and_variant(
        &self,
        session_id: &str,
        text: &str,
        agent: Option<&str>,
        model: Option<(&str, &str)>,
        variant: Option<&str>,
    ) -> Result<String, String> {
        if session_id.is_empty() {
            return Err("post_prompt: empty session id".to_string());
        }
        let body = prompt_body(text, agent, model, variant);
        self.post_json(&format!("/api/session/{session_id}/prompt"), &body)
    }

    /// Fork a session (`POST /api/session/:id/fork`). A non-blank
    /// `message_id` is an *exclusive* fork at that message (body
    /// `{"messageID": <mid>}`); `None`/blank is a *full* fork with no
    /// `messageID` (the kernel forks the whole effective context). Returns the
    /// child session id.
    pub fn fork_session(
        &self,
        session_id: &str,
        message_id: Option<&str>,
    ) -> Result<String, String> {
        let sid = session_id.trim();
        if sid.is_empty() {
            return Err("fork_session: session id 不能为空".to_string());
        }
        let mid = message_id.map(str::trim).filter(|s| !s.is_empty());
        let resp = self.post_json(&fork_path(sid), &fork_body(mid))?;
        parse_fork_child_id(&resp)
    }

    /// Compact a session via the bridge (`POST /api/session/:id/summarize`,
    /// body `{"initiator":"human"}`). This is the human-initiated manual
    /// compaction entry, separate from the tier-gated agent-exposed `compact`
    /// capability. Returns the raw response on success; every non-2xx is an
    /// error. Prefer [`Self::summarize_manual`] when the 202/200/409 outcome or
    /// the operation body is needed.
    pub fn summarize_session(&self, session_id: &str) -> Result<String, String> {
        let sid = session_id.trim();
        if sid.is_empty() {
            return Err("summarize_session: session id 不能为空".to_string());
        }
        self.post_json(&summarize_path(sid), &summarize_body())
    }

    /// Human manual compaction with the frozen `202 / 200 / 409` mapping:
    /// - 202 → a fresh operation is running (`Accepted`)
    /// - 200 → only a summary exists, nothing to compress (`OnlySummary`)
    /// - 409 → a compaction is already running (`Busy`)
    pub fn summarize_manual(&self, session_id: &str) -> Result<SummarizeOutcome, String> {
        let sid = session_id.trim();
        if sid.is_empty() {
            return Err("summarize_manual: session id 不能为空".to_string());
        }
        match self.post_json_with_status(&summarize_path(sid), &summarize_body()) {
            Ok((202, resp)) => Ok(SummarizeOutcome::Accepted(parse_compaction_operation(&resp))),
            Ok((200, _resp)) => Ok(SummarizeOutcome::OnlySummary),
            Ok((_code, resp)) => {
                // Any other 2xx is treated as an accepted operation (tolerant).
                Ok(SummarizeOutcome::Accepted(parse_compaction_operation(&resp)))
            }
            Err(PostError::Status(409, resp)) => {
                Ok(SummarizeOutcome::Busy(parse_compaction_operation(&resp)))
            }
            Err(PostError::Status(404, body)) => {
                Err(format!("压缩失败: 会话不存在 (HTTP 404): {body}"))
            }
            Err(PostError::Status(code, body)) => Err(format!("压缩失败 (HTTP {code}): {body}")),
            Err(PostError::Transport(m)) => Err(format!("压缩失败: {m}")),
        }
    }

    /// `GET /api/session/:id/compaction` — the persistent compaction snapshot.
    pub fn get_compaction(&self, session_id: &str) -> Result<CompactionStatus, String> {
        let sid = session_id.trim();
        if sid.is_empty() {
            return Err("get_compaction: session id 不能为空".to_string());
        }
        let resp = self.get(&compaction_path(sid))?;
        Ok(parse_compaction_status(&resp))
    }

    /// `POST /api/session/:id/compaction/cancel` body `{"operation_id": ...}`.
    pub fn cancel_compaction(&self, session_id: &str, operation_id: &str) -> Result<(), String> {
        let sid = session_id.trim();
        let op = operation_id.trim();
        if sid.is_empty() || op.is_empty() {
            return Err("cancel_compaction: session id / operation_id 不能为空".to_string());
        }
        let body = serde_json::json!({ "operation_id": op }).to_string();
        match self.post_json_with_status(&compaction_cancel_path(sid), &body) {
            Ok(_) => Ok(()),
            Err(PostError::Status(409, body)) => Err(format!("终止被拒 (HTTP 409): {body}")),
            Err(PostError::Status(code, body)) => Err(format!("终止失败 (HTTP {code}): {body}")),
            Err(PostError::Transport(m)) => Err(format!("终止失败: {m}")),
        }
    }

    // ---- D5: decision reply transports (root only, gated by caller) -----------
    //
    // Tool *permission* replies do not exist in the product route (a prokaryon
    // kernel has no permission producer/reply), so there is no
    // `reply_permission`. The only decision transports that remain are a legacy
    // kernel `question` reply and the governance submission reply below.

    /// `POST /api/session/:id/question/:rid/reply` body `{"answers": string[][]}`.
    pub fn reply_question(
        &self,
        session_id: &str,
        request_id: &str,
        answers: &[Vec<String>],
    ) -> Result<String, String> {
        let body = serde_json::json!({ "answers": answers }).to_string();
        self.post_json(
            &format!("/api/session/{session_id}/question/{request_id}/reply"),
            &body,
        )
    }

    // ---- governance question_card reply (question semantics, NOT permission) --

    /// `POST /api/governance/submission/:sid/reply` — the governance submission
    /// decision transport. This is a human *question decision* (`allow`/`deny`),
    /// not a tool permission reply. It is the reply half of the
    /// `u6_signal.v2.published → question_card → PendingDecision` channel; the
    /// display half lives in the event adapter.
    pub fn reply_submission(
        &self,
        submission_id: &str,
        decision: &str,
        rationale: Option<&str>,
        question_id: Option<&str>,
    ) -> Result<String, String> {
        if submission_id.is_empty() {
            return Err("reply_submission: empty submission id".to_string());
        }
        if !matches!(decision, "allow" | "deny") {
            return Err(format!(
                "invalid submission decision {decision:?} (allow|deny)"
            ));
        }
        let body = submission_reply_body(decision, rationale, question_id).to_string();
        self.post_json(&submission_reply_path(submission_id), &body)
    }

    // ---- D4: read-only session tree source ------------------------------------

    /// `GET /api/session/:id/children` — read-only child derivation (bridge
    /// reduces the kernel session list by parentID). Never mutates anything.
    pub fn session_children(&self, session_id: &str) -> Result<String, String> {
        self.get(&format!("/api/session/{session_id}/children"))
    }

    // ---- W7M-F: governance mode (贤者/指挥/疯狂) --------------------------------

    /// `GET /api/governance/mode` — current tier. Read-only, no token required.
    pub fn get_governance_mode(&self) -> Result<String, String> {
        self.get("/api/governance/mode")
    }

    /// `POST /api/governance/mode` with the `X-Eureka-Mode-Token` UI channel
    /// header. The token is read from the bridge's restricted token file (never
    /// logged / printed). Returns the raw JSON on success.
    pub fn set_governance_mode(&self, mode: &str, token: &str) -> Result<String, String> {
        let body = format!(
            "{{\"mode\":{}}}",
            serde_json::to_string(mode).unwrap_or_else(|_| "\"\"".to_string())
        );
        let url = self.url("/api/governance/mode");
        let agent = build_rest_agent();
        match agent
            .post(&url)
            .set("Content-Type", "application/json")
            .set("X-Eureka-Mode-Token", token)
            .send_string(&body)
        {
            Ok(resp) => resp.into_string().map_err(|e| e.to_string()),
            Err(ureq::Error::Status(code, resp)) => {
                let body = resp.into_string().unwrap_or_default();
                Err(format!("HTTP {code}: {body}"))
            }
            Err(ureq::Error::Transport(t)) => Err(t.to_string()),
        }
    }

    /// `GET /api/session` (fallback `/session`) — read-only session list.
    ///
    /// Tries the bridge proxy `/api/session` first, then the kernel-style
    /// `/session` (a bridge that proxies the kernel list serves the latter).
    /// Parses `{"data":{"sessions":[...],"next_cursor":...}}`, the flat
    /// `{"sessions":[...]}`, `{"data":[...]}` and a bare array. Errors are
    /// classified (404 / 502-504 / timeout / transport) so the caller can keep
    /// its local SSE index and show a non-blocking reason. An empty body yields
    /// an empty list — rows are never fabricated.
    pub fn list_sessions(
        &self,
        workspace_root: Option<&str>,
    ) -> Result<Vec<SessionRow>, ListSessionsError> {
        let primary = session_list_path("/api/session", workspace_root);
        let fallback = session_list_path("/session", workspace_root);
        let raw = match self.get_typed(&primary) {
            Ok(raw) => raw,
            Err(primary_err) => match self.get_typed(&fallback) {
                Ok(raw) => raw,
                Err(_) => return Err(classify_list_error(primary_err)),
            },
        };
        parse_sessions(&raw).map_err(ListSessionsError::BadPayload)
    }

    /// `GET /api/session/catalog` — the shared workspace-directory truth
    /// (bridge add-only endpoint). Follows `offset` pagination until the bridge
    /// reports `truncated=false` (or an empty page / the page cap), preserves
    /// directory order and dedupes by catalog id. A 404 is classified as
    /// [`ListSessionsError::NotFound`] so the caller can fall back to the
    /// legacy list endpoint.
    pub fn list_catalog(
        &self,
        workspace_root: Option<&str>,
    ) -> Result<Vec<SessionRow>, ListSessionsError> {
        const PAGE_LIMIT: usize = 1000;
        const MAX_PAGES: usize = 50;
        let mut out: Vec<SessionInfo> = Vec::new();
        let mut seen: std::collections::HashSet<String> = std::collections::HashSet::new();
        let mut offset: usize = 0;
        for _ in 0..MAX_PAGES {
            let path = catalog_path(workspace_root, PAGE_LIMIT, offset);
            let raw = self.get_typed(&path).map_err(classify_list_error)?;
            let page = parse_catalog_page(&raw).map_err(ListSessionsError::BadPayload)?;
            let page_row_count = page.rows.len();
            let raw_count = page.raw_count;
            for row in page.rows {
                let key = row
                    .catalog_id
                    .clone()
                    .unwrap_or_else(|| row.id.clone());
                if seen.insert(key) {
                    out.push(row);
                }
            }
            if !page.truncated || raw_count == 0 || page_row_count == 0 {
                break;
            }
            offset = offset.saturating_add(raw_count.max(page_row_count));
        }
        Ok(out)
    }

    // ---- f45 P13: live custom-agent catalogue (read-only) --------------------

    /// `GET /api/agent` — the live custom-agent catalogue (`{agents, errors}`).
    ///
    /// Failures are returned as an error string so the caller can fall back to
    /// the trial-static catalogue with a visible reason; an empty but valid body
    /// yields an empty list (rows are never fabricated). Per-agent parse errors
    /// from the kernel (`errors[]`) are surfaced alongside the runnable set.
    pub fn list_agents(&self) -> Result<AgentList, String> {
        let raw = self.get("/api/agent")?;
        parse_agent_list(&raw)
    }

    // ---- 7B-1: history hydration (read-only) ---------------------------------

    /// `GET /api/session/:id/message` — read a page of a session's history.
    ///
    /// Requests the native paging form (`?after_seq&limit`) so a prokaryon
    /// bridge supplies `next_cursor`; a bridge without that surface answers a
    /// protocol error and is transparently retried on the legacy
    /// `{"data":[...]}` projection. Both shapes are parsed to the same
    /// [`HistoryPage`]. Errors are classified (404 / 502-503 / timeout) rather
    /// than panicking or being swallowed.
    pub fn fetch_messages(
        &self,
        session_id: &str,
        cursor: Option<String>,
    ) -> Result<HistoryPage, HistoryError> {
        fetch_messages_at(&self.base_url, session_id, cursor)
    }

    /// Pull every complete SSE frame currently queued. Non-blocking: returns
    /// immediately (empty when nothing is ready). Never panics.
    pub fn poll_events(&mut self) -> Vec<RawEvent> {
        #[cfg(test)]
        {
            if !self.test_queue.is_empty() {
                return std::mem::take(&mut self.test_queue);
            }
        }

        self.ensure_thread();
        self.connected = self.shared.connected.load(Ordering::SeqCst);
        match self.shared.events.lock() {
            Ok(mut q) => std::mem::take(&mut *q),
            Err(_) => Vec::new(),
        }
    }

    /// Drop the active SSE stream, clear any already-queued frames from the old
    /// endpoint, and force a reconnect against the current `base_url`.
    ///
    /// Bumping the generation makes the worker discard its reader and re-open
    /// against `target` (set to `base_url` here). The old bridge endpoint is
    /// never contacted to close anything: only this client detaches.
    pub fn disconnect_stream(&mut self) {
        self.shared.gen.fetch_add(1, Ordering::SeqCst);
        if let Ok(mut t) = self.shared.target.lock() {
            *t = self.base_url.clone();
        }
        if let Ok(mut q) = self.shared.events.lock() {
            q.clear();
        }
        self.shared.connected.store(false, Ordering::SeqCst);
        self.connected = false;
        #[cfg(test)]
        {
            self.test_queue.clear();
        }
    }

    /// Last SSE transport error (diagnostics only).
    pub fn last_error(&self) -> Option<String> {
        self.shared.last_error.lock().ok().and_then(|e| e.clone())
    }
}

impl Drop for BridgeClient {
    fn drop(&mut self) {
        self.shared.stop.store(true, Ordering::SeqCst);
        self.shared.gen.fetch_add(1, Ordering::SeqCst);
        if let Some(h) = self.thread.take() {
            let _ = h.join();
        }
    }
}

fn sleep_check(shared: &Shared, ms: u64) {
    let step = 10u64;
    let mut slept = 0u64;
    while slept < ms && !shared.stop.load(Ordering::SeqCst) {
        std::thread::sleep(Duration::from_millis(step));
        slept += step;
    }
}

fn sse_worker(shared: Arc<Shared>) {
    let sse_agent = ureq::AgentBuilder::new()
        .timeout_connect(Duration::from_millis(1500))
        .timeout_read(Duration::from_millis(SSE_READ_TIMEOUT_MS))
        .build();

    let mut current_gen = u64::MAX;
    let mut reader: Option<BufReader<Box<dyn Read + Send + Sync>>> = None;
    let mut pending_event = String::new();
    let mut pending_data = String::new();
    let mut last_line_at = std::time::Instant::now();

    loop {
        if shared.stop.load(Ordering::SeqCst) {
            break;
        }
        let gen = shared.gen.load(Ordering::SeqCst);
        if gen != current_gen {
            current_gen = gen;
            reader = None;
            pending_event.clear();
            pending_data.clear();
        }

        if reader.is_none() {
            let base = match shared.target.lock() {
                Ok(t) => t.clone(),
                Err(_) => break,
            };
            let target = format!("{}/api/event", base.trim_end_matches('/'));
            match sse_agent.get(&target).set("Accept", "text/event-stream").call() {
                Ok(resp) => {
                    let status = resp.status();
                    if (200..300).contains(&status) {
                        reader = Some(BufReader::new(resp.into_reader()));
                        last_line_at = std::time::Instant::now();
                        shared.connected.store(true, Ordering::SeqCst);
                    } else {
                        shared.connected.store(false, Ordering::SeqCst);
                        if let Ok(mut e) = shared.last_error.lock() {
                            *e = Some(format!("SSE status {status}"));
                        }
                        sleep_check(&shared, 200);
                        continue;
                    }
                }
                Err(e) => {
                    shared.connected.store(false, Ordering::SeqCst);
                    if let Ok(mut le) = shared.last_error.lock() {
                        *le = Some(e.to_string());
                    }
                    sleep_check(&shared, 200);
                    continue;
                }
            }
        }

        let mut progressed = false;
        if let Some(r) = reader.as_mut() {
            let mut line = String::new();
            match r.read_line(&mut line) {
                Ok(0) => {
                    reader = None;
                    shared.connected.store(false, Ordering::SeqCst);
                }
                Ok(_) => {
                    progressed = true;
                    last_line_at = std::time::Instant::now();
                    let mut out: Vec<RawEvent> = Vec::new();
                    parse_line(&line, &mut pending_event, &mut pending_data, &mut out);
                    if !out.is_empty() {
                        if let Ok(mut q) = shared.events.lock() {
                            q.extend(out);
                            if q.len() > MAX_QUEUE {
                                let drop_n = q.len() - MAX_QUEUE;
                                q.drain(0..drop_n);
                            }
                        }
                    }
                }
                Err(e) if is_timeout(&e) => {}
                Err(e) => {
                    reader = None;
                    shared.connected.store(false, Ordering::SeqCst);
                    if let Ok(mut le) = shared.last_error.lock() {
                        *le = Some(e.to_string());
                    }
                }
            }
            // Liveness by data: the bridge writes `:hb` while idle; no line at
            // all for two heartbeat periods means the stream is half-open even
            // though mid-stream read timeouts are swallowed above.
            if reader.is_some()
                && last_line_at.elapsed() >= Duration::from_millis(SSE_STALE_AFTER_MS)
            {
                reader = None;
                shared.connected.store(false, Ordering::SeqCst);
                if let Ok(mut le) = shared.last_error.lock() {
                    *le = Some(format!("SSE silent for {}ms", SSE_STALE_AFTER_MS));
                }
            }
        }
        if !progressed {
            std::thread::sleep(Duration::from_millis(5));
        }
    }
}

/// Default model for a new session. Must match the first entry of the static
/// model catalogue (`ui::modal::STATIC_MODELS[0] = "deepseek-flash"`).
pub const DEFAULT_MODEL: &str = "deepseek-flash";

/// Default provider for a new session. The create body needs a `Model.Ref`
/// (`{"id", "providerID"}`), so the model alone is not enough.
pub const DEFAULT_PROVIDER: &str = "deepseek";

/// Env override for the session create-model (read-only; never a key path).
const MODEL_ENV: &str = "EUREKA_TUI_MODEL";

/// Env override for the session create-provider (read-only; never a key path).
const PROVIDER_ENV: &str = "EUREKA_TUI_PROVIDER";

/// Resolve a model id from an optional raw env value: a non-blank value wins
/// (trimmed), otherwise the [`DEFAULT_MODEL`]. Split out so the default / trim /
/// empty rules are unit-testable without touching process-global env.
pub fn resolve_model(env_value: Option<&str>) -> String {
    match env_value {
        Some(v) if !v.trim().is_empty() => v.trim().to_string(),
        _ => DEFAULT_MODEL.to_string(),
    }
}

/// Resolve a provider from an optional raw env value: a non-blank value wins
/// (trimmed), otherwise the [`DEFAULT_PROVIDER`]. Same rules as
/// [`resolve_model`], kept separate so the two env paths are independent.
pub fn resolve_provider(env_value: Option<&str>) -> String {
    match env_value {
        Some(v) if !v.trim().is_empty() => v.trim().to_string(),
        _ => DEFAULT_PROVIDER.to_string(),
    }
}

/// The effective create-model: `EUREKA_TUI_MODEL` when set and non-blank, else
/// [`DEFAULT_MODEL`].
fn default_model() -> String {
    resolve_model(std::env::var(MODEL_ENV).ok().as_deref())
}

/// The effective create-provider: `EUREKA_TUI_PROVIDER` when set and non-blank,
/// else [`DEFAULT_PROVIDER`].
fn default_provider() -> String {
    resolve_provider(std::env::var(PROVIDER_ENV).ok().as_deref())
}

/// Minimal percent-encoding for a query-string value (RFC 3986 unreserved set).
fn percent_encode_query(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for b in s.as_bytes() {
        match *b {
            b'A'..=b'Z' | b'a'..=b'z' | b'0'..=b'9' | b'-' | b'_' | b'.' | b'~' => {
                out.push(*b as char)
            }
            _ => out.push_str(&format!("%{:02X}", b)),
        }
    }
    out
}

/// Session-list path with an optional `workspace_root` query. Without a
/// non-blank workspace the original path is returned verbatim.
fn session_list_path(base: &str, workspace_root: Option<&str>) -> String {
    match workspace_root.map(str::trim).filter(|s| !s.is_empty()) {
        Some(ws) => format!("{base}?workspace_root={}", percent_encode_query(ws)),
        None => base.to_string(),
    }
}

/// Workspace-catalog path carrying percent-encoded `workspace_root` (when
/// non-blank) plus explicit `limit` / `offset` pagination params.
fn catalog_path(workspace_root: Option<&str>, limit: usize, offset: usize) -> String {
    let mut path = String::from("/api/session/catalog");
    if let Some(ws) = workspace_root.map(str::trim).filter(|s| !s.is_empty()) {
        path.push_str("?workspace_root=");
        path.push_str(&percent_encode_query(ws));
        path.push_str(&format!("&limit={limit}&offset={offset}"));
    } else {
        path.push_str(&format!("?limit={limit}&offset={offset}"));
    }
    path
}

/// Attach an optional `location: {directory}` to a create body when the
/// workspace is known (non-blank).
fn attach_workspace_location(obj: &mut serde_json::Value, workspace_root: Option<&str>) {
    if let Some(dir) = workspace_root.map(str::trim).filter(|s| !s.is_empty()) {
        obj["location"] = serde_json::json!({ "directory": dir });
    }
}

/// Session-create body: `{"agent":"eureka","model":{"id":<model>,
/// "providerID":<provider>}}`. `model` is a `Model.Ref` object, never a bare
/// string (a string is discarded by U0 and rejected 400). Carries no key.
fn create_session_body(model: &str, provider: &str, workspace_root: Option<&str>) -> String {
    let mut obj = serde_json::json!({
        "agent": "eureka",
        "model": { "id": model, "providerID": provider }
    });
    attach_workspace_location(&mut obj, workspace_root);
    obj.to_string()
}

/// Session-create body carrying an explicit custom `agent` id. The model stays
/// a `Model.Ref` object (`{id, providerID}`); provider resolves from
/// `EUREKA_TUI_PROVIDER` / [`DEFAULT_PROVIDER`], identical to [`create_session`].
fn create_session_body_v2(model: &str, agent: &str, workspace_root: Option<&str>) -> String {
    create_session_body_v2_with(model, &default_provider(), agent, workspace_root)
}

/// Pure form of [`create_session_body_v2`] (explicit provider) for unit tests.
fn create_session_body_v2_with(
    model: &str,
    provider: &str,
    agent: &str,
    workspace_root: Option<&str>,
) -> String {
    let mut obj = serde_json::json!({
        "agent": agent,
        "model": { "id": model, "providerID": provider }
    });
    attach_workspace_location(&mut obj, workspace_root);
    obj.to_string()
}

/// Prompt-request body: `{"prompt":{"text":<text>}}`, plus an optional top-level
/// `agent` (omitted when blank). The bridge forwards `agent` to the kernel turn.
fn prompt_body(
    text: &str,
    agent: Option<&str>,
    model: Option<(&str, &str)>,
    variant: Option<&str>,
) -> String {
    let mut obj = serde_json::json!({ "prompt": { "text": text } });
    if let Some(a) = agent {
        let a = a.trim();
        if !a.is_empty() {
            obj["agent"] = serde_json::Value::String(a.to_string());
        }
    }
    if let Some((id, provider)) = model {
        let id = id.trim();
        if !id.is_empty() {
            obj["model"] = serde_json::json!({
                "id": id,
                "providerID": provider.trim(),
            });
        }
    }
    if let Some(v) = variant {
        let v = v.trim();
        if !v.is_empty() {
            obj["variant"] = serde_json::Value::String(v.to_string());
        }
    }
    obj.to_string()
}

fn fork_path(session_id: &str) -> String {
    format!("/api/session/{session_id}/fork")
}

fn summarize_path(session_id: &str) -> String {
    format!("/api/session/{session_id}/summarize")
}

/// Summarize request body: `{"initiator":"human"}` (frozen manual entry).
fn summarize_body() -> String {
    serde_json::json!({ "initiator": "human" }).to_string()
}

fn compaction_path(session_id: &str) -> String {
    format!("/api/session/{session_id}/compaction")
}

fn compaction_cancel_path(session_id: &str) -> String {
    format!("/api/session/{session_id}/compaction/cancel")
}

/// Unwrap an optional `data` envelope (tolerant of `{data:{...}}` / bare).
fn unwrap_data(v: &serde_json::Value) -> &serde_json::Value {
    v.get("data").unwrap_or(v)
}

/// Parse a compaction operation from a summarize/cancel/status body. Accepts a
/// bare operation, `{operation:{...}}`, and a `{data:...}` envelope.
fn parse_compaction_operation(resp: &str) -> Option<CompactionOperation> {
    let v: serde_json::Value = serde_json::from_str(resp).ok()?;
    let root = unwrap_data(&v);
    let op = if root.get("operation_id").is_some() || root.get("state").is_some() {
        root
    } else {
        root.get("operation")?
    };
    if op.is_null() {
        return None;
    }
    Some(CompactionOperation {
        operation_id: op
            .get("operation_id")
            .and_then(|x| x.as_str())
            .unwrap_or("")
            .to_string(),
        state: op
            .get("state")
            .and_then(|x| x.as_str())
            .unwrap_or("")
            .to_string(),
        phase: op
            .get("phase")
            .and_then(|x| x.as_str())
            .map(|s| s.to_string()),
        upto_seq: op.get("upto_seq").and_then(|x| x.as_u64()),
        summary: op
            .get("summary")
            .and_then(|x| x.as_str())
            .map(|s| s.to_string()),
        error: op
            .get("error")
            .and_then(|x| x.as_str())
            .map(|s| s.to_string()),
        can_cancel: op
            .get("can_cancel")
            .and_then(|x| x.as_bool())
            .unwrap_or(false),
    })
}

/// Parse the `GET .../compaction` snapshot (`{ok, operation|null, can_compact,
/// block_reason, has_applied_compaction, has_new_content}`).
fn parse_compaction_status(resp: &str) -> CompactionStatus {
    let Ok(v) = serde_json::from_str::<serde_json::Value>(resp) else {
        return CompactionStatus::default();
    };
    let root = unwrap_data(&v);
    CompactionStatus {
        ok: root.get("ok").and_then(|x| x.as_bool()).unwrap_or(false),
        operation: parse_compaction_operation(resp),
        can_compact: root
            .get("can_compact")
            .and_then(|x| x.as_bool())
            .unwrap_or(false),
        block_reason: root
            .get("block_reason")
            .and_then(|x| x.as_str())
            .map(|s| s.to_string()),
        has_applied_compaction: root
            .get("has_applied_compaction")
            .and_then(|x| x.as_bool())
            .unwrap_or(false),
        has_new_content: root
            .get("has_new_content")
            .and_then(|x| x.as_bool())
            .unwrap_or(false),
    }
}

/// Fork request body. An explicit message id is an exclusive fork
/// (`{"messageID": <mid>}`); no id is a full fork (`{}` — the bridge omits
/// `messageID`, so the kernel forks the whole effective context).
fn fork_body(message_id: Option<&str>) -> String {
    match message_id.map(str::trim).filter(|s| !s.is_empty()) {
        Some(mid) => serde_json::json!({ "messageID": mid }).to_string(),
        None => "{}".to_string(),
    }
}

fn parse_fork_child_id(resp: &str) -> Result<String, String> {
    match parse_session_id(resp) {
        Some(id) if !id.trim().is_empty() => Ok(id),
        _ => Err(format!("fork_session: no child id in response: {resp}")),
    }
}

fn parse_session_id(resp: &str) -> Option<String> {
    let v: serde_json::Value = serde_json::from_str(resp).ok()?;
    if let Some(id) = v.get("data").and_then(|d| d.get("id")).and_then(|x| x.as_str()) {
        return Some(id.to_string());
    }
    v.get("id").and_then(|x| x.as_str()).map(|s| s.to_string())
}

/// Path for a governance submission decision reply.
fn submission_reply_path(submission_id: &str) -> String {
    format!("/api/governance/submission/{submission_id}/reply")
}

/// Body for a governance submission decision reply: `{decision, rationale?,
/// question_id?}`. `decision` is `allow|deny` (validated by the caller).
fn submission_reply_body(
    decision: &str,
    rationale: Option<&str>,
    question_id: Option<&str>,
) -> serde_json::Value {
    let mut obj = serde_json::json!({ "decision": decision });
    if let Some(r) = rationale {
        obj["rationale"] = serde_json::Value::String(r.to_string());
    }
    if let Some(q) = question_id {
        obj["question_id"] = serde_json::Value::String(q.to_string());
    }
    obj
}

/// One row of the read-only session list.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct SessionInfo {
    pub id: String,
    pub title: String,
    pub parent: Option<String>,
    /// Creation timestamp, as reported by the bridge/kernel (string-typed so a
    /// numeric `created_at_ms` and an ISO string both round-trip untouched).
    pub created_at: Option<String>,
    /// Last-update timestamp (same tolerance as [`Self::created_at`]).
    pub updated_at: Option<String>,
    /// Effective workspace root reported by the bridge/kernel (top-level row or
    /// `info`; tolerates `metadata.workspace_root`). `None` when absent — never
    /// fabricated.
    pub workspace_root: Option<String>,
    /// Workspace-directory Cherry id (`session_...`) when the row came from
    /// `GET /api/session/catalog`. `None` for legacy `/api/session` rows.
    pub catalog_id: Option<String>,
    /// Kernel session id (`ses_...`) mapped by the directory row. `None` when
    /// the directory has no kernel mapping (unopenable).
    pub agent_session_id: Option<String>,
    /// Directory content state (`available` / `archived`). `None` when absent
    /// or for legacy rows — never fabricated.
    pub content_state: Option<String>,
    /// Directory sort order (authoritative ordering is the returned row order;
    /// this is kept for display/diagnostics only).
    pub sort_order: Option<i64>,
}

/// Task-facing alias: a session list is a list of rows. Kept as an alias of
/// [`SessionInfo`] so the renderer's `Vec<SessionInfo>` view-model is unchanged.
pub type SessionRow = SessionInfo;

/// One custom agent as reported by the bridge/kernel (`GET /api/agent*`).
///
/// Add-only model (f45): `model` / `variant` are the agent's locked choices when
/// present; `mode` is `primary|subagent|all|hidden`. Missing fields default to
/// empty / `None` and are never fabricated. B1 only defines the shape; the
/// listing transport lands with P3/P13-B5.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct AgentInfo {
    pub id: String,
    pub name: String,
    pub description: String,
    pub mode: String,
    pub model: Option<String>,
    pub variant: Option<String>,
}

/// Result of `GET /api/agent`: the runnable agents plus the kernel's per-file
/// validation failures (`errors[]`, e.g. an invalid md). Never fabricates rows.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct AgentList {
    pub agents: Vec<AgentInfo>,
    pub errors: Vec<String>,
}

/// Parse the `{agents:[...], errors:[...]}` payload (tolerating a `{data:...}`
/// envelope or a bare array). Each item may be wrapped in `info`; `model` may be
/// a string or a `Model.Ref` object, and a nested `model.variant` is hoisted to
/// the top-level `variant` when absent.
pub fn parse_agent_list(raw: &str) -> Result<AgentList, String> {
    let v: serde_json::Value =
        serde_json::from_str(raw).map_err(|e| format!("list_agents: invalid json: {e}"))?;
    let data = v.get("data").unwrap_or(&v);
    let items: Vec<serde_json::Value> = if let Some(arr) =
        data.get("agents").and_then(|a| a.as_array())
    {
        arr.clone()
    } else if let Some(arr) = v.get("agents").and_then(|a| a.as_array()) {
        arr.clone()
    } else if let Some(arr) = data.as_array() {
        arr.clone()
    } else if let Some(arr) = v.as_array() {
        arr.clone()
    } else {
        Vec::new()
    };
    let mut agents = Vec::new();
    for item in items {
        if let Some(a) = parse_agent(&item) {
            agents.push(a);
        }
    }
    let errors = data
        .get("errors")
        .or_else(|| v.get("errors"))
        .and_then(|e| e.as_array())
        .map(|arr| arr.iter().map(agent_error_text).collect())
        .unwrap_or_default();
    Ok(AgentList { agents, errors })
}

fn parse_agent(item: &serde_json::Value) -> Option<AgentInfo> {
    let info = item
        .get("info")
        .filter(|i| i.is_object())
        .unwrap_or(item);
    let id = json_str(info, &["id"])
        .or_else(|| json_str(item, &["id"]))
        .unwrap_or_default();
    if id.is_empty() {
        return None;
    }
    let name = json_str(info, &["name"]).unwrap_or_else(|| id.clone());
    let description = json_str(info, &["description", "desc"]).unwrap_or_default();
    let mode = json_str(info, &["mode"]).unwrap_or_default();
    let model = agent_model_str(info.get("model"));
    let mut variant = json_str(info, &["variant"]);
    if variant.is_none() {
        if let Some(model_val) = info.get("model") {
            if model_val.is_object() {
                variant = json_str(model_val, &["variant"]);
            }
        }
    }
    Some(AgentInfo {
        id,
        name,
        description,
        mode,
        model,
        variant,
    })
}

/// Normalise an agent `model` field that may be a plain string or a `Model.Ref`
/// object (`{id}` / `{model_id}` / `{provider, model_id}`). Empty → `None`.
fn agent_model_str(v: Option<&serde_json::Value>) -> Option<String> {
    let text = |s: &str| {
        let s = s.trim();
        if s.is_empty() {
            None
        } else {
            Some(s.to_string())
        }
    };
    match v? {
        serde_json::Value::String(s) => text(s),
        val if val.is_object() => {
            json_str(val, &["id", "model_id", "model", "modelID"]).and_then(|s| text(&s))
        }
        _ => None,
    }
}

/// Render one kernel `errors[]` entry (`{id,code,message,field}`) as a readable
/// line; never drops the reason.
fn agent_error_text(v: &serde_json::Value) -> String {
    let id = json_str(v, &["id"]).unwrap_or_default();
    let code = json_str(v, &["code"]).unwrap_or_default();
    let message = json_str(v, &["message"]).unwrap_or_default();
    let mut out = String::new();
    if !id.is_empty() {
        out.push_str(&id);
        out.push_str(": ");
    }
    out.push_str(if message.is_empty() { "(invalid)" } else { &message });
    if !code.is_empty() {
        out.push_str(&format!(" [{code}]"));
    }
    out
}

/// Classified session-list failure so the UI can explain *why* the fetch failed
/// (and keep its local index) instead of collapsing everything to a string.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ListSessionsError {
    /// 404 — the endpoint is absent (e.g. an old bridge without the list proxy).
    NotFound(u16, String),
    /// 502/503/504 — the bridge/kernel is unavailable.
    Unavailable(u16, String),
    /// Network timeout (connection/read).
    Timeout(String),
    /// Other transport-level failure.
    Transport(String),
    /// Response body could not be parsed into a session list.
    BadPayload(String),
}

impl std::fmt::Display for ListSessionsError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            ListSessionsError::NotFound(c, m) => write!(f, "会话列表端点缺失 ({c}): {m}"),
            ListSessionsError::Unavailable(c, m) => write!(f, "桥不可用 ({c}): {m}"),
            ListSessionsError::Timeout(m) => write!(f, "请求超时: {m}"),
            ListSessionsError::Transport(m) => write!(f, "传输错误: {m}"),
            ListSessionsError::BadPayload(m) => write!(f, "会话列表解析失败: {m}"),
        }
    }
}

fn classify_list_error(e: GetError) -> ListSessionsError {
    match e {
        GetError::Status(404, body) => ListSessionsError::NotFound(404, body),
        GetError::Status(code @ (502 | 503 | 504), body) => {
            ListSessionsError::Unavailable(code, body)
        }
        GetError::Status(code, body) => ListSessionsError::Transport(format!("HTTP {code}: {body}")),
        GetError::Transport(m) => {
            let low = m.to_ascii_lowercase();
            if low.contains("timed out")
                || low.contains("timeout")
                || low.contains("would block")
                || low.contains("wouldblock")
                || low.contains("deadline")
            {
                ListSessionsError::Timeout(m)
            } else {
                ListSessionsError::Transport(m)
            }
        }
    }
}

fn parse_sessions(raw: &str) -> Result<Vec<SessionInfo>, String> {
    let v: serde_json::Value =
        serde_json::from_str(raw).map_err(|e| format!("list_sessions: invalid json: {e}"))?;
    let items: Vec<serde_json::Value> = if let Some(arr) = v.as_array() {
        arr.clone()
    } else if let Some(arr) = v.get("data").and_then(|d| d.as_array()) {
        arr.clone()
    } else if let Some(arr) = v
        .get("data")
        .and_then(|d| d.get("sessions"))
        .and_then(|s| s.as_array())
    {
        arr.clone()
    } else if let Some(arr) = v.get("sessions").and_then(|s| s.as_array()) {
        arr.clone()
    } else {
        Vec::new()
    };
    let mut out = Vec::new();
    for item in items {
        let info = item.get("info").unwrap_or(&item);
        let id = json_str(info, &["id", "sessionID", "session_id"])
            .or_else(|| json_str(&item, &["id", "sessionID", "session_id"]))
            .unwrap_or_default();
        if id.is_empty() {
            continue;
        }
        let title = json_str(info, &["title", "name", "label"])
            .or_else(|| json_str(&item, &["title", "name"]))
            .unwrap_or_default();
        let parent = json_str(info, &["parentID", "parent_id", "parentId"])
            .or_else(|| json_str(&item, &["parentID", "parent_id"]));
        let created_at =
            json_str(info, &["created_at_ms", "created_at", "time_created", "created"])
                .or_else(|| json_str(&item, &["created_at_ms", "created_at"]));
        let updated_at =
            json_str(info, &["updated_at_ms", "updated_at", "time_updated", "updated"])
                .or_else(|| json_str(&item, &["updated_at_ms", "updated_at"]));
        let workspace_root = workspace_field(&item).or_else(|| workspace_field(info));
        out.push(SessionInfo {
            id,
            title,
            parent,
            created_at,
            updated_at,
            workspace_root,
            catalog_id: None,
            agent_session_id: None,
            content_state: None,
            sort_order: None,
        });
    }
    Ok(out)
}

/// One parsed catalog page: directory rows plus the envelope metadata needed to
/// follow pagination.
#[derive(Debug, Clone, Default)]
struct CatalogPage {
    rows: Vec<SessionInfo>,
    truncated: bool,
    offset: Option<usize>,
    /// Raw item count from the envelope (advance pagination by this, not by the
    /// parsed row count, so a skipped malformed row cannot stall the cursor).
    raw_count: usize,
}

/// Parse a catalog response (tolerating `{data:{sessions:[...]}}`,
/// `{sessions:[...]}`, `{data:[...]}` and a bare array) into rows only.
#[allow(dead_code)]
fn parse_catalog(raw: &str) -> Result<Vec<SessionInfo>, String> {
    Ok(parse_catalog_page(raw)?.rows)
}

fn parse_catalog_page(raw: &str) -> Result<CatalogPage, String> {
    let v: serde_json::Value =
        serde_json::from_str(raw).map_err(|e| format!("list_catalog: invalid json: {e}"))?;
    let data = v.get("data");
    let items: Vec<serde_json::Value> = if let Some(arr) = v.as_array() {
        arr.clone()
    } else if let Some(arr) = data.and_then(|d| d.as_array()) {
        arr.clone()
    } else if let Some(arr) = data
        .and_then(|d| d.get("sessions"))
        .and_then(|s| s.as_array())
    {
        arr.clone()
    } else if let Some(arr) = v.get("sessions").and_then(|s| s.as_array()) {
        arr.clone()
    } else {
        Vec::new()
    };
    let truncated = data
        .and_then(|d| d.get("truncated"))
        .or_else(|| v.get("truncated"))
        .and_then(|x| x.as_bool())
        .unwrap_or(false);
    let offset = data
        .and_then(|d| d.get("offset"))
        .or_else(|| v.get("offset"))
        .and_then(json_i64)
        .and_then(|n| usize::try_from(n).ok());
    let raw_count = items.len();
    let mut rows = Vec::new();
    for item in items {
        if let Some(row) = parse_catalog_row(&item) {
            rows.push(row);
        }
    }
    Ok(CatalogPage {
        rows,
        truncated,
        offset,
        raw_count,
    })
}

fn parse_catalog_row(item: &serde_json::Value) -> Option<SessionInfo> {
    let info = item
        .get("info")
        .filter(|i| i.is_object())
        .unwrap_or(item);
    let catalog_id = json_str(info, &["id"])
        .or_else(|| json_str(item, &["id"]))
        .map(|s| s.trim().to_string())
        .unwrap_or_default();
    if catalog_id.is_empty() {
        return None;
    }
    let kernel_raw = json_str(info, &["agent_session_id", "agentSessionId"])
        .or_else(|| json_str(item, &["agent_session_id", "agentSessionId"]))
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty());
    let title = json_str(item, &["name", "title", "label"])
        .or_else(|| json_str(info, &["name", "title", "label"]))
        .map(|s| s.trim().to_string())
        .unwrap_or_default();
    let workspace_root = json_str(item, &["workspace_root", "workspace"])
        .or_else(|| json_str(info, &["workspace_root", "workspace"]))
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty());
    let content_state = json_str(item, &["content_state", "state"])
        .or_else(|| json_str(info, &["content_state", "state"]))
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty());
    let sort_order = read_sort_order(item).or_else(|| read_sort_order(info));
    let created_at =
        json_str(info, &["created_at_ms", "created_at", "time_created", "created"])
            .or_else(|| json_str(item, &["created_at_ms", "created_at"]));
    let updated_at =
        json_str(info, &["updated_at_ms", "updated_at", "time_updated", "updated"])
            .or_else(|| json_str(item, &["updated_at_ms", "updated_at"]));
    let id = kernel_raw.clone().unwrap_or_else(|| catalog_id.clone());
    Some(SessionInfo {
        id,
        title,
        parent: None,
        created_at,
        updated_at,
        workspace_root,
        catalog_id: Some(catalog_id),
        agent_session_id: kernel_raw,
        content_state,
        sort_order,
    })
}

fn read_sort_order(obj: &serde_json::Value) -> Option<i64> {
    obj.get("sort_order").and_then(json_i64)
}

fn json_i64(v: &serde_json::Value) -> Option<i64> {
    match v {
        serde_json::Value::Number(n) => n
            .as_i64()
            .or_else(|| n.as_u64().and_then(|u| i64::try_from(u).ok())),
        serde_json::Value::String(s) => s.trim().parse::<i64>().ok(),
        _ => None,
    }
}

/// Extract a non-blank `workspace_root` from a JSON row (top-level or its
/// `metadata` object). Tolerates `metadata` being a nested JSON string.
fn workspace_field(obj: &serde_json::Value) -> Option<String> {
    let clean = |s: String| {
        let t = s.trim().to_string();
        if t.is_empty() {
            None
        } else {
            Some(t)
        }
    };
    if let Some(s) = json_str(obj, &["workspace_root"]).and_then(clean.clone()) {
        return Some(s);
    }
    let meta = obj.get("metadata")?;
    if let Some(s) = workspace_field(meta).and_then(clean.clone()) {
        return Some(s);
    }
    if let Some(raw) = meta.as_str() {
        if let Ok(parsed) = serde_json::from_str::<serde_json::Value>(raw) {
            if let Some(s) = workspace_field(&parsed).and_then(clean.clone()) {
                return Some(s);
            }
        }
    }
    None
}

fn json_str(obj: &serde_json::Value, keys: &[&str]) -> Option<String> {
    for k in keys {
        match obj.get(k) {
            Some(serde_json::Value::String(s)) if !s.is_empty() => return Some(s.clone()),
            Some(serde_json::Value::Number(n)) => return Some(n.to_string()),
            _ => {}
        }
    }
    None
}

fn is_timeout(e: &std::io::Error) -> bool {
    matches!(
        e.kind(),
        std::io::ErrorKind::WouldBlock
            | std::io::ErrorKind::TimedOut
            | std::io::ErrorKind::Interrupted
    )
}

// ---- 7B-1: history page model, fetch + dual-shape parse --------------------

/// One page of a session's history, in chronological order (oldest first), with
/// its parts normalised to a display-agnostic shape shared with the live stream.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct HistoryPage {
    pub session_id: String,
    pub parts: Vec<HistoryPart>,
    /// Cursor for the *next* page; `None` when the page is the last one.
    pub next_cursor: Option<String>,
}

/// One history part. `role` ∈ user|assistant|system, `kind` ∈ text|reasoning|tool.
/// `part_id` + `message_id` form the idempotency key used to dedupe history
/// against parts already appended from the live SSE stream.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct HistoryPart {
    pub message_id: String,
    pub part_id: String,
    /// Tool call id when the history payload carried one (used as a cross-path
    /// alias so a live tool frame keyed by callID and a history tool part keyed
    /// by the kernel part id converge onto one block). `None` when absent.
    pub call_id: Option<String>,
    pub role: String,
    pub kind: String,
    pub text: String,
    pub tool_name: Option<String>,
    pub tool_state: Option<String>,
    /// JSON text of the tool's input arguments when the history payload carried
    /// it (tool `input` object or `arguments` string). Add-only: `None` when the
    /// interface omits it.
    pub tool_input: Option<String>,
    /// Context numerator carried by this part's message (`usage.prompt_tokens`
    /// / `tokens.input`). `None` when the payload had no usage — never faked.
    pub prompt_input_tokens: Option<u64>,
}

/// Classified history-fetch failure. Kept explicit so the UI can present a
/// precise reason instead of a generic "failed".
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum HistoryError {
    /// 404 — the session does not exist on the kernel/bridge.
    NotFound(String),
    /// 502/503 (and 504) — the bridge is unavailable / protocol mismatch.
    Unavailable(u16, String),
    /// Network timeout (connection/read).
    Timeout(String),
    /// Other transport-level failure.
    Transport(String),
    /// Bad arguments (e.g. empty session id).
    BadRequest(String),
    /// Response body could not be parsed into a history page.
    BadPayload(String),
}

impl std::fmt::Display for HistoryError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            HistoryError::NotFound(m) => write!(f, "会话不存在: {m}"),
            HistoryError::Unavailable(c, m) => write!(f, "桥不可用 ({c}): {m}"),
            HistoryError::Timeout(m) => write!(f, "请求超时: {m}"),
            HistoryError::Transport(m) => write!(f, "传输错误: {m}"),
            HistoryError::BadRequest(m) => write!(f, "请求无效: {m}"),
            HistoryError::BadPayload(m) => write!(f, "历史解析失败: {m}"),
        }
    }
}

#[derive(Debug, Clone)]
enum GetError {
    Status(u16, String),
    Transport(String),
}

impl std::fmt::Display for GetError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            GetError::Status(code, body) => write!(f, "HTTP {code}: {body}"),
            GetError::Transport(m) => write!(f, "{m}"),
        }
    }
}

/// Typed POST failure (mirrors [`GetError`]) so a caller can react to a specific
/// HTTP status (e.g. 409 busy on session agent bind) without string parsing.
#[derive(Debug, Clone, PartialEq, Eq)]
enum PostError {
    Status(u16, String),
    Transport(String),
}

impl std::fmt::Display for PostError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            PostError::Status(code, body) => write!(f, "HTTP {code}: {body}"),
            PostError::Transport(m) => write!(f, "{m}"),
        }
    }
}

/// Typed failure for a session agent bind (`POST /api/session/:id/agent`).
/// `Busy` is the 409 the UI freezes on (V3); the others keep the binding intact
/// and surface an actionable reason (fail-loud, never a silent success).
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum BindAgentError {
    /// Missing / blank arguments (never reaches the network).
    BadRequest(String),
    /// 409 — a turn is in flight; the bind is frozen (V3).
    Busy(String),
    /// 404 — the session does not exist.
    NotFound(String),
    /// 400/403 — unknown agent / reserved id / invalid target.
    Invalid(String),
    /// 502/503/504 — the bridge/kernel is unavailable.
    Unavailable(u16, String),
    /// Other transport-level failure.
    Transport(String),
}

impl std::fmt::Display for BindAgentError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            BindAgentError::BadRequest(m) => write!(f, "请求无效: {m}"),
            BindAgentError::Busy(m) => write!(f, "回合进行中，已冻结（V3）: {m}"),
            BindAgentError::NotFound(m) => write!(f, "会话不存在: {m}"),
            BindAgentError::Invalid(m) => write!(f, "代理不可用: {m}"),
            BindAgentError::Unavailable(c, m) => write!(f, "桥不可用 ({c}): {m}"),
            BindAgentError::Transport(m) => write!(f, "传输错误: {m}"),
        }
    }
}

/// Session-agent bind request body: `{"agent": <id>}`. The `eureka` sentinel is
/// the unbind (`/agent off`) request.
fn bind_agent_body(agent: &str) -> String {
    serde_json::json!({ "agent": agent }).to_string()
}

/// Session-agent bind path: `POST /api/session/:id/agent`.
fn bind_agent_path(session_id: &str) -> String {
    format!("/api/session/{session_id}/agent")
}

/// Map a typed POST failure to the bind error surface (409 → Busy etc.).
fn classify_bind_error(e: PostError) -> BindAgentError {
    match e {
        PostError::Status(409, body) => BindAgentError::Busy(body),
        PostError::Status(404, body) => BindAgentError::NotFound(body),
        PostError::Status(400 | 403, body) => BindAgentError::Invalid(body),
        PostError::Status(code @ (502 | 503 | 504), body) => {
            BindAgentError::Unavailable(code, body)
        }
        PostError::Status(code, body) => {
            BindAgentError::Transport(format!("HTTP {code}: {body}"))
        }
        PostError::Transport(m) => BindAgentError::Transport(m),
    }
}

/// Native paging page size (kernel/bridge cap is 200 messages per page).
const HISTORY_PAGE_LIMIT: usize = 200;
/// K2 bounds for the initial forward pagination worker: at most 25 pages /
/// 5000 messages. Hitting either bound leaves `next_cursor` set so the user can
/// explicitly continue via LoadMore (never silently presented as complete).
const HISTORY_INITIAL_MAX_PAGES: usize = 25;
const HISTORY_INITIAL_MAX_MESSAGES: usize = 5000;

/// Build the history path. An explicit cursor (a native `seq`) pages forward;
/// `None` starts from the beginning. Both use the native query form so a
/// prokaryon bridge can advertise `next_cursor`; a bridge without that surface
/// is retried on the legacy projection by [`fetch_messages_at`].
fn history_path(session_id: &str, cursor: Option<&str>) -> String {
    let after = cursor.unwrap_or("-1");
    format!("/api/session/{session_id}/message?after_seq={after}&limit={HISTORY_PAGE_LIMIT}")
}

fn join_url(base_url: &str, path: &str) -> String {
    let base = base_url.trim_end_matches('/');
    if path.starts_with('/') {
        format!("{base}{path}")
    } else {
        format!("{base}/{path}")
    }
}

fn get_raw(base_url: &str, path: &str) -> Result<String, GetError> {
    let url = join_url(base_url, path);
    let agent = build_rest_agent();
    match agent.get(&url).call() {
        Ok(resp) => resp
            .into_string()
            .map_err(|e| GetError::Transport(e.to_string())),
        Err(ureq::Error::Status(code, resp)) => {
            let body = resp.into_string().unwrap_or_default();
            Err(GetError::Status(code, body))
        }
        Err(ureq::Error::Transport(t)) => Err(GetError::Transport(t.to_string())),
    }
}

fn classify_get(e: GetError) -> HistoryError {
    match e {
        GetError::Status(404, body) => HistoryError::NotFound(body),
        GetError::Status(code @ (502 | 503 | 504), body) => HistoryError::Unavailable(code, body),
        GetError::Status(code, body) => HistoryError::Transport(format!("HTTP {code}: {body}")),
        GetError::Transport(m) => {
            let low = m.to_ascii_lowercase();
            if low.contains("timed out")
                || low.contains("timeout")
                || low.contains("would block")
                || low.contains("wouldblock")
                || low.contains("deadline")
            {
                HistoryError::Timeout(m)
            } else {
                HistoryError::Transport(m)
            }
        }
    }
}

/// Fetch one history page from `base_url`. Attempts the native paging form
/// first; when the bridge rejects it as a protocol mismatch (502) on an initial
/// load, retries once on the legacy projection (which serves full history).
pub fn fetch_messages_at(
    base_url: &str,
    session_id: &str,
    cursor: Option<String>,
) -> Result<HistoryPage, HistoryError> {
    if session_id.is_empty() {
        return Err(HistoryError::BadRequest("empty session id".to_string()));
    }
    let path = history_path(session_id, cursor.as_deref());
    match get_raw(base_url, &path) {
        Ok(raw) => parse_history_page(&raw, session_id),
        Err(e) => {
            let err = classify_get(e);
            // Legacy bridges lack the native surface: a 502 here is "no such
            // endpoint form", so fall back to the no-query projection once.
            if cursor.is_none() && matches!(err, HistoryError::Unavailable(502, _)) {
                let legacy = get_raw(base_url, &format!("/api/session/{session_id}/message"))
                    .map_err(classify_get)?;
                parse_history_page(&legacy, session_id)
            } else {
                Err(err)
            }
        }
    }
}

/// Fetch the initial history bounded: walk forward pages (`after_seq` = last
/// seq of the previous page) until the kernel reports no next cursor or one of
/// the K2 bounds is reached. Parts are concatenated in page order (oldest
/// first, kernel order preserved). If a bound is hit or a later page fails, the
/// collected prefix is returned with `next_cursor` set to the continuation
/// cursor (explicitly continuable — never silently treated as complete).
pub fn fetch_initial_history_at(
    base_url: &str,
    session_id: &str,
) -> Result<HistoryPage, HistoryError> {
    if session_id.is_empty() {
        return Err(HistoryError::BadRequest("empty session id".to_string()));
    }
    fetch_initial_history_with(
        |cursor| fetch_messages_at(base_url, session_id, cursor),
        HISTORY_INITIAL_MAX_PAGES,
        HISTORY_INITIAL_MAX_MESSAGES,
    )
}

fn fetch_initial_history_with<F>(
    mut fetch: F,
    max_pages: usize,
    max_messages: usize,
) -> Result<HistoryPage, HistoryError>
where
    F: FnMut(Option<String>) -> Result<HistoryPage, HistoryError>,
{
    let mut parts: Vec<HistoryPart> = Vec::new();
    let mut session_id = String::new();
    let mut cursor: Option<String> = None;
    let mut pending_cursor: Option<String> = None;
    let mut seen_messages: std::collections::HashSet<String> =
        std::collections::HashSet::new();
    let mut pages = 0usize;

    while pages < max_pages && seen_messages.len() < max_messages {
        let page = match fetch(cursor.clone()) {
            Ok(p) => p,
            Err(e) => {
                if pages == 0 {
                    return Err(e);
                }
                pending_cursor = cursor.clone();
                break;
            }
        };
        pages += 1;
        if session_id.is_empty() {
            session_id = page.session_id.clone();
        }
        for hp in page.parts {
            seen_messages.insert(hp.message_id.clone());
            parts.push(hp);
        }
        match page.next_cursor {
            Some(next) if !next.is_empty() => {
                if Some(next.as_str()) == cursor.as_deref() {
                    // Non-advancing cursor: stop, keep it visible as a
                    // (bounded) continuation marker rather than looping.
                    pending_cursor = Some(next);
                    break;
                }
                pending_cursor = Some(next.clone());
                cursor = Some(next);
            }
            _ => {
                pending_cursor = None;
                break;
            }
        }
    }

    Ok(HistoryPage {
        session_id,
        parts,
        next_cursor: pending_cursor,
    })
}

/// Parse either the native `{data:{session_id,messages,next_cursor}}` shape or
/// the legacy `{data:[{id,type,content,...}]}` projection (bare array / object
/// without the `data` envelope is tolerated too).
pub fn parse_history_page(raw: &str, fallback_session: &str) -> Result<HistoryPage, HistoryError> {
    let v: serde_json::Value = serde_json::from_str(raw)
        .map_err(|e| HistoryError::BadPayload(format!("invalid json: {e}")))?;
    let data = v.get("data").unwrap_or(&v);

    // Native: object carrying a `messages` array (empty is a valid page).
    if let Some(messages) = data.get("messages").and_then(|m| m.as_array()) {
        return Ok(parse_native_page(data, messages, fallback_session));
    }
    if let Some(messages) = v.get("messages").and_then(|m| m.as_array()) {
        return Ok(parse_native_page(&v, messages, fallback_session));
    }
    // Legacy: array of projected messages (newest first → reversed to chrono).
    if let Some(arr) = data.as_array() {
        return Ok(parse_legacy_page(arr, fallback_session));
    }
    if let Some(arr) = v.as_array() {
        return Ok(parse_legacy_page(arr, fallback_session));
    }
    Err(HistoryError::BadPayload(
        "no messages array in response".to_string(),
    ))
}

fn cursor_string(v: &serde_json::Value) -> Option<String> {
    match v {
        serde_json::Value::String(s) if !s.is_empty() => Some(s.clone()),
        serde_json::Value::Number(n) => Some(n.to_string()),
        _ => None,
    }
}

fn value_output(v: &serde_json::Value) -> Option<String> {
    match v {
        serde_json::Value::String(s) => Some(s.clone()),
        serde_json::Value::Null => None,
        other => Some(other.to_string()),
    }
}

/// Extract a tool call's arguments as JSON text from a history payload. Accepts
/// an `input` object or an `arguments` JSON string (canonicalised when it
/// parses; kept raw otherwise). Never panics on malformed strings.
fn value_input(v: Option<&serde_json::Value>) -> Option<String> {
    match v {
        Some(serde_json::Value::String(s)) if !s.is_empty() => {
            match serde_json::from_str::<serde_json::Value>(s) {
                Ok(parsed) => Some(parsed.to_string()),
                Err(_) => Some(s.clone()),
            }
        }
        Some(serde_json::Value::Null) | None => None,
        Some(other) => Some(other.to_string()),
    }
}

/// Split a tool part's `state` field into (state label, output text). The field
/// may be a plain string or the merged `{status, output}` object projection.
fn split_tool_state(v: Option<&serde_json::Value>) -> (Option<String>, Option<String>) {
    match v {
        Some(serde_json::Value::String(s)) if !s.is_empty() => (Some(s.clone()), None),
        Some(serde_json::Value::Object(o)) => {
            let state = o
                .get("status")
                .or_else(|| o.get("state"))
                .and_then(|s| s.as_str())
                .map(|s| s.to_string());
            let output = o
                .get("output")
                .or_else(|| o.get("content"))
                .and_then(value_output);
            (state, output)
        }
        _ => (None, None),
    }
}

fn parse_native_page(
    data: &serde_json::Value,
    messages: &[serde_json::Value],
    fallback_session: &str,
) -> HistoryPage {
    let session_id = json_str(data, &["session_id", "sessionID", "sessionId"])
        .unwrap_or_else(|| fallback_session.to_string());
    let next_cursor = data.get("next_cursor").and_then(cursor_string);

    let mut parts: Vec<HistoryPart> = Vec::new();
    for (mi, msg) in messages.iter().enumerate() {
        let message_id = json_str(msg, &["message_id", "messageID", "messageId", "id"])
            .unwrap_or_else(|| format!("hm{mi}"));
        let role = json_str(msg, &["role", "type"]).unwrap_or_else(|| "assistant".to_string());
        let prompt_input_tokens = message_prompt_tokens(msg);
        let raw_parts = msg
            .get("parts")
            .and_then(|p| p.as_array())
            .cloned()
            .unwrap_or_default();

        // Merge tool_result into its tool_call so one call renders one block.
        let mut tool_results: std::collections::HashMap<String, (Option<String>, Option<String>)> =
            std::collections::HashMap::new();
        for p in &raw_parts {
            if json_str(p, &["type"]).as_deref() == Some("tool_result") {
                let payload = p.get("data").cloned().unwrap_or(serde_json::Value::Null);
                if let Some(call_id) = json_str(&payload, &["tool_call_id", "callID", "id"]) {
                    let status = match payload.get("ok").and_then(|o| o.as_bool()) {
                        Some(true) => Some("completed".to_string()),
                        Some(false) => Some("error".to_string()),
                        None => None,
                    };
                    let output = payload
                        .get("content")
                        .or_else(|| payload.get("output"))
                        .and_then(value_output);
                    tool_results.insert(call_id, (status, output));
                }
            }
        }

        for (pi, p) in raw_parts.iter().enumerate() {
            let ptype = json_str(p, &["type"]).unwrap_or_default();
            let part_id = json_str(p, &["part_id", "partID", "id", "seq"])
                .unwrap_or_else(|| format!("{message_id}:hp{pi}"));
            let payload = p
                .get("data")
                .filter(|d| d.is_object())
                .cloned()
                .or_else(|| {
                    p.get("data")
                        .filter(|d| d.is_string())
                        .map(|d| serde_json::json!({ "text": d }))
                })
                .unwrap_or(serde_json::Value::Null);

            match ptype.as_str() {
                "text" | "reasoning" => {
                    let text = json_str(&payload, &["text", "content"]).unwrap_or_default();
                    parts.push(HistoryPart {
                        message_id: message_id.clone(),
                        part_id,
                        call_id: None,
                        role: role.clone(),
                        kind: if ptype == "reasoning" {
                            "reasoning".to_string()
                        } else {
                            "text".to_string()
                        },
                        text,
                        tool_name: None,
                        tool_state: None,
                        tool_input: None,
                        prompt_input_tokens,
                    });
                }
                "tool_call" | "tool" => {
                    let name =
                        json_str(&payload, &["name", "tool", "tool_name"]).unwrap_or_default();
                    let call_id = json_str(&payload, &["tool_call_id", "callID", "id"])
                        .unwrap_or_else(|| part_id.clone());
                    let (mut state, mut output) = split_tool_state(payload.get("state"));
                    if let Some((s, o)) = tool_results.get(&call_id) {
                        if s.is_some() {
                            state = s.clone();
                        }
                        if o.is_some() {
                            output = o.clone();
                        }
                    }
                    parts.push(HistoryPart {
                        message_id: message_id.clone(),
                        part_id,
                        call_id: Some(call_id),
                        role: role.clone(),
                        kind: "tool".to_string(),
                        text: output.unwrap_or_default(),
                        tool_name: if name.is_empty() { None } else { Some(name) },
                        tool_state: state,
                        tool_input: value_input(
                            payload.get("input").or_else(|| payload.get("arguments")),
                        ),
                        prompt_input_tokens,
                    });
                }
                // step-start / step-finish / tool_result / unknown: no body.
                _ => {}
            }
        }
    }

    HistoryPage {
        session_id,
        parts,
        next_cursor,
    }
}

fn parse_legacy_page(messages: &[serde_json::Value], fallback_session: &str) -> HistoryPage {
    // The legacy projection is sorted newest-first; reverse so parts are
    // chronological (history must sit in front of live content).
    let mut parts: Vec<HistoryPart> = Vec::new();
    for (mi, msg) in messages.iter().enumerate().rev() {
        let message_id = json_str(msg, &["id", "message_id", "messageID"])
            .unwrap_or_else(|| format!("lm{mi}"));
        let role = json_str(msg, &["type", "role"]).unwrap_or_else(|| "assistant".to_string());
        let prompt_input_tokens = message_prompt_tokens(msg);

        let content = msg
            .get("content")
            .and_then(|c| c.as_array())
            .cloned()
            .unwrap_or_default();

        if content.is_empty() {
            // Tolerate a bare `{id,type,text}` projection.
            if let Some(text) = json_str(msg, &["text"]) {
                if !text.is_empty() {
                    parts.push(HistoryPart {
                        message_id: message_id.clone(),
                        part_id: format!("{message_id}:c0"),
                        call_id: None,
                        role: role.clone(),
                        kind: "text".to_string(),
                        text,
                        tool_name: None,
                        tool_state: None,
                        tool_input: None,
                        prompt_input_tokens,
                    });
                }
            }
            continue;
        }

        for (pi, c) in content.iter().enumerate() {
            let ptype = json_str(c, &["type"]).unwrap_or_default();
            let part_id = json_str(c, &["partID", "part_id", "id"])
                .unwrap_or_else(|| format!("{message_id}:c{pi}"));
            match ptype.as_str() {
                "text" | "reasoning" => {
                    let text = json_str(c, &["text", "content"]).unwrap_or_default();
                    parts.push(HistoryPart {
                        message_id: message_id.clone(),
                        part_id,
                        call_id: None,
                        role: role.clone(),
                        kind: if ptype == "reasoning" {
                            "reasoning".to_string()
                        } else {
                            "text".to_string()
                        },
                        text,
                        tool_name: None,
                        tool_state: None,
                        tool_input: None,
                        prompt_input_tokens,
                    });
                }
                "tool" => {
                    let name = json_str(c, &["tool", "name", "tool_name"]).unwrap_or_default();
                    let (state, state_output) = split_tool_state(c.get("state"));
                    let output = json_str(c, &["output", "result"])
                        .or_else(|| json_str(c, &["text", "content"]))
                        .or(state_output)
                        .unwrap_or_default();
                    let call_id = json_str(c, &["callID", "call_id", "callId"])
                        .or_else(|| json_str(c, &["id"]));
                    parts.push(HistoryPart {
                        message_id: message_id.clone(),
                        part_id,
                        call_id,
                        role: role.clone(),
                        kind: "tool".to_string(),
                        text: output,
                        tool_name: if name.is_empty() { None } else { Some(name) },
                        tool_state: state,
                        tool_input: value_input(
                            c.get("input").or_else(|| c.get("arguments")),
                        ),
                        prompt_input_tokens,
                    });
                }
                // step-start / step-finish / unknown: no body.
                _ => {}
            }
        }
    }

    HistoryPage {
        session_id: fallback_session.to_string(),
        parts,
        next_cursor: None,
    }
}

/// Extract a positive prompt-token count from a history message. Covers the
/// `usage.prompt_tokens` and `tokens.input` shapes (also under `info`/`data`).
/// Missing/invalid usage yields `None` (never fabricated).
fn message_prompt_tokens(msg: &serde_json::Value) -> Option<u64> {
    let candidates = [
        msg.get("usage").and_then(|u| u.get("prompt_tokens")),
        msg.get("tokens").and_then(|t| t.get("input")),
        msg.get("info")
            .and_then(|i| i.get("usage"))
            .and_then(|u| u.get("prompt_tokens")),
        msg.get("info")
            .and_then(|i| i.get("tokens"))
            .and_then(|t| t.get("input")),
        msg.get("data")
            .and_then(|d| d.get("usage"))
            .and_then(|u| u.get("prompt_tokens")),
    ];
    candidates
        .into_iter()
        .flatten()
        .find_map(|v| v.as_u64().filter(|n| *n > 0))
}

/// Newest usage-bearing assistant part's prompt-token count (context numerator
/// for a hydrated page). `None` when no assistant part carried usage.
pub fn last_assistant_prompt_tokens(parts: &[HistoryPart]) -> Option<u64> {
    parts
        .iter()
        .rev()
        .filter(|p| p.role == "assistant")
        .find_map(|p| p.prompt_input_tokens)
}

/// `GET /api/providers/limits` → `{ref -> context}` (empty on any failure).
pub fn fetch_provider_limits(base_url: &str) -> std::collections::BTreeMap<String, u64> {
    match get_raw(base_url, "/api/providers/limits") {
        Ok(raw) => parse_provider_limits(&raw),
        Err(_) => std::collections::BTreeMap::new(),
    }
}

/// Parse the limit payload into `{ref -> context}` for entries carrying a valid
/// positive integer context. Missing/invalid values are omitted (never faked).
pub fn parse_provider_limits(raw: &str) -> std::collections::BTreeMap<String, u64> {
    let mut out = std::collections::BTreeMap::new();
    let v: serde_json::Value = match serde_json::from_str(raw) {
        Ok(v) => v,
        Err(_) => return out,
    };
    let data = v.get("data").unwrap_or(&v);
    if let Some(models) = data.get("models").and_then(|m| m.as_object()) {
        for (reference, entry) in models {
            if let Some(ctx) = entry
                .get("context")
                .and_then(|c| c.as_u64())
                .filter(|n| *n > 0)
            {
                out.insert(reference.clone(), ctx);
            }
        }
    }
    out
}

fn auto_only_levels() -> Vec<String> {
    vec!["auto".to_string()]
}

/// W4d: fetch the provider catalog and extract the legal reasoning levels for
/// `model_ref`. Any transport/parse failure degrades to `["auto"]` — the UI must
/// never fall back to a static level list when the catalog is unavailable.
pub fn fetch_provider_catalog_levels(
    base_url: &str,
    model_ref: &str,
    provider_hint: &str,
) -> Vec<String> {
    match get_raw(base_url, "/api/providers/catalog") {
        Ok(raw) => parse_provider_catalog_levels(&raw, model_ref, provider_hint)
            .unwrap_or_else(|_| auto_only_levels()),
        Err(_) => auto_only_levels(),
    }
}

/// Parse `model_capabilities[ref].levels` out of the bridge catalog payload
/// (`{"providers": {name: {"model_capabilities": {ref: {"levels": [...]}}}}}`).
/// The provider whose capabilities contain `model_ref` wins; an exact
/// `provider_hint` match is preferred. Levels are normalized and `auto` is
/// always kept. Missing/malformed structure is an error (caller → auto-only).
pub fn parse_provider_catalog_levels(
    raw: &str,
    model_ref: &str,
    provider_hint: &str,
) -> Result<Vec<String>, String> {
    let v: serde_json::Value =
        serde_json::from_str(raw).map_err(|e| format!("catalog parse: {e}"))?;
    let root = v.get("data").unwrap_or(&v);
    let providers = root
        .get("providers")
        .and_then(|p| p.as_object())
        .ok_or_else(|| "catalog: missing providers object".to_string())?;
    let model_ref = model_ref.trim();
    if model_ref.is_empty() {
        return Err("catalog: empty model ref".to_string());
    }

    let hint = provider_hint.trim();
    let has_ref = |entry: &serde_json::Value| {
        entry
            .get("model_capabilities")
            .and_then(|m| m.as_object())
            .map(|m| m.contains_key(model_ref))
            .unwrap_or(false)
    };
    let mut names: Vec<&String> = providers.keys().collect();
    names.sort();
    let entry = providers
        .get(hint)
        .filter(|e| has_ref(e))
        .or_else(|| names.iter().filter_map(|n| providers.get(*n)).find(|e| has_ref(e)))
        .ok_or_else(|| format!("catalog: no model_capabilities for {model_ref}"))?;

    let caps = entry
        .get("model_capabilities")
        .and_then(|m| m.get(model_ref))
        .and_then(|c| c.get("levels"))
        .and_then(|l| l.as_array())
        .ok_or_else(|| format!("catalog: no levels for {model_ref}"))?;

    let mut levels: Vec<String> = Vec::new();
    for item in caps {
        if let Some(s) = item.as_str() {
            let level = s.trim().to_ascii_lowercase();
            if !level.is_empty() && !levels.iter().any(|l| l == &level) {
                levels.push(level);
            }
        }
    }
    if !levels.iter().any(|l| l == "auto") {
        levels.insert(0, "auto".to_string());
    }
    Ok(levels)
}

/// Consume one SSE line into the partial-frame buffers. A blank line flushes a
/// complete `RawEvent`. Multi-line `data:` values are joined with '\n'.
fn parse_line(
    raw: &str,
    pending_event: &mut String,
    pending_data: &mut String,
    out: &mut Vec<RawEvent>,
) {
    let line = raw.trim_end_matches(['\r', '\n']);
    if line.is_empty() {
        if !pending_data.is_empty() || !pending_event.is_empty() {
            let data = std::mem::take(pending_data);
            let event = std::mem::take(pending_event);
            out.push(RawEvent { event, data });
        }
        return;
    }
    if line.starts_with(':') {
        return;
    }
    if let Some(rest) = line.strip_prefix("event:") {
        *pending_event = rest.trim().to_string();
    } else if let Some(rest) = line.strip_prefix("data:") {
        if !pending_data.is_empty() {
            pending_data.push('\n');
        }
        pending_data.push_str(rest.strip_prefix(' ').unwrap_or(rest));
    }
}

fn build_rest_agent() -> ureq::Agent {
    ureq::AgentBuilder::new()
        .timeout_connect(Duration::from_millis(1500))
        .timeout_read(Duration::from_secs(30))
        .build()
}

// ---- W7M-F: mode token + label helpers ------------------------------------

/// Candidate locations of the bridge mode-control token, in priority order.
/// The token is only ever *read* to attach the UI-channel header; it is never
/// logged or printed.
pub fn mode_token_candidates() -> Vec<std::path::PathBuf> {
    let mut out = Vec::new();
    if let Some(p) = std::env::var_os("EUREKA_MODE_TOKEN_PATH") {
        let p = std::path::PathBuf::from(p);
        if !p.as_os_str().is_empty() {
            out.push(p);
        }
    }
    if let Ok(cwd) = std::env::current_dir() {
        out.push(
            cwd.join("modules")
                .join("模块0_核适配层")
                .join("data")
                .join("logs")
                .join("bridge_mode_token"),
        );
    }
    if let Ok(exe) = std::env::current_exe() {
        // exe lives in `modules/模块16_TUI终端面/target/<profile>/`; three
        // parents up is `modules/`.
        if let Some(modules) = exe.parent().and_then(|p| p.parent()).and_then(|p| p.parent()) {
            out.push(
                modules
                    .join("模块0_核适配层")
                    .join("data")
                    .join("logs")
                    .join("bridge_mode_token"),
            );
        }
    }
    out
}

/// Resolve the mode token from an explicit path (tests) or the candidate list.
pub fn resolve_mode_token_from(explicit: Option<std::path::PathBuf>) -> Option<String> {
    if let Some(p) = explicit {
        return std::fs::read_to_string(p)
            .ok()
            .map(|s| s.trim().to_string())
            .filter(|s| !s.is_empty());
    }
    for p in mode_token_candidates() {
        if let Ok(s) = std::fs::read_to_string(&p) {
            let t = s.trim().to_string();
            if !t.is_empty() {
                return Some(t);
            }
        }
    }
    None
}

/// Resolve the mode token (never logs it).
pub fn resolve_mode_token() -> Option<String> {
    resolve_mode_token_from(None)
}

/// Map a wire tier id / preset name to the human label used in the status line.
pub fn humanize_mode(s: &str) -> String {
    match s.trim().to_ascii_lowercase().as_str() {
        "sage" | "贤者" | "贤者档" | "常规档" => "贤者".to_string(),
        "command" | "指挥" | "指挥档" | "指挥台" => "指挥".to_string(),
        "madness" | "疯狂" | "狂奔档" | "狂奔" => "疯狂".to_string(),
        _ => s.trim().to_string(),
    }
}

/// Parse a `GET/POST /api/governance/mode` response into a display label.
/// Tolerant: `data.display` > `data.mode` > `data.effective_tier` > `data.tier`.
pub fn parse_mode_label(raw: &str) -> Option<String> {
    let v: serde_json::Value = serde_json::from_str(raw).ok()?;
    let data = v.get("data").unwrap_or(&v);
    for key in ["display", "mode", "effective_tier", "tier"] {
        if let Some(s) = data.get(key).and_then(|x| x.as_str()) {
            let s = s.trim();
            if !s.is_empty() {
                return Some(humanize_mode(s));
            }
        }
    }
    None
}


#[cfg(test)]
impl BridgeClient {
    pub fn enqueue_for_test(&mut self, ev: RawEvent) {
        self.test_queue.push(ev);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sse_reads_frames_after_delayed_response_header() {
        // 2026-12-29: the bridge /api/event has a readiness barrier before the
        // 200 header (~0.44s locally, documented up to ~2s). The header read
        // shares SSE_READ_TIMEOUT_MS; a delayed header must NOT make the reader
        // give up as long as the delay stays under SSE_READ_TIMEOUT_MS.
        use std::io::Write;
        use std::net::TcpListener;
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let addr = listener.local_addr().unwrap();
        let header_delay_ms = 600u64;
        assert!(
            header_delay_ms < SSE_READ_TIMEOUT_MS,
            "test bound must stay under the read timeout"
        );
        let server = std::thread::spawn(move || {
            let (mut stream, _) = listener.accept().unwrap();
            let mut buf = [0u8; 2048];
            let _ = stream.read(&mut buf).unwrap_or(0);
            std::thread::sleep(Duration::from_millis(header_delay_ms));
            let _ = stream.write_all(
                b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nConnection: close\r\n\r\n",
            );
            let _ = stream.write_all(b"data: {\"type\":\"ping\"}\n\n");
            let _ = stream.flush();
            std::thread::sleep(Duration::from_millis(300));
        });
        let mut client = BridgeClient::new(&format!("http://{}", addr));
        let mut got: Vec<RawEvent> = Vec::new();
        let deadline = std::time::Instant::now() + Duration::from_millis(2500);
        while std::time::Instant::now() < deadline && got.is_empty() {
            got = client.poll_events();
            if got.is_empty() {
                std::thread::sleep(Duration::from_millis(20));
            }
        }
        server.join().unwrap();
        assert!(
            got.iter().any(|e| e.data.contains("ping")),
            "delayed-header SSE frame must arrive, got={got:?} err={:?}",
            client.last_error()
        );
    }

    #[test]
    fn new_sets_base_url_and_disconnected() {
        let c = BridgeClient::new("http://127.0.0.1:8770/");
        assert_eq!(c.base_url, "http://127.0.0.1:8770/");
        assert!(!c.connected);
    }

    #[test]
    fn url_join_avoids_double_slash() {
        let c = BridgeClient::new("http://127.0.0.1:8770/");
        assert_eq!(c.url("/healthz"), "http://127.0.0.1:8770/healthz");
        let c2 = BridgeClient::new("http://127.0.0.1:8770");
        assert_eq!(c2.url("session"), "http://127.0.0.1:8770/session");
    }

    #[test]
    fn consume_line_assembles_sse_frame() {
        let mut pe = String::new();
        let mut pd = String::new();
        let mut out = Vec::new();
        parse_line("event: part.text.delta\n", &mut pe, &mut pd, &mut out);
        parse_line("data: {\"text\":\"hi\"}\n", &mut pe, &mut pd, &mut out);
        assert!(out.is_empty(), "frame must not flush before blank line");
        parse_line("\n", &mut pe, &mut pd, &mut out);
        assert_eq!(out.len(), 1);
        assert_eq!(out[0].event, "part.text.delta");
        assert_eq!(out[0].data, "{\"text\":\"hi\"}");
    }

    #[test]
    fn consume_line_ignores_heartbeat_and_joins_multiline_data() {
        let mut pe = String::new();
        let mut pd = String::new();
        let mut out = Vec::new();
        parse_line(": hb\n", &mut pe, &mut pd, &mut out);
        parse_line("data: line1\n", &mut pe, &mut pd, &mut out);
        parse_line("data: line2\n", &mut pe, &mut pd, &mut out);
        parse_line("\n", &mut pe, &mut pd, &mut out);
        assert_eq!(out.len(), 1);
        assert_eq!(out[0].data, "line1\nline2");
    }

    #[test]
    fn parse_session_id_handles_both_shapes() {
        assert_eq!(
            parse_session_id(r#"{"data":{"id":"ses_a"}}"#),
            Some("ses_a".to_string())
        );
        assert_eq!(parse_session_id(r#"{"id":"ses_b"}"#), Some("ses_b".to_string()));
        assert_eq!(parse_session_id("not json"), None);
        assert_eq!(parse_session_id(r#"{"data":{}}"#), None);
    }

    #[test]
    fn create_session_body_model_is_ref_object_red_first() {
        let body = create_session_body(DEFAULT_MODEL, DEFAULT_PROVIDER, None);
        let v: serde_json::Value = serde_json::from_str(&body).expect("body is json");
        if std::env::var("F42_MODEL_RED").is_ok() {
            // Old defect: `model` was a bare string (U0 drops it -> kernel 400
            // field=model). The counterfactual asserts that defect is present.
            assert!(
                v["model"].is_string(),
                "RED: model must be a bare string (counterfactual)"
            );
            return;
        }
        assert_eq!(v["agent"], "eureka");
        // `model` is a Model.Ref object `{id, providerID}`.
        assert!(v["model"].is_object(), "model must be an object: {v}");
        assert_eq!(v["model"]["id"], "deepseek-flash");
        assert_eq!(v["model"]["id"], DEFAULT_MODEL);
        assert_eq!(v["model"]["providerID"], "deepseek");
        assert_eq!(v["model"]["providerID"], DEFAULT_PROVIDER);
        // Non-dict shapes must never be produced.
        assert!(!v["model"].is_string());
        assert!(!v["model"].is_array());
        assert!(!v["model"].is_null());
        // No key/secret material belongs in the create body.
        let low = body.to_ascii_lowercase();
        assert!(!low.contains("key") && !low.contains("token") && !low.contains("secret"));
    }

    #[test]
    fn create_session_body_respects_explicit_model_and_provider() {
        let body = create_session_body("deepseek-pro", "openrouter", None);
        let v: serde_json::Value = serde_json::from_str(&body).expect("body is json");
        assert_eq!(v["model"]["id"], "deepseek-pro");
        assert_eq!(v["model"]["providerID"], "openrouter");
        assert!(v["model"].is_object());
    }

    #[test]
    fn create_session_body_v2_carries_agent_and_model_ref() {
        let body = create_session_body_v2_with("deepseek-flash", "deepseek", "my-agent", None);
        let v: serde_json::Value = serde_json::from_str(&body).expect("v2 body is json");
        assert_eq!(v["agent"], "my-agent");
        assert_eq!(v["model"]["id"], "deepseek-flash");
        assert_eq!(v["model"]["providerID"], "deepseek");
        assert!(v["model"].is_object(), "model must stay a Model.Ref object");
        // No secret material may ride along.
        let low = body.to_ascii_lowercase();
        assert!(!low.contains("key") && !low.contains("token") && !low.contains("secret"));
    }

    #[test]
    fn bind_agent_validates_empty_arguments_before_network() {
        let c = BridgeClient::new("http://127.0.0.1:1");
        match c.bind_agent("", "a") {
            Err(BindAgentError::BadRequest(m)) => assert!(m.contains("empty session id"), "{m}"),
            other => panic!("expected BadRequest, got {other:?}"),
        }
        match c.bind_agent("ses_x", "   ") {
            Err(BindAgentError::BadRequest(m)) => assert!(m.contains("empty agent"), "{m}"),
            other => panic!("expected BadRequest, got {other:?}"),
        }
    }

    #[test]
    fn bind_agent_body_and_path_pin_the_contract() {
        let body = bind_agent_body("my-agent");
        let v: serde_json::Value = serde_json::from_str(&body).expect("bind body is json");
        assert_eq!(v["agent"], "my-agent");
        assert_eq!(bind_agent_path("ses_1"), "/api/session/ses_1/agent");
        // `/agent off` reuses the same endpoint with the eureka sentinel.
        let off: serde_json::Value =
            serde_json::from_str(&bind_agent_body("eureka")).expect("off body is json");
        assert_eq!(off["agent"], "eureka");
    }

    #[test]
    fn classify_bind_error_maps_status_codes() {
        assert!(matches!(
            classify_bind_error(PostError::Status(409, "busy".into())),
            BindAgentError::Busy(_)
        ));
        assert!(matches!(
            classify_bind_error(PostError::Status(404, "x".into())),
            BindAgentError::NotFound(_)
        ));
        assert!(matches!(
            classify_bind_error(PostError::Status(400, "x".into())),
            BindAgentError::Invalid(_)
        ));
        assert!(matches!(
            classify_bind_error(PostError::Status(403, "x".into())),
            BindAgentError::Invalid(_)
        ));
        assert!(matches!(
            classify_bind_error(PostError::Status(503, "x".into())),
            BindAgentError::Unavailable(503, _)
        ));
        assert!(matches!(
            classify_bind_error(PostError::Transport("t/o".into())),
            BindAgentError::Transport(_)
        ));
    }

    #[test]
    fn parse_agent_list_reads_metadata_and_errors() {
        let raw = r#"{
            "agents": [
                {"id":"a1","description":"d1","mode":"all","model":"m1","variant":"v1"},
                {"id":"a2","description":"d2","mode":"primary","model":{"id":"m2","variant":"v2"}}
            ],
            "errors": [{"id":"bad","code":"agent_invalid","message":"boom","field":"mode"}]
        }"#;
        let list = parse_agent_list(raw).expect("valid json");
        assert_eq!(list.agents.len(), 2);
        assert_eq!(list.agents[0].id, "a1");
        assert_eq!(list.agents[0].name, "a1", "name defaults to id (V7)");
        assert_eq!(list.agents[0].model.as_deref(), Some("m1"));
        assert_eq!(list.agents[0].variant.as_deref(), Some("v1"));
        // Model.Ref object + nested variant hoisted.
        assert_eq!(list.agents[1].model.as_deref(), Some("m2"));
        assert_eq!(list.agents[1].variant.as_deref(), Some("v2"));
        assert_eq!(list.errors.len(), 1);
        assert!(list.errors[0].contains("boom"), "{:?}", list.errors);
        assert!(list.errors[0].contains("agent_invalid"));
    }

    #[test]
    fn parse_agent_list_tolerates_data_envelope_and_bare_array() {
        let list = parse_agent_list(r#"{"data":{"agents":[{"id":"x"}],"errors":[]}}"#)
            .expect("data envelope");
        assert_eq!(list.agents.len(), 1);
        assert_eq!(list.agents[0].id, "x");
        assert_eq!(list.agents[0].name, "x");

        let bare = parse_agent_list(r#"[{"id":"y"},{"name":"no-id"}]"#).expect("bare array");
        assert_eq!(bare.agents.len(), 1, "items without an id are dropped");
        assert_eq!(bare.agents[0].id, "y");

        let empty = parse_agent_list(r#"{"agents":[],"errors":[]}"#).expect("empty ok");
        assert!(empty.agents.is_empty() && empty.errors.is_empty());
        assert!(parse_agent_list("not json").is_err());
    }

    #[test]
    fn prompt_body_carries_agent_when_present() {
        let v: serde_json::Value =
            serde_json::from_str(&prompt_body("hi", Some("my-agent"), None, None)).expect("json");
        assert_eq!(v["prompt"]["text"], "hi");
        assert_eq!(v["agent"], "my-agent");

        let none: serde_json::Value = serde_json::from_str(&prompt_body("hi", None, None, None)).expect("json");
        assert!(none.get("agent").is_none(), "absent agent must be omitted");

        let blank: serde_json::Value =
            serde_json::from_str(&prompt_body("hi", Some("   "), None, None)).expect("json");
        assert!(blank.get("agent").is_none(), "blank agent must be omitted");
    }

    #[test]
    fn prompt_body_carries_variant_red_first() {
        let v: serde_json::Value =
            serde_json::from_str(&prompt_body("hi", None, None, Some("high"))).expect("json");
        if std::env::var("W4B_VARIANT_RED").is_ok() {
            assert!(
                v.get("variant").is_none(),
                "RED: prompt must omit variant (counterfactual from W4a)"
            );
            return;
        }
        assert_eq!(v["variant"], "high");
        // Explicit `auto` is carried as the literal string (short-circuit).
        let auto: serde_json::Value =
            serde_json::from_str(&prompt_body("hi", None, None, Some("auto"))).expect("json");
        assert_eq!(auto["variant"], "auto");
        // Absent / blank variant is omitted (legacy body preserved).
        for body in [
            prompt_body("hi", None, None, None),
            prompt_body("hi", None, None, Some("   ")),
        ] {
            let v: serde_json::Value = serde_json::from_str(&body).expect("json");
            assert!(v.get("variant").is_none(), "blank variant must be omitted: {v}");
        }
    }

    #[test]
    fn prompt_body_carries_model_ref_red_first() {
        let body = prompt_body("hi", None, Some(("deepseek-pro", "openrouter")), None);
        let v: serde_json::Value = serde_json::from_str(&body).expect("json");
        if std::env::var("TUI_PROMPT_MODEL_RED").is_ok() {
            assert!(
                v.get("model").is_none(),
                "RED: prompt must omit model (counterfactual for the old defect)"
            );
            return;
        }
        assert_eq!(v["model"]["id"], "deepseek-pro");
        assert_eq!(v["model"]["providerID"], "openrouter");
        assert!(!v["model"].is_string(), "model must never be a bare string");
    }

    #[test]
    fn prompt_body_omits_model_when_absent_or_blank() {
        for body in [
            prompt_body("hi", None, None, None),
            prompt_body("hi", Some("my-agent"), None, None),
            prompt_body("hi", None, Some(("", "deepseek")), None),
            prompt_body("hi", None, Some(("   ", "   ")), None),
        ] {
            let v: serde_json::Value = serde_json::from_str(&body).expect("json");
            assert!(v.get("model").is_none(), "blank model id must be omitted: {v}");
        }
        let v: serde_json::Value = serde_json::from_str(&prompt_body(
            "hi",
            Some("my-agent"),
            Some(("m", "deepseek")),
            None,
        ))
        .expect("json");
        assert_eq!(v["agent"], "my-agent");
        assert_eq!(v["model"]["id"], "m");
    }

    #[test]
    fn parse_provider_catalog_levels_contract() {
        let raw = r#"{"providers":{"deepseek":{"model_capabilities":{"deepseek-flash":{"supported":true,"levels":["auto","off","high","xhigh"]}}}}}"#;
        assert_eq!(
            parse_provider_catalog_levels(raw, "deepseek-flash", "deepseek").unwrap(),
            vec!["auto", "off", "high", "xhigh"]
        );
        // Provider hint miss still finds the model by scanning providers.
        assert_eq!(
            parse_provider_catalog_levels(raw, "deepseek-flash", "other").unwrap(),
            vec!["auto", "off", "high", "xhigh"]
        );
        // Empty levels degrade to auto-only (reachable catalog, no thinking).
        let empty = r#"{"providers":{"p":{"model_capabilities":{"m":{"levels":[]}}}}}"#;
        assert_eq!(
            parse_provider_catalog_levels(empty, "m", "p").unwrap(),
            vec!["auto"]
        );
        // Bad shape / unknown ref is an error (caller falls back to auto-only).
        assert!(parse_provider_catalog_levels("not json", "m", "p").is_err());
        assert!(parse_provider_catalog_levels(raw, "nope", "deepseek").is_err());
    }

    #[test]
    fn parse_provider_limits_keeps_positive_contexts_only() {
        let raw = r#"{"models":{"a":{"context":128000},"b":{"context":null},"c":{"context":0}}}"#;
        let map = parse_provider_limits(raw);
        assert_eq!(map.get("a"), Some(&128000));
        assert!(!map.contains_key("b") && !map.contains_key("c"));
        assert!(parse_provider_limits("not json").is_empty());
    }

    #[test]
    fn fork_contract_and_child_parse() {
        assert_eq!(fork_path("ses_x"), "/api/session/ses_x/fork");
        // Explicit id = exclusive fork; None/blank = full fork with empty body.
        let body: serde_json::Value =
            serde_json::from_str(&fork_body(Some("msg_1"))).expect("json");
        assert_eq!(body["messageID"], "msg_1");
        let full: serde_json::Value = serde_json::from_str(&fork_body(None)).expect("json");
        assert!(
            full.get("messageID").is_none(),
            "a full fork must not carry messageID: {full}"
        );
        let blank: serde_json::Value =
            serde_json::from_str(&fork_body(Some("   "))).expect("json");
        assert!(
            blank.get("messageID").is_none(),
            "a blank id is treated as a full fork: {blank}"
        );
        assert_eq!(
            parse_fork_child_id(r#"{"data":{"id":"ses_child"}}"#).unwrap(),
            "ses_child"
        );
        assert!(parse_fork_child_id(r#"{"data":{"id":""}}"#).is_err());
        assert!(parse_fork_child_id("not json").is_err());
    }

    #[test]
    fn last_assistant_prompt_tokens_takes_newest_usage_bearing() {
        let mk = |role: &str, tokens: Option<u64>| HistoryPart {
            role: role.to_string(),
            prompt_input_tokens: tokens,
            ..HistoryPart::default()
        };
        assert_eq!(
            last_assistant_prompt_tokens(&[
                mk("user", Some(11)),
                mk("assistant", Some(22)),
                mk("assistant", Some(33)),
            ]),
            Some(33)
        );
        assert_eq!(last_assistant_prompt_tokens(&[mk("user", Some(11))]), None);
    }

    #[test]
    fn history_native_carries_prompt_tokens_from_usage() {
        let raw = r#"{"data":{"session_id":"s","next_cursor":null,"messages":[{"id":"m1","role":"assistant","usage":{"prompt_tokens":4321},"parts":[{"type":"text","id":"p1","data":{"text":"ok"}}]}]}}"#;
        let page = parse_history_page(raw, "s").expect("page");
        assert_eq!(page.parts.len(), 1);
        assert_eq!(page.parts[0].prompt_input_tokens, Some(4321));
        assert_eq!(last_assistant_prompt_tokens(&page.parts), Some(4321));
    }

    #[test]
    fn fork_session_validates_session_id_but_not_blank_message_id() {
        let c = BridgeClient::new("http://127.0.0.1:1");
        // A blank session id is still rejected before any network attempt.
        assert!(c.fork_session("", None).unwrap_err().contains("session id"));
        assert!(c.fork_session("  ", None).unwrap_err().contains("session id"));
        // None / a blank message id are full forks: they pass validation and
        // reach the (closed) port, failing only at the transport layer.
        for mid in [None, Some("   "), Some("msg_1")] {
            let err = c.fork_session("ses_x", mid).unwrap_err();
            assert!(
                !err.contains("message id"),
                "a non-empty session id must never fail as 'message id' (mid={mid:?}, got: {err})"
            );
        }
    }

    #[test]
    fn summarize_contract_path_and_empty_sid_guard() {
        assert_eq!(summarize_path("ses_x"), "/api/session/ses_x/summarize");
        assert_eq!(summarize_body(), r#"{"initiator":"human"}"#);
        let c = BridgeClient::new("http://127.0.0.1:1");
        // Empty / whitespace id is rejected before any network attempt.
        assert!(c
            .summarize_session("")
            .unwrap_err()
            .contains("session id 不能为空"));
        assert!(c
            .summarize_session("   ")
            .unwrap_err()
            .contains("session id 不能为空"));
        assert!(c
            .summarize_manual("")
            .unwrap_err()
            .contains("session id 不能为空"));
    }

    #[test]
    fn compaction_paths_and_empty_guards() {
        assert_eq!(compaction_path("ses_x"), "/api/session/ses_x/compaction");
        assert_eq!(
            compaction_cancel_path("ses_x"),
            "/api/session/ses_x/compaction/cancel"
        );
        let c = BridgeClient::new("http://127.0.0.1:1");
        assert!(c.get_compaction("").unwrap_err().contains("session id"));
        assert!(c
            .cancel_compaction("ses_x", "  ")
            .unwrap_err()
            .contains("operation_id"));
        assert!(c
            .cancel_compaction("", "op_1")
            .unwrap_err()
            .contains("session id"));
    }

    #[test]
    fn parse_compaction_status_full_snapshot() {
        let raw = r#"{"ok":true,"operation":{"operation_id":"op1","state":"compacting","phase":"summarize","upto_seq":5,"can_cancel":true},"can_compact":false,"block_reason":"busy","has_applied_compaction":true,"has_new_content":true}"#;
        let status = parse_compaction_status(raw);
        assert!(status.ok);
        assert!(!status.can_compact);
        assert!(status.has_applied_compaction);
        assert!(status.has_new_content);
        assert_eq!(status.block_reason.as_deref(), Some("busy"));
        let op = status.operation.expect("operation");
        assert_eq!(op.operation_id, "op1");
        assert_eq!(op.state, "compacting");
        assert_eq!(op.phase.as_deref(), Some("summarize"));
        assert_eq!(op.upto_seq, Some(5));
        assert!(op.can_cancel);
    }

    #[test]
    fn parse_compaction_null_operation_is_none() {
        let raw = r#"{"ok":true,"operation":null,"can_compact":false,"block_reason":"only_summary"}"#;
        let status = parse_compaction_status(raw);
        assert!(status.operation.is_none());
        assert_eq!(status.block_reason.as_deref(), Some("only_summary"));
        // A `{data:...}` envelope is unwrapped too.
        let wrapped = r#"{"data":{"ok":true,"operation":{"operation_id":"op2","state":"succeeded","upto_seq":9,"summary":"s"}}}"#;
        let status = parse_compaction_status(wrapped);
        let op = status.operation.expect("operation");
        assert_eq!(op.state, "succeeded");
        assert_eq!(op.upto_seq, Some(9));
        assert_eq!(op.summary.as_deref(), Some("s"));
    }

    #[test]
    fn legacy_assistant_usage_tokens_input_captured() {
        let raw = r#"{"data":[{"id":"m1","type":"assistant","usage":{"prompt_tokens":900},"content":[{"type":"text","text":"ok"}]}]}"#;
        let page = parse_history_page(raw, "s").expect("legacy page");
        assert_eq!(page.parts.len(), 1);
        assert_eq!(page.parts[0].prompt_input_tokens, Some(900));
        assert_eq!(last_assistant_prompt_tokens(&page.parts), Some(900));
    }

    #[test]
    fn missing_usage_is_none_not_fabricated() {
        let raw = r#"{"data":{"messages":[{"id":"m1","role":"assistant","parts":[{"type":"text","id":"p1","data":{"text":"ok"}}]}]}}"#;
        let page = parse_history_page(raw, "s").expect("page");
        assert_eq!(page.parts[0].prompt_input_tokens, None);
        assert_eq!(last_assistant_prompt_tokens(&page.parts), None);
        // Zero / invalid usage is not a numerator either.
        let zero = r#"{"data":{"messages":[{"id":"m2","role":"assistant","usage":{"prompt_tokens":0},"parts":[{"type":"text","id":"p2","data":{"text":"x"}}]}]}}"#;
        let page = parse_history_page(zero, "s").expect("page");
        assert_eq!(page.parts[0].prompt_input_tokens, None);
    }

    #[test]
    fn agent_info_default_shape() {
        let a = AgentInfo::default();
        assert!(a.id.is_empty() && a.name.is_empty());
        assert!(a.model.is_none() && a.variant.is_none());
    }

    #[test]
    fn create_session_model_resolution_defaults_and_override_red_first() {
        // Default (unset / blank) and trimmed override.
        assert_eq!(resolve_model(None), DEFAULT_MODEL);
        assert_eq!(resolve_model(Some("")), DEFAULT_MODEL);
        assert_eq!(resolve_model(Some("   ")), DEFAULT_MODEL);
        assert_eq!(resolve_model(Some("  deepseek-pro  ")), "deepseek-pro");
        if std::env::var("F42_MODEL_RED").is_ok() {
            assert_eq!(
                resolve_model(Some("deepseek-pro")),
                DEFAULT_MODEL,
                "RED: env override must be ignored (counterfactual)"
            );
            return;
        }
        assert_eq!(DEFAULT_MODEL, "deepseek-flash");
        assert_eq!(DEFAULT_PROVIDER, "deepseek");
        // Static catalogue consistency: the create default equals STATIC_MODELS[0].
        assert_eq!(DEFAULT_MODEL, crate::ui::modal::STATIC_MODELS[0]);
    }

    #[test]
    fn create_session_provider_resolution_defaults_and_override() {
        assert_eq!(resolve_provider(None), DEFAULT_PROVIDER);
        assert_eq!(resolve_provider(Some("")), DEFAULT_PROVIDER);
        assert_eq!(resolve_provider(Some("   ")), DEFAULT_PROVIDER);
        assert_eq!(resolve_provider(Some("  openrouter  ")), "openrouter");
        assert_eq!(DEFAULT_PROVIDER, "deepseek");
    }

    #[test]
    fn default_model_reads_eureka_tui_model_env() {
        // Exercises the real env read path used by `create_session`. No other
        // test reads this variable, so a single set/restore is race-free here.
        let prev = std::env::var(MODEL_ENV).ok();
        std::env::set_var(MODEL_ENV, "  env-model-x  ");
        let resolved = default_model();
        match prev {
            Some(p) => std::env::set_var(MODEL_ENV, p),
            None => std::env::remove_var(MODEL_ENV),
        }
        assert_eq!(resolved, "env-model-x");
    }

    #[test]
    fn default_provider_reads_eureka_tui_provider_env() {
        let prev = std::env::var(PROVIDER_ENV).ok();
        std::env::set_var(PROVIDER_ENV, "  env-provider-x  ");
        let resolved = default_provider();
        match prev {
            Some(p) => std::env::set_var(PROVIDER_ENV, p),
            None => std::env::remove_var(PROVIDER_ENV),
        }
        assert_eq!(resolved, "env-provider-x");
    }

    #[test]
    fn create_session_bodies_carry_location_when_workspace_known() {
        let v1: serde_json::Value = serde_json::from_str(&create_session_body(
            DEFAULT_MODEL,
            DEFAULT_PROVIDER,
            Some(" D:\\proj "),
        ))
        .unwrap();
        assert_eq!(v1["location"]["directory"], "D:\\proj");

        let v2: serde_json::Value =
            serde_json::from_str(&create_session_body_v2_with(
                "deepseek-flash",
                "deepseek",
                "my-agent",
                Some("D:/proj"),
            ))
            .unwrap();
        assert_eq!(v2["location"]["directory"], "D:/proj");

        let no_ws: serde_json::Value =
            serde_json::from_str(&create_session_body(DEFAULT_MODEL, DEFAULT_PROVIDER, None))
                .unwrap();
        assert!(no_ws.get("location").is_none(), "no workspace -> no location");
        let blank: serde_json::Value =
            serde_json::from_str(&create_session_body(DEFAULT_MODEL, DEFAULT_PROVIDER, Some("  ")))
                .unwrap();
        assert!(blank.get("location").is_none(), "blank workspace -> no location");
    }

    #[test]
    fn session_list_path_appends_encoded_workspace_only_when_provided() {
        assert_eq!(session_list_path("/api/session", None), "/api/session");
        assert_eq!(session_list_path("/api/session", Some("   ")), "/api/session");
        assert_eq!(
            session_list_path("/api/session", Some("D:\\proj 1")),
            "/api/session?workspace_root=D%3A%5Cproj%201"
        );
        assert_eq!(
            session_list_path("/session", Some("D:/proj")),
            "/session?workspace_root=D%3A%2Fproj"
        );
    }

    #[test]
    fn parse_sessions_reads_workspace_root_from_row_info_and_metadata() {
        let body = r#"{"data":{"sessions":[
            {"id":"s1","workspace_root":"D:/row"},
            {"id":"s2","info":{"id":"s2","workspace_root":"D:/info"}},
            {"id":"s3","metadata":{"workspace_root":"D:/meta"}},
            {"id":"s4","info":{"id":"s4","metadata":{"workspace_root":"D:/info-meta"}}}
        ]}}"#;
        let rows = parse_sessions(body).unwrap();
        assert_eq!(rows[0].workspace_root.as_deref(), Some("D:/row"));
        assert_eq!(rows[1].workspace_root.as_deref(), Some("D:/info"));
        assert_eq!(rows[2].workspace_root.as_deref(), Some("D:/meta"));
        assert_eq!(rows[3].workspace_root.as_deref(), Some("D:/info-meta"));
        // A row without workspace metadata stays None (never fabricated).
        let none = parse_sessions(r#"[{"id":"s5"}]"#).unwrap();
        assert!(none[0].workspace_root.is_none());
    }

    #[test]
    fn parse_sessions_handles_wrapped_and_bare_shapes() {
        let wrapped = r#"{"data":[{"id":"s1","title":"T1"},{"info":{"id":"s2","parentID":"s1"}}]}"#;
        let rows = parse_sessions(wrapped).unwrap();
        assert_eq!(rows.len(), 2);
        assert_eq!(rows[0].id, "s1");
        assert_eq!(rows[0].title, "T1");
        assert_eq!(rows[1].id, "s2");
        assert_eq!(rows[1].parent.as_deref(), Some("s1"));

        let bare = r#"[{"id":"s3"}]"#;
        assert_eq!(parse_sessions(bare).unwrap()[0].id, "s3");
    }

    #[test]
    fn parse_sessions_data_sessions_with_timestamps_red_first() {
        let body = r#"{"data":{"sessions":[
            {"session_id":"ses_a","title":"A","parentID":"ses_p","created_at_ms":111,"updated_at_ms":222}
        ],"next_cursor":null}}"#;
        let rows = parse_sessions(body).unwrap();
        if std::env::var("F42_LISTPARSE_RED").is_ok() {
            assert!(
                rows.is_empty(),
                "RED: data.sessions shape must not parse (counterfactual)"
            );
            return;
        }
        assert_eq!(rows.len(), 1);
        assert_eq!(rows[0].id, "ses_a");
        assert_eq!(rows[0].title, "A");
        assert_eq!(rows[0].parent.as_deref(), Some("ses_p"));
        assert_eq!(rows[0].created_at.as_deref(), Some("111"));
        assert_eq!(rows[0].updated_at.as_deref(), Some("222"));
    }

    #[test]
    fn list_error_is_classified_red_first() {
        let nf = classify_list_error(GetError::Status(404, "x".into()));
        let un = classify_list_error(GetError::Status(503, "down".into()));
        let un2 = classify_list_error(GetError::Status(504, "gw".into()));
        let to = classify_list_error(GetError::Transport("connection timed out".into()));
        if std::env::var("F42_LISTPARSE_RED").is_ok() {
            assert!(
                matches!(nf, ListSessionsError::Unavailable(_, _)),
                "RED: 404 must be misclassified as unavailable (counterfactual)"
            );
            return;
        }
        assert!(matches!(nf, ListSessionsError::NotFound(404, _)));
        assert!(matches!(un, ListSessionsError::Unavailable(503, _)));
        assert!(matches!(un2, ListSessionsError::Unavailable(504, _)));
        assert!(matches!(to, ListSessionsError::Timeout(_)));
        let tr = classify_list_error(GetError::Transport("connection refused".into()));
        assert!(matches!(tr, ListSessionsError::Transport(_)));
    }

    #[test]
    fn submission_reply_shape_red_first() {
        let allow = submission_reply_body("allow", Some("ok"), Some("qid"));
        let deny = submission_reply_body("deny", None, None);
        if std::env::var("F42_SUBREPLY_RED").is_ok() {
            assert_eq!(
                allow["decision"], "maybe",
                "RED: decision field must be unset (counterfactual)"
            );
            return;
        }
        assert_eq!(allow["decision"], "allow");
        assert_eq!(allow["rationale"], "ok");
        assert_eq!(allow["question_id"], "qid");
        assert_eq!(deny["decision"], "deny");
        assert!(deny.get("rationale").is_none());
        assert!(
            submission_reply_path("sub_1").ends_with("/api/governance/submission/sub_1/reply"),
            "unexpected path: {}",
            submission_reply_path("sub_1")
        );
    }

    #[test]
    fn reply_submission_rejects_bad_input_before_network() {
        let c = BridgeClient::new("http://127.0.0.1:9");
        // Empty submission id must be refused locally (no network attempt).
        let empty = c.reply_submission("", "allow", None, None).unwrap_err();
        // A decision outside allow|deny must be refused locally too.
        let bad = c.reply_submission("sub_1", "maybe", None, None).unwrap_err();
        if std::env::var("F42_SUBREPLY_RED").is_ok() {
            assert!(
                empty.contains("unreachable"),
                "RED armed: local validation must be skipped (counterfactual fails)"
            );
            return;
        }
        assert!(empty.contains("empty submission id"), "got: {empty}");
        assert!(bad.contains("invalid submission decision"), "got: {bad}");
    }

    #[test]
    fn disconnect_stream_clears_queued_frames_and_connected() {
        let mut c = BridgeClient::new("http://127.0.0.1:1");
        c.enqueue_for_test(RawEvent {
            event: "delta".into(),
            data: "{\"text\":\"x\"}".into(),
        });
        c.connected = true;
        c.disconnect_stream();
        assert!(!c.connected, "disconnect_stream must clear connected");
        assert!(
            c.poll_events().is_empty(),
            "disconnect_stream must drop queued old-endpoint frames"
        );
    }

    // ---- 7B-1 history parse / classification (red-first hooks) -------------

    fn hist_red() -> bool {
        std::env::var("F42_HIST_RED").map(|v| v == "1").unwrap_or(false)
    }

    // The legacy projection is `{"data":[{id,type,content,time,...}]}` sorted
    // newest-first (see u0_kernel_adapter::fetch_session_messages).
    const LEGACY_BODY: &str = r#"{"data":[
        {"id":"m2","type":"assistant","time":{"created":200},"content":[
            {"type":"reasoning","text":"think","id":"p2"},
            {"type":"text","text":"answer","id":"p3"},
            {"type":"tool","tool":"bash","state":{"status":"completed","output":"ok"},"id":"p4"}
        ]},
        {"id":"m1","type":"user","time":{"created":100},"content":[{"type":"text","text":"hi"}]}
    ]}"#;

    #[test]
    fn history_legacy_parse_is_chronological_and_typed() {
        let page = parse_history_page(LEGACY_BODY, "ses_x").expect("legacy parse");
        let expected = if hist_red() { 99 } else { 4 };
        assert_eq!(page.parts.len(), expected, "RED arms a wrong part count");
        if hist_red() {
            return;
        }
        // Reversed from newest-first → user turn first.
        assert_eq!(page.parts[0].role, "user");
        assert_eq!(page.parts[0].text, "hi");
        // K2: id-less fallback keys carry the message scope (no cross-message
        // collision when two legacy messages both lack explicit part ids).
        assert_eq!(page.parts[0].part_id, "m1:c0");
        assert_eq!(page.parts[1].kind, "reasoning");
        assert_eq!(page.parts[1].text, "think");
        assert_eq!(page.parts[2].kind, "text");
        assert_eq!(page.parts[2].text, "answer");
        assert_eq!(page.parts[3].kind, "tool");
        assert_eq!(page.parts[3].tool_name.as_deref(), Some("bash"));
        assert_eq!(page.parts[3].tool_state.as_deref(), Some("completed"));
        assert_eq!(page.parts[3].text, "ok");
        assert!(page.next_cursor.is_none());
    }

    // The native shape is `{"data":{session_id,messages,next_cursor}}` with
    // per-message raw parts + tool_call/tool_result to merge.
    const NATIVE_BODY: &str = r#"{"data":{"session_id":"ses_x","next_cursor":42,"messages":[
        {"message_id":"m1","role":"user","created_at_ms":100,"parts":[
            {"part_id":"p1","type":"text","seq":1,"data":{"text":"hi"}}
        ]},
        {"message_id":"m2","role":"assistant","created_at_ms":200,"parts":[
            {"part_id":"p2","type":"reasoning","seq":2,"data":{"text":"think"}},
            {"part_id":"p3","type":"text","seq":3,"data":{"text":"answer"}},
            {"part_id":"p4","type":"tool_call","seq":4,"data":{"name":"bash","tool_call_id":"c1"}},
            {"part_id":"p5","type":"tool_result","seq":5,"data":{"tool_call_id":"c1","ok":true,"content":"ok"}}
        ]}
    ]}}"#;

    #[test]
    fn history_native_parse_merges_tool_and_keeps_cursor() {
        let page = parse_history_page(NATIVE_BODY, "ses_fallback").expect("native parse");
        let expected_len = if hist_red() { 99 } else { 4 };
        assert_eq!(page.parts.len(), expected_len, "tool_result must merge, not add");
        if hist_red() {
            return;
        }
        assert_eq!(page.session_id, "ses_x");
        assert_eq!(page.next_cursor.as_deref(), Some("42"));
        assert_eq!(page.parts[0].role, "user");
        assert_eq!(page.parts[0].part_id, "p1");
        assert_eq!(page.parts[2].kind, "text");
        assert_eq!(page.parts[2].text, "answer");
        // tool_call merged with result → one tool part, completed, output=ok.
        let tool = page.parts.iter().find(|p| p.kind == "tool").expect("tool part");
        assert_eq!(tool.part_id, "p4");
        assert_eq!(tool.call_id.as_deref(), Some("c1"), "tool call id is carried for alias dedupe");
        assert_eq!(tool.tool_name.as_deref(), Some("bash"));
        assert_eq!(tool.tool_state.as_deref(), Some("completed"));
        assert_eq!(tool.text, "ok");
    }

    #[test]
    fn history_error_is_classified() {
        let not_found = classify_get(GetError::Status(404, "no ses".into()));
        let unavailable = classify_get(GetError::Status(503, "down".into()));
        let timeout = classify_get(GetError::Transport("connection timed out".into()));
        let transport = classify_get(GetError::Transport("connection refused".into()));
        if hist_red() {
            assert!(
                matches!(transport, HistoryError::Timeout(_)),
                "RED: a non-timeout transport error must be misclassified (counterfactual)"
            );
            return;
        }
        assert!(matches!(not_found, HistoryError::NotFound(_)));
        assert!(matches!(unavailable, HistoryError::Unavailable(503, _)));
        assert!(matches!(timeout, HistoryError::Timeout(_)));
        assert!(matches!(transport, HistoryError::Transport(_)));
        assert!(!matches!(transport, HistoryError::Timeout(_)));
    }

    #[test]
    fn history_cursor_builds_paging_query() {
        let first = history_path("ses_x", None);
        let next = history_path("ses_x", Some("42"));
        if hist_red() {
            assert_eq!(next, first, "RED: cursor must not change the query (counterfactual)");
            return;
        }
        // K2: page size raised to the kernel/bridge cap (<=200) so the bounded
        // 25-page initial walk covers the 5000-message reference bound.
        assert_eq!(first, "/api/session/ses_x/message?after_seq=-1&limit=200");
        assert_eq!(next, "/api/session/ses_x/message?after_seq=42&limit=200");
        assert_ne!(first, next);
    }

    #[test]
    fn history_bad_payload_is_reported_not_swallowed() {
        let err = parse_history_page("not json", "ses_x").unwrap_err();
        assert!(matches!(err, HistoryError::BadPayload(_)), "got {err:?}");
        let none = parse_history_page(r#"{"foo":1}"#, "ses_x").unwrap_err();
        assert!(matches!(none, HistoryError::BadPayload(_)));
        // Empty native messages is a valid (confirmed-empty) page, not an error.
        let empty = parse_history_page(r#"{"data":{"messages":[],"next_cursor":null}}"#, "s")
            .expect("empty page is valid");
        assert!(empty.parts.is_empty());
    }

    // ---- W7M-F: governance mode label + token resolver --------------------

    #[test]
    fn parse_mode_label_reads_get_and_post_shapes() {
        // GET /api/governance/mode (real bridge shape)
        let get = r#"{"data":{"mode":"贤者","tier":"sage","active":true,"effective_tier":"sage"}}"#;
        assert_eq!(parse_mode_label(get).as_deref(), Some("贤者"));
        // POST response shape uses `display` + wire `mode`.
        let post = r#"{"data":{"mode":"sage","display":"贤者","ec7_enabled":true}}"#;
        assert_eq!(parse_mode_label(post).as_deref(), Some("贤者"));
        // tier-only fallback is humanised.
        let tier = r#"{"data":{"tier":"madness"}}"#;
        assert_eq!(parse_mode_label(tier).as_deref(), Some("疯狂"));
        assert_eq!(parse_mode_label("not json"), None);
    }

    #[test]
    fn humanize_mode_maps_three_tiers() {
        assert_eq!(humanize_mode("sage"), "贤者");
        assert_eq!(humanize_mode("command"), "指挥");
        assert_eq!(humanize_mode("madness"), "疯狂");
        assert_eq!(humanize_mode("贤者档"), "贤者");
        assert_eq!(humanize_mode("custom"), "custom");
        // red-first: with F42_MODELABEL_RED the counterfactual must fail.
        if std::env::var("F42_MODELABEL_RED").is_ok() {
            assert_eq!(humanize_mode("sage"), "sage", "RED: sage must stay wire id");
        } else {
            assert_eq!(humanize_mode("sage"), "贤者");
        }
    }

    #[test]
    fn resolve_mode_token_from_missing_path_is_none() {
        let p = std::path::PathBuf::from("__no_such_mode_token__\\x");
        assert!(resolve_mode_token_from(Some(p)).is_none());
    }

    // ---- 20261218 session catalog (workspace directory truth) --------------

    #[test]
    fn catalog_path_encodes_workspace_and_carries_limit_offset() {
        assert_eq!(
            catalog_path(Some("D:\\proj 1"), 1000, 0),
            "/api/session/catalog?workspace_root=D%3A%5Cproj%201&limit=1000&offset=0"
        );
        assert_eq!(
            catalog_path(Some("D:/proj"), 50, 100),
            "/api/session/catalog?workspace_root=D%3A%2Fproj&limit=50&offset=100"
        );
        assert_eq!(
            catalog_path(None, 1000, 0),
            "/api/session/catalog?limit=1000&offset=0"
        );
        assert_eq!(
            catalog_path(Some("   "), 10, 20),
            "/api/session/catalog?limit=10&offset=20"
        );
    }

    #[test]
    fn parse_catalog_reads_dual_ids_state_sort_and_missing_fields() {
        let body = r#"{"data":{"sessions":[
            {"id":"session_1","agent_session_id":"ses_a","name":"Alpha","title":"ignored","content_state":"archived","sort_order":3,"created_at":"2026-01-01T00:00:00Z","updated_at":1700000000000,"workspace_root":"d:/proj"},
            {"id":"session_2","name":"Beta","title":"TitleBeta","state":"available","sort_order":"7"},
            {"id":"session_3","title":"OnlyTitle","workspace":"D:/other"}
        ],"total":3,"offset":0,"limit":1000,"truncated":false}}"#;
        let rows = parse_catalog(body).unwrap();
        assert_eq!(rows.len(), 3);
        let r0 = &rows[0];
        assert_eq!(r0.id, "ses_a", "id is kernel id when present");
        assert_eq!(r0.catalog_id.as_deref(), Some("session_1"));
        assert_eq!(r0.agent_session_id.as_deref(), Some("ses_a"));
        assert_eq!(r0.title, "Alpha", "name has priority");
        assert_eq!(r0.content_state.as_deref(), Some("archived"));
        assert_eq!(r0.sort_order, Some(3));
        assert_eq!(r0.created_at.as_deref(), Some("2026-01-01T00:00:00Z"));
        assert_eq!(r0.updated_at.as_deref(), Some("1700000000000"));
        assert_eq!(r0.workspace_root.as_deref(), Some("d:/proj"));
        assert!(r0.parent.is_none(), "catalog rows are root rows");
        let r1 = &rows[1];
        assert_eq!(r1.id, "session_2", "id falls back to catalog id without kernel");
        assert_eq!(r1.catalog_id.as_deref(), Some("session_2"));
        assert!(r1.agent_session_id.is_none());
        assert_eq!(r1.title, "Beta");
        assert_eq!(r1.content_state.as_deref(), Some("available"));
        assert_eq!(r1.sort_order, Some(7));
        assert!(r1.workspace_root.is_none(), "missing workspace is not fabricated");
        let r2 = &rows[2];
        assert_eq!(r2.id, "session_3");
        assert_eq!(r2.catalog_id.as_deref(), Some("session_3"));
        assert!(r2.agent_session_id.is_none());
        assert_eq!(r2.title, "OnlyTitle");
        assert!(r2.content_state.is_none(), "missing content_state is not fabricated");
        assert!(r2.sort_order.is_none());
        assert!(r2.created_at.is_none());
        assert!(r2.updated_at.is_none());
        assert_eq!(r2.workspace_root.as_deref(), Some("D:/other"));
    }

    #[test]
    fn parse_catalog_handles_all_shapes_and_rejects_bad_payloads() {
        let shapes = [
            r#"{"data":{"sessions":[{"id":"s1"}],"truncated":false}}"#,
            r#"{"sessions":[{"id":"s1"}]}"#,
            r#"{"data":[{"id":"s1"}]}"#,
            r#"[{"id":"s1"}]"#,
        ];
        for body in shapes {
            let rows = parse_catalog(body).unwrap_or_else(|e| panic!("shape rejected: {e}"));
            assert_eq!(rows.len(), 1, "shape: {body}");
            assert_eq!(rows[0].catalog_id.as_deref(), Some("s1"));
        }
        assert!(parse_catalog("not json").is_err(), "invalid json must error");
        let skipped = parse_catalog(r#"[{"id":"   "},{"id":"ok"}]"#).unwrap();
        assert_eq!(skipped.len(), 1);
        assert_eq!(skipped[0].id, "ok");
    }

    #[test]
    fn parse_catalog_page_exposes_truncated_and_raw_count() {
        let first = parse_catalog_page(
            r#"{"data":{"sessions":[{"id":"a"},{"id":"b"}],"truncated":true,"offset":0}}"#,
        )
        .unwrap();
        assert!(first.truncated);
        assert_eq!(first.raw_count, 2);
        assert_eq!(first.rows.len(), 2);
        let last = parse_catalog_page(r#"{"data":{"sessions":[],"truncated":false}}"#).unwrap();
        assert!(!last.truncated);
        assert_eq!(last.raw_count, 0);
    }

    #[test]
    fn list_catalog_follows_pagination_and_preserves_directory_order() {
        use std::io::{Read, Write};
        use std::net::TcpListener;
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let addr = listener.local_addr().unwrap();
        let requests = Arc::new(Mutex::new(Vec::<String>::new()));
        let sink = Arc::clone(&requests);
        let server = std::thread::spawn(move || {
            for conn in listener.incoming().take(2) {
                let Ok(mut stream) = conn else { continue };
                let mut buf = [0u8; 4096];
                let n = stream.read(&mut buf).unwrap_or(0);
                let req = String::from_utf8_lossy(&buf[..n]).to_string();
                let line = req.lines().next().unwrap_or("").to_string();
                sink.lock().unwrap().push(line.clone());
                let body = if line.contains("offset=0") {
                    r#"{"data":{"sessions":[{"id":"session_z","agent_session_id":"ses_z","name":"Z","content_state":"available","sort_order":1},{"id":"session_a","agent_session_id":"ses_a","name":"A","content_state":"available","sort_order":2}],"total":3,"offset":0,"limit":1000,"truncated":true}}"#
                } else {
                    r#"{"data":{"sessions":[{"id":"session_m","agent_session_id":"ses_m","name":"M","content_state":"available","sort_order":3},{"id":"session_z","agent_session_id":"ses_z","name":"DUP","content_state":"available","sort_order":1}],"total":3,"offset":2,"limit":1000,"truncated":false}}"#
                };
                let resp = format!(
                    "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                    body.len(),
                    body
                );
                let _ = stream.write_all(resp.as_bytes());
                let _ = stream.flush();
            }
        });
        let client = BridgeClient::new(&format!("http://{}", addr));
        let rows = client.list_catalog(Some("D:/proj")).expect("catalog fetch");
        server.join().unwrap();
        let reqs = requests.lock().unwrap();
        assert_eq!(reqs.len(), 2, "two pages requested: {reqs:?}");
        assert!(reqs[0]
            .contains("/api/session/catalog?workspace_root=D%3A%2Fproj&limit=1000&offset=0"));
        assert!(
            reqs[1].contains("offset=2"),
            "offset advances by raw row count: {reqs:?}"
        );
        let ids: Vec<&str> = rows.iter().map(|r| r.id.as_str()).collect();
        assert_eq!(
            ids,
            vec!["ses_z", "ses_a", "ses_m"],
            "order preserved + deduped by catalog id"
        );
    }

    // ---- K2: initial forward pagination / order / identity ------------------

    fn synth_history_page(
        session: &str,
        start: usize,
        count: usize,
        next: Option<&str>,
    ) -> HistoryPage {
        let mut parts = Vec::new();
        for i in start..start + count {
            let mid = format!("m{i:04}");
            let role = if i % 4 == 0 { "user" } else { "assistant" };
            parts.push(HistoryPart {
                message_id: mid.clone(),
                part_id: format!("pt{i:04}"),
                call_id: None,
                role: role.into(),
                kind: "text".into(),
                text: format!("消息 {i} 中文🙂"),
                tool_name: None,
                tool_state: None,
                tool_input: None,
                prompt_input_tokens: None,
            });
            if role == "assistant" && i % 5 == 0 {
                parts.push(HistoryPart {
                    message_id: mid.clone(),
                    part_id: format!("{mid}:tool_call:call{i}"),
                    call_id: Some(format!("call{i}")),
                    role: "assistant".into(),
                    kind: "tool".into(),
                    text: format!("输出 {i} ✅"),
                    tool_name: Some("bash".into()),
                    tool_state: Some("completed".into()),
                    tool_input: None,
                    prompt_input_tokens: None,
                });
            }
        }
        HistoryPage {
            session_id: session.into(),
            parts,
            next_cursor: next.map(|s| s.to_string()),
        }
    }

    #[test]
    fn initial_history_paginates_forward_all_pages_red_first() {
        use std::cell::RefCell;
        use std::rc::Rc;
        let calls = Rc::new(RefCell::new(Vec::<Option<String>>::new()));
        let calls_c = calls.clone();
        let page = fetch_initial_history_with(
            move |cursor: Option<String>| {
                calls_c.borrow_mut().push(cursor.clone());
                match cursor.as_deref() {
                    None => Ok(synth_history_page("ses_long", 0, 100, Some("100"))),
                    Some("100") => Ok(synth_history_page("ses_long", 100, 100, Some("200"))),
                    Some("200") => Ok(synth_history_page("ses_long", 200, 50, None)),
                    other => Err(HistoryError::Transport(format!("unexpected cursor {other:?}"))),
                }
            },
            25,
            5000,
        )
        .expect("paged initial history");
        if std::env::var("K2_INITIAL_PAGES_RED").is_ok() {
            assert_eq!(
                calls.borrow().len(),
                1,
                "RED: initial load must fetch only the first page (counterfactual)"
            );
            return;
        }
        assert_eq!(
            *calls.borrow(),
            vec![None, Some("100".to_string()), Some("200".to_string())],
            "forward after_seq paging across all pages"
        );
        assert!(page.next_cursor.is_none(), "complete walk ends without cursor");
        let mut seen: Vec<String> = Vec::new();
        for p in &page.parts {
            if seen.last().map(|s| s.as_str()) != Some(p.message_id.as_str()) {
                seen.push(p.message_id.clone());
            }
        }
        let expected: Vec<String> = (0..250).map(|i| format!("m{i:04}")).collect();
        assert_eq!(seen, expected, "all >100 messages preserved in kernel order");
        let tools: Vec<&HistoryPart> = page.parts.iter().filter(|p| p.kind == "tool").collect();
        assert!(!tools.is_empty(), "tool-interleaved messages present");
        assert!(tools.iter().any(|p| p.call_id.is_some()));
        assert!(
            page.parts.iter().any(|p| p.text.contains("中文🙂")),
            "CJK/emoji payloads survive paging"
        );
    }

    #[test]
    fn initial_history_cap_keeps_next_cursor_continuable_red_first() {
        use std::cell::Cell;
        use std::rc::Rc;
        let idx = Rc::new(Cell::new(0usize));
        let idx_c = idx.clone();
        let page = fetch_initial_history_with(
            move |_cursor: Option<String>| {
                let i = idx_c.get();
                idx_c.set(i + 1);
                Ok(HistoryPage {
                    session_id: "ses_cap".into(),
                    parts: vec![HistoryPart {
                        message_id: format!("m{i:04}"),
                        part_id: format!("p{i:04}"),
                        call_id: None,
                        role: "user".into(),
                        kind: "text".into(),
                        text: format!("m{i}"),
                        ..HistoryPart::default()
                    }],
                    next_cursor: Some((i + 1).to_string()),
                })
            },
            25,
            5000,
        )
        .expect("capped page");
        if std::env::var("K2_INITIAL_CAP_RED").is_ok() {
            assert!(
                page.next_cursor.is_none(),
                "RED: capped load must look complete and drop the cursor (counterfactual)"
            );
            return;
        }
        assert_eq!(idx.get(), 25, "page cap bounds the walk at 25 pages");
        assert_eq!(page.parts.len(), 25);
        assert_eq!(
            page.next_cursor.as_deref(),
            Some("25"),
            "cap must expose an explicit continuation cursor"
        );

        // Message cap (5000) is also bounded and continuable.
        let idx2 = Rc::new(Cell::new(0usize));
        let idx2_c = idx2.clone();
        let page2 = fetch_initial_history_with(
            move |_cursor: Option<String>| {
                let i = idx2_c.get();
                idx2_c.set(i + 1);
                Ok(HistoryPage {
                    session_id: "ses_cap2".into(),
                    parts: vec![HistoryPart {
                        message_id: format!("m{i:04}"),
                        part_id: format!("p{i:04}"),
                        call_id: None,
                        role: "user".into(),
                        kind: "text".into(),
                        text: format!("m{i}"),
                        ..HistoryPart::default()
                    }],
                    next_cursor: Some((i + 1).to_string()),
                })
            },
            25,
            2,
        )
        .expect("message-capped page");
        assert_eq!(idx2.get(), 2, "message cap bounds the walk");
        assert_eq!(page2.next_cursor.as_deref(), Some("2"));

        // A later page failure keeps the collected prefix and exposes the cursor.
        let partial = fetch_initial_history_with(
            move |cursor: Option<String>| {
                if cursor.is_none() {
                    Ok(synth_history_page("ses_partial", 0, 1, Some("1")))
                } else {
                    Err(HistoryError::Transport("boom".into()))
                }
            },
            25,
            5000,
        )
        .expect("partial prefix");
        assert_eq!(partial.parts.len(), 1, "prefix kept on later-page failure");
        assert_eq!(partial.next_cursor.as_deref(), Some("1"), "continuable after failure");
    }

    #[test]
    fn initial_history_local_http_walks_after_seq_forward_red_first() {
        use std::io::{Read, Write};
        use std::net::TcpListener;
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let addr = listener.local_addr().unwrap();
        let requests = Arc::new(Mutex::new(Vec::<String>::new()));
        let sink = Arc::clone(&requests);
        let server = std::thread::spawn(move || {
            for conn in listener.incoming().take(2) {
                let Ok(mut stream) = conn else { continue };
                let mut buf = [0u8; 4096];
                let n = stream.read(&mut buf).unwrap_or(0);
                let req = String::from_utf8_lossy(&buf[..n]).to_string();
                let line = req.lines().next().unwrap_or("").to_string();
                sink.lock().unwrap().push(line.clone());
                let body = if line.contains("after_seq=-1") {
                    r#"{"data":{"session_id":"ses_long","next_cursor":"42","messages":[{"message_id":"m1","role":"user","seq":1,"parts":[{"part_id":"p1","type":"text","data":{"text":"问题一 中文"}}]},{"message_id":"m2","role":"assistant","seq":42,"parts":[{"part_id":"p2","type":"text","data":{"text":"回答一 🙂"}}]}]}}"#
                } else if line.contains("after_seq=42") {
                    r#"{"data":{"session_id":"ses_long","next_cursor":null,"messages":[{"message_id":"m3","role":"user","seq":43,"parts":[{"part_id":"p3","type":"text","data":{"text":"问题二"}}]},{"message_id":"m4","role":"assistant","seq":44,"parts":[{"part_id":"p4","type":"tool_call","data":{"name":"bash","tool_call_id":"c9","arguments":"{}"}},{"part_id":"p5","type":"tool_result","data":{"tool_call_id":"c9","ok":true,"content":"ok"}}]}]}}"#
                } else {
                    r#"{"data":{"session_id":"ses_long","messages":[],"next_cursor":null}}"#
                };
                let resp = format!(
                    "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                    body.len(),
                    body
                );
                let _ = stream.write_all(resp.as_bytes());
                let _ = stream.flush();
            }
        });
        let page = fetch_initial_history_at(&format!("http://{}", addr), "ses_long")
            .expect("initial history over http");
        server.join().unwrap();
        let reqs = requests.lock().unwrap();
        if std::env::var("K2_INITIAL_PAGES_RED").is_ok() {
            assert_eq!(reqs.len(), 1, "RED: only the first page is requested (counterfactual)");
            return;
        }
        assert_eq!(reqs.len(), 2, "both forward pages requested: {reqs:?}");
        assert!(
            reqs[0].contains("/api/session/ses_long/message?after_seq=-1&limit=200"),
            "first request: {}",
            reqs[0]
        );
        assert!(
            reqs[1].contains("after_seq=42&limit=200"),
            "second request continues from next_cursor: {}",
            reqs[1]
        );
        let ids: Vec<(&str, &str)> = page
            .parts
            .iter()
            .map(|p| (p.message_id.as_str(), p.part_id.as_str()))
            .collect();
        assert_eq!(
            ids,
            vec![("m1", "p1"), ("m2", "p2"), ("m3", "p3"), ("m4", "p4")],
            "chronological order across pages, tool_result merged"
        );
        let tool = page.parts.iter().find(|p| p.kind == "tool").expect("tool part");
        assert_eq!(tool.call_id.as_deref(), Some("c9"));
        assert_eq!(tool.tool_state.as_deref(), Some("completed"));
        assert_eq!(tool.text, "ok");
        assert!(page.next_cursor.is_none());
    }

    #[test]
    fn history_native_missing_part_ids_are_message_scoped() {
        let raw = r#"{"data":{"session_id":"s","next_cursor":null,"messages":[
            {"message_id":"m1","role":"assistant","parts":[{"type":"text","data":{"text":"a"}}]},
            {"message_id":"m2","role":"assistant","parts":[{"type":"text","data":{"text":"b"}}]}
        ]}}"#;
        let page = parse_history_page(raw, "s").expect("page");
        assert_eq!(page.parts.len(), 2);
        assert_eq!(page.parts[0].part_id, "m1:hp0");
        assert_eq!(page.parts[1].part_id, "m2:hp0");
        assert_ne!(
            page.parts[0].part_id, page.parts[1].part_id,
            "fallback keys must carry message scope"
        );
    }

    #[test]
    fn k2_restart_switch_long_session_events_and_history_order_red_first() {
        use crate::bridge::event_adapter::{apply_event, merge_history};
        use crate::ui::layout::ViewState;
        use crate::ui::transcript::PartKind;
        use std::cell::RefCell;
        use std::rc::Rc;

        fn page_json(session: &str, start: usize, count: usize, next: Option<&str>) -> String {
            let mut messages = Vec::new();
            for i in start..start + count {
                let role = if i % 4 == 0 { "user" } else { "assistant" };
                let mid = format!("msg{i:04}");
                let mut parts = vec![serde_json::json!({
                    "part_id": format!("txt{i:04}"),
                    "type": "text",
                    "data": { "text": format!("正文{i} 中文🙂") }
                })];
                if role == "assistant" && i % 5 == 0 {
                    let call = format!("call{i}");
                    parts.push(serde_json::json!({
                        "part_id": format!("{mid}:tool_call:{call}"),
                        "type": "tool_call",
                        "data": { "name": "bash", "tool_call_id": call, "arguments": "{}" }
                    }));
                    parts.push(serde_json::json!({
                        "part_id": format!("{mid}:tool_result:{call}"),
                        "type": "tool_result",
                        "data": { "tool_call_id": call, "ok": true, "content": format!("输出{i} ✅") }
                    }));
                }
                messages.push(serde_json::json!({
                    "message_id": mid,
                    "role": role,
                    "seq": i,
                    "parts": parts
                }));
            }
            serde_json::json!({
                "data": {
                    "session_id": session,
                    "messages": messages,
                    "next_cursor": next
                }
            })
            .to_string()
        }

        let body1 = page_json("ses_long", 1, 80, Some("80"));
        let body2 = page_json("ses_long", 81, 60, None);
        let calls = Rc::new(RefCell::new(Vec::<Option<String>>::new()));
        let calls_c = calls.clone();
        let page = fetch_initial_history_with(
            move |cursor: Option<String>| {
                calls_c.borrow_mut().push(cursor.clone());
                match cursor.as_deref() {
                    None => parse_history_page(&body1, "ses_long"),
                    Some("80") => parse_history_page(&body2, "ses_long"),
                    other => Err(HistoryError::Transport(format!("unexpected cursor {other:?}"))),
                }
            },
            25,
            5000,
        )
        .expect("two-page long history");

        let unique_msgs = |page: &HistoryPage| {
            let mut ids: Vec<String> = Vec::new();
            for p in &page.parts {
                if ids.last().map(|s| s.as_str()) != Some(p.message_id.as_str()) {
                    ids.push(p.message_id.clone());
                }
            }
            ids
        };
        let ids = unique_msgs(&page);
        if std::env::var("K2_LONG_SESSION_RED").is_ok() {
            assert_eq!(
                ids.len(),
                80,
                "RED: initial load sees only the first page of 80 messages (counterfactual)"
            );
            return;
        }
        assert_eq!(calls.borrow().len(), 2, "both >100-message pages fetched");
        assert_eq!(ids.len(), 140, "all 140 messages loaded");
        assert_eq!(ids[0], "msg0001");
        assert_eq!(ids[139], "msg0140");
        assert_eq!(
            page.parts.iter().filter(|p| p.kind == "tool").count(),
            21,
            "interleaved tools preserved (one merged tool part each)"
        );

        // Simulate a restart / session switch: hydrate a fresh view from history.
        let mut view = ViewState::default();
        view.current_session = Some("ses_long".into());
        merge_history(&page.parts, &mut view);
        let msg_ids: Vec<String> = view.transcript.messages.iter().map(|m| m.id.clone()).collect();
        assert_eq!(msg_ids.len(), 140, "all messages rendered in order");
        assert_eq!(msg_ids[0], "msg0001");
        assert_eq!(msg_ids[139], "msg0140");
        let rows = view.transcript.logical_rows();
        let pos = |needle: &str| rows.iter().position(|r| r.contains(needle));
        assert!(pos("正文1 中文🙂").unwrap() < pos("正文140 中文🙂").unwrap(), "{rows:?}");
        assert!(pos("正文5 中文🙂").unwrap() < pos("输出5 ✅").unwrap(), "{rows:?}");

        // A live replay of a tool result that history already contains must
        // converge (no duplicate block, no duplicated output).
        apply_event(
            RawEvent {
                event: String::new(),
                data: serde_json::json!({
                    "type": "session.next.tool.success",
                    "data": {
                        "sessionID": "ses_long",
                        "messageID": "msg0005",
                        "partID": "call5",
                        "callID": "call5",
                        "tool": "bash",
                        "result": "输出5 ✅"
                    }
                })
                .to_string(),
            },
            &mut view,
        );
        let rows2 = view.transcript.logical_rows();
        assert_eq!(
            rows2.iter().filter(|r| r.contains("[tool] bash")).count(),
            21,
            "live replay must not add a tool block: {rows2:?}"
        );
        assert_eq!(
            rows2.iter().filter(|r| r.contains("输出5 ✅")).count(),
            1,
            "hydrated tool output must not be duplicated: {rows2:?}"
        );
        assert_eq!(
            view.transcript
                .messages
                .iter()
                .map(|m| m.parts.iter().filter(|p| p.kind == PartKind::Tool).count())
                .sum::<usize>(),
            21,
            "tool parts stay one per call"
        );

        // Switching away and back (fresh view hydrate) yields the same order.
        let mut view2 = ViewState::default();
        view2.current_session = Some("ses_long".into());
        merge_history(&page.parts, &mut view2);
        let ids2: Vec<String> = view2.transcript.messages.iter().map(|m| m.id.clone()).collect();
        assert_eq!(ids2, msg_ids, "re-switch hydrate order matches");
    }
}
