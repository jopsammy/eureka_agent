"""装配缓存（prompt_assembly）红先证单测。

覆盖：
1. 语义不变：cache 开 vs 关，`build_system_text` 输出逐字节相等（且含四段顺序）。
2. 变更感知（关键）：缓存热后修改 rules / skills / segment 内容 → 再次装配反映新内容。
3. 命中省 IO：命中时 `_read_text` 调用次数为 0，显著低于未命中。
4. 开关回退：`EUREKA_PROMPT_ASSEMBLY_CACHE=0` 与直算 `_build_system_text_uncached` 逐字节等价。
5. 并发安全：多线程并发装配结果一致且不抛错。

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import os
import sys
import threading
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import prompt_assembly  # noqa: E402
from config import ExecConfig  # noqa: E402
from prompt_assembly import build_system_text  # noqa: E402


# ----------------------------------------------------------- fixtures
@pytest.fixture(autouse=True)
def _clean_state(monkeypatch):
    prompt_assembly._CACHE.clear()
    monkeypatch.delenv("EUREKA_PROMPT_ASSEMBLY_CACHE", raising=False)
    monkeypatch.delenv("EUREKA_PROMPT_SEGMENT_PATH", raising=False)
    yield
    prompt_assembly._CACHE.clear()


def _write(path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _make_repo(tmp_path):
    _write(tmp_path / "prompts" / "demo-agent.md", "AGENT-PERSONA-SENTINEL")
    _write(tmp_path / ".eureka" / "rules" / "rules-0.md", "RULE-0-BODY-AAAA")
    _write(tmp_path / ".eureka" / "rules" / "rules-1.md", "RULE-1-BODY-BBBB")
    _write(tmp_path / "active.md", "SEGMENT-XYZ")
    _write(tmp_path / ".eureka" / "skills" / "skill-alpha" / "SKILL.md",
           "---\nname: skill-alpha\ndescription: Alpha skill description\n---\nbody\n")
    _write(tmp_path / ".eureka" / "skills" / "group" / "skill-beta" / "SKILL.md",
           "---\nname: skill-beta\ndescription: Beta skill description\n---\nbody\n")
    return ExecConfig(
        repo_root=str(tmp_path),
        instructions_globs=".eureka/rules/*.md",
        skills_dirs=".eureka/skills",
        agent_prompts_dir="prompts",
        prompt_segment_path="active.md",
    )


def _bump(path, text: str) -> None:
    """改写文件并强制推进 mtime（保证指纹可感知，不依赖文件系统粒度）。"""
    _write(path, text)
    st = path.stat()
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000_000))


# ----------------------------------------------------------- 1. 语义不变
def test_cache_on_vs_off_byte_identical(tmp_path):
    cfg = _make_repo(tmp_path)
    sess = SimpleNamespace(agent="demo-agent")

    prompt_assembly._CACHE.clear()
    with_cache = build_system_text(sess, cfg)

    prompt_assembly._CACHE.clear()
    os.environ["EUREKA_PROMPT_ASSEMBLY_CACHE"] = "0"
    try:
        without_cache = build_system_text(sess, cfg)
    finally:
        os.environ.pop("EUREKA_PROMPT_ASSEMBLY_CACHE", None)

    assert with_cache == without_cache
    assert with_cache.startswith("AGENT-PERSONA-SENTINEL")
    assert "Instructions from:" in with_cache and "RULE-0-BODY-AAAA" in with_cache
    assert "RULE-1-BODY-BBBB" in with_cache
    assert "SEGMENT-XYZ" in with_cache
    assert "<available_skills>" in with_cache
    assert "skill-alpha" in with_cache and "skill-beta" in with_cache
    # 顺序：人设 < rules < 档位段 < skills
    assert (with_cache.index("AGENT-PERSONA-SENTINEL")
            < with_cache.index("RULE-0-BODY-AAAA")
            < with_cache.index("SEGMENT-XYZ")
            < with_cache.index("<available_skills>"))


def test_cache_hit_is_stable(tmp_path):
    cfg = _make_repo(tmp_path)
    sess = SimpleNamespace(agent="demo-agent")
    first = build_system_text(sess, cfg)
    second = build_system_text(sess, cfg)
    assert first == second


# ----------------------------------------------------------- 2. 变更感知
def test_cache_invalidates_on_rules_change(tmp_path):
    cfg = _make_repo(tmp_path)
    sess = SimpleNamespace(agent="demo-agent")
    before = build_system_text(sess, cfg)
    assert "RULE-0-BODY-AAAA" in before

    _bump(tmp_path / ".eureka" / "rules" / "rules-0.md", "RULE-0-BODY-CCCC")
    after = build_system_text(sess, cfg)
    assert "RULE-0-BODY-CCCC" in after, "缓存未感知 rules 内容变化（返回旧缓存）"
    assert "RULE-0-BODY-AAAA" not in after


def test_cache_invalidates_on_skill_change(tmp_path):
    cfg = _make_repo(tmp_path)
    sess = SimpleNamespace(agent="demo-agent")
    before = build_system_text(sess, cfg)
    assert "Alpha skill description" in before

    _bump(tmp_path / ".eureka" / "skills" / "skill-alpha" / "SKILL.md",
          "---\nname: skill-alpha\ndescription: Alpha CHANGED description\n---\nbody\n")
    after = build_system_text(sess, cfg)
    assert "Alpha CHANGED description" in after, "缓存未感知 skills 内容变化"
    assert "Alpha skill description" not in after


def test_cache_invalidates_on_segment_change(tmp_path):
    cfg = _make_repo(tmp_path)
    sess = SimpleNamespace(agent="demo-agent")
    before = build_system_text(sess, cfg)
    assert "SEGMENT-XYZ" in before

    _bump(tmp_path / "active.md", "SEGMENT-NEW-123")
    after = build_system_text(sess, cfg)
    assert "SEGMENT-NEW-123" in after, "缓存未感知档位段内容变化"
    assert "SEGMENT-XYZ" not in after


def test_cache_invalidates_on_new_rule_file(tmp_path):
    cfg = _make_repo(tmp_path)
    sess = SimpleNamespace(agent="demo-agent")
    before = build_system_text(sess, cfg)
    assert "RULE-NEW-DDDD" not in before

    _write(tmp_path / ".eureka" / "rules" / "rules-9.md", "RULE-NEW-DDDD")
    after = build_system_text(sess, cfg)
    assert "RULE-NEW-DDDD" in after, "缓存未感知新增 rules 文件"


# ----------------------------------------------------------- 3. 命中省 IO
def test_cache_hit_skips_file_reads(tmp_path, monkeypatch):
    cfg = _make_repo(tmp_path)
    sess = SimpleNamespace(agent="demo-agent")

    counter = {"n": 0}
    real_read = prompt_assembly._read_text

    def _counting_read(path):
        counter["n"] += 1
        return real_read(path)

    monkeypatch.setattr(prompt_assembly, "_read_text", _counting_read)

    prompt_assembly._CACHE.clear()
    build_system_text(sess, cfg)
    miss_reads = counter["n"]
    assert miss_reads > 0

    counter["n"] = 0
    build_system_text(sess, cfg)
    hit_reads = counter["n"]

    assert hit_reads == 0, f"命中仍读取文件 {hit_reads} 次（未省 IO）"
    assert hit_reads < miss_reads


# ----------------------------------------------------------- 4. 开关回退
def test_env_switch_zero_falls_back_to_uncached(tmp_path):
    cfg = _make_repo(tmp_path)
    sess = SimpleNamespace(agent="demo-agent")
    reference = prompt_assembly._build_system_text_uncached(sess, cfg)

    for flag in ("0", "false", "off", "no"):
        os.environ["EUREKA_PROMPT_ASSEMBLY_CACHE"] = flag
        try:
            assert build_system_text(sess, cfg) == reference, flag
        finally:
            os.environ.pop("EUREKA_PROMPT_ASSEMBLY_CACHE", None)


# ----------------------------------------------------------- 5. 并发安全
def test_concurrent_calls_are_consistent(tmp_path):
    cfg = _make_repo(tmp_path)
    sess = SimpleNamespace(agent="demo-agent")
    results: list[str | None] = []
    errors: list[BaseException] = []
    lock = threading.Lock()

    def worker():
        try:
            value = build_system_text(sess, cfg)
            with lock:
                results.append(value)
        except BaseException as exc:  # noqa: BLE001
            with lock:
                errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)

    assert not errors, errors
    assert len(results) == 8
    assert len(set(results)) == 1, "并发装配结果不一致"
