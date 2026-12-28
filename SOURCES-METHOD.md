# Sources register and link watch: method

Internal notes on how LightKey records the official pages its pathways rely on, and how it watches them. This explains what the records can and can't show. It is not a published study.

## What is recorded

**The population.** The population is the outside pages cited in the Sources lists of LightKey's pathways (`ol.jx-src` and `ol.trb-src`). Each one is entered in `sources.json` under a permanent ID (`lk-0001` and so on). The ID stays the same when the page's address changes. The first 215 entries, recorded on 21 and 22 December 2026, are the **baseline cohort** (`"cohort": "baseline-2026-12"`). Any source added later records the date it was added as its cohort. GlassCase and jayspudvilas.com keep their own records in their own repositories, and every observation line names its site.

This is **not** a sample of government websites. It is the set of pages one guide chose to cite, which brings two biases:

- **Survivorship.** Every page existed and was judged useful when LightKey cited it.
- **Selection.** It leans towards the jurisdictions and processes LightKey covers.

Findings describe how stable the official sources behind an independent legal guide are. They don't describe how well agencies maintain their websites.

**Each source records:**

- title, publisher, jurisdiction and kind of authority (legislation, regulator guidance, tribunal or court guidance, government guidance, non-government service)
- every address it has had, with dates and the reason for each change (`urls`)
- the pages that cite it, and the rules in `rules.json` it supports (`rules`)
- its role and risk level
- two separate statuses, described next

**Availability and accuracy are kept apart.**

- *Availability* is what the link watch sees. It is in `link-status.json` and the observation files.
- *Substantive verification* (`substantive`) is whether a person has checked that the page still supports what LightKey says, when they checked it and how.

A successful automated check never changes `substantive`. A page can be available and out of date.

**Risk.** Each source's role (`apply`, `rule`, `contact` or `explain`) sets its risk:

- *High:* forms and how to apply (`apply`), deadlines, fees and review rights (`rule`)
- *Medium:* contact details (`contact`)
- *Low:* background explanation (`explain`)

Roles were first set from keywords in the address and title (`"role_set_by": "keywords"`). They are confirmed by hand as each source is reviewed, starting with the high-risk ones.

**Propositions.** The legal propositions themselves (a time limit, who must act, what starts the clock, the law and section) live in `rules.json`, the existing rules register. A source links to the rules it supports, so one source can support several propositions and only the affected ones need re-checking when it changes. Mapping is being done incrementally, high-risk sources first.

**What a source is relied on for (`supports`).** Not every proposition is a legal rule. "Directions hearings are usually conducted by telephone" is tribunal practice, not a time limit, so it has no place in `rules.json`. Those propositions are recorded on the source itself, in `supports`. Each entry names the page and place, the claim LightKey makes and a short quote from the source that carries it, with the date and method of the read. One page can support one claim and fail another. That's why the record is per claim, not per page.

**Source conflicts (`conflicts`).** A third kind of problem, separate from availability and from a substantive change. Two working, official sources give different answers to the same proposition. Each page reads fine on its own and nothing changes, so neither the link watch nor the wording fingerprints can see it. It only shows up when a person puts two sources for one claim side by side. Each conflict records:

- the proposition
- what each source says
- when it was found and by whom
- any law that settles it
- the most likely explanation, marked as not established until the publisher confirms it
- what LightKey follows in the meantime, and why
- who the wrong answer could hurt (`who_it_could_hurt`), so the most serious ones come first
- whether the publisher has been told, and their reply

`status` is `open`, `explained` (the publisher has said which applies) or `resolved` (the sources now agree). While a conflict is open, LightKey follows the reading that is safe under both sources, and says whose instruction it is. It doesn't present that reading as a rule.

**A page against its own Act.** From 28 December 2026 a conflict can also be between an official page and the law it describes. The Act or the rules are then one of the two sources, read in a version dated in the entry. The entry says exactly what the page says, what the section says, and when each was read. An omission is recorded as an omission, not as an error. Nothing is sent to a publisher without Jay's decision. `scripts/sources.py` checks that each conflict names at least two real sources and says what LightKey follows.

**Kept as evidence (`evidence_only`).** A source a page doesn't cite can stay in the register as evidence, for example for a conflict. It holds the reason, starting with the conflict's ID. These sources aren't flagged as uncited, and a page may not cite them while they carry the mark.

## How pages are watched

- **When.** GitHub Actions runs `scripts/link-watch.py` weekly, at about 5:47 am on Tuesday, Melbourne time. It also runs on every pull request that changes a page, checking only the links on the changed pages.
- **How it identifies itself.** It names itself (`LinkWatch/1.0` with a link to the legal page), reads only public pages and follows robots.txt.
- **What it never reads.** It never reads the NSW or ACT legislation registers, ParlInfo, LinkedIn or Jade. Those are checked by hand.
- **Refusals.** A site that refuses is recorded as refusing. The checker never retries in disguise and never works around an access control.

**Classes.** Every observation gets one class:

| Class | Meaning |
|---|---|
| available | opened at the cited address |
| redirected, verified | redirected to the same page, or a DOI that resolved |
| redirected, review required | now at another address: update the link |
| confirmed unavailable | 404 or 410, the site's address is gone, the site sends it to its home page, or the page says "not found" |
| automated access refused | 401, 403, 429 or 999, robots.txt, or a bot-check page |
| authentication required | the page now asks for a sign-in, even if it answers 200 |
| temporary failure | a timeout, a 5xx error or a dropped connection |
| domain-level outage | the site's own home page failed too. Recorded once in `incidents.jsonl` with the number of links affected, so one outage is never counted as many failures |
| unverified | not read by the automated check (a site checked by hand only) |
| title changed, review required | opened, but the title differs from the one in the register |
| substantive change detected | the wording fingerprint of a high-risk page changed |
| access refused | a refusal seen by a person in a browser (for example the Magistrates' Court of Victoria answered 403 to a browser outside Australia) |

**The cause of a refusal is not inferred.** The observation records which service answered (`server`, for example Akamai), where the headers say so. That names the service, not the rule that triggered the refusal. A refusal from a cloud machine might be a location block, a block on data-centre networks or something else.

**Wording fingerprints.** For high-risk pages the checker keeps a 16-character code made from the page's main content. It leaves out navigation, scripts, cookie banners and "last updated" stamps, and ignores case, spacing and punctuation. Only the code is kept, never the page. A change of words or numbers changes the code, and that is recorded for a person to review. A fingerprint can't tell a substantive change from a reworded sentence, so a person judges that. Nothing ever rewrites LightKey's guidance automatically.

## The history

- **Append-only files.** Every saving run adds one line per link to `observations/<year>.jsonl`. Unreadable and failed links are included, because a missing observation is itself recorded, never skipped or filled in from an earlier result. Whole-site outages go to `observations/incidents.jsonl`.
- **Never rewritten.** The files are only ever added to and are committed to the repository, so they survive workflow reruns and the expiry of CI artifacts.
- **Hand checks.** Checks done by hand in a browser are recorded in `links-by-hand.json`, with the date and result, and noted as browser observations. They are kept separate from automated observations so the two methods can be compared.
- **Replacing a source's address.** Add a new entry to its `urls`. Set `until` and `reason` on the old one, and record whether the replacement supports the same proposition. Never delete the old address. A source that is no longer cited is marked `retired` with a date and reason, not deleted. The register's own history is in git.

## Exporting

`python3 scripts/sources.py --export` writes `sources.csv` (one row per source, with its previous addresses) and `observations.csv` (every observation). The exports aren't committed: they can be rebuilt from the JSON at any time.

## Changes to this method

- **28 December 2026.** Conflicts between an official page and its own Act are now recorded, with who the difference could hurt. Nine were added (sc-0003 to sc-0011). They came from checking three guides against the law.
- **22 December 2026 (second change).** Added `supports`, `conflicts` and `evidence_only`. The first conflict, sc-0001, is QCAT's three days against its 10 business days for applying to attend by phone or video.
- **22 December 2026.** First version. Baseline cohort recorded. Weekly observations start with the next run.
- **Two seeded sets start the history.**
  - The first automated run, on 21 December 2026. It's classified as that first version of the checker saw things, so DOI redirects appear as "redirected, review required". VCAT's 404s are recorded as the domain-level outage they turned out to be.
  - The pages Claude read in Jay's Chrome on 22 December 2026, recorded with the method "browser". Those reads are also in `links-by-hand.json`.
