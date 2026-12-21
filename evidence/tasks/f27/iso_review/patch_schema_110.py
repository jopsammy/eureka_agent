import json
from pathlib import Path

p = Path(r'D:\eureka_agent\public\schema\subagent\subagent_state.schema.json')
doc = json.loads(p.read_text(encoding='utf-8'))
doc['$comment'] = doc.get('$comment', '').replace('@version 1.0.0', '@version 1.1.0') if '@version 1.0.0' in doc.get('$comment', '') else doc.get('$comment', '') + ' @version 1.1.0（2026-10-21 s0601：动作收据/晚到终止证据）'
doc['description'] = doc['description'].replace(
    'succeeded/failed/cancelled 终态不可逆。',
    'succeeded/failed/cancelled 终态不可逆；唯一例外是携带 evidence（action_receipt / cancel_reason）时允许 → failed（动作确证纠正）。'
)
doc['properties']['evidenceKinds'] = {
    'type': 'array',
    'minItems': 2,
    'maxItems': 2,
    'items': {'$ref': '#/definitions/EvidenceKind'},
    'default': ['action_receipt', 'cancel_reason'],
    'description': '终态→failed 纠正允许的证据类型：action_receipt（主进程动作确证）/ cancel_reason（桥侧同流晚到终止原因）。仅该证据门可越过终态不可逆；无证据仍非法。'
}
doc['properties']['transitions']['default'].append({
    'from': ['succeeded', 'failed', 'cancelled'],
    'to': ['failed'],
    'failureKind': ['human_aborted', 'timeout', 'error'],
    'evidence': ['action_receipt', 'cancel_reason'],
    'note': '唯一终态重置边：必须携带 action_receipt 或 cancel_reason 证据；无证据的终态→failed 仍非法。'
})
st = doc['definitions']['StateTransition']
st['properties']['evidence'] = {
    'type': 'array',
    'minItems': 1,
    'items': {'$ref': '#/definitions/EvidenceKind'},
    'description': '该转移必须携带的证据类型子集（仅终态→failed 时为必填语义；无该字段 = 不要求证据）。'
}
st['description'] = st['description'] + ' 1.1.0 起支持 evidence 证据门。'
doc['definitions']['EvidenceKind'] = {
    'type': 'string',
    'enum': ['action_receipt', 'cancel_reason'],
    'description': '越过终态不可逆的纠正证据：action_receipt=主进程终止动作回执；cancel_reason=桥侧 task part 同流晚到终止原因。'
}
p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('schema updated')
