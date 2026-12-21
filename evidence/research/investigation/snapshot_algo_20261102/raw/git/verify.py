import os, sys, json, subprocess, time

ENV = dict(os.environ)
ENV["GIT_CEILING_DIRECTORIES"] = r"D:\eureka_agent\test_reports\investigation\snapshot_algo_20261102\_bench\git"


def git(args, cwd, timeout=180):
    return subprocess.run(["git"] + args, cwd=cwd, env=ENV, capture_output=True, timeout=timeout)


def main():
    cfg = json.loads(open(sys.argv[1], "r", encoding="utf-8-sig").read())
    out = []
    for t in cfg["trees"]:
        root = t["root"]; exp_files = t["n_files"]
        t0 = time.monotonic()
        disk_files = 0; disk_dirs = 0
        for dp, dns, fns in os.walk(root):
            if ".git" in dns:
                dns.remove(".git")
            disk_dirs += len(dns); disk_files += len(fns)
        walk_s = round(time.monotonic() - t0, 2)
        head = git(["rev-parse", "HEAD"], root).stdout.decode().strip()
        tree = git(["rev-parse", "HEAD^{tree}"], root).stdout.decode().strip()
        lsf = git(["ls-files"], root).stdout.decode("utf-8", "replace").splitlines()
        lst = git(["ls-tree", "-r", "--name-only", "HEAD"], root).stdout.decode("utf-8", "replace").splitlines()
        root_entries = git(["ls-tree", "HEAD"], root).stdout.decode("utf-8", "replace").splitlines()
        parents = set()
        depths = {}
        for p in lsf:
            d = p.count("/")
            depths[d + 1] = depths.get(d + 1, 0) + 1
            parts = p.split("/")[:-1]
            for i in range(1, len(parts) + 1):
                parents.add("/".join(parts[:i]))
        # per-directory max entries (from tracked paths)
        filecount = {}
        for p in lsf:
            d = p.rsplit("/", 1)[0] if "/" in p else "."
            filecount[d] = filecount.get(d, 0) + 1
        max_dir_files = max(filecount.values()) if filecount else 0
        out.append({"root": os.path.basename(root), "expected_files": exp_files,
                    "disk_files": disk_files, "disk_dirs": disk_dirs,
                    "disk_files_match": disk_files == exp_files,
                    "git_ls_files": len(lsf), "git_ls_tree": len(lst),
                    "tracked_dirs": len(parents),
                    "root_entries": len(root_entries),
                    "max_files_in_one_dir": max_dir_files,
                    "depth_histogram": dict(sorted(depths.items())),
                    "head": head, "tree": tree, "walk_s": walk_s})
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
