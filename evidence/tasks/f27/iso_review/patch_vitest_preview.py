p = r'D:\eureka_agent\cherry-studio-v1.9\vitest.config.ts'
s = open(p, encoding='utf-8').read()
needle = "        'src/renderer/src/pages/agents/components/__tests__/ClusterTreePanel.f27b1.test.tsx',"
new = needle + "\n        'src/renderer/src/pages/agents/components/__tests__/IsoPreview.tmp.test.tsx',"
if 'IsoPreview.tmp.test.tsx' not in s:
    s = s.replace(needle, new)
    open(p, 'w', encoding='utf-8').write(s)
print('added')
