import os, sys, json, subprocess, hashlib, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure as M

root = r"D:\eureka_agent\test_reports\investigation\snapshot_algo_20261102\_bench\git\T70"
head = M.run(["rev-parse", "HEAD"], root)["out"].decode().strip()
ref = M.run(["rev-parse", "refs/heads/b100"], root)["out"].decode().strip()
chg = M.run(["diff", "--name-only", head, ref], root)["out"].decode().splitlines()
chg = [x for x in chg if x]
print("changed", len(chg))
work = r"D:\eureka_agent\test_reports\investigation\snapshot_algo_20261102\_bench\git\Edebug100"
ex = M.extract_paths(root, ref, chg, work)
print("extracted", len(ex))
patch = os.path.join(r"D:\eureka_agent\test_reports\investigation\snapshot_algo_20261102\_bench\git\patches", "p_100.patch")
r = M.run(["apply", "--reverse", patch], work, timeout=150)
print("apply", r["rc"], r["err"])
exp = {}
lt = M.run(["ls-tree", "-r", "HEAD", "--"] + chg, root, timeout=150)
for line in lt["out"].decode("utf-8", "replace").splitlines():
    meta, p = line.split("\t", 1); exp[p] = meta.split(" ")[2]
mism = []
for p in chg:
    fp = os.path.join(work, p.replace("/", os.sep))
    try:
        data = open(fp, "rb").read()
    except OSError:
        mism.append((p, "missing", None)); continue
    h = hashlib.sha1(b"blob %d\0" % len(data)); h.update(data)
    if h.hexdigest() != exp.get(p):
        mism.append((p, len(data), exp.get(p)))
print("mismatch", len(mism))
for x in mism[:20]:
    print(x)
