# -*- coding: utf-8 -*-
"""D4 红先证：runtime_ports.load_runtime 默认只读本 tag 投影（不 glob 合并、不 last-wins）。

缺陷：无 EUREKA_RUNTIME_PORTS_FILE 时旧实现 glob 合并 test_reports/runtime_ports*.json，
按文件名排序 last-wins → 消费方读到别的/陈旧实例端口（leaf1_start_dev.md §五-5.3）。

判据：
- 本 tag 投影（runtime_ports_dev-90.json）优先于排序在后、会 last-wins 的 dev-91；
- env EUREKA_RUNTIME_PORTS_FILE 仍为显式文件覆盖；
- load_runtime(path=...) 显式读；
- instance 过滤语义不变（tag 不符 → 视为无）；
- 本 tag 投影缺席 → 空（不回退 glob 他实例）。

离网、无 spawn、不依赖真实工程文件（tmp_path + monkeypatch）。
"""

import json
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from tools import runtime_ports  # noqa: E402


def _write(path: Path, tag: str, api: int) -> None:
    path.write_text(
        json.dumps(
            {
                "instanceTag": tag,
                "asOf": "2026-11-21T00:00:00",
                "ports": {"api": api, "vite": api + 5000},
            }
        ),
        encoding="utf-8",
    )


@pytest.fixture()
def projections(tmp_path, monkeypatch):
    # 文件名排序：dev-90 在前、dev-91 在后（旧实现 last-wins → 读到 2）
    _write(tmp_path / "runtime_ports_dev-90.json", "dev-90", 1)
    _write(tmp_path / "runtime_ports_dev-91.json", "dev-91", 2)
    monkeypatch.setattr(runtime_ports, "_RUNTIME_DIR", str(tmp_path))
    monkeypatch.setenv("EUREKA_INSTANCE_TAG", "dev-90")
    monkeypatch.delenv("EUREKA_RUNTIME_PORTS_FILE", raising=False)
    return tmp_path


def test_default_reads_only_own_tag_not_last_wins(projections):
    assert runtime_ports.runtime_ports_path() == str(
        projections / "runtime_ports_dev-90.json"
    )
    data = runtime_ports.load_runtime()
    assert data["instanceTag"] == "dev-90"
    assert data["ports"]["api"] == 1
    assert runtime_ports.discover("api") == 1


def test_env_explicit_file_overrides_tag_projection(projections, monkeypatch):
    monkeypatch.setenv(
        "EUREKA_RUNTIME_PORTS_FILE", str(projections / "runtime_ports_dev-91.json")
    )
    data = runtime_ports.load_runtime()
    assert data["instanceTag"] == "dev-91"
    assert data["ports"]["api"] == 2


def test_load_runtime_explicit_path(projections):
    target = projections / "runtime_ports_dev-91.json"
    assert runtime_ports.load_runtime(path=str(target))["ports"]["api"] == 2


def test_instance_filter_semantics_unchanged(projections):
    assert runtime_ports.load_runtime(instance="dev-99") == {}


def test_missing_own_projection_returns_empty_no_glob_fallback(projections, monkeypatch):
    monkeypatch.setenv("EUREKA_INSTANCE_TAG", "dev-92")
    assert runtime_ports.load_runtime() == {}


def test_dev_default_reads_bare_runtime_ports_json(projections, monkeypatch):
    _write(projections / "runtime_ports.json", "dev-default", 3)
    monkeypatch.setenv("EUREKA_INSTANCE_TAG", "dev-default")
    assert runtime_ports.runtime_ports_path() == str(projections / "runtime_ports.json")
    assert runtime_ports.load_runtime()["ports"]["api"] == 3
