#!/usr/bin/env python3
"""Break the register on purpose and make sure check-rules.py notices.

  python3 scripts/test-check-rules.py

Each test changes one thing in a copy of rules.json held in memory. Nothing on disk changes.
A test passes when the check fails for the reason named. The first test is the other way round:
the register as it stands must pass.
"""
import copy, importlib.util, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('check_rules',ROOT/'scripts'/'check-rules.py')
cr=importlib.util.module_from_spec(spec); spec.loader.exec_module(cr)
REG=json.loads((ROOT/'rules.json').read_text(encoding='utf-8'))

def broken(change):
    reg=copy.deepcopy(REG); change(reg['rules'],reg); return cr.check(reg)['bad']
def setf(rid,field,value):
    def f(rules,reg): rules[rid][field]=value
    return f
def says(rid,old,new):
    def f(rules,reg):
        for u in rules[rid]['used']: u['says']=[p.replace(old,new) for p in u['says']]
    return f
def drop_rule(rid):
    def f(rules,reg): del rules[rid]
    return f

TESTS=[
 # name, change, words that must appear in a failure
 ("A period changed in the register only (6 months to 999 years)", setf('tas-ombudsman-6-months','period','999 years'), "999 years"),
 ("A period changed by one unit (28 days to 28 business days)", setf('nt-ntcat-referral','period','28 business days'), "28 business days"),
 ("A period shortened (45 business days to 45 days)", setf('qld-agency-45','period','45 days'), "45 days"),
 ("A money limit changed ($100,000 to $10,000)", setf('qld-qcat-cap','period','$10,000'), "$10,000"),
 ("A money limit with a digit added ($60,000 to $160,000)", setf('nt-ntcat-cap','period','$160,000'), "$160,000"),
 ("A period left as words with no number", setf('vic-vcat-referral','period','about two months'), "must hold a number"),
 ("The page no longer says a recorded phrase", says('vic-vcat-referral','OVIC cannot extend','OVIC can extend'), "does not say"),
 ("A phrase recorded with a different number", says('act-court-6-months','6 months','9 months'), "does not say"),
 ("A rule filed under the wrong place", setf('wa-sat-review','place','sa'), "does not say"),
 ("A rule removed, leaving a limit on the page with no rule", drop_rule('nsw-ncat-cap'), "no rule holds this limit"),
 ("A law that is not in the laws list", setf('act-12-months','law','act-made-up'), "not in the laws list"),
 ("A basis that is not allowed", setf('cth-art-review','basis','checked'), "basis"),
 ("A must-or-can value that is not allowed", setf('qld-agency-45','force','will'), "force"),
 ("A checked date that is not a date", setf('nt-ntcat-cap','checked','last week'), "not a date"),
 ("A checked date in the future", setf('nt-ntcat-cap','checked','2031-01-01'), "in the future"),
]

def main():
    fails=0
    clean=cr.check(REG)['bad']
    print(('PASS' if not clean else 'FAIL'),'The register as it stands passes the check'); fails+=bool(clean)
    for b in clean: print('     ',b)
    for name,change,want in TESTS:
        bad=broken(change); hit=[b for b in bad if want in b]
        ok=bool(hit); fails+=not ok
        print(('PASS' if ok else 'FAIL'),name, '' if ok else f"(the check said: {bad[:2] or 'nothing'})")
    print(f"\n{len(TESTS)+1-fails} of {len(TESTS)+1} tests passed.")
    return 1 if fails else 0
if __name__=='__main__': sys.exit(main())
