import json
from pathlib import Path
p = Path(r'D:\eureka_agent\public\schema\subagent\subagent_state.schema.json')
d = json.loads(p.read_text(encoding='utf-8'))
for key in ('description', '$comment'):
    v = d.get(key)
    if isinstance(v, str):
        v = v.replace('@version 1.0.0', '@version 1.1.0')
        v = v.replace('2026-10-01 SB0', '2026-10-21 s0601')
        d[key] = v
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('metadata updated')
