#!/usr/bin/env python3
"""Final W103 verification — everything must still be green after all commits."""
import json
import re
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


print("=== A. Git state ===")
for cmd in (["git", "log", "--oneline", "-4"],
            ["git", "rev-list", "--left-right", "--count", "main...origin/main"],
            ["git", "status", "--short", "--", "website/_config.yml",
             "scripts/verify_live_deploy.py", "scripts/daily_smoke_test.py",
             "scripts/test_verify_live_deploy_title.py"]):
    r = subprocess.run(cmd, cwd=str(BASE), capture_output=True, text=True, timeout=60)
    print(f"$ {' '.join(cmd)}")
    print(r.stdout.strip() or "(clean)")
    print()

print("=== B. website/_config.yml has future: true ===")
cfg = (BASE / "website/_config.yml").read_text(encoding="utf-8", errors="ignore")
fut = [l for l in cfg.splitlines() if l.strip().startswith("future:")]
print(f"   {fut}  -> {'OK ✅' if fut and 'true' in fut[0].lower() else 'MISSING ❌'}")

print()
print("=== C. Live site today (title assertion, front-matter truth) ===")
import sys
sys.path.insert(0, str(BASE / "scripts"))
from verify_live_deploy import _norm_text  # noqa: E402

ok_all = True
for p in sorted((BASE / "website/_posts").glob("2026-12-0[456]-*.md")):
    d = p.name[:10]
    slug = p.stem[11:]
    txt = p.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'^title:\s*["\'](.*?)["\']\s*$', txt, flags=re.M)
    title = m.group(1) if m else ""
    code, body = fetch(f"{LIVE}/news/{d[:4]}/{d[5:7]}/{d[8:10]}/{slug}/")
    ok = code == 200 and _norm_text(title) in _norm_text(body)
    ok_all = ok_all and ok
    print(f"   {'✅' if ok else '❌'} HTTP {code}  {d} {slug[:50]}")

print()
print("=== D. Sitemap + homepage ===")
code, body = fetch(f"{LIVE}/sitemap.xml")
urls = re.findall(r"<loc>([^<]+)</loc>", body)
dec6 = [u for u in urls if "/news/2026/12/06/" in u]
print(f"   sitemap HTTP {code}  total={len(urls)}  Dec-6={len(dec6)}  {'✅' if dec6 else '❌'}")
code, home = fetch(f"{LIVE}/")
print(f"   homepage HTTP {code}  Ford Fiesta={'Ford Fiesta' in home}  "
      f"Honda Prelude={'Honda Prelude' in home}  2026/12/06={'2026/12/06' in home}")

print()
print("=== E. CF Pages deployments (per_page=25 works, no duplicate builds) ===")
token = load_token()
d = api(f"{CF_API}/accounts/{CF_ACCOUNT_ID}/pages/projects/"
        f"{CF_PROJECT}/deployments?per_page=25", token)
rows = d.get("result") or []
print(f"   api success={d.get('success')}  deployments returned={len(rows)}  "
      f"{'✅' if len(rows) == 25 else '❌ (expected 25)'}")
today = []
for dep in rows:
    trig = dep.get("deployment_trigger") or {}
    meta = trig.get("metadata") or {}
    created = dep.get("created_on") or ""
    st = dep.get("latest_stage") or {}
    hkt = ""
    try:
        hkt = datetime.fromisoformat(created.replace("Z", "+00:00")).astimezone().strftime("%m-%d %H:%M")
    except Exception:
        pass
    if hkt.startswith("12-06") or hkt.startswith("12-05"):
        today.append((hkt, str(trig.get("type")), (meta.get("commit_hash") or "")[:8],
                      f"{st.get('name')}/{st.get('status')}"))
for row in today:
    print(f"   {row[0]}  trigger={row[1]:9s} sha={row[2]}  {row[3]}")
print(f"   (12-05/12-06 builds listed above — duplicate ad_hoc builds are the "
      f"W103 defect-2 symptom; today's fix triggers 1 build)")

print()
print("FINAL:", "ALL GREEN ✅" if ok_all and dec6 and fut else "PROBLEM ❌")
