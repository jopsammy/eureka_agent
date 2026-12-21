import os, sys, glob, json, collections

RAW = os.path.dirname(os.path.abspath(__file__))

def write(name, text):
    p = os.path.join(RAW, name)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(text)
    print('wrote', p, len(text))

def numbered(path, ranges, header=None):
    lines = open(path, encoding='utf-8', errors='replace').read().splitlines()
    out = []
    if header: out.append(header)
    out.append(f'# source={path} total_lines(LF split)={len(lines)}')
    for a, b in ranges:
        out.append(f'--- lines {a}-{min(b, len(lines))} ---')
        for i in range(a, min(b, len(lines)) + 1):
            out.append(f'{i}: {lines[i-1]}')
    return '\n'.join(out)

app1 = os.path.join(os.environ['APPDATA'], 'EurekaAgent', 'logs', 'app.2026-12-17.1.log')
apperr = os.path.join(os.environ['APPDATA'], 'EurekaAgent', 'logs', 'app-error.2026-12-17.log')

# 1) app log key excerpts + GetHistory summary
lines = open(app1, encoding='utf-8', errors='replace').read().splitlines()
out = ['=== APP LOG KEY EXCERPTS ===', f'# source={app1} total_lines={len(lines)}']
for a, b, label in [(37485, 37494, 'crash window 23:52:27-40'),
                    (32155, 32185, 'view switch 23:39:25-31'),
                    (32018, 32024, 'subscribe G-B4 23:39:22')]:
    out.append(f'--- {label} lines {a}-{b} ---')
    for i in range(a, b+1): out.append(f'{i}: {lines[i-1]}')
# GetHistory per-session counts
c = collections.Counter(); per_min = collections.Counter()
for line in lines:
    if 'GetHistory called' in line:
        try:
            j = json.loads(line); sid = j.get('sessionId'); c[sid] += 1
            per_min[(j.get('timestamp','')[:16], sid)] += 1
        except Exception: pass
out.append('\n=== GetHistory called summary ===')
out.append(f'total={sum(c.values())}')
for sid, n in c.most_common(15): out.append(f'{n}\t{sid}')
keys = ['session_1797521757376_6i9btz7a7','session_1797521914518_l6ldngjhd','session_1797522294110_hrzsp0vhd','session_1797491930006_22ecwt7mt']
out.append('\n=== per-minute GetHistory for key sessions (>=23:35) ===')
for (minute, sid), n in sorted(per_min.items()):
    if sid in keys and minute >= '2026-12-17 23:35':
        out.append(f'{minute}\t{sid}\t{n}')
write('app_log_key_excerpts.txt', '\n'.join(out))

# 2) app-error tail (last 20)
alines = open(apperr, encoding='utf-8', errors='replace').read().splitlines()
out = ['=== APP ERROR LOG TAIL ===', f'# source={apperr} total_lines={len(alines)}']
for i in range(max(1, len(alines)-19), len(alines)+1): out.append(f'{i}: {alines[i-1]}')
write('app_error_tail.txt', '\n'.join(out))

# 3) detached_child excerpts
det = r'D:\eureka_agent\test_reports\instances\dev-default\detached_child.out.log'
write('detached_child_excerpts.txt', numbered(det, [(95190, 95225), (96036, 96042)],
      header='=== DETACHED CHILD LOG EXCERPTS (UTF-8 line numbers) ==='))

# 4) f34 events tail
f34 = r'D:\eureka_agent\test_reports\f34\f34e\events.jsonl'
write('f34_events_resourced_guard.txt', numbered(f34, [(41809, 41814)],
      header='=== F34E GUARD EVENTS AROUND 23:52:28-39 ==='))

# 5) ComfyUI log excerpts
comfy = r'D:\视频与音乐产出模块\engines\comfyui\logs\comfyui_video.log'
write('comfyui_video_excerpt.txt', numbered(comfy, [(190, 232), (390, 448)],
      header='=== COMFYUI VIDEO LOG EXCERPTS ==='))

# 6) source code excerpts
src_out = ['=== SOURCE CODE EXCERPTS ===']
def add_src(label, path, ranges):
    try:
        lines = open(path, encoding='utf-8', errors='replace').read().splitlines()
    except Exception as e:
        src_out.append(f'\n--- {label}: {path} ERROR {e} ---'); return
    src_out.append(f'\n--- {label}: {path} (lines={len(lines)}) ---')
    for a, b in ranges:
        for i in range(a, min(b, len(lines))+1): src_out.append(f'{i}: {lines[i-1]}')
add_src('WindowService', r'D:\eureka_agent\cherry-studio-v1.9\src\main\services\WindowService.ts', [(50, 58), (160, 176)])
add_src('messages route', r'D:\eureka_agent\cherry-studio-v1.9\src\main\apiServer\routes\agents\handlers\messages.ts', [(110, 159)])
add_src('EurekaAgentService abort', r'D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\EurekaAgentService.ts', [(1906, 1954)])
add_src('EurekaAgentService watchdog tree-active', r'D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\EurekaAgentService.ts', [(2680, 2721)])
add_src('EurekaAgentService C1 interrupted', r'D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\EurekaAgentService.ts', [(2756, 2789)])
add_src('SessionMessageService cancel/mapping', r'D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\SessionMessageService.ts', [(385, 394), (431, 455)])
add_src('start_dev', r'D:\eureka_agent\start_dev.py', [(5725, 5735), (7780, 7786)])
f34guard = glob.glob(r'D:\eureka_agent\modules\*0_*\f34_hang_guard.py')
f34guard = next((p for p in f34guard if 'test_reports' not in p), None)
if f34guard:
    add_src('f34_hang_guard', f34guard, [(3531, 3545), (3713, 3778)])
else:
    src_out.append('f34_hang_guard not found')
add_src('AgentSessionMessages', r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\AgentSessionMessages.tsx', [(332, 356), (400, 504)])
write('source_excerpts.txt', '\n'.join(src_out))

# 7) out rebuild evidence
out = ['=== OUT REBUILD / C1 EVIDENCE ===']
build = r'D:\eureka_agent\test_reports\incident_20261217_restart_delegation\build_out.log'
blines = open(build, encoding='utf-8', errors='replace').read().splitlines()
out.append(f'{build}: lines={len(blines)} mtime=' + __import__('datetime').datetime.fromtimestamp(os.path.getmtime(build)).isoformat())
for i in range(max(1, len(blines)-5), len(blines)+1): out.append(f'{i}: {blines[i-1][:240]}')
for p in [r'D:\eureka_agent\cherry-studio-v1.9\out\main\index.js', r'D:\eureka_agent\cherry-studio-v1.9\out\renderer\index.html']:
    out.append(f'{p} size={os.path.getsize(p)} mtime=' + __import__('datetime').datetime.fromtimestamp(os.path.getmtime(p)).isoformat())
for p in glob.glob(r'D:\eureka_agent\cherry-studio-v1.9\out\renderer\assets\useAgentClient-*.js'):
    out.append(f'{p} size={os.path.getsize(p)} mtime=' + __import__('datetime').datetime.fromtimestamp(os.path.getmtime(p)).isoformat())
verify = r'D:\eureka_agent\test_reports\incident_20261217_restart_delegation\verify\independent_verify_round2.md'
if os.path.exists(verify):
    vl = open(verify, encoding='utf-8', errors='replace').read().splitlines()
    out.append(f'\n{verify}: lines={len(vl)}')
    for i in [15,16,17,18,19,20,301,302,303,304,305,306]: 
        if i <= len(vl): out.append(f'{i}: {vl[i-1][:400]}')
write('out_rebuild_evidence.txt', '\n'.join(out))
