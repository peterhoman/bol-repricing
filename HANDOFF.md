# Handoff: bol-repricing (NL/Tiptopshop) chat

Startdocument voor elke nieuwe chat op dit project. Oorspronkelijk
geschreven bij de OneDrive-migratie van 25 juli, sindsdien bijgehouden.

**Laatst bijgewerkt: 26 oktober 2026, 08:30** (wintertijd in de cron; openbare
repo: inkoopprijzen staan in de Channable-feed, omzetting als klusje voor later).

Wijzigingen in omgekeerde volgorde (nieuwste eerst): optimize-limiet 200 +
tellersplitsing (3 sept), margeherstel op echte concurrentprijzen (1-2 sept,
zie het blok hieronder), taakplanner-automatisering (17-22 aug), CSV via de
Contents-API (18 aug), gewonnen-prijs-inverse (30 juli), bevroren-drift
omlaag klemmen (29 juli), bodembewaking + afrondfix (27 juli),
retry-verruiming (26 juli), `no_competitor.json` (25 juli),
bodemprijs-formule (23 juli).

## STAND BIJ DE OVERDRACHT (4 september, middag)

Het systeem draait volledig automatisch. Peter uploadt 's ochtends het
bestand (vóór 08:10 op werkdagen, vóór 09:40 in het weekend), verder niets.
Begin elke sessie met `automation_log.json` via de Contents-API.

Ruwe cijfers: ~150-200 producten per dagexport, 178 bevroren artikelen,
cron 24 runs/dag, audit al weken schoon.

### De levertijdregel is bewezen op de scherpe rand (3 sept)

| dag | optimize | sync 13:30 | bevroren na sync |
|---|---|---|---|
| 1 sept (oude regel, 125 verhoogd) | - | **-79** | 82 |
| 2 sept (nieuwe regel, 40 bekeken) | 2 verhoogd, 17 overgeslagen | 0 verloren | 159 |
| 3 sept (nieuwe regel, 40 bekeken) | 2 verhoogd, 17 overgeslagen | 1 verloren (niet verhoogd) | 178 |

De twee verhoogde artikelen (8716522090673 en 8716522094817) gingen op
2 sept naar EUR134,85 (EUR5-limiet) en op 3 sept naar **EUR135,94, één
cent onder Izziet, die 5 dagen later levert** - en hielden het koopblok bij
de sync van 13:30. Het enige verlies van 3 sept (8716522089691, EUR34,40)
was niet verhoogd; gewone dagverliezer.

De overgeslagen groep, voor het eerst uitgesplitst (3 sept): **17 =
levertijd onleesbaar 2 + even snel 9 + sneller 6.** De blinde vlek is dus
klein; de grote groep is "even snel" (7 tegen 7 kalenderdagen, vrijwel
allemaal Bohemian Living NL). Bij een deel was er sowieso geen ruimte
(EUR60,94 tegen EUR60,95). Sebic - CAN-Interiors zit in de "sneller"-groep
(5 tegen 7) en is op beide markten structureel snel.

**Tegenbewijs van BE, dezelfde dag.** BE verhoogde op 3 sept 43 artikelen
ZONDER levertijdrem: 6 verloren, allemaal uit de groep "tegen een
concurrent". Uitgesplitst: concurrent trager 3 van 3 gehouden, even snel
of sneller 2 van 7. De 33 EUR5-stapjes zonder concurrent: 0 verloren. Dat
is onze regel, op hun markt gemeten. BE gaat dezelfde rem bouwen.

### Optimize-limiet van 40 naar 200 (3 sept, 15:00, Peter akkoord)

Eén getal in `scheduled_run.py`. Reden: `phase_optimize` pakt de EERSTE n
uit `frozen.json`, ongesorteerd, dus met 40 werden elke dag dezelfde 40 van
~160 bekeken (de oudst bevroren) en de rest nooit. **Eerste brede run:
4 sept, 10:00.** Verwacht ~2,5 min in plaats van ~1.

**Wat je op 4 sept ziet en wat normaal is.** Er komen 138 artikelen bij die
nooit bekeken zijn. In de eerste 40 was 30% "geen concurrent" (EUR5-stap,
94% behoud, bij BE 0 van 33 verloren) en ~5% "concurrent trager". Reken
dus op tientallen verhogingen in één run, vooral EUR5-stapjes. Dat is de
bedoeling, geen storing. Bij de sync van 13:30 is een verlies per artikel
te herleiden: de tabel `EAN / nu / wordt / erbij / reden` staat in
`logs/automation-2026-09.log` (lokaal), online alleen de tellers.

## WO 9 DEC: B-LIVING KRIJGT PER 4 JAN 2027 EEN NIEUW FEED-ADRES (nog niets gedaan)

B-Living gaat samen met een ander bedrijf en krijgt een nieuwe website. Bas
belde Peter op 9 dec: de feed blijft inhoudelijk hetzelfde, alleen het adres
verandert. Het nieuwe adres krijgen we eerder, maar het werkt pas vanaf 4 jan
's ochtends. De centrale chat maakt een stappenplan voor alle chats. Deze
chat heeft alleen gekeken en geadviseerd:
- Het adres staat op één plek: hard in `src/phase2_repricing.py`
  (`load_bliving_feed`). `CHANNABLE_FEED_URL` in .env is een ongebruikt
  overblijfsel met hetzelfde oude adres. Er is geen secret en niets op Railway.
- **Gevonden risico:** ontbreekt het veld `<klantprijs>`, dan rekent de code
  met 0 (`findtext('klantprijs', '0')`), dus bodem ~€11,80 voor alles. Er is
  geen controle op hoe redelijk de feed is. Een feed zonder producten
  overschrijft na 6 uur de bewaarde kopie met een lege kopie.
- Advies (wacht op Peter): (a) controle op de feed (ontbrekend = overslaan;
  <80% van het aantal in de kopie of >10% van de prijzen >50% anders ->
  bewaarde kopie; nooit een lege kopie opslaan); (b) eerst het nieuwe adres
  met 1 snelle poging, dan het oude, en het oude een week na 4 jan weghalen;
  (c) adressen in .env plus GitHub-secret, niet in de openbare code.

Aanvulling van Peter in deze chat: B-Living stapt op 4 jan rond 11:00 over,
en het oude adres werkt dan METEEN niet meer. Er komt geen testversie; Peter
krijgt het nieuwe adres zodra het bekend is. Gevolg: de ochtendrun van 08:15
gebruikt nog het oude adres. Vanaf ~11:00 draait alles op de bewaarde kopie
(72 uur bruikbaar), dus het nieuwe adres moet er binnen 3 dagen in. Advies
(b) "oud en nieuw allebei proberen" heeft dan weinig zin. Beter: het nieuwe
adres pas vanaf 4 jan gebruiken. De Channable-import (NL-project 374646)
leest raw.githubusercontent.com/.../repricing_current.xml en hoeft NIET te
veranderen. Peters idee om het Channable-project rond 10:00 uit te zetten:
afgeraden (onbekend wat bol dan doet, geen voorraadupdates, risico dat het
vergeten wordt; de bewaarde kopie dekt het al).

**Antwoorden van Bas (via de centrale chat, 14 dec):**
1. De veldnamen blijven gelijk: product, sku, ean, titel, merk, klantprijs,
   voorraad, category_path.
2. De klantprijs blijft de inkoopprijs zonder btw, met een punt (12.50).
3. EAN's en SKU's blijven gelijk. 4. Merknamen blijven gelijk.
5. De foto-adressen veranderen: het domein wordt www.duifliving.com.
6. De feed wordt even vaak ververst als nu.
Foto-domein nagekeken (alleen gelezen): raakt de code niet. "b-living.eu"
staat alleen in het feed-adres. Foto's, merk en category_path gaan
ongewijzigd van de feed naar repricing_current.xml, en de code filtert of
controleert daar niets op. Zolang er op de bewaarde kopie wordt gedraaid
(vanaf ~11:00 tot het nieuwe adres erin staat), bevat het bestand voor
Channable nog de OUDE foto-adressen. Na de eerste run met de nieuwe feed
komen de nieuwe vanzelf mee.
De controle op een vreemd uitziende feed (advies a) blijft verstandig,
ondanks Bas' toezegging: kost weinig en vangt het "klantprijs = 0"-risico af.

**14 dec: controle op de feed GEBOUWD (Peter: "ja bouw de controle maar").**
In `load_bliving_feed`: een product zonder EAN of bruikbare klantprijs wordt
overgeslagen (nooit meer 0). Daarna toetst `_controleer_feed` de hele feed.
Afgekeurd bij: geen `<product>`, >10% overgeslagen, <1000 artikelen, of
(t.o.v. de bewaarde kopie) <80% van het aantal of van de EAN's, of >10% van
de prijzen meer dan 50% anders. Afgekeurd = logregel `[FEED-CONTROLE] ...`,
de bewaarde kopie wordt gebruikt en de vreemde feed NIET als kopie
opgeslagen. Grenzen zijn klasse-attributen `FEED_*`. Bij een afgekeurde feed
komt er GEEN mislukte run en dus geen mail: let in de dagcontrole op
`[FEED-CONTROLE]`. Die regel staat nu ook in automation_log.json (prefix
toegevoegd in scheduled_run.py). Na 72 uur op de kopie stopt alles.
Test: 13 nagemaakte gevallen plus de echte feed (5284 artikelen, gelijk aan
de oude inleesmanier behalve de lege-EAN-sleutel). De XML-test van 7 dec is
opnieuw 14/14. Scripts in scratchpad feedcheck/. Instructie voor BE:
`instructie-BE-feedcontrole.md`.
**Als B-Living ooit écht zijn prijzen flink verandert** (>10% van de
artikelen >50%), keurt de controle dat af. Dan moet iemand de nieuwe prijzen
nakijken en voor één run `FEED_MAX_DEEL_SPRONGEN` ophogen (of de kopie laten
vervangen), anders stopt alles na 72 uur.
Live nagekeken op 14 dec: commit be139f81. Om 12:05 was B-Living vanaf GitHub
een kwartier onbereikbaar: de bewaarde kopie werd gebruikt en de XML via de
terugval van 7 dec opgebouwd ("4872 teruggezet naar origineel"), run
geslaagd. Dat was de eerste echte proef van de fix van 7 dec. Om 12:35 ging
de echte feed door de controle: "Loaded 5284 klantprijzen (31 van 5315
producten zonder EAN of prijs overgeslagen)", run geslaagd.
B-Living lijkt vanaf GitHub rond het middaguur vaker even onbereikbaar (7 dec
11:35, 14 dec 12:05). Vanaf de pc was hij beide keren gewoon bereikbaar.

**Grens aangescherpt (14 dec 12:38, commit c688532a, tip van BE):**
`FEED_GROTE_SPRONG` van 0.50 naar 0.15. Met 50% kwam een feed MET btw (alles
x1,21) gewoon door de controle. Gemeten over 160 bewaarde kopieën (21 okt t/m
14 dec): geen enkele klantprijs veranderd, dus geen vals alarm. Getest:
x1,21 afgekeurd, overal +5% goedgekeurd, echte feed goedgekeurd. (Waar
hierboven "meer dan 50%" staat, is het nu 15%.)

**Feed-alarm: LIVE sinds 14 dec 20:41 (commit e029e44b, Peter: "ja bouw en test").**
Vraag van Peter via de centrale chat: hoe merkt iemand een afgekeurde feed?
Antwoord was: niet (run groen, 72 uur stil, voorraad staat stil). Nu: bij
afkeuring door de controle, ontbrekend adres, HTTP 404/410 of geen XML zet de
engine `feed_alarm`; github_action_reprice.py uploadt eerst gewoon XML en
state.json en stopt dan met exit 1 en "[FEED-ALARM] ..." -> GitHub-mail "Run
failed", elk halfuur zolang het duurt. Time-out en 5xx geven GEEN alarm
(gebeurt vaak, lost zichzelf op). 404/410/geen XML zijn erbij genomen omdat
dat het 4-jan-geval is (oud adres stopt); aan Peter gemeld, hij mag ze er nog
uit laten halen. Test 16/16 (scratch alarm/test_alarm.py), eerdere tests
opnieuw goed. Run van 20:50 (49377383663) op de nieuwe code: groen, [DONE].
Gevolg op 4 jan: zodra het oude adres stopt komen er mails tot het secret is
aangepast. Dat is de bedoeling.

**Feed-adres naar een geheim: LIVE sinds 14 dec ~18:20 (commit 4b706115).**
Peter maakte het GitHub-secret `BLIVING_FEED_URL` aan (14 dec ~18:15). Run
van 18:35 (49349538833) geslaagd: "Loaded 5284 klantprijzen", het adres staat
0 keer in het log, de env-regel toont `BLIVING_FEED_URL: ***`.
OP 4 JAN: nieuw adres van Bas -> Peter past het secret aan (Settings >
Secrets and variables > Actions > potloodje bij BLIVING_FEED_URL), ik pas
.env op de pc aan, en kijk de eerste run na. Geen codewijziging nodig. Het
nieuwe adres nooit in een openbaar bestand, issue of commit zetten.

**Feed-adres naar een geheim (centrale chat, Peter: "Ja, toch bouwen" = ook
live).** Gebouwd en getest in scratchpad geheim2/, NOG NIET LIVE: wacht tot
Peter het GitHub-secret `BLIVING_FEED_URL` heeft aangemaakt. Op de pc staat
`BLIVING_FEED_URL` al in .env (14 dec, gelijk aan het huidige adres). De
patch: `feed_url = os.getenv("BLIVING_FEED_URL")` (ontbreekt hij, dan de
bewaarde kopie plus een melding); `_verberg()` haalt het adres en het pad uit
foutmeldingen, want Actions-logs van een openbare repo zijn openbaar en
GitHub maskeert alleen het volledige geheim; de workflow krijgt
`BLIVING_FEED_URL: ${{ secrets.BLIVING_FEED_URL }}`. Test 5/5 goed, plus de
controle-test (15/15) en de XML-test (14/14) opnieuw. Volgorde: eerst het
secret (Peter), dan pushen, dan een run nakijken. Op 4 jan: alleen het secret
en .env bijwerken. Het oude adres blijft in de git-geschiedenis staan (niet
te wissen), maar werkt na 4 jan niet meer. `CHANNABLE_FEED_URL` in .env is
een ongebruikt overblijfsel.

## MA 7 DEC: OUDE GITHUB-CRON ERUIT + XML ZONDER TWEEDE FEED-DOWNLOAD

**Cron eruit (Peter: "ja haal oude schema er maar uit").** Proef wekker 3-6
dec: alle 23 tijden elke dag op tijd (meestal <20 s, 1x +5 min omdat er een
late cron-run liep), niets gemist. Twee mislukte runs op 6 dec (21:20 en
21:53) waren late CRON-runs met GitHub "Error 502 Server Error" bij het
opslaan van de XML, dus een hik bij GitHub. Commit a74a7fc8 (gepusht direct
na de geslaagde 12:05-run): het hele `schedule:`-blok weg,
`workflow_dispatch` blijft, plus `concurrency: {group: reprice,
cancel-in-progress: false}`. Runs komen nu ALLEEN van de Railway-wekker en
van de pc (~10:02 na optimize, ~13:38 na sync). Valt de wekker uit, dan is
er geen reserve: de dagcontrole moet de wekkerruns nakijken. Zomertijd 28
maart: voor NL hoeft er niets meer (de wekker volgt de Amsterdamse tijd).
De bordtaak "cloud-tijden naar zomertijd (NL en BE)" vervalt dus. BE deed
hetzelfde op 7 dec 11:45 (commit 501c1f48, eigen ja van Peter).

**XML zonder tweede download (Peter: "ja bouw en test het maar").** Op 7 dec
11:35 was B-Living vanaf GitHub onbereikbaar (connect timeout). De feed viel
na 7 pogingen (~15 min) netjes terug op de bewaarde kopie, maar
`generate_reprice_xml` downloadde de feed NOG een keer, zonder retry en
zonder terugval, en de run mislukte (mail). BE idem. Geen verkeerde
prijzen. Gebouwd (commit 8681915a):
- de feed-inhoud van deze run wordt bewaard (`self.bliving_feed_bytes`) en
  hergebruikt, dus 1 download per run in plaats van 2;
- draait de run op de bewaarde kopie, dan is de vorige
  `repricing_current.xml` (Contents-API, vers) de basis. Elke niet-aangepaste
  EAN krijgt de ORIGINELE klantprijs uit de kopie, anders blijft een oude
  verlaging hangen. Producten zonder EAN (~30) worden overgeslagen, anders
  kregen ze allemaal dezelfde prijs (gevonden met de byte-test);
- `match_competitor_prices` (ochtendrun) en `run_repricing_loop` uploaden
  alleen nog als de XML echt gemaakt is. Daarvoor zou bij een mislukking het
  OUDE bestand uit `output/` online gezet zijn (prijzen terug in de tijd).
Test (scratchpad xmlfix/test_xml.py): 14/14 goed. Met echte gegevens is de
noodversie byte-voor-byte gelijk aan de normale versie (5211 artikelen, 339
aangepast). Echte proef op een storing: pas als B-Living weer eens plat ligt;
dan moet de logregel "[XML] B-Living onbereikbaar: opgebouwd uit vorige
repricing_current.xml" verschijnen en de run slagen. Instructie voor BE:
`instructie-BE-xml-zonder-tweede-download.md`.

**7 dec 20:20: "Run failed at startup" (mail aan Peter).** Run 47900098028,
`startup_failure`, 0 jobs. Oorzaak: storing bij GitHub, "Disruption with
GitHub Actions" van 19:29 tot 20:09 UTC (githubstatus, stspg.io/cnznxb68y8n8).
Niets aan onze kant: dezelfde workflow (zelfde commit) liep om 20:50 en
21:20 gewoon. Verder liepen vandaag alle 23 wekkertijden op tijd. Aan de
centrale chat voorgesteld: een `startup_failure` niet als "klaar" tellen,
zodat de wekker binnen zijn venster van 15 min opnieuw probeert (eerst
Peters ja).

## WO 2 DEC: GITHUB START DE CLOUD-RUNS NU BIJNA EEN DAG TE LAAT (aan Peter gemeld, wacht op ja)

Peter vroeg 2 dec 18:30 of de runs goed gaan. Alle runs geslaagd, en de
uploads van 30 nov, 1 en 2 dec zijn alle drie door de ochtendrun als
"verse lijst" gebruikt. MAAR de vertraging van de geplande runs (zie
"Over de cron: vertraging is normaal") is flink opgelopen:

| periode | eerste geplande run (UTC), rooster begint 07:05 UTC | vertraging |
|---|---|---|
| sept | ~11:00 | ~5 uur |
| eind okt | ~13:00-14:00 | ~6-7 uur |
| 24-29 nov | ~16:00-17:30 | ~9-10 uur |
| 30 nov | 20:05 | ~13 uur |
| 1 dec -> draait 2 dec 04:12-16:15 | | ~21 uur |

Gevolg: 30 nov tussen 03:00 en 21:00 Amsterdamse tijd en 1 dec van 10:30
tot 2 dec 05:12 GEEN geplande cloud-run; alleen de twee door de pc
gestarte runs (rond 10:00 en 13:38). Geen verkeerde prijzen, wel urenlang
geen bijstelling overdag. De regel "kijk naar het dagtotaal" klopt niet
meer: de runs komen wel (24 per roosterdag), maar grotendeels 's nachts.
Gemeten met de Actions-API (created_at = moment dat GitHub de run
aanmaakt; started = created, dus geen wachtrij op een runner).

**Oorzaak (uitgezocht 2 dec):** ligt bij GitHub, niet bij ons. GitHubs
eigen documentatie zegt dat geplande runs bij drukte vertraagd kunnen
worden en dat ze bij genoeg drukte zelfs kunnen wegvallen. Er zijn veel
meldingen van anderen met vertragingen van 4 tot 14 uur sinds aug/okt
2026 (community-discussies #210111, #210888, #211421). Er is geen officiële
storing gemeld. Bewijs dat het niet aan ons ligt: runs die met een
startverzoek (workflow_dispatch) worden gestart, zoals die van de pc
rond 10:00 en 13:38, beginnen binnen seconden. Alleen GitHubs eigen wekker
loopt achter. De minuut verschuiven (we zitten al op :05/:35, niet op het
hele uur) helpt volgens anderen niet. Gangbare oplossing: een externe
wekker die het startverzoek stuurt.
Peter (2 dec): "via mijn pc kan, maar dan moet die altijd aan staan".
Dus liever een externe wekker; keuze voorgelegd.
BE bevestigt (2 dec, 2208 geplande runs 1/9-2/12): precies dezelfde
vertraging (sept ~4 u, eind nov 8-10 u; 30/11 niets geplands tussen 02:55
en 21:07). Een oplossing kan dus voor NL en BE tegelijk.
**Besluit Peter (2 dec):** de centrale chat "AI werkplek bouwplan-nieuw"
(local_3cf28b55-...) bouwt een externe wekker (voorkeur Railway) die op
Amsterdamse tijden een workflow_dispatch stuurt, voor NL en BE. Voorstel
met de 24 NL-tijden daarheen gestuurd; BE-chat ingelicht. Daarna stap 2
voor NL (deze chat, alleen met Peters ja, gaat live): cron uit
reprice.yml + `concurrency: {group: reprice, cancel-in-progress: false}`,
pas nadat de wekker een paar dagen op tijd startte.
Stand 2 dec avond (centrale chat): dienst `github-wekker` in Railway
(project artistic-motivation), nog proefstand. NL: 23 tijden (13:35
geschrapt, omdat de pc rond 13:38 na sync zelf een run start en sync
13:30-13:39 naar GitHub schrijft). Werking: tik elke 5 min; per tijd een
venster van 15 min; "klaar" = er is een workflow_dispatch-run met
created_at >= de geplande tijd, dus nooit dubbel; loopt er een run, dan
wacht hij een tik. Geen issues in de repo; een fout = rode Railway-run,
dus **de dagcontrole van deze chat moet nakijken of de wekkerruns er
zijn** (workflow_dispatch op de 23 tijden, Amsterdamse tijd). Sleutel:
Peters eigen fine-grained token, alleen Actions op beide repos.
**LIVE sinds 2 dec 20:01.** Eerste NL-start 20:20:22 (run 46950648543,
workflow_dispatch, geslaagd), door deze chat nagekeken. Het is een blijvende
Railway-dienst met een eigen lus (tik :00/:05 + 20 s); Railway-cron werkte
daar niet. Logregels in Railway: "[NL hh:mm] gestart: HTTP 204" /
"al gestart om ..." / "er loopt nog een run" / "FOUT". Tijden staan in
ai-commandocentrum/github-wekker/schema.json; wijzigen via de centrale
chat. Sleutel geldig tot 1-12-2027 (vernieuwen staat op het bord).
Bordtaak 7 dec: proef beoordelen (23 tijden op tijd? 409's door late
cron-runs?) en dan stap 2 voorleggen aan Peter.

Eerste voorstel aan Peter: `src/cron_vangnet.py` (ligt klaar, start een run als
het >45 min stil is, alleen 08-22 uur) als taak in de taakplanner, eerst
een dag met `--dryrun`. Werkt alleen als de pc aan staat. Gaat live
(GitHub Actions), dus alleen na Peters ja.

Kleinigheden gezien op 2 dec, niets aan gedaan:
- Upload 2 dec heeft een ander formaat: alleen `productinformatie;EAN`
  (naam + EAN, 146 artikelen) i.p.v. de volledige bol-export. Alle 146
  zijn NL-artikelen (in master_tracked); de ochtendrun las hem goed.
- Sinds 26 nov staat er een los bestand `bol.com_productinformatie.csv`
  (met punt, 143 artikelen) in de repo. Wordt door niets gelezen
  (scripts lezen `bolcom_productinformatie.csv`). Op 2 dec na Peters ja
  ("mag je weg doen") verwijderd; nagekeken: 404 op GitHub, de echte
  `bolcom_productinformatie.csv` staat er nog.
- Bevinding op 2 dec ook aan de BE-chat gestuurd (local_0f54a618-...,
  "Bol.com prijzen verlagen Dreamhouse-nieuw"): alleen nakijken, niets veranderen.

## ZA 19 SEPT: "78 nieuwe winnaars" = het BE-bestand belandde in de NL-opslag

Peter uploadde za 19 sept twee keer: 10:36 (151 artikelen, 10 bevroren EAN's
erin = normaal) en 10:42 (176 artikelen, waarvan **72 bevroren EAN's**; 76
artikelen alleen in de tweede, 51 alleen in de eerste - dus een wezenlijk
andere lijst, niet een correctie). De cloud-run van 12:37 vertrouwde de CSV
en ontdooide alle 72 ("reappeared in today's CSV"). De sync van 13:30 keek
live en vond dat 78 actieve artikelen het koopblok gewoon HADDEN: 68 van de
72 opnieuw bevroren. Schade: 23 artikelen staan ~EUR1 lager (samen
EUR19,89/cyclus; 1-2 stapjes van EUR0,50 tussen 12:37 en 13:38), 45 gelijk
(stonden op de bodem), 4 niet teruggewonnen. Optimize haalt de
vlak-onder-gevallen vanzelf terug (20 sept: 10 stuks).

**Oorzaak bevestigd door Peter (20 sept):** de upload van 10:42 was het
BE-bestand. Peter maakt elke ochtend eerst het NL-bestand, zet het op
GitHub, gooit het weg, en maakt dan het BE-bestand - dat heeft DEZELFDE
naam. Op 19 sept ging dat tweede bestand naar `bol-repricing` i.p.v.
`bol-repricing-be` (BE meldde die avond dat het niets had gekregen). Het
systeem kan het verschil niet zien: zelfde naam, zelfde vorm. Kenmerken
achteraf: andere kolomindeling (257 i.p.v. 226), 100 van de 176 EAN's
gedeeld, 72 van onze bevroren artikelen erin (de lijst waar Dreamhouse het
koopblok NIET heeft). Deze vergissing kan dus terugkomen.

Het systeem herstelde zichzelf binnen een uur, dankzij de live sync. Maar
was de pc uit geweest (vakantie!), dan waren die 72 de hele week ontdooid
gebleven en naar de bodem gezakt. **Voorstel, nog niet gebouwd (Peter
beslist): een rem op de auto-ontdooiing - wil een nieuwe CSV in één run
meer dan ~25 bevroren artikelen ontdooien, dan NIET ontdooien, een
`[LET OP]` loggen, en de live sync laten beslissen.** Normaal zijn het er
0-19 per dag (max gezien: 19 op 16 sept).

**Besluit Peter (20 sept): NIET bouwen.** "Ik moet beter opletten." Niet
opnieuw voorstellen tenzij het nog een keer gebeurt. Bij de ochtendcontrole
wel blijven letten op een upload die ineens tientallen bevroren artikelen
bevat of een afwijkende kolomindeling heeft - dan meteen melden.

## DNS-HIK BIJ TAAKSTART (patroon herkend 19 sept) - nog niet opgelost

Derde keer (1 sept 08:16, 3 sept 13:30, 19 sept 09:45): `getaddrinfo failed`
op `api.github.com` in de EERSTE seconden van een taak, telkens bij een taak
die een paar seconden tot een minuut te laat start (09:45:13, 08:16:04).
**Oorzaak gemeten door BE (19 sept, Windows-logboek):** normaal wekt Windows
de pc ~30 s VOOR een taak en is het netwerk op tijd. Het gaat alleen mis
als de pc enkele seconden voor de taaktijd in slaap valt: dan wordt hij te
laat gewekt (5/9 BE 14:16:25 = 85 s te laat; NL 1/9 08:16:05 en 19/9
09:45:14) en doet het script zijn eerste verzoek voordat het netwerk op is.
De pc "slaapt" bovendien nooit echt: hij valt dag en nacht ~elke 17 min in
slaap en is 1,5 min later weer wakker (673x "Power Button" in 19 dagen,
echte oorzaak niet uitgezocht). Een taak moet dus precies in zo'n slaapje
vallen; daarom is het zeldzaam. BE had het 1x (5/9), NL 2x van de 7 keer dat
een NL-taak de pc wekte. Mijn eerdere verklaring ("NL wekt de pc, BE lift
mee") klopte dus niet: het treft beide, het is toeval van timing. Gevolg tot nu
toe klein: alleen de `[CSV]`-datumcheck faalt (dan weten we niet of de lijst
van vandaag is) of de eerste leespoging (retry vangt het op). Voorstel, nog
niet gebouwd: `scheduled_run.py` wacht bij de start tot `api.github.com`
te resolven is (max ~60 s) voordat het het script start. Peter beslist.

Zaterdag 19 sept: Peter uploadde pas na 10:30 (uitgeslapen); snelstart van
09:45 draaide op de lijst van vrijdag (178 gematcht, 11 bevroren). Laat
uploaden blijft zinvol: de cloud pakt het bij de volgende run, de sync van
13:30 werkt dan op de verse lijst.

## MISLUKTE CLOUD-RUNS (meting 16 sept) en wat ermee gebeurt

Laatste 14 dagen: 365 runs, 8 mislukt (2,2%), waarvan 7 in de laatste 6
dagen. Oorzaken, per logboek nagekeken: 4x B-Living onbereikbaar ('s avonds
15:41-23:02, 3x ondanks 7 pogingen/14 min), 2x GitHub-leesfout bij de
preflight (10 s, één poging), 2x 409 door eigen uploads (opgelost met de
Git-regels). Nooit een verkeerde prijs; alleen mails.

**Peter heeft B-Living (Bas Bruggeman) gemaild, 16 sept:** de ophaler vanaf
GitHub-servers krijgt sinds ~10 sept dagelijks 1-2x geen verbinding, soms
8 min, terwijl de feed vanaf de eigen pc op hetzelfde moment wél werkt -
vraag of hun hosting datacenter-verkeer begrenst of blokkeert. Bas doet
navraag bij de hostingpartij. **Antwoord afwachten voordat er aan onze
kant iets voor B-Living gebouwd wordt.**

Voorstellen (nog niet gebouwd, Peter beslist):
1. B-Living: terugvallen op de laatst bewaarde feed (op GitHub, max 6 uur
   oud) als de server onbereikbaar is; anders stoppen zoals nu. Pas
   zinvol als Bas het niet aan zijn kant oplost.
2. Preflight: 3 pogingen met een paar seconden ertussen i.p.v. 1; de
   veiligheidsstop zelf blijft.
Niet doen: mails uitzetten of een stop als geslaagd laten doorgaan.

## WINKEL DICHT 23-24 SEPT (Peter, 23 sept 08:30: "winkel staat 2 dagen uit")

Live gecontroleerd 08:35: ons aanbod staat NIET meer in het prijsoverzicht
van bol.com (3 van 3 bevroren artikelen: koopblok bij Sebic/Bohemian). Dat
betekent voor het systeem:
- `sync_buybox.py` zou bij ALLE ~190 bevroren artikelen "koopblok kwijt"
  zien en ze in één keer ontdooien -> reset -> bodem. Alle vastgehouden
  prijzen weg.
- `optimize` zou verhogen zonder dat er een koopblok is; na heropening
  registreert het geheugen dat als "verlies na verhoging" (verkeerde
  plafonds).
- **Een bol.com-export gemaakt terwijl de winkel uit staat, bevat ALLE
  artikelen (ook de bevroren). De cloud kijkt niet live en zou ze bij de
  dagwissel allemaal ontdooien. Dus: GEEN upload zolang de winkel uit
  staat.** De upload van 23 sept 07:55 was nog goed (0 bevroren erin).

**Gebouwd 23 sept 08:40 (lokaal actief vanaf de taak van 10:00):** in
`scheduled_run.py` een venster `WINKEL_DICHT_VAN/TOT` (23-24 sept) waarin
`probe_start` en `sync` worden overgeslagen met een `[WINKEL DICHT]`-regel
in het log (lokaal en online). De snelstart draait door (verlaagt alleen,
bevriest niets). Getest: 23-09 overgeslagen, 25-09 draait weer. **Peter (23 sept, 10:30, correctie): de winkel gaat waarschijnlijk al in het
weekend van 26-27 sept op afstand weer aan** (bestelling dan -> uiterste
leverdatum ~6-8 okt, haalbaar na terugkomst). Venster daarom 23-25 sept
(`WINKEL_DICHT_TOT = 25 sept`), `VAKANTIE_TOT` terug op 2 okt; pc is vanaf
de 25e toch uit. Eerder plan (tot 3 okt) is hiermee vervallen: (de
B-Living-levering van 24 sept gaat nog naar klanten; met 4-8 dagen
levertijd zou een bestelling nu een leverbelofte van 3 okt krijgen die niet
haalbaar is - strike-risico). Venster daarom `WINKEL_DICHT_TOT = 3 okt`
(en `VAKANTIE_TOT` gelijkgetrokken). **Plan:** geen enkele upload zolang
de winkel uit staat; za 3 okt vroeg winkel aan + leverdatum controleren,
GEEN upload (bol.com heeft uren nodig om koopblokken opnieuw toe te
wijzen; een export van dat moment zou bevroren artikelen onnodig
ontdooien); zo 4 okt 's ochtends de eerste verse upload; eerste sync zo 4
okt 13:30 op die lijst. Strike geldt voor de UITERSTE leverdatum, die
verschuift mee met het moment van aanzetten. Nog naar
GitHub te pushen (na 13:40, buiten het taakvenster).

**Vr 25 sept 08:00: Peter heeft bol.com weer AANGEZET** (uiterste
leverdatum voor bestellingen van nu: wo 7 okt; B-Living komt ma 5 okt,
inpakken en versturen diezelfde dag). Het [WINKEL DICHT]-venster liep t/m
25 sept en heeft op 23 en 24 sept sync en optimize netjes overgeslagen (4x
in het log). Vandaag: geen upload (winkel net aan, export nog niet
betrouwbaar; en vakantie-afspraak), pc gaat uit. Eerste upload za 3 okt.

Aansluitend: 25 sept t/m 2 okt vakantiepauze (optimize), pc uit.

## WO 21 OKT, 16:45: BEWAARDE B-LIVING-FEED ALS TERUGVAL (Peter: "ja bouw maar, ook aan BE")

Aanleiding: landelijke PHP-storing, B-Living offline, elke run mislukt,
hele systeem stil. Gebouwd in `phase2_repricing.py` bij `load_bliving_feed`:
- geslaagde run -> `bliving_cache.json` op GitHub (hooguit elke 6 uur:
  `CACHE_MIN_UREN`), inhoud `bewaard`/`aantal`/`klantprijzen`/`titels`;
- mislukt ophalen (na de retries) -> kopie lezen via de Contents-API en
  gebruiken als die jonger is dan 72 uur (`CACHE_MAX_UREN`), met logregel
  `[FEED] B-Living onbereikbaar (...) - bewaarde feed van <tijd> gebruikt`;
  anders stoppen zoals voorheen.
Waarom veilig: zolang B-Living's site plat ligt kan hun inkoopprijs niet
wijzigen. Offline getest op zes gevallen (alle goed). Geldt ook voor de
lokale taken (zelfde lader). **Er is nog GEEN kopie**: die ontstaat bij de
eerste geslaagde run na de storing; de terugval helpt dus pas bij een
volgende storing. Niet handmatig vullen (de echte kostbasis staat nergens
anders). Instructie voor BE: `instructie-BE-bewaarde-feed.md`.

**Afloop 21 okt:** B-Living weer online rond 17:00 (storing ~14:45-17:00,
8 mislukte cloud-runs). Run 17:04 slaagde en schreef meteen de eerste
kopie: `bliving_cache.json`, bewaard 2026-10-21T15:04:47, 5397
klantprijzen, 482 kB. Vanaf nu is een B-Living-storing tot 72 uur
overbrugd.

## WO 21 OKT: B-Living gaf een 503 - retry nu ook op 5xx/429 (Peter: "ja bouw maar")

14:49 NL en BE tegelijk "Run failed": B-Living antwoordde HTTP 503 (server
overbelast/onderhoud). `_get_with_retries` probeerde alleen opnieuw bij een
verbindingsfout; een 503 kwam als gewone response terug en de run stopte
direct. **Gebouwd 21 okt 15:05:** 5xx en 429 worden nu ook opnieuw
geprobeerd met dezelfde verdubbelende wachttijden; andere statuscodes
(404 enz.) direct terug; na 7x 5xx krijgt de aanroeper de laatste response
en stopt de run zoals voorheen. Offline getest op vier reeksen (503,503,200
-> 200; 7x503 -> 503; 404 direct; verbinding,503,200 -> 200). Instructie
voor BE: `instructie-BE-retry-op-503.md`.

**Vervolg 21 okt 16:00: dit is een ECHTE B-Living-storing.** De feed gaf
ook vanaf deze pc HTTP 503 (1 kB foutpagina). Eerste cloud-run met de
nieuwe retry (15:41): 7 pogingen, 10,5 min, allemaal 503 - werkt zoals
bedoeld, en toch mislukt. Zolang B-Living plat ligt mislukt ELKE cloud-run
(tot 24 mails/dag); de prijzen op GitHub blijven op de laatste goede versie
(13:38), bevroren blijft staan, niets zakt. Geen schade, wel stilstand.
Als dit langer dan een dag duurt: de terugval op de laatst bewaarde feed
(voorstel 1 van 16 sept) wordt dan wél relevant - Peter beslist.
**Oorzaak (Peter, 16:30):** landelijk - "Grote Nederlandse websites offline
uit angst voor hacks vanwege weerloos PHP" (NU.nl, 21 okt). B-Living toont
"Website temporarily unavailable - urgent maintenance". Kan uren tot dagen
duren. Zolang het duurt: cloud-runs mislukken (mails), en ook de lokale
taken (snelstart/optimize/sync laden de feed) eindigen met "No klantprijzen
loaded" - alles staat veilig stil. Opmerking: zolang B-Living's site plat
ligt kan hun inkoopprijs ook niet wijzigen, dus een bewaarde feed is in
deze situatie net zo goed als een verse. Status 14-21 okt verder: alle
taken elke dag ok, cloud 26/dag, geen B-Living-uitval meer sinds de
vakantie, bevroren 190-198, 19 okt (Ubuntu 26-wissel) zonder gevolgen.

## MA 5 OKT 21:30-22:00: twee runs geannuleerd door een GITHUB-storing (niet B-Living)

NL 21:30 en 21:42, BE 22:00, alle drie tegelijk. Oorzaak uit de annotaties
van de job: **"The job was not acquired by Runner of type hosted even after
multiple attempts"** - GitHub kon 15 minuten lang geen server toewijzen en
annuleerde de job zelf (duur exact 15:02, nul stappen uitgevoerd). Ons
script is niet eens gestart; er is niets gelezen of geschreven. Geen actie
mogelijk of nodig. De workflow heeft zelf GEEN timeout-minutes.
Les: bij een mislukte run zonder logregels (lege log-zip) de job-annotaties
lezen: `/actions/runs/<id>/jobs` en `/check-runs/<job-id>/annotations`.

**Let op 19 oktober 2026:** dezelfde annotaties melden dat `ubuntu-latest`
vanaf die dag naar Ubuntu 26 migreert. De workflow gebruikt Python 3.11 via
setup-python en alleen `requests` + `python-dotenv`, dus naar verwachting
geen gevolgen - maar rond die datum de eerste runs nakijken.

## MA 5 OKT: ochtend-snelstart crashte op een aanbod zonder prijs - gerepareerd

08:15 `morning` exit=1 na 183 s: `TypeError: float() argument must be a
string or a real number, not 'NoneType'` in `match_competitor_prices`
(`competitor_price = float(result.get("price"))`). Eén artikel had op
bol.com een aanbod zonder prijs in de JSON-LD; `check_buybox` gaf dan
`found=True, price=None` en alle vier de aanroepers (2x snelstart, 2x sync)
doen `float(price)`. De crash viel vóór de XML, dus er is niets verkeerds
gepubliceerd; alleen de snelle ochtendmatch ontbrak.

**Fix (09:42, centraal in `check_buybox`):** is de prijs niet naar een
getal om te zetten, dan `{"found": False, "error": "no price in JSON-LD"}`.
Snelstart en sync behandelen dat als een gewone mislukte check en slaan
alleen dat artikel over. Getest op '19.95' (ongewijzigd), None en 'n.v.t.'
(beide mislukte check). Snelstart daarna opnieuw gedraaid via de wrapper:
09:42-09:47, 203 gematcht, 2 al winnend, 9 mislukt - klaar vóór de taak van
10:00. De sync van 13:30 had op hetzelfde artikel ook gecrasht; dat is nu
afgedekt. **`src/phase2_repricing.py` nog naar GitHub pushen (na 13:40).**

Verder 4 okt: optimize 19 verhoogd (+EUR77,96; 16 bevestigde "geen
concurrent"), 0 daarvan 's nachts verloren; sync 2 nieuw, 1 verloren,
bevroren 183.

## TERUG VAN VAKANTIE (za 3 okt, 02:20) - inhaalslag verliep schoon

Vakantieweek cloud: 24 runs/dag, 1 mislukking (27 sept). Prijzen
vastgehouden. Peter uploadde 3 okt 02:19 (NL-lijst, 170 artikelen, 25
bevroren erin). Pc aan om 02:20: de taakplanner haalde ALLE gemiste taken
van die dag tegelijk in (probe_check, probe_start, morning, sync, start
02:21:35) - vier scrape-scripts naast elkaar, tegen de regel, maar zonder
fouten of 409's. Uitkomst: optimize 2 verhoogd (51 "geen conc. wacht" =
geheugen leeg na een week, eenmalig); morning 183 gematcht, 14 al winnend;
**sync 14 nieuw, 31 ontdooid, bevroren 178**. De 31 zijn de verliezen van
de week; veel ervan uit de "geen concurrent"-groep die op vol stond (Cactula
e.d. terug op de pagina). Dagroute pakt ze terug. Verliezen zijn NIET aan
verhogingen toegerekend (laatst_verhoogd > 3 dagen). Alles weer normaal
vanaf zo 4 okt 09:45.

## VAKANTIE 25 SEPT T/M 2 OKT (Peter, 16 sept) - wat er dan gebeurt

Peter is weg van vr 25 sept t/m vr 2 okt. Op de 25e gaat er niets meer de
deur uit; er staat een langere levertijd; **de pc thuis gaat uit**; vanaf
het vakantieadres zet Peter af en toe een nieuw bestand op GitHub (website,
zelfde naam).

**Gebouwd (16 sept, akkoord Peter): vakantiepauze in `phase_optimize`.**
`VAKANTIE_VAN`/`VAKANTIE_TOT` bovenaan `probe_recovery.py`; als de datum in
het venster valt, print de run `[VAKANTIE] ...` en stopt vóór het laden van
engine, geheugen of frozen.json - dus geen verhogingen én geen verliezen
geregistreerd (die zouden aan de prijs worden toegeschreven terwijl de
levertijd de oorzaak is). Verlagen, bevriezen, sync lopen door. Op 3 okt
gaat het vanzelf weer aan. Stub-getest op 24-09 (normaal), 25-09, 28-09,
02-10 (pauze), 03-10 (normaal). `[VAKANTIE]` staat in de prefix-lijst van
`scheduled_run.py`. Instructie voor BE: `instructie-BE-vakantiepauze.md`.

**Planning (Peter, 16 sept):** do 24 sept de LAATSTE upload, die dag draait
alles normaal; vanaf vr 25 sept staat de pauze vanzelf aan; **tijdens de
vakantie geen uploads**, bewust: zonder nieuwe export worden er geen
bevroren artikelen auto-ontdooid, dus de bevroren prijzen blijven de hele
week staan. De artikelen op de lijst van de 24e blijven wel hun normale
dagcyclus doen (reset naar vol, EUR0,50-stappen omlaag) - dat is het
gewone gedrag. Bij terugkomst (za 3 okt of later): pc aan, eerste upload,
eerste sync ruimt de verloren koopblokken van die week in één keer op.

**Wat "pc uit" betekent:** snelstart, optimize en sync draaien niet; alleen
de cloud-cron (reset, EUR0,50-stappen, bevroren vasthouden, klemmen). Zonder
sync worden bevroren verliezers NIET ontdooid - ze blijven een week op hun
prijs staan, geen schade. Bij terugkomst: pc aan; gemiste taken halen
zichzelf mogelijk in (-StartWhenAvailable); een inhaal-optimize 's avonds is
onschuldig (Channable importeert 's nachts niet). **De eerste sync na
terugkomst kan tientallen ontdooiingen geven: dat is opruimen, geen verlies
van die dag.** De chat hoeft in de vakantie niets te doen; `automation_log`
laat dan een gat zien vanaf de dag dat de pc uitging - dat is verwacht.

## VERKOPERBEWUST OPTIMIZE (8 sept, 15:30, Peter: "als het een verbetering is mag je bouwen, maar controleer dagelijks")

`phase_optimize` in `src/probe_recovery.py` is herschreven (backup van de
oude versie in de scratchpad van de chat van 8 sept; de oude logica staat
in de git-historie op GitHub). Drie wijzigingen, alle drie uit de metingen
van 1-8 sept:

1. **Verkoperlijsten** (bovenaan de functie, makkelijk aan te passen):
   - `VERKOPERS_VLAK_ONDER = ("bohemian living", "cactula", "izziet")` ->
     tot `UNDERCUT` eronder, ongeacht levertijd (max `MAX_STAP` per ronde).
   - `VERKOPERS_NOOIT = ("cammeraat", "bouwkern", "sebic")` -> nooit verhogen.
   - Alle andere verkopers: de levertijdregel van 2 sept blijft (alleen
     tegen een aantoonbaar tragere concurrent).
   Match op het BEGIN van de naam, kleine letters.
2. **Cooldown na verlies-na-verhoging** via `optimize_history.json` op
   GitHub (via de Contents-API gelezen, altijd geschreven). Bij de start
   van elke run kijkt `registreer_verliezen` welke artikelen die hooguit 3
   dagen geleden verhoogd zijn niet meer bevroren staan (of lager
   teruggewonnen zijn): die krijgen `verloren`/`verloren_op`. Gevolg:
   `COOLDOWN_NA_VERLIES` (7) dagen niets, daarna nooit hoger dan
   `verloren_op - PLAFOND_MARGE` (EUR1). Wint het artikel later op of boven
   die prijs, dan wordt het record gewist. Logregel: `[VERLIES] ean: ...`.
3. **"Geen concurrent" pas na bevestiging**: alleen stappen als een eerdere
   run (max `GEEN_CONC_BEVESTIGING_DAGEN` = 3 dagen terug) ook geen
   concurrent zag; nooit boven de laatst geziene concurrent
   (`CONC_GEHEUGEN_DAGEN` = 7); en helemaal niet als die laatst geziene een
   NOOIT-verkoper was.

Stub-test op 11 gevallen (8 sept): allemaal in de juiste tak, plafonds
correct (106,00 na verlies op 107; 106,48 onder laatst geziene 106,50),
verliesdetectie werkt. Het geheugen is op 8 sept voorgevuld met 12
artikelen (de flipper met plafond 121,90; de twee momentopname-verliezers;
de 8 "geen concurrent" van vandaag zodat ze morgen meteen bevestigd zijn).

**Nieuwe tellerregel** (online in `automation_log.json`):
`verhoogd: N (vlak-onder-verkoper a, trager b, geen concurrent c) | met rust: M | overgeslagen: O = nooit-verkoper + even snel + sneller + onleesbaar + cooldown + geen conc. wacht + geen conc. geblokkeerd | mislukt: X`
Optelsom: verhoogd + met rust + overgeslagen + mislukt = bekeken. De oude
overlap van `geen concurrent` is hiermee weg.

**Meldafspraak (Peter, 15 sept):** de dagelijkse controle hieronder blijft,
maar Peter krijgt alleen nog een bericht ALS IETS OPVALT: een taak die
mislukt of ontbreekt, een verlies uit een verhoging van dezelfde dag, een
vlak-onder-verkoper die 2+ artikelen op één dag pakt, een "geen
concurrent"-verhoging die 's nachts wegvalt, ongewone aantallen (0 geladen,
veel ontdooid), of een "Run failed" die geen B-Living-storing of 409 is.
Geen nieuws = geen bericht. Op vrijdag een kort weekoverzicht.

**Dagelijkse controle (afspraak met Peter, 8 sept) - elke dag na 13:30:**
1. `automation_log.json`: alle vier de taken `ok`; tellerregel optellen.
2. Ochtend-CSV naast de verhoogde EAN's van gisteren (nachtelijke verliezen).
3. Sync: verliezers herleiden - verhoogd? via welke tak? `[VERLIES]`-regels
   van 10:00 kloppen daarmee?
4. Wat te verwachten: vlak-onder-verkopers houden; nooit-verkopers worden
   niet meer verhoogd; de flipper 8716522090192 blijft 7 dagen met rust en
   komt daarna max op 121,90. Verliest een vlak-onder-verkoper toch 2+
   artikelen op één dag -> die verkoper uit `VERKOPERS_VLAK_ONDER` halen.
5. Eerste dag (9 sept): "geen conc. wacht" is hoog (alles zonder seed
   wacht één dag) - normaal.

### TEST "even snel" (4-10 sept, AFGESLOTEN): G1b (5 artikelen +EUR2) en G2 (15 artikelen +EUR1)

Peter's vraag van 4 sept: is het systeem de moeite waard zoals het staat?
Antwoord: ja, maar bij NL is de opbrengst klein, omdat 76 van 176 bevroren
artikelen een concurrent hebben die even snel levert en de regel die groep
overslaat (20% behoud op 1 sept bij "tot 2 cent onder"). De enige knop met
echt geld is die groep. Peter: "tien artikelen, EUR1 tot EUR2 omhoog" ->
"bij EUR2 komt de concurrent in het koopblok, dus maximaal een euro" ->
"probeer eerst 5" -> "werkt het niet, dan gauw terug; dat beslis je zelf,
hoef je niet te vragen".

Script: `src/test_evensnel.py` (`kandidaten` / `start` / `status` /
`revert`), backup in `output/test_evensnel.json` en als
`test_evensnel.json` op GitHub. Selectie: even snel (7/7), goedkoopste
concurrent >= EUR2 boven ons, max 2 per verkoper, gesorteerd op ruimte.
Van 166 bevroren voldeden er 46.

| EAN | was | test | concurrent | ruimte na test |
|---|---|---|---|---|
| 8716522088045 | 91,86 | 92,86 | toonies-woondeco 107,60 | 14,74 |
| 8717266392474 | 81,73 | 82,74 | toonies-woondeco 95,65 | 12,91 |
| 8716522103472 | 420,90 | 421,90 | Bohemian Living NL 432,95 | 11,05 |
| 8716522070163 | 277,93 | 278,94 | Bohemian Living NL 289,95 | 11,01 |
| 8716522110395 | 54,92 | 55,93 | Woonuden-DierenlampenOnline 65,95 | 10,02 |

Wat we meten: NIET "vlak onder de concurrent" maar "+EUR1 terwijl we er nog
EUR10-15 onder zitten". Verliezen we dan tóch, dan is de prijsstijging zelf
(of de derde factor van 4 sept) de oorzaak, niet de nabijheid van de
concurrent - en dan is de hele groep dicht. Houden ze, dan is een tweede
euro de volgende stap.

Channable importeert 's avonds niet: de nieuwe prijzen gaan bij de eerste
import van zaterdagochtend live; de sync van 13:30 meet ze na ~6 uur. De
optimize van 10:00 raakt ze niet (even snel -> overgeslagen), de
snelstart van 09:45 ook niet (bevroren).

**Stand van de test:**

| meting | koopblok bij ons | prijs live? |
|---|---|---|
| za 5 sept 13:38 (`status`, na de sync van 13:30) | **5 van 5** | ja, alle 5 op de testprijs, wij goedkoopste |
| zo 6 sept 13:40 (`status`, na de sync van 13:30) | **5 van 5** | ja |

Beslissing 5 sept: laten staan, zondag opnieuw meten. 6 sept: twee dagen
gehouden -> voorstel aan Peter voor de volgende stap (zie chat/onder).

**Uitbreiding 6 sept 17:15 (Peter: "1 en 2 doen en kijken wat eruit komt").**
Het script werkt nu met GROEPEN, elk met een eigen terugzetpunt
(`output/test_evensnel.json`, ook op GitHub als `test_evensnel.json`):

| groep | wat | terugzetpunt | opbrengst als alles houdt |
|---|---|---|---|
| G1 | de 5 van 4 sept, +EUR1 | originele prijs | (opgevolgd door G1b) |
| **G1b** | dezelfde 5 nog +EUR1 = **+EUR2 totaal**, nog EUR9-14 onder de concurrent | de +EUR1-prijs van G1 | EUR5,00 |
| **G2** | **15 nieuwe** artikelen +EUR1 (toonies 3, Bohemian 3, Cactula 3, Woonuden 2, Cammeraat 3, LaSpada 1) | originele prijs | EUR15,00 |

G1b test Peters verwachting "bij EUR2 verlies je" terwijl we er nog ruim
onder zitten. G2 herhaalt de bewezen stap op meer artikelen. Twee groepen,
dus een verlies is altijd herleidbaar. Let op in G2: 3700837161345 (verloor
op 4 sept op zijn volle prijs 17,77 aan Cammeraat 19,99, teruggewonnen op de
bodem 15,73) staat nu op 16,74.

Commando's: `status` (alle groepen), `status G2`, `revert G1b` (terug naar
+EUR1), `revert G2`. Beslisregel per groep ongewijzigd: 2 of meer verloren
-> die groep terug, zonder te vragen. Eerste meting: sync ma 7 sept 13:30.

Valkuil bij het narekenen (6 sept zelf in getrapt): drie G2-artikelen hebben
een klantprijs onder 4 (1,64). De platte formule `kp*2,4+8` geeft dan een
verkeerde prijs; gebruik `calculate_normal_price` (met de knik). Mijn
controlescript meldde daardoor ten onrechte "12 van 15".

Terzijde: om 17:13 was "levertijd onleesbaar" 17 van 182 (10:00: 5). Zelfde
avondeffect als op 4 sept.

**Beslisregel (door de chat zelf, zonder te vragen):**
- 0 of 1 van 5 verloren bij de sync van 5 sept -> laten staan, zondag nog
  een keer meten (`status`); houdt het twee dagen, dan overleggen over een
  tweede euro of meer artikelen.
- 2 of meer verloren -> `python src/test_evensnel.py revert` voor de
  overblijvers, test afgerond, groep "even snel" blijft dicht.
- Wie verliest gaat sowieso vanzelf via de dagroute terug; `revert` is
  alleen voor de artikelen die nog staan.
- Bij een verlies ALTIJD `status` draaien: wie heeft het koopblok en op
  welke prijs (les van 4 sept).

Terzijde, om 19:20 gemeten: "levertijd onleesbaar" was 11 van 166, om
10:00 was het 3 van 176. De levertijdtekst op bol.com verandert dus in de
loop van de dag (besteldeadline verstreken -> andere formulering). Meet
levertijd-afhankelijke dingen op hetzelfde tijdstip als de dagtaak.

### 9 sept (woensdag): eerste run van het verkoperbewuste optimize

| taak | uitkomst 9 sept |
|---|---|
| **08:48** morning (LAAT, hoort 08:15) | 279 s, ok - de pc heeft de taak 33 min te laat gestart (slaapstand?). Eenmalig gezien; bij herhaling `taken_aanmaken.ps1` / wektimer nakijken |
| 10:00 optimize | 181 bekeken, **4 verhoogd** (+EUR5,86, Bohemian tot 2 cent onder), 38 met rust, 128 overgeslagen (nooit-verkoper 38, even snel 41, sneller 7, onleesbaar 2, cooldown 2, geen conc. wacht 38), 11 mislukt |
| 13:30 sync | 8 nieuwe winnaars, **6 verloren**, bevroren 165 |

`[VERLIES]` registreerde bij de start correct de twee voorgevulde gevallen
(3700837158345 op 19,66; 8717774820230 op 224,06). "Geen conc. wacht 38"
was de verwachte eerste-dag-wachtrij. **"Nooit-verkoper 38"** is groter
dan gedacht: bij 38 bevroren artikelen is Cammeraat, Bouwkern of Sebic de
goedkoopste ander - die blijven nu allemaal met rust.

De 6 verliezers van 9 sept: 8716522062021 (G2, door optimize op 8/9 naar
331,94 = EUR1 onder Bohemian - **eerste Bohemian-verlies**, 1 van ~20),
8716522090192 (**de flipper, voor de derde keer**, nu op 119,38 - dus ook
onder zijn vermeende plafond; cooldown loopt), 8716522100945 (G2, toonies),
en 3 toonies-woondeco-artikelen uit de even-snel-groep (niet verhoogd).

**Nachtelijke verliezen 9 sept (CSV van 9 sept 06:45):** 8 van de 21 van
8 sept - ALLE 8 uit de "geen concurrent"-tak (de 8 die ik als bevestigd had
voorgevuld), 0 van de 13 Bohemian/Izziet. Live gecheckt: alle 8 bij **De
Kadootjeswinkel** op 14,95-32,50, levertijd onleesbaar, en ONDER onze
bodem. Die verkoper was om 10:00 niet op de pagina en 's nachts wel. Het
verlies zou ook op de oude prijs gebeurd zijn (hij zit onder onze bodem);
de verhoging heeft 1-5 dagen extra marge gepakt. Het geheugen kent
Kadootjeswinkel nu als laatst geziene concurrent bij alle 8, dus bij een
volgend "geen concurrent" is het plafond 14,93 -> geen verhoging meer.

### 16 sept (woensdag): 19 's nachts ontdooid door de cloud - niet door verhogingen

Optimize: 2 verhoogd (geen concurrent), 0 verloren bij de sync, bevroren
180. Maar de cloud-run van 08:02 (dagwissel) ontdooide **19** bevroren
artikelen die in Peters export stonden: de Kadootjeswinkel-serie
(084399/087529/089240/089721/089745), de Cammeraat-groep (8718483xxx,
089677/089684/089691), toonies (094497) en een paar losse. Geen van de 19
was recent verhoogd; het zijn de verkopers die met hun voorraad in en uit
het koopblok flippen. Dagroute pakt ze terug zodra die verkoper weg is.

**Les voor de ochtendcontrole:** niet alleen de verhogingen van gisteren
naast de CSV leggen, maar ALLE bevroren artikelen tellen die in de CSV
staan. Boven de ~10 op één nacht: even kijken welke verkopers, en of er
verhoogde bij zitten. (Vandaag: 19, 0 verhoogd, bekende flippers.)

### 15 sept (dinsdag): dag 7 - stabiel

Ochtend-CSV: 0 van de 10 van maandag 's nachts verloren.

| taak | uitkomst 15 sept |
|---|---|
| 08:15 morning | 180 gematcht, 6 al winnend |
| 10:00 optimize | 195 bekeken, **4 verhoogd (+EUR15,43)**, allemaal geen concurrent (bevestigd), 2 op vol afgekapt; 82 met rust; 103 overgeslagen (nooit 37, even snel 37, sneller 10, onleesbaar 3, cooldown 4, wacht 12); 6 mislukt. Optelsom 195 klopt |
| 13:30 sync | 1 nieuwe winnaar, **2 verloren** (8716522089653, 8716522090277 - allebei nieuwe winnaars van 12 sept, niet verhoogd), bevroren 196 |

Het systeem zit in zijn stabiele stand: de inhaalslag van 4-13 sept is
binnen (ruim EUR450/cyclus), de grote groepen staan op 2 cent onder of op
vol, en per dag komt er nog een paar tientjes uit. Weekoverzicht sinds de
verkoperregel (9-15 sept): 6 dagen, 89 verhogingen, EUR 337 per cyclus,
verliezen na verhoging: 4 (alle vier verklaard: 3x concurrent onder onze
bodem, 1x derde factor), nooit-verkopers 34-38 per dag met rust.

### 14 sept (maandag): eerste maandag met de verkoperregel - geen sprong

Ochtend-CSV: 0 van de 24 van zondag 's nachts verloren.

| taak | uitkomst 14 sept |
|---|---|
| 08:15 morning | 188 gematcht, 4 al winnend |
| 10:00 optimize | 189 bekeken, **10 verhoogd (+EUR33,23), allemaal "geen concurrent (bevestigd)"**, waarvan 5 al afgekapt op de volle prijs; 76 met rust; 97 overgeslagen (nooit 37, even snel 41, sneller 12, onleesbaar 3, cooldown 4); 6 mislukt. Optelsom 189 klopt |
| 13:30 sync | 3 nieuwe winnaars, **1 verloren** (8717266011696, toonies, niet verhoogd), bevroren 192 |

Vorige week maandag gaf de levertijdtekst een sprong van 24 verhogingen;
nu is maandag een gewone dag, omdat de regel naar de verkoper kijkt en de
Bohemian/Cactula-artikelen al op 2 cent onder of op vol staan. De
Cactula-groep zonder concurrent bereikt nu de volle prijs (322,74; 296,84;
346,64) en staat daarna stil - precies het eindpunt van die tak.

### 13 sept (zondag), avond: twee "Run failed", allebei de bedoelde noodstop

Dagtotaal zondag: 26 cloud-runs, 24 ok, 2 mislukt. Allebei nagekeken:
- **21:12**: B-Living onbereikbaar, alle 7 pogingen (14 min 11 s) - de nieuwe
  retry heeft dus gewerkt zoals bedoeld en daarna terecht opgegeven: een
  storing van ruim een kwartier is geen "hikje" meer. Run 21:40 slaagde.
- **125b1dd, eerder die dag**: PREFLIGHT-stop (`master_tracked.json` niet
  leesbaar via de raw-URL, verbinding gereset) - de bewuste noodstop zonder
  upload; volgende run slaagde.
Geen actie. Twee mails per week bij dit soort storingen is het normale
niveau; pas als B-Living structureel langer dan een kwartier wegvalt, is een
langere retry te overwegen (max ~20 min, zie GIT-REGELS/retry-blok).

### 13 sept (zondag): dag 5 - geheugen zichtbaar aan het werk

Ochtend-CSV: 0 van de 14 van zaterdag 's nachts verloren. Cloud-dagtotaal
zaterdag: 26 runs (25 ok + de 409).

| taak | uitkomst 13 sept |
|---|---|
| 09:45 snelstart | 183 gematcht, 1 al winnend |
| 10:00 optimize | 193 bekeken, **24 verhoogd (+EUR84,03), allemaal "geen concurrent (bevestigd)"**; 64 met rust; 98 overgeslagen (nooit 38, even snel 42, sneller 9, onleesbaar 5, cooldown 4); 7 mislukt. Optelsom 193 klopt |
| 13:30 sync | 4 nieuwe winnaars, **1 verloren** (8014772136500, EUR91,59, niet verhoogd), bevroren 187 |

`[VERLIES]` registreerde de drie van zaterdagnacht (Kadootjeswinkel-,
Sjoek- en Dobeno-geval) met cooldown en plafond. En het plafond "laatst
geziene concurrent" was vandaag vier keer zichtbaar: allelijsten 29,95 ->
doel 29,93; Sky Home 24,95 / 22,95 -> 24,93 / 22,93 / 20,60. Precies de
bedoeling: op zondag verdwijnen concurrenten van de pagina, maar we
stappen niet boven hun prijs van vrijdag.

### 12 sept (zaterdag), middag: dag 4 schoon + de twee "Run failed" van deze week verklaard

| taak | uitkomst 12 sept |
|---|---|
| 09:45 snelstart | 180 gematcht, 27 al winnend |
| 10:00 optimize | 194 bekeken, **14 verhoogd (+EUR54,56)**: 13 geen concurrent (bevestigd), 1 vlak-onder; 67 met rust; 109 overgeslagen (nooit 38, even snel 41, sneller 8, onleesbaar 4, cooldown 3, wacht 15); 4 mislukt. Optelsom 194 klopt |
| 13:30 sync | 7 nieuwe winnaars, **3 verloren**, bevroren **194** |

Verliezers: 8716522062021 (Bohemian, 2e keer op ~332 - maar dit keer via de
SNELSTART van 09:45 die hem net onder Bohemian matchte en bevroor, niet via
optimize; de cooldown in het optimize-geheugen geldt niet voor die route),
8716522110005 en 8716522110012 (allebei Izziet-artikelen op 2 cent onder,
sinds 5-6 sept; na een week alsnog verloren). Niet verhoogd vandaag.

**"Run failed"-mails (vraag van Peter/BE, 12 sept).** NL had er deze week
2 op 182 cloud-runs, geen enkele tussen 13:00 en 15:00; BE had er vandaag
3 in dat venster. De logs van onze twee:
- **vr 11 sept 23:02**: B-Living-server (`www.b-living.eu`) onbereikbaar,
  alle 5 pogingen mislukt (10/20/40/80 s wachten, ~2,5 min), run gestopt
  VOOR de XML - bewust gedrag, geen schade. Dat is de gedeelde leverancier;
  als BE's drie hetzelfde zeggen ("Attempt x/5 failed ... b-living.eu"),
  lag B-Living die middag plat en had de retry van ~2,5 min dat niet
  overbrugd. Verlengen kan (bv. 7 pogingen = ~10 min), maar cron-runs staan
  30 min uit elkaar; verder dan ~20 min mag de keten nooit.
- **zo 6 sept 17:16**: `Error 409` bij het uploaden van repricing_current.xml
  - twee runs schreven tegelijk. Oorzaak: mijn testscript triggerde om 17:16
  TWEE workflows binnen een minuut (G1b en G2 direct na elkaar). De
  verliezer stopt zonder te overschrijven; de volgende cron-run maakte het
  goed. **Les: nooit twee workflow-dispatches binnen een minuut**, en
  een handmatige trigger nooit vlak voor een cron-moment (xx:05/xx:35).
  BE's 14:15-sync triggert ook een workflow; valt die samen met hun cron,
  dan geeft dat precies zo'n 409 - dat is de tweede kandidaat voor hun
  drie mails.

**Bevestiging van BE (12 sept, via Peter):** hun vier mislukkingen van deze
week waren allemaal B-Living onbereikbaar (kandidaat 1), en ze hebben hun
retry verruimd. Middagpatroon bij BE: 4 mislukkingen op 48 runs tussen
13:00 en 15:00, 0 op 152 runs daarbuiten. NL had er in dat venster geen -
het halve uur verschil in cron-tijden (wij xx:05/xx:35) scheelt dus echt.
B-Living heeft 's middags blijkbaar korte storingen die nét langer duren
dan onze 2,5 minuut retry. Voorstel aan Peter: retries 5 -> 7 (10 s
verdubbelend = ~10,5 min totaal), ruim binnen de 30 min tussen cron-runs.

**Doorgevoerd 12 sept 18:53 (Peter: "ja doorvoeren"):** `_get_with_retries`
in `src/phase2_repricing.py` staat op `retries=7` (was 5). Wachttijden
10/20/40/80/160/320 s = 10,5 min totaal. Offline getest (lukt bij poging 7,
geeft op na 7). Op GitHub geverifieerd - dat is de versie die de cloud
draait. Verwachting: minder "Run failed"-mails bij korte B-Living-storingen;
een echte storing geeft nog steeds een mail, alleen ~8 min later.

### 12 sept (zaterdag), ochtend: 3 van 15 's nachts verloren - alle drie verklaard

CSV 08:10 (smal, 150 producten). Van de 15 verhogingen van vrijdag stonden
er 3 in de export; live nagekeken om 08:15:

| EAN | verhoging | wie heeft het koopblok | conclusie |
|---|---|---|---|
| 8716522058116 | geen conc. -> vol 44,36 | **Sjoek op 29,95** (onder onze bodem 36,78) | structureel, concurrent verscheen onder de bodem; verhoging niet de oorzaak |
| 8717266342141 | Pertina 3d trager, 22,40 -> 23,72 | **Dobeno op 24,12, levert 10** (EUR0,40 duurder én trager) | derde factor, zoals toonies op 4 sept; geheugen zet cooldown + plafond 22,72 |
| 8716522089240 | bodemklem 15,90 -> 16,13 | **De Kadootjeswinkel op 14,95** (onder onze bodem) | structureel; het plafond hield de verhoging al tegen, alleen de bodem tilde |

Geen regelwijziging. Twee van de drie zijn "concurrent onder onze bodem" -
daar is geen prijs die wint, en ze komen terug zodra die verkoper zonder
voorraad zit. Het derde geval bevestigt dat de derde factor ook bij kleine
onbekende verkopers speelt (Dobeno/Pertina); het geheugen vangt dat nu op.
Terzijde: onze eigen levertijd leest zaterdag 9 dagen (weekdagen 7).

### 11 sept (vrijdag): dag 3 - schoon

Ochtend-CSV: **0 van de 18 van gisteren 's nachts verloren, de 7 Cactula-
artikelen ook niet** (Cactula is daar dus echt weg; ze staan nu EUR10 boven
zijn maandagprijs en stappen door naar vol). B-Living-feed groeide van 5408
naar 5521 klantprijzen (Channable-mail "2% overschreden" = informatief).

| taak | uitkomst 11 sept |
|---|---|
| 08:15 morning | 213 gecheckt, 203 gematcht, 9 al winnend |
| 10:00 optimize | 166 bekeken, **15 verhoogd (+EUR64,12)**: 14 geen concurrent (bevestigd), 1 trager (Pertina); 65 met rust; 81 overgeslagen (nooit 34, even snel 34, sneller 7, cooldown 3, wacht 3); 5 mislukt. Optelsom 166 klopt |
| 13:30 sync | 5 nieuwe winnaars, **1 verloren** (8716522094145, Charme Deco, niet verhoogd), bevroren 172 |

`[VERLIES]` 8716522092004: Bohemian vlak-onder (61,93 tegen 61,95) verloren,
teruggewonnen op 54,92 -> cooldown, plafond 60,93. Tweede Bohemian-verlies
in 4 dagen op ~20 artikelen; onder de drempel (2+ op één dag), Bohemian
blijft in `VERKOPERS_VLAK_ONDER`. Het Kadootjeswinkel-plafond greep zoals
bedoeld bij 8716522089240 (doel afgekapt op 14,93, daarna door de bodem
naar 16,13 getild - dat is de bodemklem, geen verhoging).

### 10 sept (donderdag): tweede run, bevestigde "geen concurrent"-wachtrij

| taak | uitkomst 10 sept |
|---|---|
| 08:15 morning | op tijd; 200 gecheckt, 197 gematcht, 3 al winnend |
| 10:00 optimize | 165 bekeken, **18 verhoogd (+EUR72,40)**: 16 "geen concurrent (bevestigd)", 2 Bohemian vlak-onder; 53 met rust; 88 overgeslagen (nooit 38, even snel 36, sneller 6, onleesbaar 2, cooldown 2, wacht 3, geblokkeerd 1); 6 mislukt. Optelsom 165 klopt |
| 13:30 sync | 2 nieuwe winnaars, **1 verloren** (3700837161345, Cammeraat-artikel op de bodem, niet verhoogd), bevroren 159 |

`[VERLIES]` registreerde de flipper 8716522090192 (verhoogd naar 119,37,
teruggewonnen op 108,13 = bodem): 7 dagen rust, daarna plafond 118,37.

**Let op morgenochtend (11 sept, CSV):** 7 van de 16 "geen concurrent"-
verhogingen zijn de Cactula-artikelen van maandag (284,98 -> 289,98 enz.).
Cactula stond wo én do niet op die pagina's, en het geheugen kende Cactula
daar nog niet (de eerste run met geheugen was 9 sept, toen al "geen
concurrent"), dus het plafond "laatst geziene concurrent" greep niet. We
staan nu EUR5 BOVEN Cactula's prijs van maandag. Komt Cactula terug, dan
kunnen die 7 in één nacht wegvallen (dagroute herstelt). Houden ze, dan
was Cactula daar echt weg. Bij de sync van 13:30 hielden alle 18.

### 10 sept (donderdag), ochtend

CSV 07:19, 200 regels. Nachtelijk verloren: 0 van de 4 Bohemian van 9 sept,
0 van G1b, 2 van G2 (8716522100945 en 8716522094497, allebei
toonies-woondeco; 094497 voor de tweede keer). toonies-woondeco neemt bij
+EUR1 het koopblok terug, ook op EUR4-10 verschil. Staat al niet in
`VERKOPERS_VLAK_ONDER`; optimize verhoogt er niet tegen zolang ze "even
snel" lezen. Niet in NOOIT gezet: 1 van 3 G2-artikelen staat na 4 dagen nog.

**Test "even snel" AFGESLOTEN (10 sept), zonder terugzetten.** Uitslag:
+EUR1/+EUR2 ruim onder de concurrent houdt bij Bohemian, Cactula, Izziet,
Woonuden, LaSpada; verliest bij Cammeraat (3/3, dag 1) en toonies-woondeco
(2/3, dag 3). De artikelen die staan houden hun prijs (terugzetten geeft
bewezen marge weg); het verkoperbewuste optimize is de opvolger. Groepen
staan onder `afgerond` in `test_evensnel.json`.

**Kleine fix 10 sept 07:45:** de subtellers achter `verhoogd:` telden de
TAK, niet de echte verhoging ("verhoogd: 4 (vlak-onder-verkoper 21 ...)").
Nu tellen ze alleen wat echt verhoogd is. Stub-getest, op GitHub.

**Let op voor volgende chats:** de sessie van 8/9 sept is 's ochtends
afgebroken (geen wachter, geen terugkoppeling van 9 sept aan Peter tot
10 sept). En `SendMessage` naar de BE-chat is in deze sessie niet meer
beschikbaar - uitwisseling met BE dus weer via de instructiedocumenten in
de projectmap (zie het blok "Uitwisseling met het BE-project").

### 8 sept (dinsdag): de beslissende meting - "even snel" was NIET de oorzaak

| taak | uitkomst 8 sept |
|---|---|
| 08:15 morning | 187 gecheckt, 174 gematcht, 13 al winnend; CSV smal (143 producten) |
| 10:00 optimize | 187 bekeken, **21 verhoogd (+EUR67,84)**, 99 overgeslagen (onleesbaar 2, even snel 60, sneller 37) |
| 13:30 sync | 3 nieuwe winnaars, **4 verloren (0 van de 23 van gisteren, 0 testartikelen)**, bevroren 182 |

Ochtend-export (tweede meetbron): geen van G1b (5), G2 (12) en de 24 van
maandag stond erin. 0 nachtelijke verliezen.

**De vraag van gisteren is beantwoord.** Cactula leest vandaag weer "even
snel" (7/7); Bohemian nog steeds "3d later". De 7 Cactula-artikelen die
maandag naar 2 cent onder gingen (284,98 tegen 285,00 enz.) staan er op
dag 2 nog allemaal - terwijl ze nu als "even snel" gelezen worden. En de
Bohemian-artikelen staan op 2 cent onder (102,93 tegen 102,95; 432,93
tegen 432,95). Conclusie: **"even snel" was op 1 sept niet de oorzaak van
de 69 verliezen. De VERKOPER is de voorspeller, niet de levertijd.**

Wat de data nu zegt per verkoper (NL, 1-8 sept):

| verkoper | tot vlak onder / verhogen | uitkomst |
|---|---|---|
| Bohemian Living NL | ja, tot 2 cent onder | houdt (ma+di, ~12 artikelen) |
| Cactula | ja, tot 2 cent onder | houdt (ma+di, 7 artikelen) |
| Izziet | ja, tot 1 cent onder | houdt (2 sept, 2 artikelen, dag 6) |
| toonies-woondeco | +EUR1/+EUR2 ruim eronder | houdt; maar pakt koopblok bij EUR7 verschil (8716522090192) |
| Woonuden, LaSpada | +EUR1 ruim eronder | houdt |
| **Cammeraat** | +EUR1 op EUR3 eronder | **verliest, 3 van 3** (en pakt 8717774820230 zodra hij verschijnt) |
| **Bouwkern** | naar vol, 33 cent eronder | **verliest** (3700837158345) |
| Sebic - CAN-Interiors | (nooit verhoogd, "sneller") | bij BE 3 van 3 gewonnen tegen hen |

De levertijdrem was een goede benadering omdat Bohemian/Cactula/Izziet
toevallig vaak "trager" lezen en Sebic/Bouwkern "sneller". Maar hij is
weekdag-afhankelijk (Cactula: ma trager, di even snel) en mist de kern.

**Drie verliezers van vandaag, live nagekeken:**
- 8717774820230 (geen concurrent, 5 dagen EUR5-stappen 204->224): Cammeraat
  verscheen op 199,99. Dagroute zakt vanzelf. Vijf dagen extra marge gepakt.
- 3700837158345 (om 10:00 "geen concurrent", naar vol 19,66): Bouwkern op
  19,99, levert 3d, heeft het koopblok. Op 4 sept stond Bouwkern er wél
  ("sneller", overgeslagen). **Tweede keer dat "geen concurrent" een
  momentopname bleek** (4 sept Cammeraat). Kandidaat-fix: bij "geen
  concurrent" de laatst geziene concurrent onthouden en niet boven diens
  prijs - of pas stappen als twee runs op rij geen concurrent tonen.
- 8716522106770: uit de B-Living-feed, ons aanbod weg. Niets doen.
- 8717266334818 (41,86): niet nagekeken, niet verhoogd.

8716522090192 (de flipper): vanmorgen teruggewonnen op 114,37, om 10:00
naar 119,37, hield. Morgen tilt de EUR5-stap hem naar 124,37 = boven zijn
plafond (~122) -> verliest weer. **Cooldown na verlies-na-verhoging blijft
de nuttigste kleine fix.**

Test-stand: G1b 5/5 (dag 2 op +EUR2), G2 12/12 (dag 2). Vijf testartikelen
zijn inmiddels door optimize verder verhoogd (Bohemian "3d later") en
staan op 2 cent tot EUR1 onder de concurrent; ook die houden. **De test
heeft zijn antwoord: +EUR1/+EUR2 ruim onder de concurrent is veilig, behalve
tegen Cammeraat.** Volgende stap is aan Peter (zie chat 8 sept).

### 7 sept (maandag): het maandag-effect - 24 verhoogd, 23 gehouden

| taak | uitkomst 7 sept |
|---|---|
| 08:15 morning | 182 gecheckt, 181 gematcht, 1 al winnend |
| 10:00 optimize | 181 bekeken, **24 verhoogd (+EUR83,34)**, 100 overgeslagen (onleesbaar 1, even snel 61, sneller 38) |
| 13:30 sync | 3 nieuwe winnaars, **5 verloren** (1 verhoogd + 4 niet verhoogd), bevroren 177 |

**Waarom ineens 24.** Op maandag lezen Bohemian Living NL en Cactula als
"levert 3d later" waar ze vr/za/zo "even snel" (7/7) waren. De levertijd-
belofte op bol.com hangt van de weekdag af (weekendbestellingen gaan
maandag pas weg, en niet bij elke verkoper even snel). De regel werkte dus
op wat bol.com op dat moment toonde - en dat is ook wat de koopblok-weging
gebruikt. Daardoor gingen 17 Bohemian/Cactula-artikelen omhoog, waarvan
7 Cactula tot 2 cent onder (284,98 tegen 285,00) en 6 Bohemian tot 2-9 cent
onder. **Bij de sync van 13:30 hielden 23 van de 24**, inclusief al die
"vlak onder"-gevallen. Op 1 sept kostte precies dat 69 koopblokken - maar
toen tegen "even snel"; nu tegen "trager". Of dat morgen (dinsdag, andere
levertijdtekst) standhoudt is DE vraag van 8 sept. Verliezen lopen vanzelf
terug via de dagroute, maar 17 tegelijk is een dag omzet.

BE bevestigt dat dit een echte marktlezing is en geen parser-artefact: bij
hen las Cactula op dezelfde maandag juist SNELLER ("donderdag in huis")
dan vrijdag. Dezelfde verkoper, per land een ander verzendprofiel. **Wat
dinsdag 8 sept beslist:** lezen Bohemian/Cactula dan weer "even snel" en
blijven de 23 tóch staan, dan was "even snel" op 1 sept niet de oorzaak
van de 69 verliezen, maar de vlakke undercut op de verkeerde artikelen -
en dan is de levertijdrem te streng. Vallen ze, dan is de rem juist en
moet hij niet op één weekdag-lezing afgaan.

**De enige verhoogde verliezer: 8716522090192 - voor de tweede keer.** Won op
111,37 en 117,90, hield 116,37 en 121,38, verloor op 122,90 (4/9) en
126,38 (7/9), telkens aan toonies-woondeco 129,95. Zijn plafond ligt op
~EUR122. De EUR5-stap tilt hem daar elke paar dagen overheen: een flip-lus
die de regel zelf veroorzaakt. **Kandidaat-verbetering: geheugen na een
verlies-na-verhoging** (zoals `probe_history.json` met COOLDOWN_DAYS): een
artikel dat binnen een dag na een optimize-verhoging ontdooit, N dagen niet
opnieuw verhogen, of niet boven de prijs waarop het verloor. Nog niet
gebouwd.

De 4 andere verliezers (8716522063578, 8716522070361, 8716522101461,
8716522101478; EUR21-24) zijn niet verhoogd en niet in een testgroep; drie
ervan waren nieuwe winnaars van 5 sept. Niet nagekeken.

### Test "even snel" - stand na meting 3 (7 sept 13:40)

| groep | koopblok bij ons | opmerking |
|---|---|---|
| G1b (5 artikelen, +EUR2) | **5 van 5** | Peters "bij EUR2 verlies je" klopt hier niet. 2 van de 5 (103472, 070163) zijn vandaag door optimize nóg EUR5 omhoog gezet (Bohemian "3d later") en houden ook dat. |
| G2 (15 nieuwe, +EUR1) | **12 van 12** over, **3 Cammeraat afgevallen** | de 3 Cammeraat-artikelen (3700837161345/158109/158086, EUR16,74 tegen 19,95-19,99) verloren 's NACHTS het koopblok - stonden in Peters export van 06:42, dus de sync van 13:30 zag het niet. Cloud-auto-unfreeze, reset naar vol (17,77), EUR0,50-stappen omlaag; om 13:30 hadden 2 van 3 het koopblok terug op 16,26. 3700837161345 verloor daarmee voor de tweede keer aan Cammeraat 19,99 (4/9 op 17,77, 7/9 op 16,74). |

**Beslissing 7 sept (chat, per afspraak zonder te vragen):** G2 NIET
teruggedraaid, hoewel de letterlijke regel (2+ verloren) dat zei. Reden: de
3 verliezen zitten allemaal bij één verkoper (Cammeraat, 3 van 3) terwijl de
12 andere (5 verkopers) allemaal staan. De regel was bedoeld om "de stap is
schadelijk" te vangen; dat is hij aantoonbaar niet - alleen tegen Cammeraat.
De 3 zijn uit het terugzetpunt gehaald (`afgevallen` in de backup); ze
staan via de dagroute weer op een eigen prijs. Les: **Cammeraat pakt bij
elke verhoging het koopblok, ook als wij EUR3 goedkoper zijn.** Niet meer
verhogen tegen Cammeraat (nog niet in code).

Meting 3 van G1/G1b: 5/5 op dag 3, 3 van G2: 12/12 op dag 1 (excl. Cammeraat).

**Les over meten:** de sync van 13:30 mist verliezen die 's nachts gebeuren
en 's ochtends alweer via de dagroute hersteld zijn. Peters ochtend-export
(de CSV) is de tweede meetbron: staat een testartikel in de CSV van de
volgende ochtend, dan heeft het 's nachts verloren. Bij de ochtendcontrole
dus de CSV naast de testgroepen leggen.

### 6 sept (zondag): derde brede run

09:45 snelstart: 181 gecheckt, 0 al winnend. 10:00 optimize: 180 bekeken,
**4 verhoogd** (+EUR17,40; 2 zonder concurrent, 2 tegen Izziet), 125
overgeslagen (onleesbaar 5, even snel 84, sneller 36), 4 mislukt. 13:30
sync: **0 verloren, 0 nieuw**, bevroren 182. 8716522090192 staat nu op
EUR121,38 (verloor op 4 sept op 122,90) en hield - de grens voor dat
artikel ligt dus vlak boven 121,38, of de verliezer van 4 sept was toeval.

### 5 sept (zaterdag): tweede brede run

09:45 snelstart: 194 gecheckt, 12 al winnend. 10:00 optimize: 176 bekeken,
**6 verhoogd** (+EUR22,94; 5 zonder concurrent, 1 tegen Izziet), 120
overgeslagen (onleesbaar 5, even snel 79, sneller 36), 5 mislukt. 13:30
sync: **0 verloren**, 6 nieuwe winnaars, bevroren 182.

Opvallend: 8716522090192 (gisteren verloren op EUR122,90) is vanmorgen
teruggewonnen op EUR111,37 en door optimize weer naar EUR116,37 gezet
(Izziet 128,00, vandaag "3d later" i.p.v. 5d - weekendeffect in de
levertijdtekst). Dat hield. De grens voor dit artikel ligt dus ergens
tussen EUR116,37 en EUR122,90; de EUR5-stap tast dat morgen vanzelf af.

### 4 sept: de eerste brede run (limiet 200) - uitslag

| taak | uitkomst 4 sept |
|---|---|
| 08:15 morning | 169 gecheckt, 168 gematcht, 1 al winnend |
| 10:00 optimize | **176 bekeken, 9 verhoogd** (+EUR28,17), 47 met rust, 115 overgeslagen, 5 mislukt |
| 13:30 sync | 1 nieuwe winnaar, **3 verloren (2 verhoogd + 1 gewoon)**, bevroren 166 |

Verhoogd: 8 zonder concurrent (EUR5-stap of naar vol) + 1 tegen Izziet die
5 dagen later levert. Overgeslagen: **even snel 76, sneller 36, onleesbaar
3.** De rem grijpt bij ons dus veel harder dan bij BE (6 van 131), door de
markt: bijna elke concurrent toont een harde datum die op 7 kalenderdagen
uitkomt, net als wij. "1 - 2 weken" komt bij ons nauwelijks voor.

**Behoud van de 9 verhoogde: 7 (78%).** De twee verliezers, allebei live
nagekeken om 13:45:

| EAN | verhoging | wie heeft het koopblok nu |
|---|---|---|
| 8716522090192 | 117,90 -> 122,90 (Izziet 128,00, 5d trager) | toonies-woondeco op **129,95, 12 dagen** - EUR7 duurder én 5 dagen trager dan wij |
| 3700837161345 | 15,73 -> 17,77 (naar vol, "geen concurrent") | Cammeraat op **19,99, 7 dagen** - EUR2,22 duurder, even snel |

**Beide verliezers zijn de goedkoopste aanbieder met gelijke of betere
levertijd en hebben tóch het koopblok niet.** Prijs en levertijd verklaren
dit verlies dus niet; er speelt een derde factor (verkopersbeoordeling of
bol.com's eigen weging). Les: "trager" is geen vrijbrief - 8716522090192
won op EUR10 onder Izziet en verloor op EUR5 onder, aan een verkoper die
op beide assen slechter scoort. En "geen concurrent" om 10:00 sluit niet
uit dat er om 13:30 wél een staat (Cammeraat). Allebei lopen via de
normale dagroute terug (ontdooid -> reset -> EUR0,50-stappen omlaag); niets
handmatig doen.

De derde verliezer van 4 sept (8717266051616, EUR11,79) is niet verhoogd en
is **uit de B-Living-feed verdwenen** - BE verloor op 4 sept hetzelfde EAN
om dezelfde reden (koopblok daar bij WOHI-BE). Zonder klantprijs wordt er
geen prijs gepubliceerd; het artikel valt vanzelf uit de export. Niets doen.

Stand van de regel na 4 dagen: trager 2 van 3 gehouden (n=3!), geen
concurrent 7 van 8, even snel/sneller niet meer verhoogd. **Geen
regelwijziging op basis van één dag met n=9.** De testartikelen van 2 sept
(8716522090673/94817) staan op dag 2 nog op EUR135,94.

**Direct openstaand:**

1. **Weekend 5-6 sept: de tweede en derde brede run volgen.** Let op de
   groep "trager" (nu 2 van 3) en "geen concurrent" (7 van 8). Verliezers
   altijd live nakijken met `check_all_offers` + `check_buybox`: staat de
   winnaar duurder én trager dan wij, dan is het geen prijsverlies.
2. De twee testartikelen nog een paar dagen volgen (BE's 19 staan op dag 3
   nog allemaal).
3. **Afronding van UNDERCUT.** De klantprijs wordt naar boven op de cent
   afgerond, dus "2 cent onder" landt soms op 1 cent onder (3 sept:
   EUR135,94 tegen EUR135,95) en kan in theorie precies GELIJK aan de
   concurrent uitkomen. Bij BE hield gelijk tot nu toe; bij NL niet getest.
   `UNDERCUT = 0.03` garandeert strikt eronder. Bewust niet gewijzigd.
4. Open vraag, bewust nog niet beantwoord: de groep "even snel" (9 van 17
   op 3 sept) hield bij ons 20% en bij BE 40%. Blijft overgeslagen.
5. **DNS-hik op `api.github.com` vanaf deze pc**, 2x in 3 dagen: 1 sept
   08:16 (morning, alleen de CSV-datumcheck faalde) en 3 sept 13:30 (sync,
   retry ving het op). BE ziet het nooit. Geen actie; bij een derde keer de
   tijdstippen naast elkaar leggen.
6. De overlap van de teller `geen concurrent` staat er nog (zie hieronder).
7. **Kandidaat-verbetering, nog niet gebouwd: "1 - 2 weken" als bereik lezen.**
   BE (3 sept, live vanaf 4 sept 10:45) leest levertijd als bereik
   (vroegst, laatst): "Uiterlijk 10 september" -> (7,7), "1 - 2 weken" ->
   (7,14), "Morgen" -> (1,1), "3 - 5 werkdagen" -> (3,5), en verhoogt bij
   'trager' (hun vroegste dag na onze laatste) én 'later' (niet vroeger op
   de vroegste, wel later op de laatste). Bewijs bij BE: alle 22
   verhogingen tegen "1 - 2 weken"-verkopers (Cactula, Bohemian, Izziet)
   hielden, op 1/9 én 3/9. Bij ons geeft "1 - 2 weken" None -> overgeslagen;
   de 2 "onleesbaar" van 3 sept (beide Bohemian Living NL, ruimte EUR5,07
   en EUR1,99) zijn vrijwel zeker dit geval. Let op het verschil met BE:
   met onze 7 kalenderdagen is (7,14) 'later', geen 'trager', en bij NL
   hield "even snel" maar 20%. Pas invoeren ná de eerste brede run van
   4 sept, anders zijn twee wijzigingen op één dag niet uit elkaar te
   houden. Kleine opbrengst (in de eerste 40: 2 artikelen, ~EUR7/cyclus).

### De tellers van `optimize` overlappen - lees ze goed

`geen concurrent` is geen eindbestemming. Die artikelen krijgen `doel =
min(onze + MAX_STAP, vol)` en tellen daarna NOG een keer mee in `verhoogd`
of `met rust`. De som van alle tellers is dus groter dan het aantal bekeken
artikelen (de droogloop gaf 78 op een set van 60).

Zo lees je het goed: `verhoogd + overgeslagen + met rust + mislukt` = het
totaal, en `geen concurrent` is een deelverzameling van de eerste twee.
Vandaag: 2 + 17 + 19 + 2 = 40, met de 11 zonder concurrent binnen die 19
(ze stonden al op hun volle prijs, dus geen ruimte).

Dit maakt uit bij het beoordelen, want `verhoogd` mengt twee heel
verschillende dingen: verhoogd tegen een tragere concurrent (de onbewezen
gok) en verhoogd zonder enige concurrent (94% behoud, de veiligste categorie
die we kennen). Kijk dus altijd naar de kolom `reden` in de tabel, niet
alleen naar het totaal. De overlap van `geen concurrent` staat er nog; bewust, want het script dat
om 10:00 draait verder verbouwen maakt de meting van 3 sept troebel.

**Wél gedaan op 3 sept, 07:45 (vóór de run van 10:00):** de teller
`niet_sneller` is gesplitst in drie - `levertijd onleesbaar` / `even snel`
/ `sneller`. Puur diagnostisch, het gedrag is identiek (stub-test op zes
gevallen: elk artikel landt in dezelfde tak als voorheen). Reden: "1 - 2
weken" leest `_levertijd_dagen` niet, en dat werd op één hoop gegooid met
een concurrent die echt even snel is - terwijl zo'n concurrent tegenover
onze 3-5 werkdagen eerder trager is. De 17 overgeslagen van 2 sept zijn
daardoor niet te duiden; vanaf 3 sept wel. Per overgeslagen artikel staat
in het LOKALE log nu een regel met beide levertijden (geen prefix, dus niet
online). Tegelijk staat `[OPTIMIZE]` in de prefix-lijst van
`scheduled_run.py`, zodat de tellerregel ook in `automation_log.json`
terechtkomt - op 2 sept stond daar alleen `[DONE] frozen.json bijgewerkt`,
zonder aantallen. Beide bestanden staan ook op GitHub (Contents-API,
bytegrootte geverifieerd).

## Scope van deze chat

- Dit is het **NL/Tiptopshop**-project, repo `peterhoman/bol-repricing`.
- Er is een **apart, eigen project + eigen chat** voor **BE/Dreamhouse&Garden**
  (repo `peterhoman/bol-repricing-be`). Peter houdt deze twee expliciet
  gescheiden — NOOIT vanuit de NL-chat in het BE-project werken (en
  andersom), ook niet voor een structureel identieke bugfix. Dit is een
  harde regel, meerdere keren door Peter bevestigd.

## Wat dit project doet (kort)

Automatische Bol.com-repricing: verlaagt prijzen van artikelen die het
"koopblok" niet hebben, in kleine stappen (normaal €0,50, bij grote
achterstand €10), tot een bodemprijs (minimumprijs) die de marge
beschermt. Draait via GitHub Actions (cron) + Channable (leest een XML-feed
die dit project op GitHub publiceert) + de B-Living-leveranciersfeed
(bron van de "klantprijs"/kostbasis). Geen Railway of andere hosting -
alleen GitHub (gratis Actions-minuten) + Channable.

Vaste bestandsnamen in de repo (zodat Channable's import-URL nooit hoeft
te wijzigen): `bolcom_productinformatie.csv`, `repricing_current.xml`,
`state.json`, `frozen.json`, `big_gap.json`, `no_competitor.json`,
`master_tracked.json`, `audit_report.json`.

**De cloud draait de versie die op GitHub staat, niet de lokale.** Na een
codewijziging moet `src/phase2_repricing.py` dus los naar GitHub geüpload
worden via de Contents API. Gebruik daar NIET `setup_upload.py` voor: dat
uploadt ook de lokale statusbestanden, die hier vaak lege stubs zijn, en
wist daarmee de live status.

## OPENBARE REPO EN GEVOELIGE GEGEVENS (25 okt, opruimverzoek centrale chat) - OPEN

De repo `peterhoman/bol-repricing` is **openbaar** (moet zo blijven: Channable
leest de feed, en Actions-minuten zijn gratis voor publieke repo's).
Gecontroleerd 25 okt: geen GitHub-token of andere sleutel in HANDOFF.md,
STATUS.md of de scripts. Wel openbaar en gevoelig:
1. **De B-Living-feedlink met toegangscode** staat in
   `src/phase2_repricing.py` (sinds juni). Daarmee kan iedereen B-Livings
   dealerfeed met alle inkoopprijzen (klantprijs) downloaden.
2. **`bliving_cache.json`** (gebouwd 21 okt, de terugval bij een
   B-Living-storing) zet alle ~5.400 inkoopprijzen direct leesbaar in de
   repo (11 versies, zonder inloggen op te vragen). Dat was een fout bij het
   bouwen: niet gecontroleerd of de repo openbaar was.
3. HANDOFF.md (openbaar sinds 12 sept) bevat 175 bedragen, 41 EAN's,
   bodemprijzen en de prijsformules.
Met inkoopprijs + formule (ook in de code) is elke bodemprijs uit te
rekenen; alleen de bodemprijslijst uitsluiten lost het dus niet op.
**Gedaan:** `bodemprijs_lijst_*.csv` in `.gitignore`.
**Voorgesteld aan Peter, wacht op besluit:** (a) Bas om een nieuwe
feedlink vragen en die als GitHub-secret + in .env zetten i.p.v. in de
code; (b) `bliving_cache.json` versleuteld opslaan (sleutel als secret) of
uit de repo halen; (c) of HANDOFF.md openbaar blijft. Oude versies blijven
in de git-geschiedenis staan - die herschrijven = force-push, verboden.
Verder voorgesteld: de vijf oude scripts (`main.py`, `phase2.py`, `db.py`,
`bol_api.py`, `repricing.py`) verwijderen - niet gebruikt: de taakplanner
start `match_prices`/`probe_recovery`/`sync_buybox`, de cloud
`github_action_reprice`; de vijf gebruiken alleen elkaar. De kopie
`..\bol-repricing-kopie-12sept` staat sinds 26 okt in de Prullenbak (Peter akkoord; eerst alle 27 bestanden vergeleken). STATUS.md: op 12 sept besloot Peter hem
niet vast te leggen (verouderd); niet vastgelegd, voorgelegd.
**31 okt:** op verzoek "alles vastleggen" (via AI werkplek bouwplan) zijn
deze zes (STATUS.md + vijf oude scripts) niet vastgelegd maar in
`.gitignore` gezet, conform het besluit van 12 sept.
**1 nov: VERWIJDERD** (Peter: "ja verwijderen"), naar de Prullenbak, na nogmaals
nagekeken dat geen enkel draaiend script ze gebruikt; live scripts daarna
gecompileerd en geladen: OK. De `.gitignore`-regels weer weggehaald.
`bol_repricing.db` (juni, alleen door die scripts gebruikt): 2 nov ook
naar de Prullenbak (Peter: "ja mag ook weg"), geen enkel script gebruikt hem.

**26 okt - belangrijkste vondst, bouw GESTOPT:** Peter gaf akkoord om de
feedlink naar een secret te verplaatsen en de bewaarde feed te versleutelen
(Bas om een nieuwe link vragen: NEE, Bas heeft het te druk; Peter dacht
eerst dat de feed alleen met inloggen bereikbaar is - getest: de link werkt
zonder inloggen). Gebouwd en getest in een KOPIE (scratchpad,
`patch_geheim.py` + `test_geheim.py`, 7 van 8 tests goed), niet in het
project. Toen bleek: `generate_reprice_xml` downloadt de hele B-Living-feed
en publiceert hem als `repricing_current.xml` - de Channable-feed, die
openbaar MOET zijn. Gemeten: in die openbare feed is de klantprijs voor
5.068 van 5.381 producten (94%) exact B-Livings inkoopprijs (de rest is
door ons omgerekend). Channable rekent de verkoopprijs uit die klantprijs.
Dus zolang Channable de klantprijs leest, zijn alle inkoopprijzen openbaar,
en voegen link-verbergen en cache-versleutelen vrijwel niets toe. Echte
oplossing zou zijn: verkoopprijs i.p.v. klantprijs publiceren en de
prijsregel in Channable aanpassen (grotere wijziging, raakt alle ~5.400
prijzen op bol.com). Voorgelegd aan Peter; niets aan het project gewijzigd.
Ook BE heeft vermoedelijk dezelfde opzet.

**Wintertijd:** Peter akkoord 26 okt; alle 24 UTC-uren in `reprice.yml` +1
(zie "Zomer/wintertijd" onder "Over de cron"). Instructie voor BE:
`instructie-BE-wintertijd.md`.

## BOL OFFERS API v10 STOPT 1-2-2027: RAAKT DIT PROJECT NIET (uitgezocht 10 nov)

Vraag van de centrale chat (bol mailde 9-11: nog deels v10 in gebruik).
Uitkomst: dit project gebruikt de bol Retailer API helemaal niet, ook geen
v10. Gezocht in alle scripts, workflow, takenscript en de hele
git-geschiedenis op `vnd.retailer`, `api.bol.com`, `/retailer`, `/offers`:
nul treffers. `.env` bevat geen bol-sleutels (alleen BOL_MONITOR_URL,
CHANNABLE_FEED_URL, GITHUB_*). Het enige bol-verkeer is lezen van de
openbare website (zoekpagina, productpagina, prijsoverzicht) voor de
koopblok- en concurrentiechecks. Prijzen gaan naar bol via de Channable-
feed: Channable praat met de Retailer API, niet wij. De v10-gebruiker moet
dus elders zitten (bol-lightspeed-sync, of een Channable-koppeling - dat
laatste is aan Channable). Niets te doen in bol-repricing.

## KLUSJE VOOR LATER: verkoopprijs i.p.v. inkoopprijs in de Channable-feed

Besloten 26 okt (Peter, na de vondst hierboven): NU NIETS doorvoeren, maar
als apart klusje inplannen. Probleem: `repricing_current.xml` (openbaar,
moet openbaar blijven voor Channable) bevat voor 94% van de producten
B-Livings exacte inkoopprijs als klantprijs, omdat Channable daaruit de
verkoopprijs rekent (klantprijs x 2,4 + 8, met de knik onder 4). Oplossing:
het script rekent de verkoopprijs zelf uit en zet die in een prijsveld; in
Channable wordt de prijsregel "neem dit veld over". Dan bevat de openbare
feed geen inkoopprijzen meer. Aanpak, in deze volgorde:
1. Eerst een proef op een paar artikelen (Channable kan een regel per
   product of per selectie toepassen): controleren dat de prijs op bol.com
   exact gelijk blijft.
2. Pas daarna het hele assortiment omzetten.
3. BE (Dreamhouse) heeft vermoedelijk dezelfde opzet; zelfde aanpak, via
   een instructiedocument.
Pas daarna hebben link-verbergen en cache-versleutelen zin (staat klaar
en getest in de scratchpad van de chat van 26 okt: `patch_geheim.py`,
`test_geheim.py`; let op: de feedlink staat op TWEE plekken in
`phase2_repricing.py`, ook in `generate_reprice_xml`).

## GIT-REGELS (12 september, Peter) - LEES DIT VOOR JE IETS VASTLEGT

Sinds 12 sept hangt deze map aan de tak `main` van GitHub (daarvoor stond
hij op een lege tak `master` met nul versies; Git diende alleen om de
geschiedenis op GitHub te lezen). GitHub is niet alleen de opslag van de
code, het is ook de LIVE DATABASE: elke cloud-run en elke taak op deze pc
schrijft daar zijn status heen (`frozen.json`, `state.json`, `big_gap.json`,
`master_tracked.json`, `no_competitor.json`, `audit_report.json`,
`probe_history.json`, `optimize_history.json`, `frozen_probe_backup.json`,
`automation_log.json`, `test_evensnel.json`, `repricing_current.xml`,
`bolcom_productinformatie.csv`). Daarom drie harde regels:

1. **De databestanden nooit vanuit deze map vastleggen.** Die schrijven de
   scripts zelf via de Contents-API. De lokale kopieën zijn binnen een half
   uur verouderd (de cloud draait elke xx:05 en xx:35) en waren tot 12 sept
   zelfs helemaal afwezig. Vóór elke vastlegging: eerst `git fetch origin
   main` en `git merge --ff-only origin/main`, en dan controleren dat
   `git status` bij die bestanden 0 gewijzigd en 0 verwijderd toont.
2. **Geen `git add -A`, geen `git add .`, geen force-push.** Altijd elk
   bestand bij naam toevoegen. Waarom, met het voorbeeld: staan de
   databestanden lokaal verouderd of ontbreken ze (zoals vóór 12 sept), dan
   ziet Git ze als gewijzigd of verwijderd. Eén alles-toevoegen plus push
   zet dan een oude `frozen.json` op GitHub of wist hem - en daarmee de
   echte, levende data waar 24 cron-runs per dag op draaien. Een force-push
   zou bovendien de 7.058 versies geschiedenis vernietigen.
3. **Pushen alleen buiten de taakvensters en direct ná een geslaagde
   cloud-run** (dus in het kwartier na xx:05 of xx:35), nooit tussen 08:10
   en 14:00 op werkdagen (09:40-14:00 in het weekend). Weigert GitHub de
   push omdat de cloud intussen schreef: `git pull --rebase origin main` en
   opnieuw pushen. Nooit overschrijven.

Wat bewust NIET in de opslagplaats staat (blijft alleen lokaal, en in de
kopie `..\bol-repricing-kopie-12sept`, sinds 26 okt in de Prullenbak): `.env` (sleutels), `bol_repricing.db`,
`STATUS.md` en `bodemprijs_lijst_22juli.csv` (juni/juli, achterhaald),
`output/` (werkbestanden, in `.gitignore`), en de vijf oude scripts
`src/main.py`, `phase2.py`, `db.py`, `bol_api.py`, `repricing.py` (opzet van
juni met lokale database, allang vervangen - naast de live scripts zetten
verwart een volgende chat).

Codewijzigingen mogen via Git (bestand bij naam, commit, gewone push) óf via
de Contents-API zoals de scripts het doen; allebei geverifieerd op GitHub
nalezen. Let op: een push of API-upload kan samenvallen met een vertraagde
cron-run; dat geeft hooguit één onschuldige "Run failed"-mail (409), de
volgende run maakt het goed (12 sept 18:53).

## EERST DOEN bij elke nieuwe sessie: automation_log.json controleren

Sinds 17 augustus draait de dagelijkse routine via de Windows-TAAKPLANNER
(niet via chat-seintjes). Vier taken, dagelijks, bewust verschoven t.o.v.
BE's tijden (08:15/10:00/11:30/13:30) omdat twee scrape-scripts tegelijk
rate-limiting geeft:

| tijd NL | taak | commando (via `src/scheduled_run.py`) |
|---|---|---|
| 08:15 ma-vr / **09:45 za-zo** | morning | `match_prices.py` |
| 10:00 | probe_start | `probe_recovery.py optimize 200` (sinds 1/9, limiet 200 sinds 3/9, verkoperbewust + geheugen sinds 8/9) |
| 11:30 | probe_check | `probe_recovery.py check` (doet niets meer sinds de probe vervangen is) |
| 13:30 | sync | `sync_buybox.py` (2 u na de check, vanwege valse verliezen) |

(Weekend-snelstart om 09:45 sinds 22/8: Peters weekend-uploads lagen tussen 07:30 en 09:36, een vaste 08:15 draaide dan op de lijst van gisteren. De wrapper zet bij elke snelstart een `[CSV]`-regel in het log die zegt of de lijst van vandaag is; staat er `[LET OP] CSV is NIET van vandaag`, dan was de upload te laat — melden aan Peter, verder geen actie: de cron pakt de nieuwe lijst bij de eerstvolgende run en morgen draait de snelstart weer vers.)

(Sinds 18/8: NL heeft de vroege sloten — NL is de belangrijkste winkel — en
BE draait op 09:00/10:45/12:15/14:15. Het bestand moet vóór 08:10 in GitHub
staan, anders draait de snelstart op de lijst van gisteren. Bij een
volgende ruil: altijd eerst BE omzetten, dan NL, anders delen ze een dag
dezelfde sloten.)

Elke run logt naar `logs/automation-JJJJ-MM.log` (lokaal, volledig) en naar
**`automation_log.json` op GitHub** (laatste 60 runs, compact). Lees dat
laatste bij sessiestart **via de Contents-API, niet de raw-URL** (die cachet
en gaf op 17/8 een 429). Meld aan Peter:

- runs met `"result": "FAILED"` → uitleggen wat er misging
- een taak die op een dag ontbreekt → de pc heeft hem gemist
- rare aantallen (0 producten geladen, ongewoon veel REVERTED) → eerst
  onderzoeken, dan pas verder

Wat Peter nog doet: 's ochtends het bestand uploaden. Verder niets; de pc
mag in slaapstand (taken hebben `-WakeToRun`), niet uit. De taken zijn
aangemaakt met `taken_aanmaken.ps1` (door Peter zelf uitgevoerd — Claude kan
geen taken registreren). Wektimers stonden al goed (0x00000001).

**Taken draaien zonder consolevenster (sinds 21/8).** `taken_aanmaken.ps1`
gebruikt `pythonw.exe` en de wrapper start het kindproces met
`CREATE_NO_WINDOW`. Reden: onder `python.exe` opende elke taak een zwart
venster; klikte Peter dat weg, dan stierf het hele procesboompje met exit
**3221225786** (0xC000013A) vóór de push naar GitHub — BE verloor zo de
probe-ronde van 20/8, zichtbaar als een GAT in `automation_log.json` terwijl
het lokale log hem wél had. Bij de ochtendcontrole: ontbreekt een taak online,
kijk in `logs/automation-JJJJ-MM.log`; staat hij daar met die exitcode, dan is
`taken_aanmaken.ps1` niet opnieuw gedraaid na deze wijziging.

Ingebouwde sloten (niet weghalen):

- `probe_recovery.py auto/start` weigert na 20:30 (Channable importeert 's
  avonds niet; artikelen zouden anders de hele nacht op volle prijs staan)
- `probe_recovery.py check` weigert binnen 30 min na de start (leest anders
  de oude prijs en houdt een niet-winnende prijs vast); starttijd staat als
  `_gestart` in `frozen_probe_backup.json`
- **preflight in `github_action_reprice.py`**: als frozen/state/
  master_tracked niet via de raw-URL leesbaar zijn (bv. 429), stopt de
  cloud-run ZONDER upload. Reden: alle `load_*`-functies geven bij een
  niet-200 stilletjes `{}` terug, en één run tijdens zo'n storing zou alle
  bevroren winnaars in één upload wissen. Rode workflow-mails tijdens zo'n
  storing zijn dus bewust en veilig. Geen retry-logica bouwen.

**De CSV wordt overal via de Contents-API gelezen (sinds 18/8).** Alle
`CSV_URL`-constanten wijzen naar
`https://api.github.com/repos/.../contents/bolcom_productinformatie.csv`;
de engine zet daar zelf `Accept: application/vnd.github.raw` op
(`_fresh_headers`). Reden: de raw-CDN kan minutenlang een oude versie
serveren van een bestand dat we ZELF net via de API schreven. In BE zette
`add_eans_to_csv` daardoor de zojuist verwijderde sync-winnaars terug in
de CSV, waarna de cloud-run alle 18 verse winnaars ontdooide — 23 seconden
na de sync. NL had exact dezelfde bug maar ontsnapte op timing (20/20
winnaars van 18/8 bleven staan, gecontroleerd). Zet een CSV-lezing dus
nooit terug naar de raw-URL. De les breder: **elke leesactie die kort op
een eigen schrijfactie volgt moet via de API**, niet via raw.

**Zuinig zijn op de raw-URL.** Op 17 augustus blokkeerde
raw.githubusercontent.com de repo met 429's — ook voor Channable (beide
feeds, zie de Channable-mails van 15:58 en 16:58). Aanleiding: een
uitzonderlijk drukke dag (probe-rondes, syncs, taakplanner-tests in twee
projecten) plus poll-lussen die tot 20x per wachtbeurt de raw-URL opvroegen.
Regels voortaan: verifieer uploads via de Contents-API in plaats van de
raw-URL te pollen, en is de blokkade actief, raak de raw-route dan de rest
van de dag niet aan — hij ebt vanzelf weg. Een mislukte Channable-import is
onschuldig: Channable houdt de laatst gelukte feed.

## De dagelijkse routine (HANDMATIG — alleen nog als de taakplanner uitstaat)

Start dit DIRECT, zonder te vragen of hij wil dat je begint — dat is de
afspraak:

0. **Controleer de BESTANDSNAAM als je het nieuwe bestand niet ziet.**
   Op 2 augustus stond de upload er als
   `20260802_bolcom_productinformatie.csv` in plaats van de vaste naam.
   Het hele systeem leest alleen `bolcom_productinformatie.csv` (vaste
   naam, zodat Channable's import-URL nooit hoeft te wijzigen), dus zo'n
   upload wordt gewoon genegeerd.

   Zegt Peter dat het bestand er staat maar zie je geen nieuwe commit op
   `bolcom_productinformatie.csv`, kijk dan naar de laatste commit op de
   repo als geheel — de kans is groot dat het onder een andere naam staat.
   Oplossing: inhoud kopiëren naar de vaste naam via de Contents API.

   **Let op de CDN-vertraging.** Na zo'n upload serveert
   `raw.githubusercontent.com` nog een paar minuten het OUDE bestand.
   Poll de raw-URL tot de bytegrootte klopt vóór je de workflow start,
   anders draait die op de oude data.

1. **CSV verifiëren**: check de raw GitHub-URL
   (`https://raw.githubusercontent.com/peterhoman/bol-repricing/main/bolcom_productinformatie.csv`)
   op HTTP 200 en tel het aantal rijen.
   **Let op:** dit bestand bevat ALLEEN productinformatie (naam, EAN,
   afmetingen, materiaal, etc.) — GEEN prijzen. De prijzen komen uit de
   aparte B-Living XML-feed (`klantprijs`-veld), die het script zelf
   ophaalt.
2. **Workflow triggeren**: `POST` naar
   `https://api.github.com/repos/peterhoman/bol-repricing/actions/workflows/reprice.yml/dispatches`
   met `{"ref": "main"}` (credentials: `GITHUB_TOKEN`/`GITHUB_REPO` in
   `.env` van dit project) — niet wachten op het volgende cron-moment.
3. **Wachten tot de run klaar is**, dan de logs ophalen (Actions API +
   logs-zip) en checken: nieuwe dag correct herkend? aantal
   bevroren/big-gap/master-tracked? aantal aanpassingen? audit schoon
   ("No consistency issues found")?
4. **Peter een korte samenvatting geven.**
5. **Los, handmatig, vanaf déze pc (NIET vanuit GitHub Actions):**
   `python src/match_prices.py` draaien — de "morning fast-start". Dit
   moet vanaf een gewone (residentiële) internetverbinding, omdat
   bol.com live koopblok-checks blokkeert vanaf cloud/datacenter-IP's
   (GitHub Actions dus niet). Dit script:
   - checkt live per actief EAN wie nu het koopblok heeft,
   - bevriest het artikel als wij al winnen,
   - matcht (net onder) de concurrent als we nog niet winnen, geklemd op
     de bodemprijs,
   - rapporteert: aantal gematcht / nieuw gewonnen (bevroren) / op de
     bodemprijs beland / niet gevonden.

   **Belangrijk, artikelen op de bodemprijs betekent NIET dat ze het
   koopblok hebben** — meestal juist niet (de concurrent zit dan onder
   onze bodem, en daar zakken we bewust niet onder om geen verlies te
   draaien). Peter is hier al mee akkoord: liever koopblok kwijt dan
   verlies draaien.

## Margeherstel op ECHTE concurrentprijzen (1-2 september) - LEES DIT

Dit vervangt de probe volledig. Er is een dure les in verwerkt; bouw niet
terug naar de oude aanpak.

### De vondst

Wij dachten weken dat je de concurrent niet kunt zien zolang wij het koopblok
hebben. Dat is onjuist. Achter "Bij N partners verkrijgbaar" zit:

```
https://www.bol.com/nl/nl/prijsoverzicht/<slug>/<product-id>/?sort=price&sortOrder=asc
```

Gewone server-rendered HTML, `requests.get()` volstaat. Alle verkopers, hun
prijzen EN hun levertijd staan erin, ook als wij winnen. Geimplementeerd als
`engine.check_all_offers()`; slug en id komen uit de gewone product-URL.

Parseer prijs en verkoper met APARTE patronen - bij korting staat er tekst
tussen ("De adviesprijs is ... Je bespaart 3%") en breekt een gecombineerd
patroon.

### De fout van 1 september (69 koopblokken kwijt)

Let op de tijdlijn: de taak van 10:00 draaide die dag nog de OUDE probe
(11 EAN's naar volle prijs, 11/11 behouden); de optimize-ronde van 125
artikelen was een HANDMATIGE run om 11:19. Dat verklaart waarom je in
`automation_log.json` geen optimize-run van 1 sept terugvindt.

Eerste ronde zette 125 bevroren prijzen op twee cent onder de goedkoopste
concurrent. Gerapporteerd als "+€375,65 opbrengst". Dat was geen opbrengst
maar een rekening: de sync van 13:30 ontdooide 79 artikelen, waarvan 69 uit
die 125. Behoud: 45%.

**Waarom:** wij hadden die koopblokken juist omdat we FORS goedkoper waren -
dat verschil compenseert ons levertijdnadeel (3-5 werkdagen tegen
concurrenten die morgen leveren). Twee cent onder gaan zitten haalt die
compensatie weg.

### De meting van 2 september (123 artikelen)

Uitgesplitst naar hoe de verhoging tot stand kwam:

| groep | n | behoud |
|---|---|---|
| tot net onder de concurrent (-€0,02) | 59 | **20%** |
| afgetopt op de €5-stap | 26 | 73% |
| afgetopt op de volle prijs | 20 | 35% |
| geen concurrent op de pagina | 18 | **94%** |

En binnen die eerste groep, naar levertijd van de concurrent:

| concurrent levert | n | behoud |
|---|---|---|
| sneller dan wij | 26 | 12% |
| **gelijk** | **30** | **20%** |
| trager | 3 | **100%** |

Levertijd is de sterkste voorspeller. De €5-limiet die als voorzorg was
ingebouwd bleek het beste onderdeel.

### De regel die er nu staat

- **concurrent aantoonbaar TRAGER** -> tot `concurrentprijs - UNDERCUT`
- **gelijk of sneller** -> niets doen (daar houdt het prijsverschil het
  koopblok vast)
- **geen concurrent** -> stap van maximaal `MAX_STAP` (€5)
- altijd klemmen op `[bodemprijs, volle prijs]`

Voeg "trager" en "gelijk" NIET samen: trager is een kleine groep (3-5
artikelen), gelijk is de grote (30). Samenvoegen laat de kleinste groep de
regel bepalen en kost de meerderheid - punt van de BE-chat, en terecht.

### Twee dingen die niet overdraagbaar zijn tussen NL en BE

`UNDERCUT = 0.02` komt van BE en werkt DAAR omdat zij vijf dagen SNELLER
leveren dan hun concurrenten (9 sept tegen 14 sept gemeten). Bij hen is
vrijwel alles "concurrent trager", vandaar hun 19 van 19. Bij ons is het
omgekeerd. Neem hun waarde niet over en zij niet die van ons; hoeveel
prijsverschil je nodig hebt hangt af van je positie op levertijd en
beoordeling.

### Methodologische waarschuwing

Een eerdere analyse mat "prijsverschil in procenten" en vond een piek van 81%
bij 2-5%. Dat was een ARTEFACT: die groep bestond uit artikelen waar de
€5-limiet ons toevallig ver onder de concurrent hield, niet uit een
gerichte 2-5%-marge. De BE-chat prikte daar terecht doorheen. Let er bij
elke vervolgmeting op dat je meet wat je denkt te meten.

## Margeherstel met de probe (17 augustus) — WERKWIJZE, LEES DIT VOOR JE PROBEERT

Een bevroren artikel houdt zijn winnende prijs vast. De twee bestaande klemmen
kijken naar de INKOOPPRIJS, geen enkele naar de concurrentie — verdwijnt de
concurrent, dan blijft de prijs onnodig laag staan. Peter merkte dit op bij zes
identieke deurstoppers: vier op €24,44 en twee (bevroren) op €21,92, bij dezelfde
inkoopprijs en zonder concurrent.

**Voorstel dat is AFGEWEZEN:** €0,50-stapjes per dag omhoog. Reden (van BE, en
terecht): de live-checks draaien maar één keer per dag, dus bij gemiddeld €9
ruimte duurt dat 18 dagen per artikel en bij de grootste posten ruim 100 dagen.
En bij mislukking verlies je het koopblok écht, terwijl de probe binnen 90
minuten terugzet uit een backup. Bouw dit niet opnieuw.

**De werkwijze die er nu staat**, in `src/probe_recovery.py`:

```bash
python src/probe_recovery.py candidates [n]   # alleen tonen
python src/probe_recovery.py auto [n]         # selecteren en starten
# ~90 minuten wachten op Channable, dan OP PETERS SEINTJE:
python src/probe_recovery.py check
```

Knoppen bovenaan het bestand: `MIN_GAIN` (€10), `COOLDOWN_DAYS` (14),
`DEFAULT_BATCH` (15). `probe_history.json` op GitHub houdt bij wat wanneer
geprobeerd is; de check schrijft dat weg vóór het legen van de backup.

### Harde regels

1. **Plan de check NOOIT in als wachttaak.** In BE ging de computer in
   slaapstand en stonden dertig artikelen een hele dag op volle prijs.
2. **Draai nooit twee scrape-scripts tegelijk** — niet de probe naast de sync,
   en niet NL naast BE. Dat geeft rate-limiting bij bol.com.
3. **Draai GEEN `sync_buybox.py` binnen ~90 minuten na een check.** Channable
   heeft de teruggezette prijzen dan nog niet geïmporteerd, dus de sync ziet die
   artikelen als "koopblok kwijt" en ontdooit ze onnodig. Dit ging op 17 augustus
   mis in NL: van de 15 "verloren koopblokken" waren er **11** precies dit. Het
   script waarschuwt hier nu voor na een check met terugzettingen.

### Wat NL's eerste ronde opleverde — en waarom SORTEREN OP BEDRAG FOUT IS

| | NL 17 aug | BE 17 aug |
|---|---|---|
| kandidaten | 15 | 15 |
| behouden | **3 (20%)** | 12 (80%) |
| terugverdiend | €84,35 | €521,74 |

**Belangrijkste les, uitgesplitst na de ronde:**

| groep in dezelfde ronde | aantal | behouden | slagingskans |
|---|---|---|---|
| vliegengordijnen | 5 | 3 | **60%** |
| al het andere | 10 | 0 | **0%** |

Het bedrag voorspelt niets. De vier grootste posten (€51,74 tot €44,81) verloren
allemaal; twee van de drie winnaars stonden onderaan de lijst (€23,69 en €23,68).
**Een drempel van €25 zou twee van de drie winnaars hebben uitgesloten** — de
drempel verhogen is dus verkeerd, ook al lijkt 3 van 15 daarom te vragen.

Wat het wél voorspelt is of er een concurrent is. De probe is zelf die meting:
kost verhogen ons het koopblok, dan zat er iemand in dat prijsvenster. Alle 12
verliezers hadden er een, alle 3 winnaars niet.

Onze 20% was dus **een selectiefout, geen marktverschil** — op de juiste
subgroep halen we dezelfde 60% als BE's eerste ronde. Een eerdere conclusie in dit
document dat het aan de drukkere NL-markt lag, is hiermee achterhaald.

### Selectiecriteria: wat is getest en AFGEVALLEN

Bouw geen van deze twee opnieuw — beide zijn op de ronde van 17 augustus getest
en vallen door de mand:

| criterium | voorspelt het? | bewijs |
|---|---|---|
| bedrag (terug te halen winst) | **nee** | top 4 verloor allemaal; 2 van 3 winnaars stonden onderaan de lijst |
| dagen onafgebroken bevroren | **nee** | top 5 op dit criterium = 0 van 5 behouden, slechter dan willekeurig |
| productgroep | **nee** | BE-cijfers: 6 van hun 12 winnaars waren óók vliegengordijnen, terwijl al hun 3 verliezers dat waren |

**Waarom "laatst een concurrent gezien" niet kan werken:** bij een bevroren
artikel zien we nooit of er iemand achter ons zit — zolang wij het koopblok
hebben toont bol.com onze eigen prijs. `sync_buybox.py` vraagt bij bevroren
artikelen alleen "hebben we het koopblok nog". Dat criterium meet dus hoe lang we
het koopblok houden, niet of de concurrent nog bestaat. Getest over 100
`frozen.json`-snapshots: de winnaars zaten op 21, 21 en 15 dagen, midden in het
veld; de twee langst bevroren (29 en 26 dagen) verloren beide.

**DISCUSSIE GESLOTEN (17 augustus, met BE).** Drie criteria getest, drie keer
niets. Ga niet verder zoeken naar een slimmer criterium — dat kost meer tijd dan
het oplevert, en Peter moet elke uitwisseling tussen de twee chats handmatig
doorgeven.

**Werkwijze:** sorteer op bedrag. Niet omdat het voorspelt, maar omdat het bij
gelijke trefkans de opbrengst per treffer maximaliseert. Verwacht ongeveer 20-60%
behoud en zie de rest als de prijs van de informatie.

`probe_history.json` legt sinds 17 augustus per artikel vast: datum, uitkomst
(behouden/terug), de winst waarop geselecteerd is, en de titel. Zo is er over een
paar maanden genoeg data om te zien of er tóch een patroon in zit, zonder er nu
tijd in te stoppen. Beide vormen worden gelezen (oud `{ean: "datum"}` en nieuw
`{ean: {...}}`), dus oude geschiedenis blijft geldig.

Terzijde, niet verder onderzocht: **EAN 8717774825921 zat in zowel de NL- als de
BE-ronde en verloor in beide markten.** Opvallend, maar het is één artikel; BE's
andere twee verliezers zijn bij ons nooit getest, dus er valt niets uit af te
leiden.

## Recente wijziging om te weten (12 augustus, big-gap alleen als het haalbaar is)

`sync_buybox.py` markeerde een artikel voor €10-stappen zodra het gat naar de
concurrent ≥ €10 was, zonder te controleren of die concurrent überhaupt bóven
onze bodemprijs zat. Zit hij eronder, dan is het gat nooit te dichten en komt
het artikel elke sync opnieuw in de lijst terwijl de ochtend-snelstart het er
telkens weer uithaalt.

In NL waren dat steeds dezelfde 6 EAN's, waarvan vier met een bodemprijs van
€108,13 tegen een concurrent op €49,99 — minder dan de helft. Geen geldverlies
(de bodem hield stand), wel ruis die actie suggereerde waar niets mogelijk is.

Gefixt met een haalbaarheidscontrole (`competitor_price - floor > 0.005`) vóór
het vlaggen. Bestaande onhaalbare gevallen ruimen zichzelf op, want ze vallen nu
door naar de bestaande `elif ean in big_gap`-tak. Zes beslisgevallen getest,
allemaal correct.

Zelfde gedachte als `no_competitor.json`: niet blijven proberen wat structureel
niet kan.

## Recente wijziging om te weten (5 augustus, CSV-kolommen op naam)

Overgenomen uit een BE-instructie. `add_eans_to_csv()` in
`src/sync_buybox.py` schreef naar VASTE kolomnummers (`row[0]`, `row[1]`,
`row[2]`). Dat gaat goed op de brede bol.com-export, maar crasht met een
IndexError op Peters 2-koloms bestand (`Productnaam;EAN`) — en juist op
het verkeerde moment, want die functie zet een artikel terug in de lijst
zodra het zijn koopblok verliest. Bij een crash gebeurt dat niet.

Gefixt: kolommen worden nu op NAAM gezocht, met een nette weigering als er
geen EAN-kolom is. `import csv` moest erbij. `remove_eans_from_csv()` in de
engine deed het al goed en is ongewijzigd; verder waren er geen plekken met
vaste kolomnummers (gecontroleerd met grep).

Getest op drie gevallen — smal, breed, en zonder EAN-kolom — allemaal
correct, inclusief dat `csv.DictReader` de toegevoegde EAN daarna
terugvindt.

**Peter hoeft dus niets meer om te zetten.** Beide formaten werken overal.
Hij wisselt in de praktijk per dag: soms de brede export, soms twee
kolommen die hij zelf plakt omdat downloaden bij bol.com niet lukt.

## Over de cron: vertraging is normaal, kijk naar het DAGTOTAAL

GitHub start de geplande runs soms uren niet. Op 2 en 4 augustus stonden
er 's ochtends 1 of 0 runs waar er 7 hadden moeten zijn. Dat ziet er
alarmerend uit, maar **beide dagen eindigden alsnog op 24 cron-runs** —
GitHub haalt de achterstand later op de dag in.

Beoordeel dit dus nooit op een moment halverwege de dag. Kijk naar het
totaal van de vorige dag: 23-24 is goed.

Onze 24 cron-tijden sluiten exact aan op Channable's 24 importslots (elke
run staat 5 minuten ná het einde van een slot, alle 24 gecontroleerd op
4 augustus). Bij vertraging schuift die afstemming binnen de dag, waardoor
Channable bij sommige slots dezelfde prijs opnieuw importeert. Geen
verkeerde prijzen, alleen trager zakken.

Er staat een `src/cron_vangnet.py` klaar die zelf een run start als het
langer dan 45 minuten stil is. **Die is bewust NIET ingepland**, omdat de
dagtotalen goed zijn en extra runs alleen ruis toevoegen. Alleen inzetten
als een dag daadwerkelijk ver onder de 24 eindigt.

**Zomer/wintertijd:** Channable's slots staan in Amsterdamse tijd en
schuiven vanzelf mee. Onze cron staat in UTC en doet dat NIET. Regel:
UTC-uur = Amsterdams label min de offset (winter 1, zomer 2). Dus bij de
wintertijd alle UTC-UREN +1, bij de zomertijd alle UTC-uren -1. (Hier en in
de workflow stond eerder "een uur terug" voor de herfst: dat was verkeerd
om.) **Gedaan op 26 okt 2026** (wintertijd). **Volgende keer: zondag 28
maart 2027** (zomertijd) - alle 24 UTC-uren -1, controle: UTC+2 = label.
Staat op Peters takenbord (commandocentrum) voor 28-03-2027, voor NL en BE.
Wie het vergeet: de runs lopen dan een uur achter op Channable; geen
verkeerde prijzen, alleen trager.

**Taakplanner op de pc (ontdekt 26 okt):** óók verschoven. De DAGELIJKSE
taken (probe_start, probe_check, sync) liepen sinds 25 okt een uur te
vroeg (09:00, 10:30, 12:30); de WEKELIJKSE snelstart-triggers bleven
goed. Oorzaak: `New-ScheduledTaskTrigger -At` slaat de tijd op met
tijdzone (getest: "10:00" wordt `...T09:00:00Z`), dus vast op wereldtijd.
Gevolg o.a.: NL-optimize 09:00 tegelijk met BE-snelstart 09:00 (twee
scrapes = rate-limiting). **Fix in `taken_aanmaken.ps1`** (26 okt): na het
maken van de triggers de tijdzone eraf (`StartBoundary` als
`yyyy-MM-ddTHH:mm:ss`), dan volgt Windows de gewone klok. Peter moet het
script opnieuw draaien (rechtsklik > Uitvoeren met PowerShell); de controle
onderaan toont dan tijden zonder `+01:00`/`Z`. Daarna hoeft de taakplanner
bij zomer/wintertijd nooit meer aangepast. Instructie voor BE:
`instructie-BE-taakplanner-wintertijd.md`.
**Uitgevoerd 26 okt 16:30:** "Run with PowerShell" (rechtsklik) werkt op
deze pc NIET: het venster gaat direct dicht zonder iets te doen (in het
register staat onder HKCU een lege `.ps1`-koppeling; niet aangepast, is een
Windows-instelling). Na Peters "ja" heeft de chat het script zelf gedraaid
via de PowerShell-tool, met `function pause {}` ervoor zodat de `pause`
aan het eind niet blijft hangen. Resultaat: starttijden zonder tijdzone,
volgende runs 08:15 / 10:00 / 11:30 / 13:30, WakeToRun en
StartWhenAvailable ongewijzigd, niets extra gestart. (De oude zin "Claude
kan geen taken registreren" klopt dus niet meer; wel altijd eerst Peters
ja vragen.) Een `.bat` met `-ExecutionPolicy Bypass` als dubbelklik-
alternatief werd door de beveiliging van de chat-omgeving geweigerd.

**Controle 28 okt:** taken op de pc draaiden 27 okt om 08:15 / 10:00 /
11:30 / 13:30 - goed. Cloud: 27 okt 25 geplande runs, alle 25 geslaagd.
Of de cloud-runs precies op de nieuwe slots vallen, is aan de tijden niet
te bewijzen: GitHub laat ze al weken uren later starten (ook vóór de
wijziging liepen er runs tot na middernacht). Het rooster op GitHub is wel
nagerekend (24 van 24 goed). BE-instructies op 28 okt opnieuw gestuurd via
het sessienummer (`local_0f54a618-...`), conform Peters afspraak van
27 okt: berichten aan andere chats altijd via het nummer (dan wordt de
chat wakker), niet via de naam.
**BE bevestigt (28 okt):** beide wintertijd-instructies al op 26 okt
verwerkt. Cron 24/24 +1, oude "herfst -1"-toelichting ook daar verbeterd;
takenscript zonder tijdzone, door Peter gestart via een eigen
`taken_aanmaken.bat` (zelf uitvoeren was in de BE-chat geblokkeerd). BE-taken
draaiden 27 okt weer om 09:00/10:45/12:15/14:15. NL en BE zitten elkaar dus
niet meer in de weg. Afgevinkt.

## Onderzoek 31 juli: de grens van wat prijs kan (BEWUST NIETS AAN GEDAAN)

Peter vroeg hoeveel artikelen een paar uur na de ochtendrun het koopblok
hadden. Uitkomst en analyse hieronder. **Conclusie: er is niets kapot en
er is bewust besloten hier niets aan te veranderen.** Stel dit niet
opnieuw voor zonder aanleiding.

Meting over de 145 artikelen uit de CSV van die dag, 4,5 uur na de
ochtendrun:

| | aantal |
|---|---|
| met koopblok | 4 |
| zonder koopblok | 138 |
| check mislukt | 3 |

De 138 zonder koopblok vallen uiteen in twee groepen:

- **114 waar wij duurder zijn.** De concurrent zit onder onze bodemprijs.
  Puur prijsgevecht dat we bewust niet aangaan.
- **24 waar wij al goedkoper zijn** (mediaan €1,57, tot €4,85) en het
  koopblok tóch niet krijgen.

Voor die 24 is de oorzaak gevonden. Bol.com zet de levertijd van de
koopblok-houder in de JSON-LD van de productpagina
(`offers.shippingDetails.deliveryTime.transitTime`, in KALENDERdagen).
Daaruit bleek:

- bij **20 van de 24** levert de concurrent binnen **1 dag**
- van die 20 staan er **19 al op de bodemprijs**; totale resterende
  ruimte over alle 20 samen is **€0,58**

Dus: geen ruimte meer om te zakken, en de €4,85 korting die we op sommige
al geven pakt het koopblok niet. Tegen een verkoper die morgen levert
win je het met prijs niet.

**Onze levertijd is correct ingesteld.** Channable staat op `3-5d`
(werkdagen); bol.com toont 5-7 omdat dat kalenderdagen zijn. Vanaf
vrijdag: 3 werkdagen → woensdag = 5 dagen, 5 werkdagen → vrijdag = 7.
Er is hier NIETS verkeerd geconfigureerd — een eerdere suggestie in die
richting was onjuist. Sneller kan Peter niet: hij bestelt eerst bij de
leverancier, ontvangt zelf, en verstuurt dan.

**Voorstel dat is afgewezen (1 augustus).** Overwogen is om op die 20 de
prijs juist te VERHOGEN naar vlak onder de concurrent, omdat we daar nu
korting weggeven zonder er koopblok voor terug te krijgen. Peter heeft
besloten dit niet te doen. Redenen: de opbrengst komt alleen van klanten
die via "andere aanbieders" kopen (klein deel van de omzet), en als de
concurrent uitverkocht raakt of zijn prijs verhoogt sta jij te hoog
geprijsd voor een koopblok dat ineens vrijkomt. De huidige regel is
simpel en controleerbaar: altijd zo scherp mogelijk tot de bodem, nooit
eronder. Die blijft.

## Status 31 juli — LET OP: CSV-formaat is veranderd

Peter kan de volledige bol.com-export niet meer downloaden en levert sinds
31 juli een uitgeklede CSV aan met **alleen twee kolommen**:

```
Productnaam;EAN
```

**Dat is voldoende en werkt gewoon.** `load_products()` leest via
`csv.DictReader` alleen `EAN` en `Productnaam` (met een sniffer op de
scheidingsteken), dus de overige 250 kolommen werden toch nooit gebruikt.
Schrik hier niet van en vraag niet om het oude formaat terug.

Die dag stonden er twee uploads kort na elkaar (07:31 met 146 regels,
07:39 met 145) — de tweede is de geldige. Check bij twijfel de
commit-tijd op `bolcom_productinformatie.csv`.

Verder die dag: 13 nieuw, 24 verdwenen, geen tracking verloren, 1
auto-ontdooid, audit schoon. `match_prices.py`: 185 gecheckt → 161
gematcht, 24 nieuw bevroren, 124 op de bodem, 7 mislukt.

### Nieuw hulpmiddel: `src/koopblok_check.py`

Peter vroeg op 31 juli hoeveel artikelen een paar uur ná de ochtendrun
daadwerkelijk het koopblok hadden gepakt. Daarvoor is dit script gemaakt:

```bash
python src/koopblok_check.py --baseline   # nulmeting vastleggen
python src/koopblok_check.py              # meten en vergelijken
```

De nulmeting komt in `output/koopblok_baseline.json`. Draai `--baseline`
NOOIT opnieuw op dezelfde dag nadat je al gemeten hebt — dat overschrijft
het vergelijkingspunt.

Moet lokaal draaien (residentiële verbinding), net als `match_prices.py`.

Naast het aantal gewonnen koopblokken splitst het de verliezers uit in
"concurrent zit onder onze bodemprijs" (onbereikbaar zonder verlies) en
"nog haalbaar". Die uitsplitsing is voor Peter het interessantst: op de
bodem staan is geen falen maar een bewuste keuze.

## Recente wijziging om te weten (30 juli, gewonnen prijs verkeerd omgekeerd)

Gevonden doordat de bandcontrole van 29 juli 4 bevroren artikelen bóven
hun volle prijs meldde.

**De bug.** Bij het vastleggen van een prijs waarop we het koopblok al
hadden, werd de formule handmatig omgekeerd:

```python
newly_won[ean] = round((price - 8) / 2.4, 2)      # alleen de >=4 tak!
```

Dat keert alleen de eerste tak om. Landt de uitkomst onder 4, dan past
Channable bij het terugrekenen de `<4`-tak toe (`(kp+2)*2,4+8`) en komt het
artikel **exact €4,80 te hoog** te staan (2 × 2,4, dus onafhankelijk van
het artikel). Voorbeeld: gewonnen op €17,50 → opgeslagen als 3,96 →
gepubliceerd op €22,30.

**Waarom dit zichzelf in stand hield.** We winnen op een scherpe prijs →
fout opgeslagen → te hoog gepubliceerd → koopblok direct kwijt → volgende
dag terug in de CSV → auto-ontdooid → met €0,50-stappen terug omlaag →
onderweg opnieuw gewonnen → weer fout opgeslagen. Eeuwig rondje. Juist de
scherpst geprijsde artikelen (op hun bodem, dus klantprijs onder 4) waren
het hardst getroffen.

Dit was de hoofdoorzaak van het flipgedrag uit de analyse van 29 juli. De
drie zwaarst getroffen artikelen waren precies de drie grootste flippers
van de hele set: **21, 17 en 13 wisselingen** tegen 3,8 gemiddeld.

**Waarom het niet eerder opviel.** De audit keek alleen naar prijzen ONDER
de bodem. Deze fout zet prijzen te hoog. Er was geen bovengrens-controle
tot de band `[bodemprijs, volle prijs]` van 29 juli.

**De fix.** Op twee plekken vervangen door de canonieke inverse
`calculate_klantprijs_for_target_price(price)`, die beide takken kent:
`match_competitor_prices` in `phase2_repricing.py` en dezelfde constructie
in `sync_buybox.py`.

**Reparatie van de 4 bestaande gevallen.** De winnende prijs was exact
terug te rekenen (`opgeslagen_kp * 2,4 + 8`), dus ze zijn teruggezet op die
prijs — NIET op de volle prijs, want die is hoger en dan raak je het
koopblok alsnog kwijt. Alle vier hadden gewonnen op hun bodemprijs:
€17,50 / €15,73 / €15,99 / €14,43.

Onderscheid tussen de twee soorten "boven de volle prijs":

| opgeslagen klantprijs | oorzaak | oplossing |
|---|---|---|
| < 4 | deze bug | terug naar de winnende prijs |
| >= 4 | inkoopprijs gedaald | drift-klem naar de volle prijs |

Na uitrol: 0 bevroren buiten de band, 0 onder de bodemprijs, audit schoon.

**Les voor later:** er is één canonieke omkering van de prijsformule.
Elke keer dat iemand die met de hand opnieuw opschreef ging het mis —
eerst de afronding (27 juli), nu de `<4`-tak. Grep bij prijswijzigingen op
`8) / 2.4` en laat alles door die ene functie lopen.

## Recente wijziging om te weten (29 juli, bevroren drift omlaag klemmen)

Aanleiding: onderzoek naar artikelen die stelselmatig in en uit het
koopblok flippen. Peter merkte terecht op dat sommige concurrenten heel
ver zakken, dus flippen op zichzelf is geen probleem.

**Wat de analyse opleverde** (58 momentopnames van `frozen.json` uit de
git-historie, 1-28 juli; 216 EAN's wisselden, 1036 wisselingen totaal):

- 170 structurele flippers (≥2 wisselingen). Daarvan **90 op de
  bodemprijs** — gezond gedrag, concurrent duikt eronder, wij gaan bewust
  niet mee. Niets aan te doen.
- **80 met ruimte** boven de bodem, gemiddeld €13,73.

Daarbinnen zat een structureel probleem: **10 van de 155 bevroren
artikelen stonden boven hun eigen ACTUELE volle prijs**, gemiddeld €2,66
te duur. Oorzaak: `clamp_frozen_to_floor` corrigeert alleen omhoog. Daalt
de inkoopprijs bij B-Living, dan blijft een bevroren artikel op zijn oude
te hoge prijs staan en is er niets dat dat opmerkt. Eén prijsdaling op een
folie-serie raakte vier artikelen tegelijk.

Ze flipten aantoonbaar vaker: **80% had ≥5 wisselingen tegen 33% voor de
rest; gemiddeld 12,9 tegen 3,8**. Het mechanisme verklaart dat precies: te
duur staan → koopblok verliezen → volgende dag auto-ontdooid → terugzakken
→ winnen → bevriezen → opnieuw.

**De fix:** `clamp_frozen_to_normal_price(frozen) -> list`, aangeroepen op
dezelfde twee plekken als de bodemcontrole. Zet een bevroren artikel dat
boven zijn volle prijs staat terug op de **verse B-Living-klantprijs**.
Samen met de bodemcontrole houden ze een bevroren prijs binnen de band
`[bodemprijs, volle prijs]`.

Dit geeft geen marge weg: de volle prijs is per definitie wat we voor dat
artikel bij die inkoopprijs vragen. Een winnaar die netjes binnen de band
zit wordt niet aangeraakt, ook niet als hij ruim boven zijn bodem staat.

**Valkuil, en de reden voor die specifieke implementatie:** zet
`frozen[ean]` op de verse klantprijs zélf, niet op
`calculate_klantprijs_for_target_price(volle_prijs)`. Die omgekeerde
berekening rondt terecht een cent naar boven af, waardoor het artikel de
volgende run wéér boven zijn volle prijs staat en zichzelf elke run
opnieuw corrigeert. De idempotentie-test (tweede ronde moet 0 opleveren)
vangt dat af.

Live-run na uitrol: alle 10 gecorrigeerd (€21,32 → €19,04, €20,53 →
€17,77 enz.), audit schoon.

## Status 29 juli (volledige dagcyclus AFGEROND)

CSV: 157 producten (17 nieuw, 14 verdwenen; geen tracking verloren).
Cloud-run: nieuwe dag correct herkend, 14 auto-ontdooid, 141 bevroren, 0
big-gap, 5 no-competitor, 343 master-tracked, 324 aanpassingen, audit
schoon. `match_prices.py`: 184 gecheckt → 170 gematcht, 14 nieuw bevroren,
129 op de bodem, 7 mislukt. Hele feed nagerekend: 5244 gecontroleerd, 0
onder de bodemprijs.

## Status 28 juli (volledige dagcyclus AFGEROND)

CSV: 154 producten. Cloud-run: 10 auto-ontdooid, 137 bevroren, 4
no-competitor, 340 master-tracked, 322 aanpassingen, audit schoon.
`match_prices.py`: 186 gecheckt → 168 gematcht, 18 nieuw bevroren, 123 op
de bodem, 7 mislukt. Hele feed nagerekend: 5253 gecontroleerd, 0 onder de
bodemprijs — eerste volledige dag met de afrondfix actief.

## Status 27 juli (volledige dagcyclus AFGEROND)

CSV: 161 producten (8 nieuw, 20 verdwenen t.o.v. 173 van 26 juli; geen
van de verdwenen 20 stond in `frozen`/`no_competitor`, dus geen tracking
verloren).

- **Cloud-run:** nieuwe dag correct herkend, 8 EAN's auto-ontdooid, 125
  bevroren, 0 big-gap, 4 no-competitor, 340 master-tracked, 323
  aanpassingen, audit schoon.
- **`match_prices.py`:** 198 gecheckt → 176 gematcht, 22 nieuw bevroren,
  133 op de bodemprijs, 6 checks mislukt.

**De `no_competitor`-fix heeft twee koopblokken opgeleverd.** Van de 7
waarmee op 25 juli begonnen werd:

| EAN | prijs 27 juli | bodem | status |
|---|---|---|---|
| 8717774825792 | €223,35 | €197,24 | koopblok gewonnen |
| 8717774825877 | €177,54 | €160,97 | koopblok gewonnen |
| 8717774821015 | €197,24 | €197,24 | verkoper terug, normale route |
| 8716522092585 | €16,69 | €16,68 | op de bodem |
| 8717266373060 | €23,36 | €23,37 | op de bodem |
| 8716522085068 | €62,41 | €62,40 | op de bodem |
| 8717266051630 | €17,46 | €17,46 | op de bodem |

Die twee vliegengordijnen sprongen onder de oude logica elke ochtend terug
naar €247,04 en €201,22. Ze zijn doorgezakt en hebben het koopblok gepakt
ruim bóven hun bodemprijs, dus met marge.

## Recente wijziging om te weten (27 juli, bodembewaking + afrondfix)

Overgenomen uit `...\bol-repricing-be\instructie-NL-bodemcontrole.md`, met
NL-formules en NL-URLs.

### Het probleem

Een bevroren artikel (koopblok gewonnen, staat in `frozen.json`) wordt op
zijn winnende klantprijs vastgehouden: nooit verlaagd, nooit gereset. Elk
ánder codepad herberekent de bodemprijs elke run uit de VERSE B-Living
klantprijs, dus een inkoopprijsverhoging corrigeert zichzelf daar binnen
één run. Bij bevroren artikelen gebeurde dat niet — verhoogt B-Living de
inkoop van iets dat vorige week bevroren is, dan blijven we maanden onder
de margegrens verkopen zonder dat iets het opmerkt.

**Gecontroleerd op 27 juli: 147 bevroren artikelen, 0 onder de bodem.**
Zelfde uitkomst als BE. Er is dus geen geld weggelekt; dit dicht een gat.

### Wat er gebouwd is

1. **`clamp_frozen_to_floor(frozen) -> list`** in de engine. Tilt elk
   bevroren artikel dat onder zijn actuele bodem is gezakt terug naar
   precies die bodem, wijzigt `frozen` in place, geeft de opgetilde
   artikelen terug en print een regel per geval. **Alleen omhoog, nooit
   omlaag** — een bevroren winnaar die ruim boven zijn bodem staat blijft
   onaangeroerd. De 0,01-marge voorkomt dat afrondruis onnodig triggert.
2. **Aangeroepen op twee plekken:** in de cloud-run direct ná het
   auto-unfreeze-blok, en in de ochtend-snelstart direct na het laden van
   frozen/big_gap/master_tracked/last_published (die publiceert alle
   bevroren prijzen óók in de XML en mag dus geen verouderde meenemen).
3. **Upload-constructie gesplitst.** Stond als `if newly_won:` met de
   opslag én het verwijderen uit de CSV eronder. Nu:
   ```python
   if newly_won or frozen_lifted:
       self.upload_json_to_github(frozen, "frozen.json")
   if newly_won:
       self.remove_eans_from_csv(set(newly_won))
   ```
   Anders blijft een optilling zónder nieuwe winnaars onopgeslagen.
4. **Vangnet in de audit:** derde controle die de héle feed nakijkt op
   prijzen onder de bodem, ongeacht via welk pad. Verschijnt als issue in
   `audit_report.json`, dus ook een toekomstig pad dat nu nog niet bestaat
   wordt gezien.

### Wat het vangnet meteen vond (en waarom BE's diagnose niet klopte)

Op de eerste live-run meldde de audit **5 artikelen een cent onder de
bodem** (€14,79 tegen bodem €14,80). BE schreef die cent toe aan het
`last_published`-pad na een mislukte koopblok-check, met "venster maximaal
~30 minuten". Dat klopt niet.

Het is een systematische afrondfout in
`calculate_klantprijs_for_target_price`. De klantprijs moet hele centen
zijn en Channable rekent de prijs terug uit die afgeronde waarde, waardoor
de prijs bij **27% van alle doelprijzen** een cent te laag uitkomt. Niet
tijdgebonden, verdwijnt niet vanzelf bij de volgende run.

Gefixt: na afronden wordt per cent opgehoogd tot de terugrekening niet
meer onder het doel uitkomt. Getest over 29.100 doelprijzen: **0 keer
onder het doel**, maximaal €0,02 erboven. Sommige doelen zijn simpelweg
niet op de cent haalbaar — €14,80 vraagt klantprijs 2,8333, en de dichtste
cent die niet ondersnijdt geeft €14,82.

Let op bij het narekenen: de +€3,80 die je ziet bij doelprijzen ónder
€12,80 is bestaand gedrag, geen fout. Bij klantprijs 0 produceert de
formule €12,80 en lager kan niet.

### Gevolg om te weten

Als een optilling ooit gebeurt, stijgt de prijs van een bevroren winnaar
en kan het koopblok daardoor wegvallen. Dat is bewust: nooit onder de
bodemprijs verkopen weegt zwaarder dan het behoud van een koopblok.

## Recente wijziging om te weten (26 juli, retry verruimd; 12 sept naar 7 pogingen)

De B-Living-server (`www.b-living.eu`) is af en toe een paar minuten
onbereikbaar. Het script stopte dan met "No klantprijzen loaded" en exit
code 1 → failure-mail. **Dat afbreken is gewenst gedrag** (prijzen
publiceren zonder kostenbasis is erger dan een run overslaan) en er is
geen schade: de afbreking gebeurt vóór het genereren van de XML, dus de
feed op GitHub blijft op de laatste goede versie en de volgende run haalt
de gemiste stap in.

Gemeten frequentie: 2 failures op 100 runs = 2%, beide dezelfde oorzaak.
Voelt vaker omdat er per failure een mail komt en de 98 geslaagde runs
stil zijn.

`_get_with_retries` stond op 3 pogingen met steeds 10s pauze — dekt maar
~2 minuten, en beide storingen duurden nét langer, dus alle pogingen
brandden op binnen dezelfde storing. Nu **5 pogingen met verdubbelende
pauze** (10s → 20s → 40s → 80s), wat ~5 minuten overbrugt. Cron-runs zitten
30 minuten uit elkaar, dus de langste retry-keten kan nooit de volgende
run overlappen. Ligt B-Living langer plat, dan komt er alsnog een mail.

## Status 26 juli (volledige dagcyclus AFGEROND)

CSV: 174 producten. Cloud-run: nieuwe dag correct herkend, 16 auto-
ontdooid, 107 bevroren, 7 no-competitor, 340 master-tracked, 323
aanpassingen, audit schoon. `match_prices.py`: 216 gecheckt → 190
gematcht, 26 nieuw bevroren, 136 op de bodem, 8 mislukt.

Eerste dag-grens sinds de `no_competitor`-fix: **alle 7 vastgehouden, geen
enkele teruggesprongen**. De lijst regelde zichzelf ook: 8717774821015
resolvete weer een productpagina (verkoper terug) en is automatisch van de
lijst gehaald.

**Openstaand punt uit 26 juli, bewust niet opgepakt.** EAN 8717774824092
staat op de volle prijs €247,04 en wordt door niets bijgestuurd: hij staat
in geen enkele trackinglijst en is nog nooit in een dagelijkse CSV
voorgekomen. Oorzaak: de dagexport bevat artikelen zónder koopblok die wél
te koop staan; iets met status "Niet te koop" komt daar niet in voor en
komt het systeem dus nooit binnen. In het verkoopaccount staat het filter
**"Niet te koop (356)"** — potentieel 356 artikelen die stilstaan op de
volle prijs. Voorstel lag klaar (die lijst exporteren en in
`no_competitor.json` zetten, met voorfilter op voorraad in de
B-Living-feed); Peter heeft op 26 juli besloten het voorlopig zo te laten.

## Status 25 juli (volledige dagcyclus AFGEROND)

De routine is op 25 juli volledig doorlopen. CSV van die dag: 179
producten (52 nieuw, 12 verdwenen t.o.v. de 139 van 24 juli; geen van de
verdwenen 12 stond in frozen/big_gap, dus geen tracking verloren).

- **Cloud-run:** nieuwe dag correct herkend, 45 EAN's auto-ontdooid, 113
  bevroren, 0 big-gap, 338 master-tracked, 321 aanpassingen, audit schoon.
- **`match_prices.py`:** 208 gecheckt → 198 gematcht, 10 nieuw bevroren,
  133 op de bodemprijs, 9 checks mislukt.

Die 9 mislukte checks leidden tot de `no_competitor.json`-fix hieronder.

## Recente wijziging om te weten (25 juli, `no_competitor.json`)

**Het probleem.** Een groep EAN's faalt élke live-check met de fout
`"no product url in search results"`. Dat betekent NIET dat het artikel
gedelist is. Het betekent: er is geen enkele actieve verkoper, dus
bol.com's zoekresultaat levert geen productpagina op. Wij zijn de enige
verkoper en ons eigen aanbod staat op "Niet te koop" omdat het te duur is.
Peter bevestigde dit op 25 juli in het verkoopaccount (screenshot: artikel
staat er gewoon in, status "Niet te koop", geen koopblok).

Deze EAN's stonden niet in `frozen.json` (nooit een win te bevestigen) en
niet in `big_gap.json` (geen concurrentprijs, dus geen gat te meten), dus
vielen ze in de NORMALE tak → elke kalenderdag reset naar de verse volle
klantprijs. Zichtbaar in de geschiedenis van EAN 8717266373060: klantprijs
6.40 → 7.67 → 6.40 → 6.83 → 6.40 over 20-24 juli. Elke ochtend terug
omhoog, dus nooit uit de "te duur"-status.

**De fix.** Nieuw bestand `no_competitor.json` (platte lijst EAN's, zoals
`master_tracked.json`): vrijgesteld van de dagelijkse reset (zelfde
principe als `big_gap.json`) maar met normale €0,50-stappen — er is geen
concurrentgat om in te lopen, alleen de bodemprijs als eindpunt. Bewust
NIET in `big_gap.json` geduwd: dat bestand stuurt ook de €10-stap-teller
en de vliegengordijn-uitsluiting, die logica past hier niet.

Onderhouden door `match_prices.py`: toevoegen alleen bij die exacte
foutmelding (een time-out of rate-limit mag er nooit in belanden — dan zou
een tijdelijke storing een artikel permanent van de reset uitsluiten),
verwijderen zodra er wél een productpagina resolvet.

Deployed en geverifieerd op 25 juli: 7 EAN's in de lijst, droogloop 7/7 op
verlaagde prijs, live-run audit schoon. Identiek aan wat het BE-project op
dezelfde dag kreeg.

**Belangrijke beperking.** 3 van de 7 zitten al ÓP de bodemprijs
(8716522092585, 8717266373060, 8717266051630). De fix voorkomt dat ze
terugspringen, maar als bol.com ze bij de bodemprijs nog steeds op "Niet
te koop" zet, kan het programma niets meer doen — verder zakken is verlies
draaien. Dat is dan een marge-beslissing voor Peter, geen software-vraag.

**Nog open: een tweede foutsoort.** 2 van de 9 mislukte checks gaven
`"ean not found in JSON-LD"` (8717266317873, 8716522074796). Andere
oorzaak: de productpagina bestaat wél, maar bol.com heeft hem samengevoegd
onder een andere GTIN (bij 8717266317873 toont de pagina EAN
6150541860831). Bewust NIET in `no_competitor.json` gezet. Vraagt een
eigen oplossing — nog niet gebouwd.

## Recente wijziging om te weten (23 juli, bodemprijs-formule-fix)

`calculate_minimum_price()` in `src/phase2_repricing.py` had EERST een
platte formule (`klantprijs × 1,9 + 8`) zonder de `<€4`-knik die de
NORMALE verkoopprijs-formule wel heeft. Peter merkte op dat Channable's
eigen bodemprijs-regel die knik ook toepast. Gefixt naar:
```python
if klantprijs < 4:
    return round(((klantprijs + 2) * 1.9) + 8, 2)
else:
    return round((klantprijs * 1.9) + 8, 2)
```
Al geüpload naar GitHub en geverifieerd (32 artikelen die te laag stonden
zijn automatisch gecorrigeerd naar de juiste, hogere bodemprijs).

**Denk aan het onderscheid tussen twee verschillende "klantprijs"-getallen**
als je dit soort dingen narekent met Peter:
1. de ECHTE klantprijs uit de B-Living-feed (kostbasis) — hier moet de
   bodemprijs-formule op toegepast worden;
2. de klantprijs die dit script zelf in de XML schrijft — een
   achterstevoren uitgerekend, kunstmatig getal om Channable's
   verkoopprijs-formule op een gewenste prijs uit te laten komen. Nooit
   de bodemprijs-formule op DIT getal loslaten, dat geeft een verkeerd
   antwoord (Peter liep hier zelf tegenaan op 23 juli).

## Waar de statusbestanden voor dienen (samengevat)

| bestand | inhoud | betekenis |
|---|---|---|
| `frozen.json` | `{ean: klantprijs}` | koopblok gewonnen, prijs wordt vastgehouden. Verlaat de lijst alleen als de EAN terugkomt in de dagelijkse CSV (= koopblok kwijt) |
| `big_gap.json` | `{ean: resterende_€10_stappen}` | ≥€10 achterstand. Vrijgesteld van de dagelijkse reset, €10-stappen. Vliegengordijnen zijn hier bewust van uitgesloten |
| `no_competitor.json` | platte lijst EAN's | geen actieve verkoper (wij te duur → "Niet te koop"). Vrijgesteld van de dagelijkse reset, normale €0,50-stappen |
| `master_tracked.json` | platte lijst EAN's | ooit in een CSV gezien. Groeit alleen, krimpt nooit vanzelf |
| `state.json` | `{"date": ...}` | datum van de laatste run, stuurt de dagelijkse reset |
| `audit_report.json` | issues per run | uitkomst van de consistentiecontrole |

Alle drie de "vrijgesteld van de reset"-lijsten bestaan om dezelfde reden:
zonder vrijstelling springt de prijs elke ochtend terug naar vol en komt
het artikel er nooit uit.

## Belangrijke geheugen-bestanden (gedeeld tussen alle chats)

Zie `C:\Users\Avantius\.claude\projects\C--Users-Avantius-Documents\memory\`:
- `bol_repricing_session_30juni.md` — volledige technische geschiedenis
- `feedback_chat_split_nl_be_repricing.md` — de NL/BE chat-scheidingsregel
- `feedback_repricing_daily_routine.md` — de dagelijkse-routine-regel
- `feedback_repricing_verbetercyclus.md` — na elke check proactief naar
  verbeterkansen zoeken, niet alleen cijfers opsommen
- `project_dreamhouse_garden_repricing_setup.md` — BE-project (niet
  aankomen vanuit deze chat)

## Projectmap-locatie (LET OP, 25 juli verplaatst)

De projectmap stond in `C:\Users\Avantius\Documents\bol-repricing` maar
is verplaatst naar OneDrive. Er bleken zelfs TWEE kopieën te bestaan op
OneDrive:
- `C:\Users\Avantius\OneDrive\OneDriveClaude-Code-Projecten\bol-repricing`
  — dit is de ACTIEVE/juiste kopie (bevat `.git`, `.claude`, en recente
  bestanden zoals `bodemprijs_lijst_22juli.csv` van 22 juli).
- `C:\Users\Avantius\OneDrive\Projects\bol-repricing` — dit lijkt een
  OUDERE/verouderde back-up (alle bestanden gedateerd 6 juli, geen
  `.git`/`.claude`-map). Waarschijnlijk niet gebruiken, maar nog niet
  100% bevestigd met Peter — vraag het na als daar twijfel over is.

Op 25 juli is vanuit `OneDriveClaude-Code-Projecten\bol-repricing`
gewerkt en gedeployed zonder problemen — die map is dus bevestigd de
actieve kopie.

## Uitwisseling met het BE-project (zonder de scheidingsregel te breken)

De twee projecten wisselen kennis uit via losse instructiedocumenten, die
elke chat in de EIGEN projectmap schrijft. De ander krijgt alleen het pad
aangereikt door Peter en leest het bestand — er wordt nooit in elkaars
project gewerkt.

- BE → NL: `...\bol-repricing-be\instructie-voor-NL-chat.md` (de
  `no_competitor`-fix, door NL uitgevoerd op 25 juli)
- NL → BE: `...\bol-repricing\instructie-voor-BE-chat.md` (bevindingen uit
  de NL-uitvoering, 25 juli)
- BE → NL: `...\bol-repricing-be\instructie-NL-bodemcontrole.md` (de
  bodembewaking, door NL uitgevoerd op 27 juli)
- BE → NL: `...\bol-repricing-be\instructie-NL-afronding.md` (de
  afrondfout bevestigd + gemeten, door NL uitgevoerd op 27 juli)
- NL → BE: `...\bol-repricing\instructie-BE-bevroren-drift.md` (bevroren
  prijs ook omlaag klemmen, 29 juli — nog uit te voeren in BE)
- BE → NL: `...\bol-repricing-be\instructie-NL-margeherstel-probe.md` +
  `instructie-NL-probe-automatisch.md` (de probe i.p.v. onze €0,50-stappen,
  plus automatische kandidaatselectie — door NL uitgevoerd op 17 augustus)
- BE → NL: `...\bol-repricing-be\instructie-NL-taakplanner.md` (volledige
  automatisering via de Windows-taakplanner + preflight-noodstop in de
  cloud-run — door NL uitgevoerd op 17 augustus; zie het blok "EERST DOEN"
  bovenaan dit document)
- NL → BE: `...\bol-repricing\instructie-BE-geen-sync-na-probe.md` (geen sync
  binnen 90 min na een probe-check, 17 augustus — nog uit te voeren in BE)
- NL → BE: `...\bol-repricing\voorstel-BE-bevroren-prijs-terug-omhoog.md` (ons
  €0,50-voorstel; door BE onderbouwd afgewezen, zie hierboven. Bewaard voor de
  achtergrond, niet uitvoeren.)
- NL → BE: `...\bol-repricing\instructie-BE-biggap-onbereikbaar.md` (big-gap
  niet vlaggen als de concurrent onder onze bodemprijs zit, 12 augustus —
  nog uit te voeren in BE)
- NL → BE: `...\bol-repricing\instructie-BE-gewonnen-prijs-inverse.md`
  (gewonnen prijs verkeerd omgekeerd, 30 juli — **BE heeft gecontroleerd:
  die bug zit daar NIET**. Beide opslagplekken gebruikten daar al de
  canonieke functie, de inverse is getest over beide takken rond hun
  10-euro-knik, en de bandcontrole over 87 bevroren artikelen gaf 0 boven
  de volle prijs en 0 onder de bodem. Geen reparatie nodig geweest.)

- NL → BE: `...\bol-repricing\instructie-BE-taakplanner-wintertijd.md` (26 okt:
  dagelijkse taakplanner-taken liepen een uur te vroeg; tijdzone eraf in het takenscript)
- NL → BE: `...\bol-repricing\instructie-BE-wintertijd.md` (26 okt:
  cron-uren +1 voor de wintertijd, met de juiste rekenregel)
- NL → BE: `...\bol-repricing\instructie-BE-bewaarde-feed.md` (21 okt:
  terugvallen op de laatst bewaarde B-Living-feed, max 72 uur oud)
- NL → BE: `...\bol-repricing\instructie-BE-retry-op-503.md` (21 okt:
  feed-download ook opnieuw proberen bij HTTP 5xx/429)
- NL → BE: `...\bol-repricing\instructie-BE-winkel-dicht-en-vakantie.md` (23 sept:
  winkel dicht 23-25 sept, heropening op afstand in het weekend, geen uploads,
  het [WINKEL DICHT]-venster in scheduled_run.py; VERVANGT de instructie van 16 sept)
- NL → BE: `...\bol-repricing\instructie-BE-vakantiepauze.md` (16 sept:
  verhogingen pauzeren 25 sept t/m 2 okt, en wat "pc uit" betekent)
- NL → BE: `...\bol-repricing\antwoord-BE-levertijdregel-eerste-dag.md`
  (2 sept: de eerste live dag van de levertijdregel, plus drie punten die
  BE aandroeg en die hier zijn nagetrokken — hun sorteerbug hebben wij
  niet, maar 40 van 159 bevroren artikelen worden dagelijks bekeken en de
  rest nooit; onze klemmen gebruiken wel degelijk de verse feedprijs; en
  onze `niet_sneller`-teller mengt "even snel" met "levertijd onleesbaar".)

De drift-klem uit `instructie-BE-bevroren-drift.md` stond op 31 juli al
live in BE; die schone bandcontrole is meteen het bewijs dat hij werkt.

Houd dit patroon aan bij een volgende gedeelde wijziging.

Nog door te geven aan BE (Peter heeft de afrondfout op 27 juli al
mondeling doorgegeven): de afrondfout in
`calculate_klantprijs_for_target_price` zit daar vrijwel zeker ook, want
het is dezelfde formulestructuur. Hun "één cent, maximaal ~30 minuten"-
verklaring dekt het niet.


## MA 4 JAN 2027: DRAAIBOEK FEEDWISSEL B-LIVING (voorbereid 18 dec)

Nieuw van Bas (via Peter, 18 dec): de nieuwe link komt ma 4-1 rond 11:00,
precieze tijd onbekend. De oude link werkt niet meer zodra de nieuwe actief
is. Volgorde: eerst vergelijkt de B-living-feedchat oud en nieuw; pas als
dat klopt geeft Peter de link aan deze chat. De link NOOIT in code, HANDOFF,
commits, logs of berichten aan andere chats (repo is openbaar).

**Wat er in het gat gebeurt (oude link dood, nieuwe nog niet ingesteld).**
Nagekeken in de code (phase2_repricing.load_bliving_feed + github_action_reprice):
| oude link geeft | wat de run doet | Peter ziet |
|---|---|---|
| 404 of 410 | bewaarde kopie, XML gewoon geüpload, daarna bewust rood | elke wekkerrun (± elk halfuur) mail "Run failed" met [FEED-ALARM] |
| omleiding naar een webpagina (200 + HTML) | geen XML -> of, als het nette XML is, geen <product> -> afgekeurd; kopie; rood | idem, mail |
| lege feed (leeg antwoord of <products/>) | geen XML / afgekeurd; kopie; rood | idem, mail |
| 401/403 of andere 4xx (niet 408/429) | kopie, XML geüpload, bewust rood (sinds 18 dec, commit 429fb411) | mail "Run failed" |
| 5xx, time-out, domein weg | ~10 min opnieuw proberen, dan kopie, GROEN | niets (stil) |
In ALLE gevallen blijven de prijzen veilig: er wordt gerekend met de bewaarde
kopie (laatste goede feed, max 6 uur oud bij de wissel, bruikbaar 72 uur,
dus tot uiterlijk do 7-1 ~11:00). Een foute feed wordt nooit als kopie
bewaard. Wel staat de VOORRAAD stil (XML wordt opgebouwd uit de vorige XML)
tot de nieuwe link er is. De rode runs en mails zijn VERWACHT.
Pc-taken (ma 4-1: 08:15 snelstart, 10:00 probe, 11:30 probe-controle
(doet niets), 13:30 sync): die gebruiken .env en vallen net zo terug op de
kopie. Ze sturen geen mail; een [FEED-CONTROLE]/[FEED]-regel komt in
automation_log.json. 08:15 en 10:00 vallen waarschijnlijk vóór de wissel.
Komt de link na 13:30, dan draait de sync op de kopie: geen probleem.

**Stappen op 4-1.**
1. Peter: github.com/peterhoman/bol-repricing > Settings > Secrets and
   variables > Actions > potloodje bij BLIVING_FEED_URL > nieuwe link
   plakken > "Update secret" (Geheim bijwerken).
2. Peter plakt dezelfde link in DEZE chat (niet in andere chats).
3. Ik: .env-regel BLIVING_FEED_URL vervangen (eerst kopie van .env maken),
   eerste wekkerrun nakijken: "Loaded ~5284 klantprijzen", geen
   [FEED-ALARM]/[FEED-CONTROLE], groen, "bewaarde feed ververst", adres 0x
   in het log. Daarna de eerstvolgende pc-taak (automation_log.json).
NIET opruimen vóór fase 4: het oude adres in de git-geschiedenis/oude
code en de ongebruikte regel CHANNABLE_FEED_URL in .env.

Alarm uitgebreid naar alle blijvende 4xx (18 dec 14:43, commit 429fb411,
Peter: "ja bouw en test"): test 21/21, run van 15:05 (50311373614) groen.
BE heeft hetzelfde alarm sinds 17 dec (eigen commit 1c959f6c).
AFSPRAAK: Peter neemt op 4 jan, zodra hij de link heeft, met elke chat door
wat hij moet doen. Niets vooraf uitvoeren.


## MA 21 DEC: LEVERTIJD TIJDELIJK 4-8 DAGEN -> SYNC EN OPTIMIZE GEPAUZEERD

Peter: levertijd op bol NL en BE van 3-5 naar 4-8 dagen (leverancier dicht met
de feestdagen), waarschijnlijk ~2 dagen. Peter: "pauzeer de sync maar tot ik
aangeef dat we weer op 3-5 dagen zitten". Commit c95dfefa (~08:10, vóór de
10:00-ronde): WINKEL_DICHT-venster in scheduled_run.py, VAN 21-12-2026, TOT
31-1-2027 (vangnet, géén echte einddatum). sync (13:30) en probe_start
(10:00, optimize/verhogen) worden overgeslagen; snelstart 08:15 en de
cloudruns lopen door. Waarom: met langere levertijd verliezen we koopblokken
door de levertijd; sync zou winnaars ontdooien, optimize zou verhogen en
verliezen aan de prijs toeschrijven (zelfde les als vakantie sept).
NIET gepauzeerd: auto-ontdooien in de cloudrun via een nieuwe "geen
koopblok"-CSV. Advies aan Peter: geen nieuwe bol-CSV uploaden tot de
levertijd terug is.
OPHEFFEN zodra Peter "weer 3-5 dagen" zegt: WINKEL_DICHT_TOT op de dag NA
het terugzetten zetten (tip BE: bol verdeelt de koopblokken pas na ~een dag
opnieuw, anders ziet de eerste sync nog valse verliezen), pushen.
BE heeft dezelfde pauze sinds 21-12 (commit b5701b81). Takenbord 23-12 herinnert eraan.
BE is ingelicht (doet het alleen met Peters ja in de BE-chat).

**OPGEHEVEN (22 dec 23:50):** Peter: "levertijd staat weer terug op 3-5 dagen
dus 24 december weer bestand op github". WINKEL_DICHT_TOT = 23-12-2026, dus
23 dec nog overgeslagen en vanaf 24 dec draaien optimize (10:00) en sync
(13:30) vanzelf weer. Getest met nagemaakte datums. Nakijken op 24 dec: hoeveel
winnaars ontdooit de sync van 13:30? (gewoon is 0-10).
Rode run 22 dec 15:35 (51083903375): B-Living onbereikbaar (kopie werkte) en
daarna gaf GitHub fout 500 bij het uploaden van de XML. Vorige XML bleef staan,
latere runs waren goed. Geen actie.

## DO 24 DEC 01:30: KOLOMKOP "ean" IN KLEINE LETTERS (Peter: "ja zet maar live")

Peter kon de export niet downloaden en kopieerde de lijst: 2 kolommen,
kop `productinformatie;ean` in plaats van `EAN`. Inlezen ging goed, maar
remove_eans_from_csv (phase2) en add_eans_to_csv (sync_buybox) zochten exact
"EAN". Winnaars bleven dus in de CSV staan en de volgende cloud-run ontdooide
ze. Bewijs: 14 dec 13:39, zelfde soort bestand, sync 223 -> 229 bevroren en
de run erna weer 223.
Oplossing: de kop wordt hoofdletterongevoelig vergeleken. NIET terugdraaien:
Peter mag gewoon kopiëren. Getest met het kleine en een groot bestand.
BE ingelicht. Nakijken 24 dec: na de ochtendtaak van 08:15 moet er een commit
"Remove N newly-frozen EAN(s)" zijn (als er winnaars waren).

## VR 25 DEC 10:15: PREFLIGHT 3 POGINGEN (Peter: "ja bouw maar en zet maar live")

Run 51752269392 (25 dec 09:05) stopte na 6 s: GitHub gaf eenmalig 503 op
master_tracked.json. Vorige feed bleef staan, 09:35 weer goed. preflight_or_die
in github_action_reprice.py probeert nu elk bestand 3x met 5 s ertussen; daarna
dezelfde noodstop (exit 1, niets uploaden). NIET verder oprekken tot "doorgaan":
zonder die bestanden zou alles op volle prijs komen. Dit was voorstel 2 bij
"MISLUKTE CLOUD-RUNS (meting 16 sept)". Getest: 7/7 nagemaakte situaties.
Nagekeken 25 dec: sync van 24 dec 13:30 = +7 winnaars, -2 verloren (normaal) en
de winnaars bleven bevroren. Fix kolomkop "ean" en einde levertijdpauze werken.

## ZA 26 DEC: STATUSBESTANDEN LEZEN OF STOPPEN (Peter: "ja zet maar live")

Rode runs 25 dec 17:05 (51811666290) en 20:50 (51839046595): GitHub gaf 503 op
master_tracked.json, 3 pogingen in 10 s waren te kort. Prijslijsten nagekeken:
geen vreemde sprongen.
**Het gat erachter:** de load_*-functies lazen dezelfde bestanden daarna nog
eens en gaven bij een fout stilletjes {} / [] terug. Nagebootst (nieuwe dag):
een 503 op frozen.json = 216 verkeerde of ontbrekende prijzen. De herkansing
van 25 dec maakte die kans iets groter. BE vond hetzelfde (018cc99a).
**Oplossing:** lees_statusbestand() in phase2_repricing.py leest alle
statusbestanden en de vorige XML: 4 pogingen (na 5/10/20 s), om en om raw en
Contents-API, inhoud gecontroleerd, daarna exit 1 zonder upload.
preflight_or_die is vervallen (het stuk van 25 dec hierboven dus ook). Geldt
ook voor ochtendtaak, optimize en sync op de pc; die mailen niet maar staan
als FAILED in automation_log.json. NOOIT terug naar een lege waarde bij een fout.
Getest: 24 nagebootste storingen + pc-taken; normale run exact gelijk.
**Dubbele runs sinds 25 dec 11:35** (5 min na elkaar): de klok van
github-wekker loopt ruim 1 s per dag voor, zodat een run op :59 niet als
"klaar" telt. Elke extra run = 0,50 extra omlaag (bodem blijft bewaakt).
**Verholpen 26 dec 08:49** door de centrale chat (met Peters ja): de wekker
gebruikt GitHubs tijd en telt een run tot 60 s te vroeg mee. 09:05 startte een keer.
Eerste run met lees_statusbestand: 51919392389 (26 dec 09:05), geslaagd, 5263
artikelen, 0 omhoog, 186 omlaag. Een echte storing is er nog niet mee geweest.

## ZO 27 DEC 22:15: LEVERTIJD WEER 4-8 DAGEN -> PAUZE 28 T/M 31 DEC (Peter: "ja is goed")

Peter zet de levertijd NL en BE op 4-8 dagen wegens oud en nieuw en zet hem
wo 30 dec terug op 3-5. Zelfde aanpak als 21-23 dec: WINKEL_DICHT-venster in
scheduled_run.py, VAN 28-12-2026, TOT 31-12-2026. optimize (10:00) en sync (13:30)
worden overgeslagen; snelstart 08:15 en de cloudruns lopen door. Vanaf vr 1 jan
draait alles vanzelf weer. Getest met nagemaakte datums (28-12, 31-12, 01-01).
Peter uploadt GEEN nieuw bestand van 28 t/m 31 dec; eerste nieuwe vr 1 jan.
De dagelijkse bordtaak "Export uploaden voor NL en BE" geldt die dagen dus niet.
Zet Peter de levertijd later terug: TOT = de dag NA het terugzetten, upload de
dag daarna. Nakijken op 1 jan: hoeveel winnaars ontdooit de sync (gewoon 0-10)?

## DI 29 DEC: 42 B-LIVING-ARTIKELEN MET "-D" EN ZONDER EAN (alleen gemeten, niets aangepast)

Sinds 29-12 heten 41 Sun Arts-artikelen (440...) in de feed 440...-D met een lege
EAN; de poef 7052GGJN01-D had dat al. Het script koppelt op EAN en slaat ze dus
over: geen fout, geen alarm (73 van 5288 zonder EAN, grens 10%). Van de 41 staan er
23 in master_tracked, 9 daarvan in frozen, 12 in de CSV. Op bol.com NL (14:10)
staan wij bij geen van de 41 oude EAN's als verkoper; 28 geven geen zoekresultaat,
ook alle 9 uit frozen. Controle met 10 gewone artikelen: 9 goed, 1 zonder resultaat.
Oorzaak (Channable?) en moment niet vastgesteld. Komt de EAN terug, dan pakt het
script ze vanzelf op. Peter heeft Bas gemaild; de chat "B-living feed opAvantius-nieuw"
legt het aan Peter voor. EAN niet zelf terugzetten zolang -D onduidelijk is.

**KLAARGEZET, NIET LIVE (29 dec 14:30).** Lokale tak `klaar-oude-ean` (2 commits,
alleen op Peters pc, niet gepusht): `vul_oude_eans_aan` + lijst OUDE_EANS_D (42 stuks)
in phase2_repricing.py. Vult de oude EAN in als sku op -D eindigt, EAN leeg is en de EAN
nergens anders staat; ook in de XML voor Channable en bij de bewaarde kopie. Getest
oud/nieuw naast elkaar: alleen de 42 veranderen, 5246 andere gelijk, 9 bevroren prijzen
kloppen, EAN terug in feed = feed letterlijk. Live zetten pas na Peters ja HIER en alleen
als Bas zegt dat ze leverbaar blijven: cherry-pick op main + push tussen twee runs. Let op:
op main in de projectmap werkt het meteen voor de pc-taken. Stopt het artikel: tak weggooien.
Bluemate (Tiptopshop): alle 42 stonden bij ons op bol; 33 van de 41 zijn 29-12 01:40 nog
gezien, de poef voor het laatst 23-12 (dag voor zijn -D). 8 al langer niet (27-10 t/m 5-12).
Channable-uitleg: koppelt normaal op EAN ("Unique ID per item") en verwijdert aanbod dat
niet in de run zit. Peters eigen instelling niet gezien (Channable vroeg om een inlog).
Aangevuld 29 dec: OUDE_FOTOS_D (41 links van 28-12). Vervangt het fotoveld alleen als
daar het logo staat (pad placeholder/default); alle 41 geopend, echte productfoto's.
De poef heeft een eigen foto. Na de feedwissel van 4 jan kunnen de oude links stoppen:
dan nakijken. Peter vermoedt uitverkoop door de samenvoeging met Duif (1-1).
**LIVE sinds 29 dec 14:32 (commit 49d3fe42).** Peter: "Ja, zet maar live. Ik wacht niet op
Bas, de voorraad klopt." De tekst "NIET LIVE" hierboven is daarmee achterhaald. Controle
op bol: 29-12 ~18:00 en 30-12 ~10:00. Stoppen: regels uit OUDE_EANS_D/OUDE_FOTOS_D halen.
**Controle bol 29-12 17:52: 31 van de 42 staan weer van Tiptopshop op bol.** 22 met exact de
lijstprijs, 9 nog met de prijs van de run ervoor (EUR 0,48 hoger; de run van 17:35 was net
klaar). Zes foto's geopend: echte productfoto's, geen logo. Nog niet terug (EAN 8717774...):
820230, 820384, 820391, 820421, 825792, 825822, 825846, 825938, 825945, 825976, 825990.
Acht daarvan waren bij Bluemate al sinds 27-10 t/m 5-12 niet meer gezien; nieuw weg zijn
alleen 820384, 820421 en 825822. Alle 11 hebben EAN en voorraad in onze lijst. 30-12 opnieuw.
Run 29-12 16:05 rood: GitHub gaf fout 500 bij het uploaden van de prijslijst (run
52548224669). Niets gewijzigd, 17:05 en 17:35 weer groen. Upload kent geen herhaalpoging.

## WO 30 DEC: nog 38 artikelen "-D" zonder EAN (samen 80) - 36 KLAARGEZET, NIET LIVE
Sinds de feed van de nacht 29/30-12 (eerste lijst zonder EAN: 30-12 08:05). Oude EAN's en
fotolinks uit onze eigen lijst van 29-12 21:20 (af3b9d96). Klaar op lokale tak
`klaar-oude-ean-2` (26ae83db, niet gepusht, alleen 76 regels erbij in OUDE_EANS_D en
OUDE_FOTOS_D). Live pas na Peters eigen ja in deze chat: cherry-pick op main + push tussen
twee runs. Bewust NIET erbij: 7027GSM9121-D en 7027GSM9802-D; het oude nummer staat daar met
dezelfde EAN nog in de feed (voorraad verdeeld 15+109 en 20+385). Die blijven te koop met
alleen de kleine voorraad. Test: alleen de 36 wijzigen (EAN, foto, 4 prijzen), rest van 5284
gelijk, 10/10 bevroren prijzen goed, geen extra dubbele EAN, alle 36 foto's openen.
bol 30-12 08:15: 30 van de 36 stonden er nog van ons (Channable had de nieuwe lijst nog niet
verwerkt). Los hiervan: EAN 8717266005862 staat sinds vandaag bij twee kussens in de feed
(7001BA009 Bloementuin oranje en 7003GFBC02 Flower Garden oranje): vraag voor B-Living.

### Automatische aanvulling "-D" (verzoek via de feed-chat): GEBOUWD EN GETEST, NIET LIVE
Lokale tak `klaar-d-automatisch` (c9b166bf, niet gepusht). Vervangt de tak `klaar-oude-ean-2`:
de 36 zitten er vanzelf in. Live pas na Peters eigen ja hier: cherry-pick + push tussen twee runs.
- Nieuw bestand feed_geheugen.json: laatste EAN en foto per nummer die B-Living ZELF gaf
  (5360 nummers, uit onze lijsten van 10 t/m 30-12). Geen prijzen erin (repo is openbaar).
- Leeg, logo of een dubbele EAN overschrijft nooit iets bekends. Oude nummer nog in de feed,
  EAN al elders of onbekend: niet invullen, regel "[FEED] LET OP" in het log en in
  "niet_aangevuld" in het bestand. Geeft B-Living zelf weer iets, dan gaat dat voor.
- Geheugen onleesbaar = run stopt zonder upload (zoals frozen.json). Artikel echt stoppen:
  nummer met -D in D_NIET_AANVULLEN. De vaste lijsten blijven als vangnet.
- ~180 fotolinks wisselen dagelijks in de feed: alleen-foto-wijzigingen hooguit 1x per 20 uur
  opslaan. Verdwenen foto's: B-Living geeft dan status 200 met het LOGO (geen 404), dus
  _fotos_leven vergelijkt drie proeflinks met het logo. Belangrijk na de feedwissel 4-1.
- Test: 16 situaties goed (o.a. groep van 298 nieuwe -D, 52/52 bevroren prijzen goed); met de
  feed van vandaag wijzigen alleen de 36, gelijk aan de klaargezette 36.

Levertijd staat sinds 30-12 weer op 3-5 (Peter). Pauze t/m 31-12 blijft zo; upload 1-1 voor 08:10.
**LIVE sinds 30-12 08:55 (commit fd84b5f0).** Peter: "ja zet maar live". Eerste run (09:05,
52708487326) groen: 78 van 80 -D met EAN, 77 foto's hersteld, 2 bewust overgeslagen, lijst 5284
gebleven, andere artikelen zelfde EAN/foto, geheugen opgeslagen. "NIET LIVE" en "KLAARGEZET"
hierboven zijn achterhaald. Controle 42 op bol 30-12 08:57: 31 terug (zelfde 11 weg).
Let op bij prijsvergelijking: de ochtendtaak (08:15) zet Sun Arts direct op de bodem
(440013: 201,22 -> 160,98), dat was op 23 en 28-12 ook zo; geen fout.
**Controle bol 30-12 09:53: gelukt.** Eerste 42: 33 terug, alle 33 met exact onze lijstprijs,
geen logo. Van de 34 die voor de -D op bol stonden mist alleen 440042-D (bol geeft geen
zoekresultaat). De andere 8 waren volgens Bluemate al sinds 27-10 t/m 5-12 weg. Groep van 36:
30 op bol, alle 30 met de lijstprijs; de 6 andere stonden er al niet (7001G4146, 7001G4148,
7016GST6215, 7027GSM6059, 7027GSM6069, 7108S0600L). Ook 7027GSM9121 en 9802 (zonder -D) zijn
nu niet van ons op bol; Bluemate zag ze voor het laatst op 2-9.
Runs 30-12 08:05 t/m 09:35 groen.
OPEN (voorstel aan Peter, 30-12): steekproef van 60 uit 4831 artikelen met EAN en voorraad >= 10:
43 van ons op bol, 1 alleen andere verkoper, 16 geen zoekresultaat. Oorzaak niet onderzocht
(nooit aangemeld, door bol/Channable geweigerd, of zoekfunctie). Alleen Peter kan in Channable kijken.
Aanvulling: "geen zoekresultaat" betekende op 25 juli "Niet te koop" (te duur volgens bol,
geen andere verkoper), zie kop `no_competitor.json`. Dat is ook hier de waarschijnlijkste
verklaring voor 440042-D en de 16 uit de steekproef; nog niet bevestigd. Peter gevraagd
om EAN 8717774820421 op te zoeken in het verkoopaccount.

**Run 30-12 11:35 rood (52732063336): GitHub gaf weer fout 500 bij het uploaden van
repricing_current.xml.** Zelfde als 29-12 16:05 (52548224669), dus 2x in 2 dagen. Niets met de
-D-aanvulling te maken: feed, EAN's en prijzen waren klaar. Lijst van 11:05 bleef staan; run 12:05
groen, zelfde 409 aanpassingen.
**LIVE 30-12 12:24 (9c18761b), Peter: "ja bouw maar test maar en zet maar live".** Nieuwe functie
`zet_op_github` in `phase2_repricing.py`; beide uploadfuncties gebruiken die. 4 pogingen (wacht 5,
15, 30 s) bij 5xx/429/verbindingsfout, andere 4xx stopt meteen. Per poging een verse sha: is die
veranderd en is de inhoud van ons, dan was de vorige poging toch gelukt; is het iets anders, dan
NIET overschrijven. 18 tests goed; eerste run 12:35 (52741616629) groen, 5284 artikelen. Het
herhalen zelf is alleen in de tests gezien (nog geen echte storing sindsdien). Niet aangepast:
losse uploads in sync_buybox, probe_recovery, scheduled_run en `remove_eans_from_csv`.

**Waarom ~1 op de 4 artikelen niet op bol staat (30-12, schermafbeeldingen Peter).** Bol-account:
3929 te koop, 149 niet te koop. Onze lijst: 5251 met EAN. Dus ~1170 staan niet in het account.
- 440042-D: "Niet te koop", prijs 197,82, 1 ster (te duur). Hoort bij de 149.
- De 149: te duur of productinformatie ontbreekt (Peter). In bol: Fouten 24, Verplicht 60. Veel
  schorten (8 van 16 zichtbare), ook 7027GSM9802. Nog uitzoeken welk veld ontbreekt.
- Knuffelkonijn QTLDKN23 staat niet in het account. Peter: waarschijnlijk een Channable-regel;
  konijn mag niet op bol verkocht worden.
- Steekproef per groep, van ons op bol: grote rollen folie 0/9 (382 in lijst), presentatiemateriaal
  0/9 (57), knuffels 1/9 (44). Samen met konijnenvacht 507. Lijkt bewust, niet bevestigd.
- ~700 zonder bekende reden (schatting). Voorraad verklaart het niet (<10: 21/25 wel op bol).
- **LET OP: 1 van de 24 artikelen van konijnenvacht staat WEL van ons op bol: poef QXPKM, EAN
  8716522088847, 316,76.** Peter gevraagd om de konijnregel in Channable te laten zien. OPEN.
  BE-chat (30-12 ~12:40): poef staat ook op bol BE, 318,01, voorraad 9; andere 23 niet. Een
  Channable-regel moet dus in NL en BE (project 138815).

## WO 30 DEC: PROEF "NIET TE KOOP" OMLAAG (NL, 7 artikelen, live 12:4x)
Peter: "ja bouw de test maar" (vraag was: bouwen, testen en live zetten). Geen code gewijzigd:
7 EAN's toegevoegd aan `no_competitor.json` EN `master_tracked.json` (allebei nodig: zonder
master_tracked zet de ochtendtaak ze op de volle prijs). Zakken 0,50 per run, geen dagreset,
nooit onder de bodem. 8 situaties nagespeeld, alles goed; andere artikelen ongewijzigd.
Artikelen (volle prijs -> bodem): 8716522103731 vogelhuisje 24,92->21,39; 8717266351266 Easter
Check 22,93->19,82; schorten 8717266051432, 051524, 051609, 051708 23,74->20,46; 8717266385759
26,91->22,97. Op de bodem na ~9 runs, dus 30-12 eind van de middag.
Voorgesteld waren er 12. Vijf eruit omdat Wohinl/Top Selectie onder onze bodem verkopen:
8717266051500, 051463, 051586, 051685 (29,95-30,00; bodem 33,23) en 051487 (16,00; bodem 16,84).
Verwachting bescheiden: drie andere schorten staan al op de bodem en zijn nog "Niet te koop".
Meten: 1 en 4 januari op bol. TERUGDRAAIEN: de 7 uit beide bestanden halen (en uit frozen.json).
Let op: de tellers 3864/182 en 28,52 (schort 8717266373060) zijn van het BE-account, niet NL.

**Gevonden, nog niet aangepast:** bol geeft bij "geen zoekresultaat" nu HTTP 404. `check_buybox`
meldt dan "search status 404" en niet "no product url in search results", dus de ochtendtaak zet
niets nieuws meer op `no_competitor.json`. Zulke artikelen springen elke ochtend terug naar de
volle prijs (bijv. 8717266373107). Aan Peter voorleggen.

**Konijnpoef:** Channable-regel NL "uitsluiten poef konijn." zoekt op "poef konijn." MET punt; de
titel is "poef konijn mix bruin 40x40x40cm". Punt weg in title en description. BE ook nakijken.
NL-regel door Peter aangepast 30-12 ~12:55: "1 Gekozen items", 5115 voor / 5114 na, export voltooid. Op bol
nog te controleren (16:17). BE: Peter meldt gedaan, nog niet gezien of de punt bij title weg is.
BOL NL 30-12 13:00: poef is weg (account en bol.com; twee controleartikelen staan er nog). BE volgt.
Proef: eerste stap run 13:05, zie commit van die run.
Tweede stap run 14:05 (52755991488, groen): alle 7 weer ~0,50 lager (bijv. 8717266385759 26,41 -> 25,93).

**B-Living tijdens run 13:05 (52746304527) onbereikbaar** (time-outs, run duurde 14m47s): bewaarde
kopie gebruikt, 5284 artikelen, EAN's en foto's gelijk, voorraad die ene run niet ververst. Run 14:05
kreeg de feed weer gewoon (5249 prijzen, kopie ververst). Om 13:35 en 14:35 is er GEEN run: hoort zo.

**"-D", antwoord van Bas (30-12 10:15, via de feed-chat):** fout bij het importeren, Inkoop corrigeert
alles; datum onbekend. Om 14:56 nog 80x -D zonder EAN. De feed-chat kijkt 31-12 's ochtends opnieuw.
Getest met onze aanvulling (30-12): oud nummer terug met EAN = goed, ook als -D er nog naast staat
of als -D zelf een EAN krijgt. Niet afgedekt: oud nummer terug ZONDER EAN; dan valt dat artikel uit
onze lijst (de aanvulling kijkt alleen naar nummers op -D). Niet gebouwd; nakijken als ze terugkomen.
CORRECTIE (feed-chat, 30-12): Bas schreef alleen dat het importeren niet goed ging en dat Inkoop alles
corrigeert. Peter denkt dat -D bedoeld is en alleen lege EAN/foto de fout zijn. Beide kan dus:
- Nummer blijft -D, met eigen EAN en foto: getest, goed; de waarde van B-Living gaat voor.
- 7027GSM9121 en 7027GSM9802: oud nummer EN -D kunnen dan met dezelfde EAN in de feed staan. Uit de code:
  een aanpassing van ons geldt per EAN en komt op beide regels, dus zelfde verkoopprijs; geen fout. Zonder
  aanpassing houdt elke regel zijn eigen klantprijs (de feedprijs van beide paren is nu gelijk). Channable
  krijgt wel twee regels met een EAN; wat het daarmee doet is niet gemeten, en bij verschil in voorraad
  is onbekend welke regel wint. Nakijken zodra dit echt voorkomt.

**Controle 30-12 16:17:**
- Poef QXPKM bol NL: nog steeds weg (zoeken geeft 404); drie winnaars ter vergelijking wel gevonden. NL KLAAR.
- Runs 14:05, 15:05, 15:35 en 16:05 groen, feed normaal, audit schoon, 5284 artikelen.
- Proef na 5 stappen (nu -> bodem): Chambray 24,49->22,97; Easter Check 20,53->19,82; vogelhuisje
  22,50->21,39; vier schorten 21,30->20,46. Nog 2 a 4 runs te gaan.
- **EERSTE TERUG OP BOL: Easter Check 8717266351266, 21,01, koopblok van ons, geen andere verkoper.**
  Andere zes nog niet gevonden. (21,01 = prijs van run 15:35; bol liep dus een run achter.)
- Nadeel gezien: GitHub-runs kijken niet op bol (check_buybox_live=False), alleen de pc-taken zetten
  een winnaar vast. Easter Check zakt dus vandaag door naar de bodem 19,82, ~1,20 lager dan nodig.
  Voor 1 artikel laten lopen; bij uitbreiding naar de 149 eerst iets bedenken (vaker controleren).

## DO 31 DEC: EAN'S VAN -D TERUG, 3 KUSSENS KREGEN EEN ANDERE EAN
Feed 31-12 (bericht feed-chat, zelf nagekeken 08:53): alle 80 -D hebben hun oude EAN terug, "-D" blijft,
79 nog met logo; onze foto-aanvulling werkt (79 hersteld, 0 logo's in de lijst). 7027GSM9121/9802 staan
er alleen nog als -D: geen dubbele EAN. Lijst 5278 (7 nummers weg, 1 nieuw). 7003GFBC02 nog verkeerd.
**Drie andere EAN's gewijzigd (sinds minstens 15-7 ongewijzigd):**
- 7003GFBS21 Jumbo Dots geel: 8717266386343 -> 8717266006531
- 7003GGRA05 Boston groen: 8717266433382 -> 8717266009020
- 7003GGRH33 Twisted Brooklyn groen: 8717266001659 -> 8717266009365
Bol 08:53: oude EAN's zijn het juiste product en van ons te koop (27,92 / 32,00 / 47,84, enige verkoper);
de nieuwe kent bol niet. Verwacht: na de volgende Channable-import vallen ze van bol. Niet in onze
volglijsten. OPEN: Peter vragen om de oude EAN vast te zetten tot Bas antwoordt; vraag aan Bas.
**Proef:** alle 7 op de bodem en vanochtend laag gebleven. Easter Check vastgezet op 19,83 en te koop;
andere 6 om 08:53 nog niet op bol. Alle runs sinds 30-12 13:05 groen.

## DO 31 DEC: DOOR BOL VERBORGEN ARTIKELEN (404) - LIVE SINDS 31-12 10:00
Verzoek via de BE-chat (Peter daar: "ja bouwen en ook door NL laten bouwen"). Live bij NL pas na Peters
ja hier. Lokale tak `klaar-verborgen` (niet gepusht): cherry-pick + push tussen twee runs.
Gemeten 31-12 09:24: 171 actieve artikelen, 23 door bol verborgen, waarvan 13 niet op no_competitor en
dus elke ochtend terug naar bijna de volle prijs (o.a. 6 plakfolies, schapenvacht QXVTLB, 440042-D).
Mislukte controles in de ochtend: 7-8 begin november, 13-25 sinds eind november.
- `verborgen.json` onthoudt wat bol 's ochtends verbergt; twee ochtenden achter elkaar = op no_competitor,
  dan stappen van 0,50 tot de bodem. Vorige ochtend max 3 dagen oud, zelfde dag telt niet dubbel.
- Rem: meer dan 20 nieuwe op een ochtend = niets toevoegen. Time-out/403 telt nooit.
- EAN dat alleen op no_competitor staat wordt nu ook meegenomen (sprong anders naar de volle prijs).
- Bewust ANDERS dan BE (die gaat meteen naar de bodem): stappen van 0,50. De ochtendtaak kan een duur
  artikel dan onderweg al vastzetten (440042-D: vol 201,22, bodem 160,97; Easter Check kwam terug op 21,01).
- verborgen.json is al gevuld met de 23 van vandaag: live voor 1-1 08:15 = dan meteen de 13 erbij.
- Test: 32 van 32 goed, oud en nieuw naast elkaar met echte gegevens; overige artikelen gelijk.
- Verwacht geen wonderen: 6 proefartikelen en 4 oudere staan op de bodem en zijn nog verborgen.

**Vastgezette artikelen die bol verbergt (tweede bericht BE, 31-12; Peter daar: "ja bouwen en aan NL doorgeven"):**
gemeten 09:31, 255 bevroren: 16 geven een 404. 10 daarvan staan niet in de B-Living-feed (terecht weg). 6 wel:
de konijnpoef QXPKM (bewust uitgesloten) en 5 die al op hun bodem staan (KGDSHT, 7018GGAC04, 7067GJCU01,
7001G4148-D, 7016GJCU01). Bij NL levert de aanpassing nu dus niets op (BE: 12 gevallen, 5 op volle prijs).
Niet gebouwd; advies aan Peter: nu niet doen. Wel zo: zakt een vast artikel ooit niet mee, dan opnieuw meten.

**LIVE 31-12 10:00 (Peter: "1 en 2 ja"), commits 01cc9e54 en 11882473:**
1. Verborgen artikelen (404), zie hierboven. Eerste keer dat het iets doet: ochtendtaak 1-1 08:15.
   Verwacht in het log: "[MATCH] Verborgen door bol: ..; .. nieuw naar de bodemprijs" (ongeveer 13).
2. EAN_VASTHOUDEN: oude EAN bij 7003GFBS21, 7003GGRA05 en 7003GGRH33. Werkt alleen zolang de feed precies
   de nieuwe EAN geeft; elke andere waarde van B-Living gaat voor. ZODRA INKOOP ANTWOORDT: nieuwe EAN's
   goed = regels weghalen (en dan verdwijnen ze waarschijnlijk van bol tot bol die EAN's kent); oude goed =
   niets doen, na herstel in de feed kan de lijst leeg.
Tests 32/32 en 10/10. Run 10:05 (52936486785) groen: alleen deze 3 EAN's anders, niets duurder, 5278
artikelen, audit schoon. 10:06 alle drie nog van ons te koop op bol. BE heeft dit apart te beslissen.

## VR 1 JAN 2027: CONTROLE 08:42 (verborgen artikelen, proef, feed)
- CSV van Peter stond er om 02:01 (125 artikelen). Ochtendtaak 08:15 goed (exit 0, 242 s).
- **Verborgen artikelen werken:** log "Verborgen door bol: 23; 13 nieuw naar de bodemprijs". no_competitor
  13 -> 26, precies de 13 die verwacht waren. Dagreset van 08:05 zette ze nog een keer bijna op de volle
  prijs (hoort zo), run 08:35 deed de eerste stap van 0,50. Niets onder de bodem, geen EAN's gewijzigd.
  Of ze terugkomen op bol is nog niet te zeggen: folies/ovenwanten zijn na 3-7 runs op de bodem, 440042-D
  en QXVTLB veel later.
- **3 kussens** (EAN_VASTHOUDEN): oude EAN's nog van ons te koop op bol (27,92 / 32,00 / 47,84).
- **Proef 7 artikelen:** nog steeds 1 van 7 op bol (Easter Check 8717266351266, 19,83). De andere 6 staan
  sinds 30-12 avond op de bodem en zijn na twee nachten nog verborgen. Eindoordeel 4-1.
- **Feed: 95 artikelen erbij met "-D"** (80 -> 175), ontstaan tussen run 31-12 21:20 en 1-1 08:05, weer
  zonder EAN en met logo als foto. Onze aanvulling ving alles op (95 EAN's, 174 foto's, 0 logo's): EAN, foto,
  prijs en voorraad van alle 95 gelijk aan 31-12. Weg uit de feed: 7170DHV01AV (banner) en 7001JB026 (kussen).
  Lijst 5276. Gemeld aan de feed-chat en de BE-chat.
- **Runs:** alle runs sinds 31-12 10:05 groen t/m 1-1 08:35. Die laatste (53107700516) duurde 14,5 min:
  B-Living onbereikbaar, bewaarde kopie gebruikt, 5245 EAN's gelijk, audit schoon.

**Controle 1-1 13:52 (eerste sync na de pauze van 28 t/m 31-12):**
- Sync 13:30 goed (exit 0, 531 s): 249 vastgezette artikelen bekeken, **5 vrijgegeven** (gewoon is 0-10), 0 nieuwe
  winnaars; frozen 244. Geen extra schade van de pauze. De 5: 8716522058116 (Sjoek 29,89), 8716522068320 en
  8716522078145 (Fovelo 17,95 / 16,95) = anderen onder onze bodem; 8717266342493 (wij 15,99 en de goedkoopste);
  8716522103847 (bol toont alleen Dream-Living 39,95, ons aanbod niet, terwijl het in onze lijst staat op 32,70).
  Alle 5 staan op hun bodem en staan weer in de CSV.
- Optimize 10:00 goed: 200 bekeken, 0 verhoogd (76 zonder concurrent wachten op bevestiging, 6 mislukt).
  probe_check 11:30 goed: niets lopend. Runs 09:05 t/m 13:38 allemaal groen.
- **95 nieuwe "-D" op bol (13:53):** 67 van ons te koop, 28 niet op bol. Vergeleken met dezelfde soorten ZONDER
  -D: banners 7170..AV 6 van 6 te koop, display-banners 7171..AE 0 van 6, schilderijen 7705/7805 0 van 13,
  gistfles/mand 0 van 2. Bij die soorten ligt het dus niet aan de -D. 4 banners 7170..-D (BGO01AV, BGX01AV,
  DID01AV, DPC01AV) ontbreken wel; oorzaak onbekend, geen meting van voor de wisseling.
- Verborgen/proef: van de 26 op no_competitor is alleen het vastgezette Aspen-kussen te koop; de 13 zakken nog.
