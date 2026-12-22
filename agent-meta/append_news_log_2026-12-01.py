#!/usr/bin/env python3
"""Append the 2026-12-01 news cron entry to wiki/log.md (append-only, guarded)."""
import os, time
from datetime import datetime

LOG = '/home/hermes/car-evolution-project/wiki/log.md'

entry = (
    "[2026-12-01 07:05] [NEWS] Daily News to Telegram — fetcher run OK (exit=0, .venv/bin/python3) "
    "| feeds: 13/13 OK (MotorTrend recovered from HTTP 429 after UA+retry fix) | fetched=105 raw articles, kept top 20 "
    "| report=agent-meta/daily-brief.md (9265B, mtime 07:05:28) | delivery=origin (Context B, no manual Telegram send) "
    "| operator fixes applied to scripts/daily_news_fetcher.py: (a) BROWSER_UA + RSS_ACCEPT constants existed since 2026-11-30 but were NEVER applied "
    "(line 125 still sent bare 'Mozilla/5.0' -> Google News 429); (b) HTTPError handler now retries 429/500/502/503/504 with exponential backoff "
    "instead of treating them as non-transient | pre-delivery verification: 20/20 entries parsed, numbering 1-20 contiguous, all have links, "
    "9/9 Google News redirect URLs decoded to direct article URLs via scripts/gnews_url_decoder.py, 17/20 direct URLs HTTP 200 LIVE "
    "(3 Ars Technica URLs return 405 to non-browser clients — WAF — content cross-verified via browser+web_search) "
    "| 19 translation injection hits in brief (電動車/跑車/摩打Trend/全新/首發/來了) detected — operator rewrote all 20 Chinese summaries by hand "
    "instead of copying the brief | headline/content mismatch found: item #8 Evo RSS headline says 'Porsche 911 GT3' but resolved article is a "
    "Chevrolet Corvette Z06 review (og:title/h1 confirm Corvette Z06) — delivered with correct Corvette framing | "
    "no config/permission change, no cron config change"
)

st = os.stat(LOG)
now = time.time()
age_min = (now - st.st_mtime) / 60
print(f"log.md mtime={st.st_mtime} age={age_min:.1f} min size={st.st_size}")
if age_min < 30:
    print(f"SKIP: log.md modified {age_min:.1f} min ago — possible concurrent write race")
else:
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write('\n' + entry + '\n')
    print(f"APPENDED ({len(entry)} chars)")
    st2 = os.stat(LOG)
    print(f"new size={st2.st_size} (+{st2.st_size - st.st_size})")
