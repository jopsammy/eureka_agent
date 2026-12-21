import glob,os,time
cands=[]
for pat in [r"D:\eureka_agent\test_reports\**\*guardian*.log", r"D:\eureka_agent\modules\*\**\*guardian*.log", r"D:\eureka_agent\test_reports\instances\dev-11\*.log"]:
    for f in glob.glob(pat,recursive=True):
        try: cands.append((os.path.getmtime(f),f,os.path.getsize(f)))
        except: pass
cands.sort(reverse=True)
for m,f,s in cands[:8]:
    print(time.strftime("%H:%M:%S",time.localtime(m)),s,f)
print("--- guardian proc 37420 start ---")
