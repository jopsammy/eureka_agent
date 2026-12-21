p = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreeIso.tsx'
s = open(p, encoding='utf-8').read()
needle = "  ${Label}[data-left='true'] & {\n    right: auto;\n    left: 3px;\n  }\n"
s = s.replace(needle, '')
open(p, 'w', encoding='utf-8').write(s)
print('removed', needle not in s)
