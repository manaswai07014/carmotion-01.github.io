#!/usr/bin/env python3
"""Final read-only evidence pass: trigger types, check-runs, Dec-04 liveness."""
import json
import subprocess
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import verify_live_deploy as v  # noqa: E402

token = v.load_cf_token()

print("=== 1. Deployment trigger types (per_page=25) ===")
d = v.http_json(
    f"{v.CF_API}/accounts/{v.CF_ACCOUNT_ID}/pages/projects/"
    f"{v.CF_PROJECT}/deployments?per_page=25", token)
for dep in (d.get("result") or []):
    trig = dep.get("deployment_trigger") or {}
    meta = trig.get("metadata") or {}
    stage = dep.get("latest_stage") or {}
    print(f"  {str(dep.get('id'))[:8]} {dep.get('environment'):<10} "
          f"type={trig.get('type'):<10} sha={str(meta.get('commit_hash'))[:8]:<9} "
          f"stage={stage.get('name')}/{stage.get('status'):<8} created={dep.get('created_on')}")

print("\n=== 2. GitHub check-runs for last 5 main commits (App binding alive?) ===")
shas = subprocess.run(["git", "log", "-5", "--format=%H %ci %s", "origin/main"],
                      cwd=str(BASE), capture_output=True, text=True).stdout.strip()
tok_path = Path.home() / ".github_token"
gh_tok = ""
if tok_path.exists():
    gh_tok = tok_path.read_text().strip()
for line in shas.splitlines():
    sha = line.split()[0]
    print(f"\n  commit {sha[:8]} {line[9:40]}")
    if not gh_tok:
        print("    (no github token file)")
        continue
    url = (f"https://api.github.com/repos/manaswai07014/carmotion-01.github.io/"
           f"commits/{sha}/check-runs")
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {gh_tok}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "CarMotion-probe",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            j = json.loads(r.read().decode())
        print(f"    check-runs total_count={j.get('total_count')}")
        for cr in (j.get("check_runs") or [])[:5]:
            print(f"      {cr.get('name')} -> {cr.get('status')}/{cr.get('conclusion')}")
    except Exception as e:
        print(f"    check-runs error: {str(e)[:120]}")

print("\n=== 3. Live check Dec-04 + Dec-05 posts ===")
for day in ("2026-12-04", "2026-12-05"):
    posts = sorted((BASE / "website" / "_posts").glob(f"{day}-*.md"))
    for p in posts:
        slug = p.stem[11:]
        url = f"{v.LIVE_BASE}/news/{day[:4]}/{day[5:7]}/{day[8:10]}/{slug}/"
        st, body = v.http_text(url)
        print(f"  {st} {url} bytes={len(body)}")

print("\n=== 4. Sitemap: which Dec dates are present live ===")
st, body = v.http_text(v.LIVE_BASE + "/sitemap.xml")
import re
dates = sorted(set(re.findall(r"/news/(\d{4}/\d{2}/\d{2})/", body or "")))
print(f"  sitemap status={st} unique dates={len(dates)} newest={dates[-8:]}")

print("\n=== 5. Now vs post publish instants ===")
print(f"  now(HKT)   = {datetime.now():%Y-%m-%d %H:%M}")
print(f"  post stamp = 08:00 +0800 for each day's posts")
