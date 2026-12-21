//! Command palette + slash-completion state (pure; no terminal / bridge I/O).
//!
//! One `Palette` type serves two entries:
//! * `Command` — opened with Ctrl+P: searchable list of all commands.
//! * `Slash`   — opened automatically while the composer starts with `/`:
//!   filtered completion of command names.
//!
//! It only maintains filter + selection; the caller decides what acceptance
//! does (execute vs. insert).

#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum PaletteKind {
    #[default]
    Command,
    Slash,
}

#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct PaletteItem {
    pub name: String,
    pub usage: String,
    pub summary: String,
}

#[derive(Debug, Clone)]
pub struct Palette {
    pub visible: bool,
    pub kind: PaletteKind,
    pub all: Vec<PaletteItem>,
    pub items: Vec<PaletteItem>,
    pub filter: String,
    pub selected: usize,
}

impl Default for Palette {
    fn default() -> Self {
        Palette {
            visible: false,
            kind: PaletteKind::Command,
            all: Vec::new(),
            items: Vec::new(),
            filter: String::new(),
            selected: 0,
        }
    }
}

impl Palette {
    /// Open with a fresh item set. For `Slash` the initial filter is passed in.
    pub fn open(&mut self, kind: PaletteKind, all: Vec<PaletteItem>, filter: &str) {
        self.visible = true;
        self.kind = kind;
        self.all = all;
        self.filter = filter.to_string();
        self.selected = 0;
        self.refilter();
    }

    pub fn close(&mut self) {
        self.visible = false;
        self.filter.clear();
        self.selected = 0;
        self.items.clear();
    }

    pub fn set_filter(&mut self, filter: &str) {
        self.filter = filter.to_string();
        self.selected = 0;
        self.refilter();
    }

    fn refilter(&mut self) {
        let f = self.filter.trim().trim_start_matches('/').to_ascii_lowercase();
        self.items = self
            .all
            .iter()
            .filter(|it| {
                f.is_empty()
                    || it.name.to_ascii_lowercase().contains(&f)
                    || it.summary.to_ascii_lowercase().contains(&f)
            })
            .cloned()
            .collect();
        if self.selected >= self.items.len() {
            self.selected = 0;
        }
    }

    pub fn move_up(&mut self) {
        if self.items.is_empty() {
            return;
        }
        self.selected = if self.selected == 0 {
            self.items.len() - 1
        } else {
            self.selected - 1
        };
    }

    pub fn move_down(&mut self) {
        if self.items.is_empty() {
            return;
        }
        self.selected = (self.selected + 1) % self.items.len();
    }

    pub fn current(&self) -> Option<&PaletteItem> {
        self.items.get(self.selected)
    }

    /// True when the palette can be shown (visible and at least one match).
    pub fn has_matches(&self) -> bool {
        self.visible && !self.items.is_empty()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn items() -> Vec<PaletteItem> {
        vec![
            PaletteItem {
                name: "help".into(),
                usage: "/help".into(),
                summary: "显示帮助".into(),
            },
            PaletteItem {
                name: "theme".into(),
                usage: "/theme <dark|light>".into(),
                summary: "切换主题".into(),
            },
            PaletteItem {
                name: "new".into(),
                usage: "/new".into(),
                summary: "新建会话".into(),
            },
        ]
    }

    #[test]
    fn filter_narrows_and_empty_shows_all() {
        let mut p = Palette::default();
        p.open(PaletteKind::Command, items(), "");
        assert_eq!(p.items.len(), 3);
        p.set_filter("th");
        assert_eq!(p.items.len(), 1);
        assert_eq!(p.items[0].name, "theme");
    }

    #[test]
    fn selection_wraps() {
        let mut p = Palette::default();
        p.open(PaletteKind::Command, items(), "");
        p.move_up();
        assert_eq!(p.selected, 2);
        p.move_down();
        assert_eq!(p.selected, 0);
    }

    #[test]
    fn slash_filter_ignores_leading_slash() {
        let mut p = Palette::default();
        p.open(PaletteKind::Slash, items(), "/ne");
        assert_eq!(p.items.len(), 1);
        assert_eq!(p.current().map(|i| i.name.as_str()), Some("new"));
    }

    #[test]
    fn filter_red_first() {
        let mut p = Palette::default();
        p.open(PaletteKind::Command, items(), "th");
        if std::env::var("F42_PALETTE_RED").is_ok() {
            assert_eq!(p.items.len(), 3, "RED: filter must not narrow (counterfactual)");
        } else {
            assert_eq!(p.items.len(), 1, "filter must narrow to one item");
        }
    }
}
