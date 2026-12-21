//! Snapshot storage, background builder, and the query entry point.
//!
//! The index is built on a background thread. `query` only ever reads the
//! in-memory snapshot — it never touches the filesystem — so keystroke latency
//! is bounded by scoring, not I/O.

use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, RwLock};

use super::scan::{walk, RawEntry, ScanConfig};
use super::score::score_path;
use super::{DEFAULT_SHALLOW_DEPTH, MAX_LIMIT};

/// A single completion candidate (path is workspace-relative, `/`-separated).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Candidate {
    pub path: String,
    pub is_dir: bool,
    pub score: i64,
}

#[derive(Debug, Clone)]
pub(crate) struct Entry {
    pub path: String,
    /// Pre-lowercased once at build time (queries never re-lowercase paths).
    pub lower: String,
    pub is_dir: bool,
    pub depth: u16,
    /// Byte offset where the basename begins inside `lower`.
    pub basename_start: u32,
}

#[derive(Debug, Clone, Default)]
pub struct Snapshot {
    pub(crate) entries: Vec<Entry>,
    pub truncated: bool,
}

impl Snapshot {
    pub(crate) fn from_raw(raw: &[RawEntry]) -> Self {
        let entries = raw
            .iter()
            .map(|e| {
                let lower = e.path.to_lowercase();
                let basename_start =
                    lower.rfind('/').map(|p| p + 1).unwrap_or(0) as u32;
                Entry {
                    path: e.path.clone(),
                    lower,
                    is_dir: e.is_dir,
                    depth: e.depth,
                    basename_start,
                }
            })
            .collect();
        Snapshot {
            entries,
            truncated: false,
        }
    }

    pub fn len(&self) -> usize {
        self.entries.len()
    }

    pub fn is_empty(&self) -> bool {
        self.entries.is_empty()
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum IndexState {
    NotStarted,
    Building { seen: usize },
    Ready { files: usize, truncated: bool },
    Failed(String),
}

#[derive(Debug, Clone)]
pub enum IndexEvent {
    /// A partial (shallow) snapshot was published for first-screen use.
    Shallow { seen: usize },
    Ready { files: usize, truncated: bool },
    Failed(String),
}

struct Shared {
    snapshot: RwLock<Arc<Snapshot>>,
    state: RwLock<IndexState>,
    events: Mutex<Vec<IndexEvent>>,
}

/// Handle to a (possibly still-building) workspace file index.
pub struct FileIndex {
    shared: Arc<Shared>,
}

impl FileIndex {
    fn empty() -> Self {
        FileIndex {
            shared: Arc::new(Shared {
                snapshot: RwLock::new(Arc::new(Snapshot::default())),
                state: RwLock::new(IndexState::NotStarted),
                events: Mutex::new(Vec::new()),
            }),
        }
    }

    /// Build a `FileIndex` from an explicit entry list (tests / GUI injection).
    pub fn from_entries<I: IntoIterator<Item = (String, bool)>>(items: I) -> Self {
        let raw: Vec<RawEntry> = items
            .into_iter()
            .map(|(path, is_dir)| {
                let depth = path.bytes().filter(|b| *b == b'/').count() as u16;
                RawEntry {
                    path,
                    is_dir,
                    depth,
                }
            })
            .collect();
        let snap = Snapshot::from_raw(&raw);
        let idx = Self::empty();
        let files = snap.entries.len();
        *idx.shared.snapshot.write().unwrap() = Arc::new(snap);
        *idx.shared.state.write().unwrap() = IndexState::Ready {
            files,
            truncated: false,
        };
        idx
    }

    pub fn from_snapshot(snap: Snapshot) -> Self {
        let idx = Self::empty();
        let files = snap.entries.len();
        let truncated = snap.truncated;
        *idx.shared.snapshot.write().unwrap() = Arc::new(snap);
        *idx.shared.state.write().unwrap() = IndexState::Ready { files, truncated };
        idx
    }

    /// Synchronously walk `root` and return a snapshot (used by tests / GUI side).
    pub fn build_snapshot(root: &Path, max_entries: usize, max_depth: usize) -> Snapshot {
        let cfg = ScanConfig {
            root: root.to_path_buf(),
            max_entries,
            max_depth,
            shallow_depth: DEFAULT_SHALLOW_DEPTH,
        };
        let (raw, truncated) = walk(&cfg, |_| {});
        let mut snap = Snapshot::from_raw(&raw);
        snap.truncated = truncated;
        snap
    }

    /// Spawn a background build over `root` with default caps.
    pub fn spawn(root: PathBuf) -> Self {
        Self::spawn_with(ScanConfig::new(root))
    }

    /// Spawn a background build with an explicit configuration.
    pub fn spawn_with(cfg: ScanConfig) -> Self {
        let idx = Self::empty();
        *idx.shared.state.write().unwrap() = IndexState::Building { seen: 0 };
        let shared = idx.shared.clone();
        std::thread::spawn(move || {
            let root = cfg.root.canonicalize().unwrap_or_else(|_| cfg.root.clone());
            let scfg = ScanConfig { root, ..cfg };
            let shared_shallow = shared.clone();
            let (raw, truncated) = walk(&scfg, move |shallow| {
                let snap = Snapshot::from_raw(shallow);
                if snap.entries.is_empty() {
                    return;
                }
                let seen = snap.entries.len();
                *shared_shallow.snapshot.write().unwrap() = Arc::new(snap);
                *shared_shallow.state.write().unwrap() = IndexState::Building { seen };
                shared_shallow
                    .events
                    .lock()
                    .unwrap()
                    .push(IndexEvent::Shallow { seen });
            });

            let snap = Snapshot::from_raw(&raw);
            let files = snap.entries.len();
            *shared.snapshot.write().unwrap() = Arc::new(snap);
            *shared.state.write().unwrap() = IndexState::Ready { files, truncated };
            shared
                .events
                .lock()
                .unwrap()
                .push(IndexEvent::Ready { files, truncated });
        });
        idx
    }

    /// Fuzzy-match `prefix` against the current snapshot (never touches disk).
    ///
    /// Returns at most `limit` candidates, best first. Ranking is: score
    /// descending, then shallower depth, then lexicographic path (stable).
    pub fn query(&self, prefix: &str, limit: usize) -> Vec<Candidate> {
        let limit = limit.clamp(1, MAX_LIMIT);
        let snap = self.shared.snapshot.read().unwrap().clone();
        let q = prefix.trim().to_lowercase();

        // Incremental top-k: keep a small array of the best `limit` keys and
        // only touch it when a candidate beats the current worst. This is far
        // cheaper than a heap push for every match (the common "prefix matches
        // everything" case), keeping debug-build latency well under budget.
        let mut best: Vec<(i64, u16, usize)> = Vec::with_capacity(limit);
        let mut worst_pos = usize::MAX;
        for (idx, e) in snap.entries.iter().enumerate() {
            let Some(score) = score_path(&e.lower, e.basename_start as usize, &q) else {
                continue;
            };
            let key = (score, e.depth, idx);
            if best.len() < limit {
                best.push(key);
                if best.len() == limit {
                    worst_pos = worst_index(&best);
                }
                continue;
            }
            if is_better(key, best[worst_pos]) {
                best[worst_pos] = key;
                worst_pos = worst_index(&best);
            }
        }

        best.sort_by(|a, b| {
            b.0.cmp(&a.0)
                .then_with(|| a.1.cmp(&b.1))
                .then_with(|| a.2.cmp(&b.2))
        });
        best.into_iter()
            .map(|(score, _depth, idx)| {
                let e = &snap.entries[idx];
                Candidate {
                    path: e.path.clone(),
                    is_dir: e.is_dir,
                    score,
                }
            })
            .collect()
    }

    pub fn state(&self) -> IndexState {
        self.shared.state.read().unwrap().clone()
    }

    pub fn truncated(&self) -> bool {
        matches!(
            &*self.shared.state.read().unwrap(),
            IndexState::Ready {
                truncated: true,
                ..
            }
        )
    }

    /// Drain queued lifecycle events (folded by the TUI `tick`).
    pub fn poll_events(&self) -> Vec<IndexEvent> {
        let mut g = self.shared.events.lock().unwrap();
        std::mem::take(&mut *g)
    }
}

/// Ranking key: higher score, then shallower depth, then smaller index.
fn is_better(a: (i64, u16, usize), b: (i64, u16, usize)) -> bool {
    a.0 > b.0 || (a.0 == b.0 && (a.1 < b.1 || (a.1 == b.1 && a.2 < b.2)))
}

/// Index of the least-good element in the bounded top-k set.
fn worst_index(best: &[(i64, u16, usize)]) -> usize {
    let mut w = 0usize;
    for i in 1..best.len() {
        // If the current worst is *better* than `best[i]`, then `i` is worse.
        if is_better(best[w], best[i]) {
            w = i;
        }
    }
    w
}
