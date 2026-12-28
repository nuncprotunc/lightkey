# The second look

How to check a change that states the law, as if someone else had written it.

Written on 28 December 2026. An outside reviewer had found mistakes that our own checks had missed three times. We kept asking "is this sentence true?" The reviewer asked "what would someone in trouble do after reading it?" Those questions find different mistakes.

Do this after the change is written and before anyone calls it finished. Go back to the law first and your own notes last.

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
- Does it put the decision on hold?
- Can you get more time? Who decides, on what test, and can you ask after the day has passed?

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

## 6. The checks

- Think of three mistakes the check was not built for, and try them. Put them in its test file, caught or not. A check tried only on old mistakes shows only that those cannot come back.
- Read a structured file with a parser, never with a text pattern.
- Compare the paper with the page: `node scripts/print-parity.js`.

## 7. What you may say at the end

Sort every finding into three lists: confirmed, confirmed with a limit, and could not confirm. For the first two, name the section and the version that was read. Never move something up a list because it is late. Say what you got wrong yourself.

A pass means that the page and the register agree. It never means that the law is right.
