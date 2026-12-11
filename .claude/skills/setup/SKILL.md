---
name: setup
description: Get a machine ready to run the Monthly Report pipeline, and say what is still missing. Use on a fresh clone, when asked to set this up or check the setup, or when a run fails with DecodoMissing, a missing module, or no PDF.
---

# setup

Five things have to be on the machine before a Monthly Run works, and one of them
carries a credential. This skill finds which are missing, installs what it can, and
stops at a green test suite — which costs nothing, because every test is offline.

Read `../../../README.md` for what each dependency is for. The commands are here; the
reasoning is there, in one place.

## Steps

1. **Find the gaps first.** Run every check before installing anything, so the person
   hears the whole list once rather than one failure at a time:

   ```
   python -c "import sys; print('python', sys.version.split()[0])"
   python -c "import pptx, playwright, win32com, PIL, pytest; print('packages OK')"
   python -c "from playwright.sync_api import sync_playwright
   with sync_playwright() as p: print('chromium', p.chromium.executable_path)"
   decodo.cmd --version
   decodo.cmd whoami
   python -c "import shutil; print('decodo at', shutil.which('decodo'))"
   ```

   Give this block a couple of minutes before reading anything into it: starting
   Playwright's driver and the `decodo` shim is slow on Windows, and a check that sits
   there for a minute is still working. Report each as present or missing. A machine
   where all of them pass needs no install: skip to step 6.

   `decodo.cmd`, not bare `decodo`: a default Windows PowerShell blocks the `decodo.ps1`
   wrapper npm installs and raises `PSSecurityException`, which looks like a broken
   install and is not one. The `.cmd` shim sidesteps it, and so does the run, which calls
   the CLI without a shell. The last line is the check that matters, because it is the
   lookup `monthly-report/ranking/decodo.py` itself does: it must print a path ending in
   `.CMD`.

2. **Python packages.** `pip install python-pptx playwright pywin32 pytest`. Pillow and
   lxml arrive with `python-pptx`, so they are not named separately. There is no
   requirements file yet; if asked for one, say it is worth adding rather than writing it
   as part of setup.

3. **The browser.** `playwright install chromium`. The run opens Chromium and nothing
   else, and only ever on `yellowslate.com`. Done when the `executable_path` check in
   step 1 prints a path.

4. **PowerPoint.** Needed on Windows, because the `.pdf` a Client is sent is exported
   through the real PowerPoint on the machine (ADR 0012). This is not installable from
   here: if `win32com` imports but no PowerPoint is installed, say so plainly. A run
   without it still writes every `.pptx` and flags each Client as having nothing to send.

5. **The Decodo CLI and its token.** Nothing in step 6 needs this, and neither does a
   green suite — only a real run spends Decodo credit. A person stuck on the token should
   be told to finish the suite first and come back to this.

   - Install: `npm i -g @decodo/cli`. The run finds it by name on `PATH`, so a global
     install is the point; `decodo.cmd --version` printing a version is the check.
   - Where the token comes from: a free account at `dashboard.decodo.com`, then the **Web
     Scraping API** product, whose playground shows the Basic auth token. The free plan is
     $5 a month and a full run costs well under a dollar (ADR 0016).
   - The token lives in the environment as `DECODO_AUTH_TOKEN`, a user-scope variable,
     and stays out of the repo, out of `.env` and out of the CLI's own saved config
     (ADR 0016). Ask the person to set it from their own Decodo account — leave the value
     to them, never read it back, and never write it into a file:

     ```
     setx DECODO_AUTH_TOKEN "paste-the-real-token-here"
     ```

   - **A placeholder handed over gets pasted verbatim.** Whenever that line is given,
     say in the same breath that everything inside the quotes, quotes kept, is replaced
     by the real token. A variable whose value is the placeholder text fails exactly like
     a wrong key, and twice over it looks like the key is being rejected.
   - A shell started before the variable was set cannot see it. `setx` writes it for
     *new* shells only, so the tab that ran it is still blind — open a fresh one before
     believing any failure here.
   - The state to reach is `decodo.cmd whoami` printing `source: env`. `source: config`
     means the key was saved into the CLI instead, which ADR 0016 keeps it out of; clear
     the CLI's saved config and set the variable again.

6. **Prove it, for free.** `cd monthly-report && python -m pytest`. Every test is
   offline: nothing in the suite contacts Decodo or `yellowslate.com`, and the browser
   tests run against saved pages in `tests/fixtures/pages/`. Green here means the
   pipeline works on this machine. Done when the suite passes, or when each failure is
   named.

7. **Say what setup cannot supply.** A green suite is not a runnable month. Two inputs
   are deliberately not in git, and a person puts them on disk (ADR 0005, ADR 0006):

   | Input | Where it goes |
   |---|---|
   | Last month's Monthly Report per Client, `<client-slug>.pptx` | `monthly-report/seeds/<YYYY-MM>/` |
   | That Client's CRM export, `<client-slug>.csv` | a master-reports folder, `<YYYY-MM>/` |

   Without seeds there is nothing to start a deck from, and a Client with no export is
   skipped rather than guessed at. Point at
   `monthly-report/seeds/README.md` for how the slugs were decided, and say that a real
   run spends Decodo credit, capped at $2 (ADR 0016).

8. **Report in plain English.** What is ready, what is missing, and the single next thing
   the person has to do themselves. Do not call the machine ready while anything in
   steps 2 to 6 is unresolved.

## What this skill never does

- Spend Decodo credit. The offline suite is the proof, and `--fetch` is a person's
  decision.
- Handle the token value. The person sets the variable; this skill checks only which
  source `whoami` reports.
- Supply Client decks or CRM exports. Those arrive from the Yellow Slate team.
- Start a Monthly Run. That is the `monthly-report` skill, once setup is green.
