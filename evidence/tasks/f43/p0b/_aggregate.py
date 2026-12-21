# -*- coding: utf-8 -*-
import json, glob, statistics, random, os, math

rows = []
for p in glob.glob(r'D:\eureka_agent\test_reports\f43\p0b\_runs\*\*\case_result.json'):
    j = json.load(open(p, encoding='utf-8'))
    rows.append((p, j.get('status'), j.get('wall_ms'), j.get('launcher_wall_ms')))
rows.sort()
for p, s, w, lw in rows:
    print(os.path.basename(os.path.dirname(p)), s, w)

vals = sorted(w for p, s, w, lw in rows if s == 'PASS' and w is not None)

def nr(v, p):
    k = math.ceil(p / 100 * len(v))
    k = min(max(k, 1), len(v))
    return v[k - 1]

random.seed(42)
meds = []
for _ in range(5000):
    b = [random.choice(vals) for _ in vals]
    meds.append(statistics.median(b))
meds.sort()

out = {
    'n_total': len(rows),
    'n_pass': len(vals),
    'n_fail': len(rows) - len(vals),
    'samples_pass_ms': vals,
    'fail_ms_censored_before_115s': [w for _, s, w, _ in rows if s == 'FAIL'],
    'p50': nr(vals, 50),
    'p95': nr(vals, 95),
    'mean': round(statistics.mean(vals), 1),
    'std': round(statistics.pstdev(vals), 1),
    'bootstrap_ci95_median': [meds[int(0.025 * len(meds))], meds[int(0.975 * len(meds)) - 1]],
}
json.dump(out, open(r'D:\eureka_agent\test_reports\f43\p0b\STEP1_STATS.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print(json.dumps(out, ensure_ascii=False))
