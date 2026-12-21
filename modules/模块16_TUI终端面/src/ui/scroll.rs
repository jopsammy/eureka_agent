/// Scroll position for the transcript viewport.
///
/// `offset` is the index of the top *logical* line shown in manual mode.
/// `follow` means "pin to the newest content"; in follow mode the renderer
/// computes the tail window directly and `offset` tracks the last line so that
/// leaving follow mode starts near the bottom.
#[derive(Debug, Clone)]
pub struct ScrollState {
    pub offset: usize,
    pub follow: bool,
}

impl Default for ScrollState {
    fn default() -> Self {
        ScrollState {
            offset: 0,
            follow: true,
        }
    }
}

impl ScrollState {
    /// Scroll the viewport up by `n` logical lines (enter manual mode).
    pub fn scroll_up(&mut self, n: usize) {
        self.follow = false;
        self.offset = self.offset.saturating_sub(n);
    }

    /// Scroll the viewport down by `n` logical lines. Reaching the last line
    /// re-enables auto-follow (so wheeling to the bottom snaps back to live).
    pub fn scroll_down(&mut self, n: usize, total_lines: usize) {
        let max = total_lines.saturating_sub(1);
        self.offset = self.offset.saturating_add(n).min(max);
        self.follow = self.offset >= max;
    }

    /// Signed scroll step (used by mouse wheel): negative = up, positive = down.
    pub fn scroll_by(&mut self, delta: isize, total_lines: usize) {
        if delta < 0 {
            self.scroll_up(delta.unsigned_abs());
        } else if delta > 0 {
            self.scroll_down(delta as usize, total_lines);
        }
    }

    /// Jump to the oldest content.
    pub fn scroll_to_top(&mut self) {
        self.follow = false;
        self.offset = 0;
    }

    /// Re-enable auto-follow (pin to newest content).
    pub fn jump_bottom(&mut self) {
        self.follow = true;
    }

    /// Fraction of the content that has scrolled past the top (0.0 top, 1.0
    /// bottom). Used for the status / scrollbar indicator.
    pub fn ratio(&self, total_lines: usize) -> f64 {
        if total_lines <= 1 {
            return 1.0;
        }
        (self.offset as f64 / (total_lines - 1) as f64).clamp(0.0, 1.0)
    }
}

/// Per-frame scroll maintenance. Called by `App::tick`.
///
/// Cheap and bounded: never walks history. In follow mode it just keeps
/// `offset` at the last line; in manual mode it clamps the offset into range.
pub fn tick(state: &mut crate::ui::layout::ViewState) {
    let len = state.transcript_len();
    if state.scroll.follow {
        state.scroll.offset = len.saturating_sub(1);
    } else if len == 0 {
        state.scroll.offset = 0;
    } else if state.scroll.offset >= len {
        state.scroll.offset = len - 1;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ui::layout::ViewState;

    fn with_lines(texts: &[&str]) -> ViewState {
        let mut view = ViewState::default();
        for t in texts {
            view.transcript.push_text(t);
        }
        view
    }

    #[test]
    fn default_is_follow() {
        let s = ScrollState::default();
        assert!(s.follow);
        assert_eq!(s.offset, 0);
    }

    #[test]
    fn tick_follow_pins_to_last_line() {
        let mut view = with_lines(&["a", "b", "c"]);
        tick(&mut view);
        assert!(view.scroll.follow);
        assert_eq!(view.scroll.offset, 2);
    }

    #[test]
    fn scroll_up_enters_manual_and_moves() {
        let mut view = with_lines(&["a", "b", "c"]);
        tick(&mut view);
        view.scroll.scroll_up(2);
        assert!(!view.scroll.follow);
        assert_eq!(view.scroll.offset, 0);
    }

    #[test]
    fn scroll_down_clamps_to_last() {
        let mut view = with_lines(&["a", "b", "c"]);
        view.scroll.scroll_to_top();
        view.scroll.scroll_down(99, view.transcript.len());
        assert_eq!(view.scroll.offset, 2);
    }

    #[test]
    fn wheel_down_to_bottom_resumes_follow() {
        let mut view = with_lines(&["a", "b", "c", "d", "e"]);
        tick(&mut view);
        view.scroll.scroll_up(2); // leaves follow
        assert!(!view.scroll.follow);
        view.scroll.scroll_by(3, view.transcript.len()); // reach the bottom again
        assert!(view.scroll.follow, "wheel to bottom must resume follow");
    }

    #[test]
    fn ratio_reflects_offset() {
        let mut s = ScrollState::default();
        s.scroll_to_top();
        assert_eq!(s.ratio(5), 0.0);
        s.offset = 4;
        assert_eq!(s.ratio(5), 1.0);
    }

    #[test]
    fn empty_transcript_offset_zero() {
        let mut view = ViewState::default();
        tick(&mut view);
        assert_eq!(view.scroll.offset, 0);
    }

    #[test]
    fn tick_clamps_with_width_aware_logical_line_count_red_first() {
        use crate::ui::theme::Theme;
        use crate::ui::transcript::{MsgRole, PartKind, RenderOpts};
        let table = "| h0 | h1 | h2 | h3 | h4 | h5 | h6 | h7 | h8 | h9 |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n| 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |";
        let mut view = ViewState::default();
        view.last_width = 40;
        view.transcript.append_delta(
            Some("m1"),
            Some("p1"),
            MsgRole::Assistant,
            PartKind::Assistant,
            table,
        );
        let rendered = view
            .transcript
            .styled_logical_lines_opts(&Theme::Dark, RenderOpts::default(), Some(38))
            .len();
        assert_eq!(rendered, 3, "narrow viewport falls back to plain table text");
        view.scroll.follow = false;
        view.scroll.offset = 4;
        tick(&mut view);
        assert_eq!(
            view.scroll.offset, 2,
            "offset must clamp to the width-aware logical line count (3-1)"
        );
    }
}
