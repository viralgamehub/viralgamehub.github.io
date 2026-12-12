#!/usr/bin/env python3
"""Build catalog.json for the website from the hub's manifest.json.

Usage:
  python tools/build_catalog.py                # fetch manifest from GitHub
  python tools/build_catalog.py path/to/manifest.json

The GitHub Action in .github/workflows/sync-catalog.yml runs this on a
schedule and commits catalog.json when it changes. games.html and
index.html read catalog.json, so nothing on the site is edited by hand.
"""
import json
import os
import re
import sys
import urllib.request

MANIFEST_URL = "https://raw.githubusercontent.com/voodoo-nicolas/voodoo-game-hub/master/manifest.json"
ART = "media/hub/game_art/{id}/hero.webp"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "catalog.json")


def slug(name):
    # "Puzzle & Board" -> "puzzle" (matches media/<slug>.jpg and old #anchors)
    return re.sub(r"[^a-z0-9]", "", name.split()[0].lower()) or "other"


def load(src):
    if src:
        with open(src, encoding="utf-8") as f:
            return json.load(f)
    with urllib.request.urlopen(MANIFEST_URL, timeout=30) as r:
        return json.load(r)


def build(m):
    cats, seen = [], set()
    for c in m.get("categories", []):
        k = slug(c["name"])
        while k in seen:
            k += "_"
        seen.add(k)
        games = []
        for g in c.get("games", []):
            if g.get("hidden") or g.get("dev_only"):
                continue
            games.append({
                "id": g["id"],
                "t": g.get("title", g["id"]),
                "te": g.get("title_es") or g.get("title", g["id"]),
                "i": g.get("icon", "🎮"),
                "m": g.get("modes", ""),
                "d": g.get("desc", ""),
                "de": g.get("desc_es") or g.get("desc", ""),
                "a": bool(g.get("hero_art")),
                "o": bool(g.get("original")),
                "f": bool(g.get("free")),
                "ad": g.get("added", ""),
            })
        if games:
            cats.append({"k": k, "n": c["name"], "ne": c.get("name_es") or c["name"],
                         "ic": c.get("icon", ""), "g": games})
    total = sum(len(c["g"]) for c in cats)
    return {"total": total, "featured": m.get("featured", []), "cats": cats}


def main():
    data = build(load(sys.argv[1] if len(sys.argv) > 1 else None))
    if data["total"] == 0:
        sys.exit("manifest has no games; refusing to overwrite catalog.json")
    txt = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=False) + "\n"
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(txt)
    print(f"catalog.json: {data['total']} games in {len(data['cats'])} categories")


if __name__ == "__main__":
    main()
