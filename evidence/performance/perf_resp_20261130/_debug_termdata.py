import requests, time
s='ses_gokixvnami5kqmlxevxt2ri6'
r=requests.get('http://127.0.0.1:23336/api/event?session_id=%s&after_seq=2'%s,stream=True,timeout=(6,2.0))
lines=[]; t=time.monotonic()
try:
    for l in r.iter_lines(decode_unicode=False):
        lines.append(l.decode('utf-8','replace'))
        if len(lines)>40 or time.monotonic()-t>1.5: break
except Exception as e:
    pass
for x in lines:
    print(x[:800])
