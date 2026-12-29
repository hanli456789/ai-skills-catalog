#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, glob, os, datetime, re

OUT = os.path.dirname(os.path.abspath(__file__))
merged = {}
for fp in glob.glob(os.path.join(OUT, "raw_*.json")):
    d = json.load(open(fp, encoding="utf-8"))
    for it in d.get("items", []):
        fn = it["full_name"]
        if fn not in merged:
            merged[fn] = {
                "full_name": fn,
                "html_url": it["html_url"],
                "description": it.get("description") or "",
                "stars": it["stargazers_count"],
                "forks": it["forks_count"],
                "language": it.get("language"),
                "created_at": it["created_at"],
                "pushed_at": it["pushed_at"],
                "topics": it.get("topics") or [],
                "archived": it.get("archived", False),
                "license": (it.get("license") or {}).get("spdx_id") if it.get("license") else None,
                "sources": [],
            }
        merged[fn]["sources"].append(os.path.basename(fp).replace("raw_","").replace(".json",""))

rows = list(merged.values())
# 以数据中最新 pushed_at 为基准，近 365 天活跃
latest = max(datetime.datetime.fromisoformat(r["pushed_at"].replace("Z","+00:00")) for r in rows)
cutoff = latest - datetime.timedelta(days=365)
print("latest push:", latest.isoformat(), "cutoff:", cutoff.isoformat())

active = [r for r in rows if datetime.datetime.fromisoformat(r["pushed_at"].replace("Z","+00:00")) >= cutoff]
active.sort(key=lambda r: r["stars"], reverse=True)
print("unique:", len(rows), "active_1y:", len(active))

json.dump(active, open(os.path.join(OUT,"merged_active.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)

# 打印 top 180 供人工判读
lines=[]
for i,r in enumerate(active[:180],1):
    lines.append(f"{i:3d}. ★{r['stars']:>7} | {r['full_name']} | {r['language']} | push {r['pushed_at'][:10]} | created {r['created_at'][:10]} | {r['description'][:95]}")
open(os.path.join(OUT,"top180.txt"),"w",encoding="utf-8").write("\n".join(lines))
print("\n".join(lines[:60]))
