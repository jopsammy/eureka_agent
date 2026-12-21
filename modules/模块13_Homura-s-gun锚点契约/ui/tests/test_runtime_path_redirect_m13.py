# -*- coding: utf-8 -*-
"""模块13 HSG serve/real_snapshot 打包态数据目录重定向定向测试。"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

UI_DIR = Path(__file__).resolve().parents[1]


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_serve_uses_eureka_hsg_data_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("EUREKA_HSG_DATA_DIR", str(tmp_path))
    serve = _load(UI_DIR / "serve.py", "hsg_serve_runtime_redirect_under_test")
    assert serve.HSG_DATA_DIR == tmp_path
    assert serve.REPO_CACHE_DIR == tmp_path / "repos"
    assert serve.SNAPSHOT == tmp_path / "real_snapshot.json"
    # 数据目录尚无快照：只读回退模块内模板，不写安装目录
    data = serve._snapshot_payload()
    assert data is not None and data["schema"] == "hsg-real-snapshot/v3"


def test_serve_cache_writes_stay_under_hsg_data_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("EUREKA_HSG_DATA_DIR", str(tmp_path))
    serve = _load(UI_DIR / "serve.py", "hsg_serve_runtime_redirect_cache_under_test")
    repo = tmp_path / "repo"
    (repo / ".eureka" / ".anchors" / "specs").mkdir(parents=True)
    (repo / ".eureka" / ".anchors" / "specs" / "x.md").write_text(
        "# anchor\n", encoding="utf-8")
    serve._write_repo_fingerprint(repo, serve.compute_repo_fingerprint(repo))
    target = serve.repo_fingerprint_path(repo)
    assert target.is_file()
    assert str(target).startswith(str(tmp_path / "repos"))


def test_real_snapshot_default_out_uses_eureka_hsg_data_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("EUREKA_HSG_DATA_DIR", str(tmp_path))
    producer = _load(UI_DIR / "real_snapshot.py", "hsg_real_snapshot_runtime_redirect_under_test")
    assert producer.DEFAULT_OUT == tmp_path / "real_snapshot.json"
    repo = tmp_path / "repo"
    assert producer.repo_cache_path(repo).parent == tmp_path / "repos"
