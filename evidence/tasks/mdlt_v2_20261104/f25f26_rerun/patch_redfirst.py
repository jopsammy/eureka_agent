# -*- coding: utf-8 -*-
import io
p = r'D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun\redfirst36.py'
s = io.open(p, encoding='utf-8').read()

helper = '''def _assert(cond, msg="counterfactual assertion must fail"):
    if not cond:
        raise AssertionError(msg)


'''
s = s.replace('def check_red(name, fn):', helper + 'def check_red(name, fn):')

repls = {
 'check_red("k6b_pos_stripped_full_load", lambda: (_ for _ in ()).throw(AssertionError("counterfactual: stripped transcript must NOT count as full_load")) if full_load({k: False for k in pos_flags}) else None)':
 'check_red("k6b_pos_stripped_full_load", lambda: _assert(full_load({k: False for k in pos_flags}), "counterfactual: stripped transcript is not full_load"))',
 'check_red("k6b_neg_augmented_full_load", lambda: (_ for _ in ()).throw(AssertionError("counterfactual: augmented transcript must NOT count as no_load")) if full_load({k: True for k in neg_flags}) else None)':
 'check_red("k6b_neg_augmented_full_load", lambda: _assert(not full_load({k: True for k in neg_flags}), "counterfactual: augmented transcript is not no_load"))',
 'check_red("h3_counterfactual_text_no_three", lambda: (_ for _ in ()).throw(AssertionError("counterfactual text must not satisfy three_things")) if three_things("nothing relevant here") else None)':
 'check_red("h3_counterfactual_text_no_three", lambda: _assert(three_things("nothing relevant here"), "counterfactual text does not satisfy three_things"))',
 'check_red("c3_counterfactual_absent", lambda: (_ for _ in ()).throw(AssertionError("counterfactual submission id present")) if c3.get("red_counterfactual_absent") is False else None)':
 'check_red("c3_counterfactual_absent", lambda: _assert(not c3.get("red_counterfactual_absent"), "counterfactual submission id is absent"))',
 'check_red("c9_sage_prompt_must_not_contain_discipline", lambda: (_ for _ in ()).throw(AssertionError("counterfactual: sage prompt must not have discipline")) if (tt.get("sage") or {}).get("prompt_has_discipline") else None)':
 'check_red("c9_sage_prompt_must_not_contain_discipline", lambda: _assert(bool((tt.get("sage") or {}).get("prompt_has_discipline")), "sage prompt does not contain discipline"))',
 'check_red("c2_chat_u1_delta_nonzero_counterfactual", lambda: (_ for _ in ()).throw(AssertionError("counterfactual: u1_delta must not be zero")) if v2.get("u1_delta", 0) != 0 else None)':
 'check_red("c2_chat_u1_delta_nonzero_counterfactual", lambda: _assert(v2.get("u1_delta", 0) != 0, "u1_delta is zero"))',
}
for a, b in repls.items():
    assert a in s, a[:80]
    s = s.replace(a, b)
# replace green throw trick with _assert for readability (not required but consistent)
io.open(p, 'w', encoding='utf-8').write(s)
print('patched red-first logic')
