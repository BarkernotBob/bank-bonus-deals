#!/usr/bin/env node
// Picks the deals for the weekly recheck: the 10 best-ranked deals whose terms
// haven't been checked, or added, in the last two months. Below them, banks to
// look at again because their offer ended three weeks ago.
//
// It ranks with the app's own code, read from the site repo, and the app's
// example settings, so the order is what a new user sees:
//   node tools/recheck_pick.js <site>/quartz/static/bank-bonus/index.html [deals.json] [YYYY-MM-DD]
// Prints one line per pick: rank, $/hr, id, institution, last checked, bank page.
'use strict'
const fs = require('fs')
const path = require('path')
const { loadApp } = require('./app_loader')
const { newOfferChecksDue } = require('./new_offer_check')

// The app keeps whether an offer is open in `status` and business offers under
// a person called Business. Without this it would rank nothing, silently.
const toOffer = ({ business, ...d }) => ({ ...d, person: business ? 'Business' : null, status: 'backlog' })

function pick (appFile, deals, today) {
  const offers = deals.map(toOffer)
  const { defaultConfig } = loadApp(appFile, { config: {}, accounts: [], offers: [] }, today, ['defaultConfig'])
  const app = loadApp(appFile, { config: defaultConfig(), accounts: [], offers }, today, ['rankOffer', 'offerGroup', 'offerChecked', 'recheckDue', 'bankPage'])
  const ranked = offers
    .map((o) => { const r = app.rankOffer(o); return { o, r, g: app.offerGroup(o, r) } })
    .filter(({ o, g }) => !o.ended && g !== 5 && g !== 6) // not open in Indiana, or ended
    .sort((x, y) => x.g - y.g || y.r.perHour - x.r.perHour)
  return {
    ranked: ranked.length,
    picks: ranked.map(({ o, r }, i) => ({ rank: i + 1, perHour: Math.round(r.perHour), id: o.id, institution: o.institution, checked: app.offerChecked(o) || 'never', page: app.bankPage(o) || 'no bank page', due: app.recheckDue(o, today) }))
      .filter((p) => p.due).slice(0, 10),
    followUps: newOfferChecksDue(offers, today),
  }
}

if (require.main === module) {
  const [appFile, dealsFile = path.join(__dirname, '..', 'deals.json'), todayArg] = process.argv.slice(2)
  if (!appFile) { console.error('usage: recheck_pick.js <bank-bonus index.html> [deals.json] [today]'); process.exit(2) }
  const { ranked, picks, followUps } = pick(appFile, JSON.parse(fs.readFileSync(dealsFile, 'utf8')).deals, todayArg || new Date().toISOString().slice(0, 10))
  if (!ranked) { console.error('No open deal could be ranked. Something is wrong with the list or the app.'); process.exit(1) }
  console.log(picks.length ? picks.map((p) => [`#${p.rank}`, `$${p.perHour}/hr`, p.id, p.institution, p.checked, p.page].join(' | ')).join('\n') : `Nothing due for a recheck (${ranked} deals ranked).`)
  console.log('\nLook for a new offer (ended 3+ weeks ago):')
  console.log(followUps.length ? followUps.map((o) => [o.id, o.institution, `ended ${o.expires}`, (o.source && o.source.bank) || 'no bank page'].join(' | ')).join('\n') : 'None due.')
}

module.exports = { pick }
