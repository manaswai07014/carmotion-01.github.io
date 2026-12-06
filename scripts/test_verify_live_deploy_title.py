#!/usr/bin/env python3
"""Unit test for the W103 title-normalisation fix in verify_live_deploy.py.

Regression cases (each haystack is built independently of the needle):
  1. Exact title present          -> match
  2. Curly apostrophe vs straight -> match (this was the false negative)
  3. Different case               -> match
  4. HTML entity apostrophe       -> match
  5. Whitespace / tag differences  -> match
  6. Title genuinely absent       -> NO match (must still detect stale)
"""
import sys

sys.path.insert(0, "/home/hermes/car-evolution-project/scripts")
import verify_live_deploy as v  # noqa: E402

REAL_TITLE = "Why It’s So Easy for NASCAR Drivers to Speed on Pit Lane"

# (name, needle, haystack_body, expect_match)
cases = [
    ("exact",
     REAL_TITLE,
     f"<html><body><h1>{REAL_TITLE}</h1><p>Some body text.</p></body></html>",
     True),
    ("straight apostrophe",
     "Why It's So Easy for NASCAR Drivers to Speed on Pit Lane",
     "<html><body><h1>Why It's So Easy for NASCAR Drivers to Speed on Pit Lane</h1></body></html>",
     True),
    ("lowercase",
     REAL_TITLE.lower(),
     f"<html><body><h1>{REAL_TITLE}</h1></body></html>",
     True),
    ("html entity",
     "Why It&rsquo;s So Easy for NASCAR Drivers to Speed on Pit Lane",
     "<html><body><h1>Why It&rsquo;s So Easy for NASCAR Drivers to Speed on Pit Lane</h1></body></html>",
     True),
    ("extra whitespace",
     "Why   It’s   So  Easy  for NASCAR Drivers to Speed on Pit Lane",
     f"<html><body><h1>{REAL_TITLE}</h1></body></html>",
     True),
    ("absent title",
     "A Totally Unrelated Headline About Electric Cars",
     "<html><body><h1>Old Post About Something Else</h1><p>Nothing relevant here.</p></body></html>",
     False),
]

passed = 0
failed = 0
for name, needle, hay, expect_match in cases:
    got = v._norm_text(needle) in v._norm_text(hay)
    ok = got == expect_match
    print(f"   {'✅' if ok else '❌'} {name:22s} match={got} expected={expect_match}")
    if ok:
        passed += 1
    else:
        failed += 1

# live_has_post must still flag a genuinely stale page.
orig = v.http_text
try:
    v.http_text = lambda url, timeout=25: (200, "<html><body><h1>Old Post</h1></body></html>")
    ok_stale, detail = v.live_has_post("https://example.invalid/x/", REAL_TITLE)
    stale_ok = (ok_stale is False and "absent" in detail)
    print(f"   {'✅' if stale_ok else '❌'} stale detection still works  -> {detail}")
    passed += 1 if stale_ok else 0
    failed += 0 if stale_ok else 1

    v.http_text = lambda url, timeout=25: (200, f"<html><body><h1>{REAL_TITLE}</h1></body></html>")
    ok_ok, detail2 = v.live_has_post("https://example.invalid/x/", REAL_TITLE)
    good_ok = ok_ok is True
    print(f"   {'✅' if good_ok else '❌'} healthy page accepted        -> {detail2}")
    passed += 1 if good_ok else 0
    failed += 0 if good_ok else 1

    # Typographic apostrophe must still match the live page (W103 regression).
    v.http_text = lambda url, timeout=25: (200, "<html><body><h1>Why It’s So Easy for NASCAR Drivers to Speed on Pit Lane</h1></body></html>")
    ok3, _ = v.live_has_post("https://example.invalid/x/", REAL_TITLE)
    print(f"   {'✅' if ok3 else '❌'} curly-apostrophe title accepted")
    passed += 1 if ok3 else 0
    failed += 0 if ok3 else 1
finally:
    v.http_text = orig

print()
print(f"passed={passed}  failed={failed}")
sys.exit(1 if failed else 0)
