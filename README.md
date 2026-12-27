# Bank bonus deals

Bonuses banks pay for opening an account, with the terms worked out: what to deposit, by when, how long to keep it, what
it costs to close early, and when you can do it again.

- **The list:** [`deals.json`](deals.json), published at https://barkernotbob.github.io/bank-bonus-deals/deals.json
- **The app that uses it:** https://barkernotbob.github.io/static/bank-bonus/
- **What it covers:** offers someone in Indiana can open, plus nationwide ones.

Each deal links the bank's page and the date it was read. Deals marked `needsVerification` have something the bank's page
didn't settle; `notes` says what. Terms change, so read the bank's own page before you open anything. This isn't financial advice.

The list holds facts about offers and nothing about people. `tools/check_deals.py` refuses any field it doesn't know.

