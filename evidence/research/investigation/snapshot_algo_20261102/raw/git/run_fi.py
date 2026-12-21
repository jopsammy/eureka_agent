import os, sys, json, time, subprocess

ENV = dict(os.environ)
ENV.update({"GIT_AUTHOR_NAME": "bench", "GIT_AUTHOR_EMAIL": "bench@example.com",
            "GIT_COMMITTER_NAME": "bench", "GIT_COMMITTER_EMAIL": "bench@example.com"})


def once(root, stream, timeout, extra):
    t0 = time.monotonic()
    with open(stream, "rb") as fin:
        p = subprocess.run(["git", "fast-import", "--quiet"] + extra, cwd=root,
                           stdin=fin, stdout=subprocess.DEVNULL,
                           stderr=subprocess.PIPE, env=ENV, timeout=timeout)
    return round((time.monotonic() - t0) * 1000, 1), p.returncode, \
        p.stderr.decode("utf-8", "replace")[-200:]


def main():
    cfg = json.loads(open(sys.argv[1], "r", encoding="utf-8-sig").read())
    root = cfg["root"]
    timeout = float(cfg.get("timeout", 290))
    extra = cfg.get("extra", [])
    out = {"root": os.path.basename(root), "stream": os.path.basename(cfg["stream"]),
           "runs": []}
    for _ in range(int(cfg.get("reps", 3))):
        ms, rc, err = once(root, cfg["stream"], timeout, extra)
        out["runs"].append({"ms": ms, "rc": rc, "err": err})
    ms = sorted(r["ms"] for r in out["runs"])
    out["median_ms"] = ms[len(ms) // 2]
    out["min_ms"] = ms[0]
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
