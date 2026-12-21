import io, re
p=r'D:\eureka_agent\.trae\specs\f24-dual-channel-suite\ledger\semantic_map.md'
lines=io.open(p,encoding='utf-8').read().splitlines()
sec=None; counts={}
for l in lines:
    m=re.match(r'^### (5\.1|5\.2|5\.3)', l)
    if m: sec=m.group(1); counts[sec]=0; continue
    if sec and l.startswith('|') and not l.startswith('|---') and not l.startswith('| id'):
        counts[sec]=counts.get(sec,0)+1
print('counts', counts)
print('total lines', len(lines))
# check all columns 10 and 未归因 column values
for sec in counts:
    pass
