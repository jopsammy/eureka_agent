import glob,re
bt=glob.glob(r"D:\eureka_agent\modules\*\session\builtin_tools.py")[0]
src=open(bt,encoding="utf-8",errors="replace").read()
i=src.find("def await_child_terminal")
print(src[i:i+1800] if i>=0 else "no await_child_terminal")
