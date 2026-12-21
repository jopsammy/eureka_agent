import os, subprocess, hashlib, shutil
root = r"D:\eureka_agent\test_reports\investigation\snapshot_algo_20261102\_bench\git\T70"
env = dict(os.environ)
p = subprocess.run(["git", "diff", "--name-only", "HEAD", "refs/heads/b1"], cwd=root, capture_output=True)
path = p.stdout.decode().splitlines()[0]
print("path=", path)
patch = os.path.join(r"D:\eureka_agent\test_reports\investigation\snapshot_algo_20261102\_bench\git\patches", "p_1.patch")
work = r"D:\eureka_agent\test_reports\investigation\snapshot_algo_20261102\_bench\git\Edebug"
shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
# extract via cat-file batch
inp = ("refs/heads/b1:%s\n" % path).encode()
q = subprocess.run(["git", "cat-file", "--batch"], cwd=root, input=inp, capture_output=True)
print("batch header:", q.stdout[:80])
# parse
nl = q.stdout.index(b"\n"); hdr = q.stdout[:nl].split(b" "); size = int(hdr[2])
body = q.stdout[nl+1:nl+1+size]
fp = os.path.join(work, path.replace("/", os.sep)); os.makedirs(os.path.dirname(fp), exist_ok=True)
open(fp, "wb").write(body)
print("extracted bytes:", len(body), body)
r = subprocess.run(["git", "apply", "--reverse", patch], cwd=work, capture_output=True)
print("apply rc=", r.returncode, r.stderr.decode())
after = open(fp, "rb").read()
print("after bytes:", len(after), after)
h = hashlib.sha1(b"blob %d\0" % len(after)); h.update(after)
print("after sha:", h.hexdigest())
exp = subprocess.run(["git", "ls-tree", "-r", "HEAD", "--", path], cwd=root, capture_output=True).stdout.decode()
print("HEAD ls-tree:", exp)
