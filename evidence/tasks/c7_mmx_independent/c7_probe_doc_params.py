import json
import random

random.seed(20261209)
print("seed=20261209 random.draw:", random.random())

RAW = r'宣传模块\docs\_raw'


def dump(f, schema, prop):
    d = json.load(open(RAW + '\\' + f, encoding='utf-8'))
    sc = d['components']['schemas'][schema]
    p = (sc.get('properties') or {}).get(prop)
    if p is None:
        print("  MISSING", schema, prop)
        return
    keep = {k: v for k, v in p.items() if k in ('type', 'enum', 'default', 'minimum',
                                                'maximum', 'minItems', 'maxItems',
                                                'pattern', 'format')}
    print("  %s.%s -> %s" % (schema, prop, json.dumps(keep, ensure_ascii=False)))
    desc = (p.get('description') or '').replace('\n', ' / ')
    print("      desc: " + desc[:260])


print("\n[A] image H3ImageGenerationReq.area / .size")
dump('image_h3_gen.json', 'H3ImageGenerationReq', 'area')
dump('image_h3_gen.json', 'H3ImageGenerationReq', 'size')
print("\n[B] video VideoGenerationV2Req.resolution / .duration / .ratio")
dump('video_v2.json', 'VideoGenerationV2Req', 'resolution')
dump('video_v2.json', 'VideoGenerationV2Req', 'duration')
dump('video_v2.json', 'VideoGenerationV2Req', 'ratio')
print("\n[C] music AudioSetting")
d = json.load(open(RAW + r'\music_openapi.json', encoding='utf-8'))
print(json.dumps(d['components']['schemas']['AudioSetting'], ensure_ascii=False, indent=1)[:1200])
