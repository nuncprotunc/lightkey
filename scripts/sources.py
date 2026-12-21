"""Source lists: shown from sources.json, and checked against it.

Every pathway ends with Sources: lists of the outside pages it relies on (ol.jx-src and ol.trb-src).
sources.json is the register of those pages, one entry per source under a permanent ID, with the
page's own title. This script shows each source by its title instead of its address, adds the
publisher where a list mixes publishers, and checks that the pages and the register agree:

  python3 scripts/sources.py            check: fails if a list cites a page missing from the register,
                                        shows a source differently from the register, or is not marked
                                        as a citation
  python3 scripts/sources.py --apply    rewrite the lists from the register, then check
  python3 scripts/sources.py --export   write sources.csv and observations.csv for analysis (not committed)

A source with no title yet (its site could not be read) keeps its address as the link text until a
title is recorded. The lists carry data-cite, so the reading and vocabulary checks treat the titles as
quotations of other sites, not as LightKey's own words.
"""

import csv
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "sources.json"
SKIP = {".git", "print", "node_modules"}
LIST = re.compile(r'<ol class="(jx-src|trb-src)"( data-cite)?>(.*?)</ol>', re.S)
ITEM = re.compile(r'<li>(?:<span class="src-pub">[^<]*</span> )?<a ([^>]*?)href="([^"]+)"([^>]*)>(.*?)</a></li>', re.S)


def shown_address(url):
    t = re.sub(r"^https?://", "", url).rstrip("/")
    return "/<wbr>".join(html.escape(t, quote=False).split("/"))


def load():
    reg = json.loads(REG.read_text())
    by_url = {}
    for sid, e in reg["sources"].items():
        by_url[e["url"]] = {**e, "id": sid}
    return reg, by_url


def item_html(pre, url, post, e, mixed):
    """A titled source is the page's title as a citation; where a list mixes publishers, the publisher
    comes first, outside the link, so the new-tab arrow stays at the end of the title."""
    lead = f'<span class="src-pub">{html.escape(e["publisher"], quote=False)}:</span> ' if e and mixed else ""
    inner = f"<cite>{html.escape(e['title'], quote=False)}</cite>" if e and e.get("title") else shown_address(url)
    return f'<li>{lead}<a {pre}href="{url}"{post}>{inner}</a></li>'


def pages():
    for p in sorted(ROOT.rglob("*.html")):
        rel = p.relative_to(ROOT)
        if not SKIP & set(rel.parts) and not any(x.startswith("_") for x in rel.parts):
            yield p


def run(apply):
    reg, by_url = load()
    problems, cited, shown, pending = [], set(), 0, 0
    for p in pages():
        text = p.read_text(encoding="utf-8")

        def fix_list(m):
            nonlocal shown, pending
            cls, body = m.group(1), m.group(3)
            items = ITEM.findall(body)
            pubs = {by_url[u]["publisher"] for _, u, _, _ in items if u in by_url}
            mixed = len(pubs) > 1
            out = []
            whole = [m2.group(0) for m2 in ITEM.finditer(body)]
            for (pre, url, post, inner), was in zip(items, whole):
                e = by_url.get(url)
                if not e:
                    problems.append(f"{p.relative_to(ROOT)}: {url} is not in sources.json")
                    out.append(was)
                    continue
                cited.add(e["id"])
                want = item_html(pre, url, post, e, mixed)
                if e.get("title"):
                    shown += 1
                else:
                    pending += 1
                if not apply and want != was:
                    problems.append(f"{p.relative_to(ROOT)}: {url} is not shown as the register says "
                                    f"(run python3 scripts/sources.py --apply)")
                out.append(want)
            if not apply and not m.group(2):
                problems.append(f"{p.relative_to(ROOT)}: a source list is not marked data-cite")
            return f'<ol class="{cls}" data-cite>' + "".join(out) + "</ol>"

        new = LIST.sub(fix_list, text)
        if apply and new != text:
            p.write_text(new, encoding="utf-8")
    notes = [f"sources.json: {sid} ({reg['sources'][sid]['url']}) is cited by no page. Mark it retired, with the "
             f"date and reason, rather than deleting it" for sid in sorted(set(reg["sources"]) - cited)
             if not reg["sources"][sid].get("retired") and not reg["sources"][sid].get("evidence_only")]
    # Kept as evidence (for a source conflict, say) but not cited: the reason must name a conflict that exists
    for sid, e in sorted(reg["sources"].items()):
        ev = e.get("evidence_only")
        if ev and not any(ev.startswith(cid + ":") for cid in reg.get("conflicts", {})):
            problems.append(f"sources.json: {sid} is kept as evidence, but its reason does not start with a "
                            f"conflict ID from 'conflicts'")
        if ev and sid in cited:
            problems.append(f"sources.json: {sid} is marked evidence_only but a page cites it")
    # Source conflicts: two working official sources, one proposition, different answers
    STATUSES = {"open", "explained", "resolved"}
    for cid, c in sorted(reg.get("conflicts", {}).items()):
        for sid in c.get("sources", {}):
            if sid not in reg["sources"]:
                problems.append(f"sources.json: conflict {cid} names {sid}, which is not a source")
        if len(c.get("sources", {})) < 2:
            problems.append(f"sources.json: conflict {cid} needs at least two sources")
        if c.get("status") not in STATUSES:
            problems.append(f"sources.json: conflict {cid} status must be one of {sorted(STATUSES)}")
        if not c.get("lightkey_follows"):
            problems.append(f"sources.json: conflict {cid} must say what LightKey follows meanwhile")
    open_c = sorted(cid for cid, c in reg.get("conflicts", {}).items() if c.get("status") == "open")
    if open_c:
        print(f"Source conflicts open: {len(open_c)} ({', '.join(open_c)}). See 'conflicts' in sources.json.")
    for n in notes:
        print("note:", n)
    return problems, shown, pending


def export():
    reg, _ = load()
    fields = ["id", "title", "publisher", "jurisdiction", "authority", "url", "role", "risk", "role_set_by", "cohort",
              "first_observed", "title_read", "substantive_status", "substantive_last_verified", "substantive_method",
              "pages", "rules", "previous_urls"]
    with open(ROOT / "sources.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for sid, e in reg["sources"].items():
            s = e.get("substantive", {})
            w.writerow({"id": sid, **{k: e.get(k) for k in fields if k in e and k not in ("pages", "rules")},
                        "substantive_status": s.get("status"), "substantive_last_verified": s.get("last_verified"),
                        "substantive_method": s.get("method"), "pages": " ".join(e.get("pages", [])),
                        "rules": " ".join(e.get("rules", [])),
                        "previous_urls": " ".join(h["url"] for h in e.get("urls", []) if h.get("until"))})
    rows = []
    for jl in sorted((ROOT / "observations").glob("[0-9]*.jsonl")):
        rows += [json.loads(x) for x in jl.read_text().splitlines() if x.strip()]
    keys = ["date", "site", "method", "source", "url", "class", "code", "final", "title", "fp", "fp_from", "words",
            "server", "why"]
    with open(ROOT / "observations.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote sources.csv ({len(reg['sources'])} sources) and observations.csv ({len(rows)} observations).")


if __name__ == "__main__":
    if "--export" in sys.argv:
        export()
        sys.exit(0)
    if "--apply" in sys.argv:
        run(True)
    problems, shown, pending = run(False)
    if problems:
        print("\n".join(problems[:40]))
        print(f"\n{len(problems)} source problem(s).")
        sys.exit(1)
    print(f"Sources passed: every source list matches sources.json. {shown} sources shown by title; "
          f"{pending} still shown by address until their site can be read.")
