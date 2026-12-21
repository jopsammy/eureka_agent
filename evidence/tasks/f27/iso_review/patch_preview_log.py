p = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\__tests__\IsoPreview.tmp.test.tsx'
s = open(p, encoding='utf-8').read()
s = s.replace(
    "    expect(document.querySelectorAll('[data-cluster-node]').length).toBe(12)",
    "    expect(document.querySelectorAll('[data-cluster-node]').length).toBe(12)\n    console.log('ISO', JSON.stringify(Array.from(document.querySelectorAll('[data-cluster-label]')).map((el) => ({ id: el.getAttribute('data-cluster-label'), text: (el.textContent || '').slice(0, 20), rect: el.getBoundingClientRect().toJSON() }))))",
)
open(p, 'w', encoding='utf-8').write(s)
print('log added')
