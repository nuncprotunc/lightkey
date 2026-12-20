#!/usr/bin/env python3
"""Check the pages against rules.json, the one list of legal rules.

  python3 scripts/check-rules.py            fails if a page no longer says what a rule records
  python3 scripts/check-rules.py --gaps     also lists every blank field, rule by rule
  python3 scripts/check-rules.py --dump PAGE PLACE [TOPIC]   prints the text the check reads

A rule is one legal fact for one place: who acts, must or can, how long, from when,
whether it can move, what happens if you are late, the section, and when it was last read.
"""
import json, re, sys, datetime
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOID = {'br','img','input','meta','link','hr','wbr','source','col','area','base','embed','track','param'}
MENTION = re.compile(r"\$\d[\d,]*|\b\d+\s+(?:business |working |calendar )?(?:days?|weeks?|months?|years?)\b")
NEED = ['who','force','period','starts','moves','if_late','review','law','section','basis','checked']

def norm(s):
    s = s.replace('\u00a0',' ').replace('\u2019',"'").replace('\u2018',"'")
    return re.sub(r'\s+',' ',s).strip()

class Page(HTMLParser):
    """Collects the text shown for each place, and for each place and topic."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack=[]; self.text={}; self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in VOID: return
        a=dict(attrs)
        self.stack.append((tag,a.get('data-s'),a.get('data-c')))
        if tag in('script','style'): self.skip+=1
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                for t,_,_ in self.stack[i:]:
                    if t in('script','style'): self.skip-=1
                del self.stack[i:]; break
    def handle_data(self,data):
        if self.skip or not data.strip(): return
        places=[p for _,s,_ in self.stack if s for p in s.split()]
        topics=[c for _,_,c in self.stack if c]
        for p in set(places) or {'all'}:
            for key in {(p,None)} | {(p,t) for t in topics}:
                self.text.setdefault(key,[]).append(data)

_cache={}
def page(path):
    if path not in _cache:
        p=Page(); p.feed((ROOT/path).read_text(encoding='utf-8'))
        _cache[path]={k:norm(' '.join(v)) for k,v in p.text.items()}
    return _cache[path]

def main():
    args=sys.argv[1:]
    if args[:1]==['--dump']:
        print(page(args[1]).get((args[2], args[3] if len(args)>3 else None),'(nothing)')); return 0
    reg=json.loads((ROOT/'rules.json').read_text(encoding='utf-8'))
    rules, laws = reg['rules'], reg['laws']
    today=datetime.date.today(); bad=[]; gaps={}; notact=[]; due=[]; said={}; key={}
    for rid,r in rules.items():
        if r['law'] and r['law'] not in laws: bad.append(f"{rid}: law '{r['law']}' is not in the laws list")
        for u in r['used']:
            place=u.get('place',r['place'])   # 'all' is text shown for every place
            text=page(u['page']).get((place,u.get('topic')),'')
            for phrase in u['says']:
                said.setdefault((u['page'],place),[]).append(norm(phrase))
                if norm(phrase) not in text:
                    bad.append(f"{rid}: {u['page']} ({place}) no longer says: {phrase}")
        blank=[f for f in NEED if r.get(f) in (None,'')]
        if blank: gaps[rid]=blank
        # The blanks that matter most: a time limit with no answer on whether it can move or what happens if it is missed
        if r.get('kind')=='time limit':
            hard=[f for f in ('moves','if_late') if r.get(f) in (None,'')]
            if hard: key[rid]=hard
        if r.get('basis')!='act': notact.append(rid)
        if r.get('checked'):
            age=(today-datetime.date.fromisoformat(r['checked'])).days
            if age>reg.get('reread_after_days',183): due.append(f"{rid}: last read {age} days ago")
        if r.get('changes_on'):
            left=(datetime.date.fromisoformat(r['changes_on'])-today).days
            if left<=30: due.append(f"{rid}: the law changes on {r['changes_on']} ({left} days)")
    # Coverage: every time limit and money limit a covered page shows should sit inside a rule.
    loose=[]; todo=[]
    for path in reg['covers']:
        for (place,topic),text in sorted(page(path).items(), key=lambda kv:(kv[0][0],kv[0][1] or '')):
            if topic is not None: continue
            have=' | '.join(said.get((path,place),[]))
            miss=sorted({m.group(0) for m in MENTION.finditer(text) if norm(m.group(0)) not in have})
            if miss: loose.append(f"{path} ({place}): {', '.join(miss)}")
    for path in reg.get('not_yet',[]):
        n=sum(len({m.group(0) for m in MENTION.finditer(t)}) for (p,tp),t in page(path).items() if tp is None)
        todo.append(f"{path}: {n} time and money limits, none in the register yet")
    nlaws=sum(1 for l in laws.values() if not l.get('version_read'))
    print(f"{len(rules)} rules, {len(laws)} laws.")
    print(f"Pages against the register: {'all match' if not bad else str(len(bad))+' PROBLEMS'}")
    for b in bad: print('  FAIL', b)
    print(f"Rules with a blank field: {len(gaps)} of {len(rules)}")
    count={}
    for fs in gaps.values():
        for f in fs: count[f]=count.get(f,0)+1
    print('  '+', '.join(f"{k}: {v}" for k,v in sorted(count.items(), key=lambda kv:-kv[1])))
    if '--gaps' in args:
        for rid,fs in gaps.items(): print(f"  {rid}: {', '.join(fs)}")
    nlimits=sum(1 for r in rules.values() if r.get('kind')=='time limit')
    print(f"Time limits with no answer on 'can it move' or 'what if you are late': {len(key)} of {nlimits}")
    if '--gaps' in args:
        for rid,fs in key.items(): print(f"  {rid}: {', '.join(fs)}")
    print(f"Rules not yet read against the Act itself: {len(notact)}")
    if '--gaps' in args: print('  '+', '.join(notact))
    print(f"Laws with no version recorded: {nlaws} of {len(laws)}")
    print(f"Limits on covered pages that no rule holds yet: {len(loose)} place(s)")
    for l in loose: print('  ', l)
    for t in todo: print('  TO DO', t)
    for d in due: print('  DUE', d)
    return 1 if bad else 0

if __name__=='__main__': sys.exit(main())
