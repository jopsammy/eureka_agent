import json

RAW = r'宣传模块\docs\_raw'
d = json.load(open(RAW + r'\video_s2v.json', encoding='utf-8'))
for name, sc in d['components']['schemas'].items():
    pr = (sc.get('properties') or {}).get('subject_reference')
    if pr:
        print(name, 'subject_reference ->', json.dumps(pr, ensure_ascii=False)[:700])
