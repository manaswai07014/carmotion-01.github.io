#!/usr/bin/env python3
"""Confirm the root cause of the 2026-12-06 live 404: Jekyll future-post exclusion.

Read-only probes against the live site:
  - /sitemap.xml : which post URLs actually exist in the current build
  - homepage HTML: does it list the Dec 6 posts?
  - CF deployment metadata: which SHA / which build time
Also prints the post front-matter date vs build time in UTC for comparison.
"""
import json
import re
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
CF_ENV = Path.home() / ".cfenv"
CF_ACCOUNT_ID = "b3e5ac003d206366f1a64379801164e2"
CF_PROJECT = "carmotion-daily"
CF_API = "https://api.cloudflare.com/client/v4"
LIVE = "https://carmotion-daily.pages.dev"
UA = "Mozilla/5.0 (compatible; CarMotionDaily/1.0)"


def load_token():
    if not CF_ENV.exists():
        return ""
    for line in CF_ENV.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if line.startswith("CF_API_TOKEN="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", errors="ignore")
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read().decode("utf-8", errors="ignore")
        except Exception:
            return e.code, ""
    except Exception as e:
        return 0, str(e)[:160]


def api(url, token):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept": "application/json",
        "Authorization": f"Bearer {token}",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8", errors="ignore"))
    except Exception as e:
        return {"_error": str(e)[:160]}


print("=== A. CF deployment for today's SHA (exact metadata) ===")
token = load_token()
sha = subprocess.run(["git", "rev-parse", "origin/main"], cwd=str(BASE),
                     capture_output=True, text=True).stdout.strip()
d = api(f"{CF_API}/accounts/{CF_ACCOUNT_ID}/pages/projects/{CF_PROJECT}/deployments?per_page=10", token)
for dep in (d.get("result") or []):
    st = dep.get("latest_stage") or {}
    trig = dep.get("deployment_trigger") or {}
    meta = trig.get("metadata") or {}
    ch = meta.get("commit_hash") or ""
    if ch.startswith(sha[:8]):
        created = dep.get("created_on")
        print(f"deployment id      : {dep.get('id')}")
        print(f"created_on (UTC)   : {created}")
        print(f"stage              : {st.get('name')}/{st.get('status')}")
        print(f"trigger type       : {trig.get('type')}")
        print(f"metadata commit    : {ch}   (len={len(ch)})")
        print(f"origin/main SHA    : {sha}   (len={len(sha)})")
        print(f"exact match?       : {ch == sha}")
        try:
            dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
            print(f"build time (HKT)   : {dt.astimezone(timezone.utc).astimezone().isoformat()}")
        except Exception:
            pass
        break

print()
print("=== B. Post front-matter dates vs UTC build time ===")
for p in sorted((BASE / "website/_posts").glob("2026-12-0[456]-*.md")):
    txt = p.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"^date:\s*(.+)$", txt, flags=re.M)
    if not m:
        continue
    raw = m.group(1).strip()
    try:
        dt = datetime.fromisoformat(raw.replace(" +0800", "+08:00"))
    except Exception:
        print(f"{p.name[:45]:47s} date={raw}")
        continue
    print(f"{p.name[:45]:47s} date={raw}  -> UTC {dt.astimezone(timezone.utc).isoformat()}")

print()
print("=== C. Live sitemap: which daily post URLs exist ===")
code, body = fetch(f"{LIVE}/sitemap.xml")
print(f"sitemap HTTP {code}  bytes={len(body)}")
urls = re.findall(r"<loc>([^<]+)</loc>", body)
daily = [u for u in urls if "/news/2026/12/" in u]
print(f"total <loc>={len(urls)}   Dec-2026 news URLs={len(daily)}")
for u in sorted(daily)[-12:]:
    print("   ", u)
print("Dec 6 URLs present in sitemap:",
      any("/news/2026/12/06/" in u for u in daily))

print()
print("=== D. Homepage: does it mention today's posts? ===")
code, home = fetch(f"{LIVE}/")
print(f"homepage HTTP {code}  bytes={len(home)}")
for needle in ("Ford Fiesta", "Honda Prelude", "DeLorean",
               "2026/12/06", "2026/12/05"):
    print(f"   contains {needle!r}: {needle in home}")

print()
print("=== E. _config.yml 'future' setting ===")
cfg = (BASE / "website/_config.yml").read_text(encoding="utf-8", errors="ignore")
future_lines = [ln for ln in cfg.splitlines() if ln.strip().startswith("future")]
print("future: lines ->", future_lines if future_lines else "NONE (Jekyll default = exclude future posts)")
