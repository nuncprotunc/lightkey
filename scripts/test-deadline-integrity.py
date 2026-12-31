#!/usr/bin/env python3
"""Put the mistakes a time limit can carry into copies of the register and the pages, and make sure each one fails.

  python3 scripts/test-deadline-integrity.py

Written on 29 December 2026. Seven time limits had gone live with the right number of days counted from the wrong
event, or with a summary that dropped a shorter limit. The register had each fact right. The check compared the number
with the page and nothing else. Each test below is one way a legal fact and the public wording can part company.

Nothing on disk changes: the register is copied in memory, and a changed page is loaded into the check's own store.
Where a mistake is made on the page, the same change is made to the words the register records, so the old
"the page does not say this" test cannot be what catches it. The test names the finding that must catch it.
'OK AS IT IS' tests are the other way round: wording that is right, in a different form, must pass.
The PDF tests are in scripts/test-print-parity.js, because they need a browser.
A pass here shows the check notices these mistakes. It does not show that any rule states the law correctly.
"""
import copy, importlib.util, io, json, sys, tempfile, contextlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('check_rules',ROOT/'scripts'/'check-rules.py')
cr=importlib.util.module_from_spec(spec); spec.loader.exec_module(cr)
REG=json.loads((ROOT/'rules.json').read_text(encoding='utf-8'))
FOI='pathways/challenging-an-foi-decision/index.html'; TRIB='pathways/going-to-a-tribunal/index.html'; ASK='pathways/making-an-foi-request/index.html'
STATUS=json.loads((ROOT/'law-status.json').read_text(encoding='utf-8')); CONF=json.loads((ROOT/'currency.json').read_text(encoding='utf-8'))

def run(change, status=None, conf=None):
    """The findings after one change. Pages changed by the test are put back afterwards."""
    reg=copy.deepcopy(REG); saved,lines=dict(cr._cache),dict(cr._lines)
    try:
        change(reg['rules'],reg); return cr.check(reg,status=status,conf=conf)
    finally:
        cr._cache.clear(); cr._cache.update(saved); cr._lines.clear(); cr._lines.update(lines)
def on_page(path, old, new, count=1):
    html=(ROOT/path).read_text(encoding='utf-8')
    for q in ("'","\u2019","&rsquo;"):                         # the pages write an apostrophe in more than one way
        o,n=old.replace("'",q),new.replace("'",q)
        if html.count(o)>=count: cr.load(path, html.replace(o,n)); return
    raise AssertionError(f"the test's own words are not on {path}: {old[:60]}")
def swap(x, old, new):
    if isinstance(x,str): return x.replace(old,new)
    if isinstance(x,list): return [swap(v,old,new) for v in x]
    if isinstance(x,dict): return {k:swap(v,old,new) for k,v in x.items()}
    return x
def remark(rules):
    """Someone marks every rule as compared without looking, so only a real check can catch the change."""
    for r in rules.values():
        if r.get('compared'): r['compared']=dict(on='2026-12-29',mark=cr.mark(r,REG))
def reword(rules, rid, old, new, page=None):
    """Change words on the page and in the register together, so both still agree with each other."""
    page=page or next(u['page'] for u in rules[rid]['used'] for f in ('says','card','part') for p in u.get(f,[]) if old in p)
    for r in rules.values():
        for f in ('used','asked','exceptions'):
            if r.get(f): r[f]=swap(r[f],old,new)
    on_page(page, old, new); remark(rules)

def reword_all(rules, rid, old, new):
    """A careful rewording: the page, the words recorded for it, and the pointers and required words that quote them, all changed together."""
    for r in rules.values():
        for f in ('start_unstated','start_said','start_must'):
            if r.get(f): r[f]=swap(r[f],old,new)
    reword(rules,rid,old,new)

results=[]
def caught(name, change, must_say, **kw):
    bad=run(change,**kw)['bad']; hit=[b for b in bad if must_say in b]
    results.append((bool(hit),name)); print(('CAUGHT    ' if hit else 'MISSED    ')+name+('' if hit else f"\n            expected a finding that says: {must_say}\n            got: {bad[:2]}"))
def fine(name, change, **kw):
    bad=run(change,**kw)['bad']
    results.append((not bad,name)); print(('OK AS IT IS ' if not bad else 'WRONGLY FAILED ')+name+('' if not bad else f"\n            {bad[:2]}"))

# The register and the pages as they stand
fine('The register and the pages as they are', lambda rules,reg: None)

# 1. Correct period, incorrect calculation event
caught('1. The right number of days, counted from the wrong event (the ART: from the decision, not from notice of it)',
       lambda rules,reg: reword(rules,'cth-foi-art-28',"is 28 days after you are given written notice of the OAIC's decision","is 28 days after the OAIC's decision"), 'the wrong start')
# 2. Correct event, incorrect period
caught('2. The right event, the wrong number of days (the ART: 21 days)',
       lambda rules,reg: reword(rules,'cth-foi-art-28',"is 28 days after you are given written notice","is 21 days after you are given written notice"), "does not record")
# 3. Working days changed to calendar days
caught('3. Working days become plain days (NSW internal review: 20 days)',
       lambda rules,reg: reword(rules,'nsw-gipa-internal-review-20',"Ask within 20 working days","Ask within 20 days"), "the period '20 working days' is not in what")
def to_part(rules,reg):
    reword(rules,'nsw-gipa-internal-review-20',"Ask within 20 working days","Ask within 20 days")
    for u in rules['nsw-gipa-internal-review-20']['used']:
        if "Ask within 20 days" in u.get('says',[]): u['says'].remove("Ask within 20 days"); u.setdefault('part',[]).append("Ask within 20 days")
    remark(rules)
caught('3b. The same, hidden by recording the changed words as a passing mention', to_part, "does not record")
# 4. Notice given changed to decision made, and given changed to received
caught('4. Notice given becomes the decision being made (VCAT: 60 days of the decision)',
       lambda rules,reg: reword(rules,'vic-foi-vcat-60',"within 60 days from the day you are given written notice of OVIC's decision","within 60 days of OVIC's decision"), 'the wrong start')
caught('4b. Notice given becomes notice received (the OAIC: 60 days after you receive notice)',
       lambda rules,reg: reword(rules,'cth-foi-ic-60',"within 60 days after you are given notice of the decision","within 60 days after you receive notice of the decision"), 'the wrong start')
caught('4c. The date on the notice becomes the day it arrives (Queensland: 20 business days from getting the decision)',
       lambda rules,reg: reword(rules,'qld-rti-internal-20',"20 business days from the date on the decision, not the day you got it","20 business days from getting the decision"), 'the wrong start')
caught('4d. The decision being made becomes being told (the Northern Territory Supreme Court: 60 days after you are told)',
       lambda rules,reg: reword(rules,'nt-foi-supreme-60',"within 60 days after the decision","within 60 days after you are told the decision"), 'the wrong start')
# 5. Objector deadline replaced with the applicant's deadline
caught("5. Someone objecting to a release is given the applicant's 60 days (the federal summary loses its 30 days)",
       lambda rules,reg: on_page(FOI,"OAIC review: 60 days, or 30 days if you are objecting to a release.","OAIC review: 60 days."), 'without the 30 days that some people have instead')
caught("5b. The objector's own line gives the applicant's number",
       lambda rules,reg: reword(rules,'cth-foi-ic-third-party-30',"apply within 30 days after you are given notice of the decision to release","apply within 60 days after you are given notice of the decision to release"), "the period '30 days' is not in what")
# 6. Mandatory permission omitted
def no_permission(rules,reg):
    rid,phrase=next((k,p) for k,r in rules.items() for u in r.get('used',[]) if u['page']==TRIB for p in u.get('says',[]) if 'You need its permission' in p)
    on_page(TRIB, phrase, phrase.replace('You need its permission','It is free'))
caught('6. A step that needs permission stops saying so', no_permission, 'does not say')
# 7. Discretionary extension presented as automatic
caught('7. More time that someone may allow is written as certain (the ART will allow more time)',
       lambda rules,reg: reword(rules,'cth-foi-art-28',"The ART can allow more time","The ART will allow more time"), 'makes more time sound certain')
def offer(rules,reg):
    r=rules['vic-vcat-referral']; old=next(p for u in r['used'] for p in u.get('says',[])+u.get('part',[]) if 'cannot extend' in p)
    reword(rules,'vic-vcat-referral',old,'OVIC can give you more time')
caught('7b. More time is offered where the register says there is none', offer, 'offers more time')
# 8. Existing exception omitted
def no_exception(rules,reg):
    rid,u,e=next((k,u,e) for k,r in rules.items() for e in (r.get('exceptions') or []) if isinstance(e,dict) and e.get('page') for u in r['used'] if cr.norm(e['page']) in cr.page(u['page']).get((e.get('place',r['place']),None),''))
    on_page(u['page'], e['page'], 'Nothing else applies')
caught('8. An exception the register records disappears from the page', no_exception, 'the words that carry this exception')
# 9. Correct detailed instructions but incorrect summary
caught('9. The step is right and the summary counts from the wrong event (Victoria: the summary says from the decision)',
       lambda rules,reg: reword(rules,'vic-foi-ovic-28',"OVIC review: usually 28 days after you are given written notice of the decision","OVIC review: usually 28 days from the decision"), 'the wrong start')
def summary_number(rules,reg):
    on_page(FOI,"OAIC review: 60 days, or 30 days","OAIC review: 90 days, or 30 days")
    for u in rules['cth-foi-ic-60']['used']:
        u['card']=[c for c in u.get('card',[]) if '60 days' not in c] or u.get('card',[])
        if u['page']==FOI and u.get('step')==1: u['card']=[]; u['says']=[]; u['part']=["OAIC review: 90 days"]
    remark(rules)
caught('9b. The summary gives another number, kept in the register as a passing mention (OAIC review: 90 days)', summary_number, 'does not record')
# 11. Correct register but materially different public wording
caught('11. The register is right and the page says something else', lambda rules,reg: on_page(FOI,"after you are given written notice of the OAIC's decision","after the OAIC decides"), 'does not say')
# 12. Changed legal facts retaining an obsolete verification mark
def new_fact(field,value):
    def f(rules,reg): rules['cth-foi-art-28'][field]=value
    return f
caught('12. What starts the clock is changed in the register, and the old mark stays', new_fact('runs_from','decision'), 'changed after they were last compared')
caught('12b. The same for the words about the start', new_fact('starts','From the decision.'), 'changed after they were last compared')
caught('12c. The same for who may allow more time', new_fact('moves','No.'), 'changed after they were last compared')
# 14. A new deadline appearing on a page without a corresponding register entry
caught('14. A new time limit appears on a page, with no rule', lambda rules,reg: on_page(FOI,"Ask the agency in writing within 30 days","Ask the agency in writing within 30 days. Send your reasons within 5 days"), 'no rule holds this limit')
caught('14b. The same for a limit in hours', lambda rules,reg: on_page(FOI,"Ask the agency in writing within 30 days","Ask the agency in writing within 30 days. Reply within 48 hours"), 'no rule holds this limit')
def new_page(rules,reg): reg['not_covered'].pop('legal/index.html')
caught('14c. A page that gives limits is in neither list, so nothing reads it', new_page, 'gives a time or money limit and is not checked')

# What starts the clock must be said, or recorded as unsaid
def forget(rules,reg): rules['cth-foi-internal-30'].pop('start_unstated')
caught('15. A number with no start, and nothing records that the page leaves it out', forget, 'gives this limit as a number with no start')
def stale(rules,reg): rules['cth-foi-art-28']['start_unstated']={FOI:'x'}
caught('15b. The register says a page gives no start when it does', stale, "'start_unstated' says")
def none(rules,reg): rules['cth-foi-art-28'].pop('runs_from')
caught('15c. A time limit with no start recorded at all', none, "say in 'runs_from'")

# A law that changes after a rule was read. Each case starts from a quiet watch: a copy of the real record with every
# change the watch has found taken out, so that only the change the case makes can decide its result. On 31 December 2026
# the real watch found a new version of the Magistrates' Court Act 1989 (Vic) and suspended the two Victorian rules that
# cite it. Case 16 read the real record, so it counted those two as rules the federal change had wrongly reached and
# failed, though the check had done the right thing. The made-up version day is one no rule can have been read after.
LATER='9999-12-31'
def law_moved(*keys):
    st=copy.deepcopy(STATUS)
    for rec in st['laws'].values(): rec.pop('since',None)
    for key in keys: st['laws'].setdefault(cr.law_changes.__globals__['_watch'].law_key(REG['laws'][key]['url'])[0],{})['since']=LATER
    return st
cr.law_changes(REG,STATUS,CONF)                                  # loads the watch
changed=run(lambda rules,reg: None, status=law_moved('cth-foi-1982'), conf=CONF)['changed']
cites={k for k,r in REG['rules'].items() if r.get('law')=='cth-foi-1982'}
ok=bool(changed) and cites<=set(changed) and not any(REG['rules'][k]['place'] not in ('cth','all') for k in changed)
results.append((ok,'16')); print(('CAUGHT    ' if ok else 'MISSED    ')+f"16. A new version of the federal FOI Act suspends the {len(cites)} rules that cite it, and no rule of another place ({len(changed)} suspended)")
quiet=run(lambda rules,reg: None, status=law_moved(), conf=CONF)['changed']
ok=not quiet
results.append((ok,'16d')); print(('OK AS IT IS ' if ok else 'WRONGLY FLAGGED ')+f"16d. With no change recorded for any law, no rule is suspended ({len(quiet)} suspended)")
both=run(lambda rules,reg: None, status=law_moved('cth-foi-1982','vic-magistrates-1989'), conf=CONF)['changed']
vic={k for k,r in REG['rules'].items() if r.get('law')=='vic-magistrates-1989'}
ok=bool(vic) and set(both)==set(changed)|vic
results.append((ok,'16e')); print(('CAUGHT    ' if ok else 'MISSED    ')+f"16e. A Victorian Act changes on the same day: its {len(vic)} rules are suspended as well, and the federal count stays the same ({len(both)} suspended)")
cr.CHANGED.clear(); cr.CHANGED.update(changed); r=REG['rules']['cth-foi-art-28']
ok=cr.status(r,'starts','cth-foi-art-28')=='law_changed' and cr.status(REG['rules']['vic-foi-vcat-60'],'starts','vic-foi-vcat-60')!='law_changed'
results.append((ok,'16b')); print(('CAUGHT    ' if ok else 'MISSED    ')+"16b. Their fields stop counting as verified, and a Victorian rule keeps its status"); cr.CHANGED.clear()
caught('16c. The law watch cannot be read, so nobody knows whether a law changed', lambda rules,reg: None, 'cannot tell whether a law has changed', status={'laws':None}, conf=None) if False else None
bad=cr.check(copy.deepcopy(REG),status='not a record',conf=CONF)['bad']; ok=any('cannot tell whether a law has changed' in b for b in bad)
results.append((ok,'16c')); print(('CAUGHT    ' if ok else 'MISSED    ')+"16c. The law watch's record cannot be read: the check fails, and does not take that as no change")

# 13. Missing, malformed or unreadable register
def main_with(text):
    with tempfile.TemporaryDirectory() as d:
        if text is not None: (Path(d)/'rules.json').write_text(text,encoding='utf-8')
        keep,argv=cr.ROOT,sys.argv
        try:
            cr.ROOT=Path(d); sys.argv=['check-rules.py']; out=io.StringIO()
            with contextlib.redirect_stdout(out): code=cr.main()
        finally: cr.ROOT=keep; sys.argv=argv
        return code,out.getvalue()
for name,text in (('13. The register is missing',None),('13b. The register is not valid JSON','{"rules": {'),('13c. The register is empty','{}'),('13d. The register has rules and nothing else','{"rules":{"x":{}},"laws":{}}')):
    code,out=main_with(text); ok=code==1 and 'Nothing was checked' in out
    results.append((ok,name)); print(('CAUGHT    ' if ok else 'MISSED    ')+name+('' if ok else f"\n            exit {code}: {out[:160]}"))

# Wording that is right, in another form, must pass
fine("'Told' for notice given (the OAIC: after you are told the decision)",
     lambda rules,reg: reword(rules,'cth-foi-ic-60',"within 60 days after you are given notice of the decision","within 60 days after you are told the decision"))
fine("A notice named without a verb, for a limit that runs from receiving it (the Northern Territory: 30 days of that notice)", lambda rules,reg: None)
fine("The date on the notice, where the law counts from it (Queensland: from the date on the decision)",
     lambda rules,reg: reword_all(rules,'qld-rti-internal-20',"from the date on the decision, not the day you got it","from the date on the decision"))
fine("Reasons that are 'given' or that you 'get' (the ART: from when you get that statement)",
     lambda rules,reg: reword(rules,'cth-foi-art-28',"count 28 days from when you are given that statement","count 28 days from when you get that statement"))
fine("A choice written as a choice in other words (the ART may allow more time)",
     lambda rules,reg: reword(rules,'cth-foi-art-28',"The ART can allow more time","The ART may allow more time"))
def alone_ok(rules,reg): pass
fine("A summary for the person who made the request, with its recorded reason for leaving out the objector's limit", alone_ok)

# Mistakes the check cannot notice. Each is tried, so nobody takes a pass for more than it is.
# ---- The start beside a limit, the labelled reasons and the counting table (added with the 74 limits whose own words gave no start)
MONEY='pathways/someone-owes-you-money/index.html'
def shared_gone(rules,reg): on_page(MONEY,'The time runs from the day your right to claim arose.',''); remark(rules)
caught("The money guide's shared sentence on when the time runs is deleted, and the eight debt limits that lean on it are left as they are", shared_gone, "gives words that are not in a line with this limit")
def beside_wrong(rules,reg): rules['qld-rti-charges-20']['runs_from']='received'; remark(rules)
caught("A rule's start is changed to 'received' while the words beside its limit still say to count from the date of the notice", beside_wrong, "the wrong start on")
def bare_reason(rules,reg): rules['cth-foi-internal-decide-30']['start_unstated'][FOI]='It is fine as it is.'; remark(rules)
caught("A page with no start is waved through with a reason that carries no label", bare_reason, "must begin with one of")
def elsewhere_lost(rules,reg): reword(rules,'wa-foi-internal-30','Ask within 30 days after you are given written notice of the decision','Ask within 30 days')
caught("WA's internal review line loses its start again, while Making an FOI Request still says the other guide gives it", elsewhere_lost, "no other page of this rule does")
def two_days(rules,reg): reword(rules,'tas-tascat-termination-2','appeal within 2 days after the decision is made','appeal within 2 days after you are told the decision')
caught("Tasmania's 2-day appeal limit is counted from being told, on the page and in the register's record of the page", two_days, "the wrong start on")
# ---- One step cannot borrow a start from another step (South Australia, found by an outside review on 29 December 2026)
SA4=[('Ombudsman SA within 30 days after you are given notice of the internal review decision','Ombudsman SA within 30 days'),
     ('Or go straight to SACAT within 30 days after you are given notice of the decision','Or go straight to SACAT within 30 days')]
def sa_step4(rules,reg):
    for old,new in SA4: reword(rules,'sa-foi-external-30',old,new)
caught("South Australia, step 4 loses both starts again while step 7 still gives a start for the same rule on a different route", sa_step4, "gives this limit as a number with no start")
def sa_whole_page(rules,reg):
    sa_step4(rules,reg); rules['sa-foi-external-30']['start_unstated'][FOI]='Assumed: step 7 gives a start for this rule.'; remark(rules)
caught("The same, and someone records one reason for the whole page", sa_whole_page, "One reason for the whole page cannot cover it")
def sa_wrong_pointer(rules,reg):
    sa_step4(rules,reg); rules['sa-foi-external-30']['start_unstated'][FOI+'#4']='Step 3: the same deadline on the same route.'; remark(rules)
caught("The same, and step 4 is pointed to a step that gives no start for this rule", sa_wrong_pointer, "which does not give the start for this rule")
def named_not_there(rules,reg): rules['wa-guardianship-refer-7']['start_unstated'][TRIB]='Named: "If the tribunal says no". The line names what sets the time off.'; remark(rules)
caught("A reason says the line names what sets the time off, and quotes words that are not in the line", named_not_there, "they must be in the line")
def summary_loses_step(rules,reg): reword(rules,'nt-foi-internal-30','Ask within 30 days after you are given notice of the decision','Ask within 30 days')
caught("A step that the summary points to loses its start", summary_loses_step, "which does not give the start for this rule")
def fed_alt_gone(rules,reg): on_page(FOI,' In those cases, also work out the date 15 days after the day the access was given.',''); remark(rules)
caught("The federal 15-day alternative is taken off the page while the register still records it as said there", fed_alt_gone, "does not say")

# ---- Each deadline and each route needs its own trigger. An outside audit of commit ae225a1 made nine changes the check accepted.
caught("A1. South Australia, step 4: only the Ombudsman SA trigger is removed", lambda rules,reg: reword(rules,'sa-foi-external-30',*SA4[0]), "with no start, while another limit in the same step has one")
caught("A2. South Australia, step 4: only the SACAT trigger is removed", lambda rules,reg: reword(rules,'sa-foi-external-30',*SA4[1]), "with no start, while another limit in the same step has one")
def sa1_to_7(rules,reg):
    q=rules['sa-foi-external-30']['start_unstated']; q[FOI+'#1']=q[FOI+'#1'].replace('Step 4:','Step 7:'); remark(rules)
caught("A3. South Australia, step 1 is pointed to step 7, which is a different route", sa1_to_7, "Quote the words in that step that give the start")
def wrong_guide(rules,reg): rules['cth-foi-internal-30']['start_unstated'][ASK]='Elsewhere: Going to a Tribunal gives the start.'; remark(rules)
caught("A4. 'Elsewhere' names a guide that does not give the start for the rule", wrong_guide, "must name the guide that gives the start")
def you_can(rules,reg): rules['wa-guardianship-refer-7']['start_unstated'][TRIB]='Named: "You can ask for more time". The line names what sets the time off.'; remark(rules)
caught("A5. 'You can' is offered as the words that name what sets the time off", you_can, "does not name an event")
caught("A6. Queensland: QCAT accepting the application is replaced with filing it", lambda rules,reg: reword(rules,'qld-qcat-serve-90','no later than 90 days after QCAT accepts it','no later than 90 days after you file it'), "('start_must')")
caught("A7. Federal: the later of the two times is reversed to the earlier", lambda rules,reg: reword(rules,'cth-foi-internal-30','the later of two dates','the earlier of two dates'), "('start_must')")
caught("A8. Federal: the 30-day trigger is removed while the 15-day alternative stays", lambda rules,reg: reword(rules,'cth-foi-internal-30','Ask the agency in writing within 30 days after you are given notice of the decision','Ask the agency in writing within 30 days'), "with no start, while another limit in the same step has one")
caught("A9. WA: the judgment taking effect is replaced with the judgment being made", lambda rules,reg: reword(rules,'wa-enforce-12-6','since the judgment took effect','since the judgment was made'), "('start_must')")
# ---- Round of 30 December 2026: the wording this round added or corrected cannot be quietly undone
DATA='pathways/after-a-data-breach/index.html'
caught("B1. Federal: 'You may have longer' goes back to 'You have longer', on the page and in the record of it",
       lambda rules,reg: reword(rules,'cth-foi-internal-30','You may have longer in three cases','You have longer in three cases'), "('start_must')")
caught("B2. Federal: the reader is told to add the 15 days to the 30",
       lambda rules,reg: reword(rules,'cth-foi-internal-30','Your deadline is the later of two dates: that date, and the end of your 30 days or of any extra time the agency allowed','Your deadline is 15 days after the end of your 30 days'), "('start_must')")
caught("B3. Federal: one of the three kinds of decision is dropped",
       lambda rules,reg: reword(rules,'cth-foi-internal-30','it said it gave you all of them when it did not, or it gave them','or it gave them'), "('start_must')")
caught("B4. Victoria, health records: a 60-day line loses 'after you receive the notice'",
       lambda rules,reg: reword(rules,'vic-hcc-vcat-conciliation-60','Conciliation failed: 60 days after you receive the notice','Conciliation failed: 60 days'), "gives this limit as a number with no start")
caught("B5. The credit ban is counted from being told, on the page and in the record of it",
       lambda rules,reg: reword(rules,'cth-credit-ban-21-days','It ends 21 days after the day your request is made','It ends 21 days after you are told the ban has started',page=DATA), "the wrong start on")
def late_line_gone(rules,reg): on_page(FOI,' Late? You can ask VCAT for more time. VCAT can say no.',''); remark(rules)
caught("B6. Victoria, FOI: the line on asking VCAT for more time is taken off the page while the register records it", late_line_gone, "does not say")
def interim_back(rules,reg): on_page(TRIB,'An urgent order appointing a guardian or administrator cannot be reheard.','Urgent and interim orders cannot be reheard.'); remark(rules)
caught("B7. Victoria, guardianship: the Act's exception is swapped back for 'urgent and interim orders'", interim_back, "the words that carry this exception")
def new_car_gone(rules,reg): on_page(MONEY,' That limit does not apply to a claim about a new vehicle used substantially for private purposes. Ask NCAT if yours counts.',''); remark(rules)
caught("B8. NSW: the new-vehicle exception to the $100,000 limit is taken off the money guide", new_car_gone, "the words that carry this exception")
def tas_court_time(rules,reg): reword(rules,'tas-tascat-termination-2','Get legal help straight away','The court can allow more time')
caught("B9. Tasmania: the 2-day limit is given a promise that the court can allow more time, which the Act does not clearly give", tas_court_time, "the register says there is none")
def mine_as_theirs(rules,reg):
    r=rules['vic-vcat-reopen-14']; r['start_unstated'][TRIB+'#0']="Theirs: VCAT's own time. The reader does not count it."; remark(rules)
caught("B10. A deadline the reader must keep is filed as someone else's time, so it needs no start", mine_as_theirs, "but 'who' is the reader")
def added_to_nothing(rules,reg): rules['nsw-gipa-extension-15'].pop('adds_to'); remark(rules)
caught("B11. Time said to be added to another period names no period", added_to_nothing, "Name that period's rule in 'adds_to'")

# C. More time, in words the check used to miss (31 December 2026). Before then it knew a few set phrases, such as
# "can allow more time". An outside review, and then our own probe, found that "can grant an extension", "you can
# apply out of time" and 24 other wordings passed, and so did a sentence put on a page that the register did not
# record. Each wording below goes on the page and into the register together, under a rule that records no power.
T2='tas-tascat-termination-2'; HELP='Get legal help straight away'
OFFERS=['The court can grant an extension','You can ask the court for an extension','You can ask the court for more time','The court may give you extra days',
 'The court might accept a late appeal','A late appeal can still be accepted','You can apply out of time','The court has power to extend the time',
 'The court is able to extend time','The court could let you appeal late','The deadline can be extended','Extensions are available',
 'You may still be able to appeal after the 2 days','The court can agree to a later date','Ask for an extension if you need one',
 "If you miss it, you can still appeal with the court's permission",'The time limit is flexible','The court can waive the time limit',
 'The court can give you a further period','Missing the 2 days is not fatal','The court can hear it even if you are past the 2 days']
for i,words in enumerate(OFFERS,1):
    caught(f"C{i}. More time offered where the register records no power: '{words}'", lambda rules,reg,w=words: reword(rules,T2,HELP,w), 'offers more time')
for i,words in enumerate(['The court will give you an extension','You will get an extension','An extension is automatic','The court must accept a late appeal'],1):
    caught(f"C{len(OFFERS)+i}. More time made to sound certain: '{words}'", lambda rules,reg,w=words: reword(rules,T2,HELP,w), 'makes more time sound certain')
# Certainty under a power the register records as a discretion (31 December 2026). The three wordings a reviewer
# put on the page and into the register together all passed: the sure word sat in front of 'extend' and nothing
# after the verb said 'more time'. Each wording below is made the same way, under a rule whose answer begins 'Yes'.
NCAT_CAN='NCAT can extend time limits'; QCAT_CAN='QCAT can extend a time limit'; ART_CAN='The ART can allow more time'
CERTAIN=[('nsw-ncat-extend',NCAT_CAN,'NCAT will extend time limits'),('nsw-ncat-extend',NCAT_CAN,'NCAT must extend time limits'),
 ('cth-foi-art-28',ART_CAN,'The ART will extend the deadline'),('nsw-ncat-extend',NCAT_CAN,'NCAT shall extend time limits'),
 ('nsw-ncat-extend',NCAT_CAN,'NCAT extends time limits'),('nsw-ncat-extend',NCAT_CAN,'NCAT always extends time limits'),
 ('nsw-ncat-extend',NCAT_CAN,'NCAT is required to extend time limits'),('nsw-ncat-extend',NCAT_CAN,'Time limits will be extended'),
 ('qld-qcat-extend',QCAT_CAN,'QCAT must extend a time limit'),('qld-qcat-extend',QCAT_CAN,'QCAT has to extend a time limit'),
 ('qld-qcat-extend',QCAT_CAN,'QCAT will waive a time limit'),('cth-foi-art-28',ART_CAN,'The ART gives more time'),
 ('cth-foi-art-28',ART_CAN,'The ART is bound to allow more time'),('cth-foi-art-28',ART_CAN,'You are entitled to more time'),
 ('cth-foi-art-28',ART_CAN,'You have a right to more time'),('cth-foi-art-28',ART_CAN,'The ART will still accept it late')]
for i,(rid,old,words) in enumerate(CERTAIN,1):
    caught(f"D{i}. A discretion turned into a certainty, on the page and in the register together: '{words}'", lambda rules,reg,r=rid,o=old,w=words: reword(rules,r,o,w), 'makes more time sound certain')
for rid,old,words in [('nsw-ncat-extend',NCAT_CAN,'NCAT may extend time limits'),('nsw-ncat-extend',NCAT_CAN,'NCAT has the power to extend time limits'),
 ('qld-qcat-extend',QCAT_CAN,'QCAT is able to extend a time limit'),('cth-foi-art-28',ART_CAN,'The ART will decide whether to allow more time'),
 ('cth-foi-art-28',ART_CAN,'You must ask the ART for more time. The ART can allow more time')]:
    fine(f"A discretion kept as a discretion, in other words: '{words}'", lambda rules,reg,r=rid,o=old,w=words: reword(rules,r,o,w))
def page_only(extra, old=HELP, page=TRIB):
    def f(rules,reg): on_page(page, old, old+'. '+extra); remark(rules)
    return f
caught("C26. A sentence about more time is put on the page and the register is not told", page_only('The court can grant an extension'), 'in words no rule records')
caught("C27. The same, in words that another place's rule records (Victoria's 'The court can allow more time', put in Tasmania's line)", page_only('The court can allow more time'), 'in words no rule records')
def in_a_link(rules,reg): on_page(TRIB, HELP, HELP+'. <a href="https://example.org/">The court can give you more time</a>'); remark(rules)
caught("C28. The promise is put inside a link, where the name of an outside page would go", in_a_link, 'in words no rule records')
def power_lost(rules,reg): rules['vic-vcat-extend']['moves']='No. The Act gives none.'; remark(rules)
caught("C29. A rule that general advice rests on stops recording a power (the advice to ask a tribunal for more time)", power_lost, 'offers more time')
def thin_excuse(rules,reg):
    next(u for u in rules['act-acat-25000']['used'] if 'not_time' in u)['not_time']='n/a'; remark(rules)
caught("C30. Words are waved through as 'not about time' with no reason given", thin_excuse, "must say in a sentence why")
def excuse_an_offer(rules,reg):
    reword(rules,T2,HELP,'The court can grant an extension')
    for u in rules[T2]['used']:
        if any('grant an extension' in p for p in u.get('says',[])+u.get('part',[])): u['not_time']='These words are about something other than a time limit, honestly.'
caught("C31. A real offer of more time is marked 'not about time' to get it through", excuse_an_offer, 'changed after they were last compared', status=None)
fine("A warning is not an offer (the 2-day line says a late appeal may not be accepted)", lambda rules,reg: reword(rules,T2,HELP,'A late appeal may not be accepted'))
fine("Nor is saying plainly that there is no more time", lambda rules,reg: reword(rules,T2,HELP,'The court cannot give you more time'))
fine("A power written in other words, where the register records one (the ART may grant an extension)",
     lambda rules,reg: reword(rules,'cth-foi-art-28',"The ART can allow more time","The ART may grant an extension"))
def both_changed(rules,reg):
    q=rules['sa-foi-external-30']['start_unstated']; q[FOI+'#1']='Step 7: "after you are given notice of Ombudsman SA’s decision". The same deadline on the same route.'; remark(rules)

def guessed(rules,reg): reg['counting']['others']['tas-rti-2009'].update(words='A working day is any day that is not a Saturday or a Sunday.')
caught("Tasmania's working day is filled in from the other states, though no definition was read", guessed, "the law was not read, and the entry still gives a counting rule")
def act_guessed(rules,reg): e=reg['counting']['places']['act']; e['first_day']=None; e.pop('open')
caught("A place recorded from guidance has its first day left blank with no open question", act_guessed, "must carry the question in 'open'")
def no_table(rules,reg): del reg['counting']
caught("The record of how each place counts days is deleted", no_table, "has no 'counting'")
fine("Every line that says 'after you are given notice of the decision' is reworded to 'after you are notified of the decision'",
     lambda rules,reg: reword_all(rules,'cth-foi-internal-30','after you are given notice of the decision','after you are notified of the decision'))

def gap(name, change, **kw):
    bad=run(change,**kw)['bad']; print(('KNOWN GAP, not caught ' if not bad else 'NOW CAUGHT (move it up) ')+name); results.append((not bad,name))
def both_wrong(rules,reg):
    reword(rules,'cth-foi-art-28',"is 28 days after you are given written notice of the OAIC's decision","is 28 days after the OAIC's decision")
    r=rules['cth-foi-art-28']; r['runs_from']=['decision','reasons']; r['starts']='From the decision.'; remark(rules)
gap('The register and the page are changed to the same wrong start, and marked as compared', both_wrong)
def said_now(rules,reg):
    rules['cth-foi-internal-30']['runs_from']='decision'; remark(rules)
caught("A start recorded wrongly for a limit whose page now says the start (this was a known gap until the page said it)", said_now, "the wrong start on")
def unsaid_wrong(rules,reg):
    rules['cth-foi-internal-decide-30']['runs_from']='decision'; remark(rules)
gap('A start recorded wrongly for a limit whose page gives only the number', unsaid_wrong)
def false_reason(rules,reg): rules['cth-foi-internal-decide-30']['start_unstated'][FOI]='Assumed: nobody could be late because of this.'; remark(rules)
gap("An 'Assumed' reason that is not true: the check counts the step as not told to the reader, and only a person can say the start belongs on the page", false_reason)
gap("A pointer changed to another route's step together with that step's own words: the check sees a real step and real words, and only a person knows the route", both_changed)
def both_gone(rid):
    def f(rules,reg):
        for u in rules[rid]['used']:
            for p in u.get('says',[])+u.get('card',[])+u.get('part',[]): on_page(u['page'],p,'')
        del rules[rid]; remark(rules)
    return f
# a permission rule whose words stand in a sentence of their own, so taking them out breaks nothing else
alone=[k for k,r in REG['rules'].items() if r['kind']=='gate' and any('permission' in p.lower() for u in r.get('used',[]) for p in u.get('says',[])) and not any(k in json.dumps(o) for j,o in REG['rules'].items() if j!=k)]
quiet=next((k for k in alone if not run(both_gone(k))['bad']),None)
print(('KNOWN GAP, not caught ' if quiet else 'NOW CAUGHT (move it up) ')+f"A permission rule and its words are taken out of the register and the page together, and every rule is marked as compared{' ('+quiet+')' if quiet else ''}"); results.append((bool(quiet),'both gone'))

done=sum(1 for ok,_ in results if ok)
print(f"\n{done} of {len(results)} tests behaved as expected.")
sys.exit(0 if done==len(results) else 1)
