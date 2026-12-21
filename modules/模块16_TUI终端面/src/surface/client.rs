//! Backport client for a child surface (P1.5).
//!
//! `send` validates the message class *before* any network access, so
//! `decision.*` / unknown classes are rejected locally even when no parent
//! endpoint exists. Allowed frames are written as one JSON line to the
//! parent's backport endpoint with bounded connect/write timeouts.

use std::io::Write;
use std::net::{SocketAddr, TcpStream, ToSocketAddrs};
use std::time::Duration;

use crate::surface::protocol::{parse_payload, SurfaceContext, SurfaceMessage};

pub const DEFAULT_IO_TIMEOUT_MS: u64 = 500;

fn resolve(addr: &str) -> Result<SocketAddr, String> {
    if let Ok(sa) = addr.parse::<SocketAddr>() {
        return Ok(sa);
    }
    addr.to_socket_addrs()
        .map_err(|e| format!("invalid parent endpoint {addr:?}: {e}"))?
        .next()
        .ok_or_else(|| format!("parent endpoint {addr:?} resolved to nothing"))
}

/// Send one allowlisted frame to the parent. `decision.*` and unknown classes
/// are rejected here, before the parent endpoint is even checked.
pub fn send(ctx: &SurfaceContext, msg_type: &str, payload: &str) -> Result<(), String> {
    let msg = SurfaceMessage::new(
        msg_type,
        &ctx.surface_id,
        ctx.parent_id.clone(),
        parse_payload(payload),
    )?;
    send_message(ctx, &msg)
}

/// Send a pre-built frame; re-validates the class first.
pub fn send_message(ctx: &SurfaceContext, msg: &SurfaceMessage) -> Result<(), String> {
    msg.validate()?;
    let addr = ctx
        .parent_addr
        .as_deref()
        .ok_or_else(|| "no parent endpoint configured (surface.parent_addr is None)".to_string())?;
    send_to_addr(addr, msg)
}

/// Send a validated frame to an explicit endpoint (used for parent -> child
/// pushes and tests). The class is validated again before connecting.
pub fn send_to_addr(addr: &str, msg: &SurfaceMessage) -> Result<(), String> {
    msg.validate()?;
    let socket_addr = resolve(addr)?;
    let mut stream = TcpStream::connect_timeout(
        &socket_addr,
        Duration::from_millis(DEFAULT_IO_TIMEOUT_MS),
    )
    .map_err(|e| format!("backport connect to {addr} failed: {e}"))?;
    stream
        .set_write_timeout(Some(Duration::from_millis(DEFAULT_IO_TIMEOUT_MS)))
        .map_err(|e| format!("backport write timeout setup failed: {e}"))?;
    let line = msg.encode_line()?;
    stream
        .write_all(line.as_bytes())
        .map_err(|e| format!("backport write failed: {e}"))?;
    stream
        .flush()
        .map_err(|e| format!("backport flush failed: {e}"))?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn child_ctx(parent_addr: Option<String>) -> SurfaceContext {
        SurfaceContext::with_parent("surface-child", "surface-parent", parent_addr)
    }

    #[test]
    fn decision_and_unknown_classes_rejected_before_network() {
        // Port 9 is deliberately unusable: if classification did NOT reject,
        // these calls would surface a connect error instead of a class error.
        let ctx = child_ctx(Some("127.0.0.1:9".to_string()));
        for name in ["decision", "decision.permission", "decision.reply"] {
            let err = send(&ctx, name, "{}").unwrap_err();
            assert!(
                err.contains("forbidden decision class"),
                "expected decision reject for {name}, got: {err}"
            );
        }
        let err = send(&ctx, "surface.unknown", "{}").unwrap_err();
        assert!(
            err.contains("unknown surface message class"),
            "expected unknown-class reject, got: {err}"
        );
    }

    #[test]
    fn missing_parent_endpoint_is_honest_error() {
        let ctx = child_ctx(None);
        let err = send(&ctx, "surface.state", "{}").unwrap_err();
        assert!(
            err.contains("no parent endpoint configured"),
            "got: {err}"
        );
    }

    #[test]
    fn allowed_class_without_listener_fails_on_connect_not_class() {
        let ctx = child_ctx(Some("127.0.0.1:9".to_string()));
        let err = send(&ctx, "surface.navigate", "{}").unwrap_err();
        assert!(
            err.contains("backport connect"),
            "allowed class should reach the network stage, got: {err}"
        );
        assert!(!err.contains("forbidden decision class"));
    }
}
