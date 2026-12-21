import glob,os,time
# recent .log files under module + test_reports, newest first
cands=[]
for pat in [r"D:\eureka_agent\modules\*\**\*.log", r"D:\eureka_agent\test_reports\**\*.log", r"D:\eureka_agent\**\core*.log"]:
    for f in glob.glob(pat, recursive=True):
        try: cands.append((os.path.getmtime(f), f, os.path.getsize(f)))
        except: pass
cands.sort(reverse=True)
for m,f,s in cands[:12]:
    print(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(m)), s, f)
