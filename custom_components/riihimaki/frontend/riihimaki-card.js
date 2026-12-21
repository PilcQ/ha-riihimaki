/**
 * Riihimäki Card
 * Dashboard card for the Riihimäki integration:
 * https://github.com/PilcQ/ha-riihimaki
 *
 * custom:riihimaki-card  the city council: next meeting, agenda or latest
 *                        decisions, live broadcast, city board, recordings
 *                        and council groups.
 *
 * No build step and no external libraries. Dates, times and numbers follow
 * the user's Home Assistant profile (language, date, time and number format,
 * time zone).
 */

const CARD_VERSION = "0.3.0";
const DOMAIN = "riihimaki";

/** Council group colours (party colours, readable on dark and light themes). */
export const PARTY_COLORS = {
  SDP: "#e11931",
  KOK: "#006288",
  VAS: "#f00a64",
  PS: "#e8b600",
  VIHR: "#61bf1a",
  KD: "#1b4a9c",
  KESK: "#3aa635",
  RKP: "#ffdd93",
  LIIK: "#b4006e",
  SIT: "#8a8a8a",
};

const PARTY_NAMES = {
  fi: {
    SDP: "SDP",
    KOK: "Kokoomus",
    VAS: "Vasemmistoliitto",
    PS: "Perussuomalaiset",
    VIHR: "Vihreät",
    KD: "Kristillisdemokraatit",
    KESK: "Keskusta",
    RKP: "RKP",
    LIIK: "Liike Nyt",
    SIT: "Sitoutumattomat",
  },
  en: {
    SDP: "Social Democrats",
    KOK: "National Coalition",
    VAS: "Left Alliance",
    PS: "Finns Party",
    VIHR: "Greens",
    KD: "Christian Democrats",
    KESK: "Centre",
    RKP: "Swedish People's Party",
    LIIK: "Movement Now",
    SIT: "Independents",
  },
};

const STRINGS = {
  fi: {
    city: "RIIHIMÄKI",
    council: "Kaupunginvaltuusto",
    spring: "Kevätkausi",
    autumn: "Syyskausi",
    live: "LIVE",
    meeting_today: "KOKOUS TÄNÄÄN",
    session: "ISTUNTOKAUSI",
    summer_break: "KESÄTAUKO",
    christmas_break: "JOULUTAUKO",
    next_council: "Seuraava valtuusto {d}",
    no_next: "Seuraavaa kokousta ei ole vielä julkaistu",
    days: "{n} pv seuraavaan kokoukseen",
    today: "Kokous tänään",
    tentative: "varaus",
    watch_live: "Katso suoraa lähetystä",
    upcoming_live: "Lähetys alkaa pian",
    next_agenda: "Seuraava esityslista",
    latest_minutes: "Viimeisin pöytäkirja",
    agenda: "Esityslista",
    minutes: "Pöytäkirja",
    show_all: "Näytä kaikki ({n} pykälää)",
    show_less: "Näytä vähemmän",
    no_items: "Pykäliä ei ole vielä luettu.",
    open_pdf: "Avaa koko asiakirja (PDF)",
    attachments: "{n} liitettä",
    board: "Kaupunginhallitus",
    recordings: "Tallenteet ja pöytäkirjat",
    recordings_videos: "Kokoustallenteet",
    recordings_minutes: "Aiemmat pöytäkirjat",
    groups: "Valtuustoryhmät ({n} paikkaa)",
    term: "Valtuustokausi {t}",
    chair: "puheenjohtaja",
    councillors: "Valtuutetut ({n})",
    email_to: "Lähetä sähköpostia: {name}",
    interests: "Sidonnaisuudet ({n})",
    interests_full: "Näytä koko sidonnaisuusilmoitus",
    interests_register: "Kaupungin sidonnaisuusrekisteri",
    no_integration: "Riihimäki-integraatiota ei löytynyt. Lisää se kohdasta Asetukset › Laitteet ja palvelut.",
  },
  en: {
    city: "RIIHIMÄKI",
    council: "City council",
    spring: "Spring session",
    autumn: "Autumn session",
    live: "LIVE",
    meeting_today: "MEETING TODAY",
    session: "IN SESSION",
    summer_break: "SUMMER BREAK",
    christmas_break: "CHRISTMAS BREAK",
    next_council: "Next council {d}",
    no_next: "The next meeting is not announced yet",
    days: "{n} days to the next meeting",
    today: "Meeting today",
    tentative: "reserved",
    watch_live: "Watch the live broadcast",
    upcoming_live: "Broadcast starts soon",
    next_agenda: "Next agenda",
    latest_minutes: "Latest minutes",
    agenda: "Agenda",
    minutes: "Minutes",
    show_all: "Show all ({n} items)",
    show_less: "Show less",
    no_items: "Items have not been read yet.",
    open_pdf: "Open the whole document (PDF)",
    attachments: "{n} attachments",
    board: "City board",
    recordings: "Recordings and minutes",
    recordings_videos: "Meeting recordings",
    recordings_minutes: "Earlier minutes",
    groups: "Council groups ({n} seats)",
    term: "Council term {t}",
    chair: "chair",
    councillors: "Councillors ({n})",
    email_to: "Send e-mail to {name}",
    interests: "Interests ({n})",
    interests_full: "Show the full declaration",
    interests_register: "The city's register of interests",
    no_integration: "The Riihimäki integration was not found. Add it in Settings › Devices & services.",
  },
};

export function lang(hass) {
  const l = String(hass?.locale?.language || hass?.language || "fi").split("-")[0];
  return STRINGS[l] ? l : l === "sv" ? "fi" : "en";
}

export function t(l, key, vars = {}) {
  const text = STRINGS[l]?.[key] ?? STRINGS.en[key] ?? key;
  return text.replace(/\{(\w+)\}/g, (_, k) => (vars[k] ?? ""));
}

export function esc(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function safeUrl(url) {
  return /^https:\/\//.test(String(url || "")) ? url : "";
}

function link(text, url, cls = "") {
  const href = safeUrl(url);
  const c = cls ? ` class="${cls}"` : "";
  return href ? `<a${c} href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(text)}</a>` : `<span${c}>${esc(text)}</span>`;
}

// ----- locale-aware formatting ------------------------------------------------

const COUNTRY_LOCALES = { FI: "fi-FI", SE: "sv-SE", GB: "en-GB", US: "en-US", DE: "de-DE" };

function supported(locale) {
  try {
    return Intl.DateTimeFormat.supportedLocalesOf([locale]).length > 0;
  } catch (_e) {
    return false;
  }
}

/** The user's language with Home Assistant's home country (English UI in Finland: 1.2.2027). */
export function regionLocale(hass) {
  const language = hass?.locale?.language || hass?.language || "fi";
  const country = String(hass?.config?.country || "").toUpperCase();
  if (!country) return language;
  const base = language.split("-")[0];
  const native = COUNTRY_LOCALES[country];
  if (native && (base === "en" || native.startsWith(`${base}-`))) return native;
  if (native && base === "sv" && country === "FI") return "sv-FI";
  const combined = `${base}-${country}`;
  return supported(combined) ? combined : language;
}

function dateLocale(hass) {
  return hass?.locale?.date_format === "system" ? undefined : regionLocale(hass);
}

function numberLocale(hass) {
  switch (hass?.locale?.number_format) {
    case "comma_decimal": return "en-US";
    case "decimal_comma": return "de-DE";
    case "space_comma": return "fr-FR";
    case "system": return undefined;
    case "none": return "en-US";
    default: return regionLocale(hass);
  }
}

function timeZone(hass) {
  return hass?.locale?.time_zone === "server" && hass?.config?.time_zone ? hass.config.time_zone : undefined;
}

function hour12(hass) {
  const tf = hass?.locale?.time_format;
  return tf === "12" ? true : tf === "24" ? false : undefined;
}

export function formatNumber(hass, n) {
  if (n == null || Number.isNaN(Number(n))) return "–";
  return Number(n).toLocaleString(numberLocale(hass), { useGrouping: hass?.locale?.number_format !== "none" });
}

function toDate(value) {
  if (!value) return null;
  // A bare date ("2026-12-07") is a calendar day, not midnight UTC.
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
  const d = m ? new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]), 12) : new Date(value);
  return Number.isNaN(d.getTime()) ? null : d;
}

function ordered(hass, parts) {
  const order = { DMY: ["day", "month", "year"], MDY: ["month", "day", "year"], YMD: ["year", "month", "day"] }[hass?.locale?.date_format];
  if (!order) return parts.map((p) => p.value).join("");
  const get = (type) => parts.find((p) => p.type === type)?.value ?? "";
  const sep = (parts.find((p) => p.type === "literal")?.value ?? ".").trim() || " ";
  return order.filter((o) => parts.some((p) => p.type === o)).map(get).join(sep);
}

/** 1.2.2027 (or the user's own date format). */
export function formatDate(hass, value, { year = true } = {}) {
  const d = toDate(value);
  if (!d) return "";
  const opts = { timeZone: /^\d{4}-\d{2}-\d{2}$/.test(value) ? undefined : timeZone(hass), day: "numeric", month: "numeric" };
  if (year) opts.year = "numeric";
  return ordered(hass, new Intl.DateTimeFormat(dateLocale(hass), opts).formatToParts(d));
}

export function formatTime(hass, value) {
  const d = toDate(value);
  if (!d) return "";
  return new Intl.DateTimeFormat(dateLocale(hass), { timeZone: timeZone(hass), hour: "2-digit", minute: "2-digit", hour12: hour12(hass) }).format(d);
}

/** "ma 1.2. klo 18.00" / "Mon 1.2. 18:00". */
export function formatMeeting(hass, value) {
  const d = toDate(value);
  if (!d) return "";
  const l = lang(hass);
  // Weekday names in the UI language, the date and time in the regional format.
  const language = hass?.locale?.language || hass?.language || l;
  const weekday = new Intl.DateTimeFormat(language, { timeZone: timeZone(hass), weekday: "short" }).format(d);
  const day = formatDate(hass, value, { year: false });
  const time = formatTime(hass, value);
  return l === "fi" ? `${weekday} ${day} klo ${time}` : `${weekday} ${day} ${time}`;
}

// ----- entities -----------------------------------------------------------------

const KEYS = [
  "council_status",
  "next_meeting",
  "latest_decisions",
  "board_latest",
  "council_seats",
  "keyword_matches",
  "live_broadcast",
  "meetings",
];

/** Entity ids of the integration by translation key (whatever their ids were renamed to). */
export function discover(hass) {
  const found = {};
  for (const entry of Object.values(hass?.entities || {})) {
    if (entry.platform === DOMAIN && KEYS.includes(entry.translation_key)) found[entry.translation_key] = entry.entity_id;
  }
  for (const key of KEYS) {
    if (found[key]) continue;
    const domain = key === "live_broadcast" ? "binary_sensor" : key === "meetings" ? "calendar" : "sensor";
    const id = `${domain}.riihimaki_${key}`;
    if (hass?.states?.[id]) found[key] = id;
  }
  return found;
}

// ----- seasonal banner ------------------------------------------------------------

const SEASONS = {
  winter: { sky: ["#1d3557", "#6c8fb3"], ground: "#e9f1f7", hill: "#c9d9e6", accent: "#ffffff", trees: "#2f4858" },
  spring: { sky: ["#5aa9e6", "#bfe3f5"], ground: "#8fcf6a", hill: "#6fb556", accent: "#ffe66d", trees: "#3b8b3a" },
  summer: { sky: ["#2b88d8", "#9fd3f2"], ground: "#5fb548", hill: "#3f9a3a", accent: "#ffd23f", trees: "#2a7230" },
  autumn: { sky: ["#6d597a", "#e8a87c"], ground: "#c97b3c", hill: "#a45a2a", accent: "#ffb347", trees: "#8c3b1f" },
};

/** An original, abstract town view for each season (no photographs, no coat of arms). */
export function seasonSvg(season) {
  const s = SEASONS[season] || SEASONS.winter;
  const flakes = season === "winter"
    ? Array.from({ length: 28 }, (_, i) => `<circle cx="${(i * 37) % 400}" cy="${(i * 53) % 90}" r="${1 + (i % 3) * 0.6}" fill="#fff" opacity=".8"/>`).join("")
    : "";
  const sun = season === "winter" ? "" : `<circle cx="330" cy="34" r="16" fill="${s.accent}" opacity=".9"/>`;
  const leaves = season === "autumn"
    ? Array.from({ length: 14 }, (_, i) => `<circle cx="${(i * 29) % 400}" cy="${60 + ((i * 17) % 40)}" r="2.2" fill="${i % 2 ? "#ffb347" : "#d1495b"}"/>`).join("")
    : "";
  const trees = [20, 52, 300, 352, 380]
    .map((x, i) => `<path d="M${x} ${96 - (i % 2) * 6} l12 -${30 + (i % 3) * 6} l12 ${30 + (i % 3) * 6}z" fill="${s.trees}"/>`)
    .join("");
  // A low civic building with a glass-like facade, a clock tower and a flag pole.
  const building = `
    <rect x="120" y="58" width="150" height="40" rx="2" fill="#f4f1ea"/>
    <rect x="182" y="30" width="26" height="68" fill="#e9e4d8"/>
    <polygon points="178,30 195,14 212,30" fill="#7a3b2e"/>
    <circle cx="195" cy="42" r="6" fill="#fff" stroke="#7a3b2e" stroke-width="1.5"/>
    ${[0, 1, 2, 3, 4, 5].map((i) => `<rect x="${128 + i * 22 + (i > 2 ? 18 : 0)}" y="66" width="12" height="14" rx="1" fill="#8ecae6" opacity=".85"/>`).join("")}
    <rect x="188" y="76" width="14" height="22" fill="#7a3b2e"/>
    <line x1="280" y1="98" x2="280" y2="52" stroke="#ddd" stroke-width="1.5"/>
    <rect x="280" y="52" width="16" height="10" fill="#fff"/><rect x="280" y="56" width="16" height="2.5" fill="#1f5aa6"/><rect x="284" y="52" width="2.5" height="10" fill="#1f5aa6"/>`;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 120" preserveAspectRatio="xMidYMid slice">
    <defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${s.sky[0]}"/><stop offset="1" stop-color="${s.sky[1]}"/></linearGradient></defs>
    <rect width="400" height="120" fill="url(#g)"/>${sun}
    <path d="M0 92 Q100 70 200 88 T400 84 V120 H0z" fill="${s.hill}"/>
    ${trees}${building}
    <rect y="98" width="400" height="22" fill="${s.ground}"/>${flakes}${leaves}</svg>`;
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}

// ----- building blocks ---------------------------------------------------------------

export function seatBar(hass, seats) {
  const entries = Object.entries(seats || {});
  const total = entries.reduce((sum, [, n]) => sum + Number(n || 0), 0);
  if (!total) return "";
  const l = lang(hass);
  const bar = entries
    .map(([p, n]) => `<div class="seg" style="flex:${Number(n)};background:${PARTY_COLORS[p] || "#9e9e9e"}" title="${esc(PARTY_NAMES[l]?.[p] || p)} ${esc(n)}"></div>`)
    .join("");
  const legend = entries
    .map(([p, n]) => `<span class="lg"><span class="dot" style="background:${PARTY_COLORS[p] || "#9e9e9e"}"></span>${esc(PARTY_NAMES[l]?.[p] || p)} <b>${esc(formatNumber(hass, n))}</b></span>`)
    .join("");
  return `<div class="seats" role="img" aria-label="${esc(entries.map(([p, n]) => `${p} ${n}`).join(", "))}">${bar}</div><div class="legend">${legend}</div>`;
}

function itemRow(l, item) {
  const tags = (item.keywords || []).map((k) => `<span class="tag">${esc(k)}</span>`).join("");
  const att = item.attachments ? `<span class="att" title="${esc(t(l, "attachments", { n: item.attachments }))}">📎${esc(item.attachments)}</span>` : "";
  return `<li><span class="num">${esc(item.number ? `§ ${item.number}` : "")}</span><span class="ttl">${link(item.title, item.url)}${tags}${att}</span></li>`;
}

export function itemList(l, items, { max = 6, showRoutine = false, expanded = false, id = "main" } = {}) {
  const visible = (items || []).filter((i) => showRoutine || !i.routine || (i.keywords || []).length);
  if (!visible.length) return `<div class="muted">${esc(t(l, "no_items"))}</div>`;
  const shown = expanded ? visible : visible.slice(0, max);
  const more = visible.length > max
    ? `<button class="more" data-toggle="${esc(id)}">${esc(expanded ? t(l, "show_less") : t(l, "show_all", { n: visible.length }))}</button>`
    : "";
  return `<ol class="items">${shown.map((i) => itemRow(l, i)).join("")}</ol>${more}`;
}

const EMAIL_RE = /^[\w.+-]+@[\w-]+(?:\.[\w-]+)+$/;

/** Declared interests: groups of items and a link to the whole declaration. */
function interestsPanel(l, p) {
  const groups = (p.interests || [])
    .filter((g) => (g.items || []).length)
    .map(
      (g) =>
        `<div class="ic">${esc(g.category)}</div><ul class="int">${g.items.map((i) => `<li>${esc(i)}</li>`).join("")}</ul>`,
    )
    .join("");
  const href = safeUrl(p.interests_url);
  const full = href
    ? `<a class="doc" href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(t(l, "interests_full"))} ↗</a>`
    : "";
  return `<div class="ipanel">${groups}${full}</div>`;
}

/**
 * Councillors with party colour, role and an e-mail link. Those who have declared
 * interests get a badge after the party name that opens a panel below the row;
 * the rows of everyone else stay as they are.
 */
export function councillorList(hass, people, expanded = new Set()) {
  const l = lang(hass);
  const rows = (people || [])
    .map((p, index) => {
      const color = PARTY_COLORS[p.party] || "#9e9e9e";
      const party = PARTY_NAMES[l]?.[p.party] || p.party;
      const mail = EMAIL_RE.test(p.email || "")
        ? `<a class="mail" href="mailto:${esc(p.email)}" title="${esc(t(l, "email_to", { name: p.name }))}">${esc(p.email)}</a>`
        : "";
      const role = p.role ? ` <span class="role">· ${esc(p.role)}</span>` : "";
      const count = (p.interests || []).reduce((n, g) => n + (g.items || []).length, 0);
      const key = `int:${index}:${p.name}`;
      const open = count > 0 && expanded.has(key);
      const badge = count
        ? ` <button class="ibadge" data-toggle="${esc(key)}" aria-expanded="${open}">${esc(t(l, "interests", { n: formatNumber(hass, count) }))} <span class="car">▾</span></button>`
        : "";
      const panel = open ? interestsPanel(l, p) : "";
      return `<li${open ? ' class="open"' : ""}><span class="dot" style="background:${color}"></span><span class="who"><span class="nm">${esc(p.name)}</span>${role}<span class="pt2">${esc(party)}${badge}</span></span>${mail}${panel}</li>`;
    })
    .join("");
  return rows ? `<ul class="people">${rows}</ul>` : "";
}

// ----- the card --------------------------------------------------------------------------

const STYLE = `
  :host { display:block; }
  ha-card { overflow:hidden; padding:12px; }
  .banner { position:relative; height:120px; border-radius:12px; overflow:hidden; background:#24405e center/cover no-repeat; }
  .banner img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
  .banner::after { content:""; position:absolute; inset:0; background:linear-gradient(to top, rgba(0,0,0,.75) 0%, rgba(0,0,0,.2) 50%, transparent 100%); }
  .banner .txt { position:absolute; left:14px; bottom:10px; right:14px; z-index:1; display:flex; align-items:flex-end; justify-content:space-between; gap:8px; flex-wrap:wrap; color:#fff; }
  .banner .title { font-weight:800; font-size:1.35em; letter-spacing:.06em; line-height:1.1; }
  .banner .sub { font-size:.85em; opacity:.92; }
  .status { display:inline-flex; align-items:center; gap:6px; padding:3px 10px; border-radius:999px; font-size:.72em; font-weight:700; letter-spacing:.05em;
    background:rgba(255,255,255,.18); backdrop-filter:blur(4px); -webkit-backdrop-filter:blur(4px); white-space:nowrap; }
  .status .pt { width:8px; height:8px; border-radius:50%; background:#fff; }
  .status.live .pt { background:#ff3b30; box-shadow:0 0 0 0 rgba(255,59,48,.7); animation:pulse 1.6s infinite; }
  @keyframes pulse { 70% { box-shadow:0 0 0 8px rgba(255,59,48,0); } 100% { box-shadow:0 0 0 0 rgba(255,59,48,0); } }
  @media (prefers-reduced-motion: reduce) { .status.live .pt { animation:none; } }
  .pills { display:flex; flex-wrap:wrap; gap:6px; margin:10px 0 4px; }
  .pill { display:inline-flex; align-items:center; gap:6px; padding:5px 10px; border-radius:999px; font-size:.85em;
    background:var(--secondary-background-color, rgba(127,127,127,.12)); color:var(--primary-text-color); text-decoration:none; }
  .pill.live { background:#d32f2f; color:#fff; font-weight:600; }
  .pill ha-icon { --mdc-icon-size:16px; }
  hr { border:none; border-top:1px solid var(--divider-color); margin:10px 0; }
  .head { display:flex; justify-content:space-between; align-items:baseline; gap:8px; font-size:.75em; font-weight:700; letter-spacing:.06em;
    text-transform:uppercase; color:var(--secondary-text-color); margin-bottom:6px; }
  .head a { color:inherit; }
  ol.items { list-style:none; margin:0; padding:0; }
  ol.items li { display:flex; gap:8px; padding:4px 0; line-height:1.35; border-bottom:1px solid color-mix(in srgb, var(--divider-color) 50%, transparent); }
  ol.items li:last-child { border-bottom:none; }
  .num { flex:0 0 auto; min-width:3.4em; color:var(--secondary-text-color); font-variant-numeric:tabular-nums; font-size:.9em; }
  .ttl { flex:1 1 auto; min-width:0; overflow-wrap:anywhere; }
  .ttl a, a.plain { color:var(--primary-text-color); text-decoration:none; }
  .ttl a:hover, a.plain:hover { text-decoration:underline; }
  .tag { display:inline-block; margin-left:6px; padding:0 6px; border-radius:6px; font-size:.75em; font-weight:600;
    background:var(--accent-color, #ff9800); color:#fff; vertical-align:middle; }
  .att { margin-left:6px; white-space:nowrap; font-size:.8em; color:var(--secondary-text-color); }
  .more { margin-top:6px; background:none; border:none; padding:4px 0; color:var(--primary-color); cursor:pointer; font:inherit; font-size:.9em; }
  .muted { color:var(--secondary-text-color); font-size:.9em; }
  .doc { display:inline-block; margin-top:6px; font-size:.85em; color:var(--primary-color); }
  details { border-top:1px solid var(--divider-color); padding:6px 0; }
  details:first-of-type { margin-top:8px; }
  summary { cursor:pointer; font-weight:600; padding:4px 0; list-style:none; display:flex; justify-content:space-between; gap:8px; }
  summary::-webkit-details-marker { display:none; }
  summary::after { content:"▾"; color:var(--secondary-text-color); transition:transform .2s; }
  details[open] summary::after { transform:rotate(180deg); }
  .sub2 { font-size:.8em; font-weight:400; color:var(--secondary-text-color); }
  .seats { display:flex; height:14px; border-radius:7px; overflow:hidden; gap:1px; margin:6px 0; }
  .seg { min-width:3px; }
  .legend { display:flex; flex-wrap:wrap; gap:4px 12px; font-size:.82em; color:var(--secondary-text-color); }
  .lg { display:inline-flex; align-items:center; gap:5px; }
  .dot { width:9px; height:9px; border-radius:50%; display:inline-block; }
  .vids { display:grid; gap:6px; }
  .vid { display:flex; gap:8px; align-items:center; text-decoration:none; color:var(--primary-text-color); }
  .vid img { width:72px; height:40px; object-fit:cover; border-radius:6px; flex:0 0 auto; }
  .label { font-size:.8em; color:var(--secondary-text-color); margin:8px 0 4px; }
  ul.people { list-style:none; margin:6px 0 0; padding:0; }
  ul.people > li { display:flex; align-items:center; gap:8px; flex-wrap:wrap; padding:5px 0; border-bottom:1px solid color-mix(in srgb, var(--divider-color) 50%, transparent); }
  ul.people > li:last-child { border-bottom:none; }
  .who { flex:1 1 12em; min-width:0; }
  .nm { font-weight:500; }
  .role { color:var(--secondary-text-color); font-size:.85em; }
  .pt2 { display:block; color:var(--secondary-text-color); font-size:.8em; }
  a.mail { margin-left:auto; color:var(--primary-color); font-size:.85em; overflow-wrap:anywhere; text-decoration:none; }
  a.mail:hover { text-decoration:underline; }
  .ibadge { display:inline-flex; align-items:center; gap:3px; margin-left:6px; padding:1px 8px; border-radius:999px; border:none; cursor:pointer;
    font:inherit; font-size:.92em; font-weight:600; line-height:1.5; vertical-align:baseline;
    background:color-mix(in srgb, var(--primary-color) 14%, transparent); color:var(--primary-color); }
  .ibadge:hover { background:color-mix(in srgb, var(--primary-color) 22%, transparent); }
  .ibadge:focus-visible { outline:2px solid var(--primary-color); outline-offset:1px; }
  .ibadge .car { display:inline-block; transition:transform .2s; }
  li.open .ibadge .car { transform:rotate(180deg); }
  .ipanel { flex:1 0 100%; margin:2px 0 2px 17px; padding:6px 10px; border-left:3px solid color-mix(in srgb, var(--primary-color) 40%, transparent);
    background:var(--secondary-background-color, rgba(127,127,127,.08)); border-radius:0 8px 8px 0; font-size:.85em; }
  .ic { font-size:.8em; font-weight:700; letter-spacing:.04em; text-transform:uppercase; color:var(--secondary-text-color); margin:4px 0 2px; }
  ul.int { margin:0 0 4px; padding-left:1.1em; list-style:disc; }
  ul.int li { padding:1px 0; overflow-wrap:anywhere; }
  .empty { padding:16px; color:var(--secondary-text-color); }
  @media (max-width: 420px) {
    .banner { height:130px; }
    .banner .txt { flex-direction:column; align-items:flex-start; }
  }
`;

class RiihimakiCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement("riihimaki-card-editor");
  }

  static getStubConfig() {
    return { max_items: 6, show_board: true, show_recordings: true, show_groups: true, show_councillors: true };
  }

  setConfig(config) {
    if (!config) throw new Error("Invalid configuration");
    this._config = { max_items: 6, ...config };
    this._expanded = this._expanded || new Set();
    this._render();
  }

  set hass(hass) {
    const old = this._hass;
    this._hass = hass;
    if (!old || this._changed(old, hass)) this._render();
  }

  get hass() {
    return this._hass;
  }

  getCardSize() {
    return 7;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  _changed(old, hass) {
    const ids = Object.values(discover(hass));
    return old.locale !== hass.locale || old.language !== hass.language || ids.some((id) => old.states[id] !== hass.states[id]);
  }

  _state(id) {
    return id ? this._hass?.states?.[id] : undefined;
  }

  _paint(html) {
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.addEventListener("click", (ev) => {
        const button = ev.target.closest?.("[data-toggle]");
        if (!button) return;
        const key = button.dataset.toggle;
        if (this._expanded.has(key)) this._expanded.delete(key);
        else this._expanded.add(key);
        this._render();
      });
    }
    // Keep accordions open across updates.
    const open = new Set([...this.shadowRoot.querySelectorAll("details[open]")].map((d) => d.dataset.key));
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card>${html}</ha-card>`;
    for (const d of this.shadowRoot.querySelectorAll("details")) if (open.has(d.dataset.key)) d.open = true;
  }

  _render() {
    if (!this._config || !this._hass) return;
    const hass = this._hass;
    const c = this._config;
    const l = lang(hass);
    const ents = discover(hass);
    if (!ents.council_status && !ents.next_meeting) {
      this._paint(`<div class="empty">${esc(t(l, "no_integration"))}</div>`);
      return;
    }
    const status = this._state(ents.council_status);
    const sa = status?.attributes || {};
    const next = this._state(ents.next_meeting);
    const na = next?.attributes || {};
    const latest = this._state(ents.latest_decisions);
    const la = latest?.attributes || {};
    const live = this._state(ents.live_broadcast);
    const lva = live?.attributes || {};
    const state = status?.state;

    // Banner
    const season = c.season || sa.season || "winter";
    const image = safeUrl(c.image) || seasonSvg(season);
    const period = sa.session_period === "autumn" ? t(l, "autumn") : t(l, "spring");
    const pillKey = ["live", "meeting_today", "summer_break", "christmas_break"].includes(state) ? state : "session";
    const banner = `
      <div class="banner"><img src="${esc(image)}" alt="" />
        <div class="txt">
          <div><div class="title">${esc(c.title || t(l, "city"))}</div><div class="sub">${esc(t(l, "council"))} · ${esc(period)}</div></div>
          <span class="status ${pillKey === "live" ? "live" : ""}"><span class="pt"></span>${esc(t(l, pillKey))}</span>
        </div>
      </div>`;

    // Schedule pills
    const pills = [];
    const nextValid = next && !["unknown", "unavailable"].includes(next.state);
    if (nextValid) {
      const tentative = na.tentative ? ` (${t(l, "tentative")})` : "";
      pills.push(`<span class="pill"><ha-icon icon="mdi:calendar-clock"></ha-icon>${esc(t(l, "next_council", { d: formatMeeting(hass, next.state) }))}${esc(tentative)}</span>`);
    } else {
      pills.push(`<span class="pill"><ha-icon icon="mdi:calendar-blank"></ha-icon>${esc(t(l, "no_next"))}</span>`);
    }
    if (live?.state === "on" && safeUrl(lva.video_url)) {
      pills.push(`<a class="pill live" href="${esc(lva.video_url)}" target="_blank" rel="noopener noreferrer"><ha-icon icon="mdi:broadcast"></ha-icon>${esc(t(l, "watch_live"))}</a>`);
    } else if (lva.upcoming && safeUrl(lva.video_url)) {
      pills.push(`<a class="pill" href="${esc(lva.video_url)}" target="_blank" rel="noopener noreferrer"><ha-icon icon="mdi:youtube"></ha-icon>${esc(t(l, "upcoming_live"))}</a>`);
    } else if (state === "meeting_today") {
      pills.push(`<span class="pill"><ha-icon icon="mdi:calendar-star"></ha-icon>${esc(t(l, "today"))}</span>`);
    } else if (sa.days_until_next != null && (state === "summer_break" || state === "christmas_break" || sa.days_until_next > 0)) {
      pills.push(`<span class="pill"><ha-icon icon="mdi:timer-sand"></ha-icon>${esc(t(l, "days", { n: formatNumber(hass, sa.days_until_next) }))}</span>`);
    }

    // Main section: the next agenda, or the latest minutes.
    const max = Math.max(1, Number(c.max_items) || 6);
    const showRoutine = c.show_routine === true;
    let main;
    if ((na.agenda_items || []).length) {
      main = `
        <div class="head"><span>${esc(t(l, "next_agenda"))} · ${esc(formatDate(hass, next.state))}</span>${na.agenda_url ? link(na.title || "", na.agenda_url) : ""}</div>
        ${itemList(l, na.agenda_items, { max, showRoutine, expanded: this._expanded.has("main"), id: "main" })}
        ${safeUrl(na.document_url) ? `<a class="doc" href="${esc(na.document_url)}" target="_blank" rel="noopener noreferrer">${esc(t(l, "open_pdf"))}</a>` : ""}`;
    } else if (latest && !["unknown", "unavailable"].includes(latest.state)) {
      main = `
        <div class="head"><span>${esc(t(l, "latest_minutes"))} · ${esc(formatDate(hass, latest.state))}</span>${la.minutes_url ? link(la.number || "", la.minutes_url) : ""}</div>
        ${itemList(l, la.items, { max, showRoutine, expanded: this._expanded.has("main"), id: "main" })}
        ${safeUrl(la.document_url) ? `<a class="doc" href="${esc(la.document_url)}" target="_blank" rel="noopener noreferrer">${esc(t(l, "open_pdf"))}</a>` : ""}`;
    } else {
      main = `<div class="muted">${esc(t(l, "no_items"))}</div>`;
    }

    // Accordions
    const sections = [];
    const board = this._state(ents.board_latest);
    if (c.show_board !== false && board && !["unknown", "unavailable"].includes(board.state)) {
      const ba = board.attributes || {};
      const kind = ba.type === "agenda" ? t(l, "agenda") : t(l, "minutes");
      sections.push(`
        <details data-key="board"><summary><span>${esc(t(l, "board"))} <span class="sub2">${esc(kind)} ${esc(formatDate(hass, ba.date || board.state))}</span></span></summary>
          ${itemList(l, ba.items, { max, showRoutine, expanded: this._expanded.has("board"), id: "board" })}
          ${safeUrl(ba.url) ? `<a class="doc" href="${esc(ba.url)}" target="_blank" rel="noopener noreferrer">${esc(ba.number || kind)}</a>` : ""}
        </details>`);
    }
    const recordings = lva.recordings || [];
    const earlier = la.earlier || [];
    if (c.show_recordings !== false && (recordings.length || earlier.length)) {
      const vids = recordings
        .filter((v) => safeUrl(v.url))
        .map((v) => `<a class="vid" href="${esc(v.url)}" target="_blank" rel="noopener noreferrer">${safeUrl(v.thumbnail) ? `<img src="${esc(v.thumbnail)}" alt="" loading="lazy" />` : ""}<span>${esc(v.title)}</span></a>`)
        .join("");
      const mins = earlier
        .map((m) => `<li><span class="num">${esc(m.number || "")}</span><span class="ttl">${link(formatDate(hass, m.start), m.url)}</span></li>`)
        .join("");
      sections.push(`
        <details data-key="recordings"><summary><span>${esc(t(l, "recordings"))}</span></summary>
          ${vids ? `<div class="label">${esc(t(l, "recordings_videos"))}</div><div class="vids">${vids}</div>` : ""}
          ${mins ? `<div class="label">${esc(t(l, "recordings_minutes"))}</div><ol class="items">${mins}</ol>` : ""}
        </details>`);
    }
    const seats = this._state(ents.council_seats);
    if (c.show_groups !== false && seats && !["unknown", "unavailable"].includes(seats.state)) {
      const sa2 = seats.attributes || {};
      const chairs = (sa2.councillors || []).filter((p) => p.role);
      sections.push(`
        <details data-key="groups"><summary><span>${esc(t(l, "groups", { n: formatNumber(hass, seats.state) }))}</span></summary>
          ${seatBar(hass, sa2.seats)}
          ${chairs.length ? `<div class="label">${chairs.map((p) => `${esc(p.name)} (${esc(p.party)}) · ${esc(p.role)}`).join("<br>")}</div>` : ""}
          ${sa2.term ? `<div class="label">${esc(t(l, "term", { t: sa2.term }))}</div>` : ""}
        </details>`);
    }

    if (c.show_councillors !== false && seats && (seats.attributes?.councillors || []).length) {
      const people = seats.attributes.councillors;
      sections.push(`
        <details data-key="councillors"><summary><span>${esc(t(l, "councillors", { n: formatNumber(hass, people.length) }))}</span></summary>
          ${councillorList(hass, people, this._expanded)}
        </details>`);
    }

    this._paint(`${banner}<div class="pills">${pills.join("")}</div><hr />${main}${sections.join("")}`);
  }
}

class RiihimakiCardEditor extends HTMLElement {
  static schema = [
    { name: "title", selector: { text: {} } },
    { name: "image", selector: { text: {} } },
    { name: "max_items", selector: { number: { min: 1, max: 20, mode: "box" } } },
    { name: "show_routine", selector: { boolean: {} } },
    { name: "show_board", selector: { boolean: {} } },
    { name: "show_recordings", selector: { boolean: {} } },
    { name: "show_groups", selector: { boolean: {} } },
    { name: "show_councillors", selector: { boolean: {} } },
  ];

  static labels = {
    fi: {
      title: "Otsikko (oletus RIIHIMÄKI)",
      image: "Oma bannerikuva (https-osoite, oletuksena vuodenajan kuva)",
      max_items: "Näytettävien pykälien määrä",
      show_routine: "Näytä myös vakiopykälät (laillisuus, pöytäkirjantarkastajat…)",
      show_board: "Näytä kaupunginhallitus",
      show_recordings: "Näytä tallenteet ja aiemmat pöytäkirjat",
      show_groups: "Näytä valtuustoryhmät",
      show_councillors: "Näytä valtuutetut ja heidän sähköpostiosoitteensa",
    },
    en: {
      title: "Title (default RIIHIMÄKI)",
      image: "Own banner image (https address, default a seasonal picture)",
      max_items: "Number of items shown",
      show_routine: "Also show routine items (legality, minute checkers…)",
      show_board: "Show the city board",
      show_recordings: "Show recordings and earlier minutes",
      show_groups: "Show council groups",
      show_councillors: "Show councillors and their e-mail addresses",
    },
  };

  setConfig(config) {
    this._config = { show_board: true, show_recordings: true, show_groups: true, show_councillors: true, max_items: 6, ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  _render() {
    if (!this._hass || !this._config) return;
    if (!this._form) {
      const l = lang(this._hass);
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) => RiihimakiCardEditor.labels[l]?.[s.name] || s.name;
      this._form.addEventListener("value-changed", (ev) => {
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: ev.detail.value }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.schema = RiihimakiCardEditor.schema;
    this._form.data = this._config;
  }
}

if (!customElements.get("riihimaki-card")) {
  customElements.define("riihimaki-card", RiihimakiCard);
  customElements.define("riihimaki-card-editor", RiihimakiCardEditor);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "riihimaki-card",
    name: "Riihimäki",
    description: "Riihimäen kaupunginvaltuusto: seuraava kokous, esityslista, päätökset ja suora lähetys",
    preview: true,
    documentationURL: "https://github.com/PilcQ/ha-riihimaki",
  });
  console.info(`%c RIIHIMAKI-CARD %c ${CARD_VERSION} `, "color:#fff;background:#1f5aa6;font-weight:700", "color:#1f5aa6");
}

export { CARD_VERSION, RiihimakiCard, RiihimakiCardEditor };
