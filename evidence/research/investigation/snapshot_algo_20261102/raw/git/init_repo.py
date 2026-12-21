import os, sys, time, json, subprocess, shutil

DEADLINE = float(os.environ.get("BUILD_DEADLINE", "300"))

GITENV = dict(os.environ)
GITENV.update({
    "GIT_AUTHOR_NAME": "bench", "GIT_AUTHOR_EMAIL": "bench@example.com",
    "GIT_COMMITTER_NAME": "bench", "GIT_COMMITTER_EMAIL": "bench@example.com",
    "GIT_CONFIG_NOSYSTEM": "0",
})


def run(args, cwd, timeout=290):
    t0 = time.monotonic()
    p = subprocess.run(["git"] + args, cwd=cwd, env=GITENV,
                       capture_output=True, timeout=timeout)
    return p.returncode, p.stdout, p.stderr, time.monotonic() - t0


def dsize(root):
    total = 0
    nf = 0
    nd = 0
    for dp, dns, fns in os.walk(root):
        nd += len(dns)
        for fn in fns:
            try:
                total += os.path.getsize(os.path.join(dp, fn))
                nf += 1
            except OSError:
                pass
    return total, nf, nd


def main():
    cfg = json.loads(open(sys.argv[1], "r", encoding="utf-8-sig").read())
    root = cfg["root"]
    repo = os.path.join(root, ".git")
    out = {"name": cfg["name"], "root": root}
    if os.path.isdir(repo):
        out["status"] = "ALREADY_INIT"
    else:
        t0 = time.monotonic()
        rc, so, se, el = run(["init", "-q"], root)
        out["init"] = {"rc": rc, "elapsed": round(el, 3)}
        run(["config", "user.name", "bench"], root)
        run(["config", "user.email", "bench@example.com"], root)
        run(["config", "core.autocrlf", "false"], root)
        run(["config", "gc.auto", "0"], root)
        run(["config", "core.fsmonitor", "false"], root)
        run(["config", "core.untrackedCache", "true"], root)
        rc, so, se, el = run(["add", "-A"], root, timeout=290)
        out["add_all"] = {"rc": rc, "elapsed": round(el, 3),
                          "stderr_tail": se.decode("utf-8", "replace")[-300:]}
        if rc != 0:
            out["status"] = "ADD_FAIL"
            print(json.dumps(out, ensure_ascii=False))
            return 5
        rc, so, se, el = run(["commit", "-q", "-m", "baseline"], root, timeout=290)
        out["commit_baseline"] = {"rc": rc, "elapsed": round(el, 3),
                                  "stderr_tail": se.decode("utf-8", "replace")[-300:]}
        if rc != 0:
            out["status"] = "COMMIT_FAIL"
            print(json.dumps(out, ensure_ascii=False))
            return 5
        out["total_init_s"] = round(time.monotonic() - t0, 3)
    rc, so, se, el = run(["rev-parse", "HEAD"], root)
    out["head"] = so.decode().strip()
    rc, so, se, el = run(["ls-files"], root, timeout=290)
    out["tracked_files"] = len(so.decode("utf-8", "replace").splitlines())
    rc, so, se, el = run(["rev-parse", "--show-object-format"], root)
    out["object_format"] = so.decode().strip()
    t0 = time.monotonic()
    size, nf, nd = dsize(os.path.join(root, ".git"))
    out["git_dir"] = {"files": nf, "dirs": nd, "bytes": size,
                      "walk_s": round(time.monotonic() - t0, 2)}
    # disk usage of worktree excluding .git
    t0 = time.monotonic()
    total = 0; wnf = 0; wnd = 0
    for dp, dns, fns in os.walk(root):
        if ".git" in dns:
            dns.remove(".git")
        wnd += len(dns)
        for fn in fns:
            try:
                total += os.path.getsize(os.path.join(dp, fn)); wnf += 1
            except OSError:
                pass
    out["worktree"] = {"files": wnf, "dirs": wnd, "bytes": total,
                       "walk_s": round(time.monotonic() - t0, 2)}
    out["status"] = "OK"
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
