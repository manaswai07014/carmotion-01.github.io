"""Verification pass for the 2026-12-18 topic priority delivery."""
import json, re, pathlib
BASE = pathlib.Path('/home/hermes/car-evolution-project')
audit = json.loads((BASE/'agent-meta/topic_priority_audit_2026-12-18.json').read_text(encoding='utf-8'))
rows = audit['rows']

print('=== Audi TT production news-hit detail (substring false positive) ===')
items = {i['idx']: i for i in audit['items']}
for it in audit['items']:
    blob = (it['title'] + ' ' + it['url']).lower()
    if 'tt' in blob:
        # locate the literal substring context
        pos = blob.find('tt')
        print(f"  #{it['idx']:02d} match='tt' ctx=...{blob[max(0,pos-28):pos+18]}...")
        print(f"       title: {it['title'][:70]}")

print()
print('=== rows for selected candidates ===')
for r in rows:
    if (r['brand'], r['model']) in [('Audi','TT'), ('Audi','RS3'), ('Tesla','Model 3'), ('Tesla','Model S'),
                                    ('Porsche','911'), ('Porsche','Boxster'), ('McLaren','720S'), ('Bugatti','Chiron'),
                                    ('Tesla','Roadster'), ('Lamborghini','Huracan')]:
        pages = '; '.join(f"{p['path']}({p['bytes']}B,{p['nodes']}n)" for p in r['pages']) or 'NO PAGE'
        gen = r['gen']
        g = f"nodes={gen.get('nodes')}" if gen and 'nodes' in gen else f"ERR {gen.get('error')}"
        print(f"  {r['brand']} {r['model']}: total={r['total']} trend={r['trend_raw']} yt={r['yt']}({r['yt_src']}) "
              f"news={r['news_hits']} prod_news={r['prod_news_hits']} gap={r['gap']}({r['gap_src']}) blue={r['blue']}")
        print(f"      pages: {pages}")
        print(f"      generator: {g}")

print()
print('=== Tesla aggregate page ===')
for p in [BASE/'wiki/series/tesla/tesla-models.md', BASE/'wiki/series/tesla/tesla-model-3.md']:
    if p.exists():
        txt = p.read_text(encoding='utf-8', errors='replace')
        NODE = re.compile(r'(?:^|\n)\s*(?:##\s*)?(?:🅿️\s*)?(?:Node\s+|#\s*)(\d+)\s*:')
        nodes = len({m.group(1) for m in NODE.finditer(txt)})
        print(f"  {p.relative_to(BASE)}: {p.stat().st_size}B, nodes={nodes}")
        for line in txt.splitlines():
            if 'Model 3' in line and ('#' in line or 'Node' in line):
                print(f"     {line.strip()[:120]}")
    else:
        print(f"  {p.relative_to(BASE)}: MISSING")

print()
print('=== Porsche 911 page header/specs (known data-error check) ===')
p911 = BASE/'wiki/series/porsche/911/911.md'
if p911.exists():
    for line in p911.read_text(encoding='utf-8', errors='replace').splitlines()[:40]:
        if line.strip(): print('   ', line[:140])

print()
print('=== McLaren 720S page (HP field check) ===')
p = BASE/'wiki/series/mclaren/mclaren-720s.md'
if p.exists():
    txt = p.read_text(encoding='utf-8', errors='replace')
    print('  hp-like values:', re.findall(r'(\d{3,4})\s*(?:hp|PS|bhp)', txt)[:12])
    print('  question-mark HP count:', len(re.findall(r'\?\s*(?:hp|PS)', txt, re.I)))
    for line in txt.splitlines()[:30]:
        if line.strip(): print('   ', line[:130])
