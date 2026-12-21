# -*- coding: utf-8 -*-
import json, pathlib, socket, time, psutil
ROOTS=[43644,32588]; PORTS=(5198,9358,23358)
def collect(roots):
    pids=set()
    for pid in roots:
        try:
            p=psutil.Process(pid); pids.add(pid)
            for c in p.children(recursive=True): pids.add(c.pid)
        except psutil.NoSuchProcess: pass
    for c in psutil.net_connections(kind='inet'):
        if c.laddr and c.laddr.port in PORTS and c.status=='LISTEN': pids.add(c.pid)
    return pids
def depth(pid):
    d=0
    try:
        p=psutil.Process(pid)
        while p.parent() is not None: d+=1; p=p.parent()
    except Exception: pass
    return d
def st(p):
    s=socket.socket(); s.settimeout(0.4); r=s.connect_ex(('127.0.0.1',p)); s.close(); return 'OPEN' if r==0 else 'closed'
free_before=round(psutil.virtual_memory().available/1024**3,2)
t=collect(ROOTS); print('stopping',sorted(t))
for pid in sorted(t,key=depth,reverse=True):
    try: psutil.Process(pid).terminate()
    except Exception: pass
time.sleep(2)
for pid in sorted(t,key=depth,reverse=True):
    try:
        p=psutil.Process(pid)
        if p.is_running(): p.kill()
    except Exception: pass
time.sleep(2)
free_after=round(psutil.virtual_memory().available/1024**3,2)
owners={}
for c in psutil.net_connections(kind='inet'):
    if c.laddr and c.laddr.port in (4096,8770,23333) and c.status=='LISTEN':
        try: n=psutil.Process(c.pid).name()
        except Exception: n='?'
        owners[str(c.laddr.port)]={'pid':c.pid,'name':n}
out={'ports':{str(p):st(p) for p in PORTS},'owners':owners,'free_gb':{'before':free_before,'after':free_after}}
pathlib.Path(r'D:\eureka_agent\test_reports\f26\w1\dev25_r5_cleanup.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(out,ensure_ascii=False,indent=2))
reg=pathlib.Path(r'D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md')
row=("| 25（五轮·释放） | dev 隔离实例（tag=dev-25，空 userData） | GL-S5-W1-MODE | **已释放** | 2026-11-03 02:52 | 2026-11-03 03:05 | "
     "按 launcher 43644 + electron 32588 + 端口 owner 精确停止；5198/9358/23358 closed；"
     "旧 userData 留档 `userData_3722_backup_20261103_025000`；DB 备份 `db_fresh_backup_20261103_025132.db`（sha `B796A826…4927A`） |\n")
with open(reg,'a',encoding='utf-8') as f: f.write(row)
print('registry release appended')
