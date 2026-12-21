//! Modal popup state machine plus pure status-bar text helpers.
//!
//! `Modal` tracks the top of a small dialog stack (info / confirm / list) and
//! can hold under-layers so nested opens are restored on close. The text
//! helpers are **pure functions** so the renderer can reuse them without owning
//! state and they can be asserted directly in unit tests. Nothing here touches
//! the bridge or the filesystem.

use crate::ui::command::ModeArg;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum ModalKind {
    #[default]
    Info,
    Confirm,
    List,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum ConfirmChoice {
    Yes,
    /// Safe default: a destructive action is *not* taken unless chosen.
    #[default]
    No,
    /// f48 E1: close only the current TUI; the eureka backend keeps running.
    QuitCurrent,
    /// f48 E1: ask the owning Electron (control endpoint) to shut the eureka
    /// system down. Only offered on a root surface (`decision::root_spawned`).
    QuitSystem,
}

impl ConfirmChoice {
    /// Render label for a confirm button (binary keeps `Yes`/`No` verbatim so
    /// existing snapshot/text assertions stay valid).
    pub fn label(self) -> &'static str {
        match self {
            ConfirmChoice::Yes => "Yes",
            ConfirmChoice::No => "No",
            ConfirmChoice::QuitCurrent => "只关当前 TUI",
            ConfirmChoice::QuitSystem => "彻底关 eureka 系统",
        }
    }
}

/// One selectable row in a list modal. `id` is the action payload (e.g. a
/// session id) and `label` is the rendered text.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct ListEntry {
    pub id: String,
    pub label: String,
}

#[derive(Debug, Clone)]
struct Layer {
    message: String,
    scroll: u16,
    kind: ModalKind,
    choice: ConfirmChoice,
    choices: Vec<ConfirmChoice>,
    list: Vec<ListEntry>,
    list_selected: usize,
    list_filter: String,
}

#[derive(Debug, Clone, Default)]
pub struct Modal {
    pub visible: bool,
    pub message: String,
    /// Vertical scroll offset in wrapped rows (for tall help / info popups).
    pub scroll: u16,
    kind: ModalKind,
    choice: ConfirmChoice,
    /// Selectable options for the current confirm (default `[Yes, No]`).
    choices: Vec<ConfirmChoice>,
    list: Vec<ListEntry>,
    list_selected: usize,
    list_filter: String,
    /// Under-layers pushed by nested opens; restored by `close`.
    under: Vec<Layer>,
}

impl Modal {
    fn snapshot(&self) -> Layer {
        Layer {
            message: self.message.clone(),
            scroll: self.scroll,
            kind: self.kind,
            choice: self.choice,
            choices: self.choices.clone(),
            list: self.list.clone(),
            list_selected: self.list_selected,
            list_filter: self.list_filter.clone(),
        }
    }

    fn restore(&mut self, layer: Layer) {
        self.visible = true;
        self.message = layer.message;
        self.scroll = layer.scroll;
        self.kind = layer.kind;
        self.choice = layer.choice;
        self.choices = layer.choices;
        self.list = layer.list;
        self.list_selected = layer.list_selected;
        self.list_filter = layer.list_filter;
    }

    fn reset_hidden(&mut self) {
        self.visible = false;
        self.message.clear();
        self.scroll = 0;
        self.kind = ModalKind::Info;
        self.choice = ConfirmChoice::No;
        self.choices = vec![ConfirmChoice::Yes, ConfirmChoice::No];
        self.list.clear();
        self.list_selected = 0;
        self.list_filter.clear();
    }

    /// Preserve an open layer beneath a new one (nested dialog stack).
    fn push_current(&mut self) {
        if self.visible {
            let layer = self.snapshot();
            self.under.push(layer);
        }
    }

    /// Open a generic information popup.
    pub fn open(&mut self, message: &str) {
        self.push_current();
        self.visible = true;
        self.message = message.to_string();
        self.scroll = 0;
        self.kind = ModalKind::Info;
        self.choice = ConfirmChoice::No;
        self.choices = vec![ConfirmChoice::Yes, ConfirmChoice::No];
        self.list.clear();
        self.list_selected = 0;
        self.list_filter.clear();
    }

    /// Open a confirm popup. The default selection is the **safe** side (`No`).
    pub fn open_confirm(&mut self, message: &str) {
        self.open_confirm_with(message, ConfirmChoice::No);
    }

    /// Open a confirm popup with an explicit default (`Yes` opt-in only).
    /// The option list stays the standard binary `[Yes, No]`.
    pub fn open_confirm_with(&mut self, message: &str, default: ConfirmChoice) {
        self.open_confirm_choices(
            message,
            &[ConfirmChoice::Yes, ConfirmChoice::No],
            default,
        );
    }

    /// Open a confirm popup with an explicit option list and default.
    ///
    /// `toggle_choice` cycles through exactly these options (no hard-coded
    /// Yes/No swap), so a root quit dialog can offer
    /// `[QuitCurrent, QuitSystem, No]` while binary dialogs keep `[Yes, No]`.
    pub fn open_confirm_choices(
        &mut self,
        message: &str,
        choices: &[ConfirmChoice],
        default: ConfirmChoice,
    ) {
        self.push_current();
        self.visible = true;
        self.message = message.to_string();
        self.scroll = 0;
        self.kind = ModalKind::Confirm;
        self.choices = if choices.is_empty() {
            vec![ConfirmChoice::Yes, ConfirmChoice::No]
        } else {
            choices.to_vec()
        };
        self.choice = if self.choices.contains(&default) {
            default
        } else {
            self.choices[0]
        };
        self.list.clear();
        self.list_selected = 0;
        self.list_filter.clear();
    }

    /// Open a navigable list popup. `header` is the first line / title text.
    pub fn open_list(&mut self, header: &str, entries: Vec<ListEntry>) {
        self.push_current();
        self.visible = true;
        self.message = header.to_string();
        self.scroll = 0;
        self.kind = ModalKind::List;
        self.choice = ConfirmChoice::No;
        self.choices = vec![ConfirmChoice::Yes, ConfirmChoice::No];
        self.list = entries;
        self.list_selected = 0;
        self.list_filter.clear();
    }

    /// Close the top layer: restore the layer beneath, or hide when none.
    pub fn close(&mut self) {
        if let Some(layer) = self.under.pop() {
            self.restore(layer);
        } else {
            self.reset_hidden();
        }
    }

    /// Close every layer (e.g. select-and-navigate clears the whole stack).
    pub fn close_all(&mut self) {
        self.under.clear();
        self.reset_hidden();
    }

    /// Scroll the body up one row (bounded at the top).
    pub fn scroll_up(&mut self) {
        self.scroll = self.scroll.saturating_sub(1);
    }

    /// Scroll the body down (render clamps to the last full page).
    pub fn scroll_down(&mut self) {
        self.scroll = self.scroll.saturating_add(1);
    }

    pub fn kind(&self) -> ModalKind {
        self.kind
    }

    pub fn choice(&self) -> ConfirmChoice {
        self.choice
    }

    /// Current confirm option list (binary dialogs are `[Yes, No]`).
    pub fn choices(&self) -> &[ConfirmChoice] {
        &self.choices
    }

    /// True only for the standard binary `[Yes, No]` confirm — used to gate the
    /// `y`/`n` shortcuts so they can never select a system-quit option.
    pub fn is_binary_confirm(&self) -> bool {
        self.visible
            && self.kind == ModalKind::Confirm
            && self.choices.len() == 2
            && self.choices[0] == ConfirmChoice::Yes
            && self.choices[1] == ConfirmChoice::No
    }

    /// Cycle the selected option within the current confirm's option list.
    pub fn toggle_choice(&mut self) {
        if self.visible && self.kind == ModalKind::Confirm && !self.choices.is_empty() {
            let idx = self
                .choices
                .iter()
                .position(|c| *c == self.choice)
                .unwrap_or(0);
            self.choice = self.choices[(idx + 1) % self.choices.len()];
        }
    }

    /// Resolve a confirm popup, returning the chosen option and closing it.
    /// Returns `None` for a non-confirm popup or when nothing is open.
    pub fn confirm(&mut self) -> Option<ConfirmChoice> {
        if self.visible && self.kind == ModalKind::Confirm {
            let chosen = self.choice;
            self.close();
            Some(chosen)
        } else {
            None
        }
    }

    /// Cancel/dismiss whatever is open. Returns whether something was closed.
    pub fn cancel(&mut self) -> bool {
        if self.visible {
            self.close();
            true
        } else {
            false
        }
    }

    /// Number of visible layers (1 = top only, 2 = nested, ...).
    pub fn depth(&self) -> usize {
        self.under.len() + usize::from(self.visible)
    }

    // ---- list popup -----------------------------------------------------

    pub fn is_list(&self) -> bool {
        self.visible && self.kind == ModalKind::List
    }

    pub fn list_filter(&self) -> &str {
        &self.list_filter
    }

    pub fn list_push_char(&mut self, c: char) {
        if self.is_list() {
            self.list_filter.push(c);
            self.clamp_selection();
        }
    }

    pub fn list_backspace(&mut self) {
        if self.is_list() {
            self.list_filter.pop();
            self.clamp_selection();
        }
    }

    /// Indices into `list` that match the current filter (id or label substring,
    /// case-insensitive). An empty filter matches everything.
    pub fn list_matches(&self) -> Vec<usize> {
        let f = self.list_filter.trim().to_ascii_lowercase();
        self.list
            .iter()
            .enumerate()
            .filter(|(_, e)| {
                f.is_empty()
                    || e.id.to_ascii_lowercase().contains(&f)
                    || e.label.to_ascii_lowercase().contains(&f)
            })
            .map(|(i, _)| i)
            .collect()
    }

    fn clamp_selection(&mut self) {
        let n = self.list_matches().len();
        if n == 0 {
            self.list_selected = 0;
        } else if self.list_selected >= n {
            self.list_selected = n - 1;
        }
    }

    pub fn list_move(&mut self, up: bool) {
        let n = self.list_matches().len();
        if n == 0 {
            return;
        }
        self.list_selected = if up {
            if self.list_selected == 0 {
                n - 1
            } else {
                self.list_selected - 1
            }
        } else {
            (self.list_selected + 1) % n
        };
    }

    /// Selected slot within the *filtered* list (0-based).
    pub fn list_selected_slot(&self) -> usize {
        self.list_selected
    }

    /// Selected entry after filtering, cloned so the caller can act on it
    /// without borrowing the modal.
    pub fn list_selected_entry(&self) -> Option<ListEntry> {
        let matches = self.list_matches();
        matches
            .get(self.list_selected.min(matches.len().saturating_sub(1)))
            .and_then(|&i| self.list.get(i))
            .cloned()
    }

    /// Filtered entries in display order (for rendering and tests).
    pub fn list_visible(&self) -> Vec<ListEntry> {
        self.list_matches()
            .into_iter()
            .filter_map(|i| self.list.get(i).cloned())
            .collect()
    }

    /// All labels regardless of filter (tests/diagnostics).
    pub fn list_labels(&self) -> Vec<String> {
        self.list.iter().map(|e| e.label.clone()).collect()
    }
}

/// Pure renderer for the mode label. Independent of `SurfaceMode` so the
/// display layer has no dependency on the security-critical mode detection.
pub fn mode_text(mode: ModeArg) -> String {
    match mode {
        ModeArg::Root => "档位: root（可裁决）".to_string(),
        ModeArg::Spawned => "档位: spawned（无裁决，等 root）".to_string(),
    }
}

/// Suffix marking every trial-period static catalogue row.
pub const TRIAL_STATIC_SUFFIX: &str = "试用期静态";

/// Trial-period static model catalogue.
///
/// **Not a live endpoint**: the values come from project-known constants (the
/// fixed test model id) so the `/models` dialog is reachable. No private file is
/// read and no key is printed. Selecting a row only remembers the choice in the
/// UI — nothing is switched.
pub const STATIC_MODELS: &[&str] = &["deepseek-flash"];

/// Trial-period static agent catalogue: the eureka session agent plus the three
/// governance families. Same trial-static caveat as [`STATIC_MODELS`].
pub const STATIC_AGENTS: &[&str] = &["eureka", "Geass", "Homura", "GN-004"];

fn static_entries(items: &[&str], current: Option<&str>) -> Vec<ListEntry> {
    items
        .iter()
        .map(|name| {
            let cur = current == Some(*name);
            let marker = if cur { ">" } else { " " };
            let curmark = if cur { " (当前)" } else { "" };
            ListEntry {
                id: (*name).to_string(),
                label: format!("{marker}{name}{curmark}  {TRIAL_STATIC_SUFFIX}"),
            }
        })
        .collect()
}

/// List-modal entries for the trial-static model catalogue.
pub fn static_model_entries(current: Option<&str>) -> Vec<ListEntry> {
    static_entries(STATIC_MODELS, current)
}

/// List-modal entries for the trial-static agent catalogue.
pub fn static_agent_entries(current: Option<&str>) -> Vec<ListEntry> {
    static_entries(STATIC_AGENTS, current)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn default_is_hidden() {
        let m = Modal::default();
        assert!(!m.visible);
        assert!(m.message.is_empty());
        assert_eq!(m.kind(), ModalKind::Info);
        assert_eq!(m.depth(), 0);
    }

    #[test]
    fn open_close_info_popup() {
        let mut m = Modal::default();
        m.open("hello");
        assert!(m.visible);
        assert_eq!(m.message, "hello");
        assert_eq!(m.kind(), ModalKind::Info);
        m.close();
        assert!(!m.visible);
        assert!(m.message.is_empty());
    }

    #[test]
    fn confirm_defaults_to_safe_no() {
        let mut m = Modal::default();
        m.open_confirm("delete?");
        assert_eq!(m.kind(), ModalKind::Confirm);
        assert_eq!(m.choice(), ConfirmChoice::No);
        m.toggle_choice();
        assert_eq!(m.choice(), ConfirmChoice::Yes);
        assert_eq!(m.confirm(), Some(ConfirmChoice::Yes));
        assert!(!m.visible);
    }

    /// Red-first probe: with `F42_CONFIRM_RED` set it asserts the counterfactual
    /// (unsafe Yes default) and must fail; without it asserts the safe No default.
    #[test]
    fn confirm_safe_default_red_first() {
        let mut m = Modal::default();
        m.open_confirm("quit?");
        if std::env::var("F42_CONFIRM_RED").is_ok() {
            assert_eq!(
                m.choice(),
                ConfirmChoice::Yes,
                "RED: confirm must default to unsafe Yes (counterfactual)"
            );
        } else {
            assert_eq!(m.choice(), ConfirmChoice::No, "confirm must default to safe No");
        }
    }

    #[test]
    fn binary_confirm_stays_binary_and_keeps_default_no() {
        let mut m = Modal::default();
        m.open_confirm("binary?");
        assert_eq!(m.choices(), &[ConfirmChoice::Yes, ConfirmChoice::No]);
        assert!(m.is_binary_confirm(), "standard confirm must be binary");
        assert_eq!(m.choice(), ConfirmChoice::No);
    }

    #[test]
    fn multi_choice_confirm_cycles_and_defaults_safe() {
        let mut m = Modal::default();
        m.open_confirm_choices(
            "退出?",
            &[
                ConfirmChoice::QuitCurrent,
                ConfirmChoice::QuitSystem,
                ConfirmChoice::No,
            ],
            ConfirmChoice::No,
        );
        assert_eq!(m.choice(), ConfirmChoice::No, "safe default");
        assert_eq!(
            m.choices(),
            &[
                ConfirmChoice::QuitCurrent,
                ConfirmChoice::QuitSystem,
                ConfirmChoice::No,
            ]
        );
        assert!(!m.is_binary_confirm(), "multi-choice is not binary");
        // Cycle forward through every option and wrap back to the safe default.
        m.toggle_choice();
        assert_eq!(m.choice(), ConfirmChoice::QuitCurrent);
        m.toggle_choice();
        assert_eq!(m.choice(), ConfirmChoice::QuitSystem);
        m.toggle_choice();
        assert_eq!(m.choice(), ConfirmChoice::No);
        assert_eq!(m.confirm(), Some(ConfirmChoice::No));
        assert!(!m.visible);
    }

    #[test]
    fn multi_choice_default_is_forced_into_list() {
        // A default outside the option list must fall back to the first option
        // instead of leaving an unselectable state.
        let mut m = Modal::default();
        m.open_confirm_choices(
            "x",
            &[ConfirmChoice::QuitCurrent, ConfirmChoice::QuitSystem],
            ConfirmChoice::No,
        );
        assert_eq!(m.choice(), ConfirmChoice::QuitCurrent);
        m.toggle_choice();
        assert_eq!(m.choice(), ConfirmChoice::QuitSystem);
        m.toggle_choice();
        assert_eq!(m.choice(), ConfirmChoice::QuitCurrent);
    }

    #[test]
    fn info_popup_has_no_confirm_result() {
        let mut m = Modal::default();
        m.open("info");
        assert_eq!(m.confirm(), None);
        assert!(m.visible, "info popup must not be closed by confirm()");
        assert!(m.cancel());
        assert!(!m.visible);
        assert!(!m.cancel());
    }

    #[test]
    fn nested_open_restores_under_layer() {
        let mut m = Modal::default();
        m.open("first");
        m.open("second");
        assert_eq!(m.depth(), 2);
        m.close();
        assert!(m.visible);
        assert_eq!(m.message, "first", "closing the top restores the layer below");
        m.close();
        assert!(!m.visible);
        assert_eq!(m.depth(), 0);
    }

    #[test]
    fn close_all_clears_the_stack() {
        let mut m = Modal::default();
        m.open("a");
        m.open("b");
        m.open("c");
        assert_eq!(m.depth(), 3);
        m.close_all();
        assert!(!m.visible);
        assert_eq!(m.depth(), 0);
    }

    fn entries() -> Vec<ListEntry> {
        vec![
            ListEntry { id: "ses_a".into(), label: "1. 会话A".into() },
            ListEntry { id: "ses_b".into(), label: "2. 会话B".into() },
            ListEntry { id: "ses_c".into(), label: "3. 会话C".into() },
        ]
    }

    #[test]
    fn list_navigation_wraps_and_selects() {
        let mut m = Modal::default();
        m.open_list("会话列表", entries());
        assert_eq!(m.list_selected_entry().map(|e| e.id), Some("ses_a".into()));
        m.list_move(false);
        assert_eq!(m.list_selected_entry().map(|e| e.id), Some("ses_b".into()));
        m.list_move(true);
        m.list_move(true);
        assert_eq!(m.list_selected_entry().map(|e| e.id), Some("ses_c".into()));
    }

    #[test]
    fn list_filter_by_id_and_label() {
        let mut m = Modal::default();
        m.open_list("会话列表", entries());
        for c in "ses_b".chars() {
            m.list_push_char(c);
        }
        assert_eq!(m.list_visible().len(), 1);
        assert_eq!(m.list_selected_entry().map(|e| e.id), Some("ses_b".into()));
        for _ in 0..8 {
            m.list_backspace();
        }
        assert!(m.list_filter().is_empty());
        assert_eq!(m.list_visible().len(), 3);
    }

    /// Red-first probe: with `F42_LISTNAV_RED` set the counterfactual (selection
    /// does not move) is asserted and must fail; default asserts it moves.
    #[test]
    fn list_navigation_red_first() {
        let mut m = Modal::default();
        m.open_list("会话列表", entries());
        m.list_move(false);
        if std::env::var("F42_LISTNAV_RED").is_ok() {
            assert_eq!(
                m.list_selected_entry().map(|e| e.id),
                Some("ses_a".into()),
                "RED: Down must not move the list selection (counterfactual)"
            );
        } else {
            assert_eq!(
                m.list_selected_entry().map(|e| e.id),
                Some("ses_b".into()),
                "Down must move the list selection"
            );
        }
    }

    #[test]
    fn mode_text_distinguishes_root_and_spawned() {
        let root = mode_text(ModeArg::Root);
        let spawned = mode_text(ModeArg::Spawned);
        assert_ne!(root, spawned);
        assert!(root.contains("root"));
        assert!(spawned.contains("spawned"));
    }

    #[test]
    fn static_catalogues_are_trial_labelled() {
        let models = static_model_entries(None);
        assert!(!models.is_empty());
        assert!(
            models.iter().all(|e| e.label.contains(TRIAL_STATIC_SUFFIX)),
            "every model row must carry the trial-static suffix: {:?}",
            models.iter().map(|e| &e.label).collect::<Vec<_>>()
        );
        assert!(models.iter().any(|e| e.id == "deepseek-flash"));

        let agents = static_agent_entries(Some("Geass"));
        assert!(!agents.is_empty());
        assert!(
            agents.iter().all(|e| e.label.contains(TRIAL_STATIC_SUFFIX)),
            "every agent row must carry the trial-static suffix"
        );
        assert!(
            agents.iter().any(|e| e.label.contains("(当前)")),
            "the current selection must be marked"
        );
    }

    /// Red-first probe: with `P13_RED` set it asserts the counterfactual
    /// (root and spawned render the same) and must fail; without it asserts
    /// the real distinction and passes. Same test, two runs.
    #[test]
    fn p13_red_mode_display() {
        let root = mode_text(ModeArg::Root);
        if std::env::var("P13_RED").is_ok() {
            assert_eq!(
                root,
                mode_text(ModeArg::Spawned),
                "counterfactual: root == spawned (must fail in RED)"
            );
        } else {
            assert_ne!(root, mode_text(ModeArg::Spawned));
        }
    }
}
