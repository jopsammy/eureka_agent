import glob,re
bt=glob.glob(r"D:\eureka_agent\modules\*\session\builtin_tools.py")[0]
src=open(bt,encoding="utf-8").read()
for m in re.finditer(r"def (_run_bash|_tool_bash|bash)\b", src):
    print("HIT", m.group(1), "at char", m.start())
# print _run_bash body
i=src.find("def _run_bash")
print(src[i:i+1600] if i>=0 else "no _run_bash")
