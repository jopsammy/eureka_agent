# -*- coding: utf-8 -*-
"""anchor_freeze.py 自测（pytest；无网络/浏览器/可见窗口）。"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

TOOLS_DIR = Path(__file__).resolve().parents[1]
SCRIPT = TOOLS_DIR / "anchor_freeze.py"
MODULE_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = MODULE_DIR.parents[1]
VALIDATOR = MODULE_DIR / "validators" / "anchor_validate.py"
HEADER_SCHEMA = REPO_ROOT / "public" / "schema" / "anchor" / "anchor_header.schema.json"

HEADER_OPEN = re.compile(r"^\s{0,3}`{3,}\s*anchor-header\s*$")
ANCHOR_OPEN = re.compile(r"^\s{0,3}`{3,}\s*anchor\s*$")
FENCE_CLOSE = re.compile(r"^\s{0,3}`{3,}\s*$")
ANY_FENCE = re.compile(r"^\s{0,3}`{3,}")
H1_RE = re.compile(r"^# (?!#)")
FIVE_DOCS = ("spec.md", "topology.md", "tasks.md", "checklist.md", "note.md")

DOCS = {
    "spec.md": '---\ntitle: "spec"\nversion: 1\n---\n\n# Spec Title\n\nspec body line\n',
    "topology.md": "# Topology\n\ntopology body line\n",
    "tasks.md": "Tasks body without H1\n\n- task one\n",
    "checklist.md": "# Checklist\n\n```python\nprint('code fence after header')\n```\n\n- [ ] item one\n",
    "note.md": "note without heading\r\n\r\nhandover line\r\n",
}


def normalize(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_workspace(tmp_path: Path) -> Path:
    ws = tmp_path / "repo"
    specs = ws / ".eureka" / "specs"
    specs.mkdir(parents=True)
    return ws


def create_task(ws: Path, task: str, docs=None) -> Path:
    root = ws / ".eureka" / "specs" / task
    root.mkdir(parents=True)
    for name, content in (docs or DOCS).items():
        (root / name).write_bytes(content.encode("utf-8"))
    research = root / "research"
    (research / "deep").mkdir(parents=True)
    (research / "ref.md").write_bytes(b"# research ref\n\nstate ref body\n")
    (research / "deep" / "data.bin").write_bytes(b"\x00\x01binary\xffbytes")
    return root


def run_cli(*args: str, cwd: Path | None = None):
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(cwd) if cwd else None,
        timeout=120,
    )
    summary = None
    for line in reversed(proc.stdout.splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                summary = json.loads(line)
                break
            except Exception:
                continue
    return proc, summary


def run_validator(ws: Path, target_root: Path, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "validator_out.json"
    cmd = [
        sys.executable,
        str(VALIDATOR),
        *[str(target_root / d) for d in FIVE_DOCS],
        "--registry",
        str(ws / ".eureka" / ".anchors" / "scopes.yaml"),
        "--repo-root",
        str(ws),
        "--json-out",
        str(out),
        "--quiet",
    ]
    proc = subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120
    )
    payload = None
    if out.is_file():
        payload = json.loads(out.read_text(encoding="utf-8"))
    return proc, payload, cmd


def parse_anchor_doc(text: str):
    lines = normalize(text).split("\n")
    headers = [i for i, l in enumerate(lines) if HEADER_OPEN.match(l)]
    anchors = [i for i, l in enumerate(lines) if ANCHOR_OPEN.match(l)]
    assert len(headers) == 1, f"expected exactly 1 anchor-header, got {headers}"
    assert len(anchors) == 0, f"unexpected legacy anchor block: {anchors}"
    s = headers[0]
    e = None
    for j in range(s + 1, len(lines)):
        if FENCE_CLOSE.match(lines[j]):
            e = j
            break
    assert e is not None, "unterminated anchor-header fence"
    payload = json.loads("\n".join(lines[s + 1: e]))
    body = "\n".join(lines[:s] + lines[e + 1:])
    return lines, s, e, payload, body


def assert_position_ok(lines, s: int) -> None:
    n = len(lines)
    i = 0
    if i < n and lines[i].strip() == "---":
        close = None
        for j in range(1, n):
            if lines[j].strip() == "---":
                close = j
                break
        assert close is not None
        i = close + 1
    while i < n and lines[i].strip() == "":
        i += 1
    if i < n and H1_RE.match(lines[i]):
        i += 1
    while i < n and lines[i].strip() == "":
        i += 1
    for k in range(s):
        assert not ANY_FENCE.match(lines[k]), f"earlier fence at line {k + 1}"
    assert i == s, f"header not at allowed position: expected {i}, got {s}"


def check_fixed_docs(ws: Path, target_root: Path, task: str, original_docs: dict):
    for doc in FIVE_DOCS:
        text = (target_root / doc).read_bytes().decode("utf-8")
        lines, s, e, payload, body = parse_anchor_doc(text)
        assert_position_ok(lines, s)
        assert payload["schema"] == "anchor-header/v1"
        assert payload["scope"] == task
        claims = payload["claims"]
        assert isinstance(claims, list) and len(claims) == 1
        claim = claims[0]
        assert claim["id"] == f"{task}.doc.{doc[:-3]}"
        assert claim["subject"] == {
            "kind": "document",
            "id": f".eureka/.anchors/specs/{task}/{doc}",
        }
        assert claim["claim_type"] == "evidence"
        assert claim["generation"] == 1
        assert claim["supersedes"] is None
        assert claim["status"] == "declared"
        assert claim["asserted_by"] == {"kind": "agent", "actor": "Homura"}
        assert claim["authority"]["kind"] == "human"
        assert claim["provenance"] == "declared"
        assert "basis_key" not in claim and "content_hash" not in claim
        # 没装 notary-derived 字段
        for forbidden in ("basis_key", "content_hash", "created_at", "updated_at", "closed_at"):
            assert forbidden not in claim
        # 剔除 header 后正文 == 草稿正文（LF 归一）
        orig = normalize(original_docs[doc].encode("utf-8").decode("utf-8"))
        assert body == orig
        assert claim["body_hash"] == sha256_text(body)
        assert claim["valid_until"] == {"dependency": claim["body_hash"]}
        # evidence 指向归档草稿 + raw bytes sha256
        assert len(claim["evidence"]) == 1
        ev = claim["evidence"][0]
        assert ev["kind"] == "file"
        assert ev["ref"] == f".eureka/specs/_draft-archive/{task}/{doc}"
        archived = ws / ev["ref"]
        assert archived.is_file()
        assert archived.read_bytes() == original_docs[doc].encode("utf-8")
        assert ev["hash"] == sha256_bytes(archived.read_bytes())
        assert "/.anchors/" not in ev["ref"]


# ---------------------------------------------------------------------------
# 正常 freeze
# ---------------------------------------------------------------------------


def test_freeze_success_tree_header_registry_freezejson_readme_validator(tmp_path):
    ws = make_workspace(tmp_path)
    task = "T-20261215"
    create_task(ws, task)
    nested = ws / "some" / "nested"
    nested.mkdir(parents=True)
    now = "2026-12-15T10:00:00+08:00"

    proc, summary = run_cli(
        "freeze",
        "--task",
        task,
        "--approval-ref",
        "human [V] 2026-12-15 approved body",
        "--now",
        now,
        "--asserted-status",
        "未闭合",
        cwd=nested,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert summary["ok"] is True
    assert summary["freeze_id"] == "freeze-T-20261215-20261215T100000"

    target = ws / ".eureka" / ".anchors" / "specs" / task
    archive = ws / ".eureka" / "specs" / "_draft-archive" / task
    assert target.is_dir()
    assert archive.is_dir()
    assert not (ws / ".eureka" / "specs" / task).exists()

    # 整树复制（含 research 嵌套 + 二进制逐字节）
    assert (target / "research" / "ref.md").read_bytes() == b"# research ref\n\nstate ref body\n"
    assert (target / "research" / "deep" / "data.bin").read_bytes() == b"\x00\x01binary\xffbytes"
    assert (archive / "research" / "deep" / "data.bin").read_bytes() == b"\x00\x01binary\xffbytes"

    check_fixed_docs(ws, target, task, DOCS)

    # scope registry 创建 + 字段
    reg_path = ws / ".eureka" / ".anchors" / "scopes.yaml"
    assert reg_path.is_file()
    import yaml

    registry = yaml.safe_load(reg_path.read_text(encoding="utf-8"))
    assert registry["version"] == "scope/v1"
    assert registry["scopes"] and len(registry["scopes"]) == 1
    entry = registry["scopes"][0]
    assert entry["scope"] == task
    assert entry["project"] == task
    assert entry["line"] is None and entry["phase"] is None and entry["environment"] is None
    assert entry["owner"] == "Homura"
    assert entry["status"] == "active"
    assert entry["parent"] is None
    assert entry["allowed_path_prefixes"] == [
        f".eureka/.anchors/specs/{task}/",
        f".eureka/specs/_draft-archive/{task}/",
    ]
    assert entry["aliases"] == [] and entry["supersedes"] == []
    assert isinstance(registry.get("derivation_rules"), list)
    assert isinstance(registry.get("description", ""), str)  # no-op; entry description checked below
    assert entry.get("description")

    # FREEZE.json 字段
    freeze = json.loads((target / "FREEZE.json").read_text(encoding="utf-8"))
    for key in (
        "freeze_id",
        "task",
        "kind",
        "frozen_at_local",
        "actor",
        "authority",
        "source_root",
        "archive_root",
        "target_root",
        "copy_mode",
        "scope",
        "scope_registry",
        "files",
        "validation",
        "archived_drafts",
        "state_after_freeze",
        "history",
        "notes",
    ):
        assert key in freeze, f"FREEZE.json missing {key}"
    assert freeze["task"] == task
    assert freeze["frozen_at_local"] == now
    assert freeze["actor"] == "Homura"
    assert freeze["authority"]["source"] == "human"
    assert freeze["authority"]["approval_ref"] == "human [V] 2026-12-15 approved body"
    assert freeze["source_root"] == f".eureka/specs/{task}"
    assert freeze["archive_root"] == f".eureka/specs/_draft-archive/{task}"
    assert freeze["target_root"] == f".eureka/.anchors/specs/{task}"
    assert freeze["scope"] == task
    assert freeze["scope_registry"] == ".eureka/.anchors/scopes.yaml"
    assert len(freeze["files"]) == 5
    for item in freeze["files"]:
        for field in (
            "path",
            "role",
            "body_hash",
            "file_sha256",
            "claim_id",
            "generation",
            "claim_status",
            "original_draft_sha256",
            "header_injected",
        ):
            assert field in item, f"files[] missing {field}"
        doc = Path(item["path"]).name
        assert item["path"] == f".eureka/.anchors/specs/{task}/{doc}"
        assert item["generation"] == 1
        assert item["claim_status"] == "declared"
        assert item["header_injected"] is True
        assert item["file_sha256"] == sha256_bytes((target / doc).read_bytes())
        assert item["original_draft_sha256"] == sha256_bytes(DOCS[doc].encode("utf-8"))
        assert item["body_hash"] == sha256_text(normalize(DOCS[doc]))
    assert freeze["validation"]["result"] == "PASS"
    assert freeze["validation"]["method"]
    assert isinstance(freeze["validation"]["checks"], list) and freeze["validation"]["checks"]
    assert all(c["status"] == "PASS" for c in freeze["validation"]["checks"])
    assert freeze["validation"]["validator"]["executed"] is True
    assert freeze["validation"]["validator"]["returncode"] == 0
    assert freeze["validation"]["validator"]["verdict"] == "PASS"
    assert freeze["state_after_freeze"]["task_three_value"] == "未闭合"
    assert f".eureka/specs/_draft-archive/{task}/research/deep/data.bin" in freeze["archived_drafts"]
    assert freeze["history"][0]["event"] == "freeze"

    # README 创建 + 固定登记表
    readme = ws / ".eureka" / ".anchors" / "README.md"
    assert readme.is_file()
    readme_text = readme.read_text(encoding="utf-8")
    assert "固定登记表" in readme_text
    assert task in readme_text
    assert "human [V] 2026-12-15 approved body" in readme_text

    # 真实 validator 独立复跑
    vproc, vpayload, vcmd = run_validator(ws, target, tmp_path)
    assert vproc.returncode == 0, f"{vcmd}\n{vproc.stdout}\n{vproc.stderr}"
    assert vpayload["verdict"] == "PASS"
    assert vpayload["summary"]["block"] == 0
    assert vpayload["summary"]["files"] == 5

    # 重复 freeze 拒绝并提示 renew
    proc2, summary2 = run_cli(
        "freeze",
        "--task",
        task,
        "--approval-ref",
        "again",
        "--now",
        now,
        "--root",
        str(ws),
    )
    assert proc2.returncode == 2
    assert summary2["ok"] is False
    assert "renew" in summary2["error"]["message"]
    assert (target / "FREEZE.json").is_file()


def test_freeze_appends_to_existing_registry_and_skips_duplicate_scope(tmp_path):
    ws = make_workspace(tmp_path)
    task = "T-append"
    create_task(ws, task)
    anchors_dir = ws / ".eureka" / ".anchors"
    anchors_dir.mkdir(parents=True)
    existing_registry = (
        "# existing registry\n"
        "version: scope/v1\n"
        "registry_id: local-reg\n"
        "owner: existing-owner\n"
        "maintainer_leaf: Homura\n"
        'updated_at: "2026-01-01"\n'
        "scopes:\n"
        "  - scope: existing-task\n"
        "    project: existing-task\n"
        "    owner: existing-owner\n"
        "    status: active\n"
        "    aliases: []\n"
        "    supersedes: []\n"
        "derivation_rules: []\n"
    )
    (anchors_dir / "scopes.yaml").write_text(existing_registry, encoding="utf-8")
    proc, summary = run_cli(
        "freeze",
        "--task",
        task,
        "--approval-ref",
        "ref-1",
        "--now",
        "2026-12-15T10:00:00+08:00",
        "--root",
        str(ws),
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    text = (anchors_dir / "scopes.yaml").read_text(encoding="utf-8")
    assert "# existing registry" in text
    assert "existing-task" in text
    assert text.count(f'scope: "{task}"') + text.count(f"scope: {task}") == 1
    import yaml

    data = yaml.safe_load(text)
    names = [s["scope"] for s in data["scopes"]]
    assert names == ["existing-task", task]
    assert summary["scope_registry_changed"] is True

    # 另一任务：若 registry 已预注册同名 scope，不重复追加
    ws2 = make_workspace(tmp_path / "b")
    task2 = "T-pre"
    create_task(ws2, task2)
    anchors_dir2 = ws2 / ".eureka" / ".anchors"
    anchors_dir2.mkdir(parents=True)
    text_with_pre = (
        "# pre-existing registry\n"
        "version: scope/v1\n"
        "registry_id: local-reg\n"
        "owner: existing-owner\n"
        "maintainer_leaf: Homura\n"
        'updated_at: "2026-01-01"\n'
        "scopes:\n"
        f'  - scope: "{task2}"\n'
        "    project: x\n"
        "    owner: x\n"
        "    status: active\n"
        "    aliases: []\n"
        "    supersedes: []\n"
        "derivation_rules: []\n"
    )
    (anchors_dir2 / "scopes.yaml").write_text(text_with_pre, encoding="utf-8")
    proc2, summary2 = run_cli(
        "freeze",
        "--task",
        task2,
        "--approval-ref",
        "ref-2",
        "--now",
        "2026-12-15T10:00:00+08:00",
        "--root",
        str(ws2),
    )
    assert proc2.returncode == 0, proc2.stderr + proc2.stdout
    text_after = (anchors_dir2 / "scopes.yaml").read_text(encoding="utf-8")
    assert text_after == text_with_pre
    assert summary2["scope_registry_changed"] is False


def test_freeze_readme_existing_appends_row_without_creating_duplicate_section(tmp_path):
    ws = make_workspace(tmp_path)
    task = "T-readme"
    create_task(ws, task)
    anchors_dir = ws / ".eureka" / ".anchors"
    anchors_dir.mkdir(parents=True)
    existing = (
        "# .anchors\n\n"
        "## 分区\n\n"
        "| 区 | 内容 |\n|---|---|\n| specs | 固定 |\n"
    )
    (anchors_dir / "README.md").write_text(existing, encoding="utf-8")
    proc, summary = run_cli(
        "freeze",
        "--task",
        task,
        "--approval-ref",
        "ref-readme",
        "--now",
        "2026-12-15T10:00:00+08:00",
        "--root",
        str(ws),
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    text = (anchors_dir / "README.md").read_text(encoding="utf-8")
    assert text.count("固定登记表") == 1
    assert task in text
    assert "## 分区" in text


# ---------------------------------------------------------------------------
# 负例
# ---------------------------------------------------------------------------


def test_negative_missing_approval_ref_and_empty_ref(tmp_path):
    ws = make_workspace(tmp_path)
    task = "T-neg"
    create_task(ws, task)
    proc, summary = run_cli("freeze", "--task", task, "--root", str(ws))
    assert proc.returncode == 2
    assert summary["ok"] is False
    assert not (ws / ".eureka" / ".anchors" / "specs" / task).exists()
    assert (ws / ".eureka" / "specs" / task / "spec.md").is_file()

    proc2, summary2 = run_cli(
        "freeze", "--task", task, "--approval-ref", "   ", "--root", str(ws)
    )
    assert proc2.returncode == 2
    assert summary2["ok"] is False
    assert not (ws / ".eureka" / ".anchors" / "specs" / task).exists()
    assert (ws / ".eureka" / "specs" / task / "spec.md").is_file()


def test_negative_missing_docs(tmp_path):
    ws = make_workspace(tmp_path)
    task = "T-missing"
    root = create_task(ws, task)
    (root / "note.md").unlink()
    proc, summary = run_cli(
        "freeze", "--task", task, "--approval-ref", "ref", "--root", str(ws)
    )
    assert proc.returncode == 2
    assert "note.md" in summary["error"]["message"]
    assert not (ws / ".eureka" / ".anchors" / "specs" / task).exists()
    assert root.is_dir()


def test_negative_target_already_exists(tmp_path):
    ws = make_workspace(tmp_path)
    task = "T-exists"
    create_task(ws, task)
    target = ws / ".eureka" / ".anchors" / "specs" / task
    target.mkdir(parents=True)
    (target / "marker.txt").write_text("keep", encoding="utf-8")
    proc, summary = run_cli(
        "freeze", "--task", task, "--approval-ref", "ref", "--root", str(ws)
    )
    assert proc.returncode == 2
    assert "renew" in summary["error"]["message"]
    assert (target / "marker.txt").read_text(encoding="utf-8") == "keep"
    assert (ws / ".eureka" / "specs" / task / "spec.md").is_file()
    assert not (ws / ".eureka" / "specs" / "_draft-archive" / task).exists()


def test_negative_archive_already_exists(tmp_path):
    ws = make_workspace(tmp_path)
    task = "T-archive"
    create_task(ws, task)
    archive = ws / ".eureka" / "specs" / "_draft-archive" / task
    archive.mkdir(parents=True)
    (archive / "old.txt").write_text("old", encoding="utf-8")
    proc, summary = run_cli(
        "freeze", "--task", task, "--approval-ref", "ref", "--root", str(ws)
    )
    assert proc.returncode == 2
    assert "归档" in summary["error"]["message"]
    assert not (ws / ".eureka" / ".anchors" / "specs" / task).exists()
    assert (ws / ".eureka" / "specs" / task / "spec.md").is_file()
    assert (archive / "old.txt").read_text(encoding="utf-8") == "old"


def test_negative_draft_has_existing_header_or_unclosed_frontmatter(tmp_path):
    ws = make_workspace(tmp_path)
    task = "T-badheader"
    bad_docs = dict(DOCS)
    bad_docs["tasks.md"] = "# Tasks\n\n```anchor-header\n{}\n```\n\nbody\n"
    create_task(ws, task, docs=bad_docs)
    proc, summary = run_cli(
        "freeze", "--task", task, "--approval-ref", "ref", "--root", str(ws)
    )
    assert proc.returncode == 2
    assert "anchor-header" in summary["error"]["message"] or "声明块" in summary["error"]["message"]
    assert not (ws / ".eureka" / ".anchors" / "specs" / task).exists()
    assert (ws / ".eureka" / "specs" / task / "tasks.md").is_file()

    ws2 = make_workspace(tmp_path / "b")
    task2 = "T-badfm"
    bad_docs2 = dict(DOCS)
    bad_docs2["spec.md"] = "---\ntitle: x\n\n# no closing fence\n"
    create_task(ws2, task2, docs=bad_docs2)
    proc2, summary2 = run_cli(
        "freeze", "--task", task2, "--approval-ref", "ref", "--root", str(ws2)
    )
    assert proc2.returncode == 2
    assert "front matter" in summary2["error"]["message"]
    assert not (ws2 / ".eureka" / ".anchors" / "specs" / task2).exists()
    assert (ws2 / ".eureka" / "specs" / task2 / "spec.md").is_file()


def test_negative_validator_failure_rolls_back_completely(tmp_path):
    ws = make_workspace(tmp_path)
    task = "T-rollback"
    root = create_task(ws, task)
    fake_validator = tmp_path / "fake_validator.py"
    fake_validator.write_text(
        "import sys\n"
        "print('fake validator deliberately fails')\n"
        "sys.exit(1)\n",
        encoding="utf-8",
    )
    proc, summary = run_cli(
        "freeze",
        "--task",
        task,
        "--approval-ref",
        "ref",
        "--now",
        "2026-12-15T10:00:00+08:00",
        "--root",
        str(ws),
        "--validator",
        str(fake_validator),
    )
    assert proc.returncode == 3
    assert summary["ok"] is False
    assert summary["error"]["kind"] == "validation"
    target = ws / ".eureka" / ".anchors" / "specs" / task
    archive = ws / ".eureka" / "specs" / "_draft-archive" / task
    assert not target.exists()
    assert not archive.exists()
    assert root.is_dir()
    for doc in FIVE_DOCS:
        assert (root / doc).read_bytes() == DOCS[doc].encode("utf-8")
    assert (root / "research" / "ref.md").is_file()
    # scopes / README / .anchors 不留下半成品
    assert not (ws / ".eureka" / ".anchors" / "scopes.yaml").exists()
    assert not (ws / ".eureka" / ".anchors" / "README.md").exists()
    assert not (ws / ".eureka" / ".anchors").exists()


def test_negative_bad_root_and_bad_slug(tmp_path):
    ws = make_workspace(tmp_path)
    task = "T-root"
    create_task(ws, task)
    proc, summary = run_cli(
        "freeze",
        "--task",
        task,
        "--approval-ref",
        "ref",
        "--root",
        str(tmp_path / "does-not-exist"),
    )
    assert proc.returncode == 2
    assert summary["ok"] is False
    assert "root" in summary["error"]["message"].lower()

    proc2, summary2 = run_cli(
        "freeze",
        "--task",
        "../evil",
        "--approval-ref",
        "ref",
        "--root",
        str(ws),
    )
    assert proc2.returncode == 2
    assert summary2["ok"] is False


# ---------------------------------------------------------------------------
# renew
# ---------------------------------------------------------------------------


def test_renew_declared_then_closed_generation_supersedes_validator_and_body(tmp_path):
    ws = make_workspace(tmp_path)
    task = "T-renew"
    create_task(ws, task)
    t0 = "2026-12-15T10:00:00+08:00"
    proc, freeze_summary = run_cli(
        "freeze",
        "--task",
        task,
        "--approval-ref",
        "initial approval",
        "--now",
        t0,
        "--root",
        str(ws),
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    target = ws / ".eureka" / ".anchors" / "specs" / task
    archive = ws / ".eureka" / "specs" / "_draft-archive" / task

    bodies_before = {}
    for doc in FIVE_DOCS:
        _, _, _, _, body = parse_anchor_doc((target / doc).read_bytes().decode("utf-8"))
        bodies_before[doc] = body
    files_before = {doc: (target / doc).read_bytes() for doc in FIVE_DOCS}
    freeze_before = json.loads((target / "FREEZE.json").read_text(encoding="utf-8"))

    t1 = "2026-12-15T11:00:00+08:00"
    proc2, summary2 = run_cli(
        "renew",
        "--task",
        task,
        "--status",
        "declared",
        "--asserted-status",
        "当前不可判定",
        "--approval-ref",
        "progress update",
        "--now",
        t1,
        "--root",
        str(ws),
    )
    assert proc2.returncode == 0, proc2.stderr + proc2.stdout
    assert summary2["ok"] is True
    assert len(summary2["generation_updates"]) == 5
    for doc in FIVE_DOCS:
        text = (target / doc).read_bytes().decode("utf-8")
        _, _, _, payload, body = parse_anchor_doc(text)
        claim = payload["claims"][0]
        assert claim["generation"] == 2
        assert claim["supersedes"] == claim["id"]
        assert claim["status"] == "declared"
        assert claim["claim_type"] == "evidence"
        assert claim["asserted_status"] == "当前不可判定"
        assert claim["asserted_at"] == t1
        assert claim["authority"] == {"kind": "human", "actor": "human", "decided_at": t1}
        assert claim["body_hash"] == sha256_text(body)
        assert body == bodies_before[doc]
        assert claim["evidence"][0]["hash"] == sha256_bytes(
            (ws / claim["evidence"][0]["ref"]).read_bytes()
        )

    vproc, vpayload, vcmd = run_validator(ws, target, tmp_path / "v1")
    assert vproc.returncode == 0, f"{vcmd}\n{vproc.stdout}\n{vproc.stderr}"
    assert vpayload["verdict"] == "PASS"
    assert vpayload["summary"]["block"] == 0

    freeze_after_declared = json.loads((target / "FREEZE.json").read_text(encoding="utf-8"))
    assert len(freeze_after_declared["history"]) == 2
    assert freeze_after_declared["history"][1]["event"] == "renew"
    assert freeze_after_declared["history"][1]["status"] == "declared"
    for key in freeze_before:
        assert key in freeze_after_declared

    # 只更新 spec.md + note.md 为 closed
    t2 = "2026-12-15T12:00:00+08:00"
    spec_before = (target / "spec.md").read_bytes()
    topo_before = (target / "topology.md").read_bytes()
    files_after_declared = {doc: (target / doc).read_bytes() for doc in FIVE_DOCS}
    proc3, summary3 = run_cli(
        "renew",
        "--task",
        task,
        "--status",
        "closed",
        "--asserted-status",
        "已闭合",
        "--approval-ref",
        "human closed approval",
        "--now",
        t2,
        "--doc",
        "spec",
        "--doc",
        "note.md",
        "--root",
        str(ws),
    )
    assert proc3.returncode == 0, proc3.stderr + proc3.stdout
    assert len(summary3["generation_updates"]) == 2
    assert {e["doc"] for e in summary3["generation_updates"]} == {"spec.md", "note.md"}

    for doc in ("spec.md", "note.md"):
        text = (target / doc).read_bytes().decode("utf-8")
        _, _, _, payload, body = parse_anchor_doc(text)
        claim = payload["claims"][0]
        assert claim["generation"] == 3
        assert claim["supersedes"] == claim["id"]
        assert claim["status"] == "closed"
        assert claim["claim_type"] == "closure"
        assert claim["authority"]["kind"] == "human"
        assert claim["authority"]["decided_at"] == t2
        assert claim["asserted_status"] == "已闭合"
        assert claim["valid_until"].get("dependency") == claim["body_hash"]
        assert body == bodies_before[doc]
    # 未指定的 docs 逐字节未变
    for doc in ("topology.md", "tasks.md", "checklist.md"):
        assert (target / doc).read_bytes() == files_after_declared[doc]
        _, _, _, payload, _ = parse_anchor_doc((target / doc).read_bytes().decode("utf-8"))
        assert payload["claims"][0]["generation"] == 2
        assert payload["claims"][0]["status"] == "declared"
    # spec 已更新、topology 未变
    assert (target / "spec.md").read_bytes() != spec_before
    assert (target / "topology.md").read_bytes() == topo_before

    vproc2, vpayload2, _ = run_validator(ws, target, tmp_path / "v2")
    assert vproc2.returncode == 0, vproc2.stdout + vproc2.stderr
    assert vpayload2["verdict"] == "PASS"
    assert vpayload2["summary"]["block"] == 0

    freeze_final = json.loads((target / "FREEZE.json").read_text(encoding="utf-8"))
    assert len(freeze_final["history"]) == 3
    assert freeze_final["history"][2]["event"] == "renew"
    assert freeze_final["history"][2]["status"] == "closed"
    for item in freeze_final["files"]:
        name = Path(item["path"]).name
        expected_gen = 3 if name in ("spec.md", "note.md") else 2
        assert item["generation"] == expected_gen
        assert item["file_sha256"] == sha256_bytes((target / name).read_bytes())
    # 归档草稿仍在
    assert archive.is_dir()
    assert (archive / "spec.md").is_file()


def test_renew_failure_missing_evidence_rolls_back(tmp_path):
    ws = make_workspace(tmp_path)
    task = "T-rb"
    create_task(ws, task)
    proc, _ = run_cli(
        "freeze",
        "--task",
        task,
        "--approval-ref",
        "ref",
        "--now",
        "2026-12-15T10:00:00+08:00",
        "--root",
        str(ws),
    )
    assert proc.returncode == 0
    target = ws / ".eureka" / ".anchors" / "specs" / task
    archive = ws / ".eureka" / "specs" / "_draft-archive" / task
    before_docs = {doc: (target / doc).read_bytes() for doc in FIVE_DOCS}
    before_freeze = (target / "FREEZE.json").read_bytes()
    # 删掉证据文件，使 renew 自校验失败
    (archive / "spec.md").unlink()
    proc2, summary2 = run_cli(
        "renew",
        "--task",
        task,
        "--status",
        "declared",
        "--asserted-status",
        "未闭合",
        "--approval-ref",
        "ref2",
        "--now",
        "2026-12-15T11:00:00+08:00",
        "--root",
        str(ws),
    )
    assert proc2.returncode == 3
    assert summary2["ok"] is False
    assert "evidence" in summary2["error"]["message"]
    for doc in FIVE_DOCS:
        assert (target / doc).read_bytes() == before_docs[doc]
    assert (target / "FREEZE.json").read_bytes() == before_freeze


def test_renew_business_errors(tmp_path):
    ws = make_workspace(tmp_path)
    # 未 freeze → renew 报错
    proc, summary = run_cli(
        "renew",
        "--task",
        "T-none",
        "--status",
        "declared",
        "--asserted-status",
        "未闭合",
        "--approval-ref",
        "ref",
        "--root",
        str(ws),
    )
    assert proc.returncode == 2
    assert summary["ok"] is False

    task = "T-docerr"
    create_task(ws, task)
    run_cli(
        "freeze",
        "--task",
        task,
        "--approval-ref",
        "ref",
        "--now",
        "2026-12-15T10:00:00+08:00",
        "--root",
        str(ws),
    )
    proc2, summary2 = run_cli(
        "renew",
        "--task",
        task,
        "--status",
        "declared",
        "--asserted-status",
        "未闭合",
        "--approval-ref",
        "ref",
        "--doc",
        "bogus.md",
        "--root",
        str(ws),
    )
    assert proc2.returncode == 2
    assert summary2["ok"] is False
    assert "bogus.md" in summary2["error"]["message"]

    proc3, summary3 = run_cli(
        "renew",
        "--task",
        task,
        "--status",
        "declared",
        "--asserted-status",
        "未闭合",
        "--approval-ref",
        "",
        "--root",
        str(ws),
    )
    assert proc3.returncode == 2
    assert summary3["ok"] is False


def test_repo_root_resolves_for_canonical_and_template_positions(tmp_path):
    import importlib.util

    def load_module(path: Path, name: str):
        spec = importlib.util.spec_from_file_location(name, str(path))
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    canonical = load_module(SCRIPT, "anchor_freeze_canonical_test")
    repo_root = REPO_ROOT.resolve()
    assert canonical._REPO_ROOT == repo_root
    assert canonical.norm_scope(str(repo_root) + "/.eureka/specs/x") == ".eureka/specs/x"
    assert canonical.norm_scope(repo_root.as_posix() + "/.eureka/specs/x") == ".eureka/specs/x"

    ws = (tmp_path / "sim_repo").resolve()
    tools = ws / ".eureka" / "agents" / "Homura" / "tools"
    tools.mkdir(parents=True)
    (ws / ".eureka" / "specs" / "x").mkdir(parents=True)
    copied = tools / "anchor_freeze.py"
    copied.write_bytes(SCRIPT.read_bytes())
    template = load_module(copied, "anchor_freeze_template_test")
    assert template._REPO_ROOT == ws
    assert template.norm_scope(str(ws) + "/.eureka/specs/x") == ".eureka/specs/x"
    assert template.norm_scope(ws.as_posix() + "/.eureka/.anchors/scopes.yaml") == ".eureka/.anchors/scopes.yaml"


def test_json_out_file_written(tmp_path):
    ws = make_workspace(tmp_path)
    task = "T-json"
    create_task(ws, task)
    out = tmp_path / "summary.json"
    proc, summary = run_cli(
        "freeze",
        "--task",
        task,
        "--approval-ref",
        "ref",
        "--now",
        "2026-12-15T10:00:00+08:00",
        "--root",
        str(ws),
        "--schema",
        str(HEADER_SCHEMA),
        "--json-out",
        str(out),
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert out.is_file()
    loaded = json.loads(out.read_text(encoding="utf-8"))
    assert loaded == summary
