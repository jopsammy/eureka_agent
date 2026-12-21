import hashlib
import os
import shutil
import subprocess
import time

ROOT = r"D:\eureka_agent\cherry-studio-v1.9"
OUT = r"D:\eureka_agent\test_reports\packaging_prep_20261218\final_prepack_verify\openapi_check.txt"
SPEC = os.path.join(ROOT, "src", "main", "apiServer", "generated", "openapi-spec.json")


def info(path):
    st = os.stat(path)
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return st.st_size, st.st_mtime, h.hexdigest().upper()


node = shutil.which("node") or shutil.which("node.exe")
tsx_cli = os.path.join(ROOT, "node_modules", "tsx", "dist", "cli.mjs")
before = info(SPEC)
t0 = time.time()
proc = subprocess.run(
    [node, tsx_cli, "scripts/generate-openapi-spec.ts", "--check"],
    cwd=ROOT,
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
    timeout=180,
    creationflags=0x08000000,
)
after = info(SPEC)
elapsed = round(time.time() - t0, 2)
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write(f"spec_before={before}\nspec_after={after}\nRC={proc.returncode}\nELAPSED={elapsed}s\n")
    fh.write("--- STDOUT ---\n" + proc.stdout + "\n--- STDERR ---\n" + proc.stderr + "\n")
print("RC=", proc.returncode, "ELAPSED=", elapsed)
print("spec_unchanged=", before == after, "before=", before, "after=", after)
print("\n".join((proc.stdout + proc.stderr).splitlines()[-20:]))
