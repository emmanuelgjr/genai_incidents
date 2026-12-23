// Client-side filter/search/sort + interactive charts for the GenAI
// Security Incidents dataset. Pure vanilla JS, no build, no deps.

const PAGE_SIZE_DEFAULT = 50;
const PAGE_SIZE_OPTIONS = [50, 100, 250, 500, 1000];
let PAGE_SIZE = PAGE_SIZE_DEFAULT;
const SEV_RANK = { Critical: 4, High: 3, Medium: 2, Low: 1, Info: 0 };
const SEV_VARS = {
  Critical: "var(--critical)",
  High: "var(--high)",
  Medium: "var(--medium)",
  Low: "var(--low)",
  Info: "var(--info)",
};
// Redundant shape coding for the severity ramp : the
// stacked-bar segments in "Severity composition over time" are the one
// place severity is shown as an adjacent colour block with no persistent
// text label of its own (a badge or legend key always pairs colour with
// the word "Critical"/"High"/etc, satisfying WCAG 1.4.1 on its own -- this
// is the one exception, since a floating tooltip on hover doesn't help a
// user scanning the chart at a glance). These glyphs are drawn into the
// chart's own SVG legend (matching the ::before glyphs style.css adds to
// .sev-badge / .sev-legend .dot) so a colour-blind reader can match a bar
// segment to its severity by SHAPE, not only by hue -- and the five are
// deliberately picked to differ in apparent weight/fill too (solid square
// -> solid triangle -> solid diamond -> solid disc -> hollow ring), not
// just outline, so they still separate under a luminance-only simulation.
const SEV_GLYPH = { Critical: "■", High: "▲", Medium: "◆", Low: "●", Info: "○" };

// Keep the browser-chrome tint (mobile Safari/Chrome address bar colour)
// matching the actual theme, in both themes -- not just the pre-paint <head>
// script's initial guess. Values mirror style.css's --bg exactly; this is
// the one hex pair duplicated outside style.css, because <meta
// name="theme-color"> cannot read a CSS custom property.
const THEME_COLOR = { light: '#f3f7f7', dark: '#0a171c' };
function setThemeColorMeta(theme) {
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute('content', THEME_COLOR[theme] || THEME_COLOR.dark);
}
// OWASP Top 10 for LLM Applications 2026. Rank order matters: charts and
// filter dropdowns render in insertion order.
const LLM_NAMES = {
  LLM01: "Prompt Injection", LLM02: "Sensitive Info Disclosure",
  LLM03: "Excessive Agency", LLM04: "Supply Chain",
  LLM05: "Data & Model Poisoning", LLM06: "Unbounded Consumption",
  LLM07: "Misinformation", LLM08: "Hidden Context Exposure",
  LLM09: "Vector & Embedding", LLM10: "Improper Output Handling",
};
const ASI_NAMES = {
  ASI01: "Agent Goal Hijack", ASI02: "Tool Misuse & Exploit",
  ASI03: "Identity & Privilege Abuse", ASI04: "Agentic Supply Chain",
  ASI05: "Unexpected RCE", ASI06: "Memory & Context Poisoning",
  ASI07: "Insecure Inter-Agent Comm", ASI08: "Cascading Failures",
  ASI09: "Human-Agent Trust Exploit", ASI10: "Rogue Agents",
};

const els = {
  q: document.getElementById('q'),
  period: document.getElementById('period'),
  source: document.getElementById('source'),
  tier: document.getElementById('tier'),
  year: document.getElementById('year'),
  severity: document.getElementById('severity'),
  llm: document.getElementById('llm'),
  asi: document.getElementById('asi'),
  vector: document.getElementById('vector'),
  corpus: document.getElementById('corpus'),
  quality: document.getElementById('quality'),
  cveOnly: document.getElementById('cve_only'),
  pageSize: document.getElementById('page_size'),
  status: document.getElementById('result-status'),
  body: document.querySelector('#incidents tbody'),
  pager: document.getElementById('pager'),
  chips: document.getElementById('filter-chips'),
  stats: document.getElementById('stats'),
  meta: document.getElementById('dataset-meta'),
  table: document.getElementById('incidents'),
  backToTop: document.getElementById('back-to-top'),
  exportCsv: document.getElementById('export-csv'),
  record: document.getElementById('record'),
  latest: document.getElementById('latest'),
  latestList: document.getElementById('latest-list'),
};

const FILTER_KEYS = ['q','period','source','tier','year','severity','llm','asi','vector','corpus','quality','cveOnly'];
const FILTER_LABEL = {
  q: 'Search', period: 'Period', source: 'Source', tier: 'Tier', year: 'Year', severity: 'Severity',
  llm: 'OWASP LLM', asi: 'OWASP ASI', vector: 'Vector',
  corpus: 'Corpus', quality: 'Quality', cveOnly: 'CVE',
};

let DATA = [];
let FILTERED = [];
let PAGE = 1;
let SORT_BY = 'date';
let SORT_DIR = 'desc';
let EXPANDED = new Set();
let RECORD_ID = null;      // the entry open in the #record panel, if any
let GENERATED = '';        // the dataset's own date; "last N days" counts back from it
let PERIOD_FROM = '';      // ISO date for the current period filter

const REPO = 'https://github.com/emmanuelgjr/genai_incidents';
const PERIOD_OPTIONS = [['30', 'last 30 days'], ['90', 'last 90 days'], ['365', 'last 12 months']];

// A label is automatic unless a source supplied it or a person set it.
const AUTO_BASIS = new Set(['rule', 'default', 'mapping-table']);
const isAuto = basis => AUTO_BASIS.has(basis);
const BASIS_TEXT = {
  'source-provided': 'given by the source',
  'override': 'set by a person',
  'rule': 'set by a keyword rule',
  'mapping-table': 'looked up from a mapping table',
  'default': 'not assessed; this is the default',
};
const recordHref = id => `#id=${encodeURIComponent(id)}`;

// ----------------------------- Lazy detail loading ------------------------
// The initial fetch is data/incidents.core.json -- table/filter/chart
// fields PLUS primary_reference (~36.0% of the full dataset's bytes,
// measured -- see scripts/gen_docs_core_data.py's printed summary).
// primary_reference is core, not lazy, because matches() below searches it
// on every keystroke against the FULL dataset (see the CORE_FIELDS comment
// in that script for the search-correctness bug this fixes). The remaining
// fields (description, tags, content_license, nist_ai_rmf, mitre_atlas,
// source_freshness) live in one data/detail/<year>.json shard per
// publication year and are fetched only when a row in that year is
// actually expanded, or on CSV export. Once a year's shard resolves, its
// fields are merged directly onto the matching objects in DATA, so every
// later read (including re-renders) is synchronous with no cache-lookup
// indirection.
// Explicit per-year fetch status, not inferred from field presence: the
// earlier version treated "loaded" as `description !== undefined`, which
// made "not fetched yet" and "fetch failed" indistinguishable -- a failed
// shard left every row of that year showing "Loading details…" forever
// (renderDetail's early return never had a failure branch), and CSV export
// (below) used Promise.allSettled and silently exported blank cells for
// the failed year with no warning. Tracking 'unloaded' / 'loading' /
// 'loaded' / 'failed' explicitly lets renderDetail show a real error state
// with retry, and lets export detect and warn about partial data instead
// of shipping a CSV that looks complete but silently isn't (WS6-T5
// design-pass report, defect A3).
const DETAIL_STATUS = new Map(); // year (string) -> 'loading' | 'loaded' | 'failed'
const DETAIL_PROMISES = new Map();
const DETAIL_FIELDS = ['description', 'tags',
  'content_license', 'nist_ai_rmf', 'mitre_atlas', 'source_freshness'];

function hasDetail(e) { return e.description !== undefined; }
function detailStatus(year) { return DETAIL_STATUS.get(String(year)) || 'unloaded'; }

function ensureDetailLoaded(year) {
  const key = String(year);
  const status = DETAIL_STATUS.get(key);
  if (status === 'loaded') return Promise.resolve();
  if (status === 'loading') return DETAIL_PROMISES.get(key);
  DETAIL_STATUS.set(key, 'loading');
  const p = fetch(`data/detail/${encodeURIComponent(key)}.json`)
    .then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then(map => {
      for (const e of DATA) {
        if (String(e.year) === key && map[e.id]) Object.assign(e, map[e.id]);
      }
      DETAIL_STATUS.set(key, 'loaded');
    })
    .catch(err => {
      console.warn('detail shard load failed for', key, err);
      DETAIL_STATUS.set(key, 'failed');
      DETAIL_PROMISES.delete(key);
      throw err;
    });
  DETAIL_PROMISES.set(key, p);
  return p;
}

async function ensureDetailLoadedForRows(rows) {
  // Returns the list of years that failed to load, so callers (CSV export)
  // can warn instead of exporting silently-incomplete rows.
  const years = Array.from(new Set(rows.map(r => String(r.year))));
  const results = await Promise.allSettled(years.map(ensureDetailLoaded));
  return years.filter((_, i) => results[i].status === 'rejected');
}

// ----------------------------- Utilities ---------------------------------

const escapeHtml = s => (s || '').replace(/[&<>"']/g,
  c => ({ '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;' }[c]));

// Only allow http(s)/mailto/relative hrefs. escapeHtml stops attribute
// break-out but NOT a javascript:/data: scheme, which would execute on click,
// so any URL coming from incident data must pass through here first.
const safeUrl = s => {
  const u = (s || '').trim();
  // Allow only http(s)/mailto/relative, and reject whitespace/angle-brackets
  // (a valid URL has none; malformed scraped ones can carry raw HTML).
  if (!/^(https?:|mailto:|\/|#|\.{0,2}\/)/i.test(u)) return '#';
  if (/[\s<>"']/.test(u)) return '#';
  return u;
};

const uniqSorted = arr => Array.from(new Set(arr)).sort();

// A date known only to the year or month sorts below exact dates in that year or
// month. (Padding with bare zeros put "2026" above "2026-12-04", because "0"
// sorts after "-", so the table opened on undated entries.)
const dateScore = e => {
  const d = String(e.date || e.year || '0000');
  return d + '0000-00-00'.slice(d.length);
};

const fmtNum = n => Number(n).toLocaleString();

const isFilterActive = key => {
  const v = filterValue(key);
  return v !== '' && v !== false && v != null;
};

function filterValue(key) {
  const el = els[key === 'cveOnly' ? 'cveOnly' : key];
  if (!el) return '';
  return el.type === 'checkbox' ? el.checked : el.value;
}

function setFilter(key, value) {
  const el = els[key === 'cveOnly' ? 'cveOnly' : key];
  if (!el) return;
  if (el.type === 'checkbox') el.checked = !!value;
  else el.value = value || '';
}

function activeFiltersCount() {
  return FILTER_KEYS.filter(isFilterActive).length;
}

// ----------------------------- URL state ---------------------------------

function readFiltersFromUrl() {
  const raw = location.hash.slice(1) || location.search.slice(1);
  if (!raw) return;
  const p = new URLSearchParams(raw);
  for (const k of FILTER_KEYS) {
    if (k === 'cveOnly') {
      if (p.get('cve_only') === '1') els.cveOnly.checked = true;
    } else if (p.has(k)) {
      setFilter(k, p.get(k));
    }
  }
  if (p.has('sort')) SORT_BY = p.get('sort');
  if (p.has('dir'))  SORT_DIR = p.get('dir') === 'asc' ? 'asc' : 'desc';
  if (p.has('page')) PAGE = Math.max(1, parseInt(p.get('page'), 10) || 1);
  if (p.has('ps')) {
    const n = parseInt(p.get('ps'), 10);
    if (PAGE_SIZE_OPTIONS.includes(n)) PAGE_SIZE = n;
  }
}

function writeFiltersToUrl() {
  const p = new URLSearchParams();
  if (RECORD_ID) p.set('id', RECORD_ID);
  for (const k of FILTER_KEYS) {
    const v = filterValue(k);
    if (k === 'cveOnly') { if (v) p.set('cve_only', '1'); }
    else if (v) p.set(k, v);
  }
  if (SORT_BY !== 'date' || SORT_DIR !== 'desc') {
    p.set('sort', SORT_BY); p.set('dir', SORT_DIR);
  }
  if (PAGE > 1) p.set('page', String(PAGE));
  if (PAGE_SIZE !== PAGE_SIZE_DEFAULT) p.set('ps', String(PAGE_SIZE));
  const qs = p.toString();
  history.replaceState(null, '', qs ? '#' + qs : location.pathname);
}

// ----------------------------- Filtering / sorting -----------------------

function periodStart(days) {
  if (!days || !GENERATED) return '';
  const d = new Date(GENERATED + 'T00:00:00Z');
  d.setUTCDate(d.getUTCDate() - Number(days));
  return d.toISOString().slice(0, 10);
}

// One lower-cased search string per entry, built once: rebuilding 16,000 of
// them on every keystroke is what made typing lag.
function haystack(e) {
  if (e._hay === undefined) {
    e._hay = (
      e.id + ' ' + e.title + ' ' + (e.attack_vector || '') + ' ' +
      (e.affected || '') + ' ' +
      (e.cve_ids || []).join(' ') + ' ' +
      (e.owasp_llm || []).join(' ') + ' ' + (e.owasp_asi || []).join(' ') + ' ' +
      (e.primary_reference || '')
    ).toLowerCase();
  }
  return e._hay;
}

function matches(e) {
  if (PERIOD_FROM        && !(String(e.date || '') >= PERIOD_FROM)) return false;
  if (els.source.value   && e.source_group !== els.source.value) return false;
  if (els.tier.value     && e.tier !== els.tier.value) return false;
  if (els.year.value     && String(e.year) !== els.year.value) return false;
  if (els.severity.value && e.severity !== els.severity.value)  return false;
  if (els.llm.value      && !(e.owasp_llm || []).includes(els.llm.value)) return false;
  if (els.asi.value      && !(e.owasp_asi || []).includes(els.asi.value)) return false;
  if (els.vector.value   && e.attack_vector !== els.vector.value) return false;
  if (els.corpus.value   && e.corpus !== els.corpus.value)      return false;
  if (els.quality.value  && e.quality_tier !== els.quality.value) return false;
  if (els.cveOnly.checked && !(e.cve_ids || []).length)         return false;
  const q = els.q.value.trim().toLowerCase();
  if (q && !haystack(e).includes(q)) return false;
  return true;
}

function comparator() {
  const dir = SORT_DIR === 'asc' ? 1 : -1;
  if (SORT_BY === 'date') return (a, b) => dateScore(a).localeCompare(dateScore(b)) * dir;
  if (SORT_BY === 'severity') return (a, b) => ((SEV_RANK[a.severity] ?? -1) - (SEV_RANK[b.severity] ?? -1)) * dir;
  return (a, b) => 0;
}

// ----------------------------- Stats hero --------------------------------

function renderStats(allRows) {
  const total = allRows.length;
  // Replace the static hero fallback (the count templated into index.html) with the exact live count.
  const heroCount = document.getElementById('hero-count');
  if (heroCount) heroCount.textContent = fmtNum(total);
  const heroDisputed = document.getElementById('hero-disputed');
  const disputed = allRows.filter(r => r.status === 'disputed').length;
  if (heroDisputed) heroDisputed.textContent = fmtNum(disputed);
  const crit = allRows.filter(r => r.severity === 'Critical').length;
  const withCve = allRows.filter(r => (r.cve_ids || []).length).length;
  const curated = allRows.filter(r => r.quality_tier === 'curated').length;
  const reviewed = allRows.filter(r => r.quality_tier === 'reviewed').length;
  const landmark = allRows.filter(r => r.tier === 'landmark').length;
  const years = uniqSorted(allRows.map(r => r.year).filter(Boolean));
  const latest = years[years.length - 1];
  const earliest = years[0];

  els.stats.innerHTML = `
    <div class="stat"><span class="num">${fmtNum(total)}</span><span class="label">Incidents</span><span class="sub">${earliest}–${latest}; of which ${fmtNum(disputed)} disputed (still counted)</span></div>
    <div class="stat"><span class="num sev-Critical" style="color: var(--critical)">${fmtNum(crit)}</span><span class="label">Critical</span><span class="sub">${(100*crit/total).toFixed(1)}% of total</span></div>
    <div class="stat"><span class="num">${fmtNum(withCve)}</span><span class="label">With CVE</span><span class="sub">${(100*withCve/total).toFixed(1)}% of total</span></div>
    <div class="stat"><span class="num">${fmtNum(curated + reviewed)}</span><span class="label">Curated + Reviewed</span><span class="sub">${fmtNum(curated)} curated</span></div>
    <div class="stat"><span class="num">${fmtNum(landmark)}</span><span class="label">Landmark</span><span class="sub">catalogued or hand-added; the rest is a wider feed</span></div>
  `;
}

// ----------------------------- Filter chips ------------------------------

function renderChips() {
  const parts = [];
  for (const k of FILTER_KEYS) {
    if (!isFilterActive(k)) continue;
    const v = filterValue(k);
    const display = v === true ? 'present'
      : k === 'period' ? (PERIOD_OPTIONS.find(o => o[0] === v) || [v, v])[1] : String(v);
    parts.push(
      `<span class="chip" data-key="${k}">
        <span class="chip-key">${escapeHtml(FILTER_LABEL[k])}</span>
        ${escapeHtml(display)}
        <button type="button" aria-label="remove ${escapeHtml(FILTER_LABEL[k])} filter">×</button>
      </span>`
    );
  }
  if (parts.length) {
    parts.push('<button type="button" class="chip chip-clear" id="clear-filters">Clear all</button>');
  }
  els.chips.innerHTML = parts.join('');
  els.chips.querySelectorAll('.chip[data-key] button').forEach(btn => {
    btn.addEventListener('click', () => {
      const key = btn.parentElement.dataset.key;
      setFilter(key, key === 'cveOnly' ? false : '');
      PAGE = 1;
      EXPANDED.clear();
      rerender();
    });
  });
  const clear = document.getElementById('clear-filters');
  if (clear) {
    clear.addEventListener('click', clearFilters);
  }
}

function clearFilters() {
  for (const k of FILTER_KEYS) setFilter(k, '');
  PAGE = 1;
  EXPANDED.clear();
  rerender();
}

// ----------------------------- Table -------------------------------------

// BOUNCE #2 / D3: renderTable() replaces els.body.innerHTML wholesale on
// every toggle, which destroys and recreates every row's .row-toggle
// button as a brand-new DOM node -- including whichever one the keyboard
// user just pressed Enter on. The browser has nothing sensible to move
// focus to afterwards and drops it to <body>, so a second Enter press is a
// no-op and the only way back to any toggle is Tab-ing from the top of the
// page (measured: 23 hops). Mouse clicks don't reliably focus a button in
// every browser, so this only bites keyboard users -- exactly the users
// A4 was for. Fix: remember whether the CURRENTLY FOCUSED element is the
// row's own toggle/retry control before re-rendering, and if so, refocus
// the equivalent freshly-rendered node afterwards (never steal focus that
// wasn't already there -- a mouse click that didn't focus anything first
// shouldn't suddenly move focus after rerender()).
function focusRowControl(id, selector) {
  // The control being restored may live in the data row itself
  // (.row-toggle, inside tr[data-row]) or in the following detail row
  // (.detail-retry, inside the SIBLING tr#detail-<id> -- not a descendant
  // of tr[data-row]), so search both explicitly rather than assuming one
  // is an ancestor of the other.
  const dataRow = els.body.querySelector(`tr[data-row="${id}"]`);
  const detailRow = document.getElementById(`detail-${id}`);
  const el = (dataRow && dataRow.querySelector(selector)) || (detailRow && detailRow.querySelector(selector));
  if (el) { el.focus(); return; }
  // The control that was focused no longer exists after this render (e.g.
  // a successful retry removes .detail-retry) -- fall back to the row's
  // own toggle so focus lands somewhere on the same row rather than being
  // silently dropped again.
  const fallback = dataRow && dataRow.querySelector('.row-toggle');
  if (fallback) fallback.focus();
}

function renderTable(slice, start) {
  const rows = slice.map((e, i) => {
    const cves = (e.cve_ids || []);
    const cveCell = cves.length === 0 ? '' :
      cves.length === 1 ? `<code>${escapeHtml(cves[0])}</code>` :
      `<code>${escapeHtml(cves[0])}</code> +${cves.length - 1}`;
    // The ID links to the entry's own record panel (#id=INC-...), a stable link
    // that loads one small shard, not the multi-megabyte per-year page.
    // stopPropagation so following the link doesn't also toggle the row.
    const incidentUrl = recordHref(e.id);
    const idCell = `<a href="${incidentUrl}" onclick="event.stopPropagation()">${escapeHtml(e.id)}</a>`;
    const llm = (e.owasp_llm || []).join(', ');
    const asi = (e.owasp_asi || []).join(', ');
    const expanded = EXPANDED.has(e.id);
    const cls = expanded ? ' class="expanded"' : '';
    const detailId = `detail-${escapeHtml(e.id)}`;
    // Explicit, keyboard-and-screen-reader-reachable expand control (A4):
    // a native <button> gets Tab focus, Enter/Space activation and an
    // implicit "button" role for free, so no custom keydown handling or
    // ARIA role override on the <tr> itself is needed (overriding a <tr>'s
    // implicit "row" role to "button" would also orphan the ID link inside
    // it as nested interactive content). The whole-row click handler below
    // still toggles too, for mouse users -- the button calls
    // stopPropagation so a click on it doesn't double-toggle via bubbling.
    const toggleBtn = `<button type="button" class="row-toggle" aria-expanded="${expanded}" aria-controls="${detailId}" aria-label="${expanded ? 'Hide' : 'Show'} details for ${escapeHtml(e.id)}"><span aria-hidden="true">${expanded ? '−' : '+'}</span></button>`;
    // .sev-glyph is a real, separately-hideable span (same pattern as the
    // row-toggle's aria-hidden +/- above) carrying the colour-blind-safety
    // glyph (SEV_GLYPH, above) as REAL TEXT CONTENT, not CSS ::before
    // content -- verified via Chrome's own CDP Accessibility.getFullAXTree
    // (not assumed) that aria-hidden on a span whose only content comes
    // from ::before does NOT suppress it from the actual accessibility
    // tree in the Chromium build these gates run against (StaticText still
    // reported the glyph, ignored:false, even with aria-hidden on the
    // host). aria-hidden DOES correctly suppress REAL text content --
    // proven against this page's own toggleBtn "+"/"−" span above (0
    // StaticText hits for it) -- so the glyph moved to real text to match
    // that working precedent. Split from the severity WORD (escapeHtml(e.
    // severity)) that follows it specifically so aria-hidden can silence
    // the glyph without also silencing the word a screen reader needs.
    const sevBadge = `<span class="sev-badge sev-${escapeHtml(e.severity)}"><span class="sev-glyph" aria-hidden="true">${SEV_GLYPH[e.severity] || ''}</span>${escapeHtml(e.severity || '')}</span>${basisMark(e.severity_basis)}`;
    const main = `<tr${cls} data-row="${e.id}">
      <td class="date"><span class="date-cell">${toggleBtn}${escapeHtml(e.date || String(e.year || ''))}</span></td>
      <td class="id">${idCell}</td>
      <td class="title-cell">${escapeHtml(e.title)}</td>
      <td>${sevBadge}</td>
      <td class="llm col-llm">${escapeHtml(llm)}</td>
      <td class="asi col-asi">${escapeHtml(asi)}</td>
      <td class="cves col-cves">${cveCell}</td>
    </tr>`;
    if (!expanded) return main;
    return main + renderDetail(e, detailId);
  }).join('');

  els.body.innerHTML = rows || (
    activeFiltersCount() > 0
      ? `<tr><td colspan="7" class="status">
          <p>No incidents match the current filters.</p>
          <button type="button" class="btn-secondary" id="clear-filters-empty">Clear filters</button>
        </td></tr>`
      : '<tr><td colspan="7" class="status"><p>No incidents.</p></td></tr>'
  );
  const clearEmpty = document.getElementById('clear-filters-empty');
  if (clearEmpty) {
    clearEmpty.addEventListener('click', () => {
      for (const k of FILTER_KEYS) setFilter(k, k === 'cveOnly' ? false : '');
      PAGE = 1;
      EXPANDED.clear();
      rerender();
    });
  }

  function toggleRow(id) {
    // Was the keyboard focus already on THIS row's own toggle button
    // before we blow away and recreate the DOM? Only then is it our job
    // to put it back -- see focusRowControl() above.
    const active = document.activeElement;
    const hadFocus = !!(active && active.classList && active.classList.contains('row-toggle')
      && active.closest('tr[data-row]') && active.closest('tr[data-row]').dataset.row === id);

    if (EXPANDED.has(id)) {
      EXPANDED.delete(id);
      rerender();
      if (hadFocus) focusRowControl(id, '.row-toggle');
      return;
    }
    EXPANDED.add(id);
    // Render immediately with whatever fields are already loaded (shows a
    // "Loading details…" placeholder if this row's year hasn't been
    // fetched yet), then re-render once the year's detail shard resolves
    // (or failed -- ensureDetailLoaded's rejection still re-renders so the
    // error state in renderDetail below can show).
    rerender();
    if (hadFocus) focusRowControl(id, '.row-toggle');
    const row = DATA.find(r => r.id === id);
    if (row && !hasDetail(row)) {
      ensureDetailLoaded(row.year)
        .then(() => { rerender(); if (hadFocus) focusRowControl(id, '.row-toggle'); })
        .catch(() => { rerender(); if (hadFocus) focusRowControl(id, '.row-toggle'); });
    }
  }

  els.body.querySelectorAll('tr[data-row]').forEach(tr => {
    tr.addEventListener('click', () => toggleRow(tr.dataset.row));
  });
  els.body.querySelectorAll('.row-toggle').forEach(btn => {
    btn.addEventListener('click', (ev) => {
      ev.stopPropagation();
      toggleRow(btn.closest('tr[data-row]').dataset.row);
    });
  });
  els.body.querySelectorAll('.detail-retry').forEach(btn => {
    btn.addEventListener('click', (ev) => {
      ev.stopPropagation();
      // .detail-retry lives inside <tr class="detail" id="detail-<ID>">
      // (a SIBLING of the data row, not a descendant of it), so the data
      // row's id has to come from that id attribute, not from a
      // tr[data-row] ancestor.
      const detailTr = btn.closest('tr.detail');
      const id = detailTr ? detailTr.id.replace(/^detail-/, '') : null;
      const year = btn.dataset.year;
      const hadFocus = document.activeElement === btn;
      rerender(); // shows "Loading details…" immediately (status flips to 'loading' synchronously below)
      if (hadFocus && id) focusRowControl(id, '.detail-retry');
      ensureDetailLoaded(year)
        .then(() => { rerender(); if (hadFocus && id) focusRowControl(id, '.detail-retry'); })
        .catch(() => { rerender(); if (hadFocus && id) focusRowControl(id, '.detail-retry'); });
    });
  });
}

// "*" beside an automatic label, with the reason for mouse and screen reader users.
function basisMark(basis) {
  if (!isAuto(basis)) return '';
  const why = BASIS_TEXT[basis];
  return `<span class="basis-mark" title="${why}" aria-hidden="true">*</span><span class="sr-only">(${why})</span>`;
}

// ----------------------------- Record panel ------------------------------
// #id=INC-01234 opens one entry with everything known about it: a link people
// can share and cite, and the place to report an error in that entry.

function citationText(e) {
  return `"${e.title}" (${e.date || e.year}). ${e.id}, GenAI & Agentic AI Security Incidents, ` +
    `${location.origin}${location.pathname}${recordHref(e.id)}` +
    (e.primary_reference ? `. Primary source: ${e.primary_reference}` : '');
}

function renderRecord(focus) {
  const box = els.record;
  if (!RECORD_ID) { box.hidden = true; box.innerHTML = ''; return; }
  const e = DATA.find(r => r.id === RECORD_ID);
  box.hidden = false;
  const close = '<button type="button" class="btn-secondary" id="record-close">Close</button>';
  if (!e) {
    box.innerHTML = `<div class="record-head"><h2 id="record-title" tabindex="-1">${escapeHtml(RECORD_ID)} is not listed</h2>${close}</div>
      <p>The ID may be mistyped, or the entry may have been merged or retracted.
      <a href="${REPO}/blob/main/CORRECTIONS.md">See corrections</a>.</p>`;
  } else {
    const codes = (label, list, names) => (list || []).length
      ? `<dt>${label}</dt><dd>${list.map(c => `<code>${escapeHtml(c)}</code>${names && names[c] ? ' ' + escapeHtml(names[c]) : ''}`).join('<br>')}</dd>` : '';
    const status = detailStatus(e.year);
    const body = hasDetail(e) ? `<p>${escapeHtml(e.description || 'No description.')}</p>`
      : status === 'failed' ? '<p role="alert">Couldn\'t load the description. <button type="button" class="btn-secondary" id="record-retry">Retry</button></p>'
      : '<p class="hint" aria-busy="true">Loading details…</p>';
    const sevWhy = BASIS_TEXT[e.severity_basis], vecWhy = BASIS_TEXT[e.vector_basis];
    box.innerHTML = `
      <div class="record-head">
        <div>
          <p class="kicker">${escapeHtml(e.id)} · ${escapeHtml(e.date || String(e.year))}${e.status ? ' · ' + escapeHtml(e.status) : ''}</p>
          <h2 id="record-title" tabindex="-1">${escapeHtml(e.title)}</h2>
        </div>
        ${close}
      </div>
      ${body}
      <dl class="record-fields">
        <dt>Severity</dt><dd>${escapeHtml(e.severity || '')}${sevWhy ? ` <span class="why">${sevWhy}</span>` : ''}</dd>
        <dt>Attack vector</dt><dd><code>${escapeHtml(e.attack_vector || '')}</code>${vecWhy ? ` <span class="why">${vecWhy}</span>` : ''}</dd>
        ${e.affected ? `<dt>Affected</dt><dd>${escapeHtml(e.affected)}</dd>` : ''}
        ${codes('CVE', e.cve_ids)}
        ${codes('OWASP LLM', e.owasp_llm, LLM_NAMES)}
        ${codes('OWASP ASI', e.owasp_asi, ASI_NAMES)}
        ${codes('NIST AI RMF', e.nist_ai_rmf)}
        ${codes('MITRE ATLAS', e.mitre_atlas)}
        <dt>Review level</dt><dd>${escapeHtml(e.quality_tier || '')}</dd>
      </dl>
      <div class="record-actions">
        ${e.primary_reference ? `<a class="btn-primary" href="${escapeHtml(safeUrl(e.primary_reference))}" rel="noopener" target="_blank">Open the source ↗</a>` : ''}
        <button type="button" class="btn-secondary" data-copy="link">Copy link</button>
        <button type="button" class="btn-secondary" data-copy="cite">Copy citation</button>
        <a href="${REPO}/issues/new?template=data_correction.yml&incident_id=${encodeURIComponent(e.id)}" rel="noopener" target="_blank">Report an error ↗</a>
        <span class="hint" id="copy-status" role="status"></span>
      </div>`;
    // Re-rendering replaces the heading, so carry focus over if it was there.
    const again = () => { if (RECORD_ID === e.id) renderRecord(document.activeElement === document.getElementById('record-title')); };
    const load = () => ensureDetailLoaded(e.year)
      .then(again)
      .catch(again);
    if (!hasDetail(e) && status === 'unloaded') load();
    else if (!hasDetail(e) && status === 'loading') DETAIL_PROMISES.get(String(e.year)).then(again, again);
    const retry = document.getElementById('record-retry');
    if (retry) retry.addEventListener('click', () => { load(); renderRecord(true); });
    box.querySelectorAll('[data-copy]').forEach(btn => btn.addEventListener('click', async () => {
      const text = btn.dataset.copy === 'link'
        ? `${location.origin}${location.pathname}${recordHref(e.id)}` : citationText(e);
      const out = document.getElementById('copy-status');
      try { await navigator.clipboard.writeText(text); out.textContent = 'Copied.'; }
      catch (_) { out.textContent = text; }
    }));
  }
  document.getElementById('record-close').addEventListener('click', closeRecord);
  if (focus) {
    document.getElementById('record-title').focus({ preventScroll: true });
    box.scrollIntoView({ block: 'start' });
  }
}

function closeRecord() {
  const id = RECORD_ID;
  RECORD_ID = null;
  renderRecord(false);
  writeFiltersToUrl();
  const link = els.body.querySelector(`tr[data-row="${CSS.escape(id)}"] td.id a`);
  (link || els.q).focus();
}

// writeFiltersToUrl() uses replaceState, which fires no hashchange, so this runs
// only for link clicks, Back / Forward and pasted URLs.
function onHashChange() {
  const raw = location.hash.slice(1);
  if (raw && !raw.includes('=')) return;  // an in-page anchor such as #use-the-data
  const p = new URLSearchParams(raw);
  const id = p.get('id');
  p.delete('id');
  // A bare #id= link opens a record over the current filters. Any other URL is a
  // saved view, so the filters must match it.
  if (!id || [...p.keys()].length) {
    for (const k of FILTER_KEYS) setFilter(k, '');
    SORT_BY = 'date';
    SORT_DIR = 'desc';
    PAGE = 1;
    PAGE_SIZE = PAGE_SIZE_DEFAULT;
    readFiltersFromUrl();
    if (els.pageSize) els.pageSize.value = String(PAGE_SIZE);
    EXPANDED.clear();
  }
  RECORD_ID = id ? id.toUpperCase() : null;
  rerender();
  renderRecord(!!id);
}

// ----------------------------- Latest cases ------------------------------

function renderLatest() {
  const rows = DATA.filter(e => e.tier === 'landmark' && /^\d{4}-\d{2}-\d{2}/.test(e.date || ''))
    .sort((a, b) => b.date.localeCompare(a.date) || b.id.localeCompare(a.id)).slice(0, 6);
  els.latest.hidden = !rows.length;
  els.latestList.innerHTML = rows.map(e =>
    `<li><time datetime="${escapeHtml(e.date.slice(0, 10))}">${escapeHtml(e.date.slice(0, 10))}</time>
      <a href="${recordHref(e.id)}">${escapeHtml(e.title)}</a></li>`).join('');
}

function renderBasisSummary() {
  const n = DATA.filter(e => isAuto(e.severity_basis)).length;
  document.getElementById('basis-summary').textContent =
    `That is ${fmtNum(n)} of ${fmtNum(DATA.length)} severity ratings.`;
}

function renderDetail(e, detailId) {
  const idAttr = detailId ? ` id="${detailId}"` : '';
  if (!hasDetail(e)) {
    const status = detailStatus(e.year);
    if (status === 'failed') {
      return `<tr class="detail"${idAttr}><td colspan="7"><div class="detail-body detail-error">
        <p class="hint" role="alert">
          Couldn't load details for this row (network error).
          <button type="button" class="btn-secondary detail-retry" data-year="${escapeHtml(String(e.year))}">Retry</button>
        </p>
      </div></td></tr>`;
    }
    return `<tr class="detail"${idAttr}><td colspan="7"><div class="detail-body">
      <p class="hint" aria-busy="true">Loading details…</p>
    </div></td></tr>`;
  }
  const cves = (e.cve_ids || []).map(c => `<code>${escapeHtml(c)}</code>`).join(' ');
  const tags = (e.tags || []).map(t => `<span class="tag">${escapeHtml(t)}</span>`).join('');
  const llm = (e.owasp_llm || []).join(', ');
  const asi = (e.owasp_asi || []).join(', ');
  const refLink = e.primary_reference
    ? `<a href="${escapeHtml(safeUrl(e.primary_reference))}" rel="noopener" target="_blank" title="Cite this incident from its primary source, not this site">cite this incident ↗</a>`
    : '';
  const shardLink = `<a href="${recordHref(e.id)}">open full record</a>`;
  return `<tr class="detail"${idAttr}><td colspan="7"><div class="detail-body">
    <p>${escapeHtml(e.description || 'No description.')}</p>
    <div class="detail-meta">
      ${e.affected ? `<span><strong>Affected:</strong> ${escapeHtml(e.affected)}</span>` : ''}
      ${e.attack_vector ? `<span><strong>Vector:</strong> <code>${escapeHtml(e.attack_vector)}</code>${basisMark(e.vector_basis)}</span>` : ''}
      ${e.corpus ? `<span><strong>Corpus:</strong> ${escapeHtml(e.corpus)}</span>` : ''}
      ${e.quality_tier ? `<span><strong>Quality:</strong> ${escapeHtml(e.quality_tier)}</span>` : ''}
      ${llm ? `<span><strong>OWASP LLM:</strong> ${escapeHtml(llm)}</span>` : ''}
      ${asi ? `<span><strong>OWASP ASI:</strong> ${escapeHtml(asi)}</span>` : ''}
      ${cves ? `<span><strong>CVEs:</strong> ${cves}</span>` : ''}
    </div>
    ${tags ? `<div class="detail-tags">${tags}</div>` : ''}
    <div class="detail-meta" style="margin-top:0.5rem">${refLink} ${shardLink}</div>
  </div></td></tr>`;
}

function renderPager(total) {
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const start = (PAGE - 1) * PAGE_SIZE;
  els.pager.innerHTML = `
    <button id="prev" ${PAGE === 1 ? 'disabled' : ''}>← Previous</button>
    <button id="next" ${PAGE >= totalPages ? 'disabled' : ''}>Next →</button>
    <span class="pager-info">Page ${fmtNum(PAGE)} of ${fmtNum(totalPages)}</span>
  `;
  document.getElementById('prev').onclick = () => { PAGE = Math.max(1, PAGE - 1); writeFiltersToUrl(); rerender(); scrollToTable(); };
  document.getElementById('next').onclick = () => { PAGE = Math.min(totalPages, PAGE + 1); writeFiltersToUrl(); rerender(); scrollToTable(); };
}

function scrollToTable() {
  document.querySelector('.table-wrap').scrollIntoView({ block: 'start' });
}

function updateSortIndicators() {
  els.table.querySelectorAll('th.sortable').forEach(th => {
    th.classList.remove('sort-asc','sort-desc');
    const active = th.dataset.sort === SORT_BY;
    if (active) th.classList.add(SORT_DIR === 'asc' ? 'sort-asc' : 'sort-desc');
    th.setAttribute('aria-sort', active ? (SORT_DIR === 'asc' ? 'ascending' : 'descending') : 'none');
  });
}

function rerender() {
  PERIOD_FROM = periodStart(els.period.value);
  FILTERED = DATA.filter(matches).sort(comparator());
  const totalPages = Math.max(1, Math.ceil(FILTERED.length / PAGE_SIZE));
  if (PAGE > totalPages) PAGE = 1;
  const start = (PAGE - 1) * PAGE_SIZE;
  const slice = FILTERED.slice(start, start + PAGE_SIZE);

  renderTable(slice, start);
  renderPager(FILTERED.length);
  renderChips();
  updateSortIndicators();
  renderFlow();

  const total = FILTERED.length;
  els.status.textContent = total === 0
    ? 'No incidents match your filters.'
    : `${fmtNum(total)} of ${fmtNum(DATA.length)} incidents — showing ${fmtNum(start + 1)}–${fmtNum(start + slice.length)}.`;

  if (els.exportCsv) {
    els.exportCsv.disabled = total === 0;
    els.exportCsv.title = total === 0
      ? 'No matching rows to export'
      : `Download these ${fmtNum(total)} rows as CSV`;
  }

  writeFiltersToUrl();
}

// ----------------------------- Charts ------------------------------------

const CHART_ID = {
  year: 'chart-year', severity: 'chart-severity-stack',
  llm: 'chart-owasp-llm', asi: 'chart-owasp-asi',
  vectors: 'chart-vectors', vendors: 'chart-vendors',
};

const tooltipEl = document.createElement('div');
tooltipEl.className = 'chart-tooltip';
document.body.appendChild(tooltipEl);

function showTip(text, x, y) {
  tooltipEl.textContent = text;
  const half = tooltipEl.offsetWidth / 2 + 6;
  tooltipEl.style.left = Math.min(Math.max(x, half), window.innerWidth - half) + 'px';
  tooltipEl.style.top = y + 'px';
  tooltipEl.classList.add('visible');
}
function hideTip() { tooltipEl.classList.remove('visible'); }

function svg(width, height, content) {
  return `<svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="xMinYMin meet">${content}</svg>`;
}

function topN(counts, n) {
  return Object.entries(counts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, n);
}

// Chart areas use the --*-fill tokens; SEV_VARS are the text-safe versions.
function colorForSeverity(sev) { return `var(--${String(sev).toLowerCase()}-fill)`; }

function renderBarChart(containerId, items, onClick, opts = {}) {
  const el = document.getElementById(containerId);
  if (!el) return;
  if (!items.length) { el.innerHTML = '<p class="hint">No data.</p>'; return; }

  const W = opts.width || 640;
  const ROW_H = opts.rowH || 20;
  const M_LEFT = opts.leftPad || 170;
  const M_RIGHT = 56;
  const M_TOP = 6;
  const M_BOTTOM = 6;
  const chartW = W - M_LEFT - M_RIGHT;
  const H = M_TOP + M_BOTTOM + items.length * ROW_H;
  const maxV = Math.max(...items.map(i => i.value));

  const bars = items.map((it, i) => {
    const y = M_TOP + i * ROW_H + 4;
    const bw = (it.value / maxV) * chartW;
    // Truncate to what actually fits the label gutter (M_LEFT) at the mono
    // label size (~6.8px/char), so labels never overflow the chart box.
    const maxChars = Math.max(6, Math.floor((M_LEFT - 12) / 6.8));
    const labelTrunc = it.label.length > maxChars ? it.label.slice(0, maxChars - 1) + '…' : it.label;
    const color = it.color || 'var(--bar)';
    const filterPayload = JSON.stringify(it.filter || null).replace(/"/g, '&quot;');
    return `
      <text class="row-label" x="${M_LEFT - 8}" y="${y + 13}" text-anchor="end">${escapeHtml(labelTrunc)}</text>
      <rect class="bar" x="${M_LEFT}" y="${y}" width="${bw}" height="${ROW_H - 8}"
        rx="3" fill="${color}"
        data-filter="${filterPayload}"
        data-tip="${escapeHtml(it.label)}: ${fmtNum(it.value)}"/>
      <text class="value-label" x="${M_LEFT + bw + 6}" y="${y + 13}">${fmtNum(it.value)}</text>
    `;
  }).join('');

  el.innerHTML = svg(W, H, bars);
  wireChart(el, onClick);
}

function renderColumnChart(containerId, items, onClick, opts = {}) {
  const el = document.getElementById(containerId);
  if (!el) return;
  if (!items.length) { el.innerHTML = '<p class="hint">No data.</p>'; return; }
  const W = opts.width || 720;
  const H = opts.height || 200;
  const M_LEFT = 40, M_RIGHT = 10, M_TOP = 10, M_BOTTOM = 26;
  const chartW = W - M_LEFT - M_RIGHT;
  const chartH = H - M_TOP - M_BOTTOM;
  // Round the axis top up so all four gridlines fall on clean numbers.
  const peak = Math.max(...items.map(i => i.value));
  const unit = 10 ** Math.floor(Math.log10(peak / 4 || 1));
  const step = Math.max(1, [1, 2, 2.5, 5, 10].map(m => m * unit).find(s => s * 4 >= peak));
  const maxV = step * 4;
  const barW = chartW / items.length;

  const grid = [];
  for (let g = 0; g <= 4; g++) {
    const y = M_TOP + chartH * g / 4;
    const v = Math.round(maxV * (4 - g) / 4);
    grid.push(`<line class="gridline" x1="${M_LEFT}" y1="${y}" x2="${W - M_RIGHT}" y2="${y}"/>`);
    grid.push(`<text class="tick" x="${M_LEFT - 6}" y="${y + 3}" text-anchor="end">${fmtNum(v)}</text>`);
  }
  const bars = items.map((it, i) => {
    const bw = barW * 0.78;
    const x = M_LEFT + i * barW + (barW - bw) / 2;
    const bh = (it.value / maxV) * chartH;
    const y = M_TOP + chartH - bh;
    const filterPayload = JSON.stringify(it.filter || null).replace(/"/g, '&quot;');
    const labelEvery = items.length > 18 ? 2 : 1;
    const showLabel = (i === 0) || (i === items.length - 1) || (i % labelEvery === 0);
    return `
      <rect class="bar" x="${x}" y="${y}" width="${bw}" height="${bh}" rx="2"
        fill="${it.color || 'var(--bar)'}"
        data-filter="${filterPayload}"
        data-tip="${escapeHtml(it.label)}: ${fmtNum(it.value)}"/>
      ${showLabel ? `<text class="tick" x="${x + bw / 2}" y="${H - M_BOTTOM + 14}" text-anchor="middle">${escapeHtml(it.label)}</text>` : ''}
    `;
  }).join('');

  el.innerHTML = svg(W, H, grid.join('') + bars);
  wireChart(el, onClick);
}

function renderStackedColumnChart(containerId, years, byYearBySeverity, onClick) {
  const el = document.getElementById(containerId);
  if (!el) return;
  const sevOrder = ['Critical','High','Medium','Low','Info'];
  const W = 720, H = 200;
  const M_LEFT = 40, M_RIGHT = 100, M_TOP = 10, M_BOTTOM = 26;
  const chartW = W - M_LEFT - M_RIGHT;
  const chartH = H - M_TOP - M_BOTTOM;
  // Share of each year, not counts: the count story is the chart above, and one
  // tall year would flatten every other bar.
  const totals = years.map(y => sevOrder.reduce((a,s) => a + (byYearBySeverity[y][s] || 0), 0) || 1);
  const barW = chartW / years.length;

  const grid = [];
  for (let g = 0; g <= 4; g++) {
    const y = M_TOP + chartH * g / 4;
    const v = 25 * (4 - g);
    grid.push(`<line class="gridline" x1="${M_LEFT}" y1="${y}" x2="${W - M_RIGHT}" y2="${y}"/>`);
    grid.push(`<text class="tick" x="${M_LEFT - 6}" y="${y + 3}" text-anchor="end">${v}%</text>`);
  }
  const bars = years.map((yr, i) => {
    const bw = barW * 0.78;
    const x = M_LEFT + i * barW + (barW - bw) / 2;
    let cumulative = 0;
    const segs = [];
    for (const sev of sevOrder) {
      const c = byYearBySeverity[yr][sev] || 0;
      if (!c) continue;
      const bh = (c / totals[i]) * chartH;
      const segY = M_TOP + chartH - cumulative - bh;
      segs.push(`<rect class="bar" x="${x}" y="${segY}" width="${bw}" height="${bh}"
        fill="${colorForSeverity(sev)}" stroke="var(--panel)" stroke-width="1.5"
        data-filter='${JSON.stringify({ year: String(yr), severity: sev })}'
        data-tip="${escapeHtml(String(yr))} · ${sev}: ${(100 * c / totals[i]).toFixed(0)}% (${fmtNum(c)})"/>`);
      cumulative += bh;
    }
    const labelEvery = years.length > 18 ? 2 : 1;
    const showLabel = (i === 0) || (i === years.length - 1) || (i % labelEvery === 0);
    return segs.join('') + (showLabel
      ? `<text class="tick" x="${x + bw / 2}" y="${H - M_BOTTOM + 14}" text-anchor="middle">${yr}</text>`
      : '');
  }).join('');
  // Legend
  const legend = sevOrder.map((sev, i) => {
    const ly = M_TOP + i * 18;
    const lx = W - M_RIGHT + 6;
    // Glyph, not a plain colour swatch: see SEV_GLYPH above -- gives the
    // legend a shape cue as well as a colour one. aria-hidden on the glyph
    // <text> for the same reason as .sev-glyph in renderTable() above: it's
    // a sighted colour-blind redundancy, silent to assistive tech, next to
    // the severity word in the adjacent <text class="row-label">.
    return `<text x="${lx}" y="${ly + 10}" fill="${colorForSeverity(sev)}" font-size="11" font-family="var(--mono)" aria-hidden="true">${SEV_GLYPH[sev]}</text>
      <text class="row-label" x="${lx + 16}" y="${ly + 9}">${sev}</text>`;
  }).join('');

  el.innerHTML = svg(W, H, grid.join('') + bars + legend);
  wireChart(el, onClick);
}

function wireChart(el, onClick) {
  const rect = () => el.getBoundingClientRect();
  el.querySelectorAll('.bar').forEach(bar => {
    bar.addEventListener('mousemove', ev => {
      const r = rect();
      showTip(bar.dataset.tip, ev.clientX, ev.clientY);
    });
    bar.addEventListener('mouseleave', hideTip);
    bar.addEventListener('click', () => {
      hideTip();
      try {
        const filt = JSON.parse(bar.dataset.filter || 'null');
        if (filt && onClick) onClick(filt);
      } catch (_) { /* ignore */ }
    });
  });
}

function applyChartFilter(patch) {
  // Apply chart-click filters on top of whatever is already set.
  for (const [k, v] of Object.entries(patch)) {
    if (k === 'cveOnly') els.cveOnly.checked = !!v;
    else if (els[k]) els[k].value = v;
  }
  PAGE = 1;
  EXPANDED.clear();
  rerender();
  document.querySelector('.filters-section').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// ----------------------------- Flow (Sankey) -----------------------------

const FLOW_TYPES = 9;               // attack types drawn before the rest are folded together
const FLOW_REST = 'all other types';
const vectorLabel = v => (v === 'other' ? 'not classified' : v);

// Three columns that each add up to the same total: source, attack type, severity.
// It draws FILTERED, so it always shows the same entries as the table.
function flowData(rows) {
  const counts = {};
  for (const e of rows) counts[e.attack_vector || 'other'] = (counts[e.attack_vector || 'other'] || 0) + 1;
  const named = topN(counts, Infinity).map(([k]) => k).filter(k => k !== 'other');
  // Fold only when it saves a row: a "rest" of one type is just that type.
  const shown = new Set(named.length > FLOW_TYPES + 1 ? named.slice(0, FLOW_TYPES) : named);
  const typeOf = e => {
    const v = e.attack_vector || 'other';
    return v === 'other' || shown.has(v) ? v : FLOW_REST;
  };
  const links = [new Map(), new Map()];
  const add = (m, a, b) => {
    const key = JSON.stringify([a, b]);
    m.set(key, (m.get(key) || 0) + 1);
  };
  const sums = [{}, {}, {}];
  for (const e of rows) {
    const path = [e.source_group || 'Research and other', typeOf(e), e.severity || 'Medium'];
    path.forEach((name, col) => { sums[col][name] = (sums[col][name] || 0) + 1; });
    add(links[0], path[0], path[1]);
    add(links[1], path[1], path[2]);
  }
  const last = { other: 1, [FLOW_REST]: 0.5 };
  const byCount = col => Object.entries(sums[col]).sort((a, b) =>
    (last[a[0]] || 0) - (last[b[0]] || 0) || b[1] - a[1] || a[0].localeCompare(b[0]));
  const severities = Object.keys(SEV_RANK).filter(s => sums[2][s]).map(s => [s, sums[2][s]]);
  return {
    cols: [byCount(0), byCount(1), severities],
    links: links.map(m => [...m].map(([k, n]) => [...JSON.parse(k), n])),
  };
}

function renderFlow() {
  const el = document.getElementById('flow-chart');
  if (!el) return;
  const active = document.activeElement;
  const focusKey = active && el.contains(active) ? active.dataset.key : null;
  const total = FILTERED.length;
  const anyFilter = activeFiltersCount() > 0;
  document.getElementById('flow-reset').hidden = !anyFilter;
  const note = document.getElementById('flow-note');
  if (!total) {
    el.innerHTML = '<p class="hint">No entries match your filters.</p>';
    note.textContent = '';
    document.getElementById('flow-table').innerHTML = '';
    return;
  }

  const { cols, links } = flowData(FILTERED);
  const narrow = isNarrow();
  const W = narrow ? 700 : 1000, H = 470, TOP = 30, NODE_W = 14, GAP = 6, MIN_SLOT = 24;
  const X = narrow ? [186, 360, 575] : [185, 520, 860];
  const room = H - TOP - 6;
  // One scale for all columns. Small nodes get a slot tall enough for a label, so
  // shrink the scale until the fullest column fits.
  let scale = room / total;
  const need = col => col.reduce((h, [, n]) => h + Math.max(n * scale, MIN_SLOT) + GAP, -GAP);
  while (Math.max(...cols.map(need)) > room) scale *= 0.97;

  const nodes = cols.map((col, c) => {
    let y = TOP + (room - need(col)) / 2;
    const map = new Map();
    for (const [name, n] of col) {
      const h = Math.max(n * scale, 1.5);
      const slot = Math.max(n * scale, MIN_SLOT);
      map.set(name, { name, n, h, slotY: y, slot, y: y + (slot - h) / 2, x: X[c], out: 0, in: 0 });
      y += slot + GAP;
    }
    return map;
  });

  const FILTER_OF = ['source', 'vector', 'severity'];
  const canFilter = name => name !== FLOW_REST;
  const ribbons = [];
  links.forEach((list, stage) => {
    const from = nodes[stage], to = nodes[stage + 1];
    const order = [[...from.keys()], [...to.keys()]];
    list.sort((a, b) => order[0].indexOf(a[0]) - order[0].indexOf(b[0]) || order[1].indexOf(a[1]) - order[1].indexOf(b[1]));
    for (const [a, b, n] of list) {
      const s = from.get(a), t = to.get(b), h = n * scale;
      const x0 = s.x + NODE_W, x1 = t.x, mid = (x0 + x1) / 2;
      const y0 = s.y + s.out, y1 = t.y + t.in;
      s.out += h; t.in += h;
      const patch = {};
      if (canFilter(a)) patch[FILTER_OF[stage]] = a;
      if (canFilter(b)) patch[FILTER_OF[stage + 1]] = b;
      const fill = stage ? ` style="fill:${colorForSeverity(b)}"` : '';
      ribbons.push(`<path class="flow-link stage-${stage + 1}"${fill} data-a="${stage}:${escapeHtml(a)}" data-b="${stage + 1}:${escapeHtml(b)}"
        data-patch="${escapeHtml(JSON.stringify(patch))}" data-tip="${escapeHtml(`${vectorLabel(a)} → ${vectorLabel(b)}: ${fmtNum(n)}`)}"
        d="M${x0},${y0}C${mid},${y0} ${mid},${y1} ${x1},${y1}L${x1},${y1 + Math.max(h, 0.6)}C${mid},${y1 + Math.max(h, 0.6)} ${mid},${y0 + Math.max(h, 0.6)} ${x0},${y0 + Math.max(h, 0.6)}Z"/>`);
    }
  });

  const marks = nodes.map((map, c) => [...map.values()].map(d => {
    const on = canFilter(d.name) && els[FILTER_OF[c]].value === d.name;
    const label = c === 1 ? vectorLabel(d.name) : d.name;
    const left = c === 0;
    const tx = left ? d.x - 9 : d.x + NODE_W + 9;
    const button = canFilter(d.name)
      ? ` role="button" tabindex="0" aria-pressed="${on}" aria-label="${escapeHtml(`${label}, ${fmtNum(d.n)} entries`)}"` : '';
    const fill = c === 2 ? colorForSeverity(d.name) : 'var(--accent)';
    const glyph = c === 2 ? `${SEV_GLYPH[d.name]} ` : '';
    return `<g class="flow-node" data-key="${c}:${escapeHtml(d.name)}" data-col="${c}" data-name="${escapeHtml(d.name)}"${button}>
      <rect class="hit" x="${left ? 0 : d.x - 3}" y="${d.slotY}" width="${left ? d.x + NODE_W + 3 : c === 2 ? W - d.x + 3 : 175}" height="${d.slot}" rx="4"/>
      <rect class="mark" x="${d.x}" y="${d.y}" width="${NODE_W}" height="${d.h}" rx="2" fill="${fill}"/>
      <text x="${tx}" y="${d.y + d.h / 2 + 4.5}" text-anchor="${left ? 'end' : 'start'}">${glyph}${escapeHtml(label)} <tspan class="n">${fmtNum(d.n)}</tspan></text>
    </g>`;
  }).join('')).join('');
  const heads = [['Source', X[0] + NODE_W, 'end'], ['Attack type', X[1], 'start'], ['Severity', X[2], 'start']]
    .map(([t, x, a]) => `<text class="flow-head" x="${x}" y="14" text-anchor="${a}">${t}</text>`).join('');

  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" style="min-width:${narrow ? 640 : 760}px" role="group" aria-label="Flow chart of ${fmtNum(total)} entries">${heads}${ribbons.join('')}${marks}</svg>`;
  wireFlow(el);
  if (focusKey) {
    const again = [...el.querySelectorAll('.flow-node[tabindex]')].find(g => g.dataset.key === focusKey);
    if (again) again.focus({ preventScroll: true });
  }

  const none = FILTERED.filter(e => (e.attack_vector || 'other') === 'other').length;
  note.textContent = `${fmtNum(total)} ${total === 1 ? 'entry' : 'entries'}, the same as in the table. `
    + (none ? `${fmtNum(none)} with no attack type. ` : '')
    + 'Most labels are set by automatic rules, and an entry with several sources is counted once.';
  document.getElementById('flow-table').innerHTML = `<table class="plain-table">
    <thead><tr><th scope="col">From</th><th scope="col">To</th><th scope="col">Entries</th></tr></thead>
    <tbody>${links.flat().map(([a, b, n]) => `<tr><td>${escapeHtml(vectorLabel(a))}</td><td>${escapeHtml(vectorLabel(b))}</td><td>${fmtNum(n)}</td></tr>`).join('')}</tbody></table>`;
}

function wireFlow(el) {
  const root = el.querySelector('svg');
  const paths = [...el.querySelectorAll('.flow-link')];
  const light = test => {
    root.classList.add('focus');
    paths.forEach(p => p.classList.toggle('on', test(p)));
  };
  const clear = () => { root.classList.remove('focus'); hideTip(); };
  // Filters set here redraw this chart in place: no scrolling away from it.
  const apply = patch => {
    hideTip();
    for (const [k, v] of Object.entries(patch)) setFilter(k, v);
    PAGE = 1;
    EXPANDED.clear();
    rerender();
  };
  paths.forEach(p => {
    p.addEventListener('mousemove', ev => { light(q => q === p); showTip(p.dataset.tip, ev.clientX, ev.clientY); });
    p.addEventListener('mouseleave', clear);
    p.addEventListener('click', () => apply(JSON.parse(p.dataset.patch)));
  });
  el.querySelectorAll('.flow-node').forEach(g => {
    const mine = p => p.dataset.a === g.dataset.key || p.dataset.b === g.dataset.key;
    g.addEventListener('mouseenter', () => light(mine));
    g.addEventListener('mouseleave', clear);
    if (!g.hasAttribute('tabindex')) return;
    g.addEventListener('focus', () => light(mine));
    g.addEventListener('blur', clear);
    const toggle = () => {
      const key = ['source', 'vector', 'severity'][Number(g.dataset.col)];
      g.focus({ preventScroll: true });
      apply({ [key]: els[key].value === g.dataset.name ? '' : g.dataset.name });
    };
    g.addEventListener('click', toggle);
    g.addEventListener('keydown', ev => {
      if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); toggle(); }
    });
  });
}

// ----------------------------- Heatmap -----------------------------------

// A real table, so the numbers are readable without the colour.
function renderHeatmap(allYears, yearCounts) {
  const el = document.getElementById('chart-heat');
  if (!el) return;
  const years = allYears.slice(isNarrow() ? -5 : -10);
  const totals = {};
  const byYear = {};
  for (const e of DATA) {
    const v = e.attack_vector || 'other';
    if (v === 'other' || !years.includes(e.year)) continue;
    totals[v] = (totals[v] || 0) + 1;
    byYear[`${v}|${e.year}`] = (byYear[`${v}|${e.year}`] || 0) + 1;
  }
  const types = topN(totals, 10).map(([k]) => k);
  const share = (v, y) => (byYear[`${v}|${y}`] || 0) / yearCounts[y];
  const max = Math.max(...types.flatMap(v => years.map(y => share(v, y))), 0.0001);
  el.innerHTML = `<table class="heat">
    <thead><tr><th scope="col">Attack type</th>${years.map(y => `<th scope="col">${y}</th>`).join('')}</tr></thead>
    <tbody>${types.map(v => `<tr><th scope="row"><button type="button" data-vector="${escapeHtml(v)}">${escapeHtml(v)}</button></th>${years.map(y => {
      const n = byYear[`${v}|${y}`] || 0;
      if (!n) return '<td class="none">–</td>';
      const pct = 100 * share(v, y);
      return `<td style="--mix:${(65 * share(v, y) / max).toFixed(1)}%" data-vector="${escapeHtml(v)}" data-year="${y}"
        data-tip="${escapeHtml(`${v}, ${y}: ${fmtNum(n)} of ${fmtNum(yearCounts[y])} entries`)}">${pct < 1 ? '&lt;1' : pct.toFixed(0)}%</td>`;
    }).join('')}</tr>`).join('')}</tbody></table>`;
  el.querySelectorAll('button').forEach(b => b.addEventListener('click', () => applyChartFilter({ vector: b.dataset.vector })));
  el.querySelectorAll('td[data-tip]').forEach(td => {
    td.addEventListener('mousemove', ev => showTip(td.dataset.tip, ev.clientX, ev.clientY));
    td.addEventListener('mouseleave', hideTip);
    td.addEventListener('click', () => { hideTip(); applyChartFilter({ vector: td.dataset.vector, year: td.dataset.year }); });
  });
}

// ----------------------------- Show me a case ----------------------------

function wireRandomCase() {
  const btn = document.getElementById('random-case');
  const pool = DATA.filter(e => e.tier === 'landmark');
  if (!btn || !pool.length) return;
  btn.disabled = false;
  btn.addEventListener('click', () => {
    let pick;
    do { pick = pool[Math.floor(Math.random() * pool.length)]; } while (pool.length > 1 && pick.id === RECORD_ID);
    location.hash = recordHref(pick.id).slice(1);
  });
}

// ----------------------------- Recordings --------------------------------

// The page ships still images. A GIF is fetched only when its figure is on screen,
// can always be paused, and does not start by itself for reduced motion.
function wireRecordings() {
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.querySelectorAll('.shot img[data-gif]').forEach(img => {
    const poster = img.getAttribute('src');
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'shot-toggle';
    const set = playing => {
      img.src = playing ? img.dataset.gif : poster;
      btn.textContent = playing ? 'Pause' : 'Play';
      btn.setAttribute('aria-label', `${playing ? 'Pause' : 'Play'} recording`);
      btn.dataset.playing = playing ? '1' : '';
    };
    set(false);
    btn.addEventListener('click', () => set(!btn.dataset.playing));
    img.parentElement.appendChild(btn);
    if (still || !('IntersectionObserver' in window)) return;
    new IntersectionObserver((entries, obs) => {
      if (!entries.some(e => e.isIntersecting)) return;
      obs.disconnect();
      set(true);
    }, { threshold: 0.5 }).observe(img);
  });
}

const isNarrow = () => window.innerWidth < 720;
const CHART_FIRST_YEAR = 2016;

function renderAllCharts() {
  // Per-year column chart
  const yearCounts = {};
  for (const e of DATA) if (e.year) yearCounts[e.year] = (yearCounts[e.year] || 0) + 1;
  const allYears = Object.keys(yearCounts).map(Number).sort((a,b) => a - b);
  const years = allYears.filter(y => y >= CHART_FIRST_YEAR);
  const early = allYears.filter(y => y < CHART_FIRST_YEAR).reduce((n, y) => n + yearCounts[y], 0);
  const note = document.getElementById('year-note');
  if (note) note.textContent = early ? `${fmtNum(early)} entries dated before ${CHART_FIRST_YEAR} are not drawn.` : '';
  const yearItems = years.map(y => ({ label: String(y), value: yearCounts[y], filter: { year: String(y) } }));
  renderColumnChart(CHART_ID.year, yearItems, applyChartFilter);

  const sevYears = years;
  const byYearBySev = {};
  for (const y of sevYears) byYearBySev[y] = { Critical: 0, High: 0, Medium: 0, Low: 0, Info: 0 };
  for (const e of DATA) {
    if (byYearBySev[e.year]) byYearBySev[e.year][e.severity || 'Medium']++;
  }
  renderStackedColumnChart(CHART_ID.severity, sevYears, byYearBySev, applyChartFilter);

  renderHeatmap(years, yearCounts);

  // OWASP LLM bar chart
  const llmCounts = {};
  Object.keys(LLM_NAMES).forEach(k => llmCounts[k] = 0);
  for (const e of DATA) for (const c of e.owasp_llm || []) llmCounts[c] = (llmCounts[c] || 0) + 1;
  const llmItems = Object.keys(LLM_NAMES).map(k => ({
    label: `${k} · ${LLM_NAMES[k]}`, value: llmCounts[k] || 0, filter: { llm: k },
  })).sort((a,b) => b.value - a.value);
  renderBarChart(CHART_ID.llm, llmItems, applyChartFilter, { rowH: 24, leftPad: 250 });

  // OWASP ASI bar chart
  const asiCounts = {};
  Object.keys(ASI_NAMES).forEach(k => asiCounts[k] = 0);
  for (const e of DATA) for (const c of e.owasp_asi || []) asiCounts[c] = (asiCounts[c] || 0) + 1;
  const asiItems = Object.keys(ASI_NAMES).map(k => ({
    label: `${k} · ${ASI_NAMES[k]}`, value: asiCounts[k] || 0, filter: { asi: k },
  })).sort((a,b) => b.value - a.value);
  renderBarChart(CHART_ID.asi, asiItems, applyChartFilter, { rowH: 24, leftPad: 250 });

  // Top attack vectors — fewer rows on narrow viewports
  const vecCounts = {};
  for (const e of DATA) {
    const v = e.attack_vector || 'other';
    vecCounts[v] = (vecCounts[v] || 0) + 1;
  }
  const vecItems = topN(vecCounts, isNarrow() ? 6 : 12).map(([k, v]) => ({
    label: k, value: v, filter: { vector: k },
  }));
  renderBarChart(CHART_ID.vectors, vecItems, applyChartFilter, { rowH: 20, leftPad: 160 });

  // Top affected vendors / products (extracted from the `affected` field)
  const vendorCounts = {};
  for (const e of DATA) {
    const text = (e.affected || '').trim();
    if (!text) continue;
    // Pull out the first comma-separated chunk and normalise common noise.
    const first = text.split(/[,;|]/)[0].trim();
    if (!first || first.length > 60) continue;
    const key = first.replace(/\s+v?\d+(\.\d+)*$/, '').trim();
    vendorCounts[key] = (vendorCounts[key] || 0) + 1;
  }
  const vendorItems = topN(vendorCounts, isNarrow() ? 6 : 12).map(([k, v]) => ({
    label: k, value: v, filter: { q: k },
  }));
  renderBarChart(CHART_ID.vendors, vendorItems, applyChartFilter, { rowH: 20, leftPad: 190 });
}

// Re-render charts when the viewport crosses the narrow/wide boundary
// so the top-N counts adjust on rotation / window resize.
let _wasNarrow = null;
window.addEventListener('resize', () => {
  const n = isNarrow();
  if (n !== _wasNarrow && DATA.length) {
    _wasNarrow = n;
    renderAllCharts();
    renderFlow();
  }
}, { passive: true });

// ----------------------------- CSV export --------------------------------

const CSV_COLUMNS = [
  ['id',                'ID'],
  ['date',              'Date'],
  ['year',              'Year'],
  ['title',             'Title'],
  ['severity',          'Severity'],
  ['attack_vector',     'Attack Vector'],
  ['affected',          'Affected'],
  ['corpus',            'Corpus'],
  ['quality_tier',      'Quality'],
  ['tier',              'Tier'],
  ['severity_basis',    'Severity Basis'],
  ['vector_basis',      'Attack Vector Basis'],
  ['owasp_llm',         'OWASP LLM'],
  ['owasp_asi',         'OWASP ASI'],
  ['nist_ai_rmf',       'NIST AI RMF'],
  ['mitre_atlas',       'MITRE ATLAS'],
  ['cve_ids',           'CVEs'],
  ['tags',              'Tags'],
  ['primary_reference', 'Primary Reference'],
  ['description',       'Description'],
];

function csvCell(value) {
  if (value == null) return '';
  if (Array.isArray(value)) value = value.join('; ');
  const s = String(value);
  // Escape per RFC 4180: wrap in quotes and double internal quotes if the
  // cell contains comma, quote, or newline.
  if (/[",\r\n]/.test(s)) return '"' + s.replace(/"/g, '""') + '"';
  return s;
}

async function exportFilteredAsCsv() {
  if (!FILTERED.length) return;
  // CSV includes detail-only columns (description, NIST/ATLAS mappings);
  // those live in per-year lazy shards, so make sure every year present in
  // the filtered set is loaded before building rows. This is the one path
  // that can need every shard at once (a filter matching all years), which
  // is why it stays an explicit, user-initiated action rather than
  // something the initial page load or a single row-expand ever triggers.
  const btn = els.exportCsv;
  const originalLabel = btn ? btn.textContent : null;
  if (btn) { btn.disabled = true; btn.textContent = 'Preparing export…'; }
  try {
    const failedYears = await ensureDetailLoadedForRows(FILTERED);
    if (failedYears.length) {
      // Previously this was silent: Promise.allSettled swallowed the
      // rejection and the export completed looking normal while rows from
      // the failed year(s) had blank detail-shard cells, with the button
      // returning to normal and no error (WS6-T5 design-pass report,
      // defect A3). Ask before shipping a CSV the user would otherwise
      // have no reason to distrust.
      //
      // Primary Reference is NOT one of the affected columns -- BOUNCE #2 /
      // D4 caught this message still listing it after A2 (same pass, same
      // commit) moved primary_reference into CORE_FIELDS, so it's already
      // populated before this function ever runs and a failed *detail*
      // shard can't blank it. Measured directly (one shard aborted, real
      // export): `rows 972 | blankDesc 972 | blankTags 972 | blankRef 0`.
      // DETAIL_FIELDS (declared above) is the authoritative list of what
      // a failed shard actually blanks; this message is derived from it
      // by name so it can't silently drift out of sync with CORE_FIELDS
      // again the next time a field moves between the two.
      const blankable = DETAIL_FIELDS.map(f => CSV_COLUMNS.find(c => c[0] === f))
        .filter(Boolean).map(c => c[1]);
      const proceed = window.confirm(
        `Couldn't load full details for ${failedYears.length} year` +
        `${failedYears.length === 1 ? '' : 's'} (${failedYears.join(', ')}). ` +
        `Rows from ${failedYears.length === 1 ? 'that year' : 'those years'} will export with ` +
        `blank ${blankable.join(' / ')} cells. ` +
        `Export anyway?`
      );
      if (!proceed) return;
    }

    const lines = [];
    lines.push(CSV_COLUMNS.map(c => csvCell(c[1])).join(','));
    for (const row of FILTERED) {
      lines.push(CSV_COLUMNS.map(c => csvCell(row[c[0]])).join(','));
    }
    // Prepend UTF-8 BOM so Excel opens it as UTF-8.
    const blob = new Blob(['﻿' + lines.join('\r\n')],
      { type: 'text/csv;charset=utf-8' });
    const today = new Date().toISOString().slice(0, 10);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `genai-incidents-${today}-${FILTERED.length}rows.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 0);
  } finally {
    if (btn) { btn.disabled = FILTERED.length === 0; btn.textContent = originalLabel; }
  }
}

// ----------------------------- Integrity note ------------------------------
// GitHub Pages has no published SLA for content integrity, so the served
// data files' SHA-256 hashes are published alongside them (see
// scripts/gen_data_integrity.py + docs/data/SHA256SUMS) and surfaced here so
// a visitor can verify a downloaded copy without leaving the page. Loaded
// after the main render so a slow/failed fetch never blocks the table.
async function loadIntegrityNote() {
  const el = document.getElementById('integrity-note');
  if (!el) return;
  try {
    const r = await fetch('data/SHA256SUMS');
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const text = await r.text();
    const line = text.split('\n').find(l => l.includes('incidents.min.json'));
    const hash = line ? line.trim().split(/\s+/)[0] : null;
    if (hash) {
      el.innerHTML = `<code title="${escapeHtml(hash)}">sha256:${escapeHtml(hash.slice(0, 12))}…</code> ` +
        `<a href="data/SHA256SUMS">verify ↗</a>`;
    } else {
      el.innerHTML = `<a href="data/SHA256SUMS">SHA-256 checksums ↗</a>`;
    }
  } catch (e) {
    // Non-fatal: the checksums file link in the header still works even if
    // this fetch-and-summarize fails.
    el.textContent = '';
  }
}

// ----------------------------- Bootstrap ---------------------------------

function populateOptions(select, values) {
  const frag = document.createDocumentFragment();
  for (const v of values) {
    const opt = document.createElement('option');
    opt.value = v;
    opt.textContent = v;
    frag.appendChild(opt);
  }
  select.appendChild(frag);
}

async function init() {
  try {
    // Sync the browser-chrome tint to whichever theme the pre-paint <head>
    // script already resolved (localStorage / OS preference) before this
    // script ever runs.
    setThemeColorMeta(document.documentElement.getAttribute('data-theme') || 'dark');

    // The initial load is the trimmed core payload (table/filter/chart
    // fields only -- see scripts/gen_docs_core_data.py). Full per-incident
    // description/reference/tags/taxonomy-mapping fields are fetched lazily
    // per publication year, on row-expand or CSV export (see
    // ensureDetailLoaded above). The full, untrimmed data/incidents.min.json
    // is still published unchanged for direct download (see the JSON link
    // in the header) and is what the integrity manifest hashes.
    const r = await fetch('data/incidents.core.json');
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const payload = await r.json();
    DATA = payload.incidents || [];
    GENERATED = payload.generated || '';
    for (const [v, label] of PERIOD_OPTIONS) els.period.add(new Option(label, v));
    RECORD_ID = (new URLSearchParams(location.hash.slice(1)).get('id') || '').toUpperCase() || null;

    populateOptions(els.year,
      uniqSorted(DATA.map(e => String(e.year))).filter(Boolean).reverse());
    populateOptions(els.llm,
      uniqSorted(DATA.flatMap(e => e.owasp_llm || [])));
    populateOptions(els.asi,
      uniqSorted(DATA.flatMap(e => e.owasp_asi || [])));
    populateOptions(els.source, uniqSorted(DATA.map(e => e.source_group).filter(Boolean)));
    populateOptions(els.vector,
      uniqSorted(DATA.map(e => e.attack_vector).filter(Boolean)));

    // Populate page-size selector (URL state may already have set PAGE_SIZE)
    for (const n of PAGE_SIZE_OPTIONS) {
      const opt = document.createElement('option');
      opt.value = String(n);
      opt.textContent = n.toLocaleString();
      els.pageSize.appendChild(opt);
    }

    // On a narrow viewport, titles wrap to several lines each (the LLM/ASI/
    // CVE columns are already dropped below 640px -- see style.css -- so
    // Title gets more of the remaining width, not less), so the 250-row
    // desktop default would mean tens of thousands of pixels of scroll per
    // page. Start narrow viewports at the smallest page size instead;
    // `readFiltersFromUrl()` below still overrides this if the URL already
    // has an explicit `ps` param (e.g. a shared link), so this is only a
    // first-load default, never a forced setting.
    if (window.innerWidth < 640) PAGE_SIZE = PAGE_SIZE_OPTIONS[0];

    readFiltersFromUrl();
    els.pageSize.value = String(PAGE_SIZE);
    els.pageSize.addEventListener('change', () => {
      const n = parseInt(els.pageSize.value, 10);
      if (PAGE_SIZE_OPTIONS.includes(n)) {
        PAGE_SIZE = n;
        PAGE = 1;
        rerender();
      }
    });

    // CSV export
    if (els.exportCsv) {
      els.exportCsv.addEventListener('click', exportFilteredAsCsv);
    }

    // Back-to-top FAB
    if (els.backToTop) {
      window.addEventListener('scroll', () => {
        els.backToTop.classList.toggle('visible', window.scrollY > 600);
      }, { passive: true });
      els.backToTop.addEventListener('click', (ev) => {
        ev.preventDefault();
        window.scrollTo({ top: 0, behavior: 'smooth' });
      });
    }

    // Light/dark theme toggle. The <head> script already set data-theme from
    // localStorage / OS preference before paint; here we just wire the button
    // and re-render the SVG charts so their var()-driven fills repaint in the
    // new palette.
    const themeBtn = document.getElementById('theme-toggle');
    if (themeBtn) {
      themeBtn.addEventListener('click', () => {
        const next = document.documentElement.getAttribute('data-theme') === 'light'
          ? 'dark' : 'light';
        document.documentElement.setAttribute('data-theme', next);
        try { localStorage.setItem('theme', next); } catch (e) { /* private mode */ }
        setThemeColorMeta(next);
        renderAllCharts();
        if (DATA.length) renderStats(DATA);
      });
    }

    renderStats(DATA);
    renderLatest();
    renderBasisSummary();
    renderAllCharts();
    window.addEventListener('hashchange', onHashChange);
    wireRandomCase();
    document.getElementById('flow-reset').addEventListener('click', clearFilters);
    document.querySelectorAll('.quick-btn').forEach(btn => btn.addEventListener('click', () => {
      for (const k of FILTER_KEYS) setFilter(k, k === 'cveOnly' ? false : '');
      for (const [k, v] of Object.entries(JSON.parse(btn.dataset.quick))) setFilter(k, v);
      PAGE = 1;
      EXPANDED.clear();
      rerender();
    }));

    // Filter change handlers
    for (const k of FILTER_KEYS) {
      const el = els[k === 'cveOnly' ? 'cveOnly' : k];
      if (!el) continue;
      const ev = (el.type === 'checkbox' || el.tagName === 'SELECT') ? 'change' : 'input';
      let timer = 0;
      el.addEventListener(ev, () => {
        clearTimeout(timer);
        timer = setTimeout(() => {
          PAGE = 1;
          EXPANDED.clear();
          rerender();
        }, ev === 'input' ? 120 : 0);
      });
    }
    // Sortable headers
    els.table.querySelectorAll('th.sortable').forEach(th => {
      th.addEventListener('click', () => {
        const next = th.dataset.sort;
        if (SORT_BY === next) SORT_DIR = SORT_DIR === 'asc' ? 'desc' : 'asc';
        else { SORT_BY = next; SORT_DIR = next === 'severity' ? 'desc' : 'desc'; }
        rerender();
      });
    });

    els.meta.textContent =
      `Dataset v${payload.version_label || payload.version || '?'} · generated ${payload.generated || '?'} · ${fmtNum(DATA.length)} incidents`;

    rerender();
    renderRecord(!!RECORD_ID);
    loadIntegrityNote();
  } catch (err) {
    els.status.textContent = 'Failed to load dataset: ' + err.message;
    console.error(err);
  }
}

wireRecordings();
init();
