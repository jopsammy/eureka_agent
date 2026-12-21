import os, sys, json, time
root = sys.argv[1]
t0 = time.monotonic()
total = 0; nf = 0; nd = 0
per = {}
for dp, dns, fns in os.walk(root):
    nd += len(dns)
    rel = os.path.relpath(dp, root)
    top = rel.split(os.sep)[0] if rel != "." else "."
    acc = 0
    for fn in fns:
        try:
            s = os.path.getsize(os.path.join(dp, fn))
        except OSError:
            continue
        acc += s; nf += 1
    total += acc
    per[top] = per.get(top, 0) + acc
print(json.dumps({"root": root, "files": nf, "dirs": nd, "bytes": total,
                  "GB": round(total / (1024 ** 3), 3),
                  "per_top_GB": {k: round(v / (1024 ** 3), 3) for k, v in per.items()},
                  "walk_s": round(time.monotonic() - t0, 2)}))
