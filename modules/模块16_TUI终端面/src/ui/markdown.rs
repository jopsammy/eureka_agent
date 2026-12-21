//! Lightweight, dependency-free markdown + diff classifier for assistant text.
//!
//! Produces *logical* styled lines (spans carry bold/italic/code flags) that the
//! transcript then wraps and colors via the theme. It is intentionally a subset:
//! fenced code blocks (with long-code folding), diff lines (+/-/@@), headings,
//! list markers, GFM tables (display-width aligned, ASCII box), and inline
//! `**bold**` / `*italic*` / `` `code` ``. Nothing here touches the terminal, so
//! it is directly unit-testable.

use crate::ui::cjk;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum MdRow {
    #[default]
    Plain,
    Heading,
    ListItem,
    Code,
    DiffAdd,
    DiffDel,
    DiffHunk,
    CodeFence,
    Fold,
    TableBorder,
    TableHeader,
    TableRow,
}

#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct MdSpan {
    pub text: String,
    pub strong: bool,
    pub italic: bool,
    pub code: bool,
}

impl MdSpan {
    fn plain(text: impl Into<String>) -> Self {
        MdSpan {
            text: text.into(),
            ..Default::default()
        }
    }
}

#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct MdLine {
    pub row: MdRow,
    pub spans: Vec<MdSpan>,
}

/// Maximum fenced-code body lines before folding.
const CODE_FOLD_AT: usize = 16;
/// How many lines to keep when folding a long code block.
const CODE_KEEP: usize = 14;

/// Count added / removed lines inside fenced code (ignores `+++`/`---` and
/// markdown list bullets like `- item` outside code).
pub fn diff_stats(text: &str) -> (usize, usize) {
    let mut add = 0;
    let mut del = 0;
    let mut in_code = false;
    for line in text.split('\n') {
        let trimmed = line.trim_start();
        if trimmed.starts_with("```") {
            in_code = !in_code;
            continue;
        }
        if !in_code {
            continue;
        }
        if trimmed.starts_with("+++") || trimmed.starts_with("---") {
            continue;
        }
        if trimmed.starts_with('+') {
            add += 1;
        } else if trimmed.starts_with('-') {
            del += 1;
        }
    }
    (add, del)
}

/// Classify a fenced-code/mixed text block into logical styled lines.
pub fn render_block(text: &str) -> Vec<MdLine> {
    render_block_width(text, None)
}

/// Like [`render_block`], but formats GFM tables to fit `max_width` display
/// columns when known (the transcript passes the viewport width). `None` uses a
/// conservative default budget so an unwrapped preview never explodes.
pub fn render_block_width(text: &str, max_width: Option<usize>) -> Vec<MdLine> {
    let normalized = cjk::normalize_visible(text);
    let lines: Vec<&str> = normalized.split('\n').collect();
    let mut out: Vec<MdLine> = Vec::new();
    let mut in_code = false;
    let mut code_buf: Vec<MdLine> = Vec::new();

    let mut i = 0;
    while i < lines.len() {
        let raw = lines[i];
        let trimmed = raw.trim_start();
        if trimmed.starts_with("```") {
            if !in_code {
                in_code = true;
                let lang = trimmed.trim_start_matches('`').trim().to_string();
                code_buf.clear();
                let title = if lang.is_empty() {
                    "╭─ code".to_string()
                } else {
                    format!("╭─ code · {lang}")
                };
                out.push(MdLine {
                    row: MdRow::CodeFence,
                    spans: vec![MdSpan::plain(title)],
                });
            } else {
                flush_code(&mut code_buf, &mut out);
                in_code = false;
                out.push(MdLine {
                    row: MdRow::CodeFence,
                    spans: vec![MdSpan::plain("╰─")],
                });
            }
            i += 1;
            continue;
        }

        if in_code {
            let row = if trimmed.starts_with("@@") {
                MdRow::DiffHunk
            } else if trimmed.starts_with('+') && !trimmed.starts_with("+++") {
                MdRow::DiffAdd
            } else if trimmed.starts_with('-') && !trimmed.starts_with("---") {
                MdRow::DiffDel
            } else {
                MdRow::Code
            };
            code_buf.push(MdLine {
                row,
                spans: vec![MdSpan::plain(raw.to_string())],
            });
            i += 1;
            continue;
        }

        // GFM table: header row followed by a `|---|:--:|` separator row. A
        // malformed / too-narrow table falls through to plain text (never panics).
        if is_table_header(&lines, i) {
            let mut j = i + 2;
            while j < lines.len() && is_table_row(lines[j]) {
                j += 1;
            }
            if let Some(table) = render_table(&lines[i..j], max_width) {
                out.extend(table);
                i = j;
                continue;
            }
        }

        out.push(classify_plain(raw));
        i += 1;
    }

    if in_code {
        flush_code(&mut code_buf, &mut out);
    }

    if out.is_empty() {
        out.push(MdLine {
            row: MdRow::Plain,
            spans: Vec::new(),
        });
    }
    out
}

// ---- GFM table support -----------------------------------------------------

/// Split a table row into trimmed cells, honouring `\|` escapes and optional
/// leading/trailing pipes. Returns `None` for a line with no pipe at all.
fn split_cells(line: &str) -> Option<Vec<String>> {
    let s = line.trim();
    if !s.contains('|') {
        return None;
    }
    let s = s.strip_prefix('|').unwrap_or(s);
    let s = s.strip_suffix('|').unwrap_or(s);
    let mut cells = Vec::new();
    let mut cur = String::new();
    let mut escaped = false;
    for ch in s.chars() {
        if escaped {
            cur.push(ch);
            escaped = false;
            continue;
        }
        match ch {
            '\\' => escaped = true,
            '|' => {
                cells.push(cur.trim().to_string());
                cur.clear();
            }
            _ => cur.push(ch),
        }
    }
    cells.push(cur.trim().to_string());
    Some(cells)
}

fn is_separator_row(line: &str) -> bool {
    let cells = match split_cells(line) {
        Some(c) => c,
        None => return false,
    };
    if cells.is_empty() {
        return false;
    }
    cells.iter().all(|c| {
        let t = c.trim();
        let t = t.strip_prefix(':').unwrap_or(t);
        let t = t.strip_suffix(':').unwrap_or(t);
        !t.is_empty() && t.chars().all(|ch| ch == '-')
    })
}

fn is_table_row(line: &str) -> bool {
    split_cells(line).is_some()
}

fn is_table_header(lines: &[&str], i: usize) -> bool {
    if i + 1 >= lines.len() {
        return false;
    }
    let head = match split_cells(lines[i]) {
        Some(h) => h,
        None => return false,
    };
    if head.len() < 2 {
        return false;
    }
    if !is_separator_row(lines[i + 1]) {
        return false;
    }
    // Header and separator column counts must agree, else it is not a table.
    split_cells(lines[i + 1]).map(|s| s.len()).unwrap_or(0) == head.len()
}

/// Render a table block (header + separator + data rows) into ASCII-boxed rows
/// whose display width never exceeds `max_width`. Returns `None` when the table
/// cannot be laid out (too narrow / no room) so the caller falls back to text.
fn render_table(block: &[&str], max_width: Option<usize>) -> Option<Vec<MdLine>> {
    // A usable table needs a header, a separator row, and at least one data row;
    // header-only / empty tables degrade to plain text (no box, no panic).
    if block.len() < 3 {
        return None;
    }
    let header = split_cells(block[0])?;
    let ncols = header.len();
    if ncols < 2 {
        return None;
    }
    let mut rows: Vec<Vec<String>> = Vec::new();
    for raw in block.iter().skip(2) {
        let mut cells = split_cells(raw)?;
        // Tolerate ragged rows: pad short rows, drop extra cells.
        cells.resize(ncols, String::new());
        rows.push(cells);
    }

    // Natural width per column (display columns; CJK = 2).
    let mut nat = vec![1usize; ncols];
    for (c, cell) in header.iter().enumerate() {
        nat[c] = nat[c].max(cjk::display_width(cell).max(1));
    }
    for row in &rows {
        for (c, cell) in row.iter().enumerate() {
            if c < ncols {
                nat[c] = nat[c].max(cjk::display_width(cell).max(1));
            }
        }
    }

    // Budget: "| " + cells + " |" => 3*ncols+1 fixed columns.
    let budget = max_width.unwrap_or(160);
    let overhead = ncols.saturating_mul(3).saturating_add(1);
    if budget <= overhead + ncols {
        return None;
    }
    let avail = budget - overhead;
    let widths = fit_widths(&nat, avail);

    let border = |left: char, mid: char, right: char| -> String {
        let mut s = String::new();
        s.push(left);
        for (c, w) in widths.iter().enumerate() {
            // Each cell is rendered as " cell " (w + 2 columns), so the border
            // segment must be the same width for the box to line up.
            s.push_str(&"-".repeat(*w + 2));
            s.push(if c + 1 == widths.len() { right } else { mid });
        }
        s
    };
    let render_row = |cells: &[String]| -> String {
        let mut s = String::from("|");
        for (c, w) in widths.iter().enumerate() {
            let cell = cells.get(c).map(|x| x.as_str()).unwrap_or("");
            s.push(' ');
            s.push_str(&fit_cell(cell, *w));
            s.push(' ');
            s.push('|');
        }
        s
    };

    let mut out = Vec::new();
    out.push(MdLine {
        row: MdRow::TableBorder,
        spans: vec![MdSpan::plain(border('+', '+', '+'))],
    });
    out.push(MdLine {
        row: MdRow::TableHeader,
        spans: vec![MdSpan::plain(render_row(&header))],
    });
    out.push(MdLine {
        row: MdRow::TableBorder,
        spans: vec![MdSpan::plain(border('+', '+', '+'))],
    });
    for row in &rows {
        out.push(MdLine {
            row: MdRow::TableRow,
            spans: vec![MdSpan::plain(render_row(row))],
        });
    }
    out.push(MdLine {
        row: MdRow::TableBorder,
        spans: vec![MdSpan::plain(border('+', '+', '+'))],
    });

    // Hard guarantee: every rendered line fits the viewport budget.
    for line in &out {
        let w = line.spans.iter().map(|s| cjk::display_width(&s.text)).sum::<usize>();
        if w > budget {
            return None;
        }
    }
    Some(out)
}

/// Shrink natural column widths to fit `avail`, never below 1 column. Largest
/// deficits are filled first so wide columns keep their content when possible.
fn fit_widths(nat: &[usize], avail: usize) -> Vec<usize> {
    let sum: usize = nat.iter().sum();
    if sum <= avail {
        return nat.to_vec();
    }
    let mut w = vec![1usize; nat.len()];
    let mut rem = avail.saturating_sub(nat.len());
    while rem > 0 {
        let mut best: Option<usize> = None;
        let mut best_def = 0usize;
        for (i, &n) in nat.iter().enumerate() {
            let deficit = n.saturating_sub(w[i]);
            if deficit > best_def {
                best_def = deficit;
                best = Some(i);
            }
        }
        match best {
            Some(i) => {
                w[i] += 1;
                rem -= 1;
            }
            None => break,
        }
    }
    w
}

/// Fit one cell into `width` display columns: pad right when short, truncate
/// with an ASCII `...` when long (CJK-safe, never splits a wide glyph).
fn fit_cell(cell: &str, width: usize) -> String {
    let cell = cjk::normalize_visible(cell);
    let dw = cjk::display_width(&cell);
    if dw <= width {
        let mut s = cell;
        s.push_str(&" ".repeat(width - dw));
        return s;
    }
    let keep = if width > 3 { width - 3 } else { width };
    let mut s = cjk::truncate_display(&cell, keep);
    if width > 3 {
        s.push_str("...");
    }
    let dw = cjk::display_width(&s);
    if dw < width {
        s.push_str(&" ".repeat(width - dw));
    }
    s
}

fn flush_code(buf: &mut Vec<MdLine>, out: &mut Vec<MdLine>) {
    if buf.len() <= CODE_FOLD_AT {
        out.append(buf);
        return;
    }
    let total = buf.len();
    let mut it = buf.drain(..);
    for _ in 0..CODE_KEEP {
        if let Some(line) = it.next() {
            out.push(line);
        }
    }
    out.push(MdLine {
        row: MdRow::Fold,
        spans: vec![MdSpan::plain(format!(
            "… (+{} 行代码已折叠)",
            total - CODE_KEEP
        ))],
    });
}

fn classify_plain(raw: &str) -> MdLine {
    let trimmed = raw.trim_end();
    let lead = trimmed.trim_start();

    // Heading: leading 1-6 '#' then space/end.
    let hashes = lead.chars().take_while(|c| *c == '#').count();
    if (1..=6).contains(&hashes) {
        let rest = lead[hashes..].trim_start();
        return MdLine {
            row: MdRow::Heading,
            spans: parse_inline(rest),
        };
    }

    // List item: "- ", "* ", "+ ", or "N. ".
    let is_bullet = lead.starts_with("- ") || lead.starts_with("* ") || lead.starts_with("+ ");
    let is_numbered = {
        let digits = lead.chars().take_while(|c| c.is_ascii_digit()).count();
        digits > 0 && lead[digits..].starts_with(". ")
    };
    if is_bullet || is_numbered {
        let marker_len = if is_bullet {
            2
        } else {
            lead.chars().take_while(|c| c.is_ascii_digit()).count() + 2
        };
        let rest: String = lead.chars().skip(marker_len).collect();
        let mut spans = vec![MdSpan::plain("• ")];
        spans.extend(parse_inline(&rest));
        return MdLine {
            row: MdRow::ListItem,
            spans,
        };
    }

    MdLine {
        row: MdRow::Plain,
        spans: parse_inline(trimmed),
    }
}

/// Parse a single line's inline markup into spans.
fn parse_inline(s: &str) -> Vec<MdSpan> {
    let chars: Vec<char> = s.chars().collect();
    let n = chars.len();
    let mut out: Vec<MdSpan> = Vec::new();
    let mut buf = String::new();
    let mut i = 0;

    fn flush(out: &mut Vec<MdSpan>, buf: &mut String) {
        if !buf.is_empty() {
            out.push(MdSpan::plain(std::mem::take(buf)));
        }
    }

    while i < n {
        let c = chars[i];
        // inline code: `...`
        if c == '`' {
            if let Some(close) = find_char(&chars, i + 1, '`') {
                flush(&mut out, &mut buf);
                let inner: String = chars[i + 1..close].iter().collect();
                out.push(MdSpan {
                    text: inner,
                    code: true,
                    ..Default::default()
                });
                i = close + 1;
                continue;
            }
        }
        // bold: **...**
        if c == '*' && i + 1 < n && chars[i + 1] == '*' {
            if let Some(close) = find_double_star(&chars, i + 2) {
                flush(&mut out, &mut buf);
                let inner: String = chars[i + 2..close].iter().collect();
                if !inner.is_empty() {
                    out.push(MdSpan {
                        text: inner,
                        strong: true,
                        ..Default::default()
                    });
                }
                i = close + 2;
                continue;
            }
        }
        // italic: *...* or _..._ (single, non-empty, not a run of **)
        if (c == '*' || c == '_') && !(c == '*' && i + 1 < n && chars[i + 1] == '*') {
            if let Some(close) = find_char(&chars, i + 1, c) {
                if close > i + 1 {
                    flush(&mut out, &mut buf);
                    let inner: String = chars[i + 1..close].iter().collect();
                    out.push(MdSpan {
                        text: inner,
                        italic: true,
                        ..Default::default()
                    });
                    i = close + 1;
                    continue;
                }
            }
        }
        buf.push(c);
        i += 1;
    }
    flush(&mut out, &mut buf);
    out
}

fn find_char(chars: &[char], from: usize, target: char) -> Option<usize> {
    (from..chars.len()).find(|&k| chars[k] == target)
}

fn find_double_star(chars: &[char], from: usize) -> Option<usize> {
    let n = chars.len();
    let mut k = from;
    while k + 1 < n {
        if chars[k] == '*' && chars[k + 1] == '*' {
            return Some(k);
        }
        k += 1;
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    fn red() -> bool {
        std::env::var("F42_MD_RED").map(|v| v == "1").unwrap_or(false)
    }

    #[test]
    fn heading_and_list_classified() {
        let lines = render_block("# 标题\n- 一项\n1. 第一");
        assert_eq!(lines[0].row, MdRow::Heading);
        assert_eq!(lines[0].spans.iter().map(|s| s.text.as_str()).collect::<String>(), "标题");
        assert_eq!(lines[1].row, MdRow::ListItem);
        assert_eq!(lines[2].row, MdRow::ListItem);
    }

    #[test]
    fn inline_bold_italic_code() {
        let spans = parse_inline("a **b** *c* `d`");
        let joined: String = spans.iter().map(|s| s.text.as_str()).collect();
        assert_eq!(joined, "a b c d");
        assert!(spans.iter().any(|s| s.text == "b" && s.strong));
        assert!(spans.iter().any(|s| s.text == "c" && s.italic));
        assert!(spans.iter().any(|s| s.text == "d" && s.code));
    }

    #[test]
    fn fenced_code_and_diff_rows() {
        let text = "```diff\n+added\n-removed\n@@ hunk\n+more\n```";
        let lines = render_block(text);
        assert_eq!(lines[0].row, MdRow::CodeFence);
        assert_eq!(lines[1].row, MdRow::DiffAdd);
        assert_eq!(lines[2].row, MdRow::DiffDel);
        assert_eq!(lines[3].row, MdRow::DiffHunk);
        assert!(lines.iter().any(|l| l.row == MdRow::DiffAdd && !red()));
        // RED: claiming a plain row for the +added line must fail.
        if red() {
            assert_eq!(lines[1].row, MdRow::Code, "RED: +added must be plain code (counterfactual)");
        }
        assert_eq!(diff_stats(text), (2, 1));
    }

    #[test]
    fn diff_stats_ignores_list_bullets_outside_code() {
        let text = "```diff\n+added\n-removed\n```\n- item one\n- item two";
        assert_eq!(diff_stats(text), (1, 1));
    }

    #[test]
    fn long_code_is_folded() {
        let body = (0..40).map(|i| format!("line {i}")).collect::<Vec<_>>().join("\n");
        let text = format!("```\n{body}\n```");
        let lines = render_block(&text);
        assert!(lines.iter().any(|l| l.row == MdRow::Fold), "long code must fold");
        assert!(lines.len() < 40, "folded block must be shorter than raw");
    }

    fn widths(lines: &[MdLine]) -> Vec<usize> {
        lines
            .iter()
            .map(|l| l.spans.iter().map(|s| cjk::display_width(&s.text)).sum())
            .collect()
    }

    fn joined(l: &MdLine) -> String {
        l.spans.iter().map(|s| s.text.as_str()).collect()
    }

    /// W7Q-A2 red-first: a GFM table renders as an aligned ASCII box (not the
    /// raw `| a | b |` text), and every row has the same display width.
    #[test]
    fn table_renders_aligned_box_red_first() {
        let text = "| 名称 | 数量 | 备注 |\n| --- | ---: | :--- |\n| 苹果 | 3 | 红 |\n| banana | 12 | yellow |\n| 西瓜 | 1 | 大 |";
        let lines = render_block_width(text, Some(80));
        if std::env::var("F42_TABLE_RED").is_ok() {
            assert!(
                !lines.iter().any(|l| l.row == MdRow::TableBorder),
                "RED: table must stay plain text (counterfactual)"
            );
        }
        assert!(lines.iter().any(|l| l.row == MdRow::TableHeader));
        assert_eq!(
            lines.iter().filter(|l| l.row == MdRow::TableRow).count(),
            3,
            "three data rows expected: {:?}",
            lines.iter().map(joined).collect::<Vec<_>>()
        );
        assert!(lines.iter().any(|l| l.row == MdRow::TableBorder));
        let ws = widths(&lines);
        assert!(ws.windows(2).all(|p| p[0] == p[1]), "all rows must share width: {ws:?}");
        // Header cells are padded to the column width (CJK counts as 2).
        let header = lines.iter().find(|l| l.row == MdRow::TableHeader).unwrap();
        let h = joined(header);
        assert!(h.contains("名称"), "CJK header kept: {h:?}");
        assert!(h.starts_with('|') && h.ends_with('|'), "boxed row: {h:?}");
        // Alignment: the second data row's numeric column is right-padded to the
        // same boundary as the header (same total width above already proves it).
        assert!(!lines.iter().any(|l| l.spans.iter().any(|s| s.text.contains("|---"))));
    }

    /// Over-wide tables truncate each column with an ASCII `...` and never exceed
    /// the requested width.
    #[test]
    fn table_overwide_truncates_to_region_red_first() {
        let long = "x".repeat(60);
        let text = format!("| alpha | beta |\n| --- | --- |\n| {long} | {long} |");
        let lines = render_block_width(&text, Some(40));
        if std::env::var("F42_TABLE_WIDE_RED").is_ok() {
            assert!(
                widths(&lines).iter().any(|w| *w > 40),
                "RED: over-wide table must exceed the region (counterfactual)"
            );
        }
        let ws = widths(&lines);
        assert!(ws.iter().all(|w| *w <= 40), "table must fit 40 cols: {ws:?}");
        assert!(
            lines.iter().any(|l| l.spans.iter().any(|s| s.text.contains("..."))),
            "truncation marker missing: {:?}",
            lines.iter().map(joined).collect::<Vec<_>>()
        );
    }

    /// Malformed / degenerate tables degrade to plain text and never panic.
    #[test]
    fn table_malformed_falls_back_to_plain() {
        for text in [
            "| a | b |\n| x | y |",          // no separator row
            "| a | b |\n| --- |",            // separator/header column mismatch
            "| only |\n| --- |\n| one |",    // single column
            "| a | b |\n| --- | --- |\n",    // header only, no data
            "",
        ] {
            let lines = render_block_width(text, Some(80));
            assert!(
                !lines.iter().any(|l| l.row == MdRow::TableBorder),
                "must not render a box for malformed table: {text:?}"
            );
        }
        // A table-like line inside a fenced code block is code, not a table.
        let in_code = render_block("```\n| a | b |\n| --- | --- |\n```");
        assert!(!in_code.iter().any(|l| l.row == MdRow::TableBorder));
    }

    /// An empty region width must not panic (falls back to text).
    #[test]
    fn table_zero_width_is_safe() {
        let text = "| a | b |\n| --- | --- |\n| 1 | 2 |";
        let lines = render_block_width(text, Some(0));
        assert!(!lines.is_empty());
    }

    #[test]
    fn fit_cell_never_splits_graphemes_red_first() {
        let fam = "👨\u{200D}👩\u{200D}👧\u{200D}👦";
        let fitted = fit_cell(&format!("{fam}abcd"), 5);
        assert_eq!(fitted, format!("{fam}..."), "cell split a grapheme cluster");
        assert_eq!(cjk::display_width(&fitted), 5);
        let fitted = fit_cell("\u{26A0}\u{FE0F}\u{26A0}\u{FE0F}xy", 5);
        assert_eq!(fitted, "\u{26A0}\u{FE0F}...");
        assert_eq!(cjk::display_width(&fitted), 5);
    }

    #[test]
    fn table_with_emoji_cells_stays_aligned_and_fits_budget() {
        let fam = "👨\u{200D}👩\u{200D}👧\u{200D}👦";
        let text = format!(
            "| name | emoji |\n| --- | --- |\n| {fam} | \u{26A0}\u{FE0F}👍\u{1F3FD} |\n| x | 🇨🇳 |"
        );
        let lines = render_block_width(&text, Some(20));
        assert!(lines.iter().any(|l| l.row == MdRow::TableBorder));
        for l in &lines {
            let w: usize = l.spans.iter().map(|s| cjk::display_width(&s.text)).sum();
            assert!(w <= 20, "table line exceeds 20 cols ({w}): {l:?}");
        }
        let joined_all: String = lines.iter().map(joined).collect::<Vec<_>>().join("\n");
        assert!(joined_all.contains(fam), "family emoji split in table: {joined_all}");
        assert!(
            joined_all.contains("👍\u{1F3FD}"),
            "skin-tone cluster split in table: {joined_all}"
        );
    }

    #[test]
    fn markdown_render_and_fit_cell_normalize_visible_red_first() {
        let text = "| name | value |\n| --- | --- |\n| \u{FF76}\u{FF9E}X | \u{270C}\u{FE0F}\u{1F3FD} |\n| \u{231A}\u{FE0E} | \u{FF8A}\u{FF9F}X |";
        let lines = render_block_width(text, Some(40));
        let joined_all: String = lines.iter().map(joined).collect::<Vec<_>>().join("\n");
        assert!(joined_all.contains("ガX"), "kana not normalized: {joined_all}");
        assert!(
            joined_all.contains("✌\u{1F3FD}"),
            "skin sequence not normalized: {joined_all}"
        );
        assert!(joined_all.contains("パX"), "semi-voiced not normalized: {joined_all}");
        assert!(joined_all.contains("⌚"), "VS15 not stripped: {joined_all}");
        assert!(
            !joined_all.contains('\u{FF9E}')
                && !joined_all.contains('\u{FF9F}')
                && !joined_all.contains('\u{FE0E}'),
            "raw non-normalizable glyph leaked: {joined_all}"
        );
        for l in &lines {
            let w: usize = l.spans.iter().map(|s| cjk::display_width(&s.text)).sum();
            assert!(w <= 40, "normalized table line exceeds width ({w}): {l:?}");
        }
        assert_eq!(
            fit_cell("\u{FF76}\u{FF9E}X", 10),
            format!("ガX{}", " ".repeat(7))
        );
        assert_eq!(
            fit_cell("\u{270C}\u{FE0F}\u{1F3FD}xxxx", 5),
            format!("✌\u{1F3FD}...")
        );
    }
}
