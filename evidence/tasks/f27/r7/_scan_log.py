import re, collections
p=r'C:/Users/jopsa/.local/share/opencode/log/opencode.log'
KEYS=["abort","interrupt","cancel","terminat","truncat","stop"]
pat=re.compile("|".join(KEYS), re.I)
cnt=collections.Counter(); samples=[]; last_msgs=collections.Counter()
n=0
with open(p,encoding='utf-8',errors='replace') as f:
    for line in f:
        n+=1
        if pat.search(line):
            # skip permission echo lines containing our own scripts
            if 'message=evaluated permission=' in line and 'pattern=' in line:
                continue
            m=re.search(r'timestamp=([0-9T:.Z-]+)',line)
            ts=m.group(1) if m else '?'
            mm=re.search(r'message=([^ ]+)',line)
            msg=mm.group(1) if mm else '?'
            cnt[msg]+=1
            last_msgs[msg]+=1
            if len(samples)<60:
                samples.append((ts,line.rstrip()[:300]))
print("total_lines",n,"hits",sum(cnt.values()))
print("by message:",dict(cnt.most_common(25)))
print("--- first 60 samples ---")
for ts,l in samples: print(ts,l)
