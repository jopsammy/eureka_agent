//! Root / spawned gate for the decision path (spec §16.1, J2).
//!
//! Only a root surface may enter the decision path. A spawned surface reaches
//! `can_decide == false`, so the reply router is never enabled at runtime
//! (refused, not merely hidden in the UI).

use crate::decision::mode::SurfaceMode;

/// A surface may decide iff it is a root surface.
pub fn can_decide(mode: SurfaceMode) -> bool {
    mode.is_root()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn root_can_decide_spawned_cannot() {
        assert!(can_decide(SurfaceMode::Root));
        assert!(!can_decide(SurfaceMode::Spawned));
    }

    // ---- F702 S3-TUI: GUI-root gate (TUI-088) --------------------------------

    #[test]
    fn root_gui_can_decide() {
        assert!(can_decide(SurfaceMode::RootGui));
    }

    #[test]
    fn red_first_spawned_can_decide_counterfactual() {
        let got = can_decide(SurfaceMode::Spawned);
        if std::env::var("F42_TUI_ROOTTREE_RED").is_ok() {
            assert!(got, "RED: spawned can decide (counterfactual must fail)");
        } else {
            assert!(!got);
        }
    }
}
