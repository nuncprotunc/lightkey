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
    reg=copy.deepcopy(REG); saved=dict(cr._cache)
    try:
        change(reg['rules'],reg); return cr.check(reg)['bad']
    finally:
        cr._cache.clear(); cr._cache.update(saved)   # undo any change a test made to a page held in memory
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
def step(rid,n):
    def f(rules,reg): rules[rid]['used'][0]['step']=n
    return f
def blank(rid,field,keep_question=False):
    def f(rules,reg):
        rules[rid][field]=None
        if not keep_question: (rules[rid].get('open') or {}).pop(field,None)
    return f
def question_on_filled(rid,field):
    def f(rules,reg): rules[rid].setdefault('open',{})[field]='left over'
    return f
def drop_other_law(rid,field):
    def f(rules,reg): (rules[rid].get('other_law') or {}).pop(field,None)
    return f
def other_law_on(rid,field):
    def f(rules,reg): rules[rid].setdefault('other_law',{})[field]='left over'
    return f
def page_loses(path,place,words):
    """The page itself changes: these words disappear from one place's text."""
    def f(rules,reg):
        pg=dict(cr.page(path))
        for k in list(pg):
            if k[0]==place: pg[k]=pg[k].replace(cr.norm(words),'')
        cr._cache[path]=pg
    return f

def drop_words(rid,words):
    def f(rules,reg):
        for u in rules[rid]['used']: u['says']=[p for p in u['says'] if words not in p]
    return f
def part(rid,old,new):
    def f(rules,reg):
        for u in rules[rid]['used']:
            if u.get('part'): u['part']=[p.replace(old,new) for p in u['part']]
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
 ("The words are on the page, but in a different step", step('qld-qcat-referral',3), "does not say"),
 ("Earlier swapped for later in the recorded words", says('qld-oic-12-months','whichever came first','whichever came later'), "does not say"),
 ("The page drops one of the two NT triggers", page_loses('pathways/making-a-privacy-complaint/index.html','nt',"and the mediator's certificate"), "does not say"),
 ("The page changes a period and the register does not (60 days to 90 days)", page_loses('pathways/making-a-privacy-complaint/index.html','vic',"60 days from getting OVIC's notice"), "does not say"),
 ("A blank with no question recorded", blank('vic-vcat-referral','if_late'), "blank with no question"),
 ("A question left on a field that now has a value", question_on_filled('wa-sat-review','moves'), "has a value"),
 ("'n/a' on a time limit with no reason", setf('tas-ombudsman-6-months','review','n/a'), "n/a with no reason"),
 ("A Silent value with no question about other laws", drop_other_law('act-court-6-months','moves'), "Silent with nothing in 'other_law'"),
 ("A question about other laws left on a field that is not Silent", other_law_on('wa-sat-review','moves'), "is not a Silent value"),
 ("A field basis that is not allowed", setf('vic-vcat-cap','field_basis',{'review':'hearsay'}), "field_basis"),
 ("A fee changed in the register only ($64 to $94)", setf('nsw-money-fees','period','$94 or $179'), "$94"),
 ("A kind that is not allowed", setf('nsw-money-fees','kind','price'), "kind"),
 ("A money guide limit with no rule behind it", drop_rule('nsw-money-fees'), "no rule holds this limit"),
 ("A second mention of a limit with no rule behind it (the first mention has one)", drop_words('nt-ntcat-referral','The 28 days start when you have both'), "no rule holds this limit"),
 ("A shorter mention that has left the page", part('nsw-gipa-extension-15','15 working days','25 working days'), "does not say"),
 ("The tribunal guide loses a South Australian limit", page_loses('pathways/going-to-a-tribunal/index.html','sa','apply within 2 working days'), "does not say"),
 ("The FOI request guide changes a fee and the register does not", page_loses('pathways/making-an-foi-request/index.html','sa','Fee $44.70 from 1 July 2026'), "does not say"),
 ("The FOI guide loses a Tasmanian limit", page_loses('pathways/challenging-an-foi-decision/index.html','tas','No decision after 15 working days? Go to step 4'), "does not say"),
]

# Mistakes the check is known NOT to catch. These fields are prose the check cannot read against the page.
# If the check ever starts catching one, move it up into TESTS.
KNOWN_GAPS=[
 ("A trigger swapped in the register only (earlier to later)", setf('qld-oic-12-months','starts',"From the agency's answer, or from when its time to answer ran out, whichever came later.")),
 ("Must changed to can in the register only", setf('act-conciliation-attend','force','can')),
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
    for name,change in KNOWN_GAPS:
        caught=bool(broken(change))
        print(('NOW CAUGHT (move it into TESTS)' if caught else 'KNOWN GAP, not caught'),name)
    print(f"\n{len(TESTS)+1-fails} of {len(TESTS)+1} tests passed. {len(KNOWN_GAPS)} known gaps listed above.")
    return 1 if fails else 0
if __name__=='__main__': sys.exit(main())
