'use strict'
// Which deals are due a look for a new offer on the bank's site: three weeks
// after the offer's end date. Used by recheck_pick.js.
const DAY = 86400000
const addDays = (iso, n) => new Date(Date.parse(iso + 'T00:00:00Z') + n * DAY).toISOString().slice(0, 10)
const WAIT_DAYS = 21
const GIVE_UP_DAYS = 120

function newOfferCheckDue (o, today) {
  if (!o || o.status === 'deleted' || !/^\d{4}-\d{2}-\d{2}$/.test(o.expires || '')) return false
  const due = addDays(o.expires, WAIT_DAYS)
  if (today < due || today > addDays(o.expires, GIVE_UP_DAYS)) return false
  return !(o.newOfferChecked && o.newOfferChecked >= due)
}

function newOfferChecksDue (offers, today) {
  return offers.filter((o) => newOfferCheckDue(o, today)).sort((a, b) => a.expires.localeCompare(b.expires))
}

module.exports = { newOfferCheckDue, newOfferChecksDue, WAIT_DAYS, GIVE_UP_DAYS }
