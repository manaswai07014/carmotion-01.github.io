"""Targeted re-probe: determine exact status/error for keywords whose RSS
returned 0 sources in the score probe run (BMW M3, drift car).
Read-only.
"""
import asyncio
import json
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import trend_monitor_v3 as tm  # noqa: E402

TARGETS = ["BMW M3", "drift car", "Ferrari", "Mercedes AMG"]


async def main():
    out = []
    for kw in TARGETS:
        import aiohttp
        async with aiohttp.TCPConnector(ssl=tm.CTX, limit=2) as conn:
            async with aiohttp.ClientSession(connector=conn,
                                             timeout=aiohttp.ClientTimeout(total=60)) as sess:
                r = await tm.fetch_keyword_rss(sess, kw, asyncio.Semaphore(1))
        out.append({
            "keyword": kw,
            "status": r.get("status"),
            "error": r.get("error"),
            "articles": r.get("articles"),
            "recent_24h": r.get("recent_articles"),
            "weighted_count": r.get("weighted_count"),
            "source_count": len(r.get("sources", [])),
            "sources_head": r.get("sources", [])[:6],
        })
    print(json.dumps(out, ensure_ascii=False, indent=2))


asyncio.run(main())
