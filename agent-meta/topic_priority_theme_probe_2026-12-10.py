#!/usr/bin/env python3
"""Competitor cache theme analysis (read-only, zero API cost) + 488 GTB mis-match trace."""
import json, re
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
AGENT = BASE / "agent-meta"
WIKI = BASE / "wiki" / "series"

d = json.loads((AGENT / "competitor-cache.json").read_text(encoding="utf-8"))
print("cache timestamp:", d.get("timestamp"))
print("top-level keys:", list(d.keys()))

themes = {
    "Military/Utility": ["military", "tank", "armor", "armored", "scania", "truck", "tractor",
                         "volga", "jeere", "deere", "gmc", "iveco", "mack", "volvo", "hummer",
                         "jeep", "land rover", "dodge", "ford"],
    "JDM": ["nissan", "gtr", "skyline", "supra", "honda", "toyota", "mazda", "rx-7", "sylvia", "jdm"],
    "German": ["bmw", "mercedes", "benz", "audi", "porsche", "vw", "volkswagen", "golf", "passat", "opel"],
    "Italian": ["ferrari", "lamborghini", "mclaren", "bugatti", "maserati", "alfa", "fiat", "lancia"],
    "British": ["aston", "bentley", "rolls", "jaguar", "land rover", "mini"],
    "Electric": ["tesla", "electric", "ev ", "lucid", "rivian", "nio", "byd"],
}

print("\n=== THEME CROSS-TAB (shorts / viral>1M / top views) ===")
theme_totals = defaultdict(lambda: {"shorts": 0, "viral": 0, "views": 0, "top": 0})
for ch in ("kiz", "moto"):
    block = d.get(ch) or {}
    shorts = [x for x in (block.get("videos") or []) if x.get("is_short")]
    views_nonzero = sum(1 for s in shorts if (s.get("view_count") or 0) > 0)
    print(f"\n-- {ch}: {len(shorts)} shorts, {views_nonzero} with viewCount>0, subs={block.get('subs')}")
    for name, kws in themes.items():
        hits = [s for s in shorts if any(k in str(s.get("title", "")).lower() for k in kws)]
        viral = [s for s in hits if (s.get("view_count") or 0) > 1_000_000]
        tv = max((s.get("view_count") or 0) for s in hits) if hits else 0
        t = theme_totals[name]
        t["shorts"] += len(hits); t["viral"] += len(viral); t["views"] += tv
        t["top"] = max(t["top"], tv)
        if hits:
            print(f"   {name:20} {len(hits):3} shorts, {len(viral):2} viral, top={tv:,}")

print("\n=== OUR WIKI COVERAGE per theme (wiki/series rglob) ===")
for name, kws in themes.items():
    hits = []
    for f in WIKI.rglob("*.md"):
        st = re.sub(r"[^a-z0-9]+", " ", (str(f.relative_to(WIKI)) + " " + f.stem).lower())
        if any(k.replace(" ", "") in st.replace(" ", "") for k in kws):
            hits.append(f)
    node_pages = 0
    for f in hits:
        t = f.read_text(encoding="utf-8", errors="replace")
        if max(len(re.findall(r"(?:Node\s+\d+\s*:|#\d+\s*:)", t)),
               len(re.findall(re.escape("\U0001F17F\uFE0F"), t))) > 0:
            node_pages += 1
    t = theme_totals[name]
    print(f"   {name:20} competitor {t['shorts']:3} shorts / {t['viral']:2} viral | our wiki {len(hits):3} pages, {node_pages} with nodes")

print("\n=== TOP 10 viral military/utility (both channels) ===")
allv = []
for ch in ("kiz", "moto"):
    for s in (d.get(ch) or {}).get("videos") or []:
        if s.get("is_short"):
            allv.append((ch, s))
kws = themes["Military/Utility"]
mil = [(ch, s) for ch, s in allv if any(k in str(s.get("title", "")).lower() for k in kws)]
mil.sort(key=lambda x: -(x[1].get("view_count") or 0))
for ch, s in mil[:10]:
    print(f"   {s.get('view_count') or 0:>12,}  [{ch}] {str(s.get('title'))[:70]}")

print("\n=== 7-DAY EARLY WARNING (our side, competitor uploads) ===")
cut = datetime.utcnow() - timedelta(days=7)
def pdt(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).replace(tzinfo=None)
    except Exception:
        return None
for ch, label in (("kiz", "@kizzombie"), ("moto", "@motomorfosis")):
    shorts = [x for x in (d.get(ch) or {}).get("videos") or [] if x.get("is_short")]
    recent = [s for s in shorts if (pdt(s.get("published_at")) and pdt(s.get("published_at")) >= cut)]
    recent.sort(key=lambda x: x.get("published_at", ""), reverse=True)
    print(f"   {label}: {len(recent)} shorts in last 7 days")
    for s in recent:
        print(f"      {str(s.get('published_at'))[:10]}  {s.get('view_count') or 0:>10,} views  {str(s.get('title'))[:62]}")

print("\n=== 488 GTB MIS-MATCH TRACE ===")
sys_path = BASE / "scripts"
import sys
sys.path.insert(0, str(sys_path))
import script_generator as sg
series_dir = sg.WIKI_SERIES / "ferrari"
all_files = {p.stem: p for p in series_dir.glob("*.md")}
model_l = "488-gtb"
model_keywords = model_l.replace("-", " ").split()
for kw in model_keywords:
    matches = [p for stem, p in all_files.items() if kw in stem]
    if matches:
        chosen = min(matches, key=lambda p: len(p.stem))
        print(f"   keyword '{kw}' -> {len(matches)} matches, generator picks: {chosen.name}")
        txt = chosen.read_text(encoding="utf-8")
        for line in txt.splitlines()[:12]:
            if line.strip():
                print(f"       | {line[:100]}")
        break
