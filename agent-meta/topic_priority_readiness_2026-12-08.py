#!/usr/bin/env python3
"""
Final readiness verification for 2026-12-08 topic priority.
For each high-rank candidate: locate wiki page, count nodes (3 formats),
count usable HP, detect which node format the page uses, and run the real
script_generator dry-run to inspect the produced text quality.
NOTE: script_generator appends a [SCRIPT] line to wiki/log.md even in dry-run
      (known defect 16). No --save => no export to wiki/generations/.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
SERIES = BASE / "wiki/series"
PY = str(BASE / ".venv/bin/python3")

audit = json.loads((BASE / "agent-meta/topic_priority_audit_2026-12-08.json").read_text(encoding="utf-8"))
rows = {f"{r['brand']} {r['model']}": r for r in audit["corrected_top_12"]}

# widen: take top 25 corrected candidates by re-reading the full ranking
full = audit.get("all_ranked")
candidates = [
    "Tesla Model 3", "Bugatti Chiron", "Bugatti Veyron", "Bugatti Centodieci",
    "McLaren 720S", "McLaren 570S", "McLaren 600LT", "Porsche Carrera GT",
    "Ferrari 458 Italia", "Ferrari F40", "Porsche 911", "Lamborghini Huracan",
    "McLaren 675LT", "Porsche 918 Spyder", "Honda NSX",
]

# ── locate pages manually + classify format ──────────────────────────────
def find_page(brand, model):
    bdir = SERIES / brand.lower().replace(" ", "-")
    if not bdir.exists():
        bdir = SERIES / brand.lower().replace(" ", "_")
    if not bdir.exists():
        cands = [d for d in SERIES.iterdir() if d.is_dir() and d.name.startswith(brand.lower()[:5])]
        bdir = cands[0] if cands else None
    if not bdir or not bdir.exists():
        return None
    ml = re.sub(r"[^a-z0-9 ]", " ", model.lower())
    mtoks = set(ml.split())
    best = None
    for f in bdir.rglob("*.md"):
        stem = re.sub(r"[^a-z0-9 ]", " ", f.stem.lower())
        parent = re.sub(r"[^a-z0-9 ]", " ", f.parent.name.lower())
        sc = 0
        if ml and ml in stem:
            sc += 10
        if ml and ml in parent:
            sc += 8
        sc += len(mtoks & set(stem.split())) * 3
        sc += len(mtoks & set(parent.split())) * 2
        if sc > 0 and (best is None or sc > best[0]):
            best = (sc, f)
    return best[1] if best else None


def fmt_of(txt):
    if re.search(r"^##\s+Node\s+\d+\s*:", txt, re.M):
        return "Node N: (generator understands)"
    if re.search(r"#\d+\s*:", txt):
        return "#N: (generator CANNOT parse)"
    if re.search(r"^\|\s*\d+\s*\|", txt, re.M):
        return "table rows (generator CANNOT parse)"
    return "none"


def nodes_of(txt):
    a = len(re.findall(r"^##\s+Node\s+\d+\s*:", txt, re.M))
    b = len(re.findall(r"#\d+\s*:", txt))
    c = len(re.findall(r"^\|\s*\d+\s*\|", txt, re.M))
    return max(a, b, c), a, b, c


out = []
for label in candidates:
    brand, model = label.split(" ", 1)
    f = find_page(brand, model)
    if not f:
        out.append({"candidate": label, "page": None})
        continue
    txt = f.read_text(encoding="utf-8", errors="replace")
    total, a, b, c = nodes_of(txt)
    hp = len(re.findall(r"\d{3,4}\s*hp", txt, re.I))
    # HP on the specific model only (rough): lines mentioning the model token
    model_hp = 0
    for line in txt.split("\n"):
        if re.search(r"\d{3,4}\s*hp", line, re.I) and re.search(
                r"\b" + re.escape(model.split()[0]) + r"\b", line, re.I):
            model_hp += 1
    out.append({
        "candidate": label,
        "page": str(f.relative_to(BASE)),
        "bytes": f.stat().st_size,
        "nodes_total": total, "fmt_NodeN": a, "fmt_hashN": b, "fmt_table": c,
        "format": fmt_of(txt),
        "hp_total": hp, "hp_on_model_lines": model_hp,
        "gen_understands": a > 0,
    })

print("=== WIKI READINESS (rglob, 3 node formats) ===")
for r in out:
    if r["page"] is None:
        print(f"{r['candidate']:20s}  NO PAGE")
        continue
    print(f"{r['candidate']:20s}  {r['page']:52s} {r['bytes']:6d}B  nodes={r['nodes_total']:2d} "
          f"(NodeN={r['fmt_NodeN']} hashN={r['fmt_hashN']} table={r['fmt_table']})  "
          f"hp={r['hp_total']:3d} modelHP={r['hp_on_model_lines']:2d}  {r['format']}")

# ── real generator dry-run for the pages that ARE parseable ─────────────
print("\n=== SCRIPT_GENERATOR DRY-RUN (no --save) ===")
dry = ["Tesla Model 3", "Bugatti Chiron", "McLaren 720S", "Ferrari 458 Italia", "Ferrari F40"]
for label in dry:
    brand, model = label.split(" ", 1)
    p = subprocess.run([PY, "scripts/script_generator.py", brand, model],
                       cwd=BASE, capture_output=True, text=True, timeout=120)
    outp = (p.stdout or "") + (p.stderr or "")
    nodes = len(re.findall(r"Node\s+\d+\s*:", outp))
    print(f"\n--- {label} (exit={p.returncode}) ---")
    lines = [l for l in outp.split("\n") if l.strip()]
    for l in lines[:26]:
        print("   ", l[:150])
    print(f"   [node headers in output: {nodes}]")

# confirm no export was created
gens = BASE / "wiki/generations"
print("\n=== EXPORT CHECK (must be unchanged by dry-run) ===")
for d in sorted(gens.glob("*")):
    print("   ", d.name, d.stat().st_size, "B")
