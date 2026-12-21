from pathlib import Path
p = Path(r'D:\eureka_agent\current-note.md')
s = p.read_text(encoding='utf-8')
needle = '37 browser + 14 Python + typecheck 0 仍成立。'
add = ' **s0601 1.1.0 已落**：subagent_state 增加 evidenceKinds/终态→failed 证据门；A 晚到 cause correction、C 去 remove + lastEvidence/audit；测试 41 renderer / 11 main / 17 synth / 26 Python / 17 hook+callbacks，typecheck 0。'
if 's0601 1.1.0 已落' not in s:
    assert needle in s
    s = s.replace(needle, needle + add, 1)
    p.write_text(s, encoding='utf-8')
    print('current-note updated')
else:
    print('exists')
