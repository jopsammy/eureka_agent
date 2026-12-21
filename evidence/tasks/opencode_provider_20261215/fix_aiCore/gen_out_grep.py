import datetime
import os

HERE = os.path.dirname(os.path.abspath(__file__))
root = r"D:\eureka_agent\cherry-studio-v1.9\out\renderer"
tokens = [
    "x-opencode-session",
    "eureka-",
    "opencode-go",
    "https://opencode.ai/zen/go/v1",
]
lines = []
lines.append("OUT_RENDERER_ROOT: " + root)
lines.append("BUILD_LOG: " + os.path.join(HERE, "build_startdev_style.txt"))
renderer_mtime = datetime.datetime.fromtimestamp(os.path.getmtime(root)).strftime("%Y-%m-%d %H:%M:%S")
lines.append(f"OUT_RENDERER_MTIME: {renderer_mtime}")
lines.append("")
for t in tokens:
    tb = t.encode("utf-8")
    files = []
    total = 0
    for dp, _, fns in os.walk(root):
        for fn in fns:
            p = os.path.join(dp, fn)
            try:
                data = open(p, "rb").read()
            except Exception:
                continue
            n = data.count(tb)
            if n:
                total += n
                files.append((p, n))
    lines.append(f"TOKEN: {t} | count={total} | files={len(files)}")
    for p, n in files[:6]:
        lines.append(f"  FILE: {p} | count={n}")
    if files:
        p = files[0][0]
        try:
            text = open(p, "rb").read().decode("utf-8", "replace")
        except Exception:
            text = ""
        samples = []
        idx = 0
        while len(samples) < 2:
            j = text.find(t, idx)
            if j == -1:
                break
            snippet = text[max(0, j - 80) : j + 120].replace("\n", " ")
            samples.append(snippet[:280])
            idx = j + len(t)
        for s in samples:
            lines.append(f"  SAMPLE: {s}")
    lines.append("")
out = os.path.join(HERE, "out_grep_evidence.txt")
open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines[:60]))
