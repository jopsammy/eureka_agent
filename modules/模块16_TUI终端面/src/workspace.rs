//! Workspace-root resolution, comparison and display helpers (module16 TUI).

use std::path::Path;

pub const WORKSPACE_ROOT_ENV: &str = "EUREKA_TUI_WORKSPACE_ROOT";

/// Initial workspace root: env `EUREKA_TUI_WORKSPACE_ROOT` trimmed non-empty
/// wins; otherwise the process cwd; finally "." as a non-empty fallback.
pub fn resolve_initial_workspace(env_value: Option<&str>, cwd: Option<&str>) -> String {
    if let Some(v) = env_value {
        let t = v.trim();
        if !t.is_empty() {
            return t.to_string();
        }
    }
    if let Some(c) = cwd {
        let t = c.trim();
        if !t.is_empty() {
            return t.to_string();
        }
    }
    ".".to_string()
}

/// Comparison key for a workspace root (never used for display):
/// trim, `\` -> `/`, strip trailing `/` (root `/` is preserved), then lowercase
/// only on Windows or for Windows drive-shaped paths (`X:` / `X:/...`).
/// POSIX paths on non-Windows stay case-sensitive.
pub fn normalize_workspace_key(raw: &str) -> String {
    normalize_workspace_key_with(raw, cfg!(windows))
}

/// Testable form of [`normalize_workspace_key`] with an explicit OS flag.
pub fn normalize_workspace_key_with(raw: &str, windows: bool) -> String {
    let mut s = raw.trim().replace('\\', "/");
    while s.len() > 1 && s.ends_with('/') {
        s.pop();
    }
    if s.is_empty() {
        return String::new();
    }
    let bytes = s.as_bytes();
    let has_drive = bytes.len() >= 2
        && bytes[0].is_ascii_alphabetic()
        && bytes[1] == b':'
        && (bytes.len() == 2 || bytes[2] == b'/');
    if windows || has_drive {
        s.to_lowercase()
    } else {
        s
    }
}

/// Strict comparison: both sides must normalize to a non-empty key and match.
/// A missing/blank workspace never matches anything.
pub fn workspace_matches(current: &str, candidate: Option<&str>) -> bool {
    let cur = normalize_workspace_key(current);
    if cur.is_empty() {
        return false;
    }
    match candidate {
        Some(c) => {
            let other = normalize_workspace_key(c);
            !other.is_empty() && other == cur
        }
        None => false,
    }
}

/// True when `s` looks like a Windows-shaped path: drive letter (`X:` or
/// `X:/`) or UNC (`\\server`), or any path on a Windows host.
fn is_windows_shaped(s: &str) -> bool {
    let b = s.as_bytes();
    let drive = b.len() >= 2 && b[0].is_ascii_alphabetic() && b[1] == b':';
    let unc = s.starts_with("\\\\");
    drive || unc || cfg!(windows)
}

/// Status-bar label: basename of the workspace root; if the path has no
/// basename (e.g. a drive root) fall back to the trimmed original string.
///
/// Windows-shaped paths (drive `X:` / UNC `\\` — or any path on a Windows
/// host) get `\` -> `/` before `Path::file_name()` so they render correctly on
/// Linux where `\` is not a separator. On POSIX a backslash is a legal file
/// name character (`/tmp/a\b`), so it is left alone there. The fallback below
/// returns the un-normalised `stripped` (a path with no file name at all, e.g.
/// a drive root).
pub fn workspace_basename(root: &str) -> String {
    let trimmed = root.trim();
    let stripped = trimmed.trim_end_matches(['/', '\\']);
    if stripped.is_empty() {
        return trimmed.to_string();
    }
    let normalized = if is_windows_shaped(stripped) {
        stripped.replace('\\', "/")
    } else {
        stripped.to_string()
    };
    Path::new(&normalized)
        .file_name()
        .map(|n| n.to_string_lossy().to_string())
        .filter(|s| !s.is_empty())
        .unwrap_or_else(|| stripped.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn initial_workspace_prefers_env_then_cwd_then_dot() {
        assert_eq!(
            resolve_initial_workspace(Some("  D:\\proj  "), Some("C:\\cwd")),
            "D:\\proj"
        );
        assert_eq!(
            resolve_initial_workspace(Some("   "), Some("C:\\cwd")),
            "C:\\cwd"
        );
        assert_eq!(resolve_initial_workspace(None, Some("C:\\cwd")), "C:\\cwd");
        assert_eq!(resolve_initial_workspace(None, Some("")), ".");
        assert_eq!(resolve_initial_workspace(None, None), ".");
    }

    #[test]
    fn normalization_trims_slashes_and_lowercases() {
        assert_eq!(
            normalize_workspace_key("  D:\\Eureka\\Agent\\  "),
            "d:/eureka/agent"
        );
        assert_eq!(
            normalize_workspace_key("d:/eureka/agent/"),
            "d:/eureka/agent"
        );
        assert_eq!(normalize_workspace_key("   "), "");
        assert_eq!(normalize_workspace_key("C:\\"), "c:");
    }

    #[test]
    fn normalization_preserves_root_slash() {
        assert_eq!(normalize_workspace_key_with("/", false), "/");
        assert_eq!(normalize_workspace_key_with("/", true), "/");
        assert_eq!(normalize_workspace_key_with("///", false), "/");
        assert_eq!(normalize_workspace_key_with("//", true), "/");
        assert!(workspace_matches("/", Some("/")));
        assert!(workspace_matches("/", Some("//")));
        assert!(!workspace_matches("/", Some("")));
        assert!(!workspace_matches("/", None));
    }

    #[test]
    fn normalization_case_rules_depend_on_windows_or_drive_shape() {
        // Non-Windows POSIX paths stay case-sensitive.
        assert_eq!(
            normalize_workspace_key_with("/Home/User/", false),
            "/Home/User"
        );
        assert_ne!(
            normalize_workspace_key_with("/Home/User", false),
            normalize_workspace_key_with("/home/user", false)
        );
        // Windows-drive-shaped paths are lowercased even off Windows (drive
        // letter included).
        assert_eq!(normalize_workspace_key_with("D:\\Proj\\", false), "d:/proj");
        assert_eq!(normalize_workspace_key_with("d:/Proj/", false), "d:/proj");
        assert_eq!(normalize_workspace_key_with("C:", false), "c:");
        // Explicit Windows mode lowercases everything.
        assert_eq!(
            normalize_workspace_key_with("/Home/User/", true),
            "/home/user"
        );
    }

    #[test]
    fn matching_is_strict_and_missing_never_matches() {
        assert!(workspace_matches(
            "D:\\Eureka\\Agent",
            Some("d:/eureka/agent/")
        ));
        assert!(!workspace_matches("D:\\proj", Some("D:\\other")));
        assert!(!workspace_matches("D:\\proj", None));
        assert!(!workspace_matches("D:\\proj", Some("")));
        assert!(!workspace_matches("", Some("D:\\proj")));
        assert!(!workspace_matches("", Some("")));
        assert!(!workspace_matches("", None));
    }

    #[test]
    fn basename_is_last_segment() {
        assert_eq!(workspace_basename("D:\\eureka_agent"), "eureka_agent");
        assert_eq!(workspace_basename("d:/eureka_agent/"), "eureka_agent");
        assert_eq!(workspace_basename("  D:\\work\\proj  "), "proj");
        // UNC (backslash) is Windows-shaped.
        assert_eq!(workspace_basename("\\\\server\\share\\proj\\"), "proj");
    }

    #[test]
    fn basename_posix_keeps_backslash_in_filename() {
        // On POSIX a backslash is a legal filename char: normalization must
        // not turn `/tmp/a\b` into `/tmp/a/b`.
        if !cfg!(windows) {
            assert_eq!(workspace_basename("/tmp/a\\b"), "a\\b");
        }
        assert_eq!(workspace_basename("/home/user/项目"), "项目");
    }
}
