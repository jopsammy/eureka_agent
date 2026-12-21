import re

s = open(r"D:\eureka_agent\start_dev.py", encoding="utf-8").read()
pat = re.compile(
    r"phase='ports_ready'|phase='runtime_ports'|state\.update\(status=|state\.update\(phase=|def resolve_target|def resolve_renderer|DEFAULT_TARGET|DEFAULT_RENDERER|status='ready'|'ready'\s*,\s*phase"
)
for ln, line in enumerate(s.splitlines(), 1):
    if pat.search(line):
        print(ln, line.strip()[:160])
