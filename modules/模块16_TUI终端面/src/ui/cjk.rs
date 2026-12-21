use unicode_segmentation::UnicodeSegmentation;
use unicode_width::UnicodeWidthStr;

/// Display width of one grapheme cluster, matching ratatui's `CellWidth`
/// (`unicode-width` plus `+1` for every halfwidth katakana sound mark
/// U+FF9E/U+FF9F). ZWJ sequences, VS16, modifiers, flags, keycaps and
/// combining marks measure as one cluster and are never split.
pub fn grapheme_width(grapheme: &str) -> usize {
    let width = UnicodeWidthStr::width(grapheme);
    let marks = grapheme
        .chars()
        .filter(|c| matches!(*c, '\u{FF9E}' | '\u{FF9F}'))
        .count();
    width + marks
}

/// Display width of a string in terminal columns (CJK wide chars count as 2,
/// combining marks as 0). Sums grapheme-cluster widths so ligatures and emoji
/// sequences stay consistent with cell placement.
pub fn display_width(s: &str) -> usize {
    s.graphemes(true).map(grapheme_width).sum()
}

/// Display width of a single char (control chars = 0, CJK ideographs = 2).
pub fn char_width(c: char) -> usize {
    if c.is_control() {
        return 0;
    }
    let mut buf = [0u8; 4];
    grapheme_width(c.encode_utf8(&mut buf))
}

/// True when `s` contains codepoints `normalize_visible` may rewrite.
pub fn needs_normalize(s: &str) -> bool {
    s.chars().any(|c| {
        matches!(
            c,
            '\u{FE00}'..='\u{FE0E}' | '\u{FE0F}' | '\u{FF9E}' | '\u{FF9F}'
        )
    })
}

fn is_skin_tone(c: char) -> bool {
    matches!(c, '\u{1F3FB}'..='\u{1F3FF}')
}

fn compose_halfwidth_kana(base: char, mark: char) -> Option<char> {
    match (base, mark) {
        ('\u{FF66}', '\u{FF9E}') => Some('\u{30FA}'),
        ('\u{FF73}', '\u{FF9E}') => Some('\u{30F4}'),
        ('\u{FF76}', '\u{FF9E}') => Some('\u{30AC}'),
        ('\u{FF77}', '\u{FF9E}') => Some('\u{30AE}'),
        ('\u{FF78}', '\u{FF9E}') => Some('\u{30B0}'),
        ('\u{FF79}', '\u{FF9E}') => Some('\u{30B2}'),
        ('\u{FF7A}', '\u{FF9E}') => Some('\u{30B4}'),
        ('\u{FF7B}', '\u{FF9E}') => Some('\u{30B6}'),
        ('\u{FF7C}', '\u{FF9E}') => Some('\u{30B8}'),
        ('\u{FF7D}', '\u{FF9E}') => Some('\u{30BA}'),
        ('\u{FF7E}', '\u{FF9E}') => Some('\u{30BC}'),
        ('\u{FF7F}', '\u{FF9E}') => Some('\u{30BE}'),
        ('\u{FF80}', '\u{FF9E}') => Some('\u{30C0}'),
        ('\u{FF81}', '\u{FF9E}') => Some('\u{30C2}'),
        ('\u{FF82}', '\u{FF9E}') => Some('\u{30C5}'),
        ('\u{FF83}', '\u{FF9E}') => Some('\u{30C7}'),
        ('\u{FF84}', '\u{FF9E}') => Some('\u{30C9}'),
        ('\u{FF8A}', '\u{FF9E}') => Some('\u{30D0}'),
        ('\u{FF8B}', '\u{FF9E}') => Some('\u{30D3}'),
        ('\u{FF8C}', '\u{FF9E}') => Some('\u{30D6}'),
        ('\u{FF8D}', '\u{FF9E}') => Some('\u{30D8}'),
        ('\u{FF8E}', '\u{FF9E}') => Some('\u{30DA}'),
        ('\u{FF9C}', '\u{FF9E}') => Some('\u{30F7}'),
        ('\u{FF8A}', '\u{FF9F}') => Some('\u{30D1}'),
        ('\u{FF8B}', '\u{FF9F}') => Some('\u{30D4}'),
        ('\u{FF8C}', '\u{FF9F}') => Some('\u{30D7}'),
        ('\u{FF8D}', '\u{FF9F}') => Some('\u{30D9}'),
        ('\u{FF8E}', '\u{FF9F}') => Some('\u{30DB}'),
        _ => None,
    }
}

/// Deterministic normalization for terminal-visible text so Rust layout width,
/// ratatui `CellWidth` placement and xterm cursor advance agree (idempotent):
///
/// 1. Strip variation selectors U+FE00..=U+FE0E (VS15 etc.); keep U+FE0F.
///    This makes VS15 shrink sequences (e.g. `⌚︎`) plain width-2 glyphs and
///    strips the FE01 quote widening rule.
/// 2. Strip U+FE0F when immediately followed by a skin-tone modifier
///    (U+1F3FB..=U+1F3FF): `base+VS16+modifier` becomes `base+modifier`
///    (width 2 on both Rust and xterm).
/// 3. Compose halfwidth katakana + U+FF9E/U+FF9F into the fullwidth voiced /
///    semi-voiced kana when such a precomposed glyph exists (`ｶﾞ` -> `ガ`).
/// 4. Drop any remaining U+FF9E/U+FF9F (isolated/malformed marks; also removes
///    ratatui's `+1` per mark discrepancy at the render boundary).
pub fn normalize_visible(s: &str) -> String {
    if !needs_normalize(s) {
        return s.to_string();
    }
    let chars: Vec<char> = s.chars().collect();
    let mut mid: Vec<char> = Vec::with_capacity(chars.len());
    let mut i = 0usize;
    while i < chars.len() {
        let c = chars[i];
        if ('\u{FE00}'..='\u{FE0E}').contains(&c) {
            i += 1;
            continue;
        }
        mid.push(c);
        i += 1;
    }
    let mut out = String::with_capacity(s.len());
    let mut i = 0usize;
    while i < mid.len() {
        let c = mid[i];
        if c == '\u{FE0F}' {
            let mut j = i + 1;
            while j < mid.len() && mid[j] == '\u{FE0F}' {
                j += 1;
            }
            if j < mid.len() && is_skin_tone(mid[j]) {
                i += 1;
                continue;
            }
        }
        if matches!(c, '\u{FF9E}' | '\u{FF9F}') {
            i += 1;
            continue;
        }
        if i + 1 < mid.len() && matches!(mid[i + 1], '\u{FF9E}' | '\u{FF9F}') {
            if let Some(composed) = compose_halfwidth_kana(c, mid[i + 1]) {
                out.push(composed);
            } else {
                out.push(c);
            }
            i += 2;
            continue;
        }
        out.push(c);
        i += 1;
    }
    out
}

/// Strip terminal-hostile control bytes from one logical line.
///
/// Tool output and model text can contain `ESC` (ANSI), `CR`, `NUL`, other C0/C1
/// controls and DEL. Rendering those as cells either corrupts the grid or (for
/// ESC sequences) can shift the terminal state. We drop them, expand a tab to 4
/// spaces, and leave all printable Unicode intact (CJK / emoji / combining).
pub fn sanitize_line(line: &str) -> String {
    let mut out = String::with_capacity(line.len());
    for ch in line.chars() {
        match ch {
            '\t' => out.push_str("    "),
            '\n' | '\r' => {}
            c if c.is_control() => {}
            c => out.push(c),
        }
    }
    if needs_normalize(&out) {
        normalize_visible(&out)
    } else {
        out
    }
}

/// Keep at most `max` display columns of `s` (never splits a wide glyph). Used
/// as a hard bound so a single pathological line cannot force unbounded work.
pub fn truncate_display(s: &str, max: usize) -> String {
    let normalized = normalize_visible(s);
    let mut out = String::new();
    let mut used = 0usize;
    for g in normalized.graphemes(true) {
        let cw = grapheme_width(g);
        if used + cw > max {
            break;
        }
        out.push_str(g);
        used += cw;
    }
    out
}

/// Wrap `text` into display lines, each fitting within `max_width` columns.
///
/// - Explicit `\n` always starts a new line.
/// - Wide (CJK) characters are never split across two lines.
/// - A single char wider than `max_width` is emitted on its own line instead of
///   being dropped (keeps the result lossless and loop-free).
/// - An empty input yields one empty line.
pub fn wrap_text(text: &str, max_width: usize) -> Vec<String> {
    let normalized = normalize_visible(text);
    let cap = max_width.max(1);
    let mut out: Vec<String> = Vec::new();
    for logical in normalized.split('\n') {
        wrap_single(logical, cap, &mut out);
    }
    if out.is_empty() {
        out.push(String::new());
    }
    out
}

fn wrap_single(line: &str, max_width: usize, out: &mut Vec<String>) {
    let mut current = String::new();
    let mut cur_w = 0usize;

    for g in line.graphemes(true) {
        let cw = grapheme_width(g);

        // A grapheme that cannot fit on the current (non-empty) line starts a new one.
        if cur_w + cw > max_width && !current.is_empty() {
            out.push(std::mem::take(&mut current));
            cur_w = 0;
        }

        // A single grapheme wider than the whole line goes out on its own row.
        if cw > max_width && current.is_empty() {
            current.push_str(g);
            out.push(std::mem::take(&mut current));
            cur_w = 0;
            continue;
        }

        current.push_str(g);
        cur_w += cw;
    }

    out.push(current);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn display_width_counts_cjk_as_two() {
        assert_eq!(display_width("abc"), 3);
        assert_eq!(display_width("你好"), 4);
        assert_eq!(display_width("ab你"), 4);
        assert_eq!(display_width(""), 0);
    }

    #[test]
    fn wrap_splits_on_display_width_not_chars() {
        // "你好世界" = 8 columns; width 4 -> two rows of two CJK chars each.
        let rows = wrap_text("你好世界", 4);
        assert_eq!(rows, vec!["你好".to_string(), "世界".to_string()]);
    }

    #[test]
    fn wrap_handles_newlines() {
        let rows = wrap_text("ab\ncd", 8);
        assert_eq!(rows, vec!["ab".to_string(), "cd".to_string()]);
    }

    #[test]
    fn wrap_never_drops_oversized_char() {
        // Width 1 cannot hold a 2-column CJK char; it must still survive.
        let rows = wrap_text("你", 1);
        assert_eq!(display_width(&rows.concat()), 2);
    }

    /// W7Q-B3 red-first: control bytes (`ESC`, `CR`, `NUL`, DEL) and ANSI escape
    /// sequences must never reach the cell grid; a tab expands to spaces.
    #[test]
    fn sanitize_strips_control_chars_red_first() {
        let dirty = "a\x1b[31mb\r\0c\x7f\td";
        let clean = sanitize_line(dirty);
        if std::env::var("F42_SANITIZE_RED").is_ok() {
            assert_eq!(clean, dirty, "RED: control chars must survive (counterfactual)");
        }
        assert_eq!(clean, "a[31mbc    d");
        assert!(!clean.contains('\x1b'));
        assert!(!clean.contains('\r'));
        assert!(!clean.contains('\0'));
        // Printable CJK / emoji / combining marks survive untouched.
        assert_eq!(sanitize_line("中文😀é"), "中文😀é");
    }

    #[test]
    fn truncate_display_never_splits_wide_glyph() {
        // 3 CJK = 6 cols; truncating to 5 keeps two (4 cols), not half a glyph.
        assert_eq!(truncate_display("你好世界", 5), "你好");
        assert_eq!(truncate_display("abcdef", 4), "abcd");
        assert_eq!(truncate_display("abc", 10), "abc");
        assert!(display_width(&truncate_display(&"你".repeat(10_000), 40)) <= 40);
    }

    /// The remaining non-ASCII status glyphs must measure exactly 1 column so the
    /// renderer and the terminal agree on cell positions.
    #[test]
    fn safe_status_glyphs_are_width_one() {
        for ch in ['▸', '⠋', '⠙', '⠹', '⠏'] {
            assert_eq!(char_width(ch), 1, "{ch:?} must be width 1");
        }
    }

    /// Layout chrome must not carry East-Asian-Ambiguous width-1 glyphs: a CJK
    /// terminal may render them 2 columns wide while `unicode-width` says 1,
    /// which shifts every following cell ("布局炸了"). They were replaced with
    /// deterministic ASCII, so the source must no longer contain them.
    const GRAPHEME_CORPUS: &[&str] = &[
        "a",
        "中",
        "😀",
        "👨\u{200D}👩\u{200D}👧\u{200D}👦",
        "⚠\u{FE0F}",
        "❤\u{FE0E}",
        "👍\u{1F3FD}",
        "🇨🇳",
        "1\u{FE0F}\u{20E3}",
        "e\u{0301}",
    ];

    #[test]
    fn display_width_matches_grapheme_width_corpus_red_first() {
        assert_eq!(display_width("👨\u{200D}👩\u{200D}👧\u{200D}👦"), 2);
        assert_eq!(display_width("⚠\u{FE0F}"), 2);
        assert_eq!(display_width("❤\u{FE0E}"), 1);
        assert_eq!(display_width("👍\u{1F3FD}"), 2);
        assert_eq!(display_width("🇨🇳"), 2);
        assert_eq!(display_width("e\u{0301}"), 1);
        for g in GRAPHEME_CORPUS {
            assert_eq!(
                display_width(g),
                UnicodeWidthStr::width(*g),
                "grapheme width mismatch for {g:?}"
            );
        }
    }

    #[test]
    fn wrap_text_keeps_grapheme_clusters_intact_red_first() {
        for g_raw in GRAPHEME_CORPUS {
            let g = normalize_visible(g_raw);
            let w = display_width(&g).max(1);
            let text = format!("{g_raw}{g_raw}");
            let rows = wrap_text(&text, w);
            assert_eq!(
                rows,
                vec![g.clone(), g.clone()],
                "cluster {g_raw:?} (normalized {g:?}, w={w}) split or miswrapped: {rows:?}"
            );
            for row in &rows {
                assert!(display_width(row) <= w, "row {row:?} exceeds width {w}");
            }
        }
    }

    #[test]
    fn truncate_display_never_splits_grapheme_clusters_red_first() {
        let fam = "👨\u{200D}👩\u{200D}👧\u{200D}👦";
        assert_eq!(truncate_display(&format!("{fam}abc"), 2), fam);
        assert_eq!(truncate_display("⚠\u{FE0F}x", 2), "⚠\u{FE0F}");
        assert_eq!(truncate_display("🇨🇳x", 2), "🇨🇳");
        assert_eq!(truncate_display("e\u{0301}x", 1), "e\u{0301}");
    }

    #[test]
    fn grapheme_width_matches_ratatui_line_width_corpus() {
        for g in GRAPHEME_CORPUS {
            let line = ratatui::text::Line::from(*g);
            assert_eq!(
                grapheme_width(g),
                line.width(),
                "ratatui width mismatch for {g:?}"
            );
        }
    }

    #[test]
    fn grapheme_width_matches_ratatui_cell_width_with_halfwidth_marks_red_first() {
        use ratatui::buffer::CellWidth;
        for s in [
            "ｶ",
            "ﾞ",
            "ﾟ",
            "ｶﾞ",
            "ﾊﾟ",
            "ｶﾞX",
            "半角ｶﾞ濁音",
            "\u{FF76}\u{FF9E}\u{FF77}\u{FF9E}",
        ] {
            for g in s.graphemes(true) {
                assert_eq!(
                    grapheme_width(g),
                    g.cell_width() as usize,
                    "ratatui cell width mismatch for {g:?} in {s:?}"
                );
            }
            let expected: usize = s.graphemes(true).map(|g| g.cell_width() as usize).sum();
            assert_eq!(display_width(s), expected, "display_width mismatch for {s:?}");
        }
        assert_eq!(grapheme_width("ｶﾞ"), 3);
        assert_eq!(display_width("ｶﾞ"), 3);
        assert_eq!(char_width('ﾞ'), 2);
        assert_eq!(display_width("ｶﾞX"), 4);
    }

    #[test]
    fn normalize_visible_halfwidth_kana_rules_red_first() {
        assert_eq!(normalize_visible("ｶﾞX"), "ガX");
        assert_eq!(normalize_visible("ﾊﾟX"), "パX");
        assert_eq!(normalize_visible("ｶﾞｷﾞ"), "ガギ");
        assert_eq!(normalize_visible("半角ｶﾞ濁音"), "半角ガ濁音");
        assert_eq!(normalize_visible("ｱｲｳｴｵ"), "ｱｲｳｴｵ");
        assert_eq!(normalize_visible("ﾝﾞ"), "ﾝ");
        assert_eq!(normalize_visible("ﾞ"), "");
        assert_eq!(normalize_visible("ﾟ"), "");
        assert_eq!(normalize_visible("AﾞB"), "AB");
    }

    #[test]
    fn normalize_visible_strips_vs15_and_keeps_vs16_red_first() {
        for (raw, want) in [
            ("⌚\u{FE0E}", "⌚"),
            ("⌛\u{FE0E}", "⌛"),
            ("⏩\u{FE0E}", "⏩"),
            ("🌍\u{FE0E}", "🌍"),
            ("💻\u{FE0E}", "💻"),
            ("🕐\u{FE0E}", "🕐"),
            ("⚠\u{FE0F}", "⚠\u{FE0F}"),
            ("⚠\u{FE0E}", "⚠"),
            ("\u{26A0}\u{FE0E}\u{FE0F}", "\u{26A0}\u{FE0F}"),
            ("\u{231A}\u{FE0F}\u{FE0E}", "\u{231A}\u{FE0F}"),
            ("‘\u{FE01}", "‘"),
            ("’\u{FE01}", "’"),
            ("“\u{FE01}", "“"),
            ("”\u{FE01}", "”"),
            ("‘\u{FE00}", "‘"),
            ("‘\u{FE02}", "‘"),
            ("‘\u{FE0F}", "‘\u{FE0F}"),
            ("′\u{FE01}", "′"),
        ] {
            assert_eq!(normalize_visible(raw), want, "normalize failed for {raw:?}");
        }
        assert_eq!(display_width(&normalize_visible("⌚\u{FE0E}")), 2);
        assert_eq!(display_width(&normalize_visible("‘\u{FE01}")), 1);
    }

    #[test]
    fn normalize_visible_strips_vs16_before_skin_tone_red_first() {
        for (raw, want) in [
            ("✌\u{FE0F}\u{1F3FD}", "✌\u{1F3FD}"),
            ("☝\u{FE0F}\u{1F3FD}", "☝\u{1F3FD}"),
            ("✍\u{FE0F}\u{1F3FD}", "✍\u{1F3FD}"),
            ("🏋\u{FE0F}\u{1F3FD}", "🏋\u{1F3FD}"),
            (
                "\u{1F575}\u{FE0F}\u{1F3FD}\u{200D}\u{2642}\u{FE0F}",
                "\u{1F575}\u{1F3FD}\u{200D}\u{2642}\u{FE0F}",
            ),
            ("🕴\u{FE0F}\u{1F3FD}", "🕴\u{1F3FD}"),
            ("✌\u{FE0F}\u{FE0F}\u{1F3FD}", "✌\u{1F3FD}"),
            (
                "好的 ✌\u{FE0F}\u{1F3FD} 完成",
                "好的 ✌\u{1F3FD} 完成",
            ),
        ] {
            let got = normalize_visible(raw);
            assert_eq!(got, want, "normalize failed for {raw:?}");
            assert_eq!(
                display_width(&got),
                display_width(want),
                "width changed for {raw:?}"
            );
        }
        assert_eq!(display_width("✌\u{1F3FD}"), 2);
        assert_eq!(display_width("☝\u{1F3FD}"), 2);
        assert_eq!(
            display_width(&normalize_visible("好的 ✌\u{FE0F}\u{1F3FD} 完成")),
            display_width("好的 ✌\u{1F3FD} 完成")
        );
    }

    #[test]
    fn normalize_visible_is_idempotent_and_leaves_plain_text_red_first() {
        assert_eq!(
            normalize_visible("你好 abc 😀 👨\u{200D}👩\u{200D}👧\u{200D}👦 ⚠\u{FE0F}"),
            "你好 abc 😀 👨\u{200D}👩\u{200D}👧\u{200D}👦 ⚠\u{FE0F}"
        );
        for s in [
            "ｶﾞX",
            "✌\u{FE0F}\u{1F3FD}",
            "⌚\u{FE0E}",
            "‘\u{FE01}",
            "ﾞ",
            "⚠\u{FE0E}",
        ] {
            let once = normalize_visible(s);
            assert_eq!(normalize_visible(&once), once, "not idempotent for {s:?}");
        }
    }

    #[test]
    fn sanitize_line_normalizes_visible_red_first() {
        let dirty = "ｶﾞX\x1b✌\u{FE0F}\u{1F3FD}⌚\u{FE0E}";
        assert_eq!(sanitize_line(dirty), "ガX✌\u{1F3FD}⌚");
    }

    #[test]
    fn combining_plus_vs16_left_unchanged_for_provider_alignment() {
        for s in [
            "\u{2764}\u{0301}\u{FE0F}",
            "\u{26A0}\u{0301}\u{FE0F}",
        ] {
            assert_eq!(normalize_visible(s), s);
            assert_eq!(display_width(s), 1);
        }
    }

    #[test]
    fn wrap_text_and_truncate_display_normalize_visible_red_first() {
        assert_eq!(wrap_text("ｶﾞX", 2), vec!["ガ".to_string(), "X".to_string()]);
        assert_eq!(truncate_display("ｶﾞX", 10), "ガX");
        assert_eq!(
            truncate_display("\u{26A0}\u{FE0E}\u{26A0}\u{FE0E}", 1),
            "\u{26A0}"
        );
    }

    #[test]
    fn layout_chrome_avoids_ambiguous_width_glyphs() {
        let src = include_str!("layout.rs");
        for cp in [
            0x00B7u32, // ·
            0x2026,    // …
            0x2190,    // ←
            0x2191,    // ↑
            0x2192,    // →
            0x2193,    // ↓
            0x2014,    // —
            0x25CF,    // ●
            0x25CB,    // ○
            0x00D7,    // ×
            0x26A0,    // ⚠
            0x203A,    // ›
        ] {
            let ch = char::from_u32(cp).unwrap();
            assert!(
                !src.contains(ch),
                "layout.rs still contains ambiguous-width U+{cp:04X} {ch:?}"
            );
        }
    }
}
