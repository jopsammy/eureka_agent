# -*- coding: utf-8 -*-
"""HSG/CUI 共享守护集成静态断言（FC8/FC9 + launcher 可导入）。

覆盖：
- start_dev 默认走共享守护；legacy 回退开关生效；
- CUI 数据目录 shared=共享缺省 / full=按实例派生；
- bridge sanitize env 注入共享 CUI 目录；gb2 `_resolve_data_dir` env 缺失回落共享；
- CUI producer parser 接受 `--parent-pid`；
- HSG/CUI launcher 暴露 launch_guardian / build_guardian。

不启动任何进程、不连任何端口。
"""
from __future__ import annotations

import os
import sys

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
_ROOT = os.path.dirname(_PACKAGE_ROOT)
for _p in (_ROOT, _PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.guardian_config as gc  # noqa: E402
import 模块0_核适配层.u0_bridge_standalone as bridge_standalone  # noqa: E402
import 模块0_核适配层.u0_cui_producer as cui_producer  # noqa: E402
import 模块0_核适配层.u0_cui_standalone as cui_guard  # noqa: E402
import 模块0_核适配层.u0_gb2_endpoints as gb2  # noqa: E402
import 模块0_核适配层.u0_hsg_standalone as hsg_guard  # noqa: E402


def test_fc8_start_dev_default_shared_guardian(monkeypatch):
    import start_dev
    monkeypatch.delenv("EUREKA_HSG_LEGACY_SPAWN", raising=False)
    monkeypatch.delenv("EUREKA_CUI_LEGACY_SPAWN", raising=False)
    assert start_dev._hsg_standalone_enabled() is True
    assert start_dev._cui_standalone_enabled() is True
    monkeypatch.setenv("EUREKA_HSG_LEGACY_SPAWN", "1")
    monkeypatch.setenv("EUREKA_CUI_LEGACY_SPAWN", "1")
    assert start_dev._hsg_standalone_enabled() is False
    assert start_dev._cui_standalone_enabled() is False


def test_fc8_cui_data_dir_shared_vs_full():
    shared = gc.cui_data_dir({}, tag="dev-x", offset=0, isolation="shared")
    assert os.path.abspath(shared) == os.path.abspath(gc.CUI_SHARED_DATA_DIR)
    full = gc.cui_data_dir({}, tag="dev-x", offset=0, isolation="full")
    assert full.replace("\\", "/").endswith("runtime/instances/dev-x/cui")


def test_fc8_shared_mode_ignores_stale_instance_private_env():
    stale = os.path.join(gc.PROJECT_ROOT, "runtime", "instances", "dev-old", "cui")
    got = gc.cui_data_dir({"EUREKA_CUI_DATA_DIR": stale}, tag="dev-new", offset=0,
                          isolation="shared")
    assert os.path.abspath(got) == os.path.abspath(gc.CUI_SHARED_DATA_DIR)


def test_fc9_bridge_env_injects_shared_cui_dir(monkeypatch):
    monkeypatch.delenv("EUREKA_CUI_DATA_DIR", raising=False)
    env = bridge_standalone.sanitize_bridge_env({"PATH": "x"}, 8770)
    assert os.path.abspath(env["EUREKA_CUI_DATA_DIR"]) == os.path.abspath(
        gc.CUI_SHARED_DATA_DIR)


def test_fc9_gb2_resolve_data_dir_falls_back_to_shared(monkeypatch):
    monkeypatch.delenv("EUREKA_CUI_DATA_DIR", raising=False)
    monkeypatch.delenv("EUREKA_ISOLATION", raising=False)
    got = gb2._resolve_data_dir()
    assert got is not None
    assert os.path.abspath(got) == os.path.abspath(gc.CUI_SHARED_DATA_DIR)


def test_cui_producer_accepts_parent_pid():
    args = cui_producer._build_parser().parse_args(
        ["--bridge-url", "http://127.0.0.1:1", "--workspace", _ROOT,
         "--data-dir", _ROOT, "--parent-pid", "12345"])
    assert args.parent_pid == 12345


def test_launchers_expose_public_api():
    for mod in (hsg_guard, cui_guard):
        assert callable(mod.launch_guardian)
        assert callable(mod.build_guardian)
    assert hsg_guard.build_ward_argv(8779, "http://127.0.0.1:8770", 42)[-2:] == [
        "--parent-pid", "42"]
    argv = cui_guard.build_ward_argv(
        bridge_url="http://127.0.0.1:1", workspace=_ROOT, data_dir=_ROOT,
        parent_pid=42)
    assert "--parent-pid" in argv and "42" in argv


def test_start_dev_resolves_cui_baseline_prefixes(monkeypatch):
    import start_dev
    monkeypatch.delenv("EUREKA_CUI_BASELINE_PREFIXES", raising=False)
    assert start_dev._resolve_cui_baseline_prefixes(
        {"EUREKA_CUI_BASELINE_PREFIXES": "a;b"}) == ["a", "b"]
    assert start_dev._resolve_cui_baseline_prefixes(
        {"EUREKA_CUI_BASELINE_PREFIXES": "a,b"}) == ["a", "b"]
    assert start_dev._resolve_cui_baseline_prefixes({}) == ["sandbox"]


def test_ensure_cui_standalone_passes_baseline_seed_report(monkeypatch):
    import start_dev
    captured = {}

    def fake_launch(**kwargs):
        captured.update(kwargs)
        return {"launched": True, "reason": "spawned_detached", "guardPid": 1}

    monkeypatch.setattr(cui_guard, "launch_guardian", fake_launch)
    res = start_dev.ensure_cui_standalone(
        {}, "http://127.0.0.1:1", "D", arm="F1-v2", arch="b4",
        baseline_prefixes=["a", "b"], seed=5, report="R.json")
    assert res["launched"] is True
    assert captured["baseline_prefixes"] == ["a", "b"]
    assert captured["seed"] == 5
    assert captured["report"] == "R.json"
