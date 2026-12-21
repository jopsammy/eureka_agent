from pathlib import Path
p = Path(r'D:\eureka_agent\.trae\documents\20261021_模块0_A+C_GN004阻断与再裁.md')
s = p.read_text(encoding='utf-8')
needle = '  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts"'
if 'EurekaAgentService.ts' not in s:
    assert needle in s
    s = s.replace(needle, needle + '\n  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"', 1)
    p.write_text(s, encoding='utf-8')
    print('related files updated')
else:
    print('exists')
