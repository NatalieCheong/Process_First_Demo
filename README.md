# Process First: fix the process before you automate it

A working showcase of what happens when you automate a process that only works because of one person, and what
to repair first. It is the companion project to the blog post
[AI will not fix a broken process. It will run it faster.](https://www.nataliecheong.com/blog/fix-the-process-first)

**[Try the live demo](https://nataliecheong.github.io/Process_First_Demo/)** in your browser. It runs as a scripted demo; the real invoices, checks and repairs run when you start the Python server.

![Invoices moving through three lanes in a 3D view. By hand, a person slowly catches the wrong ones. Automated as it is, the wrong ones are paid quickly. After the broken steps are repaired, the automated lane holds every wrong invoice at the same speed.](docs/demo.gif)

The recording, sped up, shows one month of invoices run twice:

1. **Before any repair.** By hand, the clerk catches all 12 wrong invoices, slowly. Automated as it is, all 12 are paid in minutes. The third lane is no better, because nothing has been repaired yet.
2. **After asking the clerk and making four repairs.** The third lane now holds all 12 at the same speed. The middle lane, still running the old process, pays all 12 again.

The company, its invoices and all figures are sample data.

## The idea

When an AI project disappoints, the model usually gets the blame. Often the process it was asked to run never
really worked: people were holding it together, and nobody had written down how. AI runs those problems faster.

![The order of work before automating a process: ask the staff, fix the step, write the rule, make the data agree, and automate last.](docs/diagram.png)

## What the system does

A sample company pays 40 supplier invoices a month. Twelve are wrong, each for one of four reasons. Nothing in
the written process catches any of them. One accounts clerk does, from memory.

**1. Ask the staff.** The broken steps are hidden until you ask the clerk the post's three questions:

| Question | What the clerk's answer reveals |
|---|---|
| Which results do you re-check yourself before passing them on? | One supplier is on file twice. Two systems disagree on quantities |
| What does this job need that exists only in your head? | Two suppliers often bill above the agreed price |
| What goes wrong in the weeks you are away? | New suppliers' bank details are confirmed by phone, by one person |

**2. Repair what you find.** Each broken step has one repair, and each repair is a real change:

| Broken step | Kind of work | What the repair changes | Wrong invoices |
|---|---|---|---|
| One supplier is on file twice | Fix the step | Merges the two supplier records, so a repeat invoice is a plain duplicate | 3 |
| Two systems disagree on quantities | Make the data agree | Makes the purchasing system the source for quantity received | 3 |
| Two suppliers need a second look | Write down what remains | Adds a price rule that applies to every supplier | 4 |
| New suppliers are checked by one person | Make the step work without that person | Adds a "bank details confirmed" field the process can read | 2 |

**3. Run the month.** The same invoices go through three lanes:

| Lane | Who handles it | What they follow |
|---|---|---|
| By hand | The clerk, or a stand-in when the clerk is away | The written process, plus the clerk's memory when the clerk is there |
| Automated as it is | An agent | The four steps written down today |
| Fixed, then automated | An agent | The written process with your repairs |

Run it before and after each repair. Each repair closes exactly one gap, and with all four made the third lane
pays no wrong invoice at the same speed as the second.

## The screen

![The system screen: run the month, the 3D view of three lanes, the result table, the three questions, the repairs and the written process.](docs/screenshot.png)

- **Run the month.** Runs the 40 invoices through all three lanes. A switch sets whether the clerk is at work or away. The month also runs again by itself after each repair and each time you change the switch, so the view always shows the effect of what you just did.
- **3D view.** Cyan dots are correct invoices and pink dots are wrong ones. Held invoices leave the lane at the check. Drag to rotate.
- **Result of the run.** Invoices handled, time, held and wrong paid for each lane.
- **Ask the staff.** The three questions, each with a button to ask the clerk.
- **Repair what you find.** The broken steps found so far, each with its repair.
- **The written process.** What an agent is given to follow. It starts as four steps and gains a line with each repair.

## Run it

Python 3.10 or later. The server uses only the standard library, and there is nothing to install.

```bash
git clone https://github.com/NatalieCheong/Process_First_Demo.git
cd Process_First_Demo
python -m process_first.server
```

Open http://127.0.0.1:8000.

The `docs/` folder also works as a static site with no backend, which is how the
[live demo](https://nataliecheong.github.io/Process_First_Demo/) is served. In that case the page says so and
follows a script in the browser.

## Tests

```bash
pip install pytest
python -m pytest
```

The tests are the post's claims, written so they can fail:

- By hand, the clerk catches every wrong invoice. The written process alone catches none.
- Automated as it is, every wrong invoice is paid, and faster.
- Automating without repairs is no better than automating as it is.
- Broken steps stay hidden until the clerk is asked, and you cannot repair what you have not found.
- With the clerk away, the unrepaired process fails.
- Each repair closes exactly its own gap and holds no correct invoice.
- The duplicate check only works once the two supplier records are merged.
- Fixed then automated is as fast as before and pays nothing wrong, and no longer depends on the clerk.

## Where things are

| Path | What it holds |
|---|---|
| `process_first/company.py` | The sample data in two systems, and the answer key used to score a run |
| `process_first/process.py` | The written process, what the clerk knows, the checks and the four repairs |
| `process_first/service.py` | Ask, repair, run |
| `process_first/server.py` | The web server and JSON API |
| `docs/` | The front end, including the 3D view in `scene.js` |
| `tests/` | The tests |

## What is real and what is simulated

- The invoices, the two systems, the checks and the four repairs are real code. A run is scored against an answer key that the process itself is never allowed to read.
- The "agent" is a program that follows the written process exactly. It is not a language model. The post is about the process an agent is given, so that is all the agent here needs to do.
- The clerk is also a program: the written process plus four things the clerk knows and never wrote down.
- The clerk's interview answers are fixed text.
- The times are stand-in figures (six minutes an invoice by hand, three seconds automated), not measurements.
- The company and its data are sample data in a local SQLite file.
- The 3D view is drawn on a plain canvas with a hand-written projection. It uses no 3D library.
- This is a personal showcase of one idea. It is not a product.

## Licence

Released under the [MIT License](LICENSE).
