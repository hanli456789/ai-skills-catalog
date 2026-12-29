#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 catalog.json 内联进 template.html，生成单文件 index.html。"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data", "catalog.json")
TPL = os.path.join(BASE, "template.html")
OUT = os.path.join(BASE, "index.html")

catalog = json.load(open(DATA, encoding="utf-8"))
raw = json.dumps(catalog, ensure_ascii=False)
# 防止 JSON 中出现 </script> 提前闭合脚本块
raw = raw.replace("</", "<\\/")

html = open(TPL, encoding="utf-8").read()
assert "__CATALOG_JSON__" in html, "模板缺少占位符"
html = html.replace("__CATALOG_JSON__", raw)
open(OUT, "w", encoding="utf-8").write(html)

print("written:", OUT, f"{os.path.getsize(OUT)/1024:.0f} KB",
      "items:", catalog["total"], "curated:", catalog["curated_count"])
