import os, sys, json, time, subprocess, hashlib, re

ENV = dict(os.environ)
ENV.update({"GIT_AUTHOR_NAME": "bench", "GIT_AUTHOR_EMAIL": "bench@example.com",
            "GIT_COMMITTER_NAME": "bench", "GIT_COMMITTER_EMAIL": "bench@example.com"})


def git(args, cwd, input=None, timeout=290):
    return subprocess.run(["git"] + args, cwd=cwd, env=ENV, input=input,
                          capture_output=True, timeout=timeout)


def blob_sha(data):
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def pool_mapping(root):
    """files named f%07d.dat; content = pool[i % 8] -> 8 blobs."""
    found = {}
    pat = re.compile(r"^f(\d{7})\.dat$")
    for dp, dns, fns in os.walk(root):
        if ".git" in dns:
            dns.remove(".git")
        for fn in fns:
            m = pat.match(fn)
            if m:
                i = int(m.group(1))
                if i < 8 and i not in found:
                    found[i] = os.path.join(dp, fn)
        if len(found) >= 8:
            break
    contents = []
    for i in range(8):
        with open(found[i], "rb") as f:
            contents.append(f.read())
    shas = [blob_sha(c) for c in contents]
    for c in contents:
        git(["hash-object", "-w", "--stdin"], root, input=c)
    return shas


def head_mapping(root):
    p = git(["ls-tree", "-r", "-z", "HEAD"], root)
    out = []
    for rec in p.stdout.split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        mode, typ, sha = meta.split(b" ", 2)
        out.append((path, sha))
    return out


def write_full(path, mapping, ref, n_variants=None):
    """mapping: list of (path_bytes, sha_hex). n_variants: dict F->inline-count"""
    t0 = time.monotonic()
    n = len(mapping)
    # base full
    with open(path, "wb") as f:
        f.write(b"commit " + ref.encode() + b"\n")
        f.write(b"author bench <bench@example.com> 1700000000 +0000\n")
        f.write(b"committer bench <bench@example.com> 1700000000 +0000\n")
        f.write(b"data 8\nbaseline\n")
        buf = []
        for p, sha in mapping:
            buf.append(b"M 100644 " + sha + b" " + p + b"\n")
            if len(buf) >= 8192:
                f.write(b"".join(buf)); buf = []
        f.write(b"".join(buf))
    elapsed = time.monotonic() - t0
    res = {"ref": ref, "entries": n, "bytes": os.path.getsize(path),
           "gen_s": round(elapsed, 3)}
    # variants: replace first F entries with inline changed content
    if n_variants:
        newdata = b"changed-content\n"
        for F, out in n_variants.items():
            t0 = time.monotonic()
            with open(out, "wb") as f:
                f.write(b"commit " + ref.encode() + b"\n")
                f.write(b"author bench <bench@example.com> 1700000000 +0000\n")
                f.write(b"committer bench <bench@example.com> 1700000000 +0000\n")
                f.write(b"data 8\nbaseline\n")
                buf = []
                for idx, (p, sha) in enumerate(mapping):
                    if idx < F:
                        buf.append(b"M 100644 inline " + p + b"\ndata %d\n" % len(newdata) + newdata)
                    else:
                        buf.append(b"M 100644 " + sha + b" " + p + b"\n")
                    if len(buf) >= 8192:
                        f.write(b"".join(buf)); buf = []
                f.write(b"".join(buf))
            res["variant_%d" % F] = {"bytes": os.path.getsize(out),
                                     "gen_s": round(time.monotonic() - t0, 3)}
    return res


def write_inc(path, mapping, F):
    newdata = b"changed-content\n"
    t0 = time.monotonic()
    with open(path, "wb") as f:
        f.write(b"commit refs/heads/inc\n")
        f.write(b"author bench <bench@example.com> 1700000000 +0000\n")
        f.write(b"committer bench <bench@example.com> 1700000000 +0000\n")
        f.write(b"data 12\nincremental\n")
        f.write(b"from refs/heads/main\n")
        for idx in range(F):
            p = mapping[idx][0]
            f.write(b"M 100644 inline " + p + b"\ndata %d\n" % len(newdata) + newdata)
    return {"F": F, "bytes": os.path.getsize(path),
            "gen_s": round(time.monotonic() - t0, 3)}


def main():
    cfg = json.loads(open(sys.argv[1], "r", encoding="utf-8-sig").read())
    root = cfg["root"]
    outdir = cfg["outdir"]
    has_head = os.path.isdir(os.path.join(root, ".git")) and \
        git(["rev-parse", "--verify", "HEAD"], root).returncode == 0
    t0 = time.monotonic()
    if has_head:
        mapping = head_mapping(root)
        mode = "head"
    else:
        shas = pool_mapping(root)
        mapping = None  # built below while walking
        mode = "pool"
    out = {"root": root, "mode": mode}
    if mode == "head":
        out["mapping_s"] = round(time.monotonic() - t0, 3)
        out["full"] = write_full(os.path.join(outdir, cfg["full"]), mapping,
                                 cfg["ref"], cfg.get("variants"))
        if cfg.get("incs"):
            out["incs"] = [write_inc(os.path.join(outdir, v), mapping, F)
                           for F, v in cfg["incs"].items()]
        out["n_entries"] = len(mapping)
    else:
        # pool mode: build mapping quickly from filenames (no full reread)
        pat = re.compile(r"^f(\d{7})\.dat$")
        mp = []
        for dp, dns, fns in os.walk(root):
            if ".git" in dns:
                dns.remove(".git")
            rel = os.path.relpath(dp, root).replace("\\", "/")
            prefix = b"" if rel == "." else rel.encode() + b"/"
            for fn in fns:
                m = pat.match(fn)
                if not m:
                    continue
                i = int(m.group(1))
                mp.append((prefix + fn.encode(), shas[i % 8].encode()))
        mp.sort()
        out["mapping_s"] = round(time.monotonic() - t0, 3)
        out["full"] = write_full(os.path.join(outdir, cfg["full"]), mp, cfg["ref"])
        out["n_entries"] = len(mp)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
