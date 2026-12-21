# -*- coding: utf-8 -*-
"""多窗口 live 基建：统一的 offset / 端口 / userData 解析（B2 / RT2 / A2 / f39 共用）。

规则（AGENTS 4.13 v46 / 4.15）：
- 端口唯一真相源 = 本实例 `test_reports/runtime_ports_dev-<N>.json`；
- 运行时文件缺席 → 按端口谱 base+offset 回退（仅回退，不伪造实例归属）；
- CDP 只连本实例口；禁止 baseline 9333（除非显式 offset=0）；
- 默认 offset=45 保持 dev-45 兼容，不改变既有探针默认行为。

用法（代码）：
    from live_ports import resolve, prepare_live
    p = resolve(47)                 # dict(ports/tag/instance_dir/rp_path)
    L, p = prepare_live(47)         # 同时把 f39 live_common 绑定到 dev-47
"""
from __future__ import annotations

import json
import os
import sys

ROOT = r"D:\eureka_agent"
TEST_REPORTS = os.path.join(ROOT, "test_reports")
LIVE_DIR = os.path.join(TEST_REPORTS, "f24gb", "live_window")
F39_LIVE_DIR = os.path.join(TEST_REPORTS, "f39", "w7", "live_20261105")

BASE = {"vite": 5173, "cdp": 9333, "api": 23333, "kernel": 4096, "bridge": 8770}
DEFAULT_OFFSET = 45


def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def tag_for(offset: int) -> str:
    return "dev-default" if offset == 0 else "dev-%d" % offset


def runtime_ports_path(offset: int) -> str:
    tag = tag_for(offset)
    name = "runtime_ports.json" if offset == 0 else "runtime_ports_%s.json" % tag
    return os.path.join(TEST_REPORTS, name)


def instance_dir(offset: int) -> str:
    return os.path.join(TEST_REPORTS, "instances", tag_for(offset))


def cherry_db(offset: int) -> str:
    return os.path.join(instance_dir(offset), "userData", "Data", "agents.db")


def expected_ports(offset: int) -> dict:
    return {
        "vite": BASE["vite"] + offset,
        "cdp": BASE["cdp"] + offset,
        "api": BASE["api"] + offset,
        "kernel": BASE["kernel"],
        "bridge": BASE["bridge"],
    }


def resolve(offset: int | None = None) -> dict:
    """解析本实例端口：runtime_ports 文件优先，缺席按 base+offset 回退。"""
    if offset is None:
        raw = os.environ.get("EUREKA_SPECTRUM_OFFSET", "")
        try:
            offset = int(raw) if raw != "" else DEFAULT_OFFSET
        except ValueError:
            offset = DEFAULT_OFFSET
    offset = int(offset)
    rp_path = runtime_ports_path(offset)
    rp = _read_json(rp_path) or {}
    ports = dict(rp.get("ports") or {})
    exp = expected_ports(offset)
    missing = [k for k, v in exp.items() if ports.get(k) != v]
    source = "runtime_ports" if not missing and ports else "spectrum_fallback"
    if missing:
        ports = exp
    return {
        "offset": offset,
        "tag": rp.get("instanceTag") or tag_for(offset),
        "ports": ports,
        "expected": exp,
        "runtime_ports": rp,
        "rp_path": rp_path,
        "rp_exists": bool(rp),
        "source": source,
        "instance_dir": instance_dir(offset),
        "cherry_db": cherry_db(offset),
    }


def guard_cdp(port: int, offset: int, allow_baseline: bool = False) -> None:
    """CDP 只连本实例：非 0 offset 禁止 baseline 9333。"""
    if int(port) == BASE["cdp"] and int(offset) != 0 and not allow_baseline:
        raise RuntimeError(
            "baseline_cdp_forbidden: offset=%s 不可连 baseline 9333" % offset
        )


def prepare_live(offset: int | None = None, out_dir: str | None = None):
    """把 f39 live_common 绑定到指定 offset 实例（只读 attach）。

    必须在 import live_common 之前设置 R9_* env（cdp_common 在 import 期读端口）。
    返回 (L, resolved)。
    """
    p = resolve(offset)
    off = p["offset"]
    ports = p["ports"]
    guard_cdp(ports["cdp"], off)

    if F39_LIVE_DIR not in sys.path:
        sys.path.insert(0, F39_LIVE_DIR)

    os.environ["R9_CDP_PORT"] = str(ports["cdp"])
    os.environ["R9_VITE_PORT"] = str(ports["vite"])
    os.environ["R9_KERNEL_BASE"] = "http://127.0.0.1:%d" % ports["kernel"]
    os.environ["R9_CHERRY_DB"] = p["cherry_db"]
    os.environ.setdefault("R9_ALLOW_BASELINE", "0")

    import live_common as L  # noqa: E402

    L.CDP_PORT = ports["cdp"]
    L.VITE_PORT = ports["vite"]
    L.API_PORT = ports["api"]
    L.KERNEL = "http://127.0.0.1:%d" % ports["kernel"]
    L.BRIDGE = "http://127.0.0.1:%d" % ports["bridge"]
    L.INSTANCE = p["tag"]
    L.CHERRY_DB = p["cherry_db"]
    L.RUNTIME_PORTS = p["rp_path"]
    L.LAUNCHER_PID_FILE = os.path.join(p["instance_dir"], "launcher_pid.txt")
    if out_dir:
        L.OUT = out_dir
        os.makedirs(out_dir, exist_ok=True)

    C = L.C
    C.CDP_PORT = ports["cdp"]
    C.VITE_PORT = ports["vite"]
    C.CDP_BASE = "http://127.0.0.1:%d" % ports["cdp"]
    C.VITE_BASES = (
        "http://127.0.0.1:%d" % ports["vite"],
        "http://localhost:%d" % ports["vite"],
    )
    C.KERNEL_BASE = L.KERNEL
    C.CHERRY_DB = p["cherry_db"]
    return L, p
