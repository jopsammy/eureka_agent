# -*- coding: utf-8 -*-
"""L-C2 multi-instance isolation probe (pure functions; no stack, no shared write).

Proves H26: two FULL-isolation instances (distinct tag/offset) derive
DISJOINT B7 / HSG / CUI / DB / f34 / kernel / bridge paths and DISTINCT ports,
i.e. no lock-file / status / DB / state sharing. Also asserts shared-mode CUI
path is the single shared dir (expected single-stack semantics).

Read-only; writes nothing except stdout JSON. CREATE_NO_WINDOW not needed (no spawn).
"""
from __future__ import annotations

import json
import os
import sys

MOD0 = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..",
                                    "modules", "模块0_核适配层"))
sys.path.insert(0, MOD0)

import guardian_config as gc  # noqa: E402
import b7_protocol as proto  # noqa: E402

ROOT = "D:/eureka_agent"
TAG_A, TAG_B = "dev-901", "dev-902"
OFF_A, OFF_B = 901, 902


def _disjoint(a: dict, b: dict, keys: list[str]) -> dict:
    """For each key present in both, assert values differ; return evidence rows."""
    rows = {}
    for k in keys:
        va, vb = a.get(k), b.get(k)
        if va is None or vb is None:
            continue
        same = os.path.abspath(va) == os.path.abspath(vb)
        rows[k] = {"a": va, "b": vb, "shared": same}
        assert not same, "path shared across isolated instances: %s -> %s" % (k, va)
    return rows


def main() -> int:
    env_a = gc.instance_guard_env(ROOT, TAG_A)
    env_b = gc.instance_guard_env(ROOT, TAG_B)

    paths = _disjoint(env_a, env_b, list(env_a.keys()))

    # B7 dir per instance (tag -> b7-<tag>); must differ and not equal shared data/b7.
    b7_a = os.path.abspath(proto.instance_b7_dirname(os.path.join(ROOT, "modules", "模块0_核适配层", "data"),
                                                     {"EUREKA_INSTANCE_TAG": TAG_A}))
    b7_b = os.path.abspath(proto.instance_b7_dirname(os.path.join(ROOT, "modules", "模块0_核适配层", "data"),
                                                     {"EUREKA_INSTANCE_TAG": TAG_B}))
    shared_b7 = os.path.abspath(os.path.join(ROOT, "modules", "模块0_核适配层", "data", "b7"))
    assert b7_a != b7_b, "B7 dir shared across instances"
    assert b7_a != shared_b7 and b7_b != shared_b7, "B7 dir aliases shared data/b7"

    # Ports per offset must be distinct (kernel/bridge/hsg).
    ports_a = gc.full_mode_ports(OFF_A, env={})
    ports_b = gc.full_mode_ports(OFF_B, env={})
    for name in ("kernel", "bridge", "hsg"):
        assert ports_a[name] != ports_b[name], "port collision: %s" % name

    # HSG state path is per-port -> distinct.
    hsg_state_a = gc.hsg_state_path(ports_a["hsg"])
    hsg_state_b = gc.hsg_state_path(ports_b["hsg"])
    assert os.path.abspath(hsg_state_a) != os.path.abspath(hsg_state_b), "HSG state shared"

    # Truth DB must live under each instance's kernel-data.
    assert env_a["EUREKA_TRUTH_DB"] != env_b["EUREKA_TRUTH_DB"], "truth DB shared"
    assert "instances/%s" % TAG_A in env_a["EUREKA_TRUTH_DB"].replace("\\", "/")
    assert "instances/%s" % TAG_B in env_b["EUREKA_TRUTH_DB"].replace("\\", "/")

    # Shared-mode CUI resolves to the single shared dir (expected single-stack).
    shared_cui = gc.cui_data_dir(env={"EUREKA_ISOLATION": "shared"})
    assert os.path.abspath(shared_cui) == os.path.abspath(gc.CUI_SHARED_DATA_DIR)

    evidence = {
        "probe": "multi_instance_isolation",
        "tags": [TAG_A, TAG_B],
        "disjoint_key_count": len(paths),
        "b7": {"a": b7_a, "b": b7_b, "shared_dir": shared_b7},
        "ports": {"a": ports_a, "b": ports_b},
        "hsg_state": {"a": hsg_state_a, "b": hsg_state_b},
        "truth_db": {"a": env_a["EUREKA_TRUTH_DB"], "b": env_b["EUREKA_TRUTH_DB"]},
        "shared_cui_dir": shared_cui,
        "result": "PASS",
    }
    print(json.dumps(evidence, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
