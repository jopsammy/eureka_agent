import glob
f=glob.glob(r"D:\eureka_agent\modules\*\session\http_api.py")[0]
src=open(f,encoding="utf-8",errors="replace").read()
i=src.find("def _serve_sse")
j=src.find("def ", i+10)
# find end: next top-level method after _serve_sse
k=src.find("\n    def ", i+30)
print(src[i:k])
