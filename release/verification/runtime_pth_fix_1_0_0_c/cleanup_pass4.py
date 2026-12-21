import datetime
import json
import pathlib
import shutil

RT = pathlib.Path(r"D:\eureka_agent\cherry-studio-v1.9\resources\runtime")
OUT = pathlib.Path(
    r"D:\eureka_agent\test_reports\runtime_pth_fix_1_0_0_c\cleanup_own_artifacts_pass4.json"
)
CUTOFF = datetime.datetime(2026, 12, 19, 17, 10, 0)
removed = []

# 1) runtime/test_reports created by kernel smoke's f34 guard (did not exist before round 3)
tr = RT / "test_reports"
if tr.exists():
    st = tr.stat()
    birth = getattr(st, "st_birthtime", st.st_ctime)
    b = datetime.datetime.fromtimestamp(birth)
    if b > datetime.datetime(2026, 12, 19, 17, 0, 0):
        files = [str(p.relative_to(RT)) for p in tr.rglob("*") if p.is_file()]
        shutil.rmtree(tr)
        removed.append({"removed_dir": str(tr.relative_to(RT)), "birth": b.isoformat(), "files": files})

# 2) runtime __pycache__ created by round-3 smoke/imports
candidates = []
for base in [RT, RT / "modules", RT / "python" / "Lib" / "site-packages"]:
    if not base.exists():
        continue
    for p in list(base.rglob("__pycache__")):
        candidates.append(p)
for p in candidates:
    try:
        st = p.stat()
        birth = getattr(st, "st_birthtime", st.st_ctime)
        if datetime.datetime.fromtimestamp(birth) > CUTOFF:
            rel = str(p.relative_to(RT))
            shutil.rmtree(p)
            removed.append({"removed_pycache": rel})
    except FileNotFoundError:
        pass

OUT.write_text(json.dumps(removed, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({
    "removed_dirs": [x["removed_dir"] for x in removed if "removed_dir" in x],
    "removed_pycache_count": len([x for x in removed if "removed_pycache" in x]),
}, ensure_ascii=False, indent=2))
