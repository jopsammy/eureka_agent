import os, sys, json, time, subprocess, shutil, hashlib

ENV = dict(os.environ)
ENV.update({"GIT_AUTHOR_NAME": "bench", "GIT_AUTHOR_EMAIL": "bench@example.com",
            "GIT_COMMITTER_NAME": "bench", "GIT_COMMITTER_EMAIL": "bench@example.com"})
OUTDIR = os.path.dirname(os.path.abspath(__file__))
ENV["GIT_CEILING_DIRECTORIES"] = r"D:\eureka_agent\test_reports\investigation\snapshot_algo_20261102\_bench\git"


def run(args, cwd, stdin=None, timeout=150, capture=True, stdout_file=None):
    t0 = time.monotonic()
    try:
        if stdout_file:
            with open(stdout_file, "wb") as fo:
                p = subprocess.run(["git"] + args, cwd=cwd, env=ENV, input=stdin,
                                   stdout=fo, stderr=subprocess.PIPE, timeout=timeout)
        else:
            p = subprocess.run(["git"] + args, cwd=cwd, env=ENV, input=stdin,
                               capture_output=True, timeout=timeout)
        return {"ms": round((time.monotonic() - t0) * 1000, 1), "rc": p.returncode,
                "out": (p.stdout if capture and not stdout_file else b""),
                "err": p.stderr.decode("utf-8", "replace")[-200:]}
    except subprocess.TimeoutExpired:
        return {"ms": round((time.monotonic() - t0) * 1000, 1), "rc": "TIMEOUT", "out": b"", "err": ""}


def tree_and_head(root):
    head = run(["rev-parse", "HEAD"], root)["out"].decode().strip()
    tree = run(["rev-parse", "HEAD^{tree}"], root)["out"].decode().strip()
    return head, tree


def measure_A(root, paths, reps):
    # ensure index == HEAD
    prep = run(["read-tree", "HEAD"], root, timeout=200)
    res = {"prep_read_tree": prep}
    segs = {1: [], 3: [], 10: []}
    for r in range(reps):
        for F in (1, 3, 10):
            tgt = paths[:F]
            for i, p in enumerate(tgt):
                full = os.path.join(root, p.replace("/", os.sep))
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "wb") as f:
                    f.write(("mod-%d-%d-%d\n" % (r, F, i)).encode())
            stdin = ("\n".join(tgt) + "\n").encode()
            t0 = time.monotonic()
            a = run(["add", "--pathspec-from-file=-", "--"], root, stdin=stdin, timeout=150)
            w = run(["write-tree"], root, timeout=200)
            tree = w["out"].decode().strip()
            c = run(["commit-tree", tree, "-p", "HEAD", "-m", "snap"], root, timeout=60)
            commit = c["out"].decode().strip()
            u = run(["update-ref", "refs/heads/snapA", commit], root, timeout=60)
            total = round((time.monotonic() - t0) * 1000, 1)
            segs[F].append({"rep": r, "add_ms": a["ms"], "write_tree_ms": w["ms"],
                            "commit_tree_ms": c["ms"], "update_ref_ms": u["ms"],
                            "total_ms": total, "rcs": [a["rc"], w["rc"], c["rc"], u["rc"]]})
    res["segments"] = segs
    res["median"] = {}
    for F, rows in segs.items():
        for k in ("add_ms", "write_tree_ms", "commit_tree_ms", "update_ref_ms", "total_ms"):
            vals = sorted(x[k] for x in rows)
            res["median"].setdefault(str(F), {})[k] = vals[len(vals) // 2]
    return res


def import_streams(root, streams, reps):
    out = {}
    for F, stream in streams.items():
        rows = []
        for _ in range(reps):
            r = run(["fast-import", "--quiet", "--force"], root, stdin=open(stream, "rb").read(), timeout=150)
            rows.append({"ms": r["ms"], "rc": r["rc"], "err": r["err"]})
        med = sorted(x["ms"] for x in rows)[len(rows) // 2]
        out[str(F)] = {"runs": rows, "median_ms": med}
    return out


def import_once(root, stream):
    return run(["fast-import", "--quiet", "--force"], root, stdin=open(stream, "rb").read(), timeout=150)


def measure_D(root, head, brefs, path_for_D, blobsha):
    res = {}
    for F, ref in brefs.items():
        a = run(["diff", "--name-only", head, ref], root, timeout=150)
        b = run(["diff", "--numstat", head, ref], root, timeout=150)
        res[str(F)] = {"name_only_ms": a["ms"], "numstat_ms": b["ms"],
                       "name_only_rc": a["rc"], "numstat_rc": b["rc"],
                       "changed_lines": len(a["out"].decode("utf-8", "replace").splitlines())}
    # single-file checkout from b100 into worktree
    ref = brefs[100]
    c = run(["checkout", ref, "--", path_for_D], root, timeout=150)
    res["checkout_one"] = {"ms": c["ms"], "rc": c["rc"], "path": path_for_D}
    g = run(["cat-file", "-p", blobsha], root, timeout=60)
    res["cat_file_blob"] = {"ms": g["ms"], "rc": g["rc"], "blob": blobsha}
    return res


def extract_paths(root, ref, paths, dest):
    if os.path.isdir(dest):
        shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest, exist_ok=True)
    stdin = "".join("%s:%s\n" % (ref, p) for p in paths).encode()
    p = subprocess.run(["git", "cat-file", "--batch"], cwd=root, env=ENV, input=stdin,
                       capture_output=True, timeout=150)
    data = p.stdout
    pos = 0
    idx = 0
    out = []
    while pos < len(data) and idx < len(paths):
        nl = data.index(b"\n", pos)
        header = data[pos:nl].decode("utf-8", "replace")
        parts = header.split(" ")
        if len(parts) < 3 or parts[1] == "missing":
            break
        size = int(parts[2])
        body = data[nl + 1: nl + 1 + size]
        pos = nl + 1 + size + 1
        full = os.path.join(dest, paths[idx].replace("/", os.sep))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(body)
        out.append(paths[idx])
        idx += 1
    return out


def measure_E(root, head, brefs, paths, Fs):
    res = {}
    pdir = os.path.join(os.path.dirname(root), "patches")
    os.makedirs(pdir, exist_ok=True)
    for F in Fs:
        ref = brefs[F]
        patch = os.path.join(pdir, "p_%d.patch" % F)
        g = run(["diff", "--binary", head, ref], root, stdout_file=patch, timeout=150)
        work = os.path.join(os.path.dirname(root), "Ework_%d" % F)
        chg = run(["diff", "--name-only", head, ref], root, timeout=150)
        ex_paths = [x for x in chg["out"].decode("utf-8", "replace").splitlines() if x][:F]
        extract_paths(root, ref, ex_paths, work)
        c = run(["-c", "core.autocrlf=false", "apply", "--reverse", "--check", patch], work, timeout=120)
        a = run(["-c", "core.autocrlf=false", "apply", "--reverse", patch], work, timeout=120)
        exp = {}
        lt = run(["ls-tree", "-r", "HEAD", "--"] + ex_paths, root, timeout=120)
        for line in lt["out"].decode("utf-8", "replace").splitlines():
            meta, p = line.split("\t", 1)
            exp[p] = meta.split(" ")[2]
        verified = 0
        for p in ex_paths:
            fp = os.path.join(work, p.replace("/", os.sep))
            try:
                data = open(fp, "rb").read()
                h = hashlib.sha1(b"blob %d\0" % len(data)); h.update(data)
                if h.hexdigest() == exp.get(p):
                    verified += 1
            except OSError:
                pass
        res[str(F)] = {"gen_ms": g["ms"], "gen_rc": g["rc"],
                       "patch_bytes": os.path.getsize(patch),
                       "check_ms": c["ms"], "check_rc": c["rc"],
                       "apply_ms": a["ms"], "apply_rc": a["rc"],
                       "verified": verified, "expected": len(ex_paths),
                       "err": a["err"]}
        shutil.rmtree(work, ignore_errors=True)
    return res


def main():
    cfg = json.loads(open(sys.argv[1], "r", encoding="utf-8-sig").read())
    root = cfg["root"]
    reps = int(cfg.get("reps", 3))
    head, headtree = tree_and_head(root)
    ls = run(["ls-tree", "-r", "--name-only", "-z", "HEAD"], root, timeout=200)
    paths = [p for p in ls["out"].decode("utf-8", "replace").split("\0") if p]
    out = {"root": os.path.basename(root), "n_paths": len(paths), "head": head,
           "head_tree": headtree}
    shutil.rmtree(os.path.join(root, ".git", "fast_import_crash_*"), ignore_errors=True)
    # B + capture brefs
    brefs = {int(k): v for k, v in cfg.get("brefs", {}).items()}
    if cfg.get("variants"):
        out["B"] = import_streams(root, cfg["variants"], reps)
        for F in cfg["variants"]:
            import_once(root, cfg["variants"][F])
            sha = run(["rev-parse", "refs/heads/snap"], root)["out"].decode().strip()
            run(["update-ref", "refs/heads/b%d" % int(F), sha], root)
            brefs[int(F)] = "refs/heads/b%d" % int(F)
        out["brefs"] = {str(k): v for k, v in brefs.items()}
    if cfg.get("incs"):
        out["C"] = import_streams(root, cfg["incs"], reps)
    if cfg.get("do_A"):
        out["A"] = measure_A(root, paths, reps)
        head, headtree = tree_and_head(root)  # HEAD unchanged (snapA only)
    if cfg.get("do_D") and brefs:
        b100 = run(["rev-parse", "refs/heads/b100"], root)["out"].decode().strip()
        chg = run(["diff", "--name-only", head, "refs/heads/b100"], root, timeout=150)
        p = [x for x in chg["out"].decode("utf-8", "replace").splitlines() if x][0]
        blob = run(["rev-parse", "%s:%s" % (b100, p)], root)["out"].decode().strip()
        out["D"] = measure_D(root, head, brefs, p, blob)
    if cfg.get("do_E") and brefs:
        out["E"] = measure_E(root, head, brefs, paths, cfg.get("E_Fs", [1, 10, 100]))
    payload = json.dumps(out, ensure_ascii=False, default=lambda o: o.decode("utf-8", "replace"))
    if cfg.get("out"):
        with open(cfg["out"], "w", encoding="utf-8") as fo:
            fo.write(payload)
    else:
        print(payload)


if __name__ == "__main__":
    main()
