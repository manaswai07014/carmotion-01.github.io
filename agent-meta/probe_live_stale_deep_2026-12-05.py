#!/usr/bin/env python3
"""Deep read-only probe: why did deploy/success NOT put today's posts live?"""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import verify_live_deploy as v  # noqa: E402

token = v.load_cf_token()
sha = v.git("rev-parse", "origin/main")
sha_short = sha[:8]


def sh(*args):
    r = subprocess.run(args, cwd=str(BASE), capture_output=True, text=True, timeout=60)
    return r.stdout.strip(), r.stderr.strip(), r.returncode


print("=== A. CF PROJECT BUILD CONFIG ===")
proj = v.http_json(
    f"{v.CF_API}/accounts/{v.CF_ACCOUNT_ID}/pages/projects/{v.CF_PROJECT}", token
)
res = proj.get("result") or {}
bc = res.get("build_config") or {}
print(f"success={proj.get('success')} subdomain={res.get('subdomain')}")
print(f"production_branch={bc.get('production_branch')}")
print(f"build_command={bc.get('build_command')}")
print(f"root_dir={bc.get('root_dir')}  destination_dir={bc.get('destination_dir')}")
print(f"source={json.dumps(res.get('source') or {})[:300]}")

print("\n=== B. DEPLOYMENT DETAIL FOR TODAY'S SHA ===")
dep = None
d = v.http_json(
    f"{v.CF_API}/accounts/{v.CF_ACCOUNT_ID}/pages/projects/{v.CF_PROJECT}/deployments?per_page=15",
    token,
)
for x in d.get("result") or []:
    meta = ((x.get("deployment_trigger") or {}).get("metadata") or {})
    if str(meta.get("commit_hash", "")).startswith(sha_short):
        dep = x
        break
if dep:
    print(f"id={dep.get('id')} env={dep.get('environment')} created={dep.get('created_on')}")
    print(f"trigger={json.dumps(dep.get('deployment_trigger'))[:400]}")
    print(f"aliases={dep.get('aliases')}")
    print(f"latest_stage={json.dumps(dep.get('latest_stage'))}")
    dd = v.http_json(
        f"{v.CF_API}/accounts/{v.CF_ACCOUNT_ID}/pages/projects/{v.CF_PROJECT}/deployments/{dep.get('id')}",
        token,
    )
    st = (dd.get("result") or {}).get("stages") or []
    print(f"stages ({len(st)}):")
    for s in st:
        print(f"   name={s.get('name')} status={s.get('status')} started={s.get('started_on')} ended={s.get('ended_on')}")
else:
    print("no deployment matched today's sha in first 15")

print("\n=== C. COMMIT TIMING vs DEPLOYMENT ===")
out, _, _ = sh("git", "show", "-s", "--format=%H %ci %cr %s", sha)
print(f"commit: {out}")
out2, _, _ = sh("git", "show", "-s", "--format=%H %ci %s", "e521134")
print(f"prev commit: {out2}")

print("\n=== D. GH-PAGES BRANCH CONTENT ===")
out, _, _ = sh("git", "log", "--oneline", "-4", "origin/gh-pages")
print(f"origin/gh-pages log:\n{out}")
out, _, _ = sh("git", "ls-tree", "-r", "--name-only", "origin/gh-pages", "website/_posts")
print(f"gh-pages post count: {len([l for l in out.splitlines() if l.strip()])}")
dec5 = [l for l in out.splitlines() if "2026-12-05" in l or "2026-12-04" in l]
print(f"gh-pages Dec4/5 entries:\n" + ("\n".join(dec5[:20]) or "(none)"))
out, _, _ = sh("git", "ls-tree", "-r", "--name-only", "origin/main", "website/_posts")
print(f"main post count: {len([l for l in out.splitlines() if l.strip()])}")
dec5m = [l for l in out.splitlines() if "2026-12-05" in l]
print(f"main Dec5 entries:\n" + ("\n".join(dec5m[:20]) or "(none)"))

print("\n=== E. LIVE SITE CONTENT ===")
st, body = v.http_text(v.LIVE_BASE + "/")
import re
posts = re.findall(r'href="(/news/\d{4}/\d{2}/\d{2}/[^"]+)"', body)
print(f"homepage {st} bytes={len(body)} post links={len(posts)}")
print("last 6 links:")
for p in posts[-6:]:
    print(f"   {p}")
for u in (f"{v.LIVE_BASE}/sitemap.xml", f"{v.LIVE_BASE}/feed.xml"):
    s2, b2 = v.http_text(u)
    print(f"{u} -> {s2} bytes={len(b2)}")
    if b2 and "2026-12-05" in b2:
        print("   ⚠️  contains 2026-12-05")

print("\n=== F. deployment_for_sha() behaviour (per_page=50) ===")
raw = v.http_json(
    f"{v.CF_API}/accounts/{v.CF_ACCOUNT_ID}/pages/projects/{v.CF_PROJECT}/deployments?per_page=50",
    token,
)
print(f"per_page=50 -> success={raw.get('success')} count={len(raw.get('result') or [])} errors={json.dumps(raw.get('errors'))[:200]}")
print(f"deployment_for_sha() returns: {v.deployment_for_sha(token, sha)}")
