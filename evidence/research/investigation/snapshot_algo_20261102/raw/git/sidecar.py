import os, sys, json, time, subprocess, threading, queue

ENV = dict(os.environ)
ENV.update({"GIT_AUTHOR_NAME": "bench", "GIT_AUTHOR_EMAIL": "bench@example.com",
            "GIT_COMMITTER_NAME": "bench", "GIT_COMMITTER_EMAIL": "bench@example.com"})
ENV["GIT_CEILING_DIRECTORIES"] = r"D:\eureka_agent\test_reports\investigation\snapshot_algo_20261102\_bench\git"


def git(args, cwd, timeout=120):
    return subprocess.run(["git"] + args, cwd=cwd, env=ENV, capture_output=True, timeout=timeout)


def main():
    cfg = json.loads(open(sys.argv[1], "r", encoding="utf-8-sig").read())
    root = cfg["root"]; F = int(cfg["F"]); reps = int(cfg.get("reps", 5))
    chg = git(["diff", "--name-only", "HEAD", "refs/heads/b%d" % F], root).stdout.decode().splitlines()
    chg = [x for x in chg if x][:F]
    p = subprocess.Popen(["git", "fast-import", "--quiet", "--force"], cwd=root,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, env=ENV)
    q = queue.Queue()

    def reader():
        while True:
            line = p.stdout.readline()
            if not line:
                q.put(None); return
            q.put(line)

    threading.Thread(target=reader, daemon=True).start()

    def send(b):
        p.stdin.write(b); p.stdin.flush()

    def sync(mark, timeout=60):
        send(("get-mark :%d\n" % mark).encode())
        try:
            line = q.get(timeout=timeout)
        except queue.Empty:
            return None
        if line is None:
            return None
        return line.decode("utf-8", "replace").strip()

    out = {"root": os.path.basename(root), "F": F, "paths": len(chg)}
    t0 = time.monotonic()
    with open(cfg["warmup"], "rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            send(chunk)
    send(b"checkpoint\n")
    got = sync(1, 120)
    out["warmup_ms"] = round((time.monotonic() - t0) * 1000, 1)
    out["warmup_sync_sha"] = got
    runs = []
    for r in range(reps):
        data = ("sidecar-%d-%d\n" % (F, r)).encode()
        mark = 1000 + r
        buf = [b"commit refs/heads/inc\n", b"mark :%d\n" % mark,
               b"author bench <bench@example.com> %d +0000\n" % (1700000000 + r),
               b"committer bench <bench@example.com> %d +0000\n" % (1700000000 + r),
               b"data 3\nsc\n", b"from refs/heads/main\n"]
        for path in chg:
            buf.append(b"M 100644 inline " + path.encode() + b"\ndata %d\n" % len(data) + data)
        buf.append(b"checkpoint\n")
        t0 = time.monotonic()
        send(b"".join(buf))
        got = sync(mark, 60)
        runs.append({"ms": round((time.monotonic() - t0) * 1000, 1),
                     "ok": got is not None, "sha": got})
    p.stdin.close()
    try:
        p.wait(timeout=30)
    except subprocess.TimeoutExpired:
        p.kill()
    err = p.stderr.read().decode("utf-8", "replace")[-300:]
    out["runs"] = runs
    out["median_ms"] = sorted(x["ms"] for x in runs)[len(runs) // 2]
    out["stderr_tail"] = err
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
