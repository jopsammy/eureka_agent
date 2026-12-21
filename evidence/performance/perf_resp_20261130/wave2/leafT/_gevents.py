import os,time
p=r"D:\eureka_agent\test_reports\kernel_guardian_events.log"
with open(p,"r",encoding="utf-8",errors="replace") as f:
    lines=f.readlines()
print("total lines",len(lines),"mtime",time.strftime("%H:%M:%S",time.localtime(os.path.getmtime(p))))
for ln in lines[-30:]:
    print(ln.rstrip()[:220])
