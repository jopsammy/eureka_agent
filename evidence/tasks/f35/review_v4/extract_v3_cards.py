import re,html,json
s=open(r"modules/模块15_音景资产/REVIEW_V3.html",encoding="utf-8").read()
a=s.find("<section id=\"sounds\""); b=s.find("</section>",a)
sec=s[a:b]
cards=re.findall(r"<article class=\"card.*?</article>",sec,re.S)
def t(x):
    x=re.sub(r"<br\s*/?>","\n",x)
    x=re.sub(r"<[^>]+>"," ",x)
    x=html.unescape(x)
    x=re.sub(r"\s+"," ",x).strip()
    return x
out=[]
for c in cards:
    d={}
    m=re.search(r"data-idx=\"(\d+)\"",c); d["idx"]=m.group(1)
    d["sound_id"]=re.search(r"data-sound-id=\"([^\"]+)\"",c).group(1)
    d["inventory"]=re.search(r"data-inventory=\"([^\"]+)\"",c).group(1)
    d["class"]=re.search(r"data-class=\"([^\"]+)\"",c).group(1)
    d["prio"]=t(re.search(r"<span class=\"prio\">(.*?)</span>",c).group(1))
    d["semantic"]=t(re.search(r"<div class=\"semantic\">(.*?)</div>",c,re.S).group(1))
    d["is_new"]="tag new" in c
    fields=re.findall(r"<div class=\"field\"><span class=\"k\">(.*?)</span><div class=\"v[^\"]*\">(.*?)</div></div>",c,re.S)
    d["fields"]=[(t(k),t(v)) for k,v in fields]
    up=re.search(r"<div class=\"upg\">(.*?)</div>",c,re.S)
    d["upg"]=t(up.group(1)) if up else None
    chips=re.findall(r"<span class=\"delta-chip\">(.*?)</span>\s*</div>",c,re.S)
    d["chips"]=[t(x) for x in re.findall(r"<span class=\"delta-chip\">(.*?)</span>",c,re.S)]
    # raw upg html
    m2=re.search(r"<div class=\"upg\">(.*?)</div>\s*<div class=\"delta-grid\">",c,re.S)
    d["upg_html"]=m2.group(1) if m2 else ""
    out.append(d)
json.dump(out,open(r"test_reports/f35/review_v4/v3_cards_source.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("ok",len(out))
for d in out:
    print(d["idx"],d["sound_id"],d["class"],d["prio"],d["is_new"],[f[0] for f in d["fields"]])
