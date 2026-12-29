#!/usr/bin/env python3
"""Check the pages against rules.json, the one list of legal rules.

  python3 scripts/check-rules.py            fails if a page and a rule disagree
  python3 scripts/check-rules.py --gaps     also lists every blank field, rule by rule
  python3 scripts/check-rules.py --dump PAGE PLACE [TOPIC]   prints the text the check reads

What the check ties together, and what it cannot:
  - every phrase in a rule's 'says' must be on the page, in the text for that place;
  - every number in a rule's 'period' (28 days, $60,000) must sit inside the 'says' phrases of
    every page that uses the rule, so the recorded period cannot drift from the page;
  - every time or money limit on a covered page must sit inside some rule, each mention counted;
  - where a use names a step, its phrases must be in that step for that place, not just on the page;
  - a blank (null) must carry a question in 'open', and on a time limit 'n/a' must carry a reason;
  - a limit that a rule mentions only in its background (starts, moves, review, note and so on) must be
    on the page in that rule's words, or be a rule of its own that the text names, or have its reason in
    'left_out'. So the register cannot know a deadline that the page quietly leaves out. Hours and times
    of day ('48 hours', '4 pm') count as limits here too;
  - every exception a rule records must be on the page in the words it names, or say why it is not;
  - each rule carries a mark ('compared') made from everything it says about the law and the page, and from
    the whole line on the page that its words sit in. Change any of it (a trigger, must to can, a second
    deadline of the same length in a note, "Do not" put in front of an instruction) and the check fails until
    someone has read the rule and the page together:
        python3 scripts/check-rules.py --compared RULE-ID [RULE-ID ...]
  - words that the page hides are not on the page: the hidden attribute, display:none in the tag, or
    aria-hidden, which hides them only from someone using a screen reader.
    print-parity.js opens the page in a browser and does the same for words hidden in any other way;
  - what starts the clock. A rule with 'runs_from' says whether the law counts from being told ('notice'), from the
    decision itself, or from its publication. The page may leave the start out. It may not count a limit from the
    decision when the law counts it from notice, or the other way round. Every appeal, review or complaint on the
    pages in 'runs_from_on' must have it;
  - every step a reader takes (an appeal, a review, a reply) has an answer to each question that reviews keep
    asking ('questions'): does it close another option, does it pause the decision, what comes after filing
    and so on. Each answer is on the page in the words it names, or says why it is not. A question nobody
    has answered yet says so in 'open'. It cannot sit in a note;
  - a remark such as 'often 28 days' is kind 'remark', force 'indicative'. It is not a rule, it carries no
    law, and it is never a deadline.
  It cannot tell whether who, must or can, starts, moves, if_late or review are right. 'runs_from' ties one part
  of 'starts' to the page, not to the law. The mark shows only that they have not changed since someone last
  compared them with the page.
  Whether they are right rests on a person reading the section, and on the 'checked' date. REVIEW.md has
  the questions to ask.
A pass means the pages and the register agree. It is not a legal sign-off.
scripts/test-check-rules.py breaks the register on purpose and expects this check to fail.
"""
import json, re, sys, datetime, hashlib
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOID = {'br','img','input','meta','link','hr','wbr','source','col','area','base','embed','track','param'}
MENTION = re.compile(r"\$\d[\d,]*|\b\d+\s+(?:business |working |calendar )?(?:days?|weeks?|months?|years?)\b")
NEED = ['who','force','period','starts','moves','if_late','review','law','section','basis','checked']
PLACES = {'cth','vic','nsw','qld','wa','sa','tas','act','nt','all'}
STATUS_FIELDS = ['starts','moves','if_late','review','section']
def status(r, f):
    """How firmly one field of a rule is established. Five states:
    verified          read in the law itself (an Act, rules, a registered code, a proclamation or a published decision)
    provision_silent  the provision read gives no answer; whether another law does is recorded in 'other_law'
    guidance_only     rests on a regulator's page or a secondary source
    unresolved        blank, with its question in 'open'
    not_applicable    the field has no meaning for this rule ('n/a: why')"""
    v = r.get(f)
    if v in (None, ''): return 'unresolved'
    if str(v).startswith('n/a'): return 'not_applicable'
    if str(v).startswith('Silent:'): return 'provision_silent'
    return 'verified' if (r.get('field_basis') or {}).get(f, r.get('basis')) == 'act' else 'guidance_only'
KINDS = {'time limit','money limit','fee','gate','no step','remark'}
LINE = {'p','li','div','dt','dd','h1','h2','h3','h4','h5','h6','summary','details','td','th','tr','table','ul','ol','dl','section','article','aside','header','footer','main','nav','figure','figcaption','blockquote','label','legend','fieldset'}   # where one line of a page ends and the next begins
FORCES = {'must','should','can','n/a','indicative'}
BASES = {'act','regulator','secondary'}
BACKGROUND = ['starts','moves','if_late','review','note','exceptions','other_law','open']   # what a reader of the page never sees
KNOWN = re.compile(r"(?<![\d.,$])\d+\s+(?:business |working |calendar )?(?:minutes?|hours?|days?|weeks?|months?|years?)\b"
                   r"|(?<![\d.:])\d{1,2}(?:[:.]\d{2})?\s?(?:am|pm|a\.m\.|p\.m\.)(?![a-z])|\b(?:noon|midnight)\b|\$\d[\d,]*(?:\.\d+)?(?<!,)", re.I)
WORDS = {w:str(i) for i,w in enumerate('zero one two three four five six seven eight nine ten eleven twelve'.split())}
SPELT = re.compile(r'\b('+'|'.join(WORDS)+r')(?=\s+(?:business |working |calendar )?(?:minutes?|hours?|days?|weeks?|months?|years?)\b)', re.I)

def norm(s):
    s = s.replace('\u00a0',' ').replace('\u2019',"'").replace('\u2018',"'")
    return re.sub(r'\s+',' ',s).strip()

def one(x):
    """One spelling for one limit: '1 month' and '1 months', '4 pm' and '4:00 p.m.' are the same."""
    x=norm(x).lower(); x=re.sub(r'\b(minute|hour|day|week|month|year)$',r'\1s',x)
    m=re.fullmatch(r'(\d{1,2})(?:[:.](\d{2}))?\s?([ap])\.?m\.?',x)
    return f"{int(m[1])}{'' if m[2] in (None,'00') else ':'+m[2]} {m[3]}m" if m else x

def limits(v):
    """Every limit named in a value: days, weeks, months, years, hours, times of day and amounts, in figures or words."""
    if isinstance(v,dict): return {x for w in v.values() for x in limits(w)}
    if isinstance(v,list): return {x for w in v for x in limits(w)}
    return {one(m.group(0)) for m in KNOWN.finditer(SPELT.sub(lambda m:WORDS[m[1].lower()],v))} if isinstance(v,str) else set()

RUNS = {'notice','decision','published','either','other'}   # what starts a time limit. 'either': the law gives two starts. 'other': the note in 'starts' says what
BY_DECISION = re.compile(r"\s*(?:of|after|from)(?:\s+[\w']+){0,6}?\s+(?:decision|determination|order|outcome|result|refusal)\b", re.I)
BEING_TOLD = re.compile(r"\b(?:notice|notif\w+|told|given|get|getting|receiv\w+|sent)\b", re.I)
def wrong_start(runs, phrase):
    """The first limit in a phrase that the page counts from the wrong event: 'within 60 days of the decision' when the
    law counts from notice of it. Reads the words after the number, as far as the next comma or full stop."""
    p=norm(phrase)
    for m in MENTION.finditer(p):
        after=re.split(r'[.,;:(]',p[m.end():])[0]; told=bool(BEING_TOLD.search(after))
        if runs=='notice' and BY_DECISION.match(after) and not told: return f"'{m.group(0)}{after}' counts from the decision, and the law counts from notice of it"
        if runs in ('decision','published') and told: return f"'{m.group(0)}{after}' counts from being told, and the law does not"

MARKED = ['place','kind','what','who','force','period','starts','moves','if_late','review','law','section','exceptions','note','other_law','open','left_out']
def around(r):
    """The whole of every line on a page that holds words this rule relies on. The words can stay as they are
    while the line around them turns into its opposite."""
    out=set()
    for u in r.get('used') or []:
        at=page_lines(u['page']).get((u.get('place',r.get('place')),None),[])
        for phrase in (u.get('says') or [])+(u.get('card') or [])+(u.get('part') or []):
            hit=[l for l in at if norm(phrase) in l]
            out|={(u['page'],l) for l in hit or [norm(phrase)]}
    return sorted(out)

def mark(r, reg):
    """A short fingerprint of everything a rule says about the law, its answers, and the lines it relies on."""
    x={f:r.get(f) for f in MARKED}; x['used']=r.get('used'); x['lines']=around(r)
    x['step_type']=r.get('step_type'); x['answers']={q:answer(r,q,reg) for q in asks(r,reg)}
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:12]

def asks(r, reg):
    """The questions this rule must answer."""
    return (reg.get('questions_for') or {}).get(r.get('step_type'),[])

def answer(r, q, reg):
    """The rule's own answer to a question, or the one for its place."""
    return (r.get('asked') or {}).get(q) or ((reg.get('place_answers') or {}).get(r.get('answers_from')) or {}).get(r.get('place'),{}).get(q)

def texts(v):
    if isinstance(v,dict): return [x for w in v.values() for x in texts(w)]
    if isinstance(v,list): return [x for w in v for x in texts(w)]
    return [v] if isinstance(v,str) else []

def kept_back(rid, rules):
    """The limits this rule names only in its background: not its period, not in its own words on a page,
    and not covered by another rule that the same text names."""
    r=rules[rid]; shown=limits(r.get('period')); out=set()
    for u in r.get('used',[]): shown|=limits([u.get(f) or [] for f in ('says','card','part')])
    for t in [t for f in BACKGROUND for t in texts(r.get(f))]:
        named=set()
        for other in rules:
            if other!=rid and re.search(r'(?<![\w-])'+re.escape(other)+r'(?![\w-])',t): named|=limits(rules[other].get('period'))
        out|=limits(t)-shown-named
    return out

class Page(HTMLParser):
    """Collects the text shown for each place, and for each place and topic."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack=[]; self.text={}; self.lines={}; self.skip=0; self.nstep=0; self.line=0
    def handle_starttag(self,tag,attrs):
        if tag in VOID: return
        a=dict(attrs); step=None
        if tag=='li' and {'rv-step','trb-step'} & set((a.get('class') or '').split()):
            self.nstep+=1; step=self.nstep
        gone=tag in('script','style') or 'hidden' in a or a.get('aria-hidden')=='true' or bool(re.search(r'display\s*:\s*none|visibility\s*:\s*hidden',a.get('style') or '',re.I))
        self.stack.append((tag,a.get('data-s'),a.get('data-c'),step,gone))
        self.skip+=gone; self.line+=tag in LINE
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                self.skip-=sum(gone for *_,gone in self.stack[i:]); self.line+=tag in LINE
                del self.stack[i:]; break
    def handle_data(self,data):
        if self.skip or not data.strip(): return
        places=[p for _,s,_,_,_ in self.stack if s for p in s.split()]
        topics=[c for _,_,c,_,_ in self.stack if c]
        steps=[n for *_,n,_ in self.stack if n]
        where=('step',steps[-1]) if steps else ('outside',0)   # inside a numbered step, or outside them (the cards)
        for p in set(places) or {'all'}:
            here=self.lines.setdefault((p,None),[])
            if here and here[-1][0]==self.line: here[-1][1].append(data)
            else: here.append((self.line,[data]))
            for key in {(p,None)} | {(p,t) for t in topics} | {(p,where)}:
                self.text.setdefault(key,[]).append(data)

_cache={}; _lines={}
def load(path, html):
    p=Page(); p.feed(html)
    _cache[path]={k:norm(' '.join(v)) for k,v in p.text.items()}
    _lines[path]={k:[norm(' '.join(t)) for _,t in v] for k,v in p.lines.items()}
def page(path):
    if path not in _cache: load(path,(ROOT/path).read_text(encoding='utf-8'))
    return _cache[path]
def page_lines(path):
    page(path); return _lines[path]

def check(reg, today=None):
    """Returns the findings. 'bad' is the list that fails the check."""
    today = today or datetime.date.today()
    rules, laws = reg['rules'], reg['laws']
    bad=[]; gaps={}; key={}; notact=[]; due=[]; said={}; offpage=[]
    for rid,r in rules.items():
        if r.get('place') not in PLACES: bad.append(f"{rid}: place '{r.get('place')}' is not a place")
        if r.get('kind') not in KINDS: bad.append(f"{rid}: kind '{r.get('kind')}' is not one of {sorted(KINDS)}")
        if r.get('force') not in FORCES: bad.append(f"{rid}: force '{r.get('force')}' is not one of {sorted(FORCES)}")
        if (r.get('kind')=='remark') != (r.get('force')=='indicative'): bad.append(f"{rid}: a remark is kind 'remark' with force 'indicative', and nothing else is. A remark is never a deadline")
        if r.get('kind')=='remark':
            for f in ('who','law','section','starts','moves','if_late','review','basis','open'):
                if r.get(f): bad.append(f"{rid}: a remark cannot carry '{f}'. If it is a rule, record it as one, for its own place")
            if not r.get('note'): bad.append(f"{rid}: a remark needs a note saying what it rests on")
        elif r.get('basis') not in BASES: bad.append(f"{rid}: basis '{r.get('basis')}' is not one of {sorted(BASES)}")
        if r.get('law') and r['law'] not in laws: bad.append(f"{rid}: law '{r['law']}' is not in the laws list")
        try:
            d=datetime.date.fromisoformat(r.get('checked') or '')
            if d>today+datetime.timedelta(days=1): bad.append(f"{rid}: checked date {r['checked']} is in the future")
            elif (today-d).days>reg.get('reread_after_days',183): due.append(f"{rid}: last read {(today-d).days} days ago")
        except ValueError: bad.append(f"{rid}: checked '{r.get('checked')}' is not a date")
        if (r.get('compared') or {}).get('mark')!=mark(r,reg):
            bad.append(f"{rid}: this rule, or the line on the page that it relies on, changed after they were last compared. Read them together, fix the page if it is wrong, then run: python3 scripts/check-rules.py --compared {rid}")
        for e in r.get('exceptions') or []:      # an exception is on the page, or has its reason: never only here
            if not isinstance(e,dict) or not e.get('what') or bool(e.get('page'))==bool(e.get('left_out')):
                bad.append(f"{rid}: each exception needs 'what', and either 'page' (the words on the page) or 'left_out' (why the page does not say it): {str(e)[:90]}"); continue
            if e.get('page'):
                at=e.get('place',r['place'])
                if not any(norm(e['page']) in page(u['page']).get((at,None),'') for u in r.get('used',[])):
                    bad.append(f"{rid}: no page says '{e['page']}', the words that carry this exception: {e['what'][:90]}")
        if r.get('kind')=='time limit' and any(u['page'] in reg.get('asked_on',[]) for u in r.get('used',[])) and r.get('step_type') not in reg['questions_for']:
            bad.append(f"{rid}: say in 'step_type' what kind of step this is ({', '.join(reg['questions_for'])}). It decides which questions it must answer")
        if r.get('kind')=='time limit' and r.get('step_type')=='challenge' and any(u['page'] in reg.get('runs_from_on',[]) for u in r.get('used',[])) and not r.get('runs_from'):
            bad.append(f"{rid}: say in 'runs_from' what starts this time limit ({', '.join(sorted(RUNS))})")
        if r.get('runs_from') and r['runs_from'] not in RUNS: bad.append(f"{rid}: runs_from '{r['runs_from']}' is not one of {sorted(RUNS)}")
        for u in r.get('used',[]):               # the right number of days, counted from the wrong day
            for phrase in u['says']+u.get('card',[])+u.get('part',[]):
                wrong=wrong_start(u.get('runs_from',r.get('runs_from')),phrase)
                if wrong: bad.append(f"{rid}: the wrong start on {u['page']}: {wrong}")
        for q in asks(r,reg):                    # the questions reviews keep asking: each one is answered, or says that it is not
            a=answer(r,q,reg); what=reg['questions'][q]
            if not isinstance(a,dict) or bool(a.get('law'))==bool(a.get('open')) or bool(a.get('page'))==bool(a.get('left_out')):
                bad.append(f"{rid}: no full answer to '{q}' ({what}) It needs 'law' or 'open', and 'page' or 'left_out'"); continue
            if a.get('page') and not any(norm(a['page']) in page(u['page']).get((at,None),'') for u in r.get('used',[]) for at in (r['place'],'all')):
                bad.append(f"{rid}: no page says '{a['page']}', the words that answer '{q}'")
        for q in r.get('asked') or {}:
            if q not in asks(r,reg): bad.append(f"{rid}: answers '{q}', which is not a question for this kind of step")
        left=r.get('left_out') or {}
        back=kept_back(rid,rules); named={one(k):v for k,v in left.items()}
        for x in sorted(back):
            if not named.get(x): bad.append(f"{rid}: the register names {x}, and the page does not say it. Put it on the page, give it its own rule, or say why in 'left_out'")
        for x in named:
            if x not in back: bad.append(f"{rid}: 'left_out' has {x}, but nothing is being left out under that name")
        for why in left.values():       # a reason that points to another rule must point to one that exists
            for m in re.finditer(r'(?<![\w-])(?:'+'|'.join(sorted(PLACES))+r')(?:-[a-z0-9]+){2,}(?![\w-])',str(why)):
                if m.group(0) not in rules: bad.append(f"{rid}: 'left_out' points to {m.group(0)}, which is not in the register")
        period=norm(r.get('period') or '')
        numbers=[norm(m.group(0)) for m in MENTION.finditer(period)]
        if period!='none' and not numbers:
            bad.append(f"{rid}: period '{r.get('period')}' must hold a number with its unit, an amount, or be 'none'")
        if not r.get('used'): offpage.append(rid)
        for u in r.get('used',[]):
            place=u.get('place',r['place'])   # 'all' is text shown for every place
            pg=page(u['page'])
            if 'step' in u:      # the phrases must be in that numbered step; 'card' phrases outside the steps
                text=pg.get((place,('step',u['step'])),''); where=f"{place}, step {u['step']}"
            else:
                text=pg.get((place,u.get('topic')),''); where=place
            for phrase in u['says']:
                said.setdefault((u['page'],place),[]).append(norm(phrase))
                if norm(phrase) not in text:
                    bad.append(f"{rid}: {u['page']} ({where}) does not say: {phrase}")
                elif 'step' in u and u.get('topic') and norm(phrase) not in pg.get((place,u['topic']),''):
                    bad.append(f"{rid}: {u['page']} ({where}) does not say it under '{u['topic']}': {phrase}")
            for phrase in u.get('card',[]):
                said.setdefault((u['page'],place),[]).append(norm(phrase))
                if norm(phrase) not in pg.get((place,('outside',0)),''):
                    bad.append(f"{rid}: {u['page']} ({place}, outside the steps) does not say: {phrase}")
            for phrase in u.get('part',[]):      # a mention without the whole period: it must stay, and it counts as covered
                said.setdefault((u['page'],place),[]).append(norm(phrase))
                if norm(phrase) not in pg.get((place,None),''):
                    bad.append(f"{rid}: {u['page']} ({place}) does not say: {phrase}")
            if not u['says']+u.get('card',[]): continue
            words=' | '.join(norm(p) for p in u['says']+u.get('card',[]))
            for n in numbers:
                if not re.search(r'(?<![\d,$])'+re.escape(n)+r'(?!\d|,\d)', words):
                    bad.append(f"{rid}: the period '{r['period']}' is not in what {u['page']} ({place}) is recorded as saying")
        if r.get('kind')=='remark': continue        # no law, no clock: nothing below applies
        blank=[f for f in NEED if r.get(f) in (None,'')]
        if blank: gaps[rid]=blank
        for f in blank:          # a blank must say what is still to be found out
            if not (r.get('open') or {}).get(f): bad.append(f"{rid}: '{f}' is blank with no question in 'open'")
        for f in (r.get('open') or {}):
            if r.get(f) not in (None,''): bad.append(f"{rid}: 'open' has a question for '{f}', but '{f}' has a value")
        # 'Silent:' means only that the provision read gives no answer. It is not a finding that no law does.
        # So each one carries the question about other laws, or the reason no other law could matter.
        for f in STATUS_FIELDS:
            silent=str(r.get(f) or '').startswith('Silent:')
            has=bool((r.get('other_law') or {}).get(f))
            if silent and not has: bad.append(f"{rid}: '{f}' is Silent with nothing in 'other_law' (the question about other laws, or 'n/a: why')")
            if has and not silent: bad.append(f"{rid}: 'other_law' has an entry for '{f}', but '{f}' is not a Silent value")
        for f,b in (r.get('field_basis') or {}).items():
            if f not in STATUS_FIELDS+['period']: bad.append(f"{rid}: 'field_basis' names '{f}', which is not a field it can describe")
            if b not in BASES: bad.append(f"{rid}: field_basis '{b}' for '{f}' is not one of {sorted(BASES)}")
        if r.get('kind')=='time limit':   # on a time limit, 'does not apply' needs its reason
            for f in ('starts','moves','if_late','review','section'):
                if r.get(f)=='n/a': bad.append(f"{rid}: '{f}' is n/a with no reason (write 'n/a: why')")
        # The blanks that matter most: a time limit with no answer on whether it can move or what happens if it is missed
        if r.get('kind')=='time limit':
            hard=[f for f in ('moves','if_late') if r.get(f) in (None,'')]
            if hard: key[rid]=hard
        if r.get('basis')!='act': notact.append(rid)
        if r.get('changes_on'):
            left=(datetime.date.fromisoformat(r['changes_on'])-today).days
            if left<=30: due.append(f"{rid}: the law changes on {r['changes_on']} ({left} days)")
    # Coverage: every time limit and money limit a covered page shows should sit inside a rule.
    # Counted one by one: a second '28 days' somewhere else on the page needs a rule that holds those words too.
    loose=[]; todo=[]
    for path in reg['covers']:
        for (place,topic),text in sorted(page(path).items(), key=lambda kv:(kv[0][0],str(kv[0][1] or ''))):
            if topic is not None: continue
            held=[m.span() for p in set(said.get((path,place),[])) if p for m in re.finditer(re.escape(p),text)]
            miss=[f"{m.group(0)} ('…{text[max(0,m.start()-40):m.end()+25]}…')" for m in MENTION.finditer(text)
                  if not any(a<=m.start() and m.end()<=b for a,b in held)]
            if miss: loose.append(f"{path} ({place}): {'; '.join(miss)}")
    for path in reg.get('not_yet',[]):
        n=sum(len({m.group(0) for m in MENTION.finditer(t)}) for (p,tp),t in page(path).items() if tp is None)
        todo.append(f"{path}: {n} time and money limits, none in the register yet")
    for l in loose: bad.append(f"no rule holds this limit: {l}")
    return dict(bad=bad,gaps=gaps,key=key,notact=notact,due=due,loose=loose,todo=todo,offpage=offpage)

def main():
    args=sys.argv[1:]
    if args[:1]==['--dump']:
        print(page(args[1]).get((args[2], args[3] if len(args)>3 else None),'(nothing)')); return 0
    path=ROOT/'rules.json'; reg=json.loads(path.read_text(encoding='utf-8'))
    if args[:1]==['--compared']:
        if not args[1:]: print('Name each rule you have read against its page.'); return 1
        for rid in args[1:]:
            if rid not in reg['rules']: print(f'{rid}: not in the register'); return 1
            r=reg['rules'][rid]
            print(f"\n{rid} ({r['place']}): {r.get('what')}\n  THE LAW   who: {r.get('who')} | force: {r.get('force')} | period: {r.get('period')}")
            for x in ('starts','moves','if_late','review'): print(f"            {x}: {r.get(x)}")
            for e in r.get('exceptions') or []: print(f"            exception: {e.get('what') if isinstance(e,dict) else e}")
            for u in r.get('used',[]): print(f"  THE PAGE  {u['page']}: {' | '.join(u.get('says',[])+u.get('card',[])+u.get('part',[]))}")
            for q in asks(r,reg):
                a=answer(r,q,reg) or {}; print(f"  ASKED     {reg['questions'][q]}\n            {a.get('law') or 'NOT ESTABLISHED: '+str(a.get('open'))} | {'on the page: '+a['page'] if a.get('page') else 'left out: '+str(a.get('left_out'))}")
            for p,l in around(r): print(f"  THE LINE  {p}: {l}")
            r['compared']=dict(on=datetime.date.today().isoformat(),mark=mark(r,reg))
        path.write_text(json.dumps(reg,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
        print(f"\nMarked as compared today: {len(args)-1}. If a page does not say what its law says, fix the page before you commit."); return 0
    f=check(reg); rules, laws = reg['rules'], reg['laws']; show='--gaps' in args
    remarks=[k for k,r in rules.items() if r.get('kind')=='remark']
    print(f"{len(rules)-len(remarks)} rules, {len(laws)} laws, {len(remarks)} remark{'' if len(remarks)==1 else 's'} (not rules, never deadlines).")
    print(f"Pages against the register: {'all match' if not f['bad'] else str(len(f['bad']))+' PROBLEMS'}")
    for b in f['bad']: print('  FAIL', b)
    nopen=sum(len(r.get('open') or {}) for r in rules.values())
    print(f"Rules with a blank field: {len(f['gaps'])} of {len(rules)}. Each blank carries its open question ({nopen} questions).")
    count={}
    for fs in f['gaps'].values():
        for x in fs: count[x]=count.get(x,0)+1
    print('  '+', '.join(f"{k}: {v}" for k,v in sorted(count.items(), key=lambda kv:-kv[1])))
    if show:
        for rid,fs in f['gaps'].items(): print(f"  {rid}: {', '.join(fs)}")
    nlimits=sum(1 for r in rules.values() if r.get('kind')=='time limit')
    print(f"Time limits with no answer on 'can it move' or 'what if you are late': {len(f['key'])} of {nlimits}")
    if show:
        for rid,fs in f['key'].items(): print(f"  {rid}: {', '.join(fs)}")
    print(f"Rules resting on a regulator's page or a secondary source: {len(f['notact'])}")
    if show: print('  '+', '.join(f['notact']))
    tally={}
    for r in rules.values():
        if r.get('kind')=='remark': continue
        for x in STATUS_FIELDS: tally[status(r,x)]=tally.get(status(r,x),0)+1
    print('Field status ('+', '.join(STATUS_FIELDS)+'): '+', '.join(f"{k} {tally.get(k,0)}" for k in ('verified','provision_silent','guidance_only','unresolved','not_applicable')))
    if show:
        print('  provision_silent means the provision read gives no answer. The question about other laws:')
        for rid,r in rules.items():
            for x,q in (r.get('other_law') or {}).items(): print(f"    {rid} / {x}: {q}")
    got=[(rid,q,answer(r,q,reg) or {}) for rid,r in rules.items() for q in asks(r,reg)]
    print(f"Questions reviews keep asking: {len({x[0] for x in got})} steps, {len(got)} answers. On the page {sum(1 for *_,a in got if a.get('page'))}, left out with a reason {sum(1 for *_,a in got if a.get('left_out'))}. Not established yet: {sum(1 for *_,a in got if a.get('open'))}")
    if show:
        for rid,q,a in got:
            if a.get('open'): print(f"  {rid} / {q}: {a['open']}")
    nleft=sum(len(r.get('left_out') or {}) for r in rules.values())
    print(f"Limits a rule mentions and its page leaves out, each with its reason: {nleft}")
    if show:
        for rid,r in rules.items():
            for x,why in (r.get('left_out') or {}).items(): print(f"    {rid} / {x}: {why}")
    print(f"Rules recorded but not on any page yet: {len(f['offpage'])}")
    if show and f['offpage']: print('  '+', '.join(f['offpage']))
    print(f"Laws with no version recorded: {sum(1 for l in laws.values() if not l.get('version_read'))} of {len(laws)}")
    for t in f['todo']: print('  TO DO', t)
    for d in f['due']: print('  DUE', d)
    if show:
        print('Open questions:')
        for rid,r in rules.items():
            for k,q in (r.get('open') or {}).items(): print(f"  {rid} / {k}: {q}")
    if not f['bad']: print("The pages and the register agree. This is not a legal sign-off: see the open questions and the rules not yet read in the Act.")
    return 1 if f['bad'] else 0

if __name__=='__main__': sys.exit(main())
