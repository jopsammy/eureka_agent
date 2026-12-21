//! Decision reply router (spec §16.1 / S4).
//!
//! A spawned surface has **no** decision path: every entry returns `E_NOT_ROOT`
//! at runtime (the path is refused, not merely hidden), and the UI never
//! registers decision keys on a spawned surface. A root surface may submit a
//! governance question decision (see `app::App::submit_decision`). Tool
//! *permission* replies do not exist in the product route and are not routed
//! here — the only decision transport is `/api/governance/submission/{sid}/reply`.

use crate::decision::mode::SurfaceMode;

/// Policy gate: root is authorised, spawned is refused.
pub fn submit_reply(mode: SurfaceMode, _request_id: &str, _decision: &str) -> Result<(), String> {
    if !mode.is_root() {
        return Err("E_NOT_ROOT: spawned surface has no decision path".to_string());
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn spawned_reply_is_refused_at_runtime() {
        let err = submit_reply(SurfaceMode::Spawned, "req-1", "allow").unwrap_err();
        assert!(
            err.contains("E_NOT_ROOT"),
            "spawned must be refused with E_NOT_ROOT, got: {err}"
        );
    }

    #[test]
    fn root_reply_is_authorised() {
        // Root is authorised by the policy gate; the actual HTTP submit needs a
        // reachable bridge (covered by channel B / live), not this unit test.
        assert!(submit_reply(SurfaceMode::Root, "req-1", "allow").is_ok());
    }

    // ---- F702 S3-TUI: root-tier policy closure (TUI-090/092) -----------------

    #[test]
    fn root_gui_is_authorised_like_root() {
        assert!(submit_reply(SurfaceMode::RootGui, "req-1", "deny").is_ok());
    }

    #[test]
    fn root_is_authorised_for_any_decision_value() {
        for decision in ["allow", "deny", "once", "always", "reject", ""] {
            assert!(
                submit_reply(SurfaceMode::Root, "r", decision).is_ok(),
                "decision {decision:?}"
            );
        }
    }

    #[test]
    fn spawned_refusal_is_explicit_and_names_the_gate() {
        let err = submit_reply(SurfaceMode::Spawned, "", "allow").unwrap_err();
        assert!(err.contains("E_NOT_ROOT"));
        assert!(err.contains("spawned"));
    }

    #[test]
    fn red_first_spawned_must_be_authorised_counterfactual() {
        let res = submit_reply(SurfaceMode::Spawned, "r", "allow");
        if std::env::var("F42_TUI_REPLY_RED").is_ok() {
            assert!(
                res.is_ok(),
                "RED: spawned must be authorised (counterfactual must fail)"
            );
        } else {
            assert!(res.is_err());
        }
    }
}
