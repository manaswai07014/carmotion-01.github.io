#!/usr/bin/env python3
"""Read-only: Hermes cron job health snapshot (last_status / last_error / streak)."""
import json
from pathlib import Path

p = Path('/home/hermes/.hermes/cron/jobs.json')
d = json.loads(p.read_text(encoding='utf-8'))
jobs = d.get('jobs', d) if isinstance(d, dict) else d

print(f'{"NAME":42s} {"SCHED":16s} {"DELIVER":8s} {"STATUS":10s} {"STREAK":6s} ERROR')
for j in jobs:
    name = str(j.get('name', '?'))
    sched = str(j.get('schedule', {}).get('display', '')) if isinstance(j.get('schedule'), dict) else str(j.get('schedule', ''))
    deliver = str(j.get('deliver'))
    st = j.get('last_status') or (j.get('state', {}) or {}).get('last_status') or '?'
    streak = j.get('consecutive_failures') or (j.get('state', {}) or {}).get('consecutive_failures') or 0
    err = j.get('last_error') or (j.get('state', {}) or {}).get('last_error') or ''
    err = str(err).replace('\n', ' ')[:90]
    print(f'{name[:42]:42s} {sched[:16]:16s} {deliver[:8]:8s} {str(st)[:10]:10s} {str(streak)[:6]:6s} {err}')
