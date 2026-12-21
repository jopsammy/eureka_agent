import urllib.request, json, sys, os
OUT = r"D:\eureka_agent\test_reports\search_contract\verify_product_wiring_20261208_154801"
def get(u):
    try:
        with urllib.request.urlopen(u, timeout=8) as r:
            return r.status, r.read().decode("utf-8","replace")
    except Exception as e:
        return None, "ERROR: %r" % (e,)
res = {}
base = "http://127.0.0.1:5173/src/renderer/src/pages/home/Messages/Tools/MessageAgentTools/"
for name in ["types.ts","index.tsx"]:
    st, body = get(base+name)
    res[name] = {"status": st, "len": len(body),
                 "has_classifySearchReceipt": "classifySearchReceipt" in body,
                 "has_normalizeSearchOutput": "normalizeSearchOutput" in body,
                 "has_data_receipt": "data-search-receipt" in body}
st, body = get("http://127.0.0.1:9333/json")
res["cdp_json"] = {"status": st, "raw": body[:1500]}
# endpoint served by vite
st2, body2 = get("http://127.0.0.1:5173/src/renderer/src/aiCore/chunk/handleToolCallChunk.ts")
res["handleToolCallChunk.ts"] = {"status": st2, "len": len(body2), "has_handleToolError": "handleToolError" in body2, "has_isSearchReceiptValue": "isSearchReceiptValue" in body2}
print(json.dumps(res, ensure_ascii=False, indent=2))
with open(os.path.join(OUT,"realmachine_artifact.json"),"w",encoding="utf-8") as f:
    json.dump(res,f,ensure_ascii=False,indent=2)
