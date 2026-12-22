#!/usr/bin/env python3
"""Verify the two suspected root causes (read-only except a temp Jekyll build)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import verify_live_deploy as v  # noqa: E402

token = v.load_cf_token()

print("=== 1. CF API per_page limits (deployments list) ===")
for pp in (5, 10, 20, 25, 50):
    d = v.http_json(
        f"{v.CF_API}/accounts/{v.CF_ACCOUNT_ID}/pages/projects/"
        f"{v.CF_PROJECT}/deployments?per_page={pp}", token)
    errs = d.get("errors")
    print(f"  per_page={pp:>2} -> success={d.get('success')} count={len(d.get('result') or [])} "
          f"err={(errs[0].get('message') if errs else None)}")

print("\n=== 2. Jekyll build environment (local) ===")
for cmd in (["bundle", "--version"], ["jekyll", "--version"],
            ["ruby", "--version"], ["gem", "list", "jekyll"]):
    try:
        r = subprocess.run(cmd, cwd=str(BASE / "website"),
                           capture_output=True, text=True, timeout=60)
        print(f"  {' '.join(cmd)} -> rc={r.returncode} out={r.stdout.strip()[:120]}")
    except FileNotFoundError:
        print(f"  {' '.join(cmd)} -> NOT INSTALLED")

print("\n=== 3. Local Jekyll build test (temp destination, no repo mutation) ===")
site = BASE / "website"
tmp = tempfile.mkdtemp(prefix="jekyll-probe-")
env = dict(os.environ)
env["JEKYLL_ENV"] = "production"
try:
    r = subprocess.run(
        ["bundle", "exec", "jekyll", "build", "--destination", tmp],
        cwd=str(site), capture_output=True, text=True, timeout=600, env=env)
    print(f"  bundle exec jekyll build -> rc={r.returncode}")
    tail = (r.stdout or "") + (r.stderr or "")
    print("  output tail:", tail.strip()[-700:])
    out = Path(tmp)
    dec5 = sorted(out.glob("news/2026/12/05/**/*")) if (out / "news").exists() else []
    dec5_files = [p for p in dec5 if p.is_file()]
    print(f"  generated 2026/12/05 files: {len(dec5_files)}")
    for p in dec5_files[:10]:
        print(f"     {p.relative_to(out)}")
    dec4 = [p for p in (out / "news/2026/12/04").rglob("*") if p.is_file()] \
        if (out / "news/2026/12/04").exists() else []
    print(f"  generated 2026/12/04 files: {len(dec4)}")
    nov = [p for p in (out / "news/2026/11/22").rglob("*") if p.is_file()] \
        if (out / "news/2026/11/22").exists() else []
    print(f"  generated 2026/11/22 files: {len(nov)}")
except FileNotFoundError as e:
    print(f"  bundle missing: {e}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("\n=== 4. 'future' setting in _config.yml ===")
cfg = (site / "_config.yml").read_text(encoding="utf-8")
print(f"  'future:' present = {'future:' in cfg}")
print(f"  'timezone:' present = {'timezone:' in cfg}")
print(f"  'time:' present = {'time:' in cfg}")

print("\n=== 5. Post frontmatter date vs CF build time ===")
print("  CF build of today's sha: 2026-12-04T16:17:31Z  (= 2026-12-05 00:17 HKT)")
print("  post date:               2026-12-05 08:00 +0800 = 2026-12-05 00:00 UTC")
print("  => post instant is ~7h43m AFTER the CF build instant")
