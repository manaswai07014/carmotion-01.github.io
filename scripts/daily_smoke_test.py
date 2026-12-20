#!/usr/bin/env python3
"""
daily_smoke_test.py
====================
End-of-day smoke test — runs after all cron jobs (12:00 HKT daily).

Verifies:
  1. All reports generated successfully
  2. Reports have Freshness Stamps
  3. No obvious data corruption (empty files, stale dates)
  4. Unit tests still pass

Exit codes:
  0 = all pass
  1 = problems found (alert via Telegram)
"""

import sys, subprocess, re
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).parent.parent
REPORTS = [
    ("Daily Brief",          BASE / "agent-meta/daily-brief.md"),
    ("Trend Report",         BASE / "agent-meta/trend-report.md"),
    ("Competitor Report",    BASE / "agent-meta/competitor-analysis-phase2-enhanced.md"),
    ("Topic Priority",       BASE / "exports/topic-priority/latest-report.md"),
]

def check_freshness_stamp(path) -> tuple[bool, str]:
    """Return (has_stamp, status)."""
    if not path.exists():
        return False, "MISSING"
    content = path.read_text(encoding='utf-8', errors='ignore')
    if not content.strip():
        return False, "EMPTY"
    if '## ⚠️ DATA FRESHNESS' in content or '## DATA FRESHNESS' in content:
        return True, "✅ STAMP"
    # Also accept older format
    if '**Status:**' in content and ('LIVE' in content or 'CACHED' in content or 'FRESH' in content):
        return True, "✅ LEGACY STAMP"
    return False, "⚠️  NO STAMP"

def check_file_age_h(path) -> float | None:
    if not path.exists():
        return None
    age_s = datetime.now().timestamp() - path.stat().st_mtime
    return age_s / 3600

def check_pipeline_llm_health(today: str) -> list[str]:
    """W100 (2026-12-02): a green report-stamp check is NOT evidence the
    pipeline is healthy. For 14 consecutive days the pipeline was 100% in
    regex fallback (LLM rephrased: 0) because the configured NVIDIA model
    had been retired — and this smoke test still exited 0 every time.

    Checks the daily pipeline log for:
      * a pipeline log for today
      * LLM rephrased / fallback counters
      * a resolved model that is not a known-retired (EOL) model
    Returns a list of problem strings (empty = healthy).
    """
    problems = []
    log_path = BASE / "agent-meta" / f"pipeline-log-{today}.txt"

    if not log_path.exists():
        problems.append(
            f"Pipeline log missing for {today} ({log_path.name}) — "
            f"the 00:00 UTC pipeline may not have run")
        return problems

    text = log_path.read_text(encoding="utf-8", errors="ignore")

    rephrased = None
    fallback = None
    for line in text.splitlines():
        if "LLM rephrased:" in line:
            try:
                rephrased = int(line.split("LLM rephrased:")[1].split()[0])
            except (ValueError, IndexError):
                pass
        if "LLM fallback:" in line:
            try:
                fallback = int(line.split("LLM fallback:")[1].split()[0])
            except (ValueError, IndexError):
                pass

    if rephrased is None:
        problems.append(
            f"{log_path.name}: no 'LLM rephrased:' counter found — "
            f"cannot confirm the LLM rephrase step ran")
    elif rephrased == 0 and (fallback or 0) > 0:
        # W101 (2026-12-03): name the ACTUAL failure signature instead of
        # always blaming the retired model. The 410/EOL cause was fixed on
        # 2026-12-02; when it came back the real cause was a read timeout
        # (the per-article timeout of 60s was shorter than the endpoint's
        # 60-150s response time). A smoke test that names the wrong cause
        # sends the operator down the wrong path.
        sig = "unknown error"
        if "Request timed out" in text or "timed out" in text.lower():
            sig = ("the LLM call timed out — the per-article timeout is "
                   "shorter than the endpoint's response time")
        elif "410" in text:
            sig = "the configured model is retired and returns HTTP 410"
        elif "429" in text:
            sig = "the endpoint returned HTTP 429 (rate limited)"
        elif "403" in text:
            sig = "the endpoint returned HTTP 403 (auth failed)"
        problems.append(
            f"{log_path.name}: LLM rephrased: 0 / LLM fallback: {fallback} — "
            f"100% of articles fell back to the regex engine (silent quality "
            f"degradation): {sig}")

    # A retired model must never appear in the log.
    for eol in ("deepseek-v4.1-flash", "deepseek-ai/deepseek-v4.1-flash"):
        if eol in text:
            problems.append(
                f"{log_path.name}: references retired (EOL) model '{eol}' — "
                f"it returns HTTP 410 for every request")

    # W101 (2026-12-03): a fallback article must still meet the 1000-word
    # quality floor that the LLM rephrase is supposed to deliver. When the
    # regex engine takes over it emits a 250-400 word stub, so a short body
    # in a published post is direct evidence of degradation even when the
    # counters look healthy.
    for marker in ("[LLM] fell back to regex engine for this article",):
        if marker in text:
            problems.append(
                f"{log_path.name}: {text.count(marker)} article(s) published "
                f"from the regex fallback engine — bodies may be shorter and "
                f"closer to the source (regex engine upgraded 08-01 now emits "
                f"12-paragraph bodies, but LLM-depth rewrite was skipped)")
            break

    return problems


def check_brief_completeness() -> list[str]:
    """W100 (2026-12-02): the brief is the Telegram payload source. If the
    LLM translation parser drops lines, the batch silently falls back to the
    glossary and produces the known garbage ('電動車o.co.uk', 'GT跑車I').
    Check the headline count and that every item has a link."""
    problems = []
    brief = BASE / "agent-meta" / "daily-brief.md"
    if not brief.exists():
        return problems  # already reported by the report check

    text = brief.read_text(encoding="utf-8", errors="ignore")
    items = re.findall(r"^\*\*(\d+)\.\s+\[", text, flags=re.M)
    links = re.findall(r"^🔗\s+https?://", text, flags=re.M)

    if len(items) < 20:
        problems.append(
            f"Daily Brief: only {len(items)} headlines (expected 20) — "
            f"Telegram delivery would be truncated")
    if len(links) < len(items):
        problems.append(
            f"Daily Brief: {len(items)} headlines but only {len(links)} links — "
            f"some items are missing their source link")

    # Glossary-garbage markers (mixed-script corruption).
    for marker in ("電動車o.co.uk", "GT跑車I", "R電動車ealed", "客貨車quish"):
        if marker in text:
            problems.append(
                f"Daily Brief: contains known glossary-fallback corruption "
                f"'{marker}' — the LLM translation step fell back")
            break

    return problems


def check_published_post_quality(today: str) -> list[str]:
    """W101 (2026-12-03): check what the READERS actually got, not just the log.

    The pipeline log is a historical record of the 00:00 run. When that run
    degrades (e.g. the 2026-12-03 timeout incident), the log stays red even
    after the posts have been repaired and republished. Worse, a green log
    can coexist with short posts if the LLM path is skipped.

    So check the actual published files for today: every post must have the
    three required sections and a body of at least MIN_BODY_WORDS (1000),
    which is the boss directive (2026-08-09). The regex-engine fallback
    emits ~250-400 word stubs, so this check catches real degradation
    regardless of what the log says.
    """
    problems = []
    posts_dir = BASE / "website" / "_posts"
    posts = sorted(posts_dir.glob(f"{today}-*.md"))
    if not posts:
        problems.append(
            f"Published posts: no {today}-*.md files in website/_posts/ — "
            f"the site has no article for today")
        return problems

    MIN_WORDS = 1000
    junk_line = re.compile(
        r"^\s*(Craigslist|Follow Jalopnik on Google:?|Add to favorites|"
        r"In this morning's edition|From Automotive News:)\s*$",
        re.MULTILINE)

    for p in posts:
        text = p.read_text(encoding="utf-8", errors="ignore")
        body = text.split("---", 2)[-1] if text.startswith("---") else text
        words = len(body.split())
        sections = all(s in body for s in ("## The Story", "## Why It Matters",
                                           "## CarMotion Daily's Take"))
        junk = junk_line.findall(body)
        if words < MIN_WORDS:
            problems.append(
                f"Published post '{p.name}': body is {words} words "
                f"(min {MIN_WORDS}) — the LLM rephrase did not produce the "
                f"full rewrite")
        if not sections:
            problems.append(
                f"Published post '{p.name}': missing one of the required "
                f"sections (The Story / Why It Matters / CarMotion Daily's Take)")
        if junk:
            problems.append(
                f"Published post '{p.name}': leaked boilerplate lines "
                f"{sorted(set(junk))} — the regex fallback engine ran")
    return problems


def check_git_tracked_today(today: str) -> list[str]:
    """W104 (2026-12-08): a post that exists on disk but was never committed
    is NOT published — it never reaches GitHub, never triggers a CF Pages
    build, and never appears on the live site.

    This exact blind spot hid the 2026-12-08 live 404: the Tuesday weekly
    roundup script only WROTE the .md file and never committed it, so the
    file sat UNTRACKED until the next day's daily pipeline picked it up
    (one day late). The post-quality check passed (the file had 1000+ words
    after the LLM fix) while the live site was still serving 404.

    So: every post file for today must be tracked by git AND present in
    origin/main's tree.
    """
    problems = []
    posts_dir = BASE / "website" / "_posts"
    posts = sorted(posts_dir.glob(f"{today}-*.md"))
    if not posts:
        return problems

    def git(*args) -> str:
        r = subprocess.run(["git", *args], cwd=str(BASE),
                           capture_output=True, text=True, timeout=60)
        return (r.stdout or "") + (r.stderr or "")

    tracked = set(git("ls-files", "website/_posts/").splitlines())
    remote = set(git("ls-tree", "-r", "--name-only", "origin/main").splitlines())

    for p in posts:
        rel = f"website/_posts/{p.name}"
        if rel not in tracked:
            problems.append(
                f"Published post '{p.name}' is UNTRACKED in git — it will "
                f"never reach GitHub or the live site. The generating script "
                f"must git add + commit + push it.")
        elif rel not in remote:
            problems.append(
                f"Published post '{p.name}' is committed but NOT on "
                f"origin/main — the git push did not land it.")
    return problems


def check_live_deploy(today: str) -> list[str]:
    """W102 (2026-12-04): check the LIVE site, not just local files.

    From 2026-11-18 to 2026-12-04 the Cloudflare Pages GitHub App binding was
    dead. Every day the pipeline pushed to GitHub and logged "Step 3 (git):
    done", but CF never built — the live site served a 16-day-stale build
    while 21 commits piled up on origin/main. This smoke test exited 0 every
    single day because it only inspected local files and the pipeline log.

    The lesson: "git push succeeded" is NOT evidence that the site is live,
    and HTTP 200 on the homepage is NOT evidence that the site is current —
    a stale build serves 200 for everything. The only trustworthy assertion
    is that the live URL for TODAY's post serves that post's own title.

    Uses scripts/verify_live_deploy.py in --check-only mode so the smoke
    test never mutates external state.
    """
    problems = []
    script = BASE / "scripts" / "verify_live_deploy.py"
    if not script.exists():
        problems.append(
            "Live deploy check: scripts/verify_live_deploy.py is missing — "
            "cannot confirm the live site serves today's content")
        return problems

    result = subprocess.run(
        [sys.executable, str(script), "--check-only"],
        capture_output=True, text=True, timeout=180,
    )
    out = (result.stdout or "") + (result.stderr or "")
    if result.returncode != 0:
        reason = ""
        for line in out.splitlines():
            if "STALE" in line or "HTTP" in line or "missing" in line:
                reason = line.strip()
                break
        problems.append(
            "Live site is serving a STALE build — today's post is not on "
            f"the live site ({reason or 'verification failed'}). The git push "
            "may have succeeded while Cloudflare Pages never rebuilt.")
    return problems


def main():
    now = datetime.now().strftime('%Y-%m-%d %H:%M HKT')
    today = datetime.now().strftime('%Y-%m-%d')
    print(f"🔬 Daily Smoke Test — {now}")
    print("=" * 60)

    problems = []

    # 1. Check each report
    print("\n📄 Report Checks:")
    for name, path in REPORTS:
        has_stamp, stamp_status = check_freshness_stamp(path)
        age_h = check_file_age_h(path)
        age_str = f"({age_h:.1f}h old)" if age_h is not None else "(missing)"

        if path.exists() and path.stat().st_size < 100:
            problems.append(f"{name}: file is nearly empty ({path.stat().st_size} bytes)")
            print(f"  ❌ {name}: TOO SMALL {age_str}")
        elif not path.exists():
            problems.append(f"{name}: file missing")
            print(f"  ❌ {name}: MISSING {age_str}")
        elif not has_stamp:
            problems.append(f"{name}: no freshness stamp")
            print(f"  ⚠️  {name}: NO FRESHNESS STAMP {age_str}")
        else:
            print(f"  ✅ {name}: {stamp_status} {age_str}")

    # 2. W100: pipeline LLM health — a green report check is not enough
    print("\n🤖 Pipeline LLM Health:")
    llm_problems = check_pipeline_llm_health(today)
    if llm_problems:
        for p in llm_problems:
            print(f"  ❌ {p}")
        problems.extend(llm_problems)
    else:
        print("  ✅ pipeline log present, LLM counters look healthy")

    # 3. W101: published post quality — what the readers actually got
    print("\n📰 Published Post Quality:")
    post_problems = check_published_post_quality(today)
    if post_problems:
        for p in post_problems:
            print(f"  ❌ {p}")
        problems.extend(post_problems)
    else:
        n_posts = len(list((BASE / "website" / "_posts").glob(f"{today}-*.md")))
        print(f"  ✅ {n_posts} post(s): 1000+ words, 3 sections, no boilerplate")

    # 4. W100: brief completeness (headline count + links + corruption)
    print("\n📰 Daily Brief Completeness:")
    brief_problems = check_brief_completeness()
    if brief_problems:
        for p in brief_problems:
            print(f"  ❌ {p}")
        problems.extend(brief_problems)
    else:
        print("  ✅ 20 headlines, all links present, no glossary corruption")

    # 4b. W104: git-tracked check — a post on disk but not on origin/main is
    # not published, however good its content is.
    print("\n📦 Git Publish Check:")
    git_problems = check_git_tracked_today(today)
    if git_problems:
        for p in git_problems:
            print(f"  ❌ {p}")
        problems.extend(git_problems)
    else:
        n_posts = len(list((BASE / "website" / "_posts").glob(f"{today}-*.md")))
        print(f"  ✅ {n_posts} post(s) tracked and present on origin/main")

    # 5. W102: live deploy check — does the live site actually serve today's post?
    print("\n🌐 Live Deploy Check:")
    live_problems = check_live_deploy(today)
    if live_problems:
        for p in live_problems:
            print(f"  ❌ {p}")
        problems.extend(live_problems)
    else:
        print("  ✅ live site serves today's post")

    # 6. Run unit tests
    print("\n🧪 Unit Tests:")
    for test_name, test_file in (
        ("test_regex_parsing.py", "test_regex_parsing.py"),
        # W103 (2026-12-06): regression test for the live-deploy title
        # normalisation fix (curly-apostrophe false negative).
        ("test_verify_live_deploy_title.py", "test_verify_live_deploy_title.py"),
    ):
        test_script = BASE / "scripts" / test_file
        if not test_script.exists():
            print(f"  ⚠️  {test_name} not found — skipped")
            continue
        result = subprocess.run(
            [sys.executable, str(test_script)],
            capture_output=True, text=True, timeout=60
        )
        if result.returncode == 0:
            print(f"  ✅ {test_name}: ALL PASSED")
        else:
            problems.append(f"Unit tests FAILED ({test_name}):\n{result.stdout}\n{result.stderr}")
            print(f"  ❌ {test_name}: FAILED")

    # Summary
    print("\n" + "=" * 60)
    if problems:
        print(f"❌ {len(problems)} problem(s) found:")
        for p in problems:
            print(f"   • {p}")
        return 1
    else:
        print("✅ All smoke tests PASSED")
        return 0

if __name__ == '__main__':
    sys.exit(main())
