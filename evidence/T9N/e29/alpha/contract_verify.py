# -*- coding: utf-8 -*-
"""E29-α 契约终验：add-only 断言（required 零变更 + 新键在位 + 既有键保留）。"""
import io
import json

S = json.load(io.open(r'd:\eureka_agent\public\schema\blackbox\snapshot.schema.json', encoding='utf-8'))
I = json.load(io.open(r'd:\eureka_agent\public\schema\blackbox\ipc.schema.json', encoding='utf-8'))
p = S['properties']
g = p['governance']
d = I['definitions']['InvokeHandler']['properties']

checks = [
    ('snapshot.const==1.3.0', p['meta']['properties']['schemaVersion']['const'] == '1.3.0'),
    ('rendererProbe节', 'rendererProbe' in p),
    ('delegation节', 'delegation' in p),
    ('governance.pendingList', 'pendingList' in g['properties']),
    ('governance.required不变', g['required'] == ['pendingCount', 'lockRoot', 'lastEventSummary', 'asOfMs']),
    ('pendingCount保留', 'pendingCount' in g['properties']),
    ('lockRoot保留', 'lockRoot' in g['properties']),
    ('ring.source', 'source' in p['sessionRing']['properties']['sessions']['items']['properties']),
    ('ring.required不变', p['sessionRing']['properties']['sessions']['items']['required'] == ['sessionId', 'kind', 'status', 'asOfMs']),
    ('顶层required不变', S['required'] == ['meta', 'processBus', 'chainLine', 'sessionRing', 'moduleMatrix', 'governance', 'eventTail', 'selfState']),
    ('activityHistogram保留', 'activityHistogram' in p),
    ('既有八节保留', all(k in p for k in ['meta', 'processBus', 'chainLine', 'sessionRing', 'moduleMatrix', 'governance', 'eventTail', 'selfState'])),
    ('ipc.renderReport枚举', 'blackbox:renderReport' in d['channel']['enum']),
    ('ipc.report引用', d['request']['properties']['report']['$ref'] == 'snapshot.schema.json#/properties/rendererProbe'),
    ('ipc.accepted', 'accepted' in d['response']['properties']),
    ('ipc.applied保留', 'applied' in d['response']['properties']),
    ('ipc.pushChannels不变', I['definitions']['PushChannel']['properties']['channel']['enum'] == ['blackbox:snapshot', 'blackbox:pulse', 'blackbox:chain', 'blackbox:export-progress']),
    ('ipc.errorCodes不变', I['properties']['errorCodes']['items']['enum'] == ['BLACKBOX_INVALID_PAYLOAD', 'BLACKBOX_PROBE_UNREACHABLE', 'BLACKBOX_EXPORT_FAILED', 'BLACKBOX_UNKNOWN_CHANNEL']),
]
for k, v in checks:
    print(('PASS' if v else 'FAIL'), k)
print('ALL:', all(v for _, v in checks))
