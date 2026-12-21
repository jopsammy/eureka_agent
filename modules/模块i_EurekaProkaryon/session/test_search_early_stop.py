"""早停有效：grep 达到 page_size 后停止遍历（scanned_files 显著下降）。

红先证：旧实现先全量 walk 再在子进程内截断 —— ``grep max_results=1`` 仍扫满全树
（scanned_files == 全树）。本用例断言 ``page_size=1`` 的 scanned_files 远小于全树，
旧实现上必红。实现后转绿。

强制走 walk（rg/manifest/parallel 默认关闭）。
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools  # noqa: E402

_ENVS = ("EUREKA_SEARCH_EXCLUDE", "EUREKA_SEARCH_MAX_FILES", "EUREKA_SEARCH_TIMEOUT_S",
         "EUREKA_SEARCH_MAX_FILE_BYTES", "EUREKA_SEARCH_RG", "EUREKA_RG_PATH",
         "EUREKA_SEARCH_MANIFEST", "EUREKA_SEARCH_PARALLEL")
N = 400


def _dot(name, args):
    return builtin_tools.dispatch_tool(
        name, args, context={"session": SimpleNamespace(agent="eureka")})


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for key in _ENVS:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture()
def tree(tmp_path, monkeypatch):
    many = tmp_path / "many"
    many.mkdir()
    for i in range(N):
        (many / f"g{i:04d}.txt").write_text("needle\n", encoding="utf-8")
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(tmp_path))
    return tmp_path


def test_grep_early_stop_reduces_scanned_files(tree):
    early = _dot("grep", {"pattern": "needle", "path": "many", "page_size": 1})
    assert early["ok"] is True, early
    content = early["content"]
    assert content["match_count"] == 1
    # 只需扫到足够命中即停：远小于全树 N。
    assert content["scanned_files"] <= 5, content["scanned_files"]
    assert content["has_more"] is True

    full = _dot("grep", {"pattern": "needle", "path": "many", "page_size": 500})
    assert full["ok"] is True, full
    full_scanned = full["content"]["scanned_files"]
    assert full_scanned >= N - 2, full_scanned
    assert content["scanned_files"] < full_scanned


def test_grep_max_results_alias_early_stop(tree):
    r = _dot("grep", {"pattern": "needle", "path": "many", "max_results": 1})
    assert r["ok"] is True, r
    assert r["content"]["match_count"] == 1
    assert r["content"]["scanned_files"] <= 5


def test_grep_no_match_scans_all(tree):
    """无命中时必须走完以确认「没有」——scanned_files 应接近全树。"""
    r = _dot("grep", {"pattern": "zzz_absent_zzz", "path": "many", "page_size": 10})
    assert r["ok"] is True, r
    assert r["content"]["match_count"] == 0
    assert r["content"]["scanned_files"] >= N - 2


def test_glob_early_stop_reduces_scanned(tree, monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "0")  # 固定 walk 以便比较 scanned
    """glob 命中 page_size 即停止遍历（早停省 walk）。默认 manifest 未就绪 -> walk。"""
    early = _dot("glob", {"pattern": "**/*.txt", "path": "many", "page_size": 1})
    assert early["ok"] is True, early
    c = early["content"]
    assert c["returned"] == 1
    assert c["has_more"] is True and c["next_cursor"]
    assert c["scanned_files"] <= 5, c["scanned_files"]
    full = _dot("glob", {"pattern": "**/*.txt", "path": "many", "page_size": 500})
    assert full["ok"] is True, full
    assert c["scanned_files"] < full["content"]["scanned_files"]
