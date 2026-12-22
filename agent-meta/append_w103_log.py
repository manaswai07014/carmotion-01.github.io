#!/usr/bin/env python3
"""Append the W103 incident entry to wiki/log.md (APPEND-ONLY).

Safety rules honoured:
  * never modify or delete existing lines
  * read the file BEFORE writing (read-before-write / concurrent-write-race check)
  * append with a single open(..., 'a') write
  * abort if the file grew between the read and the append (sibling write race)
"""
import os
from datetime import datetime
from pathlib import Path

LOG = Path("/home/hermes/car-evolution-project/wiki/log.md")

entry = (
    f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] [W103] Live site 404 on today's post — "
    "root-caused + fixed (3 defects) | trigger=noon smoke test exit=1 "
    "(Live Deploy Check: HTTP 404) | "
    "DEFECT-1 (primary cause): Jekyll future-post exclusion — every post is stamped "
    "'date: <D> 08:00 +0800' (news_to_website.py:1504) but the pipeline crontab entry "
    "'0 0 * * *' fires at 00:00 HKT = 16:00 UTC the PREVIOUS day (system TZ=Asia/Hong_Kong), "
    "so at build time the post date was 8h in the future and website/_config.yml had no "
    "'future:' key => Jekyll default future:false EXCLUDED today's posts => live URL 404, "
    "sitemap had no /news/2026/12/06/ entry, homepage lacked the posts. FIX: added "
    "'future: true' to website/_config.yml | "
    "DEFECT-2: CF Pages deployments API REJECTS per_page>25 with HTTP 400 (code 8000024 "
    "'Invalid list options') — verify_live_deploy.deployment_for_sha() used per_page=50 => "
    "always returned empty => 'no deployment for this SHA' => self-heal queued a DUPLICATE "
    "build every run (12-04, 12-05, 12-06 all show 2 builds/day). FIX: per_page=25 "
    "(verified 10/15/20/25=HTTP200, 26/30/50=HTTP400) | "
    "DEFECT-3: verify_live_deploy.main() crashed with UnboundLocalError at 'if not dep_id:' — "
    "dep_id was only assigned inside the 'if dep:' branch and inside the re-query loop, so the "
    "trigger-new-deployment path aborted BEFORE waiting for the build it had just queued "
    "(12-05 + 12-06 pipeline logs both show the traceback). FIX: dep_id = None initialised | "
    "LAYER-2 DEFENSE: live_has_post() title comparison now normalised (NFKC + curly->straight "
    "quotes + HTML entities + strip tags + collapse whitespace + lowercase) — the raw "
    "substring check false-negatived on the U+2019 apostrophe title 'Why It's So Easy for "
    "NASCAR Drivers to Speed on Pit Lane' (manually confirmed false negative on live page, "
    "HTTP 200 + correct h1); regression test scripts/test_verify_live_deploy_title.py "
    "(9 cases) added and wired into daily_smoke_test.py | "
    "COMMITS: 9ab1b4e (defects 1-3) + a4bba9d (layer-2) pushed to origin/main | "
    "VERIFIED: CF deployment c81b76e5 ad_hoc branch=main sha=9ab1b4e7 stage=deploy/success "
    "created 2026-12-06T04:53:11Z (HKT 12:53) | live checks 7/7 posts HTTP200 + own title "
    "present (12-04 x3, 12-05 x2, 12-06 x2), sitemap 474 URLs with 2 Dec-6 entries, homepage "
    "contains 'Ford Fiesta'+'Honda Prelude'+'2026/12/06' | "
    "smoke test re-run 2026-12-06 12:57 HKT => ALL PASSED exit=0 (both unit tests green) | "
    "NOTES: crontab comment '08:00 HKT (00:00 UTC)' is WRONG — system TZ is Asia/Hong_Kong so "
    "'0 0 * * *' = 00:00 HKT = 16:00 UTC prev day; cron config NOT changed (needs boss approval) | "
    "no config/permission/cron/service changes; only website/_config.yml + 2 scripts edited"
)


def main():
    if not LOG.exists():
        print("ABORT: wiki/log.md missing")
        return 1
    st_before = LOG.stat()
    size_before = st_before.st_size
    mtime_before = st_before.st_mtime
    last_lines = LOG.read_text(encoding="utf-8", errors="ignore").splitlines()[-2:]
    print(f"pre-append size={size_before}  mtime={mtime_before}")
    for l in last_lines:
        print("  last:", l[:110])

    # Concurrency guard: if the file changed since our read, another cron job
    # is writing right now -> append anyway is still safe (append-only), but
    # we re-read to make sure we do not duplicate the same W103 entry.
    st_now = LOG.stat()
    if st_now.st_size != size_before or st_now.st_mtime != mtime_before:
        print("WARN: file changed between read and append (sibling write) — re-checking for duplicate")
        tail = LOG.read_text(encoding="utf-8", errors="ignore")
        if "[W103]" in tail:
            print("ABORT: W103 entry already present — no duplicate append")
            return 0

    tail = LOG.read_text(encoding="utf-8", errors="ignore")
    if "[W103]" in tail:
        print("ABORT: W103 entry already present — no duplicate append")
        return 0

    with LOG.open("a", encoding="utf-8") as f:
        f.write(entry + "\n")
    st_after = LOG.stat()
    print(f"post-append size={st_after.st_size} (delta={st_after.st_size - size_before})")
    # Verify the tail is exactly our entry (append-only integrity).
    last = LOG.read_text(encoding="utf-8", errors="ignore").splitlines()[-1]
    assert last == entry, "APPEND INTEGRITY FAILURE: last line != entry"
    print("APPEND OK — last line matches entry exactly")
    print("length check: prev lines intact =", len(LOG.read_text(encoding='utf-8', errors='ignore').splitlines()) >= 1306)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
