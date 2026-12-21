import os, sys, time, json, random
from concurrent.futures import ThreadPoolExecutor

DEADLINE = float(os.environ.get("BUILD_DEADLINE", "300"))


def build_narrow(root, pre_target, base, d0, max_depth, seed):
    """BFS with fixed branching `base` capped at pre_target, then extend random
    dirs to max_depth."""
    rng = random.Random(seed)
    dirs = [root]
    depth = {root: 0}
    frontier = [root]
    level = 0
    while frontier and level < d0 and len(dirs) < pre_target:
        level += 1
        nxt = []
        for d in frontier:
            for j in range(base):
                if len(dirs) >= pre_target:
                    break
                nd = os.path.join(d, "d%05d" % len(dirs))
                dirs.append(nd)
                depth[nd] = depth[d] + 1
                nxt.append(nd)
            if len(dirs) >= pre_target:
                break
        frontier = nxt
    # extension: take random deepest dirs, grow chain to max_depth
    if max_depth > d0:
        maxlvl = max(depth.values())
        cand = [d for d, v in depth.items() if v >= maxlvl - 1]
        rng.shuffle(cand)
        for d in cand[: max(1, len(cand) // 10)]:
            cur = d
            target = rng.randint(d0 + 1, max_depth)
            while depth[cur] < target:
                nd = os.path.join(cur, "e%05d" % len(dirs))
                dirs.append(nd)
                depth[nd] = depth[cur] + 1
                cur = nd
    return dirs, depth


def build_flat(root, n_dirs):
    dirs = []
    depth = {root: 0}
    for i in range(n_dirs):
        d = os.path.join(root, "f%04d" % i)
        dirs.append(d)
        depth[d] = 1
    return dirs, depth


def main():
    arg = sys.argv[1]
    if os.path.isfile(arg):
        with open(arg, "r", encoding="utf-8-sig") as f:
            cfg = json.load(f)
    else:
        cfg = json.loads(arg)
    name = cfg["name"]
    root = cfg["root"]
    n_files = cfg["n_files"]
    t0 = time.monotonic()
    os.makedirs(root, exist_ok=True)
    if cfg.get("flat_dirs"):
        dirs, depth = build_flat(root, cfg["flat_dirs"])
    else:
        dirs, depth = build_narrow(root, cfg["pre_target"], cfg["base"],
                                   cfg["d0"], cfg["max_depth"], cfg.get("seed", 42))
    for d in dirs:
        os.makedirs(d, exist_ok=True)
    if (time.monotonic() - t0) > DEADLINE:
        print(json.dumps({"name": name, "status": "DEADLINE_DIRS",
                          "elapsed": round(time.monotonic() - t0, 3)}))
        return 3

    pool = [b"", b"a", b"ab\n", os.urandom(64), os.urandom(256),
            os.urandom(1024), os.urandom(2048), os.urandom(4096)]
    nd = len(dirs)

    def write_file(i):
        d = dirs[i % nd]
        p = os.path.join(d, "f%07d.dat" % i)
        with open(p, "wb") as f:
            f.write(pool[i % len(pool)])

    workers = cfg.get("workers", 32)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = []
        for i in range(n_files):
            if (i & 1023) == 0 and (time.monotonic() - t0) > DEADLINE:
                for f in futs:
                    f.result()
                print(json.dumps({"name": name, "status": "DEADLINE_FILES",
                                  "written": i, "elapsed": round(time.monotonic() - t0, 3)}))
                return 3
            futs.append(ex.submit(write_file, i))
        for f in futs:
            f.result()
    elapsed = time.monotonic() - t0
    dvals = sorted(set(depth.values()))
    res = {"name": name, "status": "OK", "root": root, "n_dirs": len(dirs),
           "n_files": n_files, "depth_min": min(depth.values()),
           "depth_max": max(depth.values()), "depth_levels": dvals,
           "elapsed_s": round(elapsed, 3)}
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
