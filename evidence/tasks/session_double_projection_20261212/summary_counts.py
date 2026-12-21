import glob,re,os
d=r"D:\eureka_agent\test_reports\session_double_projection_20261212"
for f in sorted(glob.glob(os.path.join(d,"log_*.txt"))):
    t=open(f,encoding="utf-8",errors="replace").read()
    t=re.sub(r"\x1b\[[0-9;]*m","",t)
    m=re.findall(r"Tests\s+[^\n]*\(\d+\)",t)
    rc=re.search(r"RC:\s*(-?\d+)",t)
    print(os.path.basename(f).ljust(48), (m[-1].strip() if m else "-"), "| RC="+(rc.group(1) if rc else "?"))
