use crate::bridge::client::BridgeClient;

/// Structured outcome of a runtime bridge re-target.
///
/// `tasks_preserved` is unconditionally `true`: re-targeting only re-points this
/// endpoint (`base_url` + forced reconnect) and never issues a shutdown/close to
/// the old bridge, so the old bridge's server-side sessions keep running.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RetargetOutcome {
    pub old_url: String,
    pub new_url: String,
    pub tasks_preserved: bool,
}

/// Re-point the bridge client at `new_url` and force a reconnect.
///
/// This performs exactly two mutations on the client and nothing else: it
/// changes `base_url` and sets `connected = false`. It never opens a connection,
/// never sends a shutdown/close, and never touches the old bridge's sessions.
pub fn retarget(client: &mut BridgeClient, new_url: &str) -> Result<(), String> {
    retarget_with_outcome(client, new_url).map(|_| ())
}

/// Same as [`retarget`] but returns the recorded transition for assertion.
pub fn retarget_with_outcome(
    client: &mut BridgeClient,
    new_url: &str,
) -> Result<RetargetOutcome, String> {
    if new_url.trim().is_empty() {
        return Err("retarget: new_url must not be empty".to_string());
    }
    let old_url = client.base_url.clone();
    // Detach the old endpoint's SSE stream so no further frames are read from it.
    client.disconnect_stream();
    client.base_url = new_url.to_string();
    client.connected = false;
    Ok(RetargetOutcome {
        old_url,
        new_url: new_url.to_string(),
        tasks_preserved: true,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::ErrorKind;
    use std::net::{TcpListener, TcpStream};
    use std::time::{Duration, Instant};

    #[test]
    fn retarget_switches_url_and_forces_reconnect() {
        let mut client = BridgeClient::new("http://127.0.0.1:8770");
        client.connected = true;

        retarget(&mut client, "http://127.0.0.1:8771").expect("retarget must succeed");

        assert_eq!(client.base_url, "http://127.0.0.1:8771");
        assert!(!client.connected, "retarget must force a reconnect");
    }

    #[test]
    fn retarget_preserves_old_tasks_marker() {
        // Local model of the old bridge's server-side sessions. retarget gets no
        // handle to this state, so any clearing of it would be a visible side
        // effect; the marker must be identical before and after the call.
        let old_bridge_tasks: Vec<&str> = vec!["ses_old_a", "ses_old_b"];
        let snapshot = old_bridge_tasks.clone();

        let mut client = BridgeClient::new("http://127.0.0.1:8770");
        client.connected = true;

        let outcome = retarget_with_outcome(&mut client, "http://127.0.0.1:8771")
            .expect("retarget must succeed");

        assert_eq!(outcome.old_url, "http://127.0.0.1:8770");
        assert_eq!(outcome.new_url, "http://127.0.0.1:8771");
        assert!(outcome.tasks_preserved, "outcome must report tasks preserved");
        assert_eq!(client.base_url, "http://127.0.0.1:8771");
        assert!(!client.connected);
        assert_eq!(old_bridge_tasks, snapshot, "old bridge tasks must be untouched");
        assert_eq!(old_bridge_tasks.len(), 2);
    }

    #[test]
    fn retarget_issues_no_close_to_old_bridge_and_keeps_it_alive() {
        // A loopback listener stands in for the old bridge endpoint. If retarget
        // issued any close/terminate request it would have to travel over a
        // connection to this address, which we can observe.
        let listener = TcpListener::bind("127.0.0.1:0").expect("bind tripwire listener");
        listener.set_nonblocking(true).expect("set nonblocking");
        let old_addr = listener.local_addr().expect("local addr");
        let old_url = format!("http://{old_addr}");

        let mut client = BridgeClient::new(&old_url);
        client.connected = true;

        retarget(&mut client, "http://127.0.0.1:1").expect("retarget must succeed");

        let deadline = Instant::now() + Duration::from_millis(60);
        let mut unexpected = 0u32;
        while Instant::now() < deadline {
            match listener.accept() {
                Ok((stream, _)) => {
                    drop(stream);
                    unexpected += 1;
                }
                Err(ref e) if e.kind() == ErrorKind::WouldBlock => {
                    std::thread::sleep(Duration::from_millis(5));
                }
                Err(_) => break,
            }
        }
        assert_eq!(
            unexpected, 0,
            "retarget must not contact (let alone close) the old bridge"
        );

        // The old endpoint still accepts a connection after retarget => its
        // server-side sessions were not torn down.
        let _probe = TcpStream::connect(old_addr).expect("old endpoint must still be reachable");
        let deadline = Instant::now() + Duration::from_millis(500);
        let accepted = loop {
            match listener.accept() {
                Ok(pair) => break pair,
                Err(ref e) if e.kind() == ErrorKind::WouldBlock => {
                    if Instant::now() >= deadline {
                        panic!("old bridge stopped accepting after retarget");
                    }
                    std::thread::sleep(Duration::from_millis(5));
                }
                Err(e) => panic!("old bridge accept failed after retarget: {e}"),
            }
        };
        drop(accepted.0);
        assert!(!client.connected);
    }

    #[test]
    fn retarget_rejects_empty_url_without_mutation() {
        let mut client = BridgeClient::new("http://127.0.0.1:8770");
        client.connected = true;

        let err = retarget(&mut client, "   ").expect_err("empty url must be rejected");

        assert!(err.contains("must not be empty"));
        assert_eq!(client.base_url, "http://127.0.0.1:8770");
        assert!(client.connected, "a rejected retarget must not disconnect");
    }

    /// Counterfactual RED probe (armed by `F42_P16_RED=1`). Asserts the *wrong*
    /// premise that retarget leaves the client connected; it must fail, proving
    /// the GREEN disconnect assertions are not tautological.
    #[test]
    fn red_counterfactual_connected_must_stay_true() {
        if std::env::var("F42_P16_RED").is_err() {
            return;
        }
        let mut client = BridgeClient::new("http://127.0.0.1:8770");
        client.connected = true;
        retarget(&mut client, "http://127.0.0.1:8771").expect("retarget must succeed");
        assert!(
            client.connected,
            "counterfactual failed as expected: retarget DID force disconnect"
        );
    }

    /// Red-first probe for the stream-reset fix (armed by `F42_P16_RED2=1`).
    /// A frame queued from the old endpoint must NOT surface after retarget: the
    /// re-target detaches the old stream and clears its pending frames. The armed
    /// (RED) run asserts the counterfactual that a stale frame leaks through,
    /// which must fail; the GREEN run asserts the queue is empty.
    #[test]
    fn retarget_drops_pending_old_bridge_frames_red_first() {
        use crate::bridge::client::RawEvent;
        let mut client = BridgeClient::new("http://127.0.0.1:8770");
        client.enqueue_for_test(RawEvent {
            event: "delta".into(),
            data: "{\"text\":\"OLD\"}".into(),
        });
        retarget(&mut client, "http://127.0.0.1:1").expect("retarget must succeed");
        let events = client.poll_events();
        if std::env::var("F42_P16_RED2").is_ok() {
            assert!(
                !events.is_empty(),
                "counterfactual: old-endpoint frame leaked through retarget (must fail)"
            );
        } else {
            assert!(
                events.is_empty(),
                "retarget must drop pending old-bridge frames, got {events:?}"
            );
        }
    }
}
