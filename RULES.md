# Turning a Doctor of Credit post into a deal

These rules are for the weekly deal scrape. The run reads Doctor of Credit's
public feed, works out which posts are bank account bonuses, reads each one's
terms on the bank's own page, and opens one pull request against `deals.json`.

The list is public, and every copy of the bank bonus app reads it. **It holds
facts about offers and nothing about people**: no names, no one's accounts, no
"you already have this". The run is given nothing personal, and mustn't ask
for it.

Test set: `tests/eval/`. Score a run with `python3 -I tools/score.py
RUN.json`. After any change to these rules, run it blind again: it needs 97%
of actions and 97% of fields.

## 1. Which posts count

Read the post's title from the feed. Keep a post only if it's a bonus for
opening a **checking, savings or money market account at a
bank, credit union or fintech that holds deposits**, personal or business.
Business offers count too: give them `business: true`. The Indiana or
nationwide rule below applies to them too.
Skip:

- credit cards, gift cards, shopping portals, promo codes, timeshares
- brokerage, IRA, 529, crypto or "transfer match" offers
- news about a bank, such as rule changes, mergers or benefit changes
- spend-back or cash-back offers on a debit card you already have
- posts whose title starts with `[Expired]`
- posts whose title says `[Targeted]`: only the people who got the mail can
  use them
- offers someone in Indiana can't open: the list is Indiana or nationwide
  only. When the title or the bank's page limits the offer to some
  states or areas that don't include Indiana, open the bank's own membership
  or "who can join" page. Keep the post only if that page shows a way for
  someone living in Indiana to join, such as an association anyone can join
  with no state limit, and say which way in `additionalRequirements`. A way
  that needs living, working, worshipping or studying in a listed area, a
  listed employer, or a family member already at the bank doesn't count.
  Skip it otherwise (reason: not open in Indiana). If the membership page
  can't be read or doesn't settle it, keep the post with `needsVerification:
  true` and say why. That's for credit unions. A bank has
  no membership page: when the title limits its offer to places outside
  Indiana, skip it unless the bank's own page says Indiana or any state can
  open it. Silence means skip. An in-branch offer with no branch in Indiana
  is a skip too.

Write down each skipped post's title and the reason, for the pull request.

## 2. Where the terms come from

Doctor of Credit is the notice and the pointer. **The bank's own offer page is
the record.** Doctor of Credit keeps editing old posts as terms change, so its
summary box and body often lag; the bank's page doesn't.

The feed is https://www.doctorofcredit.com/category/bank-account-bonuses/feed/
and carries each post in full, 15 to a page. `?paged=2` is the next page. Read
back to the last run's date (`updated` in `deals.json`). The site asks for 10
minutes between requests, so read the feed pages you need and don't open the
posts themselves. For each kept post:

1. Read the post in the feed. Note the newest update and the link to the
   bank's offer page (or the portal page, such as Rakuten or Finder, when the
   bonus comes through one).
2. Open that offer page and read its terms and fine print. Take every field
   from it when it states one. Put the page in `source.bank`.
3. If the post links more than one offer page (a referral page and a promo
   page, say), use the one that matches the post's offer and name both in
   `notes`. Set `needsVerification: true` only if their terms differ.
4. Fill what the offer page leaves out (often the monthly fee, how to avoid
   it, or an early closure fee) from the bank's fee schedule if the page links
   one, otherwise from the post. Say in `notes` where each such figure came
   from. When the bank's own fee schedule lists no early closing fee, it's
   `0`, even if the post names one.
5. If the offer page shows blank figures (filled in by a script), read it in
   a browser if the run has one. If it can't be read at all, or the post has
   no bank link and a search on the bank's own site finds no offer page, use
   the post's terms and set `needsVerification: true` with the reason.
6. Where the bank's page and the post disagree, use the bank's figure and say
   in `notes` what the post said. Also set `needsVerification: true` when the
   bonus amount or a main requirement differs, since another version of the
   offer may be live.
7. When something is still unclear, or a figure is missing, set
   `needsVerification: true` and say in `notes` what's unclear. Never guess a
   number. Leave it empty. Deals marked this way show a "Check the terms" tag in
   the app.

## 3. One offer per account, one tier per offer

- A checking bonus and a savings bonus on separate accounts become **two
  offers**.
- Tiers on one account: use the **highest tier anyone can get**, but never one
  that needs a balance over **$25,000**, and never one with both a direct deposit and a balance
  over $5,000. Put the other tiers in `notes`.
- A deal already on the list keeps the tier it has, with the others in `notes`.
  Which tier is listed isn't a changed term.
- A tier only open at some branches or to some towns doesn't count as
  "anyone can get".
- Parts that stack (for example $200 for a direct deposit plus $100 for debit
  purchases) add up into one bonus. List every part's requirement.
- If even the smallest tier needs a balance over $25,000, skip the
  post (reason: balance over the limit).

## 4. Dates

Check the bank's offer page before calling anything stale.

- If the bank's page shows the offer open, keep it, whatever dates the post
  has. If the post says the deal ended but the bank's page still shows it
  open, keep it with `needsVerification`.
- If the bank's page shows the window has closed, or the post or the bank
  says the deal ended, skip it (reason: stale or expired).
- If the bank's page can't settle it (no page, or no dates on it):
  - keep it with `needsVerification` when the post has an update, or the
    feed title differs from the post, within the last 90 days;
  - otherwise, if every date in the post is in the past, skip it (reason:
    stale or expired).
- `expires`: the latest end date the bank's page gives, or else the latest
  one in the post's updates, as YYYY-MM-DD. If there isn't one, leave it empty.

## 5. The fields

Use the shape of the deals already in `deals.json`, with a new `id` like
`doc_<bank>_<yyyymmdd>`. `tools/check_deals.py` holds the full list of fields
and refuses any other. Leave out a field that has no value.

| Field | What goes in it |
|---|---|
| `institution` | The bank's short name, as the other offers write it (`Fifth Third`, `U.S. Bank`, `Alliant Credit Union`). |
| `business` | `true` for a business offer. Leave it out for a personal one. |
| `bonus` | Dollars for the tier you picked, all stacking parts included. |
| `directDepositTotal` | Total direct deposit dollars that tier needs. For a monthly direct deposit, the monthly amount times the months the bank requires it (for example $1,000 a month for 6 months is `6000`); if the page doesn't say how many months, use one month's amount and flag it. `0` when no direct deposit is needed. Empty when it's needed but no amount is given. |
| `requiresMultipleDeposits`, `nbDeposits` | `true` and the count when the terms ask for more than one deposit. "Recurring" with no count: leave both out, and don't flag it for that. |
| `minBalance`, `minBalDays` | A balance you must keep, and for how many days. Count the days from the last day you're allowed to make the deposit to the end of the hold, which is the shortest time the money is tied up (deposit by day 30, keep through day 60: `30`). A balance checked on one day only is `1`. When the terms ask for a total of deposits from any source, with nothing to keep, put the total in `minBalance` with `minBalDays` `1`: it's the money someone needs on hand. Direct deposits and the opening deposit never go here. Empty when there's none. |
| `daysToCompleteReq` | Days from opening to finish the deposit or direct deposit requirement. Put other deadlines (debit purchases, a balance check) in `additionalRequirements`. |
| `additionalRequirements` | Everything else in one line: debit purchases, e-statements, promo code, branch visit, who's eligible by county or age. |
| `states` | Two-letter codes of the states it's open in. Empty for nationwide, including when the bank's membership page has a way in open to anyone. |
| `fee.monthly` | The monthly fee. `0` for no fee. |
| `fee.graceMonths` | Months before the fee starts, when the bank waives it at first ("no fee for the first 3 statement cycles" is `3`; a number of days counts as whole months, rounded down, so 64 days is `2`). `0` when it starts at once. |
| `fee.avoid` | Each way to avoid the fee, one entry per way, any one of which waives it. See "Fee waivers" below. `[]` when there's no fee or no way around it. |
| `fee.earlyCloseFee`, `fee.earlyCloseDays` | The fee for closing early and the window in days. `0` when the post or bank says there's none. Also note in `notes` when closing early takes the bonus back. |
| `keepOpenDays` | Days the account must stay open or the bonus is lost (for example six months is `180`). When it only has to be open at payout, the last day the bank says it can pay, counted from opening. Leave it out when the page gives no day. |
| `reopenRule` | From the eligibility terms: `"wait"` when you can get the bonus again after a time ("not for anyone who had a checking account in the last 12 months"), `"once"` when it's once per person ever ("not for current or former customers"). Leave it out when the terms don't say. |
| `monthsTillReopen` | With `"wait"`, the months (a year is `12`, 180 days is `6`). Empty otherwise. |
| `reopenFrom` | With `"wait"`, what the months are counted from: `"closed"` (the account was closed), `"opened"` (the account was opened), or `"paid"` (a bonus was received). Leave it out when the terms don't say; the app then counts from the bonus payout. |
| `reopenLimit` | When the terms cap how many times the bonus can ever be had ("two checking bonuses per lifetime of membership"), that number. Leave it out otherwise. |
| `reopenChecked` | The day you read the terms for the reopen rule. With no `reopenRule`, it means you looked and the bank's page doesn't say; add a line to `notes` with where you looked. The app's plan then counts the offer once and lists it as having no rule. |
| `churnable` | `true` with `"wait"`, `false` otherwise. |
| `expires` | See Dates. |
| `ended` | `true` when the bank's page no longer shows the offer. The deal stays on the list, marked ended. Leave it out otherwise. |
| `bonusTiming` | When it pays, in the bank's words. |
| `source` | `{"doc": "<post address>", "bank": "<offer page address>", "read": "YYYY-MM-DD"}`. Leave out `bank` when there's no offer page. |
| `checked` | The day a recheck last read the terms (section 8). |
| `notes` | A few short sentences: other tiers, where a figure came from when it isn't the bank's page, and anything that needs checking. 700 characters at most. Facts about the offer only. |

### Fee waivers

Write each way to waive the fee as one entry in `fee.avoid`, with a `type`
and, where the type has them, a `kind` and figures:

| type | kind | figures | Example |
|---|---|---|---|
| `deposit` | `total` (all deposits in the month), `single` (one deposit of at least the amount), `count` (a number of deposits) | `amount`, and `count` for `count` | $500 in direct deposits a month: `{"type":"deposit","kind":"total","amount":500}` |
| `balance` | `daily` (never below), `average` (average for the month), `statement` (on the statement date) | `amount`; `combined: true` when balances across accounts count | $1,500 combined daily balance: `{"type":"balance","kind":"daily","amount":1500,"combined":true}` |
| `purchases` | | `count`, `minAmount` when each must be at least that | 10 debit card purchases: `{"type":"purchases","count":10}` |
| `activity` | | `count` | One transaction of any kind a month: `{"type":"activity","count":1}` |
| `age` | `under`, `over` | `age` | Free under 25: `{"type":"age","kind":"under","age":25}`; "13 to 24 or 65+" is two entries |
| `estatements` | | | Paperless statements |
| `product` | | `text` | Holding another product there: a credit card, loan, linked account or relationship tier |
| `other` | | `text` | Anything else, such as military, student, or a job group |

Write a way that needs two things at once ("direct deposit and a $500
balance") as `other` with the whole rule in `text`, and one that needs "any
two of" a list the same way, so the app doesn't count it as easy. When the
bank changes a threshold on a later date, use today's figure and put the
change in `notes`.

### Where each term came from

For each term you take from the bank's page, copy the sentence it came from,
word for word, into `source.quotes` under the field's name, for example
`"source": {"bank": "...", "read": "2026-12-06", "quotes": {"bonus": "Earn
$300 when you open ...", "fee.monthly": "A $12 monthly service fee ..."}}`.
One sentence each, 600 characters at most. The app shows it beside the field.
Leave out a field the page doesn't state.

## 6. Deals already on the list

Match by bank, by account type (checking or savings) and by personal or
business.

- Same offer, same terms: leave it alone.
- The bank's page can't be read: that isn't "same terms". Keep the terms on the
  list, set `needsVerification: true`, say in `notes` that the page couldn't be
  read and what the post says, and don't change `checked` or `source.read`. It
  counts as changed.
- Same offer, but the bank's page now shows other terms: update it, and list
  the change, old to new, in the pull request.
- A different offer from the same bank (a new promotion with its own end date
  or code): add it with its own `id`. If the old one is over, mark that one
  `ended`.
- Never remove a deal or reuse an id. Copies of the app point at them.

## 7. The pull request

One pull request every run, even a quiet one, on a branch named
`deal-scrape-<YYYY-MM-DD>` and titled `Deal scrape: <first date> to <last
date>`. A second run on the same day adds `-2`. The branch name matters: it's
how the repo knows this is the update. Set `updated` in `deals.json` to today,
change only `deals.json`, and run `python3 -I tools/check_deals.py deals.json
--old OLD.json` before you push, with `OLD.json` the one from `main`.

The body lists new deals with the bonus and main requirement, changed deals
with what changed, skipped posts with the reason, and every deal marked
`needsVerification` with why. Give each deal's bank page next to it.

It merges and publishes itself once the checks pass. If a check fails, fix the
branch; never weaken the check.

## 8. Weekly recheck of the top deals

Each run also rechecks the 10 best-ranked deals whose terms haven't been
checked, or added, in the last two months.

- Pick them with `node tools/recheck_pick.js
  <site repo>/quartz/static/bank-bonus/index.html`. It ranks with the app's
  own code and example settings.
- For each pick, read the bank's own offer page (`source.bank`, or find it by
  web search on the bank's own domain). The bank's page is the record.
- Set `checked` to the day you read it, and `source.bank` and `source.read`
  when you found the page. Replace `source.quotes` with the sentences you read
  this time.
- Read the fee too: the monthly fee, months before it starts, every way to
  waive it and any early closing fee, from the offer page or the bank's fee
  schedule.
- Read the reopen terms too: whether it can be had again (`reopenRule`), the
  wait (`monthsTillReopen`) and what it's counted from (`reopenFrom`).
- If a term changed, update it and list the change, old to new. If the offer
  is over, set `ended: true`, and `expires` to its end date when the page gives
  one. If the page can't settle it, set `needsVerification` and say why. If it
  settles what was open before, remove `needsVerification`.
- List the recheck in the same pull request, under its own heading.

## 9. A new offer three weeks after one ends

Banks often bring a year-end offer back in January with a new page, so three
weeks after a deal's end date, look for a new one from that bank.

- `recheck_pick.js` lists them under "Look for a new offer": from 21 to 120
  days after `expires`, until it's done.
- Search the bank's own site for a current offer of the same kind (personal
  checking, savings, business). Read its page as in section 8.
- If there's one, add it as a new deal with its own `id`, and list it with the
  old one next to it. If there's none, say where you looked.
- Either way, set `newOfferChecked` on the old deal to the day you looked. If
  the old one is gone from the bank's page, set `ended: true`.
