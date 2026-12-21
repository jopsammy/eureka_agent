//! Input composer state machine for the TUI surface.
//!
//! Pure logical layer only. It holds the committed edit buffer with a **char
//! cursor**, submit history (with browse cursor), an optional **logical** IME
//! preedit buffer, and paste / newline normalization. It never touches the
//! terminal, the bridge, or the filesystem, so every transition is directly
//! unit-testable.
//!
//! The IME buffer here is a logical composition buffer (preedit / commit). It
//! does not call any system IME API; the renderer / event loop forwards key
//! events here and renders the buffer + cursor.

#[derive(Debug, Clone, Default)]
pub struct Composer {
    /// Committed edit buffer. May contain `\n` for multi-line input.
    pub buffer: String,
    /// Cursor position as a **char index** into `buffer` (0..=char_count).
    cursor: usize,
    /// Submitted lines, oldest first.
    history: Vec<String>,
    /// Index into `history` while browsing (`None` = editing a fresh line).
    hist_pos: Option<usize>,
    /// Stash of the in-progress line while browsing history.
    stash: String,
    /// Logical IME preedit buffer (not a system IME session).
    ime: String,
    /// Whether an IME composition is currently open.
    composing: bool,
}

impl Composer {
    pub fn new() -> Self {
        Self::default()
    }

    // ---- cursor helpers -------------------------------------------------------

    fn char_count(&self) -> usize {
        self.buffer.chars().count()
    }

    fn byte_of_char(&self, char_idx: usize) -> usize {
        self.buffer
            .char_indices()
            .nth(char_idx)
            .map(|(b, _)| b)
            .unwrap_or(self.buffer.len())
    }

    pub fn cursor(&self) -> usize {
        self.cursor
    }

    fn move_to_end(&mut self) {
        self.cursor = self.char_count();
    }

    // ---- committed buffer -----------------------------------------------------

    pub fn insert_char(&mut self, c: char) {
        let b = self.byte_of_char(self.cursor);
        self.buffer.insert(b, c);
        self.cursor += 1;
    }

    /// Replace the whole buffer (used by completion / recall). Cursor to end.
    pub fn set_text(&mut self, s: &str) {
        self.buffer = s.to_string();
        self.hist_pos = None;
        self.stash.clear();
        self.move_to_end();
    }

    /// Insert a `\n` (multi-line input, does not submit).
    pub fn insert_newline(&mut self) {
        self.insert_char('\n');
    }

    pub fn insert_str(&mut self, s: &str) {
        let b = self.byte_of_char(self.cursor);
        let added = s.chars().count();
        self.buffer.insert_str(b, s);
        self.cursor += added;
    }

    /// The whitespace-delimited token ending at the cursor, plus the char index
    /// where it starts. Used by `@` file completion to locate the token being
    /// edited (pure; no filesystem access).
    pub fn token_before_cursor(&self) -> (usize, String) {
        let chars: Vec<char> = self.buffer.chars().collect();
        let end = self.cursor.min(chars.len());
        let mut start = end;
        while start > 0 && !chars[start - 1].is_whitespace() {
            start -= 1;
        }
        let token: String = chars[start..end].iter().collect();
        (start, token)
    }

    /// Replace the char range `[start, end)` with `s`; the cursor ends after `s`.
    pub fn replace_range_chars(&mut self, start: usize, end: usize, s: &str) {
        let n = self.char_count();
        let start = start.min(n);
        let end = end.min(n).max(start);
        let b0 = self.byte_of_char(start);
        let b1 = self.byte_of_char(end);
        self.buffer.replace_range(b0..b1, s);
        self.cursor = start + s.chars().count();
    }

    /// Remove the char *before* the cursor. Returns whether a char was removed.
    pub fn backspace(&mut self) -> bool {
        if self.cursor == 0 {
            return false;
        }
        let prev = self.cursor - 1;
        let b0 = self.byte_of_char(prev);
        let b1 = self.byte_of_char(self.cursor);
        self.buffer.replace_range(b0..b1, "");
        self.cursor = prev;
        true
    }

    /// Delete the char *at* the cursor (Delete key). Returns whether one existed.
    pub fn delete(&mut self) -> bool {
        if self.cursor >= self.char_count() {
            return false;
        }
        let b0 = self.byte_of_char(self.cursor);
        let b1 = self.byte_of_char(self.cursor + 1);
        self.buffer.replace_range(b0..b1, "");
        true
    }

    pub fn move_left(&mut self) {
        self.cursor = self.cursor.saturating_sub(1);
    }

    pub fn move_right(&mut self) {
        if self.cursor < self.char_count() {
            self.cursor += 1;
        }
    }

    /// Move to the start of the current (logical) line.
    pub fn move_home(&mut self) {
        let mut i = 0;
        let mut last_nl = None;
        for ch in self.buffer.chars() {
            if i == self.cursor {
                break;
            }
            if ch == '\n' {
                last_nl = Some(i);
            }
            i += 1;
        }
        self.cursor = last_nl.map(|p| p + 1).unwrap_or(0);
    }

    /// Move to the end of the current (logical) line.
    pub fn move_end(&mut self) {
        let mut i = 0;
        for ch in self.buffer.chars() {
            if i >= self.cursor && ch == '\n' {
                self.cursor = i;
                return;
            }
            i += 1;
        }
        self.cursor = self.char_count();
    }

    /// Whether the buffer contains a hard newline (multi-line input).
    pub fn has_newline(&self) -> bool {
        self.buffer.contains('\n')
    }

    /// Whether the user is currently browsing submitted history.
    pub fn is_browsing(&self) -> bool {
        self.hist_pos.is_some()
    }

    fn line_start_of(&self, pos: usize) -> usize {
        let mut i = 0;
        let mut start = 0;
        for ch in self.buffer.chars() {
            if i >= pos {
                break;
            }
            if ch == '\n' {
                start = i + 1;
            }
            i += 1;
        }
        start
    }

    fn line_end_of(&self, pos: usize) -> usize {
        let mut i = 0;
        for ch in self.buffer.chars() {
            if i >= pos && ch == '\n' {
                return i;
            }
            i += 1;
        }
        self.char_count()
    }

    fn word_left_of(&self, pos: usize) -> usize {
        let chars: Vec<char> = self.buffer.chars().collect();
        let mut i = pos.min(chars.len());
        while i > 0 && chars[i - 1].is_whitespace() {
            i -= 1;
        }
        while i > 0 && !chars[i - 1].is_whitespace() {
            i -= 1;
        }
        i
    }

    fn word_right_of(&self, pos: usize) -> usize {
        let chars: Vec<char> = self.buffer.chars().collect();
        let mut i = pos.min(chars.len());
        while i < chars.len() && chars[i].is_whitespace() {
            i += 1;
        }
        while i < chars.len() && !chars[i].is_whitespace() {
            i += 1;
        }
        i
    }

    /// Move the cursor to the start of the previous word (Ctrl-Left / Alt-b).
    pub fn move_word_left(&mut self) {
        self.cursor = self.word_left_of(self.cursor);
    }

    /// Move the cursor past the next word (Ctrl-Right / Alt-f).
    pub fn move_word_right(&mut self) {
        self.cursor = self.word_right_of(self.cursor);
    }

    /// Move the cursor up one logical line, preserving the column where possible.
    pub fn move_up(&mut self) {
        let start = self.line_start_of(self.cursor);
        if start == 0 {
            return;
        }
        let col = self.cursor - start;
        let prev_start = self.line_start_of(start - 1);
        let prev_len = (start - 1) - prev_start;
        self.cursor = prev_start + col.min(prev_len);
    }

    /// Move the cursor down one logical line, preserving the column where possible.
    pub fn move_down(&mut self) {
        let end = self.line_end_of(self.cursor);
        if end >= self.char_count() {
            return;
        }
        let start = self.line_start_of(self.cursor);
        let col = self.cursor - start;
        let next_start = end + 1;
        let next_len = self.line_end_of(next_start) - next_start;
        self.cursor = next_start + col.min(next_len);
    }

    /// Delete the word before the cursor (Ctrl-W). Returns whether anything was deleted.
    pub fn delete_word_back(&mut self) -> bool {
        let start = self.word_left_of(self.cursor);
        if start == self.cursor {
            return false;
        }
        let b0 = self.byte_of_char(start);
        let b1 = self.byte_of_char(self.cursor);
        self.buffer.replace_range(b0..b1, "");
        self.cursor = start;
        true
    }

    /// Delete from the cursor back to the start of the current logical line (Ctrl-U).
    pub fn delete_to_line_start(&mut self) -> bool {
        let start = self.line_start_of(self.cursor);
        if start == self.cursor {
            return false;
        }
        let b0 = self.byte_of_char(start);
        let b1 = self.byte_of_char(self.cursor);
        self.buffer.replace_range(b0..b1, "");
        self.cursor = start;
        true
    }

    /// Delete from the cursor to the end of the current logical line (Ctrl-K).
    pub fn delete_to_line_end(&mut self) -> bool {
        let end = self.line_end_of(self.cursor);
        if end == self.cursor {
            return false;
        }
        let b0 = self.byte_of_char(self.cursor);
        let b1 = self.byte_of_char(end);
        self.buffer.replace_range(b0..b1, "");
        true
    }

    /// Paste text at the cursor, normalizing line endings (`\r\n`/`\r` -> `\n`).
    pub fn paste(&mut self, text: &str) {
        self.insert_str(&normalize_newlines(text));
    }

    /// Take the composed text, committing any pending IME preedit first so no
    /// in-flight composition is silently dropped. Resets cursor + history browse.
    pub fn take(&mut self) -> String {
        if self.composing && !self.ime.is_empty() {
            let ime = std::mem::take(&mut self.ime);
            self.buffer.push_str(&ime);
        }
        self.ime.clear();
        self.composing = false;
        self.cursor = 0;
        self.hist_pos = None;
        self.stash.clear();
        std::mem::take(&mut self.buffer)
    }

    /// Submit the current line. Returns `None` when empty after trimming;
    /// otherwise records it in history and returns the trimmed line.
    pub fn submit(&mut self) -> Option<String> {
        let line = self.take();
        let trimmed = line.trim();
        if trimmed.is_empty() {
            return None;
        }
        let submitted = trimmed.to_string();
        self.history.push(submitted.clone());
        Some(submitted)
    }

    pub fn clear(&mut self) {
        self.buffer.clear();
        self.ime.clear();
        self.composing = false;
        self.cursor = 0;
        self.hist_pos = None;
        self.stash.clear();
    }

    pub fn is_empty(&self) -> bool {
        self.buffer.is_empty() && self.ime.is_empty()
    }

    pub fn history(&self) -> &[String] {
        &self.history
    }

    /// Recall the previous history entry (older). No-op on empty history.
    pub fn history_prev(&mut self) {
        if self.history.is_empty() {
            return;
        }
        let next = match self.hist_pos {
            None => {
                self.stash = self.buffer.clone();
                self.history.len() - 1
            }
            Some(0) => 0,
            Some(i) => i - 1,
        };
        self.hist_pos = Some(next);
        self.buffer = self.history[next].clone();
        self.move_to_end();
    }

    /// Recall the next history entry (newer); past the newest restores the stash.
    pub fn history_next(&mut self) {
        let Some(i) = self.hist_pos else {
            return;
        };
        if i + 1 < self.history.len() {
            self.hist_pos = Some(i + 1);
            self.buffer = self.history[i + 1].clone();
        } else {
            self.hist_pos = None;
            self.buffer = std::mem::take(&mut self.stash);
        }
        self.move_to_end();
    }

    /// What the composer should display: committed text followed by preedit.
    pub fn text(&self) -> String {
        let mut s = String::with_capacity(self.buffer.len() + self.ime.len());
        s.push_str(&self.buffer);
        s.push_str(&self.ime);
        s
    }

    // ---- logical IME preedit / commit state machine ----

    pub fn ime_begin(&mut self) {
        self.composing = true;
    }

    pub fn ime_push_char(&mut self, c: char) {
        self.composing = true;
        self.ime.push(c);
    }

    pub fn ime_backspace(&mut self) -> bool {
        self.ime.pop().is_some()
    }

    pub fn is_composing(&self) -> bool {
        self.composing
    }

    pub fn ime_preedit(&self) -> &str {
        &self.ime
    }

    /// Commit the preedit into the committed buffer at the cursor. Returns the
    /// committed text.
    pub fn ime_commit(&mut self) -> Option<String> {
        if self.ime.is_empty() {
            self.composing = false;
            return None;
        }
        let s = std::mem::take(&mut self.ime);
        self.insert_str(&s);
        self.composing = false;
        Some(s)
    }

    pub fn ime_cancel(&mut self) {
        self.ime.clear();
        self.composing = false;
    }
}

/// Normalize `\r\n` and lone `\r` to `\n` so pasted text is uniform.
pub fn normalize_newlines(text: &str) -> String {
    let mut out = String::with_capacity(text.len());
    let mut chars = text.chars().peekable();
    while let Some(c) = chars.next() {
        match c {
            '\r' => {
                if chars.peek() == Some(&'\n') {
                    chars.next();
                }
                out.push('\n');
            }
            other => out.push(other),
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn insert_char_builds_buffer() {
        let mut c = Composer::default();
        c.insert_char('h');
        c.insert_char('i');
        assert_eq!(c.buffer, "hi");
        assert_eq!(c.text(), "hi");
    }

    #[test]
    fn take_returns_and_clears() {
        let mut c = Composer::default();
        c.insert_char('a');
        c.insert_char('b');
        assert_eq!(c.take(), "ab");
        assert!(c.buffer.is_empty());
        assert_eq!(c.take(), "");
    }

    #[test]
    fn token_before_cursor_extracts_at_token() {
        let mut c = Composer::default();
        c.insert_str("look at @src/li");
        let (start, token) = c.token_before_cursor();
        assert_eq!(token, "@src/li");
        assert_eq!(start, 8);
        assert_eq!(c.buffer.chars().nth(start), Some('@'));

        // No token at a whitespace boundary.
        let mut d = Composer::default();
        d.insert_str("abc ");
        assert_eq!(d.token_before_cursor(), (4, String::new()));
    }

    #[test]
    fn replace_range_chars_swaps_token_and_moves_cursor() {
        let mut d = Composer::default();
        d.insert_str("hi @ma");
        let (start, token) = d.token_before_cursor();
        assert_eq!(token, "@ma");
        d.replace_range_chars(start, d.cursor(), "@src/main.rs ");
        assert_eq!(d.buffer, "hi @src/main.rs ");
        assert_eq!(d.cursor(), "hi @src/main.rs ".chars().count());

        let mut e = Composer::default();
        e.insert_str("中文@路径");
        let (s2, t2) = e.token_before_cursor();
        assert_eq!(t2, "中文@路径");
        e.replace_range_chars(2, e.cursor(), "@文档/说明.md ");
        assert_eq!(e.buffer, "中文@文档/说明.md ");
    }

    #[test]
    fn paste_normalizes_newlines() {
        let mut c = Composer::default();
        c.paste("a\r\nb\rc\nd");
        assert_eq!(c.buffer, "a\nb\nc\nd");
    }

    #[test]
    fn paste_keeps_multiline_and_unicode() {
        let mut c = Composer::default();
        c.paste("你好\nworld");
        assert_eq!(c.buffer, "你好\nworld");
    }

    #[test]
    fn insert_in_middle_and_delete_at_cursor() {
        let mut c = Composer::default();
        c.insert_str("ac");
        c.move_left(); // cursor between a and c
        c.insert_char('b');
        assert_eq!(c.buffer, "abc");
        assert_eq!(c.cursor(), 2); // after 'b'
        assert!(c.delete()); // delete 'c'
        assert_eq!(c.buffer, "ab");
        assert!(c.backspace()); // delete 'b'
        assert_eq!(c.buffer, "a");
    }

    #[test]
    fn cursor_movement_and_line_home_end() {
        let mut c = Composer::default();
        c.insert_str("ab\ncd");
        c.move_home();
        assert_eq!(c.cursor(), 3); // start of line 2
        c.move_end();
        assert_eq!(c.cursor(), 5); // end of buffer
    }

    #[test]
    fn newline_does_not_submit() {
        let mut c = Composer::default();
        c.insert_str("a");
        c.insert_newline();
        c.insert_str("b");
        assert_eq!(c.buffer, "a\nb");
        assert_eq!(c.submit().as_deref(), Some("a\nb"));
    }

    #[test]
    fn history_prev_next_browses_and_restores() {
        let mut c = Composer::default();
        for line in ["one", "two"] {
            c.insert_str(line);
            c.submit();
        }
        c.insert_str("draft");
        c.history_prev();
        assert_eq!(c.buffer, "two");
        c.history_prev();
        assert_eq!(c.buffer, "one");
        c.history_next();
        assert_eq!(c.buffer, "two");
        c.history_next();
        assert_eq!(c.buffer, "draft", "past newest restores the in-progress draft");
    }

    #[test]
    fn ime_commit_appends_preedit() {
        let mut c = Composer::default();
        c.insert_char('x');
        c.ime_push_char('你');
        c.ime_push_char('好');
        assert!(c.is_composing());
        assert_eq!(c.ime_preedit(), "你好");
        assert_eq!(c.text(), "x你好");
        assert_eq!(c.ime_commit().as_deref(), Some("你好"));
        assert_eq!(c.buffer, "x你好");
        assert!(!c.is_composing());
        assert!(c.ime_preedit().is_empty());
    }

    #[test]
    fn ime_cancel_drops_preedit() {
        let mut c = Composer::default();
        c.insert_char('x');
        c.ime_push_char('你');
        c.ime_cancel();
        assert_eq!(c.text(), "x");
        assert!(!c.is_composing());
    }

    #[test]
    fn take_commits_pending_preedit() {
        let mut c = Composer::default();
        c.insert_char('a');
        c.ime_push_char('b');
        assert_eq!(c.take(), "ab");
        assert!(!c.is_composing());
        assert!(c.ime_preedit().is_empty());
    }

    #[test]
    fn submit_records_history_and_clears() {
        let mut c = Composer::default();
        c.paste("  /help  \n");
        assert_eq!(c.submit().as_deref(), Some("/help"));
        assert!(c.buffer.is_empty());
        assert_eq!(c.history(), &["/help".to_string()]);
    }

    #[test]
    fn submit_ignores_blank() {
        let mut c = Composer::default();
        c.paste("   \n");
        assert!(c.submit().is_none());
        assert!(c.history().is_empty());
    }

    #[test]
    fn word_and_line_edits() {
        let mut c = Composer::default();
        c.insert_str("foo bar baz");
        c.move_word_left();
        assert_eq!(c.cursor(), 8, "cursor jumps to the start of 'baz'");
        assert!(c.delete_word_back());
        assert_eq!(c.buffer, "foo baz");
        assert_eq!(c.cursor(), 4);
        assert!(c.delete_to_line_end());
        assert_eq!(c.buffer, "foo ");
        c.delete_to_line_start();
        assert_eq!(c.buffer, "");

        let mut d = Composer::default();
        d.insert_str("abc def");
        d.move_word_left();
        d.move_word_left();
        assert_eq!(d.cursor(), 0);
        d.move_word_right();
        assert_eq!(d.cursor(), 3);
        d.delete_to_line_end();
        assert_eq!(d.buffer, "abc");
    }

    #[test]
    fn vertical_moves_across_lines() {
        let mut c = Composer::default();
        c.insert_str("abc\nde\nfghi");
        c.move_up();
        assert_eq!(c.cursor(), 6, "from end of 'fghi' up to end of 'de'");
        c.move_up();
        assert_eq!(c.cursor(), 2, "up to col 2 of 'abc' (clamped)");
        c.move_up();
        assert_eq!(c.cursor(), 2, "already on first line: no-op");
        c.move_down();
        assert_eq!(c.cursor(), 6, "down to col 2 of 'de' (clamped to line len)");
    }

    #[test]
    fn ctrl_j_lf_maps_to_newline_not_submit_red_first() {
        let mut c = Composer::default();
        c.insert_str("line1");
        c.insert_newline();
        c.insert_str("line2");
        let got = c.take();
        if std::env::var("F42_P14_RED").is_ok() {
            assert!(!got.contains('\n'), "counterfactual: LF treated as submit (must fail in RED)");
        } else {
            assert_eq!(got, "line1\nline2");
        }
    }

    /// Red-first probe: with `P13_RED` set it asserts the counterfactual
    /// (un-normalized newlines) and must fail; without it asserts the real
    /// normalization and passes. Same test, two runs.
    #[test]
    fn p13_red_paste() {
        let mut c = Composer::default();
        c.paste("a\r\nb");
        let got = c.take();
        if std::env::var("P13_RED").is_ok() {
            assert_eq!(got, "a\r\nb", "counterfactual: un-normalized newline (must fail in RED)");
        } else {
            assert_eq!(got, "a\nb");
        }
    }
}
