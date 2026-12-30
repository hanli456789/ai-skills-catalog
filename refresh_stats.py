#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每天刷新 catalog.json 里每个仓库的实时数据：收藏数、复刻数、最近推送、语言、许可证、是否归档。

用法：GITHUB_TOKEN=xxx python3 refresh_stats.py
无 token 时会退化为 REST 匿名请求（容易限流，仅本地兜底用）。
"""
import json, os, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CAT = os.path.join(HERE, "data", "catalog.json")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
BATCH = 40


def graphql(query):
    body = json.dumps({"query": query}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": "Bearer " + TOKEN,
            "Content-Type": "application/json",
            "User-Agent": "skills-catalog-refresh",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def main():
    cat = json.load(open(CAT, encoding="utf-8"))
    items = cat["items"]
    if not TOKEN:
        print("ERR: 需要 GITHUB_TOKEN", file=sys.stderr)
        return 1

    updated = 0
    for start in range(0, len(items), BATCH):
        chunk = items[start:start + BATCH]
        parts = []
        for n, it in enumerate(chunk):
            owner, name = it["repo"].split("/", 1)
            parts.append(
                'r%d: repository(owner:"%s", name:"%s"){'
                " stargazerCount forkCount createdAt pushedAt isArchived"
                " primaryLanguage{name} licenseInfo{spdxId}}" % (n, owner, name)
            )
        try:
            data = graphql("query{" + " ".join(parts) + "}")
        except Exception as e:
            print("ERR batch %d: %s" % (start, e), file=sys.stderr)
            continue
        if "errors" in data:
            print("WARN batch %d: %s" % (start, str(data["errors"])[:200]), file=sys.stderr)
        d = (data.get("data") or {})
        for n, it in enumerate(chunk):
            r = d.get("r%d" % n)
            if not r:
                continue
            it["stars"] = r.get("stargazerCount") or 0
            it["forks"] = r.get("forkCount") or 0
            it["archived"] = bool(r.get("isArchived"))
            pushed = (r.get("pushedAt") or "")[:10]
            if pushed:
                it["updated"] = pushed
            created = (r.get("createdAt") or "")[:10]
            if created:
                it["created"] = created
            lang = ((r.get("primaryLanguage") or {}).get("name")) or ""
            if lang:
                it["lang"] = lang
            lic = ((r.get("licenseInfo") or {}).get("spdxId")) or ""
            if lic and lic != "NOASSERTION":
                it["license"] = lic
            updated += 1
        print("batch %d-%d ok" % (start, start + len(chunk) - 1))
        time.sleep(1)

    items.sort(key=lambda i: -(i.get("stars") or 0))
    cat["items"] = items
    cat["total"] = len(items)
    cat["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S+08:00", time.gmtime(time.time() + 8 * 3600))
    json.dump(cat, open(CAT, "w", encoding="utf-8"), ensure_ascii=False)
    print("refreshed %d items" % updated)
    return 0


if __name__ == "__main__":
    sys.exit(main())
