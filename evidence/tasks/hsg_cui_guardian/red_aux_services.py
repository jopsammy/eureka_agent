import subprocess
import sys
import shutil
import os
import re

sys.stdout.reconfigure(encoding="utf-8")
src = "src/main/services/EurekaAuxServices.ts"
bak = src + ".redbak"
shutil.copyfile(src, bak)
try:
    t = open(src, encoding="utf-8").read()
    t2 = t.replace("        HSG_GUARD_MODULE,\n", "        CUI_MODULE,\n")
    t2 = t2.replace("        CUI_GUARD_MODULE,\n", "        CUI_MODULE,\n")
    assert t2 != t, "mutation no-op"
    open(src, "w", encoding="utf-8").write(t2)
    cmd = ["node", "node_modules/vitest/vitest.mjs", "run", "--project", "main",
           "src/main/services/__tests__/EurekaAuxServices.test.ts"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=280)
    print("=== RED RUN RC", r.returncode, "===")
    for line in (r.stdout + r.stderr).splitlines():
        clean = re.sub(r"\x1b\[[0-9;]*m", "", line)
        if ("Tests " in clean or "Test Files" in clean or "FAIL" in clean
                or "failed" in clean.lower()):
            print(clean)
finally:
    shutil.copyfile(bak, src)
    os.remove(bak)
    print("restored original")
