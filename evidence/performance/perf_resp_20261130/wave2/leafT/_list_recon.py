import requests,json
for base,label in [("http://127.0.0.1:23336","core"),("http://127.0.0.1:8770","bridge")]:
    for path in ["/session?limit=3","/api/session?limit=3"]:
        try:
            r=requests.get(base+path,timeout=6)
            t=r.text[:400]
            print(label,path,"->",r.status_code,t.replace("\n"," "))
        except Exception as e:
            print(label,path,"ERR",repr(e)[:120])
