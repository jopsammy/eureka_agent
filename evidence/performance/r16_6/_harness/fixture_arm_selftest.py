# -*- coding: utf-8 -*-
"""R16.6 fixture-arm self-test (PURE PYTHON — no dev / bridge / kernel spawn).

Proves the `rep` / `micro` provisioning path without touching the real `arms/` tree:

  * reads the fixture DBs read-only and independently counts root / direct children /
    subtree nodes (baseline = fixture DB, NOT provision.json's self-report);
  * runs `provision_arm_r166.provision()` into a TEMPORARY arms root
    (`test_reports/r16_6/_selftest_tmp/**`) with the port gate and the
    `instances/dev-69` junction isolated (monkeypatched), then verifies:
        target agents.db sha256 == fixture sha256
        sessions NOT emptied; agents table present; counts match
        root session + direct children queryable in the TARGET DB
        no agents.db-wal/-shm sidecar
  * runs a `clean` + `R166_PROVISION_NO_EMPTY_SESSIONS=1` control to prove the legacy
    clean path still empties when the override is absent (negative control), and a
    `clean` default control to prove it still empties sessions;
  * checks `run_r166.py --help` advertises `rep` / `micro`;
  * removes the temporary tree at the end.

Writes `fixture_arm_selftest.json` next to this file.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
R166 = os.path.join(ROOT, "test_reports", "r16_6")
FIXTURE = os.path.join(R166, "fixture")
DEV64_UD = os.path.join(ROOT, "test_reports", "instances", "dev-64", "userData")
OUT = os.path.join(HERE, "fixture_arm_selftest.json")
TMP_ROOT = os.path.join(R166, "_selftest_tmp")

NO_WINDOW = 0x08000000 if os.name == "nt" else 0

EXPECT = {
    "rep": {"fixture": os.path.join(FIXTURE, "rep_tree", "userData", "Data", "agents.db"),
            "root": "session_1793630831973_zltz278vw",
            "direct_children": 6, "subtree_nodes": 12, "max_depth": 3,
            "sha256": "be0d1557419f09daa21cc8c1deb6dea2fcce24f153d24e8a06abaf9f63d486e1"},
    "micro": {"fixture": os.path.join(FIXTURE, "micro_2node", "userData", "Data", "agents.db"),
              "root": "session_1795045083239_mgzi3qkc4",
              "direct_children": 1, "subtree_nodes": 2, "max_depth": 1,
              "sha256": "cab5d131f0a3fd0fa396250eb62fde20d8c251a090bc1cefec98e8ad74ef589a"},
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ro(path):
    return sqlite3.connect("file:" + str(path).replace("\\", "/") + "?mode=ro", uri=True)


def db_counts(path):
    out = {"sessions": None, "agents": None, "tables": [], "errors": {}}
    if not os.path.isfile(path):
        out["errors"]["db"] = "missing"
        return out
    try:
        con = ro(path)
        try:
            tabs = [r[0] for r in con.execute(
                "select name from sqlite_master where type='table'")]
            out["tables"] = tabs
            for t in ("sessions", "agents"):
                if t in tabs:
                    out[t] = con.execute("select count(*) from " + t).fetchone()[0]
        finally:
            con.close()
    except Exception as exc:  # noqa: BLE001
        out["errors"]["open"] = "%s:%s" % (type(exc).__name__, str(exc)[:160])
    return out


def tree_of(path, root):
    con = ro(path)
    try:
        exists = bool(list(con.execute("select 1 from sessions where id=?", (root,))))
        children = [r[0] for r in con.execute(
            "select id from sessions where parent_session_id=? order by id", (root,))]
        depth = {root: 0}
        seen = {root}
        frontier = [root]
        while frontier:
            cur = frontier.pop()
            for cid, in con.execute(
                    "select id from sessions where parent_session_id=?", (cur,)):
                if cid not in seen:
                    seen.add(cid)
                    depth[cid] = depth[cur] + 1
                    frontier.append(cid)
        return {"root_exists": exists, "direct_children": len(children),
                "children": children, "subtree_nodes": len(seen),
                "max_depth": max(depth.values()) if depth else None}
    finally:
        con.close()


def _check(name, fn):
    try:
        detail = fn()
        return {"name": name, "ok": True, "detail": detail}
    except AssertionError as exc:
        return {"name": name, "ok": False, "detail": str(exc)[:400]}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "ok": False,
                "detail": "%s:%s" % (type(exc).__name__, str(exc)[:240])}


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _provision_into_temp(arm, tmp_root, source_env=None, no_empty=False):
    """Run provision with an isolated arms root + no instance junction + no port gate."""
    import provision_arm_r166 as P

    old_env = dict(os.environ)
    try:
        if source_env:
            os.environ[P.SRC_ENV] = source_env
        else:
            os.environ.pop(P.SRC_ENV, None)
        if no_empty:
            os.environ[P.NO_EMPTY_ENV] = "1"
        else:
            os.environ.pop(P.NO_EMPTY_ENV, None)
        P.ARMS = P.pathlib.Path(tmp_root) / "arms"
        P.port_open = lambda port: False          # gate already covered elsewhere
        P._ensure_link = lambda ud: {"mode": "skipped_fixture_selftest",
                                     "reused": False, "verified": True}
        out = P.provision(arm)
        return out
    finally:
        os.environ.clear()
        os.environ.update(old_env)


def verify_fixture(name):
    spec = EXPECT[name]
    assert os.path.isfile(spec["fixture"]), "fixture missing: " + spec["fixture"]
    got_sha = sha256(spec["fixture"])
    assert got_sha == spec["sha256"], "fixture sha drift: %s != %s" % (
        got_sha, spec["sha256"])
    counts = db_counts(spec["fixture"])
    assert counts["sessions"] and counts["sessions"] > 0, counts
    assert counts["agents"] == 1, counts
    tree = tree_of(spec["fixture"], spec["root"])
    assert tree["root_exists"] is True, tree
    assert tree["direct_children"] == spec["direct_children"], tree
    assert tree["subtree_nodes"] == spec["subtree_nodes"], tree
    assert tree["max_depth"] == spec["max_depth"], tree
    return {"sha256": got_sha, "counts": counts, "tree": tree}


def verify_provisioned(name, out, tmp_root):
    spec = EXPECT[name]
    arm_root = os.path.join(tmp_root, "arms", name)
    target = os.path.join(arm_root, "userData", "Data", "agents.db")
    assert os.path.isfile(target), "target agents.db missing"
    target_sha = sha256(target)
    assert target_sha == spec["sha256"], "target sha != fixture sha: %s" % target_sha
    assert out.get("mode") == name, out.get("mode")
    assert os.path.normcase(str(out.get("src_agents_db"))) == os.path.normcase(spec["fixture"]), \
        "src_agents_db != fixture: %s" % out.get("src_agents_db")
    assert out.get("sessions_emptied") is False, out.get("sessions_emptied")
    assert out.get("src_sha256") == spec["sha256"], out.get("src_sha256")
    assert out.get("src_counts", {}).get("agents") == 1, out.get("src_counts")
    assert out.get("target_counts", {}).get("agents") == 1, out.get("target_counts")
    counts = db_counts(target)
    assert counts["agents"] == 1, counts
    assert counts["sessions"] == out["src_counts"]["sessions"], (counts, out["src_counts"])
    tree = tree_of(target, spec["root"])
    assert tree["root_exists"] is True, tree
    assert tree["direct_children"] == spec["direct_children"], tree
    assert tree["subtree_nodes"] == spec["subtree_nodes"], tree
    for suffix in ("-wal", "-shm"):
        side = target + suffix
        assert not os.path.exists(side), "sidecar present: " + side
    assert os.path.isfile(os.path.join(arm_root, "userData", "config.json")), "config missing"
    cfg_sha = sha256(os.path.join(arm_root, "userData", "config.json"))
    dev_cfg = os.path.join(DEV64_UD, "config.json")
    assert os.path.isfile(dev_cfg) and cfg_sha == sha256(dev_cfg), "config not copied from dev-64"
    cache = json.loads(open(os.path.join(arm_root, "userData",
                                         "api-server-config-cache.json"),
                            encoding="utf-8").read())
    assert cache.get("port") == 23402, "api cache port not rewritten: %s" % cache.get("port")
    settings = os.path.join(arm_root, "kernel-data", "settings.json")
    src_settings = os.path.join(ROOT, "test_reports", "r15", "w1", "e14",
                                "kernel-data", "settings.json")
    src_has_settings = os.path.isfile(src_settings)
    prov = json.loads(open(os.path.join(arm_root, "provision.json"), encoding="utf-8").read())
    prov_kernel = (prov.get("kernel_data") or {})
    assert os.path.isfile(settings) == src_has_settings, (
        "settings.json presence != clean-style source presence (src=%s)" % src_settings)
    assert prov_kernel.get("settings_json_copied") is src_has_settings, prov_kernel
    assert not os.path.exists(os.path.join(arm_root, "kernel-data", "truth_eureka.db")), \
        "rep/micro must start with a fresh truth DB (no truth_eureka.db)"
    return {"target": target, "target_sha256": target_sha,
            "sessions": counts["sessions"], "agents": counts["agents"],
            "tree": tree, "provision_value": prov.get("value"),
            "settings_json_copied": prov_kernel.get("settings_json_copied"),
            "settings_source_present": src_has_settings}


def verify_clean_controls(tmp_root):
    """clean default must empty sessions; clean + NO_EMPTY must keep them."""
    src = EXPECT["micro"]["fixture"]
    out_default = _provision_into_temp("clean", os.path.join(tmp_root, "clean_default"),
                                       source_env=src)
    tgt_default = os.path.join(tmp_root, "clean_default", "arms", "clean",
                               "userData", "Data", "agents.db")
    c_default = db_counts(tgt_default)
    assert out_default["sessions_emptied"] is True, out_default["sessions_emptied"]
    assert c_default["sessions"] == 0, c_default
    assert c_default["agents"] == 1, c_default

    out_keep = _provision_into_temp("clean", os.path.join(tmp_root, "clean_keep"),
                                    source_env=src, no_empty=True)
    tgt_keep = os.path.join(tmp_root, "clean_keep", "arms", "clean",
                            "userData", "Data", "agents.db")
    c_keep = db_counts(tgt_keep)
    assert out_keep["sessions_emptied"] is False, out_keep["sessions_emptied"]
    assert c_keep["sessions"] == db_counts(src)["sessions"], (c_keep, db_counts(src))
    assert c_keep["agents"] == 1, c_keep
    return {"default": {"sessions": c_default["sessions"],
                        "sessions_emptied": out_default["sessions_emptied"]},
            "no_empty_override": {"sessions": c_keep["sessions"],
                                  "sessions_emptied": out_keep["sessions_emptied"]}}


def verify_help():
    run = os.path.join(HERE, "run_r166.py")
    p = subprocess.run([sys.executable, run, "--help"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=40,
                       creationflags=NO_WINDOW)
    txt = (p.stdout or "") + (p.stderr or "")
    assert p.returncode == 0, "run_r166 --help rc=%s" % p.returncode
    assert "rep" in txt and "micro" in txt, "arm list missing rep/micro"
    return {"rc": p.returncode, "arm_choices_line": [
        ln.strip() for ln in txt.splitlines() if "--arm" in ln][:3]}


def verify_arm_sets():
    """All arm-aware entry points must advertise the four modes (source-level check)."""
    tokens = {
        "run_r166.py": 'choices=["clean", "storm", "rep", "micro"]',
        "kernel_launcher_r166.py": 'if a in ("clean", "storm", "rep", "micro"):',
        "launch_dev69_r166.py": 'if a in ("clean", "storm", "rep", "micro"):',
    }
    seen = {}
    for fn, tok in tokens.items():
        txt = open(os.path.join(HERE, fn), encoding="utf-8").read()
        assert tok in txt, "%s missing arm-set token %r" % (fn, tok)
        seen[fn] = True
    run_txt = open(os.path.join(HERE, "run_r166.py"), encoding="utf-8").read()
    isolation = ['ARMS_ROOT = R166 / "arms"',
                 'ARM_ROOT = ARMS_ROOT / (ARM or "_unset")',
                 'EVIDENCE_ROOT = ARM_ROOT / "f40"',
                 'CASES_DIR = ARM_ROOT / "cases"',
                 'KERNEL_DATA = ARM_ROOT / "kernel-data"']
    for tok in isolation:
        assert tok in run_txt, "run_r166.py evidence isolation token missing: %r" % tok
    seen["arm_root_isolation_tokens"] = True
    return seen


def negative_controls(rep_result, micro_result, clean_result):
    """Counterfactuals must raise (the oracle is not tautological)."""
    reds = []
    _assert(clean_result.get("default") is not None,
            "clean control output missing; cannot run negative controls")

    def red(name, fn):
        try:
            fn()
        except AssertionError as exc:
            reds.append({"name": name, "red": True, "assertion": str(exc)[:200]})
            return
        reds.append({"name": name, "red": False, "error": "no AssertionError"})

    red("RED_rep_sessions_were_emptied",
        lambda: _assert(rep_result["provision"]["sessions_emptied"] is True,
                        "rep sessions_emptied must be False"))
    red("RED_micro_has_two_children",
        lambda: _assert(micro_result["verified"]["tree"]["direct_children"] == 2,
                        "micro must have 1 direct child"))
    red("RED_clean_default_kept_sessions",
        lambda: _assert(clean_result["default"]["sessions"] != 0,
                        "clean default must empty sessions"))
    return reds


def run_all():
    checks = []
    started = time.time()
    os.makedirs(TMP_ROOT, exist_ok=True)
    tmp_root = tempfile.mkdtemp(prefix="fixture_arm_selftest_", dir=TMP_ROOT)
    fixtures, results, clean_result = {}, {}, {}
    neg = {"ok": False, "detail": None}
    try:
        fixtures = {}
        for name in ("rep", "micro"):
            fixtures[name] = _check("fixture_%s_sha_tree" % name,
                                    lambda n=name: verify_fixture(n))
        checks += [fixtures["rep"], fixtures["micro"]]

        for name in ("rep", "micro"):
            def _run(n=name):
                out = _provision_into_temp(n, os.path.join(tmp_root, n))
                ver = verify_provisioned(n, out, os.path.join(tmp_root, n))
                return {"provision": {k: out.get(k) for k in
                                      ("value", "mode", "src_agents_db", "src_sha256",
                                       "src_counts", "sessions_emptied", "target_counts")},
                        "verified": ver}
            results[name] = _check("provision_%s" % name, _run)
            checks.append(results[name])

        checks.append(_check("clean_legacy_controls",
                             lambda: verify_clean_controls(os.path.join(tmp_root, "controls"))))
        clean_result = checks[-1].get("detail")
        if not isinstance(clean_result, dict):
            clean_result = {}

        checks.append(_check("help_arm_list", verify_help))
        checks.append(_check("arm_set_source_tokens", verify_arm_sets))

        def _negatives():
            def _detail(name):
                d = results.get(name, {}).get("detail")
                return d if isinstance(d, dict) else {}
            rep_d = _detail("rep")
            micro_d = _detail("micro")
            _assert(rep_d.get("provision") is not None,
                    "rep provision output missing: %r" % (results.get("rep"),))
            _assert(micro_d.get("verified") is not None,
                    "micro provision output missing: %r" % (results.get("micro"),))
            return negative_controls({"provision": rep_d["provision"]},
                                     {"verified": micro_d["verified"]},
                                     clean_result)
        neg = _check("negative_controls_red", _negatives)
        checks.append(neg)
        if neg["ok"]:
            reds = neg["detail"]
            _assert(all(r.get("red") for r in reds),
                    "a negative control did not raise: %s" % reds)
    finally:
        try:
            shutil.rmtree(tmp_root, ignore_errors=True)
        except Exception:  # noqa: BLE001
            pass
        try:
            if os.path.isdir(TMP_ROOT) and not os.listdir(TMP_ROOT):
                os.rmdir(TMP_ROOT)
        except OSError:
            pass
        # drop the pycache generated by the provision import (keep the harness tidy)
        shutil.rmtree(os.path.join(HERE, "__pycache__"), ignore_errors=True)

    ok = all(c["ok"] for c in checks)
    return {"ok": ok,
            "method": ("no --dry-run flag: provision was run into a temporary arms root "
                       "with the port gate and instances/dev-69 junction monkeypatched"),
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "fixture": {n: (fixtures.get(n) or {}).get("detail") for n in ("rep", "micro")},
            "provisions": {n: (results.get(n) or {}).get("detail") for n in ("rep", "micro")},
            "checks": checks,
            "clean_controls": clean_result,
            "negative_controls": (neg.get("detail") if neg["ok"] else neg),
            "tmp_root_removed": not os.path.isdir(tmp_root),
            "tmp_root": tmp_root,
            "wall_s": round(time.time() - started, 2),
            "note": "pure python; provision ran into a temp arms root with port gate and "
                    "instances/dev-69 junction isolated; no dev/bridge/kernel spawned"}


if __name__ == "__main__":
    os.makedirs(TMP_ROOT, exist_ok=True)
    res = run_all()
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    raise SystemExit(0 if res.get("ok") else 1)
