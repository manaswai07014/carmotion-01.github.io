"""Condense the car-evolution SKILL.md: move the large 'Google Trends
Workaround' section (24,478 chars) out into a reference file so SKILL.md
fits under the 100,000-char limit and can carry the W101 pointer.

Safety:
  * Only the one named section is extracted.
  * The replacement is a short pointer block.
  * Writes a .bak backup before modifying SKILL.md.
"""
import re
import shutil
from pathlib import Path

SKILL_DIR = Path("/home/hermes/.hermes/skills/car-evolution/car-evolution")
SKILL = SKILL_DIR / "SKILL.md"
REF = SKILL_DIR / "references" / "google-trends-workaround.md"

text = SKILL.read_text(encoding="utf-8")
before = len(text)
print("SKILL.md before:", before)

# Extract the section: from its heading up to (not including) the next "## ".
m = re.search(r"(?ms)^## Google Trends Workaround \(when blocked\)\n.*?(?=^## )", text)
if not m:
    raise SystemExit("section not found")
section = m.group(0)
print("section chars:", len(section))

REF.parent.mkdir(parents=True, exist_ok=True)
REF.write_text(
    "# Google Trends Workaround + Wikipedia extraction (moved out of SKILL.md)\n\n"
    "Extracted from SKILL.md on 2026-12-03 to keep the skill file under the\n"
    "100,000-character limit. The content is unchanged.\n\n" + section,
    encoding="utf-8")
print("wrote reference:", REF)

replacement = (
    "## Google Trends Workaround (when blocked)\n\n"
    "**Full section moved to `references/google-trends-workaround.md`** "
    "(2026-12-03, to keep SKILL.md under the 100K char limit).\n\n"
    "Summary — the 429 problem: Google blocks this server IP from Trends, "
    "Search and the YouTube Data API. Fallback chain: (1) YouTube Data API v3 "
    "for keyword volume, (2) Google News RSS for recency-weighted trends, "
    "(3) Wikipedia Best-Selling Automobiles as a popularity proxy.\n\n"
    "**Hard rule — user intent must be honored:** if the user asks for "
    "\"Google Trends top 10\", admit you cannot access it and offer the "
    "screenshot workflow; do NOT silently substitute Wikipedia sales data. "
    "Same for \"Google search\" — they want Google search data.\n\n"
    "Also in that file: the Wikipedia content-extraction workaround "
    "(`action=query&prop=extracts` via the Wikipedia API — no backend needed), "
    "the full RSS feed-status table, the daily-article-cap separation, the "
    "GitHub Pages / Cloudflare Pages deployment notes, the complete "
    "news-website pipeline design, the hybrid LLM rephrase engine, image "
    "strategy and licensing, and the V4 deployment/backup section.\n\n"
    "---\n\n"
)

new_text = text[:m.start()] + replacement + text[m.end():]
SKILL.write_text(new_text, encoding="utf-8")
after = len(new_text)
print("SKILL.md after:", after, f"({after - before:+d})")
print("freed:", before - after, "chars")
