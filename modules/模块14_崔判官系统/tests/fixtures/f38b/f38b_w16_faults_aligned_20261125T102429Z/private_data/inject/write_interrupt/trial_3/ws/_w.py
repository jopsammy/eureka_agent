
import os,sys,time
path=sys.argv[1]; data=open(sys.argv[2],'rb').read(); total=len(data); step=128
with open(path,'wb') as f:
    for off in range(0,total,step):
        f.write(data[off:off+step]); f.flush()
        try: os.fsync(f.fileno())
        except OSError: pass
        time.sleep(0.02)
