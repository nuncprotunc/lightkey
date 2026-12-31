#!/usr/bin/env python3
"""Count a period the way each place's interpretation law says, and compare the answer with a date worked out by hand.

  python3 scripts/test-counting.py

Written on 29 December 2026. The register records what starts each time limit. This file tests the next question: once
the start is known, which day is the last day. The rules come from 'counting' in rules.json, where each entry says which
law was read, in which version, and where. The scenarios are the ones a reader meets: notice on a Friday, notice at a
weekend, a last day on a public holiday, public holidays in a row, a Christmas closedown, notice that comes after the
decision, and a posted notice.

This is a test for the register. It is not a calculator, and no page uses it. The public holidays and closed days in
each scenario are stated in the scenario. They are test inputs, not a holiday calendar.
A place whose law was not read gets no date at all: the test makes sure nothing is worked out for it.
A pass shows the recorded rules give these dates. It does not show that a rule states the law correctly.
"""
import datetime as dt, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
REG=json.loads((ROOT/'rules.json').read_text(encoding='utf-8'))
RULES=REG['rules']; PLACE=REG['counting']['places']; OTHER=REG['counting']['others']
D=dt.date; ONE=dt.timedelta(days=1)

def skipped(day, skips, holidays, closed):
    return (('sat' in skips and day.weekday()==5) or ('sun' in skips and day.weekday()==6)
            or ('holiday' in skips and day in holidays) or ('office_closed' in skips and day in closed))
def last_day(event, n, rule, holidays=(), closed=(), filing=False, mode=None):
    """The last day of n days counted from an event. None when the law was not read.
    A place that counts an act done at an office differently from any other act (the ACT) records its 'modes'. For such a
    place the caller has to name the mode, 'office' or 'ordinary', and give the calendar: nothing is assumed about either."""
    if rule.get('read')=='not_read' or not rule.get('first_day'): return None       # not read, or the guidance leaves day 1 open
    if rule.get('modes'):
        if mode not in rule['modes']: raise ValueError(f"say which kind of act this is: one of {sorted(rule['modes'])}")
        filing = mode=='office'
    base=set(rule.get('skips',[])); holidays,closed=set(holidays),set(closed)
    # Which days move a last day. A filing may look only at whether the office is open (Queensland), or at that as well (Tasmania, federal).
    skips=set(rule['filing_instead']) if filing and rule.get('filing_instead') else base|(set(rule.get('filing_skips',[])) if filing else set())
    if n<=rule.get('short_days',0):       # a short period: excluded days are not counted at all. A closed office is not an excluded day
        end=nth_working_day(event if rule['first_day']=='excluded' else event-ONE, n, lambda d: skipped(d,base,holidays,closed))
    else: end=event+dt.timedelta(days=n if rule['first_day']=='excluded' else n-1)
    while rule['last_day']=='moves' and skipped(end,skips,set(holidays),set(closed)): end+=ONE
    return end
def nth_working_day(event, n, not_counted):
    """The nth day after an event, leaving out every day that not_counted(day) names."""
    day=event; k=0
    while k<n:
        day+=ONE
        if not not_counted(day): k+=1
    return day
def start_day(rid, days):
    """The day a rule counts from, out of the days a scenario gives, by what the register records in runs_from."""
    runs=RULES[rid]['runs_from']; runs=[runs] if isinstance(runs,str) else runs
    return next(days[x] for x in runs if x in days)

results=[]
def same(name, got, want):
    ok=got==want; results.append(ok)
    print(('RIGHT  ' if ok else 'WRONG  ')+name+('' if ok else f"\n         worked out {got}, and by hand it is {want}"))

XMAS={D(2026,12,25),D(2026,12,26),D(2026,12,28)}                 # scenario: Christmas Day on a Friday, Boxing Day on a Saturday, the extra day on the Monday
CLOSEDOWN={D(2026,12,25)+dt.timedelta(days=i) for i in range(15)}   # scenario: the closedown the guide prints, 25 December 2026 to 8 January 2027
NSW_HOLS=XMAS|{D(2027,1,1),D(2027,1,26)}
weekend=lambda d: d.weekday()>=5

# 1. The Act's own examples
cth=PLACE['cth']
same("Federal, the Act's example: a decision on 2 August and 28 days after it. Day 1 is 3 August",
     last_day(D(2027,8,2),28,cth)-dt.timedelta(days=27), D(2027,8,3))
same("Federal, the Act's example: a last day on Saturday 31 March moves to Monday 2 April",
     last_day(D(2012,3,1),30,cth), D(2012,4,2))
# 2. Notice on a Friday, and a last day at the weekend
same("WA, notice given Friday 4 December 2026, 30 days: day 30 is Sunday 3 January, so the last day is Monday 4 January 2027",
     last_day(D(2026,12,4),30,PLACE['wa']), D(2027,1,4))
# 3. Notice at a weekend
same("SA, notice given Saturday 5 December 2026, 30 days: the last day is Monday 4 January 2027 and does not move",
     last_day(D(2026,12,5),30,PLACE['sa']), D(2027,1,4))
# 4. A public holiday on the last day, and public holidays in a row
same("NT, notice given Thursday 26 November 2026, 30 days: day 30 is Boxing Day, a Saturday. With no extra holiday the last day is Monday 28 December",
     last_day(D(2026,11,26),30,PLACE['nt'],holidays={D(2026,12,25),D(2026,12,26)}), D(2026,12,28))
same("NT, the same notice when Monday 28 December is a public holiday too: the last day is Tuesday 29 December",
     last_day(D(2026,11,26),30,PLACE['nt'],holidays=XMAS), D(2026,12,29))
# 5. A weekend does not always move the last day
tas=PLACE['tas']
same("Tasmania, 21 days that end on Saturday 12 December 2026: the last day stays Saturday, because s 29(3) does not list Saturday",
     last_day(D(2026,11,21),21,tas), D(2026,12,12))
same("Tasmania, the same 21 days when the step is filing at an office closed on Saturday: Monday 14 December",
     last_day(D(2026,11,21),21,tas,closed={D(2026,12,12)},filing=True), D(2026,12,14))
same("Tasmania, 21 days that end on Sunday 13 December 2026: Monday 14 December",
     last_day(D(2026,11,22),21,tas), D(2026,12,14))
# 5a. Tasmania: in a time of 6 days or less, a Sunday or holiday is not counted at all (s 29(6)). These test the interpretation Act
# alone. They do not work out the 2-day appeal in TASCAT Act s 137(3): whether the court's rules or s 29(6) govern it is not settled.
same("Tasmania, under the interpretation Act alone, 5 days from Thursday 10 December 2026: Sunday is not counted, so the last day is Wednesday 16 December, not Tuesday",
     last_day(D(2026,12,10),5,tas), D(2026,12,16))
same("Tasmania, under the interpretation Act alone, 2 days from Saturday 12 December 2026: Sunday is not counted, so the last day is Tuesday 15 December, not Monday",
     last_day(D(2026,12,12),2,tas), D(2026,12,15))
same("Tasmania, under the interpretation Act alone, 2 days from Friday 11 December 2026: Saturday is counted and Sunday is not, so the last day is Monday 14 December",
     last_day(D(2026,12,11),2,tas), D(2026,12,14))
same("Tasmania, 7 days is not a short period: from Thursday 10 December 2026 the last day is Thursday 17 December",
     last_day(D(2026,12,10),7,tas), D(2026,12,17))
same("Tasmania, 3 days from Thursday 10 December 2026, filing at an office closed on Saturday and Sunday: Saturday is still counted, so Monday 14 December",
     last_day(D(2026,12,10),3,tas,closed={D(2026,12,12),D(2026,12,13)},filing=True), D(2026,12,14))
# 5a2. Queensland: a filing looks at whether the office is closed, and any other act at whether the day is a business day (s 38(5))
qld=PLACE['qld']
same("Queensland, 2 days from Tuesday 1 December 2026 with the office closed on Thursday: a filing moves to Friday 4 December",
     last_day(D(2026,12,1),2,qld,closed={D(2026,12,3)},filing=True), D(2026,12,4))
same("Queensland, the same 2 days for an act that is not a filing: Thursday is a business day, so it stays Thursday 3 December",
     last_day(D(2026,12,1),2,qld,closed={D(2026,12,3)}), D(2026,12,3))
# 5b. Victoria, from OVIC's extract of s 44
vic=PLACE['vic']
same("Victoria, notice given Friday 4 December 2026, 28 days: day 28 is New Year's Day, a public holiday on a Friday, so the last day is Monday 4 January 2027",
     last_day(D(2026,12,4),28,vic,holidays={D(2027,1,1)}), D(2027,1,4))
same("Victoria, notice given Monday 7 December 2026, 28 days: the last day is Monday 4 January 2027 and does not move",
     last_day(D(2026,12,7),28,vic,holidays={D(2027,1,1)}), D(2027,1,4))
# 5c. The ACT, from the drafting office's guide and a reviewer's reading of an earlier republication, not from the current Act
act=PLACE['act']
same("ACT, by the guide, an ordinary act: notice given Friday 4 December 2026, 28 days: day 28 is New Year's Day, so the last day is Monday 4 January 2027",
     last_day(D(2026,12,4),28,act,holidays={D(2027,1,1)},mode='ordinary'), D(2027,1,4))
# 5d. The ACT counts an act done at a public entity's office by whether that office is open, and any other act by weekends and public
# holidays (s 151A, on the outside reviewer's reading of republication 127, which Claude has not read). The mode and the calendar are
# always given. These offices and their closed days are made up for the test.
def refuses(call):
    try: call(); return False
    except ValueError: return True
same("ACT: no last day is worked out unless the kind of act is named", refuses(lambda: last_day(D(2026,12,1),3,act)), True)
same("ACT, an act at an office closed from Friday 4 to Sunday 6 December 2026: 3 days after Tuesday 1 December ends on Monday 7 December",
     last_day(D(2026,12,1),3,act,closed={D(2026,12,4),D(2026,12,5),D(2026,12,6)},mode='office'), D(2026,12,7))
same("ACT, the same 3 days for an ordinary act somewhere else: Friday 4 December is a working day, so it stays Friday",
     last_day(D(2026,12,1),3,act,closed={D(2026,12,4),D(2026,12,5),D(2026,12,6)},mode='ordinary'), D(2026,12,4))
same("ACT, an act at an office that is open on Saturday: 4 days after Tuesday 1 December ends on Saturday 5 December",
     last_day(D(2026,12,1),4,act,closed={D(2026,12,6)},mode='office'), D(2026,12,5))
same("ACT, the same 4 days for an ordinary act: Saturday is not a working day, so the last day is Monday 7 December",
     last_day(D(2026,12,1),4,act,mode='ordinary'), D(2026,12,7))
# 6. A rule of court that displaces the interpretation Act
ucpr=OTHER['nsw-ucpr-2005']
if ucpr.get('read')!='not_read' and '5 days or less' in ucpr.get('words',''):
    same("NSW Local Court, 3 days from Thursday 17 December 2026 with the registry closed at the weekend: Tuesday 22 December (r 1.11(3))",
         nth_working_day(D(2026,12,17),3,weekend), D(2026,12,22))
# 7. Working days and a Christmas closedown
gipa=OTHER['nsw-gipa-2009']
if 'Christmas closedown' in gipa.get('words',''):
    no_work=lambda d: weekend(d) or d in NSW_HOLS or d in CLOSEDOWN
    same("NSW, notice given Friday 11 December 2026, 20 working days with the closedown left out: Monday 25 January 2027",
         nth_working_day(D(2026,12,11),20,no_work), D(2027,1,25))
    same("NSW, the same 20 working days if the closedown were wrongly counted: Wednesday 13 January 2027, 12 days too early",
         nth_working_day(D(2026,12,11),20,lambda d: weekend(d) or d in NSW_HOLS), D(2027,1,13))
    # 8. A posted notice
    same("The register still records that a posted NSW notice is given when it is posted (s 126(2))",
         's 126(2)' in RULES['nsw-gipa-internal-review-20']['starts'], True)
    same("NSW, a notice posted Monday 7 December 2026 and received Thursday 10 December, 20 working days: counted from posting, Tuesday 19 January 2027",
         nth_working_day(D(2026,12,7),20,no_work), D(2027,1,19))
    same("NSW, the same notice counted from the day it arrived: Friday 22 January 2027, 3 days too late",
         nth_working_day(D(2026,12,10),20,no_work), D(2027,1,22))
# 9. Notice that comes after the decision
days={'dated':D(2026,12,1),'decision':D(2026,12,1),'given':D(2026,12,4),'received':D(2026,12,4),'notice':D(2026,12,4)}
same("A decision dated Tuesday 1 December 2026 and given on Friday 4 December: the federal internal review time counts from Friday",
     start_day('cth-foi-internal-30',days), D(2026,12,4))
same("The same decision in Queensland: the external review time counts from the date on the decision, Tuesday",
     start_day('qld-rti-external-20',days), D(2026,12,1))
same("Federal, 30 days from the day notice was given: Monday 4 January 2027. Counted from the decision it would be 31 December, 4 days too early",
     (last_day(start_day('cth-foi-internal-30',days),30,cth), last_day(D(2026,12,1),30,cth)), (D(2027,1,4),D(2026,12,31)))
# 9b. Federal internal review where the decision gave access late or in the wrong form (FOI Act 1982 (Cth) s 54B(1)(b)).
# The deadline is the later of two dates. The 15 days are never added to the 30.
QUALIFY={'53A(b)','53A(c)','53A(f)'}
def internal_review_last_day(notified, kind=None, access=None, extended_to=None):
    """kind is the paragraph of s 53A the decision falls under, or None. access is the day access was given or purported
    to be given. extended_to is a later day the agency allowed (s 54B(1)(a), (2))."""
    ordinary=last_day(notified,30,cth)
    if extended_to and extended_to>ordinary: ordinary=extended_to
    if kind in QUALIFY and access: return max(ordinary, last_day(access,15,cth))
    return ordinary
N=D(2026,9,1)
same("Federal internal review, notice on Tuesday 1 September 2026, access to only some documents given the same day: Thursday 1 October",
     internal_review_last_day(N,'53A(b)',D(2026,9,1)), D(2026,10,1))
same("Federal internal review, the same notice, access given on 16 September: 15 days later is 1 October, the same day as the 30 days",
     internal_review_last_day(N,'53A(b)',D(2026,9,16)), D(2026,10,1))
same("Federal internal review, the same notice, access given on 22 September: Wednesday 7 October, not 1 October and not 45 days",
     internal_review_last_day(N,'53A(c)',D(2026,9,22)), D(2026,10,7))
same("Federal internal review, a decision outside the three kinds with access on 22 September: the 15 days do not apply, so 1 October",
     internal_review_last_day(N,'53A(a)',D(2026,9,22)), D(2026,10,1))
same("Federal internal review, access on 22 September and the agency allowed until 9 October: 9 October stands over 7 October",
     internal_review_last_day(N,'53A(f)',D(2026,9,22),extended_to=D(2026,10,9)), D(2026,10,9))
same("The page still says the deadline is the later of two dates, and names the three kinds of decision first",
     all(w in ' '.join(next(u for u in RULES['cth-foi-internal-30']['used'] if u.get('step')==3)['says']) for w in ('You may have longer in three cases','the later of two dates','15 days after the day the access was given')), True)
# 9a. A filing that arrives after a cut-off time, as the register records ACAT's rule
cut=OTHER['cut_off']
if '4.30 pm' in cut.get('words',''):
    def lodged(day, hhmm, cutoff=(16,30)):
        if hhmm<=cutoff: return day
        day+=ONE
        while weekend(day): day+=ONE          # the next day the registry is open, with the registry shut at the weekend
        return day
    same("ACAT, by email, online or in person: a document that arrives at 4.15 pm on Friday 11 December 2026 is lodged that day", lodged(D(2026,12,11),(16,15)), D(2026,12,11))
    same("ACAT, by email, online or in person: a document that arrives at 4.45 pm on Friday 11 December 2026 counts as lodged on Monday 14 December", lodged(D(2026,12,11),(16,45)), D(2026,12,14))
# 10. Nothing is worked out where the law was not read
for pl in sorted(k for k,e in PLACE.items() if e.get('read')=='not_read' or not e.get('first_day')):
    same(f"{pl.upper()}: the Act was not read, or the guidance leaves day 1 open, so no last day is worked out", last_day(D(2026,12,4),30,PLACE[pl]), None)

print("\nNot built, and why:")
for k,e in OTHER.items():
    if e.get('read')=='not_read': print(f"  {e['applies']}: {e['open']}")
for k,e in PLACE.items():
    if e.get('open'): print(f"  {k.upper()}: {e['open']}")
done=sum(results)
print(f"\n{done} of {len(results)} dates came out as worked out by hand.")
sys.exit(0 if done==len(results) else 1)
