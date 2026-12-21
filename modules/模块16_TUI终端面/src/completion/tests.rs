//! `@` completion tests (red-first: each test asserts the counterfactual when
//! its `F42_FC_*_RED` env var is set, and the real expectation otherwise).

use std::path::PathBuf;
use std::time::{Duration, Instant};

use super::*;

fn idx(items: &[(&str, bool)]) -> FileIndex {
    FileIndex::from_entries(items.iter().map(|(p, d)| (p.to_string(), *d)))
}

#[test]
fn portsel_matching_sort_red_first() {
    let index = idx(&[
        ("src/domain.rs", false),
        ("src/main.rs", false),
        ("README.md", false),
        ("docs/maintenance.md", false),
    ]);
    let got = index.query("main", DEFAULT_LIMIT);
    let first = got.first().map(|c| c.path.as_str());
    if std::env::var("F42_FC_SORT_RED").is_ok() {
        assert_ne!(first, Some("src/main.rs"), "RED: ranking must be wrong (counterfactual)");
    } else {
        assert_eq!(first, Some("src/main.rs"), "basename match must rank first");
        assert!(got.iter().all(|c| c.path != "README.md"), "non-match must be excluded");
    }
}

#[test]
fn portsel_cjk_path_red_first() {
    let index = idx(&[("文档/说明.md", false), ("src/lib.rs", false)]);
    let got = index.query("说明", DEFAULT_LIMIT);
    let first = got.first().map(|c| c.path.as_str());
    if std::env::var("F42_FC_CJK_RED").is_ok() {
        assert_ne!(first, Some("文档/说明.md"), "RED: CJK path must not match (counterfactual)");
    } else {
        assert_eq!(first, Some("文档/说明.md"), "CJK path must match by substring");
        // The token form preserves CJK verbatim.
        assert_eq!(format_at_insertion("文档/说明.md"), "@文档/说明.md ");
    }
}

#[test]
fn portsel_insertion_escaping_red_first() {
    let plain = format_at_insertion("src/main.rs");
    let spaced = format_at_insertion("dir/my file.rs");
    let quoted = format_at_insertion("we ird\".rs");
    if std::env::var("F42_FC_ESCAPE_RED").is_ok() {
        assert_eq!(spaced, "@dir/my file.rs ", "RED: unescaped space must leak (counterfactual)");
    } else {
        assert_eq!(plain, "@src/main.rs ");
        assert_eq!(spaced, "@\"dir/my file.rs\" ");
        assert!(quoted.contains("\\\""), "embedded quote must be escaped: {quoted}");
        assert!(quoted.ends_with("\" "), "quoted token must close and pad: {quoted}");
    }
}

#[test]
fn portsel_toggle_off() {
    assert!(at_complete_enabled(None));
    assert!(at_complete_enabled(Some("1")));
    assert!(at_complete_enabled(Some("true")));
    assert!(!at_complete_enabled(Some("0")));
    if std::env::var("F42_FC_TOGGLE_RED").is_ok() {
        assert!(!at_complete_enabled(None), "RED: default must be off (counterfactual)");
    } else {
        assert!(at_complete_enabled(None), "default must be on");
    }
}

#[test]
fn portsel_query_budget_large_index_red_first() {
    // 50k-entry in-memory snapshot; queries must stay within the keystroke budget.
    let mut items: Vec<(String, bool)> = Vec::with_capacity(50_000);
    for i in 0..50_000usize {
        let dir = i % 200;
        items.push((format!("dir{dir:03}/file_{i}.rs"), false));
    }
    let index = FileIndex::from_entries(items);
    let queries = ["file_", "dir123/f", "file_4999", "dir000/file_200", "file_25000"];

    let mut samples: Vec<Duration> = Vec::new();
    let deadline = Instant::now() + Duration::from_secs(30);
    for _ in 0..4 {
        for q in queries.iter() {
            assert!(Instant::now() < deadline, "budget probe exceeded its own deadline");
            let t0 = Instant::now();
            let _ = index.query(q, DEFAULT_LIMIT);
            samples.push(t0.elapsed());
        }
    }
    samples.sort_unstable();
    let median = samples[samples.len() / 2];
    let p95 = samples[samples.len() * 95 / 100];
    eprintln!("[fc_budget] 50k debug: median={median:?} p95={p95:?}");

    if std::env::var("F42_FC_BUDGET_RED").is_ok() {
        assert!(median > Duration::from_secs(5), "RED: query must be slow (counterfactual), got {median:?}");
    } else {
        assert!(
            median <= Duration::from_millis(30),
            "median query must stay ≤30ms, got {median:?} (p95 {p95:?})"
        );
    }
}

#[test]
fn portsel_empty_query_prefers_shallow() {
    let index = idx(&[
        ("a/b/c/deep.rs", false),
        ("top.rs", false),
        ("lib/mod.rs", false),
    ]);
    let got = index.query("", 10);
    let first_depth = got
        .first()
        .map(|c| c.path.bytes().filter(|b| *b == b'/').count());
    assert_eq!(first_depth, Some(0), "empty query must prefer shallow paths");
    assert!(got.iter().any(|c| c.path == "top.rs"));
}

/// Performance evidence (ignored by default; run with `--ignored --nocapture`).
/// Builds real 5k and 50k-file temporary trees, measures index build time and
/// query latency. Carries an in-test code-level deadline (≤110s) and cleans up.
#[test]
#[ignore]
fn fc_perf_evidence_5k_50k() {
    let deadline = Instant::now() + Duration::from_secs(110);
    for (label, dirs, per_dir) in [("5k", 50usize, 100usize), ("50k", 100usize, 500usize)] {
        let root = unique_temp_dir(&format!("fc_perf_{label}"));
        let _ = std::fs::remove_dir_all(&root);
        std::fs::create_dir_all(&root).unwrap();

        for d in 0..dirs {
            assert!(Instant::now() < deadline, "perf evidence: file creation deadline exceeded");
            let sub = root.join(format!("d{d:03}"));
            std::fs::create_dir_all(&sub).unwrap();
            for f in 0..per_dir {
                std::fs::write(sub.join(format!("file_{d}_{f}.rs")), "").unwrap();
            }
        }
        let total = dirs * per_dir;

        let t0 = Instant::now();
        let snap = FileIndex::build_snapshot(&root, 1_000_000, 16);
        let build_ms = t0.elapsed().as_secs_f64() * 1000.0;
        let file_count = snap.entries.iter().filter(|e| !e.is_dir).count();
        assert_eq!(file_count, total, "expected {total} files, got {file_count}");

        let index = FileIndex::from_snapshot(snap);
        let queries = ["file_", "d050/file_1", "file_999", "d000/f"];
        let mut samples: Vec<Duration> = Vec::new();
        for _ in 0..20 {
            for q in queries.iter() {
                assert!(Instant::now() < deadline, "perf evidence: query deadline exceeded");
                let t = Instant::now();
                let _ = index.query(q, DEFAULT_LIMIT);
                samples.push(t.elapsed());
            }
        }
        samples.sort_unstable();
        let p50 = samples[samples.len() / 2];
        let p95 = samples[samples.len() * 95 / 100];

        eprintln!(
            "[fc_perf] {label}: files={total} build={build_ms:.1}ms query_p50={:.2}ms query_p95={:.2}ms",
            p50.as_secs_f64() * 1000.0,
            p95.as_secs_f64() * 1000.0
        );

        let _ = std::fs::remove_dir_all(&root);
    }
}

fn unique_temp_dir(tag: &str) -> PathBuf {
    let nanos = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_nanos())
        .unwrap_or(0);
    std::env::temp_dir().join(format!("eureka_{tag}_{}_{nanos}", std::process::id()))
}
