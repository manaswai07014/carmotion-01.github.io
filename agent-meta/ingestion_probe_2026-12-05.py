#!/usr/bin/env python3
"""Read-only probe for auto_wiki_ingestion idle run (2026-12-05).
Does NOT write wiki/DB/triples. Prints census for operator report.
"""
import sys, os, re, json, sqlite3
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE / 'scripts'))
import auto_wiki_ingestion as awi

print("=== BRAND_MODELS census ===")
bm = awi.BRAND_MODELS
print("BRAND_MODELS count:", len(bm))
exists_true = 0
cooldown_ok = 0
rows = []
for brand in bm:
    be = awi.brand_exists(brand)
    try:
        ck = awi.is_cooldown_ok(brand)
    except Exception as e:
        ck = 'ERR:' + str(e)
    if be:
        exists_true += 1
    if ck is True:
        cooldown_ok += 1
    rows.append((brand, be, ck))
for r in rows:
    print("  brand=%-12s brand_exists=%-5s is_cooldown_ok=%s" % r)
print("brand_exists=True: %d/%d ; cooldown_ok=True: %d/%d" % (exists_true, len(bm), cooldown_ok, len(bm)))

print()
print("=== BUG #5: load_trends() vs TRUE All-Keywords values ===")
buggy = awi.load_trends()
trend_path = BASE / 'agent-meta' / 'trend-report.md'
content = trend_path.read_text(encoding='utf-8')
# true values from "## All Keywords" section of pytrends main table
true_main = {}
in_all = False
for line in content.split('\n'):
    if line.startswith('## All Keywords'):
        in_all = True
        continue
    if in_all and line.startswith('## '):
        break
    if in_all:
        m = re.match(r'^- ([^:]+):\s*(\d+)', line.strip())
        if m:
            true_main[m.group(1).strip()] = int(m.group(2))
# true values from RSS v3 probe section
true_rss = {}
in_rss = False
for line in content.split('\n'):
    if line.startswith('### 全部 16 個 keyword'):
        in_rss = True
        continue
    if in_rss and line.startswith('### '):
        break
    if in_rss:
        m = re.match(r'^- ([^:]+):\s*(\d+)', line.strip())
        if m:
            true_rss[m.group(1).strip()] = int(m.group(2))

print("load_trends() output (BUGGY):")
for k, v in sorted(buggy.items(), key=lambda x: -x[1]):
    print("  %-14s = %s" % (k, v))
print("true pytrends '## All Keywords' max:", max(true_main.values()) if true_main else None,
      "argmax:", max(true_main, key=true_main.get) if true_main else None)
print("true RSS v3 max:", max(true_rss.values()) if true_rss else None,
      "argmax:", max(true_rss, key=true_rss.get) if true_rss else None)
if buggy:
    bmax = max(buggy.values())
    tmax = max(true_main.values()) if true_main else 0
    rmax = max(true_rss.values()) if true_rss else 0
    print("INFLATION: buggy_max=%d vs pytrends_true_max=%d (%.2fx) vs rss_true_max=%d (%.2fx)"
          % (bmax, tmax, bmax / tmax if tmax else 0, rmax, bmax / rmax if rmax else 0))
    print("trend weight retained by 2nd brand = %.2f%%" % (100.0 * (sorted(buggy.values())[-2] / bmax) if bmax else 0))

print()
print("=== Scoring wiring: 80% weight structural zero check ===")
blues = awi.load_competitor_blue_ocean()
news = awi.load_news_mentions()
queue = awi.load_queue_priority()
print("competitor(40%%) -> %d entries (type=%s): %s" % (len(blues), type(blues).__name__, list(blues)[:10]))
print("news(30%%)       -> %d brands: %s" % (len(news), sorted(news.items())[:8]))
print("queue(10%%)      -> %d brands: %s" % (len(queue), sorted(queue.items())[:8]))
newsdir = BASE / 'data' / 'daily-news'
print("data/daily-news file count:", len(list(newsdir.glob('*'))) if newsdir.exists() else 'DIR MISSING')
qfile = BASE / 'tasks' / 'queue.jsonl'
qrows = [json.loads(l) for l in qfile.read_text(encoding='utf-8').splitlines() if l.strip()]
print("queue.jsonl rows:", len(qrows), "| keys:", sorted(qrows[0].keys()) if qrows else None)
print("rows containing 'brand' key:", sum(1 for r in qrows if r.get('brand')))
print("rows containing 'keyword' key:", sum(1 for r in qrows if r.get('keyword')))

print()
print("=== Wiki/DB census ===")
for label, pat in [('brand index.md', 'wiki/brands/**/index.md'), ('brand flat .md', 'wiki/brands/*.md'),
                   ('series .md', 'wiki/series/**/*.md'), ('gen .md', 'wiki/generations/**/*.md')]:
    files = list(BASE.glob(pat))
    print("%-16s = %d" % (label, len(files)))
conn = sqlite3.connect(str(BASE / 'data' / 'cars.db'))
for q, label in [('SELECT COUNT(*) FROM brands', 'DB brands'),
                 ('SELECT COUNT(*) FROM series', 'DB series'),
                 ('SELECT COUNT(*) FROM generations', 'DB generations'),
                 ("SELECT COUNT(*) FROM generations WHERE status='published'", 'DB published'),
                 ("SELECT COUNT(*) FROM generations WHERE status='draft'", 'DB draft')]:
    print("%-16s = %s" % (label, conn.execute(q).fetchone()[0]))
conn.close()
triples = BASE / 'memory' / 'triples.jsonl'
if triples.exists():
    print("triples.jsonl lines =", len(triples.read_text(encoding='utf-8').splitlines()))

print()
print("=== Filesystem freshness (mtime) ===")
import datetime
now = datetime.datetime.now()
for rel in ['wiki/index.md', 'memory/triples.jsonl', 'memory/hot-cache.json', 'tasks/queue.jsonl',
            'agent-meta/competitor-analysis-phase2-enhanced.md', 'agent-meta/ingestion-report.md',
            'wiki/log.md', 'data/cars.db']:
    p = BASE / rel
    if p.exists():
        mt = datetime.datetime.fromtimestamp(p.stat().st_mtime)
        print("%-46s %s  (%.1f days old)" % (rel, mt.strftime('%Y-%m-%d %H:%M'), (now - mt).total_seconds() / 86400.0))
    else:
        print("%-46s MISSING" % rel)

print()
print("=== Newest file per wiki layer ===")
for rel in ['wiki/brands', 'wiki/series', 'wiki/generations']:
    d = BASE / rel
    files = [p for p in d.rglob('*.md')] if d.exists() else []
    if files:
        newest = max(files, key=lambda p: p.stat().st_mtime)
        oldest = min(files, key=lambda p: p.stat().st_mtime)
        print("%-20s newest=%s (%s)  oldest=%s (%s)" % (
            rel, newest.name, datetime.datetime.fromtimestamp(newest.stat().st_mtime).strftime('%Y-%m-%d'),
            oldest.name, datetime.datetime.fromtimestamp(oldest.stat().st_mtime).strftime('%Y-%m-%d')))
