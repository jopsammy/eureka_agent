//! `@` file-reference completion: a UI-agnostic workspace file index.
//!
//! This module owns the **shared semantics** a future GUI (Electron/TS) must
//! reproduce: which paths are indexed (skip rules), how a prefix is fuzzy
//! matched and ranked (fzf-style), the entry caps, and how a path renders as an
//! `@` token. It never touches the terminal, the bridge, or the render layer,
//! so it can be lifted into its own module/crate unchanged (see `API.md`-style
//! notes in the f42 delivery report for the module-17 extraction points).
//!
//! Sub-modules:
//! * [`scan`]  — bounded breadth-first walk (skip rules, caps, no symlink cycles)
//! * [`score`] — case-insensitive subsequence scoring
//! * [`index`] — snapshot + background builder + lock-free-ish queries

mod index;
mod scan;
mod score;

pub use index::{Candidate, FileIndex, IndexEvent, IndexState, Snapshot};
pub use scan::{is_binary_ext, should_skip_dir, ScanConfig, SKIP_DIRS};

/// Default hard cap on indexed entries (files + dirs).
pub const DEFAULT_MAX_ENTRIES: usize = 200_000;
/// Default maximum directory depth walked.
pub const DEFAULT_MAX_DEPTH: usize = 16;
/// Depth at which a partial ("shallow") snapshot is published for first-screen use.
pub const DEFAULT_SHALLOW_DEPTH: usize = 3;
/// Default number of candidates returned by a query.
pub const DEFAULT_LIMIT: usize = 50;
/// Hard upper bound on candidates any caller may request.
pub const MAX_LIMIT: usize = 200;

/// The `@` completion toggle: `EUREKA_TUI_AT_COMPLETE=0` disables it (default on).
///
/// Split from the env read so the decision is unit-testable without mutating
/// process-global environment state.
pub fn at_complete_enabled(value: Option<&str>) -> bool {
    !matches!(value, Some("0"))
}

pub fn enabled_from_env() -> bool {
    at_complete_enabled(std::env::var("EUREKA_TUI_AT_COMPLETE").ok().as_deref())
}

/// Render a workspace-relative path as the text to insert after `@`.
///
/// * Paths without whitespace are inserted bare: `@src/main.rs `.
/// * Paths containing whitespace are double-quoted so the token stays a single
///   unit: `@"dir/my file.rs" `; an embedded quote/backslash is escaped.
/// * Non-ASCII (CJK) characters are preserved verbatim (UTF-8).
///
/// A trailing space is always appended so the completion token terminates and
/// the panel does not immediately re-open on the completed path.
pub fn format_at_insertion(rel_path: &str) -> String {
    let needs_quote = rel_path.chars().any(char::is_whitespace);
    let mut s = String::with_capacity(rel_path.len() + 4);
    if needs_quote {
        s.push_str("@\"");
        for c in rel_path.chars() {
            if c == '"' || c == '\\' {
                s.push('\\');
            }
            s.push(c);
        }
        s.push_str("\" ");
    } else {
        s.push('@');
        s.push_str(rel_path);
        s.push(' ');
    }
    s
}

#[cfg(test)]
mod tests;
