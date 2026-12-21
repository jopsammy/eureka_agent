import json

d = json.load(open(r'宣传模块\docs\_raw\video_v2.json', encoding='utf-8'))
s = d['components']['schemas']
print('VideoGenerationV2Req keys:', list(s['VideoGenerationV2Req']['properties'].keys()))
print()
print('extra ->', json.dumps(s['VideoGenerationV2Req']['properties'].get('extra'),
                               ensure_ascii=False)[:1200])
print()
print('ContentItem.role ->', json.dumps(s['ContentItem']['properties'].get('role'),
                                        ensure_ascii=False)[:800])
print()
print('ContentItem.type ->', json.dumps(s['ContentItem']['properties'].get('type'),
                                        ensure_ascii=False)[:500])
print()
print('RegenContentItem.role ->', json.dumps(s['RegenContentItem']['properties'].get('role'),
                                            ensure_ascii=False)[:800])
