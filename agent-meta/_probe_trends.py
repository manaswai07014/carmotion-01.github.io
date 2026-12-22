import sys, re, json, os
sys.path.insert(0, '/home/hermes/car-evolution-project/scripts')
import auto_wiki_ingestion as awi

BASE = '/home/hermes/car-evolution-project'
trend_path = os.path.join(BASE, 'agent-meta', 'trend-report.md')

# 1) what the script actually used (BUG #5 path)
script_trends = awi.load_trends()

# 2) strict parse of "## All Keywords" section: "- <keyword>: <score>"
strict = {}
with open(trend_path, encoding='utf-8') as f:
    lines = f.read().split('\n')

in_all = False
for line in lines:
    if line.strip().lower().startswith('## all keywords'):
        in_all = True
        continue
    if in_all and line.strip().startswith('##'):
        break
    if in_all:
        m = re.match(r'^\s*-\s*([^:]+):\s*(\d+)', line)
        if m:
            strict[m.group(1).strip()] = int(m.group(2))

print('=== SCRIPT load_trends() (BUG #5 path) ===')
for k, v in sorted(script_trends.items(), key=lambda x: -x[1]):
    print(f'{k}: {v}')

print('\n=== STRICT parse of All Keywords (first 25) ===')
for i, (k, v) in enumerate(sorted(strict.items(), key=lambda x: -x[1])[:25], 1):
    print(f'{i}. {k}: {v}')

# 3) derive true brand-level max by summing keyword scores per brand keyword prefix
BRAND_MODELS = awi.BRAND_MODELS
brand_scores = {}
for brand in BRAND_MODELS:
    total = sum(v for k, v in strict.items() if k.lower().startswith(brand.lower()))
    if total:
        brand_scores[brand] = total

print('\n=== TRUE brand totals (sum of matching keyword scores) ===')
for k, v in sorted(brand_scores.items(), key=lambda x: -x[1])[:12]:
    print(f'{k}: {v}')

print('\n=== max_trend comparison ===')
print('script max_trend (used as denominator):', max(script_trends.values()) if script_trends else 0)
true_brand_max = max(brand_scores.values()) if brand_scores else 0
print('true brand max (summed):', true_brand_max)
if script_trends and true_brand_max:
    print(f'inflation factor: {max(script_trends.values()) / true_brand_max:.2f}x')
    for b in sorted(brand_scores, key=lambda x: -brand_scores[x])[:5]:
        norm = brand_scores[b] / true_brand_max
        inflated = (script_trends.get(b, 0) / max(script_trends.values())) if max(script_trends.values()) else 0
        print(f'  {b}: true_norm={norm:.4f} script_norm={inflated:.4f} loss={(1-norm)*100:.2f}%')

# 4) data source wiring health
print('\n=== score input wiring ===')
comp_v1 = os.path.join(BASE, 'agent-meta', 'competitor-report.md')
comp_v2 = os.path.join(BASE, 'agent-meta', 'competitor-analysis-phase2-enhanced.md')
for p in (comp_v1, comp_v2):
    if os.path.exists(p):
        import time
        print(f'{os.path.basename(p)}: mtime={time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(p)))} size={os.path.getsize(p)}')
    else:
        print(f'{os.path.basename(p)}: MISSING')
dn = os.path.join(BASE, 'data', 'daily-news')
if os.path.isdir(dn):
    print('data/daily-news files:', len([f for f in os.listdir(dn) if os.path.isfile(os.path.join(dn, f))]))
else:
    print('data/daily-news: DIR MISSING')
q = os.path.join(BASE, 'tasks', 'queue.jsonl')
if os.path.exists(q):
    with open(q, encoding='utf-8') as f:
        rows = [json.loads(x) for x in f.read().split('\n') if x.strip()]
    print('queue rows:', len(rows), '| first row keys:', list(rows[0].keys()) if rows else 'n/a')
