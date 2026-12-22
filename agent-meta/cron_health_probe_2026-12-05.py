#!/usr/bin/env python3
"""Read-only cron job health probe for 2026-12-05 auto-wiki ingestion report."""
import json, re
from pathlib import Path

p = Path('/home/hermes/.hermes/cron/jobs.json')
data = json.loads(p.read_text(encoding='utf-8'))
jobs = data.get('jobs', data) if isinstance(data, dict) else data
print("total jobs:", len(jobs))
for j in jobs:
    n = j.get('name', '')
    lr = j.get('last_run') or {}
    if not isinstance(lr, dict):
        lr = {}
    err = lr.get('error') or j.get('last_error') or ''
    if isinstance(err, str) and len(err) > 260:
        err = err[:260] + '...'
    print("-" * 70)
    print("name      :", n)
    print("schedule  :", j.get('schedule'), "| deliver:", j.get('deliver'))
    print("last_run  :", lr.get('at') or lr.get('started_at') or lr.get('timestamp') or j.get('last_run_at'))
    print("status    :", lr.get('status') or j.get('last_status'))
    print("streak    :", lr.get('consecutive_errors', j.get('consecutive_errors')))
    if err:
        print("error     :", err.replace('\n', ' ')[:260])
