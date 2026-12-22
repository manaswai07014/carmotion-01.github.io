#!/usr/bin/env python3
"""Read-only: why do CF Pages builds lag one day behind the posts?

1. List recent CF Pages deployments with trigger type + metadata (ad_hoc vs github).
2. Check for a scheduled second build that made yesterday's posts appear.
3. Read the Hermes cron jobs file for deploy / verify / smoke-test jobs.
"""
import json
import subprocess
import urllib.error
import urllib.request
from datetime import datetime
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


token = load_token()
print("=== 1. CF Pages deployments (30) with trigger detail ===")
d = api(f"{CF_API}/accounts/{CF_ACCOUNT_ID}/pages/projects/{CF_PROJECT}/deployments?per_page=30", token)
rows = d.get("result") or []
print(f"returned: {len(rows)}   api_error={d.get('_error')}")
for dep in rows:
    st = dep.get("latest_stage") or {}
    trig = dep.get("deployment_trigger") or {}
    meta = trig.get("metadata") or {}
    ch = (meta.get("commit_hash") or "")[:8]
    created = dep.get("created_on")
    hkt = ""
    try:
        dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
        hkt = dt.astimezone().strftime("%m-%d %H:%M")
    except Exception:
        pass
    print(f"{created}  HKT={hkt:11s} env={str(dep.get('environment')):10s} "
          f"stage={str(st.get('name'))}/{str(st.get('status')):7s} "
          f"trigger={str(trig.get('type')):8s} sha={ch or '-'} id={str(dep.get('id'))[:8]}")

print()
print("=== 2. per_page=50 sanity (deployment_for_sha uses this) ===")
d50 = api(f"{CF_API}/accounts/{CF_ACCOUNT_ID}/pages/projects/{CF_PROJECT}/deployments?per_page=50", token)
print(f"success={d50.get('success')}  errors={json.dumps(d50.get('errors'))[:200]}")
res50 = d50.get("result") or []
print(f"result len={len(res50)}")

sha = subprocess.run(["git", "rev-parse", "origin/main"], cwd=str(BASE),
                     capture_output=True, text=True).stdout.strip()
print(f"origin/main SHA = {sha}")
exact = [x for x in res50
         if (((x.get("deployment_trigger") or {}).get("metadata") or {}).get("commit_hash")) == sha]
print(f"exact-match deployments for current SHA in per_page=50 list: {len(exact)}")
for x in exact:
    st = x.get("latest_stage") or {}
    print(f"   -> id={x.get('id')} created={x.get('created_on')} stage={st.get('name')}/{st.get('status')}")

print()
print("=== 3. Hermes cron jobs mentioning deploy/verify/smoke/pipeline ===")
jobs_path = Path.home() / ".hermes/cron/jobs.json"
if jobs_path.exists():
    data = json.loads(jobs_path.read_text(encoding="utf-8", errors="ignore"))
    jobs = data.get("jobs", data) if isinstance(data, dict) else data
    for j in jobs:
        blob = " ".join(str(j.get(k, "")) for k in ("name", "schedule", "prompt")).lower()
        if any(k in blob for k in ("deploy", "verify_live", "smoke", "daily_pipeline", "push")):
            print(f"- id={j.get('id')} | name={j.get('name')!r}")
            print(f"    schedule={j.get('schedule')!r} deliver={j.get('deliver')!r} enabled={j.get('enabled')}")
            prompt = str(j.get("prompt", ""))
            print("    prompt:", prompt[:260].replace("\n", " | "))
else:
    print("jobs.json not found")
