import os, sys, time, json, subprocess, select

DEADLINE = float(os.environ.get("BUILD_DEADLINE", "280"))


def gitenv():
    e = dict(os.environ)
    e.update({"GIT_AUTHOR_NAME": "bench", "GIT_AUTHOR_EMAIL": "bench@example.com",
              "GIT_COMMITTER_NAME": "bench", "GIT_COMMITTER_EMAIL": "bench@example.com"})
    return e


def run(args, cwd, timeout=120):
    return subprocess.run(["git"] + args, cwd=cwd, env=gitenv(),
                          capture_output=True, timeout=timeout)


def iter_files(root):
    for dp, dns, fns in os.walk(root):
        if ".git" in dns:
            dns.remove(".git")
        for fn in fns:
            full = os.path.join(dp, fn)
            rel = os.path.relpath(full, root).replace("\\", "/")
            yield full, rel


def main():
    cfg = json.loads(open(sys.argv[1], "r", encoding="utf-8-sig").read())
    root = str(cfg["root"])
    name = cfg["name"]
    t0 = time.monotonic()
    if not os.path.isdir(os.path.join(root, ".git")):
        run(["init", "-q", "-b", "main"], root)
        run(["config", "core.autocrlf", "false"], root)
        run(["config", "gc.auto", "0"], root)
        run(["config", "core.fsmonitor", "false"], root)
    p = subprocess.Popen(["git", "fast-import", "--quiet"],
                         cwd=root, stdin=subprocess.PIPE,
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    w = p.stdin
    hdr = (b"commit refs/heads/main\n"
           b"author bench <bench@example.com> 1700000000 +0000\n"
           b"committer bench <bench@example.com> 1700000000 +0000\n"
           b"data 8\nbaseline\n")
    w.write(hdr)
    count = 0
    total_bytes = 0
    gen_t0 = time.monotonic()
    for full, rel in iter_files(root):
        if (count & 2047) == 0 and (time.monotonic() - t0) > DEADLINE:
            try:
                w.close()
            except Exception:
                pass
            p.kill()
            print(json.dumps({"name": name, "status": "DEADLINE", "count": count,
                              "elapsed": round(time.monotonic() - t0, 3)}))
            return 3
        with open(full, "rb") as f:
            data = f.read()
        w.write(b"M 100644 inline " + rel.encode("utf-8") + b"\n")
        w.write(b"data %d\n" % len(data))
        w.write(data)
        count += 1
        total_bytes += len(data)
    w.flush()
    gen_elapsed = time.monotonic() - gen_t0
    w.close()
    rc = p.wait(timeout=max(1, DEADLINE - (time.monotonic() - t0)))
    err = p.stderr.read().decode("utf-8", "replace")
    total = time.monotonic() - t0
    out = {"name": name, "status": "OK" if rc == 0 else "FI_FAIL",
           "rc": rc, "files": count, "content_bytes": total_bytes,
           "gen_s": round(gen_elapsed, 3), "total_s": round(total, 3),
           "stderr_tail": err[-500:]}
    if rc == 0:
        r = run(["rev-parse", "HEAD"], root)
        out["head"] = r.stdout.decode().strip()
        r = run(["read-tree", "HEAD"], root)
        out["read_tree_rc"] = r.returncode
        r = run(["ls-files"], root, timeout=290)
        out["tracked_files"] = len(r.stdout.decode("utf-8", "replace").splitlines())
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
