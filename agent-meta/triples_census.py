#!/usr/bin/env python3
"""
triples_census.py — read-only census probe for the triples_auto_fill cron job.
Consolidates: triples integrity, contamination, layer/yield census, coverage,
dedup simulation, duplicate-subject detection, and day-diff calculations.

Usage:  .venv/bin/python3 agent-meta/triples_census.py
Never mutates wiki/, DB, or triples.jsonl.
"""
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
TRIPLES = BASE / "memory" / "triples.jsonl"
SCRIPT_DIR = "/home/hermes/.hermes/scripts"
sys.path.insert(0, SCRIPT_DIR)
import triples_auto_fill as taf  # noqa: E402

GENERIC = {"coupe", "s", "sport", "turbo_s", "convertible", "performance",
           "gt2_rs", "gt3_rs", "spider", "cabriolet"}
MARKER = "\U0001F17F"
STRICT = re.compile(r"\*\*🅿️ Node \d+: (.+?) \(([\d–]+)\)\*\*")

now = datetime.now()
print(f"=== ANCHOR {now:%Y-%m-%d %H:%M:%S} ===\n")

# ---------- 1. triples.jsonl integrity ----------
raw = TRIPLES.read_text(encoding="utf-8")
lines = raw.splitlines()
rows, bad = [], 0
for ln in lines:
    if not ln.strip():
        continue
    try:
        rows.append(json.loads(ln))
    except Exception:
        bad += 1
md5 = hashlib.md5(TRIPLES.read_bytes()).hexdigest()
print(f"[1] triples.jsonl lines={len(lines)} parsed={len(rows)} bad_json={bad} "
      f"md5={md5} mtime={datetime.fromtimestamp(TRIPLES.stat().st_mtime):%Y-%m-%d %H:%M}")
print(f"    unique_subjects={len({r.get('s') for r in rows})}  "
      f"predicates={dict(Counter(r.get('p') for r in rows))}")
print(f"    stagnation_days={(now - datetime.fromtimestamp(TRIPLES.stat().st_mtime)).days}")

# ---------- 2. contamination ----------
bad_ye = [(r["s"], r["o"]) for r in rows if r.get("p") == "year_end"
          and (m := re.search(r"\d{4}", str(r["o"]))) and int(m.group()) > 2030]
bad_ys = [(r["s"], r["o"]) for r in rows if r.get("p") == "year_start"
          and (m := re.search(r"\d{4}", str(r["o"]))) and not (1885 <= int(m.group()) <= 2028)]
gen_rows = [r for r in rows if r.get("s") in GENERIC]
print(f"\n[2] bad_year_end={len(bad_ye)}/{sum(1 for r in rows if r.get('p')=='year_end')} "
      f"year_end rows; bad_year_start={len(bad_ys)}")
print(f"    generic_anomaly_rows={len(gen_rows)}/{len(rows)} across "
      f"{len({r['s'] for r in gen_rows})} slugs")

# ---------- 3. HP rows ----------
hp = [r for r in rows if r.get("p") == "official_horsepower"]
rng = [r for r in hp if re.search(r"\d+\s*-\s*\d+", str(r["o"]))]
plain = [r for r in hp if re.fullmatch(r"[\d,]+\s*hp", str(r["o"]).strip())]
cplx = [r for r in hp if r not in rng and r not in plain]
print(f"\n[3] HP rows={len(hp)} range_string={len(rng)} plain_single={len(plain)} complex={len(cplx)}")
for r in cplx:
    print(f"    complex: {r['s']} -> {r['o']!r}")

# ---------- 4. layer census + format breakdown ----------
print("\n[4] LAYER CENSUS (files / 🅿️ markers / strict-regex hits)")
total_marker = total_strict = 0
fmt = defaultdict(int)
for sub in ["brands", "series", "generations", "topics"]:
    root = BASE / "wiki" / sub
    files = markers = strict = 0
    withnodes = []
    if root.exists():
        for p in sorted(root.rglob("*.md")):
            files += 1
            txt = p.read_text(encoding="utf-8", errors="replace")
            m = txt.count(MARKER)
            markers += m
            s = len(STRICT.findall(txt))
            strict += s
            if m:
                withnodes.append((str(p.relative_to(BASE)), m))
            fmt["boldNode **🅿️ Node N:"] += len(re.findall(r"\*\*🅿️ Node \d+:", txt))
            fmt["plainNode 🅿️ Node N:"] += len(re.findall(r"(?<!\*)🅿️ Node \d+:", txt))
            fmt["hashnum 🅿️ #N:"] += len(re.findall(r"🅿️ #\d+:", txt))
            fmt["heading # 🅿️ Name (year)"] += len(re.findall(r"# 🅿️ [^\n]*\(", txt))
    total_marker += markers
    total_strict += strict
    print(f"    {sub:13} files={files:4} markers={markers:4} strict={strict:3} files_with_nodes={len(withnodes)}")
    for k, v in withnodes[:20]:
        print(f"         {k}  markers={v}")
print(f"    TOTAL markers={total_marker} strict_yield={total_strict} "
      f"({100*total_strict/max(1,total_marker):.1f}% of markers)")
print("    FORMAT BREAKDOWN:", dict(fmt))

# ---------- 5. dedup simulation (real scan path) ----------
existing = taf.get_existing_slugs()
would_new = []
skipped_files = []
wiki = BASE / "wiki" / "brands"
for brand_dir in sorted(os.listdir(wiki)):
    full = wiki / brand_dir
    if not full.is_dir():
        skipped_files.append(brand_dir)
        continue
    for n in taf.extract_nodes_from_brand(str(full)):
        if n["slug"] not in existing:
            would_new.append(n)
print(f"\n[5] DEDUP SIM existing_subjects={len(existing)} would_append={len(would_new)}")
print(f"    Bug#1 skipped flat files: {skipped_files}")
for n in would_new:
    print(f"    NEW: {n}")
# parser HP vs stored HP for the 3 harvestable nodes
tmp = Path(tempfile.mkdtemp())
shutil.copy(wiki / "tesla" / "index.md", tmp / "index.md")
print("    parser output for tesla/index.md:")
for n in taf.extract_nodes_from_brand(str(tmp)):
    print(f"      {n['slug']}  hp={n['hp']!r}  years={n['year_start']}-{n['year_end']}")
stored = {(r["s"], r["o"]) for r in rows if r.get("p") == "official_horsepower"}
print("    stored HP for tesla-model-s / tesla-model-x:",
      [o for s, o in stored if s in ("tesla-model-s", "tesla-model-x")])

# ---------- 6. series coverage, two explicit denominators ----------
series_root = BASE / "wiki" / "series"
defA, defB = set(), set()
for p in series_root.rglob("*.md"):
    rel = p.relative_to(series_root).parts
    if len(rel) >= 2:
        defA.add(rel[-2])
        defB.add(rel[-2].replace("-", "_"))
        defB.add(p.stem)
    else:
        defA.add(rel[0])
        defB.add(p.stem)
subs = {r.get("s") for r in rows}
print("\n[6] SERIES -> TRIPLES COVERAGE (single-direction substring, reference def)")
for name, slugs in [("DEF-A dir-slug", defA), ("DEF-B leaf-slug", defB)]:
    s1 = sorted(s for s in slugs if any(s in subj for subj in subs))
    ex = sorted(s for s in slugs if s in subs)
    tk = sorted(s for s in slugs if s and any(
        all(t in subj for t in re.split(r"[-_]", s) if t) for subj in subs))
    print(f"    {name}: total={len(slugs)} single_dir={len(s1)} ({100*len(s1)/len(slugs):.1f}%) "
          f"exact={len(ex)} ({100*len(ex)/len(slugs):.1f}%) token={len(tk)} ({100*len(tk)/len(slugs):.1f}%)")
    print(f"       covered: {s1}")
print(f"    missing (DEF-A sample): {sorted(s for s in defA if not any(s in x for x in subs))[:25]}")

# ---------- 7. upstream **Production** corruption + fabricated URLs ----------
print("\n[7] UPSTREAM CONTAMINATION")
for sub in ["series", "generations"]:
    root = BASE / "wiki" / sub
    nf = nbad = 0
    for p in root.rglob("*.md"):
        txt = p.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"\*\*Production\*\*:\s*([0-9]{4})\s*[–-]\s*([0-9]{4})", txt)
        if m:
            nf += 1
            if int(m.group(2)) > 2030:
                nbad += 1
    print(f"    {sub}: files_with_Production={nf} bad_year_end_gt2030={nbad} ({100*nbad/max(1,nf):.0f}%)")
fab = set()
for sub in ["brands", "series", "generations", "topics"]:
    root = BASE / "wiki" / sub
    if not root.exists():
        continue
    for p in root.rglob("*.md"):
        txt = p.read_text(encoding="utf-8", errors="replace")
        for u in re.findall(r"en\.wikipedia\.org/wiki/([^\s\)\]\"']+)", txt):
            tail = u.rstrip("/").split("/")[-1].lower()
            if tail in GENERIC:
                fab.add(str(p.relative_to(BASE)))
print(f"    fabricated_wikipedia_url_files={len(fab)}")

# ---------- 8. duplicate subjects ----------
print("\n[8] DUPLICATE-SUBJECT ANOMALY")
by_s = defaultdict(list)
for r in rows:
    by_s[r["s"]].append((r["p"], r["o"]))
for s in sorted(by_s):
    m = re.match(r"^(.*)-(\d{4})$", s)
    if m and m.group(1) in by_s:
        print(f"    {m.group(1)} AND {s}  (rows {len(by_s[m.group(1)])}+{len(by_s[s])})")
ys = {s for s, v in by_s.items() if any(p == "year_start" for p, _ in v)}
ye = {s for s, v in by_s.items() if any(p == "year_end" for p, _ in v)}
hp_s = {s for s, v in by_s.items() if any(p == "official_horsepower" for p, _ in v)}
print(f"    subjects_without_year_start: {sorted(ys - ye)}")
print(f"    subjects_without_hp: {sorted(set(by_s) - hp_s)}")

# ---------- 9. DB + freshness ----------
import sqlite3
c = sqlite3.connect(BASE / "data" / "cars.db")
print("\n[9] DB", {t: c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in ["brands", "series", "generations"]},
      "published=", c.execute("SELECT COUNT(*) FROM generations WHERE status='published'").fetchone()[0],
      "draft=", c.execute("SELECT COUNT(*) FROM generations WHERE status='draft'").fetchone()[0])

print("\n[10] FRESHNESS (age in days)")
for f in ["memory/triples.jsonl", "memory/hot-cache.json", "data/cars.db", "tasks/queue.jsonl",
          "wiki/index.md", "agent-meta/lint-report.md", "agent-meta/daily-brief.md",
          "agent-meta/trend-report.md", "agent-meta/competitor-analysis-phase2-enhanced.md",
          "agent-meta/ingestion-report.md", "wiki/log.md"]:
    p = BASE / f
    if p.exists():
        print(f"    {f:52} {(now - datetime.fromtimestamp(p.stat().st_mtime)).total_seconds()/86400:6.1f} d")
    else:
        print(f"    {f:52} MISSING")

# ---------- 11. staleness ----------
print("\n[11] STALE >30d")
for sub in ["brands", "series", "generations"]:
    root = BASE / "wiki" / sub
    files = list(root.rglob("*.md"))
    stale = [p for p in files if (time.time() - p.stat().st_mtime) / 86400 > 30]
    oldest = min(files, key=lambda p: p.stat().st_mtime) if files else None
    od = f"{(time.time()-oldest.stat().st_mtime)/86400:.0f}d {oldest.relative_to(BASE)}" if oldest else "n/a"
    print(f"    {sub}: {len(stale)}/{len(files)} stale; oldest={od}")

# ---------- 12. wiki/log.md race window ----------
lp = BASE / "wiki" / "log.md"
age_h = (time.time() - lp.stat().st_mtime) / 3600
last = lp.read_text().splitlines()[-1]
print(f"\n[12] wiki/log.md age={age_h:.2f}h  SAFE_TO_APPEND={age_h >= 6}")
print(f"     last line: {last[:150]}")

# ---------- 13. last real ingestion ----------
li = BASE / "wiki" / "log-ingestion.md"
if li.exists():
    comp = [l for l in li.read_text().splitlines() if "✓" in l]
    print(f"\n[13] last ingestion completion line: {comp[-1] if comp else 'none'}")
print(f"     today = {date.today().isoformat()}")
