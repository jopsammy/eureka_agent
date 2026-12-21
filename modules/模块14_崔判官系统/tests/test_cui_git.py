"""Tests for the optional ``cui.adapters.git`` read-only export adapter.

Run from ``modules/模块14_崔判官系统``::

    python -m unittest tests.test_cui_git -v
    python -m unittest discover -s tests -p "test_cui_git.py" -v
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui.adapters.git import (  # noqa: E402
    DEFAULT_HARD_EXCLUDES,
    PLUMBING_VERBS,
    Deadline,
    ExportOptions,
    GitExportScope,
    GitPlumbing,
    create_git_adapter,
)
from cui.adapters.memory.cas import MemoryCas  # noqa: E402
from cui.errors import CuiError  # noqa: E402
from cui.root.tree import RootTree  # noqa: E402

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def _git_binary():
    return shutil.which("git")


def _git_usable(path):
    if not path:
        return False
    try:
        result = subprocess.run(
            [path, "--version"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=15,
            creationflags=_NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0


GIT = _git_binary()
GIT_AVAILABLE = _git_usable(GIT)


def _put(cas, data):
    ref = cas.put(data)
    return {"content_oid": ref.content_oid, "object_oid": ref.oid, "size": len(data)}


def _build_fixture():
    cas = MemoryCas()
    tree = RootTree(cas)
    entries = {
        "src/a.txt": {"kind": "file", "mode": 0o644, **_put(cas, b"alpha\n")},
        "src/b.sh": {"kind": "file", "mode": 0o755, **_put(cas, b"#!/bin/sh\n")},
        "docs/c.md": {"kind": "file", "mode": 0o644, **_put(cas, b"# c\n")},
        "src/secret.pem": {"kind": "file", "mode": 0o644, **_put(cas, b"secret")},
        "link": {"kind": "symlink", "mode": 0o777, "target": "src/a.txt"},
    }
    root = tree.build(entries)
    return cas, tree, root


class TestGitScopeModels(unittest.TestCase):
    def test_scope_paths_normalize_and_hash_is_stable(self):
        scope = GitExportScope(paths=("src/", "./docs", "docs/a.md"))
        self.assertEqual(scope.normalized_paths(), ("docs", "docs/a.md", "src"))
        first = scope.scope_hash()
        second = GitExportScope(paths=("src", "docs", "docs/a.md")).scope_hash()
        self.assertEqual(first, second)
        self.assertEqual(len(first), 64)

    def test_protected_and_hard_excluded_paths_are_404(self):
        for path in ("public/x", ".eureka/rules/x.md", ".git/config", "src/secret.pem", "src/.env"):
            with self.subTest(path=path):
                with self.assertRaises(CuiError) as caught:
                    GitExportScope(paths=(path,)).normalized_paths()
                self.assertEqual(caught.exception.code, "CUI-E-404")

    def test_scope_breach_is_403(self):
        for path in ("../escape", "/absolute", "C:/x", "//server/share", "src/../x"):
            with self.subTest(path=path):
                with self.assertRaises(CuiError) as caught:
                    GitExportScope(paths=(path,)).normalized_paths()
                self.assertEqual(caught.exception.code, "CUI-E-403")

    def test_options_enforce_contract_bounds(self):
        for deadline in (0, 300_001):
            with self.subTest(deadline=deadline):
                with self.assertRaises(CuiError) as caught:
                    ExportOptions(deadline_ms=deadline)
                self.assertEqual(caught.exception.code, "CUI-E-100")
        with self.assertRaises(CuiError) as caught:
            GitExportScope(paths=("src",), mode="glob")
        self.assertEqual(caught.exception.code, "CUI-E-100")

    def test_default_hard_excludes_are_mandatory(self):
        scope = GitExportScope(paths=("src",), exclude_hard=())
        self.assertIn("public/**", scope.effective_excludes)
        self.assertIn("**/.env*", scope.effective_excludes)
        self.assertEqual(set(DEFAULT_HARD_EXCLUDES) - set(scope.effective_excludes), set())


class TestGitStaticHardening(unittest.TestCase):
    def test_plumbing_allowlist_has_no_forbidden_verbs(self):
        self.assertEqual(
            set(PLUMBING_VERBS),
            {"hash-object", "mktree", "update-index", "write-tree", "cat-file", "ls-tree", "fsck"},
        )
        for verb in ("add", "commit", "checkout", "restore", "reset", "clean", "prune", "push"):
            self.assertNotIn(verb, PLUMBING_VERBS)

    def test_plumbing_source_does_not_shell_out_or_use_forbidden_commands(self):
        path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "cui",
            "adapters",
            "git",
            "plumbing.py",
        )
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
        self.assertNotIn("shell=True", source)
        for bad in (
            '"add -A"',
            '"-A"',
            '"commit"',
            '"checkout"',
            '"restore"',
            '"reset"',
            '"clean"',
            '"prune"',
            '"push"',
            '"fetch"',
            '"clone"',
        ):
            with self.subTest(bad=bad):
                self.assertNotIn(bad, source)


class TestGitUnavailable(unittest.TestCase):
    def test_missing_binary_reports_absent_and_export_506(self):
        with tempfile.TemporaryDirectory(prefix="cui_git_missing_") as tmp:
            cas, tree, root = _build_fixture()
            adapter = create_git_adapter(
                cas=cas,
                tree=tree,
                data_dir=tmp,
                git_binary=os.path.join(tmp, "definitely-no-such-git"),
            )
            caps = adapter.capabilities()
            self.assertEqual(caps.git_binary, "absent")
            self.assertIsNone(caps.git_version)
            self.assertEqual(caps.object_formats, ())
            with self.assertRaises(CuiError) as caught:
                adapter.export(root.root_hash, GitExportScope(paths=("src",)), "sha1")
            self.assertEqual(caught.exception.code, "CUI-E-506")

    def test_git_tree_oid_is_not_accepted_as_root(self):
        with tempfile.TemporaryDirectory(prefix="cui_git_root_") as tmp:
            cas, tree, _root = _build_fixture()
            adapter = create_git_adapter(cas=cas, tree=tree, data_dir=tmp, git_binary="git")
            with self.assertRaises(CuiError) as caught:
                adapter.export("a" * 40, GitExportScope(paths=("src",)), "sha1")
            self.assertEqual(caught.exception.code, "CUI-E-915")

    def test_invalid_root_length_is_109(self):
        with tempfile.TemporaryDirectory(prefix="cui_git_root_") as tmp:
            cas, tree, _root = _build_fixture()
            adapter = create_git_adapter(cas=cas, tree=tree, data_dir=tmp, git_binary="git")
            with self.assertRaises(CuiError) as caught:
                adapter.export("abc", GitExportScope(paths=("src",)), "sha1")
            self.assertEqual(caught.exception.code, "CUI-E-109")


@unittest.skipUnless(GIT_AVAILABLE, "git binary is not available on this host")
class TestGitExport(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="cui_git_export_")
        self.tmp = self._tmp.name
        self.cas, self.tree, self.root = _build_fixture()
        self.adapter = create_git_adapter(
            cas=self.cas,
            tree=self.tree,
            data_dir=self.tmp,
            git_binary=GIT,
        )

    def tearDown(self):
        self._tmp.cleanup()

    def _scope(self):
        return GitExportScope(paths=("src", "docs", "link"))

    def test_export_produces_tree_fsck_and_expected_entries(self):
        result = self.adapter.export(self.root.root_hash, self._scope(), "sha1")
        self.assertRegex(result.git_tree_oid, r"^[0-9a-f]{40}$")
        self.assertFalse(result.authoritative)
        self.assertEqual(result.export_schema_version, "cui.adapters.git/1.0.0")
        self.assertEqual(result.coverage, "partial")
        self.assertTrue(any(item.reason == "unsupported" for item in result.loss_matrix))

        report = self.adapter.verify_export(result.export_ref)
        self.assertTrue(report.ok)
        self.assertEqual(report.fsck_exit, 0)
        self.assertTrue(report.readonly)
        self.assertEqual(report.checked_tree_oid, result.git_tree_oid)

        export_dir = os.path.join(self.tmp, "exports", result.export_ref)
        plumbing = GitPlumbing(
            git_binary=GIT,
            repo_dir=os.path.join(export_dir, "repo.git"),
            work_tree=os.path.join(export_dir, "work"),
            index_file=os.path.join(export_dir, "index"),
            hooks_dir=os.path.join(export_dir, "hooks_empty"),
            global_config=os.path.join(export_dir, "empty.gitconfig"),
            deadline=Deadline(60_000),
            object_format="sha1",
        )
        listing = {item["path"]: item for item in plumbing.ls_tree(result.git_tree_oid)}
        self.assertNotIn("src/secret.pem", listing)
        self.assertEqual(listing["src/b.sh"]["mode"], "100755")
        self.assertEqual(listing["link"]["mode"], "120000")
        self.assertEqual(plumbing.cat_file_blob(listing["src/a.txt"]["oid"]), b"alpha\n")

    def test_same_input_same_output(self):
        first = self.adapter.export(self.root.root_hash, self._scope(), "sha1")
        second = self.adapter.export(self.root.root_hash, self._scope(), "sha1")
        self.assertEqual(first.git_tree_oid, second.git_tree_oid)
        self.assertEqual(first.export_ref, second.export_ref)
        self.assertEqual(first.export_index_key, second.export_index_key)

    def test_root_to_git_is_deprecated_non_authoritative_alias(self):
        base = self.adapter.export(self.root.root_hash, self._scope(), "sha1")
        result = self.adapter.root_to_git(self.root.root_hash, self._scope(), "sha1")
        self.assertFalse(result.authoritative)
        self.assertEqual(result.git_tree_oid, base.git_tree_oid)
        self.assertTrue(any("deprecated" in warning for warning in result.warnings))

    def test_export_rejects_protected_scope_404(self):
        with self.assertRaises(CuiError) as caught:
            self.adapter.export(self.root.root_hash, GitExportScope(paths=("public/x",)), "sha1")
        self.assertEqual(caught.exception.code, "CUI-E-404")

    def test_export_rejects_scope_traversal_403(self):
        with self.assertRaises(CuiError) as caught:
            self.adapter.export(self.root.root_hash, GitExportScope(paths=("../escape",)), "sha1")
        self.assertEqual(caught.exception.code, "CUI-E-403")

    def test_root_resolver_supports_a_fresh_tree_instance(self):
        adapter = create_git_adapter(
            cas=self.cas,
            tree=RootTree(self.cas),
            data_dir=os.path.join(self.tmp, "resolver_data"),
            git_binary=GIT,
            root_resolver=lambda _root_hash: self.root,
        )
        result = adapter.export(self.root.root_hash, self._scope(), "sha1")
        self.assertRegex(result.git_tree_oid, r"^[0-9a-f]{40}$")
        self.assertTrue(adapter.verify_export(result.export_ref).ok)

    def test_sha256_export_has_64_hex_tree(self):
        result = self.adapter.export(self.root.root_hash, self._scope(), "sha256")
        self.assertRegex(result.git_tree_oid, r"^[0-9a-f]{64}$")
        self.assertEqual(result.git_object_format, "sha256")
        self.assertTrue(self.adapter.verify_export(result.export_ref).ok)

    def test_unsupported_object_format_is_914(self):
        with self.assertRaises(CuiError) as caught:
            self.adapter.export(self.root.root_hash, self._scope(), "md5")
        self.assertEqual(caught.exception.code, "CUI-E-914")

    def test_options_budget_marks_partial(self):
        result = self.adapter.export(
            self.root.root_hash,
            self._scope(),
            "sha1",
            options=ExportOptions(max_files=1),
        )
        self.assertEqual(result.coverage, "partial")
        self.assertTrue(any(item.reason == "budget" for item in result.loss_matrix))

    def test_list_exports_and_gc_dry_run_does_not_delete(self):
        result = self.adapter.export(self.root.root_hash, self._scope(), "sha1")
        export_dir = os.path.join(self.tmp, "exports", result.export_ref)
        rows = self.adapter.list_exports(root_hash=self.root.root_hash)
        self.assertEqual([row.export_id for row in rows], [result.export_ref])

        old = 1_600_000_000
        os.utime(export_dir, (old, old))
        report = self.adapter.gc_exports(older_than_s=0, dry_run=True)
        self.assertIn(result.export_ref, report.candidates)
        self.assertEqual(report.deleted, [])
        self.assertTrue(os.path.isdir(export_dir))

        real = self.adapter.gc_exports(older_than_s=0, dry_run=False)
        self.assertIn(result.export_ref, real.deleted)
        self.assertFalse(os.path.exists(export_dir))
        self.assertEqual(self.adapter.list_exports(root_hash=self.root.root_hash), [])

    def test_verify_rejects_non_export_id(self):
        with self.assertRaises(CuiError) as caught:
            self.adapter.verify_export("../escape")
        self.assertEqual(caught.exception.code, "CUI-E-100")

    def test_capabilities_reports_plumbing_and_formats(self):
        caps = self.adapter.capabilities()
        self.assertEqual(caps.git_binary, "present")
        self.assertIn("sha1", caps.object_formats)
        self.assertEqual(set(caps.plumbing), set(PLUMBING_VERBS))
        self.assertFalse(caps.lfs)
        self.assertFalse(caps.submodule)


if __name__ == "__main__":
    unittest.main(verbosity=2)
