#!/usr/bin/env python3
"""Read-only diagnosis of the 2026-12-05 live-site STALE alert."""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import verify_live_deploy as v  # noqa: E402

token = v.load_cf_token()
print(f"CF token present: {bool(token)}")

sha = v.git("rev-parse", "origin/main")
print(f"origin/main sha: {sha}")

# 1) deployments list (read-only)
d = v.http_json(
    f"{v.CF_API}/accounts/{v.CF_ACCOUNT_ID}/pages/projects/{v.CF_PROJECT}/deployments?per_page=15",
    token,
)
res = d.get("result") or []
print(f"deployments returned: {len(res)}  api_success={d.get('success')}")
if not res:
    print("errors:", json.dumps(d.get("errors"))[:300])
for dep in res[:8]:
    meta = ((dep.get("deployment_trigger") or {}).get("metadata") or {})
    stage = dep.get("latest_stage") or {}
    print(
        f"  id={str(dep.get('id'))[:8]} env={dep.get('environment')} "
        f"stage={stage.get('name')}/{stage.get('status')} "
        f"sha={str(meta.get('commit_hash'))[:8]} "
        f"created={dep.get('created_on')}"
    )

# 2) is there a deployment for today's SHA?
if sha:
    dep = v.deployment_for_sha(token, sha)
    print(f"deployment for {sha[:8]}: {dep.get('id') if dep else 'NONE'}")

# 3) live URL probes for each of today's posts
posts = sorted((BASE / "website" / "_posts").glob(f"{datetime.now():%Y-%m-%d}-*.md"))
print(f"today posts: {len(posts)}")
for p in posts:
    slug = p.stem[11:]
    url = v.expected_url(slug)
    status, body = v.http_text(url)
    print(f"  {status} {url}  bytes={len(body)}")

# 4) gh-pages branch vs main
for branch in ("main", "gh-pages"):
    r = subprocess.run(["git", "ls-remote", "origin", branch],
                       cwd=str(BASE), capture_output=True, text=True, timeout=60)
    print(f"remote {branch}: {r.stdout.strip()[:60]}")

# 5) homepage sanity
status, body = v.http_text(v.LIVE_BASE + "/")
print(f"homepage {status} bytes={len(body)}")
if body:
    import re
    dates = re.findall(r"/news/(\d{4})/(\d{2})/(\d{2})/", body)
    uniq = sorted(set(dates))[-6:]
    print(f"homepage newest post dates seen: {uniq}")
