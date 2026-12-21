"""Build a deterministic test tree: N files, ~N/10 dirs, leaf depth 8-12.

Usage: python build_tree.py <root> <nfiledirs> [files_per_dir]
Prints JSON with counts and elapsed.
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

FANOUT_SHALLOW = 3
SHALLOW_DEPTH = 8


def plan_dirs(target):
    """Return list of relative dir paths (posix sep), BFS, leaves at depth 8-12."""
    dirs = [""]
    frontier = [""]
    depth_of = {"": 0}
    # phase 1: full fanout until depth 8 boundary
    while frontier:
        nxt = []
        for d in frontier:
            dep = depth_of[d]
            if dep >= SHALLOW_DEPTH - 1:
                continue
            for k in range(FANOUT_SHALLOW):
                nd = f"{d}/n{dep}_{k}" if d else f"n{dep}_{k}"
                if nd not in depth_of:
                    depth_of[nd] = dep + 1
                    dirs.append(nd)
                    nxt.append(nd)
        frontier = nxt
        if len(dirs) >= target:
            break
    # phase 2: chains of length 1..4 up to depth 12 from deepest current dirs
    idx = 0
    leaves = [d for d in dirs if depth_of[d] >= SHALLOW_DEPTH - 1]
    while len(dirs) < target:
        base = leaves[idx % len(leaves)]
        idx += 1
        cur = base
        chain = (idx % 4) + 1
        for step in range(chain):
            if len(dirs) >= target:
                break
            if depth_of[cur] >= 12:
                break
            nd = f"{cur}/c{depth_of[cur]}_{idx}_{step}"
            if nd in depth_of:
                continue
            depth_of[nd] = depth_of[cur] + 1
            dirs.append(nd)
            leaves.append(nd)
            cur = nd
    return dirs, depth_of


def main():
    root = sys.argv[1]
    ndirs = int(sys.argv[2])
    files_per = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    t0 = time.time()
    os.makedirs(root, exist_ok=True)
    dirs, depth_of = plan_dirs(ndirs)
    maxdepth = max(depth_of.values())

    def mkdir(d):
        os.makedirs(os.path.join(root, d), exist_ok=True)

    with ThreadPoolExecutor(max_workers=32) as ex:
        list(ex.map(mkdir, dirs))

    def mkfiles(args):
        d, start, n = args
        out = []
        for i in range(n):
            p = os.path.join(root, d, f"f{i:03d}.txt")
            body = (f"{d}#{i}|" * 24).encode()[: 100 + (i * 37) % 400]
            with open(p, "wb") as f:
                f.write(body)
            out.append(p)
        return len(out)

    jobs = []
    fid = 0
    per = files_per
    for d in dirs:
        jobs.append((d, fid, per))
        fid += per
    with ThreadPoolExecutor(max_workers=32) as ex:
        total = sum(ex.map(mkfiles, jobs))

    # count actual
    nfiles = 0
    nd = 0
    for base, subdirs, files in os.walk(root):
        nd += 1
        nfiles += len(files)
    print(json.dumps({
        "root": root,
        "planned_dirs": ndirs,
        "planned_files": fid,
        "actual_dirs": nd,
        "actual_files": nfiles,
        "max_depth": maxdepth,
        "elapsed_s": round(time.time() - t0, 2),
        "bytes": sum(os.path.getsize(os.path.join(b, f)) for b, _, fs in os.walk(root) for f in fs),
    }))


if __name__ == "__main__":
    main()
