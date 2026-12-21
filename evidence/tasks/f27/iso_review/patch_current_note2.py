from pathlib import Path
p = Path(r'D:\eureka_agent\current-note.md')
s = p.read_text(encoding='utf-8')
needle = 'typecheck 0。**仍未闭合**'
add = '**GN-004 A/C 终审（`ses_ea0b28cd0ffebVZVESYwIIyBHQ`）= CAUTION-PASS**：A finish status/C fail-loud 两项 P0 通过；残余 subtree 后代、DONE 块纠正、桥重启、真实 UI/桥、F4/F6/F34、s0601 账本；f27/W1-β 仍不闭合。'
if 'GN-004 A/C 终审' not in s:
    assert needle in s
    s = s.replace(needle, 'typecheck 0。' + add + '**仍未闭合**', 1)
    p.write_text(s, encoding='utf-8')
    print('updated')
else:
    print('exists')
