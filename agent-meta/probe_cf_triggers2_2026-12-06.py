#!/usr/bin/env python3
"""Read-only follow-up: identify every CF Pages deployment trigger type and
what cron fires the mid-day rebuild. Also confirm the CF API per_page limit
that breaks deployment_for_sha().
"""
import json
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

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
            return r.status, json.loads(r.read().decode("utf-8", errors="ignore"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8", errors="ignore"))
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"_error": str(e)[:160]}


token = load_token()
print("=== A. per_page limit test on CF deployments endpoint ===")
for pp in (10, 15, 20, 25, 26, 30, 50):
    code, d = api(f"{CF_API}/accounts/{CF_ACCOUNT_ID}/pages/projects/"
                  f"{CF_PROJECT}/deployments?per_page={pp}", token)
    n = len(d.get("result") or []) if isinstance(d, dict) else 0
    errs = json.dumps(d.get("errors"))[:110] if isinstance(d, dict) else ""
    print(f"   per_page={pp:>3}  HTTP {code}  result={n}  errors={errs}")

print()
print("=== B. deployments per_page=25 with full trigger detail ===")
code, d = api(f"{CF_API}/accounts/{CF_ACCOUNT_ID}/pages/projects/"
              f"{CF_PROJECT}/deployments?per_page=25", token)
for dep in (d.get("result") or []):
    st = dep.get("latest_stage") or {}
    trig = dep.get("deployment_trigger") or {}
    meta = trig.get("metadata") or {}
    created = dep.get("created_on")
    hkt = ""
    try:
        dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
        hkt = dt.astimezone().strftime("%m-%d %H:%M")
    except Exception:
        pass
    print(f"{created} HKT={hkt:11s} env={str(dep.get('environment')):10s} "
          f"stage={str(st.get('name'))}/{str(st.get('status')):7s} "
          f"trigger={str(trig.get('type')):9s} "
          f"sha={(meta.get('commit_hash') or '-')[:8]} "
          f"branch={meta.get('branch') or '-'} "
          f"id={str(dep.get('id'))[:8]}")

print()
print("=== C. ALL Hermes cron jobs (name + schedule + deliver) ===")
jobs_path = Path.home() / ".hermes/cron/jobs.json"
data = json.loads(jobs_path.read_text(encoding="utf-8", errors="ignore"))
jobs = data.get("jobs", data) if isinstance(data, dict) else data
print(f"total jobs: {len(jobs)}")
for j in sorted(jobs, key=lambda x: str(x.get("schedule", {}).get("expr", ""))):
    sch = j.get("schedule") or {}
    expr = sch.get("expr") if isinstance(sch, dict) else sch
    print(f"- {str(expr):16s} | {j.get('name')!r:52s} | deliver={j.get('deliver')!r} | "
          f"enabled={j.get('enabled')} | id={j.get('id')}")
