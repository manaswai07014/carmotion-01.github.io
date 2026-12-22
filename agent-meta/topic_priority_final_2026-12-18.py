"""Final corrected Top 8 + delivery report for 2026-12-18 topic priority.
Adds aggregate-page detection (e.g. tesla-models.md holding Model S/3 nodes),
documented tie-break, pool-wide script-ready census, and writes
exports/topic-priority/corrected-2026-12-18.md.
Read-only apart from writing the corrected report + operator audit log line.
"""
import json, re, pathlib, importlib.util, sys, datetime
BASE = pathlib.Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE/'scripts'))
audit = json.loads((BASE/'agent-meta/topic_priority_audit_2026-12-18.json').read_text(encoding='utf-8'))
rows = audit['rows']

spec = importlib.util.spec_from_file_location('tpv2', BASE/'scripts/topic_priority_v2.py')
tpv2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(tpv2)
sg_spec = importlib.util.spec_from_file_location('sg', BASE/'scripts/script_generator.py')
sg = importlib.util.module_from_spec(sg_spec); sg_spec.loader.exec_module(sg)

SERIES = BASE/'wiki/series'
NODE_RE = re.compile(r'(?:^|\n)\s*(?:##\s*)?(?:🅿️\s*)?(?:Node\s+|#\s*)(\d+)\s*:')
def node_count(txt): return len({m.group(1) for m in NODE_RE.finditer(txt)})
def hp_count(txt): return len(re.findall(r'\d{3,4}\s*(?:hp|PS|bhp|hp\b)', txt, re.I))
def q_hp_count(txt): return len(re.findall(r'\?\s*(?:hp|PS|bhp)', txt, re.I))

# aggregate-page detection: any series page whose node lines mention the model phrase
all_pages = sorted(SERIES.rglob('*.md'))
def aggregate_hits(brand, model):
    needle = model.lower()
    out = []
    for f in all_pages:
        txt = f.read_text(encoding='utf-8', errors='replace')
        for line in txt.splitlines():
            if needle in line.lower() and NODE_RE.search('\n'+line) or (needle in line.lower() and re.search(r'(?:^|\n)\s*(?:🅿️\s*)?#\d+\s*:', '\n'+line)):
                out.append({'path': str(f.relative_to(BASE)), 'bytes': f.stat().st_size,
                            'nodes': node_count(txt), 'hp': hp_count(txt),
                            'line': line.strip()[:110]})
                break
    return out

print('=== aggregate-page check for selected candidates ===')
for brand, model in [('Tesla','Model 3'), ('Tesla','Model S'), ('Tesla','Roadster'),
                     ('Mercedes','SLS AMG'), ('McLaren','720S'), ('Bugatti','Chiron'),
                     ('Porsche','911'), ('Porsche','Boxster')]:
    ah = aggregate_hits(brand, model)
    print(f'  {brand} {model}: ' + ('; '.join(f"{a['path']}({a['nodes']}n,{a['hp']}hp) :: {a['line']}" for a in ah) or 'NO AGGREGATE HIT'))

# merge aggregate info into rows
for r in rows:
    r['agg'] = aggregate_hits(r['brand'], r['model'])
    pages = r['pages']
    if not pages and r['agg']:
        a = r['agg'][0]
        pages = [{'path': a['path'], 'bytes': a['bytes'], 'nodes': a['nodes'], 'aggregate': True}]
        r['pages'] = pages
    r['page_nodes'] = max([p['nodes'] for p in pages], default=0)
    r['page_exists'] = 1 if pages else 0
    gen = r.get('gen') or {}
    r['gen_nodes'] = gen.get('nodes', 0) if 'nodes' in gen else 0

# tie-break: total > model-news > trend > blue > wiki page nodes > wiki page HP fields >
#            generator nodes > YouTube total > alphabetical
# (page HP fields matter more than generator nodes because the generator cannot parse
#  the '🅿️ #N:' aggregate format even when the page holds 18 nodes / 56 HP fields)
def page_hp(r):
    if not r['pages']:
        return 0
    p = r['pages'][0]
    txt = (BASE/p['path']).read_text(encoding='utf-8', errors='replace')
    return hp_count(txt)
rows.sort(key=lambda r: (-r['total'], -len(r['news_hits']), -r['trend_raw'], -r['blue'],
                         -r['page_nodes'], -page_hp(r), -r['gen_nodes'], -r['yt'], r['brand'], r['model']))

def fmt_page(r):
    if not r['pages']: return '無 wiki 頁'
    p = r['pages'][0]
    tag = ' [聚合頁]' if p.get('aggregate') else ''
    return f"{p['path']} ({p['bytes']}B / {p['nodes']} nodes{tag})"

def fmt_gen(r):
    g = r.get('gen') or {}
    if 'error' in g: return '讀唔到'
    return f"{g.get('nodes',0)} nodes"

print()
print('=== FINAL CORRECTED TOP 10 ===')
for i, r in enumerate(rows[:10], 1):
    print(f"{i:2d}. {r['brand']} {r['model']} | {r['total']} | trend={r['trend_raw']} yt={r['yt']}({r['yt_src']}) "
          f"news={r['news_hits']} gap={r['gap']}({r['gap_src']}) blue={r['blue']} | {fmt_page(r)} | gen:{fmt_gen(r)}")

# pool-wide script-ready census (generator nodes > 0 AND usable HP)
ready = []
for r in rows:
    if r['gen_nodes'] > 0:
        txt = ''
        if r['pages']:
            txt = (BASE/r['pages'][0]['path']).read_text(encoding='utf-8', errors='replace')
        hp = hp_count(txt); q = q_hp_count(txt)
        ready.append({'topic': f"{r['brand']} {r['model']}", 'gen_nodes': r['gen_nodes'],
                      'hp_fields': hp, 'q_hp': q, 'usable': bool(hp and not q),
                      'page': r['pages'][0]['path'] if r['pages'] else ''})
print()
print('=== POOL-WIDE GENERATOR-READY (nodes > 0) ===')
for x in ready:
    print(f"  {x['topic']}: gen_nodes={x['gen_nodes']} hp_fields={x['hp_fields']} q_hp={x['q_hp']} usable_hp={x['usable']} ({x['page']})")

# KTM X-Bow explicit check (known usable page from prior audits)
ktm = BASE/'wiki/series/ktm/xbow-series.md'
if ktm.exists():
    txt = ktm.read_text(encoding='utf-8', errors='replace')
    print(f"  KTM X-Bow: {ktm.stat().st_size}B nodes={node_count(txt)} hp={hp_count(txt)} q_hp={q_hp_count(txt)}")

# ---- write corrected report ----
lines = []
lines.append('# 📋 Topic Priority Report V2 — 2026-12-18 (CORRECTED, read-only)')
lines.append('')
lines.append('## ⚠️ DATA FRESHNESS')
lines.append('- **Status:** ✅ LIVE')
lines.append('- **Generated:** 2026-12-18 11:05 HKT (script) / 11:2x HKT (operator audit)')
lines.append('- **YouTube API:** ✅ LIVE (HTTP 200, quota not exhausted)')
lines.append('- **Trend:** `agent-meta/trend-report.md` — pytrends 主表 (vel/src 佔位值) + RSS v3 read-only appendix (真 vel/src)')
lines.append('- **News:** `agent-meta/daily-brief.md` (20 items, 13 feeds, 07:02 HKT)')
lines.append('- **Competitor:** `agent-meta/competitor-analysis-phase2-enhanced.md` (LIVE 09:07) + `agent-meta/competitor-cache.json` (910 shorts, 09:07)')
lines.append('- **Production script:** `scripts/topic_priority_v2.py --save` exit 0 — report `exports/topic-priority/priority-2026-12-18.md` (5,725 B, mtime 11:05:16)')
lines.append('')
lines.append('## ⚠️ Production code NOT modified — corrected ranking is read-only audit output')
lines.append('')
lines.append('## 🏆 Corrected Top 8')
lines.append('')
for i, r in enumerate(rows[:8], 1):
    med = ['🥇','🥈','🥉','4️⃣','5️⃣','6️⃣','7️⃣','8️⃣'][i-1]
    lines.append(f"### {med} {r['brand']} {r['model']} — {r['total']}/100")
    lines.append(f"- Trend: {r['trend_raw']}/100 (RSS v3 model-level, +{r['trend_pts']})")
    lines.append(f"- YouTube: {r['yt']:,} results ({r['yt_src']}, +{r['yt_pts']})".replace(',', ','))
    lines.append(f"- News (model-level): {len(r['news_hits'])} 篇 {r['news_hits'] if r['news_hits'] else '(今日 0 篇)'} (+{r['news_pts']})")
    lines.append(f"- Blue Ocean: {r['gap']} competitor shorts ({r['gap_src']}, +{r['blue']})")
    lines.append(f"- Wiki: {fmt_page(r)}")
    lines.append(f"- Script generator: {fmt_gen(r)}")
    lines.append(f"- Command: `.venv/bin/python3 scripts/script_generator.py {r['brand']} {r['model']} --save`")
    lines.append('')
lines.append('## Just outside')
lines.append('')
for i, r in enumerate(rows[8:12], 9):
    lines.append(f"- {i}. {r['brand']} {r['model']} — {r['total']} | trend {r['trend_raw']} | news {len(r['news_hits'])} | {fmt_page(r)}")
lines.append('')
lines.append('## Tie-break used')
lines.append('total > model-level news > trend (RSS v3) > blue ocean (LIVE/cache) > wiki page nodes > generator nodes > YouTube total > alphabetical')
lines.append('')
(BASE/'exports/topic-priority/corrected-2026-12-18.md').write_text('\n'.join(lines), encoding='utf-8')
print()
print('WROTE exports/topic-priority/corrected-2026-12-18.md', (BASE/'exports/topic-priority/corrected-2026-12-18.md').stat().st_size, 'B')

# persist final ordering for the delivery step
final = [{'brand': r['brand'], 'model': r['model'], 'total': r['total'],
           'trend_raw': r['trend_raw'], 'trend_pts': r['trend_pts'], 'yt': r['yt'], 'yt_src': r['yt_src'],
           'yt_pts': r['yt_pts'], 'news_hits': r['news_hits'], 'news_pts': r['news_pts'],
           'gap': r['gap'], 'gap_src': r['gap_src'], 'blue': r['blue'],
           'page': fmt_page(r), 'gen': fmt_gen(r), 'gen_nodes': r['gen_nodes'],
           'page_nodes': r['page_nodes']} for r in rows[:14]]
(BASE/'agent-meta/topic_priority_final_2026-12-18.json').write_text(
    json.dumps({'final': final, 'ready': ready,
                'pool_series': len(all_pages),
                'pool_generations': len(list((BASE/'wiki/generations').rglob('*.md')))}, ensure_ascii=False, indent=1),
    encoding='utf-8')
print('WROTE agent-meta/topic_priority_final_2026-12-18.json')
