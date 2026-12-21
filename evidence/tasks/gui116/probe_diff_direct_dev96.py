# -*- coding: utf-8 -*-
import asyncio, json, sys
sys.path.insert(0, r'D:\eureka_agent\test_reports\gui116')
import recon_dev96 as R
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

async def main():
    cdp, ws, tgt = await R.connect()
    sid = await cdp.ev("(()=>{const st=window.store.getState();const c=st.runtime.chat;const m=c.activeSessionIdMap||{};return c.activeAgentId?(m[c.activeAgentId]||null):null})()")
    print('sid', sid)
    for wait in (0, 3, 8, 20):
        if wait: await asyncio.sleep(wait)
        res = await cdp.ev("""(async()=>{const sid=%s;const r=await window.api.idePanel.sessionDiff(sid);return r;})()""" % json.dumps(sid))
        paths = [c['path'] for c in res.get('changed',[])]
        probe = [p for p in paths if 'gui116_probe.txt' in p]
        print('wait', wait, 'count', len(paths), 'probe', probe)
    # direct readFile current
    p = r'D:/eureka_agent/modules/模块8_IDE协同面/gui116_probe.txt'
    rf = await cdp.ev("""(async()=>{try{return await window.api.idePanel.readFile(%s)}catch(e){return {err:String(e)}}})()""" % json.dumps(p))
    print('readFile', str(rf)[:300])
    await ws.close()

asyncio.run(main())
