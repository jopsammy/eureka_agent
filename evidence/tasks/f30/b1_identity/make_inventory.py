import json
import pathlib

EV = pathlib.Path(r'D:\eureka_agent\test_reports\f30\b1_identity\evidence')

green = json.loads((EV / 'scan_green_live.json').read_text(encoding='utf-8'))
inv = json.loads((EV / 'scan_inventory_b1_surface.json').read_text(encoding='utf-8'))

EXPECTED = [
    {
        'file': 'electron-builder.yml',
        'pattern_id': 'domain',
        'marker': 'releases.cherry-ai.com',
        'reason': 'B4/D7 更新源批次（publish.url），有意保留',
    },
    {
        'file': 'packages/shared/config/constant.ts',
        'pattern_id': 'name',
        'marker': 'HOME_CHERRY_DIR',
        'reason': '功能性数据目录常量，改名需消费面审计 + 数据迁移，刻意留',
    },
    {
        'file': 'src/main/index.ts',
        'pattern_id': 'name',
        'marker': '~/.cherrystudio/bin/',
        'reason': '与 HOME_CHERRY_DIR 现状一致的注释，刻意留',
    },
]

actual = [h for h in green['hits'] if not h['whitelisted']]
matched = []
unmatched_expected = []
for exp in EXPECTED:
    hit = next((h for h in actual
                if h['file'] == exp['file'] and h['pattern_id'] == exp['pattern_id']
                and exp['marker'] in h['snippet']), None)
    if hit:
        matched.append({'expected': exp, 'hit': {'file': hit['file'], 'line': hit['line'],
                                                 'pattern_id': hit['pattern_id'],
                                                 'snippet': hit['snippet']}})
    else:
        unmatched_expected.append(exp)

extra = [{'file': h['file'], 'line': h['line'], 'pattern_id': h['pattern_id'],
          'snippet': h['snippet']}
         for h in actual
         if not any(h['file'] == m['hit']['file'] and h['line'] == m['hit']['line']
                    for m in matched)]

result = {
    'expected_count': len(EXPECTED),
    'actual_unwhitelisted_count': len(actual),
    'exact_match': len(actual) == len(EXPECTED) and not unmatched_expected and not extra,
    'matched': matched,
    'missing_expected': unmatched_expected,
    'extra_unexpected': extra,
    'summary': green['summary'],
}
(EV / 'residual_three_check.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))

# ---------------- residual inventory (b1 surface, non-gating) ----------------

FUNCTIONAL = {
    'src/main/services/AnalyticsService.ts',
    'src/main/services/LocalTransferService.ts',
    'src/main/services/NutstoreService.ts',
    'src/main/services/MCPService.ts',
    'src/main/services/mcp/oauth/provider.ts',
    'src/main/services/NodeTraceService.ts',
    'src/main/services/WebviewService.ts',
    'src/main/utils/systemInfo.ts',
    'src/main/services/SelectionService.ts',
    'src/main/knowledge/preprocess/PaddleocrPreprocessProvider.ts',
    'src/main/services/ocr/builtin/PpocrService.ts',
    'src/main/services/agents/services/channels/adapters/discord/DiscordAdapter.ts',
    'packages/shared/utils/index.ts',
}


def classify(hit):
    f = hit['file']
    if f == 'electron-builder.yml':
        return 'B4（D7 更新源）', 'B4/D7'
    if '__tests__' in f or f.endswith('.test.ts') or f.endswith('.test.tsx'):
        return '测试夹具', '随源码批次'
    if f.endswith('.md'):
        return '文档/注释', '随源码批次'
    if f in FUNCTIONAL:
        return '功能性外联标识', '待决策（外联面审计）'
    return '待决策残留', '待决策'


rows = {}
for h in inv['hits']:
    if h['whitelisted']:
        continue
    cat, batch = classify(h)
    r = rows.setdefault(h['file'], {'count': 0, 'cats': {}, 'batch': batch})
    r['count'] += 1
    r['cats'][cat] = r['cats'].get(cat, 0) + 1

lines = []
lines.append('# f30 R1 D3 residual inventory (b1 surface, non-gating reference)\n')
lines.append('> Source: `evidence/scan_inventory_b1_surface.json` '
             '(`--surface b1`, root = `D:\\eureka_agent\\cherry-studio-v1.9`).\n')
s = inv['summary']
lines.append(f'> Totals: files_scanned={s["files_scanned"]}, '
             f'total_hits={s["total_hits"]}, whitelisted={s["whitelisted_hits"]}, '
             f'unwhitelisted={s["unwhitelisted_hits"]}.\n')
lines.append('> Whitelist applied: W-DEP-SCOPE + W-LICENSE + W-DEP-PATH (3 active).\n')
lines.append('> Category is dominant-per-file; per-hit detail in `unwhitelisted_dump.txt`.\n')
lines.append('')
lines.append('## summary (file -> count -> category -> suggested batch)\n')
lines.append('| file | count | category | suggested batch |')
lines.append('|---|---:|---|---|')
for f in sorted(rows):
    r = rows[f]
    if len(r['cats']) == 1:
        cat = next(iter(r['cats']))
    else:
        cat = '混合(' + ', '.join(f'{k}:{v}' for k, v in sorted(r['cats'].items())) + ')'
    lines.append(f'| `{f}` | {r["count"]} | {cat} | {r["batch"]} |')
lines.append('')
lines.append('## the three intentional residues (gating check)\n')
lines.append('| # | file:line | pattern | snippet | disposition |')
lines.append('|---|---|---|---|---|')
for m in matched:
    h = m['hit']
    lines.append(f'| {len([x for x in matched[:matched.index(m)+1]])} | `{h["file"]}:{h["line"]}` | '
                 f'`{h["pattern_id"]}` | `{h["snippet"]}` | {m["expected"]["reason"]} |')
lines.append('')
lines.append('## category legend\n')
lines.append('- **B4（D7 更新源）**: publish/update source URLs; B4 owns replacement.')
lines.append('- **功能性外联标识**: UA / telemetry channel / service discovery / MCP client identity / HTTP headers; '
             'renaming changes external protocol behavior and needs an external-surface audit.')
lines.append('- **待决策残留**: user-visible strings, autostart/backup/drizzle identity, temp-dir names, docs/comments; '
             'needs per-family decision (rename vs keep).')
lines.append('- **测试夹具**: test fixtures/expectations; to be updated with their source batch.')
lines.append('')
lines.append('See `evidence/identity_diff.patch` for the D3 source change set and '
             '`README.md` for the observed follow-ups.')
(EV / 'residual_inventory.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('WROTE residual_inventory.md rows=', len(rows))
