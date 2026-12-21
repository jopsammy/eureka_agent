import glob, os
base = r"D:\eureka_agent\.trae\documents"
out = r"D:\eureka_agent\test_reports\search_contract\verify_product_wiring_20261208_154801\wpd_wfts_doc.md"
hits = [p for p in glob.glob(os.path.join(base,"*.md")) if "WPD_WFTS" in os.path.basename(p)]
print("HITS:", [os.path.basename(h) for h in hits])
if hits:
    with open(hits[0],"r",encoding="utf-8",errors="replace") as f:
        txt=f.read()
    with open(out,"w",encoding="utf-8") as f:
        f.write(txt)
    print("LEN", len(txt))
