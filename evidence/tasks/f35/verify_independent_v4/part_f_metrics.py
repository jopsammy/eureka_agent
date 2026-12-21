# -*- coding: utf-8 -*-
"""Part F: HTML card dur/peak/rms attrs + ab-meta text vs manifests (all 22)."""
import json, os, re

MODULE = r"D:\eureka_agent\modules\模块15_音景资产"
AUDIO = os.path.join(MODULE, "assets", "audio")
t = open(os.path.join(MODULE, "REVIEW_V4.html"), "r", encoding="utf-8").read()

mans = {
    "V1": json.load(open(os.path.join(AUDIO, "manifest.json"), "r", encoding="utf-8")),
    "V2": json.load(open(os.path.join(AUDIO, "v2", "manifest_v2.json"), "r", encoding="utf-8")),
    "V3": json.load(open(os.path.join(AUDIO, "v3", "manifest_v3.json"), "r", encoding="utf-8")),
    "V4": json.load(open(os.path.join(AUDIO, "v4", "manifest_v4.json"), "r", encoding="utf-8")),
}
by = {v: {r["id"]: r for r in m["sounds"]} for v, m in mans.items()}

# split cards
blocks = re.split(r'<article class="card', t)[1:]
issues = []
checked = 0
per_version_checked = 0

def close(a, b, tol):
    return abs(float(a) - float(b)) <= tol

for blk in blocks:
    # cut at </article>
    card = blk.split("</article>")[0]
    sid = re.search(r'data-sound-id="([^"]+)"', card).group(1)
    for ver in ["V1", "V2", "V3", "V4"]:
        row = by[ver].get(sid)
        if row is None:
            # absent version: card must use a non-numeric placeholder (e.g. em dash), not a value
            d = re.search(r'data-%s-dur="([^"]*)"' % ver.lower(), card)
            if d and re.fullmatch(r'-?[\d.]+', d.group(1).strip()):
                issues.append("%s %s: numeric dur attr present but manifest lacks row (%r)" % (sid, ver, d.group(1)))
            continue
        # data attributes
        d = re.search(r'data-%s-dur="([^"]*)"' % ver.lower(), card)
        pk = re.search(r'data-%s-peak="([^"]*)"' % ver.lower(), card)
        rms = re.search(r'data-%s-rms="([^"]*)"' % ver.lower(), card)
        if not (d and pk and rms):
            issues.append("%s %s: missing data attrs" % (sid, ver)); continue
        per_version_checked += 1
        if not close(d.group(1), row["durationMs"], 0.5):
            issues.append("%s %s dur attr %s != %s" % (sid, ver, d.group(1), row["durationMs"]))
        if not close(pk.group(1), row["peakDbfs"], 0.01):
            issues.append("%s %s peak attr %s != %s" % (sid, ver, pk.group(1), row["peakDbfs"]))
        if not close(rms.group(1), row["rmsDbfs"], 0.01):
            issues.append("%s %s rms attr %s != %s" % (sid, ver, rms.group(1), row["rmsDbfs"]))
        # ab-meta text
        side = re.search(r'<div class="ab-side %s">(.*?)</div>\s*</div>' % ver.lower(), card, re.S)
        if side:
            mt = re.search(r'ab-meta">([^<]*)<', side.group(1))
            if mt:
                txt = mt.group(1)
                m_dur = re.search(r'([\d.]+)\s*ms', txt)
                m_pk = re.search(r'peak\s*(-?[\d.]+)', txt)
                m_rms = re.search(r'RMS\s*(-?[\d.]+)', txt)
                if not m_dur or not close(m_dur.group(1), row["durationMs"], 0.5):
                    issues.append("%s %s ab-meta dur mismatch: %r" % (sid, ver, txt))
                if not m_pk or not close(m_pk.group(1), row["peakDbfs"], 0.01):
                    issues.append("%s %s ab-meta peak mismatch: %r" % (sid, ver, txt))
                if not m_rms or not close(m_rms.group(1), row["rmsDbfs"], 0.01):
                    issues.append("%s %s ab-meta rms mismatch: %r" % (sid, ver, txt))
        checked += 1

print("SOUNDS_CHECKED:", len(blocks))
print("VERSION_ROWS_CHECKED(dp attrs):", per_version_checked)
print("AB_META_SIDES_CHECKED:", checked)
print("ISSUE_COUNT:", len(issues))
for i in issues[:60]:
    print("  ISSUE:", i)

# explicit >=5 sample printout
print("\n=== Sample (first 6 sounds) dur/peak/rms V1..V4 vs manifest ===")
for blk in blocks[:6]:
    card = blk.split("</article>")[0]
    sid = re.search(r'data-sound-id="([^"]+)"', card).group(1)
    line = [sid]
    for ver in ["V1", "V2", "V3", "V4"]:
        row = by[ver].get(sid)
        if row is None:
            line.append("%s=-" % ver); continue
        d = re.search(r'data-%s-dur="([^"]*)"' % ver.lower(), card).group(1)
        pk = re.search(r'data-%s-peak="([^"]*)"' % ver.lower(), card).group(1)
        rms = re.search(r'data-%s-rms="([^"]*)"' % ver.lower(), card).group(1)
        line.append("%s=%s/%s/%s(man %s/%s/%s)" % (ver, d, pk, rms, row["durationMs"], row["peakDbfs"], row["rmsDbfs"]))
    print(" | ".join(line))

print("\nPART_F_VERDICT:", "PASS" if not issues else "FAIL")
