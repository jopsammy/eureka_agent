import os,json
wu=r'D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked'
pc=0;pyc=0;files=0
for dp,dn,fn in os.walk(wu):
    if '__pycache__' in dn: pc+=1
    for f in fn:
        files+=1
        if f.endswith(('.pyc','.pyo')): pyc+=1
print(json.dumps({'files':files,'pycache_dirs':pc,'pyc_files':pyc}))
