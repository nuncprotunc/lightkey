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
    reg=copy.deepcopy(REG); saved,lines=dict(cr._cache),dict(cr._lines)
    try:
        change(reg['rules'],reg); return cr.check(reg)['bad']
    finally:                                         # undo any change a test made to a page held in memory
        cr._cache.clear(); cr._cache.update(saved); cr._lines.clear(); cr._lines.update(lines)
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

def html(path,old,new):
    """The code of the page changes, and is read again from the start."""
    def f(rules,reg):
        code=(ROOT/path).read_text(encoding='utf-8'); assert old in code,(path,old)
        cr.load(path,code.replace(old,new))
    return f
def answers(fam,place,q,new):
    """A place's answer to one of the questions is taken away, or changed."""
    def f(rules,reg):
        if new is None: del reg['place_answers'][fam][place][q]
        else: reg['place_answers'][fam][place][q]=new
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

def only_a_note(rid,field,words,drop):
    """A deadline is moved from a rule of its own into another rule's background, where no reader sees it."""
    def f(rules,reg):
        for x in drop: rules.pop(x,None)
        rules[rid][field]=words
    return f
def add_note(rid,words):
    def f(rules,reg): rules[rid]['note']=((rules[rid].get('note') or '')+' '+words).strip()
    return f
def add_exception(rid,e):
    def f(rules,reg): rules[rid].setdefault('exceptions',[]).append(e)
    return f
def left_out(rid,limit,why):
    def f(rules,reg): rules[rid].setdefault('left_out',{})[limit]=why
    return f

def counted_from(rid,now,then):
    """The page and the register both count a limit from the wrong event, and someone marks them as compared."""
    def f(rules,reg):
        code=(ROOT/CHAL).read_text(encoding='utf-8'); shown=now.replace("'",'’'); assert shown in code,(rid,now)
        cr.load(CHAL,code.replace(shown,then.replace("'",'’')))
        for u in rules[rid]['used']: u['says']=[p.replace(now,then) for p in u['says']]
        rules[rid]['compared']=dict(on='2026-12-28',mark=cr.mark(rules[rid],reg))
    return f

TRIB,CHAL='pathways/going-to-a-tribunal/index.html','pathways/challenging-an-foi-decision/index.html'
MISSED='<span class="trb-after__k">Missed the hearing?</span> If you did not attend and had a reasonable excuse, you can ask QCAT'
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
 ("The tribunal guide loses a South Australian limit", page_loses('pathways/going-to-a-tribunal/index.html','sa','ask within 2 working days of the decision'), "does not say"),
 ("The FOI request guide changes a fee and the register does not", page_loses('pathways/making-an-foi-request/index.html','sa','Fee $44.70 from 1 July 2026'), "does not say"),
 # The mistakes GPT's audit found on 28 December 2026: the register knew, the page did not say, and the check passed.
 ("Queensland's 21 days known only to the register", only_a_note('qld-qcat-appeal-28','note','If you need permission and get it, the appeal itself must be filed within 21 days (s 143(4)(a)).',['qld-qcat-appeal-after-leave-21']), "qld-qcat-appeal-28: the register names 21 days"),
 ("The Northern Territory's 60 days known only to the register", only_a_note('nt-ntcat-review-28','review','For an information complaint, appeal to the Supreme Court within 60 days (s 129).',[]), "nt-ntcat-review-28: the register names 60 days"),
 ("Victoria's second deadline known only to the register", only_a_note('vic-vcat-appeal-28','note','A summons must follow within 7 days (r 4.08(1)).',['vic-vcat-appeal-summons-7']), "vic-vcat-appeal-28: the register names 7 days"),
 ("A limit left off a page with an empty reason", left_out('qld-qcat-reasons-14','45 days',''), "the register names 45 days"),
 ("A reason kept for a limit nobody mentions", left_out('qld-qcat-reasons-14','99 days','No longer true.'), "nothing is being left out"),
 ("A reason that points to a rule that is not there", left_out('qld-qcat-reasons-14','45 days','On the page in step 7 (qld-made-up-45).'), "not in the register"),
 ("A remark recorded as a rule that must be followed", setf('all-review-often-28','force','must'), "A remark is never a deadline"),
 ("A rule recorded as a mere remark", setf('sa-guardianship-appeal-14','force','indicative'), "A remark is never a deadline"),
 ("A remark given a law, as if one law set it", setf('all-review-often-28','law','nsw-cat-act-2013'), "a remark cannot carry 'law'"),
 # What GPT's second review of 28 December 2026 slipped past the check, and more of the same kind.
 ("A 19-day limit added to a note", add_note('nt-ntcat-review-28','You must also tell the other side within 19 days.'), "the register names 19 days"),
 ("A limit in hours added to a note", add_note('nt-ntcat-review-28','You must also tell the other side within 48 hours.'), "the register names 48 hours"),
 # 1 January 2027: a period may be in hours ('48 hours' to pay through QCase). It must still be a number with a unit.
 ("A period in hours with no number", setf('qld-qcase-pay-48-hours','period','a few hours'), "must hold a number with its unit"),
 ("A period that is not a period", setf('vic-vcat-fee-30-days','period','soon'), "must hold a number with its unit"),
 ("A period in hours left as words", setf('qld-qcase-pay-48-hours','period','forty-eight hours'), "must hold a number with its unit"),
 ("A limit written in words", add_note('wa-bond-appeal-7','The other side has three days to reply.'), "the register names 3 days"),
 ("A closing time the page does not give", add_note('qld-qcat-reasons-14','The request must arrive by 5:00 pm.'), "the register names 5 pm"),
 ("A second 28 days with a different start, hidden behind the first", add_note('nt-ntcat-review-28','A second paper is due 28 days after permission is given.'), "changed after they were last compared"),
 ("A trigger swapped in the register only (earlier to later)", setf('qld-oic-12-months','starts',"From the agency's answer, or from when its time to answer ran out, whichever came later."), "changed after they were last compared"),
 ("Must changed to can in the register only", setf('act-conciliation-attend','force','can'), "changed after they were last compared"),
 ("The person a rule applies to changed in the register only", setf('tas-rti-internal-objector-10','who','anyone'), "changed after they were last compared"),
 ("An exception known only to the register", add_exception('nt-no-internal-review',dict(what='Decisions made before July 2020 can still be reviewed.')), "each exception needs 'what', and either"),
 ("An exception the page has stopped saying", page_loses('pathways/going-to-a-tribunal/index.html','nt','It can still review a decision about a discrimination complaint'), "the words that carry this exception"),
 ("An exception put back as a bare sentence", add_exception('nt-no-internal-review','Some older complaints are different.'), "each exception needs 'what', and either"),
 ("An exception left on one guide and taken off the other guide that gives the same rule", page_loses('pathways/someone-owes-you-money/index.html','nsw','That limit does not apply to a claim about a new vehicle used substantially for private purposes'), "gives this rule without"),
 ("The page drops the 4 pm", page_loses('pathways/going-to-a-tribunal/index.html','nt','by 4 pm on the day'), "does not say"),
 ("A mark borrowed from another rule", setf('wa-bond-appeal-7','compared',dict(on='2026-12-28',mark='0123456789ab')), "changed after they were last compared"),
 ("The FOI guide loses a Tasmanian limit", page_loses('pathways/challenging-an-foi-decision/index.html','tas','No decision 15 working days after you asked? Go to step 4'), "does not say"),
 # What GPT's third review of 28 December 2026 slipped past the check: the words stayed, and the reader got the opposite, or nothing.
 ("“Do not” put in front of a recorded instruction", html(CHAL,'Give everyone in the review a copy','Do not Give everyone in the review a copy'), "qld-rti-qcat-20: this rule, or the line on the page that it relies on, changed"),
 ("A sentence added after a recorded instruction that takes it back", html(TRIB,'Give copies to VCAT and everyone directly affected straight away.','Give copies to VCAT and everyone directly affected straight away. This is no longer needed.'), "vic-vcat-appeal-copies: this rule, or the line on the page that it relies on, changed"),
 ("A recorded instruction hidden from every reader", html(TRIB,'<li>'+MISSED,'<li hidden>'+MISSED), "qld-qcat-reopen-28: pathways/going-to-a-tribunal/index.html (qld, step 7) does not say"),
 ("A recorded instruction hidden by its style", html(TRIB,'<li>'+MISSED,'<li style="display: none">'+MISSED), "qld-qcat-reopen-28: pathways/going-to-a-tribunal/index.html (qld, step 7) does not say"),
 ("A recorded instruction hidden only from someone using a screen reader", html(TRIB,'<li>'+MISSED,'<li aria-hidden="true">'+MISSED), "qld-qcat-reopen-28: pathways/going-to-a-tribunal/index.html (qld, step 7) does not say"),
 # The four conditions that sat in the register's notes while the page left them out: every step now has to answer.
 ("Nobody says whether one step closes another", answers('tribunal','qld','closes',None), "no full answer to 'closes'"),
 ("An answer that is not on the page and gives no reason", answers('tribunal','nsw','holds',dict(law='No.')), "no full answer to 'holds'"),
 ("An answer with no law behind it and no open question", answers('foi','wa','whose',dict(page='If you made the request')), "no full answer to 'whose'"),
 ("The page stops saying that one option can close another", page_loses(TRIB,'all','Choosing one can close another, or use up its time'), "the words that answer 'closes'"),
 ("The page stops saying that you can stand firm", page_loses('pathways/making-an-foi-request/index.html','qld','You don’t have to narrow it, but you do have to reply'), "the words that answer 'stand_firm'"),
 ("A new time limit that nobody has sorted", setf('tas-tascat-appeal-30','step_type',None), "what kind of step this is"),
 ("An answer changed after the page was last compared with it", answers('tribunal','nt','day_ends',dict(law='At 3 pm.',page='by 4 pm on the day 28 days after the decision')), "changed after they were last compared"),
 # What GPT's review of 29 December 2026 found: the right number of days, counted from the wrong day. The register had the
 # right start for all six, the page did not, and the check passed. Each old wording is put back here, marked as compared.
 ("The OAIC's 60 days counted from the decision", counted_from('cth-foi-ic-60','within 60 days after you are given notice of the decision','within 60 days of the decision'), "cth-foi-ic-60: the wrong start"),
 ("Western Australia's 60 days counted from the decision", counted_from('wa-foi-commissioner-60-30','within 60 days after you are given written notice of the decision','within 60 days of the internal review decision'), "wa-foi-commissioner-60-30: the wrong start"),
 ("The Northern Territory's 90 days counted from the decision", counted_from('nt-foi-complaint-90','within 90 days after you are notified of the internal review outcome','within 90 days of the internal review decision'), "nt-foi-complaint-90: the wrong start"),
 ("VCAT's 60 days counted from the decision", counted_from('vic-foi-vcat-60',"within 60 days from the day you are given written notice of OVIC's decision","within 60 days of OVIC's decision"), "vic-foi-vcat-60: the wrong start"),
 ("SACAT's 30 days counted from the decision", counted_from('sa-foi-external-30',"within 30 days after you are given notice of Ombudsman SA's decision","within 30 days of Ombudsman SA's decision"), "sa-foi-external-30: the wrong start"),
 ("The ART's 28 days counted from the decision", counted_from('cth-foi-art-28',"is 28 days after you are given written notice of the OAIC's decision","is 28 days after the OAIC's decision"), "cth-foi-art-28: the wrong start"),
 ("The other way round: Queensland's 20 days counted from being told", counted_from('qld-rti-qcat-20','within 20 business days after the date of the decision','within 20 business days after you get the decision'), "qld-rti-qcat-20: the wrong start"),
 ("Nobody says what starts a time limit", setf('wa-foi-internal-30','runs_from',None), "say in 'runs_from' what starts this time limit"),
]

# Mistakes the check is known NOT to catch. If it ever starts catching one, move it up into TESTS.
# It compares the register with the page. It cannot compare either with the law, so a rule that was read wrongly,
# or read in an old copy of the Act, passes. REVIEW.md is for those. The two entries here show the edge.
def read_again(change,rid):
    """Someone changes a rule and marks it as compared without looking at the page."""
    def f(rules,reg):
        change(rules,reg); rules[rid]['compared']=dict(on='2026-12-28',mark=cr.mark(rules[rid],reg))
    return f
KNOWN_GAPS=[
 ("A start read wrongly in the Act, on a page that does not say what starts the time", read_again(lambda rules,reg: rules['wa-foi-internal-decide-15'].update(starts='From the day of the decision.',runs_from='decision'),'wa-foi-internal-decide-15')),
 ("A trigger changed, and marked as compared by someone who did not look", read_again(setf('qld-oic-12-months','starts',"From the agency's answer, or from when its time to answer ran out, whichever came later."),'qld-oic-12-months')),
 ("A question answered wrongly, and marked as compared", read_again(lambda rules,reg: rules['nsw-guardianship-appeal-28']['asked'].update(holds=dict(law='No.',page='An appeal or review doesn’t usually put the decision on hold')),'nsw-guardianship-appeal-28')),
 ("A repealed rule that the page and the register both still give", read_again(setf('nsw-ccd-warrant','section','a clause that has been repealed'),'nsw-ccd-warrant')),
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
