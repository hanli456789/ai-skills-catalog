#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, time, urllib.request, urllib.parse, os
OUT=os.path.dirname(os.path.abspath(__file__))
QUERIES=[
 ("zh_skill","中文 skill in:name,description,topics"),
 ("marketing_zh","营销 运营 skill in:name,description,topics"),
 ("xhs_media","小红书 自媒体 skill in:name,description,topics"),
 ("pm_skill","产品经理 skill in:name,description,topics"),
 ("office_zh","办公 excel ppt skill in:name,description,topics"),
 ("content_zh","文案 写作 skill in:name,description,topics"),
]
for key,q in QUERIES:
    url="https://api.github.com/search/repositories?"+urllib.parse.urlencode({"q":q,"sort":"stars","order":"desc","per_page":60})
    try:
        req=urllib.request.Request(url,headers={"Accept":"application/vnd.github+json","User-Agent":"skill-catalog-bot"})
        d=json.loads(urllib.request.urlopen(req,timeout=40).read().decode())
        json.dump(d,open(os.path.join(OUT,f"raw_{key}.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
        print(f"[OK] {key} total={d.get('total_count')} got={len(d.get('items',[]))}")
    except Exception as e:
        print("[ERR]",key,e)
    time.sleep(7)
print("DONE")
