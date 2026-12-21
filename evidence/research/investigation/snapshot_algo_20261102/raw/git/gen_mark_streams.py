import os, sys, json, time, re, hashlib

PAT = re.compile(r"^f(\d{7})\.dat$")


def find_pool(root):
    found = {}
    for dp, dns, fns in os.walk(root):
        if ".git" in dns:
            dns.remove(".git")
        for fn in fns:
            m = PAT.match(fn)
            if not m:
                continue
            i = int(m.group(1))
            if i < 8 and i not in found:
                found[i] = os.path.join(dp, fn)
        if len(found) >= 8:
            break
    if len(found) < 8:
        raise SystemExit("only found %d pool files" % len(found))
    return [open(found[i], "rb").read() for i in range(8)]


def blob_header(contents):
    out = b""
    for idx, c in enumerate(contents):
        out += b"blob\nmark :%d\ndata %d\n" % (idx + 1, len(c)) + c
    return out


def walk_entries(root):
    """yield (path_bytes, mark)"""
    for dp, dns, fns in os.walk(root):
        if ".git" in dns:
            dns.remove(".git")
        rel = os.path.relpath(dp, root).replace("\\", "/")
        prefix = b"" if rel == "." else rel.encode() + b"/"
        for fn in fns:
            m = PAT.match(fn)
            if not m:
                continue
            i = int(m.group(1))
            yield prefix + fn.encode(), (i % 8) + 1


def write_full(path, entries, contents, ref):
    t0 = time.monotonic()
    n = 0
    with open(path, "wb") as f:
        f.write(blob_header(contents))
        f.write(b"commit " + ref.encode() + b"\n")
        f.write(b"author bench <bench@example.com> 1700000000 +0000\n")
        f.write(b"committer bench <bench@example.com> 1700000000 +0000\n")
        f.write(b"data 8\nbaseline\n")
        buf = []
        for p, mk in entries:
            buf.append(b"M 100644 :%d " % mk + p + b"\n")
            if len(buf) >= 16384:
                f.write(b"".join(buf)); buf = []
            n += 1
        f.write(b"".join(buf))
    return {"entries": n, "bytes": os.path.getsize(path),
            "gen_s": round(time.monotonic() - t0, 3)}


def write_variants(prefix, entries, contents, ref, Fs):
    newdata = b"changed-content\n"
    res = {}
    for F in Fs:
        path = "%s_F%d.stream" % (prefix, F)
        t0 = time.monotonic()
        with open(path, "wb") as f:
            f.write(blob_header(contents))
            f.write(b"commit " + ref.encode() + b"\n")
            f.write(b"author bench <bench@example.com> 1700000000 +0000\n")
            f.write(b"committer bench <bench@example.com> 1700000000 +0000\n")
            f.write(b"data 8\nbaseline\n")
            buf = []
            for idx, (p, mk) in enumerate(entries):
                if idx < F:
                    buf.append(b"M 100644 inline " + p + b"\ndata %d\n" % len(newdata) + newdata)
                else:
                    buf.append(b"M 100644 :%d " % mk + p + b"\n")
                if len(buf) >= 16384:
                    f.write(b"".join(buf)); buf = []
            f.write(b"".join(buf))
        res[F] = {"bytes": os.path.getsize(path),
                  "gen_s": round(time.monotonic() - t0, 3)}
    return res


def write_incs(prefix, entries, Fs):
    newdata = b"changed-content\n"
    res = {}
    for F in Fs:
        path = "%s_inc_F%d.stream" % (prefix, F)
        t0 = time.monotonic()
        with open(path, "wb") as f:
            f.write(b"commit refs/heads/inc\n")
            f.write(b"author bench <bench@example.com> 1700000000 +0000\n")
            f.write(b"committer bench <bench@example.com> 1700000000 +0000\n")
            f.write(b"data 12\nincremental\n")
            f.write(b"from refs/heads/main\n")
            for idx in range(F):
                p = entries[idx][0]
                f.write(b"M 100644 inline " + p + b"\ndata %d\n" % len(newdata) + newdata)
        res[F] = {"bytes": os.path.getsize(path),
                  "gen_s": round(time.monotonic() - t0, 3)}
    return res


def main():
    cfg = json.loads(open(sys.argv[1], "r", encoding="utf-8-sig").read())
    root = cfg["root"]; outdir = cfg["outdir"]; prefix = os.path.join(outdir, cfg["prefix"])
    t0 = time.monotonic()
    contents = find_pool(root)
    entries = list(walk_entries(root))
    entries.sort()
    walk_s = round(time.monotonic() - t0, 3)
    out = {"root": root, "mode": "mark", "walk_s": walk_s, "n_entries": len(entries)}
    out["full"] = write_full(prefix + "_full.stream", entries, contents, cfg["ref"])
    Fs = cfg.get("Fs", [1, 3, 10, 100])
    if cfg.get("variants"):
        out["variants"] = write_variants(prefix, entries, contents, cfg["ref"], Fs)
    if cfg.get("incs"):
        out["incs"] = write_incs(prefix, entries, Fs)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
