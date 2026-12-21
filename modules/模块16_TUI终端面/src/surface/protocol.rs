//! surface backport protocol (P1.5).
//!
//! Wire format: one JSON object per line (newline-terminated UTF-8).
//!
//! The message-class allowlist below is the single class registry in this
//! module. It intentionally contains **no `decision.*` class**: the backport
//! is a control/observe channel only, never a decision channel. Anything in
//! the `decision` namespace (or unknown to the allowlist) is rejected with
//! `Err` both when classifying and when decoding a wire frame.
//!
//! NOTE: this is a module-internal implementation + evidence draft. The public
//! contract authority belongs in `public/schema/` and requires s0601 + [V5];
//! that has not been granted yet, so no public schema is written by this leaf.

use std::sync::Arc;

use serde::{Deserialize, Serialize};

/// The complete allowlist. `surface.state` flows child -> parent;
/// `surface.human_notice` is notification-only (never a decision).
pub const ALLOWED_CLASSES: &[&str] = &[
    "surface.spawn",
    "surface.attach",
    "surface.navigate",
    "surface.resize",
    "surface.observe",
    "surface.close",
    "surface.state",
    "surface.human_notice",
];

/// Direction of a backport class. Metadata only; not enforced at decode time
/// because the decoder cannot know the sender's role.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Direction {
    ParentToChild,
    ChildToParent,
    Notification,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum MsgClass {
    Spawn,
    Attach,
    Navigate,
    Resize,
    Observe,
    Close,
    State,
    HumanNotice,
}

impl MsgClass {
    pub fn wire_name(self) -> &'static str {
        match self {
            MsgClass::Spawn => "surface.spawn",
            MsgClass::Attach => "surface.attach",
            MsgClass::Navigate => "surface.navigate",
            MsgClass::Resize => "surface.resize",
            MsgClass::Observe => "surface.observe",
            MsgClass::Close => "surface.close",
            MsgClass::State => "surface.state",
            MsgClass::HumanNotice => "surface.human_notice",
        }
    }

    pub fn direction(self) -> Direction {
        match self {
            MsgClass::State => Direction::ChildToParent,
            MsgClass::HumanNotice => Direction::Notification,
            _ => Direction::ParentToChild,
        }
    }
}

/// `decision` / `decision.*` are outside the schema entirely.
pub fn is_decision_class(msg_type: &str) -> bool {
    msg_type == "decision" || msg_type.starts_with("decision.")
}

/// Classify a message type against the allowlist.
///
/// Returns `Err` for the whole `decision` namespace and for unknown classes.
pub fn classify(msg_type: &str) -> Result<MsgClass, String> {
    if is_decision_class(msg_type) {
        return Err(format!(
            "forbidden decision class (backport carries no decision authority): {msg_type}"
        ));
    }
    match msg_type {
        "surface.spawn" => Ok(MsgClass::Spawn),
        "surface.attach" => Ok(MsgClass::Attach),
        "surface.navigate" => Ok(MsgClass::Navigate),
        "surface.resize" => Ok(MsgClass::Resize),
        "surface.observe" => Ok(MsgClass::Observe),
        "surface.close" => Ok(MsgClass::Close),
        "surface.state" => Ok(MsgClass::State),
        "surface.human_notice" => Ok(MsgClass::HumanNotice),
        other => Err(format!("unknown surface message class: {other}")),
    }
}

pub fn is_allowed(msg_type: &str) -> bool {
    classify(msg_type).is_ok()
}

/// Reserved decision-authority property names. The backport may carry control
/// /observe data, but a payload object must never smuggle a decision. Mirrors
/// the `propertyNames.not.enum` allowlist in the (draft) public schema.
pub const RESERVED_PAYLOAD_NAMES: &[&str] = &[
    "decision",
    "decision.permission",
    "permission",
    "permission_id",
    "allow",
    "deny",
    "ec7",
    "ec7_option",
    "arbitration",
    "reply",
    "reject",
    "approved",
    "human_decision",
];

/// Return the offending reserved key if a payload object carries one.
pub fn payload_reserved_key(payload: &serde_json::Value) -> Option<&'static str> {
    if let serde_json::Value::Object(map) = payload {
        for key in map.keys() {
            if let Some(r) = RESERVED_PAYLOAD_NAMES.iter().find(|r| *r == key) {
                return Some(*r);
            }
        }
    }
    None
}

fn check_payload(payload: &serde_json::Value) -> Result<(), String> {
    if let Some(k) = payload_reserved_key(payload) {
        return Err(format!(
            "forbidden reserved payload key (backport carries no decision authority): {k}"
        ));
    }
    Ok(())
}

/// A decoded backport frame.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct SurfaceMessage {
    #[serde(rename = "type")]
    pub msg_type: String,
    #[serde(default)]
    pub surface_id: String,
    #[serde(default)]
    pub parent_id: Option<String>,
    #[serde(default)]
    pub payload: serde_json::Value,
}

impl SurfaceMessage {
    /// Build after class validation (a `decision.*` type never constructs).
    pub fn new(
        msg_type: &str,
        surface_id: &str,
        parent_id: Option<String>,
        payload: serde_json::Value,
    ) -> Result<Self, String> {
        classify(msg_type)?;
        check_payload(&payload)?;
        Ok(SurfaceMessage {
            msg_type: msg_type.to_string(),
            surface_id: surface_id.to_string(),
            parent_id,
            payload,
        })
    }

    /// Build from a raw payload string; non-JSON payloads are carried as a string.
    pub fn from_payload_str(
        msg_type: &str,
        surface_id: &str,
        parent_id: Option<String>,
        payload: &str,
    ) -> Result<Self, String> {
        let value = parse_payload(payload);
        Self::new(msg_type, surface_id, parent_id, value)
    }

    pub fn class(&self) -> Result<MsgClass, String> {
        classify(&self.msg_type)
    }

    /// Structural validation: class must exist in the allowlist.
    pub fn validate(&self) -> Result<MsgClass, String> {
        self.class()
    }

    /// Encode as a single newline-terminated JSON frame.
    pub fn encode_line(&self) -> Result<String, String> {
        self.validate()?;
        serde_json::to_string(self)
            .map(|s| format!("{s}\n"))
            .map_err(|e| format!("failed to encode surface frame: {e}"))
    }

    /// Decode a single frame; rejects unknown and `decision.*` classes.
    pub fn decode_line(line: &str) -> Result<Self, String> {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            return Err("empty surface frame".to_string());
        }
        let msg: SurfaceMessage = serde_json::from_str(trimmed)
            .map_err(|e| format!("invalid surface frame: {e}"))?;
        msg.validate()?;
        check_payload(&msg.payload)?;
        Ok(msg)
    }

    pub fn payload_str(&self) -> Option<&str> {
        self.payload.as_str()
    }
}

/// Payload helper: parse JSON if possible, otherwise carry the raw string.
pub fn parse_payload(payload: &str) -> serde_json::Value {
    serde_json::from_str(payload).unwrap_or_else(|_| serde_json::Value::String(payload.to_string()))
}

/// Runtime context for a surface instance.
///
/// `Default` keeps `app.rs` (`SurfaceContext::default()`) working unchanged.
/// The backport server handle is crate-private; use `server::maybe_start`.
#[derive(Debug, Clone, Default)]
pub struct SurfaceContext {
    pub surface_id: String,
    pub parent_id: Option<String>,
    pub attached: bool,
    /// Endpoint of the parent backport listener (set at attach time).
    pub parent_addr: Option<String>,
    /// Local endpoint this surface bound for the parent to reach it.
    pub listen_addr: Option<String>,
    /// Explicit service state: "disabled(root)" when no listener is expected, or
    /// "listening:<addr>" once bound. Never silently ambiguous.
    pub service_state: String,
    pub(crate) server: Option<Arc<crate::surface::server::BackportServer>>,
}

impl SurfaceContext {
    pub fn new_root(surface_id: &str) -> Self {
        SurfaceContext {
            surface_id: surface_id.to_string(),
            ..SurfaceContext::default()
        }
    }

    pub fn with_parent(
        surface_id: &str,
        parent_id: &str,
        parent_addr: Option<String>,
    ) -> Self {
        SurfaceContext {
            surface_id: surface_id.to_string(),
            parent_id: Some(parent_id.to_string()),
            parent_addr,
            ..SurfaceContext::default()
        }
    }

    /// Build the runtime context from CLI argv / env (D3 assembly).
    ///
    /// A parent token (`--surface-parent[=id]`) or a non-empty
    /// `EUREKA_SURFACE_PARENT` marks a spawned child surface; otherwise this is
    /// a root surface. `--surface-id=` / `EUREKA_SURFACE_ID` set the id, and
    /// `--parent-addr=` sets the parent backport endpoint.
    pub fn from_cli(args: &[String]) -> SurfaceContext {
        let mut parent: Option<String> = None;
        let mut surface_id: Option<String> = None;
        let mut parent_addr: Option<String> = None;
        let mut i = 0;
        while i < args.len() {
            let a = args[i].as_str();
            if a == "--surface-parent" {
                let v = args
                    .get(i + 1)
                    .cloned()
                    .unwrap_or_else(|| "root".to_string());
                parent = Some(v);
                i += 2;
                continue;
            }
            if let Some(v) = a.strip_prefix("--surface-parent=") {
                parent = Some(v.to_string());
            }
            if let Some(v) = a.strip_prefix("--surface-id=") {
                surface_id = Some(v.to_string());
            }
            if let Some(v) = a.strip_prefix("--parent-addr=") {
                parent_addr = Some(v.to_string());
            }
            i += 1;
        }
        if parent.is_none() {
            if let Ok(v) = std::env::var("EUREKA_SURFACE_PARENT") {
                if !v.is_empty() {
                    parent = Some(v);
                }
            }
        }
        let surface_id = surface_id
            .or_else(|| std::env::var("EUREKA_SURFACE_ID").ok())
            .unwrap_or_else(|| format!("surface-{}", std::process::id()));
        SurfaceContext {
            surface_id,
            parent_id: parent,
            parent_addr,
            ..SurfaceContext::default()
        }
    }

    /// Root surfaces (human-launched) never open a backport connection.
    pub fn is_root(&self) -> bool {
        self.parent_id.is_none()
    }

    /// A child surface may attach to its parent exactly once.
    pub fn can_attach(&self) -> bool {
        self.parent_id.is_some() && !self.attached
    }

    pub fn backport_bound(&self) -> bool {
        self.server.is_some()
    }

    pub fn mark_attached(&mut self) {
        self.attached = true;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn allowlist_accepts_all_eight_classes() {
        assert_eq!(ALLOWED_CLASSES.len(), 8);
        for name in ALLOWED_CLASSES {
            let class = classify(name).unwrap_or_else(|e| panic!("{name} should be allowed: {e}"));
            assert_eq!(class.wire_name(), *name);
            assert!(is_allowed(name));
        }
    }

    #[test]
    fn decision_namespace_is_rejected() {
        for name in [
            "decision",
            "decision.permission",
            "decision.ec7_option",
            "decision.reply",
            "decision.",
        ] {
            let err = classify(name).unwrap_err();
            assert!(
                err.contains("forbidden decision class"),
                "expected forbidden-decision error for {name}, got: {err}"
            );
        }
    }

    #[test]
    fn unknown_and_malformed_classes_are_rejected() {
        for name in ["surface.unknown", "surface", "Surface.Spawn", "", "surface.spawn "] {
            assert!(
                classify(name).is_err(),
                "unknown/malformed class must be rejected: {name:?}"
            );
        }
    }

    #[test]
    fn message_roundtrip_is_lossless() {
        let msg = SurfaceMessage::new(
            "surface.navigate",
            "surface-child",
            Some("surface-parent".to_string()),
            serde_json::json!({"view": "transcript"}),
        )
        .unwrap();
        let line = msg.encode_line().unwrap();
        assert!(line.ends_with('\n'));
        let back = SurfaceMessage::decode_line(&line).unwrap();
        assert_eq!(msg, back);
        assert_eq!(back.class().unwrap(), MsgClass::Navigate);

        let notice = SurfaceMessage::from_payload_str(
            "surface.human_notice",
            "surface-child",
            None,
            "plain text notice",
        )
        .unwrap();
        assert_eq!(notice.payload_str(), Some("plain text notice"));
    }

    #[test]
    fn wire_frame_with_decision_or_unknown_class_is_rejected() {
        let decision = r#"{"type":"decision.permission","surface_id":"s1","payload":{"allow":true}}"#;
        let err = SurfaceMessage::decode_line(decision).unwrap_err();
        assert!(err.contains("forbidden decision class"), "got: {err}");

        let unknown = r#"{"type":"surface.evil","surface_id":"s1"}"#;
        let err = SurfaceMessage::decode_line(unknown).unwrap_err();
        assert!(err.contains("unknown surface message class"), "got: {err}");

        assert!(SurfaceMessage::new("decision", "s1", None, serde_json::Value::Null).is_err());
    }

    #[test]
    fn context_role_helpers() {
        let root = SurfaceContext::default();
        assert!(root.is_root());
        assert!(!root.can_attach());
        assert!(!root.backport_bound());

        let mut child = SurfaceContext::with_parent("c", "p", None);
        assert!(!child.is_root());
        assert!(child.can_attach());
        child.mark_attached();
        assert!(child.attached);
        assert!(!child.can_attach());
    }

    /// RED-before-GREEN counterfactual. Only armed when `F42_P15_RED=1`:
    /// it asserts that `decision.permission` *is accepted*, which must fail,
    /// proving the GREEN assertions are not tautological. Default runs skip it.
    #[test]
    fn red_counterfactual_decision_must_be_accepted() {
        if std::env::var("F42_P15_RED").ok().as_deref() != Some("1") {
            eprintln!("red counterfactual skipped (set F42_P15_RED=1 to arm)");
            return;
        }
        assert!(
            classify("decision.permission").is_ok(),
            "counterfactual failed as expected: classify() DID reject decision.permission"
        );
    }

    #[test]
    fn payload_smuggling_decision_is_rejected() {
        // H-a: a legal class must not carry a decision inside its payload.
        let frame = r#"{"type":"surface.navigate","surface_id":"s1","payload":{"decision":{"permission":"allow"}}}"#;
        let err = SurfaceMessage::decode_line(frame).unwrap_err();
        assert!(err.contains("reserved payload key"), "got: {err}");

        let frame2 = r#"{"type":"surface.state","surface_id":"s1","payload":{"permission":"allow"}}"#;
        assert!(SurfaceMessage::decode_line(frame2).is_err());

        // Non-decision payloads still pass.
        let ok = r#"{"type":"surface.navigate","surface_id":"s1","payload":{"view":"transcript"}}"#;
        assert!(SurfaceMessage::decode_line(ok).is_ok());
        let text = r#"{"type":"surface.human_notice","surface_id":"s1","payload":"plain"}"#;
        assert!(SurfaceMessage::decode_line(text).is_ok());
    }

    // ---- F702 S3-TUI: direction / from_cli / payload helper closure -----------

    #[test]
    fn directions_cover_all_eight_classes() {
        use Direction::*;
        let cases = [
            (MsgClass::Spawn, ParentToChild),
            (MsgClass::Attach, ParentToChild),
            (MsgClass::Navigate, ParentToChild),
            (MsgClass::Resize, ParentToChild),
            (MsgClass::Observe, ParentToChild),
            (MsgClass::Close, ParentToChild),
            (MsgClass::State, ChildToParent),
            (MsgClass::HumanNotice, Notification),
        ];
        assert_eq!(cases.len(), ALLOWED_CLASSES.len());
        for (class, dir) in cases {
            assert_eq!(class.direction(), dir, "{class:?}");
        }
    }

    #[test]
    fn from_cli_assembles_child_surface() {
        let args = vec![
            "eureka-tui".to_string(),
            "--surface-parent".to_string(),
            "parent-1".to_string(),
            "--surface-id=c1".to_string(),
            "--parent-addr=127.0.0.1:9".to_string(),
        ];
        let ctx = SurfaceContext::from_cli(&args);
        assert_eq!(ctx.surface_id, "c1");
        assert_eq!(ctx.parent_id.as_deref(), Some("parent-1"));
        assert_eq!(ctx.parent_addr.as_deref(), Some("127.0.0.1:9"));
        assert!(!ctx.is_root());
        assert!(ctx.can_attach());
    }

    #[test]
    fn from_cli_parent_without_value_defaults_to_root_marker() {
        let args = vec!["eureka-tui".to_string(), "--surface-parent".to_string()];
        let ctx = SurfaceContext::from_cli(&args);
        assert_eq!(ctx.parent_id.as_deref(), Some("root"));
        assert!(!ctx.is_root());
    }

    #[test]
    fn from_cli_without_tokens_is_root_when_env_absent() {
        if std::env::var("EUREKA_SURFACE_PARENT")
            .map(|v| !v.is_empty())
            .unwrap_or(false)
        {
            return; // env-driven spawn; covered by the child test above
        }
        let ctx = SurfaceContext::from_cli(&["eureka-tui".to_string()]);
        assert!(ctx.is_root());
        assert!(!ctx.can_attach());
        assert!(!ctx.backport_bound());
        assert!(ctx.surface_id.starts_with("surface-"));
    }

    #[test]
    fn parse_payload_keeps_json_and_raw_text_distinct() {
        assert_eq!(parse_payload(r#"{"k":1}"#), serde_json::json!({"k": 1}));
        assert_eq!(
            parse_payload("plain notice"),
            serde_json::Value::String("plain notice".to_string())
        );
        assert_eq!(parse_payload(""), serde_json::Value::String(String::new()));
    }

    #[test]
    fn every_reserved_payload_name_is_rejected() {
        assert!(!RESERVED_PAYLOAD_NAMES.is_empty());
        for key in RESERVED_PAYLOAD_NAMES.iter().copied() {
            let payload = serde_json::json!({ (key): "x" });
            let err = SurfaceMessage::new("surface.state", "s", None, payload).unwrap_err();
            assert!(
                err.contains("reserved payload key"),
                "key {key} must be rejected: {err}"
            );
            assert_eq!(
                payload_reserved_key(&serde_json::json!({ (key): 1 })),
                Some(key)
            );
        }
    }

    #[test]
    fn decision_class_boundaries_are_exact() {
        assert!(is_decision_class("decision"));
        assert!(is_decision_class("decision."));
        assert!(is_decision_class("decision.reply"));
        assert!(!is_decision_class("Decision"));
        assert!(!is_decision_class("decisionX"));
        assert!(!is_decision_class("surface.decision"));
    }

    #[test]
    fn encode_and_validate_reject_manually_built_invalid_frame() {
        let bad = SurfaceMessage {
            msg_type: "decision.reply".to_string(),
            surface_id: "s".to_string(),
            parent_id: None,
            payload: serde_json::Value::Null,
        };
        assert!(bad.validate().is_err());
        assert!(bad.encode_line().is_err());
    }

    #[test]
    fn decode_rejects_empty_and_whitespace_frames() {
        assert!(SurfaceMessage::decode_line("").unwrap_err().contains("empty"));
        assert!(
            SurfaceMessage::decode_line("   \n\t").unwrap_err().contains("empty")
        );
    }

    #[test]
    fn new_preserves_parent_id() {
        let m = SurfaceMessage::new(
            "surface.attach",
            "c",
            Some("p".to_string()),
            serde_json::Value::Null,
        )
        .unwrap();
        assert_eq!(m.parent_id.as_deref(), Some("p"));
    }

    #[test]
    fn red_first_state_direction_counterfactual() {
        let got = MsgClass::State.direction();
        if std::env::var("F42_TUI_PROTO_RED").is_ok() {
            assert_eq!(
                got,
                Direction::ParentToChild,
                "RED: state must be parent->child (counterfactual must fail)"
            );
        } else {
            assert_eq!(got, Direction::ChildToParent);
        }
    }
}
