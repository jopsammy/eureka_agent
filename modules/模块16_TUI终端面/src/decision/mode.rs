//! `SurfaceMode` = origin-based judgement (human spec 2026-11-26).
//!
//! Decision order (the machine parent token always wins — it cannot be
//! overridden by a human origin):
//!   1. `--surface-parent` (or `EUREKA_SURFACE_PARENT`) → `Spawned`
//!   2. `--surface-origin human:*` → `RootGui`
//!   3. a non-human explicit `--surface-origin` (machine) → `Spawned`
//!   4. stdin is an interactive console → `Root`
//!   5. otherwise (pipe / non-console / SSH) → `Spawned`
//!
//! "root" (terminal) and "root_gui" (GUI click-launched) both CAN decide inside
//! the TUI via a normal question box; only the origin label differs (UI/audit).
//! A spawned surface has **no** decision path (keys/reply not even assembled).

use std::io::IsTerminal;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SurfaceMode {
    /// Terminal-launched root (no token, interactive console stdin).
    Root,
    /// GUI click-launched root (`--surface-origin human:gui`).
    RootGui,
    /// Machine-command launched / piped / SSH — no decision channel.
    Spawned,
}

/// Pure decision function (unit-testable, no real argv/console needed).
pub fn decide(
    is_parent_token: bool,
    human_origin: bool,
    machine_origin: bool,
    stdin_is_console: bool,
) -> SurfaceMode {
    if is_parent_token || machine_origin {
        return SurfaceMode::Spawned;
    }
    if human_origin {
        return SurfaceMode::RootGui;
    }
    if stdin_is_console {
        SurfaceMode::Root
    } else {
        SurfaceMode::Spawned
    }
}

impl SurfaceMode {
    pub fn detect() -> Self {
        let args: Vec<String> = std::env::args().collect();
        let is_parent_token = args
            .iter()
            .any(|a| a == "--surface-parent" || a.starts_with("--surface-parent="))
            || std::env::var("EUREKA_SURFACE_PARENT")
                .map(|v| !v.is_empty())
                .unwrap_or(false);
        let origin = parse_origin(&args);
        let human_origin = origin
            .as_deref()
            .map(|o| o.to_ascii_lowercase().starts_with("human"))
            .unwrap_or(false);
        let machine_origin = origin.is_some() && !human_origin;
        let stdin_is_console = std::io::stdin().is_terminal();
        decide(is_parent_token, human_origin, machine_origin, stdin_is_console)
    }

    /// Root of either origin (terminal or GUI) can decide.
    pub fn is_root(self) -> bool {
        matches!(self, SurfaceMode::Root | SurfaceMode::RootGui)
    }

    pub fn is_root_gui(self) -> bool {
        matches!(self, SurfaceMode::RootGui)
    }

    /// Origin label for state export: terminal | gui | machine.
    pub fn origin(self) -> &'static str {
        match self {
            SurfaceMode::Root => "terminal",
            SurfaceMode::RootGui => "gui",
            SurfaceMode::Spawned => "machine",
        }
    }

    /// Surface-mode label for state export: root | root_gui | spawned.
    pub fn as_surface_mode(self) -> &'static str {
        match self {
            SurfaceMode::Root => "root",
            SurfaceMode::RootGui => "root_gui",
            SurfaceMode::Spawned => "spawned",
        }
    }
}

/// `--surface-origin <val>` / `--surface-origin=<val>` / `EUREKA_SURFACE_ORIGIN`.
fn parse_origin(args: &[String]) -> Option<String> {
    let mut i = 0;
    while i < args.len() {
        let a = args[i].as_str();
        if a == "--surface-origin" {
            return args.get(i + 1).cloned();
        }
        if let Some(v) = a.strip_prefix("--surface-origin=") {
            return Some(v.to_string());
        }
        i += 1;
    }
    std::env::var("EUREKA_SURFACE_ORIGIN")
        .ok()
        .filter(|s| !s.is_empty())
}

#[cfg(test)]
mod tests {
    use super::*;

    // ---- 5-row judgement matrix (all required) --------------------------------
    #[test]
    fn matrix_terminal_direct_is_root() {
        // no parent, no origin, console stdin
        assert_eq!(decide(false, false, false, true), SurfaceMode::Root);
    }

    #[test]
    fn matrix_gui_origin_is_root_gui() {
        // --surface-origin human:gui (console irrelevant)
        assert_eq!(decide(false, true, false, true), SurfaceMode::RootGui);
        assert_eq!(decide(false, true, false, false), SurfaceMode::RootGui);
    }

    #[test]
    fn matrix_parent_is_spawned() {
        // --surface-parent
        assert_eq!(decide(true, false, false, true), SurfaceMode::Spawned);
    }

    #[test]
    fn matrix_parent_overrides_human_origin() {
        // --surface-parent + --surface-origin human:gui -> spawned (machine wins)
        assert_eq!(decide(true, true, false, true), SurfaceMode::Spawned);
    }

    #[test]
    fn matrix_piped_stdin_is_spawned() {
        // pipe / non-console stdin, no tokens
        assert_eq!(decide(false, false, false, false), SurfaceMode::Spawned);
    }

    #[test]
    fn machine_origin_is_spawned_even_with_console() {
        // explicit non-human origin (machine) -> spawned
        assert_eq!(decide(false, false, true, true), SurfaceMode::Spawned);
    }

    #[test]
    fn root_and_root_gui_can_decide_spawned_cannot() {
        assert!(SurfaceMode::Root.is_root());
        assert!(SurfaceMode::RootGui.is_root());
        assert!(!SurfaceMode::Spawned.is_root());
        assert!(SurfaceMode::RootGui.is_root_gui());
        assert!(!SurfaceMode::Root.is_root_gui());
        assert_eq!(SurfaceMode::Root.origin(), "terminal");
        assert_eq!(SurfaceMode::RootGui.origin(), "gui");
        assert_eq!(SurfaceMode::Spawned.origin(), "machine");
        assert_eq!(SurfaceMode::RootGui.as_surface_mode(), "root_gui");
    }

    /// Cross-module read-only check: the backport protocol must reject any
    /// `decision.*` class.
    #[test]
    fn backport_protocol_rejects_decision_class() {
        assert!(crate::surface::protocol::classify("decision.permission").is_err());
        assert!(crate::surface::protocol::classify("decision").is_err());
    }

    /// Red-first hook. Default asserts parent+human still spawns. With
    /// `F42_P14_RED=1` it asserts the counterfactual (parent+human => RootGui),
    /// which must genuinely fail.
    #[test]
    fn red_first_parent_must_override_human_origin() {
        let m = decide(true, true, false, true);
        if std::env::var("F42_P14_RED").ok().as_deref() == Some("1") {
            assert_eq!(
                m,
                SurfaceMode::RootGui,
                "RED armed: counterfactual (parent+human => RootGui) must fail"
            );
        } else {
            assert_eq!(m, SurfaceMode::Spawned, "parent token must win over human origin");
        }
    }

    // ---- F702 S3-TUI: origin parsing / label closure (TUI-084/085/122) --------

    #[test]
    fn parse_origin_supports_both_forms_and_first_wins() {
        assert_eq!(
            parse_origin(&["p".to_string(), "--surface-origin".to_string(), "human:gui".to_string()])
                .as_deref(),
            Some("human:gui")
        );
        assert_eq!(
            parse_origin(&["p".to_string(), "--surface-origin=machine".to_string()]).as_deref(),
            Some("machine")
        );
        let both = vec![
            "p".to_string(),
            "--surface-origin=human:gui".to_string(),
            "--surface-origin".to_string(),
            "machine".to_string(),
        ];
        assert_eq!(parse_origin(&both).as_deref(), Some("human:gui"));
    }

    #[test]
    fn parse_origin_missing_value_is_none() {
        assert_eq!(
            parse_origin(&["p".to_string(), "--surface-origin".to_string()]),
            None
        );
    }

    #[test]
    fn parse_origin_without_flag_defers_to_env_only_when_set() {
        if std::env::var_os("EUREKA_SURFACE_ORIGIN").is_none() {
            assert_eq!(parse_origin(&["p".to_string()]), None);
        }
    }

    #[test]
    fn surface_mode_labels_are_complete() {
        assert_eq!(SurfaceMode::Root.as_surface_mode(), "root");
        assert_eq!(SurfaceMode::RootGui.as_surface_mode(), "root_gui");
        assert_eq!(SurfaceMode::Spawned.as_surface_mode(), "spawned");
        assert!(SurfaceMode::RootGui.is_root_gui());
        assert!(!SurfaceMode::Root.is_root_gui());
        assert!(!SurfaceMode::Spawned.is_root_gui());
        assert!(!SurfaceMode::Spawned.is_root());
    }

    #[test]
    fn decide_machine_origin_wins_defensively() {
        // detect() never reports human+machine together, but spawned must still
        // win if both flags are passed (defensive precedence).
        assert_eq!(decide(false, true, true, true), SurfaceMode::Spawned);
    }

    #[test]
    fn red_first_parse_origin_counterfactual() {
        let got = parse_origin(&["p".to_string(), "--surface-origin=machine".to_string()]);
        if std::env::var("F42_TUI_MODE_RED").is_ok() {
            assert_eq!(
                got.as_deref(),
                Some("human:gui"),
                "RED: equals form must parse as human:gui (counterfactual must fail)"
            );
        } else {
            assert_eq!(got.as_deref(), Some("machine"));
        }
    }
}
