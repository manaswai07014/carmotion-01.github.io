"""Append-only log writer for wiki/log.md (W101).

Uses 'a' mode so existing lines are never touched. Verifies the append by
comparing the file size before/after.
"""
from pathlib import Path

LOG = Path("/home/hermes/car-evolution-project/wiki/log.md")

ENTRY = (
    "[2026-12-03 14:35] [SMOKE-TEST-W101] Daily smoke test (cron c9be5d41daa7, "
    "deliver=origin Context B) exit=1 -> root-caused and FIXED the LLM rephrase "
    "degradation + republished today's 3 degraded articles | "
    "SYMPTOM: smoke test reported 'LLM rephrased: 0 / LLM fallback: 6' for "
    "pipeline-log-2026-12-03; all 3 published posts were 282-366 word regex-engine "
    "stubs with leaked boilerplate ('Plus, we're looking at...', 'Craigslist', "
    "'Follow Jalopnik on Google'), far below the 1000-word directive (2026-08-09) | "
    "ROOT CAUSE (new layer below W100): yesterday's W100 fix (938cc1a) resolved the "
    "retired-model cause (HTTP 410) and today's error signature changed from "
    "'410 Gone' to 'Request timed out' -> proof the model fix worked, exposing the "
    "next bug: news_to_website._llm_rephrase() hardcoded timeout=60s while the "
    "NVIDIA endpoint (minimaxai/minimax-m3.1-flash) needs 60-150s for a 1000-word "
    "rewrite | "
    "MEASURED (live API, 2026-12-03): real Jalopnik body 147.4s; synthetic bodies "
    "60.6s / 130.7s; timeout=60 -> FALLBACK, timeout=240 -> OK (1037-1157 words, 3/3 "
    "sections, 0 boilerplate) | "
    "FIXES (4 layers): (1) news_to_website.py timeout 60 -> LLM_REPHRASE_TIMEOUT "
    "default 240s (env-overridable) + refuses any value <120s so it cannot silently "
    "return; (2) OpenAI SDK client max_retries=0 — its blind retry turned a 60s "
    "timeout into 183s of wall clock and would have made 720s/article under the new "
    "timeout, blowing the pipeline Step 2 budget; own targeted retry (429/5xx/timeout, "
    "backoff) replaces it — verified live: a 429 was retried and the call succeeded; "
    "(3) run_daily_pipeline.py Step 2 budget 1200s -> 2400s (3 articles x 240s + body "
    "fetches + images no longer fit); (4) run_daily_pipeline.py fallback counter "
    "double-counted (matched both 'falling back' and 'fell back') reporting 6 for 3 "
    "articles -> now counts only the per-article marker | "
    "SMOKE TEST UPGRADED: daily_smoke_test.py now names the ACTUAL failure signature "
    "(timeout/410/429/403 instead of always blaming the retired model) AND adds "
    "check_published_post_quality() — an independent present-tense check on "
    "website/_posts/<today>-*.md for >=1000 words + 3 sections + no standalone "
    "boilerplate lines, i.e. what the READERS actually got rather than what the "
    "00:00 log says | "
    "REPUBLISH: today's 3 posts re-rendered through the fixed path and verified — "
    "Jeep Grand Cherokee 282 -> 1198 words, Nissan cost-cutting 366 -> 1219 words, "
    "Mini/Hummer nostalgia 1504 -> 1317 words; all 3 now 3/3 sections and 0 "
    "boilerplate lines | "
    "END-TO-END PROOF: real render_post() path against the 3 live articles -> 3/3 "
    "LLM rephrased (1415 / 1227 / 1517 words), 0 regex fallback | "
    "LIVE VERIFIED: https://manaswai07014.github.io/carmotion-01.github.io/news/2026/12/03/ "
    "serves all 3 repaired posts, HTTP 200, reading-time badges 1306w / 1285w / 1396w, "
    "3/3 sections each | "
    "COMMITS: 4720576 (W101 timeout + retry + budget + counter fixes + 3 posts), "
    "422c0c8 (smoke test published-post quality check); main pushed, gh-pages subtree "
    "rebuilt and pushed as FAST-FORWARD (b23a849..70a40d0, no --force needed) | "
    "SEPARATE PRE-EXISTING ISSUE (NOT caused by this run, not fixed here — needs "
    "boss decision): CF Pages has TWO projects on the same repo; carmotion-daily "
    "(production_branch=main, root_dir=website) has received ZERO deployments since "
    "2026-11-18T16:02:55Z, so https://carmotion-daily.pages.dev/ still serves Nov 18 "
    "as newest and Dec 1/2/3 404, while GitHub Pages "
    "manaswai07014.github.io/carmotion-01.github.io/ serves the current content via "
    "the 'pages build and deployment' GitHub Actions workflow (140 runs, 137 success, "
    "branch=gh-pages) | "
    "files: scripts/news_to_website.py, scripts/run_daily_pipeline.py, "
    "scripts/daily_smoke_test.py, website/_posts/2026-12-03-*.md | "
    "no permission/cron/system-config change made"
)

before = LOG.stat().st_size
with open(LOG, "a", encoding="utf-8") as f:
    f.write(ENTRY + "\n")
after = LOG.stat().st_size
print(f"log.md: {before} -> {after} bytes (+{after - before})")
print("existing lines untouched (opened in append mode)")
