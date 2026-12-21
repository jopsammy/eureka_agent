p = '_after_measure.py'
s = open(p, encoding='utf-8').read()

# 1) capture tailText in recorder (assistant/think/user)
s = s.replace(
"""    r={id:W.seq++, kind:k, firstT:now(), firstLen:len,""",
"""    r={id:W.seq++, kind:k, firstT:now(), firstLen:len, tailText:(el.innerText||'').slice(-300),""", 1)
s = s.replace(
"""    if(r.kind==='assistant'){
      const tt=thinkTextLen(el);""",
"""    r.tailText=(el.innerText||'').slice(-300);
    if(r.kind==='assistant'){
      const tt=thinkTextLen(el);""", 1)

# 2) SNAP includes tailText
s = s.replace(
"""    thinkVisLen:r.thinkVisLen,firstThinkVisT:r.firstThinkVisT})));""",
"""    thinkVisLen:r.thinkVisLen,firstThinkVisT:r.firstThinkVisT,tailText:r.tailText})));""", 1)

# 3) install(): force fresh recorder each script run
s = s.replace(
"""def install(c):
    try:
        return c.evaluate(INSTALL_JS)""",
"""def install(c):
    try:
        c.evaluate("try{window.__a4=undefined;delete window.__a4;}catch(e){}")
        return c.evaluate(INSTALL_JS)""", 1)

# 4) track answer tail text in run_turn
s = s.replace(
"""    first_answer_len = None
    local_echo = None""",
"""    first_answer_len = None
    ans_tail = ''
    local_echo = None""", 1)
s = s.replace(
"""            if first_answer is None:
                first_answer = round(pick["firstAnswerT"] - t_send, 1)
                first_answer_len = pick.get("firstAnswerLen")""",
"""            ans_tail = pick.get("tailText") or ans_tail
            if first_answer is None:
                first_answer = round(pick["firstAnswerT"] - t_send, 1)
                first_answer_len = pick.get("firstAnswerLen")""", 1)

# 5) error check uses ans_tail first
s = s.replace(
"""    err_hits = [k for k in ERRKEY if k in last_txt]""",
"""    err_hits = [k for k in ERRKEY if k in (ans_tail or '')]
    if not err_hits:
        err_hits = [k for k in ERRKEY if k in last_txt]""", 1)
s = s.replace(
"""        "last_asst_tail": (last_txt or "")[-160:],""",
"""        "last_asst_tail": (last_txt or "")[-160:],
        "answer_tail": (ans_tail or "")[-160:],""", 1)

open(p, 'w', encoding='utf-8').write(s)
import ast
ast.parse(s)
print('patched text OK')
