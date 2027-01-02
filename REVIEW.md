# The second look

How to check a change that states the law, as if someone else had written it.

Written on 28 December 2026. An outside reviewer had found mistakes that our own checks had missed three times. We kept asking "is this sentence true?" The reviewer asked "what would someone in trouble do after reading it?" Those questions find different mistakes.

Do this after the change is written and before anyone calls it finished. Go back to the law first and your own notes last.

**Then stop adding.** Three reviews in a row that day found mistakes, and nearly all of them were in lines added since the review before. After a review, fix what it found and ask the same question of every place. Anything else goes on the list for the next release. If a line needs three conditions to be safe, make it shorter and send the reader to the official page.

## 1. The law

- **Is the section still in force?** Find the latest Act that changed it, and its start date. New wording taken from an old copy is the worst case. An appeal route in New South Wales went onto a page from a 2024 text. It had been repealed in 2025.
- **What do the sections around it do?** Read the definitions, the changeover rules, the section on more time and the one that says what happens next. For Western Australia's tribunal, the power to give more time is in section 92 of the Act. We had stopped at a rule that covers only starting a case.
- **What do the court's rules add?** The Act gives the right to appeal. The rules say what to file, who must get a copy and what is due a week later.
- **Is it law, or a page about the law?** If a tribunal's page and its Act disagree, follow the Act and tell the reader the page may say something else. If nobody can tell which is right, give the limit that is safe under both. Record it in `conflicts` in `sources.json`.

## 2. More than the number

A time limit is not only a number of days. Answer each of these, or say that nobody could.

- Who can use it, and who cannot?
- What starts the clock: the decision, the day it reached you, the written reasons, or the last person being told?
- Do you need permission first? On what grounds?
- Where does it go, who must get a copy, and by what time of day?
- Can you get more time? Who decides, on what test, and can you ask after the day has passed?

The third review found nine mistakes. Four of them were conditions that we had read and written down in the register, where no reader would see them. So the register now asks these of every step, and `check-rules.py` fails if one has no answer:

- **Can taking one step close another option?** Check whether appealing, asking for permission, accepting an offer, requesting a review or starting another case removes a right the reader would otherwise have. In Queensland, an appeal ends the right to have a missed hearing reopened.
- **Does it put the decision on hold, and does another law reverse the usual answer?** An appeal does not usually pause a decision. In New South Wales, a guardianship appeal to the Supreme Court does.
- **What comes after filing?** Copies, more papers, someone to tell.
- **When does the last day end?** Some tribunals close it at 4 pm or 4.30 pm.
- **Is the power for everyone?** In Western Australia, only the person who asked for the documents can get more time for an internal review.
- **What if a representative went to the hearing?** Then you were not absent, in most places.
- **Can the reader answer without giving in?** In Queensland you can confirm your request as it is. We had told people to change it.
- **Must it be in writing?**
- **Does challenging it stop the clock?**

Read the whole rule, too: "2 days" was in the rule, and so was "whichever is the later".

## 2a. What starts the clock

On 29 December 2026 seven time limits were found live with the right number of days and the wrong start. The register had each start right, as a note. The check compared the number with the page and never the start.

So every time limit now says in `runs_from` what starts it, in the law's own terms: the decision being made, the date written on the notice, notice being given, notice being received, the reasons, and so on. `check-rules.py` reads what each line on a page counts from and fails if it is a different event. Do this when a time limit is added or changed:

- **Read the verb in the section.** "Given", "received", "notified", "informed", "the date of the notice" and "the decision" are different days. Write the one the law uses. If it uses a word that is neither given nor received ("informed"), write `notice`.
- **Check every place the limit is stated**: the step, the summary in step 1, the cards, the other guide that names the next step, and the printed sheets. A summary is where the federal 30 days for someone objecting went missing.
- **A shorter limit for some people goes beside the main one** every time. Record it with `instead_of`.
- **Every step that gives a limit must get its start.** The unit is a page and a step, because that is where a reader acts. On 29 December a start in step 7 let step 4 pass with none, on a different route. Ask of each step: where does the reader get the day to count from?
  - In the next sentence, or in the page's shared text: record those words in `start_said`. The check finds them beside that step's limit.
  - Another step of the same page gives it, for the same deadline on the same route: `Step N:` with the start words of step N in quotes. The check finds those words in step N, so a step on a different route cannot stand in.
  - The line names what sets the time off ("If OVIC asks you for a response"): `Named:` with the words in quotes. They must begin with If, When, Once, After, For or By, and the check finds them in the line.
  - Another guide gives it and this page repeats the number: `Elsewhere:` with the guide's name. The check makes sure that guide gives the start for this rule.
  - The page does not say, and a reader is unlikely to be late (an agency's time after your own request): `Assumed:` with the reason. This is your reasoning. It is counted as **not told to the reader**, and it is never the answer for a deadline the reader must meet.
  - The law's start cannot be found in an authoritative source: `Unresolved:`, and say so in the pull request.
- **Each time to act needs its own start.** Where one step gives two limits ("Ombudsman SA within 30 days... Or SACAT within 30 days..."), each sentence needs its start. The check fails a "within" or "you have" limit that has none while its neighbour has one.
- **Record the words the check cannot read, in `start_must`.** "QCAT accepts", "took effect", "if that is later", "only some of the documents". They are a second record of the legal fact. Changing the page and its recorded words together still fails unless `start_must` is changed too, which should only happen after reading the law.
- **Read the whole subsection, and the next one.** The federal internal review time has a longer alternative in paragraph (b) of the subsection whose paragraph (a) was on the page. South Australia's s 39(3) has two starts, and s 40(3) a third.
- **When a register refuses to be read, look for the section elsewhere before saying it cannot be read**: a regulator that extracts the section, the drafting office's guide, a copy already held. Record which it was. Guidance that leaves a point open leaves the rule open.
- **Sent, received, accepted and served are different days.** QCAT's 90 days to give a claim run from QCAT accepting the application, not from filing it. Read the section before you write the start.
- **Never mark a rule as compared to make the check pass.** The mark only says nothing changed since someone looked. On 28 December it was made while six lines were wrong.
- **If the law watch says a law changed**, the rules that cite it stop counting as verified. Read the section again, or record in `currency.json` that the change does not touch the page.

`python3 scripts/test-deadline-integrity.py` makes each of these mistakes on purpose. Add a test for any new kind.

**Which day is the last day.** `counting` in `rules.json` records how each place counts a period: whether the first day is left out, and whether a last day on a weekend or holiday moves. Each entry says which law was read, which version and where. Three things to remember:

- **A weekend does not always move the last day.** Tasmania's Act lists Sunday and holidays, not Saturday.
- **A court's rules can replace the interpretation Act.** The NSW court rules do, and they leave out closed days for periods of 5 days or less.
- **A short period can be counted differently.** In Tasmania a Sunday or holiday is not counted at all in a time of 6 days or less.
- **A place whose law was not read has no rule.** Do not fill it in from the other states. Victoria is recorded from OVIC's extract of the section. The ACT is recorded from the drafting office's guide, which leaves day 1 open, so no ACT date is worked out.

`python3 scripts/test-counting.py` works out last days from these rules and compares them with dates worked out by hand. It is a test for the register. It is not a calculator, and no page uses it.

## 3. The reader

Read the page as each of these people. Choose one place and one kind of case, and see only what they would see.

- Someone on day 2, who may think there is no rush.
- Someone on day 35, who may give up when there is still time.
- Someone who missed the hearing.
- Someone who has already been put out of their home, or has already paid.
- Someone the decision affects who is not the one asking.
- Someone who has only the printed sheet.

Check harm both ways. A page that makes people too late is wrong. So is a page that makes them give up.

## 4. Words that promise too much

Search the change for "only", "always", "never", "can't", "must", "no", "every" and "not both". Look for the exception to each. If there is one, the page says so, or the word goes.

## 5. What was left out

Read every reason in `left_out`, and every exception, as if someone else had written it. "It is rare" is not a reason if that person could lose a right. If a note to the reviewer holds something the reader needs, it belongs on the page.

**Then read the glossary.** For every line that changed, look up its legal words there. Does each meaning still fit how the page now uses the word? Does a new phrase have no entry? The word check finds new single words only. After the 28 December 2026 release, "internal review" was still explained as asking an agency about an FOI request, although the tribunal guide used it for tribunals reviewing their own decisions. "Limitation order" and "warrant of possession" had no entry at all.

**Then type the word into the glossary search.** A definition a reader cannot find is not a mechanism. Take each legal word as the page writes it (served, waived, appeals, a binding decision) and type it into the search box. Does the entry come up, and is it the right one? On 2 January 2027 an outside review typed 132 words the three sites use and 34 found nothing. "Serve" brought up Server. The word check had passed them all, because it tested that an entry exists. If a page uses a different word for a term, or an everyday word in a legal sense (leave, file, serve, bench), send it to the entry in `vocabulary.json` and run `python3 scripts/glossary-add.py --sync`.

**Before retiring an entry, ask whether the idea has gone or only its name.** "Cross-site tracking" left the privacy notice when the sentence became "track you across sites". The idea was still there. Keep the entry and make the plain words find it.

## 6. The checks

- **Does the check show the thing exists, or that a reader can reach it?** Test the way in, in a real browser, with the reader's own words.
- **What does the check read?** A note such as "no page uses this word" is only about the pages the check covers. GlassCase's word check reads two pages. Two words it called unused were on other pages. Search the whole site before acting on a note.
- **Look at the page at phone width and ask what the reader scrolls past twice.** The legal page listed its section headings twice, one list under the other, at every width under 1000px. Nothing was wrong at desktop width, where the lists sit side by side.
- **Is the right answer first, or only present?** A check that the entry shows passed while "Orders" sat sixth on the screen under five longer names. Test where the answer sits, not only that it is there.
- **Does the word mean one thing on this site?** Type the word a guide uses and read the answer as that guide's reader. "Correction" explained a fix to the website to a reader who had just been told to correct a record. "Consent" explained cookies to a reader of a guardianship step. A likely-looking answer in the wrong sense does more harm than no answer.
- **Is the test built from the same list as the thing it tests?** The search words and the searches that tested them both came from `vocabulary.json`, so a word missing from the file was missing from the test too. Keep one table by hand (`glossary-cases.json`) and add each reported failure to it before fixing it.

- Think of three mistakes the check was not built for, and try them. Put them in its test file, caught or not. A check tried only on old mistakes shows only that those cannot come back.
- **Can the registered words stay on the page while the reader gets the opposite instruction, or cannot see them?** Test the sentence around them, and each printed version they matter to. The third review put "Do not" in front of a recorded line, and then hid one. Both passed.
- Read a structured file with a parser, never with a text pattern. Look at the page after its scripts have run, not only at its code.
- Compare the paper and the screen with the register: `node scripts/print-parity.js`. Add `--pdf` before a release, to read the finished sheets.

## 7. What you may say at the end

Sort every finding into three lists: confirmed, confirmed with a limit, and could not confirm. For the first two, name the section and the version that was read. Never move something up a list because it is late. Say what you got wrong yourself.

A pass means that the page and the register agree. It never means that the law is right.
