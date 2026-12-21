# -*- coding: utf-8 -*-
"""批5取证：v2 事件 data 字段名核对。"""
import json

d = json.load(open(r'd:\eureka_agent\opencode\packages\codemode\test\fixtures\opencode-v2-openapi.json', encoding='utf-8'))
sch = d['components']['schemas']

def resolve(node):
    if not isinstance(node, dict):
        return node
    ref = node.get('$ref')
    while ref:
        node = sch[ref.split('/')[-1]]
        ref = node.get('$ref') if isinstance(node, dict) else None
    return node

for name in ['session.next.step.ended', 'session.created', 'session.next.tool.called',
             'session.next.text.ended', 'session.status', 'session.next.step.started',
             'plugin.added', 'session.next.agent.switched']:
    s = resolve(sch.get(name, {}))
    data = resolve(s.get('properties', {}).get('data', {}))
    props = data.get('properties', {})
    print(name, '-> data 字段:', list(props.keys()) if props else data.get('type', '?'))
