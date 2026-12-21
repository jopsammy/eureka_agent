p = '_after_measure.py'
s = open(p, encoding='utf-8').read()

# signature
s = s.replace(
"""def run_turn(c, prompt, prompt_idx, maxwait, tag, cherry, do_shot=False, shot_name=None, max_no_output=60.0):""",
"""def run_turn(c, prompt, prompt_idx, maxwait, tag, cherry, do_shot=False, shot_name=None, max_no_output=60.0, seen_tails=None):""", 1)

# baseline seen at start
s = s.replace(
"""    t0 = time.time()
    base = state(c)
    base_to = base["to"]
    setres = set_textarea(c, prompt)""",
"""    t0 = time.time()
    seen = set((seen_tails or []) if not isinstance(seen_tails, set) else seen_tails)
    base = state(c)
    base_to = base["to"]
    setres = set_textarea(c, prompt)""", 1)

# novel candidate filter
old = '''        ans = [r for r in recs if r["kind"] == "assistant" and r.get("firstAnswerT") is not None and r["firstAnswerT"] >= t_send - 2]
        if ans:
            pick = min(ans, key=lambda r: r["firstAnswerT"])'''
new = '''        ans = [r for r in recs if r["kind"] == "assistant" and r.get("firstAnswerT") is not None
               and r["firstAnswerT"] >= t_send - 2 and (r.get("tailText") or "").strip()
               and (r.get("tailText") or "").strip() not in seen]
        if ans:
            pick = min(ans, key=lambda r: r["firstAnswerT"])'''
assert old in s
s = s.replace(old, new, 1)

# answer_tail uses picked tail
s = s.replace(
"""            ans_tail = pick.get("tailText") or ans_tail""",
"""            ans_tail = pick.get("tailText") or ans_tail
            first_answer_tail = (pick.get("tailText") or "").strip()""", 1)
s = s.replace(
"""    ans_tail = ''
    local_echo = None""",
"""    ans_tail = ''
    first_answer_tail = ''
    local_echo = None""", 1)
s = s.replace(
"""        "answer_tail": (ans_tail or "")[-160:],""",
"""        "answer_tail": (ans_tail or "")[-160:],
        "answer_tail_full": first_answer_tail,""", 1)

# main warm: load seen and pass; update on success
s = s.replace(
"""        TARGET = 10; CAP = 26
        while st["warm_ok"] < TARGET and st["warm_attempts"] < CAP:""",
"""        TARGET = 10; CAP = 26
        seen_tails = set(st.get("seen_tails", []))
        while st["warm_ok"] < TARGET and st["warm_attempts"] < CAP:""", 1)
s = s.replace(
"""            t = run_turn(c, PROMPTS[pidx], pidx, min(90, max(15, remain() - 6)), f"warm_{aidx}", cherry,
                         do_shot=(st["warm_ok"] == 0 and not ev.get("_warm_shot_done")), shot_name="warm_first.png")""",
"""            t = run_turn(c, PROMPTS[pidx], pidx, min(90, max(15, remain() - 6)), f"warm_{aidx}", cherry,
                         do_shot=(st["warm_ok"] == 0 and not ev.get("_warm_shot_done")), shot_name="warm_first.png",
                         seen_tails=seen_tails)""", 1)
s = s.replace(
"""            if t["success"]:
                st["warm_ok"] += 1
                if t.get("shot"):
                    ev["_warm_shot_done"] = True""",
"""            if t["success"]:
                st["warm_ok"] += 1
                if t.get("answer_tail_full"):
                    seen_tails.add(t["answer_tail_full"])
                    st["seen_tails"] = list(seen_tails)
                if t.get("shot"):
                    ev["_warm_shot_done"] = True""", 1)

open(p, 'w', encoding='utf-8').write(s)
import ast
ast.parse(s)
print('patched novel OK')
