import json

for f in ('image_h3_gen.json', 'image_text2image.json'):
    d = json.load(open(r'宣传模块\docs\_raw\\' + f, encoding='utf-8'))
    for n, s in d['components']['schemas'].items():
        p = (s.get('properties') or {}).get('n')
        if p:
            print(f, n, 'n ->', {k: v for k, v in p.items() if k != 'description'})
