#!/usr/bin/env python3
"""Temporary notices that end on a set day, such as a service's holiday closure.

A notice is written between two markers, with the first day it no longer applies:

    <!--until 2027-01-04--><p class="lk-until" data-until="2027-01-04">…</p><!--/until-->

On screen, js/components.js hides it from that day (Melbourne time). This script takes it out of
the page itself: the daily Law watch job runs it with --write, so the notice leaves the source on
its last morning without anyone having to remember. Without --write it fails if an ended notice is
still in a page, and lists the notices still running.

  python3 scripts/expire-notices.py           check
  python3 scripts/expire-notices.py --write   remove every ended notice
"""
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
TODAY = dt.datetime.now(ZoneInfo('Australia/Melbourne')).date()
BLOCK = re.compile(r'[ \t]*<!--until (\d{4}-\d{2}-\d{2})-->.*?<!--/until-->\n?', re.S)


def main():
    write = '--write' in sys.argv
    pages = subprocess.run(['git', 'ls-files', '*.html'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    ended, running = [], []
    for rel in pages:
        if rel.startswith('print/'):
            continue
        path = ROOT / rel
        html = path.read_text(encoding='utf-8')
        found = [(m, dt.date.fromisoformat(m.group(1))) for m in BLOCK.finditer(html)]
        if not found:
            continue
        for m, until in found:
            (ended if until <= TODAY else running).append(f'{rel}: until {until}')
        if write and any(until <= TODAY for _, until in found):
            html = BLOCK.sub(lambda m: '' if dt.date.fromisoformat(m.group(1)) <= TODAY else m.group(0), html)
            path.write_text(html, encoding='utf-8')
    if write:
        print(f'Removed {len(ended)} ended notice(s).' + ('\n  ' + '\n  '.join(ended) if ended else ''))
        return
    if ended:
        print('These notices have ended but are still in the page. Run: python3 scripts/expire-notices.py --write')
        print('  ' + '\n  '.join(ended))
        sys.exit(1)
    print(f'Notices passed: {len(running)} running, none ended.' + ('\n  ' + '\n  '.join(running) if running else ''))


if __name__ == '__main__':
    main()
