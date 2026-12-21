import os,time
p=r"D:\eureka_agent\test_reports\kernel_stdout.log"
with open(p,"r",encoding="utf-8",errors="replace") as f:
    lines=f.readlines()
idx=[i for i,l in enumerate(lines) if "[exec] listening" in l]
print("listening count:",len(idx),"at line idx:",idx[-8:])
# print context around last 3 restarts: lines before each listening (traceback/crash?)
for i in idx[-3:]:
    print("---- restart at line",i)
    for ln in lines[max(0,i-14):i+1]:
        print("   ",ln.rstrip()[:200])
