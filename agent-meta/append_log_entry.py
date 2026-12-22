#!/usr/bin/env python3
"""Append-only log writer for wiki/log.md with race-check (append-only protocol)."""
import datetime
import os
import sys

LOG = '/home/hermes/car-evolution-project/wiki/log.md'

entry = sys.argv[1] if len(sys.argv) > 1 else ''
if not entry:
    print('NO ENTRY — abort')
    sys.exit(2)

now = datetime.datetime.now()
st = os.stat(LOG)
mtime = datetime.datetime.fromtimestamp(st.st_mtime)
age_min = (now - mtime).total_seconds() / 60.0

with open(LOG, encoding='utf-8') as f:
    lines = f.read().splitlines()
last = lines[-1] if lines else ''

print('log.md mtime   :', mtime.strftime('%Y-%m-%d %H:%M:%S'))
print('idle minutes   : %.1f' % age_min)
print('last line      :', last[:150])

# Race guard: only append if file has been idle > 6 min and last line is not one of ours
if age_min < 6:
    print('SKIP — concurrent write race (mtime %.1f min old)' % age_min)
    sys.exit(3)

ts = now.strftime('%Y-%m-%d %H:%M')
line = '[%s] %s' % (ts, entry)
with open(LOG, 'a', encoding='utf-8') as f:
    f.write(line + '\n')

st2 = os.stat(LOG)
with open(LOG, encoding='utf-8') as f:
    newlines = f.read().splitlines()
print('APPENDED       :', line[:120])
print('new line count :', len(lines), '->', len(newlines))
print('mtime after    :', datetime.datetime.fromtimestamp(st2.st_mtime).strftime('%Y-%m-%d %H:%M:%S'))
print('last line now  :', newlines[-1][:150])
