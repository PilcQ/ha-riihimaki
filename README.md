# Riihimäki for Home Assistant

[![Validate](https://github.com/PilcQ/ha-riihimaki/actions/workflows/validate.yml/badge.svg)](https://github.com/PilcQ/ha-riihimaki/actions/workflows/validate.yml)
[![Tests](https://github.com/PilcQ/ha-riihimaki/actions/workflows/tests.yml/badge.svg)](https://github.com/PilcQ/ha-riihimaki/actions/workflows/tests.yml)
[![Marketplace](https://img.shields.io/badge/Home%20Assistant-Marketplace-41BDF5.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=PilcQ&repository=ha-riihimaki&category=integration)
[![Release](https://img.shields.io/github/v/release/PilcQ/ha-riihimaki)](https://github.com/PilcQ/ha-riihimaki/releases)
[![License](https://img.shields.io/github/license/PilcQ/ha-riihimaki)](LICENSE)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2025.3%2B-41BDF5?logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![Installations](https://img.shields.io/badge/dynamic/json?color=41BDF5&logo=home-assistant&label=installations&query=%24.riihimaki.total&url=https%3A%2F%2Fanalytics.home-assistant.io%2Fcustom_integrations.json)](https://analytics.home-assistant.io/)
[![Last commit](https://img.shields.io/github/last-commit/PilcQ/ha-riihimaki)](https://github.com/PilcQ/ha-riihimaki/commits/main)
[![Issues](https://img.shields.io/github/issues/PilcQ/ha-riihimaki)](https://github.com/PilcQ/ha-riihimaki/issues)
[![Stars](https://img.shields.io/github/stars/PilcQ/ha-riihimaki?style=flat)](https://github.com/PilcQ/ha-riihimaki/stargazers)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-pilcq-FFDD00?logo=buymeacoffee&logoColor=black)](https://www.buymeacoffee.com/pilcq)

Seuraa Riihimäen kaupunginvaltuuston päätöksentekoa Home Assistantissa: seuraava kokous ja sen esityslista, viimeisimmät päätökset, kokouskalenteri, suora YouTube-lähetys ja valtuuston paikkajako. Halutessasi mukaan saa myös kaupunginhallituksen ja lautakunnat sekä omat avainsanat, joista tulee ilmoitus, kun ne mainitaan esityslistalla. Ei API-avaimia, ei pilvipalveluja: tiedot haetaan suoraan kaupungin omista julkaisuista.

> 🇬🇧 **In English:** Follow the Riihimäki (Finland) city council in Home Assistant: the next meeting and its agenda, what was decided and how the votes went, upcoming meetings, a meeting calendar, live YouTube broadcasts, the council's seat distribution and every councillor with party, occupation, age, e-mail link, portrait, social media links, declared interests, 2025 election result and election promises, optionally with the city board, committees and your own keywords. The UI is in Finnish and English.

<p align="center"><img src="https://raw.githubusercontent.com/PilcQ/ha-riihimaki/main/images/card.png" alt="Riihimäki-kortti vaaleassa ja tummassa teemassa sekä englanniksi" width="820"></p>
<p align="center"><sub>Kortti vaaleassa ja tummassa teemassa sekä englanniksi. Esityslistan pykälät ovat testiaineistoa.</sub></p>

> 🌐 **Esittely kuvien kanssa:** [mitä integraatio tekee ja miten saat sen käyttöön](https://www.kulppalabs.fi/home-assistant/riihimaki/) (Kulppa Labs)

## Mitä se tekee

- **Seuraava kokous:** valtuuston kokousaika kaupungin verkkosivun kokouspäivistä, tarkennettuna KTweb-julkaisujärjestelmän esityslistalla heti kun se julkaistaan. Mukana pykälät (numero, otsikko, linkki, liitteiden määrä).
- **Viimeisimmät päätökset:** tuoreimman pöytäkirjan pykälät linkkeineen ja koko pöytäkirjan PDF, sekä aiemmat pöytäkirjat. Ne näkyvät kortissa myös silloin, kun seuraava esityslista on jo julkaistu.
- **Mitä päätettiin:** valtuuston viimeisimmän pöytäkirjan jokaisen asian alla näkyy päätös, esimerkiksi *Ehdotus hyväksyttiin*. Napauttamalla aukeavat päätösteksti, päätösehdotus ja äänestysten tulokset (jaa, ei, tyhjää). Pitkät tekstit lyhennetään, ja koko pykälään on linkki.
- **Tulevat kokoukset:** valtuuston kokouspäivät ja muiden seurattujen toimielinten julkaistut esityslistat yhtenä listana.
- **Valtuuston tila:** istuntokausi, kokous tänään, suora lähetys, kesätauko tai joulutauko, vuodenaika ja päiviä seuraavaan kokoukseen.
- **Suora lähetys:** kaupungin YouTube-kanavan live-tila ilman API-avainta. Kokouspäivinä kanavaa tarkistetaan muutaman minuutin välein kokouksen aikaan, muuten harvoin. Uusimmat kokoustallenteet linkkeineen.
- **Kokouskalenteri:** valtuuston (ja muiden seurattujen toimielinten) kokoukset Home Assistantin kalenteriin.
- **Kaupunginhallitus ja lautakunnat:** valinnaisesti tuorein esityslista tai pöytäkirja jokaiselle valitulle toimielimelle, myös kortissa.
- **Avainsanat:** esim. oman asuinalueen, koulun tai kadun nimi. Osumat korostetaan kortissa, kootaan kaikista seuratuista toimielimistä omaan osioonsa ja niistä tulee tapahtuma automaatioille.
- **Valtuustoryhmät:** 43 paikan jako puolueittain ja puheenjohtajisto kaupungin sivulta.
- **Valtuutetut:** kaikki valtuutetut puolueineen ja kaupungin sivulla julkaistuine sähköpostiosoitteineen. Osoitetta napauttamalla aukeaa uusi sähköpostiviesti.
- **Ammatti, ikä ja kuntavaalit 2025:** jokaisen valtuutetun rivillä näkyy puolueen perässä ilmoitettu ammatti ja ikä. Ikä lasketaan syntymävuodesta (Yle Vaalikone) ja virallisesta iästä vaalipäivänä 13.4.2025. Syntymäpäivä ei ole tiedossa, joten iän edessä on ~ silloin, kun tämän vuoden syntymäpäivä on voinut jo olla tai olla vielä edessä. Painike *N ääntä* avaa paneelin, jossa ovat ehdokasnumero, sukupuoli, valintatieto, äänet ja osuus kunnan äänistä, vertausluku, ennakko- ja vaalipäivän äänten jakauma sekä äänet äänestysalueittain (kolme suurinta, loput *Näytä kaikki* -painikkeella). Virallisessa datassa alueilla on vain numero, joten perässä on kaupunginosa, jossa alueen äänestyspaikka on (Uramo, Peltosaari, Herajoki, Patastenmäki), tai muilla alueilla äänestyspaikka kaupungin vaalitiedotteesta, esimerkiksi *Alue 4 (Peltosaari)* ja *Alue 1 (Kalevantalo)*. Alueiden rajoja ei ole julkaistu. Valtuutetulla voi olla auki yksi paneeli kerrallaan.
- **Kuva, some-tilit ja vaalilupaukset:** valtuutetun kuva puolueen värisessä kehyksessä (ilman kuvaa nimikirjaimet), nimen perässä kuvakkeet hänen ilmoittamiinsa some-tileihin ja kotisivulle sekä painike *Vaalilupaukset (n)*, joka avaa ehdokkaan omat lupaukset Ylen vuoden 2025 vaalikoneesta. Ne näkyvät vain niillä, jotka ovat tiedot vaalikoneeseen antaneet.
- **Sidonnaisuudet:** niillä valtuutetuilla, jotka ovat tehneet ilmoituksen kaupungin [sidonnaisuusrekisteriin](https://riihimaki.sidonnaisuudet.fi/shared/list/c6431830-c9dd-49b2-951c-6a4cc93d2a07), puolueen perässä on merkki *Sidonnaisuudet (n)*. Sitä napauttamalla aukeaa rivin alle paneeli, jossa johtotehtävät ja luottamustoimet, merkittävä varallisuus ja muut sidonnaisuudet sekä linkki koko ilmoitukseen. Ilmoitusvelvollisia ovat muun muassa kaupunginhallituksen jäsenet ja valtuuston puheenjohtajisto, joten merkki ei näy kaikilla.
- **Lovelace-kortti** tulee integraation mukana ja ilmestyy korttivalikkoon heti asennuksen jälkeen. Siitä on myös **pieni versio**, joka näyttää yhdellä rivillä seuraavan kokouksen ja suoran lähetyksen.
- **Valmiit automaatiopohjat (blueprint):** uusi esityslista, muistutus ennen kokousta, suora lähetys alkoi ja avainsanaosuma.

## Asennus Marketplacesta

1. Avaa Home Assistantissa *Asetukset > Marketplace*.
2. Lisää tämä repositorio mukautettuna repositoriona (tyyppi *Integraatio*), jos se ei vielä ole luettelossa:

   [![Avaa Marketplacessa](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=PilcQ&repository=ha-riihimaki&category=integration)
3. Asenna **Riihimäki** ja käynnistä Home Assistant uudelleen.
4. Lisää integraatio: *Asetukset > Laitteet ja palvelut > Lisää integraatio > Riihimäki*.

   [![Lisää integraatio](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=riihimaki)

## Manuaalinen asennus

1. Lataa `riihimaki.zip` uusimmasta [julkaisusta](https://github.com/PilcQ/ha-riihimaki/releases/latest).
2. Pura se kansioon `config/custom_components/riihimaki/`.
3. Käynnistä Home Assistant uudelleen ja lisää integraatio kuten yllä.

## Asetukset

Kaikki asetukset tehdään käyttöliittymässä, ja niitä voi muuttaa myöhemmin (*Määritä* tai *Määritä uudelleen*). Entiteettien tunnukset säilyvät.

| Asetus | Selitys |
|---|---|
| Seurattavat toimielimet | Kaupunginvaltuusto aina. Lisäksi esim. kaupunginhallitus, elinvoimalautakunta, sivistyksen ja hyvinvoinnin lautakunta, tekninen lautakunta. |
| Avainsanat | Pilkuilla erotettuna, esim. `Peltosaari, Uramon koulu, kaavoitus`. Kirjainkoolla ei ole väliä ja sanan osa riittää. |
| Seuraa suoria lähetyksiä | YouTube-kanavan live-tilan tarkistus. |
| Päivitysväli | 30–240 minuuttia (oletus 60). Esityslistat ilmestyvät noin viikkoa ennen kokousta, joten tiheämpää ei tarvita. |
| YouTube API -avain | Valinnainen. Tekee live-tunnistuksesta tarkemman, mutta kuluttaa avaimen kiintiötä. |

## Entiteetit

| Entiteetti | Tila | Tärkeimmät attribuutit |
|---|---|---|
| `sensor.riihimaki_council_status` | `session`, `meeting_today`, `live`, `summer_break`, `christmas_break` | `season`, `session_period`, `next_meeting`, `days_until_next`, `break`, `live_url` |
| `sensor.riihimaki_next_meeting` | Seuraavan valtuuston kokouksen alkamisaika | `title`, `agenda_url`, `document_url`, `agenda_items`, `item_count`, `note`, `tentative`, `upcoming` (tulevat kokoukset) |
| `sensor.riihimaki_latest_decisions` | Viimeisimmän pöytäkirjan päivämäärä | `number`, `minutes_url`, `document_url`, `items` (myös `decision`, `proposal` ja `votes`), `earlier` |
| `binary_sensor.riihimaki_live_broadcast` | `on` suoran lähetyksen aikana | `video_title`, `video_url`, `embed_url`, `council_meeting`, `upcoming`, `latest_recording_title`, `latest_recording_url`, `published_at`, `recordings` |
| `sensor.riihimaki_board_latest` | Kaupunginhallituksen tuorein julkaisu (jos valittu) | `type` (agenda/minutes), `date`, `url`, `items` |
| `sensor.riihimaki_<toimielin>_latest` | Muiden valittujen toimielinten tuorein julkaisu | kuten yllä |
| `sensor.riihimaki_council_seats` | Valtuutettujen määrä | `seats` (puolue → paikat), `councillors` (`name`, `party`, `role`, `email`, `profession`, `election` eli kuntavaalien 2025 tulos, `photo`, `socials`, `promises` ja `promises_url` sekä ilmoituksen tehneillä `interests` ja `interests_url`), `term`, `interests_url` |
| `sensor.riihimaki_keyword_matches` | Avainsanaosumien määrä (jos avainsanoja on) | `keywords`, `matches` |
| `button.riihimaki_refresh_compass` | Painike *Hae valtuutettujen tiedot uudelleen* | Hakee kuvat, some-linkit, syntymävuodet ja vaalilupaukset uudelleen Ylen vaalikoneesta |
| `calendar.riihimaki_meetings` | Käynnissä tai seuraavana oleva kokous | Kokoukset kalenterinäkymään |

Pitkiä luetteloita (pykälät, tulevat kokoukset, avainsanaosumat ja valtuutetut) ei tallenneta Home Assistantin historiaan.

Jokaisessa pykälässä on `number`, `title`, `url` ja tarvittaessa `pdf_url`, `attachments`, `keywords` sekä `routine` (vakiopykälät kuten laillisuus ja pöytäkirjantarkastajat).

### Tapahtumat

| Tapahtuma | Milloin | Data |
|---|---|---|
| `riihimaki_new_agenda` | Uusi esityslista | `body`, `number`, `start`, `url`, `document_url`, `item_count`, `items` |
| `riihimaki_new_minutes` | Uusi pöytäkirja | kuten yllä |
| `riihimaki_keyword_match` | Uudessa julkaisussa on avainsana | `keyword`, `kind`, `body`, `item_number`, `item_title`, `item_url` |
| `riihimaki_broadcast_started` | YouTube-kanavalla alkoi suora lähetys | `title`, `url`, `video_id`, `council` |

Tapahtumia ei laukea integraation ensimmäisellä päivityksellä eikä Home Assistantin uudelleenkäynnistyksen jälkeen jo nähdyistä julkaisuista. Kun lisäät seurattavan toimielimen, sen aiemmista kokouksista ei tule tapahtumia.

## Kortti

Kortti asentuu integraation mukana. Lisää se kojelautaan: *Muokkaa > Lisää kortti > Riihimäki*.

```yaml
type: custom:riihimaki-card
max_items: 6          # näytettävät pykälät, loput "Näytä kaikki" -painikkeen takana
show_routine: false   # vakiopykälät piilossa
show_keywords: true   # avainsanaosumat kaikista seuratuista toimielimistä
show_latest: true     # viimeisin pöytäkirja myös, kun uusi esityslista on julkaistu
show_upcoming: true   # tulevat kokoukset
show_board: true      # kaupunginhallitus
show_bodies: true     # muut seuratut toimielimet
show_recordings: true # tallenteet ja aiemmat pöytäkirjat
show_groups: true     # valtuustoryhmien paikkajako
show_councillors: true # valtuutetut, ammatit, iät, sähköpostilinkit, sidonnaisuudet, vaalitulokset ja -lupaukset
# image: https://...  # oma bannerikuva vuodenaikakuvan tilalle
```

<p align="center"><img src="https://raw.githubusercontent.com/PilcQ/ha-riihimaki/main/images/card-live.png" alt="Kortti suoran lähetyksen aikana" width="360"> <img src="https://raw.githubusercontent.com/PilcQ/ha-riihimaki/main/images/card-councillors.png" alt="Valtuutettujen lista sähköpostilinkkeineen" width="360"></p>
<p align="center"><img src="https://raw.githubusercontent.com/PilcQ/ha-riihimaki/main/images/card-election.png" alt="Valtuutetun kuntavaalitulos avautuvassa paneelissa" width="420"></p>
<p align="center"><sub>Suora lähetys, valtuutettujen lista sekä avattu vaalitulospaneeli. Kuvien nimet, sähköpostiosoitteet ja sidonnaisuudet ovat esimerkkejä.</sub></p>

### Pieni kortti

<p align="center"><img src="https://raw.githubusercontent.com/PilcQ/ha-riihimaki/main/images/card-compact.png" alt="Pieni kortti: seuraava kokous sekä suora lähetys" width="820"></p>

Yhden rivin versio, jossa ovat vain seuraava kokous ja suora lähetys. Napautus avaa suoran lähetyksen, muuten esityslistan, ja jos sitäkään ei ole, kokouksen tiedot. Valitse kortin asetuksista *Pieni kortti* tai kirjoita:

```yaml
type: custom:riihimaki-card
compact: true
```

### Mitä päätettiin

<p align="center"><img src="https://raw.githubusercontent.com/PilcQ/ha-riihimaki/main/images/card-decisions.png" alt="Viimeisimmän pöytäkirjan päätökset ja äänestystulos kortissa" width="420"></p>
<p align="center"><sub>Kuvan pykälät ja äänestystulos ovat esimerkkejä.</sub></p>

Äänestyksessä *jaa* tarkoittaa yleensä pohjaehdotuksen tai käsittelyn jatkamisen kannattamista. Tarkka äänestysesitys on koko pykälässä. Päätökset luetaan vain valtuuston viimeisimmästä pöytäkirjasta.

### Ulkoasu

Bannerin kuva vaihtuu vuodenajan mukaan (piirretty kuvitus, ei valokuva eikä vaakuna). Päivämäärät, kellonajat ja luvut noudattavat Home Assistantin profiilisi kieli-, päivämäärä-, aika- ja numeromuotoa sekä aikavyöhykeasetusta. Kortti toimii vaaleassa ja tummassa teemassa.

## Automaatiot (blueprintit)

| Automaatio | Tuo |
|---|---|
| Uusi esityslista (tai pöytäkirja) julkaistu: toimielin, kokousaika ja tärkeimmät asiat, napauttamalla esityslista auki ([tiedosto](blueprints/automation/riihimaki/new_agenda.yaml)) | [![Tuo blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-riihimaki%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Friihimaki%2Fnew_agenda.yaml) |
| Muistutus ennen kokousta, oletuksena tuntia ennen, napauttamalla esityslista auki ([tiedosto](blueprints/automation/riihimaki/meeting_reminder.yaml)) | [![Tuo blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-riihimaki%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Friihimaki%2Fmeeting_reminder.yaml) |
| Valtuuston suora lähetys alkoi, napauttamalla lähetys auki ([tiedosto](blueprints/automation/riihimaki/live_broadcast.yaml)) | [![Tuo blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-riihimaki%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Friihimaki%2Flive_broadcast.yaml) |
| Avainsana esityslistalla, esim. oman asuinalueen nimi ([tiedosto](blueprints/automation/riihimaki/keyword_match.yaml)) | [![Tuo blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-riihimaki%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Friihimaki%2Fkeyword_match.yaml) |

Käyttöönotto: paina *Tuo*-painiketta, valitse puhelin ja tallenna. Blueprint löytyy sen jälkeen kohdasta *Asetukset > Automaatiot ja skenaariot > Blueprintit*, josta siitä tehdään automaatio.

Sama ilman blueprintiä, muokattavaksi:

```yaml
alias: Uusi valtuuston esityslista
triggers:
  - trigger: event
    event_type: riihimaki_new_agenda
    event_data:
      body: Kaupunginvaltuusto
actions:
  - action: notify.mobile_app_puhelin
    data:
      title: "Valtuusto: esityslista {{ trigger.event.data.number }}"
      message: "{{ trigger.event.data['items'][:4] | join(' · ') }}"
      data:
        url: "{{ trigger.event.data.url }}"
```

## Tietolähteet

| Tieto | Lähde | Päivitys |
|---|---|---|
| Esityslistat ja pöytäkirjat | Riihimäen KTweb-julkaisujärjestelmä [kunta2.riihimaki.fi](https://kunta2.riihimaki.fi/ktwebscr/epj_tek_tweb.htm): toimielinkohtaiset RSS-syötteet ja kokousten asialistat | Päivitysvälin mukaan; julkaistu pöytäkirja luetaan kerran, esityslista enintään 3 h välein. Valtuuston viimeisimmän pöytäkirjan päätökset luetaan kerran, yksi asia kerrallaan, ja tallennetaan omaan Home Assistantiisi |
| Kokouspäivät ja valtuutetut | [riihimaki.fi: Kaupunginvaltuusto](https://www.riihimaki.fi/vaikuta-ja-tutustu/paatoksenteko/kaupunginvaltuusto/) | Kerran vuorokaudessa |
| Sidonnaisuudet | Kaupungin [sidonnaisuusrekisteri](https://riihimaki.sidonnaisuudet.fi/shared/list/c6431830-c9dd-49b2-951c-6a4cc93d2a07) (sidonnaisuudet.fi): sama julkinen tieto, jonka rekisterin sivut näyttävät. Valtuutettu yhdistetään ilmoitukseen nimen perusteella. | Kerran vuorokaudessa |
| Ammatti, ikä ja kuntavaalit 2025 | Oikeusministeriön tulospalvelun [avoin data](https://tulospalvelu.vaalit.fi/KV-2025/fi/ladattavat_tiedostot.html) (ehdokastiedosto, tarkastuslaskenta). Päättyneen vaalin tulos ei muutu, joten Riihimäen valitut ja varavaltuutetut on poimittu integraation mukaan (`data/kv2025.json`, skripti `scripts/build_election_data.py`), eikä integraatio lataa 24 Mt:n valtakunnallista tiedostoa. | Ei päivity (kiinteä tulos) |
| Syntymävuosi, some-tilit ja vaalilupaukset | [Yle Vaalikone 2025](https://vaalit.yle.fi/vaalikone/kuntavaalit2025/305): ehdokkaiden itse antamat tiedot. Ne eivät ole integraation mukana: Home Assistant lukee Riihimäen ehdokaslistan suoraan Yleltä, tallentaa valittujen ja varavaltuutettujen tiedot (`.storage/riihimaki.compass`) ja yhdistää ne virallisiin tuloksiin ehdokasnumerolla ja nimellä. | Kerran (epäonnistunut haku uudelleen vuorokauden päästä) tai painikkeella *Hae valtuutettujen tiedot uudelleen* |
| Valtuutettujen kuvat | Ylen vaalikoneen ehdokaskuvat. Kuvat eivät ole integraation mukana: kukin haetaan kerran omaan Home Assistantiisi (`.storage/riihimaki_photos`) ja näytetään sieltä. Kuvien oikeudet kuuluvat niiden oikeudenhaltijoille. | Kuten yllä |
| Suorat lähetykset ja tallenteet | Kaupungin [YouTube-kanava](https://www.youtube.com/channel/UCn-_8yjgB9MASUR1IXnql2Q): kanavan syöte ja /live-sivu | Kokousten aikaan 3 min välein, muuten päivitysvälin mukaan |

Integraatio kuormittaa kaupungin palveluita mahdollisimman vähän: selkeä User-Agent, harva päivitysväli, yksi syöte toimielintä kohden ja kokousten asialistat vain uusille julkaisuille. KTweb-osa on kirjoitettu niin, että sen voi myöhemmin ottaa käyttöön muissakin samaa järjestelmää käyttävissä kunnissa.

Asiakirjat ovat Riihimäen kaupungin julkisia asiakirjoja. Integraatio ei ole kaupungin eikä Ylen tekemä eikä virallinen palvelu.

## Vianmääritys

- **"Kaupungin julkaisupalveluun ei saatu yhteyttä":** kunta2.riihimaki.fi ei vastannut. Yritä hetken päästä uudelleen.
- **Esityslistaa ei näy:** esityslista julkaistaan yleensä noin viikkoa ennen kokousta. Siihen asti kortti näyttää viimeisimmän pöytäkirjan.
- **Jokin lähde ei vastaa:** yhtä hakua odotetaan enintään 15 sekuntia. Muut lähteet luetaan silti, vanhat tiedot jäävät näkyviin ja haku toistetaan seuraavalla päivityksellä.
- **Päätöstekstejä ei näy:** ne luetaan taustalla hetki sen jälkeen, kun pöytäkirja on löytynyt. Jos kaupungin palvelu ei vastaa, haku toistetaan noin kolmen tunnin päästä.
- **Muistutus ei tule:** muistutus lähtee kokouskalenterin ajan mukaan. Muiden toimielinten kokous on kalenterissa vasta, kun sen esityslista on julkaistu.
- **Kuvat, some-kuvakkeet tai vaalilupaukset puuttuvat:** valtuutettu ei ole antanut niitä Ylen vaalikoneeseen tai niitä ei vielä ole saatu haettua. Ne haetaan taustalla heti asennuksen tai päivityksen jälkeen ja säilyvät sen jälkeen omassa Home Assistantissasi. Voit hakea ne uudelleen painikkeella *Asetukset > Laitteet ja palvelut > Riihimäki > (laite) > Hae valtuutettujen tiedot uudelleen*.
- **Suora lähetys ei tunnistu:** live-tila tarkistetaan tiheästi vain valtuuston kokousten aikaan. Jos YouTube muuttaa sivuaan, lisää asetuksiin YouTube API -avain.
- **Diagnostiikka:** *Asetukset > Laitteet ja palvelut > Riihimäki > ⋮ > Lataa diagnostiikka*. Avainsanat ja API-avain on poistettu, joten tiedoston voi liittää vikailmoitukseen.

## Poistaminen

1. Avaa *Asetukset > Laitteet ja palvelut > Riihimäki*, valitse ⋮ ja **Poista**.
2. Poista kortit kojelaudoilta.
3. Jos asensit Marketplacesta: *Asetukset > Marketplace > Riihimäki > Poista*. Muuten poista kansio `custom_components/riihimaki`.
4. Käynnistä Home Assistant uudelleen. Tuodut blueprintit jäävät, kunnes poistat ne.

## Tukeminen

Lisää integraatioita ja puhelinsovelluksia: [Kulppa Labs](https://www.kulppalabs.fi/home-assistant/).

Vikailmoitukset ja kehitysideat: [GitHub issues](https://github.com/PilcQ/ha-riihimaki/issues).

Jos integraatiosta on sinulle hyötyä, voit tukea sen kehitystä:

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-pilcq-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black)](https://www.buymeacoffee.com/pilcq)
