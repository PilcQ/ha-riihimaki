import { test, before } from "node:test";
import assert from "node:assert/strict";
import { Window } from "happy-dom";

let mod;
const win = new Window();

before(async () => {
  for (const key of ["HTMLElement", "customElements", "document", "CustomEvent"]) {
    globalThis[key] = win[key];
  }
  globalThis.window = win;
  mod = await import("../custom_components/riihimaki/frontend/riihimaki-card.js");
});

const reg = (entity_id, translation_key) => ({ entity_id, translation_key, platform: "riihimaki" });

const items = [
  { number: "1", title: "Kokouksen laillisuus ja päätösvaltaisuus", url: "https://kunta2.riihimaki.fi/a1", routine: true },
  { number: "3", title: "Uramon koulun peruskorjaus", url: "https://kunta2.riihimaki.fi/a3", keywords: ["Uramo"], attachments: 2 },
  ...Array.from({ length: 8 }, (_, i) => ({ number: String(4 + i), title: `Asia ${4 + i}`, url: `https://kunta2.riihimaki.fi/a${4 + i}` })),
];

function hassFixture({ language = "fi", status = "christmas_break", live = "off", agenda = true } = {}) {
  return {
    language,
    locale: { language, date_format: "language", time_format: "24", number_format: "language", time_zone: "server" },
    config: { country: "FI", time_zone: "Europe/Helsinki" },
    entities: {
      "sensor.status_renamed": reg("sensor.status_renamed", "council_status"),
      "sensor.riihimaki_next_meeting": reg("sensor.riihimaki_next_meeting", "next_meeting"),
      "sensor.riihimaki_latest_decisions": reg("sensor.riihimaki_latest_decisions", "latest_decisions"),
      "sensor.riihimaki_board_latest": reg("sensor.riihimaki_board_latest", "board_latest"),
      "sensor.riihimaki_council_seats": reg("sensor.riihimaki_council_seats", "council_seats"),
      "binary_sensor.riihimaki_live_broadcast": reg("binary_sensor.riihimaki_live_broadcast", "live_broadcast"),
      "sensor.other": { entity_id: "sensor.other", platform: "met" },
    },
    states: {
      "sensor.status_renamed": {
        state: status,
        attributes: { season: "winter", session_period: "autumn", days_until_next: 42 },
      },
      "sensor.riihimaki_next_meeting": {
        state: "2027-02-01T16:00:00+00:00",
        attributes: agenda
          ? { title: "Kaupunginvaltuusto 1/2027", agenda_url: "https://kunta2.riihimaki.fi/x", agenda_items: items, document_url: "https://kunta2.riihimaki.fi/pdf" }
          : { title: "Kaupunginvaltuusto", agenda_items: [] },
      },
      "sensor.riihimaki_latest_decisions": {
        state: "2026-12-07",
        attributes: {
          number: "8/2026",
          minutes_url: "https://kunta2.riihimaki.fi/pk",
          items: [{ number: "120", title: "Riihimäen ympäristöpolitiikan päivitys", url: "https://kunta2.riihimaki.fi/p" }],
          earlier: [{ number: "7/2026", start: "2026-11-09T14:00:00+02:00", url: "https://kunta2.riihimaki.fi/e" }],
        },
      },
      "sensor.riihimaki_board_latest": {
        state: "2026-12-14",
        attributes: { type: "minutes", date: "2026-12-14T17:05:00+02:00", number: "21/2026", url: "https://kunta2.riihimaki.fi/b", items: [{ number: "325", title: "Vaalipäivän äänestyspaikat", url: "https://kunta2.riihimaki.fi/b1" }] },
      },
      "sensor.riihimaki_council_seats": {
        state: "43",
        attributes: { term: "1.6.2025–31.5.2029", seats: { SDP: 14, KOK: 11, VAS: 7, VIHR: 3, PS: 3, KD: 3, KESK: 2 }, councillors: [
          { name: "Ahoniemi Taru", party: "SDP", email: "taru.ahoniemi@example.fi", profession: "maankäyttöasiantuntija",
            election: { election: "KV-2025", date: "2025-04-13", source: "https://tulospalvelu.vaalit.fi/KV-2025/fi/ehdkutulos_694.html",
              number: 107, party: "SDP", gender: "female", age: 39, profession: "maankäyttöasiantuntija", status: "elected",
              votes: 145, advance: 59, election_day: 86, share: 1.3, comparative: 505.429,
              districts: [
                { id: "008", name: "Äänestysalue 8", votes: 41, place: "Patastenmäki" }, { id: "006", name: "Äänestysalue 6", votes: 26 },
                { id: "007", name: "Äänestysalue 7", votes: 18 }, { id: "001", name: "Äänestysalue 1", votes: 15 },
                { id: "003", name: "Äänestysalue 3", votes: 13 }, { id: "005", name: "Äänestysalue 5", votes: 12 },
                { id: "002", name: "Äänestysalue 2", votes: 10 }, { id: "004", name: "Äänestysalue 4", votes: 10 },
              ] } },
          { name: "Bitter Riku", party: "KOK", role: "puheenjohtaja", email: "riku.bitter@example.fi",
            interests: [
              { category: "Johtotehtävät ja luottamustoimet", items: ["Esimerkki Oy — Hallituksen jäsen", "Testiyhdistys ry — Puheenjohtaja"] },
              { category: "Muu sidonnaisuus", items: ["Seura <b>ry</b>"] },
            ],
            interests_url: "https://riihimaki.sidonnaisuudet.fi/shared/list/l/user/u" },
          { name: "Jetsu Antti", party: "KOK" },
          { name: "Huijaus", party: "PS", email: "x@y.fi?bcc=evil@z.fi" },
        ] },
      },
      "binary_sensor.riihimaki_live_broadcast": {
        state: live,
        attributes: {
          video_url: live === "on" ? "https://www.youtube.com/watch?v=LiVeVidEo01" : null,
          recordings: [{ title: "Valtuusto 7.12.2026", url: "https://www.youtube.com/watch?v=CwEYeRcVdBU", thumbnail: "https://i2.ytimg.com/vi/CwEYeRcVdBU/hqdefault.jpg" }],
        },
      },
    },
  };
}

function render(config = {}, hass = hassFixture()) {
  const card = document.createElement("riihimaki-card");
  card.setConfig(config);
  card.hass = hass;
  return card;
}

const text = (card) => card.shadowRoot.textContent.replace(/\s+/g, " ");

test("banner, status and next meeting in Finnish", () => {
  const card = render();
  const root = card.shadowRoot;
  assert.equal(root.querySelector(".title").textContent, "RIIHIMÄKI");
  assert.match(root.querySelector(".sub").textContent, /Kaupunginvaltuusto · Syyskausi/);
  assert.match(root.querySelector(".status").textContent, /JOULUTAUKO/);
  assert.match(text(card), /Seuraava valtuusto ma 1\.2\. klo 18\.00/);
  assert.match(text(card), /42 pv seuraavaan kokoukseen/);
  assert.ok(root.querySelector(".banner img").getAttribute("src").startsWith("data:image/svg+xml"));
});

test("agenda list hides routine items, highlights keywords and expands", () => {
  const card = render({ max_items: 5 });
  const root = card.shadowRoot;
  assert.match(root.querySelector(".head").textContent, /Seuraava esityslista · 1\.2\.2027/);
  let rows = root.querySelectorAll(".items")[0].querySelectorAll("li");
  assert.equal(rows.length, 5);
  assert.doesNotMatch(text(card), /laillisuus/);
  assert.equal(root.querySelector(".tag").textContent, "Uramo");
  const more = root.querySelector("button.more");
  assert.match(more.textContent, /Näytä kaikki \(9 pykälää\)/);
  more.click();
  rows = card.shadowRoot.querySelectorAll(".items")[0].querySelectorAll("li");
  assert.equal(rows.length, 9);
  assert.match(card.shadowRoot.querySelector("button.more").textContent, /Näytä vähemmän/);
});

test("routine items can be shown", () => {
  const card = render({ show_routine: true, max_items: 20 });
  assert.match(text(card), /laillisuus/);
});

test("latest minutes when no agenda is published", () => {
  const card = render({}, hassFixture({ agenda: false }));
  assert.match(card.shadowRoot.querySelector(".head").textContent, /Viimeisin pöytäkirja · 7\.12\.2026/);
  assert.match(text(card), /ympäristöpolitiikan/);
});

test("live pill and status", () => {
  const card = render({}, hassFixture({ status: "live", live: "on" }));
  const root = card.shadowRoot;
  assert.ok(root.querySelector(".status.live"));
  const pill = root.querySelector("a.pill.live");
  assert.equal(pill.getAttribute("href"), "https://www.youtube.com/watch?v=LiVeVidEo01");
  assert.match(pill.textContent, /Katso suoraa lähetystä/);
});

test("accordions: board, recordings and council groups", () => {
  const card = render();
  const root = card.shadowRoot;
  const keys = [...root.querySelectorAll("details")].map((d) => d.dataset.key);
  assert.deepEqual(keys, ["latest", "board", "recordings", "groups", "councillors"]);
  assert.match(text(card), /Kaupunginhallitus Pöytäkirja 14\.12\.2026/);
  assert.match(text(card), /Valtuustoryhmät \(43 paikkaa\)/);
  const segs = root.querySelectorAll(".seats .seg");
  assert.equal(segs.length, 7);
  assert.match(segs[0].getAttribute("style"), /flex:14/);
  assert.match(card.shadowRoot.querySelector('details[data-key="groups"]').textContent, /Bitter Riku \(KOK\) · puheenjohtaja/);
});

test("councillors with party and an e-mail link", () => {
  const card = render();
  const list = card.shadowRoot.querySelector('details[data-key="councillors"]');
  assert.match(list.querySelector("summary").textContent, /Valtuutetut \(4\)/);
  const rows = list.querySelectorAll("ul.people > li");
  assert.equal(rows.length, 4);
  assert.match(rows[0].textContent, /Ahoniemi Taru/);
  assert.match(rows[0].textContent, /SDP/);
  const mail = rows[0].querySelector("a.mail");
  assert.equal(mail.getAttribute("href"), "mailto:taru.ahoniemi@example.fi");
  assert.match(rows[1].textContent, /puheenjohtaja/);
  assert.match(rows[1].textContent, /Kokoomus/);
  assert.equal(rows[2].querySelector("a.mail"), null); // no address on the city page
  assert.equal(rows[3].querySelector("a.mail"), null); // not a plain address
});

test("interests badge after the party opens a panel", () => {
  const card = render();
  const rows = () => card.shadowRoot.querySelectorAll('details[data-key="councillors"] ul.people > li');
  // Only councillors with declared interests get a badge; the others stay unchanged.
  assert.equal(card.shadowRoot.querySelectorAll(".ibadge").length, 1);
  assert.equal(rows()[0].querySelector(".ibadge"), null);
  const badge = rows()[1].querySelector(".acts .ibadge");
  assert.match(badge.textContent, /Sidonnaisuudet \(3\)/);
  assert.equal(badge.getAttribute("aria-expanded"), "false");
  assert.equal(card.shadowRoot.querySelector(".panel"), null);
  card.shadowRoot.querySelector('details[data-key="councillors"]').open = true;
  badge.click();
  const panel = rows()[1].querySelector(".panel");
  assert.ok(panel);
  assert.equal(rows()[1].querySelector(".ibadge").getAttribute("aria-expanded"), "true");
  assert.deepEqual([...panel.querySelectorAll(".ic")].map((e) => e.textContent), [
    "Johtotehtävät ja luottamustoimet",
    "Muu sidonnaisuus",
  ]);
  assert.equal(panel.querySelectorAll("ul.int li").length, 3);
  assert.equal(panel.querySelector("b"), null); // text, not markup
  const full = panel.querySelector("a.src");
  assert.match(full.textContent, /Näytä koko sidonnaisuusilmoitus/);
  assert.equal(full.getAttribute("href"), "https://riihimaki.sidonnaisuudet.fi/shared/list/l/user/u");
  // The accordion stays open, and a second click closes the panel.
  assert.equal(card.shadowRoot.querySelector('details[data-key="councillors"]').open, true);
  rows()[1].querySelector(".ibadge").click();
  assert.equal(card.shadowRoot.querySelector(".panel"), null);
});

test("occupation and age on the row, election panel behind the votes button", () => {
  const card = render();
  const rows = () => card.shadowRoot.querySelectorAll('details[data-key="councillors"] ul.people > li');
  const year = new Date().getFullYear();
  // Party · occupation, estimated age now (age on election day + years since).
  assert.equal(rows()[0].querySelector(".pt2").textContent, `SDP · Maankäyttöasiantuntija, ~${39 + year - 2025} v`);
  assert.equal(rows()[2].querySelector(".pt2").textContent, "Kokoomus"); // no election data
  const votes = rows()[0].querySelector(".vbadge");
  assert.match(votes.textContent, /145 ääntä/);
  assert.equal(votes.getAttribute("type"), "button");
  assert.equal(votes.getAttribute("aria-controls"), "panel-0-vote");
  assert.equal(rows()[2].querySelector(".vbadge"), null);
  assert.equal(rows()[0].querySelector(".ibadge"), null); // no interests: no pill, no zero
  votes.click();
  const panel = rows()[0].querySelector(".panel#panel-0-vote");
  assert.ok(panel);
  const t = panel.textContent.replace(/\s+/g, " ");
  assert.match(t, /Kuntavaalit 2025/);
  assert.match(t, /Ehdokas\s*#107/);
  assert.match(t, /\(39 v vaalipäivänä 13\.4\.2025\)/);
  assert.match(t, /Nainen/);
  assert.match(t, /Valittu/);
  assert.match(t, /Äänet yhteensä: 145 ääntä \(1,3 % kunnan äänistä\)/);
  assert.match(t, /Vertausluku: 505,43/);
  assert.match(t, /Ennakkoäänet: 59 \(40,7 %\)/);
  assert.match(t, /86 \(59,3 %\) Vaalipäivä/);
  assert.equal(panel.querySelector(".sbar .adv").style.width, "40.7%");
  // Top 3 districts, the biggest bar full width, and the rest behind a button.
  const districts = () => rows()[0].querySelectorAll("ul.dist li");
  assert.equal(districts().length, 3);
  assert.equal(rows()[0].querySelector(".panel .dh").textContent, "Top 3 äänestysaluetta (Alue / äänestyspaikka):");
  assert.match(districts()[0].textContent, /^Alue 8 \(Patastenmäki\): 41 ääntä/);
  assert.match(districts()[1].textContent, /^Alue 6: 26 ääntä/); // no place given
  assert.equal(districts()[0].querySelector(".dbar span").style.width, "100.0%");
  const more = rows()[0].querySelector(".panel .more");
  assert.match(more.textContent, /Näytä kaikki 8 äänestysaluetta/);
  more.click();
  assert.equal(districts().length, 8);
  assert.match(rows()[0].querySelector(".panel .more").textContent, /Näytä vähemmän/);
  const src = rows()[0].querySelector(".panel a.src");
  assert.equal(src.getAttribute("target"), "_blank");
  assert.equal(src.getAttribute("rel"), "noopener noreferrer");
  assert.match(src.textContent, /Oikeusministeriön tulospalvelu/);
  // Clicking the open pill again closes the panel.
  rows()[0].querySelector(".vbadge").click();
  assert.equal(rows()[0].querySelector(".panel"), null);
});

test("one panel per councillor: the other pill switches the content", () => {
  const hass = hassFixture();
  const bitter = hass.states["sensor.riihimaki_council_seats"].attributes.councillors[1];
  bitter.election = { date: "2025-04-13", age: 60, votes: 279, advance: 150, election_day: 129, districts: [] };
  const card = render({}, hass);
  const row = () => card.shadowRoot.querySelectorAll('details[data-key="councillors"] ul.people > li')[1];
  row().querySelector(".ibadge").click();
  assert.ok(row().querySelector("#panel-1-int"));
  row().querySelector(".vbadge").click();
  assert.equal(row().querySelector("#panel-1-int"), null);
  assert.ok(row().querySelector("#panel-1-vote"));
  assert.equal(row().querySelector(".ibadge").getAttribute("aria-expanded"), "false");
  assert.equal(row().querySelector(".vbadge").getAttribute("aria-expanded"), "true");
  assert.equal(card.shadowRoot.querySelectorAll(".panel").length, 1);
});

test("portrait with initials as the fallback", () => {
  const hass = hassFixture();
  const people = hass.states["sensor.riihimaki_council_seats"].attributes.councillors;
  people[0].photo = "/riihimaki/photos/107-taru-ahoniemi.jpg";
  people[1].photo = "https://evil.example/x.jpg"; // only pictures served by the integration
  const card = render({}, hass);
  const avatars = card.shadowRoot.querySelectorAll("ul.people .av");
  assert.equal(avatars.length, 4);
  assert.equal(avatars[0].textContent, "TA");
  const img = avatars[0].querySelector("img");
  assert.equal(img.getAttribute("src"), "/riihimaki/photos/107-taru-ahoniemi.jpg");
  assert.equal(img.getAttribute("loading"), "lazy");
  assert.equal(avatars[1].querySelector("img"), null);
  assert.equal(avatars[1].textContent, "RB");
  img.dispatchEvent(new win.Event("error"));
  assert.equal(avatars[0].querySelector("img"), null);
  assert.equal(mod.initials("Nurmi-Laitinen Silja"), "SN");
  assert.equal(mod.initials(""), "");
});

test("social media icons after the name, only for given https links", () => {
  const hass = hassFixture();
  const people = hass.states["sensor.riihimaki_council_seats"].attributes.councillors;
  people[0].socials = { website: "https://example.fi", instagram: "https://instagram.com/esimerkki", x: "javascript:alert(1)" };
  people[1].socials = {};
  const card = render({}, hass);
  const rows = card.shadowRoot.querySelectorAll("ul.people > li");
  assert.ok(rows[0].querySelector(".nm").nextElementSibling.classList.contains("soc"));
  const links = [...rows[0].querySelectorAll(".soc a")];
  assert.deepEqual(links.map((a) => a.getAttribute("aria-label")), ["Taru Ahoniemi – Instagram", "Taru Ahoniemi – Kotisivu"]);
  for (const a of links) {
    assert.equal(a.getAttribute("target"), "_blank");
    assert.equal(a.getAttribute("rel"), "noopener noreferrer");
    assert.ok(a.querySelector("svg path").getAttribute("d"));
  }
  assert.equal(rows[1].querySelector(".soc"), null);
  assert.equal(rows[2].querySelector(".soc"), null);
});

test("election promises pill opens a numbered list with the source", () => {
  const hass = hassFixture();
  const people = hass.states["sensor.riihimaki_council_seats"].attributes.councillors;
  people[0].promises = ["Ensimmäinen lupaus", "Toinen <b>lupaus</b>"];
  people[0].promises_url = "https://vaalit.yle.fi/vaalikone/kuntavaalit2025/305/ehdokkaat/1";
  people[1].promises = [];
  const card = render({}, hass);
  const rows = () => card.shadowRoot.querySelectorAll("ul.people > li");
  const pill = () => rows()[0].querySelector(".pbadge");
  assert.equal(rows()[1].querySelector(".pbadge"), null);
  assert.equal(pill(), rows()[0].querySelector(".pls").lastElementChild);
  assert.equal(pill().textContent.trim(), "Vaalilupaukset (2)");
  assert.equal(pill().getAttribute("type"), "button");
  assert.equal(pill().getAttribute("aria-expanded"), "false");
  rows()[0].querySelector(".vbadge").click();
  pill().click();
  assert.equal(pill().getAttribute("aria-expanded"), "true");
  assert.equal(rows()[0].querySelectorAll(".panel").length, 1); // the votes panel closed
  const panel = rows()[0].querySelector("#panel-0-prom");
  assert.deepEqual([...panel.querySelectorAll("ol li")].map((li) => li.textContent), ["Ensimmäinen lupaus", "Toinen <b>lupaus</b>"]);
  assert.match(panel.querySelector("a.src").textContent, /Lähde: Yle Vaalikone 2025/);
  assert.equal(panel.querySelector("a.src").getAttribute("href"), people[0].promises_url);
  pill().click();
  assert.equal(rows()[0].querySelector(".panel"), null);
});

test("age from the year of birth and the age on election day", () => {
  const date = "2025-04-13";
  const at = (iso, e) => mod.currentAge({ date, ...e }, new Date(`${iso}T12:00:00`));
  // Birthday between 1 January and 13 April.
  const early = { age: 46, birth_year: 1979 };
  assert.deepEqual(at("2027-01-02", early), { age: 47, estimate: true });
  assert.deepEqual(at("2027-04-01", early), { age: 48, estimate: true });
  assert.deepEqual(at("2027-04-13", early), { age: 48, estimate: false });
  assert.deepEqual(at("2027-12-31", early), { age: 48, estimate: false });
  // Birthday between 14 April and 31 December.
  const late = { age: 46, birth_year: 1978 };
  assert.deepEqual(at("2027-01-02", late), { age: 48, estimate: false });
  assert.deepEqual(at("2027-05-01", late), { age: 48, estimate: true });
  assert.deepEqual(at("2027-12-22", late), { age: 49, estimate: true });
  // No year of birth, or one that does not fit the official age.
  assert.deepEqual(at("2027-06-01", { age: 46 }), { age: 48, estimate: true });
  assert.deepEqual(at("2027-06-01", { age: 46, birth_year: 1950 }), { age: 48, estimate: true });
  assert.equal(mod.currentAge({}), null);
});

test("sections can be turned off", () => {
  const card = render({ show_latest: false, show_board: false, show_recordings: false, show_groups: false, show_councillors: false });
  assert.equal(card.shadowRoot.querySelectorAll("details").length, 0);
});

test("latest minutes stay on the card when a new agenda is out", () => {
  const root = render().shadowRoot;
  const latest = root.querySelector('details[data-key="latest"]');
  assert.match(latest.querySelector("summary").textContent, /Viimeisin pöytäkirja 7\.12\.2026/);
  assert.match(latest.textContent, /ympäristöpolitiikan/);
  assert.equal(latest.querySelector("a.doc").getAttribute("href"), "https://kunta2.riihimaki.fi/pk");
  // Without an agenda they are the main section, not twice.
  assert.equal(render({}, hassFixture({ agenda: false })).shadowRoot.querySelector('details[data-key="latest"]'), null);
});

test("what was decided opens under the item", () => {
  const hass = hassFixture({ agenda: false });
  const attrs = hass.states["sensor.riihimaki_latest_decisions"].attributes;
  Object.assign(attrs.items[0], {
    decision: "Ehdotus hyväksyttiin.\nToinen <b>kappale</b>.",
    proposal: "Kaupunginvaltuusto hyväksyy ympäristöpolitiikan.",
    votes: [{ yes: 24, no: 6, blank: 13 }, { yes: 24, no: 19, blank: 0 }],
  });
  attrs.items.push({ number: "121", title: "Ilman päätöstekstiä", url: "https://kunta2.riihimaki.fi/q" });
  const outcome = (decision) => {
    const other = hassFixture({ agenda: false });
    Object.assign(other.states["sensor.riihimaki_latest_decisions"].attributes.items[0], { decision });
    return render({}, other).shadowRoot.querySelector(".dec").classList.contains("ok");
  };
  assert.equal(outcome("Valtuusto hyväksyi ehdotuksen."), true);
  assert.equal(outcome("Ehdotus hylättiin."), false);
  assert.equal(outcome("Asia palautettiin valmisteluun."), false);
  const card = render({}, hass);
  const root = card.shadowRoot;
  assert.equal(root.querySelectorAll(".dec").length, 1);
  assert.equal(root.querySelector(".dec .ot").textContent, "Ehdotus hyväksyttiin");
  assert.equal(root.querySelector(".dec .vt").textContent, "Äänestys");
  assert.equal(root.querySelector(".dp"), null);
  root.querySelector(".dec").click();
  const panel = root.querySelector(".dp");
  assert.equal(root.querySelector(".dec").getAttribute("aria-controls"), panel.id);
  assert.deepEqual([...panel.querySelectorAll("p")].map((p) => p.textContent), [
    "Ehdotus hyväksyttiin.",
    "Toinen <b>kappale</b>.",
    "24 jaa, 6 ei, 13 tyhjää",
    "24 jaa, 19 ei",
    "Kaupunginvaltuusto hyväksyy ympäristöpolitiikan.",
  ]);
  assert.equal(panel.querySelector("a.src").getAttribute("href"), "https://kunta2.riihimaki.fi/p");
  root.querySelector(".dec").click();
  assert.equal(root.querySelector(".dp"), null);
});

test("committees and keyword matches of every followed body", () => {
  const hass = hassFixture();
  const id = "sensor.oma_nimi";
  hass.entities[id] = reg(id, "body_latest");
  hass.states[id] = {
    state: "2026-12-16",
    attributes: { type: "agenda", body: "Tekninen lautakunta", body_id: "257", date: "2026-12-16T16:00:00+02:00", url: "https://kunta2.riihimaki.fi/t", items: [{ number: "50", title: "Katusuunnitelma", url: "https://kunta2.riihimaki.fi/t1" }] },
  };
  hass.entities["sensor.kw"] = reg("sensor.kw", "keyword_matches");
  hass.states["sensor.kw"] = {
    state: "1",
    attributes: { matches: [{ number: "50", title: "Katusuunnitelma, Uramo", url: "https://kunta2.riihimaki.fi/t1", keywords: ["Uramo"], kind: "agenda", body: "Tekninen lautakunta", start: "2026-12-16T16:00:00+02:00" }] },
  };
  const card = render({}, hass);
  const section = (key) => card.shadowRoot.querySelector(`details[data-key="${key}"]`);
  assert.match(section(`body-${id}`).textContent.replace(/\s+/g, " "), /Tekninen lautakunta Esityslista 16\.12\.2026 .*Katusuunnitelma/);
  assert.match(section("keywords").querySelector("summary").textContent, /Avainsanaosumat \(1\)/);
  assert.equal(section("keywords").querySelector(".isub").textContent, "Tekninen lautakunta · esityslista 16.12.2026");
  // A change in a committee's sensor repaints the card.
  const next = { ...hass, states: { ...hass.states, [id]: { ...hass.states[id], state: "unknown" } } };
  card.hass = next;
  assert.equal(section(`body-${id}`), null);
  const off = render({ show_bodies: false, show_keywords: false }, hass).shadowRoot;
  assert.equal(off.querySelector('details[data-key="keywords"]'), null);
  assert.equal(off.querySelector(`details[data-key="body-${id}"]`), null);
});

const upcoming = [
  { body: "Kaupunginvaltuusto", start: "2027-02-01T18:00:00+02:00", number: "1/2027", url: "https://kunta2.riihimaki.fi/x" },
  { body: "Kaupunginvaltuusto", start: "2027-03-01T18:00:00+02:00", tentative: true, note: "varaus" },
  { body: "Kaupunginvaltuusto", start: "2027-11-15T14:00:00+02:00", tentative: false, note: "talousarviokokous alk. klo 14" },
];

test("upcoming meetings", () => {
  const hass = hassFixture();
  hass.states["sensor.riihimaki_next_meeting"].attributes.upcoming = upcoming;
  const list = render({}, hass).shadowRoot.querySelector('details[data-key="upcoming"]');
  assert.match(list.querySelector("summary").textContent, /Tulevat kokoukset \(3\)/);
  assert.deepEqual([...list.querySelectorAll("li")].map((li) => [...li.children].map((c) => c.textContent).join(" | ")), [
    "ma 1.2. klo 18.00 | Kaupunginvaltuusto · esityslista",
    "ma 1.3. klo 18.00 | Kaupunginvaltuusto (varaus)",
    "ma 15.11. klo 14.00 | Kaupunginvaltuusto (talousarviokokous)",
  ]);
  hass.states["sensor.riihimaki_next_meeting"].attributes.upcoming = upcoming.slice(0, 1);
  assert.equal(render({}, hass).shadowRoot.querySelector('details[data-key="upcoming"]'), null); // already on top
});

test("small card: agenda, live broadcast and more info", () => {
  const card = render({ compact: true });
  let mini = card.shadowRoot.querySelector("a.mini");
  assert.equal(mini.getAttribute("href"), "https://kunta2.riihimaki.fi/x");
  assert.equal(mini.querySelector(".m1").textContent, "ma 1.2. klo 18.00");
  assert.equal(mini.querySelector(".m2").textContent, "Kaupunginvaltuusto · esityslista · 42 pv");
  assert.match(mini.querySelector(".status").textContent, /JOULUTAUKO/);
  assert.equal(card.shadowRoot.querySelector("details"), null);
  assert.equal(card.getGridOptions().rows, 1);
  assert.equal(card.getCardSize(), 1);

  mini = render({ compact: true }, hassFixture({ status: "live", live: "on" })).shadowRoot.querySelector("a.mini");
  assert.equal(mini.getAttribute("href"), "https://www.youtube.com/watch?v=LiVeVidEo01");
  assert.ok(mini.querySelector(".status.live"));

  const plain = render({ compact: true }, hassFixture({ status: "session", agenda: false }));
  const opened = [];
  plain.addEventListener("hass-more-info", (ev) => opened.push(ev.detail.entityId));
  assert.equal(plain.shadowRoot.querySelector(".status"), null);
  plain.shadowRoot.querySelector("button.mini").click();
  assert.deepEqual(opened, ["sensor.riihimaki_next_meeting"]);
});

test("the keyboard focus stays on the button that was used", () => {
  const card = render();
  document.body.append(card);
  const badge = card.shadowRoot.querySelector(".vbadge");
  badge.focus();
  badge.click();
  const active = card.shadowRoot.activeElement;
  assert.ok(active.classList.contains("vbadge"));
  assert.equal(active.getAttribute("aria-expanded"), "true");
  card.remove();
});

test("role is with the party, and in the language of the card", () => {
  const row = (hass) => render({}, hass).shadowRoot.querySelectorAll("ul.people > li")[1];
  assert.equal(row(hassFixture()).querySelector(".pt2").textContent, "Kokoomus · puheenjohtaja");
  assert.equal(row(hassFixture()).querySelector(".r1 .role"), null);
  assert.equal(row(hassFixture({ language: "en" })).querySelector(".pt2").textContent, "National Coalition · chair");
  assert.equal(mod.roleText("en", "2. varapuheenjohtaja"), "2nd vice chair");
  assert.equal(mod.roleText("en", "Varapuheenjohtaja"), "vice chair");
  assert.equal(mod.roleText("en", "ryhmyri"), "ryhmyri");
  assert.equal(mod.roleText("fi", "1. varapuheenjohtaja"), "1. varapuheenjohtaja");
});

test("English", () => {
  const card = render({}, hassFixture({ language: "en" }));
  assert.match(text(card), /City council · Autumn session/);
  assert.match(text(card), /CHRISTMAS BREAK/);
  // English UI in Finland: English weekday, Finnish date and time format.
  assert.match(text(card), /Next council Mon 1\.2\. 18\.00/);
  assert.match(text(card), /Council groups \(43 seats\)/);
  assert.match(text(card), /Interests \(3\)/);
});

test("date format follows the profile", () => {
  const hass = hassFixture({ language: "en" });
  hass.config.country = "US";
  hass.locale.date_format = "YMD";
  assert.equal(mod.formatDate(hass, "2026-12-07"), "2026/12/7");
  hass.locale.time_format = "12";
  assert.match(mod.formatTime(hass, "2027-02-01T16:00:00+00:00"), /6:00\s?PM/i);
});

test("unsafe links are not rendered", () => {
  const hass = hassFixture();
  hass.states["sensor.riihimaki_next_meeting"].attributes.agenda_items = [{ number: "1", title: "x<script>", url: "javascript:alert(1)" }];
  const card = render({}, hass);
  const html = card.shadowRoot.innerHTML;
  assert.doesNotMatch(html, /javascript:/);
  assert.doesNotMatch(html, /x<script>/);
});

test("no integration", () => {
  const card = render({}, { language: "fi", locale: { language: "fi" }, entities: {}, states: {} });
  assert.match(text(card), /Riihimäki-integraatiota ei löytynyt/);
});

test("all seasons give an image", () => {
  for (const s of ["winter", "spring", "summer", "autumn"]) {
    assert.ok(mod.seasonSvg(s).length > 500);
  }
});

test("registered for the card picker with an editor", () => {
  assert.ok(window.customCards.some((c) => c.type === "riihimaki-card"));
  const cls = customElements.get("riihimaki-card");
  assert.equal(cls.getConfigElement().tagName.toLowerCase(), "riihimaki-card-editor");
  assert.equal(cls.getStubConfig().max_items, 6);
});
