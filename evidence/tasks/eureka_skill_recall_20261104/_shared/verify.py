# -*- coding: utf-8 -*-
import json, io, os, re, hashlib
import yaml

ROOT = r"D:\eureka_agent"
EV = os.path.join(ROOT, "test_reports", "eureka_skill_recall_20261104")
SK = os.path.join(ROOT, ".eureka", "skills")


def parse(md):
    t = io.open(md, encoding="utf-8").read()
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", t, re.S)
    fm = m.group(1)
    body = t[m.end():]
    meta = yaml.safe_load(fm) or {}
    d = meta.get("description", "")
    if not isinstance(d, str):
        d = str(d)
    return meta.get("name", ""), d, hashlib.sha256(body.encode("utf-8")).hexdigest(), t


mapping = {
    "A1": ["kongming-spec-forge", "S0-requirement-closure-structuring",
           "S1-generating-multiple-schemes", "S1-merging-schemes",
           "S2-generating-stable-mocks"],
    "A2": ["S3-topology-based-module-splitting", "S5-multi-evidence-closure",
           "S7-adapting-contract-changes", "S7-scanning-technical-debt",
           "eureka-migration"],
    "B1": ["M1-popper-sword", "M2-popper-sword-coding", "M3-popper-sword-agent"],
    "B2": ["M4-tenstoneheartslaws", "X1-anchor-purification", "X2-acp-skill-creator"],
}
allskills = [s for v in mapping.values() for s in v] + ["G0-zero-mask-meta-discipline-ritual"]
print("total skills under test:", len(allskills))
ok = True
for leaf, skills in mapping.items():
    for s in skills:
        d = os.path.join(EV, leaf, s)
        skmd = os.path.join(SK, s, "SKILL.md")
        bp = os.path.join(d, "baseline_fingerprint.json")
        fp = os.path.join(d, "final_fingerprint.json")
        fr = os.path.join(d, "final_results.json")
        missing = [p for p in (bp, fp, fr, skmd) if not os.path.exists(p)]
        if missing:
            print("MISSING", s, missing)
            ok = False
            continue
        b = json.load(io.open(bp, encoding="utf-8"))
        f = json.load(io.open(fp, encoding="utf-8"))
        r = json.load(io.open(fr, encoding="utf-8"))
        name, desc, bodynow, text = parse(skmd)
        summ = r.get("summary", {})
        body_same = b["body_sha256"] == f["body_sha256"]
        disk_body_ok = bodynow == f["body_sha256"]
        disk_desc_ok = hashlib.sha256(desc.encode("utf-8")).hexdigest() == f["desc_sha256"]
        results_ok = (summ.get("trigger_pass") == summ.get("trigger_total") == 16
                      and summ.get("not_pass") == summ.get("not_total") == 15
                      and not summ.get("failed")
                      and r.get("aborted") is None
                      and r.get("outstanding_runs") == 0)
        flags = []
        if not body_same:
            flags.append("BODY_CHANGED")
        if not disk_body_ok:
            flags.append("DISK_BODY_MISMATCH")
        if not disk_desc_ok:
            flags.append("DISK_DESC_MISMATCH")
        if not results_ok:
            flags.append("FINAL_NOT_31")
        if flags:
            ok = False
        print("%-3s %-42s final %s/%s not %s/%s desc %-4s body %-4s disk_body %-3s disk_desc %-3s %s" % (
            leaf, s, summ.get("trigger_pass"), summ.get("trigger_total"),
            summ.get("not_pass"), summ.get("not_total"),
            "CHG" if b["desc_sha256"] != f["desc_sha256"] else "same",
            "same" if body_same else "CHG",
            "ok" if disk_body_ok else "BAD",
            "ok" if disk_desc_ok else "BAD",
            "OK" if not flags else ",".join(flags)))

# ---- G0 (rename) special verification ----
print("\n---- G0 rename verification ----")


def body_without_title(text):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    body = text[m.end():]
    # drop the first heading line (`# G0-...`) and its following blank line
    lines = body.splitlines(True)
    idx = None
    for i, ln in enumerate(lines):
        if ln.strip():
            idx = i
            break
    if idx is not None and lines[idx].lstrip().startswith("#"):
        del lines[idx]
        if idx < len(lines) and lines[idx].strip() == "":
            del lines[idx]
    return "".join(lines)


g0md = os.path.join(SK, "G0-zero-mask-meta-discipline-ritual", "SKILL.md")
g0base = os.path.join(EV, "g0", "baseline_fingerprint.json")
g0fin = os.path.join(EV, "g0", "final_fingerprint.json")
g0res = os.path.join(EV, "g0", "final_results.json")
g0snap = os.path.join(EV, "g0", "snapshots", "eureka", "SKILL.md")
for p in (g0md, g0base, g0fin, g0res, g0snap):
    if not os.path.exists(p):
        print("MISSING", p)
        ok = False
if all(os.path.exists(p) for p in (g0md, g0base, g0fin, g0res, g0snap)):
    gb = json.load(io.open(g0base, encoding="utf-8"))
    gf = json.load(io.open(g0fin, encoding="utf-8"))
    gr = json.load(io.open(g0res, encoding="utf-8"))
    _, gdesc, _, gtext = parse(g0md)
    _, _, _, btext = parse(g0snap)
    gsumm = gr.get("summary", {})
    g0res_ok = (gsumm.get("trigger_pass") == gsumm.get("trigger_total") == 16
                and gsumm.get("not_pass") == gsumm.get("not_total") == 15
                and not gsumm.get("failed") and gr.get("aborted") is None
                and gr.get("outstanding_runs") == 0)
    body_notitle_now = hashlib.sha256(body_without_title(gtext).encode("utf-8")).hexdigest()
    body_notitle_base = hashlib.sha256(body_without_title(btext).encode("utf-8")).hexdigest()
    print("G0 final 16/16 not 15/15:", g0res_ok)
    print("G0 body-minus-title unchanged:", body_notitle_now == body_notitle_base)
    print("G0 desc changed:", gb["desc_sha256"] != gf["desc_sha256"])
    if not (g0res_ok and body_notitle_now == body_notitle_base):
        ok = False

# G0 alias + length
print("\n---- G0 alias/length ----")
g0md = os.path.join(SK, "G0-zero-mask-meta-discipline-ritual", "SKILL.md")
_, g0desc, _, g0text = parse(g0md)
rawline = re.search(r"^description:.*$", g0text, re.M).group(0)
print("desc_len(parsed)=", len(g0desc), " <=1024:", len(g0desc) <= 1024)
print("raw description line len=", len(rawline), " <=1024:", len(rawline) <= 1024)
for a in ("lelouch", "suzaku", "Zero"):
    print("alias", a, "present:", a in g0desc)
if len(g0desc) > 1024 or len(rawline) > 1024 or any(a not in g0desc for a in ("lelouch", "suzaku", "Zero")):
    ok = False

print("\n---- excluded 3 ----")
for s in ["G1-geass-contract-forge", "G2-homura-agentsmd-forge", "gn004-eurekaspec-review"]:
    p = os.path.join(SK, s, "SKILL.md")
    if not os.path.exists(p):
        print("MISSING", s)
        ok = False
        continue
    name, desc, _ = parse(p)[:3]
    good = desc.strip() in ("-", "")
    print("%-32s description=%r -> %s" % (s, desc, "OK excluded" if good else "NOT EXCLUDED"))
    if not good:
        ok = False

print("\nOVERALL:", "PASS" if ok else "FAIL")
