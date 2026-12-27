# Project
The public list of bank bonus deals. `deals.json` is the product: every copy of the bank bonus app
(BarkernotBob.github.io, `quartz/static/bank-bonus/`) reads it from GitHub Pages.

- **This repo is public.** Nothing about a person goes in it: no names, no accounts, no "you already have this one". That goes for
  notes, commit messages and pull requests too.
- To update the deals, follow `ROUTINE.md`. Run it from the claude.ai Routine, not from a session that can see private files.
- Fields and limits: `tools/check_deals.py`. A new field needs a change there and in the app, in its own pull request.
- A deal is never removed. Mark it `"ended": true`.
- A `deal-scrape-<date>` branch that changes only `deals.json` merges and publishes itself (`land.yml`, which starts once Checks passes). Everything else is an
  ordinary pull request.
- Never use a self-hosted runner here, and never check out or run a pull request's code in `land.yml`.

# Commands
- Check the list: `python3 -I tools/check_deals.py`
- Tests: `python3 -m unittest discover tests` and `node --test tests/*.test.js` (needs the site repo beside this one)
- After any change to `RULES.md`: a blind run on `tests/eval/cases.json`, scored with `python3 -I tools/score.py RUN.json`. It needs
  97% of actions and 97% of fields.
