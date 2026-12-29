#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取 GitHub 上 AI 技能相关仓库，保存原始 JSON。"""
import json, time, urllib.request, urllib.parse, os, sys

OUT = os.path.dirname(os.path.abspath(__file__))

QUERIES = [
    ("topic_claude_skills", "topic:claude-skills"),
    ("topic_agent_skills", "topic:agent-skills"),
    ("topic_claude_code", "topic:claude-code"),
    ("claude_skill_name", "claude skill in:name,description,topics"),
    ("awesome_claude_skills", "awesome claude skills"),
    ("codex_skills", "codex skills in:name,description,topics"),
    ("ai_agent_skills", "ai agent skills in:name,description"),
    ("skills_mcp", "skills mcp in:name,description,topics"),
]

def fetch(url):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "skill-catalog-bot",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))

summary = {}
for key, q in QUERIES:
    url = ("https://api.github.com/search/repositories?"
           + urllib.parse.urlencode({
               "q": q, "sort": "stars", "order": "desc",
               "per_page": 100,
           }))
    try:
        data = fetch(url)
        with open(os.path.join(OUT, f"raw_{key}.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        items = data.get("items", [])
        summary[key] = {"total": data.get("total_count"), "fetched": len(items)}
        print(f"[OK] {key}: total={data.get('total_count')} fetched={len(items)}")
    except Exception as e:
        summary[key] = {"error": str(e)}
        print(f"[ERR] {key}: {e}")
    time.sleep(7)

with open(os.path.join(OUT, "fetch_summary.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)
print("DONE")
