//! Slash-command parsing and a pure intent table.
//!
//! `parse` only structures `/name args`; `dispatch` maps a `Command` to an
//! `Intent`. Neither performs I/O — no bridge calls, no file access — so the
//! whole command surface is unit-testable and can be driven from the UI loop.

#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Command {
    pub name: String,
    pub args: String,
}

/// Parse a leading-slash command line. Leading whitespace is tolerated.
/// Returns `None` when the line does not start with `/` after trimming.
pub fn parse(line: &str) -> Option<Command> {
    let trimmed = line.trim_start();
    if let Some(rest) = trimmed.strip_prefix('/') {
        let mut parts = rest.splitn(2, char::is_whitespace);
        let name = parts.next().unwrap_or("").to_string();
        let args = parts.next().unwrap_or("").to_string();
        Some(Command { name, args })
    } else {
        None
    }
}

/// Surface mode argument for `/mode`.
///
/// Intentionally independent of `decision::mode::SurfaceMode`: this is the
/// command-facing label only, so the command/display layer stays decoupled
/// from the security-critical mode detection.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ModeArg {
    Root,
    Spawned,
}

impl ModeArg {
    pub fn parse(s: &str) -> Option<Self> {
        match s.trim().to_ascii_lowercase().as_str() {
            "root" | "r" => Some(ModeArg::Root),
            "spawned" | "spawn" | "s" => Some(ModeArg::Spawned),
            _ => None,
        }
    }

    pub fn as_str(self) -> &'static str {
        match self {
            ModeArg::Root => "root",
            ModeArg::Spawned => "spawned",
        }
    }
}

/// Governance tier (贤者 / 指挥 / 指挥·议会 / 疯狂) — the 档位 the human sets via
/// the UI channel (`POST /api/governance/mode`). Distinct from the surface-origin
/// `ModeArg` above (root/spawned), which is a security-detection label.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum GovMode {
    /// 贤者 (常规档) — wire id `sage`.
    Sage,
    /// 指挥 (指挥档) — wire id `command`.
    Command,
    /// 指挥·议会 (指挥·议会档) — wire id `council`. 规则面与指挥档等同，另注：
    /// 议会行为纪律段（双代表协商），不切换当前 agent。
    Council,
    /// 疯狂 (狂奔档) — wire id `madness`.
    Madness,
}

impl GovMode {
    /// Wire value expected by the bridge (`TIER_TO_PRESET` keys).
    pub fn wire(self) -> &'static str {
        match self {
            GovMode::Sage => "sage",
            GovMode::Command => "command",
            GovMode::Council => "council",
            GovMode::Madness => "madness",
        }
    }

    pub fn label(self) -> &'static str {
        match self {
            GovMode::Sage => "贤者",
            GovMode::Command => "指挥",
            GovMode::Council => "议会",
            GovMode::Madness => "疯狂",
        }
    }

    pub fn next(self) -> GovMode {
        match self {
            GovMode::Sage => GovMode::Command,
            GovMode::Command => GovMode::Council,
            GovMode::Council => GovMode::Madness,
            GovMode::Madness => GovMode::Sage,
        }
    }

    pub fn parse(s: &str) -> Option<Self> {
        match s.trim().to_ascii_lowercase().as_str() {
            "sage" | "贤者" | "贤者档" | "常规档" | "常规" => Some(GovMode::Sage),
            "command" | "指挥" | "指挥档" | "指挥台" => Some(GovMode::Command),
            "council" | "议会" | "议会档" | "指挥·议会" | "指挥·议会档" => Some(GovMode::Council),
            "madness" | "疯狂" | "狂奔档" | "狂奔" => Some(GovMode::Madness),
            _ => None,
        }
    }
}

/// Structured outcome of a command. It is an *intent*, not an effect: the
/// caller (UI loop) decides whether / how to act on it.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Intent {
    Help,
    /// f48 E1: request quitting. On a root surface the app expands this into the
    /// "只关当前 TUI / 彻底关 eureka 系统" choice; on a spawned surface it only
    /// closes the current TUI.
    QuitCurrent,
    /// f48 E1: explicitly request the whole eureka system to quit (only honored
    /// on a root surface; spawned degrades to closing the current TUI).
    QuitSystem,
    Clear,
    SetMode(ModeArg),
    /// Show the current governance tier (`GET /api/governance/mode`).
    ModeInfo,
    /// Switch the governance tier (`POST /api/governance/mode`).
    SetGovMode(GovMode),
    /// W4a: explicit unified reasoning level (`auto|off|low|medium|high|max`).
    /// Only parsed here; body dispatch (`variant`) is W4b, so the caller must
    /// not assume it has been sent to the kernel.
    SetThink(String),
    Retarget(String),
    /// Create a fresh session and switch to it.
    NewSession,
    /// Refresh + list known sessions.
    ListSessions,
    /// Switch to a session by index (from the list) or id.
    SwitchSession(String),
    /// Fork the current session from its newest user message (bare `/fork`) or
    /// from an explicit message id (`/fork <messageID>`), then switch to the
    /// child session.
    ForkSession(Option<String>),
    /// Compact the current session via the bridge (`POST /api/session/:id/
    /// summarize`). This is the human-initiated manual entry; it is *not* the
    /// tier-gated agent-exposed compaction capability.
    CompactSession,
    /// `/compact cancel` — terminate the active compaction operation.
    CompactCancel,
    /// `/compact summary` — view the last applied compaction summary.
    CompactSummary,
    /// Switch the color theme (`dark` | `light`).
    SetTheme(String),
    /// Show the current custom-agent binding for the active session (`/agent` /
    /// `/agent info`).
    AgentInfo,
    /// List the available custom agents (`/agent list`, `/agents` alias).
    AgentList,
    /// Bind the active session to a custom agent (`/agent set <id>`).
    SetAgent(String),
    /// Unbind the active session back to `eureka` (`/agent off`).
    AgentOff,
    /// Bare `/workspace`: show the current workspace root.
    WorkspaceInfo,
    /// `/workspace <abs path>`: switch the active workspace root.
    SetWorkspace(String),
    Error(CommandError),
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum CommandError {
    UnknownCommand {
        name: String,
    },
    MissingArgument {
        command: String,
        usage: &'static str,
    },
    InvalidArgument {
        command: String,
        value: String,
        expected: &'static str,
    },
}

impl CommandError {
    /// Human-readable message for the status bar / helper line.
    pub fn message(&self) -> String {
        match self {
            CommandError::UnknownCommand { name } => {
                format!("未知命令: /{name}（输入 /help 查看命令）")
            }
            CommandError::MissingArgument { command, usage } => {
                format!("/{command} 缺少参数，用法: {usage}")
            }
            CommandError::InvalidArgument {
                command,
                value,
                expected,
            } => format!("/{command} 参数无效: {value}（期望: {expected}）"),
        }
    }
}

impl std::fmt::Display for CommandError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.message())
    }
}

#[derive(Debug, Clone, Copy)]
pub struct CommandSpec {
    pub name: &'static str,
    pub usage: &'static str,
    pub summary: &'static str,
}

/// Canonical command table. Aliases are handled in `dispatch` but are not
/// listed here; `/help` renders from this table.
pub const COMMAND_TABLE: &[CommandSpec] = &[
    CommandSpec {
        name: "help",
        usage: "/help",
        summary: "显示命令帮助",
    },
    CommandSpec {
        name: "quit",
        usage: "/quit",
        summary: "退出 TUI",
    },
    CommandSpec {
        name: "clear",
        usage: "/clear",
        summary: "清空当前输入",
    },
    CommandSpec {
        name: "mode",
        usage: "/mode <sage|command|council|madness>",
        summary: "查看/切换档位（贤者·指挥·议会·疯狂）",
    },
    CommandSpec {
        name: "retarget",
        usage: "/retarget <bridge_url>",
        summary: "切换桥目标（仅返回意图）",
    },
    CommandSpec {
        name: "new",
        usage: "/new",
        summary: "新建会话并切换",
    },
    CommandSpec {
        name: "sessions",
        usage: "/sessions",
        summary: "列出会话（/switch 切换）",
    },
    CommandSpec {
        name: "switch",
        usage: "/switch <编号|id>",
        summary: "切换到指定会话",
    },
    CommandSpec {
        name: "fork",
        usage: "/fork [messageID]",
        summary: "从最新用户消息分叉当前会话并切换（可显式指定 messageID）",
    },
    CommandSpec {
        name: "compact",
        usage: "/compact [cancel|summary]",
        summary: "压缩当前会话（人类手动；cancel 终止 / summary 查看摘要）",
    },
    CommandSpec {
        name: "theme",
        usage: "/theme <dark|light>",
        summary: "切换配色主题",
    },
    CommandSpec {
        name: "think",
        usage: "/think <auto|off|low|medium|high|max>",
        summary: "设置思考档位（下发待接线）",
    },
    CommandSpec {
        name: "agent",
        usage: "/agent [info|list|set <id>|off]",
        summary: "查看/切换自定义代理（套皮；/agents 列表别名）",
    },
    CommandSpec {
        name: "workspace",
        usage: "/workspace [path]",
        summary: "查看/切换当前工程仓路径",
    },
];

/// Canonical vocabulary accepted by `/think` without a live catalog. The app
/// path uses the catalog-declared levels instead (see [`dispatch_with_levels`]).
pub const DEFAULT_THINK_LEVELS: &[&str] =
    &["auto", "off", "low", "medium", "high", "max"];

/// Map a parsed command to a structured intent. Pure: performs no I/O.
///
/// `/think` accepts [`DEFAULT_THINK_LEVELS`] here; the runtime UI path calls
/// [`dispatch_with_levels`] with the levels the provider catalog actually
/// declares (so `xhigh` is accepted only when declared).
pub fn dispatch(command: &Command) -> Intent {
    dispatch_impl(command, None)
}

/// Catalog-aware dispatch. `allowed_think_levels` is the authoritative set for
/// `/think` (empty is treated as auto-only, never as "anything goes").
pub fn dispatch_with_levels(command: &Command, allowed_think_levels: &[String]) -> Intent {
    dispatch_impl(command, Some(allowed_think_levels))
}

fn dispatch_impl(command: &Command, allowed_think_levels: Option<&[String]>) -> Intent {
    match command.name.trim() {
        "help" | "?" => Intent::Help,
        "quit" | "exit" | "q" => Intent::QuitCurrent,
        "clear" | "cls" => Intent::Clear,
        "mode" => {
            let arg = command.args.trim();
            if arg.is_empty() {
                // Bare `/mode` shows the current governance tier.
                Intent::ModeInfo
            } else if let Some(g) = GovMode::parse(arg) {
                Intent::SetGovMode(g)
            } else {
                match ModeArg::parse(arg) {
                    // Backward-compatible surface-origin display (root|spawned).
                    Some(mode) => Intent::SetMode(mode),
                    None => Intent::Error(CommandError::InvalidArgument {
                        command: "mode".to_string(),
                        value: arg.to_string(),
                        expected: "sage|command|council|madness",
                    }),
                }
            }
        }
        "think" => {
            let arg = command.args.trim();
            if arg.is_empty() {
                Intent::Error(CommandError::MissingArgument {
                    command: "think".to_string(),
                    usage: "/think <auto|off|low|medium|high|max>",
                })
            } else {
                let level = arg.to_ascii_lowercase();
                let allowed = match allowed_think_levels {
                    Some(levels) if !levels.is_empty() => {
                        levels.iter().any(|l| l == &level)
                    }
                    Some(_) => level == "auto",
                    None => DEFAULT_THINK_LEVELS.contains(&level.as_str()),
                };
                if allowed {
                    Intent::SetThink(level)
                } else {
                    Intent::Error(CommandError::InvalidArgument {
                        command: "think".to_string(),
                        value: arg.to_string(),
                        expected: "auto|off|low|medium|high|max",
                    })
                }
            }
        }
        "retarget" => {
            let url = command.args.trim();
            if url.is_empty() {
                Intent::Error(CommandError::MissingArgument {
                    command: "retarget".to_string(),
                    usage: "/retarget <bridge_url>",
                })
            } else {
                Intent::Retarget(url.to_string())
            }
        }
        "new" => Intent::NewSession,
        "sessions" | "ls" | "list" => Intent::ListSessions,
        "switch" => {
            let arg = command.args.trim();
            if arg.is_empty() {
                Intent::Error(CommandError::MissingArgument {
                    command: "switch".to_string(),
                    usage: "/switch <编号|id>",
                })
            } else {
                Intent::SwitchSession(arg.to_string())
            }
        }
        "fork" => {
            let arg = command.args.trim();
            if arg.is_empty() {
                Intent::ForkSession(None)
            } else {
                Intent::ForkSession(Some(arg.to_string()))
            }
        }
        // Human-initiated manual compaction. `cancel` terminates the active
        // operation, `summary` opens the last applied summary; a bare call (or
        // an unknown token) starts / retries and is resolved by the app.
        "compact" => match command.args.trim().to_ascii_lowercase().as_str() {
            "cancel" => Intent::CompactCancel,
            "summary" => Intent::CompactSummary,
            _ => Intent::CompactSession,
        },
        "theme" => {
            let arg = command.args.trim();
            if arg.is_empty() {
                Intent::Error(CommandError::MissingArgument {
                    command: "theme".to_string(),
                    usage: "/theme <dark|light>",
                })
            } else {
                Intent::SetTheme(arg.to_string())
            }
        }
        // `/agents` is a legacy alias for `/agent list`.
        "agents" => Intent::AgentList,
        "agent" => dispatch_agent(command.args.trim()),
        "workspace" => {
            let arg = command.args.trim();
            if arg.is_empty() {
                Intent::WorkspaceInfo
            } else {
                Intent::SetWorkspace(arg.to_string())
            }
        }
        other => Intent::Error(CommandError::UnknownCommand {
            name: other.to_string(),
        }),
    }
}

/// Sub-command dispatch for the `/agent` family. `arg` is the already-trimmed
/// argument text after `agent`.
///
/// Grammar (B1 skeleton):
/// - empty / `info` -> [`Intent::AgentInfo`]
/// - `list`         -> [`Intent::AgentList`]
/// - `set <id>`     -> [`Intent::SetAgent`] (missing id is a typed error)
/// - `off`          -> [`Intent::AgentOff`]
fn dispatch_agent(arg: &str) -> Intent {
    let mut parts = arg.splitn(2, char::is_whitespace);
    let sub = parts.next().unwrap_or("").trim();
    let rest = parts.next().unwrap_or("").trim();
    match sub {
        "" | "info" => Intent::AgentInfo,
        "list" => Intent::AgentList,
        "off" => Intent::AgentOff,
        "set" => {
            if rest.is_empty() {
                Intent::Error(CommandError::MissingArgument {
                    command: "agent set".to_string(),
                    usage: "/agent set <id>",
                })
            } else {
                Intent::SetAgent(rest.to_string())
            }
        }
        other => Intent::Error(CommandError::InvalidArgument {
            command: "agent".to_string(),
            value: other.to_string(),
            expected: "info|list|set <id>|off",
        }),
    }
}

/// Convenience entry point for the UI loop: parse + dispatch.
/// `None` when the line is not a command (i.e. ordinary input).
///
/// Bare `?` is a help alias even without a leading slash. `parse` only accepts
/// slash-prefixed lines, so without this branch `?` would fall through to the
/// prompt path and be sent to the model. Resolve it through the same `dispatch`
/// alias table so `?` and `/help` share one source of truth.
pub fn handle_line(line: &str) -> Option<Intent> {
    if line.trim() == "?" {
        return Some(dispatch(&Command {
            name: "?".to_string(),
            args: String::new(),
        }));
    }
    parse(line).map(|c| dispatch(&c))
}

/// Catalog-aware [`handle_line`]. Only `/think` consumes `allowed_think_levels`;
/// every other command behaves identically. An empty level set means auto-only.
pub fn handle_line_with_levels(line: &str, allowed_think_levels: &[String]) -> Option<Intent> {
    if line.trim() == "?" {
        return Some(dispatch_with_levels(
            &Command {
                name: "?".to_string(),
                args: String::new(),
            },
            allowed_think_levels,
        ));
    }
    parse(line).map(|c| dispatch_with_levels(&c, allowed_think_levels))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parse_slash_command() {
        let cmd = parse("/mode root").unwrap();
        assert_eq!(cmd.name, "mode");
        assert_eq!(cmd.args.trim(), "root");
    }

    #[test]
    fn parse_non_command_is_none() {
        assert!(parse("hello world").is_none());
        assert!(parse("").is_none());
    }

    #[test]
    fn parse_tolerates_leading_whitespace() {
        let cmd = parse("   /help").unwrap();
        assert_eq!(cmd.name, "help");
        assert!(cmd.args.is_empty());
    }

    #[test]
    fn dispatch_known_commands() {
        assert_eq!(dispatch(&parse("/help").unwrap()), Intent::Help);
        assert_eq!(dispatch(&parse("/quit").unwrap()), Intent::QuitCurrent);
        assert_eq!(dispatch(&parse("/clear").unwrap()), Intent::Clear);
        assert_eq!(
            dispatch(&parse("/mode root").unwrap()),
            Intent::SetMode(ModeArg::Root)
        );
        assert_eq!(
            dispatch(&parse("/retarget http://127.0.0.1:8770").unwrap()),
            Intent::Retarget("http://127.0.0.1:8770".to_string())
        );
    }

    #[test]
    fn dispatch_unknown_is_error() {
        let intent = dispatch(&parse("/nonesuch").unwrap());
        match intent {
            Intent::Error(CommandError::UnknownCommand { name }) => {
                assert_eq!(name, "nonesuch")
            }
            other => panic!("expected unknown-command error, got {other:?}"),
        }
    }

    #[test]
    fn dispatch_mode_argument_validation() {
        assert_eq!(
            dispatch(&parse("/mode spawned").unwrap()),
            Intent::SetMode(ModeArg::Spawned)
        );
        // Bare /mode now shows the governance tier.
        assert_eq!(dispatch(&parse("/mode").unwrap()), Intent::ModeInfo);
        // Governance tiers resolve to SetGovMode.
        for (arg, expected) in [
            ("sage", GovMode::Sage),
            ("command", GovMode::Command),
            ("council", GovMode::Council),
            ("madness", GovMode::Madness),
            ("贤者", GovMode::Sage),
            ("指挥", GovMode::Command),
            ("议会", GovMode::Council),
            ("议会档", GovMode::Council),
            ("指挥·议会", GovMode::Council),
            ("指挥·议会档", GovMode::Council),
            ("疯狂", GovMode::Madness),
        ] {
            assert_eq!(
                dispatch(&parse(&format!("/mode {arg}")).unwrap()),
                Intent::SetGovMode(expected),
                "mode arg {arg:?}"
            );
        }
        assert!(matches!(
            dispatch(&parse("/mode nonsense").unwrap()),
            Intent::Error(CommandError::InvalidArgument { .. })
        ));
    }

    #[test]
    fn dispatch_mode_council_is_set_gov_mode() {
        // Explicit fourth-tier dispatch path (`/mode council`).
        assert_eq!(
            dispatch(&parse("/mode council").unwrap()),
            Intent::SetGovMode(GovMode::Council)
        );
    }

    #[test]
    fn dispatch_retarget_requires_url() {
        assert!(matches!(
            dispatch(&parse("/retarget").unwrap()),
            Intent::Error(CommandError::MissingArgument { .. })
        ));
    }

    #[test]
    fn command_table_entries_dispatchable() {
        for spec in COMMAND_TABLE {
            let args = match spec.name {
                "mode" => "root",
                "think" => "auto",
                "retarget" => "http://127.0.0.1:8770",
                _ => "",
            };
            let line = format!("/{} {}", spec.name, args);
            let intent = dispatch(&parse(&line).unwrap());
            assert!(
                !matches!(
                    intent,
                    Intent::Error(CommandError::UnknownCommand { .. })
                ),
                "table entry /{} should not be unknown, got {intent:?}",
                spec.name
            );
        }
    }

    #[test]
    fn dispatch_workspace_command() {
        assert_eq!(
            dispatch(&parse("/workspace").unwrap()),
            Intent::WorkspaceInfo
        );
        assert_eq!(
            dispatch(&parse("/workspace   ").unwrap()),
            Intent::WorkspaceInfo
        );
        assert_eq!(
            dispatch(&parse("/workspace D:/eureka_agent").unwrap()),
            Intent::SetWorkspace("D:/eureka_agent".to_string())
        );
        assert_eq!(
            dispatch(&parse("/workspace  D:\\proj  ").unwrap()),
            Intent::SetWorkspace("D:\\proj".to_string())
        );
        let spec = COMMAND_TABLE
            .iter()
            .find(|s| s.name == "workspace")
            .expect("COMMAND_TABLE must include workspace");
        assert_eq!(spec.usage, "/workspace [path]");
    }

    #[test]
    fn handle_line_none_for_plain_input() {
        assert!(handle_line("just text").is_none());
        assert_eq!(handle_line("/help"), Some(Intent::Help));
    }

    #[test]
    fn dispatch_session_management_commands() {
        assert_eq!(dispatch(&parse("/new").unwrap()), Intent::NewSession);
        assert_eq!(dispatch(&parse("/sessions").unwrap()), Intent::ListSessions);
        assert_eq!(dispatch(&parse("/ls").unwrap()), Intent::ListSessions);
        assert_eq!(
            dispatch(&parse("/switch 2").unwrap()),
            Intent::SwitchSession("2".to_string())
        );
        assert!(matches!(
            dispatch(&parse("/switch").unwrap()),
            Intent::Error(CommandError::MissingArgument { .. })
        ));
    }

    #[test]
    fn dispatch_fork_command() {
        // Bare `/fork` forks from the newest user message (caller resolves it).
        assert_eq!(dispatch(&parse("/fork").unwrap()), Intent::ForkSession(None));
        // Whitespace-only args are still "no explicit message id".
        assert_eq!(dispatch(&parse("/fork   ").unwrap()), Intent::ForkSession(None));
        // An explicit message id is carried verbatim (trimmed).
        assert_eq!(
            dispatch(&parse("/fork msg_x").unwrap()),
            Intent::ForkSession(Some("msg_x".to_string()))
        );
        assert_eq!(
            dispatch(&parse("/fork  msg_x  ").unwrap()),
            Intent::ForkSession(Some("msg_x".to_string()))
        );
        // The command table advertises /fork.
        assert!(
            COMMAND_TABLE.iter().any(|s| s.name == "fork"),
            "COMMAND_TABLE must include fork"
        );
    }

    #[test]
    fn dispatch_compact_command() {
        // A bare `/compact` starts / retries the human manual compaction entry.
        assert_eq!(dispatch(&parse("/compact").unwrap()), Intent::CompactSession);
        assert_eq!(
            dispatch(&parse("/compact   ").unwrap()),
            Intent::CompactSession
        );
        // `/compact cancel` / `/compact summary` route to their subcommands.
        assert_eq!(
            dispatch(&parse("/compact cancel").unwrap()),
            Intent::CompactCancel
        );
        assert_eq!(
            dispatch(&parse("/compact CANCEL").unwrap()),
            Intent::CompactCancel
        );
        assert_eq!(
            dispatch(&parse("/compact summary").unwrap()),
            Intent::CompactSummary
        );
        // An unknown trailing token is not a subcommand: it falls back to start.
        assert_eq!(
            dispatch(&parse("/compact foo").unwrap()),
            Intent::CompactSession
        );
        // The command table advertises /compact with usage + summary.
        let spec = COMMAND_TABLE
            .iter()
            .find(|s| s.name == "compact")
            .expect("COMMAND_TABLE must include compact");
        assert_eq!(spec.usage, "/compact [cancel|summary]");
        assert!(spec.summary.contains("压缩"));
    }

    #[test]
    fn dispatch_theme_command() {
        assert_eq!(
            dispatch(&parse("/theme dark").unwrap()),
            Intent::SetTheme("dark".to_string())
        );
        assert!(matches!(
            dispatch(&parse("/theme").unwrap()),
            Intent::Error(CommandError::MissingArgument { .. })
        ));
    }

    /// Red-first probe: with `P13_RED` set it asserts the counterfactual
    /// (unknown command resolves to Help) and must fail; without it asserts
    /// the real rejection and passes. Same test, two runs.
    #[test]
    fn p13_red_unknown_command() {
        let intent = dispatch(&parse("/definitely-unknown").unwrap());
        if std::env::var("P13_RED").is_ok() {
            assert_eq!(intent, Intent::Help, "counterfactual: unknown -> Help (must fail in RED)");
        } else {
            assert!(matches!(
                intent,
                Intent::Error(CommandError::UnknownCommand { .. })
            ));
        }
    }

    // ---- F702 S3-TUI: alias / table / error-message closure (TUI-003..010) ----

    #[test]
    fn aliases_map_to_the_same_intent_as_canonical() {
        assert_eq!(dispatch(&parse("/?").unwrap()), Intent::Help);
        assert_eq!(dispatch(&parse("/exit").unwrap()), Intent::QuitCurrent);
        assert_eq!(dispatch(&parse("/q").unwrap()), Intent::QuitCurrent);
        assert_eq!(dispatch(&parse("/cls").unwrap()), Intent::Clear);
        assert_eq!(dispatch(&parse("/list").unwrap()), Intent::ListSessions);
        for (alias, mode) in [
            ("r", ModeArg::Root),
            ("spawn", ModeArg::Spawned),
            ("s", ModeArg::Spawned),
            ("ROOT", ModeArg::Root),
            (" Spawned ", ModeArg::Spawned),
        ] {
            assert_eq!(
                dispatch(&parse(&format!("/mode {alias}")).unwrap()),
                Intent::SetMode(mode),
                "mode alias {alias:?}"
            );
        }
    }

    #[test]
    fn canonical_table_covers_all_commands_in_order() {
        let names: Vec<&str> = COMMAND_TABLE.iter().map(|s| s.name).collect();
        assert_eq!(
            names,
            vec![
                "help", "quit", "clear", "mode", "retarget", "new", "sessions", "switch",
                "fork", "compact", "theme", "think", "agent", "workspace"
            ]
        );
        // `/mode` usage advertises all four tiers (not the pre-council three).
        let mode_spec = COMMAND_TABLE
            .iter()
            .find(|s| s.name == "mode")
            .expect("mode spec");
        assert_eq!(mode_spec.usage, "/mode <sage|command|council|madness>");
        let cases = [
            ("/help", Intent::Help),
            ("/quit", Intent::QuitCurrent),
            ("/clear", Intent::Clear),
            ("/mode root", Intent::SetMode(ModeArg::Root)),
            ("/think auto", Intent::SetThink("auto".to_string())),
            ("/retarget u", Intent::Retarget("u".to_string())),
            ("/new", Intent::NewSession),
            ("/sessions", Intent::ListSessions),
            ("/switch 1", Intent::SwitchSession("1".to_string())),
            ("/fork", Intent::ForkSession(None)),
            ("/fork msg_x", Intent::ForkSession(Some("msg_x".to_string()))),
            ("/compact", Intent::CompactSession),
            ("/theme dark", Intent::SetTheme("dark".to_string())),
            ("/agent", Intent::AgentInfo),
            ("/workspace", Intent::WorkspaceInfo),
            (
                "/workspace D:/p",
                Intent::SetWorkspace("D:/p".to_string()),
            ),
        ];
        for (line, expected) in cases {
            assert_eq!(dispatch(&parse(line).unwrap()), expected, "line {line}");
        }
    }

    #[test]
    fn empty_slash_is_unknown_with_empty_name() {
        for line in ["/", "/   "] {
            assert_eq!(
                dispatch(&parse(line).unwrap()),
                Intent::Error(CommandError::UnknownCommand {
                    name: String::new()
                }),
                "line {line:?}"
            );
        }
    }

    #[test]
    fn parse_keeps_raw_args_after_first_split() {
        let cmd = parse("/mode   root   extra").unwrap();
        assert_eq!(cmd.name, "mode");
        assert_eq!(cmd.args, "  root   extra", "args stay raw until dispatch trims");
        assert_eq!(
            dispatch(&cmd),
            Intent::Error(CommandError::InvalidArgument {
                command: "mode".to_string(),
                value: "root   extra".to_string(),
                expected: "sage|command|council|madness",
            })
        );
    }

    #[test]
    fn mode_arg_parse_and_as_str_roundtrip() {
        assert_eq!(ModeArg::parse("root"), Some(ModeArg::Root));
        assert_eq!(ModeArg::parse(" r "), Some(ModeArg::Root));
        assert_eq!(ModeArg::parse("SPAWN"), Some(ModeArg::Spawned));
        assert_eq!(ModeArg::parse("spawned"), Some(ModeArg::Spawned));
        assert_eq!(ModeArg::parse("gui"), None);
        assert_eq!(ModeArg::Root.as_str(), "root");
        assert_eq!(ModeArg::Spawned.as_str(), "spawned");
    }

    #[test]
    fn gov_mode_wire_label_cycle_red_first() {
        assert_eq!(GovMode::Sage.wire(), "sage");
        assert_eq!(GovMode::Command.wire(), "command");
        assert_eq!(GovMode::Council.wire(), "council");
        assert_eq!(GovMode::Madness.wire(), "madness");
        assert_eq!(GovMode::Sage.label(), "贤者");
        assert_eq!(GovMode::Command.label(), "指挥");
        assert_eq!(GovMode::Council.label(), "议会");
        assert_eq!(GovMode::Madness.label(), "疯狂");
        // Full four-tier cycle: Sage → Command → Council → Madness → Sage.
        assert_eq!(GovMode::Sage.next(), GovMode::Command);
        assert_eq!(GovMode::Command.next(), GovMode::Council);
        assert_eq!(GovMode::Council.next(), GovMode::Madness);
        assert_eq!(GovMode::Madness.next(), GovMode::Sage);
        // red-first: counterfactual expects the wire id where the label belongs.
        if std::env::var("F42_GOVMODE_RED").is_ok() {
            assert_eq!(GovMode::Sage.label(), "sage", "RED: label must be wire id");
        } else {
            assert_eq!(GovMode::Sage.label(), "贤者");
        }
    }

    #[test]
    fn command_error_messages_are_actionable() {
        let unknown = CommandError::UnknownCommand {
            name: "nope".to_string(),
        };
        assert!(unknown.message().contains("未知命令"));
        assert!(unknown.message().contains("/help"));

        let missing = CommandError::MissingArgument {
            command: "mode".to_string(),
            usage: "/mode <root|spawned>",
        };
        assert!(missing.message().contains("缺少参数"));
        assert!(missing.message().contains("/mode <root|spawned>"));

        let invalid = CommandError::InvalidArgument {
            command: "theme".to_string(),
            value: "neon".to_string(),
            expected: "dark|light",
        };
        let msg = invalid.message();
        assert!(msg.contains("参数无效") && msg.contains("neon") && msg.contains("dark|light"));
        assert_eq!(format!("{invalid}"), msg, "Display must mirror message()");
    }

    #[test]
    fn dispatch_theme_forwards_aliases_to_theme_layer() {
        // `/theme` is a pass-through: the theme layer owns alias resolution.
        for v in ["dark", "d", "ember", "light", "l", "DARK"] {
            assert_eq!(
                dispatch(&parse(&format!("/theme {v}")).unwrap()),
                Intent::SetTheme(v.to_string()),
                "theme value {v:?}"
            );
        }
    }

    /// TUI-001b red-first: bare `?` (no leading slash) must resolve to Help and
    /// never fall through to the prompt path (`None`). With `TUI_001B_RED` set
    /// it asserts the buggy counterfactual (`None`) and fails once fixed.
    #[test]
    fn tui_001b_bare_question_mark_is_help() {
        if std::env::var("TUI_001B_RED").is_ok() {
            assert_eq!(
                handle_line("?"),
                None,
                "counterfactual: bare ? treated as a plain prompt"
            );
        } else {
            assert_eq!(handle_line("?"), Some(Intent::Help));
            assert_eq!(
                handle_line(" ? "),
                Some(Intent::Help),
                "surrounding whitespace tolerated"
            );
            // Ordinary input must stay prompt input (no overreach).
            assert!(handle_line("help me").is_none(), "bare 'help me' stays a prompt");
            assert!(handle_line("just text").is_none());
        }
    }

    // ---- f45 P13: /agent command family + /agents alias ----

    #[test]
    fn dispatch_agent_family() {
        assert_eq!(dispatch(&parse("/agent").unwrap()), Intent::AgentInfo);
        assert_eq!(dispatch(&parse("/agent info").unwrap()), Intent::AgentInfo);
        assert_eq!(dispatch(&parse("/agent list").unwrap()), Intent::AgentList);
        assert_eq!(
            dispatch(&parse("/agent set my-agent").unwrap()),
            Intent::SetAgent("my-agent".to_string())
        );
        assert_eq!(dispatch(&parse("/agent off").unwrap()), Intent::AgentOff);
    }

    #[test]
    fn agents_alias_is_agent_list() {
        assert_eq!(dispatch(&parse("/agents").unwrap()), Intent::AgentList);
        // The alias and the canonical substring share one intent.
        assert_eq!(
            dispatch(&parse("/agents").unwrap()),
            dispatch(&parse("/agent list").unwrap())
        );
    }

    #[test]
    fn agent_set_missing_id_is_typed_error() {
        match dispatch(&parse("/agent set").unwrap()) {
            Intent::Error(CommandError::MissingArgument { command, usage }) => {
                assert_eq!(command, "agent set");
                assert!(usage.contains("<id>"), "usage: {usage}");
            }
            other => panic!("expected missing-argument, got {other:?}"),
        }
        // Trailing whitespace after `set` is still a missing id.
        assert!(matches!(
            dispatch(&parse("/agent set   ").unwrap()),
            Intent::Error(CommandError::MissingArgument { .. })
        ));
    }

    #[test]
    fn agent_unknown_subcommand_is_invalid_error() {
        match dispatch(&parse("/agent frobnicate").unwrap()) {
            Intent::Error(CommandError::InvalidArgument { command, value, expected }) => {
                assert_eq!(command, "agent");
                assert_eq!(value, "frobnicate");
                assert!(expected.contains("info") && expected.contains("off"));
            }
            other => panic!("expected invalid-argument, got {other:?}"),
        }
    }

    #[test]
    fn red_first_alias_must_not_quit_counterfactual() {
        let got = dispatch(&parse("/q").unwrap());
        if std::env::var("F42_TUI_CMD_RED").is_ok() {
            assert_eq!(
                got,
                Intent::Help,
                "RED: alias /q must resolve to Help (counterfactual must fail)"
            );
        } else {
            assert_eq!(got, Intent::QuitCurrent);
        }
    }

    // ---- f48 E1: quit intent split -----------------------------------------

    #[test]
    fn quit_aliases_map_to_quit_current() {
        for line in ["/quit", "/exit", "/q"] {
            assert_eq!(
                dispatch(&parse(line).unwrap()),
                Intent::QuitCurrent,
                "line {line}"
            );
        }
    }

    #[test]
    fn quit_system_intent_exists_and_is_constructible() {
        // Not produced by the command table (root expands via a dialog), but the
        // variant must exist and be usable by the app's routing layer.
        let intent = Intent::QuitSystem;
        assert_eq!(intent, Intent::QuitSystem);
        assert_ne!(intent, Intent::QuitCurrent);
    }

    // ---- W4a: /think unified reasoning level parsing -----------------------

    #[test]
    fn dispatch_think_legal_levels() {
        for level in ["auto", "off", "low", "medium", "high", "max"] {
            assert_eq!(
                dispatch(&parse(&format!("/think {level}")).unwrap()),
                Intent::SetThink(level.to_string()),
                "level {level:?}"
            );
        }
    }

    #[test]
    fn dispatch_think_normalizes_case_and_whitespace() {
        assert_eq!(
            dispatch(&parse("/think   AUTO  ").unwrap()),
            Intent::SetThink("auto".to_string())
        );
        assert_eq!(
            dispatch(&parse("/think High").unwrap()),
            Intent::SetThink("high".to_string())
        );
    }

    #[test]
    fn dispatch_think_missing_arg_is_typed_error() {
        for line in ["/think", "/think   "] {
            match dispatch(&parse(line).unwrap()) {
                Intent::Error(CommandError::MissingArgument { command, usage }) => {
                    assert_eq!(command, "think");
                    assert!(usage.contains("auto|off|low|medium|high|max"), "usage: {usage}");
                }
                other => panic!("expected missing-argument for {line:?}, got {other:?}"),
            }
        }
    }

    #[test]
    fn dispatch_think_invalid_level_is_typed_error() {
        match dispatch(&parse("/think turbo").unwrap()) {
            Intent::Error(CommandError::InvalidArgument { command, value, expected }) => {
                assert_eq!(command, "think");
                assert_eq!(value, "turbo");
                assert_eq!(expected, "auto|off|low|medium|high|max");
            }
            other => panic!("expected invalid-argument, got {other:?}"),
        }
    }

    #[test]
    fn think_table_contract_and_help_usage() {
        let spec = COMMAND_TABLE
            .iter()
            .find(|s| s.name == "think")
            .expect("COMMAND_TABLE must include think");
        assert_eq!(spec.usage, "/think <auto|off|low|medium|high|max>");
        for level in ["auto", "off", "low", "medium", "high", "max"] {
            assert!(spec.usage.contains(level), "help usage must advertise {level}");
        }
    }

    #[test]
    fn catalog_levels_gate_think_and_allow_xhigh_when_declared() {
        let levels: Vec<String> = ["auto", "high", "xhigh"]
            .iter()
            .map(|s| s.to_string())
            .collect();
        assert_eq!(
            dispatch_with_levels(&parse("/think xhigh").unwrap(), &levels),
            Intent::SetThink("xhigh".to_string())
        );
        assert_eq!(
            dispatch_with_levels(&parse("/think HIGH").unwrap(), &levels),
            Intent::SetThink("high".to_string())
        );
        assert!(matches!(
            dispatch_with_levels(&parse("/think medium").unwrap(), &levels),
            Intent::Error(CommandError::InvalidArgument { .. })
        ));
    }

    #[test]
    fn catalog_unreachable_high_is_rejected_red_first() {
        let got = dispatch_with_levels(&parse("/think high").unwrap(), &[]);
        if std::env::var("W4D_CATALOG_RED").is_ok() {
            assert_eq!(
                got,
                Intent::SetThink("high".to_string()),
                "RED: unreachable catalog must wrongly allow high (counterfactual)"
            );
        } else {
            assert!(
                matches!(got, Intent::Error(CommandError::InvalidArgument { .. })),
                "empty/unreachable catalog may only allow auto, got {got:?}"
            );
        }
    }

    #[test]
    fn empty_catalog_levels_allow_only_auto() {
        assert_eq!(
            dispatch_with_levels(&parse("/think auto").unwrap(), &[]),
            Intent::SetThink("auto".to_string())
        );
        for level in ["off", "low", "medium", "high", "max", "xhigh"] {
            assert!(
                matches!(
                    dispatch_with_levels(&parse(&format!("/think {level}")).unwrap(), &[]),
                    Intent::Error(CommandError::InvalidArgument { .. })
                ),
                "empty catalog must reject {level}"
            );
        }
        // `handle_line_with_levels` follows the same gate.
        assert!(matches!(
            handle_line_with_levels("/think high", &[]),
            Some(Intent::Error(CommandError::InvalidArgument { .. }))
        ));
    }
}
