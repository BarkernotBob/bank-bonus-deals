'use strict'
// Needs the app's code: APP=<site>/quartz/static/bank-bonus/index.html node --test tests/
const test = require('node:test')
const assert = require('node:assert')
const fs = require('fs')
const path = require('path')
const { pick } = require('../tools/recheck_pick')
const { newOfferCheckDue } = require('../tools/new_offer_check')

const APP = process.env.APP || path.join(__dirname, '..', '..', 'BarkernotBob.github.io', 'quartz', 'static', 'bank-bonus', 'index.html')
const { deals } = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'deals.json'), 'utf8'))
const deal = (over) => ({ id: 'doc_a_20260901', institution: 'A Bank', bonus: 300, directDepositTotal: 500, daysToCompleteReq: 90, fee: { monthly: 0 }, source: { bank: 'https://a.example.com/', read: '2026-09-01' }, notes: 'A.', ...over })

test('finds deals last read over two months ago, best paid first', () => {
  const got = pick(APP, [deal(), deal({ id: 'doc_b', institution: 'B Bank', bonus: 500 }), deal({ id: 'doc_new', institution: 'C Bank', source: { read: '2026-12-01' } }), deal({ id: 'doc_over', institution: 'D Bank', ended: true })], '2026-12-26')
  assert.deepStrictEqual(got.picks.map((p) => p.id), ['doc_b', 'doc_a_20260901'])
})

test('the real list ranks, and gives ten to recheck once it is old', () => {
  const later = new Date(Date.now() + 90 * 86400000).toISOString().slice(0, 10)
  const open = deals.map(({ expires, ...d }) => d)
  const got = pick(APP, open, later)
  assert.ok(got.ranked > 20, `only ${got.ranked} ranked`)
  assert.strictEqual(got.picks.length, 10)
})

test('a new offer is looked for three weeks after one ends, once', () => {
  const o = { expires: '2026-12-01' }
  assert.strictEqual(newOfferCheckDue(o, '2026-12-21'), false)
  assert.strictEqual(newOfferCheckDue(o, '2026-12-22'), true)
  assert.strictEqual(newOfferCheckDue({ ...o, newOfferChecked: '2026-12-23' }, '2026-12-26'), false)
  assert.strictEqual(newOfferCheckDue(o, '2027-04-10'), false)
})
