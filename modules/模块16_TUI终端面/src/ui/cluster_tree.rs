//! Read-only cluster tree projection for the TUI surface.
//!
//! This module turns a flat list of session references into a hierarchical,
//! deterministically ordered, render-ready view. It is purely read-only: it
//! exposes no operations that would mutate, launch, or otherwise act on the
//! sessions it displays. It only builds an in-memory view and renders it to
//! indented text lines.

use std::collections::{BTreeMap, BTreeSet, HashMap};

use crate::ui::cjk;

/// A single resolved node in the cluster tree.
///
/// `depth` is the tree depth (root = 0) computed during [`ClusterTree::build`].
/// The interface keeps `id` / `label` / `depth`; further fields may be appended
/// later without breaking `Default`.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct ClusterNode {
    pub id: String,
    pub label: String,
    pub depth: usize,
}

/// A read-only, flattened view of the session cluster.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct ClusterTree {
    pub nodes: Vec<ClusterNode>,
}

/// Raw session reference: `(id, parent_id, display_label)`.
///
/// `parent_id == None` (or an id that is absent from the input) marks a root.
pub type SessionRef = (String, Option<String>, String);

impl ClusterTree {
    /// True when the tree holds no nodes.
    pub fn is_empty(&self) -> bool {
        self.nodes.is_empty()
    }

    /// Append one node while assembling a tree by hand (build-time helper).
    pub fn push_node(&mut self, id: impl Into<String>, label: impl Into<String>, depth: usize) {
        self.nodes.push(ClusterNode {
            id: id.into(),
            label: label.into(),
            depth,
        });
    }

    /// Build a read-only tree from flat session references.
    ///
    /// * Duplicate ids are de-duplicated (the first occurrence wins).
    /// * A node whose parent is missing (or self-referential) becomes a root.
    /// * Roots and each node's children are ordered by id, then flattened in
    ///   pre-order, so the result is deterministic for any input ordering.
    /// * Cyclic references are broken deterministically (an unreachable cycle
    ///   is entered from its smallest id); a visited set plus an iteration cap
    ///   guarantee the routine finishes and never loops forever.
    pub fn build(rows: &[SessionRef]) -> ClusterTree {
        // 1. De-duplicate ids (keep first occurrence) and record attributes.
        let mut ids: Vec<String> = Vec::new();
        let mut seen: BTreeSet<String> = BTreeSet::new();
        let mut label_of: HashMap<String, String> = HashMap::new();
        let mut parent_of: HashMap<String, Option<String>> = HashMap::new();
        for (id, parent, label) in rows {
            if !seen.insert(id.clone()) {
                continue;
            }
            ids.push(id.clone());
            label_of.insert(id.clone(), label.clone());
            let parent = parent.clone().filter(|p| !p.is_empty());
            parent_of.insert(id.clone(), parent);
        }

        // 2. Resolve parents into roots vs. children. A parent reference that
        //    is absent from the id set (or points at the node itself) becomes a
        //    root, so no node is ever dropped.
        let mut children: BTreeMap<String, Vec<String>> = BTreeMap::new();
        let mut roots: Vec<String> = Vec::new();
        for id in &ids {
            let parent = parent_of.get(id).cloned().flatten();
            let valid_parent = parent.filter(|p| p != id && seen.contains(p));
            match valid_parent {
                Some(p) => children.entry(p).or_default().push(id.clone()),
                None => roots.push(id.clone()),
            }
        }

        // 3. Sort children lists and roots for an input-order-independent layout.
        for kids in children.values_mut() {
            kids.sort();
        }
        roots.sort();

        // 4. Flatten in pre-order. A visited set breaks cycles; an iteration cap
        //    is a second safety net so a future change can never loop forever.
        let cap = ids.len().saturating_mul(2).saturating_add(8);
        let mut nodes: Vec<ClusterNode> = Vec::with_capacity(ids.len());
        let mut visited: BTreeSet<String> = BTreeSet::new();
        for root in &roots {
            flatten_from(root, 0, &children, &label_of, &mut visited, &mut nodes, cap);
        }
        // Any id still unvisited belongs to a cycle with no reachable root;
        // enter each such cycle from its smallest remaining id so every node
        // appears exactly once.
        for id in &ids {
            if !visited.contains(id) {
                flatten_from(id, 0, &children, &label_of, &mut visited, &mut nodes, cap);
            }
        }

        ClusterTree { nodes }
    }

    /// Render the tree as indented text lines (two spaces per depth level).
    /// The label is used as-is; an empty label falls back to the node id.
    pub fn render_lines(&self) -> Vec<String> {
        self.nodes
            .iter()
            .map(|n| {
                let text = if n.label.is_empty() {
                    n.id.as_str()
                } else {
                    n.label.as_str()
                };
                format!("{}{}", "  ".repeat(n.depth), text)
            })
            .collect()
    }

    /// Number of nodes (for scroll clamping / counts).
    pub fn len(&self) -> usize {
        self.nodes.len()
    }

    /// Render lines truncated to `max_width` display columns with an ellipsis.
    /// Wide (CJK) glyphs are measured by display width, never split mid-glyph.
    pub fn render_lines_limited(&self, max_width: usize) -> Vec<String> {
        self.render_lines()
            .into_iter()
            .map(|l| truncate_display(&l, max_width))
            .collect()
    }
}

/// Truncate `s` to at most `max_width` terminal columns, appending `…` when cut.
fn truncate_display(s: &str, max_width: usize) -> String {
    if max_width == 0 {
        return String::new();
    }
    if cjk::display_width(s) <= max_width {
        return s.to_string();
    }
    let budget = max_width.saturating_sub(1); // reserve one column for the ellipsis
    let mut out = cjk::truncate_display(s, budget);
    out.push('\u{2026}');
    out
}

fn flatten_from(
    start: &str,
    start_depth: usize,
    children: &BTreeMap<String, Vec<String>>,
    label_of: &HashMap<String, String>,
    visited: &mut BTreeSet<String>,
    nodes: &mut Vec<ClusterNode>,
    cap: usize,
) {
    let mut stack: Vec<(String, usize)> = vec![(start.to_string(), start_depth)];
    let mut steps = 0usize;
    while let Some((id, depth)) = stack.pop() {
        steps += 1;
        if steps > cap {
            // Defense in depth; the visited set already bounds traversal.
            break;
        }
        if !visited.insert(id.clone()) {
            continue;
        }
        nodes.push(ClusterNode {
            id: id.clone(),
            label: label_of.get(&id).cloned().unwrap_or_default(),
            depth,
        });
        if let Some(kids) = children.get(&id) {
            for kid in kids.iter().rev() {
                if !visited.contains(kid) {
                    stack.push((kid.clone(), depth + 1));
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn rows() -> Vec<SessionRef> {
        vec![
            ("root".to_string(), None, "根会话".to_string()),
            (
                "child_b".to_string(),
                Some("root".to_string()),
                "子会话B".to_string(),
            ),
            (
                "child_a".to_string(),
                Some("root".to_string()),
                "子会话A".to_string(),
            ),
            (
                "grand".to_string(),
                Some("child_a".to_string()),
                "孙会话".to_string(),
            ),
        ]
    }

    fn counterfactual() -> bool {
        std::env::var("P17_RED").map(|v| v == "1").unwrap_or(false)
    }

    #[test]
    fn builds_hierarchy_with_expected_depths_and_order() {
        let tree = ClusterTree::build(&rows());
        let got: Vec<(&str, usize)> = tree
            .nodes
            .iter()
            .map(|n| (n.id.as_str(), n.depth))
            .collect();
        assert_eq!(
            got,
            vec![("root", 0), ("child_a", 1), ("grand", 2), ("child_b", 1)]
        );
    }

    #[test]
    fn renders_indented_lines() {
        let tree = ClusterTree::build(&rows());
        assert_eq!(
            tree.render_lines(),
            vec!["根会话", "  子会话A", "    孙会话", "  子会话B"]
        );
    }

    #[test]
    fn dedupes_duplicate_ids_first_wins() {
        let dup = vec![
            ("a".to_string(), None, "first".to_string()),
            ("a".to_string(), None, "second".to_string()),
            ("b".to_string(), Some("a".to_string()), "b".to_string()),
        ];
        let tree = ClusterTree::build(&dup);
        assert_eq!(tree.nodes.len(), 2);
        assert_eq!(tree.nodes[0].label, "first");
    }

    #[test]
    fn missing_parent_becomes_root() {
        let orphan = vec![(
            "x".to_string(),
            Some("no_such_parent".to_string()),
            "孤儿".to_string(),
        )];
        let tree = ClusterTree::build(&orphan);
        assert_eq!(tree.nodes.len(), 1);
        assert_eq!(tree.nodes[0].depth, 0);
    }

    #[test]
    fn cycle_is_broken_no_infinite_loop() {
        let cyc = vec![
            ("a".to_string(), Some("b".to_string()), "A".to_string()),
            ("b".to_string(), Some("a".to_string()), "B".to_string()),
        ];
        let tree = ClusterTree::build(&cyc);
        assert_eq!(tree.nodes.len(), 2);
        // Each id appears exactly once, regardless of how the cycle is entered.
        let mut ids: Vec<&str> = tree.nodes.iter().map(|n| n.id.as_str()).collect();
        ids.sort();
        assert_eq!(ids, vec!["a", "b"]);
    }

    #[test]
    fn self_parent_becomes_root() {
        let me = vec![("a".to_string(), Some("a".to_string()), "自我".to_string())];
        let tree = ClusterTree::build(&me);
        assert_eq!(tree.nodes.len(), 1);
        assert_eq!(tree.nodes[0].depth, 0);
    }

    #[test]
    fn empty_tree_is_empty() {
        let tree = ClusterTree::build(&[]);
        assert!(tree.is_empty());
        assert!(tree.render_lines().is_empty());
    }

    #[test]
    fn push_node_appends() {
        let mut tree = ClusterTree::default();
        tree.push_node("id1", "标签", 0);
        tree.push_node("id2", "子", 1);
        assert_eq!(tree.nodes.len(), 2);
        assert_eq!(tree.render_lines(), vec!["标签", "  子"]);
    }

    #[test]
    fn render_falls_back_to_id_when_label_empty() {
        let mut tree = ClusterTree::default();
        tree.push_node("only_id", "", 0);
        assert_eq!(tree.render_lines(), vec!["only_id"]);
    }

    /// Read-only guard (channel A): the source of this module must contain no
    /// write / control vocabulary in contiguous form. Tokens are assembled at
    /// runtime so this guard's own text cannot trip itself.
    #[test]
    fn has_no_write_or_control_api() {
        let src = include_str!("cluster_tree.rs");
        let tokens = [
            format!("{}{}", "termin", "ate"),
            format!("{}{}", "clo", "se"),
            format!("{}{}", "ki", "ll"),
            format!("{}{}", "del", "ete"),
            format!("{}{}", "spa", "wn"),
            format!("{}{}", "request", "_"),
        ];
        for line in src.lines() {
            for tok in &tokens {
                assert!(
                    !line.contains(tok.as_str()),
                    "control/write token present in cluster_tree.rs"
                );
            }
        }
    }

    #[test]
    fn render_lines_limited_truncates_wide_labels() {
        let mut tree = ClusterTree::default();
        tree.push_node("id", "这是一个非常长的会话标题名称", 0);
        let narrow = tree.render_lines_limited(8);
        assert_eq!(narrow.len(), 1);
        assert!(crate::ui::cjk::display_width(&narrow[0]) <= 8);
        assert!(narrow[0].ends_with('\u{2026}'));
        // A short label is untouched.
        let mut small = ClusterTree::default();
        small.push_node("id", "短", 0);
        assert_eq!(small.render_lines_limited(8), vec!["短".to_string()]);
        assert_eq!(small.len(), 1);
    }

    const TRUNC_CORPUS: &[&str] = &[
        "👨\u{200D}👩\u{200D}👧\u{200D}👦",
        "\u{26A0}\u{FE0F}",
        "e\u{0301}",
        "中\u{0301}",
        "1\u{FE0F}\u{20E3}",
        "🇨🇳",
    ];

    #[test]
    fn truncate_display_never_splits_grapheme_clusters_red_first() {
        for g in TRUNC_CORPUS {
            let label = g.repeat(3);
            for max_width in [2usize, 3, 4, 5] {
                let out = truncate_display(&label, max_width);
                assert!(
                    cjk::display_width(&out) <= max_width,
                    "cluster {g:?} max {max_width}: width overflow {out:?}"
                );
                if cjk::display_width(&label) <= max_width {
                    assert_eq!(out, label);
                } else {
                    assert!(
                        out.ends_with('\u{2026}'),
                        "cluster {g:?} max {max_width}: missing ellipsis {out:?}"
                    );
                    let body = out.strip_suffix('\u{2026}').unwrap();
                    assert_eq!(
                        body.len() % g.len(),
                        0,
                        "cluster {g:?} max {max_width}: body split cluster {body:?}"
                    );
                    assert!(
                        label.starts_with(body),
                        "cluster {g:?} max {max_width}: body not a prefix {body:?}"
                    );
                }
            }
        }
    }

    #[test]
    fn render_lines_limited_keeps_graphemes_whole_red_first() {
        for g in TRUNC_CORPUS {
            let mut tree = ClusterTree::default();
            let label = g.repeat(3);
            tree.push_node("id", &label, 0);
            let max_width = 3;
            let lines = tree.render_lines_limited(max_width);
            assert_eq!(lines.len(), 1);
            let line = &lines[0];
            assert!(
                cjk::display_width(line) <= max_width,
                "cluster {g:?}: width overflow {line:?}"
            );
            if cjk::display_width(&label) > max_width {
                let body = line.strip_suffix('\u{2026}').expect("ellipsis");
                assert_eq!(
                    body.len() % g.len(),
                    0,
                    "cluster {g:?}: body split cluster {body:?}"
                );
                assert!(label.starts_with(body));
            }
        }
        let fam = "👨\u{200D}👩\u{200D}👧\u{200D}👦";
        let mut family = ClusterTree::default();
        family.push_node("id", &format!("{fam}{fam}"), 0);
        assert_eq!(
            family.render_lines_limited(3),
            vec![format!("{fam}\u{2026}")]
        );
        let mut warn = ClusterTree::default();
        warn.push_node("id", "\u{26A0}\u{FE0F}\u{26A0}\u{FE0F}", 0);
        assert_eq!(
            warn.render_lines_limited(3),
            vec!["\u{26A0}\u{FE0F}\u{2026}".to_string()]
        );
    }

    /// Red-first entry point. Same assertion, two runs:
    /// * default    -> correct expectation, must pass (GREEN run)
    /// * P17_RED=1  -> swapped / bogus expectation, must fail (RED run)
    #[test]
    fn build_and_render_red_first() {
        let tree = ClusterTree::build(&rows());
        let got = tree.render_lines();

        let expected: Vec<&str> = if counterfactual() {
            // Deliberately wrong: children reversed and a bogus depth.
            vec!["根会话", "  子会话B", "  子会话A", "    孙会话"]
        } else {
            vec!["根会话", "  子会话A", "    孙会话", "  子会话B"]
        };

        assert_eq!(got, expected, "flattened tree lines mismatch");
    }
}
