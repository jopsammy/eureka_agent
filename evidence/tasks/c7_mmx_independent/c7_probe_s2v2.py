import json

RAW = r'宣传模块\docs\_raw'
d = json.load(open(RAW + r'\video_s2v.json', encoding='utf-8'))
print(json.dumps(d['components']['schemas']['SubjectReference'], ensure_ascii=False)[:800])
