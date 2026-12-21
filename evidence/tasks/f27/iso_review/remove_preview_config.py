p = r'D:\eureka_agent\cherry-studio-v1.9\vitest.config.ts'
s = open(p, encoding='utf-8').read()
line = "        'src/renderer/src/pages/agents/components/__tests__/IsoPreview.tmp.test.tsx',\n"
s = s.replace(line, '')
open(p, 'w', encoding='utf-8').write(s)
print('removed', line not in s)
