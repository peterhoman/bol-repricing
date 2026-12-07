# Instructie voor de BE-chat: XML maken zonder tweede feed-download

Geschreven vanuit de NL-chat op 7 december 2026, op Peters verzoek ("ja bouw
en test het maar en als het werkt moet de BE chat dit ook bouwen").
Uitvoeren na Peters akkoord in de BE-chat; niets in het NL-project aanraken.
Hoort bij `instructie-BE-bewaarde-feed.md` (21 okt).

## Wat er misging (NL, 7 dec 11:35)

B-Living was vanaf GitHub onbereikbaar ("Connection to www.b-living.eu timed
out"). `load_bliving_feed` deed 7 pogingen (~15 min) en viel daarna netjes
terug op de bewaarde kopie (`bliving_cache.json`). Maar `generate_reprice_xml`
downloadt de feed daarna NOG EEN KEER (`requests.get(feed_url, timeout=30)`),
zonder retry en zonder terugval. Die liep vast, dus geen XML, run mislukt
("Run failed"-mail). Peter zag dat BE op hetzelfde moment ook niet werkte.
Geen verkeerde prijzen: Channable hield de vorige XML.

Tweede, ergere fout (gevonden in dezelfde code): in `match_competitor_prices`
(ochtendrun op de pc) en `run_repricing_loop` werd de returnwaarde van
`generate_reprice_xml` niet gecontroleerd. Mislukt het maken, dan uploadt
`upload_to_github` het OUDE bestand dat nog in `output/` staat, van een
eerdere run. Dat kan prijzen terugdraaien. Kijk of BE dit ook heeft.

## Wat NL gebouwd heeft (`src/phase2_repricing.py`)

1. `__init__`: `self.bliving_feed_bytes = None`.
2. `load_bliving_feed`: na een geslaagde download
   `self.bliving_feed_bytes = response.content`.
3. `generate_reprice_xml`: de tweede download is weg.
   - Is `bliving_feed_bytes` gevuld, dan `root = ET.fromstring(self.bliving_feed_bytes)`.
     Dat scheelt ook een download van ~6 MB per run.
   - Is hij leeg (de run draait op de bewaarde kopie), dan neemt hij de
     VORIGE `repricing_current.xml` van GitHub als basis. Die wordt vers
     gelezen via de Contents-API (`_fresh_headers` plus token, niet via raw
     of CDN). Daarna zet hij voor elk product de klantprijs opnieuw:
     - geen EAN, of de EAN staat in adjustments: overslaan;
     - EAN staat in de bewaarde kopie: de ORIGINELE klantprijs uit de kopie,
       `f"{kp:.2f}"`;
     - anders laten staan.
     Daarna volgt de bestaande lus die de adjustments zet.
     Waarom de originele prijs: de vorige XML bevat aangepaste (verlaagde)
     prijzen. Zou je die laten staan, dan blijft een verlaging hangen bij
     artikelen die deze run niet meer aangepast worden.
     Waarom EAN-loze producten overslaan: B-Living heeft er ~30. De kopie is
     per EAN, dus ze zouden anders allemaal dezelfde prijs krijgen (bij NL in
     de eerste testversie gezien: 7.00 in plaats van 2.66/4.15/44.82).
   - Vorige XML niet te lezen: `return False`, geen XML.
   - Logregel: `[XML] B-Living onbereikbaar: opgebouwd uit vorige
     repricing_current.xml + bewaarde klantprijzen (N teruggezet naar
     origineel, M niet in de bewaarde kopie)`.
4. Nieuwe helper `_read_previous_xml()`: Contents-API, timeout 60, geeft
   bytes of None.
5. `match_competitor_prices` en `run_repricing_loop`:
   `if self.generate_reprice_xml(...): self.upload_to_github(...)`, anders
   niet uploaden. In `github_action_reprice.py` werd het al gecontroleerd.

## Test bij NL (alles goed)

Nagemaakt, zonder netwerk (`requests.get` vervangen, put/post verboden):
1-3. Feed werkt: XML gemaakt, feed maar 1x opgehaald (was 2x), prijzen goed.
4-8. Feed plat (ConnectTimeout): kopie geladen, XML gemaakt. Een aangepast
   artikel krijgt de nieuwe prijs, een niet-aangepast artikel gaat terug naar
   het origineel (20.00, niet de oude 17.50). Een artikel dat niet in de
   kopie staat blijft zoals het was. De logregel staat erin.
9. Plat en geen vorige XML: False, en het oude bestand is niet overschreven.

Echt (alleen lezen): de echte feed (5211 artikelen), de echte vorige XML en
de echte `bliving_cache.json`. Adjustments = alle EANs waar de vorige XML
afwijkt van de feed (339 stuks). XML normaal gemaakt en XML in noodstand
gemaakt: **byte-voor-byte gelijk**.

## Tip

Test bij BE ook de byte-vergelijking met echte gegevens. Juist die vond het
probleem met de EAN-loze producten, dat een vergelijking per EAN niet ziet.
