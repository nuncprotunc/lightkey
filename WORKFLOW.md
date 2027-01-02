# Workflow

## Commit + push after each change

Default rule for this repo: whenever a change is made, commit and push immediately (unless batching is explicitly requested, or push is blocked by authentication).

### Steps

1. `git status`
2. `git add <files>`
3. `git commit -m "<message>"`
4. `git push`

## Who is the author of a commit (24 December 2026)

Jay is the author of this project. Git keeps two names on every commit and they mean different things.

- **Author:** `Jayden Spudvilas-Powell <jay@glasscase.org>`, on every commit, including those an AI tool makes at Jay's direction.
- **Committer:** whoever pushed it. When Claude pushes, leave the workspace's own name and signature here, so GitHub can still verify the commit.
- **Last line of the message:** `Assisted-by: Claude (Anthropic)`, or the name of the tool that helped. Never `Co-Authored-By` for a tool and never a link to a session.

In a fresh copy, set it once: `git config author.name "Jayden Spudvilas-Powell"` and `git config author.email jay@glasscase.org`. `.claude/settings.json` sets the same names for Claude sessions that read it.

`scripts/check-authors.py` fails a pull request if a new commit breaks this rule. The daily and weekly jobs (Law watch, Link watch, Search watch) keep their own names.

Commits from before this rule keep the names they have. Do not rewrite the history: corrections entries and files on Zenodo point to exact commits, and pull request pages would still show the old names.

## Private-content boundary

- `/Users/jsp-16/github-projects/private` is the canonical private workspace.
- Do not move/copy JD/private study material into this public repo unless explicitly requested.
- Keep this repo limited to site/app content intended for this project.

## One order everywhere (22 December 2026)

Every menu, footer and list of guides or tools follows `site-order.json`. The three sites hold the same copy.

- **What it covers.** The header menu; the footer's columns; the three-sites strip; the page-not-found page's list; the backup menu for a browser without JavaScript; cards and lists of guides or tools; the list that search engines read; jump menus; the numbered parts of the legal notice; and lists that run by date (newest first). The same page has the same name in all of them (WCAG 3.2.3 and 3.2.4).
- **LightKey's guides go by topic:** freedom of information, then privacy, then the tribunal guide, because both topics can lead to it. A new guide joins its topic. It does not go at the end because it is new.
- **To add, rename or move something,** change `site-order.json` first, copy it to the other two sites, then fix what `python3 scripts/check-order.py` lists. It fails on every pull request until the pages agree, and it fails if a guide exists that no list shows.
- **Every page keeps a backup menu** inside the empty header: `<noscript><nav class="nav-fallback" aria-label="Site links">` with Home, the header's pages, Glossary, Corrections, Use, Privacy & Legal and the sister sites. `js/components.js` replaces it with the full header.
- **Sentences are left alone.** A list in its own order for a reason, such as the steps of a process, is named with that reason under `own_order`.
- **Never loosen the check to get past it.** `scripts/test-check-order.py` breaks each rule on purpose and proves that the check notices. If a rule is wrong, change `site-order.json` and say why.

Once a week the search watch on GlassCase compares the three sites' copies of `site-order.json`, `versions.json` and `shared-text.json`, and fails if they differ.

## Consistency for new pages and elements

Every new page or element reuses what the site already has, so the sites look and behave the same everywhere.

- Start a new page from an existing page of the same kind. Keep the shared header and footer from `js/components.js`, the fonts, and `css/style.css` with the same `?v=` as the other pages.
- Use the shared components in `css/style.css` instead of page-only styles: buttons are `.btn` with `.btn-primary` or `.btn-secondary`; pills, tags and status labels are `.pill` (with `.pill--live` for the filled version).
- Never centre pill text by nudging padding or line-height. The "Pill labels: optical centring" part of `css/style.css` (section 8) trims every pill label to its cap height and centres it. If a page really needs a new pill class, add it there.
- Use regular same-tab links within and between jayspudvilas.com, glasscase.org and lightkey.org. Keep email, phone and download links native. For a link to another website, use `target="_blank" rel="noopener noreferrer" aria-describedby="new-tab-note" title="Opens in a new tab."`. The WCAG badge in the footer is the one exception: it links to W3C's explanation in the same tab, so no arrow sits beside the logo. Each page keeps one hidden `<span id="new-tab-note" hidden>Opens in a new tab.</span>`, and `css/new-tab.css` draws the arrow from `fonts/link-mark.woff2`; the accessibility statement explains the arrow, so pages carry no visible key. Apply the same rule to links created by scripts. Markdown files are served as plain text, not as web pages, so keep reader-facing content in HTML. Run `python3 scripts/check-link-targets.py` after editing links.
- Add every new page to `sitemap.xml` and to `page-order.json` (see "The main part comes first").
- Wayfinding: visitors arrive with a situation, not a format. The home page's "Find your pathway" list and the topic hubs (`/foi/`, `/privacy/`) phrase each choice as what is happening to the reader. A topic gets a hub only when it has three or more items or items that form a sequence; until then its pathway is linked straight from the home page. Keep "Building" items out of the header: a menu link must lead somewhere. A hub routes to pathways and says nothing about the law that its pathways do not already say.
- Sources on a pathway: keep the "Checked" line and the sentence naming the Act in view, and put the list of pages in `<details class="src-more">` (styled in `css/style.css`), closed. The summary says how many pages. History of corrections goes on `/corrections/`, not in the "Checked" line.
- Menus: every site menu follows one order on all three sites: Home, then the header's pages in the header's order, then Glossary, Corrections and Use, Privacy & Legal, then the sister sites in the header's order. A site menu is the footer in `js/components.js` or any `<nav>` in a page that repeats two or more header links (the 404 page, a no-script menu), and it must hold every header link. Other links (a home-page section, a pathway, a social site) can sit anywhere. When a page is added to the header, add it to the footer, the 404 page and any no-script menu. `python3 scripts/check-link-targets.py` fails if a menu is out of order or missing a link. The header itself follows one pattern on all three sites, so a visitor can predict it: the site's own content sections first, then Position Paper (where the site has one), then Contact (where it has one), then the sister sites after the divider.
- Sitemap: `sitemap.xml` lists every page that is not marked noindex, and each `<lastmod>` is no earlier than the last change to that page. Change the date when you change a page. The same check fails if a page is missing or a date is stale.
- Hosting: Cloudflare Workers serves the site straight from this repository (`wrangler.jsonc`) and redeploys on every push to `main`. `_headers` sets the security headers on every response (HSTS, `nosniff`, `X-Frame-Options`, referrer and permissions policies). `_redirects` sends old page addresses (`/about.html`, `/legal/index.html`, `/legal`) to the clean address with a permanent 301, which search engines need; Cloudflare's own redirects for these are temporary 307s. After adding, moving or deleting a page, run `python3 scripts/redirects.py` and commit `_redirects`; `python3 scripts/redirects.py --check` fails if it is out of date. `.assetsignore` lists files that must never be served: hidden and underscore files and folders, `scripts/`, `src/`, README and WORKFLOW files. Add any new private file or folder there. Extensionless addresses serve the matching `.html` file, and a `.html` address redirects to the extensionless one, so always link without `.html`.
- **HSTS preload (31 December 2026).** `_headers` sends `Strict-Transport-Security: max-age=31536000; includeSubDomains; preload`, and the domain was submitted to the browsers' preload list at hstspreload.org that day. This is a standing commitment: every subdomain must serve HTTPS, so do not point a subdomain at a service that cannot. Do not shorten `max-age` or drop either word: the domain would fall off the list. Coming off the list on purpose takes months. The legal page says this in one paragraph under Security settings (block `security-preload` in `shared-text.json`) and in its history, so if the header ever changes, change those too.
- Content security policy: `scripts/csp.py` sets it in two places, and browsers apply both. Each page carries its own policy in a `<meta http-equiv="Content-Security-Policy">` near the top of `<head>`, with a referrer policy beside it. `_headers` sends one policy for the whole site, which also stops other sites framing these pages (`frame-ancestors`) and is left off PDFs. Never edit that line in `_headers` by hand. Both policies start from `default-src 'none'`, so anything not listed in `policy()` in `scripts/csp.py` is blocked: if a page needs a new kind of content (video, audio, a font or script from another site), add it there first. Inline scripts run only if their hash is in the policy, so after you add or edit any inline `<script>`, run `python3 scripts/csp.py` and commit the result, including `_headers`. Never use inline handlers (`onclick="…"`) or `javascript:` links: give the element `data-on-click="functionName"` (or `data-on-input`, `data-on-change`) and `js/components.js` runs that global function. `python3 scripts/csp.py --check` fails if any page's policy or `_headers` is out of date.
- Before pushing a page change, run `node scripts/check-pills.js`. It serves the site locally, checks every pill on every page in the sitemap at desktop and phone widths, and fails if any label sits more than 0.25px off centre.
- Pages about a sensitive subject turn analytics off and send no referrer: `<html data-lk-no-analytics>` and `<meta name="referrer" content="no-referrer">`. That covers the tribunal pathway and the privacy pages (`/privacy/`, After a Data Breach, Making a Privacy Complaint). Say so on the legal page for any new one.
- In the legal tables, a `.legal-what` line is laid out as a grid, so a `<code>` or link placed straight inside it lands in the label column. Wrap the whole line in one inner `<span>` when it holds any tag.
- A link that opens the tribunal pathway on a kind of case carries it after the `#` (`/pathways/going-to-a-tribunal/?s=vic#case-privacy`), never as `?case=`. A browser sends the query string to the host with the page request and does not send the part after `#`. `js/tribunal-cases.js` reads it and removes it from the address. It still reads `?case=` so links shared before 21 December 2026 work. `check-privacy-facts.py` fails on a `?case=` link, and `check-tribunal-cases.js` follows each link on a real local server and fails if any request names the case. The notice makes no promise about browser history.
- `scripts/csp.py` writes one referrer instruction on each page: `no-referrer` when `<html>` carries `data-lk-no-analytics`, and `strict-origin-when-cross-origin` otherwise.
- On the tribunal pathway, the kind-of-case notes live in the page: a `.trb-route` callout before the steps (where a case starts, when that is not always the tribunal), `.trb-case-note` notes inside the steps and a `.trb-case-sum` line naming those steps, each wrapped in `data-s` (state) and `data-c` (topic). CSS shows them, so they work without JavaScript. The topic is never saved or put in the address. Every callout ends with a `.trb-route__steps` line saying which cases the steps cover. Where no route reaches the tribunal (Tasmanian renting; South Australian, Tasmanian and ACT privacy complaints), a rule in `css/tribunal-cases.css` hides the tribunal's own sections. Other pathways open a topic with `?case=<topic>` (the FOI hub and review pathway use `government`, the privacy pages use `privacy`); the script tidies it out of the address. After changing them, run `node scripts/check-tribunal-cases.js`, then `node scripts/build-print.js` (see Printing a pathway).


## A check must never pass by hiding its failure (22 December 2026)

**Standing rule (Jay, 22 December 2026).** From 10 to 22 December 2026 the job that sends the sitemap to Google showed a green tick 45 times on three sites. Google had refused every one. The job had been told to treat the refusal as a warning, and nobody went back to it.

- **A refusal is a failure.** A job goes red when the thing it exists to do did not happen. Never turn an error into a warning to clear a red tick: fix the cause, or leave it red.
- **Prove the result, not the setup.** Where the other side keeps a record, read it before and after: the record has to change because of what was just done. A recent time is not proof, because it could belong to an earlier run (GPT found this hole in the first version of the fix, 22 December 2026). `scripts/submit-sitemap.py` compares Google's record from just before the submission with the one after it, on Google's own clock. A file that exists, or a job that ran, is not proof.
- **An early finish needs its reason.** `scripts/check-jobs.py` fails on `exit 0`, `|| true`, `continue-on-error`, `set +e` and `::warning` in a workflow unless the line above says `# may pass:` and why. It runs on every pull request.
- **Test the refusals.** `scripts/test-submit-sitemap.py` tries every kind of answer Google can give. A new job that talks to an outside service gets the same.
- **A check that needs history gets history.** `scripts/check-dates.py` compares pages with their past versions, so it stops if the copy it is given has only the latest commit, or if a git command fails. An empty answer is never read as "nothing changed". Any job that runs it sets `fetch-depth: 0`.
- **Save what is proved, separately from what is not.** `scripts/save-law-watch.py` saves the day's readings and lights first, in a commit of their own, and only if nothing else on the pages has changed. Notices that have ended, and the dates that move with them, are a second commit, saved only if every page date passes. If one fails, the pages go back as they were and the job goes red: a failed check can never publish a page change. `scripts/test-save-law-watch.py` tests both.
- **The law watch keeps five results apart:** read, changed, not read, checked by hand and overdue. A reading that worked is saved whatever else fails. A failed reading never moves the date of the last good one. A failed reading or a changed law opens the issue "Law watch: needs a person" the same day, long before the seven days after which the light turns amber. The light is never green when nobody can confirm it, including when the file of readings cannot be loaded. `scripts/test-law-watch.py` and `scripts/test-law-light.js` test all of this.
- **A promise in a notice needs a test of what happens.** From 21 to 22 December 2026 the notices said the page-not-found page does not pass its address on. On GlassCase and jayspudvilas.com it did, because the instruction in the page was the ordinary one. `scripts/check-404.js` opens missing addresses in a real browser and reads the headers that go out, including after a click on Home. It runs on every pull request. After any change to `404.html` is live, run it on the live site too: `node scripts/check-404.js https://...`. The instruction comes first in the head, before anything loads. It cannot be sent as a response header for missing addresses only: the hosting sets headers by address, not by result.
- **Analytics gets as little as it can.** `js/consent-gate.js` gives Google each page's address with nothing after it, and only the name of the website a visitor came from. `scripts/check-analytics.js` loads the site with Google's real script, stops every transmission before it leaves and reads it. It covers analytics accepted, declined, not decided and accepted later; a missing address followed by Home, a footer link, another website, Back, Forward and Reload; and real pages opened with something private in the address. It fails if a made-up secret appears anywhere. Run it on the live site after any change to analytics or to `404.html`. Test with made-up secrets only.
- **Say what is known.** The sitemap job reports accepted, confirmed, pending and processed, and never one as another. After that, a page can be crawled, indexed and shown in searches: three more things, each with its own evidence. Report the one that was checked.
- **A step only a person can do is not done until it is done.** Say so plainly at the time, and keep it on the open list.

## Every content change is a design change

**Standing rule (Jay, 21 December 2026):** Every content change is potentially a design change. Whenever text is added, removed or materially altered, inspect the complete affected section in its rendered context at desktop and mobile widths. Reconsider its composition, hierarchy, spacing and relationship to neighbouring elements before accepting the change.

Why this rule exists: each sentence added to the privacy pathways during the legal reviews was right on its own, and together they degraded the pages. Three notes were stacked above a state picker; a one-line section wrapped into two stranded lines; a help card floated beside a heading. Nobody looked at the section as a whole after the text changed.

How to follow it:

- **Look at the section, not the sentence.** After any change of words, open the page at about 1280px and 390px, in both themes, and look at the whole section the words sit in, and the ones above and below it.
- **Ask whether it still reads as one composition.** Is the main thing to do the most prominent? Is supplementary text set apart from it? Is the text a sensible width for the space? Has anything been left stranded, squeezed or floating?
- **Redesign when the content has outgrown the layout.** Do not append. If a block now holds a question, an instruction and two exceptions, give each its own place (see the text above the state picker in `css/jurisdictions.css`).
- **Run the checks, then look again.** `node scripts/check-fit.js` (overflow, cut-off text, split phone numbers, over-long lines, stranded last lines), `node scripts/check-spacing.js` (breathing space), `node scripts/check-widths.js`, `node scripts/check-pathway-parts.js` and `node scripts/check-a11y.js`. They find candidates. They do not judge whether a section looks composed: a person still looks.
- **Leave breathing space.** Text never sits within 10px of a line that separates it from the next block (a heading may sit 6px above its own underline). A box (a note, a callout, a card) keeps 11px clear of what is around it, or 8px under the heading that introduces it. A set of choices (the state picker, view buttons) keeps 24px clear of the text above it, unless that text is its own question. Two items never share a box with only a bare `<br>` between them: give each its own line block or paragraph (`span.lk-line`: on screen they get 8px between them, on paper they stay tight). `node scripts/check-spacing.js` fails on each of these at 390, 768 and 1280px, with every fold open and every state chosen. Mark a deliberate exception with `data-spacing-ok` (a paper-form grid, the tags under a display title) and say why in the commit. Added 21 December 2026, after Jay found text crowding a table rule, two items jammed into one box and the state picker crowding the notes above it.
- **Every page people act on ends the same way, and shows its currency at the top.** Under the title: the DOI and the day the page was checked (LightKey: `Checked …` beside the DOI; GlassCase: version, DOI and `Checked …` or `Updated …`). At the end: the version history (what changed in each version, in a fold), then the last updated date, how to cite it and the licence or ORCID, then how to tell us something is wrong. When a new pathway or tool is added, copy this top and end from an existing one. Added 21 December 2026, after Jay found the endings of the pathways did not match.
- **The law-watch light.** Pages listed in `currency.json` show, beside their checked date, whether a law they rely on has a newer version (`scripts/law-watch.py`; the job `.github/workflows/law-watch.yml` reads the registers each day and commits `law-status.json` and any page whose light changed). It also runs when a release changes `currency.json` or `sources.json`, so a law added that day does not leave its light at “We could not confirm”. Green never means accurate: only that no watched law has changed. When a page is checked again, change its checked date and run `python3 scripts/law-watch.py --write`. When a reading finds a page wrong, add an issue to `currency.json` (the page turns red) and remove it when the fix is live. Do not try to get round a register that turns automated readers away (NSW and the ACT do): those places show the date with no light. Added 21 December 2026.
- **A release that adds a law: read it once before the merge.** Run `python3 scripts/law-watch.py --read`, see that every new law was read, then put `law-status.json` back (`git checkout law-status.json`). On 28 December 2026 a set of Northern Territory rules went live that the watch could not read, because that register labels rules differently from Acts. The light was amber, as it should be, but the daily job failed until the reader was fixed.
- **Text rules that hold everywhere.** Running text fills its section, table or box: do not hold a paragraph to a narrow column to shorten its lines (decided 7 December 2026, after a reading-width change was tried and undone; see "Tables, lists and grids"). Relaxed reading is the mode that keeps every line to 80 characters. `node scripts/check-fit.js --long` lists where lines pass about 110 characters, for information. Short display copy (headings, ledes, card text, notes) uses `text-wrap: balance`; running text uses `text-wrap: pretty`. A phone number never splits (`a[href^="tel:"]` is `nowrap`) and is written one way across the site, the way its owner writes it (OVIC: 1300 00 6842). A short dated phrase in a notice is wrapped in `<span class="lk-nb">` so the date stays whole. Punctuation right after a no-wrap run goes inside it: `<span class="lk-nb"><a href="tel:131450">131 450</a>.</span>`, and `<span class="lk-nb">Checked 8&nbsp;December 2026,</span>`. Left outside, the comma or full stop can start the next line, because the site lets a long word break anywhere. `check-fit.js` fails on it on screen, and print rule 14 fails on it in a PDF.
- **A presentation-only change needs no new version.** It still needs the PDFs rebuilt if a printed part changed.

## The main part comes first (22 December 2026)

**Standing rule (Jay, 22 December 2026):** Every page gets a reader to its main part quickly on a phone. The main part is what the page is for: the worksheet, the first step, the search box, the list, the essay. The aim is within **one phone screen** (390 × 844px). The limit is **one and a half**. It applies to every new page and every change that adds something above the main part. Added after Jay found the Consideration Matrix worksheet seven phone screens down, under 743 words.

- **Name the main part before laying the page out.** Add the page to `page-order.json` with `main` (how to find that part) and `what` (its name in plain words). If the main part is hard to name, the page is trying to do too much.
- **Only four things may come before it:** the title, a sentence or two on what the page is, a warning the reader needs before they act (a deadline, a cost, a risk), and a choice that changes what they see (such as the state picker). Keep each one short.
- **Everything else comes after it:** how it was made, who made it, definitions, policy, limits, sources, related pages and version history. If it has to be near the top, fold it or link to it.
- **Order it in the page, never with CSS.** `order`, `row-reverse` and absolute positioning move what people see but not what a keyboard or screen reader follows. Three LightKey pathways did this: on a phone, Tab went to step 7 and then jumped about 1,400px back up (WCAG 1.3.2 and 2.4.3, both Level A).
- **Never bury a warning to win a number.** A deadline someone could miss stays above the steps, even if the steps start lower.
- **An exception needs a reason.** A page that cannot meet the limit gets its own `max` and a `why` in `page-order.json`. Move, fold or shorten first. Never raise a limit just to make the check pass.
- **Check it:** `node scripts/check-depth.js` measures every page in the sitemap and fails if one is over its limit, is missing from `page-order.json`, or jumps back up for a keyboard. `--list` prints every figure: run it before and after a change of order and put both in the pull request. It also runs on GitHub on every pull request. It measures distance, not whether the right thing comes first: a person judges that.

## One design for every pathway

Every pathway page is built from the same parts, styled once in `css/pathway.css`: the version label, title, opening paragraph, notice, the "View as" switch with the print button, the legend, the tiles, the steps, the step numbers and the kind tags. Before 21 December 2026 each pathway page carried a private copy of these styles in its own `<style>` block, and the copies drifted (pill tags and "01" on one page, capitals and "1" on another).

- **Change a shared part in `css/pathway.css`, once.** A pathway page's own `<style>` block holds only what no other pathway has (the tribunal page's state buttons and map; Making an FOI Request's supporting cards and the rules its printed page is built on).
- **Class names.** The tribunal page uses the prefix `trb-` and the others `rv-` for the same parts, so each shared rule names both (`:is(.rv-step, .trb-step)`). Making an FOI Request uses the `rv-` step markup on screen and keeps its older `foi-` tiles for its printed page only.
- **The parts, as designed.** Step numbers are plain (1, 2, 3) in an arch filled with the step's colour, large beside a step and small on a tile. A step with no kind (`s-process`) has a plain arch and no tag. The kind tag is the legend's square key and the word, in sentence case: no pill, no capitals. The legend reads Right, Decision, Timeline, Keystone, in that order, on every pathway and on the homepage. The keystone step has a tinted ground and a keystone-coloured title in both views. Controls are pills: "View as" [Tiles | Step-by-step] [Print this pathway] on one row (`js/pathway-views.js` builds the switch and the tiles from the steps, and brings the print button into the row).
- **Layout.** On a wide screen the heading, intro, controls and legend run the full width, and the side card (regulator, tribunal or IDCARE) starts level with step 1. On a phone the side card comes first on the pages where it shows the chosen place; on After a Data Breach it follows the steps.
- **Check.** `node scripts/check-pathway-parts.js` opens every pathway page in both themes, at 1280px and 390px, in both views, and fails if a shared part's type, colour, edge or spacing differs from the same part on another pathway, if the legend differs, or if a step number is not plain. Run it after any change to a pathway page or its styles.
- **Intentional exceptions.** Making an FOI Request shows the chosen government's facts in a card above the pathway, where the other pages have a side card: its steps are the same for every government, so the facts are not tied to a step. Its printed page shows tiles; the others print steps. The tribunal page's state buttons have no federal choice.
- **A new pathway page** links `css/pathway.css`, uses the `rv-` markup (copy Challenging an FOI Decision or run the generator) and adds no copy of a shared rule.

## The mark

LightKey's mark is a lit doorway: a round stone arch with a copper keystone (the keyhole cut through it), a ledge where the arch springs, a base under each pier, warm light inside and a teal threshold. The gaps between the stones are real gaps, so it sits on any ground. Below about 48px the simple version is used: the same outline without joints or keyhole.

- `scripts/build-logos.py` draws it and writes `new-logos/` (the full, dark and simple marks, and the icon, circle and wordmark files) and `favicon.svg`. Then `node scripts/build-brand-images.js` renders the PNG favicons and `og-image.png`.
- The pages carry their own copies of the drawing: `index.html`, `404.html` and `position/` (full, with the `lk-m-*` classes that `css/style.css` recolours in dark mode), `js/components.js` (simple in the header, full in its dark colours in the footer, and the family badge), and the printed header on each pathway (simple). GlassCase carries it too, in `index.html` (its card for LightKey) and `js/components.js` (the family badge). When the mark changes, change all of them, then run `node scripts/build-print.js` and `node scripts/build-position-pdf.js`.
- Version the favicon and `og-image.png` links when they change, so browsers and link previews fetch the new ones.

## Printing a pathway

A pathway prints on one sheet when it can be read on one, and otherwise on the fewest full sheets. No printed text is smaller than 8pt. Paper is always light, even when the screen uses the dark theme.

- Each pathway page links `/css/pathway-print.css` with `media="print"` and loads `/js/pathway-print.js`. The stylesheet holds the whole printed layout. Paper is light by the stylesheets alone (the dark theme is kept to `@media screen` in `style.css`, and `pathway-print.css` puts the light colours back), so the script leaves the screen's theme alone and the page behind the print dialog stays as the reader had it. Only in Safari, and on iPhone and iPad, does it still turn the dark theme off while printing, because an iPhone has printed the dark theme regardless. `scripts/check-print-theme.js` checks both on every page: the screen does not change while a page prints, and paper comes out the same from the dark theme as from the light one. Any new dark-theme rule goes inside `@media screen`. The script also writes the page's address with the chosen state into the printed header, and in Safari (Mac, iPhone and iPad) makes the print button open that state's PDF, because Safari ignores some print rules. It measures nothing: an iPhone can capture the page while a script is still changing it.
- Each pathway page has the printed header (`.lk-print-head`, hidden on screen) as the first thing in `<body>`, and a "Print this pathway" button (`.lk-print-btn` with `data-lk-print`).
- A new pathway reuses these. Its printed layout goes in `css/pathway-print.css`, next to the others, and it is added to `PAGES` in `scripts/build-print.js`.
- At scale 1 the smallest printed text is 7.5pt. Keep it that way: a smaller size in `css/pathway-print.css` lowers how far everything else can shrink.
- After changing a pathway's text or its print styles, run `node scripts/build-print.js` (about 25 minutes). For every state and kind of case it measures, in Chromium on A4 and US Letter, the scale that fits one sheet with no text under 8pt, or the fewest full sheets otherwise. It writes those scales into the print-scale block of `css/pathway-print.css`, with the direction Chrome, Edge and Firefox should print, and rewrites the Safari PDFs in `print/<pathway>/`. Commit both. Every print it makes is checked against the rules in `scripts/print-rules.js`, and the build fails if one breaks any of them: no more sheets than planned, no text under 8pt, light paper in dark mode, no card split across sheets, "Agreed?" on the same sheet as its step, no heading left at the foot of a sheet, a last sheet at least a quarter full, a running head on every sheet after the first, page numbers on any pathway that can take two sheets, the state in the printed address, a tagged PDF that says its language, and every run of text at 7:1 or better against what is behind it (4.5:1 for large text). Add a rule there when a new kind of mistake turns up. `node scripts/build-print.js --check` checks the scales without writing anything, and `--only=vic-renting` rebuilds the matching choices only.
- **The paper must carry what the page tells the reader.** Someone may have only the sheet. Run `node scripts/print-parity.js` as well: the build checks how a sheet looks, not what it leaves out. Until 28 December 2026 no Making an FOI Request sheet gave the time limits for a review, and nobody had noticed.
- Contrast is measured twice, because the web page and the paper can disagree: a print stylesheet can change a background and leave its text colour behind, and a theme can fail to take. The build checks the colours each page prints with, then runs `scripts/pdf-contrast.py`, which reads the text colour and the pixels behind it from the finished PDFs. It needs Python with PyMuPDF (`pip install pymupdf`); without it the build fails and says so. With no arguments it measures every PDF in `print/` and `position/`.
- After changing `position/index.html`, its styles or the mark, run `node scripts/build-position-pdf.js`. It prints the paper twice from the page itself, in the site's light theme and its real dark theme, then checks both PDFs: every run of text at AAA contrast (measured from the PDF), tagged with its language for screen readers, and the same words in light and dark. Never make the dark paper by laying dark colours over the light page: that changed the backgrounds and left dark inks on them, as low as 1.4:1.

## Corrections

The public rule is on `/corrections/` and in `/legal/` section 3.

- **Fix the page.** A pathway always shows the rule as it is now.
- **List it on `/corrections/`** if the mistake could have changed what someone did: a wrong time
  limit, fee, form, step or contact detail. Newest first, with the date and a link to the commit.
  Say what was wrong in plain words. Do not restate the rule there: the pathway is the one place
  for the rule.
- **Do not list** clearer wording or a repaired link.
- **Copies.** Fix the text on this site (the canonical copy). A fix that changes a deposited file
  (a pathway PDF, the position paper) goes out as a new Zenodo version (see "Releasing a new
  version"). Every other copy (a LinkedIn or Bluesky post, a page on another site) gets one dated
  line that links to `/corrections/`, and nothing else: no rewrite, no second note.
- **A rule change is an update, not a correction.** Change the page and its "Checked" date.
- Keep the page at the reading level of the pathways (WCAG 3.1.5).

## Versions

- `versions.json` is the one list of current versions and DOIs for all three sites. The master is the copy in the GlassCase repo (served at glasscase.org/versions.json); LightKey and jayspudvilas.com keep identical copies.
- `versions.json` also holds each work's title, APA title, document type, citation year, first-release date, summary and live address. `python3 scripts/publish-text.py --write` writes everything that repeats them: version labels in `data-version` elements and in the item's own title, meta tags and JSON-LD, every `data-cite="apa"`/`"aglc"` citation, every `data-summary` line on the Work page, README lines that name the item, and (on GlassCase) `PUBLISHING.md`, the text to paste into Zenodo, LinkedIn and ORCID. Without `--write` it checks, and `check-versions.py` runs that check too.
- To release a new version: change it in `versions.json` on GlassCase, copy the file to the other two sites, run `python3 scripts/publish-text.py --write` on all three, then `python3 scripts/check-versions.py` on all three and fix what it still lists (usually a PDF to rebuild).
- Every version number in a page must sit inside an element marked `data-version="ITEM"` (it states the current version; the check compares it with the list), `data-version-history` (a past version, a dated update box, a correction note or a corrections page) or `data-version-ignore` (not one of ours: WCAG 2.2, a book edition, a glossary example). An unmarked version number fails the check, so a new mention cannot slip through.
- A page that belongs to an item (its home page in `versions.json`) may name only that item's current version in its title, meta tags and JSON-LD.
- Every Zenodo DOI on the site must be an all-versions DOI in the list.

### Releasing a new version: every place to change

Do these in order, for every release (a corrections release such as Alpha 0.1.1 included). Tick each one off.

1. **`versions.json`.** Change `version` (and `year`, if the release falls in a new year) in the GlassCase master and copy the file to LightKey and jayspudvilas.com.
2. **Pages.** Run `python3 scripts/publish-text.py --write` on all three sites. It sets the version labels, the item's title and meta tags, every "Cite as" line, the Work page citations and summaries, the README lines and `PUBLISHING.md` from `versions.json`. Then run `python3 scripts/check-versions.py` on all three and fix what it still lists.
3. **What the check cannot see.** Search all three repos for the old version and change by hand the feedback email subjects, where the version is URL-encoded (`Alpha%200.2`).
4. **Printouts.** For a pathway, run `node scripts/build-print.js --only=<pathway>` and then `python3 scripts/pdf-contrast.py print/<pathway>/*.pdf`. Every PDF must name the new version. The build points every link to another LightKey page at lightkey.org and fails if one leads to the address the pages were served from while printing (rule 13 in `scripts/print-rules.js`). Bump `pathway-print.css?v=` if the scales changed.
5. **Corrections.** If the release fixes mistakes, list them on `/corrections/` under the rules in "Corrections" above. Name the version that carries the fixes and link to its Zenodo record page (`zenodo.org/records/<id>`). A version DOI fails the version check, which allows only all-versions DOIs.
6. **Dates.** For every page that changed, set the "Last updated" line on the page (the corrections page included), its JSON-LD `dateModified`, and its `lastmod` in the sitemap. Change a "Checked" date only if the page was checked against its sources again. `python3 scripts/check-dates.py` finds any date older than the page's last change of text, and `--fix` sets them. It also runs on GitHub for every pull request. Mark a new "Last updated" line with `data-updated="self"`, or `data-updated="/page"` when it gives another page's date (a card on an index).
7. **Publish the sites.** Commit, open a PR and merge on each site that changed, then check the live pages.
8. **Zenodo.** Open the item's latest record and select **New version**. Old files do not carry over.
   - **Files.** Upload the new files, named the way that record already names them:
     - Challenging an FOI Decision: `act.pdf` … `wa.pdf` plus `README.txt`;
     - Making an FOI Request: `LightKey_FOI_Pathway_Alpha_<version>_<JX>.pdf`;
     - Going to a Tribunal: the PDFs for each state and topic plus `README.txt`.
   - **README.txt.** Update the version, the date, the commit, the "Checked" sentence, a "What changed" section and the citation.
   - **Form fields.** Copy **Title** and **Version** from the item's section of `PUBLISHING.md` (glasscase repo) and set **Publication date** (the release date).
   - **Description.** The first paragraph is in `PUBLISHING.md`. Update the "Checked" date and add a "Changes in Alpha x.y.z" paragraph with a link to `/corrections/`.
   - **Before you publish.** Check that the licence (CC BY 4.0), the author and the related works carried over.
   - **Publish.** Files cannot be changed after that. The all-versions DOI on the sites stays the same and now opens the new version.
9. **ORCID and LinkedIn: nothing to change.** Their entries carry no version number, are dated by first release and link to the all-versions DOI, so a new version needs no edit. This covers ORCID Works, LinkedIn Publications, the "Selected work" lines in the GlassCase® Founder Experience entry and the "Available tools" list in the GlassCase page About. Change them only for a new work, a new title or a new description, and then copy the entry from `PUBLISHING.md`. ORCID auto-update through DataCite stays off: it would add a separate entry for every version DOI.
10. **Zenodo is not linked to GitHub.** Zenodo's GitHub link archives a whole repository as one record, and the GlassCase repo holds four works, so new versions are deposited by hand (step 8) from `PUBLISHING.md`.

    Publications loads further down the profile page, so open `linkedin.com/in/jayspudvilas/details/publications/` rather than reading the main profile. Turn **Notify network** off before saving an Experience edit.
11. **Zenodo upload pack.** `python3 scripts/reconcile-publications.py --apply` in the glasscase repository builds it: the files named the way the record names them, `README.txt` and the "what changed" text (kept in glasscase, `release/changes/<item>.md`). If Jay is uploading by hand, give him a zip of the pack and these steps.
12. **Reconcile.** Before and after a release, run `python3 scripts/reconcile-publications.py --dry-run` in the glasscase repository (or the "Reconcile publications (dry run)" job on GitHub, which has the internet access it needs). It reports what the release has left out of step: the version and files on Zenodo, DOIs, ORCID, the three sites, text changed with no new version, and LinkedIn entries to check. It never publishes. See glasscase `WORKFLOW.md`, "Reconciling a release: one command".

## Folding secondary material

Most readers skip references, source lists, citation lists, methodology detail and the detail of version changes. Keep them, but fold them so they don't push the main content down: use `details.src-more` (with `src-more__show` / `src-more__hide` spans in the summary). Keep in view what a reader needs to trust the page: the current version and its caveats (the "An early version" status line and its limits), when the information was last checked, and any limitation that changes how to use the tool. A fold's summary says what is inside and how many ("Show the 9 sources"). Where a section prints, its folds print open: the print styles hide the summary and show the contents.

## Tables, lists and grids

The same rules hold on GlassCase, LightKey and jayspudvilas.com. A shared
block in each site's `css/style.css` does the work, so a new table or list
needs no styles of its own.

- **Full width.** Every table, list, card grid and reference list fills the
  full width of the column it sits in. Never give one its own `max-width`.
- **One construction.** A heavy rule opens a list or table and means only
  that: "a list starts here". A light rule sits under every row. Prose
  sections and feature blocks get no opening rule: a heading and the space
  above it are enough. Colour does not replace the rule: a special item is
  marked with its pill, not a coloured rule.
- **One rule per edge.** When a list or table starts a section, the
  section's heavy rule is its opening rule, so the list drops its own. When
  another heavy rule follows (the next section, or the edge of a fold), the
  last row drops its light rule. Two lines never stack with nothing between.
- **One label column.** Every label-and-value list uses `--kv-label` (180px).
  On phones the label sits above the value.
- **Text reaches the edge.** Running text (any sentence that wraps) runs to
  the right edge of its section, table, box or fold. Never give it its own
  `max-width`, and never use `text-wrap: balance` on it: balance breaks a
  paragraph into short, even lines with half the page empty beside them.
  Balance is for headings and labels. This is a design rule, not an
  accessibility one. The 80-character limit belongs to Relaxed reading, below.
- **Relaxed reading.** It narrows text inside tables, boxes and sections to
  `--measure` too, so no line passes 80 characters there. That setting is how
  the sites meet WCAG 1.4.8, which allows a mechanism the reader chooses.
- **Check.** `node scripts/check-widths.js` opens every page with its folds
  open, at desktop and phone widths, and lists any table, list or grid that
  ends short of its column, any ruled row shorter than its list, and any
  table, box or fold whose text has been given its own narrower width.

## Footer and logs

- **Footer.** The same on all three sites: contact block; then three short
  columns (Site = the header's pages; More = Glossary, Corrections, Use,
  Privacy & Legal, Cookie Settings; Elsewhere = social links, or Pathways on
  LightKey); then the three-sites strip with "Back to top"; then the legal
  lines. Keep each column to six links or fewer. On phones the mark is hidden
  and the columns sit two across.
- **Logs.** Corrections and version histories are one row per item: the date
  (or version) as the label, a one-line summary, and the detail folded under
  "Show the N fixes". A link to a row opens its fold (js/folds.js).
- **Legal pages.** Each numbered section folds behind its heading and runs
  the full width of the page, like the "At a glance" box above it.

## Statutory fidelity (every statement of law)

Plain English may simplify the wording of a provision, never its legal
effect. Before a statement of law goes on a page, check it in this order:

1. **Provision.** The exact Act, section, subsection and paragraph.
2. **Operation.** Who holds the power or duty, what triggers it, and the
   conditions on it. Keep "must" and "may" apart.
3. **Meaning.** Read the text in context and with its purpose, not one
   word on its own.
4. **Plain English.** Say what it means without dropping a condition,
   exception, time-limit rule or limit on review.
5. **Consequence.** What the reader can expect, what is discretionary, and
   what they must check for themselves.
6. **Currency.** Check amendments, commencement and transitional provisions
   against the authorised text (Federal Register of Legislation or the
   state's own register), not only AustLII.
7. **The regulator's page is not the provision.** A regulator's plain-English
   page can lag the Act, or be an old copy. In December 2026 two were caught
   before publication: a Queensland page still describing the pre-July 2025
   rule on when a privacy complaint can go to the OIC, and an OAIC page still
   describing ACT privacy complaints the OAIC stopped handling on 1 July 2024.
   For every time limit, gate ("you must first…") and regulator named on a
   page, read the section itself, and confirm who the regulator is today.

Then do the second look in [REVIEW.md](REVIEW.md). It asks what a person in
trouble would do after reading the page, which the steps above do not.

Pages explain how a process generally works. They never apply the law to a
reader's own facts or tell a reader what to do in their own case. If a
statement of law turns out to be wrong in a way that could change what a
reader did, it goes on the corrections page with the date.

## Citing cases and law (22 December 2026)

The house style is the *Australian Guide to Legal Citation*, 4th edition (AGLC4). It applies to the position paper. **The pathways are not a law journal:** they link to the Act, the form or the regulator in plain words, and give the full citation only in the source list. Do not add cases to a pathway unless a reader needs one to act.

- **Read the judgment before citing a paragraph.** Never take a page or paragraph from memory, a search result or an automated summary. If a page cannot be confirmed, leave it out and record it under `unresolved` in `citations.json`.
- **The authorised report comes first.** Cite the Commonwealth Law Reports (CLR) or Federal Court Reports (FCR) where the case is reported, not the court's own number (`[2013] HCA 18`). Use the court's number only for a case that is not reported.
- **Give the page, then the paragraph:** `(2013) 249 CLR 332, 364 [68] (Hayne, Kiefel and Bell JJ)`. For a case that is not reported, the paragraph alone is enough.
- **Every case is in `citations.json` once.** Add a new case there first, with what was read and when. The copy in the glasscase repository is the master: copy the file to the other two sites when it changes.
- **The title is the link.** Web addresses show only on paper, after the citation.
- **Case names and Acts are in italics.** The jurisdiction after an Act, such as (Cth), is not. Bills are not in italics.
- **Leave alone** submissions as they were lodged, titles as they were published, and correction notes that repeat what was first printed. Education research on jayspudvilas.com stays in APA 7.
- **A fifth edition of the guide is coming, with no date announced.** When it is published, change the parts in `citations.json` and make one pass over the pages. Do not guess at its rules.
- **Check it:** `python3 scripts/check-citations.py` compares every citation with the register: the year, volume, report, first page, case name, paragraph and page. It runs on GitHub with the other checks. Passing means the citations are consistent. It never means that a case supports the point, or that a lawyer has reviewed the page.

## Privacy notice and practice

The legal page must describe what the site actually does. Check both together whenever either changes.

- **Email authentication.** jayspudvilas.com and glasscase.org publish SPF (Google only), DKIM (Google Workspace, selector "google") and DMARC at p=quarantine, with reports to Cloudflare DMARC Management; lightkey.org sends no email (SPF -all, DMARC p=reject). A test from jay@glasscase.org passed SPF, DKIM and DMARC with both aligned on 11 Dec 2026. The "email-checks" block in `shared-text.json` says fakes are put in spam: if DMARC moves to p=reject, change it to say they are refused. Any new service that sends email as one of these domains must be added to SPF and sign with DKIM first, or its mail will go to spam.
- **Facts check.** `python3 scripts/check-privacy-facts.py` fails if the notice's list of what is saved in the browser (the fold "The technical details of what is saved", rows marked `data-store` and `data-key`) does not match what the site's scripts save, or if the cookie lifetime in the notice is not the one `js/consent-gate.js` sets (`cookie_expires`, 60 days). Run it after any change to a script that uses `localStorage`, `sessionStorage` or cookies, and after any change to the notice.
- **Cookie lifetime is not data retention.** The cookies are set to expire 60 days after the last visit (a number of days in `js/consent-gate.js`). Google Analytics keeps visit details for 2 months (a setting in the property) and deletes them in a monthly clean-up. Totals in standard reports are kept longer. Keep the three apart in the notice.
- **A summary must agree with its detail.** The picture at the top of the privacy section, the table and the paragraphs under them describe the same facts. When one changes, read the other two. (On 21 December 2026 the picture said the place you pick is "never sent" while the detail said it goes into the page address.)
- **History of changes to this page.** The notice has a fold "History of changes to this page" under "Changes to this notice". Add a dated row for every material change, newest first, and tag it as a change to what we do or to what we say. Use the Australian date the change went live.
- **Yearly complaints report (2 January 2027).** The notice promises a report each January on complaints from the year before, even if there were none. Each report is one paragraph under that promise in "How to complain", marked `data-complaints-year="2026"` with its own year, newest first. It gives the year, how many complaints there were, what they concerned and what changed, with no names or identifying details. The count comes from the person who reads the mail, not from an automated search of it. Add a history row when a report goes up. `check-privacy-facts.py` allows the whole of January and fails from 1 February if the report for the year before is missing. It cannot tell whether a count is right.
- **Every "Last updated" date needs its entry.** A page that shows "Last updated" must show, in its own history, a change with the same date: the legal page in "History of changes to this page", a guide in "What changed", the corrections page in its list. This covers small changes too, such as a renamed label. `scripts/check-updated-shown.py` fails the pull request when the date and the newest entry differ, when the text changed and no entry was added, or when a published entry was reworded or removed. The date of the last accessibility tests and the law-watch light are written by machines and do not move "Last updated".
- **Shared wording.** Paragraphs that say the same thing on all three sites (analytics, security grades, automated decisions, your rights, changes to the notice and the cookie-settings paragraph) are marked `data-shared="KEY"` and come from `shared-text.json`. The GlassCase copy is the master; each site keeps an identical copy. Change a block there, copy the file to the other two sites and run `python3 scripts/publish-text.py --write` on all three. Each site's line in that file sets its words for {We}, {Site}, {email} and so on (jayspudvilas.com writes "I", "me" and "my"). A paragraph that should differ between sites is left unmarked and edited on its page. `check-versions.py` fails if a marked paragraph or a copy of the file is out of step.

- **Before consent:** no third-party request, no cookie and nothing in browser storage. Settings are saved only when someone picks one.
- **Analytics:** `js/consent-gate.js` sets Google consent mode (ad storage, ad user data and ad personalisation denied) and `allow_google_signals: false`, `allow_ad_personalization_signals: false`. Keep them.
- **Google Analytics admin:** keep the GA4 property matching the settings listed under **Analytics review** below. If a setting changes, update the legal page's Google Analytics row and retention sentence the same day.
- **Typed text never goes in the address.** Search and filter boxes may put a chosen filter (a letter, a type, a state) in the address, never the words someone types: Google Analytics records page addresses.
- **Privacy Act coverage** (last reviewed 7 Dec 2026): the legal page gives a dated view that the Act does not cover the site, on two separate grounds. Review each on its own facts: (a) the site is not run in the course of a business (section 7B(1)). This is a question of substance: selling nothing does not settle it, and a site that is also a professional portfolio or a public project may be part of a business; (b) if it is a business, the person who runs it is a small business operator (section 6D). This turns on that person's annual turnover from all the business they carry on, not on what the site earns, and on the exceptions in sections 6D and 6E. Review each December, and before any of these: selling anything or taking payment; income, clients or staff tied to the project; turnover nearing $3 million; collecting health information; giving or getting personal information in return for a benefit (lists, sponsorship, data sharing); a government contract; a change to the small-business exemption (check the OAIC small business page). Change the date in the notice at each review. The commitments in the notice hold whatever the answer.
- **Readers under 18 (31 December 2026).** The site does not ask anyone's age, so every visitor gets the same protections. The legal page's part "If you are under 18" says so in words for a reader aged about 10 to 12: the blocks `young-read`, `young-analytics`, `young-write`, `young-ask` and `young-code` in `shared-text.json`, plus one unmarked sentence about who this site is written for. It replaced the sentence "not directed at children under 16". The *Privacy (Children's Online Privacy) Code 2026* (Cth) starts on 10 December 2027. It binds only APP entities (*Privacy Act 1988* (Cth) s 26GC(5)) and cannot cover what an individual does outside a business (ss 26GC(4), 7B(1)), so the Privacy Act coverage view above decides whether it applies. The site uses the Code as a guide and does not claim to meet it. Review this each December with the Privacy Act coverage, and whenever the site starts to collect anything new.
- **An acceptance of analytics lasts 12 months (31 December 2026).** `js/consent-gate.js` saves `accepted:<set-up date>:<day accepted>` and stops counting the acceptance a year on from that day: nothing loads, the Google Analytics cookies are removed and the banner asks again, saying that the previous choice has expired. It names no length of time, because an older save does not record when it was given. A save from before this change carries no day and is counted from the set-up date. A decline has no end. A page listed in `privacy-protected.json` never shows the banner by itself (`"banner": "only on request"`); Cookie Settings still brings it up. `scripts/check-consent-expiry.js` proves all of this in a browser with dates worked out from today, and `scripts/check-protected-pages.js` proves the quiet pages. Twelve months is the cap in the Children's Online Privacy Code s 18(4), used here for every visitor because the site asks no one's age. The legal page's storage table, "Your choice" and history must say the same.
- **Analytics review** (each December, with the Privacy Act review): Google Analytics 4 is the only analytics service; Ahrefs was removed on 8 December 2026. Check the GA4 property still matches the legal page: event and user data retention 2 months, reset user data on new activity off, Google signals off, granular location and device data off, ads personalisation off, account data-sharing options off, and enhanced measurement limited to page views and file downloads. `js/consent-gate.js` also sets `allow_google_signals: false`, `allow_ad_personalization_signals: false` and a 60-day `cookie_expires`. Change the `SETUP` date only if the analytics expand (a new service, more data, a new purpose or longer retention); reductions keep earlier acceptances valid.
- **Email retention:** the notice promises up to 24 months, longer only where work together or the law needs it, and deletion on request unless a record must be kept. Keep practice to that.
- **Storage:** list every key the site writes in the legal page's "Settings in your browser" row.

## Accessibility statement and practice

The accessibility statement on the legal page is a claim about the site as tested, with dates. Keep it true.

- **Before publishing a change:** run `node scripts/check-a11y.js` (every page, both themes, desktop and phone, folds closed and open; on a Level AAA site it also checks that Relaxed reading keeps lines to 80 characters). For a small change, pass the changed pages, such as `node scripts/check-a11y.js /legal/`.
- **The date of the automated tests.** A pass on every page writes its date to `scripts/a11y-last-run.json`. `scripts/check-dates.py`, which runs before every merge, fails if the statement shows a different date, or if any page changed after that pass. So the statement can only show the date of a real run, and it cannot fall behind the pages. `python3 scripts/check-dates.py --fix` copies the date into the statement.
- **Target size.** Every link, button and switch that is not inside a sentence needs a clickable area at least 44 pixels tall (WCAG 2.5.5). axe-core does not test this at Level AAA. Measure new controls. To enlarge the area without changing the look, add an invisible `::after` as on `.pv-switch label` in `css/style.css`.
- **Once a year, and after a major change:** repeat the hand checks the statement lists, then update both dates in the paragraph that begins "This is a claim about the site as it was tested".
- **New outside services** (an embed, a widget, a font from elsewhere): test them before they go live, and say in the statement if they do not conform.


- **A place that words a step its own way.** When the usual heading or sentence of a step would mislead in one place (NSW privacy complaints start with an internal review, not a complaint to a regulator), give that place its own words: wrap the usual words in `<span data-xs="nsw">` and add `<span data-s="nsw">…</span>` beside them. `css/jurisdictions.css` shows the `data-s` span for the chosen place, a rule on the page hides the `data-xs` one, and `js/pathway-views.js` reads only what is shown, so the tiles follow. Never bend a place to fit a shared heading.
- **Pathway views.** Every pathway offers "View as: Tiles / Step-by-step". On the review and tribunal pathways the tiles are built by `js/pathway-views.js` from the steps (`ol[data-pv]` inside `[data-pv-root]`), so edit the steps only. Tiles are an at-a-glance map; each opens its step. Steps carry one border, and colour sits on the step number.

## Rules register

`rules.json` is the one list of legal rules behind the pathways: one entry per rule, per place. The pages hold the wording. The register holds the facts the wording rests on (who acts, must or can, how long, from when, whether it can move, what happens if you are late, whether it can be reviewed, the section) and where and when each was checked. `laws` holds each Act once, with the version that was read.

- **Work from the law to the page, not only from the page to the law.** Reading the page against the Act finds a wrong word. It cannot find a limit the page never mentions. So before a guide is called checked, list every kind of case it covers in each place. For each one, look for another Act or a set of rules that changes who can ask, whether permission is needed, how long, from when, and where the case goes. Then read the page. Added 28 December 2026, after a second reviewer found limits that two checks of the page had missed.
- **Compared, then marked.** Every rule carries `compared`: the day someone last read the rule and the page together, and a mark made from everything the rule says about the law, the words it relies on and the whole line on the page that those words sit in. Change a trigger, turn "must" into "can" or add a second limit of the same length to a note, and the check fails until someone reads both again and runs `python3 scripts/check-rules.py --compared RULE-ID`. The mark shows that nothing has changed since. It does not show that the reader looked properly. Added 28 December 2026, after a reviewer added a 48-hour limit and a second 28-day limit to a rule and the check passed both. The line around the words was added the same day, after the next review put "Do not" in front of an instruction and that passed too.
- **Asked, then answered.** `questions` holds the questions that reviews kept asking: does this step close another one, does it pause the decision, what comes after filing, when does the last day end, who can use it. Every appeal, review, missed hearing and reply to an agency on the pages in `asked_on` must answer each one. The answer is on the page, in the words `page` names, or says in `left_out` why it is not. A question nobody could answer says so in `open`, and is counted. Before this, four conditions that cost people rights sat in the register's notes and never reached the page. The privacy, breach and money guides have not been asked yet.
- **An exception goes on the page, or says why not.** Each entry in `exceptions` names `what` it is, and either the words on the page that give it (`page`) or the reason it is not there (`left_out`).
- `python3 scripts/check-rules.py` fails if a page stops saying what a rule records. It also counts blank fields, rules not yet read in the Act itself, Acts with no version recorded, limits on a covered page that no rule holds, rules past their reread date and rules with a law change coming.
- The check ties numbers to words: every number in a rule's `period` must sit inside the `says` phrases of every page that uses the rule, and every time or money limit on a covered page must sit inside some rule. It cannot tell whether `who`, `force`, `starts`, `moves`, `if_late` or `review` are right. Those rest on reading the section.
- **Counted from the right day.** `runs_from` says in one word what starts a time limit: `notice` (being told), `decision`, `published`, `either` or `other`. The check fails if the page counts from the decision when the law counts from notice of it, or the other way round. Every appeal, review or complaint on the pages in `runs_from_on` must have it. Added 29 December 2026: six limits in *Challenging an FOI Decision* had the right number and the wrong start. The register had the right start for all six, and the check passed, because nothing compared the two. A later change to a start was already caught, by the mark. Only that guide has it so far.
- **A limit the register knows and the page leaves out.** Every time or money limit a rule names only in its background (`starts`, `moves`, `if_late`, `review`, `note`, `exceptions`, `other_law`, `open`) must be on the page in that rule's own words, be held by a rule the text names, or have a reason in `left_out`. The same number elsewhere on the page does not count: that is how four missing limits passed until 28 December 2026.
- **What starts the clock is a fact of its own.** Every time limit has `runs_from` (decision, dated, given, received, notice, reasons, published, request, aware or event). The check reads what each line on a page counts a limit from and fails on a different event. A page that gives only a number must be named in `start_unstated`. A shorter limit for some people has `instead_of` and must stand beside every statement of the main one. A phrase about more time must not make a choice sound certain. A page that gives any limit is in `covers` or in `not_covered` with its reason. `python3 scripts/test-deadline-integrity.py` makes each mistake on purpose.
- **Added on 30 December 2026.** An exception a rule records must be on every guide that gives the rule, or the exception says why not in `not_on`. A line may offer more time only where the rule's `moves` begins with Yes, Automatic or Only: a silent or unclear provision is not a power to extend. In `start_unstated`, `Added` is time added to another period (the rule names it in `adds_to`) and `Theirs` is someone else's time. Neither can be used for a time the reader must keep. A published entry in a page's history stays word for word unless `scripts/history-edits.json` names it with the reason. The counting tests name the kind of act for the ACT (`office` or `ordinary`) and give the calendar: nothing is assumed about either. An outside reviewer's reading of a law Claude has not read goes in `reviewer`, apart from the rule's own record.
- **Added on 31 December 2026: words about more time.** The check used to know a few set phrases ("can allow more time"). "Can grant an extension", "you can apply out of time" and 23 other wordings passed, and so did a sentence put on a page that the register did not record. Now `check-rules.py` reads every sentence on a guide that touches the subject (more time, extra time, extend, extension, late, longer, out of time, still able to, waive the time limit and the like). An **offer** must stand inside words a rule records for that place, and for that step if the rule names one, and that rule's answer on more time (`moves`) must begin with Yes, Automatic, Only, Discretion, Rarely or one of the other set openings: anything else, and silence, is no recorded power. Where the answer begins Probably or Not settled the page may only hedge ("ask if it can still take your application"). A warning ("may not be accepted", "you can lose the right"), a plain denial ("cannot give you more time") and a bare question ("Late?") pass without a rule. The text of a link passes as the name of an outside page only if it states nothing itself. Two register fields came with it. `not_time` on a use says in a sentence why its words are not about a time limit ("ACAT can still hear it if you give up the amount over $25,000"). `backed_by` on a remark lists the rules its general advice rests on, and every one of them must record a power. A sentence about more time has no number in it, which is why nothing saw these before: four tribunal powers on the page had no entry at all. It does not understand every paraphrase. It fails closed on the words it knows, and `scripts/test-deadline-integrity.py` holds 34 tests of it (C1 to C31).
- **Added on 31 December 2026: every PDF is read.** `print-parity.js --pdf` now reads After a Data Breach's one sheet, fails on any PDF in `print/` that no choice makes ("PDF NOBODY CHECKED"), and compares the words around each mention of more time between the sheet and the PDF, both ways. 92 choices, 92 PDFs.
- **A law that changes suspends the rules that cite it.** `check-rules.py` reads `law-status.json`. A rule whose law has a version newer than its `checked` day is listed as SUSPENDED and its fields stop counting as verified, until the rule is read again or `currency.json` records that the change does not touch its page.
- `python3 scripts/test-check-rules.py` breaks the register on purpose, in memory, and expects the check to fail each time. Run it after any change to the check. Add a test for every new kind of mistake found.
- Known gaps: someone can mark a rule as compared without looking, a question can be answered wrongly, and a rule that has been repealed passes while the page and the register both still give it. No check on these files can find any of them. The first two rest on REVIEW.md, the third on the daily law watch and the reread dates.
- `node scripts/print-parity.js --pdf` also reads the finished PDFs. It fails if a sheet has no PDF, or if a PDF and the page's print form give different time or money limits, which is what a PDF built before the page changed looks like. GitHub runs it on every pull request. `node scripts/test-print-parity.js` swaps a PDF, removes one and breaks the register, and expects each to fail.
- `node scripts/print-parity.js` opens every choice of every guide, on the screen and as it prints, and fails if words the register relies on cannot be seen. Each kind of case is looked at on its own. Words left off on purpose carry their reason in `print`, in the rule's `used` entry. GitHub runs it on every pull request. It reads the page in its print form, not the finished PDFs, so rebuild those as well, then run it with `--pdf` to read them.
- `--gaps` lists the blanks rule by rule. `--dump PAGE PLACE [TOPIC]` prints the text the check reads.
- A blank (`null`) means not checked yet. It never means "no". Use `n/a` where a field does not apply. Start a value with `Silent:` when the provision read gives no answer. That records what the provision says, not that no law gives an answer: every `Silent:` value needs an entry in `other_law`, holding the question about other laws that is still open, or `n/a:` and why no other law could matter. Where one field rests on a weaker source than the rest of the rule, say so in `field_basis`. The check then reports each of `starts`, `moves`, `if_late`, `review` and `section` as verified, provision_silent, guidance_only, unresolved or not_applicable. Write a discretion out in words. The check counts separately the blanks that matter most: a time limit with no answer on whether it can move or what happens if it is missed.
- Every blank needs a question in `open`, keyed by field: what is still to be found out and where it was looked for. On a time limit, write `n/a: why`, never a bare `n/a`. A lead from someone else's review stays a question until the section has been read.
- A use can name the `step` its words are in. Words on the regulator card go in `card`. `evidence` records the source field by field when one rule rests on more than one instrument (an Act for the right, tribunal rules for the time).
- `laws` records what kind of instrument each source is. A regulator's practice (a usual 30 days) is not a section of an Act: leave the pinpoint to what the Act says and say so in the note.
- To change a rule: read the section in the Act, change the entry and its `checked` date, change every page in `used`, then run the check.
- GitHub runs both scripts on every pull request and every push to `main` (`.github/workflows/checks.yml`), so a figure changed by accident stops the merge. Added 26 December 2026. Until then they ran only when someone remembered to.
- `kind` is one of `time limit`, `money limit`, `fee`, `gate`, `no step` or `remark`. A remark is a general line that is not a rule, such as “often within 28 days”. Its `force` is `indicative`, it names no law, and nobody may read it as a deadline. A money limit is the most (or least) a claim can be. A fee is an amount someone pays. A fee that is set again each year carries `changes_on`, the date it is due to change, so the check asks for it to be reread 30 days before.
- `covers` lists the pages whose time and money limits are all in the register. `not_yet` lists the pages still to do.
- Readers never see this file. It changes no page and no PDF.

## Words a reader may not know (WCAG 3.1.3, 3.1.4, 3.1.5)

Every content change is also a vocabulary change. Before a change goes live, run:

```
python3 scripts/check-vocabulary.py     # every unusual word and abbreviation has a findable meaning
python3 scripts/check-reading.py        # every section reads at year 9 or under, or has a plain summary
```

Both read the pages through `scripts/page-text.js` (Playwright), so they see folds, every state view and the cookie notice. `check-vocabulary.py` also needs `pip install wordfreq`.

- **Explain the idea first, then name it.** "Your browser remembers some settings between visits. It keeps them in a place called local storage." Not the other way round.
- **A new word fails the check until someone decides.** The decision goes in `vocabulary.json`: in the glossary (B), explained where it is used (A, with the explaining words quoted, so the check fails if they are later removed), or ordinary with a reason (E).
- **Add glossary entries with `python3 scripts/glossary-add.py changes.json`.** It keeps the alphabetical order, the list search engines read, the term count and the A to Z row in step.
- **A definition a reader cannot find does not count (2 January 2027).** The glossary search looks for the word a reader met, not only the letters of the term: other forms of a word (appeals, dismissed, filing) and the other words `vocabulary.json` sends to an entry (waived → Fee waiver, serve → Service of documents). Those other words are written onto the page as `data-also` by `python3 scripts/glossary-add.py --sync`. Never type them into the page by hand, so the search and the word check read one list. When a page uses a different word for a glossary term (a verb for a noun, a plain phrase for a technical one, an everyday word in a legal sense), add it to `vocabulary.json` as class B with the entry's id, then run `--sync`. An `entry` may be a list when one word has two meanings on the site. `check-vocabulary.py` types every such word that a page uses into the real search box and fails unless the entry is showing. It cannot tell whether a word nobody listed is being used in a special sense: a person has to spot that.
- **"No page uses it" means the whole site.** Where the word check covers only some pages (`scope`), a register word can be off those pages and still on the site. The check's note says which. Take a word out of the register, or an entry out of the glossary, only after searching every page, and retire an entry only when the idea has gone too, not just its name.
- **The right answer comes first, and a word with two meanings shows both (2 January 2027).** An outside review found the entry a reader typed could sit sixth on the screen, and that "correction", "consent" and "serve" each showed one meaning where the guides used another. A search now shows its results in one list, in the order `js/glossary.js` scores them: the heading typed, then other names for it, then headings that contain the word. The entries are moved into that list and go back to the two alphabetical lists when the search is cleared, so what is seen and what a screen reader reads stay in the same order. A word with two meanings on this site is sent to a list of entries in `vocabulary.json`. The first entry is the meaning most readers of this site need. `scripts/glossary-add.py` marks the others `data-after`, and they show below it. Give each such heading a label in brackets that says which meaning it is, and have each entry point to the other. What is typed is tried as it stands first, then without a full stop or quotation marks around it, then without a leading "a", "an" or "the".
- **`glossary-cases.json` is kept by hand.** One line for each thing a reader might type, with the entry that must come first and a page that uses the words. Do not build it from `vocabulary.json`: the search words come from that file, so a test built from it cannot notice a word it lacks. When a reviewer or a reader reports a search that failed, add it here first and watch it fail, then fix it. `check-vocabulary.py` also types every heading, alone and with a full stop after it, and fails unless that entry leads. `test-glossary-integrity.py` leaves the results in page order, stops tidying a copied full stop and takes the second-meaning marks away, and expects each to fail.
- **Where a guide uses a word the glossary files under another name, link the word in the guide.** "Correction" in Making an FOI Request goes to Amendment, and "consent" in Going to a Tribunal goes to Consent (guardianship). A link changes no words and prints as plain text (`:root a` in `css/pathway-print.css`), so it is not a new version and the stored PDFs stay as published.
- **One meaning to an entry.** An abbreviation with two meanings on the site gets an entry for each fuller term ("IP address", "IP Australia") and never appears alone.
- **A section over year 9 needs a plain summary**: a paragraph with the class `plain-summary` and an id, recorded under `reading.summaries` in `vocabulary.json`. Nothing is removed from the full text.
- **A reading aid added to a published paper's web page is hidden from its PDF** (`.plain-summary, .reading-aid` in `scripts/build-position-pdf.js`), so the PDF stays as published.
- **The reading method is ours, not W3C's.** The score is the middle one of three formulas (Flesch-Kincaid, ARI, Coleman-Liau), with names removed. A section passes under 10.0, because a text written for year 9 scores 9.0 to 9.9. Parts under 40 words are judged together under their heading. A group still under 40 words is not judged, and the run lists any that score year 10 or above so a person reads them.
- **A summary is recorded only after someone reads it against the section.** `vocabulary.json` needs a `covers` note saying what the summary takes in. The check fails without it. It cannot tell whether the summary is faithful or complete.
- **Counting cannot find an everyday word used in a special sense** ("property" in Google Analytics, "determination" in a tribunal). Those go in `phrases` in `vocabulary.json` when a person spots them.
- **These checks find candidates. They do not show a reader understands.** A formula counts letters and full stops. Do not describe either check as a reading test with people, and do not move the date of the hand checks because they passed.

## Search and sitemap rules (21 December 2026)

- **A sitemap date is the day the page's text last changed.** `python3 scripts/check-dates.py` fails a `<lastmod>` that is later than the page's last change of text, as well as one that is earlier. A menu, a style, a title or a daily automated reading does not move it.
- **Every page is reachable by ordinary links.** `node scripts/check-crawl.js` crawls from the home page and compares what it reaches with `sitemap.xml` and the files in the repository. `crawl.json` lists each thing left out on purpose, with the reason.
- **Nothing we want found may say "noindex".** `python3 scripts/redirects.py --check` runs on every push. It fails if a page in `sitemap.xml` tells search engines to leave it out, however the tag is written, or names another page as its main address. It fails if a rule in `_headers` or `robots.txt` does the same. It also fails if nobody can say: the file behind an address cannot be found, or the sitemap cannot be read. The sitemap is read as XML, so an address counts however it is written. **Write each address plainly all the same:** `<loc>https://…</loc>`. The checks for accessibility, dates, links and spacing look for that form, and any other would drop a page out of all of them, so the check fails on it. `scripts/test-redirects.py` plants each of these mistakes and expects the check to fail. The check reads our files, not the live site. The weekly search watch in the glasscase repository opens the live pages of all three sites, whole, and reads their tags, headers and `robots.txt`. The page-not-found page keeps the tag on purpose. Its own addresses, `/404`, `/404/` and `/404.html`, answer with that page and a real 404. They do not go to the home page: Google treats a missing address that goes to the home page as a soft 404. On 27 December 2026 Google sent an "Excluded by 'noindex' tag" email about jayspudvilas.com that did not name the address. The page-not-found page was the only public address found with the tag, and no page we want found was affected. Something left out on purpose needs no fix.
- **One searchable edition of each PDF.** Where a paper has a light and a dark PDF, the sitemap lists the light one, and `_headers` gives the dark one a `Link: <…>; rel="canonical"` header that names it.
- **The page-not-found page never loads analytics and does not pass its address on.** Its `<html>` carries the site's `data-…-no-analytics` mark, and its referrer policy is `no-referrer`. The privacy notice says so; keep the two in step.
- **The legal page gives two dates above the folded history.** The line marked `data-latest-change` says when what the site does last changed (the newest "do changed" entry) and when the page last changed (the newest entry of any kind). It is one line, not a copy of an entry: until 31 December 2026 it repeated the newest "do changed" entry under that entry's date, directly above a list that opened with a later date, and read as a mistake. After adding a history entry, run `python3 scripts/check-latest-change.py --write`; the plain command fails when the line and the history differ.
- **The legal page's jump links use the headings' own words (31 December 2026).** The links under "At a glance" and "On this page" open parts of the page further down. Each must read exactly as the heading or table caption it opens, so a reader lands where the link said. An "At a glance" link to a numbered section reads "Section N", with the heading after it for screen readers. `scripts/check-jump-links.py` fails the checks if a link and its heading part company, so change the heading and its links together. Before this, some links were shortened, and the last link ("Complaints, changes and contact") named what its section holds better than the heading did, so that heading became "Governing law, complaints, changes & contact" on all three sites.
- **The legal page on a narrow screen (2 January 2027).** "On this page" lists the section headings, and the sections below list them again. Wider than 1000px the list sits beside the summary and costs nothing. At 1000px and under the page is one column, so the list is not shown (`display: none`, which also takes it out of what a screen reader reads) and a reader meets each heading once. At 700px and under each section is one row: number, heading, plus sign. The number stays a separate element before the fold, sits over the start of the row and lets a tap through (`pointer-events: none`), so the whole row opens the section. The rules sit between `/* legal-rows:start */` and `/* legal-rows:end */` and apply to `screen` only, so print is unchanged. `js/folds.js` also opens a section from a click on a link to the fragment already in the address: no `hashchange` fires for that, so a section closed by hand used to stay closed. `node scripts/check-legal-rows.js --self-test` tests all of this in a browser at 390px, 768px and 1280px and breaks it twice on a copy.
- **Search titles say what the page covers.** The `<title>` is written for someone who has never heard of the site. The heading on the page keeps its formal name, edition and version.

## Sources register and link watch (22 December 2026)

- **What it is.** `sources.json` is the register of every outside page the pathways cite in their Sources lists. Each source has a permanent ID, the page's own title, its publisher, its risk level and its history of addresses. `scripts/sources.py` shows each list item by its title and checks that the pages agree with the register. The checks workflow fails if they don't.
- **Adding a source.** Add it to `sources.json` first, with the title read from the page, then run `python3 scripts/sources.py --apply`.
- **Changing a source's address.** Add a new entry to its `urls`. Set `until` and `reason` on the old one, and record whether the new page supports the same proposition. Never delete the old address.
- **A source no longer cited.** Mark it `retired` with a date and reason. Don't delete it.
- **The weekly check.** `scripts/link-watch.py` runs every week and adds to `observations/`. Those files are only ever added to. Never edit or tidy them.
- **What only a person can change.** A link check never changes a source's `substantive` status. That changes only when a person has read the page against what LightKey says, and records the date and how they checked.
- **Method.** `SOURCES-METHOD.md` sets out the method and its limits. Update its change log when the method changes.

## Temporary notices (21 December 2026)

- A notice that stops being true on a set day (a service's holiday closure, say) goes between `<!--until YYYY-MM-DD-->` and `<!--/until-->`, with `data-until="YYYY-MM-DD"` on its element. The date is the first day it no longer applies.
- `js/components.js` hides it from that day, Melbourne time. The daily Law watch job runs `python3 scripts/expire-notices.py --write`, which takes it out of the page and moves the page's dates, so the source never keeps an ended notice. The plain command fails if one is left.
- Every notice names its source, linked.

- Status wording: never "Not yet a 1.0". A tool or guide that is not final says "An early version" in its Status row, then its limits in plain words.

## The footer

One footer design is shared by GlassCase, LightKey and jayspudvilas.com. Each site keeps its own colours, fonts, mark, links, heading weight and copyright start year. Sizes, small-text weights, spacing, alignment and layout are the same.

- The footer is built in one place per site, `js/components.js`. A page has only the empty element the script fills. Never write a footer into a page.
- The shared styles are the `footer-family` block at the end of `css/style.css`. It is the same, character for character, in all three repositories. Change it in all three together, then update `block_sha256` in `scripts/footer-spec.json`.
- `scripts/footer-spec.json` is also the same in all three. It holds the sizes and spacing, and each site's copyright and legal lines.
- A notice or licence that belongs to one page goes in `<footer class="page-notice" role="group" aria-label="Notice and licence for this page">`, directly before the footer's empty element. Its words stay in the page, so the release checks still read them.
- A licence is stated once. Where the page's own details already give it (the Licence row on a GlassCase tool page), the strip holds only the notice and is labelled `Notice for this page`.
- `node scripts/check-footer.js --self-test` opens every page at 1440, 1280, 1024, 768, 430, 390, 375 and 320 pixels (and in the dark theme at three of them) and fails if the footer changes shape between pages, drifts from the spec, or is written by hand. It runs on every pull request.
- The mark takes the same 76px square on every site, so "Get in touch" and the lines under it start at the same height. A site may scale its own drawing with `--footer-mark-scale` on `.site-footer`; that moves nothing.
- Between the phone layout and 1280px a column of links is at most 240px wide and long names wrap evenly. Without that, one long name squeezes all three columns.
- The link for the current page has a thicker underline. It is not bold: bold text is wider, and on 1 January 2027 that width pushed LightKey's link columns under "Get in touch" on some pages.

## The shared design outside the footer

The three sites keep their own colours, fonts and marks, and share proportions. `node scripts/check-design.js --self-test` holds the ones that had drifted. It opens every page at the same eight widths and fails if:

- the header is not 74.5px tall from 1280px and 72px below it;
- on a phone or tablet the page title does not start at the header's left edge;
- a page scrolls sideways;
- any text is set under 12px;
- a main button is not one of the shared sizes (50px tall with 28px at the sides, or 44px with 20px).

`scripts/check-design.js` and `scripts/design-spec.json` are the same in all three repositories. An exception goes in the spec with the page it applies to, never in the check. A pass is a pass of these measures. It does not show that a page looks good: look at the page.
