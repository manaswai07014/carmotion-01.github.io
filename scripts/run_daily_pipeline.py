#!/usr/bin/env python3
"""
run_daily_pipeline.py — Full CarMotion Daily pipeline in one shot.

Chain:
  1. daily_news_fetcher.py     → fetch RSS → agent-meta/daily-brief.md (5 articles)
  2. news_to_website.py        → brief → website/_posts/*.md + images
  3. git add + commit + push   → publish to GitHub Pages

Usage:
  python3 scripts/run_daily_pipeline.py              # today
  python3 scripts/run_daily_pipeline.py --date 2026-07-20  # backfill
  python3 scripts/run_daily_pipeline.py --no-push     # skip git push
  python3 scripts/run_daily_pipeline.py --dry-run     # preview only

Author: 惠惠
Created: 2026-07-22
"""

import subprocess, sys, os, argparse, datetime
from pathlib import Path

BASE   = Path(os.path.expanduser("~/car-evolution-project"))
SCRIPTS = BASE / "scripts"
WEBSITE = BASE / "website"
LOG_DIR = BASE / "agent-meta"
LOG_DIR.mkdir(parents=True, exist_ok=True)

# Module-level buffer to capture all step output for log file
log_lines: list = []

def _log(msg: str):
    """Append a line to the in-memory log buffer."""
    log_lines.append(msg)

def run(cmd, label, timeout=300):
    """Run a command, stream output, return exit code. Captures output for log."""
    print(f"\n{'='*60}")
    print(f"▶ {label}")
    print(f"  cmd: {' '.join(cmd)}")
    print(f"{'='*60}\n")
    _log(f"\n{'='*60}")
    _log(f"▶ {label} — {' '.join(cmd)}")
    _log(f"{'='*60}")
    try:
        result = subprocess.run(
            cmd, cwd=str(BASE), timeout=timeout,
            capture_output=True, text=True,
        )
        if result.stdout:
            for line in result.stdout.splitlines():
                print(line)
                _log(line)
        if result.stderr:
            for line in result.stderr.splitlines():
                print(line)
                _log(line)
        if result.returncode != 0:
            print(f"\n⚠️ {label} exited with code {result.returncode}")
            _log(f"⚠️ {label} exited with code {result.returncode}")
            return False
        print(f"\n✓ {label} — OK")
        _log(f"✓ {label} — OK")
        return True
    except subprocess.TimeoutExpired:
        print(f"\n⏰ {label} — TIMEOUT after {timeout}s")
        _log(f"⏰ {label} — TIMEOUT after {timeout}s")
        return False
    except Exception as e:
        print(f"\n❌ {label} — ERROR: {e}")
        _log(f"❌ {label} — ERROR: {e}")
        return False

def _write_log(date_str: str, summary: dict):
    """Write the pipeline run log to agent-meta/pipeline-log-YYYY-MM-DD.txt"""
    log_file = LOG_DIR / f"pipeline-log-{date_str}.txt"
    _log(f"\n{'='*60}")
    _log(f"📋 Pipeline Summary — {date_str}")
    _log(f"{'='*60}")
    for k, v in summary.items():
        _log(f"  {k}: {v}")
    log_file.write_text("\n".join(log_lines) + "\n")
    print(f"\n  Pipeline log written to: {log_file}")

def git_commit_push(date_str, dry_run=False, no_push=False):
    """
    Git add, commit, and push website changes to both main and gh-pages branches.
    main branch: website/ in subdirectory
    gh-pages branch: website/ contents at root (via subtree split) for GitHub Pages
    """
    print(f"\n{'='*60}")
    print(f"▶ Git commit{' + push' if not no_push else ' (no push)'}")
    print(f"{'='*60}\n")

    # Step A: commit website/ changes on main branch
    if dry_run:
        print(f"  [DRY RUN] would commit & push website/")
        return True

    # Commit on main
    subprocess.run(["git", "add", "-A", "website/"], cwd=str(BASE), capture_output=True)
    r = subprocess.run(["git", "commit", "-m", f"[daily-pipeline] CarMotion Daily {date_str} — 3 articles + images"],
                        cwd=str(BASE), capture_output=True, text=True)
    if r.returncode == 0:
        print("  ✓ committed to main")
    elif "nothing to commit" in (r.stdout + r.stderr):
        print("  ✓ nothing to commit (already up to date)")

    if no_push:
        return True

    # Step B: push main branch
    r = subprocess.run(["git", "push", "origin", "main"], cwd=str(BASE), capture_output=True, text=True)
    if r.returncode == 0:
        print("  ✓ pushed main")
    else:
        print(f"  ⚠️ push main: {r.stderr.strip()[:100]}")

    # Step C: rebuild gh-pages subtree and force push
    print("  → rebuilding gh-pages subtree...")
    subprocess.run(["git", "branch", "-D", "gh-pages-tmp"], cwd=str(BASE), capture_output=True)
    r = subprocess.run(["git", "subtree", "split", "--prefix=website", "-b", "gh-pages-tmp"],
                       cwd=str(BASE), capture_output=True, text=True)
    if r.returncode != 0:
        print(f"  ⚠️ subtree split failed: {r.stderr.strip()[:100]}")
        return False
    print("  ✓ subtree split done")

    r = subprocess.run(["git", "push", "--force", "origin", "gh-pages-tmp:gh-pages"],
                       cwd=str(BASE), capture_output=True, text=True)
    if r.returncode == 0:
        print("  ✓ pushed gh-pages (GitHub Pages will rebuild)")
    else:
        print(f"  ⚠️ push gh-pages: {r.stderr.strip()[:100]}")

    # Cleanup temp branch
    subprocess.run(["git", "checkout", "main"], cwd=str(BASE), capture_output=True)
    subprocess.run(["git", "branch", "-D", "gh-pages-tmp"], cwd=str(BASE), capture_output=True)

    return True

def main():
    ap = argparse.ArgumentParser(description="CarMotion Daily full pipeline")
    ap.add_argument("--date", help="YYYY-MM-DD; defaults to today", default=None)
    ap.add_argument("--no-push", action="store_true", help="Skip git push")
    ap.add_argument("--dry-run", action="store_true", help="Preview only, no writes")
    args = ap.parse_args()

    date_str = args.date or datetime.date.today().isoformat()
    print(f"\n🚀 CarMotion Daily Pipeline — {date_str}")
    print(f"   base: {BASE}")
    print(f"   push: {not args.no_push}")
    print(f"   dry:  {args.dry_run}")

    if args.dry_run:
        print("\n[DRY RUN] Would execute:")
        print(f"  1. python3 scripts/daily_news_fetcher.py  → brief")
        print(f"  2. python3 scripts/news_to_website.py --date {date_str}  → posts + images")
        print(f"  3. git add + commit + push")
        return

    # Step 1: Fetch news → daily-brief.md (5 articles)
    # Bug 1 fix (2026-08-08): use sys.executable instead of "python3" so cron
    # runs propagate the venv python (with anthropic/openai installed) to child
    # scripts. Previously "python3" resolved to /usr/bin/python3 (system) under
    # cron's minimal PATH, causing all LLM rephrase calls to fail with
    # "anthropic lib not installed" and fall back to the regex engine.
    ok1 = run(
        [sys.executable, str(SCRIPTS / "daily_news_fetcher.py")],
        "Step 1/3: Fetch RSS → daily-brief.md (20 headlines, 3 will be published)",
        # W97 (2026-10-23): raised 120 → 420. Step 1 now includes an NVIDIA LLM
        # title-translation call (~53s for 20 headlines) on top of the 8-feed RSS
        # fetch, so 120s aborted the whole pipeline with "TIMEOUT after 120s".
        timeout=420,
    )
    if not ok1:
        print("\n❌ Step 1 failed — aborting pipeline")
        sys.exit(1)

    # Step 2: Generate website posts + images
    # Bug 1 fix (2026-08-08): same sys.executable fix as Step 1.
    ok2 = run(
        [sys.executable, str(SCRIPTS / "news_to_website.py"), "--date", date_str],
        f"Step 2/3: Generate website posts for {date_str}",
        # W97 (2026-10-23): raised 300 → 1200. news_to_website.py makes several
        # LLM calls (3 article rephrases + metadata) and the shared llm_client now
        # routes them through NVIDIA, which is slower per call than MiniMax was.
        #
        # W101 (2026-12-03): raised 1200 → 2400. The per-article LLM rephrase
        # timeout is now 240s (measured 60-150s per real call) and a timeout is
        # now retried, so the worst case per article is ~240s + backoff. Three
        # articles plus body fetches, image downloads and metadata calls no
        # longer fit inside 1200s — the step was being killed mid-run, which
        # produced exactly the "LLM rephrased: 0" symptom this budget hides.
        timeout=2400,
    )
    if not ok2:
        print("\n⚠️ Step 2 had issues — continuing to git anyway")

    # V4-C5: Generate branded Open Graph (1200x630) images for social sharing.
    # Runs after Step 2 so hero images are already downloaded. Best-effort —
    # if PIL/network is unhappy we keep the post and skip OG rather than fail.
    print("\n--- V4-C5: OG image generation ---")
    run(
        [sys.executable, str(SCRIPTS / "og_image_generator.py"), "--days", "2"],
        "Step 2b/3: Generate 1200x630 OG images",
        timeout=120,
    )

    # Parse LLM stats from captured log
    llm_success = sum(1 for l in log_lines if "[LLM] + rewrite generated" in l)
    # W101 (2026-12-03): the old expression matched BOTH
    #   "[LLM] call failed: ... - falling back to regex engine"   AND
    #   "[LLM] fell back to regex engine for this article"
    # so every failed article was counted twice (3 articles -> "fallback: 6").
    # Count only the per-article marker emitted by rewrite_content().
    llm_fallback = sum(1 for l in log_lines
                       if "fell back to regex engine for this article" in l.lower())
    llm_disabled = any("disabled (--no-llm)" in l for l in log_lines)

    # Step 3: Git commit + push
    git_commit_push(date_str, no_push=args.no_push)

    # Step 4 (W102, 2026-12-04): Layer 3 post-deploy verification + self-heal.
    #
    # WHY THIS STEP EXISTS: from 2026-11-18 to 2026-12-04 the CF Pages GitHub
    # App binding was dead. The pipeline pushed to GitHub every day and logged
    # "Step 3 (git): done", but Cloudflare never built — the live site served
    # a 16-day-stale build while 21 commits piled up on origin/main. The daily
    # smoke test also exited 0 every day because it only inspected local files.
    #
    # "git push succeeded" is NOT evidence that the site is live. This step
    # asserts the live URL actually serves TODAY's post (title present, not
    # just HTTP 200), and if it is stale, triggers a CF Pages deployment via
    # the API — which works even when the GitHub App binding is broken.
    print("\n--- W102: live deploy verification ---")
    live_ok = True
    if not args.no_push:
        live_ok = run(
            [sys.executable, str(SCRIPTS / "verify_live_deploy.py")],
            "Step 4/4: Verify live site serves today's post (+ self-heal deploy)",
            # Build + deploy on CF takes ~90-180s; give it room for the poll loop.
            timeout=600,
        )
    else:
        print("  ⏭️ skipped (--no-push)")

    # Summary
    print(f"\n{'='*60}")
    print(f"📋 Pipeline Summary — {date_str}")
    print(f"{'='*60}")
    print(f"  Step 1 (fetch):  {'✅' if ok1 else '❌'}")
    print(f"  Step 2 (website): {'✅' if ok2 else '⚠️'}")
    print(f"  Step 3 (git):    {'✅' if not args.no_push else '⏭️ skipped'}")
    print(f"  Step 4 (live):   {'✅' if live_ok else '❌ STALE'}")
    if llm_disabled:
        print(f"  LLM:             ⏭️ disabled (--no-llm)")
    else:
        print(f"  LLM:             ✅ {llm_success} rephrased / ⚠️ {llm_fallback} fallback")
    print(f"\n  Posts dir: {WEBSITE / '_posts'}")
    print(f"  Images:   {WEBSITE / 'static' / 'images' / 'news'}")
    print()

    # Write log file
    _write_log(date_str, {
        "Step 1 (fetch)": '✅' if ok1 else '❌',
        "Step 2 (website)": '✅' if ok2 else '⚠️',
        "Step 3 (git)": 'skipped' if args.no_push else 'done',
        "Step 4 (live)": 'skipped' if args.no_push else ('✅' if live_ok else '❌ STALE'),
        "LLM rephrased": llm_success,
        "LLM fallback": llm_fallback,
        "LLM disabled": llm_disabled,
    })

if __name__ == "__main__":
    main()
