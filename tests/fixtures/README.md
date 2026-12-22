# Test fixtures

Saved on 21 December 2026.

| File | What |
|---|---|
| `ktweb_pk_rss_250.xml` | Real: minutes feed of the city council (KTweb) |
| `ktweb_epj_rss_all.xml` | Real: agenda feed of all bodies |
| `ktweb_pk_asil_9744.htm`, `ktweb_pk_asil_9775.htm` | Real: item lists of the council's and the city board's latest minutes |
| `ktweb_epj_asil_9721.htm` | Real: an agenda item list |
| `city_council.html` | Real: riihimaki.fi council page; scripts removed and e-mail addresses replaced with example.fi ones |
| `youtube_feed.xml` | Real: the city's YouTube feed, first six videos |
| `youtube_live_off.html` | Real canonical link of the /live page when nothing is live, rest trimmed |
| `ktweb_epj_rss_250.xml`, `ktweb_epj_rss_empty.xml`, `ktweb_epj_asil_9800.htm` | Synthetic council agenda for 1.2.2027 in the real layout (no council agenda was out on the day) |
| `youtube_live_on.html`, `youtube_live_upcoming.html` | Synthetic live and upcoming pages with the markers the parser looks for |

## Register of interests (sidonnaisuudet.fi)

- `interests_entities.json`: the real category and field schema of the Riihimäki list (`/shared/list/<list>/entities`, 21.12.2026). It holds no personal data.
- `interests_users.json`: **synthetic** people in the shape of `/shared/list/<list>/users`: an approved declaration with every category, a secret item and a business id, one still in progress, one with nothing to declare and an official who is not a councillor. No real person's declaration is stored in the repository. The tests rename one councillor on the city page to the synthetic "Testinen Teemu" so that the matching can be tested.

## Election results

The 2025 municipal election results are not a test fixture but bundled data
(`custom_components/riihimaki/data/kv2025.json`), built from the Ministry of
Justice's open data by `scripts/build_election_data.py`. The tests use it as is.

The same goes for the social media links and election promises from Yle's 2025
election compass (`data/yle2025.json`, `scripts/build_yle_data.py`). The tests of
the script use synthetic candidates. Portraits are never stored in the
repository: the tests download a few synthetic bytes instead.
