import sys, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
c = CDP(port=9333).connect()
c.send("Runtime.enable")
js = r"""(function(){
  try{
    var raw = localStorage.getItem('persist:cherry-studio');
    if(!raw) return 'NONE';
    var o = JSON.parse(raw);
    var s = JSON.parse(o.settings||'{}');
    var before = s.apiServer && s.apiServer.port;
    s.apiServer = Object.assign({}, s.apiServer, {port: 23334});
    o.settings = JSON.stringify(s);
    localStorage.setItem('persist:cherry-studio', JSON.stringify(o));
    var raw2 = localStorage.getItem('persist:cherry-studio');
    var s2 = JSON.parse(JSON.parse(raw2).settings||'{}');
    return JSON.stringify({before: before, after: s2.apiServer && s2.apiServer.port});
  }catch(e){ return 'ERR:'+e; }
})()"""
print(c.evaluate(js))
c.close()
