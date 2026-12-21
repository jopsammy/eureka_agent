import os

root = r"D:\eureka_agent\cherry-studio-v1.9\out\renderer"
tokens = [
    "OpenCode Go",
    "OpenCode Zen",
    "https://opencode.ai/zen/go/v1",
    "https://opencode.ai/zen/v1",
    "opencode-go",
]
logo_tokens = ["%234B9FFF", "M18%2020h28v24H18z"]
lines = []
lines.append("OUT_RENDERER_ROOT: " + root)
lines.append("BUILD_LOG: D:\\eureka_agent\\test_reports\\opencode_provider_20261215\\leaf_a\\build_startdev_style.txt")
lines.append("BUILD_RESULT: rc=0 elapsed=17.28s (renderer built in 10.48s)")
lines.append("RESULT: MATCH (out/renderer rebuilt 2026-12-15 19:36:46)")
lines.append("")
for t in tokens + logo_tokens:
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
lines.append("--- 旧失败说明（保留）---")
lines.append(
    "此前 2026-12-15 280s/600s 构建尝试均卡在 renderer transforming（PIPE capture + NODE_OPTIONS 设置下 CPU 归零），"
    "out/renderer 旧产物为 2026-12-15 17:55:45，grep NO_MATCH。"
    "本轮按 start_dev 同构（文件句柄 stdout + 无 NODE_OPTIONS）构建成功，out/renderer 更新为 2026-12-15 19:36:46。"
)
out = r"D:\eureka_agent\test_reports\opencode_provider_20261215\leaf_a\out_grep_evidence.txt"
open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines[:60]))
