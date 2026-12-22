"""Log race check + append operator audit line (append-only, guarded)."""
import pathlib, datetime, os, re
BASE = pathlib.Path('/home/hermes/car-evolution-project')
log = BASE/'wiki/log.md'
st = log.stat()
print('mtime:', datetime.datetime.fromtimestamp(st.st_mtime).astimezone().isoformat())
lines = log.read_text(encoding='utf-8', errors='replace').splitlines()
print('total lines:', len(lines))
print('--- last 5 ---')
for l in lines[-5:]:
    print('   ', l)
print('--- recent TOPIC-V2 lines ---')
for l in lines:
    if 'TOPIC-V2' in l:
        print('   ', l)
