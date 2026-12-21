import subprocess, sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
env = dict(os.environ); env['PYTHONIOENCODING'] = 'utf-8'
r = subprocess.run(
    [r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe', r'C:\Users\jopsa\AppData\Local\Temp\opencode\cdp_scroll_click.js'],
    capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120, env=env)
print('RC', r.returncode)
print(r.stdout[:30000])
print('STDERR', r.stderr[:4000])
