import glob,os,time
def tail(p,n=60):
    try:
        with open(p,"r",encoding="utf-8",errors="replace") as f:
            lines=f.readlines()
        print("==== %s (lines=%d, mtime=%s)"%(p,len(lines),time.strftime("%H:%M:%S",time.localtime(os.path.getmtime(p)))))
        for ln in lines[-n:]:
            print(ln.rstrip()[:240])
    except Exception as e:
        print("ERR",p,e)
tail(r"D:\eureka_agent\test_reports\kernel_stdout.log",50)
