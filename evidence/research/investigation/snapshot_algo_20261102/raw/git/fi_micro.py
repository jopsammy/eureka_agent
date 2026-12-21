import os, sys, json, time, subprocess

ENV = dict(os.environ)
ENV.update({"GIT_AUTHOR_NAME": "bench", "GIT_AUTHOR_EMAIL": "bench@example.com",
            "GIT_COMMITTER_NAME": "bench", "GIT_COMMITTER_EMAIL": "bench@example.com"})


def run(root, n, sha, ref, timeout=120):
    stream = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_micro.stream")
    with open(stream, "wb") as f:
        f.write(b"commit " + ref.encode() + b"\n")
        f.write(b"author bench <bench@example.com> 1700000000 +0000\n")
        f.write(b"committer bench <bench@example.com> 1700000000 +0000\n")
        f.write(b"data 1\nx\n")
        buf = []
        for i in range(n):
            buf.append(b"M 100644 " + sha.encode() + b" p%07d.dat\n" % i)
            if len(buf) >= 16384:
                f.write(b"".join(buf)); buf = []
        f.write(b"".join(buf))
    size = os.path.getsize(stream)
    t0 = time.monotonic()
    try:
        with open(stream, "rb") as fin:
            p = subprocess.run(["git", "fast-import", "--quiet"], cwd=root,
                               stdin=fin, stdout=subprocess.DEVNULL,
                               stderr=subprocess.PIPE, env=ENV, timeout=timeout)
        el = time.monotonic() - t0
        return {"n": n, "rc": p.returncode, "elapsed_ms": round(el * 1000, 1),
                "stream_bytes": size, "err": p.stderr.decode("utf-8", "replace")[-200:]}
    except subprocess.TimeoutExpired:
        return {"n": n, "rc": "TIMEOUT", "elapsed_ms": round((time.monotonic() - t0) * 1000, 1),
                "stream_bytes": size}


def main():
    cfg = json.loads(open(sys.argv[1], "r", encoding="utf-8-sig").read())
    root = cfg["root"]; sha = cfg["sha"]
    res = []
    for n in cfg["ns"]:
        ref = "refs/heads/micro_%d" % n
        res.append(run(root, n, sha, ref, cfg.get("timeout", 120)))
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
