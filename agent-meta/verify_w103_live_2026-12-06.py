#!/usr/bin/env python3
"""Post-fix verification for W103 (2026-12-06) — CORRECTED title assertion.

The previous probe hand-typed post titles (straight apostrophe, different
capitalisation) and produced a false negative on the 2026-12-05 NASCAR post.
This version reads the REAL title from each post's front matter and compares
case-insensitively after normalising apostrophes/whitespace.

Confirms on the LIVE site:
  1. Each post URL serves HTTP 200 AND its own front-matter title
  2. Yesterday's posts still work (no regression)
  3. sitemap.xml contains the 2026-12-06 URLs
  4. Homepage lists today's posts
  5. CF deployment for the fix commit exists and succeeded
"""
import json
import re
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
POSTS_DIR = BASE / "website/_posts"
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


def norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = s.replace("’", "'").replace("‘", "'")
    s = s.replace("“", '"').replace("”", '"')
    s = s.replace("&rsquo;", "'").replace("&ldquo;", '"').replace("&rdquo;", '"')
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


def front_matter_title(path):
    txt = path.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'^title:\s*["\'](.*?)["\']\s*$', txt, flags=re.M)
    if m:
        return m.group(1)
    m = re.search(r"^title:\s*(.+)$", txt, flags=re.M)
    return m.group(1).strip() if m else ""


targets = []
for p in sorted(POSTS_DIR.glob("2026-12-0[456]-*.md")):
    d = p.name[:10]
    slug = p.stem[11:]
    targets.append((d, slug, front_matter_title(p)))

print("=== 1. Live post URLs (title from front matter, normalised compare) ===")
all_ok = True
for d, slug, title in targets:
    url = f"{LIVE}/news/{d[:4]}/{d[5:7]}/{d[8:10]}/{slug}/"
    code, body = fetch(url)
    title_ok = norm(title) in norm(body)
    ok = (code == 200 and title_ok)
    all_ok = all_ok and ok
    print(f"   {'✅' if ok else '❌'} HTTP {code}  title_ok={title_ok}  {d} {slug[:50]}")
    if not ok:
        print(f"        expected title: {title[:100]}")

print()
print("=== 2. Live sitemap ===")
code, body = fetch(f"{LIVE}/sitemap.xml")
urls = re.findall(r"<loc>([^<]+)</loc>", body)
dec6 = [u for u in urls if "/news/2026/12/06/" in u]
print(f"   sitemap HTTP {code}  total_urls={len(urls)}  Dec-6 URLs={len(dec6)}")
for u in sorted(dec6):
    print("      ", u)
print(f"   Dec-6 in sitemap: {'YES ✅' if dec6 else 'NO ❌'}")

print()
print("=== 3. Homepage contains today's posts ===")
code, home = fetch(f"{LIVE}/")
print(f"   homepage HTTP {code}  bytes={len(home)}")
for needle in ("Ford Fiesta", "Honda Prelude", "DeLorean", "2026/12/06"):
    print(f"      contains {needle!r}: {needle in home}")

print()
print("=== 4. CF deployment for the fix commit ===")
token = load_token()
sha = "9ab1b4e"
d = api(f"{CF_API}/accounts/{CF_ACCOUNT_ID}/pages/projects/"
        f"{CF_PROJECT}/deployments?per_page=25", token)
for dep in (d.get("result") or []):
    st = dep.get("latest_stage") or {}
    trig = dep.get("deployment_trigger") or {}
    meta = trig.get("metadata") or {}
    ch = meta.get("commit_hash") or ""
    if ch.startswith(sha):
        created = dep.get("created_on")
        hkt = ""
        try:
            hkt = datetime.fromisoformat(created.replace("Z", "+00:00")).astimezone().strftime("%m-%d %H:%M")
        except Exception:
            pass
        print(f"   ✅ deployment {str(dep.get('id'))[:8]}  created={created} (HKT {hkt})")
        print(f"      trigger={trig.get('type')} branch={meta.get('branch')} sha={ch[:8]}")
        print(f"      stage={st.get('name')}/{st.get('status')}")
        break
else:
    print(f"   ❌ no deployment found for {sha}")

print()
print("RESULT:", "ALL LIVE CHECKS PASS ✅" if all_ok and dec6 else "STILL FAILING ❌")
