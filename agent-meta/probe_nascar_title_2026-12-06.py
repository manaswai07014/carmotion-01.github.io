#!/usr/bin/env python3
"""Check the 2026-12-05 NASCAR post title as rendered on the live site."""
import re
import urllib.request

UA = "Mozilla/5.0"
url = ("https://carmotion-daily.pages.dev/news/2026/12/05/"
       "why-its-so-easy-for-nascar-drivers-to-speed-on-pit-lane/")
req = urllib.request.Request(url, headers={"User-Agent": UA})
body = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "ignore")

print("=== live page ===")
for m in re.findall(r"<title>(.*?)</title>", body)[:1]:
    print("title tag :", m.strip())
for m in re.findall(r"<h1[^>]*>(.*?)</h1>", body, re.S)[:2]:
    print("h1        :", re.sub(r"<[^>]+>", "", m).strip()[:200])
print("has 'Nascar':", "Nascar" in body, "| has 'NASCAR':", "NASCAR" in body)

print()
print("=== local front matter ===")
p = "/home/hermes/car-evolution-project/website/_posts/2026-12-05-why-its-so-easy-for-nascar-drivers-to-speed-on-pit-lane.md"
txt = open(p, encoding="utf-8", errors="ignore").read()
for line in txt.splitlines()[:16]:
    if line.startswith("title:") or line.startswith("date:"):
        print(line)

print()
print("=== HTML-escaped probe (curly apostrophe / entity forms) ===")
cands = [
    "Why it's so easy for NASCAR drivers to speed on pit lane",
    "Why it's so easy for NASCAR drivers to speed on pit lane",
    "Why it&rsquo;s so easy for NASCAR drivers to speed on pit lane",
    "Why it’s so easy for NASCAR drivers to speed on pit lane",
]
for c in cands:
    print(f"   {c in body!s:5s}  {c[:70]}")
