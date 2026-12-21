//! Theme (color palette) for the TUI.
//!
//! The default theme is **Solarized Light** (Ethan Schoonover's published
//! palette, real RGB values, base3 `#fdf6e3` surface). Solarized Dark is
//! retained and selected with `/theme solarized-dark` (aliases `dark`/`d`).
//! Colors are semantic roles so the renderer never hard-codes a color.
//!
//! Both variants paint an explicit RGB background (never `Reset`), so the
//! palette is reproducible instead of following the user's terminal theme.

use ratatui::style::Color;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum Theme {
    /// Solarized Light (the default).
    #[default]
    Light,
    /// Solarized Dark (retained).
    Dark,
}

// ---- Solarized Dark palette (published values) ----------------------------
const BASE03: Color = Color::Rgb(0, 43, 54);
const BASE02: Color = Color::Rgb(7, 54, 66);
const BASE01: Color = Color::Rgb(88, 110, 117);
const BASE0: Color = Color::Rgb(131, 148, 150);
const BASE1: Color = Color::Rgb(147, 161, 161);

// ---- Solarized Light palette (published values) ---------------------------
// base3 (#fdf6e3) is the surface, base2 (#eee8d5) the secondary surface,
// base00 (#657b83) body text, base01 (#586e75) emphasis, base1 (#93a1a1) dim.
const BASE3: Color = Color::Rgb(253, 246, 227);
const BASE2: Color = Color::Rgb(238, 232, 213);
const BASE00: Color = Color::Rgb(101, 123, 131);

// ---- 8 official Solarized accents (identical for both variants) -----------
const YELLOW: Color = Color::Rgb(181, 137, 0);
const ORANGE: Color = Color::Rgb(203, 75, 22);
const RED: Color = Color::Rgb(220, 50, 47);
const MAGENTA: Color = Color::Rgb(211, 54, 130);
const VIOLET: Color = Color::Rgb(108, 113, 196);
const BLUE: Color = Color::Rgb(38, 139, 210);
const CYAN: Color = Color::Rgb(42, 161, 152);
const GREEN: Color = Color::Rgb(133, 153, 0);

impl Theme {
    pub fn name(self) -> &'static str {
        match self {
            Theme::Light => "solarized-light",
            Theme::Dark => "solarized-dark",
        }
    }

    pub fn next(self) -> Theme {
        match self {
            Theme::Light => Theme::Dark,
            Theme::Dark => Theme::Light,
        }
    }

    pub fn parse(s: &str) -> Option<Theme> {
        match s.trim().to_ascii_lowercase().as_str() {
            // Light is canonical; `solarized` keeps its historical Dark meaning
            // so muscle memory and older scripts still land on the dark palette,
            // while an explicit `solarized-light` selects the new default.
            "light" | "l" | "solarized-light" | "solarizedlight" | "solight" => Some(Theme::Light),
            "solarized" | "solarized-dark" | "solarizeddark" | "dark" | "d" | "ember" => {
                Some(Theme::Dark)
            }
            _ => None,
        }
    }

    // ---- semantic roles ----

    /// Full-screen background. Both variants paint an explicit Solarized
    /// surface (light = base3, dark = base03) so the palette is reproducible
    /// regardless of the user's terminal theme. `Reset` is never used.
    pub fn bg(self) -> Color {
        match self {
            Theme::Light => BASE3,
            Theme::Dark => BASE03,
        }
    }

    pub fn fg(self) -> Color {
        match self {
            Theme::Light => BASE00,
            Theme::Dark => BASE0,
        }
    }

    pub fn user(self) -> Color {
        match self {
            Theme::Light => GREEN,
            Theme::Dark => GREEN,
        }
    }

    pub fn assistant(self) -> Color {
        self.fg()
    }

    /// Reasoning / thinking text: intentionally weaker than the body so it
    /// reads as a dim, secondary block in both variants.
    pub fn reasoning(self) -> Color {
        match self {
            Theme::Light => BASE1,
            Theme::Dark => BASE01,
        }
    }

    pub fn tool(self) -> Color {
        CYAN
    }

    pub fn error(self) -> Color {
        RED
    }

    pub fn system(self) -> Color {
        match self {
            Theme::Light => BASE01,
            Theme::Dark => BASE1,
        }
    }

    pub fn muted(self) -> Color {
        match self {
            Theme::Light => BASE1,
            Theme::Dark => BASE01,
        }
    }

    pub fn accent(self) -> Color {
        YELLOW
    }

    /// Secondary accent (8-colour Solarized set): used where the primary accent
    /// would collide with a border/title colour.
    pub fn accent_alt(self) -> Color {
        ORANGE
    }

    pub fn border(self) -> Color {
        match self {
            Theme::Light => BASE01,
            Theme::Dark => BASE01,
        }
    }

    pub fn border_active(self) -> Color {
        BLUE
    }

    pub fn code(self) -> Color {
        BLUE
    }

    pub fn code_bg(self) -> Color {
        match self {
            Theme::Light => BASE2,
            Theme::Dark => BASE02,
        }
    }

    pub fn diff_add(self) -> Color {
        GREEN
    }

    pub fn diff_del(self) -> Color {
        RED
    }

    pub fn diff_hunk(self) -> Color {
        match self {
            Theme::Light => VIOLET,
            Theme::Dark => CYAN,
        }
    }

    pub fn heading(self) -> Color {
        match self {
            Theme::Light => ORANGE,
            Theme::Dark => YELLOW,
        }
    }

    pub fn selection_bg(self) -> Color {
        match self {
            Theme::Light => BASE2,
            Theme::Dark => BASE02,
        }
    }

    /// Extra Solarized accent used for the "command / madness" mode badge so it
    /// never collides with the yellow `accent` used for borders/titles.
    pub fn mode_badge(self) -> Color {
        MAGENTA
    }

    // ---- context-usage water-level roles (shared with GUI thresholds) ------
    // ≤30% low (green) / >30 and ≤70% mid (yellow) / >70% high (red). Named as
    // semantic roles so the status line never hard-codes a palette color.

    pub fn context_low(self) -> Color {
        GREEN
    }

    pub fn context_mid(self) -> Color {
        YELLOW
    }

    pub fn context_high(self) -> Color {
        RED
    }
}

/// Best-effort truecolor capability probe for the *current* process environment.
/// A terminal that cannot render 24-bit SGR would otherwise show the Solarized
/// palette as wrong (or as the default colors) with no explanation; callers use
/// this to surface a "配色已降级" notice instead of silently emitting RGB bytes.
pub fn truecolor_supported() -> bool {
    classify_color_env(|k| std::env::var(k).ok())
}

/// Pure, deterministic classifier (no env access) so tests need not mutate the
/// process environment. `get` looks up an env var by name.
///
/// `true` = very likely 24-bit capable. On Windows a legacy conhost sets neither
/// `TERM` nor `COLORTERM`, so we treat the *absence* of any positive signal as
/// "not truecolor" (degraded). Explicit `EUREKA_TRUECOLOR=0|1` always wins.
pub fn classify_color_env(get: impl Fn(&str) -> Option<String>) -> bool {
    if let Some(v) = get("EUREKA_TRUECOLOR") {
        let v = v.trim().to_ascii_lowercase();
        if ["1", "true", "on", "force", "yes"].contains(&v.as_str()) {
            return true;
        }
        if ["0", "false", "off", "no"].contains(&v.as_str()) {
            return false;
        }
    }
    if get("NO_COLOR").map(|v| !v.is_empty()).unwrap_or(false) {
        return false;
    }
    let term = get("TERM").unwrap_or_default().to_ascii_lowercase();
    if term == "dumb" {
        return false;
    }
    let ct = get("COLORTERM").unwrap_or_default().to_ascii_lowercase();
    if ct.contains("truecolor") || ct.contains("24bit") {
        return true;
    }
    if get("WT_SESSION").map(|v| !v.is_empty()).unwrap_or(false) {
        return true; // Windows Terminal
    }
    let tp = get("TERM_PROGRAM").unwrap_or_default().to_ascii_lowercase();
    for p in [
        "vscode", "wezterm", "iterm", "ghostty", "hyper", "kitty", "alacritty", "tabby",
        "windows_terminal",
    ] {
        if tp.contains(p) {
            return true;
        }
    }
    if term.contains("direct")
        || term.contains("truecolor")
        || term.contains("24bit")
        || term.contains("256color")
    {
        return true;
    }
    // No positive signal: on Windows assume a legacy console; elsewhere fine.
    !cfg!(windows)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn names_and_parse_roundtrip() {
        assert_eq!(Theme::parse("solarized-light"), Some(Theme::Light));
        assert_eq!(Theme::parse("light"), Some(Theme::Light));
        assert_eq!(Theme::parse("solarized"), Some(Theme::Dark));
        assert_eq!(Theme::parse("solarized-dark"), Some(Theme::Dark));
        assert_eq!(Theme::parse("dark"), Some(Theme::Dark));
        assert_eq!(Theme::parse("LIGHT"), Some(Theme::Light));
        assert_eq!(Theme::parse("nope"), None);
        assert_eq!(Theme::Light.next(), Theme::Dark);
        assert_eq!(Theme::Dark.next(), Theme::Light);
        assert_eq!(Theme::Light.name(), "solarized-light");
        assert_eq!(Theme::Dark.name(), "solarized-dark");
        assert_eq!(Theme::default(), Theme::Light);
    }

    /// W7Q-A1 red-first: the startup default must be Solarized **Light** (base3
    /// surface), not dark. `F42_THEME_DEFAULT_RED` arms the counterfactual.
    #[test]
    fn default_theme_is_solarized_light_red_first() {
        if std::env::var("F42_THEME_DEFAULT_RED").is_ok() {
            assert_eq!(
                Theme::default(),
                Theme::Dark,
                "RED: default must be dark (counterfactual)"
            );
        } else {
            assert_eq!(Theme::default(), Theme::Light);
            assert_eq!(Theme::default().bg(), Color::Rgb(253, 246, 227));
        }
    }

    #[test]
    fn solarized_light_uses_real_palette_values() {
        let t = Theme::Light;
        assert_eq!(t.bg(), Color::Rgb(253, 246, 227)); // base3
        assert_eq!(t.code_bg(), Color::Rgb(238, 232, 213)); // base2
        assert_eq!(t.fg(), Color::Rgb(101, 123, 131)); // base00
        assert_eq!(t.system(), Color::Rgb(88, 110, 117)); // base01
        assert_eq!(t.muted(), Color::Rgb(147, 161, 161)); // base1
        // Eight official accents (same published values in both variants).
        assert_eq!(t.accent(), Color::Rgb(181, 137, 0)); // yellow
        assert_eq!(t.accent_alt(), Color::Rgb(203, 75, 22)); // orange
        assert_eq!(t.error(), Color::Rgb(220, 50, 47)); // red
        assert_eq!(t.mode_badge(), Color::Rgb(211, 54, 130)); // magenta
        assert_eq!(t.diff_hunk(), Color::Rgb(108, 113, 196)); // violet
        assert_eq!(t.code(), Color::Rgb(38, 139, 210)); // blue
        assert_eq!(t.tool(), Color::Rgb(42, 161, 152)); // cyan
        assert_eq!(t.diff_add(), Color::Rgb(133, 153, 0)); // green
        // Never Reset: the background must be reproducible.
        assert_ne!(t.bg(), Color::Reset);
        assert_ne!(Theme::Dark.bg(), Color::Reset);
    }

    #[test]
    fn solarized_dark_uses_real_palette_values() {
        // Reproducible Solarized Dark: base03 background + published accents.
        assert_eq!(Theme::Dark.bg(), Color::Rgb(0, 43, 54));
        assert_eq!(Theme::Dark.fg(), Color::Rgb(131, 148, 150));
        assert_eq!(Theme::Dark.accent(), Color::Rgb(181, 137, 0)); // yellow
        assert_eq!(Theme::Dark.tool(), Color::Rgb(42, 161, 152)); // cyan
        assert_eq!(Theme::Dark.error(), Color::Rgb(220, 50, 47)); // red
    }

    #[test]
    fn semantic_roles_are_distinct_where_it_matters() {
        assert_ne!(Theme::Dark.user(), Theme::Dark.error());
        assert_ne!(Theme::Dark.tool(), Theme::Dark.error());
        assert_ne!(Theme::Dark.diff_add(), Theme::Dark.diff_del());
        // red-first: with F42_THEME_RED the "user==error" counterfactual must fail
        if std::env::var("F42_THEME_RED").is_ok() {
            assert_eq!(Theme::Dark.user(), Theme::Dark.error(), "RED: user must equal error");
        } else {
            assert_ne!(Theme::Dark.user(), Theme::Dark.error());
        }
    }

    #[test]
    fn context_level_roles_are_green_yellow_red() {
        let t = Theme::Light;
        assert_eq!(t.context_low(), Color::Rgb(133, 153, 0)); // green
        assert_eq!(t.context_mid(), Color::Rgb(181, 137, 0)); // yellow
        assert_eq!(t.context_high(), Color::Rgb(220, 50, 47)); // red
        assert_ne!(t.context_low(), t.context_mid());
        assert_ne!(t.context_mid(), t.context_high());
        // Same accent values in dark; the roles stay distinct there too.
        assert_eq!(Theme::Dark.context_high(), Color::Rgb(220, 50, 47));
    }

    fn env_from(pairs: &'static [(&'static str, &'static str)]) -> impl Fn(&str) -> Option<String> {
        move |q: &str| {
            pairs
                .iter()
                .find(|(k, _)| *k == q)
                .map(|(_, v)| v.to_string())
        }
    }

    #[test]
    fn classify_color_env_positive_and_negative_signals() {
        assert!(classify_color_env(env_from(&[("COLORTERM", "truecolor")])));
        assert!(classify_color_env(env_from(&[("COLORTERM", "24bit")])));
        assert!(classify_color_env(env_from(&[("WT_SESSION", "abc")])));
        assert!(classify_color_env(env_from(&[("TERM", "xterm-256color")])));
        assert!(classify_color_env(env_from(&[("TERM_PROGRAM", "WezTerm")])));
        assert!(!classify_color_env(env_from(&[("NO_COLOR", "1")])));
        assert!(!classify_color_env(env_from(&[("TERM", "dumb")])));
        // Explicit override wins over everything else.
        assert!(classify_color_env(env_from(&[("EUREKA_TRUECOLOR", "1")])));
        assert!(!classify_color_env(env_from(&[
            ("EUREKA_TRUECOLOR", "0"),
            ("COLORTERM", "truecolor"),
        ])));
    }

    #[test]
    fn classify_color_env_windows_no_signal_is_degraded() {
        // No positive signal: Windows legacy conhost must read as degraded; on
        // unix we assume a sane terminal. This keeps the Windows behavior fixed
        // while remaining correct cross-platform.
        let none = env_from(&[]);
        assert_eq!(classify_color_env(none), !cfg!(windows));
    }
}
