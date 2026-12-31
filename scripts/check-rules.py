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
  - what starts the clock. Every time limit says in 'runs_from' what the law counts from: the decision being made, the date
    on the notice, notice being given, notice being received, the reasons, and so on. The check reads the words after each
    number on the page and fails if they count from a different event. 'Given' and 'received' do not stand in for each
    other. A page that gives only the number must be named in 'start_unstated', so a number alone never passes unnoticed;
  - a limit that replaces another for some people ('instead_of': 30 days for someone objecting, not 60) stands beside every
    statement of the main limit, so a summary cannot drop it;
  - words about more time do not turn a choice into a certainty, or offer time the register says there is none of;
  - a limit inside a rule's words is one that rule records: 'OAIC review: 90 days' cannot hide as a note on the 60-day rule;
  - every page that gives a limit is in 'covers', or in 'not_covered' with its reason. A limit in hours needs a rule too;
  - a law that changed after a rule was read: the law watch's record is read, and the rules that cite that law are listed as
    SUSPENDED and stop counting as verified (see law_changes). If that record cannot be read, the check fails;
  - every step a reader takes (an appeal, a review, a reply) has an answer to each question that reviews keep
    asking ('questions'): does it close another option, does it pause the decision, what comes after filing
    and so on. Each answer is on the page in the words it names, or says why it is not. A question nobody
    has answered yet says so in 'open'. It cannot sit in a note;
  - a remark such as 'often 28 days' is kind 'remark', force 'indicative'. It is not a rule, it carries no
    law, and it is never a deadline.
  It cannot tell whether who, must or can, starts, moves, if_late or review are right. 'runs_from' ties the start
  to the page, not to the law: a start read wrongly in the Act, on a page that agrees with the register, passes. The mark shows only that they have not changed since someone last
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
CHANGED={}      # rule -> the laws that changed after it was read; filled by main() and by check()
def status(r, f, rid=None):
    """How firmly one field of a rule is established. Five states:
    verified          read in the law itself (an Act, rules, a registered code, a proclamation or a published decision)
    provision_silent  the provision read gives no answer; whether another law does is recorded in 'other_law'
    guidance_only     rests on a regulator's page or a secondary source
    unresolved        blank, with its question in 'open'
    not_applicable    the field has no meaning for this rule ('n/a: why')
    law_changed       it was verified or rested on guidance, and a law the rule cites has changed since it was read.
                      Nothing is verified again until someone reads the new version (see law_changes)"""
    v = r.get(f)
    if v in (None, ''): return 'unresolved'
    if str(v).startswith('n/a'): return 'not_applicable'
    if str(v).startswith('Silent:'): return 'provision_silent'
    if rid in CHANGED: return 'law_changed'
    return 'verified' if (r.get('field_basis') or {}).get(f, r.get('basis')) == 'act' else 'guidance_only'
KINDS = {'time limit','money limit','fee','gate','no step','remark'}
SOON = re.compile(r"\bwithin \d+ (?:hours?|minutes?)\b", re.I)     # a limit in hours: also needs a rule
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

# What starts a time limit, in the law's own terms. A rule can name more than one.
RUNS = {'decision':'the day the decision or order is made', 'dated':'the date written on the notice', 'given':'when notice is given, or the person is told',
        'received':'when the person receives it', 'notice':'being told or informed, where the law says neither given nor received', 'reasons':'when the reasons are given or received',
        'published':'when it is published', 'request':'when an application, request, complaint or filing is made or received', 'aware':'when the person finds out',
        'event':'something else, which the rule names in starts'}
# What a line on a page can say starts it. The first that fits wins, so the more exact events come first.
SAYS_START = [
 ('dated',    r"\bdate on\b|\bdated\b|\bdate of (?:[\w']+ ){0,3}(?:notice|letter)\b"),
 ('published',r"\bpublish\w*"),
 ('reasons',  r"\breasons\b|\bthat statement\b"),
 ('aware',    r"\bfind(?:ing)? out\b|\bfound out\b|\baware\b"),
 ('given',    r"\bserved?\b|\bserving\b"),
 ('request',  r"\b(?:applications?|requests?|complaints?|claims?)\b[^,.]*\b(?:made|received|valid|accepted|lodged|filed|gets?|arrives?)\b|\b(?:gets?|getting|receiv\w+)\b[^,.]*\b(?:application|request|complaint|claim)\b"
              r"|\b(?:appl(?:y|ied)|filing|filed|lodg\w+|asked)\b|\b(?:is|being) accepted\b|\b(?:day|date) of (?:the|your) (?:request|application|complaint)\b"),
 ('received', r"\b(?:receiv\w+|receipt|gets?|getting|got|have both)\b"),
 ('given',    r"\b(?:given|gives?|giving|told|tells?|notif\w+|sent|sends?)\b"),
 ('notice',   r"\bnotice\b"),
 ('decision', r"\b(?:decision|decides?|decided|determination|orders?|outcome|result|refusal|judgment)\b"),
]
# Which words a page may use for each start. 'given' and 'received' are different days when a letter is posted, so neither
# stands in for the other. A notice named without a verb ('from that notice') fits both. Reasons can be given or received.
FITS = {'given':{'given','notice'}, 'received':{'received','notice'}, 'notice':{'given','received','notice'}, 'reasons':{'reasons','given','received'}}
AFTER = re.compile(r"\s*(?:of\b|(?:(?:to|for)\s+(?:[\w']+\s+){1,6}?)?(?:after|from|since|once|when)\b|(?:have|has) passed since\b|(?:usually |then )?starts? (?:when|from|on|after)\b)(.*)", re.I)
BEFORE = re.compile(r"\b(?:once|after|when)\b\s+([^,]{6,}),[^,]*$", re.I)
BACK = re.compile(r"\s*before\b(.*)", re.I)       # counted back from a day: 'at least 14 days before the hearing'. Read last.
def page_start(phrase, m):
    """What the words round one limit say starts it: one of SAYS_START, 'event' for anything else, or None when they
    do not say. Reads from the number to the end of its clause, and a clause in front such as 'Once you have permission,'."""
    after=re.split(r"[.;:(?!]|, (?:or|and|but|not|if)\b", phrase[m.end():])[0]
    said=AFTER.match(after)
    if not said:
        pre=re.split(r"[.;:(?!]", phrase[:m.start()])[-1]
        said=BEFORE.search(pre) or (BACK.match(after) if re.search(r"(?:at least|not less than|no later than)\s*$", pre, re.I) else None)
        if not said: return None
    for name,rx in SAYS_START:
        if re.search(rx, said.group(1), re.I): return name
    return 'event'
# A step that gives a limit with no start in the limit's own words has to say where the reader gets the start, under one of
# these. Only the first three are something the reader is told. 'Assumed' is the reviewer's reasoning and is counted as not told.
RULES_NOW = {}      # the register being checked, for a rule that points at another rule
QUIET = {'Step':'another step of the same page gives the start for this same deadline on the same route (the check makes sure that step does)',
         'Named':'the line names what sets the time off, in the quoted words (the check finds them in the line)',
         'Elsewhere':'another guide gives the start, and this page only repeats the number (the check makes sure another page does)',
         'Assumed':'the page does not say. The reason records why a reader is unlikely to be late. This is not told to the reader',
         'Added':"time added to another period, not a period counted from a day of its own. The rule names that period in 'adds_to', and it is someone else's time",
         'Theirs':"someone else's time (a decision-maker, an agency, the other side), started by an event the reader does not count from. The rule records who and what starts it",
         'Unresolved':'the start could not be established from an authoritative source'}
def said_class(words):
    for name,rx in SAYS_START:
        if re.search(rx, words, re.I): return name
    return 'event'
def runs(r, u=None):
    v=(u or {}).get('runs_from') or r.get('runs_from') or []
    return [v] if isinstance(v,str) else list(v)
# A phrase that tells the reader to act in a time: 'within 30 days', 'you have 28 days'. In a step where another limit of the same
# rule states its start, each of these needs a start of its own. One trigger in a step cannot stand in for the other route's.
ACTS = re.compile(r"\b(?:within|have|has|had|until|by)\b[^.]{0,25}$", re.I)
LOOSE = {}
GUIDES = {'pathways/challenging-an-foi-decision/index.html':'Challenging an FOI Decision','pathways/making-an-foi-request/index.html':'Making an FOI Request',
          'pathways/making-a-privacy-complaint/index.html':'Making a Privacy Complaint','pathways/after-a-data-breach/index.html':'After a Data Breach',
          'pathways/going-to-a-tribunal/index.html':'Going to a Tribunal','pathways/someone-owes-you-money/index.html':'Someone Owes You Money'}
QUOTED = re.compile(r'["\u201c]([^"\u201d]{4,})["\u201d]')
def start_units(r):
    """Each place a rule gives its limit to a reader: one unit for each page and step. Returns which units state the start in
    the limit's own words, each unit's limit phrases, and every start that was read."""
    own={}; lims={}; found=[]
    for u in r.get('used',[]):
        key=(u['page'],u.get('step'))
        for phrase in u.get('says',[])+u.get('card',[])+u.get('part',[]):
            p=norm(phrase); has=False; acts=False
            for m in MENTION.finditer(p):
                if m.group(0).startswith('$'): continue
                own.setdefault(key,False); lims.setdefault(key,[]).append((p,u.get('place',r.get('place'))))
                acts=acts or bool(ACTS.search(p[:m.start()]))
                c=page_start(p,m)
                if c: own[key]=True; has=True; found.append((u,p,m,c))
            if acts and not has: LOOSE.setdefault(id(r),[]).append((key,p,u.get('place',r.get('place'))))
    return own,lims,found
def unit_key(pg, step): return f"{pg}#{0 if step is None else step}"
def start_states(rid, r):
    """How each unit gets its start: own (the limit's own words), beside (start_said, found on the page), step, named,
    elsewhere, assumed, unresolved, or missing. Also returns what is wrong."""
    LOOSE.pop(id(r),None); out=[]; own,lims,found=start_units(r); state={}; loose=LOOSE.pop(id(r),[])
    none=str(r.get('starts') or 'n/a').startswith('n/a'); want=runs(r)
    said=r.get('start_said') or {}; quiet=r.get('start_unstated') or {}
    pages={u['page'] for u in r.get('used',[])}
    def pick(d, key):
        k=unit_key(*key); return (k,d[k]) if k in d else ((key[0],d[key[0]]) if key[0] in d else (None,None))
    def in_line(words, key):
        w=norm(words); pl=page_lines(key[0])
        return any(w in l for l in pl.get(('all',None),[])) or any(w in l and p in l for p,place in lims[key] for l in pl.get((place,None),[]))
    for key,ok in own.items():
        if ok: state[key]='own'; continue
        k,words=pick(said,key)
        if words is None: continue
        if not in_line(words,key): out.append(f"{rid}: 'start_said' for {k} gives words that are not in a line with this limit, nor in the page's shared text: {words}"); state[key]='missing'; continue
        c=said_class(norm(words))
        if none: out.append(f"{rid}: 'start_said' gives a start on {k}, and the register records no start")
        elif c!='event' and want and not any(c in FITS.get(x,{x}) for x in want):
            out.append(f"{rid}: the wrong start on {k}: '{words}' counts from {c} ({RUNS.get(c,c)}), and the law counts from {' or '.join(want)}")
        state[key]='beside'
    told={k for k,v in state.items() if v in ('own','beside')}
    for key in own:
        if key in state or none: continue
        k,why=pick(quiet,key); where=f"{key[0]} (step {key[1]})" if key[1] is not None else f"{key[0]} (outside the steps)"
        if why is None: out.append(f"{rid}: {where} gives this limit as a number with no start. Put the start on the page, or record in 'start_unstated' where the reader gets it, and why"); state[key]='missing'; continue
        label=str(why).split(':')[0].strip(); kind=label.split(' ')[0]
        if kind not in QUIET or len(str(why))<len(label)+12: out.append(f"{rid}: 'start_unstated' for {k} must begin with one of {sorted(QUIET)}, a colon and the reason"); state[key]='missing'; continue
        if '#' not in k and kind!='Elsewhere' and any(t[0]==key[0] for t in told):
            out.append(f"{rid}: {where} gives no start, and another step of the page does. One reason for the whole page cannot cover it: record for this step ('{unit_key(*key)}') whether that other step is the same deadline on the same route"); state[key]='missing'; continue
        if kind=='Step':
            n=label.split(' ')[1] if ' ' in label else ''; target=(key[0], None if n=='0' else int(n) if n.isdigit() else -1)
            if target not in told: out.append(f"{rid}: 'start_unstated' for {k} points to step {n or '?'}, which does not give the start for this rule"); state[key]='missing'; continue
            q=QUOTED.search(str(why))
            if not q or not in_line(q.group(1),target): out.append(f"{rid}: 'start_unstated' for {k} points to step {n}. Quote the words in that step that give the start: they must be there, so a step on a different route cannot stand in"); state[key]='missing'; continue
            state[key]='step'
        elif kind=='Named':
            q=QUOTED.search(str(why))
            if not q or not in_line(q.group(1),key):
                out.append(f"{rid}: 'start_unstated' for {k} says the line names what sets the time off. Quote those words, and they must be in the line"); state[key]='missing'; continue
            if not re.match(r"(?:If|When|Once|After|For|By)\b", q.group(1), re.I):
                out.append(f"{rid}: 'start_unstated' for {k} quotes '{q.group(1)}', which does not name an event. The quoted words must begin with If, When, Once, After, For or By"); state[key]='missing'; continue
            state[key]='named'
        elif kind=='Elsewhere':
            named=[pg for pg,title in GUIDES.items() if title in str(why)]
            if not any(pg!=key[0] and any(t[0]==pg for t in told) for pg in named): out.append(f"{rid}: 'start_unstated' for {k} must name the guide that gives the start, and the guide it names does not give it for this rule (or no other page of this rule does)"); state[key]='missing'; continue
            state[key]='elsewhere'
        elif kind in ('Added','Theirs'):       # not the reader's own deadline: the record has to show whose it is, so a reader's deadline cannot be filed here
            if re.match(r"you\b", str(r.get('who') or ''), re.I):
                out.append(f"{rid}: 'start_unstated' for {k} says this is not the reader's own time, but 'who' is the reader. A time the reader must keep needs its start on the page"); state[key]='missing'; continue
            if kind=='Added' and r.get('adds_to') not in RULES_NOW:
                out.append(f"{rid}: 'start_unstated' for {k} says this time is added to another period. Name that period's rule in 'adds_to'"); state[key]='missing'; continue
            if kind=='Theirs' and not want:
                out.append(f"{rid}: 'start_unstated' for {k} says this is someone else's time. Record in 'runs_from' what starts it"); state[key]='missing'; continue
            state[key]=kind.lower()
        else: state[key]=kind.lower()
    mixed=set()
    for key,p,place in loose:
        if not own.get(key): continue
        mixed.add(key); k,words=pick(said,key); pl=page_lines(key[0]); w=norm(words) if words else None
        if not w or not (any(w in l for l in pl.get(('all',None),[])) or any(w in l and p in l for l in pl.get((place,None),[]))):
            out.append(f"{rid}: {key[0]} (step {key[1]}) gives '{p[:70]}' with no start, while another limit in the same step has one. Each time to act needs its own start: put it in the sentence, or record in 'start_said' the words beside it")
    must=r.get('start_must') or {}
    for k,pats in must.items():
        pg,_,step=k.partition('#')
        text=' | '.join(norm(x) for u in r.get('used',[]) if u['page']==pg and (not step or unit_key(pg,u.get('step'))==k) for x in u.get('says',[])+u.get('card',[])+u.get('part',[]))
        for pat in pats:
            if not re.search(pat,text,re.I): out.append(f"{rid}: {k} must say words that match '{pat}' ('start_must'), and the words recorded for it do not. Check the start against the law before changing either")
    for u,p,m,c in found:
        k=unit_key(u['page'],u.get('step'))
        if c=='event' and k not in must and u['page'] not in must: out.append(f"{rid}: {k} counts from something the check cannot read ('{p[m.end():m.end()+50].strip()}'). Record in 'start_must' the words that must be there")
    for name,d in (('start_said',said),('start_unstated',quiet)):
        for k in d:
            pg,_,step=k.partition('#')
            if pg not in pages: out.append(f"{rid}: '{name}' names {pg}, which does not use this rule"); continue
            keys=[x for x in own if x[0]==pg and (not step or unit_key(*x)==k)]
            if step and not keys: out.append(f"{rid}: '{name}' names {k}, and the rule gives no limit there")
            elif keys and all(own[x] for x in keys) and not (name=='start_said' and any(x in mixed for x in keys)): out.append(f"{rid}: '{name}' says {k} gives no start in the limit's own words, but it does")
    return state,out,found
def start_findings(rid, r):
    """A limit counted from the wrong event, a start that the register has not got, and a step that gives a number with no
    start when nothing records where the reader gets it."""
    out=[]
    if r.get('kind')!='time limit' or not r.get('used'): return out
    none=str(r.get('starts') or 'n/a').startswith('n/a')
    for x in runs(r):
        if x not in RUNS: out.append(f"{rid}: runs_from '{x}' is not one of {sorted(RUNS)}")
    if none and r.get('runs_from'): out.append(f"{rid}: 'starts' says there is no start, and runs_from gives one")
    if not none and not r.get('runs_from'): out.append(f"{rid}: say in 'runs_from' what starts this time limit ({', '.join(sorted(RUNS))})")
    state,problems,found=start_states(rid,r)
    for u,p,m,c in found:
        want=runs(r,u)
        if none: out.append(f"{rid}: {u['page']} counts '{m.group(0)}' from something ({c}), and the register records no start")
        elif want and not any(c in FITS.get(w,{w}) for w in want):
            out.append(f"{rid}: the wrong start on {u['page']}: '{p[max(0,m.start()-25):m.end()+60].strip()}' counts from {c} ({RUNS.get(c,c)}), and the law counts from {' or '.join(want)}")
    return out+problems

MARKED = ['place','kind','what','who','force','period','starts','moves','if_late','review','law','section','exceptions','note','other_law','open','left_out']
MARKED_IF_SET = ['runs_from','start_unstated','start_said','start_must','instead_of','backed_by']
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
    x.update({f:r[f] for f in MARKED_IF_SET if r.get(f) is not None})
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

def whole(m, text):
    """A limit as it stands on the page, with the cents of an amount: $96.30, not $96."""
    return re.match(r"\$\d[\d,]*(?:\.\d+)?", text[m.start():]).group(0).rstrip(',') if m.group(0).startswith('$') else m.group(0)
def known(r):
    """Every limit a rule records: its period, and those in its background."""
    return frozenset(limits([r.get('period')]+[r.get(f) for f in BACKGROUND]+list(r.get('left_out') or {})))

# ---- More time ---------------------------------------------------------------------------------------------
# Until 31 December 2026 this looked for a few set phrases ("can allow more time"). "Can grant an extension",
# "you can apply out of time" and "ask for an extension" all passed, and so did a sentence added to a page
# that the register did not record. Now any sentence that touches the subject is read, and the check fails
# unless the register backs it: fail closed, not fail open.
MORE_TIME = re.compile(r"""(?ix)
   \b(?:more|extra|additional|further)\s+(?:\d+\s+)?(?:time|days?|weeks?|months?|period)\b
 | \bextend\w*\b | \bextensions?\b
 | \blate\b | (?<!no\s)\blonger\b | \blater\s+(?:date|day|deadline)\b
 | \bout\s+of\s+time\b
 | \b(?:after|past|beyond|outside)\s+(?:the\s+|that\s+|your\s+)?(?:deadline|time\s+limit|cut-?off|due\s+date)\b
 | \b(?:past|beyond|outside)\s+(?:the\s+|that\s+|your\s+)?\d+\s+(?:business\s+|working\s+)?(?:days?|weeks?|months?|years?)\b
 | \bmiss(?:ed|es|ing)?\s+(?:it|(?:the|that|your|a)\s+(?:deadline|time\s+limit|cut-?off|date|\d+\s+\w+))\b
 | \bstill\s+(?:\w+\s+){0,3}?(?:apply|appeal|ask|lodge|file|complain|claim|object|accept\w*|hear|take|be\s+able)\b
 | \bwaiv\w+\b[^.;]{0,40}\b(?:time|deadline|period)\b | \b(?:time\s+limit|deadline)\b[^.;]{0,30}\bwaiv\w+
 | \bflexib\w+\b | \bnot\s+fatal\b | \bgrace\b | \bleeway\b
""")
# How the register's answer on more time must begin for a page to be allowed to offer any. Anything else, and
# silence, is no recorded power.
POWER = re.compile(r"(?:Yes|Automatic|Only|Discretion|Rarely|On limited grounds|In effect|In guardianship cases|After 6 years|A pause)\b")
UNSURE = re.compile(r"(?:Probably|Not settled)\b")        # the register is not sure: the page may only hedge
HEDGED = re.compile(r"\bask\s+(?:\w+\s+){0,4}?(?:if|whether)\b|\bmay\s+be\s+able\b|\bmight\b|\bcheck\s+(?:if|whether)\b", re.I)
ASKS = re.compile(r"\b(?:ask|apply|request)\b[^.?]*\b(?:more\s+time|extra\s+time|extensions?|longer|anyway|late)\b", re.I)
# Certainty. Until 31 December 2026 a sure-sounding verb had to be followed by words such as 'more time' or
# 'extension'. 'NCAT will extend time limits', 'NCAT must extend time limits' and 'The ART will extend the deadline'
# carry the idea in the verb and name only the limit, so all three passed under a power the register records as
# a discretion. Now 'extend' and 'waive' need no such words after them, the sure words are wider (shall, is
# required to, is bound to, always), a plain statement of practice counts ('NCAT extends time limits'), and so
# does a right ('you are entitled to an extension'). What the reader must do is left alone: 'you must give a
# reason for being late' promises nothing.
_OWN = r"(?:extend\w*|waiv\w+)"                                    # these verbs are about more time by themselves
_ANY = r"(?:allow|give|grant|accept|agree|let|hear|take|approve|permit)\w*"
_OBJ = r"(?:more\s+time|extra\s+time|more\s+days|extra\s+days|\blate\b|\blonger\b|extensions?|out\s+of\s+time|further\s+(?:time|period)|a\s+later\s+(?:date|day)|anyway|after\s+the\s+(?:deadline|time\s+limit))"
_MODAL = r"(?:will|shall|must|always|automatically|(?:has|have|had)\s+to|(?:is|are)\s+(?:required|bound|obliged|sure|certain|going)\s+to|needs?\s+to|never\s+refuses?\s+to)"
_FILL = r"(?:(?:also|then|still|now|just|simply|usually|normally|generally|always|automatically|be|have|been)\s+){0,3}"
SURE = re.compile(rf"""(?ix)
   (?P<told>\b{_MODAL}\s+{_FILL}{_OWN}\b)                                  # will extend, must be extended, shall waive
 | (?P<told2>\b{_MODAL}\s+{_FILL}{_ANY}\b[^.;?]{{0,60}}?{_OBJ})            # will give you more time, must accept a late appeal
 | (?P<flat>\b(?:extends|waives)\b)                                        # NCAT extends time limits
 | (?P<flat2>\b(?:gives|allows|accepts|grants|lets|hears|takes|approves|permits)\b[^.;?]{{0,40}}?{_OBJ})
 | \b(?:is|are|gets?)\s+(?:always\s+|automatically\s+)(?:extended|allowed|accepted|granted|waived)\b
 | \byou\s+(?:get|have|will\s+get|will\s+have|are\s+entitled\s+to|have\s+a\s+right\s+to|are\s+guaranteed)\s+(?:more|extra|an?\s+extension|a\s+longer)\b
 | \b(?:extensions?|more\s+time|extra\s+time)\s+(?:is|are)\s+(?:automatic|guaranteed|certain|a\s+right|always\s+(?:given|allowed|granted))\b
 | \bautomatic(?:ally)?\b[^.;?]*?(?:extensions?|extend\w*|more\s+time|extra\s+time|\blonger\b)
 | \b(?:entitled|a\s+right)\s+to\s+(?:more\s+time|extra\s+time|an?\s+extension|a\s+later|apply\s+late|appeal\s+late)\b
""")
_READER = re.compile(r"\b(?:you|i|we|they)(?:\s+\w+)?\s*$", re.I)                    # 'you must ...', 'you will also ...'
_IF = re.compile(r"\b(?:if|when|whether|unless|until|once|where|while|that|which|who)\b[^,;:]*$", re.I)   # 'if VCAT extends the time, ...'
def sure(sentence):
    """Does this sentence make more time sound certain? The promise must be the decision-maker's: a duty of the
    reader's ('you must ask for an extension') and a condition ('if the tribunal extends the time') are not one."""
    for m in SURE.finditer(sentence):
        before=sentence[:m.start()]
        if (m.group('told') or m.group('told2')) and _READER.search(before): continue
        if (m.group('flat') or m.group('flat2')) and (_IF.search(before) or _READER.search(before)): continue
        return True
    return False
NOT_ABLE = re.compile(r"""(?ix)\b(?:cannot|can['\u2019]t|can\s+not|may\s+not|might\s+not|could\s+not|couldn['\u2019]t|will\s+not|won['\u2019]t
   |does\s+not\s+have\s+to|do\s+not\s+have\s+to|is\s+not\s+able\s+to|are\s+not\s+able\s+to|(?:has|have|gives?)\s+no\s+power|no\s+power)\b""")
ADVERSE = re.compile(r"""(?ix)\b(?:can|may|might|could|will)\s+(?:\w+\s+){0,2}?(?:lose|end|refuse|reject|decline|dismiss|say\s+no
   |be\s+(?:refused|rejected|dismissed|lost|struck\s+out|too\s+late))\b""")
ABLE = re.compile(r"\b(?:can|may|might|could|will|able to|power to|allowed to|entitled to|free to)\b", re.I)
DENY = re.compile(r"""(?ix)\b(?:no\s+(?:more|extra|further|extension|way)\b|never\b|final\b|firm\b|strict\w*\b|too\s+late\b
   |not\s+(?:be\s+)?(?:extended|allowed|accepted|given|moved)\b|does\s+not\s+(?:stop|extend|move|change|say)\b)""")
UNSAID = re.compile(r"\b(?:does|do|did)\s+not\s+say\b.*", re.I)      # 'the Act does not say that a late one can be accepted' offers nothing
def sentences(text):
    return [x.strip() for x in re.split(r"(?<=[.?!])\s+(?=[A-Z\u201c\"(])", text) if x.strip()]
def denies(sentence):
    """Does this sentence say there is no more time, or warn what lateness costs, and offer nothing?
    'May accept a late one, but does not have to' offers. 'May not be accepted' and 'you can lose the right' do not."""
    rest=ADVERSE.sub(' ',NOT_ABLE.sub(' ',UNSAID.sub(' ',sentence)))
    return bool(DENY.search(sentence) or NOT_ABLE.search(sentence) or ADVERSE.search(sentence)) and not ABLE.search(rest) and not ASKS.search(rest)
def only_asks(sentence):
    """A question that offers nothing: 'Late?', 'Missed a time limit?', 'Need longer?'. 'Why not ask for more time?' offers."""
    return sentence.rstrip().endswith('?') and not ABLE.search(sentence) and not ASKS.search(sentence)
def more_time_findings(rid, r):
    """More time made to sound certain, or spoken of where the register records no power to give it."""
    out=[]; moves=str(r.get('moves') or '')
    if r.get('kind')=='remark' and 'backed_by' in r:
        # A remark has no law of its own. Its words about more time rest on the rules it names: every one of them must record a power.
        back=r['backed_by'] if isinstance(r['backed_by'],list) else []
        lost=[b for b in back if b not in RULES_NOW]; weak=[b for b in back if b in RULES_NOW and not POWER.match(str(RULES_NOW[b].get('moves') or ''))]
        if not back or lost: out.append(f"{rid}: 'backed_by' must list the rules that carry the power these words rest on" + (f", and these are not rules: {', '.join(lost)}" if lost else ''))
        moves='Yes: as recorded by '+', '.join(back) if back and not lost and not weak else (f"No power is recorded by {', '.join(weak)}, which this remark rests on" if weak else '')
    for u in r.get('used') or []:
        if 'not_time' in u:          # these words use 'still' or 'longer' about something that is not a time limit
            if not isinstance(u['not_time'],str) or len(u['not_time'])<20: out.append(f"{rid}: 'not_time' on {u['page']} must say in a sentence why these words are not about a time limit")
            continue
        for phrase in u.get('says',[])+u.get('card',[])+u.get('part',[]):
            for s in sentences(norm(phrase)):
                if not MORE_TIME.search(s) or only_asks(s): continue
                if UNSURE.match(moves) and HEDGED.search(s) and not sure(s): continue
                if POWER.match(moves):
                    if sure(s) and not moves.startswith('Automatic'):
                        out.append(f"{rid}: {u['page']} makes more time sound certain ('{s[:90]}'), and the register does not say it is automatic: {moves[:70]}")
                elif not denies(s):
                    if sure(s): out.append(f"{rid}: {u['page']} makes more time sound certain ('{s[:90]}'), and the register does not say it is automatic: {moves[:70] or 'nothing recorded'}")
                    out.append(f"{rid}: {u['page']} offers more time ('{s[:90]}'), and the register " + (f"says there is none: {moves[:70]}" if re.match(r"No\b",moves) else f"records no power to give it: {moves[:70] or 'nothing recorded'}")
                               + ". If the law gives one, the rule's answer on more time must begin with Yes, Only, Discretion, Rarely or Automatic")
    return out
SWEPT = re.compile(r"pathways/[^/]+/index\.html$")
def unrecorded_more_time(rules):
    """Every sentence on a guide that touches more time must stand inside words some rule records for that page.
    A sentence nobody recorded is a promise nobody checked: it has no number in it, so no other check sees it."""
    out=[]; rec={}; pages=set()
    for rid,r in rules.items():
        for u in r.get('used') or []:
            pages.add(u['page'])
            for phrase in u.get('says',[])+u.get('card',[])+u.get('part',[]):      # recorded for one place, and for one step if it names one
                rec.setdefault((u['page'],u.get('place',r.get('place'))),set()).add((norm(phrase),u.get('step')))
    for pg in sorted(p for p in pages if SWEPT.search(p)):
        seen=set()
        for (place,kind),lines in sorted(page_lines(pg).items(), key=lambda kv:(kv[0][0],str(kv[0][1]))):
            if kind is not None: continue
            for line,links in zip(lines, page_lines(pg).get((place,'links'),[]) or [[]]*len(lines)):
                # Words recorded for Victoria do not cover the same words in Tasmania's line, nor step 7's words the same words in step 2
                held=[(i,i+len(p)) for p,step in rec.get((pg,place),()) if step is None or line in page(pg).get((place,('step',step)),'')
                      for i in [m.start() for m in re.finditer(re.escape(p),line)]]
                # link text counts as a label only when it states nothing itself: 'Read more about late applications', not 'VCAT can give you more time'
                labels=[(i,i+len(c)) for c in links if not ABLE.search(c) and not ASKS.search(c) for i in [m.start() for m in re.finditer(re.escape(c),line)]]
                at=0
                for s in sentences(line):
                    i=line.find(s,at); at=i+len(s) if i>=0 else at
                    if denies(s) or only_asks(s): continue          # a warning or a bare question promises nothing
                    for m in MORE_TIME.finditer(s):
                        a,b=i+m.start(),i+m.end()
                        if any(x<=a and b<=y for x,y in labels): continue        # the name of an outside page, not our own words
                        if i<0 or not any(x<=a and b<=y for x,y in held):
                            if (pg,place,s) not in seen:
                                seen.add((pg,place,s)); out.append(f"{pg} ({place}) speaks of more time in words no rule records: '{s[:110]}'. Record them under the rule that gives the power, with its law, or take them out")
    return out

def instead_findings(rid, r, rules):
    """A limit that replaces another one for some people (someone objecting to a release has 30 days, not 60) must stand
    beside every statement of the main limit: in the same line of the page or one of the next two. A summary that gives
    only the main limit sends those people away with the wrong number. A use can say why it stands 'alone'."""
    out=[]; main=rules.get(r.get('instead_of'))
    if not r.get('instead_of'): return out
    if not main: return [f"{rid}: instead_of names '{r['instead_of']}', which is not in the register"]
    mine={}
    for u in r.get('used') or []:
        for phrase in u.get('says',[])+u.get('card',[])+u.get('part',[]):
            if limits(phrase) & limits(r.get('period')): mine.setdefault((u['page'],u.get('place',r['place'])),[]).append(norm(phrase))
    for u in main.get('used') or []:
        at=(u['page'],u.get('place',main['place'])); lines=page_lines(u['page']).get((at[1],None),[])
        for phrase in u.get('says',[])+u.get('card',[]):
            if not limits(phrase) & limits(main.get('period')): continue
            for i,l in enumerate(lines):
                if norm(phrase) not in l: continue
                near=' | '.join(lines[i:i+3])
                if not any(x in near for x in mine.get(at,[])) and not (u.get('alone') or {}).get(rid):
                    out.append(f"{rid}: {u['page']} ({at[1]}) gives {main.get('period')} ('{norm(phrase)[:70]}') without the {r.get('period')} that some people have instead. Put it in the same line, or say why in that use's 'alone'")
    return out

_watch=None
READ = {'official','copy','republished','guidance','not_read'}
SKIPS = {'sat','sun','holiday','office_closed'}
def counting_findings(reg):
    """How each place counts a period. A place whose law was not read records no rule: a blank is never filled by guessing."""
    out=[]; c=reg.get('counting')
    if not c: return ["rules.json has no 'counting': how each place counts a period of days is not recorded"]
    for pl in sorted(PLACES-{'all'}):
        if pl not in c.get('places',{}): out.append(f"counting: no entry for {pl}")
    for where,e in list(c.get('places',{}).items())+list(c.get('others',{}).items()):
        if e.get('read') not in READ: out.append(f"counting {where}: 'read' must be one of {sorted(READ)}"); continue
        for f in ('on','version'):
            if not e.get(f): out.append(f"counting {where}: say in '{f}' when it was read and which version")
        if e['read']=='not_read':
            if not e.get('open'): out.append(f"counting {where}: not read, so it needs the question in 'open'")
            if e.get('first_day') or e.get('last_day') or e.get('skips') or e.get('words'): out.append(f"counting {where}: the law was not read, and the entry still gives a counting rule. Take the rule out until the law is read")
        else:
            if not e.get('words') or not e.get('section'): out.append(f"counting {where}: say in 'section' and 'words' what was read")
            if where in c.get('places',{}):
                if e.get('first_day') not in ('excluded','included') and not (e['read']=='guidance' and e.get('first_day') is None and e.get('open')): out.append(f"counting {where}: first_day must be 'excluded' or 'included'. Guidance that leaves it open must carry the question in 'open'")
                if e.get('last_day') not in ('moves','stays'): out.append(f"counting {where}: last_day must be 'moves' or 'stays'")
            if (set(e.get('skips',[]))|set(e.get('filing_skips',[]))|set(e.get('filing_instead',[])))-SKIPS: out.append(f"counting {where}: skips can only hold {sorted(SKIPS)}")
    return out

def law_changes(reg, status=None, conf=None):
    """Rules whose law has a newer version than the one that was read: {rule: [(law, since)]}. The law watch reads the
    registers every day and writes law-status.json. A rule is suspect once any law it cites has a version that began
    after its 'checked' day, until someone reads the rule again or records in currency.json ('reviews') that the new
    version does not touch its page. Only rules that cite that law are touched."""
    global _watch
    if _watch is None:
        import importlib.util
        spec=importlib.util.spec_from_file_location('law_watch',ROOT/'scripts'/'law-watch.py'); _watch=importlib.util.module_from_spec(spec); spec.loader.exec_module(_watch)
    if status is None: status=json.loads((ROOT/'law-status.json').read_text(encoding='utf-8'))
    if conf is None: conf=json.loads((ROOT/'currency.json').read_text(encoding='utf-8'))
    laws=reg['laws']; out={}
    short={k:re.sub(r"\s*\((?:Cth|Vic|NSW|Qld|WA|SA|Tas|ACT|NT)\)$",'',l['title']) for k,l in laws.items()}
    reviewed={(x['page'],x['law'],x['since']) for x in conf.get('reviews',[])}
    for rid,r in reg['rules'].items():
        if r.get('kind')=='remark' or not r.get('law') or r['law'] not in laws: continue
        sec=str(r.get('section') or '')      # two places can have an Act of the same name, so a bare title counts only for the rule's own place
        cites={r['law']}|{k for k,t in short.items() if t in sec and (laws[k]['title'] in sec or k.split('-')[0]==r.get('place'))}
        for k in sorted(cites):
            key=_watch.law_key(laws[k]['url'])[0]; key=(conf.get('aliases') or {}).get(key,key)
            rec=(status.get('laws') or {}).get(key) or {}
            since=rec.get('since')
            if not since or since<=str(r.get('checked') or ''): continue
            pages={u['page'] for u in r.get('used') or []}
            if pages and all((pg,key,since) in reviewed for pg in pages): continue
            out.setdefault(rid,[]).append((k,since))
    return out

class Page(HTMLParser):
    """Collects the text shown for each place, and for each place and topic."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack=[]; self.text={}; self.lines={}; self.links={}; self.skip=0; self.nstep=0; self.line=0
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
        linked=any(t=='a' for t,*_ in self.stack)
        for p in set(places) or {'all'}:
            if linked: self.links.setdefault((p,self.line),[]).append(data)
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
    # the words of each line that are the text of a link, under (place,'links'), in step with the lines above
    _lines[path].update({(k[0],'links'):[[norm(c) for c in p.links.get((k[0],n),[]) if norm(c)] for n,_ in v] for k,v in p.lines.items()})
def page(path):
    if path not in _cache: load(path,(ROOT/path).read_text(encoding='utf-8'))
    return _cache[path]
def page_lines(path):
    page(path); return _lines[path]

def check(reg, today=None, status=None, conf=None):
    """Returns the findings. 'bad' is the list that fails the check."""
    RULES_NOW.clear(); RULES_NOW.update(reg.get('rules') or {})
    today = today or datetime.date.today()
    rules, laws = reg['rules'], reg['laws']
    bad=[]; gaps={}; key={}; notact=[]; due=[]; said={}; offpage=[]
    for need in ('covers','questions','questions_for'):
        if need not in reg: return dict(bad=[f"rules.json has no '{need}'. Nothing was checked"],gaps={},key={},notact=[],due=[],loose=[],todo=[],offpage=[],changed={})
    bad+=counting_findings(reg)
    bad+=unrecorded_more_time(rules)
    try: changed=law_changes(reg,status,conf)
    except Exception as e:      # a watch that cannot be read must not look like a watch that found nothing
        changed={}; bad.append(f"cannot tell whether a law has changed since the rules were read: {type(e).__name__}: {str(e)[:120]}")
    CHANGED.clear(); CHANGED.update(changed)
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
                else:      # on one guide is not enough: every guide that gives the rule gives its exception, or says why not
                    own=[]
                    for u in r.get('used',[]):
                        if u.get('place')=='all' and r['place']!='all': continue      # a note on what changed, not the rule's own line
                        if u['page'] not in own: own.append(u['page'])
                    for pg in own:
                        if norm(e['page']) not in page(pg).get((at,None),'') and not (e.get('not_on') or {}).get(pg):
                            bad.append(f"{rid}: {pg} gives this rule without '{e['page']}', the words that carry this exception. Put them there, or record in 'not_on' why that page leaves them out")
        if r.get('kind')=='time limit' and any(u['page'] in reg.get('asked_on',[]) for u in r.get('used',[])) and r.get('step_type') not in reg['questions_for']:
            bad.append(f"{rid}: say in 'step_type' what kind of step this is ({', '.join(reg['questions_for'])}). It decides which questions it must answer")
        bad+=start_findings(rid,r)             # the right number of days, counted from the wrong day
        bad+=more_time_findings(rid,r)         # a choice written as a certainty
        bad+=instead_findings(rid,r,rules)     # a shorter limit for some people, missing where the main one is given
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
        # A period in hours is a period too ('48 hours' to pay through QCase, added 1 January 2027). It must be in figures, as days are.
        if period!='none' and not numbers and not re.search(r"\b\d+\s+hours?\b", period):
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
                said.setdefault((u['page'],place),[]).append((norm(phrase),known(r)))
                if norm(phrase) not in text:
                    bad.append(f"{rid}: {u['page']} ({where}) does not say: {phrase}")
                elif 'step' in u and u.get('topic') and norm(phrase) not in pg.get((place,u['topic']),''):
                    bad.append(f"{rid}: {u['page']} ({where}) does not say it under '{u['topic']}': {phrase}")
            for phrase in u.get('card',[]):
                said.setdefault((u['page'],place),[]).append((norm(phrase),known(r)))
                if norm(phrase) not in pg.get((place,('outside',0)),''):
                    bad.append(f"{rid}: {u['page']} ({place}, outside the steps) does not say: {phrase}")
            for phrase in u.get('part',[]):      # a mention without the whole period: it must stay, and it counts as covered
                said.setdefault((u['page'],place),[]).append((norm(phrase),known(r)))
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
            held=[(m.span(),lim) for p,lim in set(said.get((path,place),[])) if p for m in re.finditer(re.escape(p),text)]
            inside=lambda m: [lim for (a,b),lim in held if a<=m.start() and m.end()<=b]
            miss=[f"{m.group(0)} ('…{text[max(0,m.start()-40):m.end()+25]}…')" for m in list(MENTION.finditer(text))+list(SOON.finditer(text)) if not inside(m)]
            # the words are a rule's, but no rule holding them records this limit: 'OAIC review: 90 days' kept as a note on the 60-day rule
            stray=[f"{m.group(0)} ('…{text[max(0,m.start()-40):m.end()+25]}…')" for m in MENTION.finditer(text)
                   if inside(m) and not any(one(whole(m,text)) in lim for lim in inside(m))]
            if stray: bad.append(f"a limit inside a rule's words that the rule does not record: {path} ({place}): {'; '.join(stray)}")
            if miss: loose.append(f"{path} ({place}): {'; '.join(miss)}")
    for path in reg.get('not_yet',[]):
        n=sum(len({m.group(0) for m in MENTION.finditer(t)}) for (p,tp),t in page(path).items() if tp is None)
        todo.append(f"{path}: {n} time and money limits, none in the register yet")
    for l in loose: bad.append(f"no rule holds this limit: {l}")
    outside=reg.get('not_covered') or {}
    for f in sorted(ROOT.rglob('*.html')):
        rel=f.relative_to(ROOT).as_posix()
        if rel.startswith(('.','node_modules/','print/')) or '/.' in rel or rel in reg['covers']: continue
        has=any(MENTION.search(t) for (pl,tp),t in page(rel).items() if tp is None)
        if has and not outside.get(rel): bad.append(f"{rel} gives a time or money limit and is not checked. Add it to 'covers', or say in 'not_covered' why it holds no rule of ours")
        if not has and rel in outside: bad.append(f"'not_covered' names {rel}, which gives no limit now")
    for rel in outside:
        if rel in reg['covers']: bad.append(f"{rel} is in both 'covers' and 'not_covered'")
    return dict(bad=bad,gaps=gaps,key=key,notact=notact,due=due,loose=loose,todo=todo,offpage=offpage,changed=changed)

def main():
    args=sys.argv[1:]
    if args[:1]==['--dump']:
        print(page(args[1]).get((args[2], args[3] if len(args)>3 else None),'(nothing)')); return 0
    path=ROOT/'rules.json'
    try:
        reg=json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(reg,dict) or not isinstance(reg.get('rules'),dict) or not reg['rules'] or not isinstance(reg.get('laws'),dict): raise ValueError("it has no 'rules' or no 'laws'")
    except (OSError,ValueError) as e:
        print(f"FAIL rules.json cannot be read: {type(e).__name__}: {str(e)[:160]}\nNothing was checked."); return 1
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
    try: f=check(reg)
    except (OSError,KeyError,TypeError,AttributeError) as e:      # a page that is gone, or a rule too broken to read
        print(f"FAIL the check could not finish: {type(e).__name__}: {str(e)[:200]}\nNothing was checked."); return 1
    rules, laws = reg['rules'], reg['laws']; show='--gaps' in args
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
    for rid,r in rules.items():
        if r.get('kind')=='remark': continue
        for x in STATUS_FIELDS: tally[status(r,x,rid)]=tally.get(status(r,x,rid),0)+1
    print('Field status ('+', '.join(STATUS_FIELDS)+'): '+', '.join(f"{k} {tally.get(k,0)}" for k in ('verified','provision_silent','guidance_only','unresolved','not_applicable','law_changed')))
    print(f"Verification suspended, because a law changed after the rule was read: {len(f['changed'])} rules")
    for rid,why in f['changed'].items(): print(f"  SUSPENDED {rid}: "+', '.join(f"{laws[k]['title']} has a version from {since}" for k,since in why)+f". The rule was read on {rules[rid].get('checked')}. Read it again, or record in currency.json that the change does not touch it")
    tl=[r for r in rules.values() if r.get('kind')=='time limit' and r.get('used') and not str(r.get('starts') or 'n/a').startswith('n/a')]
    tally={}
    for rid,r in rules.items():
        if r in tl:
            for v in start_states(rid,r)[0].values(): tally[v]=tally.get(v,0)+1
    told=tally.get('own',0)+tally.get('beside',0); units=sum(tally.values())
    print(f"What starts the clock: recorded for {sum(1 for r in tl if r.get('runs_from'))} of {len(tl)} time limits. They are given to readers in {units} places (a page and a step). "
          f"The start is told there in {told}: {tally.get('own',0)} in the limit's own words, {tally.get('beside',0)} beside it. "
          f"Pointed to: {tally.get('step',0)} by another step of the page, {tally.get('named',0)} by the words that name what sets the time off, {tally.get('elsewhere',0)} by another guide. "
          f"Not the reader's own time: {tally.get('added',0)} added to another period, {tally.get('theirs',0)} someone else's. "
          f"Not told: {tally.get('assumed',0)} assumed safe, {tally.get('unresolved',0)} unresolved, {tally.get('missing',0)} missing.")
    cnt=reg.get('counting',{}); kinds={}
    for e in cnt.get('places',{}).values(): kinds[e.get('read')]=kinds.get(e.get('read'),0)+1
    print('How each place counts days: '+', '.join(f"{k} {v}" for k,v in sorted(kinds.items()))+f" of {len(cnt.get('places',{}))} places. Not read: "+(', '.join(k for k,e in cnt.get('places',{}).items() if e.get('read')=='not_read') or 'none')+'.')
    if show:
        for rid,r in rules.items():
            for pg,why in (r.get('start_unstated') or {}).items(): print(f"    {rid} / {pg.split('/')[1]}: {why}")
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
