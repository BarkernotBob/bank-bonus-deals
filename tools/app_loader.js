// Loads the bank bonus app's own code (quartz/static/bank-bonus/index.html in
// BarkernotBob.github.io) into Node with the page stubbed out, so tools here
// use the same rules as the app instead of a copy that can drift.
//   const app = loadApp(appFile, {config, accounts, offers}, today, ['rankOffer', ...])
'use strict'
const fs = require('fs')
const path = require('path')

// The app's module script: inline in index.html (older builds), or the file a
// <script type="module" src="..."> beside it names, with the modules it lists.
// A .js path is read as is.
function appSource (appFile) {
  const html = fs.readFileSync(appFile, 'utf8')
  if (appFile.endsWith('.js')) return html
  const lines = html.split('\n')
  const a = lines.findIndex((l) => l.startsWith('<script type="module">'))
  const b = lines.findIndex((l, i) => i > a && l.startsWith('</script>'))
  if (a >= 0 && b >= 0) return lines.slice(a + 1, b).join('\n')
  const m = html.match(/<script type="module" src="([\w./-]+\.js)"><\/script>/)
  if (!m || m[1].includes('..') || m[1].startsWith('/')) throw new Error('no app script found in ' + appFile)
  return withModules(path.join(path.dirname(appFile), m[1]))
}

// Since the app was split into modules, app.js names each one on its own line
// (import './store.js';) in source order. They are joined back into one script,
// in that order and app.js last, so the code runs here as it did in one file.
function withModules (entry) {
  const main = fs.readFileSync(entry, 'utf8')
  const parts = []
  for (const [, name] of main.matchAll(/^import '\.\/([\w-]+\.js)';$/gm)) {
    parts.push(fs.readFileSync(path.join(path.dirname(entry), name), 'utf8'))
  }
  return [...parts, main].join('\n')
}

function loadApp (appFile, data, today, names) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(today)) throw new Error('today must be YYYY-MM-DD')
  if (!names.every((n) => /^[A-Za-z_$][\w$]*$/.test(n))) throw new Error('bad export name')
  let src = appSource(appFile)
  src = src.replace(/^import .*$/gm, '').replace(/^export /gm, '')
  src = 'const esc = (s) => String(s == null ? "" : s);\n' + src
  src = src.replace(/function todayISO\(\)\{[\s\S]*?\n\}/, `function todayISO(){ return '${today}'; }`)
  // Don't start the app: its last block opens the page.
  src = src.replace(/^\(async \(\)=>\{\n[\s\S]*?^\}\)\(\);$/m, '')
  const noop = new Proxy(function () {}, { get: (t, k) => (k === Symbol.toPrimitive ? () => '' : noop), apply: () => noop, construct: () => noop })
  const env = {
    document: noop, window: noop, navigator: noop, location: noop,
    localStorage: { getItem: () => null, setItem () {}, removeItem () {} },
    matchMedia: () => ({ matches: false, addEventListener () {} }),
    setTimeout: () => 0, clearTimeout () {}, fetch: () => Promise.reject(new Error('offline')), console,
  }
  return new Function(...Object.keys(env), '__data', src + `
;config = __data.config; accounts = __data.accounts; offers = __data.offers;
return {${names.join(', ')}};`)(...Object.values(env), data)
}

module.exports = { loadApp }
