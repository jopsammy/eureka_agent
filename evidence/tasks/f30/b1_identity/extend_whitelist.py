import difflib
import hashlib
import json
import pathlib

P = pathlib.Path(r'D:\eureka_agent\test_reports\f30\b5_copy\brand_whitelist.json')
OUT = pathlib.Path(r'D:\eureka_agent\test_reports\f30\b1_identity\evidence\whitelist_extension.md')

NEW_ENTRY = '''    },
    {
      "id": "W-DEP-PATH",
      "category": "dependency-identifier",
      "reason": "\u4f9d\u8d56\u547d\u540d\u7a7a\u95f4\u6280\u672f\u6807\u8bc6\u7b26\u7684\u975e\u5f15\u53f7\u90bb\u63a5\u5f62\u6001\uff08--filter @cherrystudio/...\u3001npm:@cherrystudio/...\u3001node_modules/@cherrystudio/... \u7b49\uff09\uff1b\u66ff\u6362\u4f1a\u7834\u574f\u4f9d\u8d56\u89e3\u6790",
      "path_globs": ["**"],
      "pattern_ids": ["*"],
      "line_regex": "(?i)@(cherrystudio|kangfenmao)/",
      "status": "active",
      "added": "2026-10-17"
    }
  ]
}
'''

before_bytes = P.read_bytes()
before_sha = hashlib.sha256(before_bytes).hexdigest()
text = before_bytes.decode('utf-8')

tail = '    }\n  ]\n}\n'
assert text.endswith(tail), 'unexpected tail: ' + repr(text[-80:])
new_text = text[:-len(tail)] + NEW_ENTRY

parsed = json.loads(new_text)
ids = [e['id'] for e in parsed['entries']]
assert ids == ['W-DEP-SCOPE', 'W-LICENSE', 'W-DEP-PATH'], ids

P.write_bytes(new_text.encode('utf-8'))
after_bytes = P.read_bytes()
after_sha = hashlib.sha256(after_bytes).hexdigest()

old_entries = json.loads(before_bytes.decode('utf-8'))['entries']
assert json.dumps(old_entries[0], ensure_ascii=False) == json.dumps(parsed['entries'][0], ensure_ascii=False)
assert json.dumps(old_entries[1], ensure_ascii=False) == json.dumps(parsed['entries'][1], ensure_ascii=False)

diff = ''.join(difflib.unified_diff(
    text.splitlines(keepends=True), new_text.splitlines(keepends=True),
    fromfile='brand_whitelist.json (before)', tofile='brand_whitelist.json (after)', n=4))

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(
    '# f30 R1 D3 whitelist extension (W-DEP-PATH)\n\n'
    '- target: `D:\\eureka_agent\\test_reports\\f30\\b5_copy\\brand_whitelist.json`\n'
    f'- sha256 before: `{before_sha}` ({len(before_bytes)} bytes)\n'
    f'- sha256 after:  `{after_sha}` ({len(after_bytes)} bytes)\n'
    '- change: entries append-only — added `W-DEP-PATH` (dependency-identifier, line_regex `(?i)@(cherrystudio|kangfenmao)/`)\n'
    '- untouched: `W-DEP-SCOPE` / `W-LICENSE` (verified deep-equal after parse)\n'
    f'- note: D2 evidence recorded sha256 of the pre-extension version (`{before_sha}`); this append is intentional (D3 adds the non-quoted dependency-path form). D2 hash references remain valid for that point in time.\n\n'
    '## appended entry\n\n```json\n'
    + json.dumps(parsed['entries'][2], ensure_ascii=False, indent=2)
    + '\n```\n\n## unified diff (before -> after)\n\n```diff\n'
    + diff + '```\n',
    encoding='utf-8')

print('before', before_sha, len(before_bytes))
print('after ', after_sha, len(after_bytes))
print('ids   ', ids)
