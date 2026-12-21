import psutil
n=0; names={}
for p in psutil.process_iter(["name"]):
    nm=(p.info.get("name") or "").lower()
    if (nm.startswith(("python","node","electron","bun","deno","esbuild")) or nm in ("py.exe","pyw.exe") or "cherry" in nm):
        n+=1
print("interp_count", n)
