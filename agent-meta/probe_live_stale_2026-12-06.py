#!/usr/bin/env python3
"""Read-only diagnosis for the 2026-12-06 smoke-test STALE live-site failure.

Checks (read-only, no deploy triggered, no credentials printed):
  1. CF Pages project source config (repo + branch CF watches)
  2. Recent production deployments for the project
  3. Whether a deployment exists for origin/main SHA
  4. Live URL probes on both candidate domains
  5. GitHub check-runs for the SHA (was a CF build ever queued?)
"""
import json
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
CF_ENV = Path.home() / ".cfenv"
CF_ACCOUNT_ID = "b3e5ac003d206366f1a64379801164e2"
CF_PROJECT = "carmotion-daily"
CF_API = "https://api.cloudflare.com/client/v4"
UA = "Mozilla/5.0 (compatible; CarMotionDaily/1.0)"


def load_token():
    if not CF_ENV.exists():
        return ""
    for line in CF_ENV.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if line.startswith("CF_API_TOKEN="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def api(url, token, method="GET", payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8", errors="ignore"))
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode("utf-8", errors="ignore"))
        except Exception:
            return {"_error": f"HTTP {e.code}"}
    except Exception as e:
        return {"_error": str(e)[:160]}


def probe(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            body = r.read().decode("utf-8", errors="ignore")
            return r.status, len(body), body
    except urllib.error.HTTPError as e:
        return e.code, 0, ""
    except Exception as e:
        return 0, 0, str(e)[:120]


def git(*args):
    r = subprocess.run(["git", *args], cwd=str(BASE), capture_output=True, text=True, timeout=60)
    return r.stdout.strip()


token = load_token()
sha = git("rev-parse", "origin/main")
sha_short = sha[:8] if sha else "unknown"
print(f"origin/main SHA      : {sha_short}")
print(f"CF token present     : {'YES' if token else 'NO'}")
print()

# 1. Project config -> which repo/branch does CF Pages build from?
proj = api(f"{CF_API}/accounts/{CF_ACCOUNT_ID}/pages/projects/{CF_PROJECT}", token)
res = proj.get("result") or {}
src = res.get("source") or {}
print("=== 1. CF Pages project source config ===")
print(json.dumps({
    "name": res.get("name"),
    "production_branch": res.get("production_branch"),
    "source_type": src.get("type"),
    "source_repo": src.get("repo"),
    "source_config": src.get("config"),
    "build_config": res.get("build_config"),
}, indent=2)[:1400])
print()

# 2. Recent production deployments
deps = api(f"{CF_API}/accounts/{CF_ACCOUNT_ID}/pages/projects/{CF_PROJECT}/deployments?per_page=15", token)
rows = deps.get("result") or []
print("=== 2. Recent deployments (newest first) ===")
print(f"total returned: {len(rows)}")
found_sha = False
for d in rows:
    stage = d.get("latest_stage") or {}
    trig = d.get("deployment_trigger") or {}
    meta = trig.get("metadata") or {}
    ch = meta.get("commit_hash") or ""
    env = d.get("environment")
    print(f"- {d.get('created_on')} | env={env} | stage={stage.get('name')}/{stage.get('status')} | "
          f"sha={ch[:8] or '-'} | id={str(d.get('id'))[:8]}")
    if ch and sha and ch.startswith(sha[:8]):
        found_sha = True
print(f"deployment for current SHA ({sha_short}) present in list: {'YES' if found_sha else 'NO'}")
print()

# 3. Explicit lookup for current SHA
dep_sha = api(f"{CF_API}/accounts/{CF_ACCOUNT_ID}/pages/projects/{CF_PROJECT}/deployments?per_page=50", token)
match = None
for d in (dep_sha.get("result") or []):
    meta = ((d.get("deployment_trigger") or {}).get("metadata") or {})
    if meta.get("commit_hash") == sha:
        match = d
        break
print("=== 3. Deployment lookup for current SHA ===")
if match:
    st = match.get("latest_stage") or {}
    print(json.dumps({
        "id": match.get("id"),
        "created_on": match.get("created_on"),
        "environment": match.get("environment"),
        "stage": st,
        "url": match.get("url"),
        "alias": match.get("alias"),
    }, indent=2))
else:
    print("NONE — CF Pages has never built origin/main SHA " + sha_short)
print()

# 4. Live URL probes
print("=== 4. Live URL probes ===")
paths = [
    "/news/2026/12/06/if-the-ford-fiestas-dead-what-small-car-do-you-buy-instead/",
    "/news/2026/12/06/worthy-of-the-name-the-2026-honda-prelude-is-a-hybrid-and-surprisingly/",
    "/news/2026/12/05/1982-delorean-dmc-12-driving-the-car-of-1980s-dreams/",
    "/",
]
for domain in ("https://carmotion-daily.pages.dev", "https://carmotion-01.pages.dev"):
    print(f"-- {domain}")
    for p in paths:
        code, n, body = probe(domain + p)
        marker = ""
        if body:
            marker = " [contains 'Dec 2026' dates?]" if "2026" in body else ""
        print(f"   HTTP {code}  bytes={n:>7}  {p}{marker}")
print()

# 5. GitHub check-runs / statuses for the SHA
print("=== 5. GitHub check-runs + statuses for current SHA ===")
gh_token = ""
gt = Path.home() / ".github_token"
if gt.exists():
    gh_token = gt.read_text(encoding="utf-8", errors="ignore").strip()
if not gh_token:
    print("no ~/.github_token — skipped")
else:
    for endpoint, label in (
        (f"https://api.github.com/repos/manaswai07014/carmotion-01.github.io/commits/{sha}/check-runs", "check-runs"),
        (f"https://api.github.com/repos/manaswai07014/carmotion-01.github.io/commits/{sha}/status", "statuses"),
    ):
        req = urllib.request.Request(endpoint, headers={
            "User-Agent": UA, "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {gh_token}",
        })
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                d = json.loads(r.read().decode("utf-8", errors="ignore"))
        except urllib.error.HTTPError as e:
            d = {"_error": f"HTTP {e.code}"}
        except Exception as e:
            d = {"_error": str(e)[:120]}
        if label == "check-runs":
            cr = d.get("check_runs") or []
            print(f"check-runs total_count={d.get('total_count')} (parsed {len(cr)})")
            for c in cr[:8]:
                print(f"   - {c.get('name')} | {c.get('status')}/{c.get('conclusion')} | {c.get('app',{}).get('slug')}")
        else:
            sts = d.get("statuses") or []
            print(f"statuses count={len(sts)}")
            for s in sts[:8]:
                print(f"   - {s.get('context')} | {s.get('state')} | {s.get('target_url')}")
