import json
import re

RAW = r'宣传模块\docs\_raw'

# 1) v1 video (t2v) resolution / duration enums -> compare with 02_video_adapter.md table
print("[1] v1 video enums")
for f, sch in (('video_t2v.json', None), ('video_i2v.json', None),
               ('video_s2v.json', None), ('video_fl2v.json', None)):
    d = json.load(open(RAW + '\\' + f, encoding='utf-8'))
    for name, sc in d['components']['schemas'].items():
        props = sc.get('properties') or {}
        if 'resolution' in props or 'duration' in props:
            for k in ('resolution', 'duration'):
                if k in props:
                    keep = {a: b for a, b in props[k].items()
                            if a in ('enum', 'default', 'minimum', 'maximum', 'type')}
                    print("  %-18s %-22s %-10s %s" % (f, name, k,
                                                      json.dumps(keep, ensure_ascii=False)))

# 2) how does the video spec doc write the content[] media sub-objects?
print("\n[2] occurrences of image_url / video_url / audio_url in 00_video_spec.md")
txt = open(r'宣传模块\docs\00_video_spec.md', encoding='utf-8').read()
for m in re.finditer(r'.{0,60}(image_url|video_url|audio_url).{0,60}', txt):
    s = m.group(0).replace('\n', ' ')
    print("  ...", s.strip()[:140])
