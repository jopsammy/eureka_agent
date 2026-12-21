//! Bounded breadth-first workspace walk.
//!
//! Breadth-first order is deliberate: it lets the builder publish a "shallow"
//! snapshot after the first few depth levels so a large repository is usable on
//! the first screen while the rest of the tree is still being indexed.

use std::collections::VecDeque;
use std::path::{Path, PathBuf};

use super::{DEFAULT_MAX_DEPTH, DEFAULT_MAX_ENTRIES, DEFAULT_SHALLOW_DEPTH};

/// Directory names that are always skipped, regardless of any VCS ignore files.
///
/// These are the project-mandated hard skips. They keep a repository with a
/// missing/partial ignore configuration from exploding the index.
pub const SKIP_DIRS: &[&str] = &[".git", "target", "node_modules", ".trae", ".eureka"];

/// Extensions treated as binary (never offered as `@` file references).
const BINARY_EXTS: &[&str] = &[
    // images
    "png", "jpg", "jpeg", "gif", "bmp", "ico", "icns", "webp", "tif", "tiff", "psd",
    // archives
    "zip", "gz", "tgz", "tar", "bz2", "xz", "7z", "rar", "zst",
    // native / compiled
    "exe", "dll", "so", "dylib", "bin", "obj", "o", "a", "lib", "pdb", "sys", "class", "jar",
    "war", "pyc", "pyo", "wasm",
    // ml / data blobs
    "onnx", "pt", "pth", "safetensors", "parquet", "db", "sqlite", "sqlite3",
    // media
    "mp3", "mp4", "mov", "avi", "mkv", "wav", "flac", "ogg", "webm",
    // fonts
    "ttf", "otf", "woff", "woff2", "eot",
    // docs
    "pdf",
];

pub fn should_skip_dir(name: &str) -> bool {
    SKIP_DIRS.iter().any(|s| *s == name)
}

pub fn is_binary_ext(name: &str) -> bool {
    match name.rsplit_once('.') {
        Some((_, ext)) => {
            let lower = ext.to_ascii_lowercase();
            BINARY_EXTS.iter().any(|b| *b == lower)
        }
        None => false,
    }
}

#[derive(Debug, Clone)]
pub struct ScanConfig {
    pub root: PathBuf,
    pub max_entries: usize,
    pub max_depth: usize,
    pub shallow_depth: usize,
}

impl ScanConfig {
    pub fn new(root: PathBuf) -> Self {
        ScanConfig {
            root,
            max_entries: DEFAULT_MAX_ENTRIES,
            max_depth: DEFAULT_MAX_DEPTH,
            shallow_depth: DEFAULT_SHALLOW_DEPTH,
        }
    }
}

/// One scanned path (before snapshot normalisation).
#[derive(Debug, Clone)]
pub(crate) struct RawEntry {
    /// Workspace-relative path using `/` separators.
    pub path: String,
    pub is_dir: bool,
    pub depth: u16,
}

/// Walk `cfg.root` breadth-first, collecting up to `cfg.max_entries` entries.
///
/// `on_shallow` is invoked exactly once, when the walk crosses out of the
/// shallow depth band, with the entries gathered so far (for a fast first
/// screen). Returns the full entry list and whether the cap truncated it.
pub(crate) fn walk<F: FnMut(&[RawEntry])>(
    cfg: &ScanConfig,
    mut on_shallow: F,
) -> (Vec<RawEntry>, bool) {
    let root = cfg.root.clone();
    let mut entries: Vec<RawEntry> = Vec::new();
    let mut queue: VecDeque<(PathBuf, usize)> = VecDeque::new();
    queue.push_back((root.clone(), 0));
    let mut truncated = false;
    let mut published_shallow = false;

    'outer: while let Some((dir, depth)) = queue.pop_front() {
        if depth > cfg.max_depth {
            continue;
        }
        if !published_shallow && depth > cfg.shallow_depth {
            published_shallow = true;
            on_shallow(&entries);
        }
        let rd = match std::fs::read_dir(&dir) {
            Ok(rd) => rd,
            Err(_) => continue,
        };
        for ent in rd.flatten() {
            if entries.len() >= cfg.max_entries {
                truncated = true;
                break 'outer;
            }
            let ft = match ent.file_type() {
                Ok(t) => t,
                Err(_) => continue,
            };
            // Never follow symlinks: prevents cycles and escaping the workspace.
            if ft.is_symlink() {
                continue;
            }
            let name_os = ent.file_name();
            let name = name_os.to_string_lossy();
            let path = ent.path();
            if ft.is_dir() {
                if should_skip_dir(&name) {
                    continue;
                }
                entries.push(RawEntry {
                    path: rel_path(&root, &path),
                    is_dir: true,
                    depth: (depth + 1) as u16,
                });
                queue.push_back((path, depth + 1));
            } else if ft.is_file() {
                if is_binary_ext(&name) {
                    continue;
                }
                entries.push(RawEntry {
                    path: rel_path(&root, &path),
                    is_dir: false,
                    depth: (depth + 1) as u16,
                });
            }
        }
    }

    if !published_shallow {
        on_shallow(&entries);
    }
    (entries, truncated)
}

/// Workspace-relative path with `/` separators.
fn rel_path(root: &Path, p: &Path) -> String {
    let rel = p.strip_prefix(root).unwrap_or(p);
    let mut s = String::with_capacity(rel.as_os_str().len());
    for comp in rel.components() {
        if let std::path::Component::Normal(os) = comp {
            if !s.is_empty() {
                s.push('/');
            }
            s.push_str(&os.to_string_lossy());
        }
    }
    s
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn skip_dirs_are_exact_names() {
        assert!(should_skip_dir(".git"));
        assert!(should_skip_dir("target"));
        assert!(should_skip_dir("node_modules"));
        assert!(should_skip_dir(".trae"));
        assert!(should_skip_dir(".eureka"));
        assert!(!should_skip_dir(".traecopy"));
        assert!(!should_skip_dir("src"));
    }

    #[test]
    fn binary_extension_detection() {
        assert!(is_binary_ext("logo.PNG"));
        assert!(is_binary_ext("app.exe"));
        assert!(is_binary_ext("archive.tar.gz"));
        assert!(!is_binary_ext("main.rs"));
        assert!(!is_binary_ext("README"));
        assert!(!is_binary_ext(".gitignore"));
    }

    #[test]
    fn scan_skips_and_ignores_binary_red_first() {
        // Build a small tree on disk.
        let dir = unique_temp_dir("fc_scan");
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(dir.join("src")).unwrap();
        std::fs::create_dir_all(dir.join(".git")).unwrap();
        std::fs::create_dir_all(dir.join("target")).unwrap();
        std::fs::create_dir_all(dir.join("node_modules")).unwrap();
        std::fs::create_dir_all(dir.join(".trae")).unwrap();
        std::fs::create_dir_all(dir.join(".eureka")).unwrap();
        std::fs::write(dir.join("src/keep.rs"), "").unwrap();
        std::fs::write(dir.join(".git/config"), "").unwrap();
        std::fs::write(dir.join("target/out.rs"), "").unwrap();
        std::fs::write(dir.join("node_modules/m.js"), "").unwrap();
        std::fs::write(dir.join(".trae/x"), "").unwrap();
        std::fs::write(dir.join(".eureka/y"), "").unwrap();
        std::fs::write(dir.join("logo.png"), "").unwrap();

        let snap = super::super::FileIndex::build_snapshot(&dir, 10_000, 16);
        let mut paths: Vec<&str> = snap.entries.iter().map(|e| e.path.as_str()).collect();
        paths.sort_unstable();
        let _ = std::fs::remove_dir_all(&dir);

        let leaked: Vec<&str> = paths
            .iter()
            .copied()
            .filter(|p| {
                p.starts_with(".git/")
                    || p.starts_with("target/")
                    || p.starts_with("node_modules/")
                    || p.starts_with(".trae/")
                    || p.starts_with(".eureka/")
                    || p.ends_with("logo.png")
            })
            .collect();

        if std::env::var("F42_FC_IGNORE_RED").is_ok() {
            assert!(!leaked.is_empty(), "RED: skipped paths must leak (counterfactual)");
        } else {
            assert!(leaked.is_empty(), "skipped paths leaked: {leaked:?}");
            assert!(paths.contains(&"src/keep.rs"));
        }
    }

    #[test]
    fn entry_cap_truncates_red_first() {
        let dir = unique_temp_dir("fc_cap");
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        for i in 0..10 {
            std::fs::write(dir.join(format!("f{i}.rs")), "").unwrap();
        }
        let snap = super::super::FileIndex::build_snapshot(&dir, 4, 16);
        let n = snap.entries.len();
        let _ = std::fs::remove_dir_all(&dir);
        if std::env::var("F42_FC_CAP_RED").is_ok() {
            assert_eq!(n, 10, "RED: cap must not apply (counterfactual)");
        } else {
            assert_eq!(n, 4, "cap must truncate at 4");
            assert!(snap.truncated, "truncation must be flagged");
        }
    }

    fn unique_temp_dir(tag: &str) -> std::path::PathBuf {
        let nanos = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_nanos())
            .unwrap_or(0);
        std::env::temp_dir().join(format!("eureka_{tag}_{}_{nanos}", std::process::id()))
    }
}
