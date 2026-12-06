#!/usr/bin/env python3
"""
verify_live_deploy.py — Layer 3 post-deploy verifier + self-healing CF Pages trigger.

W102 (2026-12-04): the daily pipeline pushed to GitHub every day but the
Cloudflare Pages GitHub App binding was dead from 2026-11-18 onwards, so
CF never built. 21 consecutive commits landed on origin/main and origin/gh-pages,
0 CF Pages builds were triggered, and the live site silently served a stale
build for 16 days. The pipeline log said "Step 3 (git): done" and the daily
smoke test exited 0 every single day.

Root cause chain (verified 2026-12-04):
  * `GET /repos/manaswai07014/carmotion-01.github.io/commits/<sha>/check-runs`
    -> total_count=0 for every one of the last 6 commits
  * CF Pages `deployments` list -> last production build 2026-11-18T16:02Z
  * `git ls-remote` + `git rev-parse` -> local == remote (push DID work)
  * => the GitHub App / webhook was unbound, not the git push

Why API self-heal works: `POST /accounts/{id}/pages/projects/{project}/deployments`
with `{"deployment_trigger": {"type": "deploy", "metadata": {"commit_hash": sha}}}`
does not depend on the GitHub App binding. It clones the repo by SHA and builds.
Confirmed working 2026-12-04: deployment 38dd1f5a build+deploy success, live
site went from Nov-18 (354 articles) to Dec-4 (395 articles).

This script:
  1. Computes the expected live URL for today's post (permalink:
     /news/:year/:month/:day/:title/)
  2. Fetches that URL and asserts the post's own title appears in the page
     (HTTP 200 alone proves nothing — a stale build can serve 200 for anything)
  3. If the live page is stale:
       a. asks CF Pages whether a production deployment for this SHA exists
       b. if not, triggers one via the API (self-heal)
       c. polls the deployment until build+deploy settle
       d. re-verifies the live URL
  4. Exits 0 when the live site serves today's content, 1 otherwise.

Usage:
    python3 scripts/verify_live_deploy.py            # verify + self-heal
    python3 scripts/verify_live_deploy.py --check-only  # detect only, never deploy

Credentials: reads CF_API_TOKEN from ~/.cfenv (never hardcoded, never logged).
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).parent.parent
POSTS = BASE / "website" / "_posts"
CF_ENV = Path.home() / ".cfenv"

# Cloudflare account + Pages project (carmotion-daily = production site).
CF_ACCOUNT_ID = "b3e5ac003d206366f1a64379801164e2"
CF_PROJECT = "carmotion-daily"
CF_API = "https://api.cloudflare.com/client/v4"

# Live site. The `url:` in website/_config.yml is the source of truth.
LIVE_BASE = "https://carmotion-daily.pages.dev"

UA = "Mozilla/5.0 (compatible; CarMotionDaily/1.0; +https://carmotion-daily.pages.dev)"


def log(msg: str) -> None:
    print(msg, flush=True)


def load_cf_token() -> str:
    """Read CF_API_TOKEN from ~/.cfenv. Never hardcode, never print."""
    if not CF_ENV.exists():
        return ""
    for line in CF_ENV.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if line.startswith("CF_API_TOKEN="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def http_json(url: str, token: str = "", method: str = "GET",
              payload: dict | None = None, timeout: int = 30) -> dict:
    """Call CF API. Returns parsed JSON or {"_error": ...}. Never raises."""
    data = None
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="ignore")
        return json.loads(body)
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode("utf-8", errors="ignore"))
        except Exception:
            return {"_error": f"HTTP {e.code}"}
    except Exception as e:
        return {"_error": str(e)[:160]}


def http_text(url: str, timeout: int = 25) -> tuple[int, str]:
    """Fetch a URL and return (status, body). Never raises."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception:
        return 0, ""


def git(*args) -> str:
    r = subprocess.run(["git", *args], cwd=str(BASE),
                       capture_output=True, text=True, timeout=60)
    return r.stdout.strip()


def today_post() -> tuple[str, str] | None:
    """Return (slug, title) of today's newest post, or None."""
    today = datetime.now().strftime("%Y-%m-%d")
    files = sorted(POSTS.glob(f"{today}-*.md"))
    if not files:
        return None
    f = files[0]
    slug = f.stem[len(today) + 1:]
    title = ""
    try:
        m = re.search(r'^title:\s*["\']?(.*?)["\']?\s*$', f.read_text(
            encoding="utf-8", errors="ignore"), flags=re.M)
        if m:
            title = m.group(1).strip().strip('"').strip("'")
    except Exception:
        pass
    return slug, title


def expected_url(slug: str) -> str:
    d = datetime.now()
    return f"{LIVE_BASE}/news/{d.year}/{d.month:02d}/{d.day:02d}/{slug}/"


def _norm_text(s: str) -> str:
    """Normalise text for a robust title comparison.

    W103 (2026-12-06): the naive `title not in body` check produced a FALSE
    NEGATIVE on real posts whose titles contain a typographic apostrophe
    (e.g. "Why It’s So Easy for NASCAR Drivers…"). The front-matter title
    uses U+2019 while the rendered HTML keeps the same character, but the
    earlier hand-written probe used a straight apostrophe — and any small
    case/entity/whitespace difference silently fails the check and reports
    a healthy site as STALE.

    Normalise: unicode NFKC, curly quotes -> straight, HTML entities for
    quotes, strip tags, collapse whitespace, lowercase.
    """
    s = unicodedata.normalize("NFKC", s or "")
    s = (s.replace("’", "'").replace("‘", "'")
          .replace("“", '"').replace("”", '"')
          .replace("&rsquo;", "'").replace("&lsquo;", "'")
          .replace("&ldquo;", '"').replace("&rdquo;", '"')
          .replace("&", "&"))
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


def live_has_post(url: str, title: str) -> tuple[bool, str]:
    """Assert the live page serves THIS post, not just any 200 page."""
    status, body = http_text(url)
    if status != 200:
        return False, f"HTTP {status}"
    if not body:
        return False, "empty body"
    if title:
        # W103: compare normalised text, not raw substrings, so typography
        # differences (curly vs straight quotes, case, entities, whitespace)
        # cannot produce a false "stale" verdict.
        if _norm_text(title) not in _norm_text(body):
            return False, "page served but post title absent (stale build)"
    return True, "title present"


def latest_production_deployment(token: str) -> dict:
    d = http_json(f"{CF_API}/accounts/{CF_ACCOUNT_ID}/pages/projects/"
                  f"{CF_PROJECT}/deployments?per_page=10", token)
    res = d.get("result") or []
    for dep in res:
        if dep.get("environment") == "production":
            return dep
    return res[0] if res else {}


def deployment_for_sha(token: str, sha: str) -> dict | None:
    # W103 (2026-12-06): CF's deployments endpoint REJECTS per_page > 25
    # with HTTP 400 (code 8000024 "Invalid list options"). The old per_page=50
    # therefore ALWAYS returned an empty result, so this function always
    # answered "no deployment for this SHA" even when one existed — which
    # made the self-heal queue a duplicate build on every single run.
    # Verified 2026-12-06: per_page 10/15/20/25 -> HTTP 200; 26/30/50 -> HTTP 400.
    d = http_json(f"{CF_API}/accounts/{CF_ACCOUNT_ID}/pages/projects/"
                  f"{CF_PROJECT}/deployments?per_page=25", token)
    for dep in (d.get("result") or []):
        meta = ((dep.get("deployment_trigger") or {}).get("metadata") or {})
        if meta.get("commit_hash") == sha:
            return dep
    return None


def trigger_deployment(token: str, sha: str) -> tuple[bool, str]:
    payload = {"deployment_trigger": {"type": "deploy",
                                      "metadata": {"commit_hash": sha}}}
    d = http_json(f"{CF_API}/accounts/{CF_ACCOUNT_ID}/pages/projects/"
                  f"{CF_PROJECT}/deployments", token, method="POST", payload=payload)
    if d.get("success"):
        dep = d.get("result") or {}
        return True, f"deployment {str(dep.get('id'))[:8]} queued"
    return False, f"trigger failed: {json.dumps(d.get('errors') or d)[:200]}"


def wait_for_deployment(token: str, dep_id: str, timeout_s: int = 420) -> tuple[str, str]:
    """Poll until the deployment settles. Returns (status, detail)."""
    deadline = time.time() + timeout_s
    last = ""
    while time.time() < deadline:
        d = http_json(f"{CF_API}/accounts/{CF_ACCOUNT_ID}/pages/projects/"
                      f"{CF_PROJECT}/deployments/{dep_id}", token)
        dep = d.get("result") or {}
        stage = dep.get("latest_stage") or {}
        state = f"{stage.get('name')}/{stage.get('status')}"
        if state != last:
            log(f"    ⏳ CF Pages deployment {state}")
            last = state
        if stage.get("status") in ("success", "failure"):
            return stage.get("status"), state
        time.sleep(15)
    return "timeout", last


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-only", action="store_true",
                    help="never trigger a deployment (detect only)")
    args = ap.parse_args()

    log(f"🔎 Live deploy verification — {datetime.now():%Y-%m-%d %H:%M} HKT")

    post = today_post()
    if not post:
        log("⚠️  No post for today in website/_posts/ — nothing to verify")
        return 0
    slug, title = post
    url = expected_url(slug)
    sha = git("rev-parse", "origin/main")
    log(f"   post : {slug}")
    log(f"   url  : {url}")
    log(f"   sha  : {sha[:8] if sha else 'unknown'}")

    ok, detail = live_has_post(url, title)
    if ok:
        log(f"✅ Live site already serves today's post ({detail})")
        return 0

    log(f"❌ Live site is STALE — {detail}")
    if args.check_only:
        log("   (--check-only: not triggering a deploy)")
        return 1

    token = load_cf_token()
    if not token:
        log("❌ CF_API_TOKEN not found in ~/.cfenv — cannot self-heal")
        return 1

    # W103 (2026-12-06): dep_id MUST be initialised before both branches.
    # Previously it was only assigned inside `if dep:` / inside the re-query
    # loop, so the "no deployment found yet -> trigger a new one" path raised
    # UnboundLocalError at `if not dep_id:` and the self-heal aborted before
    # it could ever wait for the deployment it had just queued.
    dep_id = None
    dep = deployment_for_sha(token, sha) if sha else None
    if dep:
        dep_id = dep.get("id")
        stage = dep.get("latest_stage") or {}
        log(f"ℹ️  CF Pages already has a deployment for {sha[:8]} "
            f"({stage.get('name')}/{stage.get('status')}) — waiting on it")
    else:
        ok2, msg = trigger_deployment(token, sha)
        if not ok2:
            log(f"❌ {msg}")
            return 1
        log(f"🚀 Triggered CF Pages deployment for {sha[:8]} ({msg})")
        # Re-query to get the new deployment id.
        for _ in range(6):
            dep = deployment_for_sha(token, sha)
            if dep:
                dep_id = dep.get("id")
                break
            time.sleep(5)
        if not dep_id:
            log("❌ Could not locate the new deployment id")
            return 1

    status, detail = wait_for_deployment(token, dep_id)
    if status != "success":
        log(f"❌ CF Pages deployment did not succeed: {detail}")
        return 1
    log(f"✅ CF Pages deployment succeeded ({detail})")

    # CF edge can lag a few seconds behind the API.
    for attempt in range(6):
        ok3, detail3 = live_has_post(url, title)
        if ok3:
            log(f"✅ Live verified after deploy — {url} ({detail3})")
            return 0
        log(f"   ⏳ live not updated yet (try {attempt + 1}/6): {detail3}")
        time.sleep(15)
    log(f"❌ Deployment succeeded but live URL still stale: {url}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
