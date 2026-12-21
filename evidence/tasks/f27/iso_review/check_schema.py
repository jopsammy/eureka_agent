import json
p = r'D:\eureka_agent\public\schema\subagent\subagent_state.schema.json'
d = json.load(open(p, encoding='utf-8'))
k = [x for x in d if x.endswith('comment')][0]
print(repr(d[k])[:400])
print('evidence' in d['description'])
print(len(d['properties']['transitions']['default']))
