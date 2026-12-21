import json

RAW = r'宣传模块\docs\_raw'
for f in ('video_t2v.json', 'video_s2v.json'):
    d = json.load(open(RAW + '\\' + f, encoding='utf-8'))
    for name, sc in d['components']['schemas'].items():
        p = (sc.get('properties') or {}).get('duration')
        if p and p.get('description'):
            print(f, name, 'duration desc:', p['description'].replace('\n', ' / ')[:400])
        p2 = (sc.get('properties') or {}).get('resolution')
        if p2 and p2.get('description'):
            print(f, name, 'resolution desc:', p2['description'].replace('\n', ' / ')[:400])
