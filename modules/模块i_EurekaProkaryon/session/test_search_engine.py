"""search_engine（ripgrep 内容搜索快路）单测。

红先证：本文件先于 ``search_engine.py`` 提交运行，模块尚不存在时
``import search_engine`` 直接在 collect 期 ImportError（全红）；实现后转绿。

口径差异登记：等价性用例只使用 ASCII 文本树，不含二进制 / 非 UTF-8 文件，
因此 oracle 与 rg 的命中集合应严格逐条一致。
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import search_engine as se  # noqa: E402


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("ascii"))


def _norm(path: str) -> str:
    return os.path.normcase(os.path.normpath(path))


def _walk_oracle(base: Path, pattern: str) -> set[tuple[str, int, str]]:
    """独立 walk oracle：os.walk + 逐行 re.search，作为第二证据源。"""
    rx = re.compile(pattern)
    out: set[tuple[str, int, str]] = set()
    for dirpath, _dirnames, filenames in os.walk(base):
        for name in filenames:
            fp = Path(dirpath) / name
            try:
                data = fp.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            for i, line in enumerate(data.splitlines(), start=1):
                if rx.search(line):
                    out.add((_norm(str(fp.resolve())), i, line))
    return out


def _call(root: Path, base: Path, **over):
    kwargs = dict(
        pattern="needle",
        include=None,
        max_results=1000,
        max_file_bytes=10_000_000,
        timeout_s=20.0,
    )
    kwargs.update(over)
    return se.rg_search(root, base, **kwargs)


# --------------------------------------------------------------------------- #
# detect_rg
# --------------------------------------------------------------------------- #
def test_detect_rg_prefers_env_file(tmp_path, monkeypatch):
    fake = tmp_path / "rg.exe"
    fake.write_bytes(b"not-a-real-rg")
    monkeypatch.setenv("EUREKA_RG_PATH", str(fake))
    # env 优先级高于 which
    monkeypatch.setattr("shutil.which", lambda _name: "C:/somewhere/other-rg.exe")
    assert se.detect_rg() == str(fake)


def test_detect_rg_none_when_all_absent(tmp_path, monkeypatch):
    monkeypatch.setenv("EUREKA_RG_PATH", str(tmp_path / "does-not-exist.exe"))
    monkeypatch.setattr("shutil.which", lambda _name: None)
    monkeypatch.setattr(se, "_RG_CANDIDATE_PATHS", ())
    assert se.detect_rg() is None


# --------------------------------------------------------------------------- #
# 不可用回退（必须真跑绿，即便本机无 rg）
# --------------------------------------------------------------------------- #
def test_unavailable_when_no_rg(tmp_path, monkeypatch):
    monkeypatch.setenv("EUREKA_RG_PATH", str(tmp_path / "nope.exe"))
    monkeypatch.setattr("shutil.which", lambda _name: None)
    monkeypatch.setattr(se, "_RG_CANDIDATE_PATHS", ())
    assert se.detect_rg() is None
    res = _call(tmp_path, tmp_path, timeout_s=2.0)
    assert res["engine"] == "unavailable"
    assert isinstance(res.get("reason"), str) and res["reason"]


def test_unavailable_on_spawn_exception(tmp_path, monkeypatch):
    monkeypatch.setattr(se, "detect_rg", lambda: "rg")

    def _boom(*_a, **_k):
        raise OSError("spawn blocked")

    monkeypatch.setattr(se.subprocess, "Popen", _boom)
    res = _call(tmp_path, tmp_path, timeout_s=2.0)
    assert res["engine"] == "unavailable"
    assert res.get("reason")


def test_unavailable_on_nonzero_rc(tmp_path, monkeypatch):
    # 用解释器冒充 rg：它不认 rg 参数，rc!=0 且无匹配输出 -> 必须回退不抛
    monkeypatch.setattr(se, "detect_rg", lambda: sys.executable)
    _write(tmp_path / "a.txt", "needle\n")
    res = _call(tmp_path, tmp_path, timeout_s=20.0)
    assert res["engine"] == "unavailable"
    assert res.get("reason")


# --------------------------------------------------------------------------- #
# 真实 rg 行为（本机无 rg 则 skip；回退用例已单独真跑绿）
# --------------------------------------------------------------------------- #
def test_equivalence_with_walk_oracle(tmp_path):
    if se.detect_rg() is None:
        pytest.skip("rg 不可用")
    root = tmp_path
    _write(root / "a.txt", "hello\nneedle one\nworld\n")
    _write(root / "sub" / "b.py", "x = 1\nneedle two\nneedle three\n")
    _write(root / "c.md", "nothing here\n")
    res = _call(root, root)
    assert res["engine"] == "rg", res
    got = {(_norm(m["abs"]), m["line"], m["text"]) for m in res["matches"]}
    exp = _walk_oracle(root, "needle")
    assert got == exp
    assert res["truncated"] is False
    assert isinstance(res["scanned_files"], int)


def test_max_results_truncation(tmp_path):
    if se.detect_rg() is None:
        pytest.skip("rg 不可用")
    root = tmp_path
    _write(root / "many.txt", "".join(f"line {i} needle\n" for i in range(10)))
    res = _call(root, root, max_results=3)
    assert res["engine"] == "rg", res
    assert len(res["matches"]) == 3
    assert res["truncated"] is True
    assert res["truncate_reason"] == "max_results"
