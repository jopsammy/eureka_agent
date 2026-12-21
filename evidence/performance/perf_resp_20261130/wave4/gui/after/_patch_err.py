import io
p = '_after_measure.py'
s = open(p, encoding='utf-8').read()
anchor = '    "在长任务里，检查点为什么必须可独立确认？一句话。",\n]\n'
add = '\nERRKEY = ["无法连接", "fetch failed", "前往设置", "已按中断结算", "收到终态", "检查网络或代理设置"]\n'
assert anchor in s and 'ERRKEY' not in s
s = s.replace(anchor, anchor + add, 1)

old = """    end = state(c)
    seg = read_segments(mark, cherry)
    success = (first_answer is not None)
    fail_reason = None
    if not success:"""
new = """    end = state(c)
    seg = read_segments(mark, cherry)
    try:
        last_txt = c.evaluate(""" + repr(r"""(() => { const a=document.querySelectorAll('.message.message-assistant'); const l=a[a.length-1]; return l?(l.innerText||''):''; })()""") + """) or ''
    except Exception:
        last_txt = ''
    err_hits = [k for k in ERRKEY if k in last_txt]
    success = (first_answer is not None and not err_hits)
    fail_reason = None
    if err_hits:
        fail_reason = 'error_card'
    if not success:"""
assert old in s
s = s.replace(old, new, 1)

old2 = '''        "success": success,
        "fail_reason": fail_reason,'''
new2 = '''        "success": success,
        "fail_reason": fail_reason,
        "error_hits": err_hits,
        "last_asst_tail": (last_txt or "")[-160:],'''
assert old2 in s
s = s.replace(old2, new2, 1)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK', 'ERRKEY' in s, 'last_asst_tail' in s)
