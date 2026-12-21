//! Minimal backport server for a child surface (P1.5).
//!
//! Honest scope: this binds a loopback TCP listener (`127.0.0.1:0`), accepts
//! peers non-blocking and exchanges newline-delimited JSON frames validated by
//! `protocol::classify` / `SurfaceMessage::decode_line`. It is a real socket
//! transport, but cross-process wiring is NOT claimed here: the parent side
//! must supply `parent_addr` and the full bidirectional live test (channel B,
//! recipe `f42.p15.surface`) is not yet available -> UNDECIDABLE.
//!
//! Root surfaces (`parent_id == None`) never bind a listener (`maybe_start`
//! is a no-op `Ok`), matching the "root has no backport connection" rule.

use std::io::{Read, Write};
use std::net::{SocketAddr, TcpListener, TcpStream};
use std::sync::{Arc, Mutex};

use crate::surface::protocol::{SurfaceContext, SurfaceMessage};

const READ_CHUNK: usize = 4096;
/// Drop a peer whose unterminated buffer grows beyond this (no unbounded loop).
const MAX_PEER_BUFFER: usize = 64 * 1024;

#[derive(Debug)]
struct Peer {
    stream: TcpStream,
    buf: Vec<u8>,
    eof: bool,
}

#[derive(Debug)]
struct Inner {
    listener: TcpListener,
    peers: Vec<Peer>,
}

#[derive(Debug)]
pub struct BackportServer {
    addr: SocketAddr,
    surface_id: String,
    inner: Mutex<Inner>,
}

impl BackportServer {
    pub fn bind(surface_id: &str) -> Result<Self, String> {
        let listener = TcpListener::bind(("127.0.0.1", 0))
            .map_err(|e| format!("backport bind failed: {e}"))?;
        listener
            .set_nonblocking(true)
            .map_err(|e| format!("backport listener nonblocking failed: {e}"))?;
        let addr = listener
            .local_addr()
            .map_err(|e| format!("backport local_addr failed: {e}"))?;
        Ok(BackportServer {
            addr,
            surface_id: surface_id.to_string(),
            inner: Mutex::new(Inner {
                listener,
                peers: Vec::new(),
            }),
        })
    }

    pub fn addr(&self) -> SocketAddr {
        self.addr
    }

    pub fn surface_id(&self) -> &str {
        &self.surface_id
    }

    pub fn peer_count(&self) -> usize {
        self.inner.lock().map(|i| i.peers.len()).unwrap_or(0)
    }

    /// Accept every pending connection (non-blocking).
    fn accept_pending(&self, inner: &mut Inner) -> Result<usize, String> {
        let mut accepted = 0;
        loop {
            match inner.listener.accept() {
                Ok((stream, _peer_addr)) => {
                    if stream.set_nonblocking(true).is_ok() {
                        inner.peers.push(Peer {
                            stream,
                            buf: Vec::new(),
                            eof: false,
                        });
                        accepted += 1;
                    }
                }
                Err(ref e) if e.kind() == std::io::ErrorKind::WouldBlock => break,
                Err(e) => return Err(format!("backport accept failed: {e}")),
            }
        }
        Ok(accepted)
    }

    /// Accept + read available frames. Returns `(frames, reject_reasons)`.
    pub fn poll(&self) -> (Vec<SurfaceMessage>, Vec<String>) {
        let mut frames = Vec::new();
        let mut rejects = Vec::new();
        let mut inner = match self.inner.lock() {
            Ok(inner) => inner,
            Err(_) => {
                rejects.push("backport server lock poisoned".to_string());
                return (frames, rejects);
            }
        };

        if let Err(e) = self.accept_pending(&mut inner) {
            rejects.push(e);
        }

        for peer in inner.peers.iter_mut() {
            read_available(peer, &mut frames, &mut rejects);
        }
        inner.peers.retain(|peer| !peer.eof);
        (frames, rejects)
    }

    /// Push a validated frame to every connected peer (parent -> child).
    /// Returns how many peers accepted the frame.
    pub fn push(&self, msg: &SurfaceMessage) -> Result<usize, String> {
        let line = msg.encode_line()?;
        let mut inner = self
            .inner
            .lock()
            .map_err(|_| "backport server lock poisoned".to_string())?;
        let mut sent = 0;
        inner.peers.retain_mut(|peer| {
            if peer.eof {
                return false;
            }
            if peer.stream.write_all(line.as_bytes()).is_ok() && peer.stream.flush().is_ok() {
                sent += 1;
                true
            } else {
                false
            }
        });
        Ok(sent)
    }
}

fn read_available(peer: &mut Peer, frames: &mut Vec<SurfaceMessage>, rejects: &mut Vec<String>) {
    let mut chunk = [0u8; READ_CHUNK];
    loop {
        match peer.stream.read(&mut chunk) {
            Ok(0) => {
                peer.eof = true;
                break;
            }
            Ok(n) => peer.buf.extend_from_slice(&chunk[..n]),
            Err(ref e) if e.kind() == std::io::ErrorKind::WouldBlock => break,
            Err(_) => {
                peer.eof = true;
                break;
            }
        }
    }

    while let Some(pos) = peer.buf.iter().position(|b| *b == b'\n') {
        let line: Vec<u8> = peer.buf.drain(..=pos).collect();
        let text = String::from_utf8_lossy(&line[..line.len() - 1]);
        if text.trim().is_empty() {
            continue;
        }
        match SurfaceMessage::decode_line(&text) {
            Ok(msg) => frames.push(msg),
            Err(e) => rejects.push(e),
        }
    }

    if peer.buf.len() > MAX_PEER_BUFFER {
        rejects.push(format!(
            "frame too large on backport peer (buffer {} bytes, no newline)",
            peer.buf.len()
        ));
        peer.buf.clear();
    }
}

/// Start the backport listener for a child surface. Root = no-op `Ok`.
/// Idempotent: repeated calls (app ticks) do not rebind.
pub fn maybe_start(ctx: &mut SurfaceContext) -> Result<(), String> {
    if ctx.is_root() {
        if ctx.service_state.is_empty() {
            ctx.service_state = "disabled(root)".to_string();
        }
        return Ok(());
    }
    if ctx.server.is_some() {
        return Ok(());
    }
    let server = BackportServer::bind(&ctx.surface_id)?;
    ctx.listen_addr = Some(format!("127.0.0.1:{}", server.addr().port()));
    ctx.service_state = format!(
        "listening:{}",
        ctx.listen_addr.as_deref().unwrap_or("")
    );
    ctx.server = Some(Arc::new(server));
    Ok(())
}

/// Drain frames for a context (empty if no listener is bound).
pub fn poll(ctx: &SurfaceContext) -> (Vec<SurfaceMessage>, Vec<String>) {
    match ctx.server.as_ref() {
        Some(server) => server.poll(),
        None => (Vec::new(), Vec::new()),
    }
}

/// Push a frame to connected peers (parent -> child direction).
pub fn push(
    ctx: &SurfaceContext,
    msg_type: &str,
    payload: serde_json::Value,
) -> Result<usize, String> {
    let msg = SurfaceMessage::new(msg_type, &ctx.surface_id, ctx.parent_id.clone(), payload)?;
    match ctx.server.as_ref() {
        Some(server) => server.push(&msg),
        None => Err("backport server not started (root surface or not attached yet)".to_string()),
    }
}

/// Drop the listener and all peers (no long-lived handle left behind).
pub fn shutdown(ctx: &mut SurfaceContext) {
    ctx.server = None;
    ctx.listen_addr = None;
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::surface::client;
    use std::io::Write;
    use std::time::{Duration, Instant};

    fn poll_until(
        ctx: &SurfaceContext,
        want_frames: usize,
        want_rejects: usize,
        budget: Duration,
    ) -> (Vec<SurfaceMessage>, Vec<String>) {
        let start = Instant::now();
        let mut frames = Vec::new();
        let mut rejects = Vec::new();
        while start.elapsed() < budget {
            let (f, r) = poll(ctx);
            frames.extend(f);
            rejects.extend(r);
            if frames.len() >= want_frames && rejects.len() >= want_rejects {
                break;
            }
            std::thread::sleep(Duration::from_millis(10));
        }
        (frames, rejects)
    }

    fn write_raw(addr: &str, line: &str) {
        let mut stream = TcpStream::connect(addr).expect("raw connect");
        stream
            .set_write_timeout(Some(Duration::from_millis(500)))
            .expect("raw write timeout");
        stream
            .write_all(format!("{line}\n").as_bytes())
            .expect("raw write");
        stream.flush().expect("raw flush");
    }

    #[test]
    fn root_surface_never_binds_backport() {
        let mut root = SurfaceContext::new_root("root");
        maybe_start(&mut root).expect("root maybe_start ok");
        assert!(root.listen_addr.is_none());
        assert!(!root.backport_bound());
        maybe_start(&mut root).expect("root maybe_start idempotent ok");
        assert!(root.listen_addr.is_none());
    }

    #[test]
    fn child_binds_once_and_bidirectional_frames_flow() {
        let mut parent =
            SurfaceContext::with_parent("surface-parent", "root", None);
        maybe_start(&mut parent).expect("parent maybe_start");
        let parent_addr = parent.listen_addr.clone().expect("parent listener");
        maybe_start(&mut parent).expect("parent maybe_start idempotent");
        assert_eq!(parent.listen_addr.as_deref(), Some(parent_addr.as_str()));

        let mut child = SurfaceContext::with_parent(
            "surface-child",
            "surface-parent",
            Some(parent_addr.clone()),
        );
        maybe_start(&mut child).expect("child maybe_start");
        let child_addr = child.listen_addr.clone().expect("child listener");
        assert!(child.can_attach());

        // child -> parent: surface.state
        client::send(&child, "surface.state", r#"{"attached":true}"#)
            .expect("child send surface.state");
        let (frames, rejects) = poll_until(&parent, 1, 0, Duration::from_millis(1000));
        assert!(rejects.is_empty(), "unexpected rejects: {rejects:?}");
        assert_eq!(frames.len(), 1, "expected one parent frame: {frames:?}");
        assert_eq!(frames[0].msg_type, "surface.state");
        assert_eq!(frames[0].surface_id, "surface-child");

        // parent -> child: surface.navigate
        let nav = SurfaceMessage::new(
            "surface.navigate",
            "surface-child",
            Some("surface-parent".to_string()),
            serde_json::json!({"view": "transcript"}),
        )
        .unwrap();
        client::send_to_addr(&child_addr, &nav).expect("parent send surface.navigate");
        let (frames, rejects) = poll_until(&child, 1, 0, Duration::from_millis(1000));
        assert!(rejects.is_empty(), "unexpected rejects: {rejects:?}");
        assert_eq!(frames.len(), 1, "expected one child frame: {frames:?}");
        assert_eq!(frames[0].msg_type, "surface.navigate");

        // wire-level decision.* frame must be rejected, never delivered
        write_raw(
            &parent_addr,
            r#"{"type":"decision.permission","surface_id":"surface-child","payload":{"allow":true}}"#,
        );
        let (frames, rejects) = poll_until(&parent, 0, 1, Duration::from_millis(800));
        assert!(frames.is_empty(), "decision frame must not be delivered: {frames:?}");
        assert_eq!(rejects.len(), 1, "expected one reject: {rejects:?}");
        assert!(
            rejects[0].contains("forbidden decision class"),
            "unexpected reject reason: {}",
            rejects[0]
        );

        // unknown class likewise rejected
        write_raw(&parent_addr, r#"{"type":"surface.evil"}"#);
        let (frames, rejects) = poll_until(&parent, 0, 1, Duration::from_millis(800));
        assert!(frames.is_empty());
        assert!(rejects.iter().any(|r| r.contains("unknown surface message class")));

        shutdown(&mut child);
        shutdown(&mut parent);
        assert!(!child.backport_bound());
        assert!(!parent.backport_bound());
    }

    #[test]
    fn push_without_listener_is_honest_error() {
        let root = SurfaceContext::new_root("root");
        let err = push(&root, "surface.navigate", serde_json::json!({})).unwrap_err();
        assert!(err.contains("backport server not started"), "got: {err}");
    }
}
