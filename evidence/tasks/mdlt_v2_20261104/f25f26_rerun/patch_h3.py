# -*- coding: utf-8 -*-
import io

p = r'D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun\h3_run36.py'
s = io.open(p, encoding='utf-8').read()

old = '''            focus = await c.evaluate(FOCUS_EXPR)
            await c.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter",
                                                    "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13,
                                                    "text": "\\r", "unmodifiedText": "\\r"})
            await c.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter",
                                                    "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
            return machinery, clicked, mode, focus'''

new = '''            # close any popup that the entry click may have opened, then focus
            await c.evaluate("(() => { document.activeElement && document.activeElement.blur && document.activeElement.blur(); return true; })()")
            await c.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape",
                                                    "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27})
            await c.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape",
                                                    "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27})
            await asyncio.sleep(0.3)
            focus = await c.evaluate(FOCUS_EXPR)
            # Enter WITHOUT text (text:"\\r" inserts a newline instead of submitting in this UI)
            await c.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter",
                                                    "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
            await c.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter",
                                                    "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
            await asyncio.sleep(1.5)
            left = await c.evaluate("(() => { const ta=document.querySelector('.inputbar textarea')||document.querySelector('textarea.ant-input'); return ta?ta.value.length:-1; })()")
            send_attempts = 0
            while left and left > 0 and send_attempts < 3:
                send_attempts += 1
                await c.evaluate("""(() => {
                  const cand = Array.from(document.querySelectorAll('i.icon-ic_send, i[aria-label="发送"], button[aria-label="发送"]')).filter(e=>e.offsetParent!==null);
                  if (cand[0]) { cand[0].click(); return true; }
                  const btns = Array.from(document.querySelectorAll('button')).filter(b=>b.offsetParent!==null);
                  if (btns.length) { btns[btns.length-1].click(); return true; }
                  return false;
                })()""")
                await asyncio.sleep(1.5)
                left = await c.evaluate("(() => { const ta=document.querySelector('.inputbar textarea')||document.querySelector('textarea.ant-input'); return ta?ta.value.length:-1; })()")
                if left and left > 0:
                    await c.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter",
                                                            "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
                    await c.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter",
                                                            "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
                    await asyncio.sleep(1.5)
                    left = await c.evaluate("(() => { const ta=document.querySelector('.inputbar textarea')||document.querySelector('textarea.ant-input'); return ta?ta.value.length:-1; })()")
            clicked["after_send_len"] = left
            clicked["send_attempts"] = send_attempts + 1
            return machinery, clicked, mode, focus'''

assert old in s, 'old injection block not found'
s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
