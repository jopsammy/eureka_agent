//! TUI-side deep-link payload for IDE reveal (P1.8 product side).
//!
//! Reuses the EXISTING GUI deep-link scheme `eurekaagent://reveal` (cherry
//! `ProtocolClient.handleProtocolUrl`); this module only *produces* a payload
//! the GUI already consumes. It does NOT open a new channel, does NOT touch the
//! backport protocol, and carries no decision authority.
//!
//! Launch mode = OS ShellExecute via `rundll32 url.dll,FileProtocolHandler`
//! (equivalent to ShellExecute), fire-and-forget. NOTE: `cmd /c start "" "<url>"`
//! hangs with 0 frames in this environment (device-branch measured) and MUST NOT
//! be used; `explorer.exe "<url>"` is the fallback if rundll32 is unavailable.

/// Build `eurekaagent://reveal?path=<enc>&line=<n?>&lineEnd=<n?>&source=<src>`.
///
/// `path` MUST be absolute (drive-letter / UNC / POSIX). Relative or empty
/// paths are rejected (no payload is produced for illegal input).
pub fn build_reveal_url(
    path: &str,
    line: Option<u32>,
    line_end: Option<u32>,
    source: &str,
) -> Result<String, String> {
    let p = path.trim();
    if p.is_empty() {
        return Err("reveal: path is empty".to_string());
    }
    if p.chars().any(|c| c.is_control()) {
        return Err("reveal: path contains control characters".to_string());
    }
    if !is_absolute_path(p) {
        return Err(format!("reveal: path must be absolute, got {p:?}"));
    }
    let mut url = String::from("eurekaagent://reveal?path=");
    url.push_str(&encode_query_value(p));
    if let Some(l) = line {
        url.push_str(&format!("&line={l}"));
    }
    if let Some(le) = line_end {
        url.push_str(&format!("&lineEnd={le}"));
    }
    let src = if source.trim().is_empty() {
        "chat_ref"
    } else {
        source.trim()
    };
    url.push_str("&source=");
    url.push_str(&encode_query_value(src));
    Ok(url)
}

/// Absolute path check: drive-letter (`C:\`/`C:/`), UNC (`\\`/`//`), or POSIX (`/`).
pub fn is_absolute_path(p: &str) -> bool {
    let b = p.as_bytes();
    if p.starts_with("\\\\") || p.starts_with("//") {
        return true;
    }
    if b.len() >= 3
        && b[0].is_ascii_alphabetic()
        && b[1] == b':'
        && (b[2] == b'\\' || b[2] == b'/')
    {
        return true;
    }
    // POSIX absolute (but not the UNC double-slash handled above)
    p.starts_with('/') && !p.starts_with("//")
}

/// Percent-encode a query value; keeps path-friendly chars (`:/-_.~`), encodes
/// everything else (including backslash and space) so the URL is well-formed.
fn encode_query_value(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for &byte in s.as_bytes() {
        let c = byte as char;
        let keep = c.is_ascii_alphanumeric()
            || matches!(c, '-' | '_' | '.' | '~' | '/' | ':');
        if keep {
            out.push(c);
        } else {
            out.push('%');
            out.push_str(&format!("{byte:02X}"));
        }
    }
    out
}

// Launch mode = OS ShellExecute via `rundll32 url.dll,FileProtocolHandler`
// (equivalent to ShellExecute). NOTE: `cmd /c start "" "<url>"` hangs with 0
// frames in this environment (device-branch measured) and must NOT be used;
// `explorer.exe "<url>"` is the fallback if rundll32 is unavailable.

/// Build the fire-and-forget OS open command for a reveal URL.
///
/// Windows: `rundll32 url.dll,FileProtocolHandler "<url>"` (ShellExecute).
/// Non-Windows: `xdg-open "<url>"`.
pub struct OpenCommand {
    pub program: String,
    pub args: Vec<String>,
}

pub fn build_open_command(url: &str) -> OpenCommand {
    #[cfg(windows)]
    {
        OpenCommand {
            program: "rundll32".to_string(),
            args: vec!["url.dll,FileProtocolHandler".to_string(), url.to_string()],
        }
    }
    #[cfg(not(windows))]
    {
        OpenCommand {
            program: "xdg-open".to_string(),
            args: vec![url.to_string()],
        }
    }
}

/// Return the open command unless suppressed (`EUREKA_REVEAL_OPEN=0`). A
/// suppressed open yields `None` and spawns nothing (unit-testable).
pub fn open_command_for(url: &str, suppress: bool) -> Option<OpenCommand> {
    if suppress {
        None
    } else {
        Some(build_open_command(url))
    }
}

/// Spawn the open command fire-and-forget (no wait). Hidden (CREATE_NO_WINDOW).
/// On Windows, if `rundll32` fails to spawn, fall back to `explorer.exe "<url>"`.
#[cfg(windows)]
pub fn spawn_open(cmd: &OpenCommand) -> Result<(), String> {
    use std::os::windows::process::CommandExt;
    const CREATE_NO_WINDOW: u32 = 0x0800_0000;
    match std::process::Command::new(&cmd.program)
        .args(&cmd.args)
        .creation_flags(CREATE_NO_WINDOW)
        .spawn()
    {
        Ok(_child) => Ok(()),
        Err(_) => {
            // Fallback: explorer.exe "<url>" is also ShellExecute-based.
            std::process::Command::new("explorer")
                .args(&cmd.args)
                .creation_flags(CREATE_NO_WINDOW)
                .spawn()
                .map(|_| ())
                .map_err(|e| format!("open reveal via OS failed (rundll32 + explorer): {e}"))
        }
    }
}

#[cfg(not(windows))]
pub fn spawn_open(cmd: &OpenCommand) -> Result<(), String> {
    std::process::Command::new(&cmd.program)
        .args(&cmd.args)
        .spawn()
        .map(|_| ())
        .map_err(|e| format!("open reveal via OS failed: {e}"))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn builds_reveal_url_with_range() {
        let url = build_reveal_url(r"C:\work\a.rs", Some(12), Some(20), "chat_ref").unwrap();
        assert!(url.starts_with("eurekaagent://reveal?path="));
        assert!(url.contains("a.rs"));
        assert!(url.contains("&line=12"));
        assert!(url.contains("&lineEnd=20"));
        assert!(url.contains("&source=chat_ref"));
        // backslash/space are percent-encoded (well-formed URL)
        assert!(!url.contains('\\'), "raw backslash must be encoded: {url}");
    }

    #[test]
    fn encodes_spaces() {
        let url = build_reveal_url(r"C:\a b\c.rs", None, None, "").unwrap();
        assert!(url.contains("%20"), "space must be encoded: {url}");
        assert!(url.contains("source=chat_ref"), "empty source defaults to chat_ref");
    }

    #[test]
    fn rejects_relative_and_empty_paths() {
        assert!(build_reveal_url("src/a.rs", None, None, "x").is_err());
        assert!(build_reveal_url("", None, None, "x").is_err());
        assert!(build_reveal_url("   ", None, None, "x").is_err());
    }

    #[test]
    fn accepts_posix_and_unc() {
        assert!(is_absolute_path("/home/u/a.rs"));
        assert!(is_absolute_path(r"\\server\share\a.rs"));
        assert!(!is_absolute_path("a.rs"));
        assert!(!is_absolute_path("./a.rs"));
    }

    /// Red-first hook: with `F42_P18_RED=1` it asserts a RELATIVE path is
    /// accepted (the counterfactual), which must fail.
    #[test]
    fn red_first_relative_path_must_be_rejected() {
        let rel_ok = build_reveal_url("relative/a.rs", None, None, "x").is_ok();
        if std::env::var("F42_P18_RED").is_ok() {
            assert!(rel_ok, "RED armed: counterfactual (relative path accepted) must fail");
        } else {
            assert!(!rel_ok, "relative path must not produce a payload");
        }
    }

    #[cfg(windows)]
    #[test]
    fn open_command_uses_rundll32_fileprotocolhandler() {
        let url = "eurekaagent://reveal?path=C%3A%5Ca.rs&source=chat_ref";
        let cmd = build_open_command(url);
        assert_eq!(cmd.program.to_ascii_lowercase(), "rundll32");
        assert_eq!(cmd.args[0], "url.dll,FileProtocolHandler");
        assert!(cmd.args.iter().any(|a| a == url));
    }

    #[test]
    fn suppressed_open_returns_no_command() {
        assert!(open_command_for("eurekaagent://reveal?path=x", true).is_none());
        assert!(open_command_for("eurekaagent://reveal?path=x", false).is_some());
    }

    #[cfg(windows)]
    #[test]
    fn red_first_must_not_use_cmd_start() {
        let cmd = build_open_command("eurekaagent://reveal?path=x");
        let uses_cmd_start = cmd.program.to_ascii_lowercase().contains("cmd")
            || cmd.args.iter().any(|a| a == "start" || a == "/c");
        if std::env::var("F42_P18_CMD_RED").is_ok() {
            assert!(
                uses_cmd_start,
                "RED armed: counterfactual (still cmd /c start) must fail"
            );
        } else {
            assert!(
                !uses_cmd_start,
                "must NOT use cmd /c start (hangs in this env); use rundll32 url.dll,FileProtocolHandler"
            );
        }
    }
}
