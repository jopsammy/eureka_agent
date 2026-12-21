p = '_after_measure.py'
s = open(p, encoding='utf-8').read()

old = '''        # no output
        if first_answer_raw is None and (time.time() - t0) > max_no_output:
            break'''
new = '''        # fast no-submit detection: composer retained text, no user echo
        if local_echo is None and (time.time() - t0) > 12.0 and (s.get("ta_val") or 0) > 0:
            fail_fast = "no_submit"
            samples.append({"t": round((time.time() - t0) * 1000), "no_submit": True})
            break
        # no output
        if first_answer_raw is None and (time.time() - t0) > max_no_output:
            break'''
assert old in s
s = s.replace(old, new, 1)

# initialize fail_fast
s = s.replace(
"""    send_fallback = None
    send_registered = False""",
"""    send_fallback = None
    send_registered = False
    fail_fast = None""", 1)
# use fail_fast in fail_reason
s = s.replace(
"""    if err_hits:
        fail_reason = 'error_card'
    if not success:
        if first_answer_raw is not None:""",
"""    if err_hits:
        fail_reason = 'error_card'
    if fail_fast:
        fail_reason = fail_fast
    if not success:
        if first_answer_raw is not None:""", 1)
# include fail_fast in return
s = s.replace(
"""        "error_hits": err_hits,""",
"""        "error_hits": err_hits,
        "fail_fast": fail_fast,""", 1)

# warm gap 0.8 -> 1.5
s = s.replace(
"""            widx = st["warm_attempts"] + 1""",
"""            widx = st["warm_attempts"] + 1""", 1)  # noop guard
s = s.replace(
"""            pidx = (aidx) % len(PROMPTS)
            time.sleep(0.8)""",
"""            pidx = (aidx) % len(PROMPTS)
            time.sleep(1.5)""", 1)

open(p, 'w', encoding='utf-8').write(s)
import ast
ast.parse(s)
print('patched nosubmit OK')
