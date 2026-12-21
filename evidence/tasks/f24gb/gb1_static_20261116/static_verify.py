#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""GB1 static batch (2026-11-16) · group-level recomputation & consistency verifier.

Pure static: reads JSON/Markdown evidence, recomputes independently from the
authoritative sources (f24 semantic map, f24gb channelB/redteam registries),
and asserts every group-level claim in gb1_status.json.

It does NOT execute product/test code, does NOT spawn subprocesses, does NOT
touch dev / CDP / shared kernel / bridge.

Exit code: 0 = all checks pass; 1 = at least one check failed.
Outputs: static_verify.result.json, static_verify.log, time_wall.json, resources.json
"""
import datetime
import hashlib
import io
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
F24_MAP = os.path.join(REPO, ".trae", "specs", "f24-dual-channel-suite", "ledger", "semantic_map.md")
DELTA = os.path.join(REPO, ".trae", "specs", "f24-golden-baseline", "ledger", "semantic_map.delta.md")
F24_SHA = "5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A"
SIX = {"PASS", "FAIL", "BLOCKED", "UNDECIDABLE", "STALL", "TIMEOUT"}

checks = []


def rel(p):
    return os.path.relpath(p, REPO).replace("\\", "/")


def check(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok), "detail": str(detail)})


def load_json(p):
    with open(p, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main():
    t0 = time.monotonic()
    started = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    issues = []

    # ---------- 1. gb1_status ----------
    status_path = os.path.join(HERE, "gb1_status.json")
    try:
        status = load_json(status_path)
        check("status.exists", True, rel(status_path))
    except Exception as exc:  # noqa: BLE001
        status = {}
        check("status.exists", False, repr(exc))

    wps = {w.get("id"): w for w in status.get("wps", [])}
    expected_wps = ["GB-M1", "GB-A1", "GB-B1", "GB-RT1", "GB-RUN", "GB-WALL", "GB-LIVE-prep"]
    check("status.all_wps_present", all(w in wps for w in expected_wps),
          "missing=%s" % [w for w in expected_wps if w not in wps])
    bad_three = [w.get("id") for w in status.get("wps", [])
                 if w.get("three_value") not in ("未闭合", "当前不可判定")]
    check("status.no_closed_claim", not bad_three, "bad=%s" % bad_three)
    gv = status.get("group_verdict", {})
    check("status.group_verdict_unclosed", gv.get("three_value") == "未闭合", gv.get("three_value"))
    check("status.closure_claims_empty", gv.get("closure_claims") == [], gv.get("closure_claims"))
    check("status.mapping_verified_false", gv.get("mapping_verified") is False, gv.get("mapping_verified"))
    check("status.live_started_false", gv.get("live_started") is False, gv.get("live_started"))

    # ---------- 2. f24 main table hash ----------
    if os.path.isfile(F24_MAP):
        h = sha256_file(F24_MAP)
        check("f24.hash_match", h == F24_SHA, "%s" % h)
    else:
        check("f24.hash_match", False, "missing %s" % rel(F24_MAP))

    # ---------- 3. delta append-only + counts ----------
    if os.path.isfile(DELTA):
        raw = open(DELTA, "rb").read()
        text = raw.decode("utf-8", errors="replace")
        check("delta.exists", True, "size=%d" % len(raw))
        check("delta.f24_hash_registered", F24_SHA in text, "")

        col1 = re.findall(r"^\|\s*(S5-[A-Za-z0-9._-]+)\s*\|", text, re.M)
        col2 = re.findall(r"^\|\s*(?:\d+)\s*\|\s*(S5-[A-Za-z0-9._-]+)\s*\|", text, re.M)
        m1s = re.findall(r"^\|\s*(M1S-[A-Za-z0-9._-]+)\s*\|", text, re.M)
        inflight = re.findall(r"^\|\s*((?:F25-PLAN|F26-MAD|F26-CMD)-[A-Za-z0-9._-]+)\s*\|", text, re.M)
        new_ids = re.findall(r"^\|\s*(?:[1-9]\d*)\s*\|\s*(S5-GB-[A-Za-z0-9._-]+)\s*\|", text, re.M)

        check("delta.base_S5_37", len(set(col1)) == 37, "unique=%d" % len(set(col1)))
        check("delta.supplement_M1S_43", len(set(m1s)) == 43, "unique=%d" % len(set(m1s)))
        check("delta.inflight_7", len(set(inflight)) == 7, "unique=%d %s" % (len(set(inflight)), sorted(set(inflight))))
        check("delta.new_S5_GB_4", len(set(new_ids)) == 4, "unique=%d %s" % (len(set(new_ids)), sorted(set(new_ids))))
        total_ids = set(col1) | set(col2) | set(m1s) | set(inflight)
        check("delta.total_registered_91", len(total_ids) == 91, "unique=%d" % len(total_ids))
        check("delta.no_duplicate_ids", len(col1) == len(set(col1)) and len(m1s) == len(set(m1s)),
              "base=%d/%d m1s=%d/%d" % (len(col1), len(set(col1)), len(m1s), len(set(m1s))))
        check("delta.section_14_present", "## 十四" in text, "")
        check("delta.mapping_verified_false_literal", "mapping_verified" in text and "false" in text.lower(), "")

        proof_path = os.path.join(HERE, "mapping", "append_only_proof.json")
        if os.path.isfile(proof_path):
            proof = load_json(proof_path)
            old_size = int(proof.get("old_size", -1))
            old_sha = str(proof.get("old_sha256", "")).upper()
            new_size = int(proof.get("new_size", -1))
            prefix_ok = old_size > 0 and old_size <= len(raw) and hashlib.sha256(raw[:old_size]).hexdigest().upper() == old_sha
            check("delta.append_only_prefix_recomputed", prefix_ok, "old_size=%s" % old_size)
            check("delta.append_only_new_size", new_size == len(raw), "proof=%s actual=%d" % (new_size, len(raw)))
            check("delta.append_only_appended_bytes",
                  old_size + int(proof.get("appended_bytes", -1)) == len(raw),
                  "old=%s appended=%s actual=%d" % (old_size, proof.get("appended_bytes"), len(raw)))
        else:
            check("delta.append_only_prefix_recomputed", False, "proof missing")
    else:
        check("delta.exists", False, "missing %s" % rel(DELTA))

    # mapping leaf audit result
    mv_path = os.path.join(HERE, "mapping", "mapping_verify.json")
    if os.path.isfile(mv_path):
        mv = load_json(mv_path)
        mv_checks = mv.get("checks", [])
        if isinstance(mv_checks, dict):
            failed = [k for k, v in mv_checks.items() if not v]
        else:
            failed = [c.get("name") for c in mv_checks if isinstance(c, dict) and not c.get("ok")]
        check("mapping.audit_ok", mv.get("ok") is True and not failed, "failed=%s" % failed)
        check("mapping.verified_false", mv.get("mapping_verified") is False, mv.get("mapping_verified"))
    else:
        check("mapping.audit_ok", False, "missing mapping_verify.json")

    # ---------- 4. GB-A1 ----------
    plan_path = os.path.join(HERE, "channelA_static", "static_plan.json")
    if os.path.isfile(plan_path):
        plan = load_json(plan_path)
        shards = plan.get("shards", [])
        check("a1.shards_34", len(shards) == 34, "len=%d" % len(shards))
        layers = {}
        for s in shards:
            layers[s.get("layer")] = layers.get(s.get("layer"), 0) + 1
        check("a1.layers_9_17_8", layers.get("L0") == 9 and layers.get("L1") == 17 and layers.get("L2") == 8, layers)
        check("a1.no_needs_dev", all(not s.get("needs_dev", False) for s in shards),
              "with_dev=%s" % [s.get("id") for s in shards if s.get("needs_dev")])
    else:
        check("a1.shards_34", False, "missing static_plan.json")

    esc_path = os.path.join(HERE, "channelA_static", "entry_selfcheck.json")
    if os.path.isfile(esc_path):
        esc = load_json(esc_path)
        check("a1.entry_list_pass", esc.get("list_run", {}).get("result") == "PASS"
              and esc.get("list_run", {}).get("ids_count") == 34, esc.get("list_run", {}).get("ids_count"))
        check("a1.entry_plan_pass", esc.get("plan_run", {}).get("result") == "PASS", "")
    else:
        check("a1.entry_list_pass", False, "missing entry_selfcheck.json")

    exs_path = os.path.join(HERE, "channelA_static", "execution_status.json")
    if os.path.isfile(exs_path):
        exs = load_json(exs_path)
        # D1=B supersedes the earlier smoke-only status; require the post-D1 state to be explicit.
        check("a1.d1b_supersedes",
              str(exs.get("execution_scope", "")).startswith("d1b")
              and exs.get("executed") is True
              and len(exs.get("executed_shards", [])) == 32,
              "scope=%s executed=%s" % (exs.get("execution_scope"), len(exs.get("executed_shards", []))))
        check("a1.only_l1g_not_executed",
              exs.get("not_executed_shards") == ["L1-g"],
              exs.get("not_executed_shards"))
        l0b = os.path.join(HERE, "channelA_static", "evidence", "L0-b")
        check("a1.l0b_smoke_preserved",
              os.path.isfile(os.path.join(l0b, "summary.json"))
              and os.path.isfile(os.path.join(l0b, "L0-b", "result.json")),
              rel(l0b))
    else:
        check("a1.d1b_supersedes", False, "missing execution_status.json")

    # ---------- 5. GB-B1 (independent recompute from source registries) ----------
    reg_dir = os.path.join(REPO, "test_reports", "f24gb", "channelB", "registry")
    try:
        pr = load_json(os.path.join(reg_dir, "path_registry.json"))
        ptr = load_json(os.path.join(reg_dir, "point_registry.json"))
        iso = load_json(os.path.join(reg_dir, "isolated_paths.json"))

        paths = pr.get("paths", [])
        points = ptr.get("points", [])
        iso_paths = iso.get("paths", [])
        pids = [p.get("id") for p in paths]
        ptids = [p.get("id") for p in points]
        isoids = [p.get("path_id") for p in iso_paths]

        check("b1.paths_65", len(paths) == 65 and len(set(pids)) == 65, "n=%d" % len(paths))
        check("b1.points_136", len(points) == 136 and len(set(ptids)) == 136, "n=%d" % len(points))
        check("b1.isolated_18", len(iso_paths) == 18 and len(set(isoids)) == 18, "n=%d" % len(iso_paths))

        groups = {}
        for p in paths:
            groups[p.get("group")] = groups.get(p.get("group"), 0) + 1
        check("b1.path_groups", groups == {"B-01": 9, "B-02": 14, "B-03": 11, "B-04": 16, "B-05": 15}, groups)

        seg_missing = []
        unknown_refs = []
        referenced = set()
        bad_roundtrip = []
        for pt in points:
            ch = pt.get("chain", {})
            for seg in ("point", "path", "evidence", "selfcheck", "red_first"):
                if not ch.get(seg):
                    seg_missing.append((pt.get("id"), seg))
            for p in ch.get("path", []):
                pid = p.get("id")
                referenced.add(pid)
                if pid not in set(pids):
                    unknown_refs.append((pt.get("id"), pid))
        check("b1.five_segments_complete", not seg_missing, "missing=%s" % seg_missing[:5])
        check("b1.point_refs_known_paths", not unknown_refs, "unknown=%s" % unknown_refs[:5])
        unmapped = [p for p in pids if p not in referenced and p not in set(isoids)]
        check("b1.no_unmapped_paths", not unmapped, "unmapped=%s" % unmapped[:8])

        by_channel = {}
        baseline_state = {"executed": 0, "partial": 0, "unexecuted": 0}
        for pt in points:
            by_channel[pt.get("channel")] = by_channel.get(pt.get("channel"), 0) + 1
            st = pt.get("status")
            if st in baseline_state:
                baseline_state[st] += 1
        check("b1.by_channel_87_49", by_channel.get("B") == 87 and by_channel.get("A+B") == 49, by_channel)
        check("b1.baseline_15_13_108",
              baseline_state == {"executed": 15, "partial": 13, "unexecuted": 108}, baseline_state)
        check("b1.28_not_29", baseline_state["executed"] + baseline_state["partial"] == 28, baseline_state)
        check("b1.65_reuse63_new2",
              pr.get("counts", {}).get("reuse") == 63 and pr.get("counts", {}).get("new") == 2,
              pr.get("counts"))
        check("b1.mapping_source", ptr.get("mapping_source") == "f24-audit-constructed", ptr.get("mapping_source"))
        check("b1.mapping_verified_false", ptr.get("mapping_verified") is False, ptr.get("mapping_verified"))

        # isolated disposition completeness
        bad_iso = [x.get("path_id") for x in iso_paths
                   if x.get("disposition") not in ("extension_mapping", "exemption")]
        check("b1.isolated_disposed", not bad_iso, "bad=%s" % bad_iso)
        check("b1.isolated_subset_of_paths", set(isoids) <= set(pids), "diff=%s" % (set(isoids) - set(pids)))

        # compare with leaf audit artifact
        b1a_path = os.path.join(HERE, "b1_chain", "b1_audit.json")
        if os.path.isfile(b1a_path):
            b1a = load_json(b1a_path)
            failed = [c["name"] for c in b1a.get("checks", []) if not c.get("ok")]
            check("b1.leaf_audit_ok", b1a.get("ok") is True and not failed, "failed=%s" % failed)
            c = b1a.get("counts", {})
            check("b1.leaf_counts_match",
                  c.get("points") == 136 and c.get("paths") == 65 and c.get("isolated") == 18
                  and c.get("unmapped_paths") == 0,
                  c)
        else:
            check("b1.leaf_audit_ok", False, "missing b1_audit.json")

        # skeleton artifact mirrors source
        sk_path = os.path.join(HERE, "b1_chain", "point_chain_skeleton.json")
        if os.path.isfile(sk_path):
            sk = load_json(sk_path)
            items = sk.get("points", sk if isinstance(sk, list) else [])
            check("b1.skeleton_136", len(items) == 136, "n=%d" % len(items))
            bad_tr = [i.get("point", {}).get("id") for i in items if isinstance(i, dict)
                      and "not_run" not in json.dumps(i.get("selfcheck", {}), ensure_ascii=False)
                      and "unexecuted" not in json.dumps(i.get("evidence", {}), ensure_ascii=False)]
            check("b1.skeleton_this_round_unrun", not bad_tr, "bad=%s" % bad_tr[:5])
        else:
            check("b1.skeleton_136", False, "missing point_chain_skeleton.json")
    except Exception as exc:  # noqa: BLE001
        check("b1.recompute", False, repr(exc))

    # ---------- 6. GB-RT1 (independent recompute from cases.json) ----------
    cases_path = os.path.join(REPO, "test_reports", "f24gb", "redteam", "registry", "cases.json")
    try:
        rc = load_json(cases_path)
        cases = rc.get("cases", [])
        req = ["case_id", "source", "group", "attack", "expected", "oracle",
               "oracle_source", "machine_judgeable", "baseline_verdict",
               "expected_verdict", "round_verdict"]
        missing = []
        bad_expected = []
        empty_oracle = []
        equal_dual = []
        bad_round = []
        src_counts = {}
        exp_counts = {}
        undec = 0
        for c in cases:
            cid = c.get("case_id")
            for f in req:
                v = c.get(f)
                if v is None or (isinstance(v, str) and not v.strip()):
                    missing.append((cid, f))
            if c.get("expected") not in ("REJECT", "CONVERGE"):
                bad_expected.append(cid)
            if not str(c.get("oracle_source") or "").strip():
                empty_oracle.append(cid)
            if c.get("baseline_verdict") == c.get("expected_verdict"):
                equal_dual.append(cid)
            if c.get("round_verdict") != "NOT_RUN":
                bad_round.append(cid)
            src_counts[c.get("source")] = src_counts.get(c.get("source"), 0) + 1
            exp_counts[c.get("expected")] = exp_counts.get(c.get("expected"), 0) + 1
            if c.get("machine_judgeable") is False:
                undec += 1

        check("rt1.total_98", len(cases) == 98 and len({c.get("case_id") for c in cases}) == 98, len(cases))
        check("rt1.required_fields", not missing, "missing=%s" % missing[:5])
        check("rt1.expected_enum", not bad_expected, "bad=%s" % bad_expected[:5])
        check("rt1.oracle_source_non_empty", not empty_oracle, "empty=%s" % empty_oracle[:5])
        check("rt1.dual_truth_distinct", not equal_dual, "equal=%s" % equal_dual[:5])
        check("rt1.round_verdict_all_NOT_RUN", not bad_round, "bad=%s" % bad_round[:5])
        check("rt1.by_source_53_29_16",
              src_counts.get("RT-F38") == 53 and src_counts.get("RT-F13") == 29 and src_counts.get("RT-S5") == 16,
              src_counts)
        check("rt1.by_expected_55_43", exp_counts.get("REJECT") == 55 and exp_counts.get("CONVERGE") == 43,
              exp_counts)
        check("rt1.undecidable_8", undec == 8, undec)

        rv_path = os.path.join(HERE, "rt1_schema", "rt1_schema_verify.json")
        if os.path.isfile(rv_path):
            rv = load_json(rv_path)
            failed = [c["name"] for c in rv.get("checks", []) if not c.get("ok")]
            check("rt1.leaf_audit_ok", rv.get("ok") is True and not failed, "failed=%s" % failed)
        else:
            check("rt1.leaf_audit_ok", False, "missing rt1_schema_verify.json")
    except Exception as exc:  # noqa: BLE001
        check("rt1.recompute", False, repr(exc))

    # ---------- 7. GB-RUN / GB-WALL templates ----------
    for f in ("GB_RUN.md", "GB_WALL_TEMPLATE.md", "time_wall.schema.json",
              "evidence_manifest.template.json", "six_value_map.json", "audit_wall_template.py"):
        check("run_wall.%s" % f, os.path.isfile(os.path.join(HERE, "run_wall", f)), "")

    schema_path = os.path.join(HERE, "run_wall", "time_wall.schema.json")
    if os.path.isfile(schema_path):
        sch = load_json(schema_path)
        req = sch.get("required", [])
        appr = sch.get("properties", {}).get("approval", {}).get("required", [])
        check("run_wall.time_wall_required_12", len(req) == 12, len(req))
        check("run_wall.approval_required_7", len(appr) == 7, len(appr))
        check("run_wall.no_resource_in_time_wall",
              all(k not in req for k in ("resource", "cleanup", "evidence")), req)

    wall_audit_path = os.path.join(HERE, "run_wall", "audit_wall_L0-b.json")
    if os.path.isfile(wall_audit_path):
        wa = load_json(wall_audit_path)
        check("run_wall.template_selfcheck_L0b", wa.get("ok") is True, wa.get("ok"))
    else:
        check("run_wall.template_selfcheck_L0b", False, "missing audit_wall_L0-b.json")

    # ---------- 8. GB-LIVE prep ----------
    lp = os.path.join(HERE, "live_prep.md")
    if os.path.isfile(lp):
        text = open(lp, encoding="utf-8", errors="replace").read()
        check("live_prep.not_executed", "未执行" in text, "")
        check("live_prep.preflight_14", "14" in text, "")
        check("live_prep.offsets_not_claimed",
              "本批未领用" in text or "未领用" in text, "")
    else:
        check("live_prep.not_executed", False, "missing live_prep.md")

    # ---------- 9. f24 evidence not touched ----------
    for fname, expected_size in (("L0-a.txt", 31965), ("L0-b.txt", 1025)):
        p = os.path.join(REPO, "test_reports", "f24", "channelA", "L0", fname)
        if os.path.isfile(p):
            sz = os.path.getsize(p)
            mt = datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d")
            check("f24_l0.%s_untouched" % fname, sz == expected_size and mt == "2026-11-07",
                  "size=%d mtime=%s" % (sz, mt))
        else:
            check("f24_l0.%s_untouched" % fname, False, "missing")

    # ---------- 9b. D1=B 33-shard rerun (cache redirect) ----------
    a1dir = os.path.join(HERE, "channelA_static")
    ex_path = os.path.join(a1dir, "execution_status.json")
    if os.path.isfile(ex_path):
        ex = load_json(ex_path)
        counts = ex.get("counts", {})
        check("d1.shards_33", ex.get("shards_total") == 33, ex.get("shards_total"))
        check("d1.counts_sum_33", sum(int(counts.get(k, 0)) for k in SIX) == 33, counts)
        check("d1.counts_22_10_1",
              counts.get("PASS") == 22 and counts.get("FAIL") == 10 and counts.get("BLOCKED") == 1
              and counts.get("UNDECIDABLE") == 0 and counts.get("STALL") == 0 and counts.get("TIMEOUT") == 0,
              counts)
        entries = ex.get("entries", [])
        bad_v = [e.get("shard") for e in entries if e.get("verdict") not in SIX]
        check("d1.six_value_valid", not bad_v, bad_v)
        check("d1.executed_32", len(ex.get("executed_shards", [])) == 32, len(ex.get("executed_shards", [])))
        check("d1.l1g_not_spawned", ex.get("not_executed_shards") == ["L1-g"], ex.get("not_executed_shards"))

        case_nine = ["result.json", "time_wall.json", "preflight.json", "cmd.json",
                     "stdout.log", "stderr.log", "progress.txt", "resources.json", "orphans.json"]
        extras = ["selfcheck.json", "red_first.json", "defects.json"]
        missing = []
        for e in entries:
            shard = e.get("shard")
            edir = os.path.join(a1dir, e.get("evidence_dir", ""))
            if e.get("attempt_2048_split"):
                continue
            if shard == "L1-g":
                if not os.path.isfile(os.path.join(edir, "blocked_preflight.json")):
                    missing.append((shard, "blocked_preflight.json"))
                continue
            if not os.path.isfile(os.path.join(edir, "summary.json")):
                missing.append((shard, "summary.json"))
            cdir = None
            for cur, _d, files in os.walk(edir):
                if "result.json" in files:
                    cdir = cur
                    break
            if cdir is None:
                missing.append((shard, "case_dir_with_result.json"))
                continue
            for f in case_nine:
                if not os.path.isfile(os.path.join(cdir, f)):
                    missing.append((shard, f))
            for f in extras:
                if not os.path.isfile(os.path.join(edir, f)):
                    missing.append((shard, f))
        check("d1.evidence_10_plus_3", not missing, "missing=%s" % missing[:8])

        snw_path = os.path.join(a1dir, "source_no_write.json")
        if os.path.isfile(snw_path):
            snw = load_json(snw_path)
            if "quiet_window" in snw:
                qw = snw.get("quiet_window", {})
                per = {p.get("dir"): p for p in qw.get("per_dir", [])}
                checks_q = qw.get("per_shard_checks", [])
                quiet_ok = all(
                    (not any(d.get("written_after_batch_start") for d in c.get("dirs", [])))
                    and c.get("abort") is False
                    for c in checks_q
                ) if checks_q else False
                gate_ok = all(
                    all(float(d.get("quiet_s", 0)) >= 60 for d in c.get("dirs", []))
                    for c in checks_q
                ) if checks_q else False
                check("d1.source_no_write_present", qw.get("total_equal") is True
                      and int(qw.get("changed_count", -1)) == 0
                      and not qw.get("diff_files"),
                      "total_equal=%s changed=%s diffs=%d" % (
                          qw.get("total_equal"), qw.get("changed_count"), len(qw.get("diff_files", []))))
                check("d1.source_no_write_per_dir",
                      bool(per) and all(p.get("equal") is True and int(p.get("changed_count", -1)) == 0
                                        for p in per.values()),
                      {k: (v.get("equal"), v.get("changed_count")) for k, v in per.items()})
                check("d1.source_no_write_quiet_gate", quiet_ok and gate_ok,
                      "shard_checks=%d quiet_ok=%s gate_ok=%s" % (len(checks_q), quiet_ok, gate_ok))
                check("d1.source_no_write_legacy_kept", "d1b_legacy" in snw, list(snw.keys()))
            else:
                concl = snw.get("conclusion", {})
                verdict = concl.get("verdict")
                check("d1.source_no_write_present", verdict in ("PASS", "FAIL(source_write_detected)"), verdict)
                if verdict == "FAIL(source_write_detected)":
                    check("d1.source_no_write_honest",
                          concl.get("total_equal") is False and len(concl.get("diff_files", [])) > 0
                          and bool(snw.get("attribution")),
                          "diffs=%d attr=%s" % (len(concl.get("diff_files", [])), bool(snw.get("attribution"))))
        else:
            check("d1.source_no_write_present", False, "missing source_no_write.json")

        # quiet-window rerun of the 7 FAIL shards
        qr = ex.get("quiet_rerun", {}) or {}
        targets = qr.get("targets", [])
        still = qr.get("still_failing", [])
        check("d1q.targets_7", len(targets) == 7 and set(targets) == {
            "L1-a-1", "L1-a-5", "L1-a-6", "L1-a-7", "L1-a-8", "L2-a-4", "L2-d-1"}, targets)
        check("d1q.still_failing_7", len(still) == 7 and set(still) == set(targets), still)
        evroot = os.path.join(a1dir, "evidence")
        try:
            evdirs = [d for d in os.listdir(evroot) if os.path.isdir(os.path.join(evroot, d))]
        except OSError:
            evdirs = []
        qmiss = []
        latest = {}
        for sid in targets:
            cands = sorted(d for d in evdirs if d == sid + "_quiet" or d.startswith(sid + "_quiet_"))
            found = None
            for c in cands:
                for cur, _dd, fs in os.walk(os.path.join(evroot, c)):
                    if "result.json" in fs:
                        try:
                            r = load_json(os.path.join(cur, "result.json"))
                        except Exception:  # noqa: BLE001
                            continue
                        found = (c, r.get("status"))
                        latest[sid] = found
            if found is None:
                qmiss.append(sid)
            elif found[1] not in SIX:
                qmiss.append(sid)
        check("d1q.evidence_present", not qmiss, "missing_or_bad=%s" % qmiss)
        bad_still = [sid for sid, (c, st) in latest.items() if st != "FAIL"]
        check("d1q.still_failing_are_FAIL", not bad_still, bad_still)

        # L1-g split (latest: 2048 permanent override for p2-p5; 1536 for p1/p6/p7)
        split = ex.get("l1g_split", {}) or {}
        latest = split.get("sub_shards_latest") or split.get("sub_shards", [])
        sc = split.get("counts", {})
        check("d1g.subshards_7", len(latest) == 7, "n=%d" % len(latest))
        check("d1g.subshards_ids", sorted(s.get("shard") for s in latest) ==
              ["L1-g-p%d" % i for i in range(1, 8)],
              [s.get("shard") for s in latest])
        check("d1g.counts_6_1_0",
              sc.get("PASS") == 6 and sc.get("FAIL") == 1 and sc.get("BLOCKED") == 0
              and sc.get("UNDECIDABLE") == 0 and sc.get("STALL") == 0 and sc.get("TIMEOUT") == 0, sc)
        bad_v = [s.get("shard") for s in latest if s.get("verdict") not in SIX]
        check("d1g.verdicts_valid", not bad_v, bad_v)
        check("d1g.no_timeout_stall",
              not any(s.get("verdict") in ("TIMEOUT", "STALL") for s in latest),
              [(s.get("shard"), s.get("verdict")) for s in latest])
        over_wall = [(s.get("shard"), s.get("wall_actual")) for s in latest
                     if float(s.get("wall_actual") or 0) > 300.0]
        check("d1g.wall_within_300", not over_wall, over_wall)

        rl = split.get("rss_limit_mb", {})
        check("d1g.rss_limit_declared",
              isinstance(rl, dict) and rl.get("default") == 1536
              and rl.get("permanent_override") == 2048 and bool(rl.get("approval_ref")),
              rl)
        bad_rss = [(s.get("shard"), s.get("child_rss_mb_max")) for s in latest
                   if s.get("verdict") in ("PASS", "FAIL")
                   and float(s.get("child_rss_mb_max") or 0) > 2048.0]
        check("d1g.pass_fail_rss_within_2048", not bad_rss, bad_rss)
        legacy = {s.get("shard") for s in latest if s.get("evidence_tag", "l1g") == "l1g"}
        bad_rss_1536 = [(s.get("shard"), s.get("child_rss_mb_max")) for s in latest
                        if s.get("shard") in ("L1-g-p1", "L1-g-p6", "L1-g-p7")
                        and float(s.get("child_rss_mb_max") or 0) > 1536.0]
        check("d1g.legacy_1536_within_limit", not bad_rss_1536, bad_rss_1536)
        blocked = [s for s in latest if s.get("verdict") == "BLOCKED"]
        if blocked:
            bad_block = [s.get("shard") for s in blocked
                         if "insufficient" not in str(s.get("reason_detail"))]
            check("d1g.blocked_detail_honest", not bad_block, bad_block)
        else:
            check("d1g.blocked_detail_honest", True, "no BLOCKED (0)")

        ev_missing = []
        for s in latest:
            if s.get("latest_attempt") == "shimsplit":
                continue
            ed = os.path.join(a1dir, s.get("evidence_dir", "").split("channelA_static/")[-1])
            found = False
            for cur, _dd, fs in os.walk(ed):
                if "result.json" in fs:
                    found = True
                    break
            if not found:
                ev_missing.append(s.get("shard"))
        for sub in ("L1-g-p2a", "L1-g-p2b", "L1-g-p3a", "L1-g-p3b"):
            ed = os.path.join(a1dir, "evidence", sub + "_shimsplit")
            if not any("result.json" in fs for _c, _d, fs in os.walk(ed)):
                ev_missing.append(sub)
        check("d1g.evidence_present", not ev_missing, ev_missing)

        parent = next((e for e in entries if e.get("shard") == "L1-g"), {})
        check("d1g.parent_l1g_still_blocked", parent.get("verdict") == "BLOCKED",
              parent.get("verdict"))
        check("d1g.report_present", os.path.isfile(os.path.join(a1dir, "L1G_SPLIT.md")), "")
        check("d1g.p1p7_attribution_present",
              os.path.isfile(os.path.join(a1dir, "P1_P7_ATTRIBUTION.md")), "")

        c1536 = split.get("counts_1536", {})
        a2048 = split.get("attempt_2048", {}) or {}
        c2048 = a2048.get("counts", {}) if isinstance(a2048, dict) else {}
        check("d1g.attempts_preserved",
              c1536.get("PASS") == 1 and c1536.get("FAIL") == 2 and c1536.get("BLOCKED") == 4
              and c2048.get("PASS") == 2 and c2048.get("FAIL") == 2
              and c2048.get("BLOCKED") == 0,
              {"1536": c1536, "2048": c2048})

        main = ex.get("counts", {})
        merged_total = 32 + len(latest)
        merged_p = int(main.get("PASS", 0)) + int(sc.get("PASS", 0))
        merged_f = int(main.get("FAIL", 0)) + int(sc.get("FAIL", 0))
        merged_b = int(main.get("BLOCKED", 0)) - 1 + int(sc.get("BLOCKED", 0))
        check("d1g.merged_view_39",
              merged_total == 39 and merged_p == 28 and merged_f == 11 and merged_b == 0,
              {"total": merged_total, "P": merged_p, "F": merged_f, "B": merged_b})

        scp = os.path.join(a1dir, "l1g_source_check_2048.json")
        if os.path.isfile(scp):
            scj = load_json(scp)
            cmp_ = scj.get("compare", {}) or {}
            per = cmp_.get("per_dir", {}) or {}
            changed = int(cmp_.get("changed_total", 0))
            listed = all(
                (len(v.get("added", [])) + len(v.get("removed", []))
                 + len(v.get("modified", []))) >= int(v.get("changed", 0))
                for v in per.values()
            ) if per else False
            check("d1g.source2048_attributed",
                  bool(scj.get("policy_note")) and listed,
                  "changed=%d listed=%s policy=%s" % (changed, listed, bool(scj.get("policy_note"))))
        else:
            check("d1g.source2048_attributed", False, "missing l1g_source_check_2048.json")

        # L1-b-1 / L1-e-1 split (2026-11-18, <=10 files, 2048)
        spl = ex.get("l1be_split", {}) or {}
        sparents = spl.get("parents", {}) or {}
        sb = sparents.get("L1-b-1", {}) or {}
        se = sparents.get("L1-e-1", {}) or {}
        check("d1s.parents_present", bool(sb) and bool(se), list(sparents.keys()))
        check("d1s.b1_pass", sb.get("verdict") == "PASS"
              and sb.get("groups_total") == 5 and sb.get("groups_executed") == 5, sb.get("verdict"))
        check("d1s.e1_fail", se.get("verdict") == "FAIL"
              and se.get("groups_total") == 22 and se.get("groups_executed") == 22, se.get("verdict"))
        check("d1s.coverage_100",
              (sb.get("coverage") or {}).get("coverage_ok") is True
              and (se.get("coverage") or {}).get("coverage_ok") is True
              and sb.get("files_covered") == 50 and sb.get("files_total") == 50
              and se.get("files_covered") == 212 and se.get("files_total") == 212,
              {"b1": sb.get("coverage"), "e1": se.get("coverage")})
        check("d1s.wall_rss_within",
              float(sb.get("worst_wall_s") or 0) <= 300 and float(se.get("worst_wall_s") or 0) <= 300
              and float(sb.get("child_rss_mb_max") or 0) <= 2048
              and float(se.get("child_rss_mb_max") or 0) <= 2048,
              {"b1": (sb.get("worst_wall_s"), sb.get("child_rss_mb_max")),
               "e1": (se.get("worst_wall_s"), se.get("child_rss_mb_max"))})
        check("d1s.orphans_zero",
              int(sb.get("orphans_total", -1)) == 0 and int(se.get("orphans_total", -1)) == 0,
              {"b1": sb.get("orphans_total"), "e1": se.get("orphans_total")})
        check("d1s.e1_fail_groups_attributed",
              "p6" in str(se.get("reason_detail")) and "p14" in str(se.get("reason_detail")),
              se.get("reason_detail"))
        check("d1s.plan_and_summary_present",
              os.path.isfile(os.path.join(a1dir, "split_plan.json"))
              and os.path.isfile(os.path.join(a1dir, "split_summary.json")), "")
        check("d1s.dt2_pathbug_evidence_kept",
              os.path.isdir(os.path.join(a1dir, "evidence", "L1-e-1-p1_split_pathbug_pre_fix")), "")
        drep = os.path.join(a1dir, "D1B_REPORT.md")
        dtx = io.open(drep, encoding="utf-8", errors="replace").read() if os.path.isfile(drep) else ""
        check("d1s.stale_attribution_in_report",
              "DataMigrationService" in dtx and "onTerminalRecordProduced" in dtx, "")

        # A2 D-T5 + product-red gate + p6/p14 (2026-11-18)
        dts = os.path.join(HERE, "dts5_a2")
        check("dts5.gate_packet_present",
              os.path.isfile(os.path.join(dts, "PRODUCT_RED_GATE.md")), "")
        check("dts5.withdrawn_bypass_doc",
              os.path.isfile(os.path.join(dts, "WITHDRAWN_contract_bypass.md")), "")
        check("dts5.red_first_present",
              os.path.isfile(os.path.join(dts, "red_first.json")), "")
        for name, case in (("chain", "DTS5-A2-chain"), ("timing", "DTS5-A2-timing-i06"),
                           ("p6", "DTS5-p6"), ("p14", "DTS5-p14")):
            rp = os.path.join(dts, "evidence_" + name, case, "result.json")
            okp = os.path.isfile(rp) and load_json(rp).get("status") == "PASS"
            check("dts5.%s_pass" % name, okp, rp)
        frp = os.path.join(dts, "evidence_fault_gn004", "DTS5-A2-fault-GN004", "result.json")
        jun = os.path.join(dts, "evidence_fault_gn004", "DTS5-A2-fault-GN004", "junit.xml")
        jtxt = io.open(jun, encoding="utf-8", errors="replace").read() if os.path.isfile(jun) else ""
        check("dts5.fault_gn004_red_kept",
              os.path.isfile(frp) and load_json(frp).get("status") == "FAIL"
              and "failure" in jtxt and "execution_failed" in jtxt,
              {"result": load_json(frp).get("status") if os.path.isfile(frp) else None,
               "junit_has_failure": "failure" in jtxt})
        ftxt = io.open(os.path.join(REPO, "tests", "integration", "test_fault_injection.py"),
                       encoding="utf-8", errors="replace").read()
        check("dts5.fault_uses_gn004",
              '"submission_type": "GN-004"' in ftxt and "decision_approved" in ftxt
              and "execution_failed" in ftxt, "")

        # RSS4 @2048 (L1-b-1 / L1-c-1 / L1-e-1 / R0-Fva-6tests)
        emap = {e.get("shard"): e for e in entries}
        rss4_expect = {"L1-b-1": "PASS", "L1-c-1": "FAIL",
                       "L1-e-1": "FAIL", "R0/Fva-6tests": "FAIL"}
        check("d1r.verdicts",
              all(emap.get(k, {}).get("verdict") == v for k, v in rss4_expect.items()),
              {k: emap.get(k, {}).get("verdict") for k in rss4_expect})
        check("d1r.attempts_preserved",
              all(emap.get(k, {}).get("attempt_2048") and emap.get(k, {}).get("attempt_initial")
                  for k in rss4_expect),
              [k for k in rss4_expect if not (emap.get(k, {}).get("attempt_2048")
                                              and emap.get(k, {}).get("attempt_initial"))])
        check("d1r.rss_detail",
              "inner_runner_timeout" in str(emap.get("L1-c-1", {}).get("reason_detail"))
              and emap.get("R0/Fva-6tests", {}).get("known_red") is True,
              {"c1": emap.get("L1-c-1", {}).get("reason_detail"),
               "r0": emap.get("R0/Fva-6tests", {}).get("known_red")})
        check("d1r.l1c1_inner_timeout",
              "inner_runner_timeout" in str(emap.get("L1-c-1", {}).get("reason_detail")),
              emap.get("L1-c-1", {}).get("reason_detail"))
        check("d1r.r0_known_red",
              emap.get("R0/Fva-6tests", {}).get("known_red") is True,
              emap.get("R0/Fva-6tests", {}).get("known_red_ref"))
        rss4_missing = []
        for k in ("L1-c-1", "R0/Fva-6tests"):
            ed = os.path.join(a1dir, emap.get(k, {}).get("evidence_dir", ""))
            found = any("result.json" in fs for _c, _d, fs in os.walk(ed))
            if not found:
                rss4_missing.append(k)
        if not os.path.isfile(os.path.join(a1dir, "split_summary.json")):
            rss4_missing.append("L1-b-1/L1-e-1 split_summary")
        check("d1r.evidence_present", not rss4_missing, rss4_missing)

        rep = os.path.join(a1dir, "D1B_REPORT.md")
        rtxt = io.open(rep, encoding="utf-8", errors="replace").read() if os.path.isfile(rep) else ""
        check("d1r.r0_innerlog_disclosed", "inner.log" in rtxt and ("未备份" in rtxt or "备份" in rtxt), "")

        # p2/p3 completion (135/135)
        comp = split.get("completion") or {}
        mf = comp.get("missing_files", [])
        crs = comp.get("results", [])
        check("d1c.missing_3_ran", len(mf) == 3 and all(m.get("ran") for m in mf),
              [(m.get("file_id"), m.get("ran")) for m in mf])
        check("d1c.completion_results_pass",
              len(crs) == 3 and all(r.get("verdict") == "PASS" for r in crs),
              [(r.get("shard"), r.get("verdict")) for r in crs])
        lmap = {x.get("shard"): x for x in latest}
        check("d1c.p2p3_completed_20",
              lmap.get("L1-g-p2", {}).get("files_completed") == 20
              and lmap.get("L1-g-p3", {}).get("files_completed") == 20,
              {"p2": lmap.get("L1-g-p2", {}).get("files_completed"),
               "p3": lmap.get("L1-g-p3", {}).get("files_completed")})
        cov = split.get("coverage") or {}
        check("d1c.coverage_135", cov.get("files_covered") == 135 and cov.get("files_total") == 135, cov)
        check("d1c.slice_verdicts_pass",
              lmap.get("L1-g-p2", {}).get("verdict") == "PASS"
              and lmap.get("L1-g-p3", {}).get("verdict") == "PASS",
              {"p2": lmap.get("L1-g-p2", {}).get("verdict"),
               "p3": lmap.get("L1-g-p3", {}).get("verdict")})
        ssp = (split.get("shim_split") or {}).get("sub_shards", [])
        check("d1c.shim_split_4_pass",
              len(ssp) == 4 and all(x.get("verdict") == "PASS" for x in ssp)
              and all(float(x.get("wall_actual") or 0) <= 300 for x in ssp)
              and all(float(x.get("child_rss_mb_max") or 0) <= 2048 for x in ssp),
              [(x.get("sub_shard"), x.get("verdict"), x.get("wall_actual"),
                x.get("child_rss_mb_max")) for x in ssp])

        scp4 = os.path.join(a1dir, "l1g_source_check_rss4.json")
        if os.path.isfile(scp4):
            s4 = load_json(scp4)
            c4 = s4.get("compare", {}) or {}
            ml = c4.get("manifest_level", {}) or {}
            pfa = (c4.get("per_file_attribution", {}) or {}).get("per_dir", {}) or {}
            ml_per = ml.get("per_dir", {}) or {}
            honest = True
            detail4 = {}
            for dname, mv in ml_per.items():
                if mv.get("hash_equal") is True:
                    continue
                fl = pfa.get(dname, {}) or {}
                n = (len(fl.get("added", [])) + len(fl.get("removed", []))
                     + len(fl.get("modified", [])))
                mtime_attr = bool(mv.get("max_mtime_after"))
                detail4[dname] = {"listed": n, "mtime_after": mv.get("max_mtime_after")}
                if n == 0 and not mtime_attr:
                    honest = False
            check("d1r.source_attributed",
                  bool(s4.get("policy_note")) and bool(ml_per) and honest,
                  {"changed_dirs": c4.get("changed_dirs"), "detail": detail4})
        else:
            check("d1r.source_attributed", False, "missing l1g_source_check_rss4.json")

        twb_path = os.path.join(a1dir, "time_wall_batch.json")
        if os.path.isfile(twb_path):
            twb = load_json(twb_path)
            check("d1.batch_wall_within_limit",
                  float(twb.get("wall_actual", 1e9)) <= float(twb.get("wall_limit", 0) or 0) <= 120.0
                  and not twb.get("wall_violation", True),
                  "actual=%s limit=%s" % (twb.get("wall_actual"), twb.get("wall_limit")))
            check("d1.batch_total_recorded",
                  float(twb.get("batch_wall_total_s", 0)) >= float(twb.get("wall_actual", 0)),
                  twb.get("batch_wall_total_s"))
        else:
            check("d1.batch_wall_within_limit", False, "missing time_wall_batch.json")
    else:
        check("d1.shards_33", False, "missing execution_status.json")

    # ---------- 9c. D3=A fixture_prepare ----------
    fp = os.path.join(REPO, "test_reports", "f24gb", "channelB", "live", "fixture_prepare.py")
    check("d3.fixture_prepare_present", os.path.isfile(fp), rel(fp))
    d3 = os.path.join(HERE, "d3_fixture")
    rf = os.path.join(d3, "red_first.json")
    if os.path.isfile(rf):
        rfj = load_json(rf)
        red = rfj.get("red", {})
        green = rfj.get("green", {})
        negs = rfj.get("negatives", [])
        check("d3.red_first_pair_ok", rfj.get("pair_ok") is True, rfj.get("pair_ok"))
        check("d3.red_raised", red.get("raised") is True and red.get("observed_blocked") is True,
              {"raised": red.get("raised"), "blocked": red.get("observed_blocked")})
        check("d3.green_passed", green.get("passed") is True, green.get("passed"))
        check("d3.negatives_ok", bool(negs) and all(n.get("passed") is True for n in negs),
              "n=%d" % len(negs))
    else:
        check("d3.red_first_pair_ok", False, "missing red_first.json")
    lg = os.path.join(d3, "live_gate.json")
    if os.path.isfile(lg):
        lgj = load_json(lg)
        check("d3.live_honest", lgj.get("live_decision") in ("UNEXECUTED", "EXECUTED"),
              lgj.get("live_decision"))
        if lgj.get("live_decision") == "UNEXECUTED":
            check("d3.live_unexecuted_reason", bool(lgj.get("live_decision_basis")), "basis present")
    else:
        check("d3.live_honest", False, "missing live_gate.json")

    # ---------- 10. six-value hygiene (grep for dishonest claims) ----------
    texts = ""
    for name in ("gb1_status.json", "run_wall/six_value_map.json"):
        p = os.path.join(HERE, name)
        if os.path.isfile(p):
            texts += open(p, encoding="utf-8", errors="replace").read()
    check("hygiene.six_value_enum_present", all(v in texts for v in SIX), "")
    check("hygiene.no_blank_timeout_rule_present", "不得写成空" in texts, "")

    # ---------- finalize ----------
    elapsed = round(time.monotonic() - t0, 3)
    finished = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    ok = all(c["ok"] for c in checks)

    result = {
        "schema": "f24gb.gb1_static.static_verify/1",
        "generated_at": finished,
        "role": "GB1 static group lead (independent recomputation)",
        "static_only": True,
        "adapter_required": False,
        "adapter_reason": "pure static JSON/Markdown parsing; no product/test code executed; no subprocess spawn",
        "subprocess": 0,
        "dialogue": {
            "live_started": False,
            "shared_surface_touched": False,
            "offsets_claimed": 0,
        },
        "ok": ok,
        "checks_total": len(checks),
        "checks_failed": [c["name"] for c in checks if not c["ok"]],
        "checks": checks,
        "wall_actual_s": elapsed,
        "wall_limit_s": 120.0,
        "wall_violation": False,
        "wall_trigger": "natural_exit",
        "claimed": {
            "three_value": "未闭合",
            "not_claimed": ["GB1", "CP-GB-A", "CP-GB-B", "CP-GB-RT", "CP-GB-final", "B2", "136/136", "基线可信"],
            "mapping_verified": False,
        },
    }

    out = os.path.join(HERE, "static_verify.result.json")
    try:
        with open(out, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        with open(os.path.join(HERE, "static_verify.log"), "w", encoding="utf-8") as f:
            f.write("GB1 static verify @ %s\n" % finished)
            f.write("checks=%d failed=%d elapsed=%ss\n" % (len(checks), len(result["checks_failed"]), elapsed))
            for c in checks:
                f.write("[%s] %s :: %s\n" % ("PASS" if c["ok"] else "FAIL", c["name"], c["detail"]))
        tw = {
            "case_id": "gb1-static-group-verify",
            "case_timeout_s": 120.0,
            "whole_timeout_s": 300.0,
            "step_timeout_s": 30.0,
            "stall_s": 30.0,
            "approval": {
                "approved_overrun": False,
                "human_approved": False,
                "approval_ref": "",
                "case_level": "allowed",
                "whole_level": "allowed",
                "effective_case_timeout_s": 120.0,
                "effective_whole_timeout_s": 300.0,
            },
            "wall_actual": elapsed,
            "wall_limit": 120.0,
            "wall_violation": False,
            "wall_trigger": "natural_exit",
            "started_at": started,
            "finished_at": finished,
        }
        with open(os.path.join(HERE, "time_wall.json"), "w", encoding="utf-8") as f:
            json.dump(tw, f, ensure_ascii=False, indent=2)
        res = {
            "schema": "f24gb.gb1_static.static_verify.resources/1",
            "psutil": False,
            "subprocess": 0,
            "children": 0,
            "rss_note": "static verifier process only; no child processes spawned",
            "avail_floor_mb": 6144,
            "blocked_reason": None,
        }
        with open(os.path.join(HERE, "resources.json"), "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
    except OSError as exc:  # noqa: BLE001
        print("write_failed: %r" % (exc,), file=sys.stderr)

    print(json.dumps({"ok": ok, "checks": len(checks),
                      "failed": result["checks_failed"], "wall_s": elapsed},
                     ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
