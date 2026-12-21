# f37 漂移修复 · 叶 A · 精确复算命令

> 全部只读；与 `REPORT.md` 数字一一对应。PowerShell `python -X utf8`。中文路径一律在脚本内 `Path` 拼接，命令中避免中文实参。

## C1 运行盘点脚本（产出 census.json）

```powershell
python -X utf8 "D:\eureka_agent\test_reports\f37\drift\A\tools\f37drift_census_A.py"
```

预期尾部输出：

```
WROTE D:\eureka_agent\test_reports\f37\drift\A\census.json
elapsed_s=0.08
```

## C2 打印四组摘要 + 非锚点文件

```powershell
python -X utf8 -c "import json;d=json.load(open(r'D:\eureka_agent\test_reports\f37\drift\A\census.json',encoding='utf-8'));g=d['groups'];[print(k,g[k].get('summary'),'NONANCHOR=',g[k].get('non_anchor_files')) for k in ['A1','A2','A3','A4']]"
```

## C3 打印哈希实测

```powershell
python -X utf8 -c "import json;d=json.load(open(r'D:\eureka_agent\test_reports\f37\drift\A\census.json',encoding='utf-8'));print('match',d['hash_test']['match_count'],'mismatch',d['hash_test']['mismatch_count']);[print(c['group'],c['file'],c['block_internal_mutation_changed'],c['body_mutation_changed']) for c in d['hash_test']['counterfactuals']]"
```

预期：`match 6 mismatch 0`，6 行均为 `... False True`（块内改不变 / 正文改变）。

## C4 A1 与 A3 字节一致性

```powershell
python -X utf8 -c "import os,hashlib;a=r'D:\eureka_agent\.trae\documents\archive\anchors\legacy';b=r'D:\eureka_agent\test_reports\f37\hsg\new_standard\documents';fa=set(os.listdir(a));fb=set(os.listdir(b));print('onlyA1',sorted(fa-fb));common=sorted(fa&fb);same=sum(1 for n in common if hashlib.sha256(open(os.path.join(a,n),'rb').read()).hexdigest()==hashlib.sha256(open(os.path.join(b,n),'rb').read()).hexdigest());print('common',len(common),'identical',same)"
```

预期：`onlyA1 ['index.md']`、`common 86 identical 86`。

## C5 字面量 `anchor-header` / `anchor_header` 全仓检索

```powershell
python -X utf8 -c "import os,re;roots=[r'D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约',r'D:\eureka_agent\test_reports\f37',r'D:\eureka_agent\.trae\specs'];pat=re.compile('anchor-header|anchor_header');n=0
for root in roots:
  for dp,dn,fn in os.walk(root):
    for f in fn:
      if f.endswith(('.py','.md','.json','.yaml','.yml')) and pat.search(open(os.path.join(dp,f),encoding='utf-8',errors='ignore').read()): n+=1;print(os.path.join(dp,f))
print('hits',n)"
```

预期：`hits 0`（无输出行）。

## C6 位置无关解析证据（只读检索原文行）

```powershell
python -X utf8 -c "import re;p=r'D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\extractors\l0_declared.py';[print(i,l.rstrip()) for i,l in enumerate(open(p,encoding='utf-8'),1) if 13<=i<=14 or 59<=i<=81 or 104<=i<=115]"
python -X utf8 -c "import re;p=r'D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\validators\anchor_validate.py';[print(i,l.rstrip()) for i,l in enumerate(open(p,encoding='utf-8'),1) if 185<=i<=210 or 744<=i<=759]"
```

## C7 模板"置于文档末尾"原文行

```powershell
python -X utf8 -c "p=r'D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\templates\anchor_doc_template.md';lines=open(p,encoding='utf-8').read().splitlines();[print(i,lines[i-1]) for i in (10,15,19,31)]"
```

预期含：`31 ## 三、声明块（全文唯一，置于文档末尾）`。

## C8 index.md 的"文档头部"原文

```powershell
python -X utf8 -c "p=r'D:\eureka_agent\.trae\documents\archive\anchors\legacy\index.md';print(open(p,encoding='utf-8').read().splitlines()[2])"
```

预期：`> 状态：归档只读。86 个锚点各自成文档；机器声明在每份文档头部的唯一 \`anchor\` 块中，正文供人类阅读。`
