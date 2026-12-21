import os, sys, json, time, subprocess

ENV = dict(os.environ)
ENV.update({"GIT_AUTHOR_NAME": "bench", "GIT_AUTHOR_EMAIL": "bench@example.com",
            "GIT_COMMITTER_NAME": "bench", "GIT_COMMITTER_EMAIL": "bench@example.com"})


def gen(mode, n, sha, path):
    f = open(path, "wb")
    if mode == "mark":
        f.write(b"blob\nmark :1\ndata 1\nx")
    f.write(b"commit refs/heads/mode_test\n")
    f.write(b"author bench <bench@example.com> 1700000000 +0000\n")
    f.write(b"committer bench <bench@example.com> 1700000000 +0000\n")
    f.write(b"data 1\nx")
    for i in range(n):
        p = b"p%07d.dat" % i
        if mode == "sha":
            f.write(b"M 100644 " + sha.encode() + b" " + p + b"\n")
        elif mode == "mark":
            f.write(b"M 100644 :1 " + p + b"\n")
        else:
            f.write(b"M 100644 inline " + p + b"\ndata 1\nx")
    f.close()


def run(root, mode, n, sha):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_m.stream")
    gen(mode, n, sha, path)
    size = os.path.getsize(path)
    t0 = time.monotonic()
    try:
        with open(path, "rb") as fin:
            p = subprocess.run(["git", "fast-import", "--quiet", "--force"],
                               cwd=root, stdin=fin, stdout=subprocess.DEVNULL,
                               stderr=subprocess.PIPE, env=ENV, timeout=120)
        el = time.monotonic() - t0
        return {"mode": mode, "n": n, "rc": p.returncode,
                "elapsed_ms": round(el * 1000, 1), "stream_bytes": size,
                "err": p.stderr.decode("utf-8", "replace")[-200:]}
    except subprocess.TimeoutExpired:
        return {"mode": mode, "n": n, "rc": "TIMEOUT",
                "elapsed_ms": round((time.monotonic() - t0) * 1000, 1),
                "stream_bytes": size}


def main():
    cfg = json.loads(open(sys.argv[1], "r", encoding="utf-8-sig").read())
    out = []
    for mode in cfg["modes"]:
        for n in cfg["ns"]:
            out.append(run(cfg["root"], mode, n, cfg["sha"]))
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
