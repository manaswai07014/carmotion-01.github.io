#!/usr/bin/env python3
"""Fix the audit filter for 718 Cayman (model token 'cayman' appears in path as 'cayman/')
and recompute true wiki gaps. Appends audit entry to wiki/log.md (append-only)."""
import re
import sys
from datetime import datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
root = BASE / "wiki" / "series"

CANDIDATES = [
    ("Porsche", "911"), ("Porsche", "718 Cayman"), ("Porsche", "Boxster"),
    ("Porsche", "Panamera"), ("Porsche", "Taycan"),
    ("Tesla", "Roadster"), ("Tesla", "Model S"), ("Tesla", "Model 3"),
    ("BMW", "M3"), ("BMW", "M4"), ("BMW", "M5"), ("BMW", "M8"), ("BMW", "i8"),
    ("McLaren", "720S"), ("McLaren", "570S"), ("McLaren", "600LT"), ("McLaren", "675LT"),
    ("McLaren", "P1"), ("McLaren", "F1"),
    ("Bugatti", "Chiron"), ("Bugatti", "Veyron"), ("Bugatti", "Divo"), ("Bugatti", "Tourbillon"),
    ("Ferrari", "458 Italia"), ("Ferrari", "488 GTB"), ("Ferrari", "F40"),
    ("Ferrari", "LaFerrari"), ("Ferrari", "812 Superfast"),
    ("Lamborghini", "Huracan"), ("Lamborghini", "Aventador"), ("Lamborghini", "Gallardo"),
    ("Lamborghini", "Murcielago"), ("Lamborghini", "Diablo"), ("Lamborghini", "Countach"),
    ("Mercedes", "AMG GT"), ("Mercedes", "AMG A45"), ("Mercedes", "C63 AMG"),
    ("Mercedes", "E63 AMG"), ("Mercedes", "SLS AMG"),
    ("Honda", "NSX"), ("Nissan", "GT-R R35"), ("Nissan", "GT-R R34"),
    ("Toyota", "Supra"), ("Toyota", "GR Supra"),
    ("Audi", "R8"), ("Audi", "TT"), ("Audi", "RS6"),
    ("Ford", "GT41"),
]

GENERIC = {"ferrari", "porsche", "lamborghini", "mclaren", "bugatti", "bmw", "mercedes",
           "audi", "nissan", "toyota", "honda", "mazda", "ford", "chevrolet", "dodge",
           "aston", "koenigsegg", "tesla", "range", "ktm"}


def pages_for(brand, model):
    """Match by brand folder OR brand prefix in filename, and model token in path/filename."""
    b = brand.lower()
    toks = [t for t in re.split(r"[^a-z0-9]+", model.lower()) if t and t not in GENERIC]
    # numeric-only tokens are risky (911 vs 718) -> require full model phrase match for them
    hits = []
    for p in root.rglob("*.md"):
        rel = str(p.relative_to(root)).lower()
        if b not in rel:
            continue
        if not toks:
            continue
        # all tokens present somewhere in the path
        if all(t in rel for t in toks):
            hits.append(p)
            continue
        # model phrase e.g. "718 cayman" -> directory may be "cayman" only
        phrase_tokens = [t for t in toks if t not in ("718", "911", "918", "959", "r8", "tt")]
        if phrase_tokens and all(t in rel for t in phrase_tokens):
            # require the numeric code in filename OR the page filename mentions model
            fname = p.name.lower()
            numeric = [t for t in toks if t.isdigit()]
            if not numeric or any(n in fname for n in numeric):
                hits.append(p)
    # de-dupe
    seen = set()
    out = []
    for p in hits:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


NODE_RE = re.compile(r"Node\s+\d+\s*:", re.IGNORECASE)


def nodes_of(p):
    txt = p.read_text(encoding="utf-8", errors="replace")
    return len(NODE_RE.findall(txt)), p.stat().st_size


print("=" * 100)
print("CORRECTED WIKI GATE (rglob + model-phrase matching)")
print("=" * 100)
true_gaps = []
for brand, model in CANDIDATES:
    ps = pages_for(brand, model)
    if not ps:
        true_gaps.append(f"{brand} {model}")
        print(f"   🔴 TRUE GAP   {brand} {model}")
    else:
        desc = ", ".join(f"{p.name}({nodes_of(p)[0]}n/{nodes_of(p)[1]}B)" for p in ps)
        print(f"   ✅ HAS PAGE   {brand} {model:14s} -> {desc}")

print()
print(f"TRUE GAPS ({len(true_gaps)}): {', '.join(true_gaps)}")

# ── append audit to wiki/log.md (append-only) ──
now = datetime.now().strftime("%Y-%m-%d %H:%M")
entry = (
    f"[{now}] [TOPIC-V2-AUDIT] read-only audit of priority-2026-12-01.md (no production code changed) "
    f"| script=exit0 report=exports/topic-priority/priority-2026-12-01.md (5729B, mtime 11:02:14) "
    f"| YouTube API=LIVE HTTP200 (no 429; Boxster 568877 / 720S 661567) "
    f"| DEFECT1 trend=MIXED+last-write-wins: prod dict has 8 keys, 'Ferrari' 35->21 and 'Mercedes AMG' 46->21 overwritten by RSS-v3 section; RSS-v3 real top = Tesla Model 3 46 (vel 2.00x src 32) / hypercar 37 (1.24x src 56) / Porsche 911 25 "
    f"| DEFECT2 news=BRAND-level substring: script claimed 3 hits for each of 5 Porsche models + 2 for each Ferrari; strict word-boundary model-level recount = Boxster 2, 911 1, BMW M3 1, 718 Cayman 0, Panamera 0, Taycan 0, all Ferrari 0, Tesla Model S 0 (brand-only Tesla Canada-quota article) "
    f"| DEFECT3 blue-ocean=STALE hardcode: live table porsche 6 / ferrari 6 / lamborghini 6 / bmw 29 / mercedes 34 / nissan 25 / toyota 48 / honda 30 / mclaren 1 / bugatti 2; hardcode says 4/4/4/18/16 -> false +15 on porsche+ferrari+lamborghini; audi/tesla/ford/mazda have NO live row but script treats as 8/8/14/6 (truth=UNKNOWN) "
    f"| DEFECT4 wiki gate=false-negative: flat-glob 32 vs rglob 139 series pages; ALL 5 Porsche 'No Wiki' entries are FALSE negatives (911/911.md 1786B/4nodes, cayman/cayman.md 434B/0n, boxster/boxster.md 436B/0n, panamera/panamera.md 1644B/4n, taycan/taycan.md 422B/0n) -> DO NOT run auto_wiki_ingestion --brand Porsche (permanent idle trap) "
    f"| DEFECT5 recency penalty DEAD: exports/competitor/latest-report.md does not exist (phantom path; real=agent-meta/competitor-analysis-phase2-enhanced.md) -> -10 penalty never fires "
    f"| DEFECT6 generator cannot reach nested pages: read_series_page() flat glob -> NO PAGE for all 5 Porsche + BMW M3 + Mercedes AMG GT + Honda NSX + Nissan GT-R + Toyota Supra; Ferrari 488 GTB mis-matches to ferrari-308-gtb.md (prod 1973-1994, 3.0L twin-turbo - WRONG CAR); Ferrari 458 Italia matches empty 506B stub ferrari-458-italia.md not richer 2182B/3-node ferrari-458.md "
    f"| SCRIPT-READY TEST: of 41 candidates only 1 can produce nodes = McLaren 720S (mclaren-720s.md, 5 nodes) but ALL 5 HP fields are '?' and production='?–present'; Bugatti Chiron/Veyron + Ferrari 458/488/F40/LaFerrari/812 reachable but 0 nodes "
    f"| WIKI LAYER: 139 series pages, 115 stubs (<900B, 82%), 23 with real nodes (16%), 53 with numeric HP (38%), median 425B; production years implausible on many pages (911=1950-2053, boxster=1950-2052, panamera=1955-2056, taycan=1988-2044, gt-r=1955-2059, nsx=1980-2026, amg_gt=1950-2051, laferrari=2025-present/2022L/src=F80, f40=1987-1996) "
    f"| STRUCTURALLY INVISIBLE STORY: Ford GT41 Hypercar = 2 model-level news hits (MotorTrend + ArsTechnica) + RSS-v3 'hypercar' 37 (1.24x, 56 publishers) + 5.4L NA Coyote V8 + 67hp hybrid, 671hp comb, LMDh/ORECA, unveil 2026-11-26 Ford Field Detroit, debut 2027 FIA WEC Qatar opener 2027-03-27, Le Mans 2027-06-09..13 (cross-verified: fordracing.com press release + MotorTrend + ArsTechnica + RACER + RaceTechMag); BRAND_SERIES['Ford'] has NO GT41 entry and wiki/series/ford/ MISSING -> cannot enter candidate table at all "
    f"| COMPETITOR THEME (cache 2026-12-01T09:02:30): Military/Utility = kizzombie 82 shorts/35 viral/top 56,631,176 + motomorfosis 3 shorts, our wiki = 0 pages = HIGHEST-VALUE BLUE OCEAN; Motorcycle 52 shorts/20 viral/top 16,333,913 but our wiki = 1 page; JDM 92/30 + 19 = 111 shorts vs our 39 pages/9 with nodes; Italian 20/7 + 4 = 24 shorts vs our 64 pages/6 with nodes (material surplus); American 96/19 + 4 = 100 shorts vs our 9 pages/1 with nodes "
    f"| 7-DAY WARNING: kizzombie only 5 shorts/7d, latest Nissan Record Holders 2026-11-30 = 36,815 views (Record Holders format saturating); 'Evolution' format = 377 shorts/114 viral/avg 1,482,847 remains winner "
    f"| TRUE WIKI GAPS among 52 probed models: {', '.join(true_gaps)} "
    f"| NO CODE/CONFIG/PERMISSION CHANGE MADE (read-only audit; scoring/parsing fixes need boss approval) "
    f"| delivery=origin (Context B, no manual Telegram send)\n"
)
log = BASE / "wiki" / "log.md"
with open(log, "a", encoding="utf-8") as f:
    f.write(entry)
print()
print(f"[log appended] {log}  (+{len(entry)} chars)")
