#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""并发抓取 top N 仓库 README，提取安装相关命令与片段。"""
import json, os, re, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

OUT = os.path.dirname(os.path.abspath(__file__))
rows = json.load(open(os.path.join(OUT, "merged_active.json"), encoding="utf-8"))
TOPN = 170
targets = rows[:TOPN]

BRANCHES = ["main", "master"]
FILES = ["README.md", "readme.md", "README.MD", "README", "Readme.md"]

def fetch_one(repo):
    full = repo["full_name"]
    for br in BRANCHES:
        for fn in FILES:
            url = f"https://raw.githubusercontent.com/{full}/{br}/{fn}"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "skill-catalog-bot"})
                with urllib.request.urlopen(req, timeout=12) as r:
                    txt = r.read().decode("utf-8", errors="ignore")
                return full, txt, url
            except urllib.error.HTTPError as e:
                if e.code in (404, 403, 429):
                    continue
                continue
            except Exception:
                continue
    return full, None, None

def extract(txt):
    if not txt:
        return {"cmds": [], "snippet": ""}
    # 代码块
    blocks = re.findall(r"```[a-zA-Z0-9_-]*\n(.*?)```", txt, flags=re.S)
    cmds = []
    pat = re.compile(r"(npx\s+skills\s+add[^\n`]*|git\s+clone[^\n`]*|/plugin\s+(install|marketplace\s+add)[^\n`]*|npm\s+(install|i)\s+[^\n`]*|pnpm\s+add[^\n`]*|pip\s+install[^\n`]*|brew\s+install[^\n`]*|curl[^\n`]*(skills|install)[^\n`]*)", re.I)
    for b in blocks:
        for line in b.splitlines():
            s = line.strip()
            if pat.search(s) and len(s) < 300:
                cmds.append(s)
    # 去重保序
    seen=set(); cmds=[c for c in cmds if not (c in seen or seen.add(c))][:8]
    # 安装章节片段
    snippet=""
    m = re.search(r"(?im)^#{1,4}\s*(install|installation|quick\s*start|getting\s*started|setup|usage|how\s*to\s*install)[^\n]*\n(.*?)(?=\n#{1,4}\s|\Z)", txt)
    if m:
        snippet = re.sub(r"\s+", " ", m.group(2))[:700]
    return {"cmds": cmds, "snippet": snippet}

results={}
with ThreadPoolExecutor(max_workers=6) as ex:
    futs={ex.submit(fetch_one,r): r["full_name"] for r in targets}
    done=0
    for fut in as_completed(futs):
        full, txt, url = fut.result()
        done+=1
        if txt:
            info=extract(txt)
            info["readme_url"]=url
            info["readme_len"]=len(txt)
            results[full]=info
        if done%20==0:
            print(f"done {done}/{TOPN}, ok={len(results)}")

json.dump(results, open(os.path.join(OUT,"readme_extract.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)
print("DONE ok:", len(results))
