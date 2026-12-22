#!/usr/bin/env python3
"""Read-only audit of topic_priority_v2 Top 8 (2026-11-28).
Recomputes: word-boundary news hits, live blue-ocean, rglob wiki coverage,
script_generator.read_series_page() probe, node counts, overview data errors.
Does NOT modify production code or write any wiki/report file.
"""
import json
import re
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
EXPORT = BASE / "exports" / "topic-priority"
TODAY = "2026-11-28"

out = {}

# ---------- 1. Today's script report: candidates + YT totals + scores ----------
rep = (EXPORT / f"priority-{TODAY}.md").read_text(encoding="utf-8")
blocks = re.split(r"\n### ", rep)
today_cands = {}
for b in blocks[1:]:
    head = b.split("\n", 1)[0].strip()
    head = re.sub(r"^\W*\d*\W*\s*", "", head)
    head = re.sub(r"[^\w\s\-]", "", head).strip()
    m = re.search(r"\*\*Score:\s*([\d.]+)/100\*\*\s*\|\s*([✅⚠️].*)", b)
    yt = re.search(r"\*\*YT Search:\*\*\s*(\d+)\s*results", b)
    tr = re.search(r"\*\*Trend:\*\*\s*(\d+)/100", b)
    gp = re.search(r"\*\*Gap:\*\*\s*(\S+)", b)
    if m:
        today_cands[head] = {
            "score": float(m.group(1)),
            "wiki_gate": m.group(2).strip(),
            "yt": int(yt.group(1)) if yt else None,
            "trend": int(tr.group(1)) if tr else None,
            "gap": gp.group(1) if gp else None,
        }
out["today_script_top"] = today_cands

# ---------- 2. YT totals recovery from prior reports (for candidates off-list) ----------
prior_yt = {}
for f in sorted(EXPORT.glob("priority-*.md"), reverse=True)[:10]:
    c = f.read_text(encoding="utf-8")
    for b in re.split(r"\n### ", c)[1:]:
        head = b.split("\n", 1)[0].strip()
        head = re.sub(r"^\W*\d*\W*\s*", "", head)
        head = re.sub(r"[^\w\s\-]", "", head).strip()
        yt = re.search(r"\*\*YT Search:\*\*\s*(\d+)\s*results", b)
        if yt and head not in prior_yt:
            prior_yt[head] = int(yt.group(1))
out["prior_yt_recovered_count"] = len(prior_yt)

# ---------- 3. Live blue-ocean from competitor report table ----------
comp = (BASE / "agent-meta" / "competitor-analysis-phase2-enhanced.md").read_text(encoding="utf-8")
live_gaps = {}
for line in comp.split("\n"):
    m = re.match(r"^\|\s*([A-Za-z][A-Za-z\- ]*?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|", line)
    if m:
        brand = m.group(1).strip().lower()
        live_gaps[brand] = int(m.group(2)) + int(m.group(3))
out["live_blue_ocean"] = live_gaps

# ---------- 4. Wiki coverage via rglob (recursive) ----------
series_dir = BASE / "wiki" / "series"
rglob_pages = {}
for f in series_dir.rglob("*.md"):
    rglob_pages.setdefault(f.parent.name.lower(), []).append(
        {"path": str(f.relative_to(BASE)), "bytes": f.stat().st_size}
    )
out["rglob_series_total"] = sum(len(v) for v in rglob_pages.values())
out["rglob_brand_dirs"] = sorted(rglob_pages.keys())

def find_page(brand, model):
    """Locate a wiki series page for brand/model recursively (tokens must appear in path)."""
    b = brand.lower().replace(" ", "-")
    toks = [t.lower() for t in re.split(r"[\s\-]+", model) if len(t) > 2]
    hits = []
    for f in series_dir.rglob("*.md"):
        rel = str(f.relative_to(series_dir)).lower()
        if b.split("-")[0] in rel and all(t in rel for t in toks):
            hits.append({"path": str(f.relative_to(BASE)), "bytes": f.stat().st_size})
    return hits

# ---------- 5. Wiki page content probe (nodes + overview sanity) ----------
def probe_page(path):
    p = BASE / path
    if not p.exists():
        return {"exists": False}
    txt = p.read_text(encoding="utf-8", errors="replace")
    node_count = len(re.findall(r"^\s*\U0001F17F", txt, re.M)) or len(re.findall(r"^\s*-\s*\*\*(?:Year|年份|HP|馬力)", txt, re.M))
    ov = ""
    m = re.search(r"^##\s*(?:Overview|概述|Overview\s*/\s*Key)", txt, re.M | re.I)
    if m:
        ov = txt[m.end():m.end() + 700]
    return {
        "exists": True,
        "bytes": len(txt.encode()),
        "node_count": node_count,
        "has_table_rows": bool(re.search(r"^\|\s*[A-Za-z0-9]", txt, re.M)),
        "overview_snippet": re.sub(r"\n{2,}", "\n", ov).strip()[:420],
        "years_mentioned": sorted(set(re.findall(r"\b(1[89]\d\d|20[0-5]\d)\b", txt)))[:12],
    }

# ---------- 6. script_generator.read_series_page() probe ----------
sys.path.insert(0, str(BASE / "scripts"))
sg_result = {}
try:
    import script_generator as sg
    for (brand, model) in list(today_cands.keys()):
        pass
    probe_pairs = [
        ("Ferrari", "458 Italia"), ("Ferrari", "488 GTB"), ("Ferrari", "F40"),
        ("Ferrari", "LaFerrari"), ("Ferrari", "812 Superfast"),
        ("Lamborghini", "Huracan"), ("Lamborghini", "Aventador"), ("Lamborghini", "Gallardo"),
        ("Porsche", "911"), ("Mercedes", "AMG GT"), ("Toyota", "Supra"),
        ("McLaren", "720S"), ("Bugatti", "Chiron"),
    ]
    for brand, model in probe_pairs:
        try:
            r = sg.read_series_page(brand, model)
            if r is None:
                sg_result[f"{brand} {model}"] = {"matched": None}
            else:
                sg_result[f"{brand} {model}"] = {
                    "matched": True,
                    "keys": sorted(r.keys()),
                    "nodes": len(r.get("nodes", [])) if isinstance(r, dict) else None,
                    "node_hp_all_q": (
                        all("?" in str(n) for n in r.get("nodes", []))
                        if isinstance(r, dict) and r.get("nodes") else None
                    ),
                    "specs": r.get("specs", r.get("overview", "")) if isinstance(r, dict) else None,
                }
        except Exception as e:
            sg_result[f"{brand} {model}"] = {"error": f"{type(e).__name__}: {e}"}
except Exception as e:
    sg_result["_import_error"] = f"{type(e).__name__}: {e}"
out["script_generator_probe"] = sg_result

# ---------- 7. Wiki page probes for Top 8 candidates ----------
page_probe = {}
for brand, model in [
    ("Ferrari", "458 Italia"), ("Ferrari", "488 GTB"), ("Ferrari", "F40"),
    ("Ferrari", "LaFerrari"), ("Ferrari", "812 Superfast"),
    ("Lamborghini", "Huracan"), ("Lamborghini", "Aventador"), ("Lamborghini", "Gallardo"),
    ("Lamborghini", "Murcielago"),
]:
    hits = find_page(brand, model)
    entry = {"rglob_hits": hits}
    if hits:
        entry["probe"] = probe_page(hits[0]["path"])
    page_probe[f"{brand} {model}"] = entry
out["wiki_page_probe"] = page_probe

# ---------- 8. News items with word-boundary matching ----------
brief = (BASE / "agent-meta" / "daily-brief.md").read_text(encoding="utf-8")
news_items = []
for line in brief.split("\n"):
    line = line.strip()
    m = re.match(r"\*\*\d+\.\*?\s*(?:\[.*?\])?\s*(.+)", line)
    if m and len(m.group(1)) > 10:
        news_items.append(m.group(1).strip())
out["news_item_count"] = len(news_items)

def wb_hits(brand, model):
    hits = []
    bl = brand.lower()
    ml = model.lower()
    for it in news_items:
        low = it.lower()
        m_hit = re.search(r"(?<![a-z0-9])" + re.escape(ml) + r"(?![a-z0-9])", low)
        b_hit = re.search(r"(?<![a-z0-9])" + re.escape(bl) + r"(?![a-z0-9])", low)
        if m_hit or b_hit:
            hits.append({"item": it, "model_match": bool(m_hit), "brand_match": bool(b_hit)})
    return hits

news_probe = {}
for brand, model in [
    ("Ferrari", "458 Italia"), ("Ferrari", "488 GTB"), ("Ferrari", "F40"),
    ("Ferrari", "LaFerrari"), ("Ferrari", "812 Superfast"),
    ("Lamborghini", "Huracan"), ("Lamborghini", "Aventador"), ("Lamborghini", "Gallardo"),
    ("Porsche", "911"), ("Mercedes", "AMG GT"), ("Toyota", "Supra"), ("Bugatti", "Chiron"),
]:
    news_probe[f"{brand} {model}"] = wb_hits(brand, model)
out["news_wb_hits"] = news_probe

# ---------- 9. Trend bases (pytrends All-Keywords + RSS v3 full list) ----------
trend = (BASE / "agent-meta" / "trend-report.md").read_text(encoding="utf-8")
pytrends = {}
rss = {}
in_rss = False
for line in trend.split("\n"):
    if line.startswith("### RSS v3 全"):
        in_rss = True
        continue
    if line.startswith("### ") and "RSS v3" not in line:
        in_rss = False
    m = re.match(r"^- ([^:]+):\s*(\d+)\s*(?:.*?src=(\d+))?", line)
    if m and "RSS v3" not in line and "All Keywords" not in line:
        key = m.group(1).strip()
        if key in ("Mercedes AMG", "JDM", "Ferrari", "BMW M3", "Lamborghini", "Porsche 911",
                   "Tesla Model 3", "GTR R35", "Toyota Supra", "drift car", "hypercar",
                   "GR Supra", "Honda NSX", "Nissan GT-R", "Mazda RX-7", "electric supercar"):
            if in_rss:
                rss[key] = {"score": int(m.group(2)), "src": int(m.group(3) or 0)}
            else:
                pytrends[key] = int(m.group(2))
out["trend_pytrends_all"] = pytrends
out["trend_rss_v3"] = rss
out["rss_data_source_section"] = [
    l for l in trend.split("\n") if l.startswith("- **") and "Google Trends API" in l
]

# ---------- 10. Recency penalty path check ----------
phantom = BASE / "exports" / "competitor" / "latest-report.md"
out["recency_phantom_path_exists"] = phantom.exists()

print(json.dumps(out, ensure_ascii=False, indent=2))
