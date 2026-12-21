# -*- coding: utf-8 -*-
"""u0_cui_standalone 单测（fake popen / 临时目录；不连真实端口、不拉真实 producer）。

覆盖（对应任务 T1–T6）：
- T1 build_ward_argv：`-m` / producer 模块 / 核心 flag / parent_pid / baseline_prefixes
  / stop_file / f1_snapshot。
- T2 f1_status_fresh：新鲜 → True；旧 mtime → False；缺失 → False；损坏 JSON → False。
- T3 classify_cui_health 三态。
- T4 launch_guardian：fake popen 断言 detached 命令含 `-m u0_cui_standalone --foreground
  --bridge-url --data-dir`。
- T5 build_guardian：ward_port/backend；spawn argv 含 `--parent-pid` / `--data-dir`；
  ward_env 含 `EUREKA_CUI_DATA_DIR` 且剔除 `DEEPSEEK_API_KEY`。
- T6 红先证（反事实断言）：新鲜度判据非恒真。
"""
from __future__ import annotations

import json
import os
import sys

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
_ROOT = os.path.dirname(_PACKAGE_ROOT)
for _p in (_ROOT, _PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pytest  # noqa: E402

import 模块0_核适配层.u0_cui_standalone as cui  # noqa: E402


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def make_paths(tmp_path):
    return cui._aux.AuxGuardPaths(
        guard_record=str(tmp_path / "guard.json"),
        lock=str(tmp_path / "guard.lock"),
        launch_lock=str(tmp_path / "launch.lock"),
        events=str(tmp_path / "events.log"),
        ward_stdout=str(tmp_path / "ward.out"),
        ward_stderr=str(tmp_path / "ward.err"),
        guard_stdout=str(tmp_path / "guard.out"),
        guard_stderr=str(tmp_path / "guard.err"),
    )


def _flag_value(argv, flag):
    idx = argv.index(flag)
    return argv[idx + 1]


# ---------------------------------------------------------------------------
# T1 build_ward_argv
# ---------------------------------------------------------------------------


def test_t1_build_ward_argv_core():
    argv = cui.build_ward_argv(
        bridge_url="http://127.0.0.1:8770",
        workspace="W",
        data_dir="D",
        parent_pid=None,
    )
    assert "-m" in argv
    assert any("u0_cui_producer" in part for part in argv)
    for flag in ("--bridge-url", "--workspace", "--data-dir", "--arm", "--f1-arch"):
        assert flag in argv
    assert _flag_value(argv, "--bridge-url") == "http://127.0.0.1:8770"
    assert _flag_value(argv, "--workspace") == "W"
    assert _flag_value(argv, "--data-dir") == "D"
    assert _flag_value(argv, "--arm") == "F1-v2"
    assert _flag_value(argv, "--f1-arch") == "b4"
    assert _flag_value(argv, "--timeout") == "86400"
    assert _flag_value(argv, "--idle-timeout") == "86400"
    # parent_pid=None → 不注入看门狗
    assert "--parent-pid" not in argv


def test_t1_build_ward_argv_optionals():
    argv = cui.build_ward_argv(
        bridge_url="http://127.0.0.1:8770",
        workspace="W",
        data_dir="D",
        parent_pid=4242,
        baseline_prefixes=("sandbox", "extra"),
        stop_file="/tmp/cui.stop",
        f1_snapshot="/tmp/snap.json",
        seed=7,
        report="/tmp/report.json",
    )
    assert "--parent-pid" in argv
    assert _flag_value(argv, "--parent-pid") == "4242"
    # baseline_prefixes 逐项追加
    assert argv.count("--baseline-prefix") == 2
    idxs = [i for i, part in enumerate(argv) if part == "--baseline-prefix"]
    assert argv[idxs[0] + 1] == "sandbox"
    assert argv[idxs[1] + 1] == "extra"
    assert _flag_value(argv, "--stop-file") == "/tmp/cui.stop"
    assert _flag_value(argv, "--f1-snapshot") == "/tmp/snap.json"
    # 旧路径三参数对齐：seed / report
    assert _flag_value(argv, "--seed") == "7"
    assert _flag_value(argv, "--report") == "/tmp/report.json"


def test_t1_build_ward_argv_default_baseline_is_sandbox():
    argv = cui.build_ward_argv(
        bridge_url="http://127.0.0.1:8770", workspace="W", data_dir="D",
        parent_pid=None)
    assert argv.count("--baseline-prefix") == 1
    idx = argv.index("--baseline-prefix")
    assert argv[idx + 1] == "sandbox"
    # 缺省不注入 seed / report
    assert "--seed" not in argv
    assert "--report" not in argv


# ---------------------------------------------------------------------------
# T2 f1_status_fresh
# ---------------------------------------------------------------------------


def test_t2_fresh_status_true(tmp_path):
    path = tmp_path / "f1_status.json"
    path.write_text(json.dumps({"v": "eureka.cui.f1.status/1", "ts": 1000.0}),
                    encoding="utf-8")
    assert cui.f1_status_fresh(str(path), 60.0, now_fn=lambda: 1030.0) is True


def test_t2_old_mtime_false(tmp_path):
    path = tmp_path / "f1_status.json"
    path.write_text(json.dumps({"v": "eureka.cui.f1.status/1"}), encoding="utf-8")
    assert cui.f1_status_fresh(
        str(path), 60.0, now_fn=lambda: 2000.0, mtime_fn=lambda _p: 1000.0) is False


def test_t2_missing_status_false(tmp_path):
    path = tmp_path / "missing.json"
    assert cui.f1_status_fresh(str(path), 60.0, now_fn=lambda: 2000.0) is False


def test_t2_corrupt_json_false(tmp_path):
    path = tmp_path / "f1_status.json"
    path.write_text("{not valid json", encoding="utf-8")
    assert cui.f1_status_fresh(str(path), 60.0, now_fn=lambda: 2000.0) is False


# ---------------------------------------------------------------------------
# T3 classify_cui_health
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "process_alive,status_fresh,expected",
    [
        (False, False, "dead"),
        (False, True, "dead"),
        (True, True, "alive"),
        (True, False, "stale"),
    ],
)
def test_t3_classify_cui_health(process_alive, status_fresh, expected):
    assert cui.classify_cui_health(
        process_alive=process_alive, status_fresh=status_fresh) == expected


def test_t3_cui_stop_file(tmp_path):
    assert cui.cui_stop_file(str(tmp_path)) == os.path.join(str(tmp_path),
                                                            "cui_ward.stop")


# ---------------------------------------------------------------------------
# T4 launch_guardian (fake popen)
# ---------------------------------------------------------------------------


def test_t4_launch_guardian_command(tmp_path):
    paths = make_paths(tmp_path)
    captured = {}

    class FakeProc:
        pid = 4321

    def factory(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return FakeProc()

    data_dir = str(tmp_path / "cui")
    result = cui.launch_guardian(
        bridge_url="http://127.0.0.1:8770",
        data_dir=data_dir,
        workspace=str(tmp_path),
        baseline_prefixes=("a", "b"),
        seed=9,
        report="/tmp/rep.json",
        paths=paths,
        popen_factory=factory,
    )
    assert result["launched"] is True
    command = captured["command"]
    assert "-m" in command
    assert any("u0_cui_standalone" in part for part in command)
    assert "--foreground" in command
    assert "--bridge-url" in command
    assert "--data-dir" in command
    assert _flag_value(command, "--bridge-url") == "http://127.0.0.1:8770"
    assert _flag_value(command, "--data-dir") == data_dir
    # 三个旧参数原样转发到 detached 命令
    assert command.count("--baseline-prefix") == 2
    assert _flag_value(command, "--seed") == "9"
    assert _flag_value(command, "--report") == "/tmp/rep.json"


def test_t4_cli_parses_baseline_seed_report():
    args = cui._build_parser().parse_args([
        "--bridge-url", "http://127.0.0.1:1",
        "--baseline-prefix", "a", "--baseline-prefix", "b",
        "--seed", "3", "--report", "r.json",
    ])
    assert args.baseline_prefix == ["a", "b"]
    assert args.seed == 3
    assert args.report == "r.json"


def test_t4_launch_guardian_requires_bridge_url(tmp_path):
    with pytest.raises(ValueError):
        cui.launch_guardian(bridge_url="", paths=make_paths(tmp_path))


# ---------------------------------------------------------------------------
# T5 build_guardian wiring
# ---------------------------------------------------------------------------


def test_t5_build_guardian_wiring(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "should-be-stripped")
    data_dir = str(tmp_path / "cui")
    paths = make_paths(tmp_path)
    captured = {}

    class FakeProc:
        pid = 5150

        def poll(self):
            return None

    def fake_popen(argv, **kwargs):
        captured["argv"] = argv
        captured["kwargs"] = kwargs
        return FakeProc()

    monkeypatch.setattr(cui.subprocess, "Popen", fake_popen)

    guardian = cui.build_guardian(
        bridge_url="http://127.0.0.1:8770",
        data_dir=data_dir,
        workspace=str(tmp_path),
        paths=paths,
    )
    assert guardian.ward_port is None
    assert guardian.backend == "cui"

    proc = guardian.spawn_ward_fn(4242)
    assert proc.pid == 5150

    argv = captured["argv"]
    assert "--parent-pid" in argv
    assert _flag_value(argv, "--parent-pid") == "4242"
    assert "--data-dir" in argv
    assert _flag_value(argv, "--data-dir") == data_dir

    env = captured["kwargs"]["env"]
    assert env["EUREKA_CUI_DATA_DIR"] == data_dir
    assert env["PYTHONPATH"] == cui._gc.MODULES_DIR
    assert "DEEPSEEK_API_KEY" not in env


# ---------------------------------------------------------------------------
# T6 红先证（反事实断言；加分）
# ---------------------------------------------------------------------------


def test_t6_red_first_freshness_oracle_not_tautological(tmp_path):
    path = tmp_path / "f1_status.json"
    path.write_text(json.dumps({"v": "eureka.cui.f1.status/1", "ts": 1000.0}),
                    encoding="utf-8")
    # 反事实：把过期心跳断言为新鲜必须失败（证明判据能红）
    with pytest.raises(AssertionError):
        assert cui.f1_status_fresh(str(path), 10.0, now_fn=lambda: 2000.0) is True
    # 正向：同一路径新鲜窗口内为真（证明判据能绿）
    assert cui.f1_status_fresh(str(path), 10.0, now_fn=lambda: 1005.0) is True


def test_h1_cui_build_guardian_wires_tree_terminate_and_reap(tmp_path, monkeypatch):
    captured = []
    monkeypatch.setattr(
        cui._aux, "stop_pid",
        lambda pid, tree=False: captured.append((pid, tree)) or True)
    g = cui.build_guardian(
        bridge_url="http://127.0.0.1:1", data_dir=str(tmp_path),
        workspace="W", paths=make_paths(tmp_path))
    assert g.ward_marker == "u0_cui_producer"
    assert g.reap_fn is not None
    g.terminate_ward_fn(123)
    assert captured == [(123, True)]


def test_h1_reap_orphan_children_returns_list(tmp_path):
    # 不存在的 pid → 空列表（best-effort，不抛）
    assert cui.reap_orphan_children(0) == []
    assert isinstance(cui.reap_orphan_children(None), list)


def test_h1_reap_orphan_children_kills_live_child():
    import subprocess
    import sys

    no_window = 0x08000000 if os.name == "nt" else 0
    child = subprocess.Popen(
        [sys.executable, "-c",
         "import time  # multiprocessing spawn_main\nimport time\ntime.sleep(60)"],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, creationflags=no_window)
    try:
        killed = cui.reap_orphan_children(os.getpid())
        assert child.pid in killed
    finally:
        try:
            child.kill()
        except Exception:  # noqa: BLE001
            pass
