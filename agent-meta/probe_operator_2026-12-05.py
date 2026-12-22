#!/usr/bin/env python3
"""Operator probes per references/smoke-test-cron-checklist.md (read-only)."""
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import verify_live_deploy as v  # noqa: E402

print("=== NOW ===")
print(f"  {datetime.now():%Y-%m-%d %H:%M} HKT")

print("\n=== 1. Report + memory file stat ===")
files = [
    "agent-meta/daily-brief.md",
    "agent-meta/trend-report.md",
    "agent-meta/competitor-analysis-phase2-enhanced.md",
    "exports/topic-priority/latest-report.md",
    "agent-meta/lint-report.md",
    "wiki/index.md",
    "memory/triples.jsonl",
    "memory/hot-cache.json",
    "agent-meta/pipeline-log-2026-12-05.txt",
]
for f in files:
    p = BASE / f
    if not p.exists():
        print(f"  MISSING | {f}")
        continue
    age_h = (datetime.now().timestamp() - p.stat().st_mtime) / 3600
    print(f"  {age_h:6.1f}h | {p.stat().st_size:>7} B | {f}")

print("\n=== 2. Brief feed line ===")
brief = (BASE / "agent-meta/daily-brief.md").read_text(encoding="utf-8", errors="ignore")
for line in brief.splitlines():
    if "feeds" in line.lower() and ("OK" in line or "❌" in line or "✅" in line):
        print(f"  {line.strip()[:160]}")

print("\n=== 3. Pipeline LLM counters ===")
pl = (BASE / "agent-meta/pipeline-log-2026-12-05.txt").read_text(encoding="utf-8", errors="ignore")
for line in pl.splitlines():
    if "LLM rephrased" in line or "LLM fallback" in line or "Step 4" in line:
        print(f"  {line.strip()[:140]}")

print("\n=== 4. Hermes cron job status ===")
try:
    d = json.load(open("/home/hermes/.hermes/cron/jobs.json"))
    jobs = d.get("jobs", d) if isinstance(d, dict) else d
    for j in jobs:
        print(f"  {str(j.get('name'))[:44]:<44} | {str(j.get('deliver')):<8} | "
              f"{str(j.get('last_status'))[:22]:<22} | {str(j.get('last_error'))[:60]}")
except Exception as e:
    print(f"  error: {e}")

print("\n=== 5. hermes cron doctor ===")
r = subprocess.run(["timeout", "120", "hermes", "cron", "doctor"],
                   capture_output=True, text=True, timeout=180)
print(f"  rc={r.returncode}")
tail = (r.stdout or "") + (r.stderr or "")
for line in tail.splitlines()[-22:]:
    print(f"  {line.rstrip()[:150]}")

print("\n=== 6. Git state ===")
for cmd in (["git", "log", "--oneline", "-1"],
            ["git", "log", "--oneline", "-1", "origin/gh-pages"],
            ["git", "rev-parse", "HEAD"], ["git", "rev-parse", "origin/main"]):
    r = subprocess.run(cmd, cwd=str(BASE), capture_output=True, text=True, timeout=60)
    print(f"  {' '.join(cmd)} -> {r.stdout.strip()[:70]}")

print("\n=== 7. Today's posts count ===")
today = datetime.now().strftime("%Y-%m-%d")
posts = sorted((BASE / "website/_posts").glob(f"{today}-*.md"))
print(f"  {len(posts)} posts: {[p.name[:60] for p in posts]}")

print("\n=== 8. Homepage 'Top 3' block check ===")
st, body = v.http_text(v.LIVE_BASE + "/")
if body:
    m = re.search(r"(Today.{0,40}Top 3)", body, re.I | re.S)
    print(f"  homepage {st} bytes={len(body)}")
    print(f"  'Top 3' heading found: {bool(m)}")
    if m:
        seg = body[m.start(): m.start() + 700]
        links = re.findall(r'href="(/news/[^"]+)"', seg)
        print(f"  links inside block: {links[:6]}")

print("\n=== 9. Backups ===")
bk = sorted((BASE / "data/backups").glob("*.db"), key=lambda p: p.stat().st_mtime)[-3:]
for p in bk:
    age_h = (datetime.now().timestamp() - p.stat().st_mtime) / 3600
    print(f"  {age_h:6.1f}h | {p.stat().st_size:>9} B | {p.name}")
