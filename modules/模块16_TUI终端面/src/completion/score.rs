//! fzf-style subsequence scoring.
//!
//! The scorer is allocation-free per entry and has an ASCII byte fast-path so a
//! query over a large snapshot stays under the keystroke budget even in debug
//! builds. Paths are pre-lowercased at index time; the query is lowercased once
//! per `query` call.

/// Score `lower_path` against `lower_query` (both already lowercased).
///
/// Returns `None` when `lower_query` is not a subsequence of `lower_path`.
/// Higher is better. Bonuses: component-start hits, basename hits, consecutive
/// runs; penalties: gaps and overall length.
pub(crate) fn score_path(
    lower_path: &str,
    basename_start: usize,
    lower_query: &str,
) -> Option<i64> {
    if lower_query.is_empty() {
        return Some(0);
    }
    if lower_query.is_ascii() {
        score_ascii(lower_path.as_bytes(), basename_start, lower_query.as_bytes())
    } else {
        score_unicode(lower_path, basename_start, lower_query)
    }
}

fn score_ascii(path: &[u8], bat: usize, q: &[u8]) -> Option<i64> {
    let qlen = q.len();
    let mut qi = 0usize;
    let mut score: i64 = 0;
    let mut last: Option<usize> = None;
    let mut run: i64 = 0;
    let mut best_run: i64 = 0;

    for i in 0..path.len() {
        if path[i] != q[qi] {
            continue;
        }
        if i == 0 || path[i - 1] == b'/' {
            score += 10;
        }
        if i >= bat {
            score += 4;
        }
        match last {
            None => {
                score += 6;
                run = 1;
            }
            Some(l) => {
                if l + 1 == i {
                    score += 8;
                    run += 1;
                } else {
                    score -= (((i - l - 1) as i64) / 4).min(6);
                    run = 1;
                }
            }
        }
        if run > best_run {
            best_run = run;
        }
        last = Some(i);
        qi += 1;
        if qi == qlen {
            break;
        }
    }

    if qi != qlen {
        return None;
    }
    if best_run as usize >= qlen {
        score += 30;
    }
    if bat <= path.len() && path[bat..].starts_with(q) {
        score += 20;
    }
    score -= (path.len() as i64) / 16;
    Some(score)
}

fn score_unicode(path: &str, bat: usize, q: &str) -> Option<i64> {
    let qlen = q.chars().count();
    let mut qchars = q.chars();
    let mut want = qchars.next()?;
    let bytes = path.as_bytes();
    let mut matched = 0usize;
    let mut score: i64 = 0;
    let mut last: Option<usize> = None;
    let mut run: i64 = 0;
    let mut best_run: i64 = 0;

    for (i, ch) in path.char_indices() {
        if ch != want {
            continue;
        }
        if i == 0 || bytes.get(i - 1) == Some(&b'/') {
            score += 10;
        }
        if i >= bat {
            score += 4;
        }
        match last {
            None => {
                score += 6;
                run = 1;
            }
            Some(l) => {
                if l + ch.len_utf8() == i {
                    score += 8;
                    run += 1;
                } else {
                    score -= (((i - l) as i64) / 4).min(6);
                    run = 1;
                }
            }
        }
        if run > best_run {
            best_run = run;
        }
        last = Some(i);
        matched += 1;
        match qchars.next() {
            Some(next) => want = next,
            None => break,
        }
    }

    if matched != qlen {
        return None;
    }
    if best_run as usize >= qlen {
        score += 30;
    }
    if bat <= path.len() && path[bat..].starts_with(q) {
        score += 20;
    }
    score -= (path.len() as i64) / 16;
    Some(score)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn subsequence_required() {
        assert!(score_path("src/main.rs", 4, "main").is_some());
        assert!(score_path("readme.md", 0, "main").is_none());
    }

    #[test]
    fn basename_and_consecutive_rank_higher() {
        let a = score_path("src/main.rs", 4, "main").unwrap();
        let b = score_path("src/domain.rs", 4, "main").unwrap();
        assert!(a > b, "contiguous basename match must outrank scattered: {a} vs {b}");
    }

    #[test]
    fn cjk_query_is_a_subsequence() {
        assert!(score_path("文档/说明.md", "文档/".len(), "说明").is_some());
    }
}
