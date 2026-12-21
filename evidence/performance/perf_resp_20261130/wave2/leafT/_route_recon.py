import glob,re
base=r"D:\eureka_agent\modules\*\session"
for f in glob.glob(base+r"\*.py"):
    src=open(f,encoding="utf-8",errors="replace").read()
    if "/api/event" in src or "api/event" in src or "def.*event" in src.lower() and "after_seq" in src:
        for m in re.finditer(r".*after_seq.*", src):
            print(f.split("\\")[-1], "::", m.group(0)[:160])
