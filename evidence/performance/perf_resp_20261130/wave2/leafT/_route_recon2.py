import glob,re
# find the http/route file handling /api/event
for f in glob.glob(r"D:\eureka_agent\modules\*\**\*.py", recursive=True):
    try: src=open(f,encoding="utf-8",errors="replace").read()
    except: continue
    if '"/api/event"' in src or "'/api/event'" in src or "/api/event" in src:
        print("FILE", f)
        for m in re.finditer(r".{0,80}/api/event.{0,120}", src):
            print("   ", m.group(0).replace("\n"," ")[:200])
